"""EP.68 sound design (pure numpy, deterministic), cut as EP.66's (flap_sfx) and EP.67's (turn_sfx) were:

- the road (the breakaway, cruising, the skid, the shoulder): the rig at highway speed (wheel_sfx._rig: the diesel's drone, the tyres'
  roar, the wind), pitched with the picture's speed; from our car's seat (A1, J2: the driver's view) the cabin's muffled roar
  (flap_sfx._cabin) with the trailer's noise through the glass;
- the breakaway, on brake_geom's clock: the landing gear's feet scraping the asphalt (a harsh steel grind, stuttering) while the
  sparks pour; the tandem's locked tyres screeching (a rubbery skid); the red and blue lines tearing (J1: a stretch, a snap and an air
  jet); frame 1 opens on the grind and the screech already going, and the loop's last frame runs into it (one sound);
- the air: the service brake letting go (C1, C2: a short "pssst" from the relay valve's exhaust under the trailer, on the word
  "out" and on the traffic shot's release), the long park hiss (F1, F3: "pssshhh", the springs' air let out), the jet from the torn
  line (D1), air flowing into the chambers as a soft rush where the cutaways apply (B5, E4);
- the brake's mechanics in the cutaways: the push rod's stroke, the S-cam turning, the shoes meeting the drum (a heavy clunk and a
  short rub), the drum spinning on with no air (D3: a steady whirr), the power spring's clamp (E3: a deep spring thunk);
- the cab: the dash's quiet (a soft engine hum through the firewall), the yellow knob's pull (F2: a plastic click and the hiss
  behind the dash), the low-air buzzer with the red lamp (H1-H3: the line says "often with a buzzer");
- the edit: a marker's squeak for each drawn circle, a whoosh on each whip or zoom cut, the channel's reveal sting on the power
  spring cut open (E2, "the parking and emergency brakes work BACKWARDS");
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice;
- the steady sounds dip SCENE_DUCK_DB while the voice speaks; one-shots that land inside a word play ~5 dB down (EP.66's lesson),
  and hits dip only for the words after them (EP.67's `_speaking(after=...)`).

The voice starts at once (hook rule 4)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake import brake_geom as bg
from benchmarks.air_brake import brake_sim as bs
from benchmarks.air_brake import brake_timeline as tl
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.mud_flaps.flap_sfx import _cabin, _skid
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _flutter, _track
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.wheel_off.wheel_sfx import _lot, _rig

BEATS = 96                          # 24 bars of 4 over the film: the beat loops with the picture
BASS = (41.2, 49.0, 36.71, 43.65)   # E, G, D, F: one note a bar
REVEAL = "E2-cut"                   # the power spring cut open: the channel's sting
REVEAL_WORD = (5, "backwards")      # it lands on "work BACKWARDS"
SCENE_DUCK_DB = -6.0                # the steady sounds under the voice (EP.67)
UNDER_DB = -10.0                    # swells and cues under a word
HIT_DUCK_DB = -16.0                 # a one-shot's tail under the words after it
MID_WORD_DB = -5.0                  # a one-shot landing inside a word with more of it to come
ROAD = {"A1-pov", "A2-tandem", "A3-chamber", "B1-cruise", "C2-traffic", "D1-hose", "F1-park", "G1-grab", "G2-swing",
        "H4-shoulder", "J1-rip", "J2-loop"}


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _pitch_curve(rate: np.ndarray) -> np.ndarray:
    n = len(rate)
    step = max(1, n // 400)
    idx = np.arange(0, n, step)
    return np.interp(np.arange(n), idx, np.array([pitch(abs(float(r))) for r in rate[idx]]))


# ---------------------------------------------------------------- the breakaway

def _grind(n: int, rng, p: np.ndarray) -> np.ndarray:
    """The landing gear's steel sand shoes dragged over the asphalt at speed: a harsh bright grind that stutters as they chatter, a
    low scraping body under it."""
    pm = float(np.mean(p))
    stut = 0.55 + 0.45 * np.clip(_band_noise(n, 9.0, 45.0, rng), -1, 1)
    hi = _band_noise(n, 1800 * pm, 8500 * pm, rng) * stut
    lo = _band_noise(n, 180 * pm, 900 * pm, rng) * (0.7 + 0.3 * stut)
    return 0.75 * hi + 0.45 * lo


def _screech(n: int, rng, p: np.ndarray) -> np.ndarray:
    """Eight locked truck tyres sliding: the rubber's skid (flap_sfx._skid) with a wavering howl in it."""
    pm = float(np.mean(p))
    t = np.arange(n) / SR
    f = (620 + 45 * np.sin(2 * np.pi * 5.1 * t) + 60 * _band_noise(n, 0.3, 3.0, rng)) * p
    ph = 2 * np.pi * np.cumsum(f) / SR
    howl = np.sin(ph) + 0.4 * np.sin(2 * ph + 0.5)
    return 0.8 * _skid(n, rng, pm) + 0.22 * howl


