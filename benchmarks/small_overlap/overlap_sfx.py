"""EP.51 sound design (pure numpy, deterministic), built like EP.50's. The opening (EP.50's teaser) first. The opening is in deep
slow motion, so its sound is deep and stretched, and it alone carries the first 0.4 s (the voice comes in after it):
- frame 0: the corner meeting the trunk: a heavy low crunch of sheet metal and plastic, slowed; the tyres' roar under it;
- the trunk reaching the wheel: a deeper, harder bang, the wheel and its arm shoved back, metal tearing;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.moose.moose_sfx import _crunch, _thud
from benchmarks.small_overlap import overlap_motion as m
from benchmarks.small_overlap import overlap_timeline as tl


def _tear(rng, k_s=1.4) -> np.ndarray:
    k = int(k_s * SR)
    tt = np.arange(k) / SR
    squeal = np.sin(2 * np.pi * np.cumsum(420 + 160 * np.sin(2 * np.pi * 2.3 * tt)) / SR)
    return (0.4 * squeal + 0.7 * _band_noise(k, 300, 3000, rng)) * _env(k, 0.02, 0.6)


def film_at(seg: dict, t: float) -> float:
    fl = seg["flags"]
    if "replay" in fl:
        return seg["t0"] + (t - fl["replay"]) / fl["rate"]
    return (t - tl.SIM0) / tl.SLOW


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5151)
    segs = tl.segments()
    t_film = np.arange(n_samples) / SR
    events = []
    roar = _band_noise(n_samples, 50, 600, rng)
    bed = db(-22) * roar * np.clip(1.0 - t_film / 6.0, 0.25, 1.0)
    events.append({"film_s": 0.0, "sound": "the tyres' roar, slowed", "segment": "A1-corner"})
    fx = np.zeros(n_samples)
    wheel_t = m.summary("old")["wheel_t"]
    for s in segs:
        if s["label"] == "A1-corner":
            _place(fx, 0.0, _thud(rng, 2.0), db(-5))
            _place(fx, 0.02, _crunch(rng), db(-14))
            events.append({"film_s": 0.0, "sound": "the corner meets the trunk: a heavy low crunch", "segment": s["label"]})
        at = film_at(s, wheel_t)
        if s["t0"] <= at < s["t1"]:
            _place(fx, at, _thud(rng, 2.4), db(-3))
            _place(fx, at + 0.05, _tear(rng), db(-14))
            events.append({"film_s": round(at, 3), "sound": "the trunk reaches the wheel: a hard bang, metal tearing", "segment": s["label"]})
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    out = bed + fx + db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    peak = np.max(np.abs(out)) + 1e-9
    if peak > db(-3):
        out *= db(-3) / peak
    return out, events


def build_opening(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(round(tl.opening_end() * SR))
    fx, events = render_opening(n)
    write_wav(out_dir / "sfx.wav", fx)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    return {"seconds": round(n / SR, 3), "events": len(events)}


# ---- the rest of the film (after the frozen opening) ----
import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.moose.moose_sfx import _screech  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_v2(n_samples: int) -> tuple[np.ndarray, list]:
    """EP.51 v2 (one timeline, overlap_v2_timeline): each shot's moments placed where they fall in its slowed clock: the corner meeting
    the barrier's or the trunk's edge (a heavy crunch; frame 0's carries the first 0.4 s before the voice); the trunk reaching the wheel
    (the old car: a hard bang, metal tearing; the new: a lighter bang as the wheel turns away); the older test's run-up (tyres on
    concrete); the crushed car stopped on the tree (the engine ticking); the reveal, with the sting: the car scraping off the trunk and
    its tyres scrubbing as it rolls on; the channel's low pulse and drone under it all."""
    from benchmarks.small_overlap import overlap_v2_timeline as v2
    rng = np.random.default_rng(5153)
    t_film = np.arange(n_samples) / SR
    bed = db(-34) * _band_noise(n_samples, 150, 3000, rng)
    fx = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in v2.segments():
        sc = s["scene"]
        kind = sc["kind"]
        sm = m.summary(kind)
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        if sc["rate"] > 0:
            fx[i0:i1] += db(-24) * _band_noise(n, 50, 500, rng)                # the tyres' roar, slowed
            moments = [(0.0, "corner"), (sm["wheel_t"], "wheel")] + ([(sm["contact_ended"], "off")] if sm["contact_ended"] else [])
            for tb, what in moments:
                at = s["t0"] + (tb - sc["sim0"]) / sc["rate"]
                if what == "corner" and sc["sim0"] >= 0 and sc["sim0"] < 0.02 and s["t0"] == 0.0:
                    at = 0.0                                                # frame 0: the corner already in the edge
                if not s["t0"] <= at < s["t1"] - (0.2 if what == "off" else 0.0) or (sc.get("barrier") == "wide"):
                    continue
                if what == "corner":
                    _place(fx, at, _thud(rng, 2.0), db(-5))
                    _place(fx, at + 0.02, _crunch(rng), db(-13))
                    ev(at, "the corner meets the edge: a heavy low crunch", s)
                elif what == "wheel" and kind == "old":
                    _place(fx, at, _thud(rng, 2.4), db(-3))
                    _place(fx, at + 0.05, _tear(rng), db(-14))
                    ev(at, "the trunk reaches the wheel: a hard bang, metal tearing", s)
                elif what == "wheel":
                    _place(fx, at, _thud(rng, 1.6), db(-6))
                    ev(at, "the trunk reaches the wheel, which turns outward: a bang", s)
                else:
                    _place(fx, at, _tear(rng, 0.9), db(-16))
                    ev(at, "the car scrapes off the trunk", s)
            if sc.get("barrier") == "wide":
                ev(s["t0"], "the older test's run-up: tyres on concrete", s)
            if s.get("reveal"):
                _place(fx, s["t0"] + 0.5, _screech(rng, max(0.5, s["t1"] - s["t0"] - 0.6)), db(-22))
                ev(s["t0"] + 0.5, "the tyres scrubbing as the car rolls on past the tree", s)
        else:
            tick = (np.sin(2 * np.pi * 1.6 * (tt - s["t0"])) > 0.97).astype(float)
            fx[i0:i1] += db(-30) * tick * _band_noise(n, 1500, 5000, rng)
            ev(s["t0"], "stopped on the tree: the engine ticking", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    return bed + fx, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -6.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.small_overlap import overlap_v2_timeline as ftl
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    fx, ev1 = render_v2(n)
    ev0 = []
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
    (out_dir / "sfx-events.json").write_text(json.dumps(ev0 + ev1, indent=1))
    worst = 99.0
    for b in ftl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
