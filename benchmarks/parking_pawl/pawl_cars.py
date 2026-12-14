"""EP.65 cars (Blender): the red sedan that rolls away and the white one it hits, both the pinned CC0 sedan (scaled 0.85).

- The red car: cherry paint (as EP.60-EP.64), faceted headlamp reflectors, black grille bars and blank plates. Its body's materials
  can turn to an x-ray ghost (a value node "X-ray", sway_set._xray), and its wheels' own copies by a second value, so the brakes and
  the drivetrain show through: inside it, ghosts of the engine and the transaxle, the half shafts, and in the transaxle linked copies
  of the mechanism set's parking gear and pawl (their glow is the mechanism's). Its rear brake discs can glow (the clamp).
- The white car: a copy of the whole hierarchy (its own meshes and materials), pearl white.
- The crush: a shape key "Crush" on each body mesh that reaches into the crush zone (the red car's nose ahead of its front tyres, the
  white car's tail behind its rear tyres), made in the car's own frame: the zone folds towards its root (more at the bumper), the
  hood and the boot lid tent up, the wings fold in; nothing moves out past the contact plane, so a key value of crush / CRUSH_KEY
  puts the nose (tail) exactly crush behind where it was. At the first touch the lamps in the zone break (their material swaps).

Parts: red, red_wheel, white, white_wheel, xray (the drivetrain ghosts: not solids)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.radiator_cap import cap_set as CS
from benchmarks.trailer_sway import sway_set as SS
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

_n, _l, _m = S._n, S._l, SS._m

CHERRY = CS.CHERRY
PEARL = (0.80, 0.80, 0.78)
CRUSH_KEY = 0.30                                 # m: the crush at key value 1 (the sim's deepest is 0.20 + 0.16 shared)
CRUSH_P = 1.6                                    # the fold's profile (more at the bumper: u^p)
TENT = 0.055                                     # m: the hood's (boot lid's) tent at full key
WING_FOLD = 0.018                                # m: the wings' folds inwards at full key
BODY_MATS = ("blue", "black", "glass", "chrome", "lamp", "tail", "white")
WHEEL_MATS = ("rubber", "chrome", "steel")


def _paint(mt, colour, metallic, rough):
    ps = mt.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (*colour, 1)
    ps.inputs["Metallic"].default_value = metallic
    ps.inputs["Roughness"].default_value = rough
    ps.inputs["Coat Weight"].default_value = 1.0
    ps.inputs["Coat Roughness"].default_value = 0.03


def broken_lamp(name, tint=(0.08, 0.085, 0.09), lens=(0.6, 0.62, 0.65)):
    """A smashed lamp: its reflector dark and dented, the lens's shards left round the rim (a cracked, crazed surface)."""
    mt = R.pbr(name, tint, 0.45, 0.6)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    vo = _n(mt, "ShaderNodeTexVoronoi", Scale=90.0, feature="DISTANCE_TO_EDGE")
    _l(mt, co, vo.inputs["Vector"])
    crack = WW._ramp(mt, vo.outputs["Distance"], 0.0, 0.04)
    _l(mt, WW._mix(mt, crack, lens, tint), b.inputs["Base Color"])
    _l(mt, WW._bump(mt, crack, 0.6, 0.002), b.inputs["Normal"])
    return mt


def _meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def _is_wheel(o) -> bool:
    p = o.parent
    while p is not None:
        if p.name.startswith("Wheel node"):
            return True
        p = p.parent
    return False


def load(source) -> dict:
    """Open the car's file (first: it replaces the scene) and dress the red car."""
    C = FS.car_load(source)
    paint = bpy.data.materials.get("blue")
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    _paint(paint, CHERRY, 0.35, 0.3)
    lamp = bpy.data.materials.get("lamp")
    if lamp is not None and lamp.use_nodes:
        CS._headlamp(lamp)
    tail = bpy.data.materials.get("tail")
    if tail is not None and tail.use_nodes:
        tb = tail.node_tree.nodes.get("Principled BSDF")
        tb.inputs["Emission Color"].default_value = (1.0, 0.02, 0.01, 1)
        tb.inputs["Emission Strength"].default_value = 0.0
    black = bpy.data.materials.get("black")
    for o in _meshes(C["root"]):
        if o.name.startswith(("Grille bar", "Blank registration panel")):
            o.data.materials[0] = black
        o["part"] = "red_wheel" if _is_wheel(o) else "red"
    C["which"] = "red"
    return C


