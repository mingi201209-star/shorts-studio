"""Build silent triptychs and a caption proof from the exact panel records.

python -m benchmarks.blade_fuse.fuse_review panels output
The manifest (not the pictures) names the words so a reviewer can do a blind pass.
"""

import argparse
import json
import math
from pathlib import Path

from . import fuse_say_show as sync
from . import fuse_timeline as tl


def probes():
    shots = []
    for claim in sync.CLAIMS:
        line, word, k = claim["line"], claim["word"], claim["k"]
        t = tl.word_at(line, word, k)
        seg = next(s for s in tl.segments() if s["t0"] <= t < s["t1"])
        a = math.ceil(seg["t0"] * tl.FPS)
        b = math.ceil(seg["t1"] * tl.FPS) - 1
        f = round(t * tl.FPS)
        shots.append(
            {
                "line": line,
                "word": word,
                "cut": seg["label"],
                "frames": [max(a, f - 6), f, min(b, f + 9)],
            }
        )
    return shots


WALL_FRAMES = (433, 442, 461, 585, 636, 671, 677, 686, 786, 832, 1039)
LAMP_FRAMES = tuple(range(1008, 1019))
VIBRATION_FRAMES = tuple(range(341, 353))


def frame_list():
    return sorted(
        set(range(9))
        | set(range(420, 428))
        | set(range(973, 991))
        | {193, 967, *WALL_FRAMES, *LAMP_FRAMES, *VIBRATION_FRAMES}
        | set(range(tl.frame_count() - 9, tl.frame_count()))
        | {f for s in probes() for f in s["frames"]}
        | {round((s["t0"] + s["t1"]) * tl.FPS / 2) for s in tl.segments()}
    )


def wall_colour(before, after):
    """Compare the upper cut face in raw 423/424 pixels, before the edit.

    Sample both shoulders and the centre seam independently. The four
    strips follow the slope of this shot, excluding the bright spark rays.
    Coordinates are in the half-resolution camera frame.
    """
    import numpy as np

    def means(im):
        a = np.asarray(im.convert("RGB"))
        h, w = a.shape[:2]
        if w < 270 or w * 16 != h * 9:
            raise ValueError("unexpected camera size")
        y, x = np.ogrid[:h, :w]
        x, y = (x + 0.5) * 540 / w, (y + 0.5) * 960 / h
        wall = abs(y - (291 - 0.05 * x)) < 7
        return np.array(
            [
                a[wall & (x >= left) & (x < right)].mean(axis=0)
                for left, right in [(82, 131), (164, 195), (252, 268), (380, 429)]
            ]
        )

    if before.size != after.size:
        raise ValueError("mismatched camera sizes")
    a, b = means(before), means(after)
    delta = abs(a - b).max(axis=1)
    problems = [
        f"423 to 424 upper wall strip {i} changed by {d:.1f} levels"
        for i, d in enumerate(delta)
        if d > 18
    ]
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "rgb_423": a.round(2).tolist(),
        "rgb_424": b.round(2).tolist(),
        "max_channel_delta": round(float(delta.max()), 2),
    }


def telemetry(panels):
    """Every-frame preflight, including frames between the sparse visual probes."""
    from benchmarks import hook_gate, part_contact

    from . import assemble_fuse_film as edit

    scans = [json.loads(p.read_text()) for p in panels.rglob("scan-*.json")]
    if len({s["renderer_source_sha256"] for s in scans}) != 1:
        raise ValueError("missing or mixed preflight")
    frames = sorted((fr for s in scans for fr in s["frames"]), key=lambda f: f["frame"])
    if [fr["frame"] for fr in frames] != list(range(tl.frame_count())):
        raise ValueError("missing or duplicated frames")
    segs = tl.segments()
    recs, hashes = edit._records(panels, None)
    if set(hashes.values()) != {scans[0]["renderer_source_sha256"]}:
        raise ValueError("different sources for pictures and scans")
    if sorted(recs) != frame_list():
        raise ValueError("incomplete review")
    import hashlib

    for f, (fr, path) in recs.items():
        part = fr["parts"][0]
        if (
            part["gaps"]
            or part["clips"]
            or part["sha256"] != hashlib.sha256(path.read_bytes()).hexdigest()
        ):
            raise ValueError(f"panel {f} failed geometry or integrity check")
        fr["_path"] = str(path)
    from PIL import Image

    with Image.open(recs[423][1]) as before, Image.open(recs[424][1]) as after:
        colour = wall_colour(before, after)
    probes = [v[0] for v in recs.values()]
    return {
        "wall_colour": colour,
        "loop": edit.loop(probes, len(frames)),
        "quality": edit.quality(probes),
        "frames": len(frames),
        "no_floating": part_contact.no_floating(frames),
        "no_clipping": edit.no_clipping(frames),
        "part_visible": edit.part_visible(frames, segs),
        "part_closeup": edit.part_closeup(frames, segs),
        "opening": hook_gate.opening_hook(frames, segs, tl.line_starts()[1], tl.FPS),
        "say_show": edit.measured_sync(frames),
        "telemetry": edit.telemetry_matches_timeline(frames, segs),
        "action": edit.visible_action(frames, segs),
    }


