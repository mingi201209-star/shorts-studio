"""EP.77. All made here, nothing downloaded: the pump's low whirr and the oil rushing round, an engine that chugs down as it stalls, a clutch's
thump, the one-way clutch's ratchet, the oil's hiss, and the sting on the name. Each one-shot sits on the frame its event flips (torque_timeline.events), and every sound
is ducked under the words (EP.67's rule, measured word by word)."""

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
from benchmarks.torque_converter import torque_sim as sim
from benchmarks.torque_converter import torque_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 144  # (nine rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (9, "torque")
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
    """Two steel plates pressed together with paper between them: one low solid hit."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(52 + 70 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.10) + 0.35 * _band_noise(n, 200, 2400, rng) * _env(n, 0.001, 0.02)


def _ratchet(rng, times=3) -> np.ndarray:
    """Rollers running into their wedge: a few quick clicks, the last one the hardest."""
    out = np.zeros(int((0.055 * times + 0.2) * SR))
    for i in range(times):
        _place(out, 0.055 * i, _click(rng, 1700.0 - 120.0 * i), 0.4 + 0.6 * i / max(times - 1, 1))
    return out


def _scrape(rng, seconds: float) -> np.ndarray:
    """A sledge on a steel bench."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return _band_noise(n, 260, 2200, rng) * np.hanning(n) ** 0.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t))


