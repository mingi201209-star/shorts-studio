"""EP.66 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.65's pawl_sfx, EP.62's wheel_sfx):

- the road, on flap_sim's clock (each shot's tau and how fast the picture runs it):
  - the rig at 65 mph (EP.62's: the diesel's drone, eighteen tyres' roar, the wind), pitched down in the slow motion; the slower
    rig (30 mph) that shows the flap's catch quieter and lower; heard from behind, the wake's air;
  - the car behind: from inside (the driver's view) its cabin's muffled roar and the truck's drone ahead, from outside its tyres
    and wind swelling as it comes on;
  - the stone: the tread crunching over the gravel and snapping it into a groove, a tick as it pops out of the tread (the tread
    peeling off the road in the slowest shot), its whizz, and the hit on the windshield (a deep thump through the glass, a hard
    tock, the crack running out, the glass powder's hiss);
  - the rig passing the roadside (its roar and the diesel's note falling as it goes by: the Doppler shift), the stones it throws
    ticking on the road;
  - the flaps: the rubber fluttering in the air (hanging, blown back like a sail, held by its bracket), the air hissing and
    whistling through the slats, a stone's thud on the rubber, its clack on a louvre and its click on the road, the flap tearing
    off (the rubber ripping) and flapping away;
- the yard: a truck stop's air (EP.62's: the highway far off, a few birds);
- the freeze (C2): the world cut to a low hum under a freeze hit and the channel's reveal sting; the unfreeze, a reversed swell into
  the stone rising again;
- the edit's sounds (fuel_sfx's kit): a marker's squeak for each circle, for the arrow and for each stroke of its cross, ticks at
  the measure's ends, the angle's arc, a soft swish with each trace, a rising whoosh on the zoom cut;
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice, out for the freeze.

The loop: the film's first frame is 4 ms (of the clock) after the stone meets the glass, so the hit's sound starts where the last
shot's clock reaches the glass, and again a film's length earlier (its rest plays from the first frame): looped, it is one sound.
The voice starts at once (hook rule 4)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import _creak, _duck, _freeze_hit, _hold, _marker, _riser, _tick, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, glass, limit, lufs, read_wav, write_wav
from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_overlay as ov
from benchmarks.mud_flaps import flap_sim as fs
from benchmarks.mud_flaps import flap_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _crossings, _flutter, _sprinkle, _track
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.wheel_off.wheel_sfx import _clink, _lot, _rig

BEATS = 96                          # 24 bars of 4 over the film: the beat loops with the picture
BASS = (41.2, 49.0, 43.65, 36.71)   # E, G, F, D: one note a bar
C_AIR = 343.0                       # m/s: sound in air (the pass-by's Doppler shift)
DIESEL_HZ = 1450 / 60 * 3           # a six-cylinder four-stroke at 1450 rpm (65 mph in top gear): 72.5 firings a second
CATCH_PITCH = 0.62                  # the 30 mph rig against the 65 mph one: lower ...
CATCH_GAIN = 0.55                   # ... and quieter
REVEAL_WORD = (3, "isn't")          # the sting lands on "that stone ISN'T thrown back at all"


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _pitch_curve(rate: np.ndarray) -> np.ndarray:
    n = len(rate)
    step = max(1, n // 400)
    idx = np.arange(0, n, step)
    return np.interp(np.arange(n), idx, np.array([pitch(abs(float(r))) for r in rate[idx]]))


# ---------------------------------------------------------------- the road

def _cabin(n: int, rng, p: np.ndarray) -> np.ndarray:
    """Inside the car behind the truck: the road's roar through the floor, muffled; the truck's drone ahead; the wind on the glass."""
    pm = float(np.mean(p))
    t = np.arange(n) / SR
    roar = _band_noise(n, 30 * pm, 300 * pm, rng) * _flutter(n, rng, 0.4, 3.0, 0.15)
    mid = _band_noise(n, 250 * pm, 1100 * pm, rng)
    ph = 2 * np.pi * np.cumsum(0.5 * DIESEL_HZ * p) / SR
    drone = np.sin(ph) + 0.5 * np.sin(2 * ph + 0.7) + 0.25 * np.sin(3 * ph + 1.9)
    wind = _band_noise(n, 600 * pm, 3200 * pm, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.31 * t))
    return 0.9 * roar + 0.35 * mid + 0.18 * drone + 0.12 * wind


def _car_by(n: int, rng, p: np.ndarray, k: np.ndarray) -> np.ndarray:
    """The car from outside: its tyres' roar and the wind it pushes, as loud as k (how near it is)."""
    pm = float(np.mean(p))
    tyres = _band_noise(n, 110 * pm, 1900 * pm, rng) * _flutter(n, rng, 0.6, 4.0, 0.12)
    wind = _band_noise(n, 450 * pm, 5200 * pm, rng)
    low = _band_noise(n, 35 * pm, 160 * pm, rng)
    return k * (0.7 * tyres + 0.45 * wind + 0.5 * low)


