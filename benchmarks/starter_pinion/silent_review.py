"""EP.83 level C handoff. Only half-size Cycles frames, wordless graphics and a video stream.

  python -m benchmarks.starter_pinion.silent_review PANELS OUT                  the full review, the only one that can be approved
  python -m benchmarks.starter_pinion.silent_review PANELS OUT --reel REQUEST   only the shots a request names (partial)
  python -m benchmarks.starter_pinion.silent_review PANELS OUT --stills REQUEST the raw frames a request names (partial)"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from benchmarks import appearance_guard, hook_gate, part_contact
from benchmarks import review_ranges as RR
from . import assemble_starter_pinion_film as film
from . import starter_pinion_car as car
from . import starter_pinion_overlay as overlay
from . import starter_pinion_say_show as say
from . import starter_pinion_timeline as tl
from . import render_starter_pinion_film as renderer
from . import review_request

SIZE = (540, 960)


def picture(raw, st, points, adjacent=None):
    if raw.size != SIZE:
        raise ValueError(f"Unexpected silent review size {raw.size}")
    scaled = {k: None if xy is None else [v * 0.5 for v in xy] for k, xy in points.items()}
    if any(scaled.get(it["on"]) is None for it in st["fx"]["draw"]):
        raise ValueError("Missing screen position for a drawn mark")
    return overlay.frame(raw.convert("RGB"), [], dict(st, card=None), scaled, adjacent)


def check_video(path, count):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(path)
    ])
    streams = json.loads(data)["streams"]
    if len(streams) != 1 or streams[0]["codec_type"] != "video":
        raise ValueError("Expected just one video stream")
    v = streams[0]
    if (v["width"], v["height"]) != SIZE or int(v["nb_read_frames"]) != count or v["avg_frame_rate"] != f"{tl.FPS}/1":
        raise ValueError("Review dimensions, frame count or rate changed")
    return {k: v[k] for k in ("width", "height", "nb_read_frames", "avg_frame_rate", "duration", "codec_name")}


def _looks(frame: dict) -> dict:
    """A frame's record for appearance_guard."""
    part = frame["parts"][0]
    return {"frame": frame["frame"], "segment": frame["segment"], "path": frame["_path"], "box": part.get("part_box"),
            "night": False}  # (every shot stands in the same sun)


def _one_a_shot(frames: list[dict]):
    """(a generator: what goes wrong in it is appearance_guard's to record, not the review's to fail on)"""
    looked_at = {f for f, _label in tl.still_frames()}
    yield from (_looks(fr) for fr in frames if fr["frame"] in looked_at)


def build(panels: Path, out: Path):
    records, hashes = film._records(panels, None)
    n, segs = tl.frame_count(), tl.segments()
    if tl.estimated() or hashes != {"film": renderer.sources_sha()} or sorted(records) != list(range(n)):
        raise ValueError("Expected the complete set of frames from this renderer and frozen recording")
    out.mkdir(parents=True, exist_ok=True)
    video = out / "ep83-silent-review.mp4"
    frames = []
    command = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "540x960",
        "-framerate", str(tl.FPS), "-i", "pipe:0", "-map", "0:v:0", "-an", "-sn", "-dn",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "3900k", "-bufsize", "4M",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for f in range(n):
            frame, path = records[f]
            part = frame["parts"][0]
            if hashlib.sha256(path.read_bytes()).hexdigest() != part["sha256"]:
                raise ValueError(f"Image hash mismatch at frame {f}")
            with Image.open(path) as raw:
                st = tl.frame_state(f, segs)
                im = picture(raw, st, part["points"], overlay.adjacent_picture(records, st))
                encoder.stdin.write(im.tobytes())
            frames.append(dict(frame, _path=str(path)))
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)
    stream = check_video(video, n)
    checks = {
        "timeline": film.telemetry_matches_timeline(frames, segs),
        "opening_hook": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
        "no_clipping": film.no_clipping(frames),
        "no_floating": part_contact.no_floating(frames),
        "part_closeup": film.part_closeup(frames, segs),
        "part_visible": film.part_visible(frames, segs),
        "visible_action": film.visible_action(frames, segs),
        "say_show": film.say_show(frames),
        "realism": film.quality(frames),
        "loop": film.loop(frames, n),
        "parts_list": film.parts_list(frames),
    }
    failed = [name for name, result in checks.items() if result["status"] != "PASS"]
    report = dict(stream=stream, audio_streams=0, cards=False, captions=False, level_c="pending",
                  renderer_source_sha256=hashes["film"], sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
                  checks=checks, failed=failed)
    (out / "ep83-review-report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(stream), {k: r["status"] for k, r in checks.items()})
    appearance_guard.write(_one_a_shot(frames), out)
    if failed:
        raise SystemExit({k: checks[k].get("problems") for k in failed})


# ---------------------------------------------------------------- partial reviews: never approved, never mixed into the film


def _rendered(panels: Path, wanted: list[int]) -> tuple[dict, str]:
    """Exactly the wanted frames, from this renderer, each picture as it was hashed when rendered."""
    records, hashes = film._records(panels, None)
    if tl.estimated() or hashes != {"film": renderer.sources_sha()}:
        raise ValueError("Expected frames from this renderer and the frozen recording")
    if sorted(records) != wanted:
        raise ValueError(f"Missing frames {sorted(set(wanted) - set(records))[:10]}, unexpected {sorted(set(records) - set(wanted))[:10]}")
    for f, (frame, path) in records.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != frame["parts"][0]["sha256"]:
            raise ValueError(f"Image hash mismatch at frame {f}")
    return records, hashes["film"]


def preflight(frames: list[dict]) -> dict:
    """The opening's and the loop's own gates, only when every frame they read is there (opening_hook passes on an empty list)."""
    n, segs, have = tl.frame_count(), tl.segments(), [fr["frame"] for fr in frames]
    lost = RR.missing_for_opening(have, tl.FPS)
    opening = (RR.not_evaluated(f"{len(lost)} of the first {tl.FPS} frames are not here") if lost
               else hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS))
    lost = RR.missing_for_loop(have, n)
    loop = RR.not_evaluated(f"{len(lost)} of the 18 frames round the seam are not here") if lost else film.loop(frames, n)
    return {"opening_hook": opening, "loop": loop}


