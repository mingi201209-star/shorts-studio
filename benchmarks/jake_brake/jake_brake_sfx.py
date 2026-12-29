"""EP.81. All made here, nothing downloaded: the engine brake's own BRAAPPP (a run of layered pops: a cylinder's low thump, the exhaust's
flutter, a valve's metal tick), the road under a loaded truck, a hot drum's hiss, air squeezed and let go, springs, ticks and pings, and the
channel's sting on the name. Each one-shot sits on the frame its event flips (jake_brake_timeline.events), and every sound is ducked under
the words (EP.67's rule, measured word by word). The pops are laid over the whole film at one spacing that fits it a whole number of times,
so the run in the last shot goes over into frame 0's without a step."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.jake_brake import jake_brake_timeline as tl
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 112  # (seven rounds of the bass: it meets itself at the loop)
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (9, "compression-release")
SCENE_DUCK_DB = -8.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0
POPS = 48.0  # pops a second, about: the six cylinders' in turn
CYLS = ((1.00, 1.00), (0.82, 1.07), (0.93, 0.96), (0.78, 1.11), (0.97, 0.98), (0.86, 1.04))  # each cylinder's own (loudness, pitch): what makes a run of pops sound like an engine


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


def _pop(rng, loud: float, pitch: float) -> np.ndarray:
    """One cylinder let go: its low thump, the flutter it sends down the exhaust, the tick of the valve that opened."""
    n = int(0.075 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * np.cumsum(pitch * (62 + 95 * np.exp(-t / 0.006))) / SR) * _env(n, 0.0008, 0.017)
    flutter = _band_noise(n, 140 * pitch, 1500 * pitch, rng) * _env(n, 0.0006, 0.0085) * (0.7 + 0.3 * np.sin(2 * np.pi * 190 * pitch * t))
    tick = _band_noise(n, 2400, 7200, rng) * _env(n, 0.0002, 0.0016)
    return loud * (0.95 * thump + 0.62 * flutter + 0.20 * tick) * np.minimum(1.0, (n - np.arange(n)) / (0.01 * SR))


def braap(n_samples: int, film_s: float, rng) -> np.ndarray:
    """The run of pops over the whole film: a whole number of engine cycles, the first pop on frame 0."""
    cycles = round(POPS * film_s / len(CYLS))
    pops = [_pop(rng, *c) for c in CYLS]
    out = np.zeros(n_samples + SR)
    step = film_s / (cycles * len(CYLS))
    for k in range(-6, cycles * len(CYLS) + 6):
        _place(out, k * step, pops[k % len(CYLS)], 1.0)
    return out[:n_samples]


def _click(rng, f: float = 1500.0) -> np.ndarray:
    """A small steel part landing on its seat."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    ring = sum(a * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t / d) for k, a, d, p in ((1.0, 1.0, 0.020, 0.0), (1.83, 0.5, 0.013, 1.0), (2.71, 0.35, 0.008, 2.0)))
    return 0.5 * ring + 0.8 * _band_noise(n, 1200, 7000, rng) * _env(n, 0.0005, 0.006)


def _tick(f: float) -> np.ndarray:
    """A needle or a bar going by one of its marks."""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * _env(n, 0.0004, 0.009) + 0.3 * np.sin(2 * np.pi * 2.7 * f * t) * _env(n, 0.0003, 0.004)


def _ping(*notes, gap: float = 0.0) -> np.ndarray:
    """Soft glass-like notes, `gap` seconds after one another."""
    n = int((0.7 + gap * (len(notes) - 1)) * SR)
    out = np.zeros(n)
    m = int(0.7 * SR)
    t = np.arange(m) / SR
    for i, f in enumerate(notes):
        _place(out, i * gap, (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.0 * f * t) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t)) * _env(m, 0.002, 0.16), 1.0)
    return out


def _ring(f: float, seconds: float = 0.9) -> np.ndarray:
    """A turned steel part tapped once: a few bright partials."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in ((1.0, 1.0, 0.22), (2.76, 0.55, 0.13), (5.40, 0.30, 0.07))) * np.minimum(t / 0.001, 1.0)


def _creak(rng, seconds: float, lo: float = 70.0, hi: float = 160.0) -> np.ndarray:
    """A coil spring taking load: a slow stick and slip that climbs."""
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(lo + (hi - lo) * u) / SR
    return (np.maximum(0, np.sin(ph)) ** 6 * _band_noise(n, 300, 2600, rng) * 2 + 0.3 * np.sin(ph)) * np.hanning(n) ** 0.7


def _puff(rng, seconds: float, backwards: bool = False) -> np.ndarray:
    """Air let go through a valve's gap: hard at first, then falling away; backwards, it swells into its end."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = (_band_noise(n, 1300, 9500, rng) + 0.5 * _band_noise(n, 300, 1300, rng)) * np.minimum(1.0, t / 0.004) * np.exp(-t / (0.30 * seconds)) * np.minimum(1.0, (seconds - t) / 0.02)
    return x[::-1].copy() if backwards else x


