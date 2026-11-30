"""EP.37: composes the rendered elevator safety gear film frames, builds the sound mix (frozen narration in the channel's Bumper voice
+ effects placed from the model, car_sfx, with the channel's signature reveal sting), burns in the narration captions in the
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
from benchmarks.elevator_safety import car_motion as m
from benchmarks.elevator_safety import car_sfx as sfx
from benchmarks.elevator_safety import car_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep37-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    for src in ("render_car_3d.py", "car_parts.py", "more_parts.py"):
        txt = (Path(__file__).resolve().parent / src).read_text()
        problems += [f"renderer creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], str]:
    out.mkdir(parents=True, exist_ok=True)
    frames, sha = {}, None
    for js in sorted(panels.rglob("car-frames-*.json")):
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
    """Every frame was drawn from the model state of its simulated time: the car's height and the wedges; the governor's turn,
    flyweights and pawl; the 1854 platform."""
    problems = []
    for fr in frames:
        sh = tl.frame_state(fr["frame"], segs)
        t = sh["t"]
        p = fr["parts"][0]
        if abs(p["t"] - round(t, 6)) > 1e-6:
            problems.append(f"frame {fr['frame']}: simulated time differs")
            continue
        v = p["variant"]
        if v == "car":
            st = m.state(t)
            if abs(p["car_z"] - st["car_z"]) > 1e-3 or abs(p["wedge"] - st["wedge"]) > 1e-3:
                problems.append(f"frame {fr['frame']}: the car or its wedges differ from the model")
        elif v == "gov":
            g = m.governor(t)
            if abs(p["angle"] - g["angle"]) > 1e-3 or abs(p["fly"] - g["fly"]) > 1e-3 or p["locked"] != g["locked"]:
                problems.append(f"frame {fr['frame']}: the governor differs from the model")
        elif v == "otis":
            o = m.otis(t)
            if abs(p["platform_z"] - o["z"]) > 1e-3 or p["cut"] != o["cut"]:
                problems.append(f"frame {fr['frame']}: the 1854 platform differs from the model")
        else:
            problems.append(f"frame {fr['frame']}: unknown variant {v}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """Frame 1 is the car already caught, wedges biting, sparks; the five ropes are seen whole, one of them lit; they snap; the
    governor rope is revealed in x-ray; the governor's flyweights swing out and its pawl locks; the lever is pulled in x-ray; the
    wedges grip with sparks; the drop is laid out and the car stops on it; Bumper waves; Otis's rope is cut and the platform
    caught."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    p0 = frames[0]["parts"][0]
    first = [fr["parts"][0] for fr in frames[:tl.FPS]]
    if not (p0["variant"] == "car" and p0["wedge"] > 0.8 and all(p["gripping"] for p in first[2:]) and min(p["sparks"] for p in first[2:]) >= 10):
        problems.append(f"the opening second is not the car being caught with sparks ({p0})")
    b = by.get("B1-ropes", []) + by.get("B2-one-rope", [])
    if not b or not all(p.get("ropes_whole") for p in b) or not any(p.get("glow_rope") for p in b):
        problems.append("the hoist ropes are not seen whole, one of them lit")
    c1 = by.get("C1-snap", [])
    if not c1 or not c1[0]["ropes_whole"] or c1[-1]["ropes_whole"]:
        problems.append("the ropes are not seen snapping")
    c2 = by.get("C2-governor-rope", [])
    if not c2 or not all(p["xray"] for p in c2):
        problems.append("the governor rope is not revealed in the x-ray look")
    d2 = by.get("D2-flyweights", [])
    if not d2 or d2[0]["locked"] or not d2[-1]["locked"] or d2[-1]["fly"] < 0.99 or d2[0]["fly"] > 0.6:
        problems.append("the flyweights are not seen swinging out and the pawl locking")
    e1 = by.get("E1-lever", [])
    if not e1 or not all(p["xray"] for p in e1) or e1[0]["lever"] < -0.01 or e1[-1]["lever"] > -0.5:
        problems.append("the lever is not seen pulled up in the x-ray look")
    e2 = by.get("E2-wedges", [])
    if not e2 or not all(p["gripping"] for p in e2) or min(p["sparks"] for p in e2) < 10:
        problems.append("the wedges are not seen gripping the rails with sparks")
    f = by.get("F-drop", [])
    if not f or not all(p["marker"] for p in f) or f[-1]["speed"] > 0 or not f[0]["gripping"]:
        problems.append("the drop is not laid out with the car stopping on it")
    g = by.get("G-thats-me", [])
    if not g or max(p["wave"] for p in g) < 0.99 or any(p["speed"] > 0 for p in g):
        problems.append("Bumper is not seen waving from the stopped car")
    h = by.get("H-otis", [])
    if not h or h[0]["cut"] or not h[-1]["caught"]:
        problems.append("Otis's rope is not seen cut and the platform caught")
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
    video = a.out / "car-film-1080x1920.mp4"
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
        "car_physics": m.car_physics(),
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
    (a.out / "car-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("CAR_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("CAR_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "car-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
