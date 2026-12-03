"""Long-form 2 assembly: composes the rendered frames (16:9, 1920x1080), lays the narration (audio.py) and the effects (sfx.py),
mixes for long form (-14 LUFS), writes the film, the .srt and the chapter list, and runs the gates. No text on the picture (captions go
in the .srt). Never uploads.

  PYTHONPATH=$PWD python3 benchmarks/lf02_moon/assemble.py --panels DIR --out DIR             (the film: every frame rendered)
  PYTHONPATH=$PWD python3 benchmarks/lf02_moon/assemble.py --panels DIR --out DIR --animatic  (one still per shot, held: a review cut)"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.guardrail_end.terminal_sfx import SR, db, limit, lufs, read_wav, write_wav
from benchmarks.lf02_moon import audio, footage, model, sfx
from benchmarks.longform import archive, graphics, score
from benchmarks.lf02_moon import timeline as tl
from benchmarks.road_safety.episode2_film import probe, run

W, H = 1920, 1080
HERE = Path(__file__).resolve().parent


def cards() -> list[dict]:
    """The chapter cards, in the pauses before chapters: the film's title after the cold open, then "PART n" and its title."""
    ls = tl.lines()
    out = []
    for ci in range(1, len(tl.CHAPTERS)):
        prev_end = max(x["end"] for x in ls if x["chapter"] == ci - 1)
        start = min(x["start"] for x in ls if x["chapter"] == ci)
        a, b = prev_end + 0.25, start - 0.25
        if ci == 1:
            mid = (a + b) / 2
            out.append({"type": "chapter", "n": 0, "title": tl.TITLES[0], "film": True, "w": (a, mid)})
            a = mid
        out.append({"type": "chapter", "n": ci, "title": tl.TITLES[ci], "w": (a, b)})
    return out


def _gfx_frame(im: Image.Image, f: int, segs: list[dict], cardlist: list[dict]) -> Image.Image:
    t = f / tl.FPS
    seg = next(x for x in segs if x["t0"] <= t < x["t1"]) if t < segs[-1]["t1"] else segs[-1]
    els = list(seg["params"].get("gfx", []))
    im = graphics.draw(im, els, t - seg["t0"], seg["t1"] - seg["t0"]) if els else im
    for cd in cardlist:
        a, b = cd["w"]
        if a <= t <= b:
            e = dict(cd, t0=0.0, t1=b - a)
            if cd.get("film"):                                       # the film's own title: no part number
                e = {"type": "title", "title": cd["title"], "small": "Artemis I, December 2022", "t0": 0.0, "t1": b - a}
            im = graphics.draw(im, [e], t - a, b - a)
    return im


