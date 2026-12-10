"""EP.60 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound:

- the scene's own sounds, from the shot's sim state: the station's air and traffic, the car's engine and tyres (pitched down as the
  picture ramps into slow motion), the hose creaking as it comes taut, the snap (a pop, the rubber's thwack and a bass hit, lower and
  longer in slow motion), the loose half clattering on the concrete, the tugs, the hard pull, the fuel running through the cut-open
  coupling and the two valves clicking shut, the pump's base ripping and the pump groaning over in the what-if, the halves clicking
  back together;
- the edit's own sounds: a riser into the flash cut, a punch on the punch-in, a tape's rewind and a freeze-frame hit (and a
  whoosh as the frozen frame zooms in), a marker's squeak as each circle and arrow is drawn, whooshes on the zoom and whip
  transitions, a sub drop into the grey what-if, the channel's reveal sting on the reveal;
- a light beat under it all (52 beats over the film, so it loops with the picture), ducked under the voice and dropped out for the
  freeze and the what-if, where a low drone holds instead.

The voice starts at once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway import fuel_geom as fg
from benchmarks.fuel_breakaway import fuel_sim as sim
from benchmarks.fuel_breakaway import fuel_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, limit, lufs, read_wav, write_wav
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 52                     # 13 bars of 4 over the film: the beat loops with the picture
BASS = (55.0, 43.65, 65.41, 49.0)  # A, F, C, G: one note a bar
GRID_HZ = 240


def _hold(n, attack, release):
    """Flat with a linear attack and release (for sounds that last as long as their shot)."""
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a > 0:
        e[:a] *= np.linspace(0.0, 1.0, a)
    if r > 0:
        e[n - r:] *= np.linspace(1.0, 0.0, r)
    return e


def pitch(rate: float) -> float:
    """How far a sound drops when the picture runs at `rate` of real time (the slow-motion pitch drop)."""
    return float(np.clip(math.sqrt(max(rate, 1e-3)) * 1.15, 0.45, 1.0))


# ---------------------------------------------------------------- the scene's sounds

def _engine(sim_t, rate, kind, rng, gain):
    """The car's engine (a four-cylinder: the firing rate is twice the revs) and its tyres on the concrete, from the car's speed."""
    n = len(sim_t)
    brake = None
    if kind == "main":
        brake = tl.MAIN_SEP + fg.BRAKE_AFTER
        decel = fg.DECEL
    else:
        brake = _whatif()["tilt_t"] + 0.05
        decel = fg.WHATIF_DECEL
    g = np.linspace(sim_t.min(), sim_t.max(), 200) if n > 1 else sim_t
    vg = np.array([fg.car_speed(x, brake, decel) if x > 0 else 0.0 for x in g])
    v = np.interp(sim_t, g, vg)
    accel = (sim_t > 0) & (sim_t < fg.VMAX / fg.ACCEL) & (sim_t < brake)
    braking = sim_t >= brake
    throttle = np.where(accel, 1.0, np.where(braking, 0.15, np.where(sim_t > 0, 0.45, 0.25)))
    throttle = np.convolve(throttle, np.ones(2400) / 2400, mode="same")          # a foot's travel, not a switch
    rpm = 780 + 1250 * np.clip(v / fg.VMAX, 0, 1) + 500 * throttle * (sim_t > 0)
    p = np.array([pitch(r) for r in np.interp(np.arange(n), np.arange(0, n, 480), rate[::480])]) if n > 480 else np.full(n, pitch(float(np.median(rate))))
    f = rpm / 60.0 * 2.0 * p
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.55 * np.sin(2 * ph + 0.3) + 0.3 * np.sin(3 * ph + 1.1) + 0.18 * np.sin(4 * ph + 2.0)
    pm = float(np.median(p))
    rumble = _band_noise(n, 35 * pm, 320 * pm, rng) * (0.65 + 0.35 * np.sin(ph))
    tyres = _band_noise(n, 140 * pm, 1600 * pm, rng) * np.clip(v / fg.VMAX, 0, 1)
    level = 0.45 + 0.55 * throttle
    return gain * (level * (0.5 * tone + 0.45 * rumble) + 0.55 * tyres)


def _creak(n, rng, p=1.0, f0=380.0, f1=620.0):
    """Rubber stretching: a stick-slip rasp rising in pitch."""
    t = np.arange(n) / SR
    f = (f0 + (f1 - f0) * t / max(t[-1], 1e-6)) * p
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.35 * np.sign(np.sin(ph))
    rasp = _band_noise(n, 600 * p, 3200 * p, rng) * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * t) ** 2)
    return (0.35 * tone + 0.65 * rasp) * np.clip(np.sin(np.pi * t / max(t[-1], 1e-6)), 0.0, 1.0) ** 0.8


def _snap(p, rng):
    """The coupling letting go: a sharp pop, its metal ringing, the rubber's thwack, and a bass hit (an editor's layer)."""
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    pop = _band_noise(n, 1500 * p, 9000 * p, rng) * _env(n, 0.0005, 0.010 / p)
    ring = sum(a * np.sin(2 * np.pi * f * p * t + ph) * np.exp(-t / (d / p))
               for f, a, d, ph in ((1870, 0.5, 0.09, 0.2), (3110, 0.35, 0.06, 1.3), (4420, 0.2, 0.04, 2.2)))
    thwack = _band_noise(n, 200 * p, 2500 * p, rng) * _env(n, 0.002, 0.05 / p)
    boom = np.sin(2 * np.pi * np.cumsum(95 * p * np.exp(-t / 0.12) + 38 * p) / SR) * _env(n, 0.003, 0.35 / p)
    return 0.9 * pop + 0.5 * ring + 0.6 * thwack + 1.1 * boom


def _clatter(rng, n_hits=5, p=1.0):
    """A loose hose end bouncing on concrete: a few knocks, closer and softer, then a scrape."""
    n = int(1.2 * SR)
    out = np.zeros(n)
    at, gain = 0.0, 1.0
    for _ in range(n_hits):
        k = _knock(rng, rng.uniform(380, 700) * p, 0.012 / p, 0.12)
        _place(out, at, k, gain)
        at += rng.uniform(0.07, 0.16) / p
        gain *= 0.62
    m = int(0.8 * SR)
    _place(out, at, _band_noise(m, 900, 5000, rng) * _env(m, 0.02, 0.25), 0.25)
    return out


def _flow(n, rng):
    """Fuel running through the coupling: a soft wash with small bubbles in it."""
    wash = _band_noise(n, 140, 1100, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR + 0.4))
    bub = np.zeros(n)
    for _ in range(int(35 * n / SR)):
        i = int(rng.integers(0, max(1, n - 2400)))
        m = int(rng.uniform(0.012, 0.03) * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(320, 900) * (1 + 0.8 * tt / tt[-1])
        bub[i:i + m] += rng.uniform(0.2, 0.6) * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.008)
    return (0.8 * wash + 0.6 * bub) * _hold(n, 0.08, 0.06)


def _valves_shut(rng):
    """Both poppets seating, a few milliseconds apart, and the body's thump."""
    a, b = _knock(rng, 2600, 0.004, 0.08), _knock(rng, 3300, 0.003, 0.07)
    out = np.zeros(int(0.3 * SR))
    _place(out, 0.0, a, 1.0)
    _place(out, 0.007, b, 0.9)
    _place(out, 0.0, _knock(rng, 120, 0.04, 0.25), 0.8)
    return out


