"""EP.69 scene (Blender): EP.59's brake corner and section (vane_set: the vented disc, the hub, the bracket, the knuckle and strut, the
wheel arch, the workshop's HDRI and lamps), with EP.69's parts on it. No text anywhere in the scene.

Sets (EP.59's places, so its lamps light them as they did):
- "corner": the red car on a lift, its left front wheel off: the disc (clean, or scored: gouged rings in both friction faces where a
  steel plate ran on them), the caliper with pads that wear (each friction block scales about its back face, glued to its backing
  plate) and the squealer tab on the inboard pad's leading end, the wheel that slides back onto the studs (line 3), the sparks.
- "cut": the disc and the caliper cut through the caliper's middle, seen from above (EP.59's B2), the pads wearing.
- "bench": a plywood bench with a new pad (half an inch of friction material) beside a steel rule in its stand, and a worn pad whose
  tab is level with what is left of its block.

Every mesh carries obj["part"]; pieces of one part may overlap (a pad's plate, shim, block and tab), different parts never do."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_squeal import squeal_geom as SG
from benchmarks.brake_vanes import vane_geom as G
from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R

CORNER, CUT, BENCH, BENCH_Z = VS.CORNER, VS.CUT, VS.BENCH, VS.BENCH_Z
DISC_TO_WORLD = VS.DISC_TO_WORLD
lathe, prism, mesh_obj, empty, cut_holes = VS.lathe, VS.prism, VS.mesh_obj, VS.empty, VS.cut_holes
BENCH_NEW = (-0.07, 0.03)        # the new pad's centre on the bench (x, y from the bench's middle)
BENCH_WORN = (0.03, 0.03)
RULE_X = BENCH_NEW[0] - 0.058    # the steel rule stands left of the new pad, its scale facing the camera (-y)


def fetch() -> None:
    VS.fetch()


# ---------------------------------------------------------------- materials

def scored_iron(name: str):
    """EP.59's friction iron (its heat glow kept) with gouged rings cut into it: deep irregular grooves where the backing plate's
    steel ran on the iron, bright where freshly cut, and a rougher, darker track between them."""
    mt = VS.friction_iron(name)
    nt = mt.node_tree
    b = R.bsdf(mt)
    tc = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexCoord")
    old_bump = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBump")
    rings = VS._n(mt, "ShaderNodeTexWave", Scale=95.0, Distortion=7.0, Detail=5.0, **{"Detail Scale": 2.0})
    rings.wave_type, rings.rings_direction = "RINGS", "Z"
    VS._l(mt, tc.outputs["Object"], rings.inputs["Vector"])
    fine = VS._n(mt, "ShaderNodeTexWave", Scale=420.0, Distortion=3.0, Detail=3.0)
    fine.wave_type, fine.rings_direction = "RINGS", "Z"
    VS._l(mt, tc.outputs["Object"], fine.inputs["Vector"])
    g1 = VS._n(mt, "ShaderNodeMapRange")
    g1.inputs["From Min"].default_value, g1.inputs["From Max"].default_value = 0.55, 0.9
    VS._l(mt, rings.outputs["Fac"], g1.inputs["Value"])
    g2 = VS._n(mt, "ShaderNodeMapRange")
    g2.inputs["From Min"].default_value, g2.inputs["From Max"].default_value = 0.6, 0.95
    g2.inputs["To Max"].default_value = 0.6
    VS._l(mt, fine.outputs["Fac"], g2.inputs["Value"])
    gr = VS._n(mt, "ShaderNodeMath")
    gr.operation = "MAXIMUM"
    VS._l(mt, g1.outputs["Result"], gr.inputs[0])
    VS._l(mt, g2.outputs["Result"], gr.inputs[1])
    rad, _ = VS._radius(mt)
    track = VS._band(mt, rad, G.PAD_R0 + 0.001, G.PAD_R1 - 0.001, 0.0015)
    gt = VS._n(mt, "ShaderNodeMath")
    gt.operation = "MULTIPLY"
    VS._l(mt, gr.outputs[0], gt.inputs[0])
    VS._l(mt, track, gt.inputs[1])
    inv = VS._n(mt, "ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    VS._l(mt, gt.outputs[0], inv.inputs[1])
    bp = VS._n(mt, "ShaderNodeBump", Strength=0.9, Distance=0.0006)
    VS._l(mt, inv.outputs[0], bp.inputs["Height"])
    VS._l(mt, old_bump.outputs["Normal"], bp.inputs["Normal"])
    VS._l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    base_link = next(lk for lk in nt.links if lk.to_node == b and lk.to_socket.name == "Base Color")
    src = base_link.from_socket
    mix = VS._n(mt, "ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = (0.62, 0.61, 0.60, 1)                # the freshly cut steel-bright iron in the grooves
    VS._l(mt, gt.outputs[0], mix.inputs[0])
    VS._l(mt, src, mix.inputs[6])
    VS._l(mt, mix.outputs[2], b.inputs["Base Color"])
    return mt


def tab_steel(name: str):
    """The tab: zinc-plated spring steel; "Tab glow" (0..1, set per frame) turns it a glowing safety orange where the film points at
    it (moderate emission with a deep orange, so the tone curve keeps it orange, not peach)."""
    mt = R.pbr(name, (0.52, 0.53, 0.55), 0.3, 1.0)
    R.micro(mt, scale=1800.0, bump=0.03, rough_var=0.25, smudge=0.3)
    b = R.bsdf(mt)
    gv = VS._n(mt, "ShaderNodeValue")
    gv.name = gv.label = "Tab glow"
    gv.outputs[0].default_value = 0.0
    base = next(lk.from_socket for lk in mt.node_tree.links if lk.to_node == b and lk.to_socket.name == "Base Color") \
        if any(lk.to_node == b and lk.to_socket.name == "Base Color" for lk in mt.node_tree.links) else None
    mix = VS._n(mt, "ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.52, 0.53, 0.55, 1)
    mix.inputs[7].default_value = (0.95, 0.22, 0.01, 1)
    if base is not None:
        VS._l(mt, base, mix.inputs[6])
    VS._l(mt, gv.outputs[0], mix.inputs[0])
    VS._l(mt, mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (1.0, 0.26, 0.0, 1)
    em = VS._n(mt, "ShaderNodeMath")
    em.operation = "MULTIPLY"
    em.inputs[1].default_value = 1.1
    VS._l(mt, gv.outputs[0], em.inputs[0])
    VS._l(mt, em.outputs[0], b.inputs["Emission Strength"])
    me = VS._n(mt, "ShaderNodeMath")
    me.operation = "MULTIPLY_ADD"
    me.inputs[1].default_value = -0.9
    me.inputs[2].default_value = 1.0
    VS._l(mt, gv.outputs[0], me.inputs[0])
    VS._l(mt, me.outputs[0], b.inputs["Metallic"])
    return mt


def materials() -> dict:
    M = VS.materials()
    M["car"] = R.car_paint("Car paint red", (0.30, 0.012, 0.010))       # the red car (plan: frame 1's corner)
    M["friction_scored"] = scored_iron("Disc friction face (scored)")
    M["tab"] = tab_steel("Squealer tab")
    M["spark"] = VS.emitter("Spark", (1.0, 0.5, 0.1), 28.0, attr="spark_col")
    M["tyre"] = R.pbr("Tyre rubber", (0.018, 0.018, 0.019), 0.82, 0.0, sheen_weight=0.15)
    R.micro(M["tyre"], scale=900.0, bump=0.25, rough_var=0.1, smudge=0.4)
    M["rim"] = R.pbr("Alloy wheel paint", (0.55, 0.56, 0.58), 0.22, 0.85, coat_weight=0.6, coat_roughness=0.08)
    R.micro(M["rim"], scale=1400.0, bump=0.02, rough_var=0.2, smudge=0.3)
    M["rule"] = R.pbr("Steel rule", (0.66, 0.66, 0.68), 0.18, 1.0)
    R.micro(M["rule"], scale=2600.0, bump=0.01, rough_var=0.3, smudge=0.4)
    M["rule_mark"] = R.pbr("Steel rule marks", (0.02, 0.02, 0.022), 0.6, 0.0)
    M["stand"] = VS.painted_casting("Rule stand paint", (0.02, 0.022, 0.025), 0.45, 0.2)
    return M


# ---------------------------------------------------------------- the pad: plate, shim, friction block (scalable), tab

def pad(name, M, parent, z_back: float, sign: int, t_block: float, part: str, half: bool = False, tab: bool = False) -> dict:
    """One brake pad in its parent's frame (the disc frame's angles and radii), its backing plate's back face at z_back, its block
    toward `sign` (+1: +z). The friction block hangs on an empty at its back face (the plate's front), so scaling that empty's z
    wears it down from its face while it stays glued to the plate; the tab hangs on an empty at the same face (its finger scales
    the same way once it is ground). Returns {"objs": [...], "block": empty, "tab": empty or None, "plate_front": z}."""
    s = 1 if sign > 0 else -1
    objs = []
    zf = z_back + s * G.BP_T
    a0, a1 = (G.PHI_C - G.BP_A, G.PHI_C) if half else (G.PHI_C - G.BP_A, G.PHI_C + G.BP_A)
    lo, hi = min(z_back, zf), max(z_back, zf)
    bp = [(G.BP_R0, lo), (G.BP_R1, lo), (G.BP_R1, hi), (G.BP_R0, hi)]
    objs.append(lathe(f"{name} backing", bp, [M["pad_bp"], M["cut_steel"]], None, 96, a0, a1, cap_mat=1 if half else 0, parent=parent,
                      part=part))
    sz = (z_back - s * 0.00002, z_back + s * 0.0006)                      # the anti-squeal shim: in the plate's back, 20 um proud of it
    shim = [(G.BP_R0 + 0.006, min(sz)), (G.BP_R1 - 0.004, min(sz)), (G.BP_R1 - 0.004, max(sz)), (G.BP_R0 + 0.006, max(sz))]
    sa = (G.PHI_C - G.PAD_A + 0.02, G.PHI_C) if half else (G.PHI_C - G.PAD_A + 0.02, G.PHI_C + G.PAD_A - 0.02)
    objs.append(lathe(f"{name} shim", shim, [M["shim"], M["cut_steel"]], None, 96, *sa, cap_mat=1 if half else 0, parent=parent, part=part))
    be = empty(f"{name} block root", parent=parent, mb=Matrix.Translation((0.0, 0.0, zf)))
    c = 0.0012
    tz = s * t_block
    z0, z1 = min(0.0, tz), max(0.0, tz)
    fm = [(G.PAD_R0, z0 + c * (s < 0)), (G.PAD_R0 + c * (s < 0), z0), (G.PAD_R1 - c * (s < 0), z0), (G.PAD_R1, z0 + c * (s < 0)),
          (G.PAD_R1, z1 - c * (s > 0)), (G.PAD_R1 - c * (s > 0), z1), (G.PAD_R0 + c * (s > 0), z1), (G.PAD_R0, z1 - c * (s > 0))]
    fm = list(dict.fromkeys(fm))
    blocks = [(G.PHI_C - G.PAD_A, G.PHI_C - G.PAD_SLOT), (G.PHI_C + G.PAD_SLOT, G.PHI_C + G.PAD_A)]
    for j, (b0, b1) in enumerate(blocks):
        if half and b0 >= G.PHI_C:
            continue
        b1 = min(b1, G.PHI_C) if half else b1
        objs.append(lathe(f"{name} block {j}", fm, [M["pad_fm"], M["cut_pad"]], None, 96, b0, b1,
                          cap_mat=1 if (half and b1 >= G.PHI_C - 1e-9) else 0, parent=be, part=part))
    te = None
    if tab:
        te = empty(f"{name} tab root", parent=parent, mb=Matrix.Translation((0.0, 0.0, zf)))
        prof = [(r, s * dz) for r, dz in tab_profile_rel()]
        if s < 0:
            prof = prof[::-1]
        objs.append(lathe(f"{name} tab", prof, [M["tab"], M["cut_steel"]], None, 24, SG.TAB_A - SG.TAB_HALF, SG.TAB_A + SG.TAB_HALF,
                          parent=te, part=part, sharp=50.0))
    return {"objs": objs, "block": be, "tab": te, "plate_front": zf, "sign": s}


def tab_profile_rel() -> list[tuple[float, float]]:
    """squeal_geom.tab_profile with z measured from the plate's front face (toward the disc +)."""
    zf = SG.plate_front_z()
    return [(r, z - zf) for r, z in SG.tab_profile()]


def set_wear(P: dict, t_block: float, t_new: float, tab_h: float | None = None) -> None:
    """Wear a pad built with a t_new block down to t_block (the block's empty scaled about the plate's face); the tab ground to tab_h."""
    k = max(0.0, t_block) / t_new
    P["block"].scale = (1.0, 1.0, max(1e-4, k))
    for o in P["block"].children:
        o.hide_render = o.hide_render or k < 0.02
    if P["tab"] is not None and tab_h is not None:
        P["tab"].scale = (1.0, 1.0, max(0.05, tab_h / SG.TAB_H))


# ---------------------------------------------------------------- the caliper (EP.59's, with EP.69's pads)

def caliper(name, M, paint, parents, half=False) -> dict:
    """vane_set.caliper's body and piston, the pads from pad() (the inboard one with its tab)."""
    objs = VS.caliper(name, G.FRONT, M, paint, parents, half=half)
    for k in ("pad_in", "pad_out"):
        for o in objs[k]:
            bpy.data.objects.remove(o)
        objs[k] = []
    pz = G.pad_z(G.FRONT, G.GAP_REL)
    pads = {"in": pad(f"{name} pad in", M, parents["pad_in"], pz["in_bp"][0], +1, SG.PAD_T, "pad_in", half=half, tab=True),
            "out": pad(f"{name} pad out", M, parents["pad_out"], pz["out_bp"][1], -1, SG.PAD_T, "pad_out", half=half)}
    objs["pad_in"] = pads["in"]["objs"]
    objs["pad_out"] = pads["out"]["objs"]
    return {"objs": objs, "pads": pads, "parents": parents}


def place_caliper(cal: dict, t_block: float, squeeze: float) -> dict:
    st = SG.state(t_block, squeeze)
    for key in ("body", "piston", "pad_in", "pad_out"):
        cal["parents"][key].location = (0.0, 0.0, st[key])
    for side in ("in", "out"):
        P = cal["pads"][side]
        for o in P["block"].children:
            o.hide_render = False
        set_wear(P, st["t"], SG.PAD_T, st["tab_h"] if side == "in" else None)
        if P["tab"] is not None:                                     # the finger ground off with the block: only its strip is left,
            for o in P["tab"].children:                              # drawn hidden (it lies on the plate's face, under the disc)
                o.hide_render = o.hide_render or st["tab_h"] < 3e-4
    return st


# ---------------------------------------------------------------- the wheel

def wheel(name, M, parent) -> list:
    """An alloy wheel and its tyre in the disc frame (z outboard): the mounting face on the hat with the five stud holes and the
    centre bore round the hub's pilot, five spokes outboard of the caliper, the barrel outside the caliper's reach, the tyre."""
    W = SG.WHEEL
    objs = []
    tyre = [(W["tyre_in"], W["z0"] + 0.004), (0.245, W["z0"] - 0.002), (0.290, W["z0"] + 0.004), (0.312, W["z0"] + 0.022),
            (W["tyre_r"], W["z0"] + 0.06), (W["tyre_r"], W["z1"] - 0.06), (0.312, W["z1"] - 0.022), (0.290, W["z1"] - 0.004),
            (0.245, W["z1"] + 0.002), (W["tyre_in"], W["z1"] - 0.004), (W["tyre_in"] - 0.004, W["z1"] - 0.010),
            (W["tyre_in"] - 0.004, W["z0"] + 0.010)]
    objs.append(lathe(f"{name} tyre", tyre, [M["tyre"]], parent=parent, part="wheel", n=160, sharp=60.0))
    r0, t = W["barrel_r"], W["barrel_t"]
    barrel = [(r0, W["z0"]), (r0 + 0.016, W["z0"]), (r0 + 0.016, W["z0"] + 0.007), (r0 + t, W["z0"] + 0.012), (r0 + t, W["z1"] - 0.012),
              (r0 + 0.016, W["z1"] - 0.007), (r0 + 0.016, W["z1"]), (r0 + 0.004, W["z1"] + 0.004), (r0, W["z1"] - 0.004)]
    objs.append(lathe(f"{name} barrel", barrel, [M["rim"]], parent=parent, part="wheel", n=160))
    face = [(W["bore"], W["face_z0"]), (W["pad_r"], W["face_z0"]), (W["pad_r"] + 0.004, W["face_z1"] + 0.003),
            (W["bore"] + 0.004, W["face_z1"] + 0.003), (W["bore"], W["face_z1"])]
    f = lathe(f"{name} face", face, [M["rim"]], parent=parent, part="wheel", n=128)
    cut_holes(f, [(G.PCD * math.cos(VS.stud_angle(k)), G.PCD * math.sin(VS.stud_angle(k)), W["hole"], W["face_z0"] - 0.002,
                   W["face_z1"] + 0.006) for k in range(G.STUDS)], M["rim"])
    objs.append(f)
    for k in range(5):
        a = 2 * math.pi * k / 5
        rs = np.linspace(0.064, r0 + 0.004, 12)
        w = np.linspace(0.034, 0.024, 12) / 2
        ca, sa = math.cos(a), math.sin(a)
        left = [(r * ca - ww * sa, r * sa + ww * ca) for r, ww in zip(rs, w)]
        right = [(r * ca + ww * sa, r * sa - ww * ca) for r, ww in zip(rs, w)]
        objs.append(prism(f"{name} spoke {k}", right + left[::-1], W["spoke_z0"], W["spoke_z1"], [M["rim"]], parent=parent,
                          part="wheel"))
    return objs


# ---------------------------------------------------------------- sparks

def spark_mesh(o, pts: np.ndarray, cols: np.ndarray, radius: float = 0.0007) -> None:
    """Replace o's mesh with a thin tapering tube along each spark's streak (pts (m, k, 3)), coloured per spark ("spark_col")."""
    me = o.data
    me.clear_geometry()
    if len(pts) == 0:
        me.update()
        return
    m, k, _ = pts.shape
    sides = 4
    d = pts[:, -1] - pts[:, 0]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    up = np.where(np.abs(d[:, 2:3]) < 0.9, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]]))
    u = np.cross(d, up)
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12
    v = np.cross(d, u)
    taper = np.linspace(0.25, 1.0, k)
    ang = 2 * np.pi * np.arange(sides) / sides
    V = (pts[:, :, None, :] + radius * taper[None, :, None, None]
         * (np.cos(ang)[None, None, :, None] * u[:, None, None, :] + np.sin(ang)[None, None, :, None] * v[:, None, None, :]))
    V = V.reshape(-1, 3)
    base = (np.arange(m) * k * sides)[:, None, None]
    i = np.arange(k - 1)[None, :, None] * sides
    j = np.arange(sides)[None, None, :]
    a = base + i + j
    b = base + i + (j + 1) % sides
    F = np.stack([a, b, b + sides, a + sides], -1).reshape(-1, 4)
    me.from_pydata(V.tolist(), [], F.tolist())
    attr = me.color_attributes.new("spark_col", "FLOAT_COLOR", "POINT")
    C = np.repeat(cols, k * sides, axis=0)
    attr.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    me.update()


