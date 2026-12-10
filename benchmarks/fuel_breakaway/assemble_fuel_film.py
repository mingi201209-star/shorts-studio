"""EP.60: composes the breakaway film (every frame from render_fuel_film.py on fuel_timeline) with the edit's layer (fuel_overlay:
the marker's arrow and circles, the traces, the ring, the tugs' and the pull's arrows, the rewind's smear, the freeze, the grey
what-if, the zoom and whip transitions, the flashes, the keyword cards, a vignette and grain), builds the sound mix (the frozen
narration in Andrew's voice from the first frame, + fuel_sfx), burns in word-by-word captions (each word lights up yellow with a
small pop as it is spoken, the way an editor's captions run), and runs every gate that can be decided from the clip.

Gates: pace and length, part close-ups, opening hook and its first second, line alignment, telemetry, visible action, no part through
another (each frame's BVH check), reveal sting, text (only the captions and the cards), smoothness, black opening, captions, audio,
and the loop (the last frame runs into the first). Never uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks import hook_gate
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.fuel_breakaway import fuel_overlay as ov
from benchmarks.fuel_breakaway import fuel_sfx as sfx
from benchmarks.fuel_breakaway import fuel_sim as sim
from benchmarks.fuel_breakaway import fuel_timeline as tl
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
POP = 1.14                                # the spoken word's pop (scaled up, settling to 100 % over POP_MS)
POP_MS = 100
RECORDS = {"fuel-film-frames-*.json": "film"}
CARDS = ["WATCH THE HOSE", "ON PURPOSE", "BREAKAWAY", "HOLDS", "HARD PULL", "SPRING VALVE", "SNAP SHUT", "NO SPILL", "WEAK SPOT?",
         "WITHOUT IT", "FUEL LINES", "STAYS STANDING", "CLICK"]


# ---------------------------------------------------------------- captions: one word at a time

def _ass_time(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _norm(tok: str) -> str:
    return re.sub(r"^[^\w]+|[^\w]+$", "", tok).lower()


def _style_line() -> str:
    return (f"Style: Caption,{captions.FONT_NAME},{CAPTION_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,"
            f"{captions.SPACING},0,1,8,3,2,70,70,{CAPTION_MARGIN_V},1")


def word_events(audio: dict) -> list[tuple[float, float, str]]:
    """(start, end, text) for every spoken word: the words of its caption chunk (the narration build's cues), wrapped as the
    channel wraps them, the spoken word yellow and popped, numbers yellow as always. A chunk stays up from its first word to its
    end; each word's event runs until the next word starts."""
    words = [w for k in range(1, len(audio["beats"]) + 1) for w in tl.words(k)]
    size = captions.SIZE
    captions.SIZE = CAPTION_SIZE
    try:
        out, j = [], 0
        for c in audio["cues"]:
            wrapped = captions.wrap(c["text"])
            lines = [ln.split(" ") for ln in wrapped.split(r"\N")]
            toks = [t for ln in lines for t in ln]
            idx = list(range(j, j + len(toks)))
            j += len(toks)
            for t, i in zip(toks, idx):
                if _norm(t) != _norm(words[i]["text"]):
                    raise SystemExit(f"caption chunk {c['text']!r} does not match the spoken words at {words[i]['text']!r}")
            for m, i in enumerate(idx):
                s = c["start"] if m == 0 else words[i]["start"]
                e = words[idx[m + 1]]["start"] if m + 1 < len(idx) else c["end"]
                k, parts = 0, []
                for ln in lines:
                    row = []
                    for t in ln:
                        if k == m:
                            row.append(rf"{{\c&H0000D6FF&\fscx{POP * 100:.0f}\fscy{POP * 100:.0f}\t(0,{POP_MS},\fscx100\fscy100)}}{t}"
                                       rf"{{\c&H00FFFFFF&\fscx100\fscy100}}")
                        elif captions.is_number(t):
                            row.append(f"{captions.YELLOW}{t}{captions.WHITE}")
                        else:
                            row.append(t)
                        k += 1
                    parts.append(" ".join(row))
                out.append((s, e, r"\N".join(parts)))
        if j != len(words):
            raise SystemExit(f"the caption chunks hold {j} words, the narration {len(words)}")
        return out
    finally:
        captions.SIZE = size


def captions_ass(audio: dict, film_ass: str) -> str:
    """The narration build's film.ass header with the channel's caption style, and the word-by-word events."""
    head = []
    for ln in film_ass.splitlines():
        if ln.startswith("Dialogue:"):
            continue
        head.append(_style_line() if ln.startswith("Style: Caption,") else ln)
    ev = [f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Caption,,0,0,0,,{txt}" for s, e, txt in word_events(audio)]
    return "\n".join(head + ev) + "\n"


def widest_popped_px(ass_text: str) -> float:
    """The widest caption line with its spoken word at full pop (the pop must not push a line past the margins)."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(captions.FONT_FILE), CAPTION_SIZE)
    widest = 0.0
    for ln in ass_text.splitlines():
        if not ln.startswith("Dialogue:"):
            continue
        for row in ln.split(",,0,0,0,,", 1)[1].split(r"\N"):
            popped = re.findall(r"\\fscx\d+\\fscy\d+\\t\([^)]*\)\}([^{]*)\{", row)
            plain = re.sub(r"\{[^}]*\}", "", row)
            w = font.getlength(plain) + captions.SPACING * max(0, len(plain) - 1)
            if popped:
                w += (POP - 1.0) * font.getlength(popped[0])
            widest = max(widest, w)
    return widest


# ---------------------------------------------------------------- the picture

def text_on_screen() -> dict:
    """No text in the 3D scene; the only words drawn are the captions and the timeline's cards."""
    problems = []
    here = Path(__file__).resolve().parent
    for src in (here / "render_fuel_film.py", here / "fuel_set.py", here / "fuel_geom.py"):
        txt = src.read_text()
        problems += [f"{src.name} creates scene text ({b})" for b in ('"FONT"', "'FONT'", "body_text", "text_add") if b in txt]
    draws = "." + "text("                 # PIL's ImageDraw.text, spelled so this check does not find itself
    if draws in (here / "fuel_overlay.py").read_text():
        problems.append("the edit layer draws text of its own")
    if draws in Path(__file__).read_text():
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != CARDS:
        problems.append(f"unexpected cards {cards}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cards": cards}


def _pts(v):
    if v is None or isinstance(v, (int, float)):
        return v
    if v and isinstance(v[0], (int, float)):
        return [v[0], v[1]]
    return [_pts(q) for q in v]


def _records(panels: Path, patch: tuple[Path, int, int] | None) -> tuple[dict, dict]:
    """Every frame's record and image path, from the shards (and a patch's shards for frames a..b); each side one renderer version."""
    sources = [(panels, "", lambda f: True)]
    if patch is not None:
        pdir, a, b = patch
        sources = [(panels, "", lambda f: not a <= f <= b), (pdir, " patch", lambda f: a <= f <= b)]
    recs, shas = {}, {}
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
                    if fr["frame"] in recs:
                        raise SystemExit(f"frame {fr['frame']} rendered twice")
                    recs[fr["frame"]] = (fr, js.parent / f"frame_{fr['frame']:05d}.png")
    return recs, shas


def compose(panels: Path, out: Path, n: int, patch: tuple[Path, int, int] | None = None) -> tuple[list[dict], dict]:
    """The edit's layer over every rendered frame, in frame order (the rewind smears the frames just before it in its own shot)."""
    out.mkdir(parents=True, exist_ok=True)
    recs, shas = _records(panels, patch)
    if sorted(recs) != list(range(n)):
        missing = sorted(set(range(n)) - set(recs))
        raise SystemExit(f"rendered {len(recs)} frames, expected exactly frames 0..{n - 1} (missing {missing[:10]})")
    segs = tl.segments()
    prev: list[tuple[str, Image.Image]] = []
    frames = []
    for f in range(n):
        fr, path = recs[f]
        if hashlib.sha256(path.read_bytes()).hexdigest() != fr["parts"][0]["sha256"]:
            raise SystemExit(f"hash mismatch {path}")
        raw = Image.open(path).convert("RGB")
        raw = raw.resize((W, H), Image.LANCZOS) if raw.size != (W, H) else raw
        st = tl.frame_state(f, segs)
        pts = {k: _pts(v) for k, v in fr["parts"][0]["points"].items()}
        same = [im for seg, im in prev if seg == st["segment"]]
        ov.frame(raw, same, st, pts).save(out / f"frame_{f + 1:04d}.png")
        prev = [(st["segment"], raw)] + prev[:1]
        frames.append(fr)
    return frames, shas


# ---------------------------------------------------------------- gates

def telemetry_matches_timeline(frames: list[dict], segs) -> dict:
    """Every frame was drawn at the shot, set, sim time (or the section's gap) and card its timeline gives it."""
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = fr["segment"] != st["segment"] or abs(p["t"] - st["t"]) > 2e-5 or p["set"] != st["set"] or p["card"] != st["card"]
        if not bad and st["set"] == "station":
            bad = p["kind"] != st["kind"] or abs(p["sim_t"] - st["sim_t"]) > 2e-5
        elif not bad:
            bad = abs(p["sep"] - st["sep"]) > 2e-6
        if bad:
            problems.append(f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}")
        if len(problems) > 5:
            break
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def part_closeup(frames: list[dict], segs) -> dict:
    shots = [{"label": s["label"], "part": s["shot"]["part"]["name"],
              "boxes": [fr["parts"][0]["part_box"] for fr in frames if fr["segment"] == s["label"]]} for s in segs if s["shot"].get("part")]
    return hook_gate.part_closeup(shots)


def visible_action(frames: list[dict], segs) -> dict:
    """Owner rule 2026-12-07: what is said is what is on screen. Each shot's frames show the thing its words name."""
    by = {}
    for fr in frames:
        by.setdefault(fr["segment"], []).append(fr)
    problems = []
    P = lambda fr: fr["parts"][0]
    S = lambda fr: tl.frame_state(fr["frame"], segs)

    def need(label, ok, what):
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")

    station = lambda ps, kind: all(P(f)["set"] == "station" and P(f)["kind"] == kind for f in ps)
    section = lambda ps: all(P(f)["set"] == "sec" for f in ps)
    snaps = lambda ps: not P(ps[0])["separated"] and P(ps[-1])["separated"]
    slow = lambda ps: (P(ps[-1])["sim_t"] - P(ps[0])["sim_t"]) / max(1e-6, P(ps[-1])["t"] - P(ps[0])["t"]) < 0.5
    drawn = lambda ps, kind, on=None: any(d["kind"] == kind and (on is None or d.get("on") == on) for f in ps for d in S(f)["fx"]["draw"])
    grey = lambda ps: all(S(f)["fx"]["grade"] == "whatif" for f in ps)
    moves = lambda ps: P(ps[-1])["car_y"] > P(ps[0])["car_y"] + 0.5
    need("A1-driveoff", lambda ps: station(ps, "main") and moves(ps) and snaps(ps) and drawn(ps, "arrow"),
         "the car driving off with the nozzle in until the hose snaps, an arrow on the joint")
    need("A2-replay", lambda ps: station(ps, "main") and P(ps[0])["d"] < 0.01 and P(ps[-1])["d"] > 0.05 and slow(ps),
         "the halves parting again, slower")
    need("A3-purpose", lambda ps: station(ps, "main") and all(P(f)["separated"] and P(f)["open"] < 0.02 for f in ps),
         "the upper half hanging at the pump, its valve shut")
    need("B1-rewind", lambda ps: station(ps, "main") and P(ps[0])["separated"] and not P(ps[-1])["separated"]
         and any(S(f)["fx"]["rewind"] for f in ps) and any(S(f)["fx"]["freeze"] > 0.9 for f in ps) and drawn(ps, "circle"),
         "the snap run back to the taut hose, frozen, the joint circled")
    need("B2-tugs", lambda ps: station(ps, "tug") and not any(P(f)["separated"] for f in ps) and P(ps[0])["sim_t"] <= sim.TUGS[0]
         and P(ps[-1])["sim_t"] >= sim.TUGS[1] + sim.TUG_DUR and drawn(ps, "tug"), "two tugs, the joint holding")
    need("B3-pull", lambda ps: station(ps, "tug") and snaps(ps) and drawn(ps, "pull"), "a hard pull, the joint letting go")
    need("C1-inside", lambda ps: section(ps) and all(P(f)["sep"] == 0 and P(f)["open"] > 0.95 and S(f)["flow"] for f in ps),
         "the coupling cut open, the fuel running through both open valves")
    need("C2-valve", lambda ps: section(ps) and all(P(f)["open"] > 0.95 for f in ps) and drawn(ps, "trace", "valve_u"),
         "a spring-loaded valve, traced")
    need("C3-part", lambda ps: section(ps) and P(ps[0])["open"] > 0.9 and P(ps[-1])["open"] < 0.02 and P(ps[-1])["sep"] >= tl.SHUT_GAP,
         "the halves parting, both valves snapping shut")
    need("C4-stays", lambda ps: section(ps) and all(P(f)["open"] < 0.02 and P(f)["sep"] >= tl.SHUT_GAP and not S(f)["flow"] for f in ps),
         "both valves shut, the fuel held in each half")
    need("D1-weak", lambda ps: station(ps, "main") and all(not P(f)["separated"] and P(f)["car_y"] == 0 for f in ps) and drawn(ps, "circle"),
         "the joint at rest, circled")
    need("D2a-without", lambda ps: station(ps, "whatif") and moves(ps) and grey(ps), "a hose with no breakaway, the car pulling it (grey)")
    need("D2b-rip", lambda ps: station(ps, "whatif") and P(ps[0])["tilt"] < 0.25 and P(ps[-1])["tilt"] > 0.45 and grey(ps),
         "the pump ripped over off its base")
    need("D3-lines", lambda ps: station(ps, "whatif") and all(P(f)["tilt"] > 0.45 and P(f)["points"].get("pipes") for f in ps)
         and drawn(ps, "trace", "pipes") and grey(ps), "the tipped pump over the fuel lines, traced")
    need("E1-gives", lambda ps: station(ps, "main") and snaps(ps), "the hose giving way")
    need("E2-standing", lambda ps: station(ps, "main") and all(P(f)["separated"] and P(f)["tilt"] == 0 for f in ps),
         "the pump standing after the snap")
    need("E3-click", lambda ps: station(ps, "click") and P(ps[0])["d"] > 0.02 and P(ps[-1])["d"] < 0.001 and P(ps[-1])["open"] > 0.9
         and drawn(ps, "ring"), "the halves clicking back together")
    need("E4-loop", lambda ps: station(ps, "main") and P(ps[0])["car_y"] == 0 and not any(P(f)["separated"] for f in ps),
         "the nozzle in the next car")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def no_clipping(frames: list[dict]) -> dict:
    """Owner's EP.57 note (fewer parts through each other): every frame was rendered with the BVH check, and none crossed."""
    problems = []
    for fr in frames:
        p = fr["parts"][0]
        if "clips" not in p:
            problems.append(f"frame {fr['frame']}: no clip check recorded")
        elif p["clips"]:
            problems.append(f"frame {fr['frame']} ({fr['segment']}): {p['clips'][:3]}")
    return {"status": "FAIL" if problems else "PASS", "frames_with_problems": len(problems), "problems": problems[:6],
            "frames_checked": len(frames)}


def loop(frames: list[dict], n: int) -> dict:
    """The film starts over without a jump: the timeline's seam (camera and motion) and, in the rendered pictures, the step from the
    last frame to the first no bigger than the steps around it."""
    seam = tl.loop_seam()
    recs = {fr["frame"]: fr for fr in frames}

    def gray(f):
        return np.asarray(Image.open(Path(recs[f]["_path"])).convert("L").resize((135, 240)), dtype=float)
    steps = [float(np.abs(gray(f + 1) - gray(f)).mean()) for f in list(range(n - 9, n - 1)) + list(range(0, 8))]
    jump = float(np.abs(gray(0) - gray(n - 1)).mean())
    problems = list(seam["problems"])
    limit = 2.5 * max(np.median(steps), 1.0)
    if jump > limit:
        problems.append(f"the last frame jumps to the first by {jump:.1f} grey levels (the steps around it: median {np.median(steps):.1f})")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "seam_step": round(jump, 2),
            "steps_median": round(float(np.median(steps)), 2), "timeline": {k: v for k, v in seam.items() if k != "problems"}}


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
    widest = widest_popped_px(ass_text)
    video = a.out / "fuel-film-1080x1920.mp4"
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
        cap = {"status": "FAIL", "reason": f"a caption line is {widest:.0f} px wide with its word popped (max {captions.MAX_LINE_PX})", **cap}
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
                  format="cut like a person's edit: speed ramps, an instant replay, a rewind into a freeze frame, hand-drawn circles, punch-ins, shakes, zoom and whip cuts, a grey what-if, word-by-word captions; a card from frame 0 and the voice at once",
                  segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
                  note="preview only: nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED")
    (a.out / "fuel-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print("FUEL_FILM_REPORT " + json.dumps({k: (v["status"] if isinstance(v, dict) and "status" in v else v) for k, v in report.items() if k not in ("segments", "sound")}, default=str), flush=True)
    print("FUEL_FILM_DETAIL " + json.dumps({k: v for k, v in report.items() if isinstance(v, dict) and v.get("status") not in ("PASS", None)}, default=str), flush=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", a.out / "fuel-film-540x960-review.mp4"])
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
