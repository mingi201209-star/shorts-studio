"""EP.61 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound:

- the scene's own sounds, from each shot's state: the summer driveway's air and a few birds, the hot engine's metal ticking as it
  cools, the cap's hiss building just before it blows, the pop (a crack, the steel shell's ring, the pressure's whoomph and a bass
  hit), the geyser's roar and its steam (pitched down as the picture ramps into slow motion), the coolant spattering back onto the
  engine, the cap clattering down on the drive, the idling engine and its fan under the open hood, the air through the radiator, the
  antifreeze glugging out of the jug, the winter wind; in the cut-open engine each firing's thump, the water simmering, seething and
  then flashing to steam all at once, the ice crackling as it grows and the block's wall cracking; in the cut-open cap the pressure's
  rising hum, the valve's spring creaking, and the cap lifting off its seal with a burst of hiss;
- the edit's own sounds (fuel_sfx's kit): a riser into the flash cut, a punch on the punch-in, a freeze-frame hit, a tape's rewind
  with the pop played backwards as the cap drops back on, a marker's squeak as each circle is drawn, ticks on the traces, whooshes on
  the zoom and whip cuts, and the channel's reveal sting landing on the flash boil;
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice, out from the freeze to
  line 2 and for the held breath before the flash boil.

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
from benchmarks.radiator_cap import cap_geom as g
from benchmarks.radiator_cap import cap_timeline as tl
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96                         # 24 bars of 4 over the film: the beat loops with the picture
BASS = (55.0, 43.65, 65.41, 49.0)  # A, F, C, G: one note a bar
GRID_HZ = 240
P_SLOW = pitch(0.22)               # the opening's slow motion (the roar's low layer); real time is 1.0
CAP_LAND = g._cap_land()           # seconds after the pop: the flying cap comes down on the drive
SPATTER_LAG = 0.45                 # the drops fall back onto the engine about this long after they leave the neck


# ---------------------------------------------------------------- the eruption's curves (vectorised cap_geom / cap_sim)

def _jet(te: np.ndarray) -> np.ndarray:
    te = np.asarray(te, float)
    out = np.zeros_like(te)
    a = (te > 0.0) & (te < g.JET_RISE)
    out[a] = te[a] / g.JET_RISE
    out[(te >= g.JET_RISE) & (te < g.JET_HOLD)] = 1.0
    c = (te >= g.JET_HOLD) & (te < g.JET_FALL)
    out[c] = (1.0 - (te[c] - g.JET_HOLD) / (g.JET_FALL - g.JET_HOLD)) ** 2
    return out


def _steam(te: np.ndarray) -> np.ndarray:
    te = np.asarray(te, float)
    return np.where(te < 0.0, 0.0, np.maximum(_jet(te), 0.75 * np.exp(-np.maximum(te, 0.0) / g.STEAM_TAU)))


def _track(fn, i0: int, i1: int, t_end: float) -> tuple[np.ndarray, np.ndarray]:
    """fn (of film time) at each sample, evaluated on a 240 Hz grid, and its rate against film time."""
    t0, t1 = i0 / SR, i1 / SR
    grid = np.arange(t0, t1 + 1.0 / GRID_HZ, 1.0 / GRID_HZ)
    s = np.array([fn(float(min(x, t_end - 1e-6))) for x in grid])
    ts = np.arange(i0, i1) / SR
    v = np.interp(ts, grid, s)
    rate = np.interp(ts, grid[:-1] + 0.5 / GRID_HZ, np.diff(s) * GRID_HZ) if len(grid) > 1 else np.zeros_like(ts)
    return v, rate


def _crossings(v: np.ndarray, rate: np.ndarray, i0: int, value: float, up: bool = True) -> list[tuple[float, float]]:
    """Film times (and the picture's rate there) where v passes `value` going up (or down)."""
    a, b = v[:-1], v[1:]
    hit = np.nonzero((a < value) & (b >= value))[0] if up else np.nonzero((a > value) & (b <= value))[0]
    return [((i0 + int(k)) / SR, float(abs(rate[int(k)]))) for k in hit]


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _flutter(n: int, rng, lo: float = 2.0, hi: float = 11.0, depth: float = 0.3) -> np.ndarray:
    return np.clip(1.0 + depth * _band_noise(n, lo, hi, rng), 0.25, 2.0)


def _sprinkle(n: int, rng, per_s: np.ndarray, make, block_s: float = 0.01) -> np.ndarray:
    """Short sounds dropped at random, `per_s` of them a second (an array over the samples)."""
    out = np.zeros(n)
    blk = max(1, int(block_s * SR))
    for b0 in range(0, n, blk):
        lam = float(per_s[b0]) * block_s
        if lam <= 0.0:
            continue
        for _ in range(int(rng.poisson(lam))):
            sig = make(rng)
            _place(out, (b0 + int(rng.integers(0, blk))) / SR, sig, 1.0)
    return out


# ---------------------------------------------------------------- the bay's sounds

def _summer(n: int, rng, t: np.ndarray) -> np.ndarray:
    """A summer driveway: distant traffic and air, leaves, and now and then a bird."""
    air = db(-40) * _band_noise(n, 60, 520, rng) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t))
    leaves = db(-53) * _band_noise(n, 2500, 7500, rng) * _flutter(n, rng, 0.2, 1.5, 0.4)
    birds = _sprinkle(n, rng, np.full(n, 0.45), _bird, 0.05)
    return air + leaves + db(-41) * birds


