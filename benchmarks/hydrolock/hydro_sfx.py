"""EP.63 sound design (pure numpy, deterministic), cut the way an editor cuts a Short's sound (EP.62's wheel_sfx):

- the road, on hydro_sim's clock (each shot's clock and how fast the picture runs it): the car at 35 mph (its four-cylinder at
  about 2600 rpm, the tyres on the wet road, the wind), pitched down in the slow motion; the bumper slamming into the water (a deep
  thump and a crash), the water's roar while the car ploughs on (as loud as the thrown water is strong), the engine dying the moment
  the water reaches it (a hard knock, its note cut off), then the waves lapping round the dead car; the wading car (a low engine, the
  water's slow swish); the parked car idling in a quiet field (wind, a few birds); its intake breathing (a soft rush) where the air
  is drawn in;
- the cut engine's studio: a quiet room, the engine turning (its valves' ticks, a low whirr), the water gurgling down the runner,
  the air's squeeze (a rising tone), the lock (a hard clank, then the rod's groan as it bows) with the channel's reveal sting, the
  straw's plastic crackle and its crease's pop;
- the edit's sounds (fuel_sfx's kit): a marker's squeak for each circle and arrow, ticks on the traces and brackets, whooshes on the
  zoom and whip cuts, a punch on the reveal's flash;
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice.

The voice starts at once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.fuel_breakaway.fuel_sfx import _creak, _duck, _groan, _hold, _marker, _punch, _tick, _whoosh, pitch
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, limit, lufs, read_wav, write_wav
from benchmarks.hydrolock import hydro_sim as hs
from benchmarks.hydrolock import hydro_timeline as tl
from benchmarks.pedal.pedal_sfx import _crackle, _knock
from benchmarks.radiator_cap.cap_sfx import _bird, _crossings, _idle, _track
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 36.71, 43.65, 49.0)  # E, D, F, G: one note a bar
P_SLOW = 0.45
RPM_FAST = 2600.0                  # 35 mph in third (a small four-cylinder): 86.7 firings a second


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


# ---------------------------------------------------------------- the road

def _engine_note(n: int, rng, firing_hz: np.ndarray, on: np.ndarray) -> np.ndarray:
    """A four-cylinder's note at a firing rate per sample (its harmonics and a rough rumble), gated by `on` (0..1)."""
    ph = 2 * np.pi * np.cumsum(firing_hz) / SR
    tone = np.sin(ph) + 0.55 * np.sin(2 * ph + 0.3) + 0.3 * np.sin(3 * ph + 1.0) + 0.18 * np.sin(0.5 * ph + 2.0)
    rumble = _band_noise(n, 40, 420, rng) * (0.7 + 0.3 * np.sin(ph))
    return (0.45 * tone + 0.5 * rumble) * on


def _drive(n: int, rng, p: np.ndarray, u: np.ndarray, alive: np.ndarray) -> np.ndarray:
    """The car moving: the engine (dead once the water got in), the tyres on the wet road and the wind, all at the picture's pitch
    p and the car's speed u (m/s)."""
    k = np.clip(u / hs.V0, 0.0, 1.0)
    fire = RPM_FAST / 60.0 * 2.0 * np.clip(u / hs.V0, 0.25, 1.0) * p
    eng = _engine_note(n, rng, fire, alive * (0.35 + 0.65 * k))
    hiss = _band_noise(n, 900, 7000, rng) * k ** 1.5
    wind = _band_noise(n, 120, 1600, rng) * k ** 2
    lo = np.mean(p)
    if lo < 0.8:                                                       # the slow motion's world: lower bands
        hiss = _band_noise(n, 400, 2600, rng) * k ** 1.5
        wind = _band_noise(n, 60, 700, rng) * k ** 2
    return 0.55 * eng + 0.35 * hiss + 0.3 * wind


def _water_roar(n: int, rng, strength: np.ndarray, p_mean: float) -> np.ndarray:
    """The thrown water's roar (as strong as the spray: the car's speed and the water's depth), lower in the slow motion."""
    lo, hi = (120, 5500) if p_mean > 0.8 else (60, 2200)
    body = _band_noise(n, lo, hi, rng)
    crackle = _crackle(n, rng, 260.0) * 0.25
    return (0.8 * body + crackle) * strength


