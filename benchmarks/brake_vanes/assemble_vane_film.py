"""EP.59: composes the brake-disc film (every frame from render_vane_film.py on vane_timeline), draws the brake pressure, the pads'
push, their fading grip and the traced plates, and the keyword cards over it, builds the sound mix (the frozen narration in Andrew's
voice from the first frame, + vane_sfx, with the channel's reveal sting), burns in the captions bigger and a little below the middle of
the frame, and runs every gate that can be decided from the clip.

Gates: pace, part close-ups (the owner's rule of 2026-12-05), opening hook and its first second (a card from frame 0, the voice at
once), line alignment (the owner's rule of 2026-12-07: each shot shows what its line says), telemetry, visible action, no part through
another (each frame's BVH check; the owner's EP.57 note), reveal sting, text (only the captions and the cards), smoothness, black
opening, captions, audio. Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.brake_vanes import vane_overlay as ov
from benchmarks.brake_vanes import vane_sfx as sfx
from benchmarks.brake_vanes import vane_timeline as tl
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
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
RECORDS = {"vane-film-frames-*.json": "film"}
NUMERIC = ("spin", "squeeze", "heat", "heat_rear", "lid", "mirror", "grip", "air")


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
    """No text in the 3D scene; the only words drawn are the captions and the timeline's cards."""
    problems = []
    srcs = [Path(__file__).resolve().parent / "render_vane_film.py", Path(__file__).resolve().parent / "vane_set.py",
            ROOT / "benchmarks/reentry_shield/film_dress.py", ROOT / "benchmarks/doorhandle/door_real.py"]
    for src in srcs:
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    if Path(__file__).read_text().count(".text(") > 1:
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != ["WHY HOLLOW?", "HEAT", "80%", "BRAKE FADE", "2 PLATES", "VANES", "COOLING", "CURVED", "MIRROR IMAGES", "SOLID"]:
        problems.append(f"unexpected cards {cards}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cards": cards}


def _pts(v):
    """A point [x, y], or a list of them (the traced lines), as plain lists; off-camera points stay None."""
    if v is None or isinstance(v, (int, float)):
        return v
    if v and isinstance(v[0], (int, float)):
        return [v[0], v[1]]
    return [None if q is None else [q[0], q[1]] for q in v]


def compose(panels: Path, out: Path, n: int, patch: tuple[Path, int, int] | None = None) -> tuple[list[dict], dict]:
    """Overlays and cards on every rendered frame. With a patch (its shards' folder and the frames a..b it re-renders), frames
    a..b come from the patch's shards and every other frame from `panels`; each side must be one renderer version."""
    out.mkdir(parents=True, exist_ok=True)
    frames, shas = {}, {}
    cards = tl.cards()
    sources = [(panels, "", lambda f: True)]
    if patch is not None:
        pdir, a, b = patch
        sources = [(panels, "", lambda f: not a <= f <= b), (pdir, " patch", lambda f: a <= f <= b)]
    for root, tag, takes in sources:
        for pattern, kind in RECORDS.items():
            for js in sorted(root.rglob(pattern)):
                rec = json.loads(js.read_text())
                use = [fr for fr in rec["frames"] if takes(fr["frame"])]
                if not use:
                    continue
                if shas.setdefault(kind + tag, rec["renderer_source_sha256"]) != rec["renderer_source_sha256"]:
                    raise SystemExit(f"mixed {kind + tag} renderer versions across shards")
                for fr in use:
                    f = fr["frame"]
                    if f in frames:
                        raise SystemExit(f"frame {f} rendered twice")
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
        bad = (fr["segment"] != st["segment"] or abs(p["t"] - st["t"]) > 2e-5 or p["set"] != st["set"] or p["disc"] != st["disc"]
               or p["overlay"] != st["overlay"] or p["card"] != st["card"] or any(abs(p[k] - st[k]) > 1e-6 for k in NUMERIC))
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def part_closeup(frames: list[dict], segs: list[dict]) -> dict:
    shots = [{"label": s["label"], "part": s["part"],
              "boxes": [fr["parts"][0]["part_box"] for fr in frames if fr["segment"] == s["label"]]} for s in segs if s["part"]]
    return hook_gate.part_closeup(shots)


