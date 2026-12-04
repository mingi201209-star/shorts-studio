"""EP.50 sound design (pure numpy, deterministic), built like EP.13-EP.50's. The opening (EP.49's teaser) first.
The opening is in deep slow motion, so its sound is deep and stretched, and it alone carries the first 0.4 s (the voice comes in
after it):
- frame 0: the bumper hitting the legs: a heavy low thud with a crack, slowed; the tyres' roar and the engine at speed under it;
- the body coming over the hood: hooves scraping, the hood's sheet metal booming as the body's weight comes on;
- the body meeting the windscreen: a deep slam and the laminated glass crunching (it cracks, it stays in);
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.moose import moose_motion as m
from benchmarks.moose import moose_timeline as tl


def _thud(rng, k_s=1.6) -> np.ndarray:
    k = int(k_s * SR)
    tt = np.arange(k) / SR
    body = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt / 0.15)) / SR) * _env(k, 0.004, 0.55)
    return 0.9 * body + 0.6 * _band_noise(k, 40, 400, rng) * _env(k, 0.003, 0.35) + 0.35 * _band_noise(k, 1200, 5000, rng) * _env(k, 0.002, 0.06)


def _crunch(rng) -> np.ndarray:
    k = int(1.8 * SR)
    out = _band_noise(k, 2000, 9000, rng) * _env(k, 0.01, 0.5)
    for _ in range(40):
        j = int(rng.uniform(0.0, 1.4) * SR)
        kk = int(0.02 * SR)
        out[j:j + kk] += 0.8 * _band_noise(kk, 3000, 10000, rng)[: len(out[j:j + kk])] * _env(kk, 0.0005, 0.006)
    return out


def film_at(seg: dict, t: float) -> float:
    fl = seg["flags"]
    if "replay" in fl:
        return seg["t0"] + (t - fl["replay"]) / fl["rate"]
    return (t - tl.SIM0) / tl.SLOW


def _hits(seg) -> list:
    return [(0.0, "legs"), (0.0 + 0.28 / m.V0, "far legs"), (m.summary()["first_glass_t"], "windscreen")]


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5050)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    roar = _band_noise(n_samples, 50, 600, rng)
    engine = np.sin(2 * np.pi * np.cumsum(np.full(n_samples, 26.0)) / SR)
    fade = np.clip(1.0 - t_film / 5.0, 0.2, 1.0)
    bed = (db(-20) * roar + db(-27) * engine) * fade
    events.append({"film_s": 0.0, "sound": "the tyres' roar and the engine at speed, slowed", "segment": "A1-hit"})
    fx = np.zeros(n_samples)
    for s in segs:
        for tb, what in _hits(s):
            at = film_at(s, tb)
            if not s["t0"] - 0.05 <= at < s["t1"]:
                continue
            at = max(at, s["t0"])
            if what == "windscreen":
                _place(fx, at, _thud(rng, 2.2), db(-4))
                _place(fx, at + 0.05, _crunch(rng), db(-12))
                events.append({"film_s": round(at, 3), "sound": "the body slams the windscreen; the laminated glass crunches", "segment": s["label"]})
            else:
                _place(fx, at, _thud(rng), db(-6 if what == "legs" else -10))
                events.append({"film_s": round(at, 3), "sound": f"the bumper hits the {what}: a heavy low thud and a crack", "segment": s["label"]})
        if s["label"] == "A1-hit":
            at = film_at(s, 0.03)
            k = int(1.5 * SR)
            _place(fx, at, _band_noise(k, 80, 600, rng) * _env(k, 0.2, 0.7), db(-16))
            events.append({"film_s": round(at, 3), "sound": "the hood's sheet metal booming as the body's weight comes on", "segment": s["label"]})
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