def _chip(rng, p: float, inside: bool) -> np.ndarray:
    """A stone striking a windshield at 63 mph (the closing speed): a deep thump through the glass (heavier from inside), a hard tock,
    the crack running out in a burst of tiny snaps, the glass powder's hiss and a glassy shimmer; p < 1: the slow motion's drop."""
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    thump = np.sin(2 * np.pi * np.cumsum(95 * p * np.exp(-t / 0.05) + 42 * p) / SR) * _env(n, 0.0015, 0.16 / p)
    tock = (np.sin(2 * np.pi * 880 * p * t) + 0.5 * np.sin(2 * np.pi * 1730 * p * t + 0.6)) * np.exp(-t / (0.035 / p))
    crack = _band_noise(n, 1800 * p, 11000 * p, rng) * _env(n, 0.0002, 0.012 / p)
    out += (1.25 if inside else 0.8) * thump + 0.7 * tock + 0.9 * crack
    m = int(0.012 * SR)
    for _ in range(26):                                    # the star running out: snaps, thick at first
        at = 0.004 / p + rng.exponential(0.06) / p
        f = rng.uniform(2600, 7800) * p
        tt = np.arange(m * 3) / SR
        _place(out, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.004 / p)), rng.uniform(0.12, 0.4))
    hiss = _band_noise(n, 3000 * p, 12000 * p, rng) * _env(n, 0.004 / p, 0.25 / p)
    out += 0.22 * hiss
    _place(out, 0.003 / p, glass(p, rng), 0.35)
    return out


def _crunch(n: int, rng, p: np.ndarray, per_s: float) -> np.ndarray:
    """The tread rolling over gravel: grit crunching, popping out from under it."""
    pm = float(np.mean(p))
    grit = _sprinkle(n, rng, np.full(n, per_s), lambda r: _knock(r, r.uniform(700, 2600) * pm, 0.004 / pm, 0.06), 0.005)
    bed = _band_noise(n, 300 * pm, 3000 * pm, rng) * _flutter(n, rng, 3.0, 18.0, 0.5)
    return 0.6 * grit + 0.25 * bed


def _snap_in(rng, p: float) -> np.ndarray:
    """The stone snapped into the groove: a short rubbery knock and a click."""
    out = np.zeros(int(0.6 * SR))
    _place(out, 0.0, _knock(rng, 420 * p, 0.03 / p, 0.5), 0.8)
    _place(out, 0.004 / p, _knock(rng, 2300 * p, 0.006 / p, 0.12), 0.6)
    return out


def _pop_out(rng, p: float) -> np.ndarray:
    """The stone flicked out of the tread: the groove's rubber letting go (a squeak) and a tick."""
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    squeak = np.sin(2 * np.pi * np.cumsum((1300 + 900 * np.exp(-t / (0.02 / p))) * p) / SR) * _env(n, 0.001, 0.02 / p)
    out = 0.35 * squeak
    _place(out, 0.0, _knock(rng, 1500 * p, 0.008 / p, 0.3), 0.9)
    return out


