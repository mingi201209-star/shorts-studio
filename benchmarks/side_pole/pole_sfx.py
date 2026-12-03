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


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (pole_film_timeline): each hit's sound where the shot shows contact (nose first:
    a long crunch of the crumple zone; sideways: a sharp bang, the door folding and the side windows bursting; the curtain's pop), the
    sting on the reveal, tyres sliding on the run in, a low steel shimmer on the cage, a 'ding' for the thumb, the street's air."""
    from benchmarks.side_pole import pole_film_timeline as ftl
    from benchmarks.side_pole import pole_motion as m
    rng = np.random.default_rng(4748)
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
            if s["t0"] < at < s["t1"]:
                k = int(min(1.5, s["t1"] - at) * SR)
                if hit == "front":
                    _place(hits, at, _hit(rng), db(-6))
                    _place(hits, at, _band_noise(k, 300, 4000, rng) * np.linspace(1.0, 0.2, k), db(-16))
                    ev(at, "nose first: the crumple zone's long crunch", s)
                else:
                    _place(hits, at, _hit(rng), db(-4))
                    _place(hits, at + 0.03, _glass(rng, 50), db(-10))
                    _place(hits, at + 0.02, _ring(190.0), db(-17))
                    ev(at, "sideways: a sharp bang, the door folding, the side windows bursting", s)
            elif sc["sim0"] < 0:
                k = n
                hits[i0:i1] += db(-18) * _band_noise(k, 300, 1500, rng) * np.clip(np.arange(k) / SR / 0.2, 0, 1)
                ev(s["t0"], "tyres sliding sideways on the wet road", s)
            if sc.get("cut"):
                pa = s["t0"] + (m.CURTAIN_FIRE_S - sc["sim0"]) / sc["rate"]
                if s["t0"] <= pa < s["t1"]:
                    kk = int(0.5 * SR)
                    _place(hits, pa, _band_noise(kk, 200, 6000, rng) * _env(kk, 0.002, 0.15), db(-10))
                    ev(pa, "the curtain airbag's pop", s)
        if sc.get("pose") == "cage":
            tt = t_film[i0:i1]
            hits[i0:i1] += db(-30) * (np.sin(2 * np.pi * 440 * tt) + 0.5 * np.sin(2 * np.pi * 660 * tt)) * np.clip((tt - s["t0"]) / 0.4, 0, 1)
            ev(s["t0"], "a low steel shimmer under the see-through car", s)
        if s.get("reveal"):
            _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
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
    from benchmarks.side_pole import pole_film_timeline as ftl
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


if __name__ == "__main__":
    import sys
    print(json.dumps(build_opening(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sfx-out")), indent=1))