def _splash_hit(rng, p: float) -> np.ndarray:
    """The bumper slamming into the water: a deep thump and a wet crash (impact's boom without the steel, a noise burst)."""
    m = int(1.6 * SR)
    t = np.arange(m) / SR
    f = 60 * p * np.exp(-t / 0.3) + 30 * p
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(m, 0.003, 0.35 / p)
    crash = _band_noise(m, 180 * p, 5200 * p, rng) * _env(m, 0.004, 0.32 / p)
    return 0.9 * boom + 0.8 * crash


def _engine_dies(rng, p: float) -> np.ndarray:
    """The water reaching the cylinder: a hard mechanical knock (the piston stopped on it) and a short metal shudder."""
    k = _knock(rng, 140 * p, 0.05 / p, 0.4) * 1.2
    sh = impact(p, rng, heavy=0.25)[: int(0.9 * SR)] * 0.5
    out = np.zeros(max(len(k), len(sh)))
    out[: len(k)] += k
    out[: len(sh)] += sh
    return out


def _lap(n: int, rng, t: np.ndarray) -> np.ndarray:
    """Waves lapping round the standing car: low swells and small slaps."""
    swell = _band_noise(n, 70, 700, rng) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.6 * t + 1.1) ** 2)
    slaps = np.zeros(n)
    for _ in range(int(2.2 * n / SR)):
        at = int(rng.integers(0, max(1, n - 4000)))
        m = int(rng.uniform(0.05, 0.12) * SR)
        slaps[at:at + m] += _band_noise(m, 300, 3000, rng) * _env(m, 0.004, 0.04) * rng.uniform(0.3, 0.8)
    return 0.6 * swell + 0.5 * slaps


def _wade(n: int, rng, t: np.ndarray) -> np.ndarray:
    """Wading at a walk: the water's slow swish round the bumper, a low engine in first."""
    swish = _band_noise(n, 150, 2200, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t) ** 2)
    eng = _engine_note(n, rng, np.full(n, 1300 / 60 * 2), np.ones(n))
    return 0.55 * swish + 0.35 * eng


def _field(n: int, rng, t: np.ndarray) -> np.ndarray:
    gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t + 0.5) * np.sin(2 * np.pi * 0.13 * t + 1.7)
    return gust * _band_noise(n, 80, 1100, rng)


def _breath(n: int, rng) -> np.ndarray:
    """The intake breathing: a soft rush rising and falling with the engine's pull."""
    t = np.arange(n) / SR
    return _band_noise(n, 300, 3500, rng) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.3 * t) ** 2) * _hold(n, 0.15, 0.2)


# ---------------------------------------------------------------- the studio

def _turning(n: int, rng, cycle: np.ndarray, rate: np.ndarray) -> np.ndarray:
    """The cut engine turning slowly: a low whirr with the crank's speed and a tick each time a valve opens or shuts."""
    spd = np.clip(np.abs(rate) / 0.15, 0.0, 1.0)
    whirr = _band_noise(n, 90, 900, rng) * spd * 0.35
    ticks = np.zeros(n)
    for c0 in (0.48, 0.55, 0.70, 0.78, 0.98, 0.25):                  # the valves' events through a cycle (cap_geom's cams)
        for k in range(int(np.floor(cycle.min())) - 1, int(np.ceil(cycle.max())) + 1):
            for at, _r in _crossings(cycle, rate, 0, k + c0):
                _place(ticks, at, _knock(rng, rng.uniform(1800, 2600), 0.004, 0.05), 0.6)
    return whirr + ticks


