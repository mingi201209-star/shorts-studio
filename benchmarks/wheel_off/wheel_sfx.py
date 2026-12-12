"""EP.62 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.61's cap_sfx, from EP.60's):

- the road, on wheel_sim's clock (each shot's tau and how fast the picture runs it): the rig at 60 mph heard from a camera car beside
  it (the diesel's six-cylinder drone, eighteen tyres' roar, the wind), pitched down in the slow motion; the loose nuts spinning off
  their studs and clinking onto the road; the studs snapping (a crack, the steel's ring, a bass hit); the pair sliding off its studs
  with a clunk; the wheels coming down on the road (a deep thud, the rubber's slap, the rim's clang) and rumbling as they roll;
- the lot: a truck stop's air (a highway far off, a few birds), the torque wrench's click at its setting, the orange arrows popping
  onto the nuts, the turned nut's creak;
- the cut joint's studio: a quiet room, the nut's ratchet as it tightens, the stud's stretch (a rising strained tone and a creak),
  the clamp's thump, the papers' swish, the paint's squelch, the clamp draining (a falling tone), the discs knocking as they shift;
- the edit's sounds (fuel_sfx's kit): a tape's rewind, freeze-frame hits, a punch-in, a marker's squeak for each circle, ticks on the
  traces, whooshes on the zoom and whip cuts, a riser and a pop into the flash cut, and the channel's reveal sting on the first snap;
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice, out for the rewind and
  the freeze.

The voice starts at once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import (_creak, _duck, _freeze_hit, _hold, _marker, _pop, _punch, _rewind, _riser, _tick,
                                                _whoosh, pitch)
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _bird, _crossings, _flutter, _sprinkle, _track
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.wheel_off import wheel_sim as ws
from benchmarks.wheel_off import wheel_timeline as tl

BEATS = 96                         # 24 bars of 4 over the film: the beat loops with the picture
BASS = (41.2, 49.0, 36.71, 43.65)  # E, G, D, F: one note a bar
P_SLOW = 0.45                      # pitch()'s floor: the opening's slow motion
DIESEL_HZ = 1400 / 60 * 3          # a six-cylinder four-stroke at 1400 rpm (60 mph in top gear): 70 firings a second
NUT_FALL = 0.32                    # s of the clock from a nut leaving its stud's tip to its clink on the road
LANDINGS = sorted([(t, 0) for t in ws.landings(0)] + [(t, 1) for t in ws.landings(1)])


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


# ---------------------------------------------------------------- the road

def _rig(n: int, rng, rate: np.ndarray) -> np.ndarray:
    """The rig at 60 mph from a camera car beside it: the diesel's drone, the tyres' roar, the wind. Two layers (real time and the
    slow motion's pitch) cross-faded by the picture's speed, so the slow motion's world sinks to a low rumble."""
    step = max(1, n // 400)
    p = np.array([pitch(abs(r)) for r in rate[::step]])
    p = np.interp(np.arange(n), np.arange(0, n, step)[: len(p)], p)
    w = np.clip((p - P_SLOW) / (1.0 - P_SLOW), 0.0, 1.0)
    ph = 2 * np.pi * np.cumsum(DIESEL_HZ * p) / SR
    drone = np.sin(ph) + 0.6 * np.sin(2 * ph + 0.4) + 0.35 * np.sin(3 * ph + 1.2) + 0.2 * np.sin(0.5 * ph + 2.0)
    out = 0.35 * drone
    for pp, ww in ((1.0, w), (P_SLOW, 1.0 - w)):
        rumble = _band_noise(n, 30 * pp, 260 * pp, rng)
        tyres = _band_noise(n, 160 * pp, 2400 * pp, rng)
        wind = _band_noise(n, 400 * pp, 5200 * pp, rng)
        out = out + ww * (0.55 * rumble + 0.6 * tyres * _flutter(n, rng, 0.5, 3.0, 0.12) + 0.28 * wind)
    return out


def _clink(rng, p: float = 1.0) -> np.ndarray:
    """A wheel nut (a pound of steel) hitting the road and bouncing: two bright knocks and a skitter."""
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for at, g in ((0.0, 1.0), (0.11 / p, 0.45), (0.19 / p, 0.22)):
        m = int(0.25 * SR)
        tt = np.arange(m) / SR
        k = sum(a * np.sin(2 * np.pi * f * p * tt + ph) * np.exp(-tt / (d / p)) for f, a, d, ph in
                ((2650, 0.6, 0.05, 0.1), (4180, 0.35, 0.03, 1.2), (6020, 0.2, 0.02, 2.4)))
        _place(out, at, k + 0.4 * _band_noise(m, 1500, 9000, rng) * _env(m, 0.0003, 0.004), g)
    out += 0.12 * _band_noise(n, 2000, 8000, rng) * _env(n, 0.25, 0.18) * (t > 0.2)
    return out


def _ting(rng, p: float = 1.0) -> np.ndarray:
    """A nut spinning off the end of its stud: the last thread letting go, a short ring."""
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    return (sum(a * np.sin(2 * np.pi * f * p * t + ph) * np.exp(-t / (d / p)) for f, a, d, ph in
                ((3300, 0.5, 0.06, 0.3), (5100, 0.3, 0.04, 1.0)))
            + 0.3 * _band_noise(n, 3000, 10000, rng) * _env(n, 0.0002, 0.003))


def _stud_snap(rng, p: float = 1.0) -> np.ndarray:
    """A wheel stud breaking under load: a hard crack, the steel's ring, a thud through the hub, and a bass hit (an editor's layer)."""
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    crack = _band_noise(n, 1800 * p, 11000 * p, rng) * _env(n, 0.0002, 0.006 / p)
    ring = sum(a * np.sin(2 * np.pi * f * p * t + ph) * np.exp(-t / (d / p))
               for f, a, d, ph in ((2240, 0.5, 0.11, 0.2), (3710, 0.35, 0.07, 1.4), (5530, 0.2, 0.04, 2.6)))
    thud = _knock(rng, 110 * p, 0.05 / p, 1.6)
    boom = np.sin(2 * np.pi * np.cumsum(80 * p * np.exp(-t / 0.1) + 34 * p) / SR) * _env(n, 0.002, 0.35 / p)
    return 1.0 * crack + 0.5 * ring + 0.5 * thud + 0.9 * boom


def _slide_off(rng, p: float = 1.0) -> np.ndarray:
    """The pair sliding off the stubs of its studs: a grinding scrape and a heavy clunk as it lets go."""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    scrape = _band_noise(n, 900 * p, 6500 * p, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 41 * t) ** 2) * _env(n, 0.02, 0.12 / p)
    clunk = _knock(rng, 70 * p, 0.09 / p, 0.9) + 0.4 * _knock(rng, 420 * p, 0.02 / p, 0.9)
    return 0.6 * scrape + 1.0 * clunk


def _wheel_land(rng, p: float = 1.0, big: float = 1.0) -> np.ndarray:
    """A 190 lb wheel and tyre coming down on the road: a deep thud, the rubber's slap and the steel rim's clang."""
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(70 * p * np.exp(-t / 0.08) + 40 * p) / SR) * _env(n, 0.002, 0.28 / p)
    slap = _band_noise(n, 250 * p, 3500 * p, rng) * _env(n, 0.001, 0.03 / p)
    clang = sum(a * np.sin(2 * np.pi * f * p * t + ph) * np.exp(-t / (d / p)) for f, a, d, ph in
                ((610, 0.35, 0.12, 0.4), (1230, 0.22, 0.08, 1.7), (1980, 0.12, 0.05, 0.9)))
    return big * (1.1 * thud + 0.7 * slap + 0.45 * clang)


