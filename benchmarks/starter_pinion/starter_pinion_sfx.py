"""EP.83. All made here, nothing downloaded: a starter cranking an engine (the film's own sound: its whine climbs and is cut the moment the
engine catches), gears that tick past, a solenoid's thunk, teeth on teeth, a roller clutch's dry zip, a motor run up far too fast, and the
sting on the last name. Each one-shot sits on the frame its event flips (starter_pinion_timeline.events) or its count goes up, and every
sound is ducked under the words (EP.67's rule, measured word by word)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _whoosh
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
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.starter_pinion import starter_pinion_geom as G
from benchmarks.starter_pinion import starter_pinion_timeline as tl

BEATS = 112  # (seven rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (10, "overrunning")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0
CHUG_HZ = 5.0  # compressions a second of a four-cylinder engine cranked at 150 rpm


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


def _word_left(at: float) -> float:
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for w in tl.words(k):
            if w["start"] <= at < w["end"]:
                return w["end"] - at
    return 0.0


# ---------------------------------------------------------------- the sounds


def _click(rng, f: float = 1500.0) -> np.ndarray:
    """A small steel part landing on its seat."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t / d) for k, a, d, p in ((1.0, 1.0, 0.020, 0.0), (1.83, 0.5, 0.013, 1.0), (2.71, 0.35, 0.008, 2.0)))
    return 0.5 * ring + 0.8 * _band_noise(n, 1200, 7000, rng) * _env(n, 0.0005, 0.006)


def _thump(rng) -> np.ndarray:
    """A heavy part home on its seat: one low solid hit."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(52 + 70 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.10) + 0.35 * _band_noise(n, 200, 2400, rng) * _env(n, 0.001, 0.02)


def _clack(rng) -> np.ndarray:
    """Two hardened teeth meeting end on: a hard knock with a short ring."""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((640.0, 1.0, 0.030), (1730.0, 0.6, 0.018), (3910.0, 0.35, 0.009)))
    return ring + 0.9 * _band_noise(n, 900, 6000, rng) * _env(n, 0.0004, 0.007)


def _ring(f: float, seconds: float = 0.9) -> np.ndarray:
    """Something thin and hard tapped once: a few partials, bright and short."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in ((1.0, 1.0, 0.22), (2.76, 0.55, 0.13), (5.40, 0.30, 0.07))) * np.minimum(t / 0.001, 1.0)


def _slide(rng, seconds: float, lo: float = 700.0, hi: float = 5200.0) -> np.ndarray:
    """Greased metal sliding on metal."""
    n = int(seconds * SR)
    return _band_noise(n, lo, hi, rng) * np.hanning(n) ** 0.6


def _twang(rng, seconds: float = 0.5) -> np.ndarray:
    """A coil spring let go."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    wob = np.sin(2 * np.pi * np.cumsum(210 + 60 * np.exp(-t / 0.05) + 26 * np.sin(2 * np.pi * 31 * t)) / SR)
    return (wob + 0.4 * np.sin(2 * np.pi * 655 * t)) * np.exp(-t / (0.32 * seconds)) * np.minimum(t / 0.0015, 1.0)


def _zip(rng, up: bool, seconds: float = 0.34) -> np.ndarray:
    """The roller clutch: six rollers running up their ramps one after another, dry and quick (up: they come free)."""
    n = int(seconds * SR)
    out = np.zeros(n + int(0.05 * SR))
    for k in range(12):
        u = k / 11
        at = int((u ** (0.7 if up else 1.5)) * (n - 1))
        m = int(0.03 * SR)
        t = np.arange(m) / SR
        f = 1500 + 1500 * (u if up else 1 - u)
        tick = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.004) + 0.5 * _band_noise(m, 2000, 9000, rng) * _env(m, 0.0003, 0.004)
        out[at:at + m] += (0.5 + 0.5 * (1 - u if up else u)) * tick[: len(out) - at]
    return out


def _whine_up(seconds: float, f0: float, f1: float) -> np.ndarray:
    """An electric motor run up: its pitch climbs with its speed."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
    return (np.sin(ph) + 0.4 * np.sin(2 * ph + 0.6) + 0.25 * np.sin(3 * ph + 1.4)) * np.minimum(u / 0.05, 1.0) * np.minimum((1 - u) / 0.12, 1.0)


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