# ---------------------------------------------------------------- the sets

def corner(M) -> dict:
    root = empty("Corner", mb=Matrix.Translation(CORNER) @ DISC_TO_WORLD)
    spin = empty("Corner spin", parent=root)
    discs = {"clean": VS.disc("Corner disc", G.FRONT, M, spin),
             "scored": VS.disc("Corner scored disc", G.FRONT, M, spin, friction=M["friction_scored"])}
    hubs = VS.hub("Corner hub", G.FRONT, M, spin)
    par = {k: empty(f"Corner caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    cal = caliper("Caliper", M, M["caliper"], par)
    brk = VS.bracket("Bracket", G.FRONT, M, root)
    kn = VS.knuckle("Knuckle", G.FRONT, M, root)
    body = VS.arch("Arch", M, root)
    wroot = empty("Corner wheel", parent=spin)
    wh = wheel("Wheel", M, wroot)
    world_axed = empty("Corner sparks frame", mb=Matrix.Translation(CORNER))
    sp = mesh_obj("Corner sparks", [], [], [M["spark"]], parent=world_axed, part="fx", smooth=False)
    return {"root": root, "spin": spin, "discs": discs, "hub": hubs, "caliper": cal, "bracket": brk, "knuckle": kn, "body": body,
            "wheel_root": wroot, "wheel": wh, "sparks": sp}


def cut(M) -> dict:
    """EP.59's squeeze in section (vane_set.cut's "section"): the disc and the caliper cut through the caliper's middle (y = 0 of the
    disc frame, the half on y >= 0 kept), the vanes re-cut each frame as the disc turns; the pads from pad(half=True)."""
    d = G.FRONT
    root = empty("Cut", mb=Matrix.Translation(CUT) @ DISC_TO_WORLD)
    sec = empty("Cut section", parent=root)
    mats = [M["friction"], M["cast"], M["hat"], M["cut"]]
    pieces = []
    for nm, (prof, sm) in (("inboard plate", VS._plate_in(d)), ("outboard plate", VS._plate_out(d)), ("hat", VS._hat(d))):
        pieces.append(lathe(f"Section {nm}", prof, mats, sm, 192, 0.0, math.pi, cap_mat=3, parent=sec, part="disc"))
    vanes = mesh_obj("Section vanes", [], [], mats, parent=sec, part="disc")
    par = {k: empty(f"Cut caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    cal = caliper("Section caliper", M, M["caliper"], par, half=True)
    brk = VS.bracket("Section bracket", d, M, root, half=True)
    return {"root": root, "sec": sec, "pieces": pieces, "vanes": vanes, "caliper": cal, "bracket": brk}


def _cutters(M, root) -> dict:
    """Four boxes filling the half space phi < TAB_A of the disc frame (every mesh of the tab section loses that half; the cut faces
    take the box's material: iron, steel, pad, the tab's own)."""
    out = {}
    frame = empty("Tab cut plane", parent=root, mb=Matrix.Rotation(SG.TAB_A, 4, "Z"))
    for key in ("cut", "cut_steel", "cut_pad", "tab"):
        me = bpy.data.meshes.new(f"Tab cutter {key}")
        x0, x1, y0, y1, z0, z1 = -1.0, 1.0, -1.0, 0.0, -1.0, 1.0
        V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me.from_pydata(V, [], F)
        me.materials.append(M[key])
        o = bpy.data.objects.new(f"Tab cutter {key}", me)
        bpy.context.collection.objects.link(o)
        o.parent = frame
        o.hide_render = True
        o.display_type = "WIRE"
        o["part"] = "graphic"
        out[key] = o
    return out


M_TAB_NAME = "Squealer tab"


def _cut_by(o, cutters) -> None:
    names = [m.name for m in o.data.materials if m]
    if names and names[0] == M_TAB_NAME:
        key = "tab"
    elif names and names[0] == "Pad friction material":
        key = "cut_pad"
    elif o.get("part") in ("pad_in", "pad_out") or "piston" in o.name:
        key = "cut_steel"
    else:
        key = "cut"
    m = o.modifiers.new("Tab section", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.solver = "EXACT"
    m.object = cutters[key]
    m.material_mode = "TRANSFER"


def tabcut(M) -> dict:
    """The corner's disc, caliper, pads and bracket cut through the tab's middle (the plane through the axle at TAB_A, the half with
    the caliper kept): the tab's bent finger shows in section beside the pad, and the gap between it and the disc. Built where the
    cut set stands (never shown together), so the cut set's lamps light it."""
    root = empty("Tab cut", mb=Matrix.Translation(CUT) @ DISC_TO_WORLD @ Matrix.Rotation(SG.TABCUT_ROT, 4, "Z"))
    spin = empty("Tab cut spin", parent=root)
    discs = {"clean": VS.disc("Tab cut disc", G.FRONT, M, spin)}
    par = {k: empty(f"Tab cut caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    cal = caliper("Tab cut caliper", M, M["caliper"], par)
    brk = VS.bracket("Tab cut bracket", G.FRONT, M, root)
    cutters = _cutters(M, root)
    for o in VS._parts_of([discs, cal["objs"], brk]):
        if o.type == "MESH":
            _cut_by(o, cutters)
    return {"root": root, "spin": spin, "discs": discs, "caliper": cal, "bracket": brk, "cutters": cutters}


def _rule(M, parent) -> list:
    """A 6-inch steel rule standing in a small magnetic stand: its scale (1/16 in ticks, longer at 1/4, 1/2 and the inch) on the face
    toward the camera, from the bench up. No numbers (the film's only words are its captions and cards)."""
    objs = []
    x0, y0 = RULE_X, BENCH_NEW[1] - 0.040                                # level with the pad's near end
    T, Wd, L = 0.0008, 0.019, 6 * 0.0254
    stand = R.rbox("Rule stand", (x0 - 0.016, y0 + 0.003, 0.00006), (x0 + 0.016, y0 + 0.026, 0.024), M["stand"], parent=parent,
                   r=0.0015)
    rest = G.BP_T + 0.00006                                              # the rule's zero level with the pad's plate face (the stand
                                                                         # holds it there): it measures the friction block
    stand["part"] = "stand"
    objs.append(stand)
    # the rule's face toward -y, standing in front of the stand (its foot on the bench), 60 um clear of the stand
    yb = y0 + 0.003 - 0.00006
    rule = R.rbox("Steel rule", (x0 - Wd / 2, yb - T, rest), (x0 + Wd / 2, yb, rest + L), M["rule"], parent=parent, r=0.0002)
    rule["part"] = "rule"
    objs.append(rule)
    V, F = [], []
    yf = yb - T - 0.00004
    for k in range(0, 6 * 16 + 1):
        z = rest + k * 0.0254 / 16
        ln = 0.009 if k % 16 == 0 else 0.0065 if k % 8 == 0 else 0.0048 if k % 4 == 0 else 0.003
        w = 0.00022 if k % 8 else 0.0003
        xr = x0 + Wd / 2 - 0.0004                                        # the ticks run in from the rule's right edge, by the pad
        i = len(V)
        zl = max(z - w, rest + 0.0002)                                 # (the first tick stops above the bench)
        V += [(xr - ln, yf, zl), (xr, yf, zl), (xr, yf, z + w), (xr - ln, yf, z + w)]
        F.append((i, i + 1, i + 2, i + 3))
    marks = mesh_obj("Steel rule marks", V, F, [M["rule_mark"]], parent=parent, part="rule", smooth=False)
    objs.append(marks)
    return objs


def bench(M) -> dict:
    top_z = BENCH_Z
    root = empty("Bench", mb=Matrix.Translation(BENCH))
    objs = [R.rbox("Bench top", (-0.9, -0.42, top_z - 0.036), (0.9, 0.42, top_z), M["bench"], parent=root, r=0.003)]
    for sx in (-0.82, 0.82):
        for sy in (-0.36, 0.36):
            objs.append(R.rbox(f"Bench leg {sx:+.0f} {sy:+.0f}", (sx - 0.025, sy - 0.025, 0.0), (sx + 0.025, sy + 0.025, top_z - 0.036 - 0.0001),
                               M["bench_frame"], parent=root, r=0.003))
    for o in objs:
        o["part"] = "bench"
    top = empty("Bench top frame", parent=root, mb=Matrix.Translation((0.0, 0.0, top_z)))
    rmid = 0.5 * (G.BP_R0 + G.BP_R1)
    pads = {}
    for key, (x, y), t_blk, turn in (("new", BENCH_NEW, SG.BENCH_NEW_T, 0.0), ("worn", BENCH_WORN, SG.BENCH_NEW_T, 0.0)):
        # the pad lies on its backing plate, block up: its own frame's z is the bench's up; its middle (rmid at PHI_C) at (x, y)
        e = empty(f"Bench pad {key}", parent=top, mb=Matrix.Translation((x + rmid, y, 0.00006)) @ Matrix.Rotation(turn, 4, "Z"))
        pads[key] = pad(f"Bench {key} pad", M, e, 0.0, +1, t_blk, f"pad_{key}", tab=True)
        pads[key]["root"] = e
    set_wear(pads["worn"], SG.TAB_AT, SG.BENCH_NEW_T, SG.TAB_H)
    rule = _rule(M, top)
    return {"root": root, "objs": objs, "pads": pads, "rule": rule, "top": top}


def build() -> dict:
    M = materials()
    S = {"M": M, "corner": corner(M), "cut": cut(M), "tabcut": tabcut(M), "bench": bench(M), "lamps": VS.lamps()}
    return S