def _tear(rng) -> np.ndarray:
    """The coiled lines stretched taut, then torn off their glad hands: a rubbery creak, a sharp snap, and the air jet bursting out."""
    n = int(1.6 * SR)
    out = np.zeros(n)
    m = int(0.25 * SR)
    tm = np.arange(m) / SR
    creak = np.sin(2 * np.pi * np.cumsum(180 + 400 * tm / 0.25) / SR) * _env(m, 0.08, 0.1) * 0.5
    _place(out, 0.0, creak + 0.3 * _band_noise(m, 300, 1500, rng) * _env(m, 0.1, 0.08), 0.6)
    _place(out, 0.24, _knock(rng, 140.0, 0.02, 0.25), 1.0)
    s = int(0.05 * SR)
    _place(out, 0.24, _band_noise(s, 1500, 9000, rng) * _env(s, 0.0005, 0.012), 0.9)
    _place(out, 0.25, _jet(int(1.3 * SR), rng, 0.55), 0.9)
    return out


def _jet(n: int, rng, decay: float = 0.8) -> np.ndarray:
    """Air bursting out of an open line: a loud broad hiss that falls as the tank behind it empties."""
    t = np.arange(n) / SR
    return (_band_noise(n, 1500, 11000, rng) + 0.35 * _band_noise(n, 400, 1500, rng)) * np.minimum(1.0, t / 0.008) * np.exp(-t / decay)


# ---------------------------------------------------------------- the air and the brake

def _pssst(rng, dur: float = 0.55) -> np.ndarray:
    """The service brake let off: the relay valve's exhaust, a short sharp puff of air that tails away."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = _band_noise(n, 2400, 10000, rng) + 0.25 * _band_noise(n, 600, 2400, rng)
    return body * np.minimum(1.0, t / 0.01) * np.exp(-t / (0.32 * dur))


def _park_hiss(rng, dur: float = 1.9) -> np.ndarray:
    """The parking brake set: the spring chambers' air let out, a long hiss that starts hard and sighs away (with a flutter of the
    valve)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = (_band_noise(n, 1800, 9500, rng) + 0.3 * _band_noise(n, 500, 1800, rng)) * _flutter(n, rng, 6.0, 18.0, 0.12)
    return body * np.minimum(1.0, t / 0.02) * np.exp(-t / (0.55 * dur))


def _inflow(n: int, rng) -> np.ndarray:
    """Air flowing into a chamber: a soft rush under the brake's motion."""
    t = np.arange(n) / SR
    return _band_noise(n, 900, 5000, rng) * np.minimum(1.0, t / 0.05) * np.exp(-t / 0.35)


def _shoes_on(rng) -> np.ndarray:
    """The S-cam turning the shoes onto the drum: a click of the slack adjuster, a heavy clunk, the lining's brief rub."""
    out = np.zeros(int(0.7 * SR))
    _place(out, 0.0, _click(rng, 25, 1900.0), 0.4)
    _place(out, 0.06, _knock(rng, 95.0, 0.06, 0.5), 1.0)
    m = int(0.35 * SR)
    _place(out, 0.07, _band_noise(m, 200, 1400, rng) * _env(m, 0.005, 0.12), 0.45)
    return out


