"""EP.65 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.64's sway_sfx):

- the street, on pawl_sim's clock (each shot's clock and how fast the picture runs it): the empty car rolling (no engine: its tyres
  on the asphalt and the grit under them, louder and higher with its speed, the wind past it, its body's creak as it starts), the hit
  (a boom and crunch, the lamps' glass and the bumpers' plastic cracking), the struck car's locked tyres scrubbing as it is shoved,
  the bits tinkling down; the parked street's air (a light wind, far-off traffic); the rear brakes clamping in the x-ray;
- the mechanism (a quiet room), from the pawl's angle, the gear's and the load on them: the pawl landing in a notch (a steel clack, as
  hard as it lands), the release of torque lock (a heavy clunk), the pawl shoved up a notch's flank (a scraping clack) and, ratcheting
  over the teeth, a click for each one, the gear coming onto the tooth (a steel knock and a short groan), the steel's low groan under
  the full load, the cone sliding;
- the cabin: the shift lever's detents (a click at each gear it passes, a firmer one into Park), the button in its knob, the lever
  knocking against the stuck pawl, the hand brake's ratchet as it comes up, the newer car's switch and its motors far off;
- the brake: the parking brake's motor whirring up through its gears and the caliper clamping;
- the edit's sounds (fuel_sfx's kit): a marker's squeak for each circle and for the order's arrow, a tick and a swish with the
  force's arrow, whooshes on the zoom and whip cuts, the channel's reveal sting on "inside";
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice.

The loop: the hit starts in the last shot's last frames and the film's first frame is its peak, so one crash sound is placed where
the last shot reaches the first contact and again a film's length earlier (its rest plays from the first frame): looped, it is one
sound. The voice starts at once (hook rule 4)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import _creak, _duck, _groan, _hold, _marker, _tick, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, glass, impact, limit, lufs, read_wav, write_wav
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.parking_pawl import pawl_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _crossings, _flutter, _sprinkle, _track
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 43.65, 36.71, 49.0)  # E, F, D, G: one note a bar
V_FULL = 10.0                      # m/s: the rolling car heard at full strength (its speed at the hit)
GRID = 240                         # Hz: the mechanism's and the cabin's values sampled this often
LAND_RATE = 0.25                   # rad/s: the pawl coming down faster than this and stopping has landed
DETENTS = {"R": tl.SHIFT["R"], "N": tl.SHIFT["N"]}


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _grid(seg) -> np.ndarray:
    return np.arange(seg["t0"], seg["t1"], 1.0 / GRID)


# ---------------------------------------------------------------- the street

def _roll(n: int, rng, p: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The empty car rolling: its tyres' hum on the asphalt, the grit popping under them, the wind past it (v in m/s)."""
    k = np.clip(v / V_FULL, 0.0, 1.3)
    pm = float(np.mean(p))
    hum = _band_noise(n, 70 * pm, 700 * pm, rng) * _flutter(n, rng, 0.6, 4.0, 0.15)
    grit = _sprinkle(n, rng, 40.0 * np.clip(k, 0.0, 1.0) + 1e-9, lambda r: _knock(r, r.uniform(1800, 4200) * pm, 0.002, 0.02))
    wind = _band_noise(n, 300 * pm, 4200 * pm, rng)
    return (0.8 * hum * k + 0.25 * grit) * np.clip(k * 3.0, 0.0, 1.0) + 0.45 * wind * k ** 2


def _crash(rng) -> np.ndarray:
    """The hit at about 23 mph: the boom and crunch of the two ends folding, the lamps' glass, the bumpers' plastic cracking."""
    out = 1.2 * impact(1.0, rng, 1.0)
    n = len(out)
    crack = _band_noise(n, 1600, 8000, rng) * _env(n, 0.001, 0.06)
    out += 0.55 * crack
    _place(out, 0.02, glass(1.0, rng), 0.9)
    _place(out, 0.05, glass(0.85, rng), 0.6)
    return out


def _scrub(n: int, rng, amt: np.ndarray) -> np.ndarray:
    """The struck car's locked tyres dragged over the asphalt: a rough rubbery moan."""
    t = np.arange(n) / SR
    f = 520 + 60 * np.sin(2 * np.pi * 7.0 * t) + 40 * _band_noise(n, 0.5, 5.0, rng)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.4 * np.sin(2 * ph + 0.6)
    return (0.3 * tone + 0.7 * _band_noise(n, 300, 2600, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t) ** 2)) * amt