def _swell(seconds: float, up: bool = True) -> np.ndarray:
    """A low tone that climbs (or falls) with a bar."""
    n = int(seconds * SR)
    u = np.linspace(0, 1, n) if up else np.linspace(1, 0, n)
    ph = 2 * np.pi * np.cumsum(82 + 60 * u) / SR
    return (np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.hanning(n) ** 0.7


def _sizzle(rng, seconds: float) -> np.ndarray:
    """Oil getting hot: a fine crackle over a faint hiss."""
    n = int(seconds * SR)
    out = 0.25 * _band_noise(n, 3000, 11000, rng) * np.hanning(n)
    for at in np.sort(rng.random(int(38 * seconds))) * (seconds - 0.03):
        m = int(0.012 * SR)
        _place(out, at, _band_noise(m, 2500, 12000, rng) * _env(m, 0.0003, 0.002), 0.4 + 0.6 * rng.random())
    return out


def _rush(rng, seconds: float, lo: float = 700.0, hi: float = 5200.0) -> np.ndarray:
    """Oil through a gap: it swells and falls away."""
    n = int(seconds * SR)
    return _band_noise(n, lo, hi, rng) * np.hanning(n) ** 0.6


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


CUES = {  # shot: what is heard in it (docs/episodes/ep77-plan.md prints this table)
    "A1-hook": "the pump's low whirr and the oil's rush, already up on frame 0", "A2-donut": "a low swell that climbs with the output bar", "A3-oil": "the oil's rush, close", "B1-clutch": "the plates' thump",
    "B3-stall": "an engine chugging down to nothing", "C1a-1905": "a steady rush of water", "C2-vanes": "a sledge scraping out", "C5-turbine": "a second whirr joining the first", "E1-thirdwheel": "a sledge sliding in",
    "E2-oneway": "the ratchet's three clicks", "E3-redirect": "a stronger swirl", "E5-add": "the swell again, with the bar", "F1-backside": "a duller swirl", "F2-85": "the rollers' click as they let go", "F3-multend": "the swell falling",
    "F4-slip": "two tones a twentieth apart, beating", "F5-heat": "a soft sizzle", "G1-lockup": "the plate's thump", "G2-noslip": "the two tones meeting in one", "G3-4pct": "a small tick", "G4-1949": "the plate's thump again", "H1-stop": "the engine chugging down",
    "H2-13": "the plate letting go: a clack", "I2-stator": "the swirl", "I3-clutch": "the thump", "I4-reveal": "the name's sting", "I5-loop": "the opening's whirr, running on over frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7777)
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

    amb += 0.45 * _band_noise(n_samples, 60, 420, rng) + 0.18 * _band_noise(n_samples, 900, 3800, rng)  # the open yard
    by = {s["label"]: s for s in segs}

    def pace_of(key):
        """How fast a wheel is drawn turning on each frame, 0..1 of the pump's own pace (a cut's first frame: the next one's)."""
        v = [abs(b[key] - a[key]) / tl.pump_step() if a["segment"] == b["segment"] else None for a, b in zip([rows[-1]] + rows[:-1], rows)]
        v[0] = None
        for i in range(len(v) - 1, -1, -1):
            v[i] = (v[i + 1] if i + 1 < len(v) else 0.0) if v[i] is None else min(v[i], 1.2)
        return {id(r): x for r, x in zip(rows, v)}

    pump, turbine, engine = pace_of("spin"), pace_of("spin_t"), pace_of("spin_d")
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    tone = lambda f: np.sin(2 * np.pi * whole(f) * t_film) + 0.5 * np.sin(2 * np.pi * whole(2 * f) * t_film + 0.7) + 0.25 * np.sin(2 * np.pi * whole(3 * f) * t_film + 1.9)  # noqa: E731
    drive = lambda r: r["set"] == "drive"  # noqa: E731
    scene += level(lambda r: 0.0 if drive(r) else pump[id(r)]) * db(-32) * tone(118.0)
    scene += level(lambda r: 0.0 if drive(r) or r["plate"] > 0.5 else turbine[id(r)]) * db(-34) * tone(118.0 * sim.RPM_OUT / sim.RPM_IN)  # (locked, there is one tone only)
    rush = level(lambda r: 0.0 if drive(r) or not r["flows"] else (0.35 if r["plate"] > 0.5 else 1.0))
    scene += rush * db(-29) * _band_noise(n_samples, 240, 2100, rng)
    motor = level(lambda r: engine[id(r)] if drive(r) else pump[id(r)] if r["segment"] in ("H1-stop", "H2-13") else 0.0)
    chug = 2 * np.pi * np.cumsum(4.0 + 9.0 * motor) / SR  # (the slower it turns, the further apart its beats)
    scene += np.minimum(motor * 3.0, 1.0) * db(-30.5) * (np.sin(2 * np.pi * 39 * t_film) + 0.5 * np.sin(2 * np.pi * 78 * t_film + 0.5) + 0.6 * _band_noise(n_samples, 50, 300, rng)) * (0.35 + 0.65 * (0.5 + 0.5 * np.cos(chug)) ** 2)
    # what the picture shows on a frame is heard on that frame
    for name, to, sig, gain, what in [
        ("clamped", True, _thump(rng), -13.0, "the plate clutch closes"), ("removed", True, _scrape(rng, 0.8), -20.0, "the guide vanes slide out"), ("third_in", True, _scrape(rng, 0.7), -20.0, "the third wheel slides in"),
        ("wedged", True, _ratchet(rng), -16.0, "the rollers wedge"), ("redirected", True, _rush(rng, 0.8, 300, 2600), -18.0, "the oil strikes the blades"), ("growing", True, _swell(1.1), -17.0, "the output bar grows"),
        ("wedged", False, _click(rng, 1250.0), -17.0, "the rollers let go"), ("flat", True, _swell(0.6, up=False), -19.0, "the output bar falls back"), ("hot", True, _sizzle(rng, 1.0), -19.0, "the oil warms"),
        ("locked", True, _thump(rng), -12.0, "the lock-up clutch closes"), ("locked", False, _click(rng, 820.0), -14.0, "the lock-up clutch lets go"), ("saved", True, _click(rng, 2100.0), -22.0, "the fuel bar steps down"),
    ]:
        for t, label in _onsets(rows, name, to):
            one_shot(t - 0.02, sig, gain, what, by[label])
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
