"""EP.67 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.66's flap_sfx, EP.65's pawl_sfx):

- the corner: a suburban intersection's air (EP.62's: traffic far off, the wind in the trees, now and then a bird);
- the rig, on turn_sim's clock (6.7 mph through the turn) and pitched with the picture's speed: the diesel pulling in a low gear
  (about 1,100 rpm: 55 firings a second) with its clatter and the turbo's faint whine, the tyres rolling slowly, and while the trailer
  swings round, its tandem's eight tyres scrubbing sideways (a rubbery groan that grows with how fast the trailer turns); after the
  crash, the diesel at idle;
- the truck's turn-signal relay clicking with the picture's blinker (1.5 flashes a second) near the cab and on the sign's shot;
- the tandem climbing the curb (C2, and far off in the shots overhead): a heavy thump through the tyres, the rubber grinding on the
  concrete's edge, the trailer's springs creaking; the thump of the drop back off it;
- the car: its small engine rolling, a little gas as it slips into the gap (F1); on the onboard camera the trailer's tyres loom
  louder and louder (F3), with a riser into the cut; waiting behind the truck (H3) it idles, its blinker ticking;
- the hit (cut on the white flash at the end of F3 and of J1, each in the pause after a line's word: "...across that gap." and
  "Squeeze in anyway,"): the trailer's duals landing on the hood (a deep boom, the sheet metal crunching and folding, the
  windshield cracking), the tyres grinding on the metal, the steel groaning as it settles, then the truck's air brakes setting
  with a long hiss and bits of glass ticking down; J1's (the replay) is slowed with the picture; what rings on under the next words
  is ducked under the voice (HIT_DUCK_DB, as an editor rides a crash's tail under the line that follows it);
- the loop: J1's hit plays on through J2 and wraps round to the first frame: A1 opens on its tail, the air brakes' hiss starting on
  frame 1 (looped, it is one sound);
- the lit gaps: a soft rising chime as the green "lane" fades in (E2), a low muted buzz under the red "truck's room" (H2);
- the edit's sounds (fuel_sfx's kit): a marker's squeak for A2's circle, a soft swish as each set of tracks draws itself on;
- the channel's reveal sting on "the OPPOSITE" (line 7: the fix);
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice, dropped for each hit;
- the steady sounds (the corner's air, the engines, the tyres) dip SCENE_DUCK_DB while the voice speaks.

The voice starts at once (hook rule 4)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import _creak, _duck, _groan, _hold, _marker, _riser, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, glass, impact, limit, lufs, read_wav, write_wav
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.moose.moose_sfx import _crunch
from benchmarks.parking_pawl.pawl_sfx import _tinkle
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _crossings, _flutter, _track
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.wheel_off.wheel_sfx import _lot
from benchmarks.wide_turn import turn_sim as TS
from benchmarks.wide_turn import turn_timeline as tl

BEATS = 96                          # 24 bars of 4 over the film: the beat loops with the picture
BASS = (41.2, 49.0, 43.65, 36.71)   # E, G, F, D: one note a bar
DIESEL_RPM = 1100.0                 # the rig pulling through the turn in a low gear (six cylinders: rpm / 20 firings a second)
IDLE_RPM = 650.0                    # the stopped rig
CAR_RPM = 1700.0                    # the car rolling at 8 mph (four cylinders: rpm / 30 firings a second)
REVEAL_WORD = (7, "opposite")       # the sting lands on "truckers are taught the OPPOSITE"
HIT_TAIL_S = 4.6                    # how long a hit rings on (the groan, the air brakes, the glass), at least
HIT_DUCK_DB = -20.0                 # a hit's tail under the voice (at -10 the preview's F3 hit sat 5.9 dB over "So", and J1's over
                                    # the payoff "becomes the curb", measured every 50 ms on each word)
UNDER_DB = -10.0                    # a swell or a cue that lands on a word rides under it (the riser over "gap", the buzz over "is")
SCENE_DUCK_DB = -6.0                # the steady sounds under the voice (at -4 the rig's diesel and tyres came within 4 dB of "is",
                                    # "cuts" and "the turn" in their softest 50 ms; held over the gaps between words, so the deeper
                                    # dip doesn't flutter; -8 left the corner too empty under the lines)
CUT_HIT_S = 0.75                    # F3's hit under the next line's first shot: cut short (a fade) by the editor


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _pitch_curve(rate: np.ndarray) -> np.ndarray:
    n = len(rate)
    step = max(1, n // 400)
    idx = np.arange(0, n, step)
    return np.interp(np.arange(n), idx, np.array([pitch(abs(float(r))) for r in rate[idx]]))


def _sampled(fn, i0: int, n: int, k: int = 240) -> np.ndarray:
    """fn (of film time) at about k points over the shot, spread to every sample."""
    m = max(2, min(n, k))
    ts = np.linspace(i0 / SR, (i0 + n - 1) / SR, m)
    return np.interp(np.arange(n), np.linspace(0, n - 1, m), np.array([float(fn(float(x))) for x in ts]))


# ---------------------------------------------------------------- the rig

def _diesel(n: int, rng, p, rpm: float = DIESEL_RPM, clatter: float = 1.0) -> np.ndarray:
    """A six-cylinder diesel: its firing note and harmonics, the rumble pulsing with each firing, the injection clatter, the turbo's
    faint whine. p: the slow motion's pitch (a number or a curve)."""
    p = np.broadcast_to(np.asarray(p, float), (n,))
    pm = float(np.mean(p))
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(rpm / 20.0 * p) / SR
    tone = np.sin(ph) + 0.55 * np.sin(2 * ph + 0.4) + 0.3 * np.sin(3 * ph + 1.2) + 0.2 * np.sin(0.5 * ph + 0.9)
    pulse = np.clip(np.sin(ph), 0.0, None) ** 4
    rumble = _band_noise(n, 30 * pm, 320 * pm, rng) * (0.45 + 0.55 * pulse)
    knock = _band_noise(n, 900 * pm, 3500 * pm, rng) * np.clip(np.sin(ph + 1.0), 0.0, None) ** 16
    whine = np.sin(2 * np.pi * np.cumsum(2350.0 * p * (1 + 0.003 * np.sin(2 * np.pi * 0.7 * t))) / SR)
    return 0.45 * tone + 0.6 * rumble + 0.35 * clatter * knock + 0.03 * whine


