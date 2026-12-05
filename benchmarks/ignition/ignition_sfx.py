"""EP.53 sound design (pure numpy, deterministic). Every sound is read from the models at the shot's own clock (slow motion stretches
and deepens it): inside the car, the engine's hum while it runs and its run-down when the key leaves RUN, the road's rattle, the keys
jingling as hard as the bunch swings, a sharp click each time the plunger drops into a notch, and a warning chime as the lamps come on;
on the road, the tyres' roar, the engine while it runs, a thump as each axle crosses the ridge, and the grass under the tyres once the
car is off the road. The channel's reveal sting on the reveal, a low pulse and drone under it all. Frame 0 carries the first 0.4 s
alone: the engine idling and the keys rattling."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, _place, db, limit, lufs, read_wav, write_wav
from benchmarks.ignition import car_path as cp
from benchmarks.ignition import ignition_timeline as tl
from benchmarks.ignition import key_motion as km
from benchmarks.moose.moose_sfx import _thud
from benchmarks.signature_sting import RISE_S, reveal_sting


def _click(rng, n_ms=40, f=3200.0):
    n = int(SR * n_ms / 1000)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * 0.6 + 0.4 * rng.standard_normal(n)) * np.exp(-t / 0.006)


def _jingle(n: int, rng, amount: np.ndarray) -> np.ndarray:
    """Keys knocking together: short metallic pings at a rate and loudness set by how hard the bunch moves."""
    out = np.zeros(n)
    i = 0
    while i < n:
        a = amount[i]
        gap = int(SR * (0.012 + 0.09 * (1.0 - min(1.0, a)) + 0.02 * rng.random()))
        if a > 0.05:
            kn = int(0.05 * SR)
            tt = np.arange(kn) / SR
            f = rng.choice([3100.0, 4300.0, 5200.0, 6100.0, 7400.0])
            ping = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.51 * tt)) * np.exp(-tt / 0.012)
            j = min(n, i + kn)
            out[i:j] += min(1.0, a) * ping[: j - i] * (0.6 + 0.4 * rng.random())
        i += max(gap, 60)
    return out


def _engine(tt: np.ndarray, level: np.ndarray, slow: float) -> np.ndarray:
    f0 = 34.0 * slow
    ph = 2 * np.pi * f0 * tt
    return level * (np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph + 1.1))


def render(n_samples: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(5353)
    t_film = np.arange(n_samples) / SR
    bed = db(-38) * _band_noise(n_samples, 120, 2500, rng)
    fx = np.zeros(n_samples)
    events = []

    def ev(at, what, s):
        events.append({"film_s": round(float(at), 3), "sound": what, "segment": s["label"]})
    turned = km.summary("weak", "heavy")["turned_to_acc_t"]
    for s in tl.segments():
        sc = s["scene"]
        i0, i1 = int(s["t0"] * SR), min(n_samples, int(s["t1"] * SR))
        n = i1 - i0
        if n <= 0:
            continue
        tt = t_film[i0:i1]
        sim = sc["sim0"] + sc["rate"] * (tt - s["t0"])
        slow = 1.0 if sc["rate"] >= 0.9 or sc["rate"] == 0 else 0.7
        if sc["set"] == "cockpit":
            rows = km.simulate(sc["switch"], sc["ring"])
            rt = np.array([r["t"] for r in rows])
            th = np.interp(sim, rt, [r["theta_deg"] for r in rows])
            be = np.interp(sim, rt, [r["beta_deg"] for r in rows])
            if "turn" in sc:
                a0, a1 = sc["turn"]
                u = np.clip(((tt - s["t0"]) / (s["t1"] - s["t0"]) - 0.2) / 0.45, 0.0, 1.0)
                th = a0 + (a1 - a0) * u * u * (3 - 2 * u)
                be = np.zeros(n)
            running = th > -0.5 * km.ACC_DEG
            if sc["switch"] == "weak" and "turn" not in sc:
                k = np.clip((sim - turned) / 0.35, 0.0, 1.0) * (sim > turned)
                level = 1.0 - k
            else:
                level = running.astype(float)
            if sc["rate"] > 0 or "turn" in sc:
                fx[i0:i1] += db(-22) * _engine(tt, level, slow * (0.6 + 0.4 * level))
                fx[i0:i1] += db(-30) * level * _band_noise(n, 60, 700, rng)
            if sc["rate"] > 0:
                swing = np.abs(np.gradient(be) * SR) / 400.0
                if swing.max() > 0.05:
                    fx[i0:i1] += db(-19) * _jingle(n, rng, np.clip(swing + 0.08 * level, 0, 1.5))
                    ev(tt[int(np.argmax(swing > 0.05))], "the keys jingling as the bunch swings", s)
                if sim[0] < km.BUMP_T <= sim[-1]:
                    at = s["t0"] + (km.BUMP_T - sc["sim0"]) / sc["rate"]
                    _place(fx, at, _thud(rng, 1.3 if slow < 1 else 0.9), db(-8))
                    ev(at, "the bump: a thump through the car", s)
            # a click each time the plunger drops into a notch (RUN at 0, ACCESSORY at -ACC)
            for notch, name in ((-km.ACC_DEG, "ACCESSORY"), (0.0, "RUN")):
                near = np.abs(th - notch) < 1.0
                start = np.flatnonzero(near[1:] & ~near[:-1])
                for j in start[:1]:
                    if abs(th[0] - notch) > 3.0:
                        _place(fx, tt[j], _click(rng, 45, 2600.0 if name == "RUN" else 2200.0), db(-6))
                        ev(tt[j], f"a sharp click: the plunger drops into the {name} notch", s)
            if sc["switch"] == "weak" and not sc.get("turn") and sim[0] < turned + 0.3 <= sim[-1] and s["label"] == "D1-revs":
                at = s["t0"] + (turned + 0.3 - sc["sim0"]) / sc["rate"]
                kn = int(0.7 * SR)
                ch = np.sin(2 * np.pi * 1320 * np.arange(kn) / SR) * _env(kn, 0.005, 0.5)
                _place(fx, at, ch, db(-14))
                ev(at, "the warning chime as the lamps come on", s)
        else:
            car = sc["car"]
            st = [cp.state(car, float(x)) for x in sim[:: 480]]
            idx = np.minimum(np.arange(n) // 480, len(st) - 1)
            v = np.array([q["speed"] for q in st])[idx]
            on = np.array([1.0 if q["engine_on"] else 0.0 for q in st])[idx]
            off = np.array([1.0 if q["off_road"] else 0.0 for q in st])[idx]
            fx[i0:i1] += db(-22) * np.clip(v / cp.V, 0, 1) * (1 - off) * _band_noise(n, 60, int(900 * slow), rng)
            fx[i0:i1] += db(-24) * on * _engine(tt, np.ones(n), slow * 1.3)
            if off.max() > 0:
                fx[i0:i1] += db(-18) * off * _band_noise(n, 300, int(4000 * slow), rng) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * tt)))
                ev(tt[int(np.argmax(off > 0))], "grass and dirt under the tyres off the road", s)
            for axle in (0.0, cp.WHEELBASE / cp.V):
                tb = km.BUMP_T + axle
                if sim[0] < tb <= sim[-1]:
                    at = s["t0"] + (tb - sc["sim0"]) / sc["rate"]
                    _place(fx, at, _thud(rng, 1.4 if slow < 1 else 1.0), db(-6))
                    ev(at, "an axle thumps over the ridge", s)
        if s["t0"] == 0.0:
            ev(0.0, "frame 0: the engine idling and the keys rattling (alone for the first 0.4 s)", s)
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
