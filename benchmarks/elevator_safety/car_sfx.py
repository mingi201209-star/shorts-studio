"""EP.37 sound design (pure numpy, deterministic), built like EP.13-EP.36's. For now the opening only (it is EP.36's teaser):
- the broken hoist rope ends whipping and twanging above the car;
- the safety gear's wedges grinding down the guide rails, sparks crackling, both following the car's speed (pitched down with the
  slow motion);
- the car brought to a stop with a heavy steel clunk, then the frame creaking and cooling ticks;
- the channel's low pulse and drone under it all.
The rest of the film's sound is added with the rest of the film, without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.elevator_safety import car_motion as m
from benchmarks.elevator_safety import car_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, pitch_of, write_wav


def twang(rng, p=1.0):
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * p * (1.0 - 0.25 * t) * t) * np.exp(-t / d) for f, a, d in ((95, 0.9, 0.3), (260, 0.5, 0.18), (700, 0.3, 0.08)))
    return 0.7 * ring + 0.6 * _band_noise(n, 1200 * p, 7000 * p + 400, rng) * _env(n, 0.0005, 0.02)


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(3737)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    rows = m.fall()
    ts = np.array([r[0] for r in rows])
    vs = np.array([r[2] for r in rows])
    grip_t = next(r[0] for r in rows if r[4] == "grip")
    for s in segs:
        i0, i1 = int(s["t0"] * SR), int(min(s["t1"] * SR, n_samples))
        if i1 <= i0:
            continue
        seg_t = t_film[i0:i1]
        scale = (s["sim1"] - s["sim0"]) / (s["t1"] - s["t0"])
        p = pitch_of(abs(scale))
        sim = s["sim0"] + (seg_t - s["t0"]) * scale
        v = np.interp(sim, ts, vs, right=0.0)
        grip = ((sim >= grip_t) & (v > 0)).astype(float)
        u = np.clip(v / 3.2, 0, 1)
        grind = _band_noise(i1 - i0, 500 * p + 80, 5500 * p + 400, rng) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * seg_t)))
        crackle = _band_noise(i1 - i0, 2500, 10000, rng) * (rng.random(i1 - i0) < 0.015)
        bed[i0:i1] += grip * np.sqrt(u) * (db(-15) * grind + db(-19) * crackle * 6)
        air = _band_noise(i1 - i0, 120 * p + 40, 1500 * p + 200, rng)
        bed[i0:i1] += db(-24) * u * air
        if grip.any():
            events.append({"film_s": round(s["t0"], 3), "sound": "the wedges grind down the guide rails, sparks crackle", "segment": s["label"]})
        if s["label"] == "A1-caught":
            for k, at in enumerate((0.0, 0.35, 0.8)):
                _place(hits, at, twang(rng, max(p, 0.5) * (1.0 + 0.1 * k)), db(-14 - 3 * k))
            events.append({"film_s": 0.0, "sound": "the broken rope ends whip and twang", "segment": s["label"]})
            at = s["t0"] + (m.stop_time() - s["sim0"]) / scale
            if at < s["t1"]:
                _place(hits, at, impact(0.55, rng, heavy=1.8), db(-10))
                events.append({"film_s": round(at, 3), "sound": "the car stops with a heavy clunk", "segment": s["label"]})
        else:
            for k in range(5):
                _place(hits, s["t0"] + 0.1 + 0.17 * k, _band_noise(int(0.04 * SR), 3000, 9000, rng) * _env(int(0.04 * SR), 0.001, 0.01), db(-28))
            events.append({"film_s": round(s["t0"], 3), "sound": "the frame creaks, metal ticks as it cools", "segment": s["label"]})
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
    n = int(round(tl.opening_seconds() * SR))
    fx, events = render_opening(n)
    write_wav(out_dir / "sfx.wav", fx)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    return {"seconds": round(n / SR, 3), "events": len(events)}


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))


# ---------------------------------------------------------------------------------------------------------------- the whole film
from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def _tone(n, f, decay, rng=None):
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / decay)


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects for the shots after the frozen opening, each placed from the model and the timeline."""
    rng = np.random.default_rng(3738)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    t_trip = next(r[0] for r in m.fall() if r[4] != "free")
    for s in tl.segments()[tl.OPENING_ROWS:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        seg_t = t_film[i0:i1]
        scale = s["time_scale"]
        p = pitch_of(abs(scale))

        def at(sim):                                         # film time of a simulated instant inside this shot
            return s["t0"] + (sim - s["sim0"]) / scale if scale else s["t0"]
        lab = s["label"]
        if lab in ("B1-ropes", "B2-one-rope"):
            hum = 0.6 * np.sin(2 * np.pi * 98 * seg_t) + 0.3 * np.sin(2 * np.pi * 196 * seg_t)
            bed[i0:i1] += db(-27) * hum + db(-30) * _band_noise(i1 - i0, 80, 600, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the car running down on its ropes, the ropes humming", "segment": lab})
        elif lab == "C1-snap":
            for k in range(5):
                _place(hits, at(0.0) + 0.04 * k, twang(rng, 1.1 - 0.05 * k), db(-12 - k))
            events.append({"film_s": round(at(0.0), 3), "sound": "the ropes snap one after another, twanging", "segment": lab})
        elif lab == "C2-governor-rope":
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            events.append({"film_s": round(s["t0"], 3), "sound": "signature reveal sting", "segment": lab})
        elif lab in ("D1-machine-room", "D2-flyweights"):
            motor = 0.5 * np.sin(2 * np.pi * 50 * seg_t) + 0.25 * np.sin(2 * np.pi * 150 * seg_t)
            bed[i0:i1] += db(-25) * motor
            sim = s["sim0"] + (seg_t - s["t0"]) * scale
            spin = (sim < t_trip).astype(float)
            whir = _band_noise(i1 - i0, 300 * p + 100, 2500 * p + 300, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * seg_t))
            bed[i0:i1] += db(-22) * whir * spin
            events.append({"film_s": round(s["t0"], 3), "sound": "the machine room's hum, the governor sheave whirring", "segment": lab})
            if lab == "D2-flyweights":
                for k in range(4):
                    _place(hits, at(-0.05 + 0.02 * k), _tone(int(0.05 * SR), 2200, 0.01) * 0.6, db(-22))
                _place(hits, at(t_trip), impact(0.4, rng, heavy=0.7), db(-9))
                events.append({"film_s": round(at(t_trip), 3), "sound": "the flyweights tick out, the pawl clacks into a tooth", "segment": lab})
        elif lab == "E1-lever":
            _place(hits, at(t_trip + 0.02), impact(0.5, rng, heavy=1.0), db(-11))
            events.append({"film_s": round(at(t_trip + 0.02), 3), "sound": "the lever clunks up", "segment": lab})
        elif lab in ("E2-wedges", "F-drop"):
            sim = s["sim0"] + (seg_t - s["t0"]) * scale
            v = np.array([m.state(x)["speed"] for x in sim])
            grip = np.array([m.state(x)["gripping"] for x in sim], dtype=float)
            u = np.clip(v / 3.2, 0, 1)
            grind = _band_noise(i1 - i0, 500 * p + 80, 5500 * p + 400, rng) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * seg_t)))
            bed[i0:i1] += db(-17 if lab == "E2-wedges" else -23) * grip * np.sqrt(u) * grind      # under line 6's numbers, quieter
            events.append({"film_s": round(s["t0"], 3), "sound": "the wedges grind down the rails, sparks crackle", "segment": lab})
            if s["sim0"] < m.stop_time() < s["sim1"]:
                _place(hits, at(m.stop_time()), impact(0.55, rng, heavy=1.8), db(-15))
                events.append({"film_s": round(at(m.stop_time()), 3), "sound": "the car stops with a heavy clunk", "segment": lab})
        elif lab == "G-thats-me":
            _place(hits, s["t0"] + 0.3, _tone(int(1.2 * SR), 880, 0.5) + 0.6 * _tone(int(1.2 * SR), 1318, 0.4), db(-24))
            events.append({"film_s": round(s["t0"] + 0.3, 3), "sound": "a soft car chime", "segment": lab})
        elif lab == "H-otis":
            crowd = _band_noise(i1 - i0, 200, 1800, rng) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * seg_t))
            bed[i0:i1] += db(-27) * crowd
            o = [r for r in (0.0,)]
            _place(hits, at(0.0), impact(0.3, rng, heavy=0.6), db(-12))
            t_catch = (2 * 0.5 * m.OTIS_PITCH / m.G) ** 0.5
            _place(hits, at(t_catch), impact(0.5, rng, heavy=1.3), db(-10))
            for k in range(3):
                _place(hits, at(t_catch) + 0.06 * (k + 1), _tone(int(0.08 * SR), 1500 - 200 * k, 0.03), db(-20))
            events += [{"film_s": round(at(0.0), 3), "sound": "the axe chops the rope; the crowd gasps", "segment": lab},
                       {"film_s": round(at(t_catch), 3), "sound": "the pawls catch the teeth with a ratchet clack", "segment": lab}]
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -4.0, target_lufs: float = -15.0) -> dict:
    """The film's effects (the frozen opening's, unchanged, then the rest) under the frozen narration; mix.wav, sfx.wav, levels."""
    import math
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    n_open = int(round(tl.opening_seconds() * SR))
    fx = np.zeros(n)
    head, ev0 = render_opening(n_open)
    fx[:n_open] = head
    rest, ev1 = render_rest(n)
    fx += rest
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
    (out_dir / "sfx-events.json").write_text(json.dumps(ev0 + ev1, indent=1))
    beats = json.loads(tl.AUDIO.read_text())["beats"]
    worst = 99.0
    for b in beats:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
