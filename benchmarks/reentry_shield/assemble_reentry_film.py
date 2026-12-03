"""EP.43: composes the reentry film (the frozen opening's frames 0-127 from render_reentry_3d.py, every later frame from
render_reentry_film.py), builds the sound mix (frozen narration in Bumper's voice + effects, reentry_sfx, with the channel's
signature reveal sting on the cut-open shield), burns in the narration captions in the channel's caption look and runs every gate
that can be decided from the clip.

Gates: physics, pace, opening hook, line alignment, telemetry (every frame drawn by the shot the timeline gives it), visible action,
no scene text, smoothness, black opening, captions (on the picture and within the width), audio. No loop gate: the end belongs to
the next part's teaser. No text on the picture other than the captions. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.identity import captions
from benchmarks.reentry_shield import reentry_film_timeline as tl
from benchmarks.reentry_shield import reentry_motion as m
from benchmarks.reentry_shield import reentry_sfx as sfx
from benchmarks.reentry_shield import reentry_timeline as op
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep43-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)
RECORDS = {"reentry-frames-*.json": "opening", "reentry-film-frames-*.json": "film"}


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    srcs = [Path(__file__).resolve().parent / s for s in ("render_reentry_3d.py", "render_reentry_film.py", "orion.py")]
    srcs += sorted((ROOT / "benchmarks/lf02_moon").glob("sets_*.py"))
    for src in srcs:
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], dict]:
    out.mkdir(parents=True, exist_ok=True)
    frames, shas = {}, {}
    for pattern, kind in RECORDS.items():
        for js in sorted(panels.rglob(pattern)):
            rec = json.loads(js.read_text())
            if shas.setdefault(kind, rec["renderer_source_sha256"]) != rec["renderer_source_sha256"]:
                raise SystemExit(f"mixed {kind} renderer versions across shards")
            for fr in rec["frames"]:
                f = fr["frame"]
                if (kind == "opening") != (f < tl.OPENING_FRAMES):
                    raise SystemExit(f"frame {f} came from the {kind} renderer")
                path = js.parent / f"frame_{f:05d}.png"
                if hashlib.sha256(path.read_bytes()).hexdigest() != fr["parts"][0]["sha256"]:
                    raise SystemExit(f"hash mismatch {path}")
                im = Image.open(path).convert("RGB")
                im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
                im.save(out / f"frame_{f + 1:04d}.png")
                frames[f] = fr
    if sorted(frames) != list(range(n)):
        missing = sorted(set(range(n)) - set(frames))
        raise SystemExit(f"rendered {len(frames)} frames, expected exactly frames 0..{n - 1} (missing {missing[:10]})")
    return [frames[i] for i in range(n)], shas


def telemetry_matches_timeline(frames: list[dict], segs: list[dict]) -> dict:
    """Every later frame was drawn by the set and camera its shot gives it, at its place in the shot; the opening frames by the
    frozen opening (their glow from the model)."""
    problems = []
    hits = op.hits_at()
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        if f < tl.OPENING_FRAMES:
            bad = abs(p["glow"] - round(m.glow(f / tl.FPS, hits), 4)) > 1e-4
        else:
            bad = fr["segment"] != st["segment"] or p.get("set") != st["set"] or p.get("kind") != st["kind"] or abs(p.get("u", -1) - round(st["u"], 5)) > 1e-5
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']}/{p.get('kind')}, the timeline gives {st['segment']}/{st['kind']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """The capsule glowing on entry, the Sun beside it on "half as hot as the Sun's surface", the shield cut open and burning,
    the calm cabin, the parachutes, the splash, the manikin in the commander's seat, and Bumper fine in a boat, thumb up."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    for seg in ("B1-pileup", "B2-shock", "C1-squeeze", "C2-plasma", "D1-face"):
        ps = by.get(seg, [])
        if not ps or min(p["glow"] for p in ps) < 0.5:
            problems.append(f"the capsule is not glowing in {seg}")
    if not by.get("D2-sun") or not all(p.get("sun_disc") for p in by["D2-sun"]):
        problems.append("the Sun is not on screen for the comparison")
    if not any(fr["parts"][0].get("set") == "cut" for fr in frames if fr["segment"] == tl.REVEAL):
        problems.append("the reveal is not the cut-open shield")
    if not by.get("F1-cabin") or any(p.get("manikin") for p in by["F1-cabin"]):
        problems.append("the calm cabin is not shown")
    if not by.get("G2-splash"):
        problems.append("the splash is not shown")
    if not by.get("H1-manikin") or not all(p.get("manikin") for p in by["H1-manikin"]):
        problems.append("the manikin is not in the commander's seat")
    end = by.get("H2-bumper", [])
    if not end or end[-1].get("bumper") != "thumbs_up":
        problems.append("Bumper is not seen fine at the end (thumb up)")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    frames_dir = a.frames_dir or (a.out / "frames")
    segs = tl.segments()
    n = tl.frame_count()
    frames, shas = compose(a.panels, frames_dir, n)
    audio = json.loads((AUDIO_DIR / "audio-validation.json").read_text())
    narration_sha = hashlib.sha256((AUDIO_DIR / "narration.wav").read_bytes()).hexdigest()
    if narration_sha != audio["narration_sha256"]:
        raise SystemExit("narration.wav differs from the frozen audio")
    seconds = n / tl.FPS
    levels = sfx.build(AUDIO_DIR / "narration.wav", a.out, seconds)
    ass = a.out / "film.ass"
    ass_text = captions.restyle((AUDIO_DIR / "film.ass").read_text(encoding="utf8"))
    ass.write_text(ass_text, encoding="utf8")
    widest = captions.widest_line_px(ass_text)
    video = a.out / "reentry-film-1080x1920.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl.FPS), "-i", str(frames_dir / "frame_%04d.png"), "-i", str(a.out / "mix.wav"),
         "-vf", f"setpts=N/({tl.FPS}*TB),{captions.ass_filter(ass)}", "-af", "apad", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{seconds}", "-r", str(tl.FPS),
         "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", video])
    info = probe_video(video)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    problems = []
    if (vs["width"], vs["height"], int(vs["nb_read_frames"])) != (W, H, n):
        problems.append(f"video is {vs['width']}x{vs['height']} with {vs['nb_read_frames']} frames, expected {n}")
    cues = [c for c in audio["cues"] if c["end"] <= seconds - 0.1]
    cap = verify_captions_over_picture(video, frames_dir, [((c["start"] + c["end"]) / 2, CAPTION_BAND) for c in cues], a.out, fps=tl.FPS)
    if widest > captions.MAX_LINE_PX:
        cap = {"status": "FAIL", "reason": f"a caption line is {widest:.0f} px wide (max {captions.MAX_LINE_PX})", **cap}
    cap["widest_line_px"] = round(widest)
    events = json.loads((a.out / "sfx-events.json").read_text())
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    report = {
        "reentry_physics": m.reentry_physics(),
        "pace": tl.pace(segs),
        "opening_hook": hook_gate.opening_hook(frames, op.segments(opening_only=True), op.line1_seconds() + op.GAP_S, tl.FPS),
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_timeline": telemetry_matches_timeline(frames, segs),
        "visible_action": visible_action(frames),
        "reveal_sting": {"status": "PASS" if len(sting) == 1 and sting[0]["segment"] == tl.REVEAL else "FAIL", "events": sting},
        "no_scene_text": no_scene_text(),
        "smoothness": gates.smoothness(gray_diffs(video)),
        "black_opening": verify_no_black_opening(video, (0, 1440), a.out),
        "captions_visible": cap,
        "audio_mix": audio_mix(levels),
    }
    report["preview_status"] = "PASS" if not problems and all(v["status"] in ("PASS", "AUTO_PASS_HUMAN_REVIEW_PENDING") for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    report.update(problems=problems, renderer_source_sha256=shas, frames=n, seconds=round(seconds, 3), narration_sha256=narration_sha,
                  loop="none: the end belongs to the next part's teaser (playbook section 10)",
                  segments=[{k: s[k] for k in ("label", "t0", "t1", "set", "kind")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "reentry-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("REENTRY_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("REENTRY_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "reentry-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