def _latch(rng):
    """The halves clicking together: a bright click, a lower clack, and a small tink for the ring."""
    out = np.zeros(int(0.5 * SR))
    _place(out, 0.0, _knock(rng, 3200, 0.003, 0.06), 1.0)
    _place(out, 0.024, _knock(rng, 1400, 0.006, 0.09), 0.8)
    t = np.arange(int(0.45 * SR)) / SR
    _place(out, 0.03, (np.sin(2 * np.pi * 2093 * t) + 0.5 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t / 0.12), 0.18)
    return out


def _groan(n, rng):
    """Steel bending: low partials sliding against each other with a rough edge."""
    t = np.arange(n) / SR
    f = 62 + 22 * np.sin(2 * np.pi * 0.9 * t) + 30 * t / max(t[-1], 1e-6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) + 0.6 * np.sin(2.07 * ph + 0.5) + 0.35 * np.sin(3.3 * ph + 1.2)
    rough = _band_noise(n, 200, 1800, rng) * (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t) ** 2)
    return (0.7 * body + 0.4 * rough) * _hold(n, 0.15, 0.2)


def _skid(n, rng):
    t = np.arange(n) / SR
    f = 1450 + 140 * np.sin(2 * np.pi * 9 * t)
    sq = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * _band_noise(n, 900, 4000, rng)
    return sq * _hold(n, 0.02, 0.12)