def _whizz(rng, dur: float, p: float, toward: bool = True) -> np.ndarray:
    """A small stone whizzing past: a thin band of air swelling as it comes (toward: up to its end, else through its middle)."""
    n = int(dur * SR)
    u = np.arange(n) / max(n - 1, 1)
    lo, hi = 1400 * p, 7000 * p
    x = (1 - u) * _band_noise(n, lo, (lo + hi) / 2, rng) + u * _band_noise(n, (lo + hi) / 2, hi, rng)
    env = u ** 2.4 if toward else np.sin(np.pi * u) ** 2
    return x * env


def _peel(n: int, rng) -> np.ndarray:
    """The tread peeling up off the road, very slowly: a low sticky tearing, crackling."""
    t = np.arange(n) / SR
    tear = _band_noise(n, 70, 700, rng) * (0.6 + 0.4 * np.abs(_band_noise(n, 4, 30, rng)))
    pops = _sprinkle(n, rng, np.full(n, 18.0), lambda r: _knock(r, r.uniform(250, 800), 0.01, 0.08), 0.01)
    return (0.8 * tear + 0.4 * pops) * np.clip(t / 0.25, 0.0, 1.0)


def _ticks(n: int, rng, per_s: float, p: np.ndarray) -> np.ndarray:
    """Thrown stones landing on the road and skittering: sparse bright ticks."""
    pm = float(np.mean(p))
    return _sprinkle(n, rng, np.full(n, per_s), lambda r: _knock(r, r.uniform(2200, 5200) * pm, 0.003 / pm, 0.05)
                     * r.uniform(0.3, 1.0), 0.01)


def _passby(n: int, rng, t_film: np.ndarray, clk: np.ndarray, rate: np.ndarray, cam_y: np.ndarray, v: float) -> np.ndarray:
    """The rig going past a camera at the roadside: the tractor's diesel and drive tyres, then the trailer's tandem, each as loud as it
    is near, the diesel's note falling as it passes (the Doppler shift), and a gust behind the trailer."""
    dx = 5.6                                                        # m: the camera from the rig's left side
    out = np.zeros(n)
    for y_off, gain, drone in ((16.0, 1.0, True), (2.5, 0.85, False)):
        y = v * clk + y_off
        d = np.sqrt(dx * dx + (y - cam_y) ** 2 + 1.0)
        vr = v * (y - cam_y) / d                                    # m/s: + going away
        k = np.clip(7.0 / (d + 2.0), 0.0, 1.0)
        dop = C_AIR / (C_AIR + vr)
        tyres = _band_noise(n, 140, 2600, rng) * _flutter(n, rng, 0.5, 3.0, 0.12)
        sig = 0.75 * tyres + 0.5 * _band_noise(n, 30, 220, rng)
        if drone:
            ph = 2 * np.pi * np.cumsum(DIESEL_HZ * dop) / SR
            sig = sig + 0.55 * (np.sin(ph) + 0.6 * np.sin(2 * ph + 0.4) + 0.35 * np.sin(3 * ph + 1.2))
        out += gain * k ** 1.4 * sig
    tail_y = v * clk
    gust = np.clip(1.0 - np.abs(tail_y - cam_y) / 6.0, 0.0, 1.0) * (tail_y > cam_y - 6.0)
    out += 0.6 * gust * _band_noise(n, 200, 4000, rng)
    return out


# ---------------------------------------------------------------- the flaps