def _bird(rng) -> np.ndarray:
    """Two or three quick chirps."""
    out = np.zeros(int(0.5 * SR))
    at, f0 = 0.0, rng.uniform(2700, 4300)
    for _ in range(int(rng.integers(2, 4))):
        m = int(rng.uniform(0.04, 0.09) * SR)
        tt = np.arange(m) / SR
        f = f0 * (1.0 + rng.uniform(-0.3, 0.35) * tt / tt[-1]) * (1.0 + 0.04 * np.sin(2 * np.pi * 32 * tt))
        _place(out, at, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.clip(np.sin(np.pi * tt / tt[-1]), 0.0, None) ** 1.5,
               rng.uniform(0.5, 1.0))
        at += m / SR + rng.uniform(0.03, 0.08)
    return out


def _metal_tick(rng) -> np.ndarray:
    """A hot engine's metal ticking as it cools."""
    return _knock(rng, rng.uniform(2300, 4300), 0.0025, 0.03) * rng.uniform(0.35, 1.0)


def _roar(n: int, rng, te: np.ndarray, rate: np.ndarray) -> np.ndarray:
    """The geyser: the jet's roar and rumble, its steam's hiss, the drops spattering back onto the engine, the coolant still boiling
    in the neck once the jet has gone. Two layers (real time and the opening's slow motion), cross-faded by the picture's speed."""
    jr, stm = _jet(te), _steam(te)
    if not (jr.any() or stm.any()):
        return np.zeros(n)
    p = np.array([pitch(abs(r)) for r in rate[:: max(1, n // 400)]])
    p = np.interp(np.arange(n), np.arange(0, n, max(1, n // 400))[: len(p)], p)
    w = np.clip((p - P_SLOW) / (1.0 - P_SLOW), 0.0, 1.0)
    fl = _flutter(n, rng)
    out = np.zeros(n)
    for pp, ww in ((1.0, w), (P_SLOW, 1.0 - w)):
        roar = _band_noise(n, 180 * pp, 4200 * pp, rng)
        rumble = _band_noise(n, 32 * pp, 230 * pp, rng)
        hiss = _band_noise(n, 2600 * pp, 9500 * pp, rng)
        body = jr ** 0.8 * (0.8 * roar + 0.75 * rumble) * fl
        steam = (0.55 * np.clip(stm - 0.6 * jr, 0.0, None) + 0.3 * jr) * hiss
        out += ww * (body + steam)
    land = _jet(te - SPATTER_LAG) * np.clip(np.abs(rate), 0.0, 1.0)

    def drop(r):
        m = int(0.012 * SR)
        k = r.uniform(0.5, 1.0)
        return _band_noise(m, 1400 * k, 7000 * k, r) * _env(m, 0.0003, 0.003) * r.uniform(0.15, 0.6)
    out += 0.55 * _sprinkle(n, rng, 160.0 * land, drop)
    gurgle = np.clip(stm - jr, 0.0, None) * np.clip(np.abs(rate), 0.0, 1.0)

    def blub(r):
        m = int(r.uniform(0.02, 0.045) * SR)
        tt = np.arange(m) / SR
        f = r.uniform(140, 380) * (1.0 + 0.9 * tt / tt[-1])
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.012) * r.uniform(0.3, 0.8)
    out += 0.5 * _sprinkle(n, rng, 26.0 * gurgle, blub)
    return out


def _pre_pop(n: int, rng, te: np.ndarray) -> np.ndarray:
    """The last second before the cap blows: a hiss and a thin whistle rising out of the neck."""
    pre = np.clip(1.0 + te, 0.0, 1.0) ** 2 * (te < 0.0)
    if not pre.any():
        return np.zeros(n)
    f = 1700.0 + 900.0 * pre
    whistle = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return pre * (0.5 * _band_noise(n, 3000, 9000, rng) + 0.22 * whistle)


def _cap_pop(p: float, rng) -> np.ndarray:
    """The cap blown off: a crack, its steel shell ringing, the pressure's whoomph, and a bass hit (an editor's layer)."""
    n = int(2.0 * SR)
    t = np.arange(n) / SR
    crack = _band_noise(n, 1200 * p, 9000 * p, rng) * _env(n, 0.0004, 0.012 / p)
    ring = sum(a * np.sin(2 * np.pi * f * p * t + ph) * np.exp(-t / (d / p))
               for f, a, d, ph in ((2350, 0.45, 0.05, 0.3), (3720, 0.3, 0.035, 1.4), (5150, 0.15, 0.02, 2.1)))
    whoomph = _band_noise(n, 60 * p, 900 * p, rng) * _env(n, 0.003, 0.18 / p)
    boom = np.sin(2 * np.pi * np.cumsum(85 * p * np.exp(-t / 0.1) + 36 * p) / SR) * _env(n, 0.002, 0.4 / p)
    return 0.9 * crack + 0.45 * ring + 0.8 * whoomph + 1.1 * boom


def _cap_clatter(rng, p: float = 1.0) -> np.ndarray:
    """The small steel cap bouncing on the concrete: bright knocks, closer and softer, then a short roll."""
    n = int(1.4 * SR)
    out = np.zeros(n)
    at, gain = 0.0, 1.0
    for _ in range(4):
        k = _knock(rng, rng.uniform(900, 1700) * p, 0.008 / p, 0.12)
        tt = np.arange(int(0.12 * SR)) / SR
        k = k + 0.4 * np.sin(2 * np.pi * 2900 * p * tt) * np.exp(-tt / (0.03 / p))
        _place(out, at, k, gain)
        at += rng.uniform(0.09, 0.18) / p
        gain *= 0.6
    m = int(0.5 * SR)
    _place(out, at, _band_noise(m, 1500, 6000, rng) * _env(m, 0.01, 0.12) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * np.arange(m) / SR)), 0.2)
    return out


def _idle(n: int, rng, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """A warm four-cylinder idling under the open hood (800 rpm: 26.7 firings a second), and its radiator fan."""
    ph = 2 * np.pi * 26.7 * t
    tone = np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph + 1.0) + 0.15 * np.sin(4 * ph + 2.0)
    rumble = _band_noise(n, 30, 260, rng) * (0.7 + 0.3 * np.sin(ph))
    fan = _band_noise(n, 280, 2600, rng) * (0.85 + 0.15 * np.sin(2 * np.pi * 87 * t))
    return 0.5 * tone + 0.45 * rumble, fan


def _pour(n: int, rng, u: np.ndarray) -> np.ndarray:
    """Antifreeze out of the jug: the stream's wash, the jug gulping air, and the neck filling once the stream reaches it."""
    t = np.arange(n) / SR
    wash = _band_noise(n, 260, 2200, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 4.3 * t))
    glug = np.zeros(n)
    at = 0.05
    while at < n / SR:
        m = int(0.07 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(150, 210) * (1.0 + 1.1 * tt / tt[-1])
        _place(glug, at, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.025), rng.uniform(0.6, 1.0))
        at += rng.uniform(0.2, 0.3)
    fill = _band_noise(n, 500, 4200, rng) * np.clip((u - 0.9) / 0.1, 0.0, 1.0)
    return (0.5 * wash + 0.7 * glug + 0.6 * fill) * _hold(n, 0.06, 0.08)


def _wind(n: int, rng, t: np.ndarray) -> np.ndarray:
    """A cold field: wind in gusts and a thin whistle over the snow."""
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.31 * t + 0.7) * np.sin(2 * np.pi * 0.17 * t + 2.0)
    return gust * (_band_noise(n, 90, 900, rng) + 0.18 * _band_noise(n, 950, 1300, rng))


# ---------------------------------------------------------------- the cut-open engine's and cap's sounds

def _firing(rng) -> np.ndarray:
    """One combustion, heard through the block: a low thump and the valve train's small tick."""
    m = int(0.4 * SR)
    out = _knock(rng, 62, 0.07, 0.4) + 0.5 * _band_noise(m, 120, 1400, rng) * _env(m, 0.002, 0.035)
    _place(out, 0.02, _knock(rng, 1900, 0.003, 0.03), 0.15)
    return out


def _boil(n: int, rng, boil: np.ndarray, flash: np.ndarray) -> np.ndarray:
    """Water nearing its boil: bubbles ticking on the hot wall, then seething; a flash boil roars."""
    seethe = _band_noise(n, 250, 3200, rng) * boil ** 1.6 * _flutter(n, rng, 3, 15, 0.25)
    roar = _band_noise(n, 40, 420, rng) * flash ** 1.2 * _flutter(n, rng, 2, 9, 0.3)
    per_s = np.where((boil > 0.02) | (flash > 0.02), 6.0 + 90.0 * boil + 160.0 * flash, 0.0)

    def bubble(r):
        m = int(r.uniform(0.01, 0.03) * SR)
        tt = np.arange(m) / SR
        f = r.uniform(300, 1100) * (1.0 + 0.8 * tt / tt[-1])
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.008) * r.uniform(0.2, 0.6)
    return 0.55 * seethe + 0.9 * roar + _sprinkle(n, rng, per_s, bubble)


def _whump(rng) -> np.ndarray:
    """The whole jacket flashing to steam: a low whump under a burst of seething."""
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t / 0.15) + 38) / SR) * _env(n, 0.004, 0.35)
    burst = _band_noise(n, 300, 5000, rng) * _env(n, 0.006, 0.25)
    return 1.1 * sub + 0.7 * burst


