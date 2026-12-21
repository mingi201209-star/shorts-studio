"""EP.72. A rotted can hitting the road, water on steel, a drill, single drips on asphalt, and the sting on the weep hole."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _whoosh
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
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.muffler_drain import muffler_sim as sim
from benchmarks.muffler_drain import muffler_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (8, "weep")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0


def _with_tl(fn, *a, **k):
    """EP.68's mix helpers, run on this film's timeline."""
    from benchmarks.air_brake import brake_sfx as b68

    keep = b68.tl
    b68.tl = tl
    try:
        return fn(*a, **k)
    finally:
        b68.tl = keep


def _speaking(t, **k):
    return _with_tl(_speaking68, t, **k)


def word_margins(narr, fx):
    return _with_tl(_word_margins68, narr, fx)


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _word_left(at: float) -> float:
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for w in tl.words(k):
            if w["start"] <= at < w["end"]:
                return w["end"] - at
    return 0.0


# ---------------------------------------------------------------- the sounds


def _clack(rng, f: float = 2400.0, heavy: float = 1.0) -> np.ndarray:
    """Steel snapping onto steel: a sharp click over a short knock."""
    out = np.zeros(int(0.35 * SR))
    _place(out, 0.0, _knock(rng, 190.0, 0.02, 0.18), heavy)
    _place(out, 0.0, _click(rng, 14, f), 0.6)
    return out


def _clang(rng) -> np.ndarray:
    """A hollow sheet steel can on the road: a dull body knock, a few short ringing modes, loose rust rattling after it."""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    _place(out, 0.0, _knock(rng, 92.0, 0.05, 0.30), 1.0)
    for f, a, d in ((318, 0.50, 0.16), (512, 0.34, 0.12), (871, 0.24, 0.08), (1390, 0.14, 0.05)):
        out += a * np.sin(2 * np.pi * f * t) * np.exp(-t / d)
    out += 0.30 * _band_noise(n, 1800, 7000, rng) * np.exp(-t / 0.20)
    return out


def _drop(rng, f: float = 1250.0) -> np.ndarray:
    """One drop on wet asphalt: a short rising blip in a tiny splash."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 2.6 * t / t[-1])) / SR) * np.exp(-t / 0.026) + 0.35 * _band_noise(n, 2500, 9000, rng) * np.exp(-t / 0.016)


