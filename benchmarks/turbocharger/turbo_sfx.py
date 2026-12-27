"""EP.76. All made here, nothing downloaded: the wheels' whistle and the gas rushing through them, an engine turning over, a valve's click,
the oil's sizzle, and the sting on the name. Each one-shot sits on the frame its event flips (turbo_timeline.events), and every sound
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
from benchmarks.turbocharger import turbo_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 152
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (7, "turbocharger")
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


def _whoof(rng) -> np.ndarray:
    """Fuel catching in a closed cylinder: a soft low thump with air round it."""
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(46 + 60 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.14) + 0.5 * _band_noise(n, 90, 900, rng) * _env(n, 0.01, 0.12)


def _pings(rng, seconds: float) -> np.ndarray:
    """Knock: hard, quick, metallic taps, unevenly spaced."""
    n = int(seconds * SR)
    out = np.zeros(n)
    at = 0.0
    while at < seconds - 0.12:
        m = int(0.10 * SR)
        t = np.arange(m) / SR
        f = 3100 + 900 * rng.random()
        tap = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 1.6 * f * t)) * np.exp(-t / 0.010) + 0.4 * _band_noise(m, 2000, 8000, rng) * _env(m, 0.0004, 0.004)
        _place(out, at, tap, 0.7 + 0.3 * rng.random())
        at += 0.085 + 0.05 * rng.random()
    return out


def _sizzle(rng, seconds: float) -> np.ndarray:
    """Oil baking on a hot shaft: a fine crackle over a faint hiss."""
    n = int(seconds * SR)
    out = 0.25 * _band_noise(n, 3000, 11000, rng) * np.hanning(n)
    for at in np.sort(rng.random(int(38 * seconds))) * (seconds - 0.03):
        m = int(0.012 * SR)
        _place(out, at, _band_noise(m, 2500, 12000, rng) * _env(m, 0.0003, 0.002), 0.4 + 0.6 * rng.random())
    return out


def _rush(rng, seconds: float, lo: float = 700.0, hi: float = 5200.0) -> np.ndarray:
    """Gas through a gap: it swells and falls away."""
    n = int(seconds * SR)
    return _band_noise(n, lo, hi, rng) * np.hanning(n) ** 0.6


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] and not a["events"][name]]


ENGINE = {"A2-engine", "B1-burn", "B2-need", "B3-atmosphere", "B4-empty", "C1-waste", "C7-more", "E2-knock", "E9-spray", "F4-thin"}
SLICE = {"D4-outer", "D5-inner", "D6-bearing", "G2-floats"}
COOLER = {"F3-degrees", "F5-fins", "F6-good", "F7-cooler", "G4-cools"}
CUES = {  # shot: what is heard in it (docs/episodes/ep76-plan.md prints this table)
    "A1-hook": "the wheels' whistle and the gas, already up on frame 0", "A2-engine": "a slow engine turning over", "B1-burn": "the fuel catching: a soft thump", "B2-need": "the inlet valve's click, a breath of air",
    "B4-empty": "the breath running out", "C1-waste": "exhaust rushing out", "C2-spins": "the whistle comes in with the gas", "C7-more": "a full breath rushing in", "D7-coke": "the whistle running down, oil sizzling",
    "D8-coolant": "a low trickle", "E2-knock": "hard metallic taps", "E3-pressure": "the rod's click as it starts down", "E4-flap": "the flap's click and gas let out", "E7-gate": "gas by the open flap", "E9-spray": "a fine spray", "F1-heats": "air squeezed: a rising rush",
    "F4-thin": "the taps again", "F5-fins": "air through the fins", "G3-limits": "the flap's click", "G5-reveal": "the name's sting", "G6-loop": "the opening's whistle, running on over frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7676)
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
    run = np.array([1.0] * len(rows))
    for i, r in enumerate(rows):
        if r["segment"] == "D7-coke":  # the shaft runs down as the engine is shut off
            run[i] = max(0.0, 1.0 - (r["u"] * next(s["t1"] - s["t0"] for s in segs if s["label"] == "D7-coke")) / 0.5)
        elif r["segment"] in ("D8-coolant", "D9-shield"):  # (and the engine is still off)
            run[i] = 0.0
    by_frame = {id(r): run[i] for i, r in enumerate(rows)}
    spin = level(lambda r: 0.0 if r["segment"] in ENGINE | COOLER else (0.45 if r["segment"] in SLICE else 1.0) * by_frame[id(r)])
    # the whistle: a whole number of turns over the film, so that its phase meets itself at the loop
    f0 = round(2350 * film_s) / film_s
    wob = 1.6 * np.sin(2 * np.pi * round(0.7 * film_s) / film_s * t_film)
    whistle = np.sin(2 * np.pi * f0 * t_film + wob) + 0.45 * np.sin(2 * np.pi * 2 * f0 * t_film + 1.7 * wob) + 0.55 * _band_noise(n_samples, 2000, 2800, rng)
    scene += spin * db(-37) * whistle
    gas = level(lambda r: 0.0 if r["segment"] in ENGINE | COOLER | SLICE else 1.0 if r["flows"] else 0.4)
    scene += gas * db(-30) * _band_noise(n_samples, 350, 4200, rng)
    motor = level(lambda r: r["segment"] in ENGINE)
    fire = round(13.0 * film_s) / film_s
    scene += motor * db(-25) * (np.sin(2 * np.pi * 39 * t_film) + 0.5 * np.sin(2 * np.pi * 78 * t_film + 0.5) + 0.6 * _band_noise(n_samples, 50, 300, rng)) * (0.45 + 0.55 * (0.5 + 0.5 * np.cos(2 * np.pi * fire * t_film)) ** 2)
    cool = level(lambda r: r["segment"] in COOLER)
    scene += cool * db(-30) * _band_noise(n_samples, 500, 3200, rng)
    by = {s["label"]: s for s in segs}
    # what the picture shows on a frame is heard on that frame
    for name, sig, gain, what in [
        ("burning", _whoof(rng), -14.0, "the fuel catches"), ("inlet_open", _click(rng, 1300.0), -19.0, "the inlet valve opens"), ("packed", _rush(rng, 0.7), -20.0, "a full charge of air"),
        ("baked", _sizzle(rng, 1.0), -19.0, "the oil bakes"), ("open", _click(rng, 900.0), -16.0, "the flap leaves its seat"), ("heated", _rush(rng, 0.6, 500, 3000), -22.0, "the air is squeezed"),
        ("sprayed", _rush(rng, 1.1, 3500, 11000), -21.0, "water and alcohol sprayed in"), ("through", _rush(rng, 0.8, 900, 5000), -22.0, "air through the core"),
        ("pressed", _click(rng, 1900.0), -23.0, "the actuator's rod starts down"),
    ]:
        for t, label in _onsets(rows, name):
            one_shot(t - 0.02, sig, gain, what, by[label])
            if name == "open":
                one_shot(t + 0.04, _rush(rng, 0.8, 300, 3600), gain - 5.0, "exhaust let past the turbine", by[label])
    for t, label in _onsets(rows, "knocking"):
        one_shot(t, _pings(rng, max(0.4, by[label]["t1"] - t - 0.05)), -18.0, "knock", by[label])
    s = by["C1-waste"]
    one_shot(s["t0"] + 0.05, _rush(rng, 1.4, 200, 2600), -20.0, "exhaust leaving the cylinder", s)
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
    music *= db(-27)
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