def _rolling(n: int, rng, p) -> np.ndarray:
    """Heavy tyres rolling slowly over asphalt: a low hum of rubber and a fine crackle of grit."""
    pm = float(np.mean(np.asarray(p, float)))
    hum = _band_noise(n, 60 * pm, 700 * pm, rng) * _flutter(n, rng, 0.5, 3.0, 0.15)
    grit = _band_noise(n, 1500 * pm, 5000 * pm, rng) * (np.abs(_band_noise(n, 8, 40, rng)) > 0.9)
    return 0.8 * hum + 0.25 * grit


def _scrub(n: int, rng, amt: np.ndarray, p) -> np.ndarray:
    """The trailer's tandem dragged round a corner: its tyres scrubbing sideways over the asphalt, a rubbery stick-slip groan."""
    pm = float(np.mean(np.asarray(p, float)))
    t = np.arange(n) / SR
    f = (290 + 35 * np.sin(2 * np.pi * 4.3 * t) + 30 * _band_noise(n, 0.4, 4.0, rng)) * pm
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.45 * np.sin(2 * ph + 0.6) + 0.2 * np.sin(3 * ph + 1.4)
    slip = 0.55 + 0.45 * np.clip(np.sin(2 * np.pi * 9.0 * t + 2 * np.sin(2 * np.pi * 0.8 * t)), 0.0, None) ** 2
    rasp = _band_noise(n, 250 * pm, 2200 * pm, rng) * slip
    return amt * (0.35 * tone + 0.75 * rasp)


def _relay(n: int, rng, t_film: np.ndarray, gain_on: float = 1.0) -> np.ndarray:
    """A turn-signal relay: a click as the lamps light and a softer one as they go out, in time with the picture's blinker."""
    out = np.zeros(n)
    hz = tl.blink_hz()
    t0, t1 = float(t_film[0]), float(t_film[-1])
    k0, k1 = int(math.floor(t0 * hz * 2)), int(math.ceil(t1 * hz * 2))
    for k in range(k0, k1 + 1):
        at = k / (2 * hz)
        if t0 <= at < t1:
            on = k % 2 == 0
            sig = _click(rng, 30, 2300.0 if on else 1700.0) * (1.0 if on else 0.6)
            body = _knock(rng, 420.0 if on else 330.0, 0.006, 0.03)
            m = min(len(sig), len(body))
            sig = sig[:m] + 0.5 * body[:m]
            _place(out, at - t0, sig, gain_on)
    return out


