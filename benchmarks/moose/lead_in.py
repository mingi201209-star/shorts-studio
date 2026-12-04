"""EP.50: the narration starts 0.4 s in (the owner's question, 2026-12-04: is it the voice? The first 0.4 s is the crash's own sound,
then Bumper speaks). Shifts a built narration (curious_mechanics_audio.build output) by LEAD_S: the wav padded with silence at the
front, every beat, cue and caption moved later, the total and the hash updated.

  python3 -m benchmarks.moose.lead_in SRC_DIR OUT_DIR"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

LEAD_S = 0.4


def _ts(s: str) -> float:
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def _fmt(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def shift(src: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for f in src.glob("voice_*.wav"):
        shutil.copy(f, out / f.name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src / "narration.wav"), "-af", f"adelay={int(LEAD_S * 1000)}:all=1",
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out / "narration.wav")], check=True)
    d = json.loads((src / "audio-validation.json").read_text())
    for b in d["beats"]:
        b["start"] = round(b["start"] + LEAD_S, 6)
        b["end"] = round(b["end"] + LEAD_S, 6)
    for c in d["cues"]:
        c["start"] = round(c["start"] + LEAD_S, 6)
        c["end"] = round(c["end"] + LEAD_S, 6)
    d["seconds"] = round(d["seconds"] + LEAD_S, 3)
    d["lead_in_s"] = LEAD_S
    d["narration_sha256"] = hashlib.sha256((out / "narration.wav").read_bytes()).hexdigest()
    (out / "audio-validation.json").write_text(json.dumps(d, indent=1))
    ass = (src / "film.ass").read_text()
    ass = re.sub(r"^(Dialogue: \d+,)([\d:.]+),([\d:.]+),",
                 lambda m: f"{m.group(1)}{_fmt(_ts(m.group(2)) + LEAD_S)},{_fmt(_ts(m.group(3)) + LEAD_S)},", ass, flags=re.M)
    (out / "film.ass").write_text(ass)
    return {"seconds": d["seconds"], "starts": [b["start"] for b in d["beats"]]}


if __name__ == "__main__":
    print(shift(Path(sys.argv[1]), Path(sys.argv[2])))
