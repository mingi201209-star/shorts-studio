"""Still check: a look at an episode's key frames that takes a minute or two, before any CI preview (owner, 2026-12-18).

The preview renders every frame (an hour and more) before anyone sees that a part pokes through another, that the subject is hidden
or out of the picture (EP.65's first preview failed only its opening, 13 % of the two cars in frame). This catches those first.

One Blender run (blender -b, Cycles CPU, no edit layer, no sound):
- builds the episode's scene with its own renderer (`build`, `place`, `clip_check`: the renderers' shape since EP.63) and timeline
  (the renderer's `tl`); a renderer whose main() adds to ctx what place() needs gives the same in `still_setup(ctx, out_dir)`;
- picks the key frames: frame 1 (the peak: index 0), the timeline's contact moments (`tl.still_frames()`: each collision and each
  part meeting another, labelled), the last frame (it loops into frame 1), and any asked for with --frames;
- renders each key frame at 270x480 from four angles: the shot's own CAMERA, FRONT (looking along +Y), SIDE (from +X) and TOP. Each
  angle in two looks: solid (the camera's real picture; clay in the other three, one colour a part) and wireframe (x-ray: every
  edge, the hidden ones too, so a part inside another shows through). A part that clips is drawn red;
- checks without rendering: clipping (the renderer's clip_check and each clip_check_<name> beside it: what its main() puts in a
  frame's clips, the no_clipping gate's test) on the key frames, on each shot's first and last frame and every --clip-every
  frames; the subject in frame over the first second (hook_gate.opening_hook); each part shot's part not hidden (part_visible's
  rule on three frames of the shot's last half); no floating part (the renderer's contact_check and each contact_check_<name>:
  benchmarks/part_contact.py, from EP.71 on) on the same frames as the clipping. All but the key frames within --scan-budget seconds: what the time leaves out is
  counted, noted beside the status, and a check that got no frame at all reads SKIP, never PASS. CI runs these in --shard
  processes of their own (--part scan) beside the renders (--part render).
Writes DIR/still-check.json and DIR/panels/*.png; benchmarks/still_sheet.py draws the sheets and says PASS or FAIL.

  blender -b --factory-startup -P benchmarks/still_check.py -- --renderer benchmarks/parking_pawl/render_pawl_film.py \\
          --source CAR.blend --out DIR [--frames 140,300-302] [--size 270x480] [--samples 8] [--clip-every 24] [--no-trees] [--no-fx]
          [--part all|render|scan] [--shard I/N] [--key-shard I/N] [--scan-budget 40]"""
from __future__ import annotations

import argparse
import colorsys
import importlib
import inspect
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks import say_show as SS  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks import hook_gate  # noqa: E402
from benchmarks import part_contact as PC  # noqa: E402

VIEWS = ("camera", "front", "side", "top")
# the orthographic views: (the way the camera looks, its rotation). FRONT looks along +Y (the picture's right is +X), SIDE from +X
# along -X (its right is +Y), TOP straight down (its right is +X, its up +Y)
ORTHO = {"front": ((0.0, 1.0, 0.0), (math.pi / 2, 0.0, 0.0)),
         "side": ((-1.0, 0.0, 0.0), (math.pi / 2, 0.0, math.pi / 2)),
         "top": ((0.0, 0.0, -1.0), (0.0, 0.0, 0.0))}
