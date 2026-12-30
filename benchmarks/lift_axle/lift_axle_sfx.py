"""EP.82. All made here, nothing downloaded: a diesel's cruise and tyres on asphalt, compressed air let out and let in, a beam that creaks on its
bolt and tyres that land, a gauge's ticks, and the sting on the name. Each one-shot sits on the frame its event flips (lift_axle_timeline.events),
and every sound is ducked under the words (EP.67's rule, measured word by word).

The film's own sound is a "pshh-clunk": the air springs' hiss, then the tyres on the road (B2, E1). Going up it is a rising hiss and a creak; the
last shot's hiss runs on over frame 0, so that the sound has no cut where the picture has none."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _whoosh
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.lift_axle import lift_axle_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 112  # (seven rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (10, "lift")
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


def _tick(rng, f: float = 1900.0) -> np.ndarray:
    """A gauge's needle or a counter's lamp: one small dry tick."""
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t / d) for k, a, d, p in ((1.0, 1.0, 0.018, 0.0), (1.83, 0.5, 0.012, 1.0), (2.71, 0.35, 0.007, 2.0)))
    return 0.5 * ring + 0.7 * _band_noise(n, 1200, 7000, rng) * _env(n, 0.0005, 0.005)


def _pshh(rng, seconds: float = 0.9, open_: float = 0.02, fall: float = 0.30) -> np.ndarray:
    """Air let out of a spring through its silencer: it opens at once and runs down, its pitch with it."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    high, low = _band_noise(n, 2600, 9500, rng), _band_noise(n, 500, 2600, rng)
    return (high * np.exp(-t / fall) + 0.55 * low * np.exp(-t / (1.5 * fall))) * np.minimum(t / open_, 1.0) * np.minimum((seconds - t) / 0.05, 1.0)


def _inrush(rng, seconds: float = 0.9) -> np.ndarray:
    """Air let into a spring: a hiss that climbs as the rubber fills and stops short."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    return (_band_noise(n, 900, 4200, rng) * (1 - 0.6 * u) + _band_noise(n, 3200, 9800, rng) * (0.25 + 0.75 * u)) * np.minimum(u / 0.10, 1.0) * np.minimum((1 - u) / 0.06, 1.0)


def _thump(rng, size: float = 1.0) -> np.ndarray:
    """A pair of tyres set down on the road: a low soft hit, the beam's iron in it."""
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    iron = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((212.0, 0.30, 0.07), (331.0, 0.18, 0.05)))
    return size * (np.sin(2 * np.pi * np.cumsum(46 + 70 * np.exp(-t / 0.035)) / SR) * np.exp(-t / 0.12) + iron) + 0.35 * _band_noise(n, 150, 1700, rng) * _env(n, 0.002, 0.03)


def _creak(rng, seconds: float) -> np.ndarray:
    """A loaded beam turning on its bolt: a slow stick and slip that climbs."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(58 + 80 * u) / SR
    return (np.maximum(0, np.sin(ph)) ** 6 * _band_noise(n, 260, 2300, rng) * 2 + 0.3 * np.sin(ph)) * np.hanning(n) ** 0.7


def _ping(f: float, seconds: float = 0.7) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in ((1.0, 1.0, 0.20), (2.76, 0.45, 0.11), (5.40, 0.22, 0.06))) * np.minimum(t / 0.001, 1.0)


def _pop(rng, f: float = 420.0) -> np.ndarray:
    """Something light set down."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * np.exp(-t / 0.012))) / SR) * np.exp(-t / 0.030) + 0.25 * _band_noise(n, 900, 5000, rng) * _env(n, 0.0005, 0.006)


