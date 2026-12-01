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


# ---------------------------------------------------------------------------------------------------------------- the whole film
import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import impact, limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, from the model and the shots: the supersonic tips' crackle, the hit (a thud per blade,
    slowed), the bent fan's limping hum, the tip's piece ringing off the case, the test cell's roar, the cannon's blast, the big bird's
    crunch and the run-down (a sigh, no fire), the flock's rattle, the cabin's hush."""
    rng = np.random.default_rng(4042)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    hit_t = m.CANNON_L / m.CANNON_V
    for s in tl.segments()[tl.OPENING_ROWS:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        fl = s["flags"]
        scale = s["time_scale"]
        p = pitch_of(abs(scale)) if scale else 1.0
        sim = s["sim0"] + (seg_t - s["t0"]) * scale
        if s["variant"] == "plane" and not fl.get("window"):
            bed[i0:i1] += db(-14) * _band_noise(n, 30, 400 * p + 60, rng) + db(-22) * _band_noise(n, 300 * p + 80, 4000 * p + 300, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "the engine's roar in slow motion", "segment": s["label"]})
        if fl.get("shock"):
            crack = _band_noise(n, 2000, 9000, rng) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 11 * seg_t)))
            bed[i0:i1] += db(-24) * crack
            events.append({"film_s": round(s["t0"], 3), "sound": "the supersonic tips' crackle (a buzz-saw)", "segment": s["label"]})
        if fl.get("slice"):
            for k in range(m.HIT_BLADES):
                tk = k * m.blade_passing_s()
                if s["sim0"] <= tk < s["sim1"]:
                    at = s["t0"] + (tk - s["sim0"]) / scale
                    _place(hits, at, impact(0.5, rng, heavy=0.6), db(-17))
                    events.append({"film_s": round(at, 3), "sound": f"blade {k + 1} cuts through: a slowed thud", "segment": s["label"]})
            if fl.get("bent"):
                hum = np.sin(2 * np.pi * np.cumsum(90 + 8 * np.sin(2 * np.pi * 3 * seg_t)) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * seg_t))
                bed[i0:i1] += db(-18) * hum
                events.append({"film_s": round(s["t0"], 3), "sound": "the bent fan's limping hum", "segment": s["label"]})
        if fl.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            events.append({"film_s": round(s["t0"], 3), "sound": "signature reveal sting", "segment": s["label"]})
        if fl.get("frag"):
            caught = [x for x in np.arange(s["sim0"], s["sim1"], 1e-5) if m.fragment(x)["caught"]]
            if caught and s["sim0"] < caught[0]:
                at = s["t0"] + (caught[0] - s["sim0"]) / scale
                k = int(1.2 * SR)
                ring = sum(np.sin(2 * np.pi * f * np.arange(k) / SR) * a for f, a in ((620, 1.0), (1480, 0.5), (2730, 0.3))) * _env(k, 0.001, 0.35)
                _place(hits, at, ring + 0.6 * _band_noise(k, 500, 6000, rng) * _env(k, 0.001, 0.05), db(-12))
                events.append({"film_s": round(at, 3), "sound": "the tip's piece rings off the case and stops", "segment": s["label"]})
            bed[i0:i1] += db(-30) * _band_noise(n, 40, 300, rng)
        if s["variant"] == "cell":
            wrecked = fl.get("wreck")
            rpm = np.array([m.fan_rpm_cell(x, hit_t if wrecked else None) for x in sim[::400]])
            rpm = np.interp(np.arange(n), np.arange(0, n, 400)[:len(rpm)], rpm) / m.N1_RPM
            roar_p = p if scale < 0.5 else 1.0
            bed[i0:i1] += rpm * (db(-13) * _band_noise(n, 30, 600 * roar_p + 60, rng) + db(-20) * np.sin(2 * np.pi * np.cumsum(110 * roar_p * rpm + 30) / SR))
            events.append({"film_s": round(s["t0"], 3), "sound": "the test cell: the engine roaring at takeoff power, echoing", "segment": s["label"]})
            if fl.get("cannon") and s["sim0"] <= 0.0 < s["sim1"] + 1e-9:
                k = int(0.8 * SR)
                blast = _band_noise(k, 60, 5000, rng) * _env(k, 0.002, 0.18)
                _place(hits, s["t0"] + (0.0 - s["sim0"]) / scale, blast, db(-8))
                events.append({"film_s": round(s["t0"], 3), "sound": "the air cannon's blast", "segment": s["label"]})
            if fl.get("cannon") and s["sim0"] <= hit_t < s["sim1"]:
                at = s["t0"] + (hit_t - s["sim0"]) / scale
                _place(hits, at, impact(0.45, rng, heavy=1.0), db(-9))
                events.append({"film_s": round(at, 3), "sound": "the big bird hits: a heavy crunch and clatter", "segment": s["label"]})
            if fl.get("smoke"):
                k = n
                sigh = _band_noise(k, 80, 900, rng) * np.linspace(1.0, 0.2, k)
                bed[i0:i1] += db(-20) * sigh
                events.append({"film_s": round(s["t0"], 3), "sound": "the wrecked engine sighing down (no fire)", "segment": s["label"]})
            if fl.get("flock_test"):
                for k in range(8):
                    at_s = (m.CANNON_L + 0.4 * k) / m.CANNON_V
                    if s["sim0"] <= at_s < s["sim1"]:
                        _place(hits, s["t0"] + (at_s - s["sim0"]) / scale, impact(0.9, rng, heavy=0.2), db(-22))
                events.append({"film_s": round(s["t0"], 3), "sound": "a rattle of small birds through the fan", "segment": s["label"]})
        if fl.get("window"):
            bed[i0:i1] += db(-26) * _band_noise(n, 60, 500, rng) + db(-32) * _band_noise(n, 1000, 4000, rng)
            k = int(0.25 * SR)
            ding = np.sin(2 * np.pi * 880 * np.arange(k) / SR) * _env(k, 0.002, 0.15) + 0.6 * np.sin(2 * np.pi * 660 * np.arange(k) / SR) * _env(k, 0.002, 0.15)
            _place(hits, s["t0"] + 0.25, ding, db(-22))
            events.append({"film_s": round(s["t0"], 3), "sound": "the cabin's hush and a seat-belt chime", "segment": s["label"]})
    beat = 60.0 / 96.0
    t_open = tl.opening_end()
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = math.ceil(t_open / beat) * beat
    while k < t_film[-1]:
        _place(pulse, k, kick, 1.0)
        k += beat
    drone = (np.sin(2 * np.pi * 55 * t_film) + 0.6 * np.sin(2 * np.pi * 82.4 * t_film + 0.5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t_film))
    drone[: int(t_open * SR)] = 0.0
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -7.0, target_lufs: float = -15.0) -> dict:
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
