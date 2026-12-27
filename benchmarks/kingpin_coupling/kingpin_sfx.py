"""EP.75. All made here, nothing downloaded: a loaded rig on the highway, a diesel in a yard, small oily steel sounds, one CLANK, and the
sting on the name. Each hit is placed on the frame its event flips (kingpin_timeline.events); every sound is ducked under the words."""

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
from benchmarks.kingpin_coupling import kingpin_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (6, "that's")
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


def _hiss(rng, seconds: float, fall: float = 0.25) -> np.ndarray:
    """Compressed air let out of a brake valve: a bright rush that chokes off."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.012) * np.exp(-t / fall)
    return (0.7 * _band_noise(n, 2600, 11000, rng) + 0.5 * _band_noise(n, 700, 2600, rng)) * env


def _ring(freqs, seconds, decay, drop=0.0) -> np.ndarray:
    """Struck steel: partials (Hz, level) that are not multiples of each other; the higher ones die first."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, (f, g) in enumerate(freqs):
        out += g * np.sin(2 * np.pi * np.cumsum(f * (1 + drop * np.exp(-t / 0.05))) / SR + 1.7 * k) * _env(n, 0.0008, decay / (1 + 0.45 * k))
    return out


def _thud(rng, f=60.0, seconds=0.5, knock=200.0, body=0.6) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.7 * np.exp(-t / 0.02))) / SR) * _env(n, 0.002, seconds / 3.2)
    _place(out, 0.0, _knock(rng, knock, 0.02, 0.10), body)
    return out


def _sweep(rng, lo, hi, seconds, width=0.5, power=1.0) -> np.ndarray:
    """A band of noise that slides from lo to hi (Hz), swelling and closing."""
    n = int(seconds * SR)
    steps = 14
    out = np.zeros(n)
    x = np.linspace(0, 1, n)
    for k in range(steps):
        c = lo * (hi / lo) ** (k / (steps - 1))
        out += _band_noise(n, c * (1 - width / 2), c * (1 + width / 2), rng) * np.clip(1 - np.abs(x * (steps - 1) - k), 0, 1)
    return out * np.sin(np.pi * np.clip(x, 0, 1) ** power) ** 1.2


def _creak(rng, f0, f1, seconds) -> np.ndarray:
    """Stick and slip in a loaded frame: a slow low rasp."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * t / t[-1] + 3.0 * np.sin(2 * np.pi * 5.3 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    body = np.convolve(saw, np.exp(-np.arange(400) / 90.0) * np.sin(2 * np.pi * 310.0 * np.arange(400) / SR), "same")
    return body / (np.abs(body).max() + 1e-9) * np.sin(np.pi * t / t[-1]) ** 1.5


def _squelch(rng, seconds=0.5, lo=180, hi=1400) -> np.ndarray:
    """Grease pressed flat: wet bursts whose wobble slows, over a falling gulp."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    wob = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(17 - 11 * t / t[-1]) / SR)
    gulp = np.sin(2 * np.pi * np.cumsum(320 - 140 * t / t[-1]) / SR)
    return (_band_noise(n, lo, hi, rng) * wob ** 2 + 0.30 * gulp * wob) * np.minimum(1, t / 0.02) * np.exp(-t / (0.45 * seconds))


def _clank(rng) -> np.ndarray:
    """The jaws come home on the neck: a hard clack, the casting's thump, and the whole plate ringing after it."""
    out = _ring(((223, 0.60), (381, 0.52), (617, 0.40), (943, 0.30), (1487, 0.16), (2210, 0.08)), 1.6, 0.42, 0.010)
    _place(out, 0.0, _thud(rng, 71.0, 0.55, 190.0, 0.9), 1.0)
    m = int(0.012 * SR)
    _place(out, 0.0, _band_noise(m, 900, 6500, rng) * _env(m, 0.0003, 0.004), 1.1)
    _place(out, 0.021, _ring(((760, 0.5), (1210, 0.35)), 0.25, 0.05), 0.5)  # the second jaw, a hair later
    return out