CLIP_RED = (1.0, 0.04, 0.04, 1.0)
GAP_MAGENTA = (1.0, 0.0, 1.0, 1.0)            # a part that floats or sits off its seat (part_contact)
GREY = (0.40, 0.40, 0.40, 1.0)
CLAY_BG, WIRE_BG = (0.14, 0.15, 0.17), (0.012, 0.012, 0.016)
VISIBLE_MIN, VISIBLE_FLOOR = 0.6, 0.4        # assemble_hydro_film's part_visible rule (tests/test_still_check.py keeps them equal)


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--renderer", required=True, help="the episode's renderer, e.g. benchmarks/parking_pawl/render_pawl_film.py")
    p.add_argument("--source", type=Path, default=Path("/opt/bl/car.blend"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames", default="", help="more key frames: 140,300-302")
    p.add_argument("--size", default="270x480")
    p.add_argument("--samples", type=int, default=8, help="the camera's real picture (the clay and wire looks take 4)")
    p.add_argument("--clip-every", type=int, default=24, help="the clipping scan's step (0: key frames and cuts only)")
    p.add_argument("--scan-budget", type=float, default=40.0,
                   help="seconds a scan process may spend before it leaves out the clipping frames still to check: each shot's first "
                        "and last frame first, then every --clip-every frames (the key frames, the opening and the parts' views are "
                        "always checked); 0: no limit")
    p.add_argument("--no-trees", action="store_true")
    p.add_argument("--no-fx", action="store_true")
    p.add_argument("--part", choices=("all", "render", "scan"), default="all",
                   help="render: the key frames' sheets (still-check.json); scan: the checks without rendering (still-scan.json), "
                        "which need no trees: CI runs them at once, the scan split over --shard processes")
    p.add_argument("--shard", default="0/1",
                   help="scan only: I/N checks every N-th of the clipping frames from the I-th (still-scan-I.json); shard 0 also "
                        "runs opening_hook and part_visible. still_sheet merges the shards")
    p.add_argument("--key-shard", default="0/1",
                   help="render only: I/N renders every N-th key frame from the I-th (still-check-I.json); shard 0 also runs "
                        "say_show. still_sheet merges the shards and fails a missing or repeated one")
    a = p.parse_args(argv)
    i, _, n = a.shard.partition("/")
    a.shard = (int(i), int(n or 1))
    if not 0 <= a.shard[0] < a.shard[1]:
        p.error(f"--shard {a.shard}: I must be in 0..N-1")
    i, _, n = a.key_shard.partition("/")
    a.key_shard = (int(i), int(n or 1))
    if not 0 <= a.key_shard[0] < a.key_shard[1]:
        p.error(f"--key-shard {a.key_shard}: I must be in 0..N-1")
    if a.key_shard[1] > 1 and a.part != "render":
        p.error("--key-shard splits the render part only")
    if a.shard[1] > 1 and a.part != "scan":
        p.error("--shard splits the scan part only")
    return a


def frame_list(spec: str) -> list[int]:
    out = []
    for part in filter(None, (s.strip() for s in spec.split(","))):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def load_renderer(path: str):
    rel = Path(path).resolve().relative_to(ROOT).with_suffix("")
    return importlib.import_module(".".join(rel.parts))


# ---------------------------------------------------------------- the episode's own functions

def build(R, a) -> dict:
    want = {"trees": not a.no_trees, "fx": not a.no_fx}
    params = inspect.signature(R.build).parameters
    return R.build(a.source, a.samples, **{k: v for k, v in want.items() if k in params})


def clips_of(R, ctx, st) -> list[str]:
    """What the renderer's main() puts in a frame's clips (the no_clipping gate's input): its clip_check, and each
    clip_check_<name>(ctx[, st]) beside it (EP.68 adds its brake's and its cab's)."""
    names = ["clip_check"] + sorted(n for n, v in vars(R).items() if n.startswith("clip_check_") and callable(v))
    out = []
    for name in names:
        fn = getattr(R, name)
        params = list(inspect.signature(fn).parameters)
        out += list(fn(ctx, st) if len(params) > 1 and params[1] == "st" else fn(ctx))
    return out


def contacts_of(R, ctx, st) -> list[str] | None:
    """What the renderer's main() puts in a frame's gaps (the no_floating gate's input): its contact_check and each
    contact_check_<name>(ctx[, st]) beside it; None when it has none (a renderer made before EP.71)."""
    names = sorted(n for n, v in vars(R).items() if (n == "contact_check" or n.startswith("contact_check_")) and callable(v))
    if not names:
        return None
    out = []
    for name in names:
        fn = getattr(R, name)
        params = list(inspect.signature(fn).parameters)
        out += list(fn(ctx, st) if len(params) > 1 and params[1] == "st" else fn(ctx))
    return out


def key_frames(tl, extra: list[int]) -> tuple[dict, bool]:
    n = tl.frame_count()
    keys = {0: "frame 1: the peak"}
    hook = getattr(tl, "still_frames", None)
    for f, label in (hook() if hook else []):
        if 0 <= int(f) < n:
            keys.setdefault(int(f), str(label))
    keys.setdefault(n - 1, "last frame: loops into frame 1")
    for f in extra:
        if 0 <= f < n:
            keys.setdefault(f, "asked for")
    return dict(sorted(keys.items())), hook is not None


def key_share(keys: dict, shard: tuple) -> dict:
    """Shard (I, N)'s key frames: every N-th of the whole list, picked after key_frames() has added its own (the first, the last,
    each contact), so no two shards render the same one."""
    i, n = shard
    return {f: keys[f] for f in sorted(keys)[i::n]}


def seg_frames(seg, fps: int) -> list[int]:
    return list(range(int(math.ceil(seg["t0"] * fps - 1e-9)), int(math.ceil(seg["t1"] * fps - 1e-9))))


# ---------------------------------------------------------------- what shows

def hidden_collections(sc) -> set:
    out = set()

    def walk(c, hidden):
        h = hidden or c.hide_render
        if h:
            out.add(c.name)
        for ch in c.children:
            walk(ch, h)
    walk(sc.collection, False)
    return out


def renderable(sc, objs=None) -> list:
    hid = hidden_collections(sc)
    return [o for o in (objs if objs is not None else sc.objects) if o.type == "MESH" and not o.hide_render and len(o.data.polygons)
            and not any(c.name in hid for c in o.users_collection)]


def is_part(R, o) -> bool:
    return o.get("part") not in getattr(R, "NOT_PARTS", (None,))


def subject_groups(R, ctx, st, clip_pairs, shown) -> list[list]:
    """The groups the three set views look at: the shot's subject groups and its part, each pair of parts that clips; else what
    moves; else every part shown (one group)."""
    G, keep = ctx.get("groups", {}), {o.name for o in shown}
    out = [[o for o in G.get(k, []) if o.name in keep] for k in (st.get("subject") or [])]
    part = st.get("part") or {}
    if part.get("groups") and hasattr(R, "part_meshes"):
        objs = [o for o, _m in R.part_meshes(ctx, part["groups"]) if o.name in keep]
        if objs and not any(set(objs) <= set(g) for g in out if g):
            out.append(objs)
    for pair in clip_pairs:
        out += [[o] for o in pair if o.name in keep]
    out = [g for g in out if g]
    if not out:
        movers = [x for m in ctx.get("movers", []) for x in [m, *m.children_recursive]]
        out = [[o for o in dict.fromkeys(movers) if o.name in keep and is_part(R, o)]]
    return [g for g in out if g] or [[o for o in shown if is_part(R, o)]]


def world_box(objs) -> tuple[np.ndarray, np.ndarray]:
    V = _verts(objs)
    return V.min(0), V.max(0)


def bbox(o) -> tuple[np.ndarray, np.ndarray]:
    P = np.array([tuple(o.matrix_world @ Vector(c)) for c in o.bound_box])
    return P.min(0), P.max(0)


def near(objs, lo, hi) -> list:
    return [o for o in objs if (lambda b: np.all(b[1] >= lo) and np.all(b[0] <= hi))(bbox(o))]


PALETTE = [(0.10, 0.42, 1.00), (1.00, 0.55, 0.04), (0.18, 0.86, 0.30), (0.68, 0.32, 1.00), (1.00, 0.88, 0.08),
           (0.08, 0.88, 0.90), (1.00, 0.42, 0.78), (0.62, 1.00, 0.18), (0.80, 0.58, 0.36), (0.30, 0.66, 0.62)]   # (no reds)


def colours(R, shown, subject, clip_names, gap_parts=()) -> dict:
    """A colour a part: the palette's first ones for the shot's subject (in its order), then the other parts; pale away from the
    subject, red on a part that clips, magenta on a part that floats or sits off its seat, grey on what is not a part."""
    subj = [str(o.get("part")) for o in subject if is_part(R, o)]
    rest = sorted({str(o.get("part")) for o in shown if is_part(R, o)} - set(subj))
    order = list(dict.fromkeys(subj + rest))
    hue = {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(order)}
    names = {o.name for o in subject}
    out = {}
    for o in shown:
        if o.name in clip_names:
            out[o.name] = CLIP_RED
        elif str(o.get("part")) in gap_parts or o.name in gap_parts:
            out[o.name] = GAP_MAGENTA
        elif is_part(R, o):
            c = hue[str(o.get("part"))]
            out[o.name] = (*(c if o.name in names else tuple(0.45 * x + 0.30 for x in c)), 1.0)
        else:
            out[o.name] = GREY
    return out


def _verts(objs) -> np.ndarray:
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        me = o.evaluated_get(dg).data
        n = len(me.vertices)
        if n:
            co = np.empty(3 * n, np.float64)
            me.vertices.foreach_get("co", co)
            mw = np.array(o.matrix_world)
            out.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def contact_zone(groups: list[list], pairs: list[tuple[int, int]] | None = None):
    """Where the subject's groups meet (the red nose in the pearl tail, the pawl's tooth on the gear): each group's vertices inside
    another group's box grown a little; None when no two groups come near each other. pairs: only these two by two (the pairs
    that clip; a tyre in the ground must not make the ground's whole sweep the zone, as on EP.68's first sheet)."""
    V = [_verts(g) for g in groups]
    tries = ([(i, j) for i in range(len(V)) for j in range(len(V)) if i != j] if pairs is None
             else [t for i, j in pairs for t in ((i, j), (j, i))])
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for i, j in tries:
        vi, vj = V[i], V[j]
        if not len(vi) or not len(vj):
            continue
        blo, bhi = vj.min(0), vj.max(0)
        m = 0.06 * min(np.ptp(vi, 0).max(), np.ptp(vj, 0).max()) + 0.001
        near_ = vi[np.all(vi >= blo - m, 1) & np.all(vi <= bhi + m, 1)]
        if len(near_):
            lo, hi = np.minimum(lo, near_.min(0)), np.maximum(hi, near_.max(0))
    if not np.all(np.isfinite(lo)):
        return None
    floor = 0.25 * min(np.ptp(v, 0).max() for v in V if len(v))          # (some of the parts round it, for their shape)
    c, half = 0.5 * (lo + hi), np.maximum(0.5 * (hi - lo) * 1.35, 0.5 * floor)
    return c - half, c + half


# ---------------------------------------------------------------- the looks

def _material(kind: str) -> bpy.types.Material:
    """clay: each object's colour (Object Info), brighter where the surface faces the camera; wire: its triangles' edges in that
    colour over a faint see-through fill. Emission only: no lamps, no noise."""
    m = bpy.data.materials.new(f"Still check {kind}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, info, em = N("ShaderNodeOutputMaterial"), N("ShaderNodeObjectInfo"), N("ShaderNodeEmission")
    L(info.outputs["Color"], em.inputs["Color"])
    lw = N("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    shade = N("ShaderNodeMath")
    shade.operation = "MULTIPLY_ADD"                    # 1 facing the camera, 0.35 edge on
    shade.inputs[1].default_value = -0.65
    shade.inputs[2].default_value = 1.0
    L(lw.outputs["Facing"], shade.inputs[0])
    L(shade.outputs[0], em.inputs["Strength"])
    if kind == "clay":
        L(em.outputs[0], out.inputs["Surface"])
        return m
    wf = N("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.0
    line = N("ShaderNodeEmission")
    L(info.outputs["Color"], line.inputs["Color"])
    line.inputs["Strength"].default_value = 1.4
    fill = N("ShaderNodeMixShader")                     # 12 % of the clay, the rest see-through
    fill.inputs["Fac"].default_value = 0.12
    L(N("ShaderNodeBsdfTransparent").outputs[0], fill.inputs[1])
    L(em.outputs[0], fill.inputs[2])
    mix = N("ShaderNodeMixShader")
    L(wf.outputs["Fac"], mix.inputs["Fac"])
    L(fill.outputs[0], mix.inputs[1])
    L(line.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return m


def _world(name: str, rgb) -> bpy.types.World:
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*rgb, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    return w


class Looks:
    """The clay and wire looks for a few renders: every other object hidden, the colours set, a plain world, the film's colour
    transform, compositing (the haze) and denoising off; on exit all of it as it was."""

    def __init__(self, ctx):
        self.sc, self.ctx = ctx["sc"], ctx
        self.mat = {"clay": _material("clay"), "wire": _material("wire")}
        self.world = {"clay": _world("Still check clay", CLAY_BG), "wire": _world("Still check wire", WIRE_BG)}
        cam = bpy.data.objects.new("Still check ortho", bpy.data.cameras.new("Still check ortho"))
        self.sc.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        self.ortho = cam

    def __enter__(self):
        sc, cy, vs = self.sc, self.sc.cycles, self.sc.view_settings
        self.saved = {"hide": {o.name: o.hide_render for o in sc.objects}, "colour": {o.name: tuple(o.color) for o in sc.objects},
                      "world": sc.world, "camera": sc.camera, "comp": sc.render.use_compositing,
                      "view": (vs.view_transform, vs.look, vs.exposure, vs.gamma),
                      "cycles": (cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.max_bounces, cy.transparent_max_bounces)}
        sc.render.use_compositing = False
        vs.view_transform, vs.look, vs.exposure, vs.gamma = "Standard", "None", 0.0, 1.0
        cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.max_bounces, cy.transparent_max_bounces = 4, False, False, 0, 96
        return self

    def reset(self) -> None:
        """Back to the film's own showing and world before the next frame's place() (it shows its set's objects, not those hidden
        here, and sets the world's strength)."""
        for o in self.sc.objects:
            if o.name in self.saved["hide"] and o.hide_render != self.saved["hide"][o.name]:
                o.hide_render = self.saved["hide"][o.name]
        bpy.context.view_layer.material_override = None
        self.sc.world = self.saved["world"]

    def show(self, objs, cols: dict) -> None:
        keep = {o.name for o in objs}
        for o in self.sc.objects:
            want = o.name not in keep and o.type != "CAMERA"
            if o.hide_render != want:
                o.hide_render = want
        for o in objs:
            o.color = cols.get(o.name, GREY)

    def use(self, kind: str) -> None:
        bpy.context.view_layer.material_override = self.mat[kind]
        self.sc.world = self.world[kind]

    def __exit__(self, *exc):
        sc, cy, vs, s = self.sc, self.sc.cycles, self.sc.view_settings, self.saved
        bpy.context.view_layer.material_override = None
        for o in sc.objects:
            if o.name in s["hide"] and o.hide_render != s["hide"][o.name]:
                o.hide_render = s["hide"][o.name]
            if o.name in s["colour"]:
                o.color = s["colour"][o.name]
        sc.world, sc.camera, sc.render.use_compositing = s["world"], s["camera"], s["comp"]
        vs.view_transform, vs.look, vs.exposure, vs.gamma = s["view"]
        cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.max_bounces, cy.transparent_max_bounces = s["cycles"]
        return False


def aim_ortho(cam, lo, hi, view: str, size: tuple) -> None:
    """The orthographic camera on the box lo..hi from one side, its clipping a slab round the box (nothing in front of it or behind
    it shows: a kerb or a case wall cannot hide the parts)."""
    look, eul = ORTHO[view]
    look = np.array(look)
    M = Euler(eul).to_matrix()
    right, up = np.array(M.col[0]), np.array(M.col[1])
    c, half = 0.5 * (lo + hi), 0.5 * (hi - lo)
    w, h, d = (2 * float(np.abs(v) @ half) for v in (right, up, look))
    big = max(w, h, d, 1e-3)
    pad = 0.06 * big + 0.002
    dist = 0.5 * d + pad + 0.5 * big
    cam.location = Vector(tuple(c - look * dist))
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = Euler(eul)
    cd = cam.data
    cd.sensor_fit = "AUTO"
    W, H = size
    cd.ortho_scale = 1.12 * (max(h, w * H / W) if H >= W else max(w, h * W / H))
    cd.clip_start = max(1e-4, dist - 0.5 * d - pad)
    cd.clip_end = dist + 0.5 * d + pad


def render(sc, path: Path) -> None:
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def look_panels(R, ctx, st, f: int, clips: list[str], looks: Looks, out: Path, size: tuple, gaps=None) -> dict:
    """The camera's wireframe and the three set views, solid (clay) and wire, of the frame place() has just set (inside Looks)."""
    sc = ctx["sc"]
    sc.render.use_motion_blur = False
    files = {}
    shown = renderable(sc)
    by_name = {o.name: o for o in shown}
    pairs = [[by_name[n] for n in c.split(" x ") if n in by_name] for c in clips]
    groups = subject_groups(R, ctx, st, pairs, shown)
    subject = list(dict.fromkeys(o for g in groups for o in g))
    two = [p for p in pairs if len(p) == 2]
    by_part = {}
    for o in shown:
        by_part.setdefault(str(o.get("part")), []).append(o)
    named = [PC.parts_named(g) for g in gaps or ()]
    off = [[by_part[a], by_part[b]] for a, b in (n for n in named if len(n) == 2) if a in by_part and b in by_part]
    if two:                                 # the set views go where the parts clip
        zone = contact_zone([[o] for p in two for o in p], [(2 * k, 2 * k + 1) for k in range(len(two))])
    elif off:                               # else where a part stands off its seat (the gap between them)
        zone = contact_zone([g for p in off for g in p], [(2 * k, 2 * k + 1) for k in range(len(off))])
    else:
        zone = contact_zone(groups) if len(groups) > 1 else None
    lo, hi = zone if zone is not None else world_box(subject)
    grow = 0.15 * (hi - lo) + 0.002
    around = near([o for o in shown if is_part(R, o)], lo - grow, hi + grow)
    cols = colours(R, shown, subject, {n for c in clips for n in c.split(" x ")}, {n[0] for n in named if n})
    sc.camera = ctx["cam"]
    looks.show([o for o in shown if is_part(R, o)], cols)
    looks.use("wire")
    files["camera_wire"] = out / f"{f:05d}_camera_wire.png"
    render(sc, files["camera_wire"])
    sc.camera = looks.ortho
    looks.show(around, cols)
    # one look at a time: each change of the override material makes Cycles load every object again, a camera change does not
    for kind, look in (("wire", "wire"), ("solid", "clay")):
        looks.use(look)
        for v in ("front", "side", "top"):
            aim_ortho(looks.ortho, lo, hi, v, size)
            files[f"{v}_{kind}"] = out / f"{f:05d}_{v}_{kind}.png"
            render(sc, files[f"{v}_{kind}"])
    sc.camera = ctx["cam"]
    return {"panels": {k: str(p.relative_to(out.parent)) for k, p in files.items()}, "groups": len(groups),
            "set_views_on": "where the parts clip" if two and zone is not None else "where a part stands off its seat" if off and
            zone is not None else "where the parts meet" if zone is not None
            else "the subject", "shown_in_set_views": len(around),
            "set_views_box": [[round(float(x), 4) for x in lo], [round(float(x), 4) for x in hi]]}


# ---------------------------------------------------------------- checks without rendering

def opening(tl, frames: list[dict], segs) -> dict:
    try:
        line2 = tl.line_starts()[1]
    except (AttributeError, IndexError, FileNotFoundError, KeyError) as e:
        return {"status": "SKIP", "problems": [f"no second line to time the opening by ({e})"]}
    return hook_gate.opening_hook(frames, segs, line2, tl.FPS)


def part_rule(rows: list[dict]) -> dict:
    problems = []
    for r in rows:
        if r["median"] < VISIBLE_MIN or r["min"] < VISIBLE_FLOOR:
            name = r["part"] if str(r["part"]).lower().startswith("the ") else f"the {r['part']}"
            problems.append(f"{r['label']}: {name} is {r['median']:.0%} in view (lowest {r['min']:.0%})")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "shots": rows}


def camera_picture(R, ctx, tl, segs, st, f: int, path: Path) -> tuple[dict, dict | None]:
    """place() and the camera's real picture. A scene built with benchmarks/realism (ctx["realism"]: look.upgrade in the renderer's
    build(), every renderer from EP.70 on) is pictured the film's way: motion blur from f-1/f+1 inside the shot, the drift, focus
    and rim on the hero (the renderer's hero(ctx, st), else the still check's subject group), fasteners and the renderer's
    no_blur(ctx, st) kept sharp. Returns (place()'s info for frame f, what the realism did or None)."""
    sc = ctx["sc"]
    S = ctx.get("realism")
    if S is None:
        info = R.place(ctx, st)
        sc.render.use_motion_blur = False
        render(sc, path)
        return info, None
    if hasattr(R, "still_camera_picture"):
        sc.render.use_motion_blur = S.R.motion_blur
        return R.still_camera_picture(ctx, f, segs, path)
    from benchmarks.realism import look as RL
    n = tl.frame_count()
    info = R.place(ctx, st)
    hero = list(R.hero(ctx, st)) if hasattr(R, "hero") else (subject_groups(R, ctx, st, [], renderable(sc)) or [[]])[0]
    keep = list(R.no_blur(ctx, st)) if hasattr(R, "no_blur") else []
    sc.render.use_motion_blur = S.R.motion_blur
    rec = RL.render_frame(S, lambda g: R.place(ctx, st if g == f else tl.frame_state(g, segs)), f, tl.FPS,
                          segment_of=lambda g: tl.frame_state(max(0, min(n - 1, g)), segs).get("segment"), hero=hero, path=path,
                          last=n - 1, no_blur=keep)
    return rec["place"] or info, {"hero": [o.name for o in hero], **{k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from")}}


def render_keys(R, ctx, tl, segs, keys: dict, out: Path, size: tuple) -> tuple[list[dict], dict]:
    """Each key frame's eight panels and its numbers; also each key frame's clips."""
    low = set(getattr(tl, "CAPTION_LOW", ()))
    looks = Looks(ctx)
    rows, clip_rows = {}, {}
    # pass 1, the camera's real picture: a set's frames one after another (the scene's data stays loaded between them)
    for f, label in sorted(keys.items(), key=lambda kv: (tl.frame_state(kv[0], segs)["set"] != "street", kv[0])):
        t1 = time.time()
        st = tl.frame_state(f, segs)
        info, real = camera_picture(R, ctx, tl, segs, st, f, out / f"{f:05d}_camera_solid.png")
        clips, gaps = clips_of(R, ctx, st), contacts_of(R, ctx, st)
        clip_rows[f] = {"frame": f, "segment": st.get("segment"), "clips": clips, "gaps": gaps}
        inside, width = hook_gate.box_metrics(info["subject_box"]) if info.get("subject_box") else (None, None)
        rows[f] = {"frame": f, "label": label, "segment": st.get("segment"), "set": st.get("set"), "card": st.get("card"),
                   "caption_low": st.get("segment") in low, "clips": clips, "gaps": gaps, "subject_box": info.get("subject_box"),
                   "subject_inside": None if inside is None else round(inside, 3),
                   "subject_width": None if width is None else round(width, 3), "part": info.get("part"),
                   "part_box": info.get("part_box"), "part_visible": info.get("part_visible"),
                   "panels": {"camera_solid": f"{out.name}/{f:05d}_camera_solid.png"}, "seconds": round(time.time() - t1, 1)}
        if real is not None:
            rows[f]["realism"] = real
    # pass 2, the clay and wire looks (every key frame inside one Looks: its hiding and showing costs the real picture a reload)
    with looks:
        for f in sorted(rows):
            t1 = time.time()
            st = tl.frame_state(f, segs)
            looks.reset()
            R.place(ctx, st)
            more = look_panels(R, ctx, st, f, rows[f]["clips"], looks, out, size, rows[f]["gaps"])
            rows[f]["panels"].update(more.pop("panels"))
            rows[f].update(more)
            rows[f]["seconds"] = round(rows[f]["seconds"] + time.time() - t1, 1)
            print("STILL_KEY " + json.dumps({k: rows[f][k] for k in ("frame", "label", "segment", "clips", "gaps", "part_visible",
                                                                     "seconds")}),
                  flush=True)
    return [rows[f] for f in sorted(rows)], clip_rows


def scan(R, ctx, tl, segs, keys: dict, clip_every: int, clip_rows: dict, shard: tuple = (0, 1), budget: float = 0.0) -> dict:
    """The checks without rendering: clipping on the key frames, each shot's first and last frame and every clip_every frames; the
    subject's box over the first second (opening_hook); each part shot's part in view on three frames of its last half.
    shard (I, N): only every N-th clipping frame from the I-th (a renderer's clip check can take most of a second a frame:
    EP.64's); the opening and the parts' views on shard 0 only. budget: seconds after which the frames still to check are left out
    (counted in the report): the key frames always; then the first second spread out, the part shots a frame each round, each
    shot's first and last frame, every clip_every frames. Nothing but the key frames is exempt: with the opening and the parts'
    views outside the limit, EP.68's first process took 401 s."""
    fps, n = tl.FPS, tl.frame_count()
    must = set(keys)
    cuts = {f for s in segs for f in (seg_frames(s, fps)[:1] + seg_frames(s, fps)[-1:])} - must
    extra = (set(range(0, n, clip_every)) if clip_every > 0 else set()) - must - cuts
    i, k = shard
    todo = set(sorted(must | cuts | extra)[i::k])
    first_second = set(range(min(n, fps))) if i == 0 else set()
    vis_frames = {}
    for s in segs if i == 0 else ():
        if s["shot"].get("part"):
            half = seg_frames(s, fps)
            half = half[len(half) // 2:]
            if half:
                vis_frames[s["label"]] = sorted({half[0], half[len(half) // 2], half[-1]})
    hook_rows, vis, left_out = [], {}, []
    # the key frames always; then, while the time lasts: the first second spread out (0, 16, 8, 4, 20, ...: a cut-short opening
    # still covers the whole second), each part shot's frames a round at a time, each shot's first and last frame, the rest
    first = sorted(todo & must)
    opening_order = sorted(first_second, key=lambda f: (_bit_reverse(f, len(first_second)), f))
    vis_order = [v[j] for j in range(3) for v in vis_frames.values() if j < len(v)]
    then = list(dict.fromkeys(f for f in opening_order + vis_order + sorted(todo & cuts) + sorted(todo & extra) if f not in first))
    t0 = time.time()
    for f in first + then:
        if f not in first and budget > 0 and time.time() - t0 > budget:
            left_out.append(f)
            continue
        st = tl.frame_state(f, segs)
        info = R.place(ctx, st)
        if f in todo and f not in clip_rows:
            clip_rows[f] = {"frame": f, "segment": st.get("segment"), "clips": clips_of(R, ctx, st), "gaps": contacts_of(R, ctx, st)}
        if f in first_second:
            hook_rows.append({"frame": f, "parts": [{"subject_box": info.get("subject_box")}]})
        if f in vis_frames.get(st.get("segment"), ()) and info.get("part_visible") is not None:
            vis.setdefault(st["segment"], {"part": info.get("part"), "values": []})["values"].append(info["part_visible"])
    bad = [r for r in sorted(clip_rows.values(), key=lambda r: r["frame"]) if r["clips"]]
    gone = set(left_out)
    out = {"no_clipping": {"status": "FAIL" if bad else "PASS", "frames_checked": len(clip_rows), "every": clip_every,
                           "left_out_for_time": len(gone & todo), "cuts_left_out": len(gone & cuts & todo), "budget": budget,
                           "problems": [f"frame {r['frame']} ({r['segment']}): {', '.join(r['clips'][:4])}" for r in bad[:20]]},
           PC.GATE: PC.scan_gate(clip_rows, contacts_of_any(R), len(gone & todo))}
    if i == 0:
        if hook_rows:
            hook = opening(tl, hook_rows, segs)
            if gone & first_second:
                hook["note"] = f"on {len(hook_rows)} of the first second's {len(first_second)} frames: the time limit"
        else:
            hook = {"status": "SKIP", "problems": ["the time limit ran out before the first second's frames"]}
        out["opening_hook"] = hook
        pv = part_rule([{"label": s, "part": v["part"], "median": round(float(np.median(v["values"])), 3),
                         "min": round(float(min(v["values"])), 3), "frames": vis_frames[s]} for s, v in vis.items()])
        missed = [s for s in vis_frames if s not in vis]
        if missed and not vis:
            pv = {"status": "SKIP", "problems": [f"the time limit ran out before the {len(vis_frames)} part shots"], "shots": []}
        elif missed:
            pv["note"] = f"{len(missed)} of {len(vis_frames)} part shots not reached in the time limit: {', '.join(missed)}"
        out["part_visible"] = pv
    return out


def contacts_of_any(R) -> bool:
    return any((n == "contact_check" or n.startswith("contact_check_")) and callable(v) for n, v in vars(R).items())


def _predictor(tl):
    """Use a sibling <prefix>_say_show when present, otherwise the timeline itself."""
    name = tl.__name__.removesuffix("_timeline") + "_say_show"
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name != name:
            raise
        return tl


def check_show(renderer_path, R, ctx, tl, segs):
    """Visit dense word windows in the camera process, with its scene and without the clip scan budget."""
    missing = SS.say_show_rule(renderer_path, None)
    if missing["status"] == "SKIP":
        return missing
    predictor = _predictor(tl)
    claims = getattr(predictor, "CLAIMS", None)
    if not claims:
        return {"status": "FAIL", "problems": ["missing CLAIMS"]}
    lines = getattr(predictor, "LINES", getattr(tl, "LINES", None))
    if not lines:
        return {"status": "FAIL", "problems": ["missing script LINES"]}
    frames = set()
    for c in claims:
        if c["kind"] == "exempt":
            continue
        lo, hi = SS.window(c, tl.word_at, tl.word_end)
        frames.update(range(max(0, math.ceil(lo * tl.FPS - 1e-9)),
                            min(tl.frame_count(), math.floor(hi * tl.FPS + 1e-9) + 1)))
    args = tl, lines, tl.cards(), tl.FPS
    prediction = None
    if hasattr(predictor, "show_state"):
        predicted = [predictor.show_state(f) for f in sorted(frames)]
        prediction = SS.say_show(claims, predicted, *args)
    elif hasattr(predictor, "rows"):
        prediction = SS.say_show(claims, predictor.rows(), *args)
    measured = []
    for f in sorted(frames):
        st = tl.frame_state(f, segs)
        show = R.place(ctx, st).get("show")
        if not show or any(o.get("visible") is None for o in show.get("objects", {}).values()):
            return dict(missing, note=f"frame {f} needs show and raycast visibility", prediction=prediction)
        measured.append(dict(show, frame=f, t=f / tl.FPS, segment=st["segment"]))
    if not measured:
        return missing
    result = SS.say_show(claims, measured, *args, level="B")
    result["prediction"] = prediction
    result["note"] = f"A {prediction['status'] if prediction else 'unavailable'}, B {result['status']}"
    if prediction and prediction["status"] != "PASS":
        result["status"] = "FAIL"
        result["problems"].extend("prediction: " + p for p in prediction["problems"])
    return result


def realism_report(ctx) -> dict:
    """Whether the renderer built its scene with benchmarks/realism (still_sheet's realism gate) and what it set up."""
    S = ctx.get("realism")
    if S is None:
        return {"on": False}
    rep = S.report
    rd, cy = S.sc.render, S.sc.cycles
    size = tuple(x * rd.resolution_percentage // 100 for x in (rd.resolution_x, rd.resolution_y))
    quality = RP.quality_report(S.R, cy.samples, size, cy.adaptive_threshold if cy.use_adaptive_sampling else 0)
    return {**quality, "world": rep.get("world"), "on": True, "materials_worn": sum(1 for v in rep.get("wear", {}).values() if v), "bevelled_objects": len(rep.get("bevel", {})),
            "motion_blur": S.R.motion_blur, "sharp_names": list(S.R.sharp_names), "look": S.R.look}


def _bit_reverse(k: int, n: int) -> int:
    """k's place in a van der Corput order over range(n): 0, n/2, n/4, 3n/4, ... (a prefix of it spreads over the whole range)."""
    bits = max(1, (n - 1).bit_length())
    return int(format(k, f"0{bits}b")[::-1], 2)


def main():
    a = arguments()
    t_all = time.time()
    out = a.out
    (out / "panels").mkdir(parents=True, exist_ok=True)
    R = load_renderer(a.renderer)
    tl = R.tl
    ctx = build(R, a)
    if hasattr(R, "still_setup"):          # what the renderer's own main() adds to ctx for place() (EP.68's smoke folder)
        R.still_setup(ctx, out)
    sc = ctx["sc"]
    size = tuple(int(v) for v in a.size.lower().split("x"))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = size[0], size[1], 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.cycles.samples = RP.sample_budget(ctx["realism"].R, a.samples, size) if ctx.get("realism") else a.samples
    secs = {"build": round(time.time() - t_all, 1)}
    segs = tl.segments()
    t0 = time.time()
    keys, has_hook = key_frames(tl, frame_list(a.frames))
    secs["pick"] = round(time.time() - t0, 1)
    report = {"renderer": a.renderer, "size": list(size), "fps": tl.FPS, "frame_count": tl.frame_count(), "still_frames_hook": has_hook,
              "trees": not a.no_trees, "fx": not a.no_fx, "part": a.part, "realism": realism_report(ctx)}
    if not has_hook:
        report["warnings"] = ["the timeline has no still_frames(): only frame 1 and the last frame are key frames; "
                              "add its collisions and contacts"]
    if a.key_shard[1] > 1:
        report["key_shard"], report["key_all"] = list(a.key_shard), sorted(keys)
        keys = key_share(keys, a.key_shard)
    clip_rows = {}
    if a.part != "scan":
        t0 = time.time()
        report["key_frames"], clip_rows = render_keys(R, ctx, tl, segs, keys, out / "panels", size)
        secs["key_frames"] = round(time.time() - t0, 1)
    if a.part != "render":
        t0 = time.time()
        report.update(scan(R, ctx, tl, segs, keys, a.clip_every, clip_rows, a.shard, a.scan_budget))
        report["shard"] = list(a.shard)
        secs["scan"] = round(time.time() - t0, 1)
    if a.part != "scan" and a.key_shard[0] == 0:
        t0 = time.time()
        report[SS.GATE] = check_show(a.renderer, R, ctx, tl, segs)
        secs[SS.GATE] = round(time.time() - t0, 1)
    secs["total"] = round(time.time() - t_all, 1)
    report["seconds"] = secs
    name = (f"still-check-{a.key_shard[0]}.json" if a.key_shard[1] > 1 else "still-check.json" if a.part != "scan" else "still-scan.json" if a.shard[1] == 1 else f"still-scan-{a.shard[0]}.json")
    (out / name).write_text(json.dumps(report, indent=1, default=str))
    print("STILL_DONE " + json.dumps({"part": a.part if a.shard[1] == 1 else f"{a.part} {a.shard[0]}/{a.shard[1]}", "seconds": secs,
                                      **{k: report[k]["status"] for k in ("no_clipping", PC.GATE, "opening_hook", "part_visible", SS.GATE)
                                         if k in report},
                                      **({"clip_frames": report["no_clipping"]["frames_checked"],
                                          "left_out_for_time": report["no_clipping"]["left_out_for_time"]}
                                         if "no_clipping" in report else {})}), flush=True)


if __name__ == "__main__":
    main()