def _states():
    segs = tl.segments()
    n = tl.frame_count()
    rows = [tl.frame_state(f, segs) for f in range(n)]
    return segs, rows


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7272)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue, hits = (np.zeros(n_samples) for _ in range(5))
    events: list[dict] = []
    segs, rows = _states()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)

    def ev(at, what, s=None):
        events.append(
            {"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None}
        )

    def one_shot(at: float, sig: np.ndarray, gain_db: float, what: str, s):
        mid = _word_left(at) > 0.15
        g = db(gain_db + (MID_WORD_DB if mid else 0.0))
        ride = np.zeros(n_samples)
        _place(ride, at, sig, g)
        own = np.where(t_film < at, speaking, _speaking(t_film, after=at))
        hits[:] += ride * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    fi = np.minimum((t_film * tl.FPS).astype(int), len(rows) - 1)

    def track(fn):
        return np.array([float(fn(r)) for r in rows])[fi]
    engine = track(lambda r: r["set"] == "car" and r["can"] == "new" and r["segment"][0] in "BC")
    amb += 0.55 * _band_noise(n_samples, 60, 420, rng) + 0.30 * _band_noise(n_samples, 900, 4200, rng)  # open air by the road
    scene += engine * db(-25) * (np.sin(2 * np.pi * 46 * t_film) + 0.6 * np.sin(2 * np.pi * 92 * t_film + 0.4) + 0.5 * _band_noise(n_samples, 70, 300, rng))
    pour = track(lambda r: r["segment"] in ("B1-burn", "B2-water") and 0 < r.get("burn", 0) < 1)
    scene += pour * db(-27) * _band_noise(n_samples, 500, 2600, rng)
    hiss = track(lambda r: r["steam"])
    scene += hiss * db(-31) * _band_noise(n_samples, 2500, 9000, rng)
    trickle = track(lambda r: r["segment"] in ("D3-trickle", "D4-pool"))
    scene += trickle * db(-29) * _band_noise(n_samples, 1400, 5200, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.3 * t_film) * np.sin(2 * np.pi * 2.1 * t_film))
    cut = track(lambda r: r["drill"] is not None)
    scene += cut * db(-27) * (np.sin(2 * np.pi * 182 * t_film) + 0.5 * np.sin(2 * np.pi * 731 * t_film) + 0.5 * _band_noise(n_samples, 1800, 5200, rng))
    for s in segs:
        label = s["label"]
        if label == "A1-fall":
            one_shot(s["t0"] + 0.0, _clang(rng), -11.0, "the rotted can hits the road", s)
            one_shot(s["t0"] + 0.34, _clang(rng), -17.0, "its other end slaps down", s)
        if label == "C4-cool":
            one_shot(tl.word_at(3, "fully") + 0.05, _click(rng, 10, 1700), -24.0, "the needle stops", s)
        if label == "F4-through":
            one_shot(tl.word_at(6, "through") - 0.05, _clack(rng, 900.0), -20.0, "the rust breaks through", s)
        if label == "I2-seal":
            one_shot(tl.word_at(9, "shut") + 0.03, _knock(rng, 120.0, 0.03, 0.12), -22.0, "the putty pressed home", s)
    # the drips the picture shows: each release lands a fall later (bench or car height)
    seen = set()
    for r in rows:
        if r["drip_t"] is None or r["drip_t"] < 0:
            continue
        h = sim.G.BENCH_AT[2] - sim.G.B if r["set"] == "bench" else sim.HUNG
        lands = r["t"] - r["drip_t"] % sim.DRIP_S + sim.fall_seconds(h)
        key = round(lands, 1)
        s = next(q for q in segs if q["label"] == r["segment"])
        if key not in seen and lands < s["t1"]:
            seen.add(key)
            one_shot(lands, _drop(rng), -19.0, "a drop on the road", s)
    for s in segs:
        sh = s["shot"]
        if sh.get("circle"):
            at = _when(s, sh["circle"][0])
            _place(hits, at, _marker(0.34, rng), db(-27))
            ev(at, "a marker's squeak: the ring", s)
        if sh.get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {sh['out']} cut", s)

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    events.append(
        {
            "film_s": round(t_reveal, 3),
            "sound": "signature reveal sting",
            "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"]),
        }
    )

    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(
        kn, 0.002, 0.11
    )
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(BEATS):
        at = bt * beat
        _place(music, at, kick, 1.0)
        _place(music, at + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-27)
    ev(0.0, f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm)")
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    hold = _hold(n_samples, 0.004, 0.004)
    return {
        "music": music,
        "amb": amb * db(-30) * under,
        "fx": (scene * under + cue * under_cue) * hold + hits,
    }, events


def build(
    narration_wav: Path,
    out_dir: Path,
    seconds: float,
    sfx_gain_db: float = -4.0,
    target_lufs: float = -15.0,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    stems, events = render(n)
    bed = stems["music"] * _duck(narr) + stems["amb"]
    fx = (bed + stems["fx"]) * (1 - (1 - db(-9.5)) * _speaking(np.arange(n) / SR))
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
    worst, worst_line = 99.0, None
    for k, b in enumerate(tl._audio()["beats"], 1):
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        v = 20 * math.log10(r_n / r_s)
        if v < worst:
            worst, worst_line = v, k
    words = word_margins(narr, db(sfx_gain_db) * fx)
    m = int(0.05 * SR)
    head = 20 * math.log10(np.sqrt(np.mean(mix[:m] ** 2)) + 1e-9)
    tail = 20 * math.log10(np.sqrt(np.mean(mix[-m:] ** 2)) + 1e-9)
    return {
        "events": len(events),
        "speech_over_effects_db_min": round(worst, 1),
        "worst_line": worst_line,
        "mix_lufs": i_lufs,
        "mix_true_peak_dbfs": tp,
        "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2),
        "loop_level_jump_db": round(head - tail, 1),
        "word_margins": words,
    }


if __name__ == "__main__":
    import sys

    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
