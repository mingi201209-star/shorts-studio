"""EP.50 sound design (pure numpy, deterministic), built like EP.13-EP.49's. The opening (EP.49's teaser) and the rest of the film
(render_rest, build).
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


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (barrels_film_timeline): the still array (traffic going by, a hollow tap on
    the plastic); the reveal: the crash replayed, slowed, each row's crack and sand rush, with the sting; stopped: sand pattering
    down and hissing; at the car: the engine ticking, grains trickling off the hood, a 'ding' for the thumb."""
    from benchmarks.sand_barrels import barrels_film_timeline as ftl
    rng = np.random.default_rng(5051)
    t_film = np.arange(n_samples) / SR
    bed = db(-34) * _band_noise(n_samples, 150, 3000, rng)
    fx = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    rows = len(m.ROWS)
    for s in [x for x in ftl.segments() if x["film"]]:
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        if sc.get("no_car"):
            fx[i0:i1] += db(-28) * _band_noise(n, 60, 900, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * (tt - s["t0"])))
            k = int(0.25 * SR)
            _place(fx, s["t0"] + 0.35, _band_noise(k, 150, 1200, rng) * _env(k, 0.002, 0.05), db(-20))
            ev(s["t0"], "the still array: traffic going by, a hollow tap on the plastic", s)
        elif sc["rate"] > 0:
            for row, tb in enumerate(m.burst_times()):
                at = s["t0"] + (tb - sc["sim0"]) / sc["rate"]
                if s["t0"] <= at < s["t1"]:
                    heavy = row / (rows - 1)
                    _place(fx, at, _crack(rng), db(-8))
                    _place(fx, at + 0.02, _rush(rng, heavy), db(-9 + 3 * heavy))
                    _place(fx, at + 0.1, _clatter(rng), db(-20))
                    ev(at, f"row {row + 1}'s shells crack and their sand rushes forward, slowed", s)
            at = max(s["t0"], s["t0"] + (m.stop()["t"] - sc["sim0"]) / sc["rate"])
            if at < s["t1"]:
                i = int(at * SR)
                k = i1 - i
                fx[i:i1] += db(-24) * _band_noise(k, 2000, 9000, rng) * np.exp(-(t_film[i:i1] - at) / 1.2)
                ev(at, "stopped: sand pattering down and hissing", s)
        else:
            tick = (np.sin(2 * np.pi * 1.6 * (tt - s["t0"])) > 0.97).astype(float)
            fx[i0:i1] += db(-30) * tick * _band_noise(n, 1500, 5000, rng) + db(-32) * _band_noise(n, 3000, 9000, rng)
            ev(s["t0"], "at the car: the engine ticking as it cools, grains trickling off the hood", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
        if sc.get("thumb"):
            at = ftl.word_at(5, "i'm")
            k = int(0.3 * SR)
            ding = np.sin(2 * np.pi * 880 * np.arange(k) / SR) * _env(k, 0.003, 0.12)
            _place(fx, at, ding, db(-22))
            ev(at, "a little 'ding' for the thumbs-up", s)
    beat = 60.0 / 96.0
    t_open = tl.opening_end()
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = math.ceil(t_open / beat) * beat
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    bed[: int(t_open * SR)] = 0.0
    fx[: max(0, int((t_open - 0.5) * SR))] = 0.0
    return bed + fx, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -5.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.sand_barrels import barrels_film_timeline as ftl
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    n_open = int(round(tl.opening_end() * SR))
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
    worst = 99.0
    for b in ftl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
