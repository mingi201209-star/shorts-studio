"""Opening ("hook") rules from the channel's own numbers (owner's Studio, analysed 2026-11-22).

What the data says: "viewed" (the share of viewers who did not swipe away) is decided in the first second or two, and the low-level
picture statistics (motion, brightness, colour, detail, loudness of the first 1.5 s) do not explain it: EP.13 (69.2 % viewed) has
less motion than EP.15 (13.7 %). What EP.13 and Road Signs (69.9 %) do have is ONE opening shot, held through the whole first line
(EP.13: 3.26 s), that shows the whole car and the road hardware in the middle of the strange event, readable at phone size. From
EP.14 on the openings followed the competitor research's "first cut by 1.5 s" and cut away at 1.3 s, from a close-up or abstract view
to a weaker one (a distant car, an empty road).

Rules (gate):
1. The opening shot is held until the second line starts, at least 2.0 s (or until line 2 if that comes sooner), at most 3.6 s.
2. During the first second the subject (the car, or the machine) is in frame and readable: at least 85 % of its projected box inside
   the picture, or, when it fills the picture (at least 70 % of the width), at least 60 % of it inside; and never less than 30 % of
   the width. An extreme close-up (EP.19 v1: one wheel filling the frame) fails: most of the car is outside the picture.
The renderers report the subject's projected box per frame ("subject_box": [x0, x1, y0, y1] in 0..1 view coordinates).

Added 2026-12-09 (owner's Studio, EP.56): 48.2 % viewed, 51.8 % swiped away, while those who stayed watched 0:45 of 51 s (88 %, 0:17
above the channel's usual). The film held; the first second did not. EP.56 opened on a quiet held close-up with no words on screen
until the second shot's "3 JOBS" card and 0.4 s of cabin hum before the first word. Rules 3-4 (gate `first_second`):
3. A keyword/question card is on screen from frame 0 through at least the first 1.0 s (the feed shows the video, not the thumbnail).
4. The narrator's first word starts by 0.15 s: no scene-sound lead-in before the voice (effects play under it instead).
And for the script (checked by hand, docs/episode-playbook.md): the first line states the stakes or the surprise, not only a question
("Your windshield isn't bolted in - and these dots are why it stays put", not "See the black dots?")."""
from __future__ import annotations

import re