def _ice(n: int, rng, grow: np.ndarray, ice: np.ndarray) -> np.ndarray:
    """Ice growing: a crackle as fast as it grows, and a low creak as it fills the jacket."""
    def click(r):
        m = int(0.008 * SR)
        return _band_noise(m, 2000, 8000, r) * _env(m, 0.0002, r.uniform(0.0015, 0.004)) * r.uniform(0.2, 0.9)
    t = np.arange(n) / SR
    f = 70 + 25 * np.sin(2 * np.pi * 0.7 * t) + 30 * ice
    ph = 2 * np.pi * np.cumsum(f) / SR
    creak = (np.sin(ph) + 0.5 * np.sin(2.07 * ph + 0.5)) * np.clip((ice - 0.6) / 0.4, 0.0, 1.0)
    return _sprinkle(n, rng, 70.0 * np.clip(grow, 0.0, None), click) + 0.35 * creak


def _crack(rng) -> np.ndarray:
    """The cast-iron wall cracking: a sharp snap, the iron's ring and a thud."""
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    snap = _band_noise(n, 800, 9000, rng) * _env(n, 0.0003, 0.006)
    ring = sum(a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / d) for f, a, d, ph in ((1150, 0.5, 0.12, 0.2), (1900, 0.35, 0.08, 1.1),
                                                                                       (3050, 0.2, 0.05, 2.3)))
    out = 1.0 * snap + 0.5 * ring
    _place(out, 0.0, _knock(rng, 90, 0.06, 0.4), 0.9)
    return out