def _curb_up(rng, p: float = 1.0) -> np.ndarray:
    """A loaded trailer tyre climbing the curb: a heavy thump through the tyre, the rubber grinding on the concrete's edge, the
    springs creaking and the body's rattle."""
    n = int(1.1 * SR)
    out = np.zeros(n)
    _place(out, 0.0, _knock(rng, 68 * p, 0.09 / p, 0.6), 1.0)
    _place(out, 0.0, _knock(rng, 150 * p, 0.03 / p, 0.25), 0.5)
    m = int(0.35 * SR)
    _place(out, 0.01, _band_noise(m, 300 * p, 2600 * p, rng) * _env(m, 0.005, 0.12 / p), 0.55)
    _place(out, 0.05, _creak(int(0.6 * SR), rng, p, 150, 230), 0.35)
    r = int(0.4 * SR)
    _place(out, 0.02, _band_noise(r, 1200 * p, 4500 * p, rng) * _env(r, 0.002, 0.09) * (np.abs(_band_noise(r, 20, 70, rng)) > 0.6), 0.3)
    return out


def _curb_down(rng, p: float = 1.0) -> np.ndarray:
    """The tyre dropping back off the curb: a lighter thump and a bounce of the springs."""
    out = np.zeros(int(0.8 * SR))
    _place(out, 0.0, _knock(rng, 82 * p, 0.07 / p, 0.45), 0.8)
    _place(out, 0.09 / p, _knock(rng, 70 * p, 0.05 / p, 0.3), 0.35)
    return out


# ---------------------------------------------------------------- the car

def _car_engine(n: int, rng, p, rpm) -> np.ndarray:
    """A small four-cylinder: its firing note (rpm / 30 a second) and a soft intake hiss."""
    p = np.broadcast_to(np.asarray(p, float), (n,))
    rpm = np.broadcast_to(np.asarray(rpm, float), (n,))
    ph = 2 * np.pi * np.cumsum(rpm / 30.0 * p) / SR
    tone = np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph + 1.0) + 0.15 * np.sin(4 * ph + 2.0)
    pm = float(np.mean(p))
    rumble = _band_noise(n, 35 * pm, 300 * pm, rng) * (0.7 + 0.3 * np.sin(ph))
    hiss = _band_noise(n, 900 * pm, 4000 * pm, rng)
    return 0.5 * tone + 0.45 * rumble + 0.08 * hiss


# ---------------------------------------------------------------- the hit

def _hit(rng, p: float, hiss_at: float | None) -> np.ndarray:
    """The trailer's loaded duals landing on the car's hood: a deep boom with the sheet metal crunching, the windshield cracking,
    the tyres grinding up the metal, the steel groaning as it settles, a last clunk; then (at hiss_at s, if given) the truck's air
    brakes setting with a long hiss, and glass ticking down. p < 1: the impact slowed with the picture (lower, longer); what follows
    it plays in real time (the picture after the flash runs at speed)."""
    n = int(max(HIT_TAIL_S, (hiss_at or 0.0) + 2.0) * SR)
    out = np.zeros(n)
    _place(out, 0.0, impact(p, rng, 1.35), 1.0)
    m = int(0.5 * SR)
    _place(out, 0.008 / p, _band_noise(m, 1800 * p, 11000 * p, rng) * _env(m, 0.0003, 0.02 / p), 0.6)    # the windshield cracking
    _place(out, 0.01 / p, glass(p, rng), 0.55)
    _place(out, 0.04, 0.8 * _crunch(rng), 0.6)                                                           # the sheet metal folding
    _place(out, 0.12, _groan(int(1.6 * SR), rng), 0.55)
    g = int(1.0 * SR)
    tg = np.arange(g) / SR
    grind = _band_noise(g, 180, 1600, rng) * (0.5 + 0.5 * np.abs(_band_noise(g, 6, 25, rng))) * np.exp(-tg / 0.45)
    _place(out, 0.2, grind, 0.45)                                                                        # rubber grinding on steel
    _place(out, 1.55, _knock(rng, 88, 0.12, 0.6), 0.55)                                                  # the hood giving way
    if hiss_at is not None:
        h = int(1.9 * SR)
        th = np.arange(h) / SR
        hiss = (_band_noise(h, 2200, 9500, rng) + 0.35 * _band_noise(h, 500, 2200, rng)) * np.minimum(1.0, th / 0.012) * np.exp(-th / 0.75)
        _place(out, hiss_at, hiss, 0.55)
        _place(out, hiss_at + 0.05, _tinkle(rng, 1.6), 0.35)
    _place(out, 0.25, _tinkle(rng, 1.4), 0.4)
    return out


