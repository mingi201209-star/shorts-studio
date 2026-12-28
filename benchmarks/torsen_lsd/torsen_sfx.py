"""EP.78. All made here, nothing downloaded: gears that hum, a tyre that hisses on ice, bars that grow, a collar that slams, plates that rub, rubber that scrubs,
a brake that bites, and the sting on the name. Each one-shot sits on the frame its event flips (torsen_timeline.events), and every sound is ducked under the
words (EP.67's rule, measured word by word)."""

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
from benchmarks.torsen_lsd import torsen_sim as sim
from benchmarks.torsen_lsd import torsen_timeline as tl
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96  # (six rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (9, "torsen")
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


def _clack(rng, heavy: float = 0.0) -> np.ndarray:
    """Dogs slamming home: steel on steel over a low blow; the locker's second time is the heavier one."""
    n = int((0.45 + 0.15 * heavy) * SR)
    t = np.arange(n) / SR
    low = np.sin(2 * np.pi * np.cumsum(48 - 8 * heavy + 80 * np.exp(-t / 0.025)) / SR) * np.exp(-t / (0.09 + 0.05 * heavy))
    ring = sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for f, a, d, p in ((610.0, 0.35, 0.06, 0.0), (1330.0, 0.25, 0.035, 1.0), (2750.0, 0.15, 0.018, 2.0)))
    return (1.0 + 0.4 * heavy) * low + ring + 0.5 * _band_noise(n, 600, 5000, rng) * _env(n, 0.0005, 0.010)


def _clinks(rng, times: int = 4) -> np.ndarray:
    """Thin plates laid on one another."""
    out = np.zeros(int((0.09 * times + 0.2) * SR))
    for i in range(times):
        _place(out, 0.09 * i, _click(rng, 2500.0 - 170.0 * i), 0.6 + 0.4 * i / max(times - 1, 1))
    return out


def _rub(rng, seconds: float, lo: float = 500.0, hi: float = 3600.0) -> np.ndarray:
    """Dry friction: a rough hiss that catches and slips."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return _band_noise(n, lo, hi, rng) * np.hanning(n) ** 0.5 * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t + 2.0 * np.sin(2 * np.pi * 3.1 * t)))


def _crackle(rng, seconds: float) -> np.ndarray:
    """Crumbs coming off a dry lining."""
    out = 0.5 * _rub(rng, seconds)
    for at in np.sort(rng.random(int(30 * seconds))) * (seconds - 0.03):
        m = int(0.012 * SR)
        _place(out, at, _band_noise(m, 1800, 9000, rng) * _env(m, 0.0003, 0.002), 0.4 + 0.6 * rng.random())
    return out


def _stutter(rng, seconds: float) -> np.ndarray:
    """A sensor's signal breaking up: a small dull buzz with holes in it."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    gate = np.repeat(rng.random(int(seconds * 22) + 1) > 0.4, int(SR / 22) + 1)[:n].astype(float)
    k = np.hanning(int(0.006 * SR))
    gate = np.convolve(gate, k / k.sum(), "same")
    return np.tanh(2.5 * np.sin(2 * np.pi * 172 * t)) * gate * np.hanning(n) ** 0.3


def _creak(rng, seconds: float) -> np.ndarray:
    """Steel pressed on steel: a slow, rising groan of small slips."""
    n = int(seconds * SR)
    u = np.linspace(0, 1, n)
    ph = np.cumsum(26 + 34 * u) / SR
    ticks = np.exp(-((ph % 1.0) / 0.10))
    body = np.sin(2 * np.pi * 310 * u * seconds) + 0.6 * np.sin(2 * np.pi * 545 * u * seconds + 0.8)
    return (body + 0.5 * _band_noise(n, 300, 2200, rng)) * ticks * np.hanning(n) ** 0.6


