import { FFmpeg } from './vendor/ffmpeg/index.js';
import { toBlobURL } from './vendor/util/index.js';

const CORE_BASE = 'https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.10/dist/esm';
// "30MB"는 플랫폼마다 1000 또는 1024 단위로 쓰므로, 더 작은 쪽(1MB = 1,000,000바이트)을 기준으로 삼아 어느 쪽 제한에도 걸리지 않게 합니다.
const MB = 1000 * 1000;
const MAX_ATTEMPTS = 6;

const MESSAGES = {
  ko: {
    loading: '처리 엔진을 불러오는 중… (처음 한 번만, 약 30MB)',
    minSize: '조각 용량을 1MB 이상으로 입력해 주세요.',
    alreadySmall: (mb) => `이미 ${mb}MB 이하인 파일이라 나눌 필요가 없습니다.`,
    probing: '영상 정보를 확인하는 중…',
    noDuration: '영상 길이를 읽지 못했습니다. 지원하지 않는 형식일 수 있습니다.',
    splitting: (attempt, pct) => `영상을 나누는 중… ${attempt > 1 ? `(용량 맞추기 ${attempt}번째 시도) ` : ''}${pct}%`,
    execFailed: '영상을 나누는 중 오류가 발생했습니다. 다른 형식(MP4 등)으로 시도해 보세요.',
    cannotFit: (mb) => `키프레임 간격이 길어 ${mb}MB 이하로 자를 수 없습니다. 조각 용량을 늘려서 다시 시도해 주세요.`,
    download: '다운로드',
    done: (n, mb) => `완료! ${n}개 조각으로 나눴습니다. (모두 ${mb}MB 이하)`,
    oom: '메모리가 부족합니다. 더 작은 파일로 시도하거나 PC에서 이용해 주세요.',
    error: (msg) => `오류: ${msg}`,
  },
  en: {
    loading: 'Loading the video engine… (first time only, about 30MB)',
    minSize: 'Please enter a part size of at least 1MB.',
    alreadySmall: (mb) => `This file is already ${mb}MB or smaller, so there is nothing to split.`,
    probing: 'Reading video information…',
    noDuration: 'Could not read the video length. The format may not be supported.',
    splitting: (attempt, pct) => `Splitting video… ${attempt > 1 ? `(size fitting, attempt ${attempt}) ` : ''}${pct}%`,
    execFailed: 'Something went wrong while splitting. Try another format such as MP4.',
    cannotFit: (mb) => `The keyframes in this video are too far apart to keep every part under ${mb}MB. Try a larger part size.`,
    download: 'Download',
    done: (n, mb) => `Done! Split into ${n} parts (all ${mb}MB or smaller).`,
    oom: 'Out of memory. Try a smaller file or use a computer.',
    error: (msg) => `Error: ${msg}`,
  },
};
const T = MESSAGES[document.documentElement.lang.startsWith('en') ? 'en' : 'ko'];

const $ = (id) => document.getElementById(id);
const fileInput = $('file');
const drop = $('drop');
const sizeInput = $('size');
const startBtn = $('start');
const statusBox = $('status');
const statusText = $('status-text');
const barFill = $('bar-fill');
const results = $('results');
const resultList = $('result-list');

$('year').textContent = new Date().getFullYear();

let selectedFile = null;
let ffmpeg = null;
let objectUrls = [];
let busy = false;

function setStatus(text, progress) {
  statusBox.hidden = false;
  statusText.textContent = text;
  if (progress !== undefined) barFill.style.width = `${Math.max(0, Math.min(1, progress)) * 100}%`;
}