def _flap_flutter(n: int, rng, hz: np.ndarray, amt: np.ndarray, p: float = 1.0) -> np.ndarray:
    """A rubber flap beating in the air: a low flub at each beat and the rubber's slap, as hard as amt, hz beats a second."""
    ph = 2 * np.pi * np.cumsum(hz) / SR
    beat = np.clip(np.sin(ph), 0.0, None) ** 3
    flub = _band_noise(n, 60 * p, 520 * p, rng)
    slap = _band_noise(n, 500 * p, 3200 * p, rng) * np.clip(np.sin(ph + 0.4), 0.0, None) ** 12
    return amt * (0.8 * flub * (0.35 + 0.65 * beat) + 0.45 * slap)


def _slats(n: int, rng, p: float, k: float = 1.0) -> np.ndarray:
    """The air through the louvres: a hiss and a faint two-note whistle."""
    t = np.arange(n) / SR
    hiss = _band_noise(n, 1500 * p, 7500 * p, rng) * _flutter(n, rng, 0.8, 5.0, 0.2)
    vib = 1.0 + 0.012 * np.sin(2 * np.pi * 5.3 * t)
    whistle = np.sin(2 * np.pi * np.cumsum(1720 * p * vib) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(2580 * p * vib) / SR + 1.1)
    return k * (0.7 * hiss + 0.09 * whistle)


def _thud(rng, p: float) -> np.ndarray:
    """A stone hitting the heavy rubber: a dull thud and the sheet's short slap."""
    n = int(0.6 * SR)
    out = _knock(rng, 165 * p, 0.05 / p, 0.6)
    out = out + 0.55 * _band_noise(n, 220 * p, 1900 * p, rng) * _env(n, 0.0008, 0.022 / p)
    return out


def _clack(rng, p: float) -> np.ndarray:
    """A stone hitting a louvre's edge: a harder rubbery clack over the thud."""
    out = 0.7 * _thud(rng, p)
    _place(out, 0.0, _knock(rng, 760 * p, 0.018 / p, 0.3), 0.8)
    return out


def _land(rng, p: float) -> np.ndarray:
    """The stone dropping onto the road: a small click and a skitter (EP.62's nut, light and high)."""
    return 0.5 * _clink(rng, 1.7 * p)


def _rip(rng) -> np.ndarray:
    """A worn flap tearing off at its clamp: the rubber ripping in jerks."""
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    jerks = (np.abs(_band_noise(n, 15, 60, rng)) > 0.7).astype(float)
    return 0.9 * _band_noise(n, 300, 5200, rng) * (0.35 + 0.65 * jerks) * np.clip(1.0 - t / 0.42, 0.0, 1.0)


def _tumble(n: int, rng, whups_hz: float, p: float) -> np.ndarray:
    """The torn flap flipping through the air: a whup each half turn, its broad face cutting the wind."""
    t = np.arange(n) / SR
    env = np.abs(np.sin(np.pi * whups_hz * t)) ** 3
    return _band_noise(n, 150 * p, 1400 * p, rng) * env * np.clip(t / 0.05, 0.0, 1.0)


def _slap(rng, p: float) -> np.ndarray:
    """The flap slapping down flat on the asphalt: a wide flat smack, a little grit."""
    m = int(0.18 * SR)
    return _knock(rng, 120 * p, 0.04, 0.22) + 0.6 * np.pad(_band_noise(m, 500 * p, 4000 * p, rng) * _env(m, 0.001, 0.03),
                                                           (0, int(0.22 * SR) - m))


def _skid(n: int, rng, p: float) -> np.ndarray:
    """Rubber skidding over asphalt: a rough scraping hiss with grit in it."""
    t = np.arange(n) / SR
    rough = 0.6 + 0.4 * np.abs(_band_noise(n, 20, 90, rng))
    return _band_noise(n, 250 * p, 2600 * p, rng) * rough * np.clip(t / 0.03, 0.0, 1.0)


def _hum(n: int, rng) -> np.ndarray:
    """The freeze's world: a low steady hum and a breath of air."""
    t = np.arange(n) / SR
    return 0.6 * np.sin(2 * np.pi * 55.0 * t) + 0.25 * np.sin(2 * np.pi * 110.0 * t + 0.5) + 0.3 * _band_noise(n, 40, 240, rng)