def project_box(scene, cam, matrix_world, lo, hi) -> list[float]:
    """The subject's local bounding box (lo, hi corners) projected into the camera view: [x0, x1, y0, y1] in 0..1 (Blender only)."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    pts = [matrix_world @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    uv = [world_to_camera_view(scene, cam, p) for p in pts]
    if any(p.z <= 0 for p in uv):                       # part of the subject is behind the camera: treat it as cut off
        return [-1.0, 2.0, -1.0, 2.0]
    xs, ys = [p.x for p in uv], [p.y for p in uv]
    return [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4), round(max(ys), 4)]


def silhouette_box(scene, cam, objects, over: int = 3, res: tuple = (216, 384)) -> list[float]:
    """The subject's true silhouette in the camera view, as project_box: the subject alone (everything else hidden) rendered as a
    flat mask with Cycles at one sample through an over-wide copy of the camera (sensor `over` times wider, so the parts outside the
    picture are seen too), its alpha's bounding box mapped back to the picture's 0..1 coordinates. A 3D bounding box's near corners
    project far wider than the subject when the camera is close (EP.42's station: 50 m away, 109 m wide); this does not.
    Every setting it touches is restored. Blender only."""
    import os
    import tempfile

    import bpy
    import numpy as np
    keep = set(objects)
    r, cy, vl, cd = scene.render, scene.cycles, scene.view_layers[0], cam.data
    saved = {"engine": r.engine, "film": r.film_transparent, "rx": r.resolution_x, "ry": r.resolution_y, "pct": r.resolution_percentage,
             "path": r.filepath, "fmt": r.image_settings.file_format, "mode": r.image_settings.color_mode, "samples": cy.samples,
             "den": cy.use_denoising, "ovr": vl.material_override, "sensor": cd.sensor_width, "dof": cd.dof.use_dof}
    hidden = {o.name: o.hide_render for o in scene.objects}
    flat = bpy.data.materials.get("Silhouette mask") or bpy.data.materials.new("Silhouette mask")
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        for o in scene.objects:
            if o not in keep and o.type != "CAMERA":
                o.hide_render = True
        r.engine, r.film_transparent, r.resolution_percentage = "CYCLES", True, 100
        r.resolution_x, r.resolution_y = res[0] * over, res[1] * over
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        cy.samples, cy.use_denoising, vl.material_override = 1, False, flat
        cd.sensor_width, cd.dof.use_dof = saved["sensor"] * over, False
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        w, h = img.size
        alpha = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, 3]     # rows from the bottom, as view y
        bpy.data.images.remove(img)
    finally:
        for o in scene.objects:
            if o.name in hidden:
                o.hide_render = hidden[o.name]
        r.engine, r.film_transparent, r.resolution_percentage = saved["engine"], saved["film"], saved["pct"]
        r.resolution_x, r.resolution_y, r.filepath = saved["rx"], saved["ry"], saved["path"]
        r.image_settings.file_format, r.image_settings.color_mode = saved["fmt"], saved["mode"]
        cy.samples, cy.use_denoising, vl.material_override = saved["samples"], saved["den"], saved["ovr"]
        cd.sensor_width, cd.dof.use_dof = saved["sensor"], saved["dof"]
        os.unlink(path)
    ys, xs = np.nonzero(alpha > 0.03)
    if len(xs) == 0:
        return [-1.0, 2.0, -1.0, 2.0]
    lo = (over - 1) / 2.0

    def v(px, n):
        return round((px / n * over) - lo, 4)
    return [v(xs.min(), w), v(xs.max() + 1, w), v(ys.min(), h), v(ys.max() + 1, h)]


def box_metrics(box: list[float]) -> tuple[float, float]:
    """(share of the box inside the picture, visible width as a share of the picture width)."""
    x0, x1, y0, y1 = box
    area = max(1e-9, (x1 - x0) * (y1 - y0))
    ix0, ix1, iy0, iy1 = max(0.0, x0), min(1.0, x1), max(0.0, y0), min(1.0, y1)
    inside = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0) / area
    return inside, max(0.0, ix1 - ix0)


def opening_rule(segs: list[dict], line2_start: float) -> list[str]:
    first_cut = segs[1]["t0"]
    lo = min(2.0, line2_start)
    if first_cut < lo - 1e-6 or first_cut > 3.6 + 1e-6:
        return [f"the opening shot lasts {first_cut:.2f} s (rule: hold it through the first line, {lo:.2f}-3.6 s)"]
    return []


def opening_hook(frames: list[dict], segs: list[dict], line2_start: float, fps: int, first_seconds: float = 1.0) -> dict:
    problems = opening_rule(segs, line2_start)
    worst_inside, worst_width, cut_off = 1.0, 1.0, []
    for fr in frames:
        if fr["frame"] >= first_seconds * fps:
            continue
        box = fr["parts"][0].get("subject_box")
        if box is None:
            problems.append(f"frame {fr['frame']}: no subject box in the telemetry")
            break
        inside, width = box_metrics(box)
        worst_inside, worst_width = min(worst_inside, inside), min(worst_width, width)
        if not (inside >= 0.85 or (inside >= 0.6 and width >= 0.7)):
            cut_off.append(fr["frame"])
    if cut_off:
        problems.append(f"the subject is cut off in the first second (frames {cut_off[0]}..{cut_off[-1]}; {worst_inside:.0%} of it in frame)")
    if worst_width < 0.30:
        problems.append(f"the subject is too small in the first second ({worst_width:.0%} of the width)")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "opening_shot_s": round(segs[1]["t0"], 2),
            "subject_in_frame_min": round(worst_inside, 3), "subject_width_min": round(worst_width, 3)}


FIRST_CARD_S = 1.0             # a card must cover [0, FIRST_CARD_S]
FIRST_WORD_MAX_S = 0.15        # the first word must start by then


def first_second(cards: list[dict], first_word_s: float) -> dict:
    """Rules 3-4: a card ({"t0", "t1", "text"} in film seconds) covers the first second, and the voice starts at once."""
    problems = []
    c = next((c for c in sorted(cards, key=lambda c: c["t0"]) if c["t0"] <= 1e-6), None)
    if c is None:
        problems.append("no card on screen at frame 0 (rule: a keyword or question card from the first frame)")
    elif c["t1"] < FIRST_CARD_S - 1e-6:
        problems.append(f"the opening card leaves at {c['t1']:.2f} s (rule: on screen through {FIRST_CARD_S:.1f} s)")
    if first_word_s > FIRST_WORD_MAX_S + 1e-6:
        problems.append(f"the first word starts at {first_word_s:.2f} s (rule: by {FIRST_WORD_MAX_S:.2f} s, no lead-in)")
    return {"status": "FAIL" if problems else "PASS", "problems": problems,
            "opening_card": None if c is None else c["text"], "first_word_s": round(first_word_s, 3)}


SHORT_TARGET_S = (45.0, 55.0)  # owner, 2026-12-11 ("짧은 건 실패했으니 길게 가는거 어때?" -> 50 s chain Shorts, EP.59's format)
SHORT_MAX_S = 60.0


DOMINO_MAX_S = 120.0          # owner, 2026-12-19: a "safety domino" Short (each fix brings the next danger) may run 1-2 min
PAYOFF_FROM = 0.70            # the title's key part or reason lands in the last 30 % of the narration (owner, 2026-12-19)
NAME_LINE_MAX_WORDS = 8       # "That's the hood's safety catch." stays one short sentence


def length_rule(seconds: float, extended: bool = False) -> list[str]:
    """Rule 5: a Short's narration lasts at most SHORT_MAX_S (target 45-55 s), told as one chain: problem -> fix -> new problem.
    History: on 2026-12-10 the owner asked for 30-36 s Shorts (EP.13, EP.21 and Road Signs, 30-35 s, had kept 69-73 % of the feed).
    Then EP.59 v3 (53.8 s, a problem-fix chain opened on the glowing disc) kept 68.6 % of the feed and 76 % of its length at 24 h, and
    EP.60 (32 s, frame 1 before the event) kept 57.8 % at 2 h; on 2026-12-11 the owner chose ~50 s chains. The first frame, not the
    length, decides the swipe: frame 1 is the event's peak (see opening_rule and the playbook).
    extended: the safety-domino format (owner, 2026-12-19, after a 2:46 chain video with nine steps): one fix bringing the next
    danger, step after step, up to DOMINO_MAX_S; only with the owner's go-ahead for that episode, and at least five links."""
    if extended:
        if seconds > DOMINO_MAX_S + 1e-6:
            return [f"narration {seconds:.2f} s long (domino format: at most {DOMINO_MAX_S:.0f} s)"]
        return []
    if seconds > SHORT_MAX_S + 1e-6:
        return [f"narration {seconds:.2f} s long (rule: at most {SHORT_MAX_S:.0f} s; target {SHORT_TARGET_S[0]:.0f}-"
                f"{SHORT_TARGET_S[1]:.0f} s)"]
    return []


def _sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]


