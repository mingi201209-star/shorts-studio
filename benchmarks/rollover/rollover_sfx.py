"""EP.49 sound design (pure numpy, deterministic), built like EP.13-EP.48's. The opening (EP.48's teaser) and the rest of the film
(render_rest, build).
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




import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def _creak(n: int, rng, f0: float = 70.0) -> np.ndarray:
    """Steel under load: a slow, rough groan."""
    t = np.arange(n) / SR
    f = f0 * (1.0 + 0.15 * np.sin(2 * np.pi * 0.7 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 5.0 * t))) * _band_noise(n, 60, 900, rng)


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (rollover_film_timeline): the cage's steel groaning under the car's weight; the
    reveal's replay of the first roof landing (a heavy slam, the roof holding) with the sting; riding on the car as it tips: the
    curtains' pop, the rush of the turn, the side's slam; at rest: a wheel ticking, the field's air; a 'ding' for the thumb."""
    from benchmarks.rollover import render_times as rt
    from benchmarks.rollover import rollover_film_timeline as ftl
    from benchmarks.rollover import rollover_motion as m
    rng = np.random.default_rng(4950)
    t_film = np.arange(n_samples) / SR
    bed = db(-34) * _band_noise(n_samples, 150, 3000, rng)
    hits = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in [x for x in ftl.segments() if x["film"]]:
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        if sc["rate"] > 0:
            for te, kind in rt.impacts():
                at = s["t0"] + (te - sc["sim0"]) / sc["rate"]
                if s["t0"] <= at < s["t1"] and kind != "trip":
                    _place(hits, at, _hit(rng), db(-3 if kind == "roof" else -6))
                    _place(hits, at + 0.03, _ring(150.0), db(-16))
                    ev(at, f"the car comes down on its {kind}: a heavy slam, slowed; the steel holding", s)
            pop = s["t0"] + (m.CURTAIN_FIRE_S - sc["sim0"]) / sc["rate"]
            if s["t0"] <= pop < s["t1"] and sc.get("ride"):
                k = int(0.25 * SR)
                _place(hits, pop, _band_noise(k, 200, 4000, rng) * _env(k, 0.002, 0.06), db(-10))
                ev(pop, "the curtain airbags' pop", s)
            hits[i0:i1] += db(-24) * _band_noise(n, 80, 900, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * (tt - s["t0"])))
            ev(s["t0"], "the rush of the turning car, slowed", s)
        elif sc.get("ghost"):
            hits[i0:i1] += db(-22) * _creak(n, rng)
            ev(s["t0"], "the cage's steel groaning under the car's weight", s)
        else:
            tick = (np.sin(2 * np.pi * 1.1 * (tt - s["t0"])) > 0.97).astype(float)
            hits[i0:i1] += db(-30) * tick * _band_noise(n, 1500, 5000, rng) + db(-30) * _band_noise(n, 300, 2500, rng)
            ev(s["t0"], "at rest on its roof: a wheel ticking round, the field's air", s)
        if s.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
        if sc.get("thumb"):
            at = ftl.word_at(5, "i'm")
            k = int(0.3 * SR)
            ding = np.sin(2 * np.pi * 880 * np.arange(k) / SR) * _env(k, 0.003, 0.12)
            _place(hits, at, ding, db(-22))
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
    hits[: max(0, int((t_open - 0.5) * SR))] = 0.0
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -5.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.rollover import rollover_film_timeline as ftl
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
