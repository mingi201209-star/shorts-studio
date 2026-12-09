"""EP.57 sound design (pure numpy, deterministic). Every sound comes from the shot's own state: in the yard a light wind and far
traffic, the tyre's low rumble and grit when it rolls; at the press the plant's hum, the segments' heavy clunk as they close or pull
back, a steam hiss; in the cutaway a close, quiet room, the bladder's low push, the air's thin hiss up the vent, a soft squeeze as the
rubber chases it, a faint sizzle as it cures; at the spring vent the air's hiss and the head's sharp click shut; at the trimmer its
motor's whine and a fine tick for each hair the blade takes. The channel's reveal sting on the reveal (E3-demould), a low pulse and
drone under it all. The voice starts at once (hook rule 4), so nothing plays alone before it."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.pedal.pedal_sfx import _crackle, _knock
from benchmarks.signature_sting import RISE_S, reveal_sting
from benchmarks.tyre_hairs import hair_timeline as tl


def _hiss(n, rng, lo=3000, hi=9000):
    return _band_noise(n, lo, hi, rng) * _env(n, 0.05, 0.12)


def _clunk(rng):
    a, b = _knock(rng, 70, 0.05, 0.4), _knock(rng, 180, 0.02, 0.2)
    a[:len(b)] += 0.5 * b
    return a


def _whine(n, f0=420.0):
    t = np.arange(n) / SR
    ph = 2 * np.pi * f0 * t
    return (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3.02 * ph)) * _env(n, 0.15, 0.2)


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5757)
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
        if st == "yard":
            bed[i0:i1] += db(-40) * _band_noise(n, 150, 3000, rng) + db(-46) * _band_noise(n, 40, 250, rng)
            if isinstance(sc.get("roll"), tuple):
                fx[i0:i1] += db(-24) * _band_noise(n, 50, 400, rng) * _env(n, 0.1, 0.2)
                fx[i0:i1] += db(-34) * _crackle(n, rng, 40.0)
                ev(s["t0"], "the tyre rolling: a low rumble and grit", s)
        elif st in ("press", "trim"):
            bed[i0:i1] += db(-34) * _band_noise(n, 40, 220, rng) + db(-44) * _band_noise(n, 600, 3000, rng)
        else:
            bed[i0:i1] += db(-48) * _band_noise(n, 80, 900, rng)
        if st == "press" and isinstance(sc.get("open"), tuple):
            at = s["t0"] + 0.1 * dur
            _place(fx, at, _band_noise(int(0.7 * dur * SR), 200, 1200, rng) * _env(int(0.7 * dur * SR), 0.1, 0.2), db(-22))
            _place(fx, s["t0"] + 0.8 * dur, _clunk(rng), db(-12))
            _place(fx, at, _hiss(int(0.6 * SR), rng, 2000, 8000), db(-24))
            ev(at, "the press moving, steam hiss, the segments' heavy clunk", s)
        if st == "sect" and isinstance(sc.get("level"), tuple) and s["label"].startswith("B"):
            _place(fx, s["t0"], _band_noise(int(0.9 * dur * SR), 40, 200, rng) * _env(int(0.9 * dur * SR), 0.2, 0.3), db(-20))
            ev(s["t0"], "the bladder's low push", s)
        if sc.get("overlay") in ("vent_air", "valve_air"):
            _place(fx, s["t0"] + 0.05, _hiss(int(0.85 * dur * SR), rng), db(-24))
            ev(s["t0"] + 0.05, "the air's thin hiss out of the vent", s)
        if sc.get("overlay") == "air":
            _place(fx, s["t0"] + 0.1, _band_noise(int(0.6 * SR), 600, 2000, rng) * _env(int(0.6 * SR), 0.1, 0.3), db(-28))
            ev(s["t0"] + 0.1, "trapped air: a muffled whump", s)
        if isinstance(sc.get("spew"), tuple):
            k = int(0.8 * dur * SR)
            _place(fx, s["t0"] + 0.1 * dur, _band_noise(k, 150, 900, rng) * (0.6 + 0.4 * np.sin(np.arange(k) / SR * 2 * np.pi * 9)) * _env(k, 0.1, 0.2), db(-22))
            ev(s["t0"] + 0.1 * dur, "the rubber squeezing up the bore", s)
        if isinstance(sc.get("cured"), tuple):
            fx[i0:i1] += db(-30) * _crackle(n, rng, 90.0) * np.linspace(1.0, 0.3, n)
            ev(s["t0"], "a faint sizzle as it cures", s)
        if isinstance(sc.get("lift"), tuple):
            _place(fx, s["t0"] + 0.15 * dur, _knock(rng, 120, 0.04, 0.3), db(-16))
            ev(s["t0"] + 0.15 * dur, "the mould lifting off", s)
        if s["label"] == "G4-shut":
            a, b = _knock(rng, 900, 0.008, 0.08), _knock(rng, 2400, 0.004, 0.05)
            a[:len(b)] += 1.6 * b
            _place(fx, s["t0"] + 0.45 * dur, 0.6 * a, db(-10))
            ev(s["t0"] + 0.45 * dur, "the head snapping shut: a sharp click", s)
        if st == "trim":
            fx[i0:i1] += db(-28) * _whine(n)
            spin = sc.get("spin", (0.0, 0.0))
            ticks = int(40 * (spin[1] - spin[0]))
            for k in range(ticks):
                _place(fx, s["t0"] + dur * (k + rng.random()) / max(ticks, 1), _knock(rng, rng.uniform(2500, 4000), 0.003, 0.03), db(-30))
            ev(s["t0"], "the trimmer's whine, a fine tick for each hair cut", s)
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