LAMP_DROP = 0.30  # what the starter's draw takes off the near headlamp's light, at least, as the picture shows it


def lens_px(f: int, size=SIZE) -> np.ndarray:
    """Where the near headlamp's lens stands in frame f's picture: its points, in pixels."""
    st = tl.frame_state(f)
    (V, F, slots), _, mats = car.parts()["Car lamps"]
    lens = sorted({i for face, k in zip(F, slots) if mats[k] == "car lens" for i in face if V[i][0] < 0})
    m = car.body_matrix(st)
    return say.project(st["cam"], np.asarray(V, float)[lens] @ m[:3, :3].T + m[:3, 3])[0] * size[0] / 1080


def lamp_dip(frames: list[dict]) -> dict:
    """The headlamp's dip read off the pictures themselves: the light on the near lens at frame 0 and at the dip's bottom. (The numbers had said
    three quarters and the picture showed a twentieth: a lamp that burns out stays white.) Frames carry their picture as `_path`."""
    have = {fr["frame"]: fr["_path"] for fr in frames}
    low = sum(tl.DIP) // 2
    if not {0, low} <= set(have):
        return RR.not_evaluated(f"frames 0 and {low} are not both here")
    light = []
    for f in (0, low):
        with Image.open(have[f]) as raw:
            L = np.asarray(raw.convert("RGB"), float) @ (0.2126, 0.7152, 0.0722)
        x, y = lens_px(f, raw.size).T
        a, b, cx, cy = (np.ptp(x) / 2, np.ptp(y) / 2, (x.min() + x.max()) / 2, (y.min() + y.max()) / 2)
        v, u = np.mgrid[:L.shape[0], :L.shape[1]] + 0.5
        light.append(float(L[((u - cx) / a) ** 2 + ((v - cy) / b) ** 2 < 0.55].mean()))
    drop = 1.0 - light[1] / light[0]
    bad = [] if drop >= LAMP_DROP else [f"the lens goes from {light[0]:.0f} to {light[1]:.0f} of 255: {drop:.0%}, less than {LAMP_DROP:.0%}"]
    return {"status": "FAIL" if bad else "PASS", "problems": bad, "light": [round(v, 1) for v in light], "drop": round(drop, 3)}


def stills_checks(frames: list[dict]) -> dict:
    """What a list of stills can already say: the opening, the loop, the lamp's dip, and on these frames alone clipping, contact and each shot's list."""
    return {**preflight(frames), "lamp_dip": lamp_dip(frames), "no_clipping": film.no_clipping(frames), "no_floating": part_contact.no_floating(frames), "parts_list": film.parts_list(frames)}


def reel_checks(frames: list[dict]) -> dict:
    """The full review's gates on some of its frames. A gate that reads one frame at a time holds for the frames shown; a gate on
    shots is asked only about the shots shown whole; one that needs the film is not evaluated."""
    if not frames:
        raise ValueError("No frames to check")
    have, spans = {fr["frame"] for fr in frames}, review_request.shots()
    whole = [s for s in tl.segments() if have >= set(range(spans[s["label"]][0], spans[s["label"]][1] + 1)) and s["shot"].get("part")]
    labels = [s["label"] for s in whole]

    def on_shots(gate):
        return dict(gate(frames, whole), scope=labels) if whole else RR.not_evaluated("no part shot is here whole")

    def on_frames(result):
        return dict(result, scope=f"{len(frames)} of {tl.frame_count()} frames")

    needs_film = "it reads the whole film: see the full silent review"
    early = preflight(frames)
    return {
        "timeline": on_frames(film.telemetry_matches_timeline(frames, tl.segments())),
        "opening_hook": early["opening_hook"],
        "no_clipping": on_frames(film.no_clipping(frames)),
        "no_floating": on_frames(part_contact.no_floating(frames)),
        "part_closeup": on_shots(film.part_closeup),
        "part_visible": on_shots(film.part_visible),
        "visible_action": RR.not_evaluated(needs_film),
        "say_show": RR.not_evaluated(needs_film),
        "realism": on_frames(film.quality(frames)),
        "loop": early["loop"],
        "parts_list": on_frames(film.parts_list(frames)),
    }


