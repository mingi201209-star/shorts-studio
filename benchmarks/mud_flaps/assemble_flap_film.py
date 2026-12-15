"""EP.66: composes the mud flap film (every frame from render_flap_film.py on flap_timeline) with the edit's layer (flap_overlay: the
marker's loops round the stub, the stone and the bracket, the crossed-out throw, the stone's glowing path, the measure under the
parked flap, the sail's angle, the zoom cut, the keyword cards, the vignette and grain), builds the sound mix (the frozen narration
in Andrew's voice from the first frame, + flap_sfx), burns in word-by-word captions (each word lights up yellow with a small pop as it
is spoken), and runs every gate that can be decided from the clip.

Gates: pace and length, part close-ups (and that the part is not hidden behind another), opening hook and its first second, line
alignment, telemetry, visible action, no part through another (each frame's BVH check), reveal sting, text (only the captions and the
cards), smoothness, black opening, captions, audio, and the loop (the last frame runs into the first). Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_overlay as ov
from benchmarks.mud_flaps import flap_sfx as sfx
from benchmarks.mud_flaps import flap_timeline as tl
from benchmarks.road_safety.episode2_film import run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

AUDIO_DIR = tl.AUDIO_DIR
W, H = base.W, base.H
RECORDS = {"flap-film-frames-*.json": "film"}
CARDS = ["NO MUD FLAPS", "IN THE TREAD", "THROWN BACK?", "TOSSED UP", "MUD FLAP", "8 INCHES", "LIKE A SAIL", "ANTI-SAIL", "SLATS",
         "1% LESS FUEL"]
SCENE_SOURCES = ("render_flap_film.py", "flap_set.py", "flap_geom.py", "flap_sim.py")


def _with_timeline(fn, *args):
    """EP.63's caption and loop helpers, run on this film's timeline (they read the module's tl)."""
    keep = base.tl
    base.tl = tl
    try:
        return fn(*args)
    finally:
        base.tl = keep


def caption_band(t: float, audio: dict) -> tuple[int, int]:
    return _with_timeline(base.caption_band, t, audio)


def captions_ass(audio: dict, film_ass: str) -> str:
    return _with_timeline(base.captions_ass, audio, film_ass)


# ---------------------------------------------------------------- the picture

def text_on_screen() -> dict:
    """No text in the 3D scene and none drawn by the edit; the only words are the captions and the timeline's cards."""
    problems = []
    here = Path(__file__).resolve().parent
    for src in SCENE_SOURCES:
        txt = (here / src).read_text()
        problems += [f"{src} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    draws = "." + "text("                 # PIL's ImageDraw.text, spelled so this check does not find itself
    if draws in (here / "flap_overlay.py").read_text():
        problems.append("the edit layer draws text of its own")
    if draws in Path(__file__).read_text():
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != CARDS:
        problems.append(f"unexpected cards {cards}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cards": cards}


def _records(panels: Path, patch: tuple[Path, int, int] | None) -> tuple[dict, dict]:
    keep = base.RECORDS
    base.RECORDS = RECORDS
    try:
        return base._records(panels, patch)
    finally:
        base.RECORDS = keep


def compose(panels: Path, out: Path, n: int, patch: tuple[Path, int, int] | None = None) -> tuple[list[dict], dict]:
    """The edit's layer over every rendered frame, in frame order."""
    out.mkdir(parents=True, exist_ok=True)
    recs, shas = _records(panels, patch)
    if sorted(recs) != list(range(n)):
        missing = sorted(set(range(n)) - set(recs))
        raise SystemExit(f"rendered {len(recs)} frames, expected exactly frames 0..{n - 1} (missing {missing[:10]})")
    segs = tl.segments()
    frames = []
    for f in range(n):
        fr, path = recs[f]
        if hashlib.sha256(path.read_bytes()).hexdigest() != fr["parts"][0]["sha256"]:
            raise SystemExit(f"hash mismatch {path}")
        raw = Image.open(path).convert("RGB")
        raw = raw.resize((W, H), Image.LANCZOS) if raw.size != (W, H) else raw
        st = tl.frame_state(f, segs)
        pts = {key: base._pts(v) for key, v in fr["parts"][0]["points"].items()}   # (already in the 1080x1920 frame's pixels)
        ov.frame(raw, [], st, pts).save(out / f"frame_{f + 1:04d}.png")
        frames.append(fr)
    return frames, shas


# ---------------------------------------------------------------- gates

def telemetry_matches_timeline(frames: list[dict], segs) -> dict:
    """Every frame was drawn at the shot, set, time, card and camera its timeline gives it (and, on the road, at its clock)."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = fr["segment"] != st["segment"] or abs(p["t"] - st["t"]) > 2e-5 or p["set"] != st["set"] or p["card"] != st["card"]
        if not bad:
            c = st["cam"]
            bad = (max(abs(a - b) for a, b in zip(p["cam"]["loc"], c["loc"])) > 2e-4
                   or max(abs(a - b) for a, b in zip(p["cam"]["target"], c["target"])) > 2e-4 or abs(p["cam"]["lens"] - c["lens"]) > 1e-3)
        if not bad and st["set"] == "road":
            bad = p.get("tau") is None or abs(p["tau"] - st["tau"]) > 2e-6 or p.get("scen") != st["scen"]
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def part_closeup(frames: list[dict], segs) -> dict:
    return base.part_closeup(frames, segs)


def part_visible(frames: list[dict], segs) -> dict:
    return base.part_visible(frames, segs)


def visible_action(frames: list[dict], segs) -> dict:
    """Owner rule 2026-12-07: what is said is what is on screen. The timeline's states (flap_timeline.visible_action) and, from the
    rendered frames' own records, that each was drawn as said: the stone already off the glass on frame 0, the glass met at the end
    of the reverse shot, the flap catching its stone (and the bracket's, and a louvre), the stone going under the sail, the flap
    torn off, and the run back into the glass at the end."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = list(tl.visible_action(segs)["problems"])

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")

    def tau(p):
        return p.get("tau") if p.get("tau") is not None else -99.0
    need("A1-hit", lambda ps: ps[0].get("phase") == "bounced" and fg.TAU_HIT < tau(ps[0]) < fg.TAU_HIT + 0.01,
         "the stone just off the glass on frame 0")
    need("C4-into", lambda ps: tau(ps[-1]) >= fg.TAU_HIT, "the glass meeting the stone")
    for label in ("D3-catch", "G2-bracket", "G4-stop"):
        need(label, lambda ps: ps[0].get("phase") in ("groove", "free") and any(p.get("phase") == "drop" for p in ps),
             "the stone thrown, then stopped and dropped")
    need("F4-under", lambda ps: all(p.get("phase") != "drop" for p in ps), "the stone going on under the flap")

    def torn_seen(p):                    # the torn piece in the picture, at least an eighth of its width across
        b = p.get("torn_box")
        return bool(b) and min(b[1], 1.0) - max(b[0], 0.0) > 0.12 and min(b[3], 1.0) > max(b[2], 0.0)
    need("J1-lose", lambda ps: not ps[0].get("torn") and sum(map(torn_seen, ps)) >= 8, "the flap tearing off and going")
    need("J2-loop", lambda ps: tau(ps[-1]) > fg.TAU_HIT - 0.01, "the run back into the glass at the end")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def no_clipping(frames: list[dict]) -> dict:
    return base.no_clipping(frames)


def loop(frames: list[dict], n: int) -> dict:
    return _with_timeline(base.loop, frames, n)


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
    recs, _ = _records(a.panels, patch)
    for fr in frames:
        fr["_path"] = str(recs[fr["frame"]][1])
    audio = json.loads((AUDIO_DIR / "audio-validation.json").read_text())
    narration_sha = hashlib.sha256((AUDIO_DIR / "narration.wav").read_bytes()).hexdigest()
    if narration_sha != audio["narration_sha256"]:
        raise SystemExit("narration.wav differs from the frozen audio")
    seconds = n / tl.FPS
    levels = sfx.build(AUDIO_DIR / "narration.wav", a.out, seconds)
    ass = a.out / "film.ass"
    ass_text = captions_ass(audio, (AUDIO_DIR / "film.ass").read_text(encoding="utf8"))
    ass.write_text(ass_text, encoding="utf8")
    widest = base.widest_popped_px(ass_text)
    video = a.out / "flap-film-1080x1920.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl.FPS), "-i", str(frames_dir / "frame_%04d.png"), "-i", str(a.out / "mix.wav"),
         "-vf", f"setpts=N/({tl.FPS}*TB),{captions.ass_filter(ass)}", "-af", "apad", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{seconds}", "-r", str(tl.FPS),
         "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", video])
    info = probe_video(video)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    problems = []
    if (vs["width"], vs["height"], int(vs["nb_read_frames"])) != (W, H, n):
        problems.append(f"video is {vs['width']}x{vs['height']} with {vs['nb_read_frames']} frames, expected {n}")
    cues = [c for c in audio["cues"] if c["end"] <= seconds - 0.1]
    mids = [(c["start"] + c["end"]) / 2 for c in cues]
    cap = verify_captions_over_picture(video, frames_dir, [(t, caption_band(t, audio)) for t in mids], a.out, fps=tl.FPS)
    if widest > captions.MAX_LINE_PX:
        cap = {"status": "FAIL", "reason": f"a caption line is {widest:.0f} px wide with its word popped (max {captions.MAX_LINE_PX})", **cap}
    cap["widest_line_px"] = round(widest)
    events = json.loads((a.out / "sfx-events.json").read_text())
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    report = {
        "part_closeup": part_closeup(frames, segs),
        "part_visible": part_visible(frames, segs),
        "pace": tl.pace(segs),
        "opening_hook": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
        "first_second": hook_gate.first_second(tl.cards(), tl.first_word_s()),
        "no_clipping": no_clipping(frames),
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_timeline": telemetry_matches_timeline(frames, segs),
        "visible_action": visible_action(frames, segs),
        "reveal_sting": {"status": "PASS" if len(sting) == 1 and sting[0]["segment"] == tl.REVEAL else "FAIL", "events": sting},
        "text_on_screen": text_on_screen(),
        "smoothness": gates.smoothness(gray_diffs(video)),
        "black_opening": verify_no_black_opening(video, (0, 1440), a.out),
        "captions_visible": cap,
        "audio_mix": audio_mix({k: v for k, v in levels.items() if k in ("speech_over_effects_db_min", "mix_lufs", "mix_true_peak_dbfs", "mix_peak_dbfs", "events")}),
        "loop": loop(frames, n),
    }
    report["preview_status"] = "PASS" if not problems and all(v["status"] in ("PASS", "AUTO_PASS_HUMAN_REVIEW_PENDING") for v in report.values() if isinstance(v, dict) and "status" in v) else "FAIL"
    if patch is not None:
        report["patched_frames"] = a.patch_frames
    for fr in frames:
        fr.pop("_path", None)
    report.update(problems=problems, renderer_source_sha256=shas, frames=n, seconds=round(seconds, 3), narration_sha256=narration_sha,
                  sound=levels, loop_mode="the last frame runs into the first",
                  format="cut like a person's edit: a held opening on the cracked windshield from the driver's seat, the tread picking up and flinging the stone in slow motion, a freeze behind the hanging stone with the 'thrown back' arrow crossed out, its path up and the reverse shot down into the glass, the flap catching stones, the measure under a parked flap, the sail's angle, the bracket and the slats, hand-drawn loops and the stone's glowing path, a zoom cut, word-by-word captions; a card from frame 0 and the voice at once",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "flap-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("FLAP_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k not in ("segments", "sound")}, default=str), flush=True)
    print("FLAP_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "flap-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
