"""EP.56 sound design (pure numpy, deterministic). Every sound comes from the shot's own state: at the car a street's light wind and
far traffic, inside it the cabin's low hum; the glass lifting off its bead with a sticky peel and a creak; the sun's rays as a thin
high shimmer, the bead ageing with a dry crackle; where the band stops the rays, a soft tick for each. At the furnace its roar, the
glass ticking as it heats and a low groan as it sags over the ring; in front of the stripe board a quiet room, a glassy shimmer for the
waves. The channel's reveal sting on the reveal (F2-oven), a low pulse and drone under it all. Frame 0 carries the first 0.4 s alone:
the cabin's low hum."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.frit import frit_timeline as tl
from benchmarks.pedal.pedal_sfx import _crackle, _knock
from benchmarks.signature_sting import RISE_S, reveal_sting


def _shimmer(n, rng):
    t = np.arange(n) / SR
    tone = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((2637.0, 3136.0, 3951.0))) / 3
    return (0.6 * tone + 0.4 * _band_noise(n, 5000, 11000, rng)) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.0 * t)) * _env(n, 0.15, 0.2)


def _peel(n, rng):
    t = np.arange(n) / SR
    return _band_noise(n, 300, 4000, rng) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 23 * t))) * _env(n, 0.05, 0.15)


def _groan(n):
    t = np.arange(n) / SR
    f = 70 - 20 * t / max(t[-1], 1e-6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.4 * np.sin(2.01 * ph)) * _env(n, 0.3, 0.4)


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5656)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    fx = np.zeros(n_samples)
    events = []

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})
    for s in tl.segments():
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        dur = s["t1"] - s["t0"]
        inside = s["cam_a"]["mode"] == "w" or s["cam_a"]["loc"][2] < 0
        if sc["set"] == "wind":
            if inside:
                bed[i0:i1] += db(-40) * _band_noise(n, 60, 400, rng) + db(-50) * _band_noise(n, 400, 3000, rng)
            else:
                bed[i0:i1] += db(-38) * _band_noise(n, 150, 3000, rng) + db(-44) * _band_noise(n, 40, 250, rng)
        elif sc["set"] == "oven":
            bed[i0:i1] += db(-32) * _band_noise(n, 40, 300, rng) + db(-40) * _band_noise(n, 300, 1500, rng)
        else:
            bed[i0:i1] += db(-46) * _band_noise(n, 80, 900, rng)
        if s["t0"] == 0.0:
            ev(0.0, "frame 0: the cabin's low hum (alone for the first 0.4 s)", s)
        lift = sc.get("lift")
        if isinstance(lift, tuple):
            k = int(0.7 * dur * SR)
            _place(fx, s["t0"] + 0.1 * dur, _peel(k, rng), db(-16))
            _place(fx, s["t0"] + 0.15 * dur, _knock(rng, 110, 0.06, 0.3), db(-18))
            ev(s["t0"] + 0.1 * dur, "the glass peeling off its bead, a creak", s)
        if sc.get("beam"):
            _place(fx, s["t0"], _shimmer(n, rng), db(-26))
            ev(s["t0"], "the sun's rays: a thin shimmer", s)
        if isinstance(sc.get("bead"), tuple):                            # the nozzle squeezing the bead out: a wet, ribbed squelch
            k = int(0.9 * dur * SR)
            _place(fx, s["t0"] + 0.05 * dur, _peel(k, rng) * 0.8 + 0.4 * _band_noise(k, 80, 400, rng) * _env(k, 0.05, 0.1), db(-16))
            ev(s["t0"] + 0.05 * dur, "the nozzle squeezing out the bead", s)
        if isinstance(sc.get("paint"), tuple):                           # the squeegee dragging the enamel across the glass
            k = int(0.85 * dur * SR)
            _place(fx, s["t0"] + 0.05 * dur, _band_noise(k, 600, 5000, rng) * _env(k, 0.04, 0.12), db(-18))
            ev(s["t0"] + 0.05 * dur, "the squeegee sweeping the paint on", s)
        if sc.get("visors") and isinstance(sc.get("visors"), tuple):
            for k in range(2):
                _place(fx, s["t0"] + 0.25 * dur + 0.15 * k, _knock(rng, 160, 0.03, 0.15), db(-18))
            ev(s["t0"] + 0.25 * dur, "the sun visors flipping down", s)
        if isinstance(sc.get("age"), tuple):
            fx[i0:i1] += db(-26) * _crackle(n, rng, 60.0) * np.linspace(0.2, 1.0, n)
            ev(s["t0"], "the bead drying and cracking", s)
        if sc.get("overlay") == "uv_block":
            for k in range(4):
                at = s["t0"] + 0.15 + 0.12 * k
                _place(fx, at, _knock(rng, 900 + 150 * k, 0.012, 0.08), db(-24))
            ev(s["t0"] + 0.15, "the rays stopped at the band: soft ticks", s)
        if sc["set"] == "oven":
            k = 0.0
            while k < dur:
                if rng.random() < 0.6:
                    _place(fx, s["t0"] + k, _knock(rng, rng.uniform(1800, 3200), 0.008, 0.06), db(-28))
                k += 0.23
            ev(s["t0"], "the glass ticking as it heats", s)
            if isinstance(sc.get("sag"), tuple):
                _place(fx, s["t0"] + 0.1 * dur, _groan(int(0.8 * dur * SR)), db(-20))
                ev(s["t0"] + 0.1 * dur, "a low groan as the glass sags over the ring", s)
        if sc["set"] == "lens" and sc.get("warped"):
            _place(fx, s["t0"], _shimmer(int(min(dur, 1.2) * SR), rng), db(-28))
            ev(s["t0"], "a glassy shimmer over the waves", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
    beat = 60.0 / 100.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.4
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    return bed + fx, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -6.0, target_lufs: float = -15.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    fx, events = render(n)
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
    worst = 99.0
    for b in tl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(events), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}


if __name__ == "__main__":
    import sys
    out = Path(sys.argv[1])
    print(build(tl.AUDIO_DIR / "narration.wav", out, tl.frame_count() / tl.FPS))
    print("\n".join(f"{e['film_s']:6.2f} {e['segment']:14s} {e['sound']}" for e in json.loads((out / "sfx-events.json").read_text())))
