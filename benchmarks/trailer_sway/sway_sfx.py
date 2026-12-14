"""EP.64 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.63's hydro_sfx, EP.62's wheel_sfx):

- the road, on sway_sim's clock (each shot's clock and how fast the picture runs it): the car towing at 60 mph heard from a camera
  car (its four-cylinder at about 2200 rpm, the tyres' roar, the wind, the camper's rattle), pitched down in the slow motion; the
  tyres squealing as they slide (the trailer's in its big swings, the car's as it is pulled round); the semi passing on the semi runs
  (its diesel's drone and eighteen tyres, loudest beside the camera, and the wall of air's whump as its nose reaches the trailer);
  the car's brakes (a chirp, then the tyres' moan) and the trailer's (a low drag);
- the crash: the trailer's side slamming down (a boom, the fibreglass cracking, its windows shattering), the car going over onto
  its side (a heavier crunch and its glass), then both scraping along (steel grinding on the asphalt, earth and grass on the verge)
  until they stop, and the bits tinkling down;
- the rewind: a tape scrubbing back over the road's sound;
- the controller's dash: a quiet cabin, the lever's slide and click, a soft beep as each lamp lights;
- the edit's sounds (fuel_sfx's kit): a marker's squeak for each circle and arrow, ticks on the drawn lines, a rush with the air's
  streams, whooshes on the zoom and whip cuts, the channel's reveal sting on "behind";
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice.

The voice starts at once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _rewind, _tick, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, limit, lufs, read_wav, write_wav
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _crossings, _flutter, _track
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.trailer_sway import sway_sim as ss
from benchmarks.trailer_sway import sway_timeline as tl

BEATS = 96
BASS = (41.2, 43.65, 36.71, 49.0)  # E, F, D, G: one note a bar
V0 = 26.82                         # m/s: 60 mph
FIRING_HZ = 2200 / 60 * 2          # a four-cylinder at 2200 rpm (60 mph in top gear): 73 firings a second
DIESEL_HZ = 1400 / 60 * 3          # the semi's six-cylinder at 1400 rpm
SIDE_DOWN = math.radians(78.0)     # the car this far over has its side on the ground
TRAILER_DOWN = math.radians(79.5)  # the trailer (frame 1 holds it at 79.3: its slam lands just after the film starts, not at the end)
GUST_LEAD = 0.25                   # s of the clock: the whump as the semi's nose comes up on the trailer (its push peaks at T_SEMI)
SEMI_NEAR = 14.0                   # m: the semi heard at full strength within this of the camera car's place (beside our car)


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


# ---------------------------------------------------------------- the road

def _drive(n: int, rng, p: np.ndarray, u: np.ndarray, on: np.ndarray) -> np.ndarray:
    """The car and its camper going: the engine (its note with the speed), the tyres' roar, the wind and the camper's rattle, at
    the picture's pitch p and the speed u (m/s); `on` fades the engine (gone once the car is on its side)."""
    k = np.clip(u / V0, 0.0, 1.2)
    ph = 2 * np.pi * np.cumsum(FIRING_HZ * np.clip(u / V0, 0.3, 1.1) * p) / SR
    tone = np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph + 1.0) + 0.2 * np.sin(0.5 * ph + 2.0)
    eng = (0.35 * tone + 0.35 * _band_noise(n, 40, 380, rng) * (0.7 + 0.3 * np.sin(ph))) * on
    pm = float(np.mean(p))
    roar = _band_noise(n, 120 * pm, 2200 * pm, rng) * _flutter(n, rng, 0.5, 3.0, 0.12)
    wind = _band_noise(n, 300 * pm, 4800 * pm, rng)
    rattle = _band_noise(n, 600 * pm, 3200 * pm, rng) * np.clip(_band_noise(n, 3.0, 14.0, rng), 0.0, None) ** 2
    return eng * (0.4 + 0.6 * k) + (0.65 * roar + 0.3 * wind) * k ** 1.5 + 0.12 * rattle * k


def _squeal(n: int, rng, p: np.ndarray, amt: np.ndarray) -> np.ndarray:
    """Tyres sliding: a rubbery whine (its pitch wandering) over a hiss, as strong as `amt` (0..1)."""
    t = np.arange(n) / SR
    f = (950 + 90 * np.sin(2 * np.pi * 5.5 * t) + 60 * _band_noise(n, 0.5, 4.0, rng)) * p
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.45 * np.sin(2 * ph + 0.7) + 0.2 * np.sin(3 * ph + 1.9)
    return (0.5 * tone + 0.45 * _band_noise(n, 700, 3800, rng)) * amt


