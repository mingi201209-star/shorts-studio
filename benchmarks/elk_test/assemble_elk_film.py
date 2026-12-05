"""EP.52: composes the 1997 moose-test film (every frame from render_elk_film.py on elk_timeline), draws the glowing force lines and
the two number cards over it (elk_overlay.py), builds the sound mix (the frozen narration in Andrew's voice after frame 0's 0.4 s of
squealing tyres, + elk_sfx, with the channel's reveal sting), burns in the captions in the channel's caption font, bigger and a little
below the middle of the frame (the reference look), and runs every gate that can be decided from the clip.

Gates: physics, pace, opening hook, line alignment, telemetry, visible action, reveal sting, text (only the captions and the two
cards), smoothness, black opening, captions, audio. No teaser, no mascot. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.elk_test import elk_motion as m
from benchmarks.elk_test import elk_overlay as ov
from benchmarks.elk_test import elk_sfx as sfx
from benchmarks.elk_test import elk_timeline as tl
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = tl.AUDIO_DIR
W, H = 1080, 1920
CAPTION_SIZE = 92
CAPTION_MARGIN_V = 740                    # the captions' bottom at 1180 px: a little below the middle (the reference look)
CAPTION_BAND = (880, 1200)
RECORDS = {"elk-film-frames-*.json": "film"}


def caption_style(ass_text: str) -> str:
    """The channel's caption look (heavy font, numbers in yellow), set bigger and moved up to just below the middle of the frame."""
    size, style = captions.SIZE, captions.STYLE
    captions.SIZE = CAPTION_SIZE
    captions.STYLE = (f"Style: Caption,{captions.FONT_NAME},{CAPTION_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,"
                      f"{captions.SPACING},0,1,8,3,2,70,70,{CAPTION_MARGIN_V},1")
    try:
        return captions.restyle(ass_text)
    finally:
        captions.SIZE, captions.STYLE = size, style


def text_on_screen() -> dict:
    """No text in the 3D scene; the only words drawn are the captions and the timeline's two number cards (elk_overlay.card)."""
    problems = []
    srcs = [Path(__file__).resolve().parent / "render_elk_film.py", ROOT / "benchmarks/reentry_shield/film_dress.py",
            ROOT / "benchmarks/rollover/render_rollover_3d.py", ROOT / "benchmarks/rollover/rural.py"]
    for src in srcs:
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    if Path(__file__).read_text().count(".text(") > 1:
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != ["1997", "37 MPH"]:
        problems.append(f"unexpected cards {cards}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cards": cards}


def compose(panels: Path, out: Path, n: int) -> tuple[list[dict], dict]:
    out.mkdir(parents=True, exist_ok=True)
    frames, shas = {}, {}
    cards = tl.cards()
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
                p = dict(fr["parts"][0])
                p["points"] = {k: (None if v is None else [v[0], v[1]]) for k, v in p["points"].items()}
                im = ov.forces(im, p)
                ft = f / tl.FPS
                k = next((c for c in cards if c["t0"] <= ft < c["t1"]), None)
                if k is not None:
                    im = ov.card(im, k["text"], ft - k["t0"])
                im.save(out / f"frame_{f + 1:04d}.png")
                frames[f] = fr
    if sorted(frames) != list(range(n)):
        missing = sorted(set(range(n)) - set(frames))
        raise SystemExit(f"rendered {len(frames)} frames, expected exactly frames 0..{n - 1} (missing {missing[:10]})")
    return [frames[i] for i in range(n)], shas


