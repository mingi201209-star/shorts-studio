"""EP.51 sound design (pure numpy, deterministic), built like EP.50's. The opening (EP.50's teaser) first. The opening is in deep
slow motion, so its sound is deep and stretched, and it alone carries the first 0.4 s (the voice comes in after it):
- frame 0: the corner meeting the trunk: a heavy low crunch of sheet metal and plastic, slowed; the tyres' roar under it;
- the trunk reaching the wheel: a deeper, harder bang, the wheel and its arm shoved back, metal tearing;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.moose.moose_sfx import _crunch, _thud
from benchmarks.small_overlap import overlap_motion as m
from benchmarks.small_overlap import overlap_timeline as tl


def _tear(rng, k_s=1.4) -> np.ndarray:
    k = int(k_s * SR)
    tt = np.arange(k) / SR
    squeal = np.sin(2 * np.pi * np.cumsum(420 + 160 * np.sin(2 * np.pi * 2.3 * tt)) / SR)
    return (0.4 * squeal + 0.7 * _band_noise(k, 300, 3000, rng)) * _env(k, 0.02, 0.6)


def film_at(seg: dict, t: float) -> float:
    fl = seg["flags"]
    if "replay" in fl:
        return seg["t0"] + (t - fl["replay"]) / fl["rate"]
    return (t - tl.SIM0) / tl.SLOW


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5151)
    segs = tl.segments()
    t_film = np.arange(n_samples) / SR
    events = []
    roar = _band_noise(n_samples, 50, 600, rng)
    bed = db(-22) * roar * np.clip(1.0 - t_film / 6.0, 0.25, 1.0)
    events.append({"film_s": 0.0, "sound": "the tyres' roar, slowed", "segment": "A1-corner"})
    fx = np.zeros(n_samples)
    wheel_t = m.summary("old")["wheel_t"]
    for s in segs:
        if s["label"] == "A1-corner":
            _place(fx, 0.0, _thud(rng, 2.0), db(-5))
            _place(fx, 0.02, _crunch(rng), db(-14))
            events.append({"film_s": 0.0, "sound": "the corner meets the trunk: a heavy low crunch", "segment": s["label"]})
        at = film_at(s, wheel_t)
        if s["t0"] <= at < s["t1"]:
            _place(fx, at, _thud(rng, 2.4), db(-3))
            _place(fx, at + 0.05, _tear(rng), db(-14))
            events.append({"film_s": round(at, 3), "sound": "the trunk reaches the wheel: a hard bang, metal tearing", "segment": s["label"]})
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    out = bed + fx + db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    peak = np.max(np.abs(out)) + 1e-9
    if peak > db(-3):
        out *= db(-3) / peak
    return out, events


def build_opening(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(round(tl.opening_end() * SR))
    fx, events = render_opening(n)
    write_wav(out_dir / "sfx.wav", fx)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    return {"seconds": round(n / SR, 3), "events": len(events)}
