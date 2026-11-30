"""EP.39 sound design (pure numpy, deterministic). For now the opening only (it is EP.38's teaser):
- outside: the typhoon's wind howling (gusting), rain hissing, a thunder crack on the lightning rolling away;
- inside: the storm muffled through the glass, the tower's frame creaking with the sway, the ball's dampers' low hydraulic hum
  following its speed;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, impact, write_wav
from benchmarks.tuned_damper import damper_motion as m
from benchmarks.tuned_damper import damper_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(3939)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in tl.segments():
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        seg_t = t_film[i0:i1]
        gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * seg_t + 1.0) * np.sin(2 * np.pi * 0.13 * seg_t)
        if s["variant"] == "storm":
            howl_f = 320 + 160 * gust
            howl = np.sin(2 * np.pi * np.cumsum(howl_f) / SR) * 0.3 + _band_noise(i1 - i0, 200, 1400, rng)
            bed[i0:i1] += db(-14) * gust * howl + db(-20) * _band_noise(i1 - i0, 3000, 12000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the typhoon's wind howls in gusts, rain hisses", "segment": s["label"]})
            at = tl.LIGHTNING[0]
            n = int(2.0 * SR)
            crack = _band_noise(n, 40, 4000, rng) * _env(n, 0.002, 0.6) + 0.5 * _band_noise(n, 30, 300, rng) * _env(n, 0.05, 1.2)
            _place(hits, at, crack, db(-6))
            events.append({"film_s": at, "sound": "a thunder crack, rolling away", "segment": s["label"]})
        else:
            bed[i0:i1] += db(-24) * gust * _band_noise(i1 - i0, 100, 700, rng)
            sim = s["sim0"] + (seg_t - s["t0"])
            v = np.abs(np.gradient(np.array([m.state(x)["ball_rel"] for x in sim[::200]]), 200 / SR))
            v = np.interp(np.arange(i1 - i0), np.arange(0, i1 - i0, 200)[:len(v)], v)
            hum = np.sin(2 * np.pi * 48 * seg_t) + 0.5 * np.sin(2 * np.pi * 96 * seg_t + 0.4)
            bed[i0:i1] += db(-18) * np.clip(v / 1.0, 0, 1) * hum
            for k in range(3):
                _place(hits, s["t0"] + 0.3 + 0.55 * k, _band_noise(int(0.12 * SR), 150, 900, rng) * _env(int(0.12 * SR), 0.01, 0.05), db(-24))
            events.append({"film_s": round(s["t0"], 3), "sound": "inside: the storm muffled, the frame creaks, the dampers hum", "segment": s["label"]})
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
