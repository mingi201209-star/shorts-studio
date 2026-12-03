"""EP.44: composes the launch film (the frozen opening's frames 0-127 from render_launch_3d.py, every later frame from
render_launch_film.py), builds the sound mix (frozen narration in Bumper's voice + effects, launch_sfx, with the channel's
signature reveal sting on the flame trench), burns in the narration captions in the channel's caption look and runs every gate
that can be decided from the clip.

Gates: physics, pace, opening hook, line alignment, telemetry, visible action, reveal sting, no scene text, smoothness, black
opening, captions, audio. No loop gate: the end belongs to the next part's teaser. No text on the picture other than the captions.
Never uploads."""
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
from benchmarks.launch_deluge import launch_film_timeline as tl
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_sfx as sfx
from benchmarks.launch_deluge import launch_timeline as op
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep44-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)
RECORDS = {"launch-frames-*.json": "opening", "launch-film-frames-*.json": "film"}


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    srcs = [Path(__file__).resolve().parent / s for s in ("render_launch_3d.py", "render_launch_film.py", "pad.py", "launch_extra.py")]
    srcs += [ROOT / "benchmarks/reentry_shield/film_dress.py"]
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
    """Every frame was drawn at the simulated time and shot place its timeline gives it (the opening's from the opening timeline)."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = fr["segment"] != st["segment"] or abs(p["t"] - round(st["t"], 6)) > 1e-5
        if f >= tl.OPENING_FRAMES:
            bad = bad or abs(p.get("u", -1) - round(st["u"], 5)) > 1e-5 or p.get("pool") != bool(st.get("pool"))
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']:.4f}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """The roar under the lit rocket, the water pouring before liftoff, the water tower, the Olympic pool beside the pad, the fire
    in the trench, the steam clouds, the climb clear of the tower, and Bumper far off, fine, thumb up."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    if not by.get("B1-roar") or min(p["flame"] for p in by["B1-roar"]) < 0.5:
        problems.append("the rocket is not roaring in B1-roar")
    for seg in ("C1-before", "C2-floods", "D1-tower", "D2-pool"):
        ps = by.get(seg, [])
        if not ps or any(p["boosters_lit"] for p in ps):
            problems.append(f"{seg} is not before liftoff")
    if not by.get("C2-floods") or not all(p["water_on"] for p in by["C2-floods"]):
        problems.append("the pad is not flooding in C2-floods")
    if not by.get("D2-pool") or not all(p.get("pool") for p in by["D2-pool"]):
        problems.append("the Olympic pool is not on screen")
    ps = by.get(tl.REVEAL, [])
    if not ps or min(p["flame"] for p in ps) < 0.5 or not all(p["water_on"] for p in ps):
        problems.append("the reveal is not the fire meeting the water in the trench")
    if not by.get("G1-climbs") or by["G1-climbs"][-1]["rocket_h_m"] < 120.0:
        problems.append("the rocket does not climb clear of the tower")
    end = by.get("H2-fine", [])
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
    video = a.out / "launch-film-1080x1920.mp4"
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
        "launch_physics": m.launch_physics(),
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
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "launch-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("LAUNCH_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("LAUNCH_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "launch-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
