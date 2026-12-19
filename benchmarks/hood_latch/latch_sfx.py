"""EP.70 sound design (pure numpy, deterministic), cut as EP.69's (squeal_sfx):

- the road under the car's shots: the wind and the tyres' roar, with the car's speed (heard closer and duller from the driver's seat);
- the hood flown open (A1, A2, E3 ajar, H4): the panel buffeting against the glass in the wind, a low metallic shudder that beats with
  the picture's flutter; frame 1 opens on it already going and the loop's last frame runs into it (one sound);
- the latch on the bench: the bar dropping into the fork (a heavy clack as it snaps shut), the pawl's click when the cable pulls it,
  the fork kicking round under the spring (a spring's ping), the hook's lip catching the bar (a sharp clack), the lever pushed aside
  (a light click);
- the cabin: the release handle pulled (a plastic clunk), and outside the hood popping on its spring (a soft thump);
- the hood flying open (D3): a rising rush of air, then the slam against the windshield;
- the edit: a marker's squeak for each drawn circle, a whoosh on each whip or zoom cut, the channel's reveal sting on the second catch
  (E1, "a SECOND catch");
- a light beat under it all (96 beats over the film, so it loops with the picture), ducked under the voice;
- the steady sounds dip SCENE_DUCK_DB while the voice speaks; one-shots that land inside a word play ~5 dB down, and hits dip only
  for the words after them (EP.68's `_speaking(after=...)`).

The voice starts at once (hook rule 4)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake.brake_sfx import _speaking as _speaking68
from benchmarks.air_brake.brake_sfx import word_margins as _word_margins68
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _whoosh
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.hood_latch import latch_geom as L
from benchmarks.hood_latch import latch_timeline as tl
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (5, "second")         # "a SECOND catch": the channel's sting
SCENE_DUCK_DB = -6.0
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

def _road(n: int, rng, v: np.ndarray, inside: np.ndarray) -> np.ndarray:
    """The wind past the car and the tyres on the road, with the speed (v: m/s per sample); from inside, duller and closer."""
    rel = np.clip(v / tl.V_HWY, 0.0, 1.2)
    gust = 0.8 + 0.2 * np.clip(_band_noise(n, 0.2, 1.5, rng), -1, 1)
    wind = _band_noise(n, 400, 5000, rng) * gust
    roar = _band_noise(n, 60, 500, rng)
    out = (0.55 * wind + 0.6 * roar) * rel ** 1.5
    dull = _band_noise(n, 40, 300, rng) * rel ** 1.5
    return out * (1.0 - 0.6 * inside) + 0.5 * dull * inside


def _buffet(n: int, rng, on: np.ndarray, t: np.ndarray) -> np.ndarray:
    """The flown-open hood shuddering against the glass: a low metallic drone beating at the flutter's 3.1 and 4.7 Hz, with rattles."""
    beat = 0.5 * (1 + np.sin(2 * np.pi * 3.1 * t)) * 0.6 + 0.5 * (1 + np.sin(2 * np.pi * 4.7 * t + 1.3)) * 0.4
    body = _band_noise(n, 90, 700, rng) * (0.4 + 0.6 * beat)
    rat = (rng.random(n) < 0.004 * (0.3 + beat)) * rng.normal(0, 1, n)
    rat = np.convolve(rat, np.exp(-np.arange(int(0.01 * SR)) / (0.002 * SR)), mode="same")
    ring = np.sin(2 * np.pi * 310 * t) * (0.2 * beat)
    return (0.8 * body + 0.6 * rat + 0.2 * ring) * on


def _clack(rng, f: float = 2400.0, heavy: float = 1.0) -> np.ndarray:
    """Steel snapping onto steel: a sharp click over a short knock."""
    out = np.zeros(int(0.35 * SR))
    _place(out, 0.0, _knock(rng, 190.0, 0.02, 0.18), heavy)
    _place(out, 0.0, _click(rng, 14, f), 0.6)
    return out


