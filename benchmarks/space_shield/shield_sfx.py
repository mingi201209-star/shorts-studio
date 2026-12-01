"""EP.42 sound design (pure numpy, deterministic), photoreal remake (owner, 2026-12-01: realism; space is silent, so the film is
heard as if from inside the station):
- the station's interior hum (fans and pumps: 60/120 Hz and a broadband air hiss), always under everything;
- a hit, heard through the hull: a sharp metallic tick and a low thump (no whistle in vacuum);
- the slow-motion shield shots: the tick stretched into a deep boom, the molten spray's hiss, a soft heavy thud as the cloth catches it;
- the race: only the hum and a faint rising tone (no air, no whoosh);
- the thruster burn: the deep rumble astronauts hear through the structure;
- the channel's low pulse and drone.
The opening (frames 0-123) is what EP.41's teaser uses."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.space_shield import shield_motion as m
from benchmarks.space_shield import shield_timeline as tl


def _hum(n, t, rng):
    return db(-24) * (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t) + 0.2 * np.sin(2 * np.pi * 241 * t)) + db(-27) * _band_noise(n, 200, 4000, rng)


def _tick(rng, k_s=0.5):
    k = int(k_s * SR)
    tt = np.arange(k) / SR
    ring = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((1830, 1.0), (2950, 0.6), (4400, 0.35))) * _env(k, 0.0003, 0.06)
    thump = _band_noise(k, 30, 260, rng) * _env(k, 0.002, 0.18)
    return 0.7 * ring + thump


def _boom(rng, k_s=1.4):
    k = int(k_s * SR)
    return _band_noise(k, 22, 600, rng) * _env(k, 0.02, 0.55) + 0.35 * _band_noise(k, 1500, 7000, rng) * _env(k, 0.01, 0.2)


def render_segments(segs, n_samples: int, rng) -> tuple[np.ndarray, list]:
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in segs:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        seg_t = t_film[i0:i1]
        scale = s["time_scale"] or 1.0
        v, fl = s["variant"], s["flags"]
        bed[i0:i1] += _hum(n, seg_t, rng)
        events.append({"film_s": round(s["t0"], 3), "sound": "the station's interior hum", "segment": s["label"]})
        at_hit = s["t0"] + (0.0 - s["sim0"]) / scale if s["sim0"] < 0.0 < s["sim1"] else None
        if v == "iss" and at_hit is not None:
            _place(hits, at_hit, _tick(rng), db(-7))
            events.append({"film_s": round(at_hit, 3), "sound": "the hit through the hull: a metallic tick and a thump", "segment": s["label"]})
        if v == "whipple":
            if at_hit is not None:
                _place(hits, at_hit, _boom(rng), db(-8))
                events.append({"film_s": round(at_hit, 3), "sound": "the junk punches the bumper, slowed: a deep boom", "segment": s["label"]})
            j0 = max(0, int(((at_hit if at_hit is not None else s["t0"]) - s["t0"]) * SR))
            if s["sim1"] > 0:
                hiss = np.zeros(n)
                hiss[j0:] = _band_noise(n - j0, 2500, 11000, rng) * np.exp(-np.arange(n - j0) / SR / 0.9)
                bed[i0:i1] += db(-19) * hiss
                events.append({"film_s": round(s["t0"] + j0 / SR, 3), "sound": "the molten spray's hiss", "segment": s["label"]})
            reach = m.STUFF_X / m.CLOUD_V_AXIAL
            if s["sim0"] <= reach < s["sim1"]:
                at = s["t0"] + (reach - s["sim0"]) / scale
                kt = int(0.7 * SR)
                _place(hits, at, _band_noise(kt, 25, 220, rng) * _env(kt, 0.01, 0.25), db(-11))
                events.append({"film_s": round(at, 3), "sound": "a heavy soft thud: the cloth catches the spray", "segment": s["label"]})
        if v == "race":
            rise = np.clip((seg_t - s["t0"]) / (s["t1"] - s["t0"]), 0, 1)
            bed[i0:i1] += db(-30) * np.sin(2 * np.pi * np.cumsum(220 + 500 * rise) / SR)
            events.append({"film_s": round(s["t0"], 3), "sound": "a faint rising tone (no air, no whoosh)", "segment": s["label"]})
        if fl.get("burn"):
            ramp = np.clip((seg_t - s["t0"]) / 0.25, 0, 1)
            bed[i0:i1] += db(-15) * ramp * _band_noise(n, 20, 180, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the thrusters' deep rumble through the structure", "segment": s["label"]})
        if fl.get("shrug"):
            k = int(0.25 * SR)
            _place(hits, s["t0"] + 0.25, np.sin(2 * np.pi * 660 * np.arange(k) / SR) * _env(k, 0.003, 0.1), db(-24))
            events.append({"film_s": round(s["t0"] + 0.25, 3), "sound": "a small 'ding'", "segment": s["label"]})
    return bed + hits, events


def _pulse(n_samples, t0=0.0):
    t_film = np.arange(n_samples) / SR
    beat = 60.0 / 96.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = math.ceil(t0 / beat) * beat if t0 else 0.0
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    drone[: int(t0 * SR)] = 0.0
    return db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    out, events = render_segments(tl.segments(opening_only=True), n_samples, np.random.default_rng(4242))
    out = out + _pulse(n_samples)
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


# ---------------------------------------------------------------------------------------------------------------- the whole film
from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    out, events = render_segments(tl.segments()[tl.OPENING_ROWS:], n_samples, np.random.default_rng(4243))
    return out + _pulse(n_samples, tl.opening_end()), events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -5.0, target_lufs: float = -15.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    narr = read_wav(narration_wav)
    n = int(round(seconds * SR))
    narr = np.pad(narr, (0, max(0, n - len(narr))))[:n]
    n_open = int(round(tl.opening_end() * SR))
    fx = np.zeros(n)
    head, ev0 = render_opening(n_open)
    fx[:n_open] = head
    rest, ev1 = render_rest(n)
    fx += rest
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
    for b in tl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
