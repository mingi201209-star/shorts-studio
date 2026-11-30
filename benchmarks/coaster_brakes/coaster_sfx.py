"""EP.38 sound design (pure numpy, deterministic), built like EP.13-EP.37's. For now the opening only (it is EP.37's teaser):
- the train's wheels roaring and rattling over the rail joints, following its speed (pitched with the slow motion);
- the wind rushing past the riders;
- the park's power going out: a heavy contactor clunk and the lamps' mains hum dying away;
- each fin entering the magnets: a deep rising whir that falls in pitch as the train slows (eddy currents make no contact noise,
  so this is the hum of the fin's vibration and the air);
- the channel's low pulse and drone under it all.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.coaster_brakes import coaster_motion as m
from benchmarks.coaster_brakes import coaster_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, pitch_of, write_wav


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(3838)
    segs = tl.segments()
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        if i1 <= i0:
            continue
        seg_t = t_film[i0:i1]
        scale = (s["sim1"] - s["sim0"]) / (s["t1"] - s["t0"])
        p = pitch_of(abs(scale))
        sim = s["sim0"] + (seg_t - s["t0"]) * scale
        v = np.array([m.state(x)["speed"] for x in sim[::400]])
        v = np.interp(np.arange(i1 - i0), np.arange(0, i1 - i0, 400)[:len(v)], v)
        u = np.clip(v / m.V0, 0, 1)
        roar = _band_noise(i1 - i0, 60 * p + 30, 900 * p + 120, rng)
        joints = np.zeros(i1 - i0)
        s_front = np.array([m.state(x)["s"] for x in sim[::400]])
        s_front = np.interp(np.arange(i1 - i0), np.arange(0, i1 - i0, 400)[:len(s_front)], s_front)
        cross = np.nonzero(np.diff(np.floor(s_front / m.JOINT_PITCH)) != 0)[0]
        for c in cross:
            _place(joints, c / SR, _band_noise(int(0.05 * SR), 300 * p + 80, 3000 * p + 300, rng) * _env(int(0.05 * SR), 0.001, 0.015), 1.0)
        wind = _band_noise(i1 - i0, 400 * p + 100, 6000 * p + 400, rng)
        bed[i0:i1] += u * (db(-14) * roar + db(-18) * joints + db(-24) * wind)
        events.append({"film_s": round(s["t0"], 3), "sound": "wheels roar and rattle over the rail joints, wind rushes past", "segment": s["label"]})
        if s["flags"].get("fin"):
            braking = (sim >= 0).astype(float)
            whir_f = 70 * p + 110 * u
            ph = np.cumsum(whir_f) / SR
            whir = (np.sin(2 * np.pi * ph) + 0.5 * np.sin(4 * np.pi * ph + 0.3)) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * seg_t))
            fade = np.clip(np.cumsum(braking) / (0.15 * SR), 0, 1)
            bed[i0:i1] += db(-13) * whir * fade * u
            if braking.any():
                at = s["t0"] + (0.0 - s["sim0"]) / scale
                events.append({"film_s": round(at, 3), "sound": "the first fin meets the magnets: a deep rising whir", "segment": s["label"]})
    # the power cut: a contactor clunk, the lamps' hum stops
    seg0 = segs[0]
    at = seg0["t0"] + (tl.POWER_OFF_T - seg0["sim0"]) / ((seg0["sim1"] - seg0["sim0"]) / (seg0["t1"] - seg0["t0"]))
    hum = 0.5 * np.sin(2 * np.pi * 60 * t_film) + 0.3 * np.sin(2 * np.pi * 120 * t_film)
    bed += db(-30) * hum * np.clip((at - t_film) / 0.08, 0, 1)
    _place(hits, at, impact(0.35, rng, heavy=1.2), db(-12))
    events.append({"film_s": round(at, 3), "sound": "the park's power cuts out: a heavy clunk, the lamps' hum dies", "segment": seg0["label"]})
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
    out = bed + hits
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))