def _shoes_off(rng) -> np.ndarray:
    """The return springs pulling the shoes off the drum: a lighter clack."""
    out = np.zeros(int(0.4 * SR))
    _place(out, 0.0, _knock(rng, 150.0, 0.03, 0.25), 0.7)
    _place(out, 0.0, _click(rng, 20, 2300.0), 0.3)
    return out


def _spring_thunk(rng) -> np.ndarray:
    """The power spring let go: a deep, heavy spring thunk with a metallic ring."""
    n = int(0.9 * SR)
    out = np.zeros(n)
    _place(out, 0.0, _knock(rng, 62.0, 0.12, 0.7), 1.0)
    t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 410 * t) + 0.5 * np.sin(2 * np.pi * 1130 * t + 0.4)) * np.exp(-t / 0.25)
    _place(out, 0.005, ring, 0.18)
    return out


def _whirr(n: int, rng) -> np.ndarray:
    """A drum spinning at highway speed with nothing on it: a steady whirr and the hub's tick."""
    t = np.arange(n) / SR
    ph = 2 * np.pi * 9.5 * t
    return 0.6 * _band_noise(n, 120, 900, rng) * (0.8 + 0.2 * np.sin(ph)) + 0.2 * np.sin(2 * np.pi * 76 * t)


# ---------------------------------------------------------------- the cab

def _dash(n: int, rng) -> np.ndarray:
    """In the cab: the diesel's hum through the firewall, the road under it, muffled."""
    t = np.arange(n) / SR
    ph = 2 * np.pi * 70.0 * t
    return 0.4 * (np.sin(ph) + 0.4 * np.sin(2 * ph + 0.3)) + 0.6 * _band_noise(n, 40, 400, rng)


def _buzzer(n: int) -> np.ndarray:
    """The low-air buzzer: a harsh square-ish buzz at 380 Hz, on steadily (it sounds while the air stays low)."""
    t = np.arange(n) / SR
    sq = np.tanh(4.0 * np.sin(2 * np.pi * 380 * t)) + 0.25 * np.sin(2 * np.pi * 760 * t)
    return sq * np.minimum(1.0, t / 0.01)


def _knob_pull(rng) -> np.ndarray:
    """The yellow knob pulled out: a plastic click."""
    out = np.zeros(int(0.3 * SR))
    _place(out, 0.0, _click(rng, 25, 2600.0), 0.8)
    _place(out, 0.01, _knock(rng, 420.0, 0.006, 0.04), 0.5)
    return out


# ---------------------------------------------------------------- the mix

