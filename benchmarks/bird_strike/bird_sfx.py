"""EP.40 sound design (pure numpy, deterministic), built like EP.13-EP.39's. For now the opening only (it is EP.39's teaser):
- the engine at takeoff power in slow motion: a deep roar, and the fan's buzz (its blades passing, pitched down with the slow
  motion);
- the air rushing past;
- the goose's honk, slowed and deep, as it flies at the intake;
- inside the intake: each blade's whoosh going by (slow enough to count), a rising tension tone, cut dead a moment before the hit;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.bird_strike import bird_motion as m
from benchmarks.bird_strike import bird_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, pitch_of, write_wav


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4040)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        scale = s["time_scale"]
        p = pitch_of(abs(scale))
        sim = s["sim0"] + (seg_t - s["t0"]) * scale
        roar = _band_noise(n, 30, 500 * p + 60, rng)
        bpf = m.BLADES * m.N1_RPM / 60.0 * scale                      # blade passing, slowed (Hz)
        buzz_f = 55.0 + 260.0 * p
        ph = np.cumsum(np.full(n, buzz_f)) / SR
        buzz = np.sign(np.sin(2 * np.pi * ph)) * 0.4 + np.sin(4 * np.pi * ph)
        wind = _band_noise(n, 300 * p + 80, 5000 * p + 400, rng)
        if s["label"] == "A1-goose":
            bed[i0:i1] += db(-12) * roar + db(-24) * buzz + db(-20) * wind
            events.append({"film_s": round(s["t0"], 3), "sound": "the engine's roar and the fan's buzz in slow motion, the air rushing", "segment": s["label"]})
            k = int(1.1 * SR)
            tt = np.arange(k) / SR
            f = 140 + 60 * np.exp(-tt / 0.25)
            honk = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sin(4 * np.pi * np.cumsum(f) / SR + 0.3) + 0.3 * _band_noise(k, 200, 1600, rng)) * _env(k, 0.04, 0.45)
            _place(hits, 0.55, honk, db(-13))
            events.append({"film_s": 0.55, "sound": "the goose honks, slowed and deep", "segment": s["label"]})
        else:
            whoosh = np.zeros(n)
            k = int(0.09 * SR)
            w = _band_noise(k, 150, 2500, rng) * _env(k, 0.02, 0.03)
            period = 1.0 / max(bpf, 1e-3)
            at = 0.0
            while at < (s["t1"] - s["t0"]):
                _place(whoosh, at, w, 1.0)
                at += period
            rise = np.clip((seg_t - s["t0"]) / (s["t1"] - s["t0"]), 0, 1)
            tone = np.sin(2 * np.pi * np.cumsum(70 + 90 * rise) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(140 + 180 * rise) / SR)
            cut = (seg_t < s["t1"] - 0.12).astype(float)
            bed[i0:i1] += cut * (db(-16) * roar + db(-12) * whoosh + db(-22) * rise * tone + db(-26) * wind)
            events.append({"film_s": round(s["t0"], 3), "sound": f"inside the intake: each blade's whoosh going by ({bpf:.1f} a second), a rising tone, cut before the hit", "segment": s["label"]})
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
    while k < t_film[-1] - 0.12:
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
