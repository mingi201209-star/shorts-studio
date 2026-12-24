"""EP.74. All made here, nothing downloaded: air brakes, rubber on the road, tons of fuel hitting a dished steel head, slosh through holes, and the sting
on the name. Each hit is placed on the frame its event flips (tanker_timeline.events), every sound is ducked under the words."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _whoosh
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
from benchmarks.tanker_baffles import tanker_timeline as tl
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (6, "baffle")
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


def _when(seg, ref) -> float:
    return tl._t(ref, seg["t0"], seg["t1"])


def _word_left(at: float) -> float:
    for k in range(1, len(tl._audio()["beats"]) + 1):
        for w in tl.words(k):
            if w["start"] <= at < w["end"]:
                return w["end"] - at
    return 0.0


# ---------------------------------------------------------------- the sounds


def _hiss(rng, seconds: float, fall: float = 0.25) -> np.ndarray:
    """Compressed air let out of a brake valve: a bright rush that chokes off."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.012) * np.exp(-t / fall)
    return (0.7 * _band_noise(n, 2600, 11000, rng) + 0.5 * _band_noise(n, 700, 2600, rng)) * env


def _brake(rng) -> np.ndarray:
    """The pedal goes down: the valve's clunk, then the air."""
    out = np.zeros(int(0.75 * SR))
    _place(out, 0.0, _knock(rng, 120.0, 0.02, 0.12), 0.9)
    _place(out, 0.02, _hiss(rng, 0.70, 0.16), 0.8)
    return out


def _squeal(rng, seconds: float) -> np.ndarray:
    """Locked rubber on dry asphalt: a rough scrub with two unsteady tones in it, sliding down as the truck slows."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    wander = np.convolve(rng.standard_normal(n // 480 + 9), np.ones(6) / 6, "same")
    wander = np.interp(np.arange(n) / 480, np.arange(len(wander)), wander)
    f = (820.0 - 130.0 * t / max(t[-1], 1e-6)) * (1 + 0.035 * wander)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.tanh(1.8 * np.sin(ph)) * 0.45 + 0.22 * np.sin(1.51 * ph + 0.4)
    rough = 0.75 + 0.25 * np.sin(2 * np.pi * 37.0 * t + 1.5 * wander)
    edge = np.minimum(1, np.minimum(t / 0.05, (t[-1] - t) / 0.08 + 1e-6))
    return (tone * rough + 0.9 * _band_noise(n, 380, 3400, rng)) * edge


def _boom(rng, size: float = 1.0) -> np.ndarray:
    """Tons of fuel against a dished head: a low thud and the shell ringing after it, inharmonic like a big drum of plate."""
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    out = 1.0 * np.sin(2 * np.pi * np.cumsum(62 * np.exp(-t / 0.05) + 41) / SR) * _env(n, 0.004, 0.26)
    for f, g, d in ((88.0, 0.50, 0.55), (131.0, 0.34, 0.42), (187.0, 0.24, 0.34), (263.0, 0.15, 0.24), (402.0, 0.08, 0.16)):
        out += g * np.sin(2 * np.pi * f * (1 + 0.012 * np.exp(-t / 0.2)) * t + rng.uniform(0, 6)) * _env(n, 0.006, d)
    out += 0.35 * _band_noise(n, 90, 900, rng) * _env(n, 0.012, 0.20)  # the water's own weight
    return size * out


def _groan(rng, seconds: float = 0.9) -> np.ndarray:
    """The saddles and the shell taking the load: a slow stick-slip creak, low."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = 74.0 + 26.0 * np.sin(np.pi * t / t[-1]) + 3.0 * np.sin(2 * np.pi * 5.3 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    body = np.convolve(saw, np.exp(-np.arange(400) / 90.0) * np.sin(2 * np.pi * 310.0 * np.arange(400) / SR), "same")
    return body / (np.abs(body).max() + 1e-9) * np.sin(np.pi * t / t[-1]) ** 1.5


