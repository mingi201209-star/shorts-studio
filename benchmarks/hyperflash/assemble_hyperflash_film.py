"""EP.80. Verify source and panel hashes, apply overlays, mux and check the delivered cut."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks import hook_gate, part_contact
from benchmarks.say_show import say_show as judge_show
from benchmarks.crumple_zone import crumple_gates as gates
from benchmarks.crumple_zone.assemble_crumple_preview import gray_diffs
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.hyperflash import build_audio, hyperflash_say_show
from benchmarks.hyperflash import hyperflash_overlay as ov
from benchmarks.hyperflash import hyperflash_sfx as sfx
from benchmarks.hyperflash import hyperflash_timeline as tl
from benchmarks.road_safety.episode2_film import run
from benchmarks.space_shield.assemble_shield_film import audio_mix, probe_video
from benchmarks.speed_bump.assemble_speed_bump import verify_captions_over_picture
from shorts_studio.final_video_qa import verify_no_black_opening

AUDIO_DIR = tl.AUDIO_DIR
W, H = base.W, base.H
RECORDS = {"hyperflash-film-frames-*.json": "film"}
CARDS = [c[0] for c in tl.CARDS]
SCENE_SOURCES = ("render_hyperflash_film.py", "hyperflash_set.py", "hyperflash_geom.py", "hyperflash_sim.py")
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
    """The rows the caption at film time t fills. Where no caption stands (a silent gap) the shared helper gives its default band; this
    film's captions are all low, so the band there is the low one."""
    shot = tl.frame_state(min(max(round(t * tl.FPS), 0), tl.frame_count() - 1))["segment"]
    return base.CAPTION_BAND_LOW if shot in tl.CAPTION_LOW else _with_timeline(base.caption_band, t, audio)


def captions_ass(audio: dict, film_ass: str) -> str:
    return _with_timeline(base.captions_ass, audio, film_ass)


# ---------------------------------------------------------------- the picture


def text_on_screen() -> dict:
    """No text drawn by the edit or in the scene; the only words are the captions and the timeline's cards (one of them shown a second time)."""
    problems = []
    here = Path(__file__).resolve().parent
    for src in SCENE_SOURCES:
        txt = (here / src).read_text()
        draws = txt.count("." + "text(") + txt.count("text_" + "add")
        if draws and src not in SCENE_TEXT:
            problems.append(f"{src} creates text")
    draws = "." + "text("  # PIL's ImageDraw.text, spelled so this check does not find itself
    if draws in (here / "hyperflash_overlay.py").read_text():
        problems.append("the edit layer draws text of its own")
    if draws in Path(__file__).read_text():
        problems.append("assembly draws text of its own")
    cards = [k["text"] for k in tl.cards()]
    if cards != CARDS or tl.AGAIN[0] not in cards:
        problems.append(f"unexpected cards {cards}")
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "cards": cards,
        "scene_text": SCENE_TEXT,
        "again": tl.AGAIN[0],
    }


def _records(panels: Path, patch: tuple[Path, int, int] | None) -> tuple[dict, dict]:
    keep = base.RECORDS
    base.RECORDS = RECORDS
    try:
        return base._records(panels, patch)
    finally:
        base.RECORDS = keep


def compose(
    panels: Path, out: Path, n: int, patch: tuple[Path, int, int] | None = None
) -> tuple[list[dict], dict]:
    """The edit's layer over every rendered frame, in frame order."""
    out.mkdir(parents=True, exist_ok=True)
    from benchmarks.hyperflash.render_hyperflash_film import sources_sha

    recs, shas = _records(panels, patch)
    if patch or n != tl.frame_count() or tl.estimated() or shas != {"film": sources_sha()}:
        raise ValueError("Delivery requires a complete fresh render from the frozen cut")
    if sorted(recs) != list(range(n)):
        missing = sorted(set(range(n)) - set(recs))
        raise SystemExit(
            f"rendered {len(recs)} frames, expected exactly frames 0..{n - 1} (missing {missing[:10]})"
        )
    segs = tl.segments()
    frames = []
    for f in range(n):
        fr, path = recs[f]
        if hashlib.sha256(path.read_bytes()).hexdigest() != fr["parts"][0]["sha256"]:
            raise SystemExit(f"hash mismatch {path}")
        raw = Image.open(path).convert("RGB")
        if raw.size != (1080, 1920) or fr["parts"][0]["realism"]["samples"] < 64:
            raise ValueError(f"Frame {f} is below delivery size or sample count")
        st = tl.frame_state(f, segs)
        pts = {
            key: base._pts(v) for key, v in fr["parts"][0]["points"].items()
        }  # (already in the 1080x1920 frame's pixels)
        ov.frame(raw, [], st, pts, ov.adjacent_picture(recs, st)).save(out / f"frame_{f + 1:04d}.png")
        frames.append(fr)
    return frames, shas