def _spring(rng, f0=180.0, f1=240.0, seconds=0.40) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = (f0 + (f1 - f0) * t / t[-1]) * (1 + 0.10 * np.sin(2 * np.pi * 16 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.4 * np.sin(2.7 * ph) + 0.2 * np.sin(5.1 * ph)) * _env(n, 0.002, 0.11)


def _boom(rng) -> np.ndarray:
    """Fifteen tonnes of nose dropped a hand's breadth onto two steel feet: a thud and a rattle, no explosion."""
    out = np.zeros(int(1.3 * SR))
    _place(out, 0.0, _sweep(rng, 2600, 1500, 0.20, 0.3), 0.30)
    _place(out, 0.02, _thud(rng, 48.0, 0.9, 120.0, 1.0), 1.0)
    _place(out, 0.02, _ring(((132, 0.4), (207, 0.3), (351, 0.2), (560, 0.1)), 1.0, 0.24), 0.8)
    m = int(0.8 * SR)
    _place(out, 0.02, _band_noise(m, 70, 700, rng) * _env(m, 0.004, 0.16), 0.5)
    _place(out, 0.24, _thud(rng, 62.0, 0.4, 170.0, 0.8), 0.40)
    for k in range(6):
        _place(out, 0.10 + 0.055 * k, _click(rng, 10, 900.0 + 130 * (k % 3)), 0.20 / (1 + 0.5 * k))
    return out


def _states():
    segs = tl.segments()
    n = tl.frame_count()
    rows = [tl.frame_state(f, segs) for f in range(n)]
    return segs, rows


def _onsets(rows, name: str) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which a drawn event flips on inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] and not a["events"][name]]