def _scuff(rng, seconds: float) -> np.ndarray:
    """Rubber dragged over stone."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return _band_noise(n, 500, 3800, rng) * (0.65 + 0.35 * np.sin(2 * np.pi * 19 * t + 1.5 * np.sin(2 * np.pi * 3.1 * t))) * np.hanning(n) ** 0.6


def _blip(f: float = 620.0) -> np.ndarray:
    """Over the limit: two short tones."""
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    on = ((t % 0.17) < 0.10) * np.minimum((t % 0.17) / 0.004, 1.0) * np.minimum(np.maximum(0.10 - (t % 0.17), 0.0) / 0.01, 1.0)
    return on * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t))


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


CUES = {  # shot: what is heard in it (docs/episodes/ep82-plan.md prints this table)
    "A1-hook": "a diesel's cruise, tyres humming on asphalt, the last of an air hiss", "A2-dive": "the road falling away, a whoosh into the cutaway", "B1-drop": "air under pressure, a dry metallic tick", "B2-loaded": "the pshh-clunk: air let go, the tyres land",
    "B3-share": "the weight's thud, the gauge ticking up", "C1-13500": "ticks that climb and land on 13,500", "C2-rav4": "four light pops, one a car", "D1-limit": "the bar's ticks, a low tone", "D2-20000": "a clack at the cap line", "D3-bridge": "a ping as the span is measured", "D4-spacing": "a tick for the fourth axle, a ping as the span grows",
    "E1-drops": "the pshh-clunk again", "E2-spread": "a tick as the load spreads", "E3-span": "a rising ping as the span grows", "F1-empty": "a hollow tone as the load goes", "F2-drag": "the road again, one tyre's whirr on top", "F3-wear": "the fuel's ticks going down, rubber on stone", "G1-bigtire": "a rubber groan as the tyre swells",
    "G2-notire": "one flat tick: nothing has moved", "G3-takeoff": "an alarm's blip over the line, a thump as the axle is back", "H1-airlift": "the valve's knock, air both ways", "H2-vent": "the long pshh of the ride spring", "H3-ridestamp": "a ping with the name", "H4-fill": "the rising hiss of the lift spring", "H5-liftstamp": "a ping with the name",
    "I1-pivot": "the beam's creak on its bolt", "I2-rise": "the hiss under it, a tick as the gap is complete", "I3-clear": "a chime", "J1-name": "the signature sting on the name", "J2-why": "the cruise again", "J3-loaded": "the same road, heavier", "J4-loop": "the rising hiss and the creak, running on over frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(8282)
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
        _place(ride, at, sig[: max(0, n_samples - int(at * SR))], g)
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

    amb += 0.45 * _band_noise(n_samples, 60, 420, rng) + 0.18 * _band_noise(n_samples, 900, 3800, rng)  # the place's own air
    by = {s["label"]: s for s in segs}
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    road = level(lambda r: 1.0 if r["set"] == "road" else 0.0, 0.10)
    heavy = level(lambda r: 1.0 if r["segment"] == "J3-loaded" else 0.0, 0.10)
    fire = whole(41.0)  # a big six idling along at a steady 15 mph
    knock = np.maximum(0, np.sin(2 * np.pi * fire * t_film)) ** 5
    scene += road * db(-27.5) * (np.sin(2 * np.pi * fire * t_film) + 0.6 * np.sin(2 * np.pi * whole(82) * t_film + 0.6) + 0.35 * np.sin(2 * np.pi * whole(123) * t_film + 1.4) + 0.8 * knock * _band_noise(n_samples, 200, 1500, rng))
    scene += road * db(-29.5) * (_band_noise(n_samples, 250, 1300, rng) + 0.45 * np.sin(2 * np.pi * whole(186) * t_film))
    scene += heavy * db(-28) * _band_noise(n_samples, 35, 170, rng)
    scene += level(lambda r: r["drag"], 0.10) * db(-27) * _band_noise(n_samples, 700, 2900, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * whole(12.3) * t_film))  # the idle pair's own whirr
    air = level(lambda r: max(r["fill"], r["vent"]) if r["segment"] in ("H1-airlift", "H2-vent", "H4-fill") else 0.10 if r["segment"] == "B1-drop" else 0.0)
    scene += air * db(-26) * (_band_noise(n_samples, 1800, 7200, rng) + 0.4 * _band_noise(n_samples, 500, 1500, rng))
    rise = level(lambda r: 1.0 if r["segment"] == "I2-rise" and r["events"]["gap"] and not r["events"]["raised"] else 0.0)
    scene += rise * db(-27) * _band_noise(n_samples, 1200, 5200, rng)
    # what the picture shows on a frame is heard on that frame
    for name, to, sig, gain, what in [
        ("loaded", True, _knock(rng), -15.0, "the load comes on"), ("drop", True, _pshh(rng), -13.5, "pshh: the lift springs let go"), ("down", True, _thump(rng), -9.5, "clunk: the tyres are on the road"), ("load_on_axle", True, _thump(rng, 0.8), -14.0, "the extra axle takes its share"),
        ("full", True, _tick(rng, 1350.0), -13.5, "the needle stops on 13,500"), ("filling", True, _tick(rng, 900.0), -18.0, "the bar passes half"), ("at_cap", True, _ping(392.0, 0.5), -14.0, "the bar stops at the cap line"), ("four_axles", True, _tick(rng, 1700.0), -15.0, "the fourth axle counts"),
        ("longer", True, _ping(784.0), -19.0, "the span has grown"), ("extended", True, _ping(784.0), -19.0, "the span the extra axle adds"), ("spread", True, _tick(rng, 1100.0), -15.0, "the load is on more wheels"), ("loaded", False, _ping(146.8, 0.8), -17.0, "the load is gone: a hollow tone"), ("burning", True, _tick(rng, 1500.0), -17.0, "the fuel going down"),
        ("worn", True, _scuff(rng, 0.7), -19.0, "rubber on stone"), ("swollen", True, _creak(rng, 0.8), -18.0, "the tyre swells"), ("over", True, _blip(), -17.0, "over the line"), ("off", False, _thump(rng, 0.7), -13.0, "the axle is back"),
        ("shifted", True, _knock(rng, 240.0), -12.5, "the valve's spool knocks over"), ("ride_p", True, _pshh(rng, 1.0, 0.03, 0.38), -13.0, "pshh: the ride spring empties"), ("lift_p", True, _inrush(rng, 0.7), -17.0, "the lift spring fills"),
    ]:
        for t, label in _onsets(rows, name, to):
            if label in ("J4-loop", "G3-takeoff") and name in ("ride_p", "lift_p", "shifted", "drop") or (name in ("ride_p", "lift_p", "shifted") and label in ("B2-loaded", "E1-drops")) or (name == "down" and not to) or (name in ("drop", "down") and label == "D4-spacing"):
                continue  # (those shots have the sound of the whole move; the small truck's axle has the counter's tick)
            one_shot(t - 0.02, sig, gain, what, by[label])
    for label, after, sig, gain, what in [
        ("A2-dive", 0.02, _whoosh(0.60, rng, 300, 5200), -21.0, "a whoosh into the cutaway"), ("B1-drop", 0.10, _tick(rng, 2300.0), -19.0, "a dry tick"), ("D1-limit", 0.05, _ping(98.0, 0.9), -17.0, "a low tone under the bar"), ("D3-bridge", 0.10, _ping(587.0), -19.0, "the span is measured"),
        ("G2-notire", 0.06, _tick(rng, 700.0), -16.0, "a flat tick: the bar has not moved"), ("H3-ridestamp", 0.03, _ping(659.0), -17.0, "a ping with the name"), ("H5-liftstamp", 0.03, _ping(880.0), -17.0, "a ping with the name"), ("I1-pivot", 0.30, _creak(rng, 1.1), -15.0, "the beam creaks on its bolt"),
        ("I3-clear", 0.04, _ping(1046.0), -18.0, "a chime: 8.5 inches"),
    ]:
        one_shot(by[label]["t0"] + after, sig, gain, what, by[label])
    # numbers that climb are heard climbing
    for label, key, step, f0, f1 in (("B3-share", "gauge", 900.0, 1100.0, 1500.0), ("C1-13500", "gauge", 900.0, 1500.0, 2300.0), ("D1-limit", "bar", 0.08, 800.0, 1200.0), ("F3-wear", "fuel", 0.12, 1500.0, 1000.0)):
        own, last = [r for r in rows if r["segment"] == label], None
        for r in own:
            k = math.floor(r[key] / step)
            if last is not None and k != last:
                one_shot(r["t"], _tick(rng, f0 + (f1 - f0) * (r["t"] - own[0]["t"]) / max(own[-1]["t"] - own[0]["t"], 1e-6)), -25.0, f"a tick of the {key}", by[label])
            last = k
    seen = 0
    for r in rows:  # (a car is on the scale)
        if r["segment"] == "C2-rav4" and math.floor(r["cars"] + 1e-6) > seen:
            seen = math.floor(r["cars"] + 1e-6)
            one_shot(r["t"], _pop(rng, 330.0 * 2 ** (seen / 12)), -13.0, f"car {seen} is on the scale", by["C2-rav4"])
    for s in segs:
        if s["shot"].get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {s['shot']['out']} cut", s)
    # the last hiss: the lift springs fill as the axle goes up, and the end of it runs on over frame 0
    up = next(r["t"] for r in rows if r["segment"] == tl.LOOP and r["events"]["gap"])
    long = film_s - up + 0.85
    sig = _inrush(rng, long) * db(-19.5)
    fold = np.zeros(n_samples)
    at = (int(up * SR) + np.arange(len(sig))) % n_samples
    np.add.at(fold, at, sig)
    scene += fold
    ev(up, "the rising hiss of the lift springs, which runs on over frame 0", by[tl.LOOP])
    one_shot(up + 0.15, _creak(rng, 1.0), -17.0, "the beam creaks back up", by[tl.LOOP])

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    ev(t_reveal, "signature reveal sting", next(s for s in segs if s["t0"] <= t_reveal < s["t1"]))

    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(kn, 0.002, 0.11)
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(BEATS):
        _place(music, bt * beat, kick, 1.0)
        _place(music, bt * beat + beat / 2, hat, 0.22)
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
    return {"music": music, "amb": amb * db(-30) * under, "fx": (scene * under + cue * under_cue) * hold + hits}, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -4.0, target_lufs: float = -15.0) -> dict:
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
    m = int(0.05 * SR)
    head = 20 * math.log10(np.sqrt(np.mean(mix[:m] ** 2)) + 1e-9)
    tail = 20 * math.log10(np.sqrt(np.mean(mix[-m:] ** 2)) + 1e-9)
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "worst_line": worst_line, "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp, "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2),
            "loop_level_jump_db": round(head - tail, 1), "word_margins": word_margins(narr, db(sfx_gain_db) * fx)}


if __name__ == "__main__":
    import sys

    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
