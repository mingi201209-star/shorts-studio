"""EP.40: composes the rendered bird strike film frames, builds the sound mix (frozen narration in the channel's Bumper voice
+ effects placed from the model, bird_sfx, with the channel's signature reveal sting), burns in the narration captions in the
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
from benchmarks.bird_strike import bird_motion as m
from benchmarks.bird_strike import bird_sfx as sfx
from benchmarks.bird_strike import bird_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep40-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    for src in ("render_bird_3d.py", "bird_parts.py", "bird_more.py"):
        txt = (Path(__file__).resolve().parent / src).read_text()
        problems += [f"renderer creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], str]:
    out.mkdir(parents=True, exist_ok=True)
    frames, sha = {}, None
    for js in sorted(panels.rglob("bird-frames-*.json")):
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
    """Every frame was drawn from the model state of its simulated time: the goose's path and the fan's turn in the air, the hit's
    blade count, the tip's piece, the test cell's cannon bird, fan speed and thrust."""
    problems = []
    hit_t = m.CANNON_L / m.CANNON_V
    for fr in frames:
        sh = tl.frame_state(fr["frame"], segs)
        t = sh["t"]
        p = fr["parts"][0]
        r = p.get("rest", {})
        bad = []
        if abs(p["t"] - round(t, 6)) > 1e-6:
            bad.append("simulated time")
        g = m.goose(t)
        if abs(p["goose"][1] - g["y"]) > 1e-3 or abs(p["goose"][0] - g["x"]) > 1e-3:
            bad.append("goose")
        if sh["variant"] != "cell" and abs(p["fan_angle"] - m.fan_angle(t)) > 1e-4:
            bad.append("fan")
        if sh.get("slice") and t > 0 and r.get("blades_hit") != m.blades_hit(t):
            bad.append("blades through the goose")
        if sh.get("frag") and (abs(r.get("fragment_r", 0) - m.fragment(t)["r"]) > 1e-3 or r.get("caught") != m.fragment(t)["caught"]):
            bad.append("tip piece")
        if sh["variant"] == "cell":
            rpm = m.fan_rpm_cell(t, hit_t if sh.get("wreck") else None)
            if abs(r.get("fan_rpm", -1) - rpm) > 0.05:
                bad.append("test fan speed")
            if sh.get("cannon") and abs(r.get("bird_ahead_m", -1) - max(0.0, m.cannon_bird(t))) > 1e-3:
                bad.append("cannon bird")
            if sh.get("thrust") and abs(r.get("thrust_frac", -1) - m.thrust_frac(sh["u"])) > 1e-3:
                bad.append("thrust")
        if bad:
            problems.append(f"frame {fr['frame']}: {', '.join(bad)} differ from the model")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """Frame 1 is the plane climbing with the goose flying at its engine; it reaches the fan in the opening; the tips' shock fronts
    show; seven blades cut through it; the bent blades turn; in the x-ray look a tip's piece flies off and is caught; the belt is
    shown; the test cell's cannon fires and the bird flies into the running engine; the big bird wrecks the fan and it runs down with
    smoke and no fire; small birds go through and the thrust stays at three quarters or more; Bumper waves from the window."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    p0 = frames[0]["parts"][0]
    if p0["variant"] != "plane" or p0["goose_ahead_m"] < 10:
        problems.append("the first frame is not the goose flying at the climbing plane's engine")
    a2 = by.get("A2-fan", [])
    if not a2 or a2[-1]["goose_ahead_m"] > 0.5:
        problems.append("the goose is not seen reaching the fan")
    if not all(p.get("rest", {}).get("shock_fronts") for p in by.get("B1-tips", [{}])):
        problems.append("the tips' shock fronts are not shown")
    b2 = by.get("B2-slice", [])
    if not b2 or max(p.get("rest", {}).get("blades_hit", 0) for p in b2) != m.HIT_BLADES:
        problems.append("the seven blades are not seen cutting through")
    if not all(p.get("rest", {}).get("bent_blades") for p in by.get("C1-bend", [{}])):
        problems.append("the bent blades are not shown")
    c2 = by.get("C2-contained", [])
    if not c2 or not all(p.get("xray") for p in c2) or c2[0]["rest"]["caught"] or not c2[-1]["rest"]["caught"]:
        problems.append("the tip's piece is not seen flying off and being caught in the x-ray look")
    if not all(p.get("rest", {}).get("belt") for p in by.get("D1-kevlar", [{}])):
        problems.append("the Kevlar belt is not shown")
    e2 = by.get("E2-cannon", [])
    if not e2 or e2[0]["rest"]["bird_ahead_m"] < m.CANNON_L - 0.5 or e2[-1]["rest"]["bird_ahead_m"] > 2.0:
        problems.append("the cannon's bird is not seen flying at the running engine")
    f1 = by.get("F1-goose", [])
    if not f1 or not f1[-1]["rest"].get("wrecked"):
        problems.append("the big bird is not seen wrecking the fan")
    f2 = by.get("F2-no-fire", [])
    if not f2 or f2[-1]["rest"]["fan_rpm"] > 0.8 * f2[0]["rest"]["fan_rpm"] or any(p["rest"].get("fire") for p in f2):
        problems.append("the wrecked engine is not seen running down without fire")
    if not by.get("G1-flock") or not all(p["rest"].get("small_birds") for p in by["G1-flock"]):
        problems.append("the flock is not shown")
    g2 = by.get("G2-thrust", [])
    if not g2 or min(p["rest"]["thrust_frac"] for p in g2) < 0.75 or g2[-1]["rest"]["thrust_frac"] > 0.9:
        problems.append("the thrust is not seen dropping and holding at three quarters or more")
    h = by.get("H-window", [])
    if not h or h[-1]["rest"].get("wave", 0) < 1.0:
        problems.append("Bumper is not seen waving from the window")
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
    frames, sha = compose(a.panels, frames_dir, n)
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
    video = a.out / "bird-film-1080x1920.mp4"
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
        "bird_physics": m.bird_physics(),
        "pace": tl.pace(segs),
        "opening_hook": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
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
    (a.out / "bird-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("BIRD_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("BIRD_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "bird-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