ROAD, YARD = -23.0, -30.0  # dB: the rig at speed under every highway shot; an idling diesel in the yard
CUES = {  # shot: what is heard in it (docs/episodes/ep75-plan.md prints this table)
    "A1-shock": "the tractor eases out, the nose drops onto its legs and rattles", "A2-xray": "a rising whoosh and a few glints as the steel clears, a breath as the mug appears", "B1-length": "53 feet of air going by",
    "B2-pin": "struck steel on the cut, two ruler ticks on 'fifty-one'", "B3-mug": "the mug's knock, then the pin dropping into it", "C1-why": "the rig again, one tight tick of stress", "C2-weight": "the load lands on the plate, a low creak",
    "C3-plate": "grease pressed flat, twice", "C4-fifthwheel": "a soft clang", "C5-work": "a tok for the pull, a small squeal for the steer, a clunk for the hold", "C6-ring": "a slide and a clean click", "D1-under": "a deep swell, brake air, a creak",
    "D2-align": "three small ticks", "D3-snap": "a slow sweep and the jaws' creak", "D4-clank": "CLANK, then a splat of grease; a thud for the tug", "D5-plunger": "the plunger's slide, its spring, a click home", "D6-release": "the latch, the handle's slide and stop",
    "D7-nohand": "two dull tugs that move nothing", "E1-high": "a diesel idling in a yard, brake air", "E2-skate": "steel skating over greased steel", "E3-air": "a hollow snap with no ring at all", "E4-looks": "the yard, almost quiet", "E5-drop": "the nose lands on its legs and rattles",
    "E6-tug": "the engine lugs, the frame creaks", "E7-flash": "the torch's click", "E8-gap": "the torch on the plate: no gap up top, the pin in the shut jaws", "E8-hidden": "the yard, almost quiet: only the shut jaws, then a whoosh out", "F1-highway": "the rig at speed again", "F1-pin": "a marker's squeak: the ring round the pin", "F2-pushpull": "a thump for the push, a higher one for the pull", "F3-kingpin": "the name's sting", "F4-loop": "the tractor eases out, the top of the nose tips into frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7474)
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
    amb += 0.50 * _band_noise(n_samples, 50, 380, rng) + 0.30 * _band_noise(n_samples, 900, 4200, rng)  # open air
    smooth = np.hanning(int(0.12 * SR))
    smooth /= smooth.sum()

    def track(fn):  # (a level that changes at a cut takes a tenth of a second to do it)
        return np.convolve(np.pad(np.array([float(fn(r)) for r in rows])[fi], len(smooth), "edge"), smooth, "same")[len(smooth):-len(smooth)]
    road = track(lambda r: (0.55 if r["segment"] in ("C2-weight", "C3-plate", "F2-pushpull") else 1.0) * (1 - 0.35 * r["ghost"]) if r["place"] == "highway" else 0.0)
    gust = track(lambda r: 0.75 + 0.25 * math.sin(2 * math.pi * 3 / film_s * r["t"] + 0.7))
    throb = 0.62 + 0.38 * np.sin(2 * np.pi * round(22.0 * film_s) / film_s * t_film)  # (whole turns over the film, so the loop meets itself)
    scene += road * db(ROAD) * (_band_noise(n_samples, 70, 900, rng) * throb + 0.30 * gust * _band_noise(n_samples, 1000, 5000, rng))
    yard = track(lambda r: {"E4-looks": 0.55, "E6-tug": 1.8, "A1-shock": 1.3, "F4-loop": 1.2}.get(r["segment"], 1.0) if (r["segment"][0] in "DE" or r["segment"] in ("A1-shock", "F4-loop")) and r["place"] == "yard" else 0.0)
    lug = np.interp(np.arange(len(rows)), np.arange(len(rows)), [1 - 0.06 * r.get("tug", 0.0) for r in rows])[fi]
    ph = 2 * np.pi * np.cumsum(27.0 * lug) / SR
    scene += yard * db(YARD) * (np.sin(ph) + 0.7 * np.sin(2 * ph + 0.4) + 0.4 * np.sin(3 * ph) + 0.5 * _band_noise(n_samples, 60, 300, rng))
    by = {s["label"]: s for s in segs}
    on = {}
    for name in ("mug_swallowed", "plate_loaded", "seated", "pulled", "steered", "held", "jaw_home", "plunger_locked", "handle_pulled", "jaws_empty", "dropped", "tugged", "checked", "pushed"):
        for t, label in _onsets(rows, name):
            on.setdefault((label, name), t)
    if "jaw_home" not in {k[1] for k in on}:  # (home on the shot's own first frames or on the cut itself)
        on[("D4-clank", "jaw_home")] = next(r["t"] for r in rows if r["segment"] == "D4-clank" and r["events"]["jaw_home"])

    def put(label, name, sig, gain, what, lead=0.0):
        """A hit on the frame where the picture shows it (nothing where the event never comes: the gates say so)."""
        if (label, name) in on:
            one_shot(max(0.0, on[(label, name)] - lead), sig, gain, what, by[label])

    def start(label, sig, gain, what, late=0.0):
        one_shot(by[label]["t0"] + late, sig, gain, what, by[label])
    W = tl.word_at
    # one: the rig, the x-ray, the mug
    start("A1-shock", _boom(rng), -12.0, "the nose lands on its legs", 0.23)
    start("A2-xray", _sweep(rng, 400, 6000, 0.60, 0.6), -22.0, "the lens dives in")
    glints = np.zeros(int(0.7 * SR))
    for at in np.sort(rng.uniform(0.0, 0.5, 9)):
        _place(glints, at, _ring(((rng.uniform(2000, 4000), 1.0),), 0.16, 0.05), rng.uniform(0.3, 1.0))
    start("A2-xray", glints, -30.0, "the steel clears", 0.18)
    n = int(0.55 * SR)
    q = np.arange(n) / SR
    one_shot(W(1, "coffee") - 0.10, sum(np.sin(2 * np.pi * f * q + f) for f in (1100, 1600, 2400)) / 3 * np.hanning(n), -29.0, "the mug's ghost", by["A2-xray"])
    # two: the length, the pin, the gag
    n = int((by["B1-length"]["t1"] - by["B1-length"]["t0"]) * SR)
    start("B1-length", _band_noise(n, 300, 2500, rng) * np.linspace(0, 1, n) ** 1.6, -21.0, "the trailer goes by")
    start("B2-pin", _ring(((410, 0.6), (676, 0.5), (1105, 0.35), (1630, 0.22)), 1.1, 0.30, 0.012), -19.0, "struck steel: the pin")
    for k in (0, 1):
        one_shot(W(2, "fifty-one") + 0.12 * k, _ring(((2800 + 500 * k, 1.0),), 0.06, 0.016) + _band_noise(int(0.06 * SR), 1500, 7000, rng) * _env(int(0.06 * SR), 0.0004, 0.004), -25.0, "a rule's tick", by["B2-pin"])
    mug = _ring(((1900, 0.5), (3150, 0.25)), 0.35, 0.05)
    _place(mug, 0.0, _knock(rng, 180.0, 0.02, 0.10), 0.9)
    start("B3-mug", mug, -21.0, "a mug set down", 0.02)
    one_shot(W(2, "swallow") - 0.55, _band_noise(int(0.25 * SR), 700, 2200, rng) * np.hanning(int(0.25 * SR)), -27.0, "the mug tips on its foot", by["B3-mug"])
    drop = _ring(((2100, 0.6), (3700, 0.35), (1240, 0.4)), 0.7, 0.10)
    _place(drop, 0.0, _knock(rng, 230.0, 0.02, 0.12), 1.0)
    for k in range(3):  # it rattles to rest
        _place(drop, 0.12 + 0.075 * k, _ring(((2100 + 160 * k, 0.6), (3500, 0.3)), 0.20, 0.03), 0.40 / (1 + k))
    put("B3-mug", "mug_swallowed", drop, -16.0, "the pin drops into the mug")
    # three: the load, the grease, the work
    one_shot(W(3, "snap") - 0.02, _click(rng, 14, 900.0), -25.0, "one tick of stress", by["C1-why"])
    land = _thud(rng, 55.0, 0.9, 150.0, 0.7)
    _place(land, 0.10, _creak(rng, 70, 110, 0.80), 0.30)
    put("C2-weight", "plate_loaded", land, -15.0, "the load lands on the plate")
    start("C3-plate", _squelch(rng, 0.55), -19.0, "grease pressed flat", 0.25)
    one_shot(W(3, "greased") + 0.16, _squelch(rng, 0.32, 400, 2600), -23.0, "grease squeezed out", by["C3-plate"])
    start("C4-fifthwheel", _ring(((520, 0.6), (1020, 0.35), (1470, 0.2)), 0.7, 0.18), -21.0, "a soft clang")
    tok = _knock(rng, 140.0, 0.02, 0.12)
    put("C5-work", "pulled", tok, -20.0, "it pulls: tok")
    put("C5-work", "steered", _ring(((2400, 1.0), (2440, 0.6)), 0.30, 0.10, -0.06), -30.0, "it steers: a small squeal")
    put("C5-work", "held", _thud(rng, 95.0, 0.25, 190.0, 1.0), -20.0, "it holds: a clunk at the flange")
    put("C6-ring", "seated", _sweep(rng, 2400, 800, 0.25, 0.5), -24.0, "the pin slides into the throat", 0.24)
    seat = _ring(((1100, 0.7), (1730, 0.3)), 0.35, 0.06)
    _place(seat, 0.05, _spring(rng, 220, 330, 0.22), 0.25)
    put("C6-ring", "seated", seat, -19.0, "a clean click")
    # four: the lock
    n = int(0.7 * SR)
    start("D1-under", np.sin(2 * np.pi * 36 * np.arange(n) / SR) * np.hanning(n), -18.0, "a deep swell under the trailer")
    start("D1-under", _hiss(rng, 0.6, 0.18), -25.0, "the brakes let go", 0.06)
    one_shot(W(4, "backs"), _creak(rng, 62, 88, 0.6), -23.0, "the frame creaks as it backs", by["D1-under"])
    for k in range(3):
        start("D2-align", _click(rng, 10, 1800.0), -27.0, "a small tick", 0.20 + 0.12 * k)
    slow = by["D3-snap"]["t1"] - by["D3-snap"]["t0"] - 0.15
    start("D3-snap", _sweep(rng, 300, 2200, slow, 0.5, 2.0), -24.0, "time slows", 0.10)
    one_shot(W(4, "shut"), _creak(rng, 90, 58, 1.2), -24.0, "the jaws swing", by["D3-snap"])
    put("D4-clank", "jaw_home", _clank(rng), -10.0, "CLANK: the jaws are home")
    put("D4-clank", "jaw_home", _squelch(rng, 0.25, 200, 1600), -23.0, "a splat of grease", -0.05)
    put("D4-clank", "pulled", _thud(rng, 65.0, 0.4, 250.0, 0.6), -21.0, "a pull that moves nothing")
    one_shot(W(4, "plunger") + 0.12, _sweep(rng, 2800, 900, 0.40, 0.4), -24.0, "the plunger slides", by["D5-plunger"])
    put("D5-plunger", "plunger_locked", _ring(((1600, 0.5), (2380, 0.2)), 0.25, 0.04) + np.pad(_thud(rng, 130.0, 0.24, 400.0, 1.0), (0, int(0.25 * SR) - int(0.24 * SR))), -17.0, "the plunger clicks home")
    put("D5-plunger", "plunger_locked", _spring(rng), -26.0, "its spring", -0.03)
    one_shot(W(4, "hand") + 0.24, _click(rng, 10, 3100.0), -26.0, "the safety latch", by["D6-release"])
    put("D6-release", "handle_pulled", _sweep(rng, 600, 1900, 0.28, 0.5), -23.0, "the handle slides", 0.14)
    put("D6-release", "handle_pulled", _thud(rng, 110.0, 0.25, 180.0, 1.0), -21.0, "the handle's stop", -0.13)
    for k in (0.0, 0.45):
        one_shot(W(4, "escape") + 0.02 + k, _thud(rng, 65.0, 0.4, 250.0, 0.7), -18.0, "a tug: nothing moves", by["D7-nohand"])
    # five: the mistake
    start("E1-high", _hiss(rng, 0.6, 0.18), -25.0, "the brakes let go", 0.05)
    a, b = W(5, "skates") - 0.10, W(5, "top") + 0.10
    n = int((b - a) * SR)
    q = np.arange(n) / SR
    skate = _band_noise(n, 1200, 4000, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * q)) + 0.8 * _band_noise(n, 90, 260, rng) + 0.12 * np.sin(2 * np.pi * np.cumsum(1500 + 60 * np.sin(2 * np.pi * 3.1 * q)) / SR)
    one_shot(a, skate * np.minimum(1, np.minimum(q / 0.05, (q[-1] - q) / 0.10 + 1e-6)), -21.0, "the pin's head skates over the plate", by["E2-skate"])
    put("E3-air", "jaws_empty", _ring(((380, 0.7), (760, 0.5)), 0.14, 0.022) + np.pad(_click(rng, 8, 900.0), (0, int(0.14 * SR)))[: int(0.14 * SR)], -15.0, "a hollow snap: nothing in the jaws")
    put("E5-drop", "dropped", _boom(rng), -12.0, "the nose lands on its legs", -0.04)
    put("E6-tug", "tugged", _creak(rng, 58, 84, 0.9), -18.0, "the frame takes the strain")
    put("E6-tug", "tugged", _thud(rng, 62.0, 0.45, 210.0, 0.7), -18.0, "the slack comes out")
    start("E7-flash", _click(rng, 10, 2600.0), -23.0, "the torch clicks on", 0.28)
    # six: both ways
    start("F1-highway", _sweep(rng, 500, 3500, 0.45, 0.6), -26.0, "back on the road")
    put("F2-pushpull", "pushed", _thud(rng, 58.0, 0.45, 130.0, 0.8), -17.0, "it pushes")
    put("F2-pushpull", "pulled", _thud(rng, 72.0, 0.40, 150.0, 1.0), -17.0, "it pulls")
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


CEILING_DB = -2.7  # the limiter works on samples; the true peak between them stands a little higher and must stay under -2.0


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
    mix = limit(narr + db(sfx_gain_db) * fx, ceiling_db=CEILING_DB)
    write_wav(out_dir / "mix.wav", mix)
    for _ in range(3):
        i_lufs, _tp = lufs(out_dir / "mix.wav")
        if abs(i_lufs - target_lufs) < 0.3:
            break
        mix = limit(mix * db(target_lufs - i_lufs), ceiling_db=CEILING_DB)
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
