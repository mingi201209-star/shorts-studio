"""EP.51 a car clipping a tree with one corner: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (silver:
the older design; deep blue: the newer one) on EP.49's country field and road under the same afternoon sky, and a lone roadside tree.
Every state comes from the model (overlap_motion.py) at the frame's simulated time: the car's travel and yaw, its front-left corner
crushed exactly where the trunk has passed through it (plastic: the swept trunk's envelope), the front-left wheel shoved back (old) or
turned outward (new), the bonnet's corner folding. See-through shots show the two crash rails (orange) and Bumper in the driver's seat.
No text anywhere.

  blender -b -P benchmarks/small_overlap/render_overlap_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.rollover import render_rollover_3d as rr  # noqa: E402
from benchmarks.rollover.render_rollover_film import SEAT_SCALE, SEAT_X, SEAT_Z, _belt  # noqa: E402
from benchmarks.side_pole.render_pole_film import _tube, cabin  # noqa: E402
from benchmarks.small_overlap import overlap_motion as m  # noqa: E402
from benchmarks.small_overlap import overlap_timeline as tl  # noqa: E402

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = {"old": (0.42, 0.43, 0.45, 1), "new": (0.02, 0.06, 0.25, 1)}
GHOST = {"blue": 0.22, "black": 0.35, "glass": 0.15}


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_overlap_3d.py", "overlap_motion.py", "overlap_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "rollover/render_rollover_film.py", "reentry_shield/film_dress.py",
              "side_pole/render_pole_film.py", "identity/dummy.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


class CornerCrush:
    """The corner crushed where the trunk has been (the car's frame, built with its root at the origin): every vertex the trunk has
    passed through is pushed back to the trunk's rear arc at its deepest point, with a soft fall-off around the dent so the sheet metal
    bunches rather than shears; the new car's corner also folds inward."""

    def __init__(self, ob):
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        self.mesh = mesh
        n = len(mesh.vertices)
        co = np.zeros(n * 3)
        mesh.vertices.foreach_get("co", co)
        self.local0 = co.reshape(n, 3)
        mw = np.array(ob.matrix_world)
        self.m3, self.t = mw[:3, :3], mw[:3, 3]
        self.p0 = self.local0 @ self.m3.T + self.t
        self.minv = np.linalg.inv(self.m3)
        self.idx = np.where((self.p0[:, 0] < 0.1) & (self.p0[:, 1] > 0.2) & (self.p0[:, 2] < 1.3))[0]
        self.key = None

    def apply(self, path: np.ndarray, side: float, kind: str):
        key = (len(path), round(side, 4), kind)
        if key == self.key:
            return
        self.key = key
        out = self.local0.copy()
        if len(path) and len(self.idx):
            p = self.p0[self.idx].copy()
            r = m.R_TREE + 0.03
            dx = p[:, None, 0] - path[None, :, 0]                      # vertices x path samples
            inside = np.abs(dx) < r
            arc = path[None, :, 1] - np.sqrt(np.clip(r * r - dx * dx, 0.0, None))
            lim = np.where(inside, arc, np.inf).min(axis=1)
            hit = p[:, 1] > lim
            # soft fall-off beside the dent: neighbours within 0.2 m of the trunk's track pulled back part of the way
            near = np.abs(dx).min(axis=1)
            j = np.argmin(np.abs(dx), axis=1)
            deep = path[j, 1] - r
            soft = (~hit) & (near < r + 0.22) & (p[:, 1] > deep)
            w = np.clip(1.0 - (near - r) / 0.22, 0.0, 1.0) ** 2
            p[:, 1] = np.where(hit, lim - 0.02 * np.abs(np.sin(31.0 * p[:, 2] + 17.0 * p[:, 0])), p[:, 1])
            p[:, 1] = np.where(soft, p[:, 1] - w * 0.6 * (p[:, 1] - deep).clip(0.0, None), p[:, 1])
            crushed = hit | soft
            p[:, 2] = np.where(crushed, p[:, 2] + 0.03 * np.sin(23.0 * p[:, 1]) * crushed, p[:, 2])   # the bunched metal buckles
            if kind == "new" and side > 0:                              # the corner folded inward ahead of the wheel arch
                edge = -m.HW + side
                fold = (p[:, 0] < edge) & (p[:, 1] > m.NOSE - 0.9)
                p[:, 0] = np.where(fold, edge - 0.04 * (edge - p[:, 0]), p[:, 0])
            out[self.idx] = (p - self.t) @ self.minv.T
        self.mesh.vertices.foreach_set("co", out.ravel())
        self.mesh.update()


def _subdivide(ob, cuts: int):
    """More vertices in the body's front so the crush can shape it (the CC0 body is low-poly)."""
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=cuts)
    bpy.ops.object.mode_set(mode="OBJECT")


