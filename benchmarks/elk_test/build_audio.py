"""EP.52 narration: Andrew's capture (examples/episodes/ep52-audio/capture, recorded on a runner by andrew-narration.yml) built into the
film's narration: the TTS's own silences trimmed, GAP_S between lines, 0.4 s of the scene's own sound before the first word
(lead_in.py), and TAIL_S of silence at the end so the last shot can land.

  python3 -m benchmarks.elk_test.build_audio"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from benchmarks.moose import lead_in
from benchmarks.road_safety import curious_mechanics_audio as cma

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep52-audio"
GAP_S = 0.1
TAIL_S = 0.9


JOIN = "~"


def _joined_capture(dst: Path) -> None:
    """The service times "In 1997" and "40 miles" as one word each; the line's text is joined to match (JOIN, put back as a space in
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


def main() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        _joined_capture(Path(tmp) / "capture")
        cma.build(Path(tmp) / "capture", raw, 60, trim=True, gap_s=GAP_S)
        for f in (raw / "audio-validation.json", raw / "film.ass"):
            f.write_text(f.read_text().replace(JOIN, " "))
        lead_in.shift(raw, Path(tmp) / "lead")
        lead = Path(tmp) / "lead"
        for f in lead.glob("voice_*.wav"):
            shutil.copy(f, OUT / f.name)
        shutil.copy(lead / "film.ass", OUT / "film.ass")              # (the caption look is applied in assembly)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(lead / "narration.wav"), "-af", f"apad=pad_dur={TAIL_S}",
                        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(OUT / "narration.wav")], check=True)
        d = json.loads((lead / "audio-validation.json").read_text())
    d["seconds"] = round(d["seconds"] + TAIL_S, 3)
    d["tail_hold_s"] = TAIL_S
    d["narration_sha256"] = hashlib.sha256((OUT / "narration.wav").read_bytes()).hexdigest()
    (OUT / "audio-validation.json").write_text(json.dumps(d, indent=1))
    words = sum(len(b["narration_en"].split()) for b in d["beats"])
    return {"seconds": d["seconds"], "wpm": round(60 * words / d["seconds"], 1), "starts": [round(b["start"], 3) for b in d["beats"]],
            "status": d["status"]}


if __name__ == "__main__":
    print(main())
