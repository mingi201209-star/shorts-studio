"""EP.44 sound design (pure numpy, deterministic), built like EP.13-EP.43's. For now the opening only (it is EP.43's teaser).
Heard from a few hundred metres off the pad, where the press site's microphones sit:
- before T-0: the four core engines' steady roar, the hiss of the water pouring onto the deck;
- "hits": the boosters light: a deep crack and a wall of crackling roar (the rocket's sound arrives as a physical punch);
- the deck: the roar at its loudest, the water and the steam's rush;
- the climb: the crackle of the boosters' exhaust, the roar rolling over;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_timeline as tl


def _crackle(n: int, rng, density: int, lo=900, hi=7000) -> np.ndarray:
    """Solid-rocket crackle: short sharp bursts at random, the sound that sets a big launch apart."""
    out = np.zeros(n)
    for k in rng.integers(0, max(1, n - 3000), density):
        kk = int(rng.integers(150, 1400))
        out[k:k + kk] += _band_noise(kk, lo, hi, rng) * _env(kk, 0.0003, 0.008) * rng.uniform(0.3, 1.0)
    return out


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4444)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    t_sim = t_film - tl.hits_at()
    flame = np.array([m.flame(t) for t in t_sim])
    srb = np.clip((flame - 0.3) / 0.7, 0.0, 1.0)
    events = []
    rumble = _band_noise(n_samples, 18, 200, rng)
    roar = _band_noise(n_samples, 60, 1800, rng)
    hiss = _band_noise(n_samples, 2500, 9000, rng)
    bed = db(-15) * (0.5 + 1.2 * srb) * rumble + db(-20) * (0.4 + srb) * roar + db(-30) * hiss
    events.append({"film_s": 0.0, "sound": "the core engines' roar, the water's hiss on the deck", "segment": "A1-liftoff"})
    fx = np.zeros(n_samples)
    fx += db(-22) * srb * _crackle(n_samples, rng, int(14 * n_samples / SR * 10))
    kb = int(2.2 * SR)
    crack = _band_noise(kb, 15, 180, rng) * _env(kb, 0.004, 0.9) + 0.8 * _band_noise(kb, 200, 3000, rng) * _env(kb, 0.002, 0.25)
    _place(fx, tl.hits_at(), crack, db(-5))
    events.append({"film_s": round(tl.hits_at(), 3), "sound": "the boosters light: a deep crack, a wall of crackling roar", "segment": "A1-liftoff"})
    for s in segs[1:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        if s["label"] == "A2-deck":
            bed[i0:i1] *= 1.25
            fx[i0:i1] += db(-24) * _band_noise(i1 - i0, 800, 6000, rng) * np.linspace(1.0, 0.7, i1 - i0)
            events.append({"film_s": round(s["t0"], 3), "sound": "the deck: the roar at its loudest, the water and steam rushing", "segment": s["label"]})
        else:
            fx[i0:i1] += db(-20) * _crackle(i1 - i0, rng, 160)
            events.append({"film_s": round(s["t0"], 3), "sound": "the climb: the boosters' crackle, the roar rolling over", "segment": s["label"]})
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402

# how loud the pad is in each film shot (the camera's distance from the rocket)
SHOT_LOUD = {"B1-roar": -11, "C1-before": -24, "C2-floods": -22, "D1-tower": -24, "D2-pool": -24, "E1-trench": -12, "E2-steam": -14,
             "F1-clouds": -17, "G1-climbs": -15, "H1-far": -21, "H2-fine": -23}


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (launch_film_timeline): the roar at its loudest under the rocket (shaking), the
    quiet count before T-0 with the water pouring in (a rushing torrent), the sound sting on the trench's reveal, the steam's hiss,
    the far-off rumble arriving late at three miles and a little 'ding' for Bumper's thumbs-up."""
    from benchmarks.launch_deluge import launch_film_timeline as ftl
    rng = np.random.default_rng(4445)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    roar = _band_noise(n_samples, 30, 1500, rng)
    rumble = _band_noise(n_samples, 16, 160, rng)
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in [x for x in ftl.segments() if x["film"]]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        lab = s["label"]
        sim = s["sim0"] if s["sim0"] is not None else ftl.op.sim_t(s["t0"])
        if sim < 0:                                             # before T-0: the count, the water pouring
            k = np.clip((sim + np.arange(n) / SR + 20.0) / 2.0, 0.0, 1.0)
            water = _band_noise(n, 120, 5000, rng) * (0.8 + 0.2 * _band_noise(n, 2, 9, rng))
            bed[i0:i1] += db(-17 if lab == "C2-floods" else -22) * k * water + db(-34) * rumble[i0:i1]
            ev(s["t0"], "before liftoff: the water pouring onto the pad, a rushing torrent", s)
            continue
        loud = SHOT_LOUD[lab]
        bed[i0:i1] += db(loud) * roar[i0:i1] + db(loud - 2) * rumble[i0:i1]
        hits[i0:i1] += db(loud - 9) * _crackle(n, rng, int(120 * n / SR))
        ev(s["t0"], "the roar and the boosters' crackle", s)
        if lab == "B1-roar":
            k = int(1.4 * SR)
            _place(hits, s["t0"], _band_noise(k, 14, 120, rng) * _env(k, 0.01, 0.6), db(-9))
            ev(s["t0"], "the roar's pressure: a body-shaking low thump", s)
        if s.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
        if lab in ("E1-trench", "E2-steam"):
            hits[i0:i1] += db(-22) * _band_noise(n, 2500, 9500, rng)
            ev(s["t0"], "the water flashing into steam: a roaring hiss", s)
        if lab == "H2-fine":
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
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    bed[: int(t_open * SR)] = 0.0
    hits[: max(0, int((t_open - 0.5) * SR))] = 0.0
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -9.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.launch_deluge import launch_film_timeline as ftl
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