def duplicate(C, tag: str, part: str) -> dict:
    """A full copy of the car's hierarchy (objects, meshes, materials), its parts tagged part / part_wheel."""
    objs = [C["root"]] + list(C["root"].children_recursive)
    mp = {}
    for o in objs:
        n = o.copy()
        if o.data is not None:
            n.data = o.data.copy()
        n.name = f"{o.name} ({tag})"
        for c in o.users_collection:
            c.objects.link(n)
        mp[o] = n
    for o, n in mp.items():
        if o.parent in mp:
            n.parent = mp[o.parent]
            n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    mats = {}
    for n in mp.values():
        if n.type != "MESH":
            continue
        for slot in n.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in mats:
                mats[m.name] = m.copy()
                mats[m.name].name = f"{m.name} ({tag})"
            slot.material = mats[m.name]
        n["part"] = f"{part}_wheel" if _is_wheel(n) else part
    D = {"root": mp[C["root"]], "body": mp[C["body"]], "geom": dict(C["geom"]), "mats": mats, "which": part,
         "wheels": {k: {"node": mp[w["node"]], "base": w["base"].copy()} for k, w in C["wheels"].items()}}
    return D


def white(C) -> dict:
    W = duplicate(C, "white car", "white")
    _paint(W["mats"]["blue"], PEARL, 0.12, 0.24)
    return W


def xray_red(C) -> None:
    """The red car's own materials turn to ghosts by "X-ray": the body's (shared by its body meshes) and its wheels' copies."""
    wheel_copies = {}
    for o in _meshes(C["root"]):
        if not _is_wheel(o):
            continue
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in wheel_copies:
                wheel_copies[m.name] = m.copy()
                wheel_copies[m.name].name = f"{m.name} (red wheels)"
            slot.material = wheel_copies[m.name]
    C["body_mats"] = [bpy.data.materials[k] for k in BODY_MATS if bpy.data.materials.get(k)]
    C["wheel_mats"] = list(wheel_copies.values())
    for mt in C["body_mats"] + C["wheel_mats"]:
        SS._xray(mt, R.bsdf(mt))
    # the rear brake discs glow when they clamp (their own material)
    brake = None
    for o in _meshes(C["root"]):
        if o.name.startswith("Rear_brake"):
            if brake is None:
                brake = o.material_slots[0].material.copy()
                brake.name = "Rear brake disc (red)"
                bb = R.bsdf(brake)
                bb.inputs["Emission Color"].default_value = (1.0, 0.32, 0.05, 1)
                bb.inputs["Emission Strength"].default_value = 0.0
            o.material_slots[0].material = brake
    C["brake_mat"] = brake


def set_xray(C, body: float, wheels: float) -> None:
    for mt in C["body_mats"]:
        SS.set_xray(mt, body)
    for mt in C["wheel_mats"]:
        SS.set_xray(mt, wheels)
    for o in C.get("xray_parts", []):
        o.hide_render = body < 0.02


def set_brake_glow(C, f: float) -> None:
    R.bsdf(C["brake_mat"]).inputs["Emission Strength"].default_value = 9.0 * f


# ------------------------------------------------------------------------------------------------ the crush

def _hash(P: np.ndarray, seed: int) -> np.ndarray:
    """A smooth pseudo-random field (sum of a few sines) over points (n, 3): -1..1."""
    rng = np.random.default_rng(seed)
    f = np.zeros(len(P))
    for _ in range(6):
        k = rng.normal(0.0, 1.0, 3)
        k = k / np.linalg.norm(k) * rng.uniform(9.0, 26.0)
        f += np.sin(P @ k + rng.uniform(0, 2 * math.pi))
    return f / 6.0


