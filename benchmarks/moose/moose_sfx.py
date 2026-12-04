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


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def _screech(rng, k_s: float) -> np.ndarray:
    k = int(k_s * SR)
    tt = np.arange(k) / SR
    tone = np.sin(2 * np.pi * np.cumsum(1350 + 120 * np.sin(2 * np.pi * 3.1 * tt)) / SR)
    return (0.5 * tone + 0.6 * _band_noise(k, 900, 4000, rng)) * _env(k, 0.05, k_s * 0.5)


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (moose_film_timeline), each placed where its moment falls in that shot's slowed
    clock: the legs folding (a dull crack); the body slamming the windscreen (a deep slam and the laminated glass crunching); the
    weight riding the pillars and roof (the roof's sheet metal groaning); the reveal, with the sting: the body rolling off the back,
    the car braking (tyres), the body hitting the road behind; stopped: the engine ticking as it cools, the cracked glass creaking, a
    'ding' for the thumb."""
    from benchmarks.moose import moose_film_timeline as ftl
    rng = np.random.default_rng(5051)
    t_film = np.arange(n_samples) / SR
    bed = db(-34) * _band_noise(n_samples, 150, 3000, rng)
    fx = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    sm = m.summary()
    moments = [(0.3 / m.V0 + 0.01, "fold"), (sm["first_glass_t"], "windscreen"), (0.12, "roof"), (m.BRAKE_T, "brakes"),
               (sm["landed_t"], "landed")]
    for s in [x for x in ftl.segments() if x["film"]]:
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        if sc["rate"] > 0:
            fx[i0:i1] += db(-24) * _band_noise(n, 50, 500, rng)                # the tyres' roar, slowed
            for tb, what in moments:
                at = s["t0"] + (tb - sc["sim0"]) / sc["rate"]
                if what == "fold":                                          # (B1's whole shot is the fold)
                    if s["label"] != "B1-fold":
                        continue
                    at = s["t0"] + 0.15
                if not s["t0"] <= at < s["t1"]:
                    continue
                if what == "fold":
                    _place(fx, at, _thud(rng, 1.0), db(-12))
                    ev(at, "the legs folding under: a dull crack", s)
                elif what == "windscreen":
                    _place(fx, at, _thud(rng, 2.2), db(-4))
                    _place(fx, at + 0.05, _crunch(rng), db(-11))
                    ev(at, "the body slams the windscreen; the laminated glass crunches and holds", s)
                elif what == "roof":
                    k = int(1.6 * SR)
                    groan = np.sin(2 * np.pi * np.cumsum(70 + 25 * np.sin(2 * np.pi * 1.3 * np.arange(k) / SR)) / SR)
                    _place(fx, at, (0.6 * groan + 0.5 * _band_noise(k, 80, 700, rng)) * _env(k, 0.15, 0.8), db(-12))
                    ev(at, "the weight on the pillars and roof: the sheet metal groaning", s)
                elif what == "brakes":
                    _place(fx, at, _screech(rng, max(0.5, s["t1"] - at)), db(-20))
                    ev(at, "the driver braking hard: the tyres", s)
                else:
                    _place(fx, at, _thud(rng, 1.4), db(-7))
                    ev(at, "the body hits the road behind the car", s)
        else:
            tick = (np.sin(2 * np.pi * 1.6 * (tt - s["t0"])) > 0.97).astype(float)
            fx[i0:i1] += db(-30) * tick * _band_noise(n, 1500, 5000, rng)
            k = int(0.5 * SR)
            _place(fx, s["t0"] + 0.4, _band_noise(k, 2500, 8000, rng) * _env(k, 0.05, 0.2), db(-28))
            ev(s["t0"], "stopped: the engine ticking as it cools, the cracked glass creaking", s)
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


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -6.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.moose import moose_film_timeline as ftl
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
