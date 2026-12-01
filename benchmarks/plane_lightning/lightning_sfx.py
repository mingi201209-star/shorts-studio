"""EP.41 sound design (pure numpy, deterministic), built like EP.13-EP.40's. For now the opening only (it is EP.40's teaser):
- cruise: the cabin-side rush of air and the engines' steady hum, rain drumming on the skin;
- the strike: a sharp crack on each return stroke and a long rolling thunder;
- the slow-motion replay at the nose: the crack stretched into a deep sizzling boom, the sparks' crackle;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4141)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        scale = s["time_scale"]
        bed[i0:i1] += db(-16) * _band_noise(n, 80, 1800, rng) + db(-22) * np.sin(2 * np.pi * 96 * seg_t) + db(-24) * _band_noise(n, 3000, 11000, rng)
        events.append({"film_s": round(s["t0"], 3), "sound": "cruise in a storm: air rushing, engines humming, rain drumming", "segment": s["label"]})
        for st in m.STROKES:
            if s["sim0"] <= st < s["sim1"]:
                at = s["t0"] + (st - s["sim0"]) / scale
                if s["label"] == "A1-storm":
                    k = int(0.25 * SR)
                    _place(hits, at, _band_noise(k, 200, 9000, rng) * _env(k, 0.0005, 0.04), db(-6 if st == 0 else -12))
                else:
                    k = int(1.2 * SR)
                    boom = _band_noise(k, 30, 900, rng) * _env(k, 0.01, 0.4) + 0.5 * _band_noise(k, 2000, 8000, rng) * _env(k, 0.005, 0.15)
                    _place(hits, at, boom, db(-9 if st == 0 else -14))
                events.append({"film_s": round(at, 3), "sound": "a return stroke's crack" if s["label"] == "A1-storm" else "the stroke, slowed: a deep sizzling boom", "segment": s["label"]})
        if s["label"] == "A1-storm":
            at = s["t0"] + (0.0 - s["sim0"]) / scale + 0.15
            k = int(2.6 * SR)
            thunder = _band_noise(k, 25, 400, rng) * _env(k, 0.08, 1.1) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * np.arange(k) / SR))
            _place(hits, at, thunder, db(-8))
            events.append({"film_s": round(at, 3), "sound": "thunder rolling away", "segment": s["label"]})
        else:
            bed[i0:i1] += db(-24) * _band_noise(n, 3000, 10000, rng) * (np.random.default_rng(4).random(n) > 0.97)
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    out = bed + hits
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))
