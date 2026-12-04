"""EP.50 sound design (pure numpy, deterministic), built like EP.13-EP.49's. The opening (EP.49's teaser) first.
The opening is in slow motion, so its sound is deep and stretched:
- the first frames (v2: the nose is already at the first barrel): the last of the tyres' roar and the engine, slowed;
- then each row of barrels as the nose meets it: the plastic shell's crack, then a heavy rush of sand thrown forward, deeper for
  the heavy back rows; shell pieces clattering on the road;
- stopped: sand still pattering down and hissing, the car's engine ticking, traffic far off;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.sand_barrels import barrels_motion as m
from benchmarks.sand_barrels import barrels_timeline as tl


def _crack(rng) -> np.ndarray:
    k = int(0.9 * SR)
    return _band_noise(k, 900, 6000, rng) * _env(k, 0.002, 0.08) + 0.7 * _band_noise(k, 60, 300, rng) * _env(k, 0.003, 0.25)


def _rush(rng, heavy: float) -> np.ndarray:
    k = int(2.2 * SR)
    lo = _band_noise(k, 40, 400, rng) * _env(k, 0.02, 0.6 + 0.6 * heavy)
    hiss = _band_noise(k, 1500, 9000, rng) * _env(k, 0.03, 0.9)
    return (0.6 + 0.6 * heavy) * lo + 0.5 * hiss


def _clatter(rng, n=8) -> np.ndarray:
    k = int(1.5 * SR)
    out = np.zeros(k)
    for _ in range(n):
        j = int(rng.uniform(0.1, 1.3) * SR)
        kk = int(0.06 * SR)
        seg = _band_noise(kk, 500, 3000, rng) * _env(kk, 0.001, 0.02)
        out[j:j + kk] += 0.5 * seg[: len(out[j:j + kk])]
    return out


def film_at(seg: dict, t: float) -> float:
    fl = seg["flags"]
    if "replay" in fl:
        return seg["t0"] + (t - fl["replay"]) / fl["rate"]
    return (t - tl.SIM0) / tl.SLOW


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5050)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    hit = -tl.SIM0 / tl.SLOW                                       # contact, a few frames in
    pre = np.clip(1.0 - (t_film - hit) / 0.3, 0.0, 1.0)
    roar = _band_noise(n_samples, 60, 700, rng)
    engine = np.sin(2 * np.pi * np.cumsum(np.full(n_samples, 32.0)) / SR)
    bed = db(-17) * pre * roar + db(-24) * pre * engine
    events.append({"film_s": 0.0, "sound": "the last of the tyres' roar and the engine at speed, slowed", "segment": "A1-hit"})
    fx = np.zeros(n_samples)
    rows = len(m.ROWS)
    for s in segs:
        for row, tb in enumerate(m.burst_times()):
            at = film_at(s, tb)
            if not s["t0"] - 0.05 <= at < s["t1"]:
                continue
            heavy = row / (rows - 1)
            _place(fx, at, _crack(rng), db(-8))
            _place(fx, at + 0.02, _rush(rng, heavy), db(-9 + 3 * heavy))
            _place(fx, at + 0.1, _clatter(rng), db(-20))
            events.append({"film_s": round(at, 3), "sound": f"row {row + 1}'s shells crack and their sand rushes forward", "segment": s["label"]})
    last = segs[-1]
    at = max(last["t0"], film_at(last, m.stop()["t"]))
    i0 = int(at * SR)
    if i0 < n_samples:
        k = n_samples - i0
        tt = t_film[i0:]
        fx[i0:] += db(-26) * _band_noise(k, 2000, 9000, rng) * np.exp(-(tt - at) / 1.5) + db(-34) * _band_noise(k, 100, 1500, rng)
        events.append({"film_s": round(at, 3), "sound": "stopped: sand pattering down and hissing, traffic far off", "segment": last["label"]})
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
