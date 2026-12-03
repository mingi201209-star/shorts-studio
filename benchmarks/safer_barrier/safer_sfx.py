"""EP.45 sound design (pure numpy, deterministic), built like EP.13-EP.44's. For now the opening only (it is EP.44's teaser).
The opening is in slow motion, so its sound is too: deep and stretched.
- before the hit: the car's V8 at full song, slowed to a low growl, the crowd's roar behind;
- "hits": a deep boom and the steel's crunch, a metal shriek as the corner scrapes the tubes, the sparks' crackle;
- the replay from above the barrier: the hit again, closer: a second boom, the foam's dull thud;
- the slide: the scrape fading, the crowd rising;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.launch_deluge.launch_sfx import _crackle
from benchmarks.safer_barrier import safer_timeline as tl


def _engine(n: int, f0: float, rng) -> np.ndarray:
    t = np.arange(n) / SR
    wob = 1.0 + 0.01 * np.sin(2 * np.pi * 3.1 * t)
    ph = 2 * np.pi * np.cumsum(f0 * wob) / SR
    tone = sum((0.9 / k) * np.sin(k * ph + 0.3 * k) for k in (1, 2, 3, 4, 6, 8))
    return tone * (0.7 + 0.3 * _band_noise(n, 20, 90, rng)) + 0.3 * _band_noise(n, 60, 900, rng)


def _hit(rng) -> np.ndarray:
    k = int(2.6 * SR)
    boom = _band_noise(k, 18, 160, rng) * _env(k, 0.004, 1.1)
    crunch = _band_noise(k, 300, 4000, rng) * _env(k, 0.002, 0.35)
    t = np.arange(k) / SR
    shriek = np.sin(2 * np.pi * np.cumsum(900 - 300 * t) / SR) * _env(k, 0.05, 0.9) * 0.25
    return boom + 0.7 * crunch + shriek


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4545)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    crowd = _band_noise(n_samples, 300, 3500, rng) * (0.8 + 0.2 * _band_noise(n_samples, 0.5, 3, rng))
    hit = tl.hits_at()
    swell = np.clip((t_film - hit) / 2.0, 0.0, 1.0)
    bed = db(-30) * (0.7 + 0.6 * swell) * crowd
    events.append({"film_s": 0.0, "sound": "the crowd's roar behind", "segment": "A1-hit"})
    eng = _engine(n_samples, 38.0, rng)                       # the V8 slowed ten times: a deep growl
    fade = np.clip(1.0 - (t_film - hit) / 1.2, 0.25, 1.0)
    bed += db(-17) * eng * fade
    events.append({"film_s": 0.0, "sound": "the V8 flat out, slowed to a deep growl", "segment": "A1-hit"})
    fx = np.zeros(n_samples)
    _place(fx, hit, _hit(rng), db(-4))
    events.append({"film_s": round(hit, 3), "sound": "the hit: a deep boom, the steel's crunch, a metal shriek", "segment": "A1-hit"})
    i0 = int(hit * SR)
    fx[i0:] += db(-24) * _crackle(n_samples - i0, rng, int(60 * (n_samples - i0) / SR)) * np.exp(-(t_film[i0:] - hit) / 2.5)
    for s in segs[1:]:
        if s["label"] == "A2-foam":
            at = s["t0"] + (0.0 - s["flags"]["replay"]) / tl.SLOW
            _place(fx, at, _hit(rng), db(-6))
            k = int(0.8 * SR)
            _place(fx, at + 0.05, _band_noise(k, 40, 300, rng) * _env(k, 0.01, 0.3), db(-12))
            events.append({"film_s": round(at, 3), "sound": "the replay: the hit again, the foam's dull thud", "segment": s["label"]})
        else:
            i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
            fx[i0:i1] += db(-22) * _band_noise(i1 - i0, 1500, 7000, rng) * np.linspace(1.0, 0.4, i1 - i0)
            events.append({"film_s": round(s["t0"], 3), "sound": "the slide: the scrape fading, the crowd rising", "segment": s["label"]})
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