def _has(text: str, phrase: str) -> bool:
    return re.search(r"\b" + re.escape(phrase.lower()) + r"\b", text.lower()) is not None


def script_rule(lines: list[str], payoff: list[str], parts: list[str], starts: list[float] | None = None,
                seconds: float | None = None) -> dict:
    """The script's two rules from EP.71 (owner, 2026-12-19, after "병아리 상자에 모서리가 있으면 안 되는 진짜 이유": a 0-7 s hook,
    a nine-step chain where each fix brings the next failure, the title's promise paid off at 2:15 of 2:46, and each step stamped
    with one line, "이게 ○○이에요").

    - payoff: the words of the title's key part or reason (any of them counts). They are first said in the last 30 % of the
      narration (from PAYOFF_FROM of its length by the line starts, or of its lines without them), not in the opening.
    - parts: each part or device the film explains is stamped once with a short naming sentence of its own: "That's the
      <part>." / "This is the <part>." / "It's called the <part>." (at most NAME_LINE_MAX_WORDS words).
    lines: the narration's lines in order; starts: each line's start in seconds; seconds: the narration's length."""
    problems = []
    first = next((i for i, ln in enumerate(lines) if any(_has(ln, w) for w in payoff)), None)
    if first is None:
        problems.append(f"the title's payoff ({' / '.join(payoff)}) is never said")
    else:
        at = (starts[first] / seconds) if starts and seconds else first / max(1, len(lines))
        if at < PAYOFF_FROM - 1e-9:
            problems.append(f"the title's payoff ({' / '.join(payoff)}) comes in line {first + 1}, at {at:.0%} of the narration "
                            f"(rule: from {PAYOFF_FROM:.0%}: build the chain first)")
    stamp = r"(?:that's|that is|this is|it's|it is|meet|say hello to)\s+(?:called\s+)?(?:the|a|an|its|their)?\s*"
    named = {}
    for i, ln in enumerate(lines):
        for snt in _sentences(ln):
            for p in parts:
                if (re.match(stamp + re.escape(p.lower()) + r"\b", snt.lower().replace("\u2019", "'"))
                        and len(snt.split()) <= NAME_LINE_MAX_WORDS):
                    named.setdefault(p, i + 1)
    for p in parts:
        if p not in named:
            problems.append(f'no short line stamps the {p} ("That\'s the {p}.", at most {NAME_LINE_MAX_WORDS} words)')
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "payoff_line": None if first is None else first + 1,
            "named_in_line": named}