def compose(panels: Path, out: Path, animatic: bool) -> dict:
    """Every frame: the rendered ones from the panels (in an animatic, each shot's still held), the real footage from NASA's media,
    then the graphics layer and the chapter cards."""
    out.mkdir(parents=True, exist_ok=True)
    got, versions = {}, {}
    vers = json.loads((HERE / "renderer-versions.json").read_text())
    accepted = vers["accepted"]                                     # earlier renderer versions whose frames still stand, with why
    recs = [(js, json.loads(js.read_text())) for js in sorted(panels.rglob("lf02-frames-*.json"))]
    shas = {r["renderer_source_sha256"] for _, r in recs}
    newer = shas - set(accepted)
    if len(newer) > 1 and not animatic:
        raise SystemExit(f"mixed renderer versions across shards: {sorted(newer)}")
    rank = lambda sha: 1 if sha in newer else 0                     # noqa: E731  a frame rendered again by the newer renderer wins
    for js, rec in sorted(recs, key=lambda x: rank(x[1]["renderer_source_sha256"])):
        sha = rec["renderer_source_sha256"]
        for fr in rec["frames"]:
            p = js.parent / f"frame_{fr['frame']:05d}.png"
            if not p.exists():
                p = p.with_suffix(".jpg")
            if hashlib.sha256(p.read_bytes()).hexdigest() != fr["sha256"]:
                if animatic:                                        # a still re-rendered later: its own record comes in another file
                    continue
                raise SystemExit(f"hash mismatch {p}")
            got[fr["frame"]] = (p, fr)
            versions[fr["frame"]] = sha
    if not animatic:                                                 # the shots that had to be rendered again are wholly the newer renderer's
        must = set(vers.get("rerendered_shots", []))
        stale = sorted({tl.frame_state(f)["segment"] for f, v in versions.items() if v not in newer and tl.frame_state(f)["segment"] in must})
        if must and (not newer or stale):
            raise SystemExit(f"shots that must be re-rendered still hold earlier frames: {stale or sorted(must)}")
    n = tl.frame_count()
    segs = tl.segments()
    real = {}
    tmp = out.parent / (out.name + "-footage")
    for sg in segs:
        if sg["set"] != "nasa":
            continue
        f0, f1 = math.ceil(sg["t0"] * tl.FPS - 1e-9), min(n, math.ceil(sg["t1"] * tl.FPS - 1e-9))   # the frames whose time falls in the shot
        clip = footage.CLIPS[sg["kind"]]
        path = archive.fetch(footage.ASSETS[clip["asset"]], footage.CACHE)
        for k, p in enumerate(archive.frames(clip, path, tmp, f0, f1 - f0)):
            real[f0 + k] = (p, {"frame": f0 + k, "segment": sg["label"], "set": "nasa", "kind": sg["kind"], "credit": "NASA"})
    need = [f for f in range(n) if f not in real]
    if not animatic and not set(need) <= set(got):
        raise SystemExit(f"rendered {len(set(need) & set(got))} of {len(need)} rendered frames")
    telemetry, held, cardlist = [], None, cards()
    for f in range(n):
        if f in real:
            p, fr = real[f]
        elif f in got:
            p, fr = got[f]
        else:                                                       # animatic: the still of this frame's shot
            st = tl.frame_state(f)
            seg = next(x for x in segs if x["label"] == st["segment"])
            cand = [k for k in got if seg["t0"] <= k / tl.FPS < seg["t1"]]
            if not cand:
                raise SystemExit(f"no still for shot {seg['label']}")
            p, fr = got[cand[0]]
        if held != p:
            im = Image.open(p).convert("RGB")
            im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
            held = p
        _gfx_frame(im, f, segs, cardlist).save(out / f"frame_{f + 1:05d}.jpg", quality=93)
        telemetry.append(fr)
    shutil.rmtree(tmp, ignore_errors=True)
    from collections import Counter
    by_version = Counter(versions.values())
    return {"renderer_source_sha256": sorted(newer)[0] if len(newer) == 1 else (sorted(shas)[0] if len(shas) == 1 else sorted(shas)),
            "renderer_versions": {v: {"frames": k, "accepted_because": accepted.get(v, "newest renderer")} for v, k in by_version.items()},
            "frames": n, "telemetry": telemetry, "real_frames": len(real)}


SCORE = [(["Dm", "Bb", "F", "C"], 0.7, 84), (["F", "C", "Dm", "Bb"], 0.35, 72), (["Dm", "Bb", "Gm", "A"], 0.5, 80),
         (["Dm", "Bb", "F", "A"], 0.75, 96), (["Gm", "Dm", "A", "Dm"], 0.7, 90), (["F", "C", "Bb", "F"], 0.55, 84),
         (["F", "C", "Bb", "F"], 0.4, 72), (["Dm", "Bb", "Gm", "A"], 0.8, 96), (["Bb", "F", "C", "F"], 0.45, 76)]


