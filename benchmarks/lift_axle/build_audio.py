"""EP.82 narration: Andrew's capture (examples/episodes/ep82-audio/capture, take 1 of andrew-narration.yml, -8 %) built into the film's
narration: the TTS's own silences trimmed, GAP_S between lines (MORE after a line that needs a longer breath), the first word at once (hook
rule 4: no lead-in), and TAIL_S at the end, where the last shot runs into the first frame (the loop).

Each line's first word is timed from its sound (voice_onset): the service puts every line's first word at 0.10 s, but its sound
starts about 0.17 s later (EP.67, measured on all nine lines; the words after it are 0.04-0.10 s late at most). Timed from the
service, the film's first word was heard at 0.23 s while the gate read 0.06 s, and each line's first caption came early. GAP_S
grows by the same 0.17 s, so the lines keep their pace (about 0.45 s of silence between them).

  python3 -m benchmarks.lift_axle.build_audio"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep82-audio"
GAP_S = 0.22
ONSET_DB = (
    -45.0
)  # a line's sound starts at its first 5 ms frame above this (or 40 dB under its loudest frame)
MORE = {1: 0.25}  # seconds more after this line: the question hangs a moment, and the first twist (line 2) starts inside 4.0-6.0 s
TAIL_S = 1.10  # (the last line is said, and the last shot runs on into the first frame)


JOIN = "~"
MAX_PAUSE = 0.10  # a pause inside a line longer than this is cut down to it
KEEP = {}  # (line, word): a longer breath after this word


CHUNKS = (  # the package's caption chunks, line by line (script.md section 1): words in each, counted as the service timed them (JOIN)
    (3, 2, 3, 4, 3), (4, 1, 4, 4), (3, 4), (3, 4, 2, 3, 2, 3, 4), (4, 4, 3, 3, 4), (1, 4, 3, 2, 4), (2, 5, 3, 3, 4), (5, 3, 4, 3, 4), (4, 3, 4, 5, 4), (4, 3, 5, 4, 3, 3, 2))


def caption_chunks(text: str) -> list[tuple[int, int]]:
    """[(first word, end)] of a line's caption chunks: the ones the planning package cut (one to five words that belong together)."""
    plan = json.loads((OUT / "plan.json").read_text())["variants"][0]["beats"]
    line = next(i for i, b in enumerate(plan) if spoken_text(b["narration_en"]) == text.replace(JOIN, " "))
    if sum(CHUNKS[line]) != len(text.split()):
        raise ValueError(f"line {line + 1}: {len(text.split())} words, {sum(CHUNKS[line])} in its chunks")
    ends = [sum(CHUNKS[line][: k + 1]) for k in range(len(CHUNKS[line]))]
    return list(zip([0, *ends], ends))


def breathe(raw: Path) -> None:
    """MORE: silence let in after a line, where the build has left its gap; everything after it moves along. No word is touched."""

    d = json.loads((raw / "audio-validation.json").read_text())
    for line, more in sorted(MORE.items(), reverse=True):
        at = d["beats"][line - 1]["end"] - 0.02
        for name, cut in (("narration.wav", at), (f"voice_{line:02}.wav", at - d["beats"][line - 1]["start"])):
            tmp = raw / "longer.wav"
            graph = f"[0]atrim=0:{cut:.6f},apad=pad_dur={more}[a];[0]atrim={cut:.6f},asetpts=N/SR/TB[b];[a][b]concat=n=2:v=0:a=1"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw / name), "-filter_complex", graph, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp)], check=True)
            tmp.replace(raw / name)
        for row in (*d["beats"], *d["cues"], *d["silence_gaps"]):
            for k in ("start", "end"):
                if isinstance(row, dict) and row.get(k, 0.0) > at:
                    row[k] = round(row[k] + more, 6)
        d["seconds"] = round(d["seconds"] + more, 3)
    from benchmarks.road_safety import curious_mechanics_audio as cma

    head = [x for x in (raw / "film.ass").read_text().splitlines() if not x.startswith("Dialogue:")]
    rows = [f"Dialogue: 0,{cma.stamp(c['start'])},{cma.stamp(c['end'])},Caption,,0,0,0,,{c['text']}" for c in d["cues"]]
    (raw / "film.ass").write_text("\n".join([*head, *rows]) + "\n")
    (raw / "audio-validation.json").write_text(json.dumps(d, indent=1))


def tighten_words(
    line: int, words: list[dict]
) -> tuple[list[dict], list[tuple[float, float]], float]:
    """The pause cuts of one line (pure: the timeline reads the words' film times from it): the words' new timings, the spans of
    silence cut out (capture seconds) and the time they add up to. Only silence between two words is cut (the middle of the gap)."""
    new_words, cuts, shift = [], [], 0.0
    for j, w in enumerate(words):
        new_words.append(
            dict(w, start=round(w["start"] - shift, 6), end=round(w["end"] - shift, 6))
        )
        if j + 1 < len(words):
            gap = words[j + 1]["start"] - w["end"]
            cap_s = KEEP.get((line, w["text"].strip(".,!?:").lower()), MAX_PAUSE)
            if gap > cap_s:
                a, bb = w["end"] + cap_s / 2, words[j + 1]["start"] - cap_s / 2
                cuts.append((a, bb))
                shift += bb - a
    return new_words, cuts, shift