function formatSize(bytes) {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(2)}GB`;
  return `${(bytes / MB).toFixed(1)}MB`;
}

function selectFile(file) {
  if (!file) return;
  selectedFile = file;
  $('drop-text').textContent = `${file.name} (${formatSize(file.size)})`;
  drop.classList.add('has-file');
  startBtn.disabled = busy;
  results.hidden = true;
  statusBox.hidden = true;
}

fileInput.addEventListener('change', () => selectFile(fileInput.files[0]));
['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', (e) => selectFile(e.dataTransfer.files[0]));

document.querySelectorAll('.presets button').forEach((btn) => {
  btn.addEventListener('click', () => {
    sizeInput.value = btn.dataset.size;
    document.querySelectorAll('.presets button').forEach((b) => b.classList.toggle('active', b === btn));
  });
});
sizeInput.addEventListener('input', () => {
  document.querySelectorAll('.presets button').forEach((b) => b.classList.toggle('active', b.dataset.size === sizeInput.value));
});

async function loadFFmpeg() {
  if (ffmpeg) return ffmpeg;
  setStatus(T.loading, 0.02);
  const ff = new FFmpeg();
  await ff.load({
    coreURL: await toBlobURL(`${CORE_BASE}/ffmpeg-core.js`, 'text/javascript'),
    wasmURL: await toBlobURL(`${CORE_BASE}/ffmpeg-core.wasm`, 'application/wasm'),
  });
  ffmpeg = ff;
  return ff;
}

function outputExtension(name) {
  const ext = (name.split('.').pop() || '').toLowerCase();
  if (ext === 'webm' || ext === 'mkv') return ext;
  if (ext === 'mov') return 'mov';
  return 'mp4';
}

async function probeDuration(ff, inputPath) {
  let duration = 0;
  const onLog = ({ message }) => {
    const m = /Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)/.exec(message);
    if (m && !duration) duration = (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]);
  };
  ff.on('log', onLog);
  try { await ff.exec(['-hide_banner', '-i', inputPath]); } catch { /* 출력 파일이 없어서 실패하는 것이 정상 */ }
  ff.off('log', onLog);
  return duration;
}

async function clearOutputs(ff) {
  for (const node of await ff.listDir('/out')) {
    if (!node.isDir) await ff.deleteFile(`/out/${node.name}`);
  }
}

async function splitVideo() {
  if (!selectedFile || busy) return;
  const limitMB = Number(sizeInput.value);
  if (!(limitMB >= 1)) { alert(T.minSize); return; }
  const limit = limitMB * MB;

  busy = true;
  startBtn.disabled = true;
  results.hidden = true;
  objectUrls.forEach((u) => URL.revokeObjectURL(u));
  objectUrls = [];
  resultList.innerHTML = '';

  const file = selectedFile;
  const ext = outputExtension(file.name);
  const base = file.name.replace(/\.[^.]+$/, '') || 'video';

  if (file.size <= limit) {
    setStatus(T.alreadySmall(limitMB), 1);
    busy = false; startBtn.disabled = false;
    return;
  }

  let ff;
  let mounted = false;
  try {
    ff = await loadFFmpeg();
    // 파일 전체를 메모리로 복사하지 않고, 필요한 부분만 읽도록 마운트합니다.
    await ff.createDir('/in').catch(() => {});
    await ff.createDir('/out').catch(() => {});
    await ff.mount('WORKERFS', { files: [file] }, '/in');
    mounted = true;
    const inputPath = `/in/${file.name}`;

    setStatus(T.probing, 0.05);
    const duration = await probeDuration(ff, inputPath);
    if (!duration) throw new Error(T.noDuration);

    // 평균 비트레이트로 조각 길이를 정한 뒤, 넘치는 조각이 있으면 더 짧게 다시 자릅니다.
    let ratio = 0.92;
    let pieces = [];
    for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
      const segTime = Math.max(0.5, duration * (limit / file.size) * ratio);
      await clearOutputs(ff);
      const onProgress = ({ progress }) => setStatus(
        T.splitting(attempt, Math.round(progress * 100)),
        0.1 + 0.85 * progress,
      );
      ff.on('progress', onProgress);
      const code = await ff.exec([
        '-hide_banner', '-i', inputPath,
        '-map', '0:v?', '-map', '0:a?', '-c', 'copy',
        '-f', 'segment', '-segment_time', segTime.toFixed(3), '-reset_timestamps', '1',
        `/out/part%03d.${ext}`,
      ]);
      ff.off('progress', onProgress);
      if (code !== 0) throw new Error(T.execFailed);

      const nodes = (await ff.listDir('/out')).filter((n) => !n.isDir).sort((a, b) => a.name.localeCompare(b.name));
      pieces = [];
      for (const n of nodes) {
        const data = await ff.readFile(`/out/${n.name}`);
        pieces.push({ name: n.name, data });
      }
      const biggest = Math.max(...pieces.map((p) => p.data.byteLength));
      if (biggest <= limit) break;
      if (attempt === MAX_ATTEMPTS || segTime <= 0.5) {
        throw new Error(T.cannotFit(limitMB));
      }
      ratio *= (limit / biggest) * 0.95;
    }
    await clearOutputs(ff);

    const mime = ext === 'webm' ? 'video/webm' : ext === 'mkv' ? 'video/x-matroska' : ext === 'mov' ? 'video/quicktime' : 'video/mp4';
    pieces.forEach((p, i) => {
      const blob = new Blob([p.data], { type: mime });
      const url = URL.createObjectURL(blob);
      objectUrls.push(url);
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = url;
      a.download = `${base}_part${String(i + 1).padStart(2, '0')}.${ext}`;
      a.textContent = T.download;
      a.className = 'dl';
      const label = document.createElement('span');
      label.textContent = `${a.download} · ${formatSize(blob.size)}`;
      li.append(label, a);
      resultList.append(li);
    });
    results.hidden = false;
    setStatus(T.done(pieces.length, limitMB), 1);
  } catch (err) {
    console.error(err);
    const msg = err && err.message ? err.message : String(err);
    setStatus(/memory|OOM|allocation/i.test(msg)
      ? T.oom
      : T.error(msg), 0);
  } finally {
    if (mounted) await ff.unmount('/in').catch(() => {});
    busy = false;
    startBtn.disabled = !selectedFile;
  }
}

startBtn.addEventListener('click', splitVideo);

$('download-all').addEventListener('click', async () => {
  // 브라우저가 연속 다운로드를 막지 않도록 조금씩 간격을 둡니다.
  for (const a of resultList.querySelectorAll('a.dl')) {
    a.click();
    await new Promise((r) => setTimeout(r, 700));
  }
});
