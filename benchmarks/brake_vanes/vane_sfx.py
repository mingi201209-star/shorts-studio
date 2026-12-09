"""EP.59 sound design (pure numpy, deterministic). Every sound comes from the shot's own state: at the car's corner the workshop's
room tone and the disc's soft whir while it turns, a hydraulic push when the pressure comes down the hose, the pads' hiss as they
clamp, three hard stops (each a rising friction rush), the hot disc's ticking and sizzle; in the cutaway a quiet studio, a metal clink
as the plate's lid lifts off, the air's breathy rush through the channels while the disc turns (brighter when it leaves hot); at the
bench the pair's whir. The channel's reveal sting on the reveal (G3-mirror), a low pulse and drone under it all. The voice starts at
once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.brake_vanes import vane_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.pedal.pedal_sfx import _crackle, _knock
from benchmarks.signature_sting import RISE_S, reveal_sting


def _whir(n, rng, rate_hz):
    """A turning disc: band noise with a soft flutter at the vanes' passing rate."""
    t = np.arange(n) / SR
    return _band_noise(n, 300, 2400, rng) * (0.75 + 0.25 * np.sin(2 * np.pi * rate_hz * t)) * _env(n, 0.12, 0.15)


def _rush(n, rng, lo=900, hi=7000):
    return _band_noise(n, lo, hi, rng) * _env(n, 0.18, 0.25)


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5959)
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
        st = sc["set"]
        if st == "corner":
            bed[i0:i1] += db(-40) * _band_noise(n, 60, 400, rng) + db(-48) * _band_noise(n, 800, 4000, rng)
        elif st == "bench":
            bed[i0:i1] += db(-44) * _band_noise(n, 80, 1200, rng)
        else:
            bed[i0:i1] += db(-50) * _band_noise(n, 80, 900, rng)
        spin = sc.get("spin")
        if isinstance(spin, tuple) and spin[1] > spin[0]:
            rate = (spin[1] - spin[0]) / dur / (2 * math.pi) * 36
            w = _whir(n, rng, rate)
            if sc.get("spin_up"):
                w *= np.linspace(0.2, 1.0, n)
            fx[i0:i1] += db(-30) * w
            ev(s["t0"], "the disc turning: a soft whir", s)
        if sc.get("air"):
            k = int(0.95 * dur * SR)
            hot = sc.get("warm", False)
            _place(fx, s["t0"] + 0.03, _rush(k, rng, 1200 if hot else 700, 9000 if hot else 6000), db(-27))
            ev(s["t0"] + 0.03, "air rushing through the channels" + (" (hot)" if hot else ""), s)
        if sc.get("overlay") == "pressure":
            _place(fx, s["t0"] + 0.1, _band_noise(int(0.5 * SR), 60, 300, rng) * _env(int(0.5 * SR), 0.05, 0.3), db(-18))
            _place(fx, s["t0"] + 0.55 * dur, _knock(rng, 140, 0.03, 0.25), db(-16))
            ev(s["t0"] + 0.1, "the brake pressure: a hydraulic push and the piston's thunk", s)
        if isinstance(sc.get("squeeze"), tuple):
            at = s["t0"] + 0.35 * dur
            k = int(0.6 * dur * SR)
            _place(fx, at, _band_noise(k, 2500, 7000, rng) * np.linspace(0.3, 1.0, k) * _env(k, 0.08, 0.2), db(-24))
            ev(at, "the pads clamping: a friction hiss", s)
        if sc.get("pulses"):
            for i in range(sc["pulses"]):
                at = s["t0"] + dur * i / sc["pulses"]
                k = int(0.6 * dur / sc["pulses"] * SR)
                _place(fx, at, _band_noise(k, 1500, 6000, rng) * np.linspace(0.4, 1.0, k) * _env(k, 0.05, 0.25), db(-20))
                _place(fx, at, _knock(rng, 110, 0.03, 0.2), db(-18))
                ev(at, f"hard stop {i + 1}: a friction rush", s)
        if isinstance(sc.get("heat"), tuple) or sc.get("heat") == 1.0 or sc.get("heat_rear"):
            fx[i0:i1] += db(-32) * _crackle(n, rng, 30.0)
            ev(s["t0"], "the hot disc ticking", s)
        if s["label"] == "C4-fade":
            k = int(0.9 * dur * SR)
            tt = np.arange(k) / SR
            sag = np.sin(2 * np.pi * np.cumsum(np.linspace(1900, 900, k)) / SR) * _env(k, 0.1, 0.4) * 0.5
            _place(fx, s["t0"] + 0.05, sag + 0.4 * _band_noise(k, 2000, 6000, rng) * _env(k, 0.1, 0.4) * (1 - tt / tt[-1]), db(-26))
            ev(s["t0"] + 0.05, "the pads' squeal sagging as they fade", s)
        if sc.get("lid"):
            a, b = _knock(rng, 1800, 0.006, 0.08), _knock(rng, 3200, 0.004, 0.05)
            a[:len(b)] += 1.2 * b
            _place(fx, s["t0"] + 0.12 * dur, 0.7 * a, db(-14))
            k = int(0.5 * dur * SR)
            _place(fx, s["t0"] + 0.3 * dur, _band_noise(k, 400, 2500, rng) * _env(k, 0.1, 0.3), db(-30))
            ev(s["t0"] + 0.12 * dur, "the plate's lid lifting off: a metal clink", s)
        if sc.get("overlay") in ("plates", "solid"):
            _place(fx, s["t0"] + 0.05, _knock(rng, 2600, 0.003, 0.04), db(-22))
            ev(s["t0"] + 0.05, "a tick as the " + ("plates are" if sc["overlay"] == "plates" else "slab is") + " traced", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
    beat = 60.0 / 100.0
    pulse = np.zeros(n_samples)
    kn = int(0.35 * SR)
    kick = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-np.arange(kn) / SR / 0.08) + 42) / SR) * _env(kn, 0.003, 0.12)
    k = 0.0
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
