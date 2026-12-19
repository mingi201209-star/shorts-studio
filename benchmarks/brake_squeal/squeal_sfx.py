"""EP.69 sound design (pure numpy, deterministic), cut as EP.68's (brake_sfx):

- the workshop under the film: a big room's air and a far-off compressor's hum;
- the corner on the lift: the disc turning (a soft whirr with the hub's tick, with the picture's speed), the caliper clamping (a short
  clunk where the squeeze goes on), the wheel sliding onto the studs (C2: a rubbery scuff and a thunk as it seats);
- the bare backing plates on the disc (A1, A2, G2 from "hits", H1-H3): steel grinding on steel, a harsh bright scrape that stutters,
  with the sparks' crackle; frame 1 opens on it already going and the loop's last frame runs into it (one sound);
- the tab on the disc (E2 from "touches", F1 while braking): the squeal itself, a high thin whistle that wavers, under the voice;
- the bench: a pad set down on the wood (a dull tap) where a bench shot starts;
- the edit: a marker's squeak for each drawn circle, a whoosh on each whip or zoom cut, the channel's reveal sting on the tab
  (D1, "a little steel TAB");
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
from benchmarks.brake_squeal import squeal_timeline as tl
from benchmarks.brake_vanes import vane_geom as G
from benchmarks.fuel_breakaway.fuel_sfx import _duck, _hold, _marker, _whoosh
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.ignition.ignition_sfx import _click
from benchmarks.pedal.pedal_sfx import _knock
from benchmarks.radiator_cap.cap_sfx import _flutter
from benchmarks.signature_sting import RISE_S, reveal_sting

BEATS = 96
BASS = (41.2, 49.0, 36.71, 43.65)
REVEAL_WORD = (4, "tab")            # "a little steel TAB": the channel's sting
SCENE_DUCK_DB = -6.0
UNDER_DB = -10.0
HIT_DUCK_DB = -16.0
MID_WORD_DB = -5.0
TOUCH = G.GAP_APP + 1e-5            # m: a gap this small is contact (the film keeps GAP_APP of air so no part passes through another)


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

def _shop(n: int, rng, t: np.ndarray) -> np.ndarray:
    """A big workshop's room tone: air moving, a compressor humming far off."""
    hum = _band_noise(n, 55, 400, rng) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.05 * t))
    air = _band_noise(n, 1200, 5000, rng) * _flutter(n, rng, 0.2, 1.0, 0.3)
    return 0.7 * hum + 0.25 * air


def _whirr(n: int, rng, w: np.ndarray) -> np.ndarray:
    """The disc turning in its bearing: a soft whirr and the hub's tick, with the speed (w: rad/s per sample)."""
    rel = np.clip(np.abs(w) / 8.0, 0.0, 1.5)
    ph = np.cumsum(np.abs(w)) / SR
    tick = np.maximum(0.0, np.sin(ph * 5)) ** 12
    return (0.6 * _band_noise(n, 90, 800, rng) + 0.3 * tick * _band_noise(n, 1500, 5000, rng)) * rel


def _grind(n: int, rng, w: np.ndarray) -> np.ndarray:
    """Steel backing plates dragged on the turning disc: a harsh bright scrape that stutters, a gritty low body, the sparks' crackle."""
    rel = np.clip(np.abs(w) / 6.0, 0.0, 1.3)
    stut = 0.55 + 0.45 * np.clip(_band_noise(n, 8.0, 40.0, rng), -1, 1)
    hi = _band_noise(n, 2200, 9000, rng) * stut
    lo = _band_noise(n, 200, 1100, rng) * (0.7 + 0.3 * stut)
    crack = (rng.random(n) < 0.0016) * rng.normal(0, 1, n)
    crack = np.convolve(crack, np.exp(-np.arange(int(0.004 * SR)) / (0.0008 * SR)), mode="same")
    return (0.7 * hi + 0.45 * lo + 0.6 * crack) * rel


def _squeal(n: int, rng, w: np.ndarray) -> np.ndarray:
    """The tab on the disc: a thin high whistle (the spring steel ringing) that wavers, with a breathy edge."""
    t = np.arange(n) / SR
    rel = np.clip(np.abs(w) / 4.0, 0.0, 1.2)
    f = 3150.0 + 140.0 * np.sin(2 * np.pi * 6.3 * t) + 90.0 * _band_noise(n, 0.4, 4.0, rng)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.3) + 0.12 * np.sin(3 * ph + 1.1)
    am = 0.75 + 0.25 * np.clip(_band_noise(n, 3.0, 20.0, rng), -1, 1)
    return (0.8 * tone * am + 0.15 * _band_noise(n, 2600, 4200, rng)) * rel


def _clamp(rng) -> np.ndarray:
    """The caliper closing on the disc: the piston's soft push and a short clunk."""
    out = np.zeros(int(0.45 * SR))
    _place(out, 0.0, _knock(rng, 170.0, 0.03, 0.25), 1.0)
    _place(out, 0.0, _click(rng, 20, 1700.0), 0.25)
    return out


