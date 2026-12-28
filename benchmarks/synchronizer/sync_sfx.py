"""EP.79. All made here, nothing downloaded: two gears' whirr at two pitches that run into one, a brass ring's friction on its cone, teeth
that clash and tap, a clutch's spring and plate, a rig's rumble, and the sting on the name. Each one-shot sits on the frame its event flips
(sync_timeline.events), and every sound is ducked under the words (EP.67's rule, measured word by word)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _whoosh
from benchmarks.guardrail_end.terminal_sfx import (
    SR,
    _band_noise,
    _env,
    _place,
    db,
    limit,
    lufs,
    read_wav,
    write_wav,
)
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.synchronizer import sync_sim as sim
from benchmarks.synchronizer import sync_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 112  # (seven rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (7, "synchronizer")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0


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


def _click(rng, f: float = 1500.0) -> np.ndarray:
    """A small steel part landing on its seat."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t / d) for k, a, d, p in ((1.0, 1.0, 0.020, 0.0), (1.83, 0.5, 0.013, 1.0), (2.71, 0.35, 0.008, 2.0)))
    return 0.5 * ring + 0.8 * _band_noise(n, 1200, 7000, rng) * _env(n, 0.0005, 0.006)


def _thump(rng) -> np.ndarray:
    """A heavy part home on its seat: one low solid hit."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(52 + 70 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.10) + 0.35 * _band_noise(n, 200, 2400, rng) * _env(n, 0.001, 0.02)


def _ring(f: float, seconds: float = 0.9) -> np.ndarray:
    """A turned ring tapped once: the few partials of a thin ring, bright and short."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in ((1.0, 1.0, 0.22), (2.76, 0.55, 0.13), (5.40, 0.30, 0.07))) * np.minimum(t / 0.001, 1.0)


def _slide(rng, seconds: float, lo: float = 700.0, hi: float = 5200.0) -> np.ndarray:
    """Oiled metal sliding on metal."""
    n = int(seconds * SR)
    return _band_noise(n, lo, hi, rng) * np.hanning(n) ** 0.6


def _grind(rng, seconds: float, rate: float = 27.0) -> np.ndarray:
    """Teeth that cannot get in: a harsh rattle of hits over a rough low growl."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    teeth = (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * t + 1.3 * np.sin(2 * np.pi * 5.1 * t)))) * 0.75 + 0.25
    return (_band_noise(n, 900, 6500, rng) + 0.6 * np.sin(2 * np.pi * 310 * t + 2.0 * np.sin(2 * np.pi * rate * t))) * teeth * np.minimum(t / 0.004, 1.0) * np.exp(-t / (0.55 * seconds))


def _creak(rng, seconds: float) -> np.ndarray:
    """Steel under load: a slow stick and slip that climbs."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(70 + 90 * u) / SR
    return (np.maximum(0, np.sin(ph)) ** 6 * _band_noise(n, 300, 2600, rng) * 2 + 0.3 * np.sin(ph)) * np.hanning(n) ** 0.7


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


