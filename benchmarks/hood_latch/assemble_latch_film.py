"""EP.70: composes the hood-latch film (every frame from render_latch_film.py on latch_timeline) with the edit's layer
(latch_overlay: the marker's loop round the safety hook's lip, the whip and zoom cuts, the keyword cards, the vignette and
grain), builds the sound mix (the frozen narration in Andrew's voice from the first frame, + latch_sfx), burns in word-by-word
captions, and runs every gate that can be decided from the clip (EP.68's assembly: pace and length, part close-ups and visibility, opening hook and its first
second with the voice's sound measured, line alignment, telemetry, visible action, no part through another, reveal sting, text,
smoothness, black opening, captions, audio, the loop). Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.road_safety.episode2_film import run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from benchmarks.hood_latch import build_audio
from benchmarks.hood_latch import latch_geom as L
from benchmarks.hood_latch import latch_overlay as ov
from benchmarks.hood_latch import latch_sfx as sfx
from benchmarks.hood_latch import latch_timeline as tl
from shorts_studio.final_video_qa import verify_no_black_opening

AUDIO_DIR = tl.AUDIO_DIR
W, H = base.W, base.H
RECORDS = {"latch-film-frames-*.json": "film"}
CARDS = [c[0] for c in tl.CARDS]
SCENE_SOURCES = ("render_latch_film.py", "latch_set.py", "latch_geom.py")
SCENE_TEXT: dict = {}
VOICE_ONSET_MAX_S = hook_gate.FIRST_WORD_MAX_S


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
    """No text drawn by the edit or in the scene; the only words are the captions and the timeline's cards."""
    problems = []
    here = Path(__file__).resolve().parent
    for src in SCENE_SOURCES:
        txt = (here / src).read_text()
        draws = txt.count("." + "text(") + txt.count("text_" + "add")
        if draws and src not in SCENE_TEXT:
            problems.append(f"{src} creates text")
    draws = "." + "text("                 # PIL's ImageDraw.text, spelled so this check does not find itself
    if draws in (here / "latch_overlay.py").read_text():
        problems.append("the edit layer draws text of its own")
    if draws in Path(__file__).read_text():
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != CARDS:
        problems.append(f"unexpected cards {cards}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cards": cards, "scene_text": SCENE_TEXT}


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
    """Every frame was drawn at the shot, time, card, camera and state (the hood's angle and the road under the car; the striker's
    height, the pawl, the fork, the hook, the handle, the rust, the glows) its timeline gives it."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = fr["segment"] != st["segment"] or abs(p["t"] - st["t"]) > 2e-5 or p["card"] != st["card"]
        if not bad:
            c = st["cam"]
            bad = (max(abs(a - b) for a, b in zip(p["cam"]["loc"], c["loc"])) > 2e-4
                   or max(abs(a - b) for a, b in zip(p["cam"]["target"], c["target"])) > 2e-4 or abs(p["cam"]["lens"] - c["lens"]) > 1e-3)
        if not bad:
            bad = any((p.get(k) is None) != (st.get(k) is None) or (st.get(k) is not None and abs(p[k] - st[k]) > 2e-5)
                      for k in ("hood", "road_y", "h", "pawl", "fork", "hook_angle", "handle", "rust")) \
                or any(abs(p["glow"][k] - st["glow"][k]) > 2e-5 for k in st["glow"])
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def part_closeup(frames: list[dict], segs) -> dict:
    return base.part_closeup(frames, segs)


def part_visible(frames: list[dict], segs) -> dict:
    return base.part_visible(frames, segs)


def voice_onset(audio: dict) -> dict:
    """Hook rule 4 on the sound itself: the narration's first sound by VOICE_ONSET_MAX_S (the service's word timing ran 0.17 s ahead
    of its sound; the first word's timing is now taken from it), and each line's first word timed within 30 ms of its sound."""
    problems = []
    on = build_audio.voice_onset(AUDIO_DIR / "narration.wav")
    if on > VOICE_ONSET_MAX_S + 1e-6:
        problems.append(f"the narration's sound starts at {on:.3f} s (rule: by {VOICE_ONSET_MAX_S:.2f} s)")
    if abs(on - tl.first_word_s()) > 0.03:
        problems.append(f"the first word is timed at {tl.first_word_s():.3f} s but sounds at {on:.3f} s")
    if not audio.get("first_word_onsets"):
        problems.append("the narration was built without the first words timed from their sound")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "voice_onset_s": on, "first_word_s": round(tl.first_word_s(), 3)}


def visible_action(frames: list[dict], segs) -> dict:
    """What is said is what is on screen: the timeline's states (latch_timeline.visible_action) and, from the rendered frames' own
    records, that each was drawn as said: frame 0 and the loop with the hood flown flat on the windshield at speed, the bar shut in the
    fork (B2), the fork turned by the cable (C2), the hood popped (C3), flying open (D3), the bar caught under the hook's lip (E2), the
    hood held a few inches up (E3), the hook pushed aside (G2), the rust grown (H1)."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr["parts"][0])
    problems = list(tl.visible_action(segs)["problems"]) + list(tl.latch_poses(segs)["problems"])

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    flown = L.OPEN_DEG - 1.5
    need("A1-hook", lambda ps: ps[0]["hood"] >= flown, "the hood flown flat on the windshield on frame 0")
    need("H4-loop", lambda ps: all(p["hood"] >= flown for p in ps[-12:]), "the hood on the windshield under the loop")
    need("B2-loop", lambda ps: ps[-1]["h"] == 0.0, "the bar shut in the fork")
    need("C2-cable", lambda ps: ps[-1]["pawl"] > 0.99 and abs(ps[-1]["fork"]) > 0.5 * abs(L.FORK_OPEN), "the pawl out and the fork turned")
    need("C3-pop", lambda ps: abs(ps[-1]["hood"] - L.POP_DEG) < 0.5, "the hood popped")
    need("D3-fly", lambda ps: max(p["hood"] for p in ps) >= L.OPEN_DEG - 2.0, "the hood striking the windshield")
    need("E2-catch", lambda ps: abs(ps[-1]["h"] - L.bar_limit(0.0, False)) < 1e-5 and abs(ps[-1]["hook_angle"]) < 1e-3,
         "the bar caught under the hook's lip")
    need("E3-ajar", lambda ps: all(2.0 < p["hood"] < 20.0 for p in ps), "the hood held a few inches up")
    need("G2-free", lambda ps: abs(ps[-1]["hook_angle"]) > 0.5 * abs(L.HOOK_OPEN), "the hook pushed aside")
    need("H1-salt", lambda ps: ps[0]["rust"] < 0.1 and ps[-1]["rust"] > 0.9, "the rust growing")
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
    video = a.out / "latch-film-1080x1920.mp4"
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
        "voice_onset": voice_onset(audio),
        "no_clipping": no_clipping(frames),
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_timeline": telemetry_matches_timeline(frames, segs),
        "visible_action": visible_action(frames, segs),
        "reveal_sting": {"status": "PASS" if len(sting) == 1 and sting[0]["segment"] == tl.REVEAL else "FAIL", "events": sting},
        "voice_over_words": {"status": "PASS", **levels.get("word_margins", {})},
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
                  format="cut like a person's edit: a held opening on a blue car at highway speed with its hood flown flat against the windshield, the driver's blind view, the striker loop dropping into the latch's fork, the release handle pulled and the cable swinging the pawl, the hood popping, the wind lifting the front edge until it flies, the second catch's reveal with the sting, the hook's lip catching the loop (circled), the hood held a few inches up, the federal rule, the safety lever pushed by hand, road salt rusting the hook open, the main latch slipping and the hood flying back into the loop; whip and zoom cuts; word-by-word captions; a card from frame 0 and the voice at once",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "latch-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("LATCH_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k not in ("segments", "sound")}, default=str), flush=True)
    print("LATCH_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "latch-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
