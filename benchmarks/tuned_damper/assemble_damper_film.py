"""EP.39: composes the rendered skyscraper tuned mass damper film frames, builds the sound mix (frozen narration in the channel's Bumper voice
+ effects placed from the model, damper_sfx, with the channel's signature reveal sting), burns in the narration captions in the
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
from benchmarks.tuned_damper import damper_motion as m
from benchmarks.tuned_damper import damper_sfx as sfx
from benchmarks.tuned_damper import damper_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import probe, run
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep39-audio"
W, H = 1080, 1920
CAPTION_BAND = (1400, 1919)


def no_scene_text() -> dict:
    """No text in the 3D scene and none drawn in assembly: the only words on screen are the burned-in narration captions."""
    problems = []
    for src in ("render_damper_3d.py", "damper_parts.py", "damper_more.py"):
        txt = (Path(__file__).resolve().parent / src).read_text()
        problems += [f"renderer creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    me = Path(__file__).read_text()
    problems += [f"assembly draws text ({b})" for b in ("ImageDraw", "ImageFont", ".text(") if me.count(b) > 1]      # once here, in this list
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], str]:
    out.mkdir(parents=True, exist_ok=True)
    frames, sha = {}, None
    for js in sorted(panels.rglob("damper-frames-*.json")):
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
    """Every frame was drawn from the model state of its storm time: the tower's sway and the ball's swing, and in the rest of the
    film whatever its shot adds (the exaggerated lean, the balance's weights, the gust, the cables' pull, the ghost's sway, the
    office lamp, the dampers' heat, the pointer over the marker)."""
    problems = []
    t0_of = {s["label"]: s["sim0"] for s in segs}
    for fr in frames:
        sh = tl.frame_state(fr["frame"], segs)
        t = sh["t"]
        p = fr["parts"][0]
        st = m.state(t)
        r = p.get("rest", {})
        bad = []
        if abs(p["t"] - round(t, 6)) > 1e-6:
            bad.append("storm time")
        if abs(p["tower"] - st["tower"]) > 1e-4 or abs(p["ball_rel"] - st["ball_rel"]) > 1e-4:
            bad.append("tower or ball")
        k = sh.get("sway", 0.0)
        if bool(k) != ("sway_x" in r) or (k and abs(r["top_shown_m"] - k * st["tower"]) > 1e-3):
            bad.append("exaggerated sway")
        if sh.get("scale") and (r.get("cars") != m.CARS_SHOWN or r.get("cars_t", 1e9) >= r.get("ball_t", 0)):
            bad.append("the balance's weights")
        if sh.get("gust") and abs(r.get("gust_frac", 9) - m.force_frac(t)) > 1e-3:
            bad.append("gust")
        if sh.get("pull") and abs(r.get("pull_kn", 1e9) - m.cable_pull_kn(t)) > 0.01:
            bad.append("cables' pull")
        if sh.get("ghost") and abs(r.get("ghost_top_shown_m", 1e9) - k * m.ghost_x(t)) > 1e-3:
            bad.append("ghost")
        if sh.get("office") and abs(r.get("lamp_tilt_deg", 1e9) - math.degrees(m.lamp_tilt(t))) > 1e-4:
            bad.append("office lamp")
        if sh.get("thermal") and abs(r.get("heat", 9) - m.heat_shown(t0_of[sh["segment"]], t)) > 1e-3:
            bad.append("heat")
        if sh.get("marker") and abs(r.get("pointer_x_m", 9) - st["ball_rel"]) > 1e-3:
            bad.append("pointer")
        if bad:
            problems.append(f"frame {fr['frame']}: {', '.join(bad)} differ from the model")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def visible_action(frames: list[dict]) -> dict:
    """Frame 1 is the tower in the typhoon and lightning strikes during line 1; the ball swings inside; the balance tips toward the
    ball against 300 cars; the cable is measured end to end; the crown sways in the x-ray look with the ball; the gust pushes and the
    tower leans; the ball swings across; the cables pull; the dampers pump and heat up; the ghost sways wider than the tower; the
    office lamp barely moves; lightning in 2015; the ball reaches the one-metre post; Bumper points and shrugs."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []
    p0 = frames[0]["parts"][0]
    if p0["variant"] != "storm":
        problems.append("the first frame is not the tower in the storm")
    if not any(p["lightning"] for p in by.get("A1-storm", [])):
        problems.append("no lightning on line 1")
    a2 = by.get("A2-ball", [])
    if not a2 or abs(a2[-1]["ball_rel"] - a2[0]["ball_rel"]) < 0.3:
        problems.append("the ball is not seen swinging")
    b = by.get("B1-cars", [])
    if not b or b[0]["rest"]["tip_deg"] > 0.01 or b[-1]["rest"]["tip_deg"] < 8.5:
        problems.append("the balance is not seen tipping toward the ball")
    c1 = by.get("C1-cables", [])
    if not c1 or c1[-1]["rest"]["measure_frac"] < 1.0:
        problems.append("the cable is not measured end to end")
    c2 = by.get("C2-in-time", [])
    if not c2 or not all(p.get("xray") for p in c2) or abs(c2[-1]["rest"]["top_shown_m"] - c2[0]["rest"]["top_shown_m"]) < 1.0:
        problems.append("the crown is not seen swaying in the x-ray look")
    d1 = by.get("D1-wind", [])
    if not d1 or d1[0]["rest"]["gust_frac"] < 0.8 or d1[-1]["rest"]["top_shown_m"] - d1[0]["rest"]["top_shown_m"] < 5.0:
        problems.append("the gust is not seen pushing the tower over")
    d2 = by.get("D2-lags", [])
    if not d2 or abs(d2[-1]["ball_rel"] - d2[0]["ball_rel"]) < 0.5:
        problems.append("the ball is not seen lagging across")
    d3 = by.get("D3-tug", [])
    if not d3 or max(abs(p["rest"]["pull_kn"]) for p in d3) < 100:
        problems.append("the cables' pull is not shown")
    e1 = by.get("E1-dampers", [])
    if not e1 or abs(e1[-1]["ball_rel"] - e1[0]["ball_rel"]) < 0.3:
        problems.append("the dampers are not seen pumping")
    e2 = by.get("E2-heat", [])
    if not e2 or not all(p.get("xray") for p in e2) or e2[-1]["rest"]["heat"] - e2[0]["rest"]["heat"] < 0.3:
        problems.append("the dampers are not seen heating up")
    f1 = by.get("F1-third", [])
    if not f1 or max(abs(p["rest"]["ghost_top_shown_m"]) for p in f1) < 1.3 * max(abs(p["rest"]["top_shown_m"]) for p in f1):
        problems.append("the ghost does not sway wider than the tower")
    f2 = by.get("F2-seasick", [])
    if not f2 or max(abs(p["rest"]["lamp_tilt_deg"]) for p in f2) > 0.5:
        problems.append("the office is not calm")
    if not any(p["lightning"] for p in by.get("G1-typhoon", [])):
        problems.append("no lightning in the typhoon of 2015")
    g2 = by.get("G2-three-feet", [])
    if not g2 or max(abs(p["rest"]["pointer_x_m"]) for p in g2) < 0.99 * m.BALL_SWING:
        problems.append("the ball is not seen reaching the one-metre post")
    h = by.get("H-not-allowed", [])
    if not h or h[0]["rest"].get("bumper") != "pointing" or h[-1]["rest"].get("bumper") != "shrugging":
        problems.append("Bumper is not seen pointing at the ball and then shrugging")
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
    video = a.out / "damper-film-1080x1920.mp4"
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
        "damper_physics": m.damper_physics(),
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
                  segments=[{k: s[k] for k in ("label", "t0", "t1", "sim0", "sim1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "damper-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("DAMPER_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("DAMPER_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "damper-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
