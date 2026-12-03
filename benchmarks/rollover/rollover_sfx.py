"""EP.49 sound design (pure numpy, deterministic), built like EP.13-EP.48's. For now the opening only (it is EP.48's teaser).
The opening is in slow motion, so its sound is deep and stretched:
- before the trip: the tyres sliding sideways on asphalt (a low, slowed screech), the engine revving out;
- "rolls": the wheels digging into the shoulder (a thick thud), then each time a face of the car comes down: a heavy body slam, earth
  and grass torn, the side windows bursting on the first, metal scraping;
- the car at rest on its roof: a wheel still turning (a slow squeak and tick), dust settling, a field's birds and wind;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.rollover import rollover_timeline as tl


def _hit(rng) -> np.ndarray:
    k = int(2.4 * SR)
    boom = _band_noise(k, 18, 170, rng) * _env(k, 0.004, 1.0)
    crunch = _band_noise(k, 250, 3500, rng) * _env(k, 0.003, 0.45)
    return boom + 0.8 * crunch


def _glass(rng, n_bits=40) -> np.ndarray:
    k = int(1.8 * SR)
    out = _band_noise(k, 3000, 11000, rng) * _env(k, 0.001, 0.12)
    for _ in range(n_bits):
        j = int(rng.uniform(0.05, 1.6) * SR)
        kk = int(0.04 * SR)
        f = rng.uniform(2500, 7000)
        out[j:j + kk] += 0.3 * np.sin(2 * np.pi * f * np.arange(kk) / SR) * _env(kk, 0.0005, 0.015)[: len(out[j:j + kk])]
    return out


def _ring(f0=320.0) -> np.ndarray:
    k = int(1.2 * SR)
    t = np.arange(k) / SR
    return (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f0 * t)) * np.exp(-t / 0.35)


def _slam(rng) -> np.ndarray:
    k = int(1.6 * SR)
    return _band_noise(k, 25, 220, rng) * _env(k, 0.003, 0.5) + 0.6 * _band_noise(k, 400, 3000, rng) * _env(k, 0.002, 0.2)


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    from benchmarks.rollover import render_times as rt
    rng = np.random.default_rng(4949)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    trip = tl.hits_at()
    pre = np.clip(1.0 - (t_film - trip) / 0.25, 0.0, 1.0)
    screech = _band_noise(n_samples, 300, 1400, rng) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * t_film))
    engine = np.sin(2 * np.pi * np.cumsum(36.0 + 5.0 * np.clip(t_film / 1.2, 0, 1)) / SR)
    bed = db(-19) * pre * screech + db(-24) * pre * engine
    events.append({"film_s": 0.0, "sound": "tyres sliding sideways on asphalt, the engine revving out, slowed", "segment": "A1-trip"})
    fx = np.zeros(n_samples)
    for s in segs:
        fl = s["flags"]
        for te, kind in rt.impacts():
            at = s["t0"] + ((te - fl["replay"]) / fl["rate"] if "replay" in fl else (te / tl.SLOW + trip))
            if not s["t0"] - 0.05 <= at < s["t1"]:
                continue
            if kind == "trip":
                _place(fx, at, _slam(rng), db(-6))
                what = "the wheels dig into the shoulder: a thick thud"
            else:
                _place(fx, at, _hit(rng), db(-4 if kind == "roof" else -6))
                _place(fx, at + 0.02, _band_noise(int(0.6 * SR), 600, 5000, rng) * _env(int(0.6 * SR), 0.01, 0.2), db(-18))
                what = f"the car comes down on its {kind}: a heavy slam, turf torn, metal scraping"
            if kind in ("side", "roof") and te < 0.6:
                _place(fx, at + 0.03, _glass(rng, 40), db(-11))
                what += ", glass bursting"
            events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})
    last = segs[-1]
    rest = last["t0"] + (3.0 - last["flags"]["replay"]) / last["flags"]["rate"]
    i0 = int(min(rest, last["t1"]) * SR)
    if i0 < n_samples:
        tt = t_film[i0:]
        fx[i0:] += db(-30) * np.sin(2 * np.pi * 1400 * tt) * (np.sin(2 * np.pi * 1.5 * tt) > 0.95) + db(-32) * _band_noise(n_samples - i0, 200, 3000, rng)
        events.append({"film_s": round(rest, 3), "sound": "at rest on its roof: a wheel still turning, dust settling, wind", "segment": last["label"]})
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