def _tinkle(rng, dur: float = 1.8) -> np.ndarray:
    """Bits of lamp and bumper landing round the cars: scattered clicks and pings, thinning out."""
    n = int(dur * SR)
    out = np.zeros(n)
    for _ in range(36):
        at = dur * rng.random() ** 1.8
        m = int(0.06 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(2200, 7000)
        _place(out, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012) + 0.3 * rng.standard_normal(m) * np.exp(-tt / 0.004),
               rng.uniform(0.15, 0.6))
    return out


def _air(n: int, rng) -> np.ndarray:
    """A parked street: a light wind in the trees, far-off traffic."""
    t = np.arange(n) / SR
    wind = _band_noise(n, 250, 2400, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t + 1.0) ** 2)
    far = _band_noise(n, 50, 320, rng)
    return (0.5 * wind + 0.5 * far) * _hold(n, 0.05, 0.05)


def _clamp(rng) -> np.ndarray:
    """Brake pads closing on a disc: a dull thunk and a short rub."""
    out = np.zeros(int(0.4 * SR))
    _place(out, 0.0, _knock(rng, 140, 0.03, 0.25), 1.0)
    m = int(0.25 * SR)
    _place(out, 0.01, _band_noise(m, 600, 3000, rng) * _env(m, 0.005, 0.06), 0.35)
    return out


# ---------------------------------------------------------------- the mechanism

def _clack(rng, k: float = 1.0) -> np.ndarray:
    """The pawl landing in a notch: a bright steel strike and the gear's ring (k: how hard)."""
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 2350 * t) + 0.6 * np.sin(2 * np.pi * 3720 * t + 0.4) + 0.3 * np.sin(2 * np.pi * 5480 * t + 1.1)) \
        * np.exp(-t / 0.05)
    return k * (0.5 * ring + 0.8 * _knock(rng, 480, 0.012, 0.35)[:n] + 0.4 * _band_noise(n, 2000, 9000, rng) * _env(n, 0.0004, 0.008))


def _clunk(rng) -> np.ndarray:
    """Torque lock letting go: the load springing off the tooth (a heavy low knock), the pawl snapping up, the case ringing."""
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t / 0.06) + 55) / SR) * _env(n, 0.002, 0.16)
    ring = (np.sin(2 * np.pi * 820 * t) + 0.5 * np.sin(2 * np.pi * 1310 * t + 0.7)) * np.exp(-t / 0.12)
    out = 1.0 * boom + 0.35 * ring + 0.5 * _band_noise(n, 300, 3500, rng) * _env(n, 0.001, 0.04)
    _place(out, 0.035, _clack(rng, 0.5), 1.0)
    return out


def _shove(rng, dur: float) -> np.ndarray:
    """The pawl's tooth pushed up a notch's flank: steel scraping on steel, rising."""
    n = max(int(dur * SR), int(0.05 * SR))
    t = np.arange(n) / SR
    u = t / t[-1]
    scrape = _band_noise(n, 1800, 7000, rng) * (0.55 + 0.45 * np.sin(2 * np.pi * 61 * t) ** 2)
    return scrape * np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.7


def _bear(rng) -> np.ndarray:
    """The gear coming onto the tooth: a dull steel knock and a short groan as the load builds."""
    out = np.zeros(int(0.7 * SR))
    _place(out, 0.0, _knock(rng, 300, 0.025, 0.3), 1.0)
    m = int(0.55 * SR)
    _place(out, 0.04, _groan(m, rng), 0.35)
    return out


def _slide(rng, dur: float) -> np.ndarray:
    """The cone sliding in its guide: a thin metal hiss."""
    n = max(int(dur * SR), int(0.05 * SR))
    t = np.arange(n) / SR
    return _band_noise(n, 3000, 9000, rng) * np.sin(np.pi * t / t[-1]) * 0.6


