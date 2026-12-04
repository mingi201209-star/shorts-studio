"""EP.51 v2: composes the corner-crash-test film (every frame from render_overlap_film.py on overlap_v2_timeline), builds the sound mix
(frozen narration in Andrew's narrator voice, after the first frame's 0.4 s of crash sound, + effects, overlap_sfx.render_v2, with the
channel's signature reveal sting on the new car glancing off the tree), burns in the narration captions in the channel's caption look
and runs every gate that can be decided from the clip.

Gates: physics, pace, opening hook, line alignment, telemetry, visible action, reveal sting, no scene text, smoothness, black
opening, captions, audio. No teaser and no mascot lines (the explainer format). No text on the picture other than the captions.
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
from benchmarks.small_overlap import overlap_motion as m
from benchmarks.small_overlap import overlap_sfx as sfx
from benchmarks.small_overlap import overlap_v2_timeline as tl
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = tl.AUDIO_DIR
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)
RECORDS = {"overlap-film-frames-*.json": "film"}


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    srcs = [Path(__file__).resolve().parent / s for s in ("render_overlap_3d.py", "render_overlap_film.py")]
    srcs += [ROOT / "benchmarks/reentry_shield/film_dress.py", ROOT / "benchmarks/rollover/render_rollover_3d.py", ROOT / "benchmarks/rollover/rural.py",
             ROOT / "benchmarks/security_bollard/film_parts.py", ROOT / "benchmarks/side_pole/render_pole_film.py"]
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
        t_want = round(st["t"], 6)                                          # (the film draws the approach before first touch)
        posed = t_want is None and st.get("pose") is not None                # a pose: the renderer holds the car at its pose's own time
        bad = fr["segment"] != st["segment"] or (not posed and ((p["t"] is None) != (t_want is None) or
                                                                 (t_want is not None and abs(p["t"] - t_want) > 1e-5)))
        if True:
            bad = bad or abs(p.get("u", -1) - round(st["u"], 5)) > 1e-5 or p.get("hit") != st.get("hit") or p.get("pose") != st.get("pose")
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def overlap_physics() -> dict:
    """The model's claims at the test's 40 mph: a corner hit misses both crash rails; the old car's wheel is shoved back toward the
    driver's feet and the car stops on the trunk; the new car's wheel is turned outward (shoved back far less) and the car glances off and
    rolls on past the tree."""
    old, new = m.summary("old"), m.summary("new")
    problems = []
    if old["speed_mph"] != 40 or not (old["rails_miss"] and new["rails_miss"]):
        problems.append("the hit is not a 40 mph corner hit that misses the crash rails")
    if old["wheel_back_m"] < 0.3 or old["stopped_t"] is None:
        problems.append(f"the old car's wheel is shoved back {old['wheel_back_m']} m / the car does not stop on the trunk")
    if new["wheel_back_m"] > 0.5 * old["wheel_back_m"]:
        problems.append("the new car's wheel is shoved back about as far as the old car's")
    if new["contact_ended"] is None or new["exit_mph"] < 15:
        problems.append("the new car does not glance off the trunk")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "old": old, "new": new}


def visible_action(frames: list[dict]) -> dict:
    """Line 1: the blue car's corner in the test barrier's rounded edge; line 2: the silver car's corner in the tree, the rails shown
    (see-through) passing inside the trunk; line 3: see-through, the wheel shoved back toward the dummy's feet; line 4: a car running at
    the older test's full-width barrier, then the silver car stopped on the tree, crushed; line 5: see-through, the wheel turned
    outward; the reveal: the car glancing off the tree and rolling on past it."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    old, new = m.summary("old"), m.summary("new")
    problems = []
    a1 = by.get("A1-test", [])
    if not a1 or any(p["barrier"] != "corner" or p["crush_m"] <= 0.0 for p in a1):
        problems.append("A1 does not show the corner in the test barrier")
    a2 = by.get("A2-tree", [])
    if not a2 or any(not p["tree"] or p["kind"] != "old" for p in a2) or not a2[-1]["rails"]:
        problems.append("A2 does not show the corner in the tree with the rails shown")
    a3 = by.get("A3-wheel", [])
    if not a3 or not a3[-1]["rails"] or a3[-1]["wheel_back_m"] < 0.2 or a3[-1].get("driver") != "seated":
        problems.append("A3 does not show the wheel shoved back toward the driver's feet")
    b1 = by.get("B1-old-test", [])
    if not b1 or any(p["barrier"] != "wide" or p["t"] >= 0 for p in b1):
        problems.append("B1 does not show a car running at the full-width barrier")
    b2 = by.get("B2-crumpled", [])
    if not b2 or any(p["mph"] > 0.1 or p["crush_m"] < 0.8 * old["crush_m"] or not p["tree"] for p in b2):
        problems.append("B2 does not show the silver car stopped on the tree, crushed")
    c1 = by.get("C1-outward", [])
    if not c1 or not all(p["rails"] for p in c1) or c1[-1]["wheel_out_deg"] < 10 or c1[-1]["wheel_back_m"] > 0.5 * old["wheel_back_m"]:
        problems.append("C1 does not show the wheel turned outward, see-through")
    rv = by.get(tl.REVEAL, [])
    if not rv or rv[0]["t"] > new["contact_ended"] or rv[-1]["car_xy"][1] < m.YT + 2.0 or not all(p["tree"] for p in rv):
        problems.append("the reveal does not show the car glancing off the tree and rolling on past it")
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
    video = a.out / "overlap-film-1080x1920.mp4"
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
        "overlap_physics": overlap_physics(),
        "pace": tl.pace(segs),
        "opening_hook": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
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
                  loop="none", format="explainer: the odd thing, why, what the old way missed; no mascot, no teaser",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "overlap-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("OVERLAP_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("OVERLAP_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "overlap-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
