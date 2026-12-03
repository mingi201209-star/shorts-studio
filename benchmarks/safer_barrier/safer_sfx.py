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


import math  # noqa: E402

from benchmarks.guardrail_end.terminal_sfx import limit, lufs, read_wav  # noqa: E402
from benchmarks.signature_sting import RISE_S, reveal_sting  # noqa: E402


def render_rest(n_samples: int) -> tuple[np.ndarray, list]:
    """Effects after the frozen opening, shot by shot (safer_film_timeline): each hit's boom where the shot shows it (a hard, short
    crack off bare concrete; a deeper, longer thud into the barrier), the scrape and the sparks, the barrier sliding out of the wall,
    the sound sting on the reveal, the steel's spring back, the next car's pass, the crowd throughout and a 'ding' for the thumb."""
    from benchmarks.safer_barrier import safer_film_timeline as ftl
    from benchmarks.safer_barrier import safer_motion as m
    rng = np.random.default_rng(4546)
    t_film = np.arange(n_samples) / SR
    bed = db(-31) * _band_noise(n_samples, 300, 3500, rng)
    hits = np.zeros(n_samples)
    events = []
    ev = lambda at, what, s: events.append({"film_s": round(at, 3), "sound": what, "segment": s["label"]})   # noqa: E731
    for s in [x for x in ftl.segments() if x["film"]]:
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        if sc.get("hit"):
            safer = sc["hit"] == "safer"
            at = s["t0"] + (0.0 - sc["sim0"]) / sc["rate"]          # the film moment of contact in this shot
            if s["t0"] - 0.05 <= at < s["t1"]:
                k = int(2.2 * SR)
                if safer:
                    boom = _band_noise(k, 18, 140, rng) * _env(k, 0.02, 0.9) + 0.4 * _band_noise(k, 200, 2500, rng) * _env(k, 0.01, 0.3)
                    _place(hits, at, boom, db(-6))
                    ev(at, "into the barrier: a deep, long thud, the foam's give", s)
                else:
                    crack = _band_noise(k, 25, 400, rng) * _env(k, 0.002, 0.35) + 0.9 * _band_noise(k, 600, 6000, rng) * _env(k, 0.001, 0.15)
                    _place(hits, at, crack, db(-4))
                    ev(at, "into bare concrete: a hard, short crack", s)
            if sc["sim0"] + sc["rate"] * (s["t1"] - s["t0"]) > 0:
                j0 = max(i0, int(at * SR))
                if j0 < i1:
                    hits[j0:i1] += db(-24) * _crackle(i1 - j0, rng, int(80 * (i1 - j0) / SR)) + db(-27) * _band_noise(i1 - j0, 1500, 7000, rng)
            if s.get("reveal"):
                _place(hits, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
                ev(s["t0"], "signature reveal sting", s)
            if s["label"] == "G1-springs":
                k = int(0.9 * SR)
                tt = np.arange(k) / SR
                twang = np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.25) + 0.3 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt / 0.15)
                _place(hits, s["t0"] + 0.1, twang, db(-16))
                ev(s["t0"] + 0.1, "the steel springing back: a low twang", s)
        elif isinstance(sc.get("out"), tuple):
            k = n
            grind = _band_noise(k, 80, 1200, rng) * np.sin(np.linspace(0, np.pi, k)) ** 0.5
            hits[i0:i1] += db(-20) * grind
            _place(hits, s["t1"] - 0.15, _band_noise(int(0.5 * SR), 30, 500, rng) * _env(int(0.5 * SR), 0.004, 0.15), db(-14))
            ev(s["t0"], "the second wall sliding out of the first: a heavy grind and a clunk", s)
        elif sc.get("next_car"):
            tt = t_film[i0:i1] - s["t0"]
            x = -60.0 + m.V * tt
            r = np.sqrt(x ** 2 + 4.0 ** 2)
            dopp = 1.0 + 0.18 * np.tanh(-x / 15.0)
            ph = 2 * np.pi * np.cumsum(120.0 * dopp) / SR
            roar = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * (12.0 / (r + 6.0))
            hits[i0:i1] += db(-12) * roar + db(-20) * _band_noise(n, 200, 4000, rng) * (12.0 / (r + 6.0))
            ev(s["t0"], "the next car's pass: a V8 roaring by, its pitch dropping", s)
        if s["label"] == "H2-fine":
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


def build(narration_wav: Path, out_dir: Path, seconds: float, sfx_gain_db: float = -4.0, target_lufs: float = -15.0) -> dict:
    from benchmarks.safer_barrier import safer_film_timeline as ftl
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
