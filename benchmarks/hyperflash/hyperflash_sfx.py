"""EP.80. All made here, nothing downloaded: the relay's click as the lamps come on and its softer one as they go out, on the picture's own two
clocks; a hum for the current, a pulse for the oscillator, a coil that tinks as it parts, the comparator's click, and the sting on the name. Each
one-shot sits on the frame its event flips (hyperflash_timeline.events), and every sound is ducked under the words (EP.67's rule, measured word by word)."""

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
from benchmarks.hyperflash import hyperflash_sim as sim
from benchmarks.hyperflash import hyperflash_timeline as tl
from benchmarks.ignition.ignition_sfx import _click as _snap
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 112  # (seven rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (7, "electronic")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0
TICK_DUCK_DB = -5.0  # the relay under a word: it is the film's own beat, and stays there, low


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
    """A small hard part landing on its seat."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t / d) for k, a, d, p in ((1.0, 1.0, 0.020, 0.0), (1.83, 0.5, 0.013, 1.0), (2.71, 0.35, 0.008, 2.0)))
    return 0.5 * ring + 0.8 * _band_noise(n, 1200, 7000, rng) * _env(n, 0.0005, 0.006)


def _relay(rng, on: bool) -> np.ndarray:
    """The flasher's contact: a hard click as it closes, a duller one as it lets go, each with the little body of the box it sits in (EP.67's relay)."""
    n = int(0.07 * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * (430.0 if on else 320.0) * t) * np.exp(-t / 0.012) * np.minimum(t / 0.0008, 1.0) * 0.55
    sig = _snap(rng, 30, 2300.0 if on else 1700.0)
    out[:len(sig)] += sig * (1.0 if on else 0.6)
    return out


def _thump(rng) -> np.ndarray:
    """A bulb's base home in its socket: one low solid hit."""
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(80 + 90 * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.06) + 0.35 * _band_noise(n, 300, 3000, rng) * _env(n, 0.001, 0.015)


def _ring(f: float, seconds: float = 0.9) -> np.ndarray:
    """Thin glass or a wire tapped once: a few partials, bright and short."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in ((1.0, 1.0, 0.22), (2.76, 0.40, 0.11), (5.40, 0.16, 0.05))) * np.minimum(t / 0.001, 1.0)


def _tone(f0: float, f1: float, seconds: float) -> np.ndarray:
    """A soft electric tone that slides from one pitch to another."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph + 0.6) + 0.12 * np.sin(3 * ph)) * np.hanning(n) ** 0.5


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


CUES = {  # shot: what is heard in it (docs/episodes/ep80-plan.md prints this table)
    "A1-hook": "the relay's click, already racing on frame 0", "A2-snap": "the click runs on; a dry ping as the coil's end lets go", "A3-tell": "the fast click with the arrow", "B1-outside": "soft air outside, the click far off", "B2-arrow": "the click, close and alone", "B3-question": "the click from inside the shut box",
    "C1-measure": "a low hum that swells as the current comes through", "C2-twobulbs": "the calm click and the filaments' hum", "C2b-draw": "the needle's climb, a tick as it lands", "C3-onedies": "a coil's tink, then the fast click; the needle's tick on 1.75", "C4-stillshines": "the fast click, the hum of one filament",
    "D1-shunt": "the hum, and a contact tick as the current is through the strip", "D2-thatshunt": "a ping for the name", "D3-tenthvolt": "a tone that climbs with the column", "D4-half": "the same tone falling to half", "E1-trip": "the comparator's click and a chirp", "E2-middle": "a tone as the marker crosses the line", "E3-thatscomp": "a ping for the name",
    "E4-oscillator": "the pulses, one blip each, drawing together 2.2 times", "E5-arrowraces": "the fast click and the contact's chatter", "F1-alarm": "the fast click, calm", "F2-nocheck": "the low hum alone, no click", "F3-led": "the base home in its socket, a thin whine", "F4-dead": "the calm click, the comparator, then the fast click",
    "G1-recap": "three short pings, one a block", "G2-relay": "the name's sting over the contact's clack", "G3-loop": "the calm click, the coil's tink, and the fast click running on into frame 0",
}
TICK = {"A1-hook": -9.0, "A2-snap": -13.0, "A3-tell": -10.0, "B1-outside": -26.0, "B2-arrow": -8.0, "B3-question": -10.0, "C2-twobulbs": -11.0, "C2b-draw": -12.0, "C3-onedies": -12.0, "C4-stillshines": -13.0, "E5-arrowraces": -8.0, "F1-alarm": -11.0, "F4-dead": -10.0, "G2-relay": -9.0, "G3-loop": -9.0}  # dB