def _seat(rng) -> np.ndarray:
    """The wheel sliding over the studs and seating on the hub: a rubbery scuff and a heavy thunk."""
    out = np.zeros(int(0.8 * SR))
    m = int(0.35 * SR)
    _place(out, 0.0, _band_noise(m, 150, 1200, rng) * _env(m, 0.08, 0.1), 0.45)
    _place(out, 0.3, _knock(rng, 80.0, 0.08, 0.5), 1.0)
    return out


def _tap(rng) -> np.ndarray:
    """A pad set down on the bench: a dull tap on wood."""
    out = np.zeros(int(0.3 * SR))
    _place(out, 0.0, _knock(rng, 260.0, 0.012, 0.08), 1.0)
    return out


# ---------------------------------------------------------------- the mix

def _states():
    segs = tl.segments()
    n = tl.frame_count()
    rows = [tl.frame_state(f, segs) for f in range(n)]
    return segs, rows


def render(n_samples: int) -> tuple[dict, list]:
    rng = np.random.default_rng(6969)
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

    # the frames' states, per sample (each frame's value held over its 1/24 s)
    fi = np.minimum((t_film * tl.FPS).astype(int), len(rows) - 1)

    def per(key, fn=lambda v: float(v)):
        return np.array([fn(r[key]) for r in rows])[fi]
    sets = np.array([r["set"] for r in rows])[fi]
    w = per("omega")
    corner = (sets == "corner").astype(float)
    shown = corner + (sets == "cut") + (sets == "tabcut")                 # the disc turns in these sets (heard quieter in the sections)
    contact_plate = per("plate_gap", lambda v: float(v <= TOUCH))
    contact_tab = np.array([float(r["tab_gap"] <= TOUCH and r["tab_h"] > 2e-4) for r in rows])[fi]
    sparks = per("sparks")
    grind_on = np.clip(np.maximum(contact_plate * (np.abs(w) > 0.3), sparks / 0.5), 0.0, 1.0)
    squeal_on = contact_tab * (np.abs(w) > 0.3)
    sm = int(0.03 * SR)
    kern = np.ones(sm) / sm
    grind_on = np.convolve(grind_on, kern, mode="same")
    squeal_on = np.convolve(squeal_on, kern, mode="same")
    side = np.where(corner > 0, 1.0, db(-6))                                # the sections: the same sounds, further off

    amb += _shop(n_samples, rng, t_film)
    ev(0.0, "the workshop under the film: the room's air, a compressor far off")
    scene += db(-30) * _whirr(n_samples, rng, w) * np.minimum(shown, 1.0) * side
    ev(0.0, "the disc turning wherever it shows: a soft whirr, with its speed")
    g = _grind(n_samples, rng, np.maximum(np.abs(w), 4.0))
    cue += db(-20) * g * grind_on * side                                    # (ducked as a cue: it is loud and bright)
    q = _squeal(n_samples, rng, np.maximum(np.abs(w), 2.0))
    cue += db(-21) * q * squeal_on                                         # (full level in the section too: it is the film's sound)
    for k in range(1, len(rows)):
        a, b = rows[k - 1], rows[k]
        at = k / tl.FPS
        s = next(x for x in segs if x["label"] == b["segment"])
        if a["segment"] == b["segment"]:
            if a["squeeze"] < 0.5 <= b["squeeze"] and b["set"] != "bench":
                one_shot(at, _clamp(rng), -16.0 if b["set"] == "corner" else -20.0, "the caliper clamps the disc: a short clunk", s)
            if a["wheel"] > 0.02 >= b["wheel"] and b.get("wheel_shown"):
                one_shot(at - 0.3, _seat(rng), -12.0, "the wheel slides over the studs and seats: a scuff and a thunk", s)
            if a["plate_gap"] > TOUCH >= b["plate_gap"]:
                ev(at, "the plate meets the disc: the grind starts", s)
            if (a["tab_gap"] > TOUCH or a["tab_h"] <= 2e-4) and b["tab_gap"] <= TOUCH and b["tab_h"] > 2e-4 and abs(b["omega"]) > 0.3:
                ev(at, "the tab meets the disc: the squeal starts", s)
    for s in segs:
        sh = s["shot"]
        if sh["set"] == "bench":
            one_shot(s["t0"] + 0.06, _tap(rng), -20.0, "a pad set down on the bench: a dull tap", s)
        for key, val in (sh.get("fx") or {}).items():
            if key == "circle":
                at = _when(s, val[0])
                _place(hits, at, _marker(0.34, rng), db(-27))
                ev(at, "a marker's squeak: the circle", s)
        if sh.get("out") in ("whip", "zoom"):
            at = s["t1"] - 0.12
            _place(hits, at, _whoosh(0.35, rng, 500, 7000), db(-26))
            ev(at, f"a whoosh: the {sh['out']} cut", s)
    ev(0.0, "steel on steel from frame 1: the grind and the sparks' crackle already going (the loop's end runs into it)")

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