def crush_points(P: np.ndarray, which: str) -> np.ndarray:
    """The car-frame points P (n, 3) at full crush (key value 1): the zone folds CRUSH_KEY towards its root, its top tents, its
    wings fold in; nothing past the crushed nose (tail)."""
    Q = P.copy()
    if which == "red":
        y0, y1 = g.CRUSH_ZONE_RED
        L = g.NOSE - y0
        u = (P[:, 1] - y0) / L
        sgn = 1.0
    else:
        y0, y1 = g.CRUSH_ZONE_WHITE[1], g.CRUSH_ZONE_WHITE[0]
        L = y0 - (-g.TAIL)
        u = (y0 - P[:, 1]) / L
        sgn = -1.0
    inz = u > 0.0
    u = np.clip(u, 0.0, 1.0)
    k = CRUSH_KEY / L
    Q[:, 1] = np.where(inz, y0 + sgn * L * (u - k * u ** CRUSH_P), P[:, 1])
    # the hood's (boot lid's) tent: up in the zone's middle, most on the centre line
    top = WW._smoothstep(0.62, 0.76, P[:, 2])
    span = np.clip(1.0 - (P[:, 0] / g.HALF_W) ** 2, 0.0, 1.0)
    tent = TENT * np.sin(math.pi * np.clip(u * 1.15, 0, 1)) ** 2 * span * top
    # the wings fold in (outer panels), the bumper and the lower nose sag a little; a dent field breaks the symmetry
    wing = WING_FOLD * np.sin(3.0 * math.pi * u) ** 2 * WW._smoothstep(0.55, 0.85, np.abs(P[:, 0]) / g.HALF_W)
    sag = 0.018 * u ** 2 * (1.0 - WW._smoothstep(0.45, 0.6, P[:, 2]))
    dent = _hash(P, 65 if which == "red" else 66)
    Q[:, 2] = np.where(inz, P[:, 2] + tent - sag + 0.008 * dent * u, P[:, 2])
    Q[:, 0] = np.where(inz, P[:, 0] - np.sign(P[:, 0]) * (wing + 0.006 * np.abs(dent) * u), P[:, 0])
    # (a dent can only push a point back towards the zone's root: never past the plane)
    Q[:, 1] = np.where(inz, Q[:, 1] - sgn * 0.010 * np.abs(dent) * u * (1.0 - u), Q[:, 1])
    return Q


def add_crush(C) -> list:
    """A shape key "Crush" on every body mesh that reaches into the zone (in the car's frame: the root at identity)."""
    which = C["which"]
    root = C["root"]
    saved = root.matrix_world.copy()
    root.matrix_world = Matrix.Identity(4)
    C["body"].matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    keyed = []
    for o in _meshes(root):
        if _is_wheel(o):
            continue
        n = len(o.data.vertices)
        if n == 0:
            continue
        co = np.empty(n * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3).astype(np.float64)
        mw = np.array(o.matrix_world)
        P = co @ mw[:3, :3].T + mw[:3, 3]
        y0 = g.CRUSH_ZONE_RED[0] if which == "red" else g.CRUSH_ZONE_WHITE[1]
        hit = (P[:, 1] > y0) if which == "red" else (P[:, 1] < y0)
        if not hit.any():
            continue
        Q = crush_points(P, which)
        inv = np.linalg.inv(mw)
        local = Q @ inv[:3, :3].T + inv[:3, 3]
        if o.data.shape_keys is None:
            o.shape_key_add(name="Basis", from_mix=False)
        kb = o.shape_key_add(name="Crush", from_mix=False)
        kb.data.foreach_set("co", local.astype(np.float32).ravel())
        kb.value = 0.0
        keyed.append(o)
    root.matrix_world = saved
    bpy.context.view_layer.update()
    C["crushed"] = keyed
    C["lamps_zone"] = [o for o in keyed if o.name.startswith(("Headlamp" if which == "red" else "Tail lamp"))]
    return keyed