PART_MIN_SIZE = 0.35          # the part's visible width or height, as a share of the picture's
PART_MIN_INSIDE = 0.70        # how much of the part must be inside the picture


def part_closeup(shots: list[dict], min_height: float = 0.0) -> dict:
    """Owner rule 2026-12-05 ("when explaining an important part, zoom in on it"): every shot whose line explains a part (a brake,
    the stability computer, a spring...) frames that part big. Each shot: {"label", "part", "boxes": [part_box per frame]}, the part's
    projected box as subject_box. Over the shot's last half (a push-in may start wider) the part is at least PART_MIN_SIZE of the
    picture's width or height and at least PART_MIN_INSIDE of it is in frame. min_height: when set, the part's box must also be at
    least that share of the picture's height on every frame (a flat plate seen edge-on is no close-up: EP.75 D1-under)."""
    problems, rows = [], []
    for s in shots:
        boxes = s["boxes"][len(s["boxes"]) // 2:]
        if not boxes:
            problems.append(f"{s['label']}: no frames with a box for the {s['part']}")
            continue
        sizes, insides, heights = [], [], []
        for b in boxes:
            inside, width = box_metrics(b)
            height = max(0.0, min(1.0, b[3]) - max(0.0, b[2]))
            sizes.append(max(width, height))
            insides.append(inside)
            heights.append(height)
        rows.append({"label": s["label"], "part": s["part"], "size_min": round(min(sizes), 3), "inside_min": round(min(insides), 3),
                     "height_min": round(min(heights), 3)})
        if min(sizes) < PART_MIN_SIZE:
            problems.append(f"{s['label']}: the {s['part']} is too small ({min(sizes):.0%} of the picture; rule {PART_MIN_SIZE:.0%})")
        if min(insides) < PART_MIN_INSIDE:
            problems.append(f"{s['label']}: the {s['part']} is cut off ({min(insides):.0%} in frame)")
        if min_height > 0 and min(heights) < min_height:
            problems.append(f"{s['label']}: the {s['part']} is a sliver ({min(heights):.0%} of the picture's height; floor {min_height:.0%})")
    return {"status": "FAIL" if problems or not shots else "PASS", "problems": problems or ([] if shots else ["no part close-ups"]),
            "shots": rows}
