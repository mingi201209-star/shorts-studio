"""EP.41: composes the rendered lightning strike film frames, builds the sound mix (frozen narration in the channel's Bumper voice
+ effects placed from the model, lightning_sfx, with the channel's signature reveal sting), burns in the narration captions in the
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
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_sfx as sfx
from benchmarks.plane_lightning import lightning_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep41-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    for src in ("render_lightning_3d.py", "lightning_parts.py", "lightning_more.py"):
        txt = (Path(__file__).resolve().parent / src).read_text()
        problems += [f"renderer creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], str]:
    out.mkdir(parents=True, exist_ok=True)
    frames, sha = {}, None
    for js in sorted(panels.rglob("lightning-frames-*.json")):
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
    """Every frame was drawn from the model state of its simulated time: the strokes' current and the channel's glow, whether the
    bolt is attached, where it attaches."""
    problems = []
    for fr in frames:
        sh = tl.frame_state(fr["frame"], segs)
        t = sh["t"]
        p = fr["parts"][0]
        r = p.get("rest", {})
        bad = []
        if abs(p["t"] - round(t, 6)) > 1e-6:
            bad.append("simulated time")
        if abs(p["current_ka"] - m.current_ka(t)) > 1e-2 or abs(p["glow"] - m.glow(t)) > 1e-3 or p["attached"] != m.attached(t):
            bad.append("strike")
        if sh["variant"] == "plane" and fr["segment"] not in ("A1-storm", "A2-nose"):
            if r.get("attach") != ("wingtip" if sh.get("wing_bolt") else "nose"):
                bad.append("attachment point")
        if sh["variant"] == "panel" and abs(r.get("mesh_glow", -1) - m.glow(t)) > 1e-3:
            bad.append("copper mesh")
        if sh["variant"] == "lab" and r.get("arc") != m.attached(t):
            bad.append("lab arc")
        if bad:
            problems.append(f"frame {fr['frame']}: {', '.join(bad)} differ from the model")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """Frame 1 is the airliner in the storm, the bolt hits its nose in the opening; it hits the nose again and then a wingtip; the
    current races over the skin to the tail; the skin as a cage; Bumper safe at his window; a carbon airliner; the copper mesh lit;
    the fuel tank in the x-ray; sparks outside the sealed tank and none inside; the lab's arc fires; Bumper pats his head, then
    shrugs."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    p0 = frames[0]["parts"][0]
    if p0["variant"] != "plane" or p0["attached"]:
        problems.append("the first frame is not the airliner in the storm before the strike")
    for seg, what in (("A1-storm", "the opening's strike"), ("B0-nose", "the nose strike"), ("B1-wingtip", "the wingtip strike"),
                      ("E1-carbon", "the carbon plane's strike"), ("G1-lab", "the lab's arc")):
        if not any(p["attached"] for p in by.get(seg, [])):
            problems.append(f"{what} is not seen")
    if not any(p.get("rest", {}).get("attach") == "wingtip" and p["attached"] for p in by.get("B1-wingtip", [])):
        problems.append("the bolt is not seen at the wingtip")
    for seg in ("C1-current", "C2-tail", "D1-cage", "D2-people"):
        if not all(p.get("rest", {}).get("beads") for p in by.get(seg, [{}])):
            problems.append(f"the current is not seen on the skin in {seg}")
    if not all(p.get("rest", {}).get("cage") for p in by.get("D1-cage", [{}])):
        problems.append("the cage is not shown")
    if not all(p.get("rest", {}).get("bumper") for p in by.get("D2-people", [{}])):
        problems.append("the people inside are not shown")
    if not all(p.get("rest", {}).get("carbon") for p in by.get("E1-carbon", [{}])):
        problems.append("the carbon plane is not shown")
    if not by.get("E2-mesh") or max(p["rest"]["mesh_glow"] for p in by["E2-mesh"]) < 0.5:
        problems.append("the copper mesh is not seen carrying the current")
    f1 = by.get("F1-tank", [])
    if not f1 or not all(p.get("xray") and p["rest"].get("tank") for p in f1):
        problems.append("the fuel tank is not shown in the x-ray look")
    f2 = by.get("F2-sealed", [])
    if not f2 or any(p["rest"].get("spark_inside") for p in f2) or not all(p["rest"].get("sparks_outside") for p in f2):
        problems.append("the sparks are not seen staying outside the sealed tank")
    h1, h2 = by.get("H1-hair", []), by.get("H2-bald", [])
    if not h1 or h1[-1]["rest"].get("bumper") != "hands on head":
        problems.append("Bumper is not seen patting his head")
    if not h2 or h2[-1]["rest"].get("bumper") != "shrug":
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
    video = a.out / "lightning-film-1080x1920.mp4"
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
        "lightning_physics": m.lightning_physics(),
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
    (a.out / "lightning-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("LIGHTNING_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("LIGHTNING_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "lightning-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