def _mech(seg, i0: int, i1: int, rng, fx: np.ndarray, scene: np.ndarray, ev) -> None:
    ts = _grid(seg)
    M = [tl.mech_state(seg, float(t)) for t in ts]
    a = np.array([m["alpha"] for m in M])
    b = np.array([m["beta"] for m in M])
    tip = np.array([m["tip"] for m in M])
    load = np.array([m["load"] for m in M])
    da = np.diff(a) * GRID
    # landings: coming down fast, then stopped
    for k in range(1, len(da)):
        if da[k - 1] < -LAND_RATE and da[k] > -0.15 * LAND_RATE:
            k_hit = min(1.0, abs(da[k - 1]) / 2.0)
            _place(fx, ts[k], _clack(rng, 0.35 + 0.65 * k_hit), db(-17))
            ev(ts[k], "the pawl lands in a notch: a steel clack")
    # lifts through 5 degrees: torque lock letting go (fast, with the load on) or the tooth shoved up a flank
    up = math.radians(5.0)
    for k in range(1, len(a)):
        if a[k - 1] < up <= a[k]:
            k0 = k
            while k0 > 0 and a[k0 - 1] < a[k0] - 1e-6:
                k0 -= 1
            if load[k0] > 0.5 and da[k - 1] > 1.2:
                _place(fx, ts[k0], _clunk(rng), db(-12))
                ev(ts[k0], "torque lock lets go: a heavy clunk")
            else:
                k1 = k
                while k1 + 1 < len(a) and a[k1 + 1] > a[k1] + 1e-6:
                    k1 += 1
                _place(scene, ts[k0], _shove(rng, max(0.06, ts[k1] - ts[k0])), db(-22))
                ev(ts[k0], "the tooth shoved up the flank: a scrape")
    # the gear coming onto the tooth
    for k in range(1, len(load)):
        if load[k - 1] < 0.5 <= load[k] and abs(b[k]) > 0.01:
            _place(fx, ts[k], _bear(rng), db(-19))
            ev(ts[k], "the gear comes onto the tooth: a knock and a groan")
    # the full load held: the steel's low groan under it
    held = load > 0.85
    if held.mean() > 0.6:
        n = i1 - i0
        hold = np.interp(np.arange(i0, i1) / SR, ts, held.astype(float))
        scene[i0:i1] += db(-30) * _groan(n, rng) * hold
        ev(seg["t0"], "the steel groaning under the load")
    # the cone sliding
    dtip = np.abs(np.diff(tip)) * GRID
    moving = dtip > 0.012
    if moving.any():
        k0 = int(np.argmax(moving))
        k1 = k0 + int(np.argmax(~moving[k0:])) if (~moving[k0:]).any() else len(moving) - 1
        _place(scene, ts[k0], _slide(rng, max(0.06, ts[k1] - ts[k0])), db(-27))
        ev(ts[k0], "the cone sliding in its guide")


# ---------------------------------------------------------------- the cabin

def _detent(rng, firm: bool = False) -> np.ndarray:
    """The shift lever dropping into a gear's notch: a plastic click (into Park, a firmer one with a low knock)."""
    out = np.zeros(int(0.25 * SR))
    _place(out, 0.0, _knock(rng, 2300, 0.004, 0.06), 1.0)
    _place(out, 0.006, _knock(rng, 900, 0.008, 0.08), 0.6)
    if firm:
        _place(out, 0.0, _knock(rng, 160, 0.025, 0.2), 0.9)
    return out


def _button(rng) -> np.ndarray:
    return 0.7 * _knock(rng, 3100, 0.003, 0.05)


def _ratchet_click(rng) -> np.ndarray:
    """One tooth of the hand brake's ratchet."""
    out = np.zeros(int(0.1 * SR))
    _place(out, 0.0, _knock(rng, rng.uniform(2700, 3200), 0.0025, 0.04), 1.0)
    _place(out, 0.0, _knock(rng, 700, 0.006, 0.06), 0.3)
    return out