def _gurgle(n: int, rng) -> np.ndarray:
    """Water running down the runner into the cylinder: a dense stream of small bubbles' blips."""
    out = _band_noise(n, 200, 1500, rng) * 0.25
    for _ in range(int(40 * n / SR)):
        at = int(rng.integers(0, max(1, n - 3000)))
        m = int(rng.uniform(0.02, 0.05) * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(380, 1100) * (1 + 1.8 * tt / tt[-1])
        out[at:at + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(m, 0.002, 0.015) * rng.uniform(0.3, 0.9)
    return out * _hold(n, 0.05, 0.1)


def _squeeze(n: int, rng) -> np.ndarray:
    """The air squeezed: a tone rising as the space shrinks, a breathy edge."""
    t = np.arange(n) / SR
    f = 180 + 520 * (t / max(t[-1], 1e-6)) ** 2
    return (0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * _band_noise(n, 1200, 5000, rng)) * _hold(n, 0.1, 0.06)


def _clank(rng) -> np.ndarray:
    """The piston stopping dead on the water with the crank still driving it: a hard steel clank."""
    m = int(1.3 * SR)
    t = np.arange(m) / SR
    ring = sum(a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / dc) for f, a, dc, ph in
               ((311, 0.6, 0.5, 0.2), (743, 0.45, 0.35, 1.3), (1517, 0.3, 0.22, 2.4), (2903, 0.15, 0.12, 0.8)))
    thump = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t / 0.08) + 38) / SR) * _env(m, 0.002, 0.2)
    return 0.8 * ring + 0.9 * thump + 0.6 * _band_noise(m, 1500, 9000, rng) * _env(m, 0.001, 0.03)


def _straw(n: int, rng, crease_at: float) -> np.ndarray:
    """The straw in the press: a plastic crackle as it bows, a sharp pop as it creases."""
    t = np.arange(n) / SR
    out = _crackle(n, rng, 70.0) * 0.5 * np.clip(t / max(crease_at, 1e-3), 0.0, 1.0)
    m = int(0.12 * SR)
    pop = _band_noise(m, 1500, 9000, rng) * _env(m, 0.0008, 0.018) + 0.6 * _knock(rng, 900, 0.01, 0.12)[:m]
    _place(out, crease_at, pop, 1.2)
    return out


# ---------------------------------------------------------------- the mix

