"""EP.56: composes the windshield frit film (every frame from render_frit_film.py on frit_timeline), draws the glowing UV rays, the
rays stopped at the band and the ring round the third visor, and the keyword cards over it, builds the sound mix (the frozen narration
in Andrew's voice after frame 0's 0.4 s of the cabin's hum, + frit_sfx, with the channel's reveal sting), burns in the captions bigger
and a little below the middle of the frame, and runs every gate that can be decided from the clip.

Gates: pace, part close-ups (the owner's rule of 2026-12-05), opening hook, line alignment (the owner's rule of 2026-12-07:
each shot shows what its line says), telemetry, visible action, reveal sting, text (only the captions and the card), smoothness, black
opening, captions, audio. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.frit import frit_overlay as ov
from benchmarks.frit import frit_sfx as sfx
from benchmarks.frit import frit_timeline as tl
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
RECORDS = {"frit-film-frames-*.json": "film"}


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
    """No text in the 3D scene; the only words drawn are the captions and the timeline's number card."""
    problems = []
    srcs = [Path(__file__).resolve().parent / "render_frit_film.py", Path(__file__).resolve().parent / "frit_set.py",
            ROOT / "benchmarks/reentry_shield/film_dress.py", ROOT / "benchmarks/rollover/render_rollover_3d.py"]
    for src in srcs:
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    if Path(__file__).read_text().count(".text(") > 1:
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != ["3 JOBS", "FRIT", "GLUE", "UV", "OVEN", "LENS", "THIRD VISOR"]:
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
                p["points"] = {k: _pts(v) for k, v in p["points"].items()}
                im = ov.draw(im, p)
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
        t_ok = abs(p["t"] - st["t"]) <= 2e-5
        bad = (fr["segment"] != st["segment"] or not t_ok or p["set"] != st["set"] or p["overlay"] != st["overlay"] or
               p["card"] != st["card"] or any(p[k] != st[k] for k in ("lift", "frit", "dots", "age", "heat", "sag", "warped", "sun", "visors", "off", "paint", "bead", "beam")))
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def part_closeup(frames: list[dict], segs: list[dict]) -> dict:
    shots = [{"label": s["label"], "part": s["part"],
              "boxes": [fr["parts"][0]["part_box"] for fr in frames if fr["segment"] == s["label"]]} for s in segs if s["part"]]
    return hook_gate.part_closeup(shots)


def _pts(v):
    """A point [x, y], or a list of them (the traced lines), as plain lists; off-camera points stay None."""
    if v is None:
        return None
    if v and isinstance(v[0], (int, float)):
        return [v[0], v[1]]
    return [None if q is None else [q[0], q[1]] for q in v]


def visible_action(frames: list[dict]) -> dict:
    """Owner rule 2026-12-07: what is said is what is on screen. Each shot's frames must show the thing its words name."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")

    wind = lambda p: p["set"] == "wind" and p["frit"] == 1 and p["dots"] == 1 and p["lift"] == 0
    need("A0-hook", lambda ps: all(wind(p) and p["cam_mode"] == "g" for p in ps), "the band and its dots on the glass, from inside")
    need("A1-dots", lambda ps: all(wind(p) for p in ps), "the dots, close")
    need("B1-band", lambda ps: all(wind(p) and p["overlay"] == "trace_band" for p in ps), "the black band, traced round the glass")
    need("B2-frit", lambda ps: all(wind(p) for p in ps), "the band's edge, close")
    need("B3-baked", lambda ps: all(p["set"] == "oven" and p["heat"] > 0.5 and p["sag"] == 0 for p in ps), "the flat glass baking in the furnace")
    need("C1-corner", lambda ps: all(wind(p) for p in ps), "the glass on the body")
    need("C2-lift", lambda ps: ps[0]["lift"] < 0.05 and ps[-1]["lift"] > 0.95, "the glass lifting off its bead")
    need("B2b-paint", lambda ps: ps[-1]["paint"] - ps[0]["paint"] > 0.25 and all(p["set"] == "oven" for p in ps), "the squeegee printing the paint on")
    need("C4-around", lambda ps: ps[-1]["bead"] - ps[0]["bead"] > 0.08 and all(p["off"] and p["bead"] < 1 for p in ps), "the nozzle laying the bead along the edge")
    for lab in ("D1-sun", "D2-uv"):
        need(lab, lambda ps: all(p["lift"] == 1 and p["frit"] == 0 and p["beam"] for p in ps), "the sun's rays shining on the bare bead")
    need("D3-age", lambda ps: ps[0]["age"] < 0.1 and ps[-1]["age"] > 0.9 and all(p["beam"] for p in ps), "the bead ageing in the rays")
    for lab in ("E1-block", "J2-block"):
        need(lab, lambda ps: all(wind(p) and p["overlay"] == "uv_block" for p in ps), "the rays stopped at the band")
    need("E2-hides", lambda ps: ps[0]["frit"] < 0.1 and ps[-1]["frit"] > 0.9, "the band appearing over the bead line")
    need("E2-hides", lambda ps: all(p["overlay"] == "fade_bead" for p in ps), "the glowing glue line under the clear edge")
    need("E3-grip", lambda ps: ps[0]["lift"] > 0.25 and ps[-1]["lift"] < 0.02 and all(p["frit"] == 1 for p in ps), "the band pressing down onto the bead")
    need("J1-hold", lambda ps: all(wind(p) and p["overlay"] == "trace_bead" for p in ps), "the glue bead traced round the glass under the band")
    need("F1-why", lambda ps: all(wind(p) for p in ps), "the dots shrinking")
    need("F2-oven", lambda ps: ps[0]["sag"] < 0.1 and ps[-1]["sag"] > 0.9 and all(p["set"] == "oven" for p in ps), "the glass bending in the oven")
    need("F3-hot", lambda ps: ps[-1]["heat"] > ps[0]["heat"] and all(p["dots"] == 1 for p in ps), "the black band heating up")
    need("G1-hard", lambda ps: all(p["set"] == "oven" and p["dots"] == 0 and p["heat"] >= 0.4 for p in ps), "a hard hot edge with no dots")
    for lab in ("G2-warp", "G3-lens"):
        need(lab, lambda ps: all(p["set"] == "lens" and p["warped"] for p in ps), "the warped glass bending the stripes")
    need("H1-spread", lambda ps: all(p["set"] == "oven" and p["dots"] == 1 and p["heat"] >= 0.4 for p in ps), "the dots spreading the heat")
    need("H2-straight", lambda ps: all(p["set"] == "lens" and not p["warped"] for p in ps), "straight stripes through clear glass")
    need("I1-patch", lambda ps: all(wind(p) for p in ps), "the patch of dots behind the mirror")
    need("I2-third", lambda ps: ps[0]["visors"] < 0.1 and ps[-1]["visors"] > 0.9 and all(p["overlay"] == "ring" for p in ps), "the visors folding down round the ringed patch")
    need("I3-gap", lambda ps: all(p["visors"] == 1 and p["sun"] for p in ps), "the sun in the gap between the visors")
    need("J3-view", lambda ps: all(wind(p) for p in ps), "the band and its dots again")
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
    video = a.out / "frit-film-1080x1920.mp4"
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
                  loop="none", format="an everyday thing's secret (the reference format): keyword cards, re-hooks, part close-ups; every shot shows its line; centred captions, glowing lines",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "frit-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("FRIT_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("FRIT_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "frit-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