def tree():
    """A lone roadside tree: a slightly tapered trunk with deep bark (displaced, bump-mapped), root flare, a few limbs and a crown of
    leaf clumps, at the model's trunk position."""
    bark = fd._bump_mat("Bark", (0.11, 0.085, 0.065), 0.95, 9.0, 1.2)
    leaf = fd._bump_mat("Tree leaves", (0.05, 0.11, 0.03), 0.85, 14.0, 0.6)
    P = []
    bpy.ops.mesh.primitive_cylinder_add(radius=m.R_TREE, depth=4.2, vertices=40, location=(tl.OX + m.XT, tl.OY + m.YT, 2.1))
    tr = bpy.context.object
    tr.name = "Tree trunk"
    me = tr.data
    for v in me.vertices:
        z = v.co.z + 2.1
        taper = 1.0 - 0.28 * min(1.0, z / 4.2) + 0.35 * max(0.0, 0.25 - z) / 0.25            # root flare at the foot
        a = math.atan2(v.co.y, v.co.x)
        ridge = 1.0 + 0.05 * math.sin(9 * a + 3.0 * z) + 0.03 * math.sin(23 * a - 7.0 * z)
        v.co.x *= taper * ridge
        v.co.y *= taper * ridge
    tr.data.materials.append(bark)
    sub = tr.modifiers.new("Bark detail", "SUBSURF")
    sub.levels = sub.render_levels = 1
    P.append(tr)
    rng = np.random.default_rng(51)
    for k, (h, az, ln) in enumerate([(2.6, 0.4, 1.5), (3.0, 2.3, 1.3), (3.4, 4.1, 1.2), (2.2, 5.3, 1.1)]):
        a = Vector((tl.OX + m.XT, tl.OY + m.YT, h))
        b = a + Vector((math.cos(az) * ln, math.sin(az) * ln, 0.9))
        P.append(_tube(f"Tree limb {k}", a, b, 0.06, bark, None))
    for k in range(14):
        az, rad = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.3)
        loc = (tl.OX + m.XT + math.cos(az) * rad, tl.OY + m.YT + math.sin(az) * rad, rng.uniform(3.9, 5.3))
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rng.uniform(0.55, 0.85), subdivisions=3, location=loc)
        cl = bpy.context.object
        cl.name = f"Tree leaf clump {k}"
        tx = bpy.data.textures.new(f"Leaf clump {k}", "CLOUDS")
        tx.noise_scale = 0.35
        d = cl.modifiers.new("Leafy", "DISPLACE")
        d.texture, d.strength = tx, 0.45
        cl.data.materials.append(leaf)
        bpy.ops.object.shade_smooth()
        P.append(cl)
    for o in P:
        o.hide_render = False
    return P


def rails(root, geom):
    """The two crash rails and the bumper beam across their ends (orange, hardened), only for the see-through shots."""
    hard = base.material("Crash rail steel", (1.0, 0.35, 0.05), metal=0.6, rough=0.3, emission=1.5)
    beam = base.material("Bumper beam steel", (0.55, 0.6, 0.66), metal=0.85, rough=0.3)
    nose = geom["nose"]
    P = [_tube("Crash rail left", (-m.RAIL_X, 0.55, 0.45), (-m.RAIL_X, nose - 0.14, 0.45), m.RAIL_W / 2, hard, root),
         _tube("Crash rail right", (m.RAIL_X, 0.55, 0.45), (m.RAIL_X, nose - 0.14, 0.45), m.RAIL_W / 2, hard, root),
         _tube("Bumper beam", (-0.58, nose - 0.1, 0.45), (0.58, nose - 0.1, 0.45), 0.045, beam, root)]
    return P