# ---------------------------------------------------------------- the edit's sounds

def _whoosh(n_s, rng, lo=300, hi=4000, rise=False):
    """Air rushing past: band noise whose band sweeps up; rise=True swells into its end (a zoom), else it peaks mid-way (a whip)."""
    n = int(n_s * SR)
    t = np.arange(n) / SR
    u = t / t[-1]
    low = _band_noise(n, lo, (lo + hi) / 2, rng)
    high = _band_noise(n, (lo + hi) / 2, hi, rng)
    x = (1 - u) * low + u * high
    env = u ** 2.2 if rise else np.sin(np.pi * u) ** 2
    return x * env


def _riser(n_s, rng):
    """A bright swell into a cut (a reversed cymbal's shape) that stops dead on it."""
    n = int(n_s * SR)
    u = np.arange(n) / n
    return _band_noise(n, 2500, 11000, rng) * u ** 3


def _pop(rng):
    """A camera flash: a bright tick and a soft low thump."""
    out = np.zeros(int(0.5 * SR))
    m = int(0.05 * SR)
    _place(out, 0.0, _band_noise(m, 3000, 12000, rng) * _env(m, 0.0005, 0.006), 1.0)
    _place(out, 0.0, _knock(rng, 75, 0.08, 0.4), 0.9)
    return out


def _punch(rng):
    out = np.zeros(int(0.5 * SR))
    _place(out, 0.0, _whoosh(0.16, rng, 500, 5000, rise=True), 0.7)
    _place(out, 0.15, _knock(rng, 68, 0.09, 0.35), 1.0)
    return out


def _rewind(n, rng):
    """A tape scrubbing back: a fast warbling chirp over hiss, with a few dropouts."""
    t = np.arange(n) / SR
    f = 850 + 650 * np.sin(2 * np.pi * 7.5 * t) + 900 * t / max(t[-1], 1e-6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    chirp = 0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph + 0.7)
    hiss = 0.45 * _band_noise(n, 2500, 9000, rng)
    gate = 0.75 + 0.25 * np.sign(np.sin(2 * np.pi * 19 * t))
    return (chirp + hiss) * gate * _hold(n, 0.02, 0.03)


def _freeze_hit(rng):
    """The freeze frame: a shutter's double click, a low boom and a short metallic shimmer."""
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    m = int(0.03 * SR)
    for at in (0.0, 0.045):
        _place(out, at, _band_noise(m, 2000, 9000, rng) * _env(m, 0.0004, 0.005), 0.9)
    out += np.sin(2 * np.pi * np.cumsum(62 * np.exp(-t / 0.2) + 38) / SR) * _env(n, 0.003, 0.45)
    out += 0.18 * sum(np.sin(2 * np.pi * f * t + ph) * np.exp(-t / d) for f, d, ph in ((1760, 0.5, 0.0), (2637, 0.35, 1.0), (3951, 0.2, 2.0)))
    return out


