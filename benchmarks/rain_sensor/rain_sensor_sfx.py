"""EP.84. All made here, nothing downloaded: rain on a car's roof and glass, the wipers' rubber sweeping over it with their motor underneath (the film's own
sound: wet at the start, a dry scrape near the end, wet again over the loop's seam), the light's short bright ping wherever it turns or lands, a
drop's plop, the lamp's ticks, and the sting on the last name.

Each one-shot sits on the frame its event flips (rain_sensor_timeline.events) or its count goes up, the wipers are heard as fast as they are seen to
move, and every sound is ducked under the words (EP.67's rule, measured word by word)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _whoosh
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.rain_sensor import rain_sensor_car as C
from benchmarks.rain_sensor import rain_sensor_geom as G
from benchmarks.rain_sensor import rain_sensor_timeline as tl
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.synchronizer.sync_sfx import _click, _ring, _slide, _thump

MUSIC_BEATS = 96  # (six rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (tl.NAMED_IN, "optical")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0
PING = 1760.0  # Hz: the light's own note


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


def _plop(rng, f: float = 520.0) -> np.ndarray:
    """A drop landing on glass: a tap, and a short note that runs up as the water closes."""
    n = int(0.20 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * (1 - np.exp(-t / 0.045)))) / SR) * np.exp(-t / 0.050) * np.minimum(t / 0.002, 1.0) + 0.5 * _band_noise(n, 1500, 7000, rng) * _env(n, 0.0005, 0.006)


def _muffled(f: float, seconds: float = 0.5) -> np.ndarray:
    """The light's note on its way out: it sinks, and its top goes first."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (0.55 + 0.45 * np.exp(-t / 0.12))) / SR
    return (np.sin(ph) + 0.5 * np.sin(2 * ph) * np.exp(-t / 0.05)) * np.exp(-t / 0.16) * np.minimum(t / 0.002, 1.0)


def _chirp(f: float = 2400.0) -> np.ndarray:
    """The lamp on for a moment: a tick with a pitch."""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.009) * np.minimum(t / 0.0008, 1.0)


def _hiss(rng, seconds: float = 0.5) -> np.ndarray:
    """Air getting in."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    return _band_noise(n, 2600, 9000, rng) * np.minimum(u / 0.04, 1.0) * (1 - u) ** 1.6


def _sour(seconds: float = 0.42) -> np.ndarray:
    """Something is wrong: two notes too near each other, low and short."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 311 * t) + np.sin(2 * np.pi * 330 * t) + 0.3 * np.sin(2 * np.pi * 622 * t)) * np.exp(-t / (0.35 * seconds)) * np.minimum(t / 0.004, 1.0)


def _flop(rng) -> np.ndarray:
    """A blade's rubber turning over at the end of its stroke."""
    n = int(0.10 * SR)
    return _band_noise(n, 180, 1400, rng) * _env(n, 0.002, 0.018)


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and a["stage"] == b["stage"] and b["events"][name] == to and a["events"][name] != to]


def _counts(rows, key: str, segment: str) -> list[float]:
    """The film seconds at which a count (a bead) goes up by one inside a shot."""
    return [b["t"] for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] == segment and math.floor(b[key] + 1e-6) > math.floor(a[key] + 1e-6)]


def _moves(rows, key: str, segment: str) -> tuple[float, float]:
    """(from, to) in film seconds: a number of the pose is changing inside a shot. What moves is heard for as long as it is seen to move."""
    mine = [r for r in rows if r["segment"] == segment]
    steps = [(a["t"], b["t"]) for a, b in zip(mine, mine[1:]) if abs(b[key] - a[key]) > 1e-3]
    return steps[0][0], steps[-1][1]


def turns(rows) -> list[float]:
    """The film seconds at which the blades turn round in the pictures that show them."""
    s = [C.stroke(r["wipe"]) for r in rows]
    return [b["t"] for a, b, c, p, q, r in zip(rows, rows[1:], rows[2:], s, s[1:], s[2:]) if a["set"] == b["set"] == c["set"] == "street" and a["segment"] == b["segment"] == c["segment"] and (q - p) * (r - q) < 0]