def telemetry_matches_timeline(frames: list[dict], segs: list[dict]) -> dict:
    """Every frame was drawn at the model time, car, shot, overlay and card its timeline gives it."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = (fr["segment"] != st["segment"] or abs(p["t"] - round(st["t"], 6)) > 1e-5 or p["car"] != st["car"] or
               p["overlay"] != st["overlay"] or p["card"] != st["card"] or abs(p["u"] - st["u"]) > 1e-5)
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def elk_physics() -> dict:
    """The model's claims at the magazine's 37 mph: the tall 1997 car's inside wheels lift on the swerve back and it goes over onto its
    side; the fixed car (lowered, with the computer braking the outside front wheel) keeps its inside wheels down with load to spare;
    both clear the moose. Each fix alone is checked too (reported, not required)."""
    old, new = m.summary("1997"), m.summary("fixed")
    problems = []
    if round(m.V0 / m.MPH) != 37:
        problems.append("the test speed is not 37 mph")
    if old["lift_t"] is None or not old["on_side"]:
        problems.append("the 1997 car does not tip over")
    if new["lift_t"] is not None or new["min_inside_load"] < 0.1:
        problems.append("the fixed car's inside wheels come close to lifting")
    if new["esp_peak_n"] <= 0:
        problems.append("the computer never brakes")
    for s in (old, new):
        if s["x_at_moose_max"] > -2.2:
            problems.append(f"the {s['car']} car does not clear the moose")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "1997": old, "fixed": new,
            "each_fix_alone": {k: m.summary(k) for k in ("lowered only", "esp only")}}


def visible_action(frames: list[dict]) -> dict:
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    need("A1-two-wheels", lambda ps: all(p["inside_wheels_up"] and not p["on_side"] and p["car"] == "1997" for p in ps),
         "the silver car on two wheels")
    need("A2-over", lambda ps: ps[-1]["on_side"] and not ps[0]["on_side"], "the car going over onto its side")
    need("B1-course", lambda ps: any(abs(p["y"]) < 1.5 and p["x"] < -2.2 for p in ps) and all(not p["inside_wheels_up"] for p in ps),
         "the car swerving round the moose")
    need("B2-back", lambda ps: ps[-1]["ay_g"] < -0.5 and all(not p["inside_wheels_up"] for p in ps), "the swerve back")
    need("B3-speed", lambda ps: all(abs(p["speed_mph"] - 37) < 1.5 for p in ps) and ps[0]["card"] == "37 MPH", "the car at 37 mph")
    need("C1-tall", lambda ps: all(p["overlay"] == "dims" for p in ps), "the car's height and track")
    need("C2-cg", lambda ps: all(p["overlay"] == "cg" and p["ghost"] > 0.5 and not p["push_past_wheels"] for p in ps),
         "the centre of mass high above the wheels, see-through")
    need("D1-swing", lambda ps: all(p["overlay"] == "arrow" for p in ps) and not ps[0]["push_past_wheels"], "the weight swinging out")
    need("D2-past", lambda ps: not ps[0]["push_past_wheels"] and ps[-1]["push_past_wheels"], "the push landing past the outside wheels")
    need("D3-lift", lambda ps: ps[0]["inside_wheels_up"] and not ps[0]["on_side"], "the inside wheels off the road")
    need("E1-recall", lambda ps: all(p["row"] for p in ps), "the row of recalled cars")
    need("E2-lowered", lambda ps: ps[-1]["shape_z"] < ps[0]["shape_z"] - 0.03, "the body coming down")
    need("E3-computer", lambda ps: all(p["esp_shown"] for p in ps) and {p["esp_lit"] for p in ps} >= {"front_left", "front_right", "rear_left", "rear_right"},
         "the computer and each brake lighting in turn")
    need("F1-swing", lambda ps: all(p["car"] == "fixed" and not p["push_past_wheels"] for p in ps), "the fixed car's push staying inside its wheels")
    need("F2-brake", lambda ps: sum(1 for p in ps if p["brake_glow"]) > 0.6 * len(ps), "the outside front brake glowing")
    need("F3-straight", lambda ps: all(not p["inside_wheels_up"] for p in ps), "the car straight, four wheels down")
    need(tl.REVEAL, lambda ps: ps[0]["y"] < 0 < ps[-1]["y"] and all(not p["inside_wheels_up"] for p in ps), "the fixed car round the moose and on")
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
    ass_text = caption_style((AUDIO_DIR / "film.ass").read_text(encoding="utf8"))
    ass.write_text(ass_text, encoding="utf8")
    size = captions.SIZE
    captions.SIZE = CAPTION_SIZE
    widest = captions.widest_line_px(ass_text)
    captions.SIZE = size
    video = a.out / "elk-film-1080x1920.mp4"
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
        "elk_physics": elk_physics(),
        "pace": tl.pace(segs),
        "opening_hook": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_timeline": telemetry_matches_timeline(frames, segs),
        "visible_action": visible_action(frames),
        "reveal_sting": {"status": "PASS" if len(sting) == 1 and sting[0]["segment"] == tl.REVEAL else "FAIL", "events": sting},
        "text_on_screen": text_on_screen(),
        "smoothness": gates.smoothness(gray_diffs(video)),
        "black_opening": verify_no_black_opening(video, (0, 1440), a.out),
        "captions_visible": cap,
        "audio_mix": audio_mix(levels),
    }
    report["preview_status"] = "PASS" if not problems and all(v["status"] in ("PASS", "AUTO_PASS_HUMAN_REVIEW_PENDING") for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    report.update(problems=problems, renderer_source_sha256=shas, frames=n, seconds=round(seconds, 3), narration_sha256=narration_sha,
                  loop="none", format="real case: what happened, why, the fix; centred captions, two number cards, glowing force lines",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "elk-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("ELK_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("ELK_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "elk-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