def _slosh(rng, seconds: float, low: float = 140.0, high: float = 1900.0, gulps: int = 5) -> np.ndarray:
    """Fuel on the move in a tank: a swell of soft noise, and bubbles caught in it that chirp upward as they close."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = _band_noise(n, low, high, rng) * np.sin(np.pi * t / t[-1]) ** 1.4
    for at in np.sort(rng.uniform(0.05, 0.85, gulps * 4)) * seconds:
        m = int(rng.uniform(0.025, 0.075) * SR)
        q = np.arange(m) / SR
        f = rng.uniform(260, 900)
        _place(out, at, np.sin(2 * np.pi * (f * q + 0.5 * f * 3.5 * q * q)) * _env(m, 0.003, m / SR / 3), rng.uniform(0.08, 0.30))
    return out


def _spray(rng, seconds: float) -> np.ndarray:
    """The jet along the roof falling back in: many small drops, thinning out."""
    out = np.zeros(int((seconds + 0.08) * SR))
    for at in np.sort(rng.beta(1.2, 2.6, int(90 * seconds)) * seconds):
        m = int(rng.uniform(0.006, 0.024) * SR)
        _place(out, at, _band_noise(m, 700, 6200 * rng.uniform(0.4, 1.0), rng) * _env(m, 0.0006, 0.006), rng.uniform(0.15, 0.8))
    return out


def _clang(rng, f: float = 520.0) -> np.ndarray:
    """A plate set down on plate: a short knock with a dull ring."""
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    out = sum(g * np.sin(2 * np.pi * f * k * t) * _env(n, 0.001, d) for k, g, d in ((1.0, 0.6, 0.16), (1.58, 0.4, 0.11), (2.24, 0.3, 0.08), (3.4, 0.15, 0.05)))
    _place(out, 0.0, _knock(rng, 170.0, 0.02, 0.14), 0.9)
    _place(out, 0.0, _click(rng, 12, 2300.0), 0.35)
    return out


def _states():
    segs = tl.segments()
    n = tl.frame_count()
    rows = [tl.frame_state(f, segs) for f in range(n)]
    return segs, rows


def _onsets(rows, name: str) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which a drawn event flips on inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] and not a["events"][name]]


ROAD = -27.0  # dB: tyres and wind over the open road, under every shot that rolls
CUES = {  # shot: what is heard in it (docs/episodes/ep74-plan.md prints this table)
    "A1-lurch": "air brake, locked tyres scrubbing, the wave leaning on and its boom on the word", "A2-hit": "the boom as the truck is thrown forward, spray", "B1-empty": "air brake as the pedal goes down",
    "B2-wave": "a long slosh gathering", "B3-slam": "boom and the shell's groan", "C1-ice": "a thud passed on to the truck, no tyre noise: it stands", "C2-cross": "rubber sliding on ice, wind",
    "C3-tip": "a groan from the springs, tyres", "D1-fill": "fuel running in", "D2-warm": "a low creak as it fills the last inches", "D4-room": "slosh, then the boom", "E1-walls": "plates set down, one a wall",
    "F1-squeeze": "wet slosh through the holes", "F2-pulses": "short soft slaps, one a bay", "G1-drain": "a gurgle as the level passes the low opening", "H2-solid": "one dull plate", "H5-hatch": "the hatch's latch",
    "I1-wall": "a plate", "I2-baffle": "the name's sting, one plate", "I3-slosh": "short soft slaps", "I4-tame": "engine brake and a clean stop's hiss", "I5-loop": "the wave coming back, its swell running on over frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7474)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue, hits = (np.zeros(n_samples) for _ in range(5))
    events: list[dict] = []
    segs, rows = _states()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)

    def ev(at, what, s=None):
        events.append(
            {"film_s": round(float(at), 3), "sound": what, "segment": s["label"] if s else None}
        )

    def one_shot(at: float, sig: np.ndarray, gain_db: float, what: str, s):
        mid = _word_left(at) > 0.15
        g = db(gain_db + (MID_WORD_DB if mid else 0.0))
        i, j = max(0, int((at - 1.5) * SR)), min(n_samples, int(at * SR) + len(sig) + 2)  # (where it sounds, and the duck's run-up)
        ride, t = np.zeros(n_samples), t_film[i:j]
        _place(ride, at, sig, g)
        own = np.where(t < at, speaking[i:j], _speaking(t, after=at))
        hits[i:j] += ride[i:j] * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    fi = np.minimum((t_film * tl.FPS).astype(int), len(rows) - 1)

    def track(fn):
        return np.array([float(fn(r)) for r in rows])[fi]
    amb += 0.50 * _band_noise(n_samples, 50, 380, rng) + 0.30 * _band_noise(n_samples, 900, 4200, rng)  # the open air over the highway
    gust = track(lambda r: 0.6 + 0.4 * math.sin(2 * math.pi * 0.19 * r["t"] + 0.7))
    speed = np.zeros(len(rows))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        speed[i + 1] = abs(b["truck_y"] - a["truck_y"]) * tl.FPS if a["segment"] == b["segment"] else np.nan
    speed[0] = speed[1]
    good = ~np.isnan(speed)
    speed = np.interp(np.arange(len(rows)), np.where(good)[0], speed[good])
    rolling = np.clip(speed / tl.V0, 0, 1)[fi]
    scene += rolling * db(ROAD) * (_band_noise(n_samples, 60, 520, rng) + 0.35 * gust * _band_noise(n_samples, 700, 2800, rng))
    diesel = track(lambda r: r["segment"] in ("B1-empty", "B2-wave", "D4-room", "C3-tip", "I4-tame"))
    scene += diesel * db(-27) * (np.sin(2 * np.pi * 33 * t_film) + 0.6 * np.sin(2 * np.pi * 66 * t_film + 0.4) + 0.5 * _band_noise(n_samples, 60, 260, rng))
    jake = track(lambda r: r["segment"] == "I4-tame")
    scene += jake * db(-25) * _band_noise(n_samples, 80, 900, rng) * (0.5 + 0.5 * np.cos(2 * np.pi * 27.0 * t_film)) ** 3  # the engine brake's chatter
    by = {s["label"]: s for s in segs}
    # what the picture shows on a frame is heard on that frame
    # one swell across the loop: the fuel starts forward under the last frames and leans on under the first, until it strikes on "brakes"
    strike = next(t for t, label in _onsets(rows, "struck") if label == "A1-lurch")
    swell = _slosh(np.random.default_rng(74), 1.10 + strike, 110.0, 1500.0, 7)
    one_shot(film_s - 1.10, swell[: int(1.10 * SR)], -16.0, "the wave comes back", by["I5-loop"])
    one_shot(0.0, swell[int(1.10 * SR):], -16.0, "that wave leaning on forward", by["A1-lurch"])
    one_shot(strike - 0.02, _boom(rng, 0.9), -13.0, "the wave strikes the front head", by["A1-lurch"])
    walled = {r["segment"] for r in rows if r["bake"] == "baffled"}
    hits_at = [q for q in _onsets(rows, "slammed") if q[1] != "A1-lurch" and q[1] not in walled] + [q for q in _onsets(rows, "climbed") if q[1] in walled] + [q for q in _onsets(rows, "rolled") if q[1] == "A2-hit"]  # (A1's fuel is up the head from the start; A2's is its roof)
    for t, label in sorted(hits_at):
        if rows[int(round(t * tl.FPS))]["bake"] == "baffled":  # what is left of the wave behind three plates with holes
            one_shot(t - 0.02, _boom(rng, 0.5), -24.0, "a short pulse reaches the front wall", by[label])
            continue
        loud = {"A2-hit": -10.0, "B3-slam": -9.0, "C1-ice": -15.0, "C2-cross": -15.0}.get(label, -14.0)
        one_shot(t - 0.02, _boom(rng), loud, "the wave hits the front wall", by[label])
        one_shot(t + 0.10, _spray(rng, 0.9), loud - 13.0, "spray falling back", by[label])
        if label in ("B3-slam", "C1-ice"):
            one_shot(t + 0.18, _groan(rng), loud - 7.0, "the shell and its saddles groan", by[label])
    for t, label in _onsets(rows, "over_line"):
        one_shot(max(by[label]["t0"], t - 0.35), _band_noise(int(0.9 * SR), 240, 1500, rng) * np.hanning(int(0.9 * SR)), -24.0, "tyres sliding on ice", by[label])
    for t, label in _onsets(rows, "tipped"):
        one_shot(t - 0.15, _groan(rng, 1.0), -17.0, "the springs groan as the wheels lift", by[label])
    for t, label in _onsets(rows, "expanded"):
        one_shot(t - 0.10, _groan(rng, 0.7), -23.0, "the full shell creaks", by[label])
    for t, label in _onsets(rows, "drained"):
        one_shot(t - 0.15, _slosh(rng, 0.7, 200.0, 1300.0, 9), -20.0, "the last fuel gurgles through the low opening", by[label])
    for s in segs:
        label, long = s["label"], s["t1"] - s["t0"]
        if label == "A1-lurch":
            one_shot(0.0, _squeal(rng, long + 0.10), -21.0, "locked tyres scrub the road", s)
            one_shot(tl.word_at(1, "brakes") - 0.05, _brake(rng), -18.0, "the air brakes", s)
        if label == "B1-empty":
            one_shot(s["t1"] - 0.42, _brake(rng), -19.0, "the air brakes go on", s)
        if label in ("B2-wave", "D4-room"):
            one_shot(s["t0"], _slosh(rng, long + 0.15, 110.0, 1400.0), -18.0, "the wave gathers", s)
        if label == "D1-fill":
            one_shot(s["t0"], _slosh(rng, long, 220.0, 2600.0, 9), -22.0, "fuel running in", s)
        if label == "E1-walls":
            for k in range(3):
                one_shot(s["t0"] + 0.10 + 0.26 * k, _clang(rng, 560.0 - 55.0 * k), -21.0 - 2.0 * k, "a wall stands in the tank", s)
        if label == "F1-squeeze":
            one_shot(s["t0"], _slosh(rng, long + 0.10, 260.0, 3000.0, 8), -18.0, "fuel squeezing through the holes", s)
        if label in ("F2-pulses", "I3-slosh"):
            for k in range(int(long / 0.42)):
                one_shot(s["t0"] + 0.12 + 0.42 * k, _slosh(rng, 0.40, 160.0, 1500.0, 2), -20.0 - 1.5 * (k % 3), "a short pulse in one bay", s)
        if label == "H2-solid":
            one_shot(s["t0"] + 0.05, _clang(rng, 330.0), -18.0, "a solid wall", s)
        if label == "H5-hatch":
            one_shot(tl.word_at(5, "hatch") - 0.05, _clang(rng, 900.0), -21.0, "the hatch's latch", s)
        if label in ("I1-wall", tl.REVEAL):
            one_shot(s["t0"] + 0.05, _clang(rng, 480.0), -20.0, "the wall with holes", s)
        if label == "I4-tame":
            one_shot(s["t1"] - 0.62, _hiss(rng, 0.60, 0.20), -21.0, "the brakes let go", s)
        if label == "I5-loop":
            one_shot(s["t0"] + 0.1, _squeal(rng, long - 0.1), -23.0, "the tyres lock again", s)
    for s in segs:
        sh = s["shot"]
        if sh.get("circle"):
            at = _when(s, sh["circle"][0])
            _place(hits, at, _marker(0.34, rng), db(-27))
            ev(at, "a marker's squeak: the ring", s)
        if sh.get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {sh['out']} cut", s)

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
