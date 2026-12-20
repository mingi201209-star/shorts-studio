"""EP.72 level C handoff. Only half-size Cycles frames, wordless graphics and a video stream."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image

from benchmarks import hook_gate, part_contact
from . import assemble_muffler_film as film
from . import muffler_overlay as overlay
from . import muffler_timeline as tl
from . import render_muffler_film as renderer

SIZE = (540, 960)


def picture(raw, st, points, adjacent=None):
    if raw.size != SIZE:
        raise ValueError(f"Unexpected silent review size {raw.size}")
    scaled = {k: None if xy is None else [v * 0.5 for v in xy] for k, xy in points.items()}
    if st["fx"]["draw"] and scaled.get("hole") is None:
        raise ValueError("Missing screen position for the hole marker")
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


def build(panels: Path, out: Path):
    records, hashes = film._records(panels, None)
    n, segs = tl.frame_count(), tl.segments()
    if tl.estimated() or hashes != {"film": renderer.sources_sha()} or sorted(records) != list(range(n)):
        raise ValueError("Expected the complete set of frames from this renderer and frozen recording")
    out.mkdir(parents=True, exist_ok=True)
    video = out / "ep72-silent-review.mp4"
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
    }
    failed = [name for name, result in checks.items() if result["status"] != "PASS"]
    report = dict(stream=stream, audio_streams=0, cards=False, captions=False, level_c="pending",
                  renderer_source_sha256=hashes["film"], sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
                  checks=checks, failed=failed)
    (out / "ep72-review-report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(stream), {k: r["status"] for k, r in checks.items()})
    if failed:
        raise SystemExit({k: checks[k].get("problems") for k in failed})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panels", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.panels, args.out)
