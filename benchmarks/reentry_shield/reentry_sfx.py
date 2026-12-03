"""EP.43 sound design (pure numpy, deterministic), built like EP.13-EP.42's. For now the opening only (it is EP.42's teaser).
Heard from inside the capsule, as the crews describe it: the air is too thin up here to carry much sound to anyone outside.
- the entry: a low roar of the shock layer through the hull, rising, with the structure's buzzing vibration;
- "hits": the glow flares: a deep surge of the roar, a bang-like jolt as the deceleration bites;
- the heat shield close-up: the roar at its loudest, a crackle of the ablator charring;
- the wake from behind: the roar heard muffled, a long airy rush;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.reentry_shield import reentry_motion as m
from benchmarks.reentry_shield import reentry_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4343)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    hits_at = tl.hits_at()
    glow = np.array([m.glow(t, hits_at) for t in t_film])
    bed = np.zeros(n_samples)
    fx = np.zeros(n_samples)
    events = []
    roar = _band_noise(n_samples, 25, 380, rng)
    buzz = np.sin(2 * np.pi * 47 * t_film + 0.8 * np.sin(2 * np.pi * 6.3 * t_film)) * (0.6 + 0.4 * _band_noise(n_samples, 3, 18, rng))
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        g = glow[i0:i1]
        if s["label"] == "A3-wake":
            bed[i0:i1] += db(-20) * g * roar[i0:i1] + db(-24) * _band_noise(i1 - i0, 400, 2500, rng) * np.linspace(0.4, 1.0, i1 - i0)
            events.append({"film_s": round(s["t0"], 3), "sound": "the roar muffled, a long airy rush", "segment": s["label"]})
            continue
        loud = db(-12) if s["label"] == "A2-shield" else db(-15)
        bed[i0:i1] += loud * g * roar[i0:i1] + db(-24) * g * buzz[i0:i1]
        events.append({"film_s": round(s["t0"], 3), "sound": "the shock layer's roar through the hull, the structure buzzing", "segment": s["label"]})
        if s["label"] == "A2-shield":
            n = i1 - i0
            crackle = np.zeros(n)
            for k in rng.integers(0, n - 2000, 70):
                kk = int(rng.integers(200, 1600))
                crackle[k:k + kk] += _band_noise(kk, 1500, 9000, rng) * _env(kk, 0.0005, 0.01) * rng.uniform(0.3, 1.0)
            fx[i0:i1] += db(-22) * crackle
            events.append({"film_s": round(s["t0"], 3), "sound": "the ablator's crackle as it chars", "segment": s["label"]})
    kb = int(1.6 * SR)
    surge = _band_noise(kb, 20, 260, rng) * _env(kb, 0.03, 0.7) + 0.5 * _band_noise(kb, 300, 2000, rng) * _env(kb, 0.01, 0.25)
    _place(fx, hits_at, surge, db(-8))
    events.append({"film_s": round(hits_at, 3), "sound": "the glow flares: a deep surge, a jolt", "segment": "A1-entry"})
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
    out = bed + fx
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


def _crackle(n, rng, count):
    out = np.zeros(n)
    for k in rng.integers(0, max(1, n - 2000), count):
        kk = int(rng.integers(200, 1600))
        out[k:k + kk] += _band_noise(kk, 1500, 9000, rng)[: len(out[k:k + kk])] * _env(kk, 0.0005, 0.01)[: len(out[k:k + kk])] * rng.uniform(0.3, 1.0)
    return out


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (reentry_film_timeline): the shock layer's roar through the hull while it glows
    (loudest on the shield's face), the ablator's crackle, the reveal sting on the cut-open shield, the cabin's quiet fans, the wind
    and the canopies' snap, the splash, the waves and a little 'ding' for Bumper's thumbs-up."""
    from benchmarks.reentry_shield import reentry_film_timeline as ftl
    rng = np.random.default_rng(4344)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    roar = _band_noise(n_samples, 25, 380, rng)
    buzz = np.sin(2 * np.pi * 47 * t_film + 0.8 * np.sin(2 * np.pi * 6.3 * t_film)) * (0.6 + 0.4 * _band_noise(n_samples, 3, 18, rng))
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in [x for x in ftl.segments() if x["set"] != "opening"]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        lab, st = s["label"], s["set"]
        if st == "entry":
            loud = {"B1-pileup": -15, "B2-shock": -14, "C1-squeeze": -14, "C2-plasma": -12, "D1-face": -11, "D2-sun": -15}[lab]
            bed[i0:i1] += db(loud) * roar[i0:i1] + db(-24) * buzz[i0:i1]
            ev(s["t0"], "the shock layer's roar through the hull, the structure buzzing", s)
            if lab == "C2-plasma":
                kb = int(1.2 * SR)
                _place(hits, s["t0"], _band_noise(kb, 20, 260, rng) * _env(kb, 0.03, 0.5), db(-11))
                ev(s["t0"], "the air turns to plasma: a deep surge", s)
            if lab == "D1-face":
                hits[i0:i1] += db(-22) * _crackle(n, rng, 60)
                ev(s["t0"], "the ablator's crackle as it chars", s)
        elif st == "cut":
            bed[i0:i1] += db(-20) * roar[i0:i1] + db(-30) * _band_noise(n, 3000, 9000, rng)
            hits[i0:i1] += db(-19) * _crackle(n, rng, 90)
            ev(s["t0"], "the char crackling, layer by layer, the roar behind", s)
            if s.get("reveal"):
                _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
                ev(s["t0"], "signature reveal sting", s)
        elif st == "cabin":
            tt = t_film[i0:i1]
            fans = db(-27) * (np.sin(2 * np.pi * 60 * tt) + 0.4 * np.sin(2 * np.pi * 120 * tt)) + db(-29) * _band_noise(n, 200, 3000, rng)
            muffled = db(-21) * roar[i0:i1] if lab == "F1-cabin" else 0.0
            bed[i0:i1] += fans + muffled
            ev(s["t0"], "the cabin's quiet fans" + (", the roar muffled beyond the wall" if lab == "F1-cabin" else ""), s)
        elif st == "chutes":
            bed[i0:i1] += db(-19) * _band_noise(n, 60, 1200, rng) * (0.75 + 0.25 * np.sin(2 * np.pi * 2.3 * t_film[i0:i1]))
            k = int(0.6 * SR)
            _place(hits, s["t0"] + 0.15, _band_noise(k, 40, 700, rng) * _env(k, 0.004, 0.18), db(-12))
            ev(s["t0"], "wind in the rigging, the canopies' snap as they fill", s)
        elif st == "ocean":
            tt = t_film[i0:i1]
            waves = _band_noise(n, 100, 2500, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.18 * tt) ** 2)
            bed[i0:i1] += db(-24) * waves
            ev(s["t0"], "the open Pacific: waves lapping", s)
            if lab == "G2-splash":
                at = s["t0"] + 0.35 * (s["t1"] - s["t0"])          # the ocean set's splash moment
                k = int(1.8 * SR)
                splash = _band_noise(k, 30, 300, rng) * _env(k, 0.005, 0.35) + 0.7 * _band_noise(k, 800, 9000, rng) * _env(k, 0.01, 0.6)
                _place(hits, at, splash, db(-8))
                ev(at, "the splashdown: a heavy thump and a sheet of spray", s)
            if lab == "H2-bumper":
                at = ftl.word_at(8, "i'm")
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
    drone[: int(t_open * SR)] = 0.0
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    bed[: int(t_open * SR)] = 0.0
    hits[: max(0, int((t_open - 0.5) * SR))] = 0.0
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -8.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.reentry_shield import reentry_film_timeline as ftl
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