def _counts(rows, key: str, segment: str) -> list[float]:
    """The film seconds at which a count (a painted tick, a try) goes up by one inside a shot."""
    return [b["t"] for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] == segment and math.floor(b[key] + 1e-6) > math.floor(a[key] + 1e-6)]


def _moves(rows, key: str, segment: str) -> tuple[float, float]:
    """(from, to) in film seconds: a number of the pose is changing inside a shot. What moves is heard for as long as it is seen to move."""
    mine = [r for r in rows if r["segment"] == segment]
    steps = [(a["t"], b["t"]) for a, b in zip(mine, mine[1:]) if abs(b[key] - a[key]) > 1e-3]
    return steps[0][0], steps[-1][1]


CUES = {  # shot: what is heard in it (docs/episodes/ep83-plan.md prints this table)
    "A1-hook": "the starter's cranking whine climbing, the engine turning over, morning air", "A2-dive": "a whoosh into the cutaway, the crank running on underneath", "B1-muscle": "a low engine hum, the gears' whirr", "B2-gears": "the gears' whirr",
    "B3-teeth": "ten ticks, then the counter's climb and a click as it fills", "C1-ratio": "thirteen quick ticks and one low one", "C2-planetary": "a finer gear whine", "C3-six": "the ratio needle's tick, a low tone",
    "D1-meet": "a slow slide, a clack as the teeth meet", "D2-play": "a clear ping as the dimension line closes", "D3-headon": "seven hard clacks and three soft slides", "E1-solenoid": "the solenoid's thunk, a spring pressed together",
    "E2-turns": "the contact's clack, the motor spinning up", "E3-drop": "a click and a spring's snap", "E4-helix": "a screw's slide, a clunk as the teeth are home", "F1-fire": "the engine catches: the cranking whine is cut and the revs rise",
    "F2-drag": "the motor's whine climbing", "F3-30k": "the whine at its peak, a hard tick as the needle stops", "G1-500": "a blur of ticks", "G2-idle": "two tones, a low one and a high one", "G3-switchoff": "a switch's click, the current's hum gone, the whine still climbing",
    "H1-clutch": "a small spring's ring", "H2-lock": "the rollers' zip into their jam, a clack", "H3-free": "the rollers' zip out, a light free whirr", "I1-letgo": "the switch springing back", "I2-cutout": "the contact letting go, the plunger's clack",
    "I3-spring": "a spring's twang, the drive's slide home, the gear running down", "J1-pinion": "a small ping with the name", "J2-ring": "a small ping with the name", "J3-clutch": "the reveal's sting on the last name", "J4-how": "the crank, then the engine idling, morning air",
    "J5-gears": "the gears' whirr", "J6-win": "the rollers' zip out, a free whirr", "J7-loop": "the crank's whine starting again, into frame 0's own",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(8383)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue, hits = (np.zeros(n_samples) for _ in range(5))
    events: list[dict] = []
    segs, rows = _states()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)

    def ev(at, what, s=None):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None})

    def one_shot(at: float, sig: np.ndarray, gain_db: float, what: str, s):
        mid = _word_left(at) > 0.15
        g = db(gain_db + (MID_WORD_DB if mid else 0.0))
        i, j = max(0, int((at - 1.5) * SR)), min(n_samples, int(at * SR) + len(sig) + 2)  # (where it sounds, and the duck's run-up)
        ride, t = np.zeros(n_samples), t_film[i:j]
        _place(ride, at, sig, g)
        own = np.where(t < at, speaking[i:j], _speaking(t, after=at))
        hits[i:j] += ride[i:j] * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    def level(fn, smooth=0.06):
        """A value of every frame as a sample-by-sample level, eased over the cuts; the film's two ends are one."""
        v = np.array([float(fn(r)) for r in rows])
        k = np.hanning(max(3, int(smooth * 2 * tl.FPS) | 1))
        k /= k.sum()
        v = np.convolve(np.pad(v, len(k), mode="wrap"), k, "same")[len(k):-len(k)]
        return np.interp(t_film * tl.FPS, np.arange(len(v)), v)

    by = {s["label"]: s for s in segs}
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    outside = lambda r: r["set"] == "car"  # noqa: E731

    def tone(hz, partials):
        """A tone whose pitch follows a level; its phase meets itself at the loop."""
        ph = 2 * np.pi * np.cumsum(np.maximum(hz, 1.0)) / SR
        ph *= 2 * np.pi * round(ph[-1] / (2 * np.pi)) / ph[-1]
        return sum(a * np.sin(k * ph + p) for k, a, p in partials)

    amb += 0.40 * _band_noise(n_samples, 60, 420, rng) + 0.16 * _band_noise(n_samples, 900, 3800, rng)  # the workshop
    air = level(lambda r: 1.0 if outside(r) else 0.0, 0.12)
    amb += 0.9 * air * _band_noise(n_samples, 1800, 7000, rng) * (0.55 + 0.45 * np.sin(2 * np.pi * whole(0.23) * t_film))  # morning air
    # the crank: the film's own sound. In the car and just inside it, and once more at the end, into frame 0
    late = {id(r): (0.80 + 0.20 * min(1.0, r["t"] / 1.0) if r["segment"] == tl.HOOK else 0.80 * r["shake"] if r["segment"] == tl.LOOP else 0.85) for r in rows}
    crank = level(lambda r: {tl.HOOK: 1.0, "A2-dive": 0.55, tl.WIDE: max(0.0, r["shake"] - 0.28) / 0.72, tl.LOOP: max(0.0, r["shake"] - 0.28) / 0.72}.get(r["segment"], 0.0))
    chug = 0.55 + 0.45 * np.sin(2 * np.pi * whole(CHUG_HZ) * t_film)
    scene += crank * db(-23.5) * (0.35 + 0.65 * chug) * tone(420.0 * level(lambda r: late[id(r)], 0.10), ((1, 1.0, 0.0), (2, 0.45, 0.7), (3, 0.28, 1.9), (5, 0.12, 0.4)))
    scene += crank * db(-21.0) * chug * _band_noise(n_samples, 40, 260, rng)
    # an engine that runs by itself: the car's idle, and beside the cutaway from the sixth line on
    runs = level(lambda r: 1.0 if r["segment"] in (tl.WIDE, tl.LOOP) and r["shake"] < 0.6 else 0.62 * r["haze"] if r["segment"] in ("F1-fire", "F2-drag", "F3-30k", "G2-idle", "G3-switchoff") else 0.25 if r["set"] == "engine" else 0.0, 0.10)
    scene += runs * db(-25.0) * (np.sin(2 * np.pi * whole(33) * t_film) + 0.6 * np.sin(2 * np.pi * whole(66) * t_film + 0.8) + 0.5 * _band_noise(n_samples, 40, 300, rng))
    # gears in mesh: a whirr with their teeth in it
    meshed = level(lambda r: 1.0 if r["set"] in ("unit", "engine") and r["segment"][0] in "BCJ" else 0.0)
    scene += meshed * db(-33.0) * (0.7 + 0.3 * np.sin(2 * np.pi * whole(17) * t_film)) * tone(level(lambda r: 410.0 if r["segment"].startswith("C") else 185.0, 0.10), ((1, 1.0, 0.0), (2, 0.5, 0.7), (3, 0.22, 1.9)))
    scene += level(lambda r: 1.0 if r["segment"] in ("H3-free", "J6-win") and r["free"] > 0.5 else 0.0) * db(-33.0) * tone(level(lambda r: 300.0, 0.1), ((1, 1.0, 0.0), (3, 0.4, 0.4)))
    # the motor driven far past its own speed: its pitch is the picture's needle where there is one
    fast = {"F2-drag": lambda r: 0.30 + 0.45 * r["back"][1], "F3-30k": lambda r: 0.55 + 0.45 * r["rpm"], "G1-500": lambda r: 1.0, "G2-idle": lambda r: 0.9, "G3-switchoff": lambda r: 0.80 + 0.25 * (1.0 - r["amps"])}
    speed = level(lambda r: fast[r["segment"]](r) if r["segment"] in fast else 0.30, 0.10)
    scene += level(lambda r: 1.0 if r["segment"] in fast else 0.0) * db(-31.0) * speed * tone(1250.0 * speed, ((1, 1.0, 0.0), (2, 0.35, 0.7), (0.5, 0.5, 0.2)))
    scene += level(lambda r: 1.0 if r["segment"] == "G1-500" else 0.0) * db(-27.0) * _band_noise(n_samples, 2200, 8200, rng) * np.maximum(0, np.sin(2 * np.pi * whole(50) * t_film)) ** 4  # ticks too quick to tell apart
    # the current's hum
    scene += level(lambda r: r["amps"] if r["segment"] in ("E2-turns", "G3-switchoff", "I2-cutout") else 0.0, 0.04) * db(-32.0) * (np.sin(2 * np.pi * whole(100) * t_film) + 0.5 * np.sin(2 * np.pi * whole(300) * t_film + 0.3))
    # what the picture shows on a frame is heard on that frame
    for name, to, sig, gain, what, only in [
        ("counted_all", True, _click(rng, 1900.0), -17.0, "the counter is full", None), ("six", True, _click(rng, 1300.0), -17.0, "the needle stops at its mark", None), ("met", True, _clack(rng), -14.5, "the teeth meet end on", ("D1-meet",)), ("measured", True, _ring(1480.0, 0.7), -19.0, "the dimension line closes", None),
        ("pushed", True, _thump(rng), -14.0, "the solenoid pulls in", ("E1-solenoid",)), ("contact", True, _clack(rng), -15.0, "the contact shuts", ("E2-turns",)), ("dropped", True, _click(rng, 1100.0), -14.0, "a tooth drops into a gap", ("E3-drop",)), ("home", True, _thump(rng), -12.5, "the teeth are home", ("E4-helix",)),
        ("fired", True, _thump(rng), -12.0, "the engine catches", ("F1-fire",)), ("past", True, _click(rng, 2100.0), -16.0, "the needle hits its stop", ("F3-30k",)), ("contact", False, _click(rng, 1700.0), -14.0, "the contact opens", ("G3-switchoff", "I2-cutout")),
        ("jammed", True, _clack(rng), -15.0, "the rollers jam", ("H2-lock",)), ("let_go", True, _click(rng, 1500.0), -15.0, "the switch springs back", ("I1-letgo",)), ("let_go", False, _click(rng, 1500.0), -15.0, "the switch springs back", ("I1-letgo",)), ("returned", True, _thump(rng), -15.0, "the drive is back at rest", ("I3-spring",)),
    ]:
        for t, label in _onsets(rows, name, to):
            if only is None or label in only:
                one_shot(t - 0.02, sig, gain, what, by[label])
    for label, key, hz, gain, what in (("B3-teeth", "n_pin", 1750.0, -20.0, "a tooth is counted"), ("C1-ratio", "n_ratio", 1600.0, -20.0, "a turn of the little gear")):
        for t in _counts(rows, key, label):
            one_shot(t - 0.01, _click(rng, hz), gain, what, by[label])
    hit, soft = _clack(rng), _slide(rng, 0.20, 900, 4200)
    for k, t in enumerate(_counts(rows, "trial", "D3-headon")):
        one_shot(t - 0.03, hit if G.TRIALS[k] else soft, -15.5 if G.TRIALS[k] else -20.0, "tooth on tooth" if G.TRIALS[k] else "a gap: it slides in", by["D3-headon"])
    for label, after, sig, gain, what in [
        ("A2-dive", 0.0, _whoosh(0.5, rng, 300, 6000), -19.0, "a whoosh into the cutaway"), ("C1-ratio", None, _ring(330.0, 0.6), -19.0, "one turn of the big ring"), ("C3-six", 0.06, _ring(262.0, 0.8), -21.0, "a low tone"),
        ("E2-turns", 0.28, _whine_up(1.1, 180.0, 620.0), -22.0, "the motor spins up"),
        ("G2-idle", 0.05, _ring(131.0, 0.8), -19.0, "a low tone: idle"), ("G2-idle", 0.62, _ring(1976.0, 0.6), -22.0, "a high one: the motor"), ("H1-clutch", 0.06, _ring(1245.0, 0.5), -22.0, "a small spring rings"),
        ("J1-pinion", None, _ring(880.0, 0.6), -20.0, "a small ping with the name"), ("J2-ring", None, _ring(988.0, 0.6), -20.0, "a small ping with the name"),
    ]:
        at = by[label]["t1"] - 0.16 if label == "C1-ratio" else by[label]["t0"] + (0.04 if after is None else after)
        one_shot(at, sig, gain, what, by[label])
    for label, key, sound in [  # a movement's own sound: as long as the movement
        ("D1-meet", "tp", lambda a, b: [(a, _slide(rng, b - a, 400, 2600), -21.0, "the drive slides along its shaft")]),
        ("E1-solenoid", "tc", lambda a, b: [(a, _slide(rng, b - a, 900, 3600), -20.0, "the spring is pressed together")]),
        ("E4-helix", "tp", lambda a, b: [(a, _slide(rng, b - a, 700, 3800), -21.0, "the drive screws home along the helix")]),
        ("F1-fire", "haze", lambda a, b: [(a, _whine_up(0.62, 420.0, 900.0), -23.0, "the revs rise")]),
        ("I2-cutout", "tc", lambda a, b: [(b - 0.02, _clack(rng), -17.0, "the plunger comes back")]),
        ("I3-spring", "tc", lambda a, b: [(a, _twang(rng), -17.0, "the return spring"), (a, _slide(rng, b - a, 600, 3600), -20.0, "the drive slides back"), (a + 0.05, _whine_up(0.8, 700.0, 170.0), -24.0, "the little gear runs down")]),
    ]:
        for at, sig, gain, what in sound(*_moves(rows, key, label)):
            one_shot(at, sig, gain, what, by[label])
    for t, label in _onsets(rows, "dropped"):
        if label == "E3-drop":
            one_shot(t + 0.01, _twang(rng, 0.28), -18.0, "the meshing spring snaps it in", by[label])
    for label, up in (("H2-lock", False), ("H3-free", True), ("J6-win", True)):
        for t, where in _onsets(rows, "rolling", up):
            if where == label:
                one_shot(t - (0.10 if up else 0.18), _zip(rng, up), -15.0, "the rollers run out of their jam" if up else "the rollers run up into their jam", by[label])
    for s in segs:
        if s["shot"].get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {s['shot']['out']} cut", s)

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    events.append({"film_s": round(t_reveal, 3), "sound": "signature reveal sting", "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"])})

    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(kn, 0.002, 0.11)
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(BEATS):
        _place(music, bt * beat, kick, 1.0)
        _place(music, bt * beat + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-30)
    ev(0.0, f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm)")
    ev(0.0, "the starter's cranking whine, already up on frame 0", by[tl.HOOK])
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    hold = _hold(n_samples, 0.004, 0.004)
    return {"music": music, "amb": amb * db(-30) * under, "fx": (scene * under + cue * under_cue) * hold + hits}, events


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
    ceiling = -2.6  # (sample peaks: the true peak between them runs up to half a decibel higher, and must stay at -2 dB or under)
    for _ in range(5):
        i_lufs, tp = lufs(out_dir / "mix.wav")
        if abs(i_lufs - target_lufs) < 0.3 and tp <= -2.0:
            break
        ceiling -= max(0.0, tp + 2.0) if abs(i_lufs - target_lufs) < 0.3 else 0.0
        mix = limit(mix * db(target_lufs - i_lufs), ceiling_db=ceiling)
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
