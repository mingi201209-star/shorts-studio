"""EP.73. The worn joint's click (one a ball, on the frame it lets go), grease and road water, rubber, steel, and the sting on the name."""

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
from benchmarks.cv_boot import cv_boot_sim as sim
from benchmarks.cv_boot import cv_boot_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (8, "cv")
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


def _tick(rng, k: int = 0) -> np.ndarray:
    """The joint's click: a hard steel tick with a short body of the shaft behind it; no two in a row the same."""
    out = np.zeros(int(0.16 * SR))
    _place(out, 0.0, _click(rng, 9, 2100.0 + 170.0 * (k % 3)), 1.0)
    _place(out, 0.001, _knock(rng, 240.0 - 14.0 * (k % 4), 0.012, 0.07), 0.9)
    return out


def _spatter(rng, n: int, seconds: float, low: float = 500.0, high: float = 5200.0) -> np.ndarray:
    """Wet drops landing one by one on plastic and steel."""
    out = np.zeros(int((seconds + 0.08) * SR))
    for at in np.sort(rng.uniform(0, seconds, n)):
        m = int(rng.uniform(0.010, 0.030) * SR)
        _place(out, at, _band_noise(m, low, high * rng.uniform(0.5, 1.0), rng) * _env(m, 0.0008, 0.007), rng.uniform(0.25, 1.0))
    return out


def _rip(rng) -> np.ndarray:
    """Old rubber giving way: a dry crackle that thickens for a third of a second."""
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    grains = (rng.random(n) < 0.010 + 0.05 * t / t[-1]) * rng.uniform(0.3, 1.0, n)
    body = np.convolve(grains, np.exp(-np.arange(300) / 40.0), mode="same")
    return body * _band_noise(n, 700, 5200, rng) * np.sin(np.pi * t / t[-1]) ** 0.5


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
        i, j = max(0, int((at - 1.5) * SR)), min(n_samples, int(at * SR) + len(sig) + 2)  # (where it sounds, and the duck's run-up)
        ride, t = np.zeros(n_samples), t_film[i:j]
        _place(ride, at, sig, g)
        own = np.where(t < at, speaking[i:j], _speaking(t, after=at))
        hits[i:j] += ride[i:j] * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    fi = np.minimum((t_film * tl.FPS).astype(int), len(rows) - 1)

    def track(fn):
        return np.array([float(fn(r)) for r in rows])[fi]
    amb += 0.55 * _band_noise(n_samples, 60, 420, rng) + 0.30 * _band_noise(n_samples, 900, 4200, rng)  # open air by the road
    rolling = track(lambda r: r["set"] in ("corner", "car") and r["segment"] not in ("F2-crack", "I2-dead", "I3-nowhere"))
    engine = track(lambda r: r["segment"] in ("B1-car", "B2-drive", "B3-shaft", "I2-dead", "I3-nowhere"))
    scene += rolling * db(-27) * _band_noise(n_samples, 80, 700, rng)  # the tyre on the shoulder
    scene += engine * db(-25) * (np.sin(2 * np.pi * 46 * t_film) + 0.6 * np.sin(2 * np.pi * 92 * t_film + 0.4) + 0.5 * _band_noise(n_samples, 70, 300, rng))
    pulse_ = track(lambda r: r["segment"] == "C3-simple")
    turn = track(lambda r: abs(r["roll"]))
    scene += pulse_ * db(-22) * _band_noise(n_samples, 70, 420, rng) * (0.5 + 0.5 * np.cos(2 * turn)) ** 2  # it hurries twice a turn
    smooth = track(lambda r: r["segment"] in ("D1-balls", "D3-grooves", "D4-same"))
    scene += smooth * db(-34) * _band_noise(n_samples, 1200, 3600, rng)
    grind = track(lambda r: r["wear"] if r["segment"] == "G3-wear" else 0.0)
    scene += grind * db(-25) * _band_noise(n_samples, 900, 5200, rng) * (0.65 + 0.35 * np.sin(2 * np.pi * 11.0 * t_film))
    # the clicks the picture shows: a ball lets go on this frame
    for a, b in zip(rows, rows[1:]):
        if a["segment"] == b["segment"] and None not in (a["events"]["clicks"], b["events"]["clicks"]) and b["events"]["clicks"] > a["events"]["clicks"]:
            s = next(q for q in segs if q["label"] == b["segment"])
            one_shot(b["t"], _tick(rng, b["events"]["clicks"]), -13.0 if b["segment"] == "H2-click" else -17.0, "the worn joint clicks", s)
    # the two balls landing on the rig's plate
    for i in sim.FALLEN:
        down = [r for r in rows if r["segment"] == "I1-fail" and r["fallen"] > 0]
        fail = down[0]["t"] - down[0]["fallen"]
        for after, loud, what in zip(sim.landings(down[0])[i], (-19.0, -29.0), ("a loose ball lands on the plate", "and settles after a small bounce")):
            one_shot(fail + after, _clack(rng, 3100.0 - 260.0 * i, 0.5), loud, what, next(q for q in segs if q["label"] == "I1-fail"))
    for s in segs:
        label, long = s["label"], s["t1"] - s["t0"]
        if label in ("A1-fling", "G1-throw", "I4-loop"):
            one_shot(s["t0"], _spatter(rng, int(26 * long), long - 0.1), -24.0, "grease spattering the arch", s)
        if label == "C1-steer":
            one_shot(tl.word_at(3, "steer") - 0.30, _whoosh(0.40, rng, 120, 900), -26.0, "the wheel swings over", s)
        if label == "E1-grease":
            one_shot(tl.word_at(5, "grease") - 0.28, _whoosh(0.50, rng, 90, 620), -21.0, "thick grease pressed in", s)
        if label == "E2-sleeve":
            one_shot(tl.word_at(5, "seals") + 0.08, _knock(rng, 130.0, 0.03, 0.12), -21.0, "the boot seats on the bell", s)
        if label == "E3-clamp":
            one_shot(tl.word_at(5, "clamped") + 0.02, _clack(rng, 2600.0, 0.4), -20.0, "the band's ear is crimped", s)
        if label == "F2-crack":
            one_shot(tl.word_at(6, "cracks") - 0.02, _rip(rng), -17.0, "the crease tears", s)
        if label == "G2-grit":
            one_shot(s["t0"] + 0.08, _spatter(rng, 60, long - 0.3, 900.0, 8200.0), -20.0, "road water and sand", s)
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