def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in [ctx["dust"]] + [b["ob"] for b in ctx["bits"]] + list(ctx["gouges"]) + list(ctx["marks"]):
        o.hide_render = True
    root, geom = ctx["root"], ctx["geom"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ctx["paint"] = [nd for nd in bpy.data.materials["blue"].node_tree.nodes if nd.type == "MIX"]
    lower = bpy.data.objects["Coachwork lower body"]
    _subdivide(lower, 5)
    ctx["gives"] = []                                           # (no roof crush here; the lower body's vertex count has changed)
    parts = [o for o in root.children_recursive if o.type == "MESH" and not o.name.lower().startswith(("tyre", "wheel", "rim", "hub"))
             and all(o.parent != w["node"] for w in ctx["wheels"].values())]
    ctx["crush"] = [CornerCrush(o) for o in parts if any(v[1] > 1.0 and v[0] < 0.0 for v in [tuple(o.matrix_world @ Vector(b))
                                                                                              for b in o.bound_box])]
    fl = min(ctx["wheels"], key=lambda k: (ctx["wheels"][k]["base"].x, -ctx["wheels"][k]["base"].y))
    ctx["fl"] = ctx["wheels"][fl]
    ctx["tree"] = tree()
    g = bpy.data.objects.get("Grass blades")                    # a mown verge: no tall blades hiding the wheels and the dent
    if g is not None:
        g.hide_render = True
    ctx["rails"] = rails(root, geom)
    glass = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Front side glass")]
    ys = [(o.matrix_world @ Vector(v)).y for o in glass for v in o.bound_box]
    y_seat = (min(ys) + max(ys)) / 2 - 0.12
    ctx["y_seat"] = y_seat
    ctx["cabin"] = cabin(root, y_seat)
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    drv["root"].matrix_basis = Matrix.Translation((SEAT_X, y_seat, SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["belt"] = _belt(drv)
    c.show(drv["parts"], False)
    ctx["driver"] = drv
    ctx["ghost_mats"] = {}
    for name in GHOST:
        mt = bpy.data.materials.get(name)
        if mt is not None and mt.node_tree.nodes.get("Principled BSDF") is not None:
            ctx["ghost_mats"][name] = mt.node_tree.nodes.get("Principled BSDF")
    return ctx


def car_matrix(sm) -> Matrix:
    return Matrix.Translation((tl.OX + sm["x"], tl.OY + sm["y"], 0.0)) @ Matrix.Rotation(sm["psi"], 4, "Z")


def tree_path(t: float, kind: str) -> np.ndarray:
    pts = [x["tree_car"] for x in m.simulate(kind) if x["t"] <= t + 1e-9]
    return np.array(pts[::2] + [pts[-1]]) if pts else np.zeros((0, 2))


def _ghost(ctx, g: float):
    for name, bsdf in ctx["ghost_mats"].items():
        bsdf.inputs["Alpha"].default_value = 1.0 - (1.0 - GHOST[name]) * g
    for o in ctx["rails"]:
        o.hide_render = g < 0.05


def place(ctx, st) -> dict:
    t = max(0.0, st["t"])
    kind = st.get("kind", "old")
    sm = m.state(t, kind)
    for nd in ctx["paint"]:
        nd.inputs[6].default_value = PAINT[kind]
    root = ctx["root"]
    root.matrix_world = car_matrix(sm)
    path = tree_path(t, kind)
    for cc in ctx["crush"]:
        cc.apply(path, sm["side"], kind)
    back, steer = m.wheel_shove(sm["crush"], kind)
    w = ctx["fl"]
    w["node"].location = w["base"] + Vector((0.0, -back, 0.0))
    w["node"].rotation_euler = (0.0, 0.0, steer)
    cracked = sm["crush"] > m.WHEEL_C + 0.15
    for o in ctx["wind"]:
        o.material_slots[0].material = ctx["crazed"] if cracked and kind == "old" else ctx["clear"]
    g = float(st.get("ghost", 0.0))
    _ghost(ctx, g)
    seat = bool(st.get("seat"))
    for o in ctx["cabin"]:
        o.hide_render = not seat
    c.show(ctx["driver"]["parts"] + ctx["belt"], seat)
    if seat:
        dummy.pose(ctx["driver"], lean=min(0.35, sm["crush"] * 0.4), seated=True, thumbs_up=st.get("thumbs", 0.0), head_nod=0.0)
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.01 if 0.0 < t < 0.08 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    geom = ctx["geom"]
    lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
    info = {"t": round(t, 6), "kind": kind, "car_xy": (round(sm["x"], 4), round(sm["y"], 4)), "yaw_deg": round(math.degrees(sm["psi"]), 2),
            "mph": round(sm["speed"] / m.MPH, 2), "crush_m": round(sm["crush"], 4), "side_m": round(sm["side"], 4),
            "wheel_back_m": round(back, 4), "wheel_out_deg": round(math.degrees(steer), 2), "force_kn": round(sm["f_kn"], 1),
            "ghost": round(g, 4), "rails": g >= 0.05, "driver": "seated" if seat else None}
    info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["subject_box"] = info["car_box"]
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("OVERLAP_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"overlap-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
