"""EP.53: composes the GM ignition switch film (every frame from render_ignition_film.py on ignition_timeline), draws the bunch's
glowing pull line and the two number cards over it, builds the sound mix (the frozen narration in Andrew's voice after frame 0's 0.4 s
of the engine idling and the keys rattling, + ignition_sfx, with the channel's reveal sting), burns in the captions bigger and a little
below the middle of the frame, and runs every gate that can be decided from the clip.

Gates: physics, pace, part close-ups (the owner's rule of 2026-12-05), opening hook, line alignment, telemetry, visible action, reveal
sting, text (only the captions and the two cards), smoothness, black opening, captions, audio. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.ignition import car_path as cp
from benchmarks.ignition import ignition_overlay as ov
from benchmarks.ignition import ignition_sfx as sfx
from benchmarks.ignition import ignition_timeline as tl
from benchmarks.ignition import key_motion as km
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
RECORDS = {"ign-film-frames-*.json": "film"}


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
    srcs = [Path(__file__).resolve().parent / "render_ignition_film.py", ROOT / "benchmarks/reentry_shield/film_dress.py",
            ROOT / "benchmarks/rollover/render_rollover_3d.py", ROOT / "benchmarks/rollover/rural.py"]
    for src in srcs:
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    if Path(__file__).read_text().count(".text(") > 1:
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != ["2.6 MILLION", "124"]:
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
                im = ov.pull(im, p)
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
    """Every frame was drawn at the model time, set, shot, overlay and card its timeline gives it."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        t_ok = abs(p["t"] - round(max(0.0, st["t"]), 5)) <= 2e-5
        bad = (fr["segment"] != st["segment"] or not t_ok or p["set"] != st["set"] or p["overlay"] != st["overlay"] or
               p["card"] != st["card"] or (st["set"] == "cockpit" and (p["switch"] != st["switch"] or p["ring"] != st["ring"])))
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def physics() -> dict:
    """The models' claims: the weak switch with a heavy bunch turns to ACCESSORY on the bump (and the car then drifts off the road),
    the stronger spring and a light ring both stay in RUN (key_motion.gate, car_path.gate)."""
    a, b = km.gate(), cp.gate()
    return {"status": "PASS" if a["status"] == b["status"] == "PASS" else "FAIL", "problems": a["problems"] + b["problems"],
            "key": a, "car": b}


def part_closeup(frames: list[dict], segs: list[dict]) -> dict:
    shots = [{"label": s["label"], "part": s["part"],
              "boxes": [fr["parts"][0]["part_box"] for fr in frames if fr["segment"] == s["label"]]} for s in segs if s["part"]]
    return hook_gate.part_closeup(shots)


def visible_action(frames: list[dict]) -> dict:
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")

    def turns(ps):
        return ps[0]["position"] == "RUN" and ps[-1]["position"] == "ACC"

    def swing(ps):
        return max(p["beta_deg"] for p in ps) - min(p["beta_deg"] for p in ps)
    need("A1-key", lambda ps: turns(ps) and ps[0]["ring"] == "heavy", "the heavy bunch turning the key back on the bump")
    need("A2-car", lambda ps: all(p["engine_on"] for p in ps), "the car driving")
    need("A3-dash", lambda ps: turns(ps) and ps[-1]["rpm"] < 200 < ps[0]["rpm"], "the key turning and the engine stopping")
    need("B1-switch", lambda ps: ps[0]["xray"] < 0.2 and ps[-1]["xray"] > 0.9, "the lock turning see-through: the switch")
    need("B2-spring", lambda ps: all(p["xray"] > 0.9 and p["position"] == "RUN" for p in ps), "the spring, see-through")
    need("B3-plunger", lambda ps: ps[0]["position"] == "ACC" and ps[-1]["position"] == "RUN" and ps[-1]["plunger_tip_mm"] < 8.6,
         "the plunger dropping into the RUN notch")
    need("B4-run", lambda ps: all(p["position"] == "RUN" and p["overlay"] == "pull" for p in ps), "the key in RUN and the bunch's pull")
    need("C1-weak", lambda ps: all(p["switch"] == "weak" and p["position"] == "RUN" and p["xray"] > 0.9 for p in ps), "the weak spring")
    need("C2-bump", lambda ps: ps[0]["front_y"] < 0 < ps[-1]["front_y"], "the car over the ridge")
    need("C3-ring", lambda ps: swing(ps) > 20 and all(p["overlay"] == "pull" for p in ps), "the bunch jumping, its pull drawn")
    need("C4-tug", lambda ps: turns(ps) and all(p["xray"] > 0.9 for p in ps), "the plunger climbing out into the ACCESSORY notch")
    need("D1-revs", lambda ps: ps[0]["rpm"] > 1000 and ps[-1]["rpm"] < 100, "the rev counter falling to zero")
    need("D2-drift", lambda ps: not ps[-1]["engine_on"] and ps[-1]["x"] > ps[0]["x"] + 0.5, "the car drifting with the engine off")
    need("D3-airbag", lambda ps: ps[0]["airbag_armed"] is True and ps[-1]["airbag_armed"] is False, "the airbag switching off")
    need("E1-field", lambda ps: ps[-1]["off_road"] and any(p["card"] == "124" for p in ps), "the car off the road")
    need("E2-new-spring", lambda ps: all(p["switch"] == "fixed" and p["position"] == "RUN" and p["xray"] > 0.9 for p in ps),
         "the new spring holding")
    need("F1-same-bump", lambda ps: ps[0]["front_y"] < 0 < ps[-1]["front_y"] and all(p["engine_on"] for p in ps),
         "the fixed car over the same ridge, engine running")
    need("F2-shakes", lambda ps: all(p["switch"] == "fixed" and p["position"] == "RUN" for p in ps) and swing(ps) > 20,
         "the keys shaking, the key in RUN")
    need("F3-stays", lambda ps: all(p["switch"] == "fixed" and p["position"] == "RUN" and p["xray"] > 0.9 for p in ps),
         "the plunger staying in the RUN notch")
    need(tl.REVEAL, lambda ps: all(p["ring"] == "light" and p["position"] == "RUN" for p in ps), "a light ring, the key in RUN")
    need("G2-pull", lambda ps: all(p["ring"] == "heavy" and p["overlay"] == "pull" for p in ps) and ps[-1]["xray"] > 0.9,
         "the heavy bunch's pull and the switch")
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
    video = a.out / "ign-film-1080x1920.mp4"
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
        "physics": physics(),
        "part_closeup": part_closeup(frames, segs),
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
                  loop="none", format="real case: what happened, why, the fix; part close-ups; centred captions, two number cards, glowing pull line",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "ign-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("IGN_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("IGN_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "ign-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