def _rolling(n: int, rng, on: np.ndarray, p: float = 1.0) -> np.ndarray:
    """A loose wheel rolling and wobbling on the road: a low rubber rumble, pulsing with its turns."""
    t = np.arange(n) / SR
    return on * _band_noise(n, 60 * p, 700 * p, rng) * (0.7 + 0.3 * np.sin(2 * np.pi * 9.0 * p * t) ** 2)


# ---------------------------------------------------------------- the lot and the studio

def _lot(n: int, rng, t: np.ndarray) -> np.ndarray:
    """A truck stop: the highway's hum far off, air, and now and then a bird."""
    hum = _band_noise(n, 70, 700, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))
    air = _band_noise(n, 1500, 6000, rng) * _flutter(n, rng, 0.2, 1.2, 0.35)
    birds = _sprinkle(n, rng, np.full(n, 0.3), _bird, 0.05)
    return db(-36) * hum + db(-50) * air + db(-42) * birds


def _wrench_click(rng) -> np.ndarray:
    """A click-type torque wrench reaching its setting: the sharp double click of its breakaway, felt in the handle."""
    out = np.zeros(int(0.5 * SR))
    for at, g in ((0.0, 1.0), (0.018, 0.6)):
        m = int(0.12 * SR)
        _place(out, at, _knock(rng, 2900, 0.006, 0.12) + 0.6 * _band_noise(m, 2500, 9000, rng) * _env(m, 0.0002, 0.004), g)
    _place(out, 0.0, _knock(rng, 340, 0.03, 0.3), 0.35)
    return out


