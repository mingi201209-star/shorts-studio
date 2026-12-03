"""EP.47 sound design (pure numpy, deterministic), built like EP.13-EP.46's. For now the opening only (it is EP.46's teaser).
The opening is in slow motion, so its sound is deep and stretched:
- before the hit: tyres sliding sideways on wet asphalt (a low, slowed screech), the engine revving out;
- "hits": a deep boom, the door's metal folding, the side windows bursting and their bits pattering down;
- the replay: the hit again, closer, the pole's dull ring;
- the car stopped: rain-wet quiet, a last few bits of glass, the lantern's electric hum;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.side_pole import pole_timeline as tl
from benchmarks.underride.under_sfx import _glass, _hit, _ring


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4747)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    hit = tl.hits_at()
    pre = np.clip(1.0 - (t_film - hit) / 0.25, 0.0, 1.0)
    screech = _band_noise(n_samples, 300, 1400, rng) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * t_film))
    engine = np.sin(2 * np.pi * np.cumsum(38.0 + 6.0 * np.clip(t_film / 1.2, 0, 1)) / SR)
    bed = db(-19) * pre * screech + db(-24) * pre * engine
    events.append({"film_s": 0.0, "sound": "tyres sliding sideways on wet asphalt, the engine revving out, slowed", "segment": "A1-hit"})
    fx = np.zeros(n_samples)
    _place(fx, hit, _hit(rng), db(-4))
    _place(fx, hit + 0.04, _glass(rng, 60), db(-10))
    events.append({"film_s": round(hit, 3), "sound": "the hit: a deep boom, the door folding, the side windows bursting", "segment": "A1-hit"})
    for s in segs[1:]:
        if s["label"] == "A2-above":
            at = s["t0"] + (0.0 - s["flags"]["replay"]) / s["flags"]["rate"]
            _place(fx, at, _hit(rng), db(-6))
            _place(fx, at + 0.03, _ring(190.0), db(-15))
            _place(fx, at + 0.05, _glass(rng, 30), db(-14))
            events.append({"film_s": round(at, 3), "sound": "the replay: the hit again, the pole's dull ring", "segment": s["label"]})
        else:
            i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
            hum = np.sin(2 * np.pi * 120.0 * t_film[i0:i1]) + 0.3 * np.sin(2 * np.pi * 240.0 * t_film[i0:i1])
            fx[i0:i1] += db(-34) * hum + db(-32) * _band_noise(i1 - i0, 1500, 7000, rng)
            _place(fx, s["t0"] + 0.15, _glass(rng, 12) * 0.4, db(-20))
            events.append({"film_s": round(s["t0"], 3), "sound": "the quiet after: the lantern's hum, the last bits of glass", "segment": s["label"]})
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))
