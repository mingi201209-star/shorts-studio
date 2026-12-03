"""EP.44 sound design (pure numpy, deterministic), built like EP.13-EP.43's. For now the opening only (it is EP.43's teaser).
Heard from a few hundred metres off the pad, where the press site's microphones sit:
- before T-0: the four core engines' steady roar, the hiss of the water pouring onto the deck;
- "hits": the boosters light: a deep crack and a wall of crackling roar (the rocket's sound arrives as a physical punch);
- the deck: the roar at its loudest, the water and the steam's rush;
- the climb: the crackle of the boosters' exhaust, the roar rolling over;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_timeline as tl


def _crackle(n: int, rng, density: int, lo=900, hi=7000) -> np.ndarray:
    """Solid-rocket crackle: short sharp bursts at random, the sound that sets a big launch apart."""
    out = np.zeros(n)
    for k in rng.integers(0, max(1, n - 3000), density):
        kk = int(rng.integers(150, 1400))
        out[k:k + kk] += _band_noise(kk, lo, hi, rng) * _env(kk, 0.0003, 0.008) * rng.uniform(0.3, 1.0)
    return out


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4444)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    t_sim = t_film - tl.hits_at()
    flame = np.array([m.flame(t) for t in t_sim])
    srb = np.clip((flame - 0.3) / 0.7, 0.0, 1.0)
    events = []
    rumble = _band_noise(n_samples, 18, 200, rng)
    roar = _band_noise(n_samples, 60, 1800, rng)
    hiss = _band_noise(n_samples, 2500, 9000, rng)
    bed = db(-15) * (0.5 + 1.2 * srb) * rumble + db(-20) * (0.4 + srb) * roar + db(-30) * hiss
    events.append({"film_s": 0.0, "sound": "the core engines' roar, the water's hiss on the deck", "segment": "A1-liftoff"})
    fx = np.zeros(n_samples)
    fx += db(-22) * srb * _crackle(n_samples, rng, int(14 * n_samples / SR * 10))
    kb = int(2.2 * SR)
    crack = _band_noise(kb, 15, 180, rng) * _env(kb, 0.004, 0.9) + 0.8 * _band_noise(kb, 200, 3000, rng) * _env(kb, 0.002, 0.25)
    _place(fx, tl.hits_at(), crack, db(-5))
    events.append({"film_s": round(tl.hits_at(), 3), "sound": "the boosters light: a deep crack, a wall of crackling roar", "segment": "A1-liftoff"})
    for s in segs[1:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        if s["label"] == "A2-deck":
            bed[i0:i1] *= 1.25
            fx[i0:i1] += db(-24) * _band_noise(i1 - i0, 800, 6000, rng) * np.linspace(1.0, 0.7, i1 - i0)
            events.append({"film_s": round(s["t0"], 3), "sound": "the deck: the roar at its loudest, the water and steam rushing", "segment": s["label"]})
        else:
            fx[i0:i1] += db(-20) * _crackle(i1 - i0, rng, 160)
            events.append({"film_s": round(s["t0"], 3), "sound": "the climb: the boosters' crackle, the roar rolling over", "segment": s["label"]})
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))
