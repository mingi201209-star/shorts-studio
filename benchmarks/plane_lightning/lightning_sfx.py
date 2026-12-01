"""EP.41 sound design (pure numpy, deterministic), built like EP.13-EP.40's. For now the opening only (it is EP.40's teaser):
- cruise: the cabin-side rush of air and the engines' steady hum, rain drumming on the skin;
- the strike: a sharp crack on each return stroke and a long rolling thunder;
- the slow-motion replay at the nose: the crack stretched into a deep sizzling boom, the sparks' crackle;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4141)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        scale = s["time_scale"]
        bed[i0:i1] += db(-16) * _band_noise(n, 80, 1800, rng) + db(-22) * np.sin(2 * np.pi * 96 * seg_t) + db(-24) * _band_noise(n, 3000, 11000, rng)
        events.append({"film_s": round(s["t0"], 3), "sound": "cruise in a storm: air rushing, engines humming, rain drumming", "segment": s["label"]})
        for st in m.STROKES:
            if s["sim0"] <= st < s["sim1"]:
                at = s["t0"] + (st - s["sim0"]) / scale
                if s["label"] == "A1-storm":
                    k = int(0.25 * SR)
                    _place(hits, at, _band_noise(k, 200, 9000, rng) * _env(k, 0.0005, 0.04), db(-6 if st == 0 else -12))
                else:
                    k = int(1.2 * SR)
                    boom = _band_noise(k, 30, 900, rng) * _env(k, 0.01, 0.4) + 0.5 * _band_noise(k, 2000, 8000, rng) * _env(k, 0.005, 0.15)
                    _place(hits, at, boom, db(-9 if st == 0 else -14))
                events.append({"film_s": round(at, 3), "sound": "a return stroke's crack" if s["label"] == "A1-storm" else "the stroke, slowed: a deep sizzling boom", "segment": s["label"]})
        if s["label"] == "A1-storm":
            at = s["t0"] + (0.0 - s["sim0"]) / scale + 0.15
            k = int(2.6 * SR)
            thunder = _band_noise(k, 25, 400, rng) * _env(k, 0.08, 1.1) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * np.arange(k) / SR))
            _place(hits, at, thunder, db(-8))
            events.append({"film_s": round(at, 3), "sound": "thunder rolling away", "segment": s["label"]})
        else:
            bed[i0:i1] += db(-24) * _band_noise(n, 3000, 10000, rng) * (np.random.default_rng(4).random(n) > 0.97)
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
    n = int(round(tl.opening_end() * SR))
    fx, events = render_opening(n)
    write_wav(out_dir / "sfx.wav", fx)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    return {"seconds": round(n / SR, 3), "events": len(events)}


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))


# ---------------------------------------------------------------------------------------------------------------- the whole film
import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def _crack(rng, slow: bool) -> np.ndarray:
    if slow:
        k = int(1.2 * SR)
        return _band_noise(k, 30, 900, rng) * _env(k, 0.01, 0.4) + 0.5 * _band_noise(k, 2000, 8000, rng) * _env(k, 0.005, 0.15)
    k = int(0.25 * SR)
    return _band_noise(k, 200, 9000, rng) * _env(k, 0.0005, 0.04)


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, from the model and the shots: the cruise in the storm, every return stroke's crack (slowed
    to a sizzling boom in the slow-motion shots) and the thunder after a real-time flash, the current's crackling hiss over the
    skin, the x-ray's reveal sting, the copper mesh's buzz, the sparks' ticking on the cut-away, the lab's charging whine and the
    arc's bang, the cabin's hush."""
    rng = np.random.default_rng(4143)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in tl.segments()[tl.OPENING_ROWS:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        fl, v, scale = s["flags"], s["variant"], s["time_scale"]
        slow = scale < 0.5
        if v in ("plane", "panel", "cut") and not fl.get("window"):
            bed[i0:i1] += db(-18) * _band_noise(n, 80, 1800, rng) + db(-24) * np.sin(2 * np.pi * 96 * seg_t) + db(-26) * _band_noise(n, 3000, 11000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the storm: air rushing, the engines' hum, rain on the skin", "segment": s["label"]})
        if fl.get("window"):
            bed[i0:i1] += db(-24) * _band_noise(n, 60, 500, rng) + db(-30) * _band_noise(n, 1000, 4000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the cabin's hush, rain muffled on the window", "segment": s["label"]})
        if v == "lab":
            hum = np.sin(2 * np.pi * 120 * seg_t) + 0.4 * np.sin(2 * np.pi * 240 * seg_t)
            bed[i0:i1] += db(-24) * hum + db(-30) * _band_noise(n, 200, 2000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the lab's capacitor bank humming", "segment": s["label"]})
            if s["sim0"] < 0.0:
                at0, at1 = s["t0"], s["t0"] + (0.0 - s["sim0"]) / scale
                k = int((at1 - at0) * SR)
                if k > 0:
                    tt = np.arange(k) / SR
                    whine = np.sin(2 * np.pi * np.cumsum(300 + 1500 * tt / tt[-1]) / SR) * np.linspace(0.2, 1.0, k)
                    _place(hits, at0, whine, db(-22))
                    events.append({"film_s": round(at0, 3), "sound": "the bank charging: a rising whine", "segment": s["label"]})
        for st in m.STROKES:
            if s["sim0"] <= st < s["sim1"]:
                at = s["t0"] + (st - s["sim0"]) / scale
                lvl = -9 if st == 0 else -14
                if v == "lab":
                    lvl -= 2
                elif fl.get("window"):
                    lvl -= 5                                         # heard through the cabin wall
                _place(hits, at, _crack(rng, slow), db(lvl))
                events.append({"film_s": round(at, 3), "sound": "the arc's bang" if v == "lab" else ("the stroke, slowed: a deep sizzling boom" if slow else "a return stroke's crack"), "segment": s["label"]})
        if not slow and s["sim0"] <= 0.0 < s["sim1"] and v == "plane":
            at = s["t0"] + (0.0 - s["sim0"]) / scale + 0.15
            k = int(2.0 * SR)
            thunder = _band_noise(k, 25, 400, rng) * _env(k, 0.08, 0.9) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * np.arange(k) / SR))
            _place(hits, at, thunder, db(-12 if fl.get("window") else -9))
            events.append({"film_s": round(at, 3), "sound": "thunder rolling away", "segment": s["label"]})
        if fl.get("beads") or v in ("panel", "cut") or (v == "lab" and slow):
            fizz = _band_noise(n, 2500, 10000, rng) * (np.random.default_rng(len(events)).random(n) > 0.9)
            bed[i0:i1] += db(-22) * fizz
            events.append({"film_s": round(s["t0"], 3), "sound": "the current's crackling hiss", "segment": s["label"]})
        if v == "panel":
            bed[i0:i1] += db(-26) * (np.sign(np.sin(2 * np.pi * 100 * seg_t)) * 0.5 + np.sin(2 * np.pi * 200 * seg_t))
            events.append({"film_s": round(s["t0"], 3), "sound": "the copper mesh buzzing with the current", "segment": s["label"]})
        if fl.get("xray"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            events.append({"film_s": round(s["t0"], 3), "sound": "signature reveal sting", "segment": s["label"]})
        if fl.get("cage"):
            k = int(1.6 * SR)
            shimmer = sum(np.sin(2 * np.pi * f * np.arange(k) / SR) * a for f, a in ((440, 1.0), (660, 0.6), (990, 0.4))) * _env(k, 0.3, 0.8)
            _place(hits, s["t0"] + 0.1, shimmer, db(-24))
            events.append({"film_s": round(s["t0"] + 0.1, 3), "sound": "the cage lights up: a soft shimmer", "segment": s["label"]})
        if fl.get("bald"):
            k = int(0.3 * SR)
            boing = np.sin(2 * np.pi * np.cumsum(300 + 400 * np.exp(-np.arange(k) / SR / 0.05)) / SR) * _env(k, 0.003, 0.15)
            _place(hits, s["t0"] + 0.3, boing, db(-20))
            events.append({"film_s": round(s["t0"] + 0.3, 3), "sound": "a little 'ding' on the bald head", "segment": s["label"]})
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
    drone[: int(t_open * SR)] = 0.0
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -7.0, target_lufs: float = -15.0) -> dict:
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
    for b in tl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
