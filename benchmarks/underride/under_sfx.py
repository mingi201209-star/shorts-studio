"""EP.46 sound design (pure numpy, deterministic), built like EP.13-EP.45's. For now the opening only (it is EP.45's teaser).
The opening is in slow motion, so its sound is deep and stretched:
- before the hit: the car's engine and tyres on the road, slowed to a low rumble; a truck's diesel idling;
- "hits": a deep boom, the crunch of the folding nose, lamp glass shattering and tinkling down;
- the replay: the hit again, closer, the bar's steel ring;
- the car pinned: the radiator's steam hiss, a few last tinkles;
- the channel's low pulse and drone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, write_wav
from benchmarks.underride import under_timeline as tl


def _hit(rng) -> np.ndarray:
    k = int(2.4 * SR)
    boom = _band_noise(k, 18, 170, rng) * _env(k, 0.004, 1.0)
    crunch = _band_noise(k, 250, 3500, rng) * _env(k, 0.003, 0.45)
    return boom + 0.8 * crunch


def _glass(rng, n_bits=40) -> np.ndarray:
    k = int(1.8 * SR)
    out = _band_noise(k, 3000, 11000, rng) * _env(k, 0.001, 0.12)
    for _ in range(n_bits):
        j = int(rng.uniform(0.05, 1.6) * SR)
        kk = int(0.04 * SR)
        f = rng.uniform(2500, 7000)
        out[j:j + kk] += 0.3 * np.sin(2 * np.pi * f * np.arange(kk) / SR) * _env(kk, 0.0005, 0.015)[: len(out[j:j + kk])]
    return out


def _ring(f0=320.0) -> np.ndarray:
    k = int(1.2 * SR)
    t = np.arange(k) / SR
    return (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f0 * t)) * np.exp(-t / 0.35)


def render_opening(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(4646)
    segs = tl.segments(opening_only=True)
    t_film = np.arange(n_samples) / SR
    events = []
    hit = tl.hits_at()
    pre = np.clip(1.0 - (t_film - hit) / 0.3, 0.0, 1.0)
    tyres = _band_noise(n_samples, 60, 700, rng)
    engine = np.sin(2 * np.pi * np.cumsum(32.0 + 2.0 * np.sin(2 * np.pi * 0.7 * t_film)) / SR)
    bed = db(-20) * pre * tyres + db(-22) * pre * engine
    events.append({"film_s": 0.0, "sound": "the car's engine and tyres, slowed to a low rumble", "segment": "A1-hit"})
    idle = np.sin(2 * np.pi * np.cumsum(np.full(n_samples, 28.0)) / SR) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7.0 * t_film)))
    bed += db(-30) * idle
    events.append({"film_s": 0.0, "sound": "the truck's diesel idling", "segment": "A1-hit"})
    fx = np.zeros(n_samples)
    _place(fx, hit, _hit(rng), db(-4))
    _place(fx, hit + 0.05, _glass(rng), db(-12))
    events.append({"film_s": round(hit, 3), "sound": "the hit: a deep boom, the nose's crunch, lamp glass shattering", "segment": "A1-hit"})
    for s in segs[1:]:
        if s["label"] == "A2-replay":
            at = s["t0"] + (0.0 - s["flags"]["replay"]) / s["flags"]["rate"]
            _place(fx, at, _hit(rng), db(-6))
            _place(fx, at + 0.04, _ring(), db(-16))
            events.append({"film_s": round(at, 3), "sound": "the replay: the hit again, the bar's steel ring", "segment": s["label"]})
        else:
            i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
            fx[i0:i1] += db(-20) * _band_noise(i1 - i0, 2500, 9000, rng) * np.linspace(0.6, 1.0, i1 - i0)
            _place(fx, s["t0"] + 0.2, _glass(rng, 12) * 0.4, db(-20))
            events.append({"film_s": round(s["t0"], 3), "sound": "the radiator's steam hiss, the last bits of glass", "segment": s["label"]})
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


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (under_film_timeline): each hit's sound where the shot shows contact (with no
    guard: a scrape of the hood under the sill, then the glass bursting and the roof's crunch; with the guard: a deep thud and the
    bar's ring), the sting on the reveal, the car's engine running in at speed, the radiator's hiss after, a 'ding' for the thumb,
    the road's quiet air throughout."""
    from benchmarks.underride import under_film_timeline as ftl
    from benchmarks.underride import under_motion as m
    rng = np.random.default_rng(4647)
    t_film = np.arange(n_samples) / SR
    bed = db(-34) * _band_noise(n_samples, 100, 2500, rng)
    hits = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in [x for x in ftl.segments() if x["film"]]:
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        hit = sc.get("hit")
        if hit:
            at = s["t0"] + (0.0 - sc["sim0"]) / sc["rate"]
            if hit == "none":
                ag = s["t0"] + (m._t_glass() - sc["sim0"]) / sc["rate"]
                if s["t0"] - 0.05 <= at < s["t1"]:
                    k = int(min(2.0, s["t1"] - at) * SR)
                    _place(hits, at, _band_noise(k, 400, 5000, rng) * np.linspace(1.0, 0.6, k), db(-18))
                    ev(at, "no guard: the hood scraping in under the sill", s)
                if s["t0"] - 0.05 <= ag < s["t1"]:
                    _place(hits, ag, _hit(rng), db(-5))
                    _place(hits, ag + 0.02, _glass(rng, 60), db(-9))
                    ev(ag, "the sill into the windshield: glass bursting, the roof crunching", s)
            elif s["t0"] - 0.05 <= at < s["t1"]:
                _place(hits, at, _hit(rng), db(-6))
                _place(hits, at + 0.03, _ring(), db(-17))
                ev(at, "into the guard: a deep thud, the bar's ring", s)
            elif sc["sim0"] < 0:
                tt = np.arange(n) / SR
                eng = np.sin(2 * np.pi * np.cumsum(np.full(n, 95.0)) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(np.full(n, 190.0)) / SR)
                hits[i0:i1] += db(-20) * eng * np.clip(tt / 0.2, 0, 1) + db(-24) * _band_noise(n, 80, 1200, rng)
                ev(s["t0"], "the car at speed: engine, tyres, wind", s)
        if s.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
        if sc.get("pose") == "rest":
            hits[i0:i1] += db(-28) * _band_noise(n, 2500, 9000, rng)
            ev(s["t0"], "the radiator's steam hissing", s)
        if s["label"] == "E2-fine":
            at = ftl.word_at(5, "i'm")
            k = int(0.3 * SR)
            ding = np.sin(2 * np.pi * 880 * np.arange(k) / SR) * _env(k, 0.003, 0.12)
            _place(hits, at, ding, db(-22))
            ev(at, "a little 'ding' for the thumbs-up", s)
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
    bed += db(-31) * 0.6 * (0.8 * pulse + 0.35 * drone)
    bed[: int(t_open * SR)] = 0.0
    hits[: max(0, int((t_open - 0.5) * SR))] = 0.0
    return bed + hits, events


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -5.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.underride import under_film_timeline as ftl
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
    for b in ftl._audio()["beats"]:
        i0, i1 = int(b["start"] * SR), int(b["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"events": len(ev0) + len(ev1), "speech_over_effects_db_min": round(worst, 1), "mix_lufs": i_lufs, "mix_true_peak_dbfs": tp,
            "mix_peak_dbfs": round(20 * math.log10(np.max(np.abs(mix)) + 1e-9), 2)}