def set_crush(C, crush: float, broken: bool) -> None:
    v = max(0.0, min(1.0, crush / CRUSH_KEY))
    for o in C["crushed"]:
        o.data.shape_keys.key_blocks["Crush"].value = v
    for o in C["lamps_zone"]:
        o.material_slots[0].material = C["broken_mat"] if broken else C["lamp_mat"]


def crush_keys(C) -> list:
    """(object, key block) pairs, for keying the crush over a frame's shutter."""
    return [(o, o.data.shape_keys.key_blocks["Crush"]) for o in C["crushed"]]


# ------------------------------------------------------------------------------------------------ the drivetrain (x-ray)

def ghost_mat(name, colour=(0.45, 0.85, 1.0), fill=0.08, edge=2.2):
    """A see-through ghost: clear, its edges glowing (facing ratio), a faint fill so its faces read."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    for nd in list(nt.nodes):
        if nd != out:
            nt.nodes.remove(nd)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    e = _m(mt, "ADD", _m(mt, "MULTIPLY", _m(mt, "POWER", lw.outputs["Facing"], 2.5), edge), fill)
    nt.links.new(e, em.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0])
    nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs["Surface"])
    return mt


def drivetrain(C, X) -> list:
    """The engine, the transaxle and the half shafts as ghosts under the red car's body node, the parking gear and pawl (linked
    copies of the mechanism set's, glowing as they do) in the transaxle at PARK_GEAR_CAR, their axis along the car's x."""
    body = C["body"]
    gm = ghost_mat("Drivetrain ghost")
    gm2 = ghost_mat("Transaxle ghost", (1.0, 0.62, 0.25), fill=0.05, edge=1.6)
    parts = []
    e = g.ENGINE
    parts.append(RG.boxes("Engine ghost", [(e["lo"], e["hi"])], gm, "xray", body, r=0.04, seg=3))
    parts.append(RG.cyls("Engine ghost covers", [((0.15, (e["lo"][1] + e["hi"][1]) / 2, e["hi"][2] + 0.03), (0, 1, 0), 0.05,
                                                   e["hi"][1] - e["lo"][1] - 0.1)], gm, "xray", body, seg=24))
    t = g.TRANSAXLE
    parts.append(RG.boxes("Transaxle ghost", [(t["lo"], t["hi"])], gm2, "xray", body, r=0.05, seg=3))
    for a, b in g.HALF_SHAFTS:
        c = tuple((a[i] + b[i]) / 2 for i in range(3))
        ln = math.dist(a, b)
        parts.append(RG.cyls("Half shaft ghost", [(c, tuple(b[i] - a[i] for i in range(3)), 0.014, ln)], gm, "xray", body, seg=16))
    # the parking gear and the pawl: linked copies (their meshes and materials shared with the mechanism set)
    node = VS.empty("Park gear in car", parent=body,
                    mb=Matrix.Translation(g.PARK_GEAR_CAR))
    for src in [X["gear"]["parts"][0], X["pawl"]["pawl"]]:
        o = src.copy()
        o.name = f"{src.name} (in car)"
        bpy.context.collection.objects.link(o)
        o.parent = node
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        o["part"] = "xray"
        parts.append(o)
    C["xray_parts"] = parts
    C["park_node"] = node
    for o in parts:
        o.visible_shadow = False
        o.hide_render = True
    return parts


def build(source, X=None) -> tuple[dict, dict]:
    """The red car (opened first: it replaces the scene) and the white car; their crush keys; the red car's x-ray."""
    Cr = load(source)
    Cw = white(Cr)
    for C, lamp_name, broken_name in ((Cr, "lamp", "Broken headlamp"), (Cw, "tail (white car)", "Broken tail lamp")):
        C["lamp_mat"] = bpy.data.materials[lamp_name]
        C["broken_mat"] = broken_lamp(broken_name, (0.10, 0.01, 0.01) if C is Cw else (0.08, 0.085, 0.09))
    add_crush(Cr)
    add_crush(Cw)
    xray_red(Cr)
    if X is not None:
        drivetrain(Cr, X)
    return Cr, Cw