def _marker(n_s, rng):
    """A marker's squeak while a circle or an arrow is drawn: rough and quick at first, easing as the stroke slows."""
    n = int(n_s * SR)
    t = np.arange(n) / SR
    u = t / t[-1]
    sq = _band_noise(n, 2400, 6500, rng) * (0.55 + 0.45 * np.sin(2 * np.pi * 23 * t + 3 * np.sin(2 * np.pi * 3 * t)))
    return sq * np.minimum(1.0, t / 0.015) * (1 - u) ** 0.6


def _drop(rng):
    """A sub drop into the what-if."""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f = 40 + 75 * np.exp(-t / 0.25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.01, 0.5) + 0.25 * _band_noise(n, 80, 600, rng) * _env(n, 0.005, 0.15)


def _tick(rng):
    return _knock(rng, 2600, 0.003, 0.04)


# ---------------------------------------------------------------- the timeline

@functools.lru_cache(maxsize=None)
def _whatif() -> dict:
    r = sim.run("whatif")
    # the whatif rig does not flag the moment its hose comes taut; until the pump moves the car pulls exactly as in the main run
    return {"taut_t": r["taut_t"] if r["taut_t"] is not None else tl.MAIN_TAUT, "tilt_t": r["tilt_t"]}


def _sim_track(seg, i0: int, i1: int) -> tuple[np.ndarray, np.ndarray]:
    """The shot's sim time at each sample (evaluated on a 240 Hz grid) and its rate against film time."""
    t0, t1 = i0 / SR, i1 / SR
    g = np.arange(t0, t1 + 1.0 / GRID_HZ, 1.0 / GRID_HZ)
    s = np.array([tl.sim_time(seg, float(min(x, seg["t1"] - 1e-6))) for x in g])
    ts = np.arange(i0, i1) / SR
    st = np.interp(ts, g, s)
    rate = np.interp(ts, g[:-1] + 0.5 / GRID_HZ, np.diff(s) * GRID_HZ) if len(g) > 1 else np.ones_like(ts)
    return st, rate


def _crossings(st: np.ndarray, rate: np.ndarray, i0: int, value: float, up: bool = True) -> list[tuple[float, float]]:
    """Film times (and the picture's rate there) where the sim passes `value` going forward (up) or back."""
    a, b = st[:-1], st[1:]
    hit = np.nonzero((a < value) & (b >= value))[0] if up else np.nonzero((a > value) & (b <= value))[0]
    return [((i0 + int(k)) / SR, float(abs(rate[int(k)]))) for k in hit]


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