def _ratchet(n: int, rng, rate_hz: float = 13.0) -> np.ndarray:
    """A ratchet turning a nut: quick pawl clicks over a thin metal rasp."""
    out = np.zeros(n)
    at = 0.0
    while at < n / SR:
        _place(out, at, _knock(rng, rng.uniform(3100, 3700), 0.0035, 0.04), rng.uniform(0.6, 1.0))
        at += 1.0 / rate_hz * rng.uniform(0.85, 1.15)
    return out + 0.15 * _band_noise(n, 1500, 5000, rng)


def _plastic_pop(rng) -> np.ndarray:
    """A plastic indicator snapping onto its nut."""
    m = int(0.12 * SR)
    tt = np.arange(m) / SR
    return (_knock(rng, rng.uniform(1300, 1700), 0.008, 0.12)
            + 0.5 * np.sin(2 * np.pi * np.cumsum(900 + 1400 * tt / tt[-1]) / SR) * np.exp(-tt / 0.02))


def _stretch(n: int, rng) -> np.ndarray:
    """Steel stretching (the stud as a spring): a strained tone rising slowly, a fine creak under it."""
    t = np.arange(n) / SR
    u = t / max(t[-1], 1e-6)
    f = 180 + 260 * u ** 1.5
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 6.5 * t))) / SR
    tone = np.sin(ph) + 0.4 * np.sin(2.01 * ph) + 0.2 * np.sin(3.02 * ph)
    return (0.5 * tone * np.clip(u * 3, 0, 1) + 0.6 * _creak(n, rng, 1.0, 240, 520)) * _hold(n, 0.04, 0.08)


def _clamp_thump(rng) -> np.ndarray:
    """The stack squeezed together: a heavy press's low thump with a short metal groan."""
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-t / 0.25) + 32) / SR) * _env(n, 0.006, 0.5)
    groan = _creak(int(0.4 * SR), rng, 0.6, 140, 110)
    out = 1.0 * sub
    _place(out, 0.02, groan, 0.35)
    return out


def _paper(rng, n_s: float = 0.45) -> np.ndarray:
    """Two sheets of paper sliding in: a soft dry swish."""
    n = int(n_s * SR)
    t = np.arange(n) / SR
    return _band_noise(n, 1800, 9000, rng) * np.clip(np.sin(np.pi * t / t[-1]), 0.0, None) ** 1.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 17 * t))


def _squelch(n: int, rng) -> np.ndarray:
    """Paint squashing flat: a low, sticky squelch."""
    t = np.arange(n) / SR
    f = 120 + 60 * np.sin(2 * np.pi * 3 * t)
    return (0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t) ** 2)
            + 0.4 * _band_noise(n, 200, 1500, rng)) * _hold(n, 0.05, 0.1)


def _drain(n: int, rng) -> np.ndarray:
    """The clamp draining away: a falling, thinning tone (a power-down)."""
    t = np.arange(n) / SR
    u = t / max(t[-1], 1e-6)
    f = 420 * (1 - 0.75 * u)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * (1 - u) ** 0.7 * _hold(n, 0.03, 0.05) + 0.2 * _band_noise(n, 80, 400, rng) * (1 - u)


