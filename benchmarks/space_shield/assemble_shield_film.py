"""EP.42: composes the rendered space junk film frames, builds the sound mix (frozen narration in the channel's Bumper voice
+ effects placed from the model, shield_sfx, with the channel's signature reveal sting), burns in the narration captions in the
channel's caption look (benchmarks/identity/captions.py) and runs every gate that can be decided from the clip.

Gates: physics, pace, opening hook, line alignment, telemetry, visible action, no scene text, smoothness, black opening, captions
(on the picture and within the width), audio. No loop gate: the end belongs to the next part's teaser (playbook section 10). No
text on the picture other than the captions. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.space_shield import shield_motion as m
from benchmarks.space_shield import shield_sfx as sfx
from benchmarks.space_shield import shield_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep42-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    for src in ("render_shield_3d.py", "real_scene.py", "real_sets.py"):
        txt = (Path(__file__).resolve().parent / src).read_text()
        problems += [f"renderer creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], str]:
    out.mkdir(parents=True, exist_ok=True)
    frames, sha = {}, None
    for js in sorted(panels.rglob("shield-frames-*.json")):
        rec = json.loads(js.read_text())
        if sha is None:
            sha = rec["renderer_source_sha256"]
        elif rec["renderer_source_sha256"] != sha:
            raise SystemExit("mixed renderer versions across shards")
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
        raise SystemExit(f"rendered {len(frames)} frames, expected exactly frames 0..{n - 1}")
    return [frames[i] for i in range(n)], sha


def telemetry_matches_model(frames: list[dict], segs: list[dict]) -> dict:
    """Every frame was drawn from the model state of its simulated time: the junk's flight and the hit, the bumper's hole, the
    spray's front and spread, the cloth's bow, the race."""
    problems = []
    for fr in frames:
        sh = tl.frame_state(fr["frame"], segs)
        t = sh["t"]
        p = fr["parts"][0]
        bad = []
        if abs(p["t"] - round(t, 9)) > 1e-9:
            bad.append("simulated time")
        if sh["segment"] == "A1-orbit":
            if p.get("hit") != (t >= 0) or abs(p.get("junk_dist_m", -1) - (round(-m.V_IMPACT * t, 4) if t < 0 else 0.0)) > 1e-3:
                bad.append("junk")
        if sh["variant"] == "whipple":
            cl, ca = m.cloud(t), m.caught(t)
            if abs(p.get("cloud_front", -1) - cl["front"]) > 1e-4 or abs(p.get("bulge_m", -1) - ca["bulge"]) > 1e-4 or p.get("wall_hit"):
                bad.append("shield")
        if sh["variant"] == "race" and (abs(p.get("fleck_m", -1) - m.fleck_y(t)) > 1e-4 or abs(p.get("bullet_m", -1) - m.bullet_y(t)) > 1e-4):
            bad.append("race")
        if bad:
            problems.append(f"frame {fr['frame']}: {', '.join(bad)} differ from the model")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """Frame 1 is the station over the Earth with the junk flying in; it hits in the opening; the shield shots show the junk
    punching the bumper, the spray, the cloth catching it, the wall untouched; the fleck outruns the bullet tenfold; a shield panel
    lifted off the hull; the chipped window; the tracked stage; the burn; Bumper looking out, then shrugging."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    p0 = frames[0]["parts"][0]
    if p0["variant"] != "iss" or p0.get("hit") or p0.get("junk_dist_m", 0) < 20:
        problems.append("the first frame is not the station with the junk flying in")
    if not any(p.get("hit") for p in by.get("A1-orbit", [])):
        problems.append("the hit is not seen in the opening")
    for seg in ("A2-burst", "D1-punch"):
        ps = by.get(seg, [])
        if not ps or ps[0]["pellet_x"] >= 0 or ps[-1]["hole_r"] <= 0:
            problems.append(f"the junk is not seen punching the bumper in {seg}")
    if not by.get("D2-spray") or by["D2-spray"][-1]["cloud_r"] <= by["D2-spray"][0]["cloud_r"]:
        problems.append("the spray is not seen spreading")
    e = by.get("E1-cloth", []) + by.get("E2-wall", [])
    if not e or max(p["bulge_m"] for p in e) < 0.8 * m.BULGE_MAX or any(p["wall_hit"] for p in e):
        problems.append("the cloth is not seen catching the spray (or the wall is hit)")
    r = by.get("B1-race", [])
    if not r or r[-1]["fleck_m"] < 10 * r[-1]["bullet_m"] - 1e-6:
        problems.append("the fleck is not seen outrunning the bullet tenfold")
    if not any(p.get("panel_lifted") for p in by.get("C2-gap", [])):
        problems.append("the lifted shield panel is not shown")
    if not all(p.get("chip_mm") for p in by.get("F2-chip", [{}])):
        problems.append("the chipped window is not shown")
    if not all("stage_tumble" in p for p in by.get("G1-tracked", [{}])):
        problems.append("the tracked stage is not shown")
    if not by.get("G2-dodge") or by["G2-dodge"][-1].get("station_dz_m", 0) <= 0:
        problems.append("the station is not seen moving out of the way")
    if not by.get("H2-shrug") or by["H2-shrug"][-1].get("bumper") != "shrug":
        problems.append("Bumper does not shrug at the end")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "first_frame": p0}