def render(n_samples: int) -> tuple[dict, list]:
    """The stems ("music", "amb", "fx") and the list of what plays when."""
    rng = np.random.default_rng(6363)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, fx = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)
    events = []
    segs = tl.segments()
    film_s = tl.film_seconds()

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})

    t_reveal = tl.word_at(4, "rod")
    for s in segs:
        sh = s["shot"]
        i0, i1 = int(round(s["t0"] * SR)), min(n_samples, int(round(s["t1"] * SR)))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        if sh["set"] == "road":
            run = sh["run"]
            clk, rate = _track(lambda x: float(tl.clock_at(s, x)), i0, i1, s["t1"])
            step = max(1, n // 300)
            p = np.interp(np.arange(n), np.arange(0, n, step), np.array([pitch(abs(r)) for r in rate[::step]]))
            slow = float(np.median(np.abs(rate))) < 0.5
            if run == "parked":
                amb[i0:i1] += db(-30) * _field(n, rng, tt) * _hold(n, 0.01, 0.01)
                tone, fan = _idle(n, rng, tt)
                scene[i0:i1] += db(-31) * tone
                for k in range(int(n / SR / 1.3) + 1):
                    _place(amb, s["t0"] + 0.3 + 1.3 * k, _bird(rng), db(-38))
                ev(s["t0"], "the parked car idling in a quiet field", s)
            elif run == "wade":
                amb[i0:i1] += db(-30) * _field(n, rng, tt)
                scene[i0:i1] += db(-24) * _wade(n, rng, tt) * _hold(n, 0.01, 0.01)
                ev(s["t0"], "the car wading at a walk: the water's swish", s)
            else:
                u = np.array([hs.car("fast", float(c))["u"] for c in clk[::step]])
                u = np.interp(np.arange(n), np.arange(0, n, step)[: len(u)], u)
                alive = (clk < hs.T_LOCK).astype(float)
                alive = np.convolve(alive, np.ones(240) / 240, mode="same")
                amb[i0:i1] += db(-24) * _drive(n, rng, p, u, alive) * _hold(n, 0.004, 0.004)
                inside = clk > 0.0
                strength = np.clip(u / hs.V0, 0.0, 1.0) * inside * np.clip(clk / 0.05, 0.0, 1.0)
                if strength.any():
                    scene[i0:i1] += db(-17) * _water_roar(n, rng, strength, float(np.mean(p)))
                    ev(s["t0"], "the thrown water's roar" + (" (slowed)" if slow else ""), s)
                for at, r in _crossings(clk, rate, i0, 0.0):
                    _place(fx, at, _splash_hit(rng, pitch(r)), db(-10))
                    ev(at, "the bumper slams into the water", s)
                for at, r in _crossings(clk, rate, i0, hs.T_LOCK):
                    _place(fx, at, _engine_dies(rng, pitch(r)), db(-12))
                    ev(at, "the engine dies: a hard knock", s)
                still = (u < 2.0) & inside
                if still.any():
                    scene[i0:i1] += db(-27) * _lap(n, rng, tt) * still
                    ev(s["t0"], "waves lapping round the dead car", s)
            for e in sh.get("fx", []):
                if e[0] == "airflow":
                    a = _when(s, e[1])
                    m = int((s["t1"] - a) * SR)
                    if m > 0:
                        _place(scene, a, _breath(m, rng), db(-25))
                        ev(a, "the intake breathing: a soft rush", s)
        else:                                                         # the studio
            amb[i0:i1] += db(-54) * _band_noise(n, 70, 900, rng)
            vals = sh.get("vals", {})

            def tr(name):
                if name not in vals:
                    return np.zeros(n), np.zeros(n)
                return _track(lambda x: float(tl._value(s, name, x)), i0, i1, s["t1"])
            if sh["set"] == "sec":
                cyc, crate = tr("cycle")
                locked = sh.get("locked", False)
                if (np.abs(crate) > 1e-4).any():
                    turn = _turning(n, rng, cyc, crate)
                    if locked:
                        turn *= (cyc < tl.LOCK).astype(float)
                    scene[i0:i1] += db(-27) * turn
                    ev(s["t0"], "the cut engine turning: its valves ticking", s)
                st_, srate = tr("stream")
                if (srate > 1e-3).any():
                    j0 = int(np.argmax(srate > 1e-3))
                    m = n - j0
                    scene[i0 + j0:i1] += db(-22) * _gurgle(m, rng)
                    ev((i0 + j0) / SR, "water gurgling down the runner into the cylinder", s)
                if s["label"] == "C2-ten":
                    j1 = int(np.argmax(cyc >= 0.999)) if (cyc >= 0.999).any() else n
                    scene[i0:i0 + j1] += db(-27) * _squeeze(j1, rng)
                    ev(s["t0"], "the air squeezed: a rising tone", s)
                if locked:
                    for at, _r in _crossings(cyc, crate, i0, tl.LOCK):
                        _place(fx, at, _clank(rng), db(-9))
                        m = int(max(0.2, s["t1"] - at - 0.05) * SR)
                        _place(scene, at + 0.05, _groan(m, rng), db(-19))
                        ev(at, "the piston stops dead on the water: a clank, the rod's groan", s)
            else:
                pu, prate = tr("push")
                if (prate > 1e-3).any():
                    j0 = int(np.argmax(prate > 1e-3))
                    crease = [a for a, _r in _crossings(pu, prate, i0, 0.35)]
                    m = n - j0
                    at_c = (crease[0] - (i0 + j0) / SR) if crease else 0.3
                    scene[i0 + j0:i1] += db(-20) * _straw(m, rng, at_c)
                    ev((i0 + j0) / SR, "the straw crackling, then its crease's pop", s)
        for e in sh.get("fx", []):
            k = e[0]
            if k in ("circle", "arrow"):
                at = _when(s, e[1])
                _place(fx, at, _marker(0.34, rng), db(-27))
                ev(at, f"a marker's squeak: the {k}", s)
            elif k in ("trace", "bracket", "depth", "level"):
                at = _when(s, e[1])
                _place(fx, at, _tick(rng), db(-22))
                ev(at, f"a tick as the {k} is drawn", s)
            elif k == "spin":
                at = _when(s, e[1])
                _place(fx, at, _whoosh(0.35, rng, 500, 4000, rise=True), db(-26))
                ev(at, "a swish with the spin arrow", s)
            elif k == "flash" and sh["set"] == "sec":
                at = _when(s, e[1])
                _place(fx, at - 0.15, _punch(rng), db(-17))
                ev(at, "the punch-in", s)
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