def _crack(rng) -> np.ndarray:
    """An exhaust valve knocked off its seat with full pressure behind it: a sharp steel knock on a low hit."""
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    low = np.sin(2 * np.pi * np.cumsum(58 + 130 * np.exp(-t / 0.012)) / SR) * _env(n, 0.0008, 0.055)
    steel = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1720, 0.5, 0.020), (3110, 0.35, 0.012), (4870, 0.2, 0.007)))
    return low + 0.6 * steel + 0.6 * _band_noise(n, 900, 8000, rng) * _env(n, 0.0004, 0.010)


def _sweep(f0: float, f1: float, seconds: float) -> np.ndarray:
    n = int(seconds * SR)
    u = np.arange(n) / n
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.hanning(n) ** 0.6


def _states():
    segs = tl.segments()
    return segs, [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def _onsets(rows, name: str, to: bool = True) -> list[tuple[float, str]]:
    """(film second, shot) of the frames on which an event flips on (to False: off) inside a shot."""
    return [(b["t"], b["segment"]) for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and b["events"][name] == to and a["events"][name] != to]


def _marks(rows, label: str, value, step: float) -> list[tuple[float, int]]:
    """(film second, which mark) each time a shot's value goes by a multiple of step."""
    out = []
    for a, b in zip(rows, rows[1:]):
        if a["segment"] == b["segment"] == label and value(a) is not None and value(b) is not None:
            i, j = math.floor(value(a) / step + 1e-9), math.floor(value(b) / step + 1e-9)
            if i != j:
                out.append((b["t"], max(i, j)))
    return out


CUES = {  # shot: what is heard in it (docs/episodes/ep81-plan.md prints this table)
    "A1-hook": "BRAAPPP, already up on frame 0, over the road's rumble and the tyres' hum", "A2-brake": "the tyres' hum, a faint shoosh as the shoes come on", "B1-heat": "a metal tick, a hot hiss",
    "B2-fade": "a whine that sinks with the needle", "B3-heat": "the hot hiss, a tick as the heat needle settles", "C1-eng": "BRAAPPP growing thicker, the needle ticking up", "C2-hp": "the last ticks up to the mark, a ping on it, BRAAPPP under it",
    "D1-drive": "the driveline's whirr, pulsing as the arrows go by", "D2-piston": "air hissing higher as it is squeezed", "D3-work": "ticks that climb with the bar", "E1-perfect": "the beat alone, a small creak",
    "E2-spring": "a spring's creak, a hum under pressure", "E3-return": "a tone that falls back", "E4-allback": "the bar ticking down", "F1-valve": "the valve's crack, a burst of BRAAPPP", "F2-stamp": "a ping with the name card",
    "F3-escape": "a burst of air down the exhaust", "F4-noreturn": "a hollow stroke, a low tone", "G1-timing": "ticks as the dot goes by the marks, a ping at the late hump", "G2-cam": "the lobe, tapped, a soft tone as it lights",
    "G3-stamp": "a ping with the name card", "H1-twice": "two notes, one a bump", "H2-precharge": "a short puff, backwards", "H3-release": "the valve's crack, a short BRAAPPP", "H4-switch": "the switch: three clicks; the solenoid's clack",
    "I1-recap": "three short pings, one a phrase", "I2-name": "the channel's sting on the name", "I3-jake": "BRAAPPP in six bursts", "I4-loop": "the opening's BRAAPPP, coming up and running on over frame 0",
}


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(8181)
    t_film = np.arange(n_samples) / SR
    music, amb, scene, cue, hits = (np.zeros(n_samples) for _ in range(5))
    events: list[dict] = []
    segs, rows = _states()
    film_s = tl.film_seconds()
    speaking = _speaking(t_film)
    by = {s["label"]: s for s in segs}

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

    whole = lambda f: round(f * film_s) / film_s  # noqa: E731  (a whole number of waves over the film: its phase meets itself at the loop)
    in_shot = lambda r, *labels: 1.0 if r["segment"] in labels else 0.0  # noqa: E731
    share = lambda r: (r["t"] - by[r["segment"]]["t0"]) / (by[r["segment"]]["t1"] - by[r["segment"]]["t0"])  # noqa: E731
    amb += 0.45 * _band_noise(n_samples, 60, 420, rng) + 0.18 * _band_noise(n_samples, 900, 3800, rng)  # the garage

    # the engine brake's run of pops, as loud on every frame as the picture has it
    flips = {name: _onsets(rows, name) for name in ("crack", "release", "blowdown", "at_600")}
    burst = lambda r, label, t0, fade: math.exp(-(r["t"] - t0) / fade) if r["segment"] == label and r["t"] >= t0 - 1e-9 else 0.0  # noqa: E731
    crack_at = next((t for t, label in flips["crack"] if label == "F1-valve"), by["F1-valve"]["t0"] + 1.4)
    release_at = next((t for t, label in flips["release"] if label == "H3-release"), by["H3-release"]["t0"])
    six = lambda r: 0.30 + 0.70 * (1 - (share(r) * 6) % 1.0) ** 1.4 if r["segment"] == "I3-jake" else 0.0  # noqa: E731

    def roar(r):
        seg = r["segment"]
        if seg == "A1-hook":
            return 1.0 - 0.45 * tl.ease(share(r))
        if seg == tl.LOOP:
            return 0.45 + 0.55 * tl.ease(share(r))
        if seg in ("C1-eng", "C2-hp"):
            return 0.25 + 0.50 * r["power"]
        return max(burst(r, "F1-valve", crack_at, 0.45), 0.8 * burst(r, "H3-release", release_at, 0.24), 0.9 * six(r))

    scene += level(roar, 0.05) * braap(n_samples, film_s, rng) * db(-7.5)
    for at, what, label in ((0.0, "BRAAPPP: the engine brake's pops", "A1-hook"), (by["C1-eng"]["t0"], "BRAAPPP under the needle", "C1-eng"), (crack_at, "a burst of BRAAPPP", "F1-valve"), (release_at, "a short BRAAPPP", "H3-release"), (by["I3-jake"]["t0"], "BRAAPPP in six bursts", "I3-jake"), (by[tl.LOOP]["t0"], "BRAAPPP, running on into frame 0", tl.LOOP)):
        ev(at, what, by[label])
    # the road, the tyres, the heat, the driveline, the air
    road = level(lambda r: 1.0 if r["set"] == "road" else 0.35 * in_shot(r, "A2-brake"))
    scene += road * (db(-27) * _band_noise(n_samples, 35, 190, rng) + db(-37) * _band_noise(n_samples, 300, 1100, rng) + db(-35) * np.sin(2 * np.pi * whole(93) * t_film + 0.6 * np.sin(2 * np.pi * whole(3) * t_film)))
    scene += level(lambda r: r["temp"] * in_shot(r, "B1-heat", "B3-heat")) * db(-35) * _band_noise(n_samples, 3600, 9000, rng)
    force = level(lambda r: r["force"] if r["segment"] == "B2-fade" else 0.0)
    scene += force * db(-29) * np.sin(2 * np.pi * np.cumsum(180 + 300 * force) / SR)
    whirr = level(lambda r: in_shot(r, "D1-drive"), 0.10)
    pulse = level(lambda r: 0.55 + 0.45 * math.cos(2 * math.pi * r["chevrons"]) if r["segment"] == "D1-drive" else 0.0, 0.03)
    scene += whirr * db(-30) * (np.sin(2 * np.pi * whole(118) * t_film) + 0.5 * np.sin(2 * np.pi * whole(236) * t_film + 0.8) + 0.5 * _band_noise(n_samples, 180, 900, rng)) + whirr * pulse * db(-32) * np.sin(2 * np.pi * whole(354) * t_film)
    press = level(lambda r: r["work"] ** 0.7 if r["segment"] in ("D2-piston", "D3-work") and r["work"] else (0.55 if r["segment"] == "E2-spring" else 0.0))
    scene += press * db(-33) * ((1 - press) * _band_noise(n_samples, 700, 2600, rng) + press * _band_noise(n_samples, 2200, 6800, rng))
    scene += level(lambda r: in_shot(r, "E2-spring")) * db(-30) * np.sin(2 * np.pi * whole(82) * t_film) * (0.75 + 0.25 * np.sin(2 * np.pi * whole(5) * t_film))
    scene += level(lambda r: in_shot(r, "F4-noreturn") * (1 - 0.6 * share(r))) * (db(-31) * np.sin(2 * np.pi * whole(65) * t_film) + db(-38) * _band_noise(n_samples, 110, 480, rng))
    scene += level(lambda r: in_shot(r, "G2-cam") * r["glow"]) * db(-37) * (np.sin(2 * np.pi * whole(440) * t_film) + 0.6 * np.sin(2 * np.pi * whole(660) * t_film))

    # what the picture shows on a frame is heard on that frame
    for name, sig, gain, what in [
        ("pressed", _puff(rng, 0.45), -31.0, "a faint shoosh: the shoes come on"), ("hot", _click(rng, 2100.0), -21.0, "a metal tick: the drum is hot"), ("pinned", _tick(1450.0), -17.0, "the heat needle settles"),
        ("at_600", _ping(1318.5), -19.0, "the needle is on its mark"), ("crack", _crack(rng), -11.5, "the exhaust valve cracks open"), ("release", _crack(rng), -12.5, "the exhaust valve cracks open at the top"),
        ("precharge", _puff(rng, 0.40, backwards=True), -20.0, "a short puff, backwards: exhaust comes back in"), ("late", _ping(784.0), -21.0, "the dot is on the late hump"), ("oil_on", _click(rng, 760.0), -15.0, "the solenoid clacks"),
    ]:
        for t, label in _onsets(rows, name):
            if (name == "release" and label != "H3-release") or (name == "crack" and label not in ("F1-valve", "I1-recap", "I2-name")):
                continue
            one_shot(max(0.0, t - 0.02), sig, gain - (6.0 if name == "crack" and label != "F1-valve" else 0.0), what, by[label])
    for label, after, sig, gain, what in [
        ("E1-perfect", 0.62, _creak(rng, 0.55), -23.0, "a spring's small creak"), ("E2-spring", 0.10, _creak(rng, 1.0, 60, 190), -19.0, "the air creaks like a spring"), ("E3-return", 0.06, _sweep(620, 240, 0.8), -24.0, "a tone that falls back"),
        ("F2-stamp", 0.04, _ping(988.0, 1318.5, gap=0.07), -19.0, "a ping with the name card"), ("F3-escape", 0.02, _puff(rng, 0.85), -16.0, "a burst of air down the exhaust"), ("G2-cam", 0.05, _ring(740.0), -22.0, "the lobe, tapped"),
        ("G3-stamp", 0.04, _ping(988.0, 1318.5, gap=0.07), -19.0, "a ping with the name card"),
    ]:
        one_shot(by[label]["t0"] + after, sig, gain, what, by[label])
    ticks = [("C1-eng", lambda r: r["power"], 0.10, 700.0, 60.0), ("C2-hp", lambda r: r["power"], 0.10, 700.0, 60.0), ("D3-work", lambda r: r["work"], 0.10, 620.0, 70.0), ("E4-allback", lambda r: r["work"], 0.10, 620.0, 70.0), ("G1-timing", lambda r: r["cursor"], 90.0, 900.0, 0.0)]
    for label, value, step, f, up in ticks:
        for t, k in _marks(rows, label, value, step):
            one_shot(t, _tick(f + up * (k % 40)), -21.0, "a tick as the mark goes by", by[label])
    for i, note in ((0, 659.3), (1, 880.0)):  # (one note a bump, as each is drawn on)
        t = next((b["t"] for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] == "H1-twice" and b["bumps"][i] > 0.6 >= a["bumps"][i]), None)
        if t is not None:
            one_shot(t, _ping(note), -18.0, f"note {i + 1}: a bump of the brake's lobe", by["H1-twice"])
    for t, k in _marks(rows, "H4-switch", lambda r: r["switch"], 1.0):
        one_shot(t, _click(rng, 1500.0 + 250.0 * k), -14.0, f"the switch clicks to its stage {k}", by["H4-switch"])
    for cue_, note in (((9,), 659.3), ((9, "extra"), 784.0), ((9, "air"), 987.8)):
        one_shot(tl.at(cue_) + 0.02, _ping(note), -21.0, "a short ping: a part named again", by["I1-recap"])

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(cue, t_reveal - RISE_S, reveal_sting(SR), db(-10))
    events.append({"film_s": round(t_reveal, 3), "sound": "signature reveal sting", "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"])})

    beat = film_s / BEATS
    kn = int(0.32 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(58 * np.exp(-np.arange(kn) / SR / 0.06) + 44) / SR) * _env(kn, 0.002, 0.11)
    hn = int(0.06 * SR)
    hat = _band_noise(hn, 6000, 14000, rng) * _env(hn, 0.0005, 0.012)
    for bt in range(BEATS):
        at = bt * beat
        _place(music, at, kick, 1.0)
        _place(music, at + beat / 2, hat, 0.22)
    bars = np.floor(t_film / (4 * beat)).astype(int) % len(BASS)
    ph = 2 * np.pi * np.cumsum(np.array(BASS)[bars]) / SR
    throb = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * throb)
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
    for _ in range(6):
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
        "events": len(events), "speech_over_effects_db_min": round(worst, 1), "worst_line": worst_line, "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
        "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2), "loop_level_jump_db": round(head - tail, 1), "word_margins": words,
    }


if __name__ == "__main__":
    import sys

    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