def _ping(rng) -> np.ndarray:
    """The fork's spring kicking it round: a short metallic ping."""
    m = int(0.25 * SR)
    t = np.arange(m) / SR
    return (np.sin(2 * np.pi * 1850 * t) + 0.4 * np.sin(2 * np.pi * 3320 * t)) * np.exp(-t / 0.05) * 0.5


def _pull(rng) -> np.ndarray:
    """The release handle pulled out of its recess: a plastic clunk and the cable's short zip."""
    out = np.zeros(int(0.5 * SR))
    _place(out, 0.0, _knock(rng, 320.0, 0.015, 0.1), 0.8)
    m = int(0.18 * SR)
    _place(out, 0.02, _band_noise(m, 1500, 6000, rng) * _env(m, 0.01, 0.06), 0.25)
    return out


def _thump(rng) -> np.ndarray:
    """The hood popping up on its spring: a soft heavy thump with the panel's short ring."""
    out = np.zeros(int(0.6 * SR))
    _place(out, 0.0, _knock(rng, 95.0, 0.05, 0.3), 1.0)
    m = int(0.4 * SR)
    t = np.arange(m) / SR
    _place(out, 0.0, np.sin(2 * np.pi * 240 * t) * np.exp(-t / 0.08) * 0.2, 1.0)
    return out


def _rush(rng, s: float) -> np.ndarray:
    """The air catching the hood's edge: a rising rush over s seconds."""
    m = int(s * SR)
    ramp = np.linspace(0.0, 1.0, m) ** 2
    return _band_noise(m, 300, 6000, rng) * ramp


def _slam(rng) -> np.ndarray:
    """The hood striking the windshield: a big low crash, the glass's crack of a tick and the panel ringing."""
    out = np.zeros(int(1.0 * SR))
    _place(out, 0.0, _knock(rng, 70.0, 0.09, 0.7), 1.0)
    _place(out, 0.0, _click(rng, 10, 3600.0), 0.5)
    m = int(0.7 * SR)
    t = np.arange(m) / SR
    _place(out, 0.0, (np.sin(2 * np.pi * 180 * t) + 0.5 * np.sin(2 * np.pi * 410 * t)) * np.exp(-t / 0.15) * 0.25, 1.0)
    return out


# ---------------------------------------------------------------- the mix