def _swell(seconds: float, up: bool = True) -> np.ndarray:
    """A low tone that climbs (or falls) with a bar."""
    n = int(seconds * SR)
    u = np.linspace(0, 1, n) if up else np.linspace(1, 0, n)
    ph = 2 * np.pi * np.cumsum(82 + 60 * u) / SR
    return (np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.hanning(n) ** 0.7


def _squeal(rng, seconds: float) -> np.ndarray:
    """A tyre dragged sideways: a wavering note in a band of rough noise. The same one both times."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(640 + 40 * np.sin(2 * np.pi * 5.3 * t) + 25 * np.sin(2 * np.pi * 13.7 * t)) / SR
    return (0.6 * np.sin(ph) + 0.35 * np.sin(2 * ph + 0.4) + 0.2 * np.sin(3 * ph) + 0.7 * _band_noise(n, 500, 3000, rng)) * np.minimum(np.minimum(t / 0.10, (seconds - t) / 0.15), 1.0).clip(0)


def _bite(rng) -> np.ndarray:
    """Pads closing on a disc: a dull knock, then a hiss that dies with the wheel."""
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    return 0.8 * np.sin(2 * np.pi * 92 * t) * np.exp(-t / 0.04) + 0.5 * _band_noise(n, 1500, 7000, rng) * _env(n, 0.01, 0.16)


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


CUES = {  # shot: what is heard in it (docs/episodes/ep78-plan.md prints this table)
    "A1-hook": "the gears' low hum and the tyre's hiss on the ice, already up on frame 0", "A2-wheels": "a low swell that climbs with the long bar", "B1-open": "a small tick as one column parts into two",
    "B2-ice": "the swell falling with both bars", "B3-cap": "the bracket's snap", "C1-lock": "the dogs' touch, then the collar's clack", "C2-scrub": "a tyre's squeal, on the word", "D1-stack": "four plates laid on one another, then their rubbing",
    "D3-wear": "a dry crackle", "D4-preload": "the spring's creak, then the sensor's broken buzz", "E1-swap": "the plates sliding off, the gears' click home", "E3-wedge": "steel pressed on steel", "E4-proportion": "the creak again, stronger, with the bar",
    "E5-four": "the swell with the bar", "F1-ratio": "the bar's lock tick", "F2-compare": "the swell with the tall column", "G2-zero": "a clunk as the wheel leaves the ice, the swell falling to nothing", "H1-brake": "the pads' bite, the tyre's whir dying",
    "H2-load": "the creak of the gears taking the load", "H3-planted": "the swell with the long bar", "I1-opens": "the tyre's hiss coming back", "I2-locker": "the collar's clack, heavier", "I3-infinite": "the swell, short", "I4-scrub": "the same squeal as in C2",
    "I5-payoff": "the name's sting, then the opening's hum running on over frame 0",
}


NOT_IN = {"growing": ("H2-load",), "full": ("A2-wheels", "E5-four", "H3-planted"), "opened": ("G2-zero",)}  # (an event's number passes its mark there too, for another reason or under a sound of its own)
PACE = {"side": lambda: tl.step(tl.TURNS_ICE - tl.TURNS_DRY) / 2, "ice": lambda: tl.step(tl.TURNS_ICE), "slip": lambda: tl.SLIP}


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
        """How fast something is drawn turning on each frame, 0..1 of its own full pace (a cut's first frame: the next one's)."""
        v = [abs(b[key] - a[key]) / PACE[key]() if a["segment"] == b["segment"] else None for a, b in zip([rows[-1]] + rows[:-1], rows)]
        v[0] = None
        for i in range(len(v) - 1, -1, -1):
            v[i] = (v[i + 1] if i + 1 < len(v) else 0.0) if v[i] is None else min(v[i], 1.2)
        return {id(r): x for r, x in zip(rows, v)}

    gears, ice, plates = pace_of("side"), pace_of("ice"), pace_of("slip")
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    tone = lambda f: np.sin(2 * np.pi * whole(f) * t_film) + 0.5 * np.sin(2 * np.pi * whole(2 * f) * t_film + 0.7) + 0.25 * np.sin(2 * np.pi * whole(3 * f) * t_film + 1.9)  # noqa: E731
    meshing = lambda r: gears[id(r)] if r["set"] in ("unit", "open") else 0.0  # noqa: E731
    slides = lambda r: ice[id(r)] * (0.0 if r["set"] not in ("unit", "axle") else 0.45 if r["lift"] > 0.5 else 1.0 if r["set"] == "axle" or r["segment"] in ("A1-hook", "A3-bars", tl.LOOP) else 0.3)  # noqa: E731  (off the ice there is only its whir)
    scene += level(meshing) * db(-32) * tone(124.0)
    scene += level(slides) * db(-30) * _band_noise(n_samples, 900, 4200, rng)
    scene += level(slides) * db(-34) * tone(73.0)
    scene += level(lambda r: plates[id(r)]) * db(-33) * _band_noise(n_samples, 400, 2600, rng)
    # what the picture shows on a frame is heard on that frame
    for name, to, sig, gain, what in [
        ("growing", True, _swell(0.8), -17.0, "the long bar grows"), ("split", True, _click(rng, 1250.0), -19.0, "one column parts into two"), ("shrunk", True, _swell(0.7, up=False), -18.0, "both bars fall"), ("capped", True, _click(rng, 900.0), -15.0, "the bracket snaps on"),
        ("dogs", True, _click(rng, 760.0), -18.0, "the dogs touch"), ("scrubbing", True, _squeal(rng, 0.85), -21.0, "the outer tyre scrubs"), ("stacked", True, _clinks(rng), -19.0, "the plates close up"), ("worn", True, _crackle(rng, 0.8), -20.0, "the lining crumbles"),
        ("pressed", True, _creak(rng, 0.5), -20.0, "the spring is pressed"), ("spoiled", True, _stutter(rng, 0.6), -23.0, "the sensor's signal breaks up"), ("swapped", True, _rub(rng, 0.6), -21.0, "the plates slide off"), ("seated", True, _click(rng, 1050.0), -16.0, "the gears land on their seats"),
        ("wedged", True, _creak(rng, 0.7), -18.0, "the gears press on the housing"), ("full", True, _click(rng, 1500.0), -18.0, "the bar locks at four"), ("taller", True, _swell(0.7), -18.0, "the tall column is up"), ("lifted", True, _clack(rng), -20.0, "the wheel leaves the ice"),
        ("zero", True, _swell(0.6, up=False), -18.0, "both bars fall to nothing"), ("biting", True, _bite(rng), -15.0, "the pads bite"), ("opened", True, _band_noise(int(0.8 * SR), 900, 4200, rng) * np.hanning(int(0.8 * SR)), -21.0, "the ice wheel runs away"),
    ]:
        for t, label in _onsets(rows, name, to):
            if label in CUES and label not in NOT_IN.get(name, ()):
                one_shot(t - 0.02, sig, gain, what, by[label])
    for t, label in _onsets(rows, "locked"):
        heavy = label == "I2-locker"
        one_shot(t - 0.02, _clack(rng, float(heavy)), -10.0 if heavy else -12.0, "the collar goes home" + (", heavier" if heavy else ""), by[label])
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