def _speaking(t: np.ndarray, attack: float = 0.03, release: float = 0.15, lead: float = 0.07, hold: float = 0.2,
              after: float | None = None) -> np.ndarray:
    """1 while the narration speaks (EP.67's turn_sfx._speaking: a look-ahead of `lead`, held over gaps under `hold`; with `after`,
    only the words that start after it)."""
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


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6868)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue = (np.zeros(n_samples) for _ in range(4))
    hits = np.zeros(n_samples)
    events: list[dict] = []
    segs = tl.segments()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)

    def ev(at, what, s=None):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None})

    def one_shot(at: float, sig: np.ndarray, gain_db: float, what: str, s, wrap: bool = False):
        """A hit: full level unless it lands inside a word with more to come, its tail ducked under the words after it."""
        mid = _word_left(at) > 0.15
        g = db(gain_db + (MID_WORD_DB if mid else 0.0))
        ride = np.zeros(n_samples)
        _place(ride, at, sig, g)
        if wrap and at + len(sig) / SR > film_s:
            _place(ride, at - film_s, sig, g)                       # its rest from the first frame: one sound, looped
        own = np.where(t_film < at, speaking, _speaking(t_film, after=at))
        hits[:] += ride * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    amb += _lot(n_samples, rng, t_film) * 0.6
    ev(0.0, "the air under the film: the highway's hum far off, wind")
    for s in segs:
        sh, lab = s["shot"], s["label"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        hold = _hold(n, 0.004, 0.004)
        scen = sh["scen"]
        clk, rate = _track(lambda x, s=s: float(tl.clock_at(s, x)), i0, i1, s["t1"])
        p = _pitch_curve(rate)
        if sh["set"] == "road":
            moving = scen not in ("park",)
            if sh.get("frame") == "car":
                scene[i0:i1] += db(-24) * _cabin(n, rng, p) * hold
                ev(s["t0"], "inside our car: the road's roar through the floor, the wind on the glass", s)
            elif moving:
                scene[i0:i1] += db(-27) * _rig(n, rng, rate) * hold
                ev(s["t0"], "the rig at speed: the diesel's drone, the tyres' roar, the wind", s)
            if scen == "break":
                taus = np.interp(np.arange(n), np.linspace(0, n - 1, len(clk)), clk)
                vs = np.array([bg.trailer_v(float(x)) for x in taus[:: max(1, n // 200)]])
                vs = np.interp(np.arange(n), np.arange(0, n, max(1, n // 200))[: len(vs)], vs)
                scrape_on = np.clip((taus - 0.05) / 0.15, 0.0, 1.0) * np.clip(vs / 2.0, 0.0, 1.0)
                lock_on = np.clip((taus - bg.tau_lock()) / 0.08, 0.0, 1.0)
                k = -26 if sh.get("frame") == "car" else -22
                scene[i0:i1] += db(k) * _grind(n, rng, p) * scrape_on * hold
                scene[i0:i1] += db(k - 2) * _screech(n, rng, p) * lock_on * hold
                ev(s["t0"], "the breakaway: the landing gear's feet grinding on the asphalt, the locked tandem screeching", s)
                if lab == "J1-rip":
                    at = s["t0"] + float(np.interp(bg.tau_tear(), clk, np.linspace(0.0, n / SR, len(clk))))
                    one_shot(at - 0.24, _tear(rng), -8.0, "the lines stretch and tear: a snap and the air jet", s)
            if scen == "skid":
                lock_on = np.interp(np.arange(n), np.linspace(0, n - 1, len(clk)), np.clip((clk - bs.SKID["grab"]) / 0.1, 0.0, 1.0))
                scene[i0:i1] += db(-17 if lab == "G1-grab" else -24) * _screech(n, rng, p) * lock_on * hold
                ev(s["t0"], "the empty rig's tandem locking: the tyres screech, the trailer swinging", s)
            if lab == "C2-traffic":
                rel = float(np.interp(bs.TRAFFIC["release"], clk, np.linspace(0.0, n / SR, len(clk))))
                one_shot(s["t0"] + rel, _pssst(rng, 0.7), -10.0, "the pedal let off in traffic: pssst", s)
            if lab == "F1-park":
                one_shot(s["t0"] + 0.25, _park_hiss(rng, 2.0), -8.0, "the rig parks: the long hiss of the springs' air", s)
            if sh.get("hose"):
                at = max(_when(s, sh["hose"]["split"]), tl.word_end(4, "tear") + 0.02)   # after the word it shows ("tear")
                one_shot(at, _jet(int(1.4 * SR), rng, 0.6), -14.0, "the red line splits: an air jet", s)
        elif sh["set"] == "cab":
            scene[i0:i1] += db(-31) * _dash(n, rng) * hold
            if lab in ("H1-light", "H2-needle", "H3-55"):
                cue[i0:i1] += db(-30) * _buzzer(n) * hold
                ev(s["t0"], "the low-air buzzer, with the red lamp", s)
            if lab == "F2-knob":
                at = _when(s, tl.W(6, "letting", 1, 0.0))
                one_shot(at, _knob_pull(rng), -16.0, "the yellow knob pulled: a plastic click", s)
        elif sh["set"] == "brake":
            if sh.get("noair"):
                scene[i0:i1] += db(-25) * _whirr(n, rng) * hold
                ev(s["t0"], "no air: the drum whirring on at speed, nothing moves", s)
            else:
                scene[i0:i1] += db(-33) * _band_noise(n, 60, 500, rng) * hold        # the road's rumble under the trailer
            bk = sh.get("brake") or {}
            # the shoes meet and leave the drum: on the pressing curve's crossings (frame_state's "press")
            f0 = int(math.ceil(s["t0"] * tl.FPS))
            press = [tl.frame_state(f, segs).get("brake") for f in range(f0, int(math.ceil(s["t1"] * tl.FPS)))]
            vals = [b["press"] if b else 0.0 for b in press]
            for j in range(1, len(vals)):
                at = (f0 + j) / tl.FPS
                if vals[j - 1] < 0.5 <= vals[j]:
                    spring = isinstance(bk.get("spring_air"), list) and not isinstance(bk.get("service"), list)
                    if spring and lab in ("E3-clamp", "F3-hold"):
                        one_shot(at, _spring_thunk(rng), -12.0, "the power spring lets go: a deep thunk, the shoes clamp", s)
                    else:
                        one_shot(at, _shoes_on(rng), -13.0, "the S-cam turns: the shoes clunk onto the drum", s)
                    if isinstance(bk.get("service"), list):
                        _place(cue, at - 0.25, _inflow(int(0.5 * SR), rng), db(-26))
                elif vals[j - 1] >= 0.5 > vals[j]:
                    one_shot(at, _shoes_off(rng), -16.0, "the shoes pull back off the drum", s)
                    if lab == "E4-hold":
                        _place(cue, at - 0.25, _inflow(int(0.5 * SR), rng), db(-26))
            if lab == "C1-release":
                at = tl.word_end(3, "out") + 0.03                  # right after the word it shows (on it, it sat level with "out")
                one_shot(at, _pssst(rng, 0.6), -11.0, "the air rushes out: pssst", s)
            if lab == "F3-hold":
                one_shot(s["t0"] + 0.05, _park_hiss(rng, 1.6), -13.0, "the springs' air let out: the hiss goes on", s)
        for key, val in (sh.get("fx") or {}).items():
            if key == "circle":
                at = _when(s, val[0])
                _place(hits, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle", s)
        if sh.get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {sh['out']} cut", s)

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(hits, t_reveal - RISE_S, reveal_sting(SR), db(-9))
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
    music *= db(-27)
    ev(0.0, f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm)")
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    return {"music": music, "amb": amb * under, "fx": scene * under + cue * under_cue + hits}, events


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
    words = word_margins(narr, db(sfx_gain_db) * fx)
    m = int(0.05 * SR)
    head = 20 * math.log10(np.sqrt(np.mean(mix[:m] ** 2)) + 1e-9)
    tail = 20 * math.log10(np.sqrt(np.mean(mix[-m:] ** 2)) + 1e-9)
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "worst_line": worst_line, "mix_lufs": i_lufs,
            "mix_true_peak_dbfs": tp, "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2),
            "loop_level_jump_db": round(head - tail, 1), "word_margins": words}


def word_margins(narr: np.ndarray, fx: np.ndarray) -> dict:
    """The voice over the effects word by word (EP.66/EP.67's check): over each word's voiced 50 ms windows, the mean margin and the
    softest window's. Returns the five worst words by their softest window."""
    w = int(0.05 * SR)
    rows = []
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for wd in tl.words(k):
            a, b = int(wd["start"] * SR), int(wd["end"] * SR)
            rn = [np.sqrt(np.mean(narr[i:i + w] ** 2)) + 1e-9 for i in range(a, max(a + 1, b - w + 1), w)]
            if not rn:
                continue
            top = max(rn)
            ms = []
            for j, i in enumerate(range(a, max(a + 1, b - w + 1), w)):
                if rn[j] < max(top * db(-20), db(-45)):        # not voiced: a gap or a consonant's silence inside the word's span
                    continue
                rs = np.sqrt(np.mean(fx[i:i + w] ** 2)) + 1e-9
                ms.append(20 * math.log10(rn[j] / rs))
            if ms:
                rows.append({"line": k, "word": wd["text"], "at": round(wd["start"], 2),
                             "mean_db": round(float(np.mean(ms)), 1), "softest_db": round(float(min(ms)), 1)})
    rows.sort(key=lambda r: r["softest_db"])
    return {"worst": rows[:5], "under_6db_mean": [r for r in rows if r["mean_db"] < 6.0]}


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