def build_reel(panels: Path, out: Path, request: dict):
    """The requested ranges one after another, as the full review draws them. Frames across a whip cut are read, not shown."""
    plan = review_request.reel(request)
    shown = RR.frames_of(plan["ranges"])
    records, sha = _rendered(panels, sorted(shown + plan["context_frames"]))
    out.mkdir(parents=True, exist_ok=True)
    video, segs, frames = out / "ep83-review-reel.mp4", tl.segments(), []
    command = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "540x960",
        "-framerate", str(tl.FPS), "-i", "pipe:0", "-map", "0:v:0", "-an", "-sn", "-dn",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "3900k", "-bufsize", "4M",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for f in shown:
            frame, path = records[f]
            with Image.open(path) as raw:
                st = tl.frame_state(f, segs)
                im = picture(raw, st, frame["parts"][0]["points"], overlay.adjacent_picture(records, st))
            encoder.stdin.write(im.tobytes())
            frames.append(dict(frame, _path=str(path)))
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)
    stream = check_video(video, len(shown))
    checks = reel_checks(frames)
    failed = [name for name, result in checks.items() if result["status"] == "FAIL"]
    rows, at = [], 0
    for a, b in plan["ranges"]:
        rows.append({"film_frames": RR.text((a, b)), "reel_frames": RR.text((at, at + b - a))})
        at += b - a + 1
    report = dict(level_c="partial", approval_eligible=False, request=request, ranges=rows, frames=len(shown),
                  context_frames=plan["context_frames"], stream=stream, audio_streams=0, cards=False, captions=False,
                  renderer_source_sha256=sha, sha256=hashlib.sha256(video.read_bytes()).hexdigest(), checks=checks, failed=failed)
    (out / "ep83-review-reel-report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(stream), {k: r["status"] for k, r in checks.items()})
    if failed:
        raise SystemExit({k: checks[k].get("problems") for k in failed})


def build_stills(panels: Path, out: Path, request: dict):
    """The requested frames as rendered (no edit layer), a sheet of them, and the opening's and the loop's gates early. Those two
    results are for reading: they do not fail the job."""
    wanted = review_request.stills(request)
    records, sha = _rendered(panels, wanted)
    out.mkdir(parents=True, exist_ok=True)
    frames = [dict(records[f][0], _path=str(records[f][1])) for f in wanted]
    columns, w, h, bar = 6, SIZE[0] // 2, SIZE[1] // 2, 22
    sheet = Image.new("RGB", (min(columns, len(frames)) * w, -(-len(frames) // columns) * (h + bar)), (12, 12, 14))
    draw = ImageDraw.Draw(sheet)
    for i, fr in enumerate(frames):
        x, y = i % columns * w, i // columns * (h + bar)
        with Image.open(fr["_path"]) as raw:
            if raw.size != SIZE:
                raise ValueError(f"Unexpected still size {raw.size}")
            sheet.paste(raw.convert("RGB").resize((w, h), Image.LANCZOS), (x, y + bar))
        draw.text((x + 6, y + 5), f"{fr['frame']}  {fr['segment']}", fill=(240, 240, 240))
        shutil.copyfile(fr["_path"], out / Path(fr["_path"]).name)
    sheet.save(out / "ep83-review-stills-sheet.jpg", quality=88)
    checks = stills_checks(frames)
    report = dict(level_c="partial", approval_eligible=False, stills=wanted, renderer_source_sha256=sha, preflight=checks)
    (out / "ep83-review-stills-report.json").write_text(json.dumps(report, indent=2))
    appearance_guard.write(map(_looks, frames), out)
    print({k: r["status"] for k, r in checks.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panels", type=Path)
    parser.add_argument("out", type=Path)
    partial = parser.add_mutually_exclusive_group()
    partial.add_argument("--reel", type=Path, help="a reel request (JSON)")
    partial.add_argument("--stills", type=Path, help="a stills request (JSON)")
    args = parser.parse_args()
    if args.reel:
        build_reel(args.panels, args.out, json.loads(args.reel.read_text()))
    elif args.stills:
        build_stills(args.panels, args.out, json.loads(args.stills.read_text()))
    else:
        build(args.panels, args.out)