# ---------------------------------------------------------------- the edit's and the scene's small sounds

def _chime(rng, n_s: float = 0.9) -> np.ndarray:
    """The green gap lighting up: two soft sines swelling in and fading, a breath of air under them."""
    n = int(n_s * SR)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.28) * np.exp(-np.maximum(t - 0.28, 0.0) / 0.3)
    return env * (np.sin(2 * np.pi * 660 * t) + 0.6 * np.sin(2 * np.pi * 990 * t + 0.5) + 0.15 * _band_noise(n, 2000, 7000, rng))


def _buzz(rng, n_s: float = 0.7) -> np.ndarray:
    """The red gap: a low muted buzz (a soft square at 110 Hz, its edges filtered off by a band of noise)."""
    n = int(n_s * SR)
    t = np.arange(n) / SR
    sq = np.tanh(3.0 * np.sin(2 * np.pi * 110 * t)) + 0.3 * np.sin(2 * np.pi * 220 * t)
    return sq * np.minimum(1.0, t / 0.04) * np.exp(-np.maximum(t - 0.1, 0.0) / 0.25) * 0.8


# ---------------------------------------------------------------- the mix

def _speaking(t: np.ndarray, attack: float = 0.03, release: float = 0.15, lead: float = 0.07, hold: float = 0.2,
              after: float | None = None) -> np.ndarray:
    """1 while the narration speaks (its words' spans, each from `lead` before it: the dip is down when the word starts, as an
    editor's ride or a look-ahead ducker has it; without it a line's first word after a hit, "So", came 5.6 dB under the hit's
    tail in its first 30 ms), held over the gaps between words shorter than `hold` (so a deep dip stays down through a phrase
    instead of fluttering up between its words), 0 between lines, smoothed (30 ms in, 150 ms out). With `after`, only the words
    that start after that time count: a hit's own dip, so the hit lands at full level and only its tail rides under the words that
    follow it (the word that ends just before it no longer pulls the dip down over the impact)."""
    on = np.zeros(len(t))
    for k in range(1, len(tl._audio()["beats"]) + 1):
        spans: list[list[float]] = []
        for w in tl.words(k):
            if after is not None and w["start"] <= after:
                continue
            a0, a1 = w["start"] - lead, w["end"]
            if spans and a0 - spans[-1][1] < hold:
                spans[-1][1] = a1
            else:
                spans.append([a0, a1])
        for a0, a1 in spans:
            on[np.searchsorted(t, a0):np.searchsorted(t, a1)] = 1.0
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


def _curb_d(s: dict):
    """The trailer's inside rear tyre's distance to the corner's curb (m, - over it) at film time x in shot s (tight turn only)."""
    fl = TS.path(TS.SCEN[s["shot"]["scen"]][0])
    P = fl["wheels"]["trailer_in"]

    def d(x: float) -> float:
        tau = tl.clock_at(s, x)
        i = int(round(TS.s_index(fl, TS.scen_s(s["shot"]["scen"], tau))))
        return float(TS.corner_dist(P[min(max(i, 0), len(P) - 1)][None, :])[0])
    return d