# ---------------------------------------------------------------- gates


def telemetry_matches_timeline(frames: list[dict], segs) -> dict:
    problems = []
    for fr in frames:
        f, p = fr["frame"], fr["parts"][0]
        st = tl.frame_state(f, segs)
        bad = (
            fr["segment"] != st["segment"]
            or abs(p["t"] - st["t"]) > 2e-5
            or p["card"] != st["card"]
        )
        if not bad:
            c = st["cam"]
            bad = (
                max(abs(a - b) for a, b in zip(p["cam"]["loc"], c["loc"])) > 2e-4
                or max(abs(a - b) for a, b in zip(p["cam"]["target"], c["target"])) > 2e-4
                or abs(p["cam"]["lens"] - c["lens"]) > 1e-3
            )
        if not bad:
            bad = (
                any(abs(p[k] - st[k]) > 2e-5 for k in tl.ACTS)
                or list(p["sets"]) != list(st["sets"])
                or p["whole"] != st["whole"]
            )
        if bad:
            problems.append(
                f"frame {f}: drawn as {fr['segment']} at t={p['t']}, the timeline gives {st['segment']} at t={st['t']}"
            )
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
        problems.append(
            f"the narration's sound starts at {on:.3f} s (rule: by {VOICE_ONSET_MAX_S:.2f} s)"
        )
    if abs(on - tl.first_word_s()) > 0.03:
        problems.append(
            f"the first word is timed at {tl.first_word_s():.3f} s but sounds at {on:.3f} s"
        )
    if not audio.get("first_word_onsets"):
        problems.append("the narration was built without the first words timed from their sound")
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "voice_onset_s": on,
        "first_word_s": round(tl.first_word_s(), 3),
    }


def visible_action(frames: list[dict], segs) -> dict:
    return tl.visible_action([dict(fr["parts"][0], frame=fr["frame"]) for fr in frames])


def say_show(frames: list[dict]) -> dict:
    """What is said is what the camera saw: every claim judged on the rendered frames' own sizes and ray casts (level B)."""
    rows = [dict(fr["parts"][0]["show"], frame=fr["frame"], t=fr["frame"] / tl.FPS, segment=fr["segment"]) for fr in frames if fr["parts"][0].get("show")]
    if len(rows) != len(frames):
        return {"status": "FAIL", "problems": [f"{len(frames) - len(rows)} frames carry no show row"]}
    return judge_show(hyperflash_say_show.CLAIMS, rows, tl, hyperflash_say_show.LINES, tl.cards(), tl.FPS, level="B")


def quality(frames: list[dict]) -> dict:
    """Every frame went through the realism pass (benchmarks/realism, QUALITY): its record carries what the pass did."""
    bad = [fr["frame"] for fr in frames if not fr["parts"][0].get("realism")]
    problems = [f"{len(bad)} frames without the realism pass, from {bad[0]}"] if bad else []
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "tier": "QUALITY"}


def planned_device() -> str:
    """What the film being put together here was meant to be rendered on: CI's runners have no graphics card, and everywhere else the film
    comes off a rented one. (--device says it outright.)"""
    return "CPU" if os.environ.get("GITHUB_ACTIONS") == "true" else "GPU"


def devices(frames: list[dict], planned: str | None = None) -> dict:
    """Every frame says what it was rendered on, its record agrees with itself (a GPU has a card's name, a CPU had none to use), the whole film
    comes off one device and one kind of card, and that is the one that was planned (EP.74: a card the build forgot).
    planned: "GPU", "CPU", or None when nothing was said (then only the records are held against each other)."""
    seen, silent = {}, []
    for fr in frames:
        r = fr["parts"][0].get("realism") or {}
        if r.get("device") in ("CPU", "GPU"):
            seen.setdefault((r["device"], tuple(sorted(set(r.get("cards") or ())))), []).append(fr["frame"])
        else:
            silent.append(fr["frame"])
    problems = [f"{len(silent)} frames without a device, from {silent[0]}"] if silent else []
    for (device, cards), at in seen.items():
        if device == "GPU" and not cards:
            problems.append(f"{len(at)} frames say GPU and name no graphics card, from {at[0]}")
        if device == "CPU" and cards:
            problems.append(f"{len(at)} frames had a graphics card ({', '.join(cards)}) and were rendered on the CPU, from {at[0]}")
        if planned and device != planned:
            problems.append(f"{len(at)} frames were rendered on the {device}, the plan was the {planned}, from {at[0]}")
    on = {" ".join((device, *cards)): len(at) for (device, cards), at in seen.items()}
    if len(seen) > 1:
        problems.append(f"mixed devices: {on}")
    if not frames:
        problems.append("no frames")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "planned": planned, "rendered_on": on}


