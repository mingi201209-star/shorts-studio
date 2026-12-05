"""EP.52 sound design (pure numpy, deterministic). Every sound is read from the model at the shot's own clock (slow motion stretches
it): the tyres' roar while the car moves; the tyres squealing as hard as the car is turning (from 0.6 g); the car landing on its side
(a heavy thud and crunch) and scraping along the road on it; the fixed car's outside front brake buzzing while the computer brakes it;
for the computer's shot a soft blip as each brake's line lights; the body coming down for "lowered it"; the channel's reveal sting
on the reveal and its low pulse and drone under it all. Frame 0 carries the first 0.4 s alone: the tyres squealing on two wheels."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.elk_test import elk_motion as m
from benchmarks.elk_test import elk_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import (
    SR,
    _band_noise,
    _env,
    _place,
    db,
    limit,
    lufs,
    read_wav,
    write_wav,
)
from benchmarks.moose.moose_sfx import _crunch, _thud
from benchmarks.signature_sting import RISE_S, reveal_sting


def _series(car: str) -> dict:
    rows, _ = m.simulate(car)
    return {k: np.array([float(r[k]) for r in rows]) for k in ("t", "ay_g", "speed", "esp_n", "theta", "on_side")}


def _squeal(n: int, rng, base: float = 900.0) -> np.ndarray:
    tt = np.arange(n) / SR
    wob = np.sin(2 * np.pi * np.cumsum(base + 140 * np.sin(2 * np.pi * 3.1 * tt) + 60 * rng.standard_normal(n).cumsum() / np.sqrt(n)) / SR)
    return 0.55 * wob + 0.45 * _band_noise(n, 1200, 4200, rng)


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5252)
    t_film = np.arange(n_samples) / SR
    bed = db(-36) * _band_noise(n_samples, 150, 3000, rng)
    fx = np.zeros(n_samples)
    events = []

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})
    series = {c: _series(c) for c in m.CARS if c in ("1997", "fixed")}
    side_t = m.summary("1997")["on_side_t"]
    for s in tl.segments():
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        sim = np.minimum(m.T_END - 0.01, sc["sim0"] + sc["rate"] * (tt - s["t0"]))
        se = series[sc["car"]]
        ay = np.abs(np.interp(sim, se["t"], se["ay_g"]))
        speed = np.interp(sim, se["t"], se["speed"])
        theta = np.abs(np.interp(sim, se["t"], se["theta"]))
        on_side = np.interp(sim, se["t"], se["on_side"]) > 0.5
        esp = np.interp(sim, se["t"], se["esp_n"])
        slow = 1.0 if sc["rate"] >= 0.9 else 0.7                 # slow motion: the sound runs deeper
        if sc["rate"] > 0 and not sc.get("row"):
            roll = np.clip(speed / m.V0, 0.0, 1.0) * (~on_side)
            fx[i0:i1] += db(-24) * roll * _band_noise(n, 50, int(500 * slow), rng)
            sq = np.clip((ay - 0.6) / 0.4, 0.0, 1.0) * (theta < math.radians(50)) * (~on_side)
            if sq.max() > 0.05:
                fx[i0:i1] += db(-17) * sq * _squeal(n, rng, 900 * slow)
                ev(tt[int(np.argmax(sq > 0.05))], "the tyres squealing as hard as the car turns", s)
            scrape = on_side * np.clip(speed / 6.0, 0.0, 1.0)
            if scrape.max() > 0.05:
                fx[i0:i1] += db(-20) * scrape * _band_noise(n, int(700 * slow), int(5200 * slow), rng)
                ev(tt[int(np.argmax(scrape > 0.05))], "the car scraping along the road on its side", s)
            if sc["sim0"] < side_t and sc["car"] == "1997":
                at = s["t0"] + (side_t - sc["sim0"]) / sc["rate"]
                if s["t0"] <= at < s["t1"]:
                    _place(fx, at, _thud(rng, 2.2 if slow < 1 else 1.4), db(-3))
                    _place(fx, at + 0.02, _crunch(rng), db(-11))
                    ev(at, "the car lands on its side: a heavy thud and crunch", s)
            buzz = np.clip(esp / m.ESP_MAX, 0.0, 1.0)
            if buzz.max() > 0.1:
                chop = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14.0 * (tt - s["t0"])))
                fx[i0:i1] += db(-19) * buzz * chop * _band_noise(n, 90, 900, rng)
                ev(tt[int(np.argmax(buzz > 0.1))], "the outside front brake buzzing as the computer brakes it", s)
        if sc.get("esp"):
            for k in range(4):
                at = s["t0"] + k * (s["t1"] - s["t0"]) / 4.0
                kn = int(0.12 * SR)
                blip = np.sin(2 * np.pi * (1300 + 180 * k) * np.arange(kn) / SR) * _env(kn, 0.004, 0.08)
                _place(fx, at + 0.02, blip, db(-20))
            ev(s["t0"], "a soft blip as each brake's line lights", s)
        if sc.get("lower"):
            kn = int(0.9 * SR)
            sweep = _band_noise(kn, 60, 400, rng) * _env(kn, 0.1, 0.5)
            _place(fx, s["t0"] + 0.15 * (s["t1"] - s["t0"]), sweep, db(-18))
            ev(s["t0"], "the body coming down", s)
        if s["t0"] == 0.0:
            ev(0.0, "frame 0: the tyres squealing on two wheels (alone for the first 0.4 s)", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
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
    return bed + fx, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -6.0, target_lufs: float = -15.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    fx, events = render(n)
    peak = np.max(np.abs(fx)) + 1e-9
    if peak > db(-3):
        fx *= db(-3) / peak
    mix = limit(narr + db(sfx_gain_db) * fx)
    write_wav(out_dir / "mix.wav", mix)
    for _ in range(3):
        i_lufs, _tp = lufs(out_dir / "mix.wav")
        if abs(i_lufs - target_lufs) < 0.3:
            break
        mix = limit(mix * db(target_lufs - i_lufs), ceiling_db=-2.0)
        write_wav(out_dir / "mix.wav", mix)
    i_lufs, tp = lufs(out_dir / "mix.wav")
    write_wav(out_dir / "sfx.wav", fx)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    worst = 99.0
    for b in tl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1])
    print(build(tl.AUDIO_DIR / "narration.wav", out, tl.frame_count() / tl.FPS))
    print("\n".join(f"{e['film_s']:6.2f} {e['segment']:14s} {e['sound']}" for e in json.loads((out / "sfx-events.json").read_text())))