# ---------------------------------------------------------------- the mix

def _drop_land(scen: str) -> float:
    """The clock when the scenario's stone, dropped off the flap, lands on the road."""
    fs.flap_stone(scen, 0.01)
    ts, _P, ph, _hit = fs._DROPS[scen]
    k = np.nonzero(np.asarray(ph) == 2)[0]
    return float(ts[k[0]]) if len(k) else float("inf")


def _speaking(t: np.ndarray, attack: float = 0.03, release: float = 0.15) -> np.ndarray:
    """1 while the narration speaks (its words' spans), 0 between lines, smoothed (30 ms in, 150 ms out)."""
    on = np.zeros(len(t))
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for w in tl.words(k):
            on[(t >= w["start"]) & (t < w["end"])] = 1.0
    g = np.empty_like(on)
    acc = 0.0
    dt = float(t[1] - t[0]) if len(t) > 1 else 1.0 / SR
    a, r = 1 - math.exp(-dt / attack), 1 - math.exp(-dt / release)
    for i, x in enumerate(on):
        acc += (a if x > acc else r) * (x - acc)
        g[i] = acc
    return g


def _word_left(at: float) -> float:
    """Seconds of the narration's word still to come at film time `at` (0 between words)."""
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for w in tl.words(k):
            if w["start"] <= at < w["end"]:
                return w["end"] - at
    return 0.0