def no_clipping(frames: list[dict]) -> dict:
    return base.no_clipping(frames)


SEAM = 1.3  # the seam may differ this many times as much as the film does right beside it, like held against like


def loop(frames: list[dict], n: int) -> dict:
    """The film starts over without a jump. Frame 0 is the first of a flash (hyperflash_timeline.loop_seam fails anything else), and the shared rule, which
    holds the seam against the steady steps beside it, would call each of the film's flashes a jump. So the step over the seam is held against the other
    flashes that start among the eighteen frames round it. And the pictures on either side of it are held against their twins, the ones across the seam
    at the nearest moment of a flash: with the light the same, only the camera's drift over one blink may be left, as between two such pictures on one
    side of the seam."""
    seam = tl.loop_seam()
    recs = {fr["frame"]: fr for fr in frames}
    known: dict[int, np.ndarray] = {}

    def gray(f):
        if f not in known:
            with Image.open(Path(recs[f]["_path"])) as im:
                known[f] = np.asarray(im.convert("L").resize((135, 240)), dtype=float)
        return known[f]

    def step(f, g):
        return float(np.abs(gray(g) - gray(f)).mean())

    lit = {f: tl.frame_state(f)["lit"] for f in (*range(n - 9, n), *range(9))}
    blink = tl.period("fast") * tl.FPS  # frames

    def twin(f, among):
        apart = lambda g: abs((tl.phase(g / tl.FPS, "fast") - tl.phase(f / tl.FPS, "fast") + 0.5) % 1.0 - 0.5)  # noqa: E731
        return min((g for g in among if lit[g] == lit[f]), key=apart)

    ending, start = range(n - 9, n), range(0, 9)
    beside = [(f, f + 1) for f in (*ending[:-1], *start[:-1])]
    steps = [step(*pair) for pair in beside]
    flashes = [d for (f, g), d in zip(beside, steps) if lit[g] and not lit[f]]
    jump, median = step(n - 1, 0), float(np.median(steps))
    problems = list(seam["problems"])
    if not flashes:
        problems.append("no other flash starts beside the seam to hold it against")
    elif jump > SEAM * max(flashes):
        problems.append(f"the last frame jumps to the first by {jump:.1f} grey levels (the flashes beside it start with {max(flashes):.1f} at most)")
    drift, twins = max(step(f, g) for side in (ending, start) for f in side for g in side if abs(g - f - blink) < 1 and lit[f] == lit[g]), {}
    for f, among in ((n - 1, start), (0, ending)):
        g = twin(f, among)
        twins[f"{f} and {g}"] = round(step(f, g), 2)
        if step(f, g) > SEAM * max(drift, 1.0):
            problems.append(f"frames {f} and {g}, at the same moment of a flash on either side of the seam, are {step(f, g):.1f} grey levels apart (a blink apart on one side: {drift:.1f})")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "seam_step": round(jump, 2), "flash_steps": [round(d, 2) for d in flashes], "steps_median": round(median, 2),
            "twins": twins, "a_blink_apart": round(drift, 2), "timeline": {k: v for k, v in seam.items() if k != "problems"}}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames-dir", type=Path, default=None)
    p.add_argument(
        "--patch-panels",
        type=Path,
        default=None,
        help="shards that re-render --patch-frames (the rest from --panels)",
    )
    p.add_argument("--patch-frames", default="", help="a-b: the frames the patch shards replace")
    p.add_argument(
        "--device",
        choices=("GPU", "CPU"),
        default=planned_device(),
        help="what the frames were meant to be rendered on (in GitHub Actions the CPU, else the GPU): any frame rendered on the other fails the film",
    )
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
    video = a.out / "hyperflash-film-1080x1920.mp4"
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(tl.FPS),
            "-i",
            str(frames_dir / "frame_%04d.png"),
            "-i",
            str(a.out / "mix.wav"),
            "-vf",
            f"setpts=N/({tl.FPS}*TB),{captions.ass_filter(ass)}",
            "-af",
            "apad",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-t",
            f"{seconds}",
            "-r",
            str(tl.FPS),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            video,
        ]
    )
    info = probe_video(video)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    problems = []
    delivery_size = (vs["width"], vs["height"]) == (1080, 1920)
    if vs.get("avg_frame_rate") != "24/1" or not any(s["codec_type"] == "audio" for s in info["streams"]):
        problems.append("Expected 24 fps and the narration mix")
    if not delivery_size or int(vs["nb_read_frames"]) != n:
        problems.append(
            f"video is {vs['width']}x{vs['height']} with {vs['nb_read_frames']} frames, expected {n}"
        )
    cues = [c for c in audio["cues"] if c["end"] <= seconds - 0.1]
    mids = [(c["start"] + c["end"]) / 2 for c in cues]
    cap = verify_captions_over_picture(
        video, frames_dir, [(t, caption_band(t, audio)) for t in mids], a.out, fps=tl.FPS
    )
    if widest > captions.MAX_LINE_PX:
        cap = {
            **cap,
            "status": "FAIL",
            "reason": f"a caption line is {widest:.0f} px wide with its word popped (max {captions.MAX_LINE_PX})",
        }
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
        "no_floating": part_contact.no_floating(frames),
        "captions_text": ov.caption_check(audio, ass_text),
        "devices": devices(frames, a.device),
        "scene_alignment": tl.scene_alignment(segs),
        "telemetry_matches_timeline": telemetry_matches_timeline(frames, segs),
        "visible_action": visible_action(frames, segs),
        "reveal_sting": {
            "status": "PASS" if len(sting) == 1 and sting[0]["segment"] == tl.REVEAL else "FAIL",
            "events": sting,
        },
        "voice_over_words": {
            "status": "FAIL" if levels["word_margins"]["under_6db_mean"] else "PASS",
            **levels.get("word_margins", {}),
        },
        "text_on_screen": text_on_screen(),
        "smoothness": gates.smoothness(gray_diffs(video)),
        "black_opening": verify_no_black_opening(video, (0, 1440), a.out),
        "captions_visible": cap,
        "audio_mix": audio_mix(
            {
                k: v
                for k, v in levels.items()
                if k
                in (
                    "speech_over_effects_db_min",
                    "mix_lufs",
                    "mix_true_peak_dbfs",
                    "mix_peak_dbfs",
                    "events",
                )
            }
        ),
        "loop": loop(frames, n),
        "say_show": say_show(frames),
        "quality": quality(frames),
    }
    report["preview_status"] = (
        "PASS"
        if not problems
        and all(
            v["status"] in ("PASS", "AUTO_PASS_HUMAN_REVIEW_PENDING")
            for v in report.values()
            if isinstance(v, dict) and "status" in v
        )
        else "FAIL"
    )
    if patch is not None:
        report["patched_frames"] = a.patch_frames
    for fr in frames:
        fr.pop("_path", None)
    report.update(
        problems=problems,
        delivery_size=delivery_size,
        renderer_source_sha256=shas,
        frames=n,
        seconds=round(seconds, 3),
        narration_sha256=narration_sha,
        sound=levels,
        loop_mode="the last frame runs into the first",
        format="An opened electronic flasher, its shunt, comparator, oscillator and relay, two 21 W bulbs, the dash arrow, an LED bulb in a clamp, a car at dusk, a loop into the first frame",
        segments=[{k: s[k] for k in ("label", "t0", "t1")} for s in segs],
        note="nothing uploaded; the sound mix and voice are not human-checked; a human first view UNVERIFIED",
    )
    (a.out / "hyperflash-film-report.json").write_text(json.dumps(report, indent=1, default=str))
    print(
        "HYPERFLASH_FILM_REPORT "
        + json.dumps(
            {
                k: (v["status"] if isinstance(v, dict) and "status" in v else v)
                for k, v in report.items()
                if k not in ("segments", "sound")
            },
            default=str,
        ),
        flush=True,
    )
    print(
        "HYPERFLASH_FILM_DETAIL "
        + json.dumps(
            {
                k: v
                for k, v in report.items()
                if isinstance(v, dict) and v.get("status") not in ("PASS", None)
            },
            default=str,
        ),
        flush=True,
    )
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(video),
            "-vf",
            "scale=540:960",
            "-c:v",
            "libx264",
            "-crf",
            "26",
            "-preset",
            "fast",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            a.out / "hyperflash-film-540x960-review.mp4",
        ]
    )
    if report["preview_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