def _cabin(seg, i0: int, i1: int, rng, fx: np.ndarray, amb: np.ndarray, ev) -> None:
    n = i1 - i0
    amb[i0:i1] += db(-46) * (_band_noise(n, 40, 600, rng) + 0.3 * _band_noise(n, 600, 3000, rng)) * _hold(n, 0.02, 0.02)
    ev(seg["t0"], "a quiet cabin")
    ts = _grid(seg)
    sh = np.array([float(tl._value(seg, "shift", float(t), tl.SHIFT["P"])) for t in ts])
    for name, v in DETENTS.items():
        for k in range(1, len(sh)):
            if (sh[k - 1] - v) * (sh[k] - v) < 0:
                _place(fx, ts[k], _detent(rng), db(-20))
                ev(ts[k], f"the lever passes {name}: a click")
    p_in = tl.SHIFT["P"] - 0.4
    for k in range(1, len(sh)):
        if sh[k - 1] < p_in <= sh[k] and sh[0] < p_in:
            _place(fx, ts[k], _detent(rng, firm=True), db(-17))
            ev(ts[k], "the lever into Park: a firm click")
        if sh[k - 1] > tl.SHIFT["D"] + 0.4 >= sh[k]:
            _place(fx, ts[k], _detent(rng), db(-20))
            ev(ts[k], "the lever into Drive: a click")
    if seg["label"] == "D1-stick":                              # the lever knocking against the stuck pawl at each try
        for k in range(1, len(sh) - 1):
            if sh[k] < sh[k - 1] and sh[k] <= sh[k + 1] and sh[k] < tl.SHIFT["P"] - 0.3:
                _place(fx, ts[k], _knock(rng, 420, 0.02, 0.2), db(-16))
                _place(fx, ts[k], _creak(int(0.25 * SR), rng, 1.0, 300, 420), db(-28))
                ev(ts[k], "the lever knocks against the stuck pawl")
    for name in ("button", "brake_button"):
        v = np.array([float(tl._value(seg, name, float(t), 0.0)) for t in ts])
        for k in range(1, len(v)):
            if (v[k - 1] - 0.5) * (v[k] - 0.5) < 0:
                _place(fx, ts[k], _button(rng), db(-24))
                ev(ts[k], f"the {name.replace('_', ' ')} clicks")
    br = np.array([float(tl._value(seg, "brake", float(t), 0.0)) for t in ts])
    for j in range(1, 10):                                      # the hand brake's ratchet: nine teeth as it comes up
        lvl = j / 10.0
        for k in range(1, len(br)):
            if br[k - 1] < lvl <= br[k]:
                _place(fx, ts[k], _ratchet_click(rng), db(-19))
                if j == 1:
                    ev(ts[k], "the hand brake's ratchet clicking up")
    ep = np.array([float(tl._value(seg, "epb", float(t), 0.0)) for t in ts])
    for k in range(1, len(ep)):
        if ep[k - 1] < 0.5 <= ep[k]:
            _place(fx, ts[k], _button(rng), db(-22))
            m = int(0.7 * SR)
            tt = np.arange(m) / SR
            whirr = (np.sin(2 * np.pi * np.cumsum(700 + 500 * tt / tt[-1]) / SR) + 0.3 * _band_noise(m, 1500, 5000, rng)) \
                * _env(m, 0.05, 0.3)
            _place(fx, ts[k] + 0.06, whirr, db(-34))
            ev(ts[k], "the switch's lamp: the motors far off")


# ---------------------------------------------------------------- the brake

def _brake(seg, i0: int, i1: int, rng, fx: np.ndarray, scene: np.ndarray, ev) -> None:
    n = i1 - i0
    turns, rate = _track(lambda x: float(tl._value(seg, "motor_turns", x, 0.0)), i0, i1, seg["t1"])
    k = np.clip(np.abs(rate) / 4.0, 0.0, 1.0)                   # turns a second of the big gear
    if k.max() > 0.05:
        f = 1400 + 2600 * k
        ph = 2 * np.pi * np.cumsum(f) / SR
        mesh = 2 * np.pi * np.cumsum(f * 13 / 40) / SR
        whine = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.4 * np.sin(mesh) + 0.35 * _band_noise(n, 2000, 7000, rng)
        scene[i0:i1] += db(-24) * whine * np.convolve(k, np.ones(480) / 480, mode="same")
        ev(seg["t0"], "the parking brake's motor whirring through its gears")
    sq, srate = _track(lambda x: float(tl._value(seg, "squeeze", x, 0.0)), i0, i1, seg["t1"])
    for at, _r in _crossings(sq, srate, i0, 0.95):
        _place(fx, at, _clamp(rng), db(-15))
        ev(at, "the caliper clamps the disc")
    amb_n = _band_noise(n, 40, 400, rng) * _hold(n, 0.02, 0.02)
    scene[i0:i1] += db(-48) * amb_n


# ---------------------------------------------------------------- the mix