CUES = {  # shot: what is heard in it (docs/episodes/ep79-plan.md prints this table)
    "A1-hook": "two whirrs an octave apart and the ring's friction, already up on frame 0", "A2-snap": "the higher whirr falling into the lower, a dry clack as the needles meet", "B1-gearbox": "the two whirrs, no friction",
    "B2-gap": "teeth ticking past each other, out of step", "B3-clash": "a harsh grind, and a knock each time the sleeve is thrown back", "C1-press": "a brass slide and a soft seat", "C2-friction": "friction that rises, the whirrs running into one, a click",
    "C3-blocker": "the brass ring, tapped", "D1-holdback": "the fork's slide, a clack as the sleeve stops", "D2-roof": "a tap of steel on brass", "D3-push": "a creak of strain, the friction up", "D4-nopass": "the friction, held",
    "D5-letsgo": "a click as the speeds match, then a slide", "D6-sleeve": "the sleeve home: a heavy clunk", "E1-notenough": "friction that climbs and gets nowhere", "E2-addring": "a thin steel slide and a click, then the brass sliding over it", "E3-rig": "the motor and the disc's rumble",
    "E4-mass": "the disc's rumble, close", "E4-027": "the whirrs meeting, and the timer's stop", "E5-intermediate": "the steel ring, tapped", "F1-clutch": "the engine's hum, the disc's with it", "F2-release": "the spring's groan on 'fully' as the plate lifts just under half its gap, the hum still up",
    "F3-gap": "a twang as the plate lets go, the hum running down, a blade's slide, a tin ping", "F4-drag": "plate and disc rubbing, the hum coming back", "F5-grind": "the harsh grind again", "G1-flash1": "a stab of friction", "G2-flash2": "the steel slide", "G3-reveal": "the whirrs running into one on the number, then the name's sting", "G4-loop": "the higher whirr climbing away again, into frame 0's own",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7979)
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

    amb += 0.45 * _band_noise(n_samples, 60, 420, rng) + 0.18 * _band_noise(n_samples, 900, 3800, rng)  # the garage
    by = {s["label"]: s for s in segs}

    def pace_of(key):
        """How fast a wheel is drawn turning on each frame, 0..1 of the gear's own pace (a cut's first frame: the next one's)."""
        v = [abs(b[key] - a[key]) / tl.gear_step() if a["segment"] == b["segment"] else None for a, b in zip([rows[-1]] + rows[:-1], rows)]
        v[0] = None
        for i in range(len(v) - 1, -1, -1):
            v[i] = (v[i + 1] if i + 1 < len(v) else 0.0) if v[i] is None else min(v[i], 1.2)
        return {id(r): x for r, x in zip(rows, v)}

    gear, shaft = pace_of("spin"), pace_of("spin_s")
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    meshed = lambda r: r["set"] in ("unit", "rig")  # noqa: E731

    def whirr(speed, f0, depth):
        """A whirr whose pitch follows the needle that stands for its speed (0.40: f0)."""
        f = np.maximum(level(speed, 0.10), 0.05) / tl.SLOW * f0
        ph = 2 * np.pi * np.cumsum(f) / SR
        ph *= 2 * np.pi * round(ph[-1] / (2 * np.pi)) / ph[-1]
        return depth * (np.sin(ph) + 0.45 * np.sin(2 * ph + 0.7) + 0.2 * np.sin(3 * ph + 1.9))

    scene += level(lambda r: 1.0 if meshed(r) else 0.0) * whirr(lambda r: r["left"] if meshed(r) else tl.SLOW, 112.0, db(-32.5))
    scene += level(lambda r: 1.0 if meshed(r) else 0.0) * whirr(lambda r: r["right"] if meshed(r) else tl.SLOW, 112.0, db(-33))
    rub = level(lambda r: (0.35 + 0.65 * r["heat"]) * (0.45 if r["set"] == "rig" else 1.0) * min(1.0, (r["left"] - r["right"]) / 0.4) if meshed(r) and r["ring"] != "none" and r["apart"] < 0.5 else 0.0)
    scene += rub * db(-28.5) * (_band_noise(n_samples, 1400, 5200, rng) + 0.5 * _band_noise(n_samples, 300, 900, rng))
    rig = level(lambda r: gear[id(r)] if r["set"] == "rig" else 0.0)
    engine = level(lambda r: gear[id(r)] if r["set"] == "clutch" else 0.0)
    scene += (rig + engine) * db(-31) * (np.sin(2 * np.pi * whole(47) * t_film) + 0.4 * np.sin(2 * np.pi * whole(94) * t_film + 0.5) + 0.7 * _band_noise(n_samples, 40, 240, rng))
    hum = level(lambda r: shaft[id(r)] if r["set"] == "clutch" else 0.0)
    scene += hum * db(-31) * np.sin(2 * np.pi * np.cumsum(60 + 80 * hum) / SR)
    scene += level(lambda r: shaft[id(r)] if r["segment"] == "F4-drag" else 0.0) * db(-28) * _band_noise(n_samples, 500, 2600, rng)
    # what the picture shows on a frame is heard on that frame
    for name, sig, gain, what in [
        ("synced", _click(rng, 1350.0), -15.0, "the needles meet"), ("clash", _grind(rng, 0.62), -13.0, "teeth on teeth: the clash"), ("on_cone", _thump(rng), -15.0, "the brass ring seats on its cone"),
        ("blocked", _click(rng, 900.0), -14.0, "the sleeve stops on the ring's roofs"), ("pressed", _creak(rng, 0.9), -18.0, "the fork pushes harder"), ("unblocked", _slide(rng, 0.45), -17.0, "the sleeve slides through"),
        ("engaged", _thump(rng), -11.5, "the sleeve is home"), ("steel_in", _click(rng, 2300.0), -16.0, "the steel ring is home"), ("stopped", _click(rng, 2700.0), -17.0, "the timer stops"),
        ("lifting", _creak(rng, 0.6), -20.0, "the spring's groan: the plate lifts part way"), ("released", _ring(196.0, 0.8), -17.0, "the spring lets the plate go"), ("feeler_in", _ring(1870.0, 0.4), -23.0, "the feeler blade in the gap"), ("grinding", _grind(rng, 0.8, 21.0), -15.0, "the ring grinds"),
    ]:
        for t, label in _onsets(rows, name):
            if name == "blocked" and label not in ("D1-holdback", "D2-roof"):
                continue
            one_shot(t - 0.02, sig, gain, what, by[label])
    for label, after, sig, gain, what in [
        ("C1-press", 0.30, _slide(rng, 0.8, 900, 6000), -21.0, "the brass ring slides along"), ("C3-blocker", 0.05, _ring(740.0), -20.0, "the brass ring, tapped"), ("D1-holdback", 0.05, _slide(rng, 0.7, 300, 2400), -21.0, "the fork's slide"),
        ("E2-addring", 0.06, _slide(rng, 0.5, 2200, 9000), -22.0, "the steel ring slides on"), ("E2-addring", 0.72, _slide(rng, 0.7, 1500, 8000), -21.0, "the brass ring closes over it"), ("E5-intermediate", 0.05, _ring(1180.0), -21.0, "the steel ring, tapped"),
        ("F3-gap", 1.05, _slide(rng, 0.5, 2500, 9000), -24.0, "the blade's slide"), ("G1-flash1", 0.02, _slide(rng, 0.6, 1400, 5200), -18.0, "a stab of friction"), ("G2-flash2", 0.05, _slide(rng, 0.5, 1500, 8000), -19.0, "the steel ring's slide"),
    ]:
        one_shot(by[label]["t0"] + after, sig, gain, what, by[label])
    last = None
    for a, b, c in zip(rows, rows[1:], rows[2:]):  # (each time the gear's teeth throw the sleeve back)
        if a["segment"] == c["segment"] == "B3-clash" and b["events"]["clash"] and b["travel"] > a["travel"] and c["travel"] < b["travel"] and (last is None or b["t"] - last > 0.12):
            last = b["t"]
            one_shot(last, _knock(rng), -17.0, "thrown back", by["B3-clash"])
    tick, seen = _click(rng, 1900.0), None
    for r in rows:  # (a tooth going by a tooth)
        k = math.floor((r["spin"] - r["spin_s"]) / sim.G.PITCH) if r["segment"] == "B2-gap" else None
        if k is not None and seen is not None and k != seen:
            one_shot(r["t"], tick, -22.0, "a tooth goes by a tooth", by["B2-gap"])
        seen = k
    for s in segs:
        if s["shot"].get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {s['shot']['out']} cut", s)

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    events.append(
        {
            "film_s": round(t_reveal, 3),
            "sound": "signature reveal sting",
            "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"]),
        }
    )

    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(
        kn, 0.002, 0.11
    )
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(BEATS):
        at = bt * beat
        _place(music, at, kick, 1.0)
        _place(music, at + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-30)
    ev(0.0, f"the beat: {BEATS} beats over the film ({60 / beat:.1f} bpm)")
    events.sort(key=lambda e: e["film_s"])
    under = 1.0 - (1.0 - db(SCENE_DUCK_DB)) * speaking
    under_cue = 1.0 - (1.0 - db(UNDER_DB)) * speaking
    hold = _hold(n_samples, 0.004, 0.004)
    return {
        "music": music,
        "amb": amb * db(-30) * under,
        "fx": (scene * under + cue * under_cue) * hold + hits,
    }, events


def build(
    narration_wav: Path,
    out_dir: Path,
    seconds: float,
    sfx_gain_db: float = -4.0,
    target_lufs: float = -15.0,
) -> dict:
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
