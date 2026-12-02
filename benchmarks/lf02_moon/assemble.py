"""Long-form 2 assembly: composes the rendered frames (16:9, 1920x1080), lays the narration (audio.py) and the effects (sfx.py),
mixes for long form (-14 LUFS), writes the film, the .srt and the chapter list, and runs the gates. No text on the picture (captions go
in the .srt). Never uploads.

  PYTHONPATH=$PWD python3 benchmarks/lf02_moon/assemble.py --panels DIR --out DIR             (the film: every frame rendered)
  PYTHONPATH=$PWD python3 benchmarks/lf02_moon/assemble.py --panels DIR --out DIR --animatic  (one still per shot, held: a review cut)"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.guardrail_end.terminal_sfx import SR, db, limit, lufs, read_wav, write_wav
from benchmarks.lf02_moon import audio, model, sfx
from benchmarks.lf02_moon import timeline as tl
from benchmarks.road_safety.episode2_film import probe, run

W, H = 1920, 1080
HERE = Path(__file__).resolve().parent


def compose(panels: Path, out: Path, animatic: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    got, sha = {}, None
    for js in sorted(panels.rglob("lf02-frames-*.json")):
        rec = json.loads(js.read_text())
        if sha is None:
            sha = rec["renderer_source_sha256"]
        elif rec["renderer_source_sha256"] != sha and not animatic:
            raise SystemExit("mixed renderer versions across shards")
        for fr in rec["frames"]:
            p = js.parent / f"frame_{fr['frame']:05d}.png"
            if not p.exists():
                p = p.with_suffix(".jpg")
            if hashlib.sha256(p.read_bytes()).hexdigest() != fr["sha256"]:
                if animatic:                                        # a still re-rendered later: its own record comes in another file
                    continue
                raise SystemExit(f"hash mismatch {p}")
            got[fr["frame"]] = (p, fr)
    n = tl.frame_count()
    if not animatic and sorted(got) != list(range(n)):
        raise SystemExit(f"rendered {len(got)} of {n} frames")
    telemetry = []
    held = None
    segs = tl.segments()
    for f in range(n):
        if f in got:
            p, fr = got[f]
        else:                                                       # animatic: the still of this frame's shot
            st = tl.frame_state(f)
            seg = next(s for s in segs if s["label"] == st["segment"])
            cand = [k for k in got if seg["t0"] <= k / tl.FPS < seg["t1"]]
            if not cand:
                raise SystemExit(f"no still for shot {seg['label']}")
            p, fr = got[cand[0]]
        if held != p:
            im = Image.open(p).convert("RGB")
            im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
            held = p
        im.save(out / f"frame_{f + 1:05d}.jpg", quality=93)
        telemetry.append(fr)
    return {"renderer_source_sha256": sha, "frames": n, "telemetry": telemetry}


def mix(narr: np.ndarray, fx: np.ndarray, out: Path, sfx_gain_db: float = -3.0, target_lufs: float = -14.0) -> dict:
    e = np.sqrt(np.convolve(narr ** 2, np.ones(1440) / 1440, mode="same"))
    e = np.convolve(e, np.ones(9600) / 9600, mode="same")
    duck = 1.0 - 0.55 * np.clip(e / 0.03, 0, 1)                    # the effects step back under the voice
    fx = fx * duck
    m = limit(narr + db(sfx_gain_db) * fx, ceiling_db=-2.0)
    write_wav(out / "mix.wav", m)
    for _ in range(3):
        i_lufs, _tp = lufs(out / "mix.wav")
        if abs(i_lufs - target_lufs) < 0.3:
            break
        m = limit(m * db(target_lufs - i_lufs), ceiling_db=-2.0)
        write_wav(out / "mix.wav", m)
    i_lufs, tp = lufs(out / "mix.wav")
    worst = 99.0
    for ln in tl.lines():
        i0, i1 = int(ln["start"] * SR), int(ln["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"mix_lufs": i_lufs, "mix_true_peak_dbfs": tp, "speech_over_effects_db_min": round(worst, 1)}


def chapters() -> list[str]:
    out = []
    for ci, name in enumerate(tl.TITLES):
        t = 0 if ci == 0 else int(next(x for x in tl.lines() if x["chapter"] == ci)["start"] - 1.0)
        out.append(f"{t // 60}:{t % 60:02d} {name}")
    return out


def lines_shown() -> dict:
    """Every line starts on the shot planned for it (and each extra shot of a line starts on its word)."""
    problems = []
    segs = tl.segments()
    for ln in tl.lines():
        t = ln["start"] + 0.02
        s = next((x for x in segs if x["t0"] <= t < x["t1"]), None)
        want = tl.SHOTS[ln["chapter"]][ln["line"]][0]["shot"]
        if s is None or f"{s['set']}:{s['kind']}" != want or (s["chapter"], s["line"]) != (ln["chapter"], ln["line"]):
            problems.append(f"ch{ln['chapter']} line {ln['line']} starts on {s['label'] if s else None}, planned {want}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": len(tl.lines()), "shots": len(segs)}


def no_scene_text() -> dict:
    problems = []
    for f in sorted(HERE.glob("sets_*.py")) + [HERE / "render.py", HERE / "common.py", HERE / "chutes.py"]:
        src = f.read_text()
        problems += [f"{f.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in src]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont") if me.count(b) > 1]
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def black_frames(frames_dir: Path, n: int) -> dict:
    dark = []
    for i in range(1, n + 1, 12):
        g = np.asarray(Image.open(frames_dir / f"frame_{i:05d}.jpg").convert("L").resize((96, 54)), dtype=np.float32)
        if g.mean() < 6.0:
            dark.append(i)
    return {"status": "FAIL" if dark else "PASS", "dark_frames": dark[:20]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    p.add_argument("--animatic", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    frames_dir = a.frames_dir or (a.out / "frames")
    comp = compose(a.panels, frames_dir, a.animatic)
    info = audio.build(a.out)
    sfx.build(a.out)
    levels = mix(read_wav(a.out / "narration.wav"), read_wav(a.out / "sfx.wav"), a.out)
    chap = chapters()
    (a.out / "lf02-chapters.txt").write_text("\n".join(chap) + "\n")
    seconds = comp["frames"] / tl.FPS
    name = "lf02-animatic" if a.animatic else "lf02"
    video = a.out / f"{name}-1920x1080.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl.FPS), "-i", str(frames_dir / "frame_%05d.jpg"), "-i", str(a.out / "mix.wav"),
         "-af", "apad", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{seconds}", "-r", str(tl.FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", video])
    vs = next(s for s in probe(video)["streams"] if s["codec_type"] == "video") if shutil.which("ffprobe") else None
    size_ok = vs is None or (vs["width"], vs["height"], int(vs["nb_read_frames"])) == (W, H, comp["frames"])
    report = {
        "frames_complete": {"status": "PASS" if size_ok else "FAIL", "frames": comp["frames"], "seconds": round(seconds, 2)},
        "claims_model": model.reentry_gate(),
        "lines_shown": lines_shown(),
        "no_scene_text": no_scene_text(),
        "black_frames": black_frames(frames_dir, comp["frames"]),
        "smoothness": {"status": "SKIPPED_ANIMATIC"} if a.animatic else gates.smoothness(gray_diffs(video)),
        "length": {"status": "PASS" if 480 <= seconds <= 660 else "FAIL", "seconds": round(seconds, 1), "rule": "8 minutes or more (mid-roll ads)"},
        "audio_mix": {"status": "PASS" if (-15.0 <= levels["mix_lufs"] <= -13.0 and levels["mix_true_peak_dbfs"] <= -1.0
                                           and levels["speech_over_effects_db_min"] >= 8.0) else "FAIL", **levels},
    }
    ok = ("PASS", "SKIPPED_ANIMATIC")
    report["preview_status"] = "PASS" if all(v["status"] in ok for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    report.update(renderer_source_sha256=comp["renderer_source_sha256"], narration_sha256=info["narration_sha256"], chapters=chap,
                  note="nothing uploaded; the sound mix and the voice are not human-checked")
    (a.out / f"{name}-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("LF02_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items()
                                        if k not in ("chapters",)}, default=str), flush=True)
    print("LF02_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None, "SKIPPED_ANIMATIC")}, default=str)[:3000], flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=960:540", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k",
         a.out / f"{name}-960x540-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