def _states():
    segs = tl.segments()
    n = tl.frame_count()
    rows = [tl.frame_state(f, segs) for f in range(n)]
    return segs, rows


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(7070)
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
        ride = np.zeros(n_samples)
        _place(ride, at, sig, g)
        own = np.where(t_film < at, speaking, _speaking(t_film, after=at))
        hits[:] += ride * (1.0 - (1.0 - db(HIT_DUCK_DB)) * own)
        ev(at, what + (" (5 dB down: it lands mid-word)" if mid else ""), s)

    fi = np.minimum((t_film * tl.FPS).astype(int), len(rows) - 1)
    road = np.array([float(r["set"] == "road") for r in rows])[fi]
    v = np.array([float(r.get("v") or 0.0) for r in rows])[fi] * road
    inside = np.array([float(r.get("view") == "pov") for r in rows])[fi]
    up = np.array([float(r["set"] == "road" and (r.get("hood") or 0.0) > 20.0 and (r.get("v") or 0.0) > 1.0) for r in rows])[fi]
    ajar = np.array([float(r["set"] == "road" and 2.0 < (r.get("hood") or 0.0) <= 20.0 and (r.get("v") or 0.0) > 1.0) for r in rows])[fi]
    sm = int(0.03 * SR)
    kern = np.ones(sm) / sm
    up = np.convolve(up, kern, mode="same")
    ajar = np.convolve(ajar, kern, mode="same")
    studio = np.array([float(r["set"] != "road") for r in rows])[fi]

    amb += _road(n_samples, rng, np.convolve(v, kern, mode="same"), inside)
    ev(0.0, "the road under the car's shots: wind and tyres with the speed (duller from the driver's seat)")
    amb += db(-14) * _band_noise(n_samples, 50, 300, rng) * studio
    ev(0.0, "the bench's quiet room tone under the latch's shots")
    cue += db(-16) * _buffet(n_samples, rng, up * (1.0 - 0.4 * inside), t_film)
    cue += db(-22) * _buffet(n_samples, rng, ajar, t_film)
    ev(0.0, "the hood shuddering against the glass from frame 1 (the loop's end runs into it)")
    for k in range(1, len(rows)):
        a, b = rows[k - 1], rows[k]
        at = k / tl.FPS
        s = next(x for x in segs if x["label"] == b["segment"])
        if a["segment"] != b["segment"] or a["set"] != b["set"]:
            continue
        if b["set"] == "studio":
            if a["h"] > 1e-4 >= b["h"]:
                one_shot(at, _clack(rng, 2100.0, 1.0), -14.0, "the bar drops into the fork: a heavy clack", s)
            if a["pawl"] < 0.5 <= b["pawl"]:
                one_shot(at, _clack(rng, 3400.0, 0.3), -20.0, "the cable pulls the pawl off the fork: a click", s)
            if abs(a["fork"]) < 0.25 * abs(L.FORK_OPEN) <= abs(b["fork"]):
                one_shot(at, _ping(rng), -22.0, "the fork's spring kicks it round: a ping", s)
            if b["hook"] and a["h"] < b["h"] - 1e-5 and abs(b["h"] - L.bar_limit(b["released"], b["stuck"])) < 1e-6:
                one_shot(at, _clack(rng, 2800.0, 0.6), -14.0, "the hook's lip catches the bar: a sharp clack", s)
            if b["hook"] and abs(a["hook_angle"]) < 0.5 * abs(L.HOOK_OPEN) <= abs(b["hook_angle"]) and not b["stuck"]:
                one_shot(at, _clack(rng, 3800.0, 0.2), -20.0, "the lever pushed aside: a light click", s)
        if b["set"] == "handle" and (a.get("handle") or 0.0) < 0.5 <= (b.get("handle") or 0.0):
            one_shot(at, _pull(rng), -15.0, "the release handle pulled: a plastic clunk, the cable's zip", s)
        if b["set"] == "road":
            ha, hb = a.get("hood") or 0.0, b.get("hood") or 0.0
            if ha < 0.5 <= hb and (b.get("v") or 0.0) < 1.0:
                one_shot(at, _thump(rng), -13.0, "the hood pops up on its spring: a soft thump", s)
            if ha < L.OPEN_DEG - 2.0 <= hb and hb > ha + 5.0:
                one_shot(at - 0.30, _rush(rng, 0.30), -16.0, "the air catches the hood's edge: a rising rush", s)
                one_shot(at, _slam(rng), -9.0, "the hood strikes the windshield: the slam", s)
    for s in segs:
        sh = s["shot"]
        for key, val in (sh.get("fx") or {}).items():
            if key == "circle":
                at = _when(s, val[0])
                _place(hits, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle", s)
        if sh.get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {sh['out']} cut", s)

    t_reveal = tl.word_at(*REVEAL_WORD)
    _place(hits, t_reveal - RISE_S, reveal_sting(SR), db(-9))
    events.append({"film_s": round(t_reveal, 3), "sound": "signature reveal sting",
                   "segment": next(s["label"] for s in segs if s["t0"] <= t_reveal < s["t1"])})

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
    pulse = np.exp(-((t_film % beat) / beat) * 3.0)
    music += 0.35 * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.55 + 0.45 * pulse)
    music *= db(-27)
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
    words = word_margins(narr, db(sfx_gain_db) * fx)
    m = int(0.05 * SR)
    head = 20 * math.log10(np.sqrt(np.mean(mix[:m] ** 2)) + 1e-9)
    tail = 20 * math.log10(np.sqrt(np.mean(mix[-m:] ** 2)) + 1e-9)
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "worst_line": worst_line, "mix_lufs": i_lufs,
            "mix_true_peak_dbfs": tp, "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2),
            "loop_level_jump_db": round(head - tail, 1), "word_margins": words}


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1])
    print(json.dumps(build(tl.AUDIO_DIR / "narration.wav", out, tl.film_seconds()), indent=1))