def _pressure(n: int, rng, pr: np.ndarray) -> np.ndarray:
    """The sealed system's pressure: a hum and a faint hiss, both rising with it."""
    f = 95.0 + 75.0 * pr
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR + 0.4)
    return pr ** 0.8 * (0.35 * tone + 0.4 * pr ** 0.7 * _band_noise(n, 1500, 4500, rng))


# ---------------------------------------------------------------- the timeline

ENGINE_SET_FIRE_DB = -27.0


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6161)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})

    quiet = np.ones(n_samples)               # the scene's sound under the rewind and the freeze
    t_flash = tl.word_at(5, "boils") - 0.04
    for s in segs:
        sh = s["shot"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        lab = s["label"]
        tt = t_film[i0:i1]
        if sh["set"] == "bay":
            amb[i0:i1] += _summer(n, rng, tt) * _hold(n, 0.01, 0.01)
            if sh.get("erupt"):
                te, rate = _track(lambda x: tl.erupt_time(s, x), i0, i1, s["t1"])
                body = db(-21) * _roar(n, rng, te, rate) + db(-27) * _pre_pop(n, rng, te)
                scene[i0:i1] += body * _hold(n, 0.004, 0.004)
                if _jet(te).any():
                    ev(s["t0"], "the geyser's roar and steam" + (" (slowed)" if float(np.median(np.abs(rate))) < 0.5 else ""), s)
                for at, r in _crossings(te, rate, i0, 0.0):
                    _place(fx, at, _cap_pop(pitch(r), rng), db(-9))
                    ev(at, "the cap blows: a crack, its ring, a whoomph and a bass hit" + (" (slow motion)" if r < 0.5 else ""), s)
                for at, r in _crossings(te, rate, i0, CAP_LAND):
                    _place(scene, at, _cap_clatter(rng, pitch(r)), db(-25))
                    ev(at, "the cap clattering down on the drive", s)
                for at, r in _crossings(te, rate, i0, 0.0, up=False):
                    back = _cap_pop(1.0, rng)[: int(0.45 * SR)][::-1] * np.linspace(0.0, 1.0, int(0.45 * SR)) ** 2
                    _place(fx, at - len(back) / SR, back, db(-17))
                    _place(fx, at, _knock(rng, 420, 0.02, 0.2), db(-19))
                    ev(at, "the pop played backwards: the cap drops back on", s)
                calm = (te <= 0.0) & (np.abs(rate) < 0.05)
                if calm.any():
                    scene[i0:i1] += db(-35) * _sprinkle(n, rng, 2.2 * calm, _metal_tick)
            elif sh.get("pour"):
                u, _r = _track(lambda x: tl._pchip(*tl._knots(s, sh["pour"]), x), i0, i1, s["t1"])
                scene[i0:i1] += db(-27) * _pour(n, rng, u)
                ev(s["t0"], "the antifreeze glugging out of the jug", s)
            elif lab.startswith(("B3", "B4")):
                eng, fan = _idle(n, rng, tt)
                scene[i0:i1] += (db(-33) * eng + db(-38 if lab.startswith("B3") else -31) * fan) * _hold(n, 0.02, 0.02)
                ev(s["t0"], "the engine idling, its radiator fan", s)
                if lab.startswith("B4"):
                    scene[i0:i1] += db(-30) * _band_noise(n, 140, 1500, rng) * np.linspace(0.6, 1.0, n) * _hold(n, 0.15, 0.05)
                    ev(s["t0"], "air rushing through the radiator", s)
            else:
                scene[i0:i1] += db(-35) * _sprinkle(n, rng, np.full(n, 2.2), _metal_tick)
                ev(s["t0"], "the hot engine ticking as it cools", s)
        elif sh["set"] == "winter":
            amb[i0:i1] += db(-33) * _wind(n, rng, tt) * _hold(n, 0.05, 0.05)
            ev(s["t0"], "winter wind over the snow", s)
        elif sh["set"] == "eng":
            amb[i0:i1] += db(-52) * _band_noise(n, 70, 900, rng)
            vals = sh["vals"]

            def tr(name):
                if name not in vals:
                    return np.zeros(n), np.zeros(n)
                return _track(lambda x: float(tl._value(s, name, x)), i0, i1, s["t1"])
            boil, _ = tr("boil")
            flash, frate = tr("flash")
            if boil.any() or flash.any():
                scene[i0:i1] += db(-25) * _boil(n, rng, boil, flash) * _hold(n, 0.005, 0.005)
                ev(s["t0"], "the water " + ("flashing to steam" if flash.any() else "simmering and seething" if boil.max() > 0.6 else "starting to simmer"), s)
            for at, _r in _crossings(flash, frate, i0, 0.05):
                _place(fx, at, _whump(rng), db(-11))
                ev(at, "the flash boil: a whump", s)
            if sh.get("engine"):
                c0, rate = sh["engine"]
                k = math.floor(c0) + 1
                while True:
                    at = s["t0"] + (k - c0) / rate
                    if at >= s["t1"]:
                        break
                    if float(tl._value(s, "flame", at)) > 0.5:
                        _place(scene, at, _firing(rng), db(ENGINE_SET_FIRE_DB))
                    k += 1
                ev(s["t0"], "the engine firing, slowed", s)
            ice, irate = tr("ice")
            if ice.any() and float(np.max(irate)) > 0.0:
                scene[i0:i1] += db(-27) * _ice(n, rng, irate, ice)
                ev(s["t0"], "ice crackling as it grows", s)
            cr, crate = tr("crack")
            for at, _r in _crossings(cr, crate, i0, 0.02):
                _place(fx, at, _crack(rng), db(-12))
                ev(at, "the iron wall cracking", s)
        else:                                                    # the cap cut in half
            amb[i0:i1] += db(-52) * _band_noise(n, 70, 900, rng)
            pr, prate = _track(lambda x: float(tl._value(s, "pressure", x)), i0, i1, s["t1"])
            lift, lrate = _track(lambda x: float(tl._value(s, "lift", x)), i0, i1, s["t1"])
            scene[i0:i1] += db(-33) * _pressure(n, rng, pr) * _hold(n, 0.01, 0.01)
            ev(s["t0"], "the pressure's hum", s)
            if lab.startswith("D2"):
                at = tl.word_at(4, "builds")
                _place(scene, at - 0.1, _creak(int(0.55 * SR), rng, 1.0, 190, 330), db(-31))
                ev(at, "the valve's spring creaking", s)
            for at, _r in _crossings(lift, lrate, i0, 0.001):
                _place(fx, at, _cap_pop(1.0, rng), db(-13))
                ev(at, "the cap lifts off its seal: a pop", s)
                j0 = int(round(at * SR)) - i0
                m = n - j0
                hiss = _band_noise(m, 1800, 9500, rng) * np.clip(pr[j0:], 0.0, 1.0) ** 0.7 * _env(m, 0.003, 10.0)
                scene[i0 + j0:i1] += db(-19) * hiss
                ev(at, "the pressure let go: a burst of hiss", s)
            if lab.startswith("H2"):
                scene[i0:i1] += db(-37) * _sprinkle(n, rng, np.full(n, 1.6), _metal_tick)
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
        if lab == "A3-weird":
            at = tl.word_at(1, "part") + 0.05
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
        if s.get("reveal"):
            _place(fx, t_flash - RISE_S, reveal_sting(SR), db(-9))
            ev(t_flash, "signature reveal sting", s)
    q = np.convolve(quiet, np.ones(480) / 480, mode="same")       # 10 ms ramps
    amb *= q
    scene *= q

    # the beat: 96 beats over the film (so it loops with the picture); out from the freeze to line 2, and for the held breath
    # between "the pressure's gone" and the flash boil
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
    a3 = next(x for x in segs if x["label"] == "A3-weird")
    b1 = next(x for x in segs if x["label"] == "B1-heat")
    out_mask = np.zeros(n_samples)
    for a, b in ((a3["t0"], b1["t0"]), (tl.word_at(5, "gone") + 0.15, t_flash)):
        out_mask[int(a * SR):int(b * SR)] = 1.0
    out_mask = np.convolve(out_mask, np.ones(2400) / 2400, mode="same")   # 50 ms fades
    music *= 1.0 - out_mask
    music *= db(-27)
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm), out from the freeze to line 2 "
                   "and before the flash boil", "segment": None})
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