def _tighten(cap_dir: Path) -> None:
    """Cut the TTS's long pauses inside a line (after a full stop or comma) down to MAX_PAUSE. Only silence between two words is
    removed (the middle of the gap), so every word keeps its own sound; the word timings move with the cut."""
    cap = json.loads((cap_dir / "capture.json").read_text())
    for i, b in enumerate(cap["beats"], 1):
        mp3 = cap_dir / f"beat_{i:02}.mp3"
        new_words, cuts, shift = tighten_words(i, b["words"])
        if cuts:
            edges = [0.0] + [x for ab in cuts for x in ab] + [b["duration"]]
            keep = list(zip(edges[::2], edges[1::2]))
            sel = "+".join(f"between(t,{x:.4f},{y:.4f})" for x, y in keep)
            tmp = mp3.with_suffix(".tmp.mp3")
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(mp3),
                    "-af",
                    f"aselect='{sel}',asetpts=N/SR/TB",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "192k",
                    str(tmp),
                ],
                check=True,
            )
            tmp.replace(mp3)
            b["duration"] = round(b["duration"] - shift, 3)
            b["words"] = new_words
            b["audio_sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
            b["tightened_pauses_s"] = round(shift, 3)
    (cap_dir / "capture.json").write_text(json.dumps(cap, indent=1))


def voice_onset(audio: Path) -> float:
    """Seconds to the first 5 ms frame of the recording louder than ONSET_DB (or 40 dB under its loudest frame, if that is louder)."""
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio), "-ar", "48000", "-ac", "1", "-f", "s16le", "-"],
        check=True,
        capture_output=True,
    ).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float64) / 32768.0
    hop = 240
    m = len(x) // hop
    lv = 10 * np.log10(np.mean(x[: m * hop].reshape(m, hop) ** 2, axis=1) + 1e-12)
    thr = max(ONSET_DB, float(lv.max()) - 40.0)
    return round(int(np.argmax(lv > thr)) * hop / 48000.0, 4)


def onset_words(words: list[dict], onset: float | None) -> list[dict]:
    """The line's words with the first one starting at its sound (pure: the timeline times the words with it too). A short first word
    ("A") can be timed as over before its sound starts: it then ends at the next word's start (or 60 ms after its sound starts)."""
    if onset is None or not words or not (words[0]["start"] < onset < words[0]["end"] + 0.30):
        return list(words)
    end = words[0]["end"]
    if onset >= end:
        end = min(onset + 0.06, words[1]["start"]) if len(words) > 1 else onset + 0.06
        end = max(end, onset + 0.005)
    return [dict(words[0], start=onset, end=round(end, 6))] + list(words[1:])


def spoken_text(text: str) -> str:
    """A line as the captions write it. The script's dashes are breaths for the voice; burned in, a dash stood alone at a row's end or
    start, so the captions have a comma there."""
    return text.replace(" \u2014 ", ", ").replace(" \u2013 ", ", ")


def _joined_capture(dst: Path) -> list[float]:
    """The service can time two words as one ("Same road"); the line's text is joined to match (JOIN, put back as a space in
    the captions after the build), so every caption word keeps the service's own timing."""
    shutil.copytree(OUT / "capture", dst)
    cap = json.loads((dst / "capture.json").read_text())
    for b in cap["beats"]:
        text = spoken_text(b["text"])
        for w in b["words"]:
            if " " in w["text"].strip():
                text = text.replace(w["text"].strip(), w["text"].strip().replace(" ", JOIN), 1)
        b["text"] = text
    (dst / "capture.json").write_text(json.dumps(cap, indent=1))
    _tighten(dst)
    cap = json.loads((dst / "capture.json").read_text())
    onsets = []
    for i, b in enumerate(cap["beats"], 1):
        onsets.append(voice_onset(dst / f"beat_{i:02}.mp3"))
        b["words"] = onset_words(b["words"], onsets[-1])
    (dst / "capture.json").write_text(json.dumps(cap, indent=1))
    return onsets


def main() -> dict:
    from benchmarks.road_safety import curious_mechanics_audio as cma

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        onsets = _joined_capture(Path(tmp) / "capture")
        cma.build(Path(tmp) / "capture", raw, 90, grouper=caption_chunks, trim=True, gap_s=GAP_S)  # (trim: the length is the voice's own)
        for f in (raw / "audio-validation.json", raw / "film.ass"):
            f.write_text(f.read_text().replace(JOIN, " "))
        breathe(raw)
        lead = raw
        for f in lead.glob("voice_*.wav"):
            shutil.copy(f, OUT / f.name)
        shutil.copy(
            lead / "film.ass", OUT / "film.ass"
        )  # (the caption look is applied in assembly)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(lead / "narration.wav"),
                "-af",
                f"apad=pad_dur={TAIL_S}",
                "-ar",
                "48000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(OUT / "narration.wav"),
            ],
            check=True,
        )
        d = json.loads((lead / "audio-validation.json").read_text())
    d["seconds"] = round(d["seconds"] + TAIL_S, 3)
    d["first_word_onsets"] = (
        onsets  # (capture seconds: each line's first word, timed from its sound)
    )
    d["voice_onset_s"] = voice_onset(
        OUT / "narration.wav"
    )  # (film seconds: when the narration's sound starts)
    d["tail_hold_s"], d["gap_s"], d["more_gap_s"] = TAIL_S, GAP_S, {str(k): v for k, v in MORE.items()}
    d["rate"] = json.loads((OUT / "capture/capture.json").read_text())["beats"][0][
        "rate"
    ]  # (the shared builder labels every film "+5%")
    d["narration_sha256"] = hashlib.sha256((OUT / "narration.wav").read_bytes()).hexdigest()
    (OUT / "audio-validation.json").write_text(json.dumps(d, indent=1))
    words = sum(len(b["narration_en"].split()) for b in d["beats"])
    return {
        "seconds": d["seconds"],
        "wpm": round(60 * words / d["seconds"], 1),
        "starts": [round(b["start"], 3) for b in d["beats"]],
        "status": d["status"],
        "voice_onset_s": d["voice_onset_s"],
        "first_word_onsets": onsets,
    }


if __name__ == "__main__":
    print(main())