def visible_action(frames: list[dict]) -> dict:
    """Owner rule 2026-12-07: what is said is what is on screen. Each shot's frames must show the thing its words name."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = []

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")

    corner = lambda ps, disc="front": all(p["set"] == "corner" and p["disc"] == disc for p in ps)
    cut = lambda ps, disc: all(p["set"] == "cut" and p["disc"] == disc for p in ps)
    turns = lambda ps: ps[-1]["spin"] > ps[0]["spin"] + 0.3
    airy = lambda ps: all(p["air"] > 0 for p in ps)
    need("A0-hook", lambda ps: corner(ps) and turns(ps) and airy(ps) and all(p["heat"] >= 0.9 and p["warm"] for p in ps),
         "the glowing disc on the car turning, hot air leaving its edge")
    need("A1-hollow", lambda ps: cut(ps, "window") and ps[0]["lid"] < 0.05 and ps[-1]["lid"] > 0.95, "the plate lifting off the hollow inside")
    need("A2-fan", lambda ps: cut(ps, "window") and turns(ps) and airy(ps), "the vanes pumping air as it turns")
    need("B1-brake", lambda ps: corner(ps) and all(p["overlay"] == "pressure" and any(p["points"].get("hose", [])) for p in ps),
         "the pressure coming down the hose to the caliper")
    need("B2-squeeze", lambda ps: cut(ps, "section") and ps[0]["squeeze"] < 0.05
         and ps[-1]["squeeze"] > 0.95 and turns(ps), "the pads closing on the turning disc")
    need("B3-heat", lambda ps: ps[0]["heat"] < 0.05 and ps[-1]["heat"] > 0.35, "the disc starting to glow under the pads")
    need("B4-soak", lambda ps: corner(ps) and all(p["heat"] >= 0.4 for p in ps) and any(p["card"] == "80%" for p in ps), "the hot disc, 80%")
    need("C1-again", lambda ps: sum(1 for a, b in zip(ps, ps[1:]) if a["squeeze"] < 0.5 <= b["squeeze"]) >= 2
         and ps[-1]["heat"] > ps[0]["heat"] + 0.15, "hard stops one after another, the heat stepping up")
    need("C2-builds", lambda ps: ps[-1]["heat"] > ps[0]["heat"] and all(p["heat"] >= 0.8 for p in ps), "the heat building up")
    need("C3-push", lambda ps: all(p["squeeze"] > 0.99 and p["heat"] >= 0.9 for p in ps), "the pads pushing on the glowing disc")
    need("C4-fade", lambda ps: all(p["overlay"] == "grip" for p in ps) and ps[0]["grip"] > 0.95 and ps[-1]["grip"] < 0.3, "the grip fading")
    need("D1-plates", lambda ps: cut(ps, "wedge") and all(p["points"].get("plate_in") and p["points"].get("plate_out") for p in ps),
         "the two plates in section")
    need("D2-vanes", lambda ps: cut(ps, "window"), "the vanes between the plates")
    need("D3-channels", lambda ps: cut(ps, "window") and airy(ps), "the air channels between the vanes")
    need("E1-spins", lambda ps: cut(ps, "window") and ps[0]["spin"] < 0.01 and turns(ps), "the disc starting to turn")
    need("E2-out", lambda ps: cut(ps, "window") and turns(ps) and all(p["warm"] for p in ps), "hot air leaving the edge")
    need("E3-in", lambda ps: cut(ps, "window") and turns(ps) and airy(ps), "cool air going in near the centre")
    need("E4-cools", lambda ps: corner(ps) and turns(ps) and airy(ps) and all(p["warm"] for p in ps) and ps[0]["heat"] > 0.95
         and ps[-1]["heat"] < ps[0]["heat"] - 0.3, "the glowing disc cooling as the hot air pours out")
    need("E5-grip", lambda ps: corner(ps) and all(p["overlay"] == "grip" and p["squeeze"] > 0.99 for p in ps) and ps[0]["grip"] < 0.3
         and ps[-1]["grip"] > 0.95 and ps[-1]["heat"] < 0.5, "the pads on the cooler disc, the grip coming back")
    need("F1-fast", lambda ps: corner(ps, "curved") and all(p["paint"] == "red" for p in ps), "a fast car's curved-vane disc")
    need("F2-curved", lambda ps: cut(ps, "curved"), "the curved vanes")
    need("F3-pump", lambda ps: cut(ps, "curved") and turns(ps) and airy(ps), "the curved vanes pumping air")
    need("G1-outside", lambda ps: corner(ps) and all(p["arrow"] for p in ps) and turns(ps), "the wheel turning, seen from outside")
    need("G2-opposite", lambda ps: all(p["set"] == "bench" and p["arrows"] for p in ps) and turns(ps), "a left and a right disc turning opposite ways")
    need("G3-mirror", lambda ps: all(p["set"] == "bench" for p in ps) and ps[0]["mirror"] < 0.05 and ps[-1]["mirror"] > 0.95,
         "the pair as mirror images")
    need("H1-rear", lambda ps: cut(ps, "pair") and all(p["heat"] > p["heat_rear"] > 0.1 for p in ps), "the front disc hotter than the rear")
    need("H2-plain", lambda ps: cut(ps, "rear"), "the plain rear disc")
    need("H3-solid", lambda ps: cut(ps, "rear_wedge") and all(p["points"].get("solid") for p in ps), "a solid disc cut open: one slab, no channels")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def no_clipping(frames: list[dict]) -> dict:
    """Owner's EP.57 note (fewer parts through each other): every frame was rendered with the BVH check, and none crossed. Every
    frame is checked; the report lists the first six and counts them all."""
    problems = []
    for fr in frames:
        p = fr["parts"][0]
        if "clips" not in p:
            problems.append(f"frame {fr['frame']}: no clip check recorded")
        elif p["clips"]:
            problems.append(f"frame {fr['frame']} ({fr['segment']}): {p['clips'][:3]}")
    return {"status": "FAIL" if problems else "PASS", "frames_with_problems": len(problems), "problems": problems[:6],
            "frames_checked": len(frames)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    p.add_argument("--patch-panels", type=Path, default=None, help="shards that re-render --patch-frames (the rest from --panels)")
    p.add_argument("--patch-frames", default="", help="a-b: the frames the patch shards replace")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    frames_dir = a.frames_dir or (a.out / "frames")
    segs = tl.segments()
    n = tl.frame_count()
    patch = None
    if a.patch_frames:
        pa, pb = (int(v) for v in a.patch_frames.split("-"))
        patch = (a.patch_panels, pa, pb)
    frames, shas = compose(a.panels, frames_dir, n, patch)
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
    video = a.out / "vane-film-1080x1920.mp4"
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
        "first_second": hook_gate.first_second(tl.cards(), tl.first_word_s()),
        "no_clipping": no_clipping(frames),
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
    if patch is not None:
        report["patched_frames"] = a.patch_frames
    report.update(problems=problems, renderer_source_sha256=shas, frames=n, seconds=round(seconds, 3), narration_sha256=narration_sha,
                  loop="none", format="an everyday thing's secret (the reference format): a card from frame 0 and the voice at once, keyword cards, part close-ups; every shot shows its line; centred captions, glowing lines",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "vane-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("VANE_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k != "segments"}, default=str), flush=True)
    print("VANE_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "vane-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