def build(panels, out):
    import hashlib
    import subprocess

    from PIL import Image

    from benchmarks.identity import captions

    from . import assemble_fuse_film as edit
    from . import fuse_overlay as ov

    out.mkdir(exist_ok=True, parents=True)
    recs, _ = edit._records(panels, None)
    cues = probes()
    (out / "cues.json").write_text(json.dumps(cues, indent=2))

    def picture(f, muted=True):
        fr, path = recs[f]
        p = fr["parts"][0]
        if p["gaps"] or p["clips"] or not p["realism"]["quality"] or not p["realism"]["hero"]:
            raise ValueError((f, p["gaps"], p["clips"], p["realism"]))
        assert hashlib.sha256(path.read_bytes()).hexdigest() == p["sha256"]
        with Image.open(path) as raw:
            image = raw.convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
        return ov.frame(image, tl.frame_state(f), p["points"], [], muted)

    for i in range(0, len(cues), 4):
        group = cues[i : i + 4]
        sheet = Image.new("RGB", (810, 480 * len(group)))
        for j, c in enumerate(group):
            for k, f in enumerate(c["frames"]):
                sheet.paste(
                    picture(f).resize((270, 480), Image.Resampling.LANCZOS), (270 * k, 480 * j)
                )
        sheet.save(out / f"silent-{i // 4 + 1:02}.png")
    # Supply the critical changes at native review resolution as well.
    # These are crops of raw Cycles frames with no marks or editorial layer.
    details = [
        ("contact", [(3, "keeps"), (4, "rubs"), (4, "touches"), (5, "short")]),
        ("heat", [(5, "takes"), (6, "heats"), (6, "melt"), (7, "gets")]),
        ("link", [(8, "melts"), (8, "gap"), (8, "breaks"), (9, "save")]),
    ]
    cue_index = {(c["line"], c["word"]): c["frames"] for c in cues}
    for label, keys in details:
        with Image.open(recs[0][1]) as first:
            w, h = first.size
        y0 = h // 10
        crop_height = 3 * h // 5
        native = Image.new("RGB", (3 * w, crop_height * len(keys)))
        for j, key in enumerate(keys):
            for k, f in enumerate(cue_index[key]):
                with Image.open(recs[f][1]) as raw:
                    native.paste(raw.crop((0, y0, w, y0 + crop_height)), (k * w, j * crop_height))
        native.save(out / f"detail-{label}.png")
    # Unlabelled sequences in reading order. Keep the marks on the neck
    # and edge sheets. Preserve the bare image for the contact sequence.
    sequences = {
        "breach": (range(420, 428), 4),
        "opening": (range(973, 991), 3),
        "edge": ([181, 187, 193, 196], 4),
        "lamp": (LAMP_FRAMES, 4),
        "vibration": (VIBRATION_FRAMES, 4),
    }
    for label, (frames, cols) in sequences.items():
        sheet = Image.new("RGB", (cols * 360, 380 * math.ceil(len(frames) / cols)))
        for i, f in enumerate(frames):
            top = 300 if label == "lamp" else 420
            crop = picture(f).crop((0, top, 1080, top + 1140))
            sheet.paste(
                crop.resize((360, 380), Image.Resampling.LANCZOS), (i % cols * 360, i // cols * 380)
            )
        sheet.save(out / f"sequence-{label}.png")
    # Keep the full camera width at native review scale to expose the
    # corners and joint, including at the change of inspection aperture.
    width, height = recs[423][0]["parts"][0]["realism"]["size"]
    crop_h = height // 3
    frames = [*range(420, 428), *WALL_FRAMES]
    sheet = Image.new("RGB", (2 * width, math.ceil(len(frames) / 2) * crop_h))
    for i, f in enumerate(frames):
        with Image.open(recs[f][1]) as raw:
            top = height // 6
            sheet.paste(raw.crop((0, top, width, top + crop_h)), (i % 2 * width, i // 2 * crop_h))
    sheet.save(out / "sequence-wall.png")
    sequences["wall"] = (frames, 2)
    (out / "sequences.json").write_text(
        json.dumps(
            {
                label: {"frames": list(frames), "columns": cols}
                for label, (frames, cols) in sequences.items()
            },
            indent=2,
        )
    )
    for line in (8, 9):
        f = cue_index[(line, "blade")][2]
        with Image.open(recs[f][1]) as raw:
            raw.save(out / f"holder-{line}.png")
    clean = Image.new("RGB", (1080, 2880))
    proof = clean.copy()
    ass = out / "captions.ass"
    ass.write_text(edit.captions_ass(tl._audio(), (tl.AUDIO_DIR / "film.ass").read_text()))
    for i, s in enumerate(tl.segments()):
        f = round((s["t0"] + s["t1"]) * tl.FPS / 2)
        loc = (270 * (i % 4), 480 * (i // 4))
        clean.paste(picture(f).resize((270, 480), Image.Resampling.LANCZOS), loc)
        timed = f"setpts=PTS+{f}/({tl.FPS}*TB),{captions.ass_filter(ass)},scale=270:480"
        data = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pixel_format",
                "rgb24",
                "-video_size",
                "1080x1920",
                "-framerate",
                str(tl.FPS),
                "-i",
                "-",
                "-vf",
                timed,
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ],
            input=picture(f, False).tobytes(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        proof.paste(Image.frombytes("RGB", (270, 480), data), loc)
    clean.save(out / "storyboard.png")
    proof.save(out / "captions.png")
    picture(0).resize((270, 480), Image.Resampling.LANCZOS).save(out / "peak.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("panels", type=Path)
    ap.add_argument("output", type=Path)
    a = ap.parse_args()
    a.output.mkdir(exist_ok=True, parents=True)
    gates = telemetry(a.panels)
    (a.output / "preflight.json").write_text(json.dumps(gates, indent=2))
    build(a.panels, a.output)
    raise SystemExit(any(r["status"] != "PASS" for r in gates.values() if isinstance(r, dict)))