def switches(rows) -> list[tuple[float, bool, str]]:
    """(film second, on or off, shot) of every time the lamps switch in the picture, at the clock's own moment; a cut to a lit lamp is one."""
    out = []
    for i, r in enumerate(rows):
        p = rows[i - 1]
        same = i and p["segment"] == r["segment"]
        if r["segment"] not in TICK or (same and p["lit"] == r["lit"]):
            continue
        if not same and not r["lit"]:
            continue
        clock = "fast" if r["trip"] > 0.5 else "norm"
        at = r["t"] - tl.since(r["t"], clock)
        out.append((max(at, r["t"] - 1.0 / tl.FPS), bool(r["lit"]), r["segment"]))
    return out


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(8080)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue, hits = (np.zeros(n_samples) for _ in range(5))
    events: list[dict] = []
    segs, rows = _states()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)

    def ev(at, what, s=None):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None})

    def one_shot(at: float, sig: np.ndarray, gain_db: float, what: str, s, tick=False):
        mid = not tick and _word_left(at) > 0.15
        i = max(0, int(round(at * SR)))
        j = min(n_samples, i + len(sig))
        if j <= i:
            return
        own = speaking[i:j] if tick else _speaking(t_film[i:j], after=at)
        hits[i:j] += db(gain_db + (MID_WORD_DB if mid else 0.0)) * sig[:j - i] * (1.0 - (1.0 - db(TICK_DUCK_DB if tick else HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    def level(fn, smooth=0.05):
        """A value of every frame as a sample-by-sample level, eased over the cuts; the film's two ends are one."""
        v = np.array([float(fn(r)) for r in rows])
        k = np.hanning(max(3, int(smooth * 2 * tl.FPS) | 1))
        k /= k.sum()
        v = np.convolve(np.pad(v, len(k), mode="wrap"), k, "same")[len(k):-len(k)]
        return np.interp(t_film * tl.FPS, np.arange(len(v)), v)

    by = {s["label"]: s for s in segs}
    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    amb += 0.45 * _band_noise(n_samples, 60, 420, rng) + 0.18 * _band_noise(n_samples, 900, 3800, rng)  # the garage
    amb += level(lambda r: r["segment"] == "B1-outside", 0.25) * 0.7 * _band_noise(n_samples, 220, 1500, rng)  # and the air outside
    hum = level(lambda r: 0.0 if TICK.get(r["segment"]) else (r["cur"] / sim.TWO_A) * min(1.0, 0.25 + r["front"]))
    scene += hum * db(-27) * (np.sin(2 * np.pi * whole(100) * t_film) + 0.5 * np.sin(2 * np.pi * whole(200) * t_film + 0.4) + 0.22 * np.sin(2 * np.pi * whole(300) * t_film + 1.1))
    coil = level(lambda r: 0.5 * (r["glow_a"] + r["glow_b"]) if r["segment"] in ("C2-twobulbs", "C2b-draw", "C3-onedies", "C4-stillshines", "G3-loop") else 0.0, 0.03)
    scene += coil * db(-30) * (np.sin(2 * np.pi * whole(180) * t_film) + 0.4 * np.sin(2 * np.pi * whole(540) * t_film + 0.8))
    whine = level(lambda r: r["led_on"] if r["segment"] == "F3-led" else 0.0)
    scene += whine * db(-36) * np.sin(2 * np.pi * whole(2350) * t_film)
    relay = {on: _relay(rng, on) for on in (True, False)}
    for at, on, label in switches(rows):
        one_shot(at, relay[on], TICK[label] - (0.0 if on else 4.0), "the relay " + ("closes" if on else "lets go"), by[label], tick=True)
    # what the picture shows on a frame is heard on that frame
    for name, sig, gain, what, where in [
        ("bulb_out", _ring(2650.0, 0.5), -21.0, "the coil's loose end lets go", ("A2-snap",)), ("snap", _ring(3900.0, 0.45), -14.0, "the coil parts", ("C3-onedies", tl.LOOP)), ("two_amps", _click(rng, 2700.0), -19.0, "the needle lands on 3.5", ("C2b-draw",)), ("halved", _click(rng, 2400.0), -19.0, "the needle lands on 1.75", ("C3-onedies",)),
        ("through", _click(rng, 1200.0), -20.0, "the current is through the strip", ("C1-measure", "D1-shunt")), ("trips", _click(rng, 1500.0), -13.0, "the comparator trips", ("E1-trip", "F4-dead")), ("trips", _tone(1100.0, 1650.0, 0.10), -20.0, "its output chirps", ("E1-trip", "F4-dead")),
        ("crossed", _tone(880.0, 880.0, 0.26), -21.0, "the marker crosses the line", ("E2-middle",)), ("led_in", _thump(rng), -13.0, "the LED bulb is home", ("F3-led",)), ("second", _ring(932.0, 0.6), -18.0, "the second block", ("G1-recap",)), ("third", _ring(1108.0, 0.7), -18.0, "the third block", ("G1-recap",)),
    ]:
        for t, label in _onsets(rows, name):
            if label in where:
                one_shot(t + (0.05 if "chirps" in what else -0.01), sig, gain, what, by[label])
    for label, at, sig, gain, what in [
        ("D2-thatshunt", 0.05, _ring(988.0), -21.0, "the shunt's name"), ("E3-thatscomp", 0.05, _ring(988.0), -21.0, "the comparator's name"), ("G1-recap", 0.06, _ring(740.0, 0.6), -18.0, "the first block"),
        ("D3-tenthvolt", tl.word_at(4, "put") - 0.24 - by["D3-tenthvolt"]["t0"], _tone(330.0, 660.0, 0.44), -21.0, "the column fills"), ("D4-half", tl.word_at(4, "half") - 0.18 - by["D4-half"]["t0"], _tone(660.0, 330.0, 0.40), -20.0, "the column falls to half"),
    ]:
        one_shot(by[label]["t0"] + at, sig, gain, what, by[label])
    last = None
    for r in rows:  # (a pulse leaves the oscillator: the next one's edge comes in at the window's right)
        if r["segment"] == "E4-oscillator":
            if last is not None and r["scroll"] < last - 0.3:
                f = 520.0 * r["osc"]
                one_shot(r["t"], _tone(f, f, 0.09), -19.0, "a pulse leaves the oscillator", by["E4-oscillator"], tick=True)
            last = r["scroll"]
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