def _hit_t(scen: str) -> float:
    hit = fs.flap_stone(scen, 0.01)["hit"]
    return float(hit["t"]) if hit else float("inf")


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6666)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()
    music_gate = np.ones(n_samples)

    def ev_for(s):
        def ev(at, what):
            events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})
        return ev

    t_reveal = tl.word_at(*REVEAL_WORD)
    for s in segs:
        sh = s["shot"]
        lab = s["label"]
        ev = ev_for(s)
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        hold = _hold(n, 0.004, 0.004)
        if sh["set"] == "yard":
            amb[i0:i1] += _lot(n, rng, t_film[i0:i1]) * db(4)
            ev(s["t0"], "a truck stop: the highway far off, birds")
        elif lab == "C2-back":                                     # the freeze
            amb[i0:i1] += db(-40) * _hum(n, rng) * _hold(n, 0.01, 0.05)
            _place(fx, s["t0"], _freeze_hit(rng), db(-13))
            ev(s["t0"], "the freeze: a shutter's click, a low boom")
            a, b = int(0.05 * SR), int(0.3 * SR)
            music_gate[i0:i1] = 0.0
            music_gate[max(0, i0 - a):i0] = np.linspace(1.0, 0.0, i0 - max(0, i0 - a))
            music_gate[i1:i1 + b] = np.linspace(0.0, 1.0, len(music_gate[i1:i1 + b]))
        else:
            scen = sh["scen"]
            v = fs.SCENARIOS[scen]["v"]
            clk, rate = _track(lambda x: float(tl.clock_at(s, x)), i0, i1, s["t1"])
            p = _pitch_curve(rate)
            pm = float(np.mean(p))
            if sh.get("frame") == "car" and sh.get("glass") == "pov":      # inside the car
                scene[i0:i1] += db(-27) * _cabin(n, rng, p) * hold
                ev(s["t0"], "inside the car: the muffled road roar, the truck's drone ahead")
            elif lab == "C1-road":
                cam_y = np.full(n, tl.ROADSIDE["loc"][1]) + 0.6 * (t_film[i0:i1] - s["t0"]) / (s["t1"] - s["t0"])
                scene[i0:i1] += db(-17) * _passby(n, rng, t_film[i0:i1], clk, rate, cam_y, v) * hold
                ev(s["t0"], "the rig roars past the roadside: the diesel's note falling (Doppler)")
            elif sh.get("frame") == "hero":                                # riding with the stone
                wind = _band_noise(n, 250 * pm, 3200 * pm, rng) * _flutter(n, rng, 0.5, 3.0, 0.25)
                amb[i0:i1] += db(-33) * wind * hold
                stone_y = np.array([float(fs._flight_road(min(max(float(c), 0.0), fg.TAU_HIT))[1]) for c in clk[:: max(1, n // 200)]])
                idx = np.arange(0, n, max(1, n // 200))[: len(stone_y)]
                sy = np.interp(np.arange(n), idx, stone_y)
                d_rig = np.maximum(0.5, v * clk + fg.TYRE_BACK - sy)          # m: the stone to the rig's rear tyres
                scene[i0:i1] += db(-22) * np.clip(4.0 / (d_rig + 2.0), 0.0, 1.0) * _rig(n, rng, rate) * hold
                if lab == "C4-into":
                    nose = fg.car_y(clk) + fg.CAR_NOSE
                    k = np.clip(3.2 / (np.maximum(sy - nose, 0.3) + 1.6), 0.0, 1.5)
                    # the swell rides 6 dB under the voice: at full it sat level with "into it." and buried the line's payoff
                    scene[i0:i1] += db(-17) * _car_by(n, rng, p, k) * hold * db(-6) ** _speaking(t_film[i0:i1])
                    ev(s["t0"], "the car coming on: its tyres and wind swelling")
                ev(s["t0"], "riding with the stone: the wind, the rig going away")
            elif scen == "catch":
                scene[i0:i1] += db(-24) * CATCH_GAIN * _rig(n, rng, rate * CATCH_PITCH) * hold
                ev(s["t0"], "the slower rig (30 mph): its tyres and diesel")
            else:
                gain = db(-23)
                if lab == "H3-fuel":
                    gain = gain * np.linspace(1.0, 0.55, n)
                scene[i0:i1] += gain * _rig(n, rng, rate) * hold
                ev(s["t0"], "the rig at 65 mph: diesel, eighteen tyres, wind")
            if lab in ("A3-replay",):
                scene[i0:i1] += db(-20) * _car_by(n, rng, p, np.full(n, 0.8)) * hold
            if sh.get("spray") and lab != "C1-road":
                scene[i0:i1] += db(-31 if sh.get("glass") == "pov" else -27) * _ticks(n, rng, 9.0, p)
                ev(s["t0"], "thrown stones ticking on the road")
            if lab == "C1-road":
                scene[i0:i1] += db(-28) * _ticks(n, rng, 12.0, p)
            # the flaps' air
            fl = sh.get("flaps")
            if fl == "hang":
                hz = np.full(n, 2.6) * np.maximum(np.abs(rate), 0.15)
                scene[i0:i1] += db(-27) * _flap_flutter(n, rng, hz, np.full(n, 0.6), pm) * hold
                ev(s["t0"], "the hanging flap stirring in the air")
            elif fl == "sail":
                kk = np.array([float(tl._value(s, "flap_k", float(x), 1.0)) for x in t_film[i0:i1:max(1, n // 200)]])
                idx = np.arange(0, n, max(1, n // 200))[: len(kk)]
                k = np.interp(np.arange(n), idx, kk)
                hz = (4.0 + 6.0 * k) * np.maximum(np.abs(rate), 0.12)
                scene[i0:i1] += db(-22) * _flap_flutter(n, rng, hz, 0.35 + 0.75 * k, pm) * hold
                amb[i0:i1] += db(-30) * k * _band_noise(n, 300 * pm, 4500 * pm, rng) * hold
                ev(s["t0"], "the flap beating in the wind like a sail")
            elif fl == "bracket":
                hz = np.full(n, 11.0) * np.maximum(np.abs(rate), 0.12)
                scene[i0:i1] += db(-31) * _flap_flutter(n, rng, hz, np.full(n, 0.4), pm) * hold
                ev(s["t0"], "the held flap's tight rattle")
            elif fl == "slots":
                scene[i0:i1] += db(-29 if lab != "H2-verified" else -26) * _slats(n, rng, pm) * hold
                scene[i0:i1] += db(-32) * _flap_flutter(n, rng, np.full(n, 7.0) * np.maximum(np.abs(rate), 0.12),
                                                        np.full(n, 0.3), pm) * hold
                ev(s["t0"], "the air hissing and whistling through the slats")
            if lab == "H1-drag":
                amb[i0:i1] += db(-29) * _band_noise(n, 150, 3500, rng) * _flutter(n, rng, 0.3, 2.0, 0.3) * hold
            # the stone's moments (only in the shots that show it: its own close-ups, and the car meeting it)
            shows = sh.get("hero", True) and "hero" in sh.get("subject", [])
            car_on = sh.get("car", scen in ("hero", "sail"))
            if scen == "hero":
                for at, r in (_crossings(clk, rate, i0, fs.TAU_CAP) if shows else []):
                    _place(fx, at, _snap_in(rng, pitch(r)), db(-14))
                    ev(at, "the stone snapped into the groove")
                if lab == "B1-pickup":
                    scene[i0:i1] += db(-24) * _crunch(n, rng, p, 70.0) * hold
                    ev(s["t0"], "the tread crunching over the gravel")
                if lab == "B2-groove":
                    _place(scene, s["t0"] + 0.15, _creak(int(0.8 * SR), rng, 0.6, 180, 260), db(-30))
                    ev(s["t0"] + 0.15, "the stone grinding in its groove")
                if lab == "B4-peel":
                    scene[i0:i1] += db(-25) * _peel(n, rng) * hold
                    ev(s["t0"], "the tread peeling up off the road, very slowly")
                for at, r in (_crossings(clk, rate, i0, 0.0) if shows else []):
                    _place(fx, at, _pop_out(rng, pitch(r)), db(-13))
                    ev(at, "the stone flicked out of the tread")
                    if lab == "B3-fling":
                        _place(fx, at + 0.05, _whizz(rng, max(0.2, s["t1"] - at - 0.05), pitch(r)), db(-21))
                        ev(at + 0.05, "its whizz toward us")
                for at, r in (_crossings(clk, rate, i0, fg.TAU_HIT) if car_on else []):
                    inside = sh.get("glass") == "pov"
                    hit = _chip(np.random.default_rng(66), pitch(r), inside)
                    # landing inside a word with more of it to come (A3's replay hits mid-"windshield"), the glass's ring and hiss
                    # would bury the rest of the word: 5 dB down there; on a word's last sound or in a gap it plays full
                    mid = _word_left(at) > 0.15
                    _place(fx, at, hit, db(-11 if mid else -6))
                    ev(at, "the hit: a thump through the glass, the tock, the crack running, the powder's hiss"
                       + (" (5 dB down: it lands mid-word)" if mid else ""))
                    if inside:
                        _place(fx, at - 0.9, _whizz(rng, 0.9, 0.8), db(-24))
                        ev(at - 0.9, "the stone's whizz coming")
                    if sh.get("loop"):
                        _place(fx, at - film_s, hit, db(-6))                   # (its rest from the first frame: one sound, looped)
                        events.append({"film_s": 0.0, "sound": "the hit's rest from the first frame (the loop)", "segment": segs[0]["label"]})
            elif scen in ("catch", "bracket", "slots", "sail") and shows:
                for at, r in _crossings(clk, rate, i0, 0.0):
                    _place(fx, at, _pop_out(rng, pitch(r)), db(-17))
                    ev(at, "a stone flicked out of the tread")
                    if scen == "sail":
                        _place(fx, at + 0.04, _whizz(rng, 0.9, pitch(r), toward=False), db(-21))
                        ev(at + 0.04, "its whizz under the flap")
                if scen != "sail":
                    for at, r in _crossings(clk, rate, i0, _hit_t(scen)):
                        _place(fx, at, (_clack if scen == "slots" else _thud)(rng, pitch(r)), db(-10))
                        ev(at, "the stone hits the " + ("louvre" if scen == "slots" else "rubber"))
                    for at, r in _crossings(clk, rate, i0, _drop_land(scen)):
                        _place(fx, at, _land(rng, pitch(r)), db(-17))
                        ev(at, "it drops onto the road")
            if sh.get("flaps") == "fall":
                land = fs.TEAR_TAU + fs.torn_landing(-1)
                for at, r in _crossings(clk, rate, i0, fs.TEAR_TAU):
                    _place(fx, at, _rip(rng), db(-11))
                    ev(at, "the flap tears off at its clamp")
                    air_s = fs.torn_landing(-1) / max(r, 1e-3)              # its flight, in the film's (slowed) time
                    whups = abs(fs.TEAR_PITCH) / math.pi * r                  # two whups a turn
                    _place(fx, at + 0.05, _tumble(int(air_s * SR), rng, whups, pitch(r)), db(-20))
                    ev(at + 0.05, "the torn flap flipping through the air")
                for at, r in _crossings(clk, rate, i0, land):
                    _place(fx, at, _slap(rng, pitch(r)), db(-12))
                    ev(at, "the torn flap slaps down on the road")
                    m = max(1, i1 - int(at * SR))
                    _place(fx, at + 0.02, _skid(m, rng, pitch(r)) * np.linspace(1.0, 1.4, m), db(-22))
                    ev(at + 0.02, "it skids along the road toward us")
        if lab == "C3-up":
            _place(fx, s["t0"] - 0.45, _riser(0.45, rng), db(-22))
            ev(s["t0"], "the unfreeze: a reversed swell")
        # the edit
        for e in sh.get("fx", []):
            k, at = e[0], _when(s, e[1])
            if k == "circle":
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle")
            elif k == "xarrow":
                _place(fx, at, _marker(0.4, rng), db(-27))
                ev(at, "a marker's squeak: the arrow")
                for j in range(2):
                    a2 = at + ov.XARROW_X_AT + j * ov.XARROW_X_DUR / 2
                    _place(fx, a2, _marker(0.11, rng), db(-24))
                    _place(fx, a2, _knock(rng, 95, 0.04, 0.2), db(-26))
                ev(at + ov.XARROW_X_AT, "two marker strokes: the cross")
            elif k == "trace":
                _place(fx, at, _whoosh(0.6, rng, 900, 6500), db(-33))
                ev(at, "a soft swish: the trace")
            elif k == "dim":
                _place(fx, at, _tick(rng), db(-22))
                _place(fx, at, _marker(0.3, rng), db(-29))
                _place(fx, at + 0.32, _tick(rng), db(-22))
                ev(at, "ticks at the measure's ends")
            elif k == "angle":
                _place(fx, at, _marker(0.4, rng), db(-27))
                _place(fx, at + 0.32, _tick(rng), db(-24))
                ev(at, "a marker's squeak: the angle's arc")
        nxt = next((x for x in segs if x["index"] == s["index"] + 1), None)
        if nxt is not None and sh.get("out") == "zoom":
            _place(fx, nxt["t0"] - 0.42, _whoosh(0.46, rng, 400, 6000, rise=True), db(-17))
            ev(nxt["t0"], "the zoom: a rising whoosh")
        if lab == tl.REVEAL:
            _place(fx, t_reveal - RISE_S, reveal_sting(SR), db(-9))
            ev(t_reveal, "signature reveal sting")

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
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-27) * music_gate
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm), out for the freeze",
                   "segment": None})
    events.sort(key=lambda e: e["film_s"])
    return {"music": music, "amb": amb, "fx": scene + fx}, events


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