def _fret(rng) -> np.ndarray:
    """The discs knocking on their studs as they shift: a dull metal tock."""
    return _knock(rng, rng.uniform(520, 640), 0.012, 0.15) + 0.3 * _knock(rng, 140, 0.03, 0.15)


# ---------------------------------------------------------------- the timeline

def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6262)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})

    quiet = np.ones(n_samples)               # the scene's sound under the rewind and the freeze
    reveal_seg = next(x for x in segs if x["label"] == tl.REVEAL)
    t_reveal = tl.word_at(4, "snapping") + 0.06
    for s in segs:
        sh = s["shot"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        lab = s["label"]
        tt = t_film[i0:i1]
        if sh["set"] == "road":
            strobe = sh.get("strobe") is not None or not sh.get("tau")
            if strobe:                                           # the strobe time-lapse: real time, no flight
                tau, rate = np.zeros(n), np.ones(n)
            else:
                tau, rate = _track(lambda x: float(tl.tau_at(s, x)), i0, i1, s["t1"])
            amb[i0:i1] += db(-27) * _rig(n, rng, rate) * _hold(n, 0.004, 0.004)
            ev(s["t0"], "the rig at 60 mph" + (" (slowed)" if float(np.median(np.abs(rate))) < 0.5 else ""), s)
            if strobe:
                at = s["t0"] + 0.12
                while at < s["t1"] - 0.1:                        # each strobe step: a nut's thread creeping round (a dry metal tick)
                    _place(scene, at, _knock(rng, rng.uniform(1900, 2600), 0.004, 0.05), db(-26))
                    at += rng.uniform(0.16, 0.24)
                ev(s["t0"], "the strobe time-lapse: the nuts creeping loose, tick by tick", s)
            else:
                for k, tg in zip(ws.GONE, ws.T_GONE):
                    for at, r in _crossings(tau, rate, i0, tg):
                        _place(scene, at, _ting(rng, pitch(r)), db(-26))
                        ev(at, f"nut {k} spins off its stud", s)
                    for at, r in _crossings(tau, rate, i0, tg + NUT_FALL):
                        _place(scene, at, _clink(rng, pitch(r)), db(-24))
                        ev(at, f"nut {k} clinks onto the road", s)
                for k, tsn in zip(ws.SNAP, ws.T_SNAP):
                    for at, r in _crossings(tau, rate, i0, tsn):
                        _place(fx, at, _stud_snap(rng, pitch(r)), db(-12))
                        ev(at, f"stud {k} snaps", s)
                for at, r in _crossings(tau, rate, i0, 0.0):
                    _place(fx, at, _slide_off(rng, pitch(r)), db(-15))
                    ev(at, "the pair slides off its studs with a clunk", s)
                for tl_, which in LANDINGS:
                    for at, r in _crossings(tau, rate, i0, tl_):
                        _place(fx, at, _wheel_land(rng, pitch(r), 1.0 if which == 0 else 0.8), db(-11))
                        ev(at, f"the {'outer' if which == 0 else 'inner'} wheel comes down on the road" + (" (slow motion)" if r < 0.5 else ""), s)
                rolling = np.clip((tau - 0.3) / 0.3, 0.0, 1.0) * np.clip(np.abs(rate), 0.0, 1.0)
                if rolling.any():
                    scene[i0:i1] += db(-30) * _rolling(n, rng, rolling)
                    ev(s["t0"], "the loose pair rumbling on the road", s)
        elif sh["set"] == "yard":
            amb[i0:i1] += _lot(n, rng, tt) * _hold(n, 0.01, 0.01)
            vals = sh.get("vals", {})

            def tr(name):
                if name not in vals:
                    return np.zeros(n), np.zeros(n)
                return _track(lambda x: float(tl._value(s, name, x)), i0, i1, s["t1"])
            wt, wrate = tr("wrench_turn")
            if (wrate > 1e-4).any():
                turning = (wrate > 1e-4).astype(float)
                scene[i0:i1] += db(-30) * _ratchet(n, rng, 9.0) * np.convolve(turning, np.ones(480) / 480, mode="same")
                ev(s["t0"], "the torque wrench turning the nut", s)
            for at, _r in _crossings(wt, wrate, i0, 0.98):
                _place(fx, at, _wrench_click(rng), db(-14))
                ev(at, "the torque wrench clicks at its setting", s)
            ind, irate = tr("ind")
            for at, _r in _crossings(ind, irate, i0, 0.4):
                for j in range(5):
                    _place(scene, at + 0.045 * j, _plastic_pop(rng), db(-21) * (1.0 - 0.1 * j))
                ev(at, "the orange arrows popping onto the nuts", s)
            cr, crate = tr("crook")
            if (crate > 1e-4).any():
                j0 = int(np.argmax(crate > 1e-4))
                j1 = n - int(np.argmax(crate[::-1] > 1e-4))
                m = max(1, j1 - j0)
                scene[i0 + j0:i0 + j0 + m] += db(-24) * _creak(m, rng, 1.0, 300, 210)
                ev((i0 + j0) / SR, "the nut turning with a creak", s)
        else:                                                    # the cut joint's studio
            amb[i0:i1] += db(-54) * _band_noise(n, 70, 900, rng)
            vals = sh.get("vals", {})

            def tr(name):
                if name not in vals:
                    return np.zeros(n), np.zeros(n)
                return _track(lambda x: float(tl._value(s, name, x)), i0, i1, s["t1"])
            turn, trate = tr("turn")
            if (trate > 1e-3).any():
                on = np.convolve((trate > 1e-3).astype(float), np.ones(480) / 480, mode="same")
                scene[i0:i1] += db(-26) * _ratchet(n, rng, 13.0) * on
                ev(s["t0"], "the nut's ratchet as it tightens", s)
            sp, srate = tr("spring")
            for at, _r in _crossings(sp, srate, i0, 0.05):
                m = int((s["t1"] - at) * SR)
                _place(scene, at, _stretch(m, rng), db(-25))
                ev(at, "the stud stretching: a strained tone and a creak", s)
            ar, arate = tr("arrows")
            for at, _r in _crossings(ar, arate, i0, 0.5):
                _place(fx, at, _clamp_thump(rng), db(-14))
                ev(at, "the clamp's thump", s)
            pa, prate = tr("paper")
            for at, _r in _crossings(pa, prate, i0, 0.05):
                _place(scene, at, _paper(rng), db(-24))
                _place(scene, at + 0.12, _paper(rng, 0.35), db(-27))
                ev(at, "two sheets of paper sliding in", s)
            se, serate = tr("settle")
            moving = serate > 1e-4
            if moving.any():
                j0 = int(np.argmax(moving))
                j1 = n - int(np.argmax(moving[::-1]))
                m = max(1, j1 - j0)
                sound = _squelch(m, rng) if float(se[j0]) < 0.05 else _drain(m, rng)
                scene[i0 + j0:i0 + j0 + m] += db(-24) * sound
                ev((i0 + j0) / SR, "the paint squashing flat" if float(se[j0]) < 0.05 else "the clamp draining away", s)
            if "shift" in vals:
                a = tl._value(s, "shift", s["t1"])
                if a > 0.5:
                    at = _when(s, vals["shift"][1][0])
                    while at < s["t1"]:
                        _place(scene, at, _fret(rng), db(-22))
                        at += 1.0 / (2 * 2.2)
                    ev(_when(s, vals["shift"][1][0]), "the discs knocking on their studs as they shift", s)
        # the edit's sounds on this shot
        for e in sh.get("fx", []):
            k = e[0]
            if k in ("arrow", "circle", "break"):
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, f"a marker's squeak: the {k}", s)
            elif k == "circles":
                at = _when(s, e[1])
                for j in range(4):
                    _place(fx, at + j * 0.07 * 2.5, _marker(0.2, rng), db(-29))
                ev(at, "a marker's quick squeaks: a row of circles", s)
            elif k in ("trace", "pairs", "bracket", "updown"):
                at = _when(s, e[1])
                _place(fx, at, _tick(rng), db(-22))
                ev(at, f"a tick as the {k} is drawn", s)
            elif k == "torque":
                at = _when(s, e[1])
                _place(fx, at, _whoosh(0.35, rng, 500, 4000, rise=True), db(-26))
                ev(at, "a swish with the torque arrow", s)
            elif k == "rewind":
                a, b = _when(s, e[1]), _when(s, e[2])
                j0, j1 = int(round(a * SR)), int(round(b * SR))
                quiet[j0:j1] = 0.0
                fx[j0:j1] += db(-17) * _rewind(j1 - j0, rng)
                ev(a, "a tape rewinding", s)
            elif k == "freeze":
                a, b = _when(s, e[1]), _when(s, e[2])
                j0, j1 = int(round(a * SR)), int(round(b * SR))
                quiet[j0:j1] = np.minimum(quiet[j0:j1], db(-14))
                _place(fx, a, _freeze_hit(rng), db(-12))
                ev(a, "the freeze frame's hit", s)
            elif k == "flash" and sh["set"] == "sec":
                at = _when(s, e[1])
                _place(fx, at - 0.15, _punch(rng), db(-15))
                ev(at, "the punch-in", s)
        out = sh.get("out")
        nxt = next((x for x in segs if x["index"] == s["index"] + 1), None)
        if nxt is not None and out == "flash":
            _place(fx, nxt["t0"] - 0.4, _riser(0.4, rng), db(-24))
            _place(fx, nxt["t0"], _pop(rng), db(-15))
            ev(nxt["t0"], "the flash cut: a riser and a pop", s)
        elif nxt is not None and out == "zoom":
            _place(fx, nxt["t0"] - 0.42, _whoosh(0.46, rng, 400, 6000, rise=True), db(-17))
            ev(nxt["t0"], "the zoom: a rising whoosh", s)
        elif nxt is not None and out == "whip":
            _place(fx, nxt["t0"] - 0.15, _whoosh(0.3, rng, 700, 7000), db(-16))
            ev(nxt["t0"], "the whip pan: a whoosh", s)
        if s is reveal_seg:
            _place(fx, t_reveal - RISE_S, reveal_sting(SR), db(-9))
            ev(t_reveal, "signature reveal sting", s)
    q = np.convolve(quiet, np.ones(480) / 480, mode="same")       # 10 ms ramps
    amb *= q
    scene *= q

    # the beat: 96 beats over the film (so it loops with the picture); out for the rewind and the freeze (A3-A4)
    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(kn, 0.002, 0.11)
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for b in range(BEATS):
        at = b * beat
        _place(music, at, kick, 1.0)
        _place(music, at + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    f_bass = np.array(BASS)[bars]
    ph = 2 * np.pi * np.cumsum(f_bass) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    a3 = next(x for x in segs if x["label"] == "A3-rewind")
    b1 = next(x for x in segs if x["label"] == "B1-grip")
    out_mask = np.zeros(n_samples)
    out_mask[int(a3["t0"] * SR):int(b1["t0"] * SR)] = 1.0
    out_mask = np.convolve(out_mask, np.ones(2400) / 2400, mode="same")   # 50 ms fades
    music *= 1.0 - out_mask
    music *= db(-27)
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm), out for the rewind and the "
                   "freeze", "segment": None})
    events.sort(key=lambda e: e["film_s"])
    return {"music": music, "amb": amb, "fx": scene + fx, "quiet": q}, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -4.0, target_lufs: float = -15.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    stems, events = render(n)
    bed = stems["music"] * _duck(narr) + stems["amb"]
    fx = bed + stems["fx"]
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
    m = int(0.05 * SR)
    head = 20 * math.log10(np.sqrt(np.mean(mix[:m] ** 2)) + 1e-9)
    tail = 20 * math.log10(np.sqrt(np.mean(mix[-m:] ** 2)) + 1e-9)
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "worst_line": worst_line, "mix_lufs": i_lufs,
            "mix_true_peak_dbfs": tp, "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2),
            "loop_level_jump_db": round(head - tail, 1)}


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