def _yaw(s: dict):
    """The trailer's heading (rad) at film time x in shot s."""
    return lambda x: tl._unit_pose(s["shot"]["scen"], tl.clock_at(s, x), "trailer")[2]


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6767)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    cue = np.zeros(n_samples)                                         # swells and cues: under the voice by UNDER_DB
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()
    music_gate = np.ones(n_samples)

    def ev_for(s):
        def ev(at, what):
            events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None})
        return ev

    def gate_off(a: float, b: float, fade_in: float = 0.08, fade_out: float = 0.4):
        """The beat out from a to b (a hit's moment), back in over fade_out."""
        ia, ib = max(0, int(a * SR)), min(n_samples, int(b * SR))
        fa = max(0, ia - int(fade_in * SR))
        music_gate[fa:ia] = np.minimum(music_gate[fa:ia], np.linspace(1.0, 0.0, ia - fa))
        music_gate[ia:ib] = 0.0
        fb = min(n_samples, ib + int(fade_out * SR))
        music_gate[ib:fb] = np.minimum(music_gate[ib:fb], np.linspace(0.0, 1.0, fb - ib))

    # the corner's air under the whole film
    amb += _lot(n_samples, rng, t_film)
    events.append({"film_s": 0.0, "sound": "the corner's air: traffic far off, wind in the trees, a bird now and then", "segment": None})

    t_reveal = tl.word_at(*REVEAL_WORD)
    speaking = _speaking(t_film)
    for s in segs:
        sh = s["shot"]
        lab = s["label"]
        ev = ev_for(s)
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        hold = _hold(n, 0.004, 0.004)
        scen = sh["scen"]
        tt = t_film[i0:i1]
        still = scen == "crash" and all(isinstance(k[1], float) and k[1] > 0 for k in sh["clock"])     # the aftermath (A1-A3, J2)
        clk, rate = _track(lambda x: float(tl.clock_at(s, x)), i0, i1, s["t1"])
        p = np.ones(n) if still else _pitch_curve(rate)
        pm = float(np.mean(p))
        world = sh.get("frame", "world") == "world"
        high = world and tl._camera(s, s["t0"])["loc"][2] > 15.0                                     # the shots from high overhead
        # the rig
        if still:
            scene[i0:i1] += db(-27) * _diesel(n, rng, 1.0, IDLE_RPM, 0.6) * hold
            ev(s["t0"], "the stopped rig's diesel idling")
        else:
            near = {"G3-finish": -25, "C2-curb": -23, "H1-sign": -28, "D1-swing": -28}.get(lab, -31 if high else -26)
            if sh.get("onboard"):
                near = -25                     # (F3 at -22 sat 2 dB under "cuts")
            scene[i0:i1] += db(near) * _diesel(n, rng, p) * hold
            scene[i0:i1] += db(near - 3) * _rolling(n, rng, p) * hold
            ev(s["t0"], "the rig pulling through the turn: the diesel in a low gear, the tyres rolling")
            hd = np.unwrap(_sampled(_yaw(s), i0, n))
            yaw_rate = np.abs(np.gradient(hd) * SR) / np.maximum(np.abs(rate), 0.05)     # the trailer's own turn rate (rad/s)
            amt = np.clip(yaw_rate / 0.20, 0.0, 1.0) ** 1.5
            if float(amt.max()) > 0.05:
                k = {"C1-offtrack": 2, "B2-inside": 3, "G2-tight": 0, "F3-pov": 1, "C2-curb": 3}.get(lab, -3 if high else 0)
                scene[i0:i1] += db(-29 + k) * _scrub(n, rng, amt, p) * hold
                ev(s["t0"], "the trailer's tandem scrubbing sideways round the corner")
        if lab in ("G3-finish", "H1-sign"):
            scene[i0:i1] += db(-27) * _relay(n, rng, tt)                  # (G3 at -24 sat on "the turn.")
            ev(s["t0"], "the truck's turn-signal relay clicking with the blinker")
        # the curb
        if scen == "tight" and not still:
            d = _sampled(_curb_d(s), i0, n, 400)
            gain = {"C2-curb": -10}.get(lab, -26 if high else -19)
            for at, r in _crossings(d, rate, i0, 0.0, up=False):
                _place(fx, at, _curb_up(rng, pitch(r)), db(gain))
                ev(at, "the tandem climbs the curb: a thump, the rubber grinding on the edge, the springs creaking")
            for at, r in _crossings(d, rate, i0, 0.0, up=True):
                _place(fx, at, _curb_down(rng, pitch(r)), db(gain - 2))
                ev(at, "the tyre drops back off the curb")
        # the car
        car_on = sh.get("car", scen == "crash")
        if car_on and not still:
            if lab == "F1-slip":
                rpm = CAR_RPM + 900.0 * np.clip((tt - s["t0"]) / 0.6, 0.0, 1.0) * np.clip((s["t1"] - tt) / 0.5, 0.35, 1.0)
                scene[i0:i1] += db(-21) * _car_engine(n, rng, p, rpm) * hold
                ev(s["t0"], "the car giving it a little gas into the gap")
            elif car_on == "wait":
                scene[i0:i1] += db(-24) * _car_engine(n, rng, 1.0, 780.0) * hold
                scene[i0:i1] += db(-27) * _relay(n, rng, tt)
                ev(s["t0"], "the waiting car idling, its blinker ticking")
            else:
                scene[i0:i1] += db(-26 if sh.get("onboard") else -28) * _car_engine(n, rng, p, CAR_RPM) * hold
        if lab == "F3-pov":
            _place(cue, s["t1"] - 0.5, _riser(0.5, rng), db(-24))         # (at -20 it sat on "that gap")
            ev(s["t1"] - 0.5, "a riser into the hit, under the last word")
        # the hits: on the white flash at the shot's end
        if any(e[0] == "flash" for e in sh.get("fx", [])):
            at = s["t1"]
            r_end = float(abs(rate[-1])) if len(rate) else 1.0
            loop = lab == "J1-again"
            hit = _hit(np.random.default_rng(67), pitch(r_end), (film_s - at) if loop else None)
            if not loop:
                m = int(CUT_HIT_S * SR)
                hit = hit[: m + int(0.25 * SR)]
                hit[m:] *= np.linspace(1.0, 0.0, len(hit) - m)
            mid = _word_left(at) > 0.15
            g = db(-9 if mid else -5)
            ride = np.zeros(n_samples)
            _place(ride, at, hit, g)
            if loop:
                _place(ride, at - film_s, hit, g)                              # its rest from the first frame: one sound, looped
                events.append({"film_s": 0.0, "sound": "the hit's tail from the first frame (the loop): the air brakes' hiss",
                               "segment": segs[0]["label"]})
            own = np.where(t_film < at, speaking, _speaking(t_film, after=at))   # (the loop's tail at the film's start: line 1's dip)
            fx += ride * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
            ev(at, "the hit: the duals land on the hood (boom, crunch, the windshield cracking), the steel groans"
               + (" (4 dB down: it lands mid-word)" if mid else "") + "; its tail ducked under the voice")
            gate_off(at - 0.05, at + (1.1 if loop else 0.7))
        # the lit gaps
        gap = sh.get("gap")
        if gap:
            at = s["t0"] + 0.02
            if gap["kind"] == "green":
                if lab == "E2-gap":
                    _place(cue, at, _chime(rng), db(-31))
                    ev(at, "a soft chime: the gap lights up like a lane")
            else:
                _place(cue, at, _buzz(rng), db(-33))
                ev(at, "a low muted buzz: the truck's room")
        if sh.get("tracks") and lab in ("B1-tight", "E1-jug", "G1-hook"):
            _place(fx, s["t0"] + 0.05, _whoosh(0.7, rng, 900, 6500), db(-34))
            ev(s["t0"] + 0.05, "a soft swish: the tracks draw themselves on")
        # the edit
        for e in sh.get("fx", []):
            k, at = e[0], _when(s, e[1])
            if k == "circle":
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle")
    _place(fx, t_reveal - RISE_S, reveal_sting(SR), db(-9))
    events.append({"film_s": round(t_reveal, 3), "sound": "signature reveal sting",
                   "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"])})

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
    events.append({"film_s": 0.0, "sound": f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm), out for each hit",
                   "segment": None})
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking            # the steady sounds (engines, tyres, air) dip a little under the voice
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    return {"music": music, "amb": amb * under, "fx": scene * under + cue * under_cue + fx,
            "_parts": {"scene": scene * under, "cue": cue * under_cue, "hits": fx}}, events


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