def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6565)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev_for(s):
        def ev(at, what):
            events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})
        return ev

    t_reveal = tl.word_at(2, "inside")
    crash = _crash(np.random.default_rng(65))
    t0_hit = ps.first_contact()
    for s in segs:
        sh = s["shot"]
        ev = ev_for(s)
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        if sh["set"] == "street":
            if sh.get("clock") is None:
                amb[i0:i1] += db(-34) * _air(n, rng)
                ev(s["t0"], "a parked street: wind, far-off traffic")
                ts = _grid(s)
                bg = np.array([float(tl._value(s, "brake_glow", float(t), 0.0)) for t in ts])
                for k in range(1, len(bg)):
                    if bg[k - 1] < 0.5 <= bg[k]:
                        _place(fx, ts[k], _clamp(rng), db(-20))
                        ev(ts[k], "the rear brakes clamp")
            else:
                clk, rate = _track(lambda x: float(tl.clock_at(s, x)), i0, i1, s["t1"])
                step = max(1, n // 300)
                p = np.interp(np.arange(n), np.arange(0, n, step), np.array([pitch(abs(r)) for r in rate[::step]]))
                idx = np.arange(0, n, step)
                A = [ps.at(float(c)) for c in clk[idx]]
                v1 = np.interp(np.arange(n), idx[: len(A)], [abs(x["v1"]) for x in A])
                v2 = np.interp(np.arange(n), idx[: len(A)], [abs(x["v2"]) for x in A])
                amb[i0:i1] += db(-34) * _air(n, rng)
                scene[i0:i1] += db(-21) * _roll(n, rng, p, v1) * _hold(n, 0.004, 0.004)
                ev(s["t0"], "the empty car rolling: tyres, grit, wind")
                after = clk >= t0_hit
                if (after & (v2 > 0.3)).any():
                    amt = np.clip(v2 / 3.0, 0.0, 1.0) * after
                    scene[i0:i1] += db(-24) * _scrub(n, rng, np.convolve(amt, np.ones(240) / 240, mode="same"))
                    ev(s["t0"], "the struck car's locked tyres scrubbing")
                for at, _r in _crossings(clk, rate, i0, t0_hit):
                    _place(fx, at, crash, db(-8))
                    _place(fx, at - film_s, crash, db(-8))             # (its rest from the first frame: one sound, looped)
                    _place(scene, at - film_s + 0.35, _tinkle(np.random.default_rng(66)), db(-22))
                    ev(at, "the hit: a boom and crunch, the lamps' glass")
                    events.append({"film_s": 0.0, "sound": "the hit's rest from the first frame (the loop)", "segment": segs[0]["label"]})
                for at, _r in _crossings(clk, rate, i0, 0.05):
                    _place(scene, at, _creak(int(0.6 * SR), rng, 1.0, 150, 240), db(-28))
                    ev(at, "the car's body creaks as it starts to roll")
        elif sh["set"] == "mech":
            amb[i0:i1] += db(-50) * _band_noise(n, 40, 500, rng) * _hold(n, 0.02, 0.02)
            _mech(s, i0, i1, rng, fx, scene, ev)
        elif sh["set"] == "cabin":
            _cabin(s, i0, i1, rng, fx, amb, ev)
        else:
            _brake(s, i0, i1, rng, fx, scene, ev)
        for e in sh.get("fx", []):
            k = e[0]
            if k == "circle":
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle")
            elif k == "force":
                at = _when(s, e[1])
                _place(fx, at, _tick(rng), db(-22))
                _place(fx, at, _whoosh(0.4, rng, 500, 5000, rise=True), db(-28))
                ev(at, "a tick and a swish: the force's arrow")
            elif k == "step":
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34 if e[4] == 1 else 0.6, rng), db(-27))
                ev(at, f"a marker's squeak: the order's step {e[4]}")
        out = sh.get("out")
        nxt = next((x for x in segs if x["index"] == s["index"] + 1), None)
        if nxt is not None and out == "zoom":
            _place(fx, nxt["t0"] - 0.42, _whoosh(0.46, rng, 400, 6000, rise=True), db(-17))
            ev(nxt["t0"], "the zoom: a rising whoosh")
        elif nxt is not None and out == "whip":
            _place(fx, nxt["t0"] - 0.15, _whoosh(0.3, rng, 700, 7000), db(-16))
            ev(nxt["t0"], "the whip pan: a whoosh")
        if s["label"] == tl.REVEAL:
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
    music *= db(-27)
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm)", "segment": None})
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
