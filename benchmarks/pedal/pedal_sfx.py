"""EP.55 sound design (pure numpy, deterministic). Every sound comes from the shot's own state: in the footwell the sneaker's thump on
the pad, the metal pad scraping up its arm, the clack as it wedges under the trim, the pedal held down humming the motors; the brake
pedal's press and the truck's two-pedal alert chime (the recall report: an audible alert when both pedals are pressed); on the road the
tyres' roll, the motors' whine, which drops out as the brake cuts their power, the brakes' hiss to a stop; at the bench the soap
pump's squirt and the foam's crackle, the pad sliding on, the riveter's bang. Outdoors a light wind and far traffic, inside a muffled
cabin, a factory's hum at the bench. The channel's reveal sting on the reveal, a low pulse and drone under it all. Frame 0 carries
the first 0.4 s alone: the cabin's low hum."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.moose.moose_sfx import _thud
from benchmarks.pedal import pedal_model as pm
from benchmarks.pedal import pedal_timeline as tl
from benchmarks.signature_sting import RISE_S, reveal_sting


def _knock(rng, f=180.0, decay=0.03, n_s=0.15):
    n = int(n_s * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / decay) + 0.25 * _band_noise(n, 300, 2500, rng) * np.exp(-t / 0.012)


def _scrape(n, rng):
    t = np.arange(n) / SR
    return _band_noise(n, 1200, 6500, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * 37 * t) ** 2) * _env(n, 0.01, 0.04)


def _clack(rng):
    n = int(0.2 * SR)
    t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 1900 * t) + 0.5 * np.sin(2 * np.pi * 3100 * t)) * np.exp(-t / 0.025)
    return 0.6 * ring + 0.6 * _knock(rng, 260, 0.02, 0.2)


def _chime(n_s=0.9):
    n = int(n_s * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, f in enumerate((1318.5, 987.8)):
        i0 = int(k * 0.22 * SR)
        tt = t[: n - i0]
        s[i0:] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt / 0.18)
    return s


def _whine(n, f0, f1, rng):
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * t / max(t[-1], 1e-6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.1 * _band_noise(n, 2000, 6000, rng)


def _squirt(rng):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    return _band_noise(n, 400, 3000, rng) * _env(n, 0.01, 0.15) * (1 + 0.6 * np.sin(2 * np.pi * 14 * t)) + 0.5 * _knock(rng, 140, 0.03, 0.35)


def _crackle(n, rng, rate=90.0):
    s = np.zeros(n)
    for _ in range(int(rate * n / SR)):
        at = rng.integers(0, max(1, n - 200))
        k = 60
        s[at:at + k] += rng.uniform(0.2, 1.0) * rng.standard_normal(k) * np.exp(-np.arange(k) / 12)
    return s


def _bang(rng):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 2400 * t) + 0.7 * np.sin(2 * np.pi * 3650 * t) + 0.4 * np.sin(2 * np.pi * 5200 * t)) * np.exp(-t / 0.06)
    pneu = _band_noise(n, 2000, 9000, rng) * np.exp(-t / 0.05)
    return 0.7 * ring + 0.8 * pneu + 0.7 * _thud(rng, 1.0)[:n] if len(_thud(rng, 1.0)) >= n else 0.7 * ring + 0.8 * pneu


def _at(s, tm):
    """The film time of model time tm in a footwell shot (None if the shot never reaches it)."""
    sc = s["scene"]
    if sc.get("rate", 0) <= 0:
        return None
    ft = s["t0"] + (tm - sc["sim0"]) / sc["rate"]
    return ft if s["t0"] <= ft < s["t1"] else None


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5555)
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
        if sc["set"] == "truck":
            bed[i0:i1] += db(-36) * _band_noise(n, 150, 3000, rng) + db(-42) * _band_noise(n, 40, 250, rng)
        elif sc["set"] == "foot":
            bed[i0:i1] += db(-40) * _band_noise(n, 60, 400, rng)
        else:
            bed[i0:i1] += db(-40) * _band_noise(n, 80, 900, rng) + db(-46) * np.sin(2 * np.pi * 120 * t_film[i0:i1])
        if s["t0"] == 0.0:
            ev(0.0, "frame 0: the cabin's low hum (alone for the first 0.4 s)", s)
            if s["label"] == "A0-hook":                                  # the hook: a warning chime over the jammed pedal
                _place(fx, 0.15, _chime(), db(-20))
                ev(0.15, "a warning chime over the jammed pedal", s)
        if sc["set"] == "truck":
            dr = sc.get("drive")
            if dr is not None:
                v0, brake_t = dr
                t = np.arange(n) / SR
                v = np.array([pm.drive(x, v0, brake_t)["v"] for x in t[:: SR // 100]])
                v = np.interp(t, t[:: SR // 100], v)
                roll = _band_noise(n, 80, 900, rng) * (v / v0)
                fx[i0:i1] += db(-22) * roll
                ev(s["t0"], f"the tyres rolling at {v0:.0f} m/s", s)
                if brake_t is not None:
                    k = int(min(v0 / pm.BRAKE_DECEL, dur - brake_t) * SR)
                    _place(fx, s["t0"] + brake_t, _band_noise(k, 2500, 8000, rng) * _env(k, 0.05, 0.2), db(-26))
                    ev(s["t0"] + brake_t, "the brakes' hiss to a stop", s)
                else:
                    fx[i0:i1] += db(-30) * _whine(n, 420, 440, rng)
            if "power" in sc:
                cut = s["t0"] + dur * (0.15 + 0.55 * 0.5)
                k1 = int((cut - s["t0"]) * SR)
                _place(fx, s["t0"], _whine(k1, 380, 400, rng) * _env(k1, 0.02, 0.02), db(-18))
                k2 = int(0.3 * SR)
                _place(fx, cut, _whine(k2, 400, 120, rng) * np.exp(-np.arange(k2) / SR / 0.08), db(-18))
                ev(cut, "the motors' whine drops out: the brake has cut their power", s)
        elif sc["set"] == "foot":
            case = sc["case"]
            pose = sc.get("foot")
            if pose == "accel":
                at = _at(s, pm.PRESS_T)
                if at is not None:
                    _place(fx, at, _knock(rng), db(-12))
                    ev(at, "the sneaker's thump on the pad", s)
                rows = pm.simulate(case)
                moving = [r["t"] for r in rows if 0 < r["slide_m"] < pm.SLIDE_TO_LIP]
                if moving:
                    a0, a1 = _at(s, moving[0]), _at(s, moving[-1])
                    if a0 is not None or a1 is not None:
                        a0 = a0 if a0 is not None else s["t0"]
                        a1 = a1 if a1 is not None else s["t1"]
                        k = max(int(0.08 * SR), int((a1 - a0) * SR))
                        _place(fx, a0, _scrape(k, rng), db(-16))
                        ev(a0, "the metal pad scraping up its arm", s)
                wed = next((r["t"] for r in rows if r["wedged"]), None)
                if wed is not None and _at(s, wed) is not None:
                    _place(fx, _at(s, wed), _clack(rng), db(-10))
                    ev(_at(s, wed), "the clack as the pad wedges under the trim", s)
                lift = _at(s, pm.LIFT_T)
                if lift is not None and case == "riveted":
                    _place(fx, lift, _knock(rng, 140, 0.04), db(-18))
                    ev(lift, "the pedal springs back: the riveted pad stayed put", s)
            if sc.get("wiggle"):
                k = 0.0
                while k < dur:
                    _place(fx, s["t0"] + k, _scrape(int(0.1 * SR), rng), db(-20))
                    k += 1 / 2.2
                ev(s["t0"], "the pad shoved a little with every push", s)
            if pose == "brake":
                b = sc.get("brake")
                at = s["t0"] + (dur * 0.25 if isinstance(b, tuple) else 0.05)
                _place(fx, at, _knock(rng, 120, 0.05, 0.25), db(-12))
                _place(fx, at + 0.12, _chime(), db(-20))
                ev(at, "the brake pedal pressed; the truck's alert chime: both pedals down", s)
            if sc.get("overlay") == "stuck":
                fx[i0:i1] += db(-34) * _whine(n, 300, 300, rng)
        else:
            if s["label"] == "C1-soap":
                _place(fx, s["t0"] + 0.15, _squirt(rng), db(-12))
                ev(s["t0"] + 0.15, "the soap pump's squirt", s)
            if sc.get("foam"):
                fx[i0:i1] += db(-30) * _crackle(n, rng)
            if isinstance(sc.get("slide_on"), tuple):
                k = int(0.55 * dur * SR)
                _place(fx, s["t0"] + 0.15 * dur, _scrape(k, rng) * 0.6, db(-18))
                ev(s["t0"] + 0.15 * dur, "the pad sliding on over the foam", s)
            if isinstance(sc.get("rivet"), tuple):
                at = s["t0"] + dur * (0.15 + 0.55 * 0.4)
                _place(fx, at, _bang(rng), db(-8))
                ev(at, "the riveter's bang", s)
        if s.get("reveal"):
            _place(fx, s["t0"] - RISE_S, reveal_sting(SR), db(-8))
            ev(s["t0"], "signature reveal sting", s)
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