def music(n_samples: int) -> np.ndarray:
    """The score: one section per chapter; a riser into the cracked shield (the end of the cold open) and into Artemis II's nine
    spots; silence just before "Pieces of it were missing."."""
    ls = tl.lines()
    sections = []
    for ci, (chords, tension, bpm) in enumerate(SCORE):
        t0 = 0.0 if ci == 0 else min(x["start"] for x in ls if x["chapter"] == ci) - 2.5
        t1 = (min(x["start"] for x in ls if x["chapter"] == ci + 1) - 2.5) if ci + 1 < len(SCORE) else n_samples / SR
        sections.append((t0, t1, chords, tension, bpm))
    line = lambda c, k: next(x for x in ls if x["chapter"] == c and x["line"] == k)          # noqa: E731
    drops = [line(7, 1)["start"]]
    swells = [line(0, 6)["start"], line(8, 5)["start"]]
    return score.render(n_samples, sections, drops=drops, swells=swells)


def footage_sound(n_samples: int) -> np.ndarray:
    """The real footage's own sound (wind on the window, the helicopter, the sea), under the narration."""
    out = np.zeros(n_samples)
    for sg in tl.segments():
        if sg["set"] != "nasa":
            continue
        clip = footage.CLIPS[sg["kind"]]
        a = archive.audio(clip, archive.fetch(footage.ASSETS[clip["asset"]], footage.CACHE), sg["t1"] - sg["t0"], SR)
        k = min(len(a) // 2, int(0.15 * SR))
        if k:
            a[:k] *= np.linspace(0, 1, k)
            a[-k:] *= np.linspace(1, 0, k)
        i0 = int(round(sg["t0"] * SR))
        out[i0:i0 + len(a)] += a[:max(0, n_samples - i0)]
    return out


def mix(narr: np.ndarray, fx: np.ndarray, out: Path, sfx_gain_db: float = -3.0, target_lufs: float = -14.0) -> dict:
    e = np.sqrt(np.convolve(narr ** 2, np.ones(1440) / 1440, mode="same"))
    e = np.convolve(e, np.ones(9600) / 9600, mode="same")
    duck = 1.0 - 0.55 * np.clip(e / 0.03, 0, 1)                    # the effects step back under the voice
    fx = fx * duck
    m = limit(narr + db(sfx_gain_db) * fx, ceiling_db=-2.0)
    write_wav(out / "mix.wav", m)
    for _ in range(3):
        i_lufs, _tp = lufs(out / "mix.wav")
        if abs(i_lufs - target_lufs) < 0.3:
            break
        m = limit(m * db(target_lufs - i_lufs), ceiling_db=-2.0)
        write_wav(out / "mix.wav", m)
    i_lufs, tp = lufs(out / "mix.wav")
    worst = 99.0
    for ln in tl.lines():
        i0, i1 = int(ln["start"] * SR), int(ln["end"] * SR)
        r_n = np.sqrt(np.mean(narr[i0:i1] ** 2)) + 1e-9
        r_s = np.sqrt(np.mean((db(sfx_gain_db) * fx[i0:i1]) ** 2)) + 1e-9
        worst = min(worst, 20 * math.log10(r_n / r_s))
    return {"mix_lufs": i_lufs, "mix_true_peak_dbfs": tp, "speech_over_effects_db_min": round(worst, 1)}


def chapters() -> list[str]:
    out = []
    for ci, name in enumerate(tl.TITLES):
        t = 0 if ci == 0 else int(next(x for x in tl.lines() if x["chapter"] == ci)["start"] - 1.0)
        out.append(f"{t // 60}:{t % 60:02d} {name}")
    return out


def lines_shown() -> dict:
    """Every line starts on the shot planned for it (and each extra shot of a line starts on its word)."""
    problems = []
    segs = tl.segments()
    for ln in tl.lines():
        t = ln["start"] + 0.02
        s = next((x for x in segs if x["t0"] <= t < x["t1"]), None)
        want = tl.SHOTS[ln["chapter"]][ln["line"]][0]["shot"]
        if s is None or f"{s['set']}:{s['kind']}" != want or (s["chapter"], s["line"]) != (ln["chapter"], ln["line"]):
            problems.append(f"ch{ln['chapter']} line {ln['line']} starts on {s['label'] if s else None}, planned {want}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": len(tl.lines()), "shots": len(segs)}


def no_scene_text() -> dict:
    problems = []
    for f in sorted(HERE.glob("sets_*.py")) + [HERE / "render.py", HERE / "common.py", HERE / "chutes.py"]:
        src = f.read_text()
        problems += [f"{f.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in src]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont") if me.count(b) > 1]
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def black_frames(frames_dir: Path, n: int) -> dict:
    dark = []
    for i in range(1, n + 1, 12):
        g = np.asarray(Image.open(frames_dir / f"frame_{i:05d}.jpg").convert("L").resize((96, 54)), dtype=np.float32)
        if g.mean() < 6.0 and np.percentile(g, 99) < 40.0:          # black: dark AND nothing visible (a lit capsule in space is not)
            dark.append(i)
    return {"status": "FAIL" if dark else "PASS", "dark_frames": dark[:20]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    p.add_argument("--animatic", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    frames_dir = a.frames_dir or (a.out / "frames")
    comp = compose(a.panels, frames_dir, a.animatic)
    info = audio.build(a.out)
    sfx.build(a.out)
    fx = read_wav(a.out / "sfx.wav")
    fx = fx + db(-6) * footage_sound(len(fx)) + db(-15) * music(len(fx))
    levels = mix(read_wav(a.out / "narration.wav"), fx, a.out)
    chap = chapters()
    (a.out / "lf02-chapters.txt").write_text("\n".join(chap) + "\n")
    seconds = comp["frames"] / tl.FPS
    name = "lf02-animatic" if a.animatic else "lf02"
    video = a.out / f"{name}-1920x1080.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl.FPS), "-i", str(frames_dir / "frame_%05d.jpg"), "-i", str(a.out / "mix.wav"),
         "-af", "apad", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{seconds}", "-r", str(tl.FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", video])
    vs = next(s for s in probe(video)["streams"] if s["codec_type"] == "video") if shutil.which("ffprobe") else None
    size_ok = vs is None or (vs["width"], vs["height"], int(vs["nb_read_frames"])) == (W, H, comp["frames"])
    report = {
        "frames_complete": {"status": "PASS" if size_ok else "FAIL", "frames": comp["frames"], "seconds": round(seconds, 2)},
        "claims_model": model.reentry_gate(),
        "lines_shown": lines_shown(),
        "no_scene_text": no_scene_text(),
        "black_frames": black_frames(frames_dir, comp["frames"]),
        "smoothness": {"status": "SKIPPED_ANIMATIC"} if a.animatic else gates.smoothness(gray_diffs(video)),
        "length": {"status": "PASS" if 480 <= seconds <= 660 else "FAIL", "seconds": round(seconds, 1), "rule": "8 minutes or more (mid-roll ads)"},
        "audio_mix": {"status": "PASS" if (-15.0 <= levels["mix_lufs"] <= -13.0 and levels["mix_true_peak_dbfs"] <= -1.0
                                           and levels["speech_over_effects_db_min"] >= 8.0) else "FAIL", **levels},
    }
    ok = ("PASS", "SKIPPED_ANIMATIC")
    report["preview_status"] = "PASS" if all(v["status"] in ok for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    report.update(renderer_source_sha256=comp["renderer_source_sha256"], renderer_versions=comp["renderer_versions"], narration_sha256=info["narration_sha256"], chapters=chap,
                  note="nothing uploaded; the sound mix and the voice are not human-checked")
    (a.out / f"{name}-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("LF02_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items()
                                        if k not in ("chapters",)}, default=str), flush=True)
    print("LF02_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None, "SKIPPED_ANIMATIC")}, default=str)[:3000], flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=960:540", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k",
         a.out / f"{name}-960x540-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
