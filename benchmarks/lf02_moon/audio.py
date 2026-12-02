"""Long-form 2 narration track: every recorded line placed at its film time (timeline.lines), one 48 kHz mono wav, and the .srt.
Usage: python3 -m benchmarks.lf02_moon.audio OUT_DIR"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from benchmarks.lf02_moon import timeline as tl

SR = 48_000


def decode(mp3: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _ts(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def srt(lines: list[dict]) -> str:
    """One cue per line, split into two-line-friendly halves when long (over 12 words)."""
    cues = []
    for ln in lines:
        w = ln["words"]
        groups = [w] if len(w) <= 12 else [w[:len(w) // 2], w[len(w) // 2:]]
        for g in groups:
            cues.append((g[0]["start"], g[-1]["end"] + 0.25, " ".join(x["text"] for x in g)))
    return "\n".join(f"{i + 1}\n{_ts(a)} --> {_ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues))


def build(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    n = int(round(tl.total_seconds() * SR))
    track = np.zeros(n, dtype=np.float32)
    for ln in tl.lines():
        a = decode(ln["mp3"])
        i0 = int(round(ln["t_audio"] * SR))
        if i0 < 0:
            a, i0 = a[-i0:], 0
        track[i0:i0 + len(a)] += a[:n - i0]
    peak = float(np.max(np.abs(track)))
    track *= 0.89 / peak
    import wave
    with wave.open(str(out / "narration.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())
    (out / "lf02.srt").write_text(srt(tl.lines()))
    info = {"seconds": tl.total_seconds(), "lines": len(tl.lines()), "narration_sha256": hashlib.sha256((out / "narration.wav").read_bytes()).hexdigest()}
    (out / "narration.json").write_text(json.dumps({**info, "lines": tl.lines()}, indent=1))
    return info


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1])), indent=1))