ENGINE_GAIN = {"A1-driveoff": 1.0, "A2-replay": 0.7, "A3-purpose": 0.55, "D1-weak": 0.55, "D2a-without": 1.0, "D2b-rip": 0.85,
               "D3-lines": 0.45, "E1-gives": 0.8, "E2-standing": 0.35, "E4-loop": 0.75}


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6060)
    t_film = np.arange(n_samples) / SR
    music, amb, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})

    quiet = np.ones(n_samples)               # the scene's sound under the rewind and the freeze
    whatif = np.zeros(n_samples, bool)
    for s in segs:
        sh = s["shot"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        lab = s["label"]
        if sh["set"] == "station":
            grey = sh["kind"] == "whatif"
            if grey:
                whatif[i0:i1] = True
                amb[i0:i1] += db(-36) * _band_noise(n, 50, 220, rng)
            else:
                amb[i0:i1] += db(-38) * _band_noise(n, 55, 420, rng) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t_film[i0:i1]))
                amb[i0:i1] += db(-50) * _band_noise(n, 1200, 6000, rng)
                amb[i0:i1] += db(-56) * np.sin(2 * np.pi * 120 * t_film[i0:i1])          # the canopy lights' hum
            st, rate = _sim_track(s, i0, i1)
            kind = sh["kind"]
            if kind in ("main", "whatif") and sh.get("car", True) and lab in ENGINE_GAIN:
                fx[i0:i1] += db(-30) * _engine(st, rate, kind, rng, ENGINE_GAIN[lab]) * _hold(n, 0.01, 0.01)
                ev(s["t0"], "the car's engine and tyres" + (" (slowed)" if float(np.min(np.abs(rate))) < 0.5 else ""), s)
            if kind == "main":
                for at, r in _crossings(st, rate, i0, tl.MAIN_TAUT):
                    k = int(0.35 / max(r, 0.2) * SR)
                    _place(fx, at, _creak(k, rng, pitch(r)), db(-26))
                    ev(at, "the hose creaking taut", s)
                for at, r in _crossings(st, rate, i0, tl.MAIN_SEP):
                    _place(fx, at, _snap(pitch(r), rng), db(-11))
                    ev(at, "the snap: a pop, the rubber's thwack and a bass hit" + (" (slow motion)" if r < 0.5 else ""), s)
                for at, r in _crossings(st, rate, i0, 2.12):
                    _place(fx, at, _clatter(rng, 5, pitch(r)), db(-22))
                    ev(at, "the loose half clattering on the concrete", s)
            elif kind == "tug":
                for t0 in sim.TUGS:
                    for at, r in _crossings(st, rate, i0, t0 + 0.02):
                        _place(fx, at, _creak(int(sim.TUG_DUR / max(r, 0.2) * SR), rng, pitch(r), 300, 420), db(-27))
                        ev(at, "a tug: the hose creaks", s)
                    for at, r in _crossings(st, rate, i0, t0 + sim.TUG_DUR * 0.55):
                        _place(fx, at, _knock(rng, 160, 0.03, 0.2), db(-24))
                for at, r in _crossings(st, rate, i0, sim.PULL_AT + 0.02):
                    _place(fx, at, _creak(int(0.25 / max(r, 0.2) * SR), rng, pitch(r), 420, 900), db(-22))
                    ev(at, "the hard pull: the hose strains", s)
                for at, r in _crossings(st, rate, i0, tl.TUG_SEP):
                    _place(fx, at, _snap(pitch(r), rng), db(-11))
                    ev(at, "it lets go: the snap", s)
            elif kind == "whatif":
                w = _whatif()
                for at, r in _crossings(st, rate, i0, w["taut_t"]):
                    _place(fx, at, _creak(int(0.4 / max(r, 0.2) * SR), rng, pitch(r)), db(-25))
                    ev(at, "the hose coming taut (no breakaway)", s)
                lo, hi = w["taut_t"] + 0.1, w["tilt_t"]
                m = (st > lo) & (st < hi + 0.6)
                if m.any():
                    j = np.nonzero(m)[0]
                    k = j[-1] - j[0] + 1
                    fx[i0 + j[0]:i0 + j[0] + k] += db(-24) * _groan(k, rng)
                    ev((i0 + j[0]) / SR, "the pump's base straining", s)
                for at, r in _crossings(st, rate, i0, w["tilt_t"]):
                    _place(fx, at, impact(pitch(r), rng, 0.9), db(-12))
                    ev(at, "the base ripping off: a crack, a boom and a clang", s)
                for at, r in _crossings(st, rate, i0, w["tilt_t"] + 0.05):
                    _place(fx, at, _skid(int(0.45 * SR), rng), db(-30))
                    ev(at, "the car stopped hard: its tyres chirp", s)
                for e in sh.get("fx", []):
                    if e[0] == "shake" and _when(s, e[1]) > s["t0"] + 0.8:
                        _place(fx, _when(s, e[1]), _knock(rng, 55, 0.12, 0.6) + 0.5 * _clatter(rng, 3, 0.8)[: int(0.6 * SR)], db(-14))
                        ev(_when(s, e[1]), "the pump landing over on its side: a heavy clunk", s)
            elif kind == "click":
                for at, r in _crossings(st, rate, i0, tl.CLICK_AT - 0.25):
                    _place(fx, at, _band_noise(int(0.25 * SR), 700, 3500, rng) * _env(int(0.25 * SR), 0.05, 0.12), db(-34))
                for at, r in _crossings(st, rate, i0, tl.CLICK_AT):
                    _place(fx, at, _latch(rng), db(-12))
                    ev(at, "the halves clicking together", s)
        else:
            amb[i0:i1] += db(-52) * _band_noise(n, 70, 900, rng)
            st, rate = _sim_track(s, i0, i1)
            if sh.get("flow", True):
                shut = _crossings(st, rate, i0, tl.SHUT_GAP)
                j1 = int(round(shut[0][0] * SR)) - i0 if shut else n
                if j1 > 0:
                    fx[i0:i0 + j1] += db(-29) * _flow(j1, rng)
                    ev(s["t0"], "fuel running through the coupling", s)
                for at, _r in shut:
                    _place(fx, at, _valves_shut(rng), db(-10))
                    ev(at, "both valves snapping shut", s)
        # the edit's sounds on this shot
        for e in sh.get("fx", []):
            k = e[0]
            if k in ("arrow", "circle"):
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, f"a marker's squeak: the {k}", s)
            elif k == "trace":
                at = _when(s, e[1])
                _place(fx, at, _tick(rng), db(-22))
                ev(at, "a tick as the part is traced", s)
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
        if lab == "A3-purpose":
            at = tl.word_at(1, "purpose") - 0.06
            _place(fx, at - 0.15, _punch(rng), db(-15))
            ev(at, "the punch-in", s)
        if lab == "B1-rewind":
            a, b = tl.FREEZE_ZOOM
            _place(fx, a, _whoosh(b - a + 0.05, rng, 500, 6000, rise=True), db(-20))
            ev(a, "the freeze's snap zoom: a rising whoosh", s)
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
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-9))
            ev(s["t0"], "signature reveal sting", s)
    first_grey = next(x for x in segs if x["shot"]["set"] == "station" and x["shot"]["kind"] == "whatif")
    _place(fx, first_grey["t0"], _drop(rng), db(-13))
    ev(first_grey["t0"], "a sub drop into the what-if", first_grey)
    q = np.convolve(quiet, np.ones(480) / 480, mode="same")       # 10 ms ramps
    amb *= q
    fx_scene_quiet = q

    # the beat: 52 beats over the film (so it loops with the picture); out for the freeze and the what-if, where a drone holds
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
    out_mask = whatif.astype(float)
    for s in segs:
        for e in s["shot"].get("fx", []):
            if e[0] == "freeze":
                a, b = _when(s, e[1]), _when(s, e[2])
                out_mask[int(a * SR):int(b * SR)] = 1.0
    out_mask = np.convolve(out_mask, np.ones(2400) / 2400, mode="same")   # 50 ms fades
    music *= 1.0 - out_mask
    drone = (np.sin(2 * np.pi * 49.0 * t_film) + 0.6 * np.sin(2 * np.pi * 58.27 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.6 * t_film))
    music += 0.45 * drone * np.convolve(whatif.astype(float), np.ones(4800) / 4800, mode="same")
    music *= db(-27)
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm), out for the freeze and the what-if", "segment": None})
    return {"music": music, "amb": amb, "fx": fx, "quiet": fx_scene_quiet}, events


def _duck(narr: np.ndarray, depth_db: float = 6.0) -> np.ndarray:
    """The music's gain under the voice: down depth_db while it speaks (20 ms attack, 250 ms release)."""
    w = int(0.02 * SR)
    e = np.sqrt(np.convolve(narr ** 2, np.ones(w) / w, mode="same"))
    on = (e > db(-38)).astype(float)
    g = np.empty_like(on)
    acc = 0.0
    a, r = 1 - math.exp(-1 / (0.02 * SR)), 1 - math.exp(-1 / (0.25 * SR))
    for i, x in enumerate(on):
        acc += (a if x > acc else r) * (x - acc)
        g[i] = acc
    return db(-depth_db) ** g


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
    # the loop: the mix's last 50 ms and first 50 ms at about the same level (no jump when it starts over)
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