def _semi(n: int, rng, p: np.ndarray, near: np.ndarray) -> np.ndarray:
    """The semi passing: its diesel's drone, its eighteen tyres and the air it pushes, as loud as it is near the camera."""
    ph = 2 * np.pi * np.cumsum(DIESEL_HZ * p) / SR
    drone = np.sin(ph) + 0.6 * np.sin(2 * ph + 0.4) + 0.35 * np.sin(3 * ph + 1.2) + 0.2 * np.sin(0.5 * ph + 2.0)
    pm = float(np.mean(p))
    tyres = _band_noise(n, 90 * pm, 1800 * pm, rng) * _flutter(n, rng, 0.4, 2.5, 0.15)
    air = _band_noise(n, 200 * pm, 3000 * pm, rng)
    return (0.45 * drone + 0.7 * tyres + 0.4 * air) * near


def _gust(rng, p: float) -> np.ndarray:
    """The wall of air reaching the trailer: a low whump and a rush past."""
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    whump = np.sin(2 * np.pi * np.cumsum(55 * p * np.exp(-t / 0.25) + 28 * p) / SR) * _env(n, 0.03, 0.35 / p)
    out = 0.9 * whump
    _place(out, 0.0, _whoosh(0.9 / p, rng, 150, 2500 * p), 0.6)
    return out


def _slam(rng, p: float, glass: float, heavy: float) -> np.ndarray:
    """A body's side coming down on the ground: the boom and crunch (impact), its panels cracking, its glass going."""
    out = heavy * impact(p, rng, heavy)
    n = len(out)
    t = np.arange(n) / SR
    crack = _band_noise(n, 1800 * p, 9000 * p, rng) * _env(n, 0.001, 0.05 / p)
    out += 0.6 * crack
    if glass > 0:
        sh = np.zeros(n)
        for _ in range(int(60 * glass)):
            at = rng.uniform(0.0, 0.5 / p)
            m = int(0.12 * SR)
            tt = np.arange(m) / SR
            f = rng.uniform(3500, 9500) * p
            _place(sh, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.01, 0.04)), rng.uniform(0.2, 0.7))
        out += 0.5 * glass * (sh + 0.4 * _band_noise(n, 4000, 12000, rng) * _env(n, 0.002, 0.12 / p))
    return out * (t < 2.4)


def _scrape(n: int, rng, k_pave: np.ndarray, k_earth: np.ndarray, p_mean: float) -> np.ndarray:
    """Sliding on their sides: steel and fibreglass grinding on the asphalt (a harsh band, stuttering), earth and grass torn up on the
    verge (a low rough rumble with thuds)."""
    t = np.arange(n) / SR
    stut = 0.55 + 0.45 * np.clip(_band_noise(n, 8.0, 40.0, rng), -1, 1)
    grind = _band_noise(n, 1200 * p_mean, 7500 * p_mean, rng) * stut + 0.4 * _band_noise(n, 250 * p_mean, 900 * p_mean, rng)
    earth = _band_noise(n, 50 * p_mean, 700 * p_mean, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.0 * t) ** 2)
    return 0.8 * grind * k_pave + 1.0 * earth * k_earth


def _tinkle(rng, p: float, dur: float = 1.6) -> np.ndarray:
    """Bits of shell and glass landing round the wreck: scattered small clicks and pings, thinning out."""
    n = int(dur * SR)
    out = np.zeros(n)
    for _ in range(40):
        at = dur * rng.random() ** 1.8
        m = int(0.06 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(2200, 7000) * p
        _place(out, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012) + 0.3 * rng.standard_normal(m) * np.exp(-tt / 0.004),
               rng.uniform(0.15, 0.6))
    return out


def _brake(n: int, rng, p: np.ndarray, amt: np.ndarray, trailer: bool) -> np.ndarray:
    """Braking hard: the tyres' moan on the road (lower and rougher for the trailer's small drums dragging)."""
    pm = float(np.mean(p))
    if trailer:
        return (0.7 * _band_noise(n, 60 * pm, 500 * pm, rng) + 0.3 * _band_noise(n, 500 * pm, 1600 * pm, rng)) * amt
    t = np.arange(n) / SR
    f = (620 + 40 * np.sin(2 * np.pi * 3.0 * t)) * p
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (0.35 * (np.sin(ph) + 0.4 * np.sin(2 * ph)) + 0.6 * _band_noise(n, 400, 2600, rng)) * amt


