"""Long-form 2 sound design (pure numpy, deterministic): every shot's set and kind gets its own bed and the events its picture shows,
timed from the same numbers the sets animate with; under it all a quiet low drone that changes chord with the chapters.
- entry: the shock layer's roar (low band noise scaled with the glow), the structure's buzz, a crackle of charring on the close shots;
  the skip's coast drops it to a hush and it returns;
- space: near silence (a faint low hum); separation: the bolts' thump and a clank; the turn: thruster puffs;
- cabin: room tone, during entry a deep rumble and rattle;  lab: hangar air and lights' hum, the scanner's whine;
- cut: a sizzle and fine crackle; "pop": a sharp crack;  arcjet: the jet's roar, its crack;
- skip: a far, airy swell;  ground: desert wind;  lake: the water lapping, a plink on each touch of the stone;
- chutes: wind rush; the cover's pop; the drogues' and mains' snap and whoomp as they fill;
- ocean: waves; the splash's thump and spray; the boats' outboards; the ship's machinery hum."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.lf02_moon import timeline as tl
from benchmarks.lf02_moon.model import STONE_HOPS as HOPS

CHORDS = [(55.0, 82.4), (49.0, 73.4), (55.0, 82.4), (41.2, 61.7), (46.2, 69.3), (49.0, 73.4), (55.0, 82.4), (41.2, 61.7), (55.0, 82.4)]


def _bed(n, lo, hi, rng, level_db, wob=0.0):
    x = _band_noise(n, lo, hi, rng)
    if wob:
        t = np.arange(n) / SR
        x *= 1.0 + wob * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 6))
    return db(level_db) * x


def _fade(x, s=0.08):
    k = min(len(x) // 2, int(s * SR))
    if k > 0:
        r = np.linspace(0, 1, k)
        x[:k] *= r
        x[-k:] *= r[::-1]
    return x


def _thump(rng, f0=55.0, dur=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 2.0 * np.exp(-t / 0.03))) / SR) * _env(n, 0.002, dur * 0.35) + 0.4 * _band_noise(n, 200, 3000, rng) * _env(n, 0.001, 0.05)


def _snap(rng, dur=0.5):
    n = int(dur * SR)
    return _band_noise(n, 300, 6000, rng) * _env(n, 0.001, 0.06) + 0.6 * _band_noise(n, 60, 400, rng) * _env(n, 0.01, dur * 0.4)


def _crackle(n, rng, count, lo=1500, hi=9000):
    out = np.zeros(n)
    if n < 4000:
        return out
    for k in rng.integers(0, n - 2000, count):
        kk = int(rng.integers(150, 1200))
        out[k:k + kk] += _band_noise(kk, lo, hi, rng) * _env(kk, 0.0004, 0.008) * rng.uniform(0.3, 1.0)
    return out


def segment_sound(s: dict, rng) -> tuple[np.ndarray, list]:
    n = int(round((s["t1"] - s["t0"]) * SR))
    L = n / SR
    st, kind = s["set"], s["kind"]
    x = np.zeros(n)
    ev = []
    t = np.arange(n) / SR
    if st == "entry":
        if kind == "ei":
            g = np.full(n, 0.0) if s["params"].get("glow") != "rise" else np.linspace(0.0, 0.35, n)
        elif kind == "refall":
            u = t / L
            g = np.where(u < 0.75, 1.0 - 0.7 * np.sin(np.pi * np.minimum(1.0, u / 0.75)), 0.3 + 0.7 * np.clip((u - 0.75) / 0.2, 0, 1))
        elif kind in ("flare",):
            g = np.linspace(0.45, 1.0, n)
        else:
            g = np.ones(n)
        close = kind in ("shield", "flare", "standoff", "hot", "shield_face", "plasma_close")
        x += _bed(n, 25, 380, rng, -21 if close else -23) * g + _bed(n, 400, 2500, rng, -34) * g
        x += db(-31) * np.sin(2 * np.pi * 47 * t + 0.8 * np.sin(2 * np.pi * 6.3 * t)) * g
        if close:
            x += db(-29) * _crackle(n, rng, int(30 * L)) * g
        if kind == "ei":
            x += _bed(n, 80, 600, rng, -40, wob=0.5)
        ev.append("the shock layer's roar")
    elif st == "space":
        x += _bed(n, 30, 160, rng, -42)
        if kind == "sep":
            _place(x, 0.1 * L, _thump(rng, 48.0, 0.9), db(-10))
            _place(x, 0.13 * L, _snap(rng, 0.4), db(-18))
            ev.append("separation: the bolts' thump, a clank")
        if kind == "turn":
            for k in range(5):
                puff = _band_noise(int(0.25 * SR), 800, 7000, rng) * _env(int(0.25 * SR), 0.005, 0.08)
                _place(x, 0.2 + 0.45 * k, puff, db(-24))
            ev.append("thruster puffs")
        if kind in ("over_us", "inbound", "limb"):
            x += _bed(n, 60, 500, rng, -36, wob=0.6)
    elif st == "cabin":
        x += _bed(n, 40, 300, rng, -36) + db(-44) * np.sin(2 * np.pi * 120 * t)
        if kind == "glow":
            x += _bed(n, 20, 200, rng, -25, wob=0.4) + db(-34) * _crackle(n, rng, int(25 * L), 300, 2500)
            ev.append("the entry's rumble and rattle inside")
    elif st == "lab":
        x += _bed(n, 50, 400, rng, -38) + db(-46) * np.sin(2 * np.pi * 60 * t)
        if kind == "scan":
            x += db(-34) * np.sin(2 * np.pi * (880 + 30 * np.sin(2 * np.pi * 0.5 * t)) * t)
            ev.append("the scanner's whine")
        if kind == "reveal":
            _place(x, 0.0, _thump(rng, 40.0, 2.5), db(-16))
            ev.append("a low hit on the reveal")
    elif st == "cut":
        x += _bed(n, 2000, 9000, rng, -36) + db(-26) * _crackle(n, rng, int(60 * L))
        if kind == "pop":
            _place(x, 0.45 * L, _snap(rng, 0.6), db(-10))
            ev.append("the char's crack and pop")
    elif st == "arcjet":
        x += _bed(n, 60, 6000, rng, -25) + _bed(n, 20, 120, rng, -26)
        if kind == "crack":
            _place(x, 0.7 * L, _snap(rng, 0.5), db(-12))
    elif st == "skip":
        x += _bed(n, 80, 900, rng, -32, wob=0.8) * np.sin(np.pi * np.clip(t / L, 0, 1))
    elif st == "ground":
        x += _bed(n, 100, 1500, rng, -34, wob=0.8)
    elif st == "lake":
        x += _bed(n, 150, 2500, rng, -34, wob=0.6)
        for ta, _ in HOPS:
            pl = np.sin(2 * np.pi * 1200 * np.arange(int(0.15 * SR)) / SR) * _env(int(0.15 * SR), 0.001, 0.03) + 0.5 * _band_noise(int(0.15 * SR), 800, 6000, rng) * _env(int(0.15 * SR), 0.001, 0.02)
            _place(x, (0.4 + ta) / 0.75, pl, db(-16))
        ev.append("plinks as the stone touches")
    elif st == "chutes":
        x += _bed(n, 100, 2000, rng, -24, wob=0.4)
        times = {"fbc": [(0.15, "pop")], "drogue": [(0.1, "snap"), (0.12, "snap")], "pilot": [(0.05, "snap"), (0.45, "whoomp")],
                 "mains_wide": [], "under": [], "fall": []}[kind]
        for u0, what in times:
            _place(x, u0 * L, _thump(rng, 70.0, 0.5) if what == "pop" else (_snap(rng, 0.7) if what == "snap" else _thump(rng, 35.0, 1.8)), db(-12))
            ev.append(f"{kind}: {what}")
        if kind in ("drogue", "pilot", "mains_wide", "under"):
            flap = _band_noise(n, 80, 900, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t))
            x += db(-30) * flap
    elif st == "ocean":
        x += _bed(n, 60, 1200, rng, -26, wob=0.7)
        if kind == "splash":
            k = int(0.35 * L * SR)
            _place(x, 0.35 * L, _thump(rng, 38.0, 1.6), db(-8))
            sp = _band_noise(int(1.8 * SR), 500, 9000, rng) * _env(int(1.8 * SR), 0.01, 0.6)
            _place(x, 0.35 * L, sp, db(-14))
            ev.append("the splash")
        if kind in ("divers", "ship"):
            x += db(-30) * np.sin(2 * np.pi * 95 * t) * (0.6 + 0.4 * _band_noise(n, 2, 20, rng)) + _bed(n, 200, 1500, rng, -36)
            ev.append("outboard motors")
        if kind in ("ship", "well_deck"):
            x += _bed(n, 30, 140, rng, -26)
            ev.append("the ship's machinery")
        if kind == "descent":
            x += _bed(n, 100, 2000, rng, -28)
    return _fade(x), ev


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(2022)
    out = np.zeros(n_samples)
    events = []
    for s in tl.segments():
        x, ev = segment_sound(s, rng)
        _place(out, s["t0"], x, 1.0)
        events += [{"film_s": round(s["t0"], 3), "shot": s["label"], "sound": e} for e in ev]
    t = np.arange(n_samples) / SR
    drone = np.zeros(n_samples)
    for ci in range(len(tl.CHAPTERS)):
        ls = [x for x in tl.lines() if x["chapter"] == ci]
        a = 0.0 if ci == 0 else ls[0]["start"] - 1.5
        b = (ls[-1]["end"] + 1.5) if ci < len(tl.CHAPTERS) - 1 else n_samples / SR
        i0, i1 = int(a * SR), min(n_samples, int(b * SR))
        f1, f2 = CHORDS[ci]
        tt = t[i0:i1]
        seg = np.sin(2 * np.pi * f1 * tt) + 0.6 * np.sin(2 * np.pi * f2 * tt + 0.5) + 0.25 * np.sin(2 * np.pi * 2 * f2 * tt)
        drone[i0:i1] += _fade(seg * (0.75 + 0.25 * np.sin(2 * np.pi * 0.1 * tt)), 1.2)
    out += db(-33) * drone
    peak = np.max(np.abs(out)) + 1e-9
    if peak > db(-3):
        out *= db(-3) / peak
    return out, events


def build(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(round(tl.total_seconds() * SR))
    x, events = render(n)
    write_wav(out_dir / "sfx.wav", x)
    (out_dir / "sfx-events.json").write_text(json.dumps(events, indent=1))
    return {"seconds": round(n / SR, 3), "events": len(events)}


if __name__ == "__main__":
    import sys
    print(json.dumps(build(Path(sys.argv[1])), indent=1))