CUES = {  # shot: what is heard in it (docs/episodes/ep84-plan.md prints this table)
    "A1-hook": "rain on the roof and the glass, the wipers' wet rubber sweep and their motor, already up on frame 0", "A2-dive": "a whoosh into the glass, the rain going dull behind it, a slide as the cut opens", "B1-notcamera": "a hard click as the camera is struck out, the lamp's tick",
    "B2-beam45": "a soft whoosh of light, a ping where it lands", "B3-at45": "a thin glass ping as the angle closes", "B4-mirror": "the bright ping of the light turned back", "B5-photodiode": "a tick at the detector and a clean tone that rises with the line",
    "C1-drop": "one drop's plop", "C2-bends": "a water chime as the light bends out", "C3-angle": "a tone that climbs with the angle, a tick as it passes the ray", "C4-41to62": "the tone climbing on, a click where it stays", "C5-45fail": "the light's ping, muffled, on its way out",
    "D1-less": "a drop's plop for each step down, the tone falling with the line", "D2-faster": "a relay's tick, the same wipers sweeping twice as fast in the rain", "E1-sunlight": "a warm wash coming up, ten ticks for ten beads", "E2-photons": "the wash, close",
    "E3-pulse": "the wash and the lamp's ticks, one for every pulse", "E4-cancel": "the wash filtered away, a click as the windows catch the pulses", "F1-air": "air hissing in, a sour low note", "F2-pad": "the gel's soft slide, the springs' click, a small ping as the light is back",
    "G1-tir": "the ping with the name", "G2-sensor": "the reveal's sting on the name", "H1-swap": "the sensor's click on new glass, a tiny tick for the bubble", "H2-bubble": "a pop and the sour note, the tone falling with the line", "H3-drywipers": "the same sweep as a dry scrape, sunny air",
    "H4-loop": "the rain back, the wet sweep running on into frame 0's own",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(8484)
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

    def tone(hz, partials):
        """A tone whose pitch follows a level; its phase meets itself at the loop."""
        ph = 2 * np.pi * np.cumsum(np.maximum(hz, 1.0)) / SR
        ph *= 2 * np.pi * round(ph[-1] / (2 * np.pi)) / ph[-1]
        return sum(a * np.sin(k * ph + p) for k, a, p in partials)

    amb += 0.40 * _band_noise(n_samples, 60, 420, rng) + 0.14 * _band_noise(n_samples, 900, 3800, rng)  # the dark studio's room
    street = lambda r: r["set"] == "street"  # noqa: E731
    wet = lambda r: street(r) and r["wet_day"]  # noqa: E731
    amb += 0.8 * level(lambda r: float(street(r) and not r["wet_day"]), 0.10) * _band_noise(n_samples, 1800, 7000, rng) * (0.55 + 0.45 * np.sin(2 * np.pi * whole(0.23) * t_film))  # open air on a dry day
    # the rain: a steady patter with single taps in it; it goes dull as the lens runs into the glass, and stays behind the glass until the cut is open
    near = lambda r: (1.0 if r["segment"] != tl.DIVE_SHOT else max(0.25, 1.0 - 0.75 * (r["t"] - by[tl.DIVE_SHOT]["t0"]) / (tl.opens() - by[tl.DIVE_SHOT]["t0"]))) if wet(r) else 0.0  # noqa: E731
    rain = level(near, 0.08)
    scene += rain * db(-27.5) * (_band_noise(n_samples, 1200, 8500, rng) * (0.80 + 0.20 * np.sin(2 * np.pi * whole(0.7) * t_film)) + 0.8 * _band_noise(n_samples, 250, 1100, rng))
    taps = np.zeros(n_samples)
    for at in np.sort(rng.uniform(0.0, film_s - 0.03, int(34 * film_s))):
        m = int(0.018 * SR)
        _place(taps, at, _band_noise(m, 1400, 6500, rng) * _env(m, 0.0004, 0.0035), float(rng.uniform(0.3, 1.0)))
    scene += rain * db(-21.5) * taps
    scene += level(lambda r: 0.55 if r["segment"] == tl.DIVE_SHOT else 0.0, 0.10) * db(-27.0) * _band_noise(n_samples, 90, 480, rng)  # (the same rain, from inside the car)
    # the wipers, as fast as they are seen to move: rubber over wet glass (up the glass brighter than down), the motor's hum, a flop at each end
    s = np.array([C.stroke(r["wipe"]) for r in rows])
    speed = {id(r): abs(float(v)) * tl.FPS for r, v in zip(rows, np.gradient(s))}
    upward = {id(r): float(v) > 0 for r, v in zip(rows, np.gradient(s))}
    top = max(speed[id(r)] for r in rows if r["segment"] == tl.HOOK)
    swing = lambda r: min(1.6, speed[id(r)] / top) * near(r)  # noqa: E731
    scene += level(lambda r: swing(r) * upward[id(r)], 0.045) * db(-20.5) * _band_noise(n_samples, 700, 4600, rng)
    scene += level(lambda r: swing(r) * (not upward[id(r)]), 0.045) * db(-21.5) * _band_noise(n_samples, 420, 2700, rng)
    scene += level(lambda r: near(r) + 0.8 * (street(r) and not r["wet_day"]), 0.06) * db(-31.0) * tone(level(lambda r: 96.0 if r["segment"] != tl.QUICK else 96.0 * r["rate"] / (tl.WIPES / film_s) ** 1.0 * 0.5 + 48.0, 0.10), ((1, 1.0, 0.0), (2, 0.6, 0.7), (4, 0.25, 1.9)))
    # the same sweep on dry glass: it sticks and slips
    dry = level(lambda r: min(1.6, speed[id(r)] / top) if street(r) and not r["wet_day"] else 0.0, 0.045)
    slip = np.maximum(0.0, np.sin(2 * np.pi * np.cumsum(34.0 + 30.0 * dry) / SR)) ** 2
    scene += dry * db(-24.0) * (0.35 + 0.65 * slip) * (0.55 * tone(560.0 + 420.0 * dry, ((1, 1.0, 0.0), (2, 0.6, 0.4), (3, 0.45, 1.3), (5, 0.2, 2.0))) + 0.9 * _band_noise(n_samples, 900, 5200, rng))
    for at in turns(rows):
        _place(scene, at - 0.01, _flop(rng), db(-17.0))
    # the light: a thin steady note under the cutaway, its pitch the detector's level where the chart shows it, the critical angle where that swings
    bench = lambda r: r["set"] == "bench"  # noqa: E731
    lit = level(lambda r: 0.8 * r["home"] * (r["reach"] >= 0.99) + 0.25 * r["rise"] if bench(r) else 0.0, 0.08)
    scene += lit * db(-37.0) * tone(level(lambda r: 440.0 * (0.72 + 0.28 * r["level"] / 0.92) if bench(r) and r["level"] > 0 and r["segment"] in ("B5-photodiode", "D1-less", "H2-bubble") else 440.0, 0.08), ((1, 1.0, 0.0), (2, 0.35, 0.7), (3, 0.12, 1.9)))
    scene += level(lambda r: 1.0 if r["segment"] in ("C3-angle", "C4-41to62") and G.DRY + 0.05 < r["arc"] < G.WET - 0.05 else 0.0, 0.05) * db(-29.0) * tone(level(lambda r: 260.0 * 2 ** ((r["arc"] - G.DRY) / (G.WET - G.DRY) * 1.5), 0.05), ((1, 1.0, 0.0), (2, 0.3, 0.7)))
    # the sun: a warm wash that comes up with its light and is filtered away with its level on the chart
    sun = level(lambda r: {"E1-sunlight": min(1.0, r["sun_reach"]), "E2-photons": 1.0, "E3-pulse": 0.8, "E4-cancel": 0.8 * r["wash_lit"]}.get(r["segment"], 0.0) if r["sun"] > 0 else 0.0, 0.08)
    scene += sun * db(-28.0) * (_band_noise(n_samples, 300, 2400, rng) + 0.5 * np.sin(2 * np.pi * whole(174.6) * t_film) + 0.35 * np.sin(2 * np.pi * whole(261.6) * t_film + 0.9))
    # what the picture shows on a frame is heard on that frame
    for name, sig, gain, what, only in [
        ("crossed", _click(rng, 1100.0), -14.0, "the camera is struck out", ("B1-notcamera",)), ("lit", _chirp(), -16.0, "the lamp comes on", ("B1-notcamera",)), ("landed", _ring(PING, 0.6), -20.0, "the light lands on the glass's outer face", ("B2-beam45",)), ("measured", _ring(1.5 * PING, 0.5), -21.0, "the angle closes at 45 degrees", ("B3-at45",)),
        ("mirrored", _ring(PING, 0.9), -17.0, "the light is turned back", ("B4-mirror",)), ("received", _click(rng, 1900.0), -17.0, "it lands on the detector", ("B5-photodiode",)), ("wet", _plop(rng), -14.0, "a drop settles", ("C1-drop",)), ("bent", _ring(0.75 * PING, 0.7), -19.0, "the light is out through the water", ("C2-bends",)),
        ("widened", _click(rng, 2100.0), -18.0, "the angle passes the 45 degree ray", ("C3-angle",)), ("locked", _click(rng, 1400.0), -15.0, "the angle stays at 61.6 degrees", ("C4-41to62",)), ("lost", _muffled(PING), -17.0, "the light is lost through the drop", ("C5-45fail",)),
        ("fast", _click(rng, 1700.0), -14.0, "a relay: the wipers go over to their faster speed", (tl.QUICK,)), ("own", _click(rng, 1600.0), -15.0, "the windows catch the pulses", ("E4-cancel",)), ("gapped", _sour(), -19.0, "the light is lost in the gap", ("F1-air",)),
        ("pressed_on", _thump(rng), -17.0, "the sensor is pressed on", ("F2-pad",)), ("driven_out", _ring(PING, 0.5), -20.0, "the light is back: no air left", ("F2-pad",)), ("seated", _click(rng, 1200.0), -15.0, "the sensor sits on new glass", ("H1-swap",)), ("trapped", _chirp(3100.0), -19.0, "a bubble stays in the gel", ("H1-swap",)), ("faked", _sour(), -18.0, "the bubble throws the light about", ("H2-bubble",)),
    ]:
        for t, label in _onsets(rows, name):
            if label in only:
                one_shot(t - 0.02, sig, gain, what, by[label])
    for k, t in enumerate(_counts(rows, "beads", "E1-sunlight"), 1):
        one_shot(t - 0.01, _click(rng, 1500.0 if k < 10 else 2300.0), -21.0, "a bead of the sun's" if k < 10 else "the lamp's own bead", by["E1-sunlight"])
    for key, begins in (("drop2", tl.second_drop()), ("drop3", tl.third_drop())):
        one_shot(begins + 0.02, _plop(rng, 480.0 if key == "drop2" else 430.0), -16.0, "another drop", by["D1-less"])
    ends = by["E4-cancel"]["t1"]
    k = 0
    while tl.pulse_start() + k * tl.PULSE_FRAMES / tl.FPS < ends - 0.05:  # (one tick for every pulse that leaves the lamp)
        t = tl.pulse_start() + k * tl.PULSE_FRAMES / tl.FPS
        one_shot(t, _chirp(), -20.0, "the lamp's pulse", next(s for s in segs if s["t0"] <= t < s["t1"]))
        k += 1
    for label, after, sig, gain, what in [
        (tl.DIVE_SHOT, 0.10, _whoosh(0.75, rng, 250, 5200), -19.0, "a whoosh into the glass"), ("B2-beam45", 0.02, _whoosh(0.45, rng, 700, 7000), -24.0, "the light goes up into the glass"), ("F1-air", 0.0, _hiss(rng), -20.0, "air gets in"), ("G1-tir", 0.06, _ring(PING, 0.8), -18.0, "a ping with the name"),
        ("H2-bubble", 0.10, _plop(rng, 900.0), -19.0, "the bubble, close"),
    ]:
        one_shot(by[label]["t0"] + after, sig, gain, what, by[label])
    for label, key, sound in [  # a movement's own sound: as long as the movement
        (tl.DIVE_SHOT, "sweep", lambda a, b: [(a, _slide(rng, b - a, 500, 3600), -21.0, "the housing's near half goes")]),
        ("F2-pad", "pad_y", lambda a, b: [(a, _slide(rng, max(0.2, b - a), 180, 1100), -18.0, "the gel slides in")]),
        ("F2-pad", "spring", lambda a, b: [(b - 0.02, _click(rng, 1900.0), -16.0, "the springs close")]),
        ("H1-swap", "spring", lambda a, b: [(b - 0.02, _click(rng, 1900.0), -17.0, "the springs close")]),
    ]:
        mine = [r for r in rows if r["segment"] == label and (label != tl.DIVE_SHOT or r["stage"])]
        for at, sig, gain, what in sound(*_moves(mine, key, label)):
            one_shot(at, sig, gain, what, by[label])

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    events.append({"film_s": round(t_reveal, 3), "sound": "signature reveal sting", "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"])})

    beat = film_s / MUSIC_BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(kn, 0.002, 0.11)
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(MUSIC_BEATS):
        _place(music, bt * beat, kick, 1.0)
        _place(music, bt * beat + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-30)
    ev(0.0, f"the beat: {MUSIC_BEATS} beats over the film ({60 / beat:.1f} bpm)")
    ev(0.0, "the rain and the wipers' wet sweep, already up on frame 0", by[tl.HOOK])
    for label, what in ((tl.QUICK, "the wipers in the rain"), (tl.DRY, "the wipers' dry scrape"), (tl.LOOP, "the rain and the wet sweep, back")):
        ev(by[label]["t0"], what, by[label])
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    hold = _hold(n_samples, 0.004, 0.004)
    return {"music": music, "amb": amb * db(-30) * under, "fx": (scene * under + cue * under_cue) * hold + hits}, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -4.0, target_lufs: float = -15.0) -> dict:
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