def _chirp(rng) -> np.ndarray:
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(1300 - 500 * t / t[-1]) / SR) * 0.6 + 0.5 * _band_noise(n, 800, 4000, rng)) * _env(n, 0.005, 0.08)


# ---------------------------------------------------------------- the dash

def _slide(rng) -> np.ndarray:
    """The controller's lever slid across: a plastic rasp and its click at the end."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    rasp = _band_noise(n, 1500, 7000, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 70 * t) ** 2) * _env(n, 0.02, 0.15) * (t < 0.3)
    out = 0.35 * rasp
    _place(out, 0.3, _knock(rng, 2100, 0.006, 0.08), 0.8)
    return out


def _beep(k: int) -> np.ndarray:
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (1600 + 120 * k) * t) * _env(n, 0.003, 0.03)


# ---------------------------------------------------------------- the mix

def _states(run: str, clk: np.ndarray, step: int, n: int) -> dict:
    idx = np.arange(0, n, step)
    R = [tl.rig_at(run, float(c)) for c in clk[idx]]

    def lin(vals):
        return np.interp(np.arange(n), idx[: len(vals)], np.asarray(vals, float))
    out = {k: lin([abs(r[k]) for r in R]) for k in ("speed", "car_roll", "trailer_roll", "slip_tr", "car_brake", "trailer_brake")}
    out["car_x"] = lin([r["car_xy"][0] for r in R])
    if "semi_nose_y" in R[0]:
        out["semi_rel"] = lin([r["semi_nose_y"] - r["car_xy"][1] for r in R])
    return out


def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6464)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})

    t_reveal = tl.word_at(5, "behind")
    for s in segs:
        sh = s["shot"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        if sh["set"] == "road":
            run = sh["run"]
            clk, rate = _track(lambda x: float(tl.clock_at(s, x)), i0, i1, s["t1"])
            step = max(1, n // 300)
            p = np.interp(np.arange(n), np.arange(0, n, step), np.array([pitch(abs(r)) for r in rate[::step]]))
            pm = float(np.mean(p))
            S = _states(run, clk, step, n)
            rewinding = any(e[0] == "rewind" for e in sh.get("fx", []))
            down1, down2 = S["car_roll"] > SIDE_DOWN, S["trailer_roll"] > TRAILER_DOWN
            on = np.convolve((S["car_roll"] < math.radians(40.0)).astype(float), np.ones(480) / 480, mode="same")
            road = _drive(n, rng, p, S["speed"], on) * _hold(n, 0.004, 0.004)
            amb[i0:i1] += db(-24 if not rewinding else -34) * road
            ev(s["t0"], "the car towing at speed" + (" (slowed)" if pm < 0.8 else ""), s)
            slide = np.clip((S["slip_tr"] - 0.05) / 0.15, 0.0, 1.0) * (~down2) * np.clip(S["speed"] / 8.0, 0.0, 1.0)
            if run == "flip":                                         # the car pulled round in the run-up: its tyres too
                slide = np.maximum(slide, np.clip((S["car_roll"] - 0.02) / 0.2, 0.0, 1.0) * (~down1) * np.clip(S["speed"] / 8.0, 0, 1))
            if slide.max() > 0.05 and not rewinding:
                scene[i0:i1] += db(-24) * _squeal(n, rng, p, slide)
                ev(s["t0"], "tyres squealing as they slide", s)
            if "semi_rel" in S:
                rel = S["semi_rel"]                                   # its nose ahead of our car's centre (m)
                near = 1.0 / (1.0 + ((rel + 11.0) / SEMI_NEAR) ** 2)  # loudest with its cab beside the camera car
                scene[i0:i1] += db(-22) * _semi(n, rng, p, near)
                ev(s["t0"], "the semi passing: its diesel and tyres", s)
                for at, r in _crossings(clk, rate, i0, ss.T_SEMI - GUST_LEAD):
                    _place(fx, at, _gust(rng, pitch(r)), db(-14))
                    ev(at, "the wall of air reaching the trailer: a whump", s)
            if not rewinding:
                for at, r in _crossings(S["trailer_roll"], rate, i0, TRAILER_DOWN):
                    _place(fx, at, _slam(rng, pitch(r), glass=0.8, heavy=0.9), db(-10))
                    ev(at, "the trailer's side slams down: a boom, the shell cracking, its windows", s)
                    _place(scene, at + 0.25, _tinkle(rng, pitch(r)), db(-24))
                for at, r in _crossings(S["car_roll"], rate, i0, SIDE_DOWN):
                    _place(fx, at, _slam(rng, pitch(r), glass=1.0, heavy=1.1), db(-9))
                    ev(at, "the car goes over onto its side: a crunch, its glass", s)
                k_move = np.clip(S["speed"] / 6.0, 0.0, 1.0)
                pave = (S["car_x"] < 4.9) & (S["car_x"] > -6.7)
                k_p = (down1 | down2) * k_move * pave
                k_e = (down1 | down2) * k_move * (~pave)
                if (k_p + k_e).max() > 0.05:
                    k_p = np.convolve(k_p.astype(float), np.ones(480) / 480, mode="same")
                    k_e = np.convolve(k_e.astype(float), np.ones(480) / 480, mode="same")
                    scene[i0:i1] += db(-19) * _scrape(n, rng, k_p, k_e, pm)
                    ev(s["t0"], "the wreck scraping along: steel on asphalt, earth on the verge", s)
                cb = np.clip((S["car_brake"] - 0.15) / 0.5, 0.0, 1.0) * np.clip(S["speed"] / 5.0, 0.0, 1.0) * (~down1)
                if cb.max() > 0.05:
                    scene[i0:i1] += db(-27) * _brake(n, rng, p, cb, trailer=False)
                    for at, _r in _crossings(S["car_brake"], rate, i0, 0.3):
                        _place(fx, at, _chirp(rng), db(-22))
                    ev(s["t0"], "the car's brakes: a chirp, the tyres' moan", s)
                tb = np.clip((S["trailer_brake"] - 0.15) / 0.5, 0.0, 1.0) * np.clip(S["speed"] / 5.0, 0.0, 1.0)
                if tb.max() > 0.05:
                    scene[i0:i1] += db(-25) * _brake(n, rng, p, tb, trailer=True)
                    ev(s["t0"], "the trailer's brakes dragging: a low rumble", s)
            if rewinding:
                _place(fx, s["t0"], _rewind(n, rng), db(-15))
                ev(s["t0"], "the tape rewinding", s)
        else:                                                         # the dash
            amb[i0:i1] += db(-48) * (_band_noise(n, 40, 600, rng) + 0.3 * _band_noise(n, 600, 3000, rng))
            ev(s["t0"], "a quiet cabin", s)
            lev, lrate = _track(lambda x: float(tl._value(s, "lever", x, 0.0)), i0, i1, s["t1"])
            for at, _r in _crossings(lev, lrate, i0, 0.05):
                _place(fx, at, _slide(rng), db(-18))
                ev(at, "the lever slid across: its click", s)
            lamp, lmrate = _track(lambda x: float(tl._value(s, "lamp", x, 0.0)), i0, i1, s["t1"])
            for k in range(5):
                for at, _r in _crossings(lamp, lmrate, i0, (k + 0.5) / 5.0):
                    _place(fx, at, _beep(k), db(-30))
                    ev(at, f"lamp {k + 1} lights: a soft beep", s)
        for e in sh.get("fx", []):
            k = e[0]
            if k in ("circle", "push", "shove"):
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34 if k == "circle" else 0.28, rng), db(-27))
                ev(at, f"a marker's squeak: the {k}", s)
            elif k in ("swing", "pivot", "axle", "lever", "force", "pads", "anchor"):
                at = _when(s, e[1])
                if at > s["t0"] + 0.02 or k in ("lever", "force", "pads", "anchor"):
                    _place(fx, at, _tick(rng), db(-22))
                    ev(at, f"a tick as the {k} is drawn", s)
            elif k == "air":
                at = _when(s, e[1])
                _place(fx, at, _whoosh(0.6, rng, 300, 3500, rise=True), db(-24))
                ev(at, "a rush with the air's streams", s)
        out = sh.get("out")
        nxt = next((x for x in segs if x["index"] == s["index"] + 1), None)
        if nxt is not None and out == "zoom":
            _place(fx, nxt["t0"] - 0.42, _whoosh(0.46, rng, 400, 6000, rise=True), db(-17))
            ev(nxt["t0"], "the zoom: a rising whoosh", s)
        elif nxt is not None and out == "whip":
            _place(fx, nxt["t0"] - 0.15, _whoosh(0.3, rng, 700, 7000), db(-16))
            ev(nxt["t0"], "the whip pan: a whoosh", s)
        if s["label"] == tl.REVEAL:
            _place(fx, t_reveal - RISE_S, reveal_sting(SR), db(-9))
            ev(t_reveal, "signature reveal sting", s)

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