def audio_mix(levels: dict) -> dict:
    problems = []
    if not -16.5 <= levels["mix_lufs"] <= -13.5:
        problems.append(f"mix loudness {levels['mix_lufs']} LUFS outside -16.5..-13.5")
    if levels["mix_true_peak_dbfs"] > -1.0:
        problems.append(f"true peak {levels['mix_true_peak_dbfs']} dBFS above -1")
    if levels["speech_over_effects_db_min"] < 8.0:
        problems.append(f"a line is only {levels['speech_over_effects_db_min']} dB above the effects")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, **levels}


def probe_video(video: Path) -> dict:
    if shutil.which("ffprobe"):
        return probe(video)
    import cv2
    cap = cv2.VideoCapture(str(video))
    n, w, h = 0, 0, 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        n += 1
        h, w = fr.shape[:2]
    cap.release()
    return {"streams": [{"codec_type": "video", "width": w, "height": h, "nb_read_frames": str(n), "counted_by": "opencv decode"}]}


def apply_subject_boxes(frames: list[dict], path: Path) -> dict:
    """Swap in re-measured subject boxes (same scene, same cameras, a truer measurement); the pixels are untouched."""
    if not path or not path.exists():
        return {}
    rec = json.loads(path.read_text())
    for b in rec["frames"]:
        fr = frames[b["frame"]]
        if fr["segment"] != b["segment"]:
            raise SystemExit(f"subject box for frame {b['frame']} is for {b['segment']}, the frame is {fr['segment']}")
        fr["parts"][0]["subject_box_rendered"] = fr["parts"][0].get("subject_box")
        fr["parts"][0]["subject_box"] = b["subject_box"]
    return {"subject_boxes_remeasured": f"frames {rec['frames'][0]['frame']}-{rec['frames'][-1]['frame']} from {path.name}",
            "measuring_renderer_sha256": rec["renderer_source_sha256"]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    p.add_argument("--subject-boxes", type=Path, default=AUDIO_DIR / "opening-subject-boxes.json",
                   help="re-measured subject boxes (the renderer's --telemetry-only pass) that replace the frames' own for the hook gate")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    frames_dir = a.frames_dir or (a.out / "frames")
    segs = tl.segments()
    n = tl.frame_count()
    frames, sha = compose(a.panels, frames_dir, n)
    remeasured = apply_subject_boxes(frames, a.subject_boxes)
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
    video = a.out / "shield-film-1080x1920.mp4"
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
    report = {
        "shield_physics": m.shield_physics(),
        "pace": tl.pace(segs),
        "opening_hook": {**hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS), **remeasured},
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_model": telemetry_matches_model(frames, segs),
        "visible_action": visible_action(frames),
        "no_scene_text": no_scene_text(),
        "smoothness": gates.smoothness(gray_diffs(video)),
        "black_opening": verify_no_black_opening(video, (0, 1440), a.out),
        "captions_visible": cap,
        "audio_mix": audio_mix(levels),
    }
    report["preview_status"] = "PASS" if not problems and all(v["status"] in ("PASS", "AUTO_PASS_HUMAN_REVIEW_PENDING") for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    report.update(problems=problems, renderer_source_sha256=sha, frames=n, seconds=round(seconds, 3), narration_sha256=narration_sha,
                  loop="none: the end belongs to the next part's teaser (playbook section 10)",
                  segments=[{k: s[k] for k in ("label", "t0", "t1", "sim0", "sim1", "time_scale")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "shield-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("SHIELD_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("SHIELD_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "shield-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
