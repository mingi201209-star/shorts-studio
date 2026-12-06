"""EP.54 sound design (pure numpy, deterministic). Every sound comes from the door model at the shot's own clock (slow motion stretches
and deepens it): the handle's plastic press, the microswitch's tick, the latch motor's whine while it pulls (a short strained groan
when the battery is flat), the latch letting go (a metal clunk and the door's pop off its seal), the cable's zip, the window crazing
(a hard crack and a shower of tinkle), the door swinging on its hinges; outdoors a light wind and far traffic, inside a muffled
cabin. The channel's reveal sting on the reveal, a low pulse and drone under it all. Frame 0 carries the first 0.4 s alone: the
wind and the handle's press."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.doorhandle import door_model as dm
from benchmarks.doorhandle import door_timeline as tl
from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.moose.moose_sfx import _thud
from benchmarks.signature_sting import RISE_S, reveal_sting


def _click(rng, n_ms=30, f=2800.0, decay=0.005):
    n = int(SR * n_ms / 1000)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * 0.6 + 0.4 * rng.standard_normal(n)) * np.exp(-t / decay)


def _press(rng, slow):
    """A plastic flush handle pushed in: a dull knock and a short rattle."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    knock = np.sin(2 * np.pi * 420 * slow * t) * np.exp(-t / 0.018)
    return knock + 0.3 * _band_noise(n, 800, 4000, rng) * np.exp(-t / 0.01)


def _whine(n, rng, f, strain=1.0):
    t = np.arange(n) / SR
    ph = 2 * np.pi * f * t
    s = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph + 0.4)
    return s * (0.8 + 0.2 * np.sin(2 * np.pi * 31 * t)) + 0.15 * strain * _band_noise(n, 1500, 6000, rng)


def _clunk(rng, slow):
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 1350 * slow * t) + 0.6 * np.sin(2 * np.pi * 2210 * slow * t)) * np.exp(-t / 0.04)
    return 0.5 * ring + _thud(rng, 0.8 / max(slow, 0.3))[:n] if len(_thud(rng, 0.8)) >= n else 0.5 * ring


def _zip(n, rng):
    t = np.arange(n) / SR
    return _band_noise(n, 1800, 7000, rng) * (0.5 + 0.5 * np.sin(2 * np.pi * 90 * t) ** 2) * _env(n, 0.02, 0.05)


def _smash(rng):
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    crack = _band_noise(n, 1500, 12000, rng) * np.exp(-t / 0.05)
    tink = np.zeros(n)
    for _ in range(140):
        at = int(rng.uniform(0.02, 1.3) * SR)
        k = int(0.04 * SR)
        f = rng.uniform(3500, 9000)
        tt = np.arange(k) / SR
        j = min(n, at + k)
        tink[at:j] += rng.uniform(0.2, 0.6) * np.exp(-at / SR / 0.6) * (np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.008))[: j - at]
    return 1.2 * crack + tink + 0.5 * _thud(rng, 1.0)[:n] if len(_thud(rng, 1.0)) >= n else 1.2 * crack + tink


def _creak(n, rng):
    t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 1.3 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * rng.standard_normal(n) * 0.2) * _env(n, 0.05, 0.2)


def _at(s, tm):
    """The film time of model time tm in shot s (None if the shot never reaches it)."""
    sc = s["scene"]
    if sc.get("rate", 0) <= 0:
        return None
    ft = s["t0"] + (tm - sc["sim0"]) / sc["rate"]
    return ft if s["t0"] <= ft < s["t1"] else None


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5454)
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
        slow = 1.0 if sc.get("rate", 0) >= 0.9 or sc.get("rate", 0) == 0 else 0.7
        inside = sc.get("inside", False)
        # the room: wind and far traffic outdoors, a muffled cabin inside
        if inside:
            bed[i0:i1] += db(-40) * _band_noise(n, 60, 400, rng)
        else:
            bed[i0:i1] += db(-36) * _band_noise(n, 150, 3000, rng) + db(-42) * _band_noise(n, 40, 250, rng)
        if sc["set"] != "door":
            continue
        case = sc["case"]
        rel = dm.summary(case)["released_at_s"]
        at = _at(s, dm.PRESS_T)
        if at is not None:
            if case == "cable":
                k = int(dm.CABLE_TRAVEL_S / sc["rate"] * SR)
                _place(fx, at, _zip(k, rng), db(-14))
                ev(at, "the release cable's zip as it is pulled", s)
            else:
                _place(fx, at, _press(rng, slow), db(-12))
                ev(at, "the handle pressed: a plastic knock", s)
                if case == "healthy":
                    _place(fx, at + 0.01, _click(rng, 20, 3600.0, 0.003), db(-14))
                    end = rel if rel is not None else dm.PRESS_T + 0.5
                    k = max(int(0.12 * SR), int((end - dm.PRESS_T) / sc["rate"] * SR))
                    _place(fx, at + 0.02, _whine(k, rng, 520 * slow) * _env(k, 0.01, 0.03), db(-20))
                    ev(at + 0.02, "the latch motor's whine", s)
                else:
                    k = int(0.06 / sc["rate"] * SR)
                    _place(fx, at + 0.02, _whine(k, rng, 140 * slow, 2.0) * _env(k, 0.005, 0.02), db(-24))
                    ev(at + 0.02, "the motor's strained groan: it stalls, the battery too weak", s)
        if rel is not None:
            ar = _at(s, rel)
            if ar is not None:
                _place(fx, ar, _clunk(rng, slow), db(-9))
                ev(ar, "the latch lets go: a metal clunk and the door's pop", s)
        if sc.get("smash"):
            ax = s["t0"] + 0.12 * (s["t1"] - s["t0"])
            _place(fx, ax, _smash(rng), db(-8))
            ev(ax, "the window crazes: a crack and a shower of glass", s)
        if sc.get("swing"):
            a0 = s["t0"] + 0.2 * (s["t1"] - s["t0"])
            k = int(0.6 * (s["t1"] - s["t0"]) * SR)
            _place(fx, a0, _creak(k, rng), db(-24))
            ev(a0, "the door swinging open on its hinges", s)
        if "soc" in sc:
            t = np.arange(n) / SR
            f = 120 * (1.0 - 0.5 * t / max(t[-1], 1e-6))
            fx[i0:i1] += db(-26) * np.sin(2 * np.pi * np.cumsum(f) / SR) * (1.0 - 0.6 * t / max(t[-1], 1e-6))
            ev(s["t0"], "the battery's hum sinking as its charge drains", s)
        if s["t0"] == 0.0:
            ev(0.0, "frame 0: wind outside and the handle's press (alone for the first 0.4 s)", s)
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
