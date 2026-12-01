"""EP.43 sound design (pure numpy, deterministic), built like EP.13-EP.42's. For now the opening only (it is EP.42's teaser).
Heard from inside the capsule, as the crews describe it: the air is too thin up here to carry much sound to anyone outside.
- the entry: a low roar of the shock layer through the hull, rising, with the structure's buzzing vibration;
- "hits": the glow flares: a deep surge of the roar, a bang-like jolt as the deceleration bites;
- the heat shield close-up: the roar at its loudest, a crackle of the ablator charring;
- the wake from behind: the roar heard muffled, a long airy rush;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.reentry_shield import reentry_motion as m
from benchmarks.reentry_shield import reentry_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4343)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    hits_at = tl.hits_at()
    glow = np.array([m.glow(t, hits_at) for t in t_film])
    bed = np.zeros(n_samples)
    fx = np.zeros(n_samples)
    events = []
    roar = _band_noise(n_samples, 25, 380, rng)
    buzz = np.sin(2 * np.pi * 47 * t_film + 0.8 * np.sin(2 * np.pi * 6.3 * t_film)) * (0.6 + 0.4 * _band_noise(n_samples, 3, 18, rng))
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        g = glow[i0:i1]
        if s["label"] == "A3-wake":
            bed[i0:i1] += db(-20) * g * roar[i0:i1] + db(-24) * _band_noise(i1 - i0, 400, 2500, rng) * np.linspace(0.4, 1.0, i1 - i0)
            events.append({"film_s": round(s["t0"], 3), "sound": "the roar muffled, a long airy rush", "segment": s["label"]})
            continue
        loud = db(-12) if s["label"] == "A2-shield" else db(-15)
        bed[i0:i1] += loud * g * roar[i0:i1] + db(-24) * g * buzz[i0:i1]
        events.append({"film_s": round(s["t0"], 3), "sound": "the shock layer's roar through the hull, the structure buzzing", "segment": s["label"]})
        if s["label"] == "A2-shield":
            n = i1 - i0
            crackle = np.zeros(n)
            for k in rng.integers(0, n - 2000, 70):
                kk = int(rng.integers(200, 1600))
                crackle[k:k + kk] += _band_noise(kk, 1500, 9000, rng) * _env(kk, 0.0005, 0.01) * rng.uniform(0.3, 1.0)
            fx[i0:i1] += db(-22) * crackle
            events.append({"film_s": round(s["t0"], 3), "sound": "the ablator's crackle as it chars", "segment": s["label"]})
    kb = int(1.6 * SR)
    surge = _band_noise(kb, 20, 260, rng) * _env(kb, 0.03, 0.7) + 0.5 * _band_noise(kb, 300, 2000, rng) * _env(kb, 0.01, 0.25)
    _place(fx, hits_at, surge, db(-8))
    events.append({"film_s": round(hits_at, 3), "sound": "the glow flares: a deep surge, a jolt", "segment": "A1-entry"})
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
    out = bed + fx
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
