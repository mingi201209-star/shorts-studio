"""EP.39 sound design (pure numpy, deterministic). For now the opening only (it is EP.38's teaser):
- outside: the typhoon's wind howling (gusting), rain hissing, a thunder crack on the lightning rolling away;
- inside: the storm muffled through the glass, the tower's frame creaking with the sway, the ball's dampers' low hydraulic hum
  following its speed;
- the channel's low pulse and drone.
The rest of the film's sound was added later without changing the opening's (render_rest, build): the balance's beam groaning as
it tips and the cars rattling on their pan, a tape measure running down the cable, the reveal sting, a gust's roar, the cables
groaning under the pull, the dampers' hydraulic hiss and the heat's sizzle, the office's hum and keyboards, thunder in 2015, a
tick as the ball reaches the one-metre post."""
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
    for s in tl.segments(opening_only=True):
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


# ---------------------------------------------------------------------------------------------------------------- the whole film
from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def _ball_speed(sim: np.ndarray) -> np.ndarray:
    r = np.array([m.state(x)["ball_rel"] for x in sim[::200]])
    v = np.abs(np.gradient(r, 200 / SR)) if len(r) > 1 else np.zeros(1)
    return np.interp(np.arange(len(sim)), np.arange(0, len(sim), 200)[:len(v)], v)


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, placed from the model and the shots."""
    rng = np.random.default_rng(3940)
    t_film = np.arange(n_samples) / SR
    bed = np.zeros(n_samples)
    hits = np.zeros(n_samples)
    events = []
    for s in tl.segments()[tl.OPENING_ROWS:]:
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        seg_t = t_film[i0:i1]
        sim = s["sim0"] + (seg_t - s["t0"])
        fl = s["flags"]
        gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * seg_t + 1.0) * np.sin(2 * np.pi * 0.13 * seg_t)
        if s["variant"] == "storm":
            howl_f = 320 + 160 * gust
            howl = np.sin(2 * np.pi * np.cumsum(howl_f) / SR) * 0.3 + _band_noise(n, 200, 1400, rng)
            bed[i0:i1] += db(-15) * gust * howl + db(-21) * _band_noise(n, 3000, 12000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "outside: the typhoon's wind and rain", "segment": s["label"]})
            if fl.get("gust"):
                f = np.clip(np.cos(2 * np.pi * sim / m.T_B), 0, 1)
                bed[i0:i1] += db(-9) * f * _band_noise(n, 80, 2500, rng)
                events.append({"film_s": round(s["t0"], 3), "sound": "a gust roars into the tower (loudest at its push)", "segment": s["label"]})
            for a, b in fl.get("bolts", ()):
                k = int(2.4 * SR)
                crack = _band_noise(k, 40, 4000, rng) * _env(k, 0.002, 0.6) + 0.5 * _band_noise(k, 30, 300, rng) * _env(k, 0.05, 1.4)
                _place(hits, s["t0"] + a, crack, db(-5))
                events.append({"film_s": round(s["t0"] + a, 3), "sound": "a thunder crack", "segment": s["label"]})
        elif s["variant"] == "scale":
            bed[i0:i1] += db(-27) * _band_noise(n, 30, 200, rng) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * seg_t))
            u = np.clip((seg_t - s["t0"] - 0.3) / 1.4, 0, 1)
            moving = np.clip(np.gradient(u) * SR * 1.4, 0, 1)
            groan_f = 45 + 25 * u
            groan = np.sin(2 * np.pi * np.cumsum(groan_f) / SR) + 0.4 * _band_noise(n, 60, 400, rng)
            bed[i0:i1] += db(-12) * moving * groan
            for k in range(9):
                _place(hits, s["t0"] + 0.4 + 0.15 * k + rng.uniform(0, 0.08), impact(0.08, rng, heavy=0.1), db(-26))
            _place(hits, s["t0"] + 1.75, impact(0.35, rng, heavy=0.9), db(-14))
            events.append({"film_s": round(s["t0"] + 0.3, 3), "sound": "the beam groans as it tips toward the ball, the cars rattle, it settles", "segment": s["label"]})
        elif s["variant"] == "office":
            bed[i0:i1] += db(-30) * _band_noise(n, 80, 600, rng) + db(-34) * np.sin(2 * np.pi * 120 * seg_t)
            bed[i0:i1] += db(-30) * gust * _band_noise(n, 1500, 7000, rng)
            k = 0.05
            while k < s["t1"] - s["t0"]:
                _place(hits, s["t0"] + k, _band_noise(int(0.02 * SR), 2000, 8000, rng) * _env(int(0.02 * SR), 0.001, 0.008), db(-27))
                k += rng.uniform(0.07, 0.2)
            events.append({"film_s": round(s["t0"], 3), "sound": "the office: air handling, rain on the glass, keyboards", "segment": s["label"]})
        else:
            bed[i0:i1] += db(-25) * gust * _band_noise(n, 100, 700, rng)
            v = np.clip(_ball_speed(sim) / 1.0, 0, 1)
            hum = np.sin(2 * np.pi * 48 * seg_t) + 0.5 * np.sin(2 * np.pi * 96 * seg_t + 0.4)
            bed[i0:i1] += db(-18) * v * hum + db(-24) * v * _band_noise(n, 400, 3000, rng)
            events.append({"film_s": round(s["t0"], 3), "sound": "inside: the storm muffled, the dampers' hiss following the ball", "segment": s["label"]})
            if fl.get("measure"):
                g = np.clip((seg_t - s["t0"] - 0.25) / 1.5, 0, 1)
                running = ((g > 0) & (g < 1)).astype(float)
                zip_ = _band_noise(n, 1500, 6000, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 45 * seg_t))
                bed[i0:i1] += db(-20) * running * zip_
                _place(hits, s["t0"] + 1.75, impact(0.05, rng, heavy=0.05), db(-18))
                events.append({"film_s": round(s["t0"] + 0.25, 3), "sound": "a tape measure runs down the cable, clicks at the end", "segment": s["label"]})
            if fl.get("pull"):
                pk = np.abs(np.array([m.cable_pull_kn(x) for x in sim[::400]]))
                pk = np.interp(np.arange(n), np.arange(0, n, 400)[:len(pk)], pk) / (m.TMD_KG * m.G * m.BALL_SWING / m.CABLE_L / 1000.0)
                groan = np.sin(2 * np.pi * np.cumsum(60 + 30 * pk) / SR) + 0.5 * _band_noise(n, 100, 900, rng)
                bed[i0:i1] += db(-14) * pk * groan
                events.append({"film_s": round(s["t0"], 3), "sound": "the cables groan as they pull on the frame", "segment": s["label"]})
            if fl.get("thermal"):
                ramp = np.clip((seg_t - s["t0"]) / (s["t1"] - s["t0"]), 0, 1)
                bed[i0:i1] += db(-20) * ramp * _band_noise(n, 3000, 10000, rng) * (0.7 + 0.3 * _band_noise(n, 5, 30, rng))
                events.append({"film_s": round(s["t0"], 3), "sound": "a rising sizzle as the dampers heat up", "segment": s["label"]})
            if fl.get("marker"):
                r = np.array([m.state(x)["ball_rel"] for x in sim[::100]])
                hit = np.nonzero(np.abs(r) >= 0.995 * m.BALL_SWING)[0]
                if len(hit):
                    at = s["t0"] + hit[0] * 100 / SR
                    k = int(0.5 * SR)
                    ding = np.sin(2 * np.pi * 1320 * np.arange(k) / SR) * _env(k, 0.002, 0.25)
                    _place(hits, at, ding, db(-17))
                    events.append({"film_s": round(at, 3), "sound": "a tick as the ball reaches the one-metre post", "segment": s["label"]})
        if fl.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            events.append({"film_s": round(s["t0"], 3), "sound": "signature reveal sting", "segment": s["label"]})
    beat = 60.0 / 96.0                                               # the channel's pulse and drone, carried on from the opening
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
