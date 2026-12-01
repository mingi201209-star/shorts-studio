"""EP.42 sound design (pure numpy, deterministic), built like EP.13-EP.41's. For now the opening only (it is EP.41's teaser):
- orbit: the station's hum (fans and pumps, heard as if inside), a soft airy bed;
- the chip: a rising, Doppler-like whistle as it streaks in (stylised: space is silent), cut by the hit's sharp crack;
- the slow-motion replay: a deep stretched boom as the fragment punches the bumper, the cloud's hissing spray, a thud on the wall;
- the channel's low pulse and drone.
The rest of the film's sound is added later without changing the opening's."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.space_shield import shield_motion as m
from benchmarks.space_shield import shield_timeline as tl


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4242)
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
        at_hit = s["t0"] + (0.0 - s["sim0"]) / scale
        bed[i0:i1] += db(-24) * (np.sin(2 * np.pi * 60 * seg_t) + 0.5 * np.sin(2 * np.pi * 120 * seg_t)) + db(-28) * _band_noise(n, 200, 3000, rng)
        events.append({"film_s": round(s["t0"], 3), "sound": "the station's hum, a soft airy bed", "segment": s["label"]})
        if s["label"] == "A1-orbit":
            k = int(at_hit * SR) - i0
            tt = np.arange(k) / SR
            f = 300 + 2400 * (tt / tt[-1]) ** 3
            whistle = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.linspace(0.05, 1.0, k) ** 2
            hits[i0:i0 + k] += db(-20) * whistle + db(-26) * _band_noise(k, 2000, 9000, rng) * np.linspace(0, 1, k) ** 3
            events.append({"film_s": round(s["t0"], 3), "sound": "the chip's rising whistle as it streaks in", "segment": s["label"]})
            kc = int(0.6 * SR)
            crack = _band_noise(kc, 150, 9000, rng) * _env(kc, 0.0005, 0.06) + 0.8 * _band_noise(kc, 40, 400, rng) * _env(kc, 0.002, 0.25)
            _place(hits, at_hit, crack, db(-6))
            events.append({"film_s": round(at_hit, 3), "sound": "the hit's sharp crack", "segment": s["label"]})
        else:
            kb = int(1.4 * SR)
            boom = _band_noise(kb, 25, 700, rng) * _env(kb, 0.02, 0.5) + 0.4 * _band_noise(kb, 1500, 7000, rng) * _env(kb, 0.01, 0.2)
            _place(hits, at_hit, boom, db(-8))
            events.append({"film_s": round(at_hit, 3), "sound": "the fragment punches the bumper, slowed: a deep boom", "segment": s["label"]})
            j0 = int((at_hit - s["t0"]) * SR)
            hiss = np.zeros(n)
            hiss[j0:] = _band_noise(n - j0, 3000, 11000, rng) * np.exp(-np.arange(n - j0) / SR / 0.7)
            bed[i0:i1] += db(-18) * hiss
            events.append({"film_s": round(at_hit, 3), "sound": "the cloud's hissing spray", "segment": s["label"]})
            wall_t = m.STANDOFF / m.CLOUD_V_AXIAL
            if s["sim0"] <= wall_t < s["sim1"]:
                at = s["t0"] + (wall_t - s["sim0"]) / scale
                kt = int(0.5 * SR)
                _place(hits, at, _band_noise(kt, 30, 300, rng) * _env(kt, 0.005, 0.15), db(-14))
                events.append({"film_s": round(at, 3), "sound": "a soft thud: the cloud lands on the wall", "segment": s["label"]})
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
