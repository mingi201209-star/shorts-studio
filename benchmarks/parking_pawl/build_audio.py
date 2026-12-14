"""EP.65 narration: Andrew's capture (examples/episodes/ep65-audio/capture, recorded on a runner by andrew-narration.yml) built into the
film's narration: the TTS's own silences trimmed, GAP_S between lines, the first word at once (hook rule 4: no lead-in), and TAIL_S at
the end, where the last shot runs into the first frame (the loop).

Edited like a person would: the pauses inside a line are cut down to MAX_PAUSE, except the beats an editor would leave in on purpose
(KEEP: the beat before "And it was in Park." and the one after "But only in that order.").

  python3 -m benchmarks.parking_pawl.build_audio"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep65-audio"
GAP_S = 0.08                           # (10 lines: at 0.14 s the silence between lines (about 0.47 s each, the voice fades) failed the 5 s check)
TAIL_S = 0.8                           # (about 55 s in all, as EP.64: the owner's longer Short, under the 60 s gate)


JOIN = "~"
MAX_PAUSE = 0.16                      # a pause inside a line longer than this is cut down to it (EP.64 cut to 0.14 for 11 lines;
                                      # these 10 keep a little more of the punctuation's breath)
KEEP = {(1, "one"): 0.30, (8, "order"): 0.30}   # (line, the word before the pause): the pause kept, as a deliberate beat


def tighten_words(line: int, words: list[dict]) -> tuple[list[dict], list[tuple[float, float]], float]:
    """The pause cuts of one line (pure: the timeline reads the words' film times from it): the words' new timings, the spans of
    silence cut out (capture seconds) and the time they add up to. Only silence between two words is cut (the middle of the gap)."""
    new_words, cuts, shift = [], [], 0.0
    for j, w in enumerate(words):
        new_words.append(dict(w, start=round(w["start"] - shift, 6), end=round(w["end"] - shift, 6)))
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
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af", f"aselect='{sel}',asetpts=N/SR/TB",
                            "-c:a", "libmp3lame", "-b:a", "192k", str(tmp)], check=True)
            tmp.replace(mp3)
            b["duration"] = round(b["duration"] - shift, 3)
            b["words"] = new_words
            b["audio_sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
            b["tightened_pauses_s"] = round(shift, 3)
    (cap_dir / "capture.json").write_text(json.dumps(cap, indent=1))


def _joined_capture(dst: Path) -> None:
    """The service can time two words as one ("Same road"); the line's text is joined to match (JOIN, put back as a space in
    the captions after the build), so every caption word keeps the service's own timing."""
    shutil.copytree(OUT / "capture", dst)
    cap = json.loads((dst / "capture.json").read_text())
    for b in cap["beats"]:
        text = b["text"]
        for w in b["words"]:
            if " " in w["text"].strip():
                text = text.replace(w["text"].strip(), w["text"].strip().replace(" ", JOIN), 1)
        b["text"] = text
    (dst / "capture.json").write_text(json.dumps(cap, indent=1))
    _tighten(dst)


def main() -> dict:
    from benchmarks.road_safety import curious_mechanics_audio as cma
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        _joined_capture(Path(tmp) / "capture")
        cma.build(Path(tmp) / "capture", raw, 60, trim=True, gap_s=GAP_S)
        for f in (raw / "audio-validation.json", raw / "film.ass"):
            f.write_text(f.read_text().replace(JOIN, " "))
        lead = raw
        for f in lead.glob("voice_*.wav"):
            shutil.copy(f, OUT / f.name)
        shutil.copy(lead / "film.ass", OUT / "film.ass")              # (the caption look is applied in assembly)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(lead / "narration.wav"), "-af", f"apad=pad_dur={TAIL_S}",
                        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(OUT / "narration.wav")], check=True)
        d = json.loads((lead / "audio-validation.json").read_text())
    d["seconds"] = round(d["seconds"] + TAIL_S, 3)
    d["tail_hold_s"] = TAIL_S
    d["rate"] = json.loads((OUT / "capture/capture.json").read_text())["beats"][0]["rate"]   # (the shared builder labels every film "+5%")
    d["narration_sha256"] = hashlib.sha256((OUT / "narration.wav").read_bytes()).hexdigest()
    (OUT / "audio-validation.json").write_text(json.dumps(d, indent=1))
    words = sum(len(b["narration_en"].split()) for b in d["beats"])
    return {"seconds": d["seconds"], "wpm": round(60 * words / d["seconds"], 1), "starts": [round(b["start"], 3) for b in d["beats"]],
            "status": d["status"]}


if __name__ == "__main__":
    print(main())
