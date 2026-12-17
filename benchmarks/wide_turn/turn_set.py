"""EP.67 set (Blender): the rig that turns, the car that slips into the gap, and the crash (the trailer's tandem on the car's hood).

- The rig: EP.62's (wheel_off.rig: a white 53 ft van behind a red sleeper tractor), its tractor and trailer placed apart each frame
  from turn_sim (each at its own heading: the trailer pivots on the kingpin), the steer wheels turned to the path (Ackermann: each
  square to the line from the turn's centre), every wheel rolled by the distance its own contact point has travelled. A "WIDE RIGHT
  TURNS" sign on the trailer's right rear door; its right-hand lamps blink (the turn signal).
- The car: the pinned CC0 sedan (scaled 0.85), deep blue metallic.
- The crash (frame 1 and the shots that lead to it): the trailer's right tandem up on the car's hood, the hood and the front end
  crushed under the duals (the sheet bent down round each tyre's tread and creased round the dent), the windshield cracked, the
  car's front pressed down on its springs, the trailer rolled onto its left duals.
- The scenarios (each its own clock, seconds): "crash" (the jug handle with the car slipping in; 0 when the tandem first meets the
  car; after it, the crash as frame 1 shows it), "jug", "tight" (the tandem climbing the curb), "hook".
- Drawn on the road: each wheel's track (revealed up to where the wheel is), the off-tracking between the steer and the trailer
  tracks, the gap the jug handle leaves (fading where the rig covers it).

Parts: car, car_wheel, glass, crack, sign, graphic (drawn on the road) and the rig's own (trailer, tractor, glass, lamp, flap, susp,
frame and the wheel ends')."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wide_turn import turn_geom as G
from benchmarks.wide_turn import turn_sim as TS

STEER_ENDS = ("steerL", "steerR")


def _rx(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def _rz(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Z")


def car(source) -> dict:
    """Open the car's file (first: it replaces the scene): EP.66's deep blue car (its headlamps, tail lamps, dash and the frit band
    for a view from the driver's seat), with its body and windshield to hand for the crush and the crack."""
    C = FSET.car(source)
    C["body"] = next(o for o in C["root"].children_recursive if o.name == "Coachwork lower body")
    C["windscreen"] = C["glass"]
    return C


# ------------------------------------------------------------------------------------------------ the van's sides

PLATE = 1.2192                            # a composite plate's width along the trailer (48 in): a joint every PLATE
RIVET_DY, RIVET_DZ, RIVET_R = 0.024, 0.0762, 0.0065    # the two rivet columns' offset from a joint, their pitch (3 in), head radius


def van_sides(name: str = "Trailer sides") -> bpy.types.Material:
    """The van's white composite plate sides as on a real dry van (the storyboard's flat white walls filled half the frame in A1,
    F3 and G2): a joint every 48 in along the trailer, each a dark hairline with a column of domed aluminium rivets on either side
    every 3 in, each plate a slightly different white, road grime rising from the bottom rail in streaks. Rivets and joints only on
    the side faces (the object-space normal across the trailer), so the roof, the front wall and the doors keep the plain satin."""
    mt = R.pbr(name, (0.80, 0.80, 0.78), 0.33, 0.0, Coat_Weight=0.2, Coat_Roughness=0.2)
    b = R.bsdf(mt)
    n, ln = S._n, S._l

    def m(op, a, c=None, clamp=False):
        node = n(mt, "ShaderNodeMath", operation=op, use_clamp=clamp)
        for k, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                node.inputs[k].default_value = float(v)
            else:
                ln(mt, v, node.inputs[k])
        return node.outputs[0]

    tc = n(mt, "ShaderNodeTexCoord")
    sep = n(mt, "ShaderNodeSeparateXYZ")
    ln(mt, tc.outputs["Object"], sep.inputs[0])
    nrm = n(mt, "ShaderNodeSeparateXYZ")
    ln(mt, tc.outputs["Normal"], nrm.inputs[0])
    side = m("GREATER_THAN", m("ABSOLUTE", nrm.outputs["X"]), 0.7)
    y, z = sep.outputs["Y"], sep.outputs["Z"]
    dj = m("MULTIPLY", m("PINGPONG", m("FRACT", m("DIVIDE", y, PLATE)), 0.5), PLATE)          # m to the nearest joint
    joint = m("MULTIPLY", m("LESS_THAN", dj, 0.0022), side)
    dx = m("ABSOLUTE", m("SUBTRACT", dj, RIVET_DY))
    dz = m("MULTIPLY", m("PINGPONG", m("FRACT", m("DIVIDE", z, RIVET_DZ)), 0.5), RIVET_DZ)
    r2 = m("ADD", m("MULTIPLY", dx, dx), m("MULTIPLY", dz, dz))
    dome = m("SQRT", m("SUBTRACT", 1.0, m("DIVIDE", r2, RIVET_R * RIVET_R)), clamp=False)
    dome = m("MULTIPLY", m("MAXIMUM", dome, 0.0), side)
    inside = m("MULTIPLY", m("GREATER_THAN", z, 1.37), m("LESS_THAN", z, 3.95))               # between the rails
    dome = m("MULTIPLY", dome, inside)
    rivet = m("GREATER_THAN", dome, 0.0)
    # each plate its own white (+-2 %)
    plate_i = m("FLOOR", m("DIVIDE", y, PLATE))
    wn = n(mt, "ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    ln(mt, plate_i, wn.inputs["W"])
    shade = m("ADD", 0.98, m("MULTIPLY", wn.outputs["Value"], 0.04))
    # grime: noise stretched vertically, stronger low (as rig.trailer_white)
    co2 = n(mt, "ShaderNodeMapping")
    co2.inputs["Scale"].default_value = (6.0, 6.0, 0.6)
    ln(mt, tc.outputs["Object"], co2.inputs["Vector"])
    streak = n(mt, "ShaderNodeTexNoise", Scale=3.0, Detail=8.0, Roughness=0.6)
    ln(mt, co2.outputs["Vector"], streak.inputs["Vector"])
    low = n(mt, "ShaderNodeMapRange")
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 2.3, 1.3
    ln(mt, z, low.inputs["Value"])
    st = n(mt, "ShaderNodeMapRange")
    st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = 0.45, 0.75
    ln(mt, streak.outputs["Fac"], st.inputs["Value"])
    grime = m("MULTIPLY", m("MULTIPLY", low.outputs["Result"], st.outputs["Result"], clamp=True), 0.55)
    white = n(mt, "ShaderNodeMix", data_type="RGBA")
    white.inputs[6].default_value = (0.80, 0.80, 0.78, 1)
    white.inputs[7].default_value = (0.33, 0.29, 0.24, 1)
    ln(mt, grime, white.inputs[0])
    tint = n(mt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    tint.inputs[0].default_value = 1.0
    ln(mt, white.outputs[2], tint.inputs[6])
    sh = n(mt, "ShaderNodeCombineXYZ")
    for k in ("X", "Y", "Z"):
        ln(mt, shade, sh.inputs[k])
    ln(mt, sh.outputs[0], tint.inputs[7])
    seam = n(mt, "ShaderNodeMix", data_type="RGBA")
    ln(mt, joint, seam.inputs[0])
    ln(mt, tint.outputs[2], seam.inputs[6])
    seam.inputs[7].default_value = (0.30, 0.30, 0.29, 1)
    col = n(mt, "ShaderNodeMix", data_type="RGBA")
    ln(mt, rivet, col.inputs[0])
    ln(mt, seam.outputs[2], col.inputs[6])
    col.inputs[7].default_value = (0.62, 0.62, 0.60, 1)
    ln(mt, col.outputs[2], b.inputs["Base Color"])
    ln(mt, m("MULTIPLY", rivet, 0.7), b.inputs["Metallic"])
    ln(mt, m("SUBTRACT", 0.33, m("MULTIPLY", rivet, 0.08)), b.inputs["Roughness"])
    height = m("SUBTRACT", m("MULTIPLY", dome, 0.0016), m("MULTIPLY", joint, 0.0008))
    bp = n(mt, "ShaderNodeBump", Strength=1.0, Distance=1.0)
    ln(mt, height, bp.inputs["Height"])
    ln(mt, bp.outputs["Normal"], b.inputs["Normal"])
    return mt


# ------------------------------------------------------------------------------------------------ the rig

def rig(M) -> dict:
    """EP.62's rig, its tractor and trailer under the rig's root at the origin (both placed in road coordinates each frame)."""
    r = RG.rig(M, indicators=False)
    r["root"].matrix_basis = Matrix.Identity(4)
    for e in r["ends"].values():
        e["root"].rotation_mode = "QUATERNION"
        e["spin"].rotation_mode = "QUATERNION"
        e["mb0"] = e["root"].matrix_basis.copy()
    r["trailer"]["root"].rotation_mode = "QUATERNION"
    r["tractor"]["root"].rotation_mode = "QUATERNION"
    for name in ("Stack", "Stack shield"):                     # out of the trailer's swing (its front corners sweep 1.58 m round
        o = bpy.data.objects[name]                             # the kingpin; EP.62's stack stood 1.51 m from it, behind the sleeper)
        o.matrix_basis = Matrix.Translation((0.0, STACK_FORWARD, 0.0)) @ o.matrix_basis
    o = bpy.data.objects["Tractor tail lamps"]                 # onto the flap bar's back face, clear of the trailer's crossmembers
    o.matrix_basis = Matrix.Translation(TAIL_LAMP_MOVE) @ o.matrix_basis   # (their tops stood at 1.10 m, the trailer's underside)
    o = bpy.data.objects["Steer axle"]                         # the beam's ends inboard of the kingpins (the knuckles turn there)
    o.matrix_basis = Matrix.Diagonal((STEER_BEAM_X / 0.88, 1.0, 1.0, 1.0)) @ o.matrix_basis
    split_suspension(r)
    return r


TAIL_LAMP_MOVE = (0.0, -0.042, -0.08)
STEER_BEAM_X = 0.83


STACK_FORWARD = 0.33                                           # (m) the stack moved up to 0.16 m behind the sleeper's back wall
KINGPIN_X = 0.89                                               # (|x|) each steer knuckle's kingpin: at the axle beam's end, inboard
                                                               # of the drum (the wheel swings round it, not round its hub)


def ackermann(fl: dict, i: int) -> tuple[float, float]:
    """The left and right steer angles (radians, + to the right) at sample i: the steer axle's centre moves along the path's
    tangent, the drive tandem's centre along the tractor's heading, so the turn's centre is where the two normals meet; each wheel
    is square to the line from it."""
    h1 = fl["h1"][i]
    hp = fl["hF"][i]
    d = (hp - h1 + math.pi) % (2 * math.pi) - math.pi          # the centre's steer angle
    if abs(d) < 1e-5:
        return 0.0, 0.0
    R_rear = G.L1 / math.tan(d)                                # the turn's centre, across from the drive tandem (+: to the right)
    left = math.atan(G.L1 / (R_rear + G.STEER_X))
    right = math.atan(G.L1 / (R_rear - G.STEER_X))
    return left, right


def wheel_distance(fl: dict, i: int, unit: str, x: float, y: float) -> float:
    """How far the contact point at (x, y) in a unit's frame ("tractor": from the steer axle; "trailer": from the rear doors) has
    rolled by sample i (its path length, signed by the unit's heading), cached per path."""
    key = (unit, round(x, 3), round(y, 3))
    cache = fl.setdefault("_roll", {})
    if key not in cache:
        n = len(fl["s"])
        if unit == "tractor":
            P = np.array([TS.to_road(fl["F"][k], fl["h1"][k], [(x, y)])[0] for k in range(n)])
            hh = fl["h1"]
        else:
            P = np.array([TS.to_road(*TS.trailer_origin(fl, k), [(x, y)])[0] for k in range(n)])
            hh = fl["h2"]
        dP = np.diff(P, axis=0)
        fwd = np.stack([np.sin(hh[1:]), np.cos(hh[1:])], -1)
        cache[key] = np.concatenate([[0.0], np.cumsum((dP * fwd).sum(-1))])
    return float(cache[key][i])


END_SPOTS = {}                                                 # end name -> (unit, x, y) of its contact point


def _end_spot(name: str) -> tuple[str, float, float]:
    if name not in END_SPOTS:
        side = -1.0 if name.endswith("L") else 1.0
        if name.startswith("steer"):
            END_SPOTS[name] = ("tractor", side * G.STEER_X, 0.0)
        elif name.startswith("drive"):
            k = int(name[5]) - 1
            from benchmarks.wheel_off import wheel_geom as g
            END_SPOTS[name] = ("tractor", side * 0.98, g.AX_DRIVE[k])
        else:
            k = int(name[7]) - 1
            from benchmarks.wheel_off import wheel_geom as g
            END_SPOTS[name] = ("trailer", side * 0.98, sorted(g.AX_TRAILER, reverse=True)[k])
    return END_SPOTS[name]


def _mix(fn, fl: dict, i: float):
    """fn(fl, k) at a fractional sample i: the two samples either side blended (the paths are sampled every 2 cm; a slowed shot
    moves the rig less than that between frames, and would stutter on whole samples)."""
    n = len(fl["s"])
    i = min(max(float(i), 0.0), n - 1.0)
    a = int(math.floor(i))
    b = min(a + 1, n - 1)
    w = i - a
    va, vb = fn(fl, a), fn(fl, b)
    if isinstance(va, tuple):
        return tuple(np.asarray(x) * (1 - w) + np.asarray(y) * w for x, y in zip(va, vb))
    return va * (1 - w) + vb * w


s_index = TS.s_index


def place_rig(r: dict, fl: dict, i: float, lift: dict | None = None) -> dict:
    """The tractor and the trailer at (fractional) sample i of path fl; lift raises and rolls the trailer and its wheel ends (the
    crash: {"trailer": 4x4 extra transform in the trailer's frame, "ends": {name: z raise}}; a curb: {"ends": ...})."""
    o2, h2 = _mix(TS.trailer_origin, fl, i)
    F, h1 = _mix(TS.tractor_origin, fl, i)
    h1, h2 = float(h1), float(h2)
    extra = (lift or {}).get("trailer", Matrix.Identity(4))
    twist = (lift or {}).get("twist")
    rear = extra if twist else Matrix.Identity(4)              # (twisted: the rear rolled whole, the root and the front not)
    r["trailer"]["root"].matrix_basis = Matrix.Translation((float(o2[0]), float(o2[1]), 0.0)) @ _rz(-h2) @ \
        (Matrix.Identity(4) if twist else extra)
    r["tractor"]["root"].matrix_basis = Matrix.Translation((float(F[0]), float(F[1]), 0.0)) @ _rz(-h1)
    dl, dr = (float(v) for v in _mix(lambda f, k: tuple(np.float64(a) for a in ackermann(f, k)), fl, i))
    raises = (lift or {}).get("ends", {})
    for name, e in r["ends"].items():
        unit, x, y = _end_spot(name)
        dist = float(_mix(lambda f, k: wheel_distance(f, k, unit, x, y), fl, i))
        roll = dist / G.R_LOADED
        e["spin"].matrix_basis = _rx(roll if name.endswith("L") else -roll)
        mb = e["mb0"]
        if name in STEER_ENDS:
            d = dl if name.endswith("L") else dr
            t = mb.to_translation()
            t = Vector((math.copysign(KINGPIN_X, t.x), t.y, t.z))
            mb = Matrix.Translation(t) @ _rz(-d) @ Matrix.Translation(-t) @ mb
        if name in raises:
            mb = Matrix.Translation((0.0, 0.0, raises[name])) @ mb
        e["root"].matrix_basis = (rear @ mb) if name.startswith("trailer") else mb
    articulate(r, raises)
    for parts in r.get("susp", {}).values():
        for key, o in parts.items():
            o.matrix_basis = rear @ (o.matrix_basis if key in ARTICULATED else _mb0(o))
    set_twist(r, twist)
    return {"h1": h1, "h2": h2, "steer": (dl, dr), "F": F, "o2": o2}


ARTICULATED = ("Trailing arms", "Bag seat", "Brake chambers")  # (articulate sets these from their rest each call; the rest it bends)
TWIST_Y = (5.0, 14.0)                                          # the trailer's body: rolled whole behind 5 m (the tandem and its
                                                               # suspension), not at all ahead of 14 m (the coupler on the fifth
                                                               # wheel), twisted evenly between (the van's frame and walls flex)
_TWIST = {"objs": None, "on": None}


def _slice_y(o, M: Matrix, ys) -> None:
    """Cut o's mesh across the trailer's length at each y (trailer frame; M: o's local to the trailer's frame) so it can twist."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    Mi = M.inverted()
    no = (Mi.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    for y in ys:
        co = Mi @ Vector((0.0, y, 0.0))
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def twist_prepare(r: dict) -> list:
    """Once: the trailer's body meshes (not its wheel ends or its suspension, which roll whole), each cut every 0.39 m across the
    twisting length (at both its ends too: ahead of it nothing turns), with their rest vertices in the trailer's frame."""
    if _TWIST["objs"] is not None:
        return _TWIST["objs"]
    root = r["trailer"]["root"]
    bpy.context.view_layer.update()
    skip = {o.name for e in r["ends"].values() for o in e["root"].children_recursive}
    skip |= {o.name for parts in r.get("susp", {}).values() for o in parts.values()}
    Rinv = root.matrix_world.inverted()
    out = []
    for o in root.children_recursive:
        if o.type != "MESH" or o.name in skip or not len(o.data.vertices):
            continue
        M = Rinv @ o.matrix_world
        co = np.empty(3 * len(o.data.vertices))
        o.data.vertices.foreach_get("co", co)
        P = co.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation)
        y0, y1 = float(P[:, 1].min()), float(P[:, 1].max())
        cuts = [y for y in np.linspace(TWIST_Y[0], TWIST_Y[1], 24) if y0 + 0.02 < y < y1 - 0.02]
        if cuts:
            if o.data.users > 1:
                o.data = o.data.copy()
            _slice_y(o, M, cuts)
            co = np.empty(3 * len(o.data.vertices))
            o.data.vertices.foreach_get("co", co)
        out.append({"obj": o, "M": np.array(M), "co": co.reshape(-1, 3).copy()})
    _TWIST["objs"] = out
    return out


def _twist_w(y: np.ndarray) -> np.ndarray:
    u = np.clip((TWIST_Y[1] - y) / (TWIST_Y[1] - TWIST_Y[0]), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u) * 0.35 + u * 0.65             # (mostly even, eased at its ends)


def set_twist(r: dict, twist) -> None:
    """The trailer's body twisted by twist = (L, u, angle): each point turned about the roll's axis (through L along u) by the angle
    times its share (1 behind TWIST_Y[0], 0 ahead of TWIST_Y[1]); None: as built. Written only when it changes."""
    key = None if not twist else (tuple(round(v, 6) for v in twist[0]), tuple(round(v, 6) for v in twist[1]), round(twist[2], 7))
    if _TWIST["on"] == key:
        return
    objs = twist_prepare(r) if twist else (_TWIST["objs"] or [])
    for d in objs:
        o, M, co = d["obj"], d["M"], d["co"]
        if not twist:
            Q = co
        else:
            L, u, th = (np.asarray(twist[0], float), np.asarray(twist[1], float), float(twist[2]))
            P = co @ M[:3, :3].T + M[:3, 3]
            a = th * _twist_w(P[:, 1])
            v = P - L
            c, s_ = np.cos(a)[:, None], np.sin(a)[:, None]
            Pr = v * c + np.cross(u, v) * s_ + np.outer(v @ u, u) * (1.0 - c) + L
            Mi = np.linalg.inv(M)
            Q = Pr @ Mi[:3, :3].T + Mi[:3, 3]
        o.data.vertices.foreach_set("co", np.ascontiguousarray(Q).ravel())
        o.data.update()
    _TWIST["on"] = key


# ------------------------------------------------------------------------------------------------ the trailer's suspension travel

ARM_PIVOT = (0.49, 0.60, 0.70)                                 # a trailing arm's pivot (|x|, y from its axle, z) in the trailer frame
ARM_AXLE_Z = 0.52                                              # where the arm holds the axle (z, at the axle's y)
BAG_SEAT = (-0.40, 0.40)                                       # the air spring's seat on the arm's tail (y from the axle, z)
BAG_TOP_Z = 0.80                                               # the air spring's upper plate (on the frame)
SHOCK = ((0.60, 0.05, 0.50), (0.60, 0.45, 0.92))               # a shock's lower (on the axle) and upper (on the frame) mounts


def _split_mesh(o, keep, name: str):
    """A copy of o keeping only the faces whose centre passes keep(centre) (local coordinates)."""
    me = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    gone = [f for f in bm.faces if not keep(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    c = o.copy()
    c.data = me
    c.name = name
    for col in o.users_collection:
        col.objects.link(c)
    c.parent = o.parent
    c.matrix_basis = o.matrix_basis.copy()
    for k in o.keys():
        c[k] = o[k]
    return c


def split_suspension(r: dict) -> dict:
    """Each side of the trailer's suspension as its own meshes (the rig builds an axle's arms, shocks and brake chambers as one mesh,
    and an air spring's two plates as one), so each side can follow its wheel end up and down: {(axle k, side): {part: obj}}."""
    out = {}
    for k in range(len(g.AX_TRAILER)):
        for base in ("Trailing arms", "Shocks", "Brake chambers"):
            o = bpy.data.objects[f"{base} {k}"]
            for side, keep in (("L", lambda c: c.x < 0.0), ("R", lambda c: c.x > 0.0)):
                out.setdefault((k, side), {})[base] = _split_mesh(o, keep, f"{base} {k}{side}")
            bpy.data.objects.remove(o, do_unlink=True)
        for j, side in enumerate(("L", "R")):
            o = bpy.data.objects[f"Bag plates {k}{j}"]
            out[(k, side)]["Bag seat"] = _split_mesh(o, lambda c: c.z < 0.6, f"Bag seat {k}{side}")
            out[(k, side)]["Bag top"] = _split_mesh(o, lambda c: c.z > 0.6, f"Bag top {k}{side}")
            bpy.data.objects.remove(o, do_unlink=True)
            out[(k, side)]["Air spring"] = bpy.data.objects[f"Air spring {k}{j}"]
    for parts in out.values():
        for o in parts.values():
            o["mb0"] = [list(row) for row in o.matrix_basis]
            co = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", co)
            _REST[o.name] = co.reshape(-1, 3)
    r["susp"] = out
    return out


_REST = {}                                                     # object name -> its rest vertices (local), for meshes bent in place


def _mb0(o) -> Matrix:
    return Matrix(o["mb0"])


def _bend(o, M: Matrix) -> None:
    """Write M (in the parent's frame; it may shear, which an object's matrix cannot hold) into o's vertices."""
    mb = _mb0(o)
    A = np.array(mb.inverted() @ M @ mb)
    P = _REST[o.name]
    Q = P @ A[:3, :3].T + A[:3, 3]
    o.data.vertices.foreach_set("co", Q.ravel())
    o.data.update()


def articulate(r: dict, raises: dict) -> None:
    """The trailer's arms swing about their pivots to follow their wheel ends' raises (the arm's tail lifts the air spring's seat,
    the bag squeezes or stretches up to its fixed top plate, the shock shortens or lengthens between its mounts, the brake chamber
    rides with the axle)."""
    for (k, side), parts in r.get("susp", {}).items():
        name = f"trailer{2 - k}{side}"                       # the rig's AX_TRAILER[0] is the rear axle (end "trailer2")
        dz = float(raises.get(name, 0.0))
        s = -1.0 if side == "L" else 1.0
        ya = g.AX_TRAILER[k]
        pv = Vector((s * ARM_PIVOT[0], ya + ARM_PIVOT[1], ARM_PIVOT[2]))
        vy, vz = -ARM_PIVOT[1], ARM_AXLE_Z - ARM_PIVOT[2]
        rho, beta = math.hypot(vy, vz), math.atan2(vz, vy)
        phi = (math.pi - math.asin(max(-1.0, min(1.0, (vz + dz) / rho)))) - beta
        phi = (phi + math.pi) % (2 * math.pi) - math.pi
        Rm = Matrix.Translation(pv) @ Matrix.Rotation(phi, 4, "X") @ Matrix.Translation(-pv)
        for key in ("Trailing arms", "Bag seat"):
            parts[key].matrix_basis = Rm @ _mb0(parts[key])
        parts["Brake chambers"].matrix_basis = Matrix.Translation((0.0, 0.0, dz)) @ _mb0(parts["Brake chambers"])
        b0 = Vector((s * ARM_PIVOT[0], ya + BAG_SEAT[0], BAG_SEAT[1]))
        b1 = Rm @ b0
        k_z = (BAG_TOP_Z - b1.z) / (BAG_TOP_Z - b0.z)
        dy = b1.y - b0.y
        Mb = Matrix.Identity(4)
        Mb[2][2] = k_z
        Mb[2][3] = BAG_TOP_Z * (1.0 - k_z)
        Mb[1][2] = -dy / (BAG_TOP_Z - b0.z)                  # the seat end shifted with the arm's tail, the top not
        Mb[1][3] = dy * BAG_TOP_Z / (BAG_TOP_Z - b0.z)
        _bend(parts["Air spring"], Mb)
        lo = Vector((s * SHOCK[0][0], ya + SHOCK[0][1], SHOCK[0][2]))
        hi = Vector((s * SHOCK[1][0], ya + SHOCK[1][1], SHOCK[1][2]))
        lo1 = lo + Vector((0.0, 0.0, dz))
        d0, d1 = (lo - hi), (lo1 - hi)
        kk = d1.length / d0.length
        u0 = d0.normalized()
        Sm = Matrix.Identity(3) + (kk - 1.0) * Matrix(((u0.x * u0.x, u0.x * u0.y, u0.x * u0.z), (u0.y * u0.x, u0.y * u0.y, u0.y * u0.z),
                                                        (u0.z * u0.x, u0.z * u0.y, u0.z * u0.z)))
        Rq = u0.rotation_difference(d1.normalized()).to_matrix()
        Ms = Matrix.Translation(hi) @ (Rq @ Sm).to_4x4() @ Matrix.Translation(-hi)
        _bend(parts["Shocks"], Ms)


def place_car(C: dict, x: float, y: float, h: float, z: float = 0.0, extra: Matrix | None = None) -> None:
    """The car's reference point at road (x, y) heading h (clockwise from north)."""
    C["root"].matrix_basis = Matrix.Translation((x, y, z)) @ _rz(-h) @ (extra or Matrix.Identity(4))


# ------------------------------------------------------------------------------------------------ the crash

KINGPIN_Z = 1.15                                               # the kingpin's pivot (the trailer's upper coupler) above the road
CRUSH_PARTS = ("Coachwork lower body",)                        # remeshed finely at the front and dented
CARRIED_PARTS = ("Headlamp", "Grille bar", "Blank registration panel", "Bumper")   # moved by the same field (front only)


def crash_roll(raise_right: float) -> tuple[Matrix, float]:
    """The trailer rolled onto its left tandem: a rotation about the axis through the kingpin and the left tandem's centre contact
    (both stay put), by the angle that raises the right rear contact by raise_right. Returns (the 4x4, the angle)."""
    from benchmarks.wheel_off import wheel_geom as g
    K = Vector((0.0, g.KINGPIN_Y, KINGPIN_Z))
    L = Vector((-0.98, G.TANDEM_Y, 0.0))
    Rc = Vector((0.98, min(g.AX_TRAILER), 0.0))
    u = (K - L).normalized()

    def rot(th):
        return Matrix.Translation(L) @ Matrix.Rotation(th, 4, u) @ Matrix.Translation(-L)

    lo, hi = 0.0, math.radians(30.0)
    sgn = 1.0 if (rot(0.1) @ Rc).z > 0 else -1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if (rot(sgn * mid) @ Rc).z < raise_right:
            lo = mid
        else:
            hi = mid
    th = sgn * 0.5 * (lo + hi)
    CRASH_AXIS.update({"L": tuple(L), "u": tuple(u), "th": th})
    return rot(th), th


CRASH_AXIS = {}                                                # the last crash_roll's axis (a point, its direction) and angle


def crash_end_raises(roll: Matrix, hub_targets: dict, droop: dict | None = None) -> dict:
    """Each trailer wheel end's raise (in the trailer's own frame, before the roll) so that: the left ends' tyres stand on the road,
    the ends named in hub_targets have their hubs at those road heights, the ends in droop hang that far below where the roll
    alone puts them."""
    from benchmarks.wheel_off import wheel_geom as g
    out = {}
    c = abs(roll.to_3x3() @ Vector((0, 0, 1)) @ Vector((0, 0, 1)))
    for k, ya in ((1, max(g.AX_TRAILER)), (2, min(g.AX_TRAILER))):
        for side, x in (("L", -0.98), ("R", 0.98)):
            name = f"trailer{k}{side}"
            hub = roll @ Vector((x, ya, G.R_LOADED))
            if name in hub_targets:
                out[name] = (hub_targets[name] - hub.z) / c
            elif droop and name in droop:
                out[name] = -droop[name]
            else:
                out[name] = (G.R_LOADED - hub.z) / c
    return out


def _car_frame(C, o) -> Matrix:
    return C["root"].matrix_world.inverted() @ o.matrix_world


def crush_prepare(C, region=(0.30, 0.40), max_edge: float = 0.028) -> dict:
    """Remesh the front of the body finely (only there: faces whose centre is ahead of region[0] and above region[1] in the car's
    frame) so it can be dented without facets: each long edge split in half until none is longer than max_edge. Keeps each face
    corner's rest normal (the model's own smooth shading) and every vertex's rest position, for crush()."""
    bpy.context.view_layer.update()
    out = {"meshes": {}}
    for name in CRUSH_PARTS:
        o = next(x for x in C["root"].children_recursive if x.name == name)
        o.data = o.data.copy()
        me = o.data
        Mc = _car_frame(C, o)
        n_loops = len(me.loops)
        rest_n = np.empty(n_loops * 3)
        me.corner_normals.foreach_get("vector", rest_n)
        bm = bmesh.new()
        bm.from_mesh(me)
        nl = bm.loops.layers.float_vector.new("rest_n")
        bm.faces.ensure_lookup_table()
        rn = rest_n.reshape(-1, 3)
        k = 0
        for f in bm.faces:                                     # (bm faces and loops come in the mesh's order)
            for lp in f.loops:
                lp[nl] = Vector(rn[k])
                k += 1
        Mv = np.array(Mc)

        def in_region(f):
            c = Mc @ f.calc_center_median()
            return c.y > region[0] and c.z > region[1]

        for _ in range(8):
            faces = [f for f in bm.faces if in_region(f)]
            edges = {e for f in faces for e in f.edges if e.calc_length() * Mc.to_scale().x > max_edge}
            if not edges:
                break
            bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        loop_n = np.array([tuple(lp[nl]) for f in bm.faces for lp in f.loops])     # (me.loops come in this order)
        bm.free()
        me.update()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        rest_car = (Mv @ np.c_[co, np.ones(len(co))].T).T[:, :3]
        out["meshes"][name] = {"obj": o, "co": co, "rest_car": rest_car, "loop_n": loop_n, "Mc": Mv,
                               "Mc_inv": np.array(Mc.inverted())}
        me.normals_split_custom_set([tuple(v) for v in loop_n / np.maximum(np.linalg.norm(loop_n, axis=1, keepdims=True), 1e-9)])
    for o in C["root"].children_recursive:
        if o.type == "MESH" and o.name.startswith(CARRIED_PARTS):
            o.data = o.data.copy()
            Mc = np.array(_car_frame(C, o))
            co = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            out["meshes"][o.name] = {"obj": o, "co": co, "rest_car": (Mc @ np.c_[co, np.ones(len(co))].T).T[:, :3], "loop_n": None,
                                     "Mc": Mc, "Mc_inv": np.linalg.inv(Mc)}
    return out


def crush_field(P: np.ndarray, tyres: list, gap: float = 0.012, fall: float = 0.38, dish: float = 0.12, dish_sigma: float = 0.55,
                ripple: float = 0.011, ripple_len: float = 0.13,
                y_seam: tuple = (0.90, 1.02)) -> np.ndarray:
    """The dented front (car frame): each tyre (hub, axis, R, half_w) presses the panel down below its tread (the panel's rest point
    taken straight down to just under the tyre's lower arc), the dent's walls falling off across the tread's edges with a crease
    at the edge ((1 - s)^2), a shallow dish round it (the panel bends round the dent); nothing moves behind the cowl seam."""
    Z = P[:, 2]
    dz = np.zeros(len(P))
    for t in tyres:
        hub = np.asarray(t["hub"], float)
        a = np.asarray(t["axis"], float).copy()
        a[2] = 0.0
        a /= np.linalg.norm(a)
        f = np.array([-a[1], a[0], 0.0])
        d = P - hub
        ta = d @ a
        u = d @ f
        R = t["R"]
        inside = np.abs(u) < R
        zlow = np.where(inside, hub[2] - np.sqrt(np.clip(R * R - u * u, 0.0, None)), np.inf) - gap
        pen = np.clip(Z - zlow, 0.0, None)
        s = np.clip((np.abs(ta) - t["half_w"]) / fall, 0.0, 1.0)
        dz_t = -pen * (1.0 - s) ** 2
        # buckles in the dent's walls: ridges running out from the tread's edge (the sheet gathered as it was pushed down)
        dz_t += ripple * np.sin(2 * math.pi * u / ripple_len + 1.3) * 4.0 * s * (1.0 - s) * np.clip(pen / 0.05, 0.0, 1.0)
        half_len = math.sqrt(max(R * R - (R - float(pen.max())) ** 2, 0.0)) if pen.max() > 0 else 0.0
        dist = np.hypot(np.clip(np.abs(ta) - t["half_w"], 0.0, None), np.clip(np.abs(u) - half_len, 0.0, None))
        dz_d = -min(dish, 0.30 * float(pen.max())) * np.exp(-(dist / dish_sigma) ** 2)
        dz = np.minimum(dz, dz_t + dz_d)
    y0, y1 = y_seam
    m = np.clip((P[:, 1] - y0) / (y1 - y0), 0.0, 1.0)
    m = m * m * (3 - 2 * m)
    out = P.copy()
    out[:, 2] = Z + dz * m
    return out


def crush(cr: dict, tyres: list, **kw) -> dict:
    """Dent the remeshed front for these tyres (car frame); the carried parts (lamps, grille, bumper) move with the same field. The
    dent's shading comes from its own geometry, the rest keeps the model's smooth shading. Returns the deepest dent (m)."""
    deepest = 0.0
    for name, m in cr["meshes"].items():
        P = m["rest_car"]
        Pn = crush_field(P, tyres, **kw)
        disp = Pn[:, 2] - P[:, 2]
        deepest = max(deepest, float(-disp.min()) if len(disp) else 0.0)
        co = (m["Mc_inv"] @ np.c_[Pn, np.ones(len(Pn))].T).T[:, :3]
        me = m["obj"].data
        me.vertices.foreach_set("co", co.ravel())
        me.update()
        if m["loop_n"] is not None:
            vn = np.empty(len(me.vertices) * 3)
            me.vertex_normals.foreach_get("vector", vn)
            vn = vn.reshape(-1, 3)
            lv = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", lv)
            w = np.clip(np.abs(disp) / 0.008, 0.0, 1.0)[lv][:, None]
            n = (1.0 - w) * m["loop_n"] + w * vn[lv]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            me.normals_split_custom_set([tuple(v) for v in n])
    return {"deepest": round(deepest, 3)}


def tyre_of(r: dict, C: dict, name: str) -> dict:
    """A trailer wheel end's dual pair as one wide tyre, in the car's frame (for crush): its hub, axle direction, tread radius and
    the pair's half width (with a little margin for the sidewalls' bulge)."""
    e = r["ends"][name]
    Mw = C["root"].matrix_world.inverted() @ e["root"].matrix_world
    hub = Mw.translation
    axis = (Mw.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    half = (G.DUAL_X[1] - G.DUAL_X[0]) / 2 + G.TIRE_W / 2 + 0.015
    centre = hub + axis * (((G.DUAL_X[0] + G.DUAL_X[1]) / 2 - 0.965) * (1.0 if name.endswith("R") else -1.0))
    return {"hub": tuple(centre), "axis": tuple(axis), "R": G.R_TIRE + 0.004, "half_w": half}


WS_N = np.array([0.0, 0.7291, 0.6844])                         # the windshield's outward normal (car frame; the glass is flat)
WS_UP = np.array([0.0, -0.6844, 0.7291])                       # up the glass
WS_BOTTOM = np.array([0.0, 0.8498, 0.881])                     # its bottom edge's middle, on the outer face
WS_HALF = (0.626, 0.528, 0.46)                                 # half widths at the bottom and the top, and its height up the glass


def ws_point(u: float, w: float, lift: float = 0.0) -> np.ndarray:
    return WS_BOTTOM + u * np.array([1.0, 0.0, 0.0]) + w * WS_UP + lift * WS_N


def _inside_ws(u, w, margin=0.012):
    if w < margin or w > WS_HALF[2] - margin:
        return False
    half = WS_HALF[0] + (WS_HALF[1] - WS_HALF[0]) * w / WS_HALF[2]
    return abs(u) < half - margin


def crack_web(origin=(-0.30, 0.035), seed: int = 67) -> list:
    """A laminated windshield broken from below (the cowl bent under the dent): a web from a point near the bottom edge, legs
    running up and across the glass (jagged, branching), part rings round the start. Polylines in the glass's (u, w), each with
    its width."""
    rng = np.random.default_rng(seed)
    lines = []
    u0, w0 = origin
    n_leg = 11
    for k in range(n_leg):
        a = math.radians(8 + 164 * (k + rng.uniform(0.15, 0.85)) / n_leg)
        L = rng.uniform(0.18, 0.62) * (1.25 if 50 < math.degrees(a) < 130 else 1.0)
        pts = [(u0 + 0.004 * math.cos(a), w0 + 0.004 * math.sin(a))]
        ang, run = a, 0.0
        while run < L:
            step = rng.uniform(0.010, 0.022)
            ang += rng.normal(0.0, 0.16)
            ang += 0.08 * (a - ang)
            nu, nw = pts[-1][0] + step * math.cos(ang), pts[-1][1] + step * math.sin(ang)
            if not _inside_ws(nu, nw):
                break
            pts.append((nu, nw))
            run += step
            if rng.random() < 0.06 and run > 0.05:
                b_ang = ang + rng.choice([-1, 1]) * rng.uniform(0.4, 0.9)
                bp = [pts[-1]]
                br = rng.uniform(0.04, 0.16)
                bl = 0.0
                while bl < br:
                    st = rng.uniform(0.008, 0.016)
                    b_ang += rng.normal(0.0, 0.18)
                    q = (bp[-1][0] + st * math.cos(b_ang), bp[-1][1] + st * math.sin(b_ang))
                    if not _inside_ws(*q):
                        break
                    bp.append(q)
                    bl += st
                if len(bp) > 2:
                    lines.append({"pts": bp, "width": 0.0010})
        if len(pts) > 2:
            lines.append({"pts": pts, "width": rng.uniform(0.0015, 0.0022)})
    for rad in (0.045, 0.10, 0.17):
        a0 = math.radians(rng.uniform(10, 40))
        a1 = math.radians(rng.uniform(140, 172))
        n = max(8, int((a1 - a0) * rad / 0.012))
        pts = []
        for j in range(n + 1):
            a = a0 + (a1 - a0) * j / n
            rr = rad * (1 + rng.normal(0.0, 0.05))
            q = (u0 + rr * math.cos(a), w0 + rr * math.sin(a))
            if _inside_ws(*q):
                pts.append(q)
            elif len(pts) > 2:
                lines.append({"pts": pts, "width": 0.0011})
                pts = []
        if len(pts) > 2:
            lines.append({"pts": pts, "width": 0.0011})
    return lines


def windshield_crack(C, lines: list, name: str = "Windshield crack") -> object:
    """The web as thin ribbons lying on the windshield's outer face (EP.66's crack materials)."""
    mt, pit = FSET.crack_materials()
    V, F = [], []
    for ln in lines:
        P3 = [ws_point(u, w, 0.00025) for u, w in ln["pts"]]
        v, f = FSET._ribbon(P3, ln["width"], None)
        b = len(V)
        V.extend(v)
        F.extend([[b + i for i in q] for q in f])
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    me.materials.append(mt)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = C["root"]
    o["part"] = "crack"
    return o


def uncrush(cr: dict) -> None:
    """The car's front back as it was (before the hit)."""
    for m in cr["meshes"].values():
        me = m["obj"].data
        me.vertices.foreach_set("co", m["co"].ravel())
        me.update()
        if m["loop_n"] is not None:
            n = m["loop_n"] / np.maximum(np.linalg.norm(m["loop_n"], axis=1, keepdims=True), 1e-9)
            me.normals_split_custom_set([tuple(v) for v in n])


# ------------------------------------------------------------------------------------------------ the scenarios

V_TRUCK, V_CAR, S_HIT, CAR_HEADING, CRASH, SCEN = TS.V_TRUCK, TS.V_CAR, TS.S_HIT, TS.CAR_HEADING, TS.CRASH, TS.SCEN
scen_s = TS.scen_s


def scen_path(scen: str) -> dict:
    return TS.path(SCEN[scen][0])


_CRASH = {}


def crash_pose(r: dict, C: dict, fl: dict) -> dict:
    """The rig as frame 1 shows it (the tandem's right rear pair up on the hood: the trailer rolled onto its left duals, the rear pair's
    hub at CRASH["hub_z"], the front pair hanging) and the car placed under it; worked out once (the car's pose, the rig's lift)."""
    if "lift" not in _CRASH:
        i = s_index(fl, CRASH["s"])
        roll, th = crash_roll(CRASH["body_raise"])
        place_rig(r, fl, i, {"trailer": roll})
        bpy.context.view_layer.update()
        raises = crash_end_raises(roll, {"trailer2R": CRASH["hub_z"]}, {"trailer1R": CRASH["droop"]})
        lift = {"trailer": roll, "ends": raises, "twist": (CRASH_AXIS["L"], CRASH_AXIS["u"], CRASH_AXIS["th"])}
        place_rig(r, fl, i, lift)
        bpy.context.view_layer.update()
        e = r["ends"]["trailer2R"]["root"].matrix_world
        axis = (e.to_3x3() @ Vector((1, 0, 0))).normalized()
        pair = e.translation + axis * ((G.DUAL_X[0] + G.DUAL_X[1]) / 2 - 0.965)
        fwd = Vector((math.sin(CAR_HEADING), math.cos(CAR_HEADING), 0.0))
        right = Vector((math.cos(CAR_HEADING), -math.sin(CAR_HEADING), 0.0))
        cx, cy = CRASH["contact"]
        q = Vector((pair.x, pair.y, 0.0)) - right * cx - fwd * cy
        _CRASH.update({"i": i, "lift": lift, "roll_deg": math.degrees(th), "car": (q.x, q.y, CAR_HEADING)})
    place_rig(r, fl, _CRASH["i"], _CRASH["lift"])
    place_car(C, *_CRASH["car"])
    bpy.context.view_layer.update()
    return _CRASH


# ------------------------------------------------------------------------------------------------ the ground under a wheel

def ground_z(xy) -> np.ndarray:
    """The ground's height at road points near the south-east corner: the road (the gutter pan 4 mm up), the curb's face (its
    profile), its top and the plaza behind it (6 in)."""
    from benchmarks.wide_turn import turn_world as TW
    d = TS.corner_dist(np.asarray(xy, float))
    offs = np.array([q[0] for q in TW.CURB_PROFILE])
    zs = np.array([q[1] for q in TW.CURB_PROFILE])
    over = np.interp(np.clip(-d, 0.0, offs[-1]), offs, zs)
    return np.where(d >= 0.0, np.where(d < G.GUTTER, 0.004, 0.0), np.where(-d > offs[-1], G.CURB_H, over))


def curb_raises(fl: dict, i: float) -> dict:
    """Each wheel end's raise where its tyres meet the curb (the tight turn): a tyre rests where its loaded circle first touches the
    ground under it (sampled along its rolling line and across its tread), the end at the higher of its two tyres."""
    o2, h2 = _mix(TS.trailer_origin, fl, i)
    F, h1 = _mix(TS.tractor_origin, fl, i)
    out = {}
    offs = np.linspace(-G.R_LOADED, G.R_LOADED, 21)
    lift_c = np.sqrt(np.clip(G.R_LOADED ** 2 - offs ** 2, 0.0, None))
    for name in ("trailer1R", "trailer2R", "drive1R", "drive2R", "steerR"):
        unit, x, y = _end_spot(name)
        org, h = (o2, float(h2)) if unit == "trailer" else (F, float(h1))
        tyres = (G.STEER_X,) if name.startswith("steer") else G.DUAL_X
        best = G.R_LOADED
        for xt in tyres:
            pts = [(xt + a, y + o) for a in (-G.TIRE_W / 2, 0.0, G.TIRE_W / 2) for o in offs]
            P = TS.to_road(org, h, pts)
            if float(TS.corner_dist(P).min()) > 0.0:
                continue
            z = ground_z(P).reshape(3, -1) + lift_c[None, :]
            best = max(best, float(z.max()))
        if best > G.R_LOADED + 1e-4:
            out[name] = best - G.R_LOADED
    return out


SUSP_UP = 0.09                                                 # how far a trailer axle can rise into its body (the tyres' tops
                                                               # clear the crossmembers by 0.11 m at ride height)


def curb_lift(fl: dict, i: float) -> dict | None:
    """The tight turn's lift for place_rig: each wheel end's raise on the curb, and when the trailer's right tandem rises more than
    its suspension takes, its body lifted the rest (rolled onto its left tandem, twisted so its front stays on the fifth wheel)."""
    raises = curb_raises(fl, i)
    if not raises:
        return None
    up = max(raises.get("trailer1R", 0.0), raises.get("trailer2R", 0.0))
    if up <= SUSP_UP:
        return {"ends": raises}
    roll, th = crash_roll(up - SUSP_UP)
    hubs = {k: G.R_LOADED + v for k, v in raises.items() if k.startswith("trailer")}
    ends = crash_end_raises(roll, hubs)
    ends.update({k: v for k, v in raises.items() if not k.startswith("trailer")})
    return {"trailer": roll, "ends": ends, "twist": (CRASH_AXIS["L"], CRASH_AXIS["u"], CRASH_AXIS["th"])}


# ------------------------------------------------------------------------------------------------ drawn on the road

TRACK_COLOURS = {"steer_in": (0.08, 0.42, 1.0), "drive_in": (1.0, 0.42, 0.04), "trailer_in": (1.0, 0.05, 0.03)}
TRACK_W = 0.20
DRAW_Z = 0.010                                                 # above the gutter pan (4 mm) and the paint (2.5 mm)


def _value_node(nt, name: str, v: float):
    n = nt.nodes.new("ShaderNodeValue")
    n.name = n.label = name
    n.outputs[0].default_value = v
    return n


def _math(nt, op: str, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for k, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def _attr(nt, name: str):
    n = nt.nodes.new("ShaderNodeAttribute")
    n.attribute_type = "GEOMETRY"
    n.attribute_name = name
    return n.outputs["Fac"]


def drawn_material(name: str, colour, strength: float, reveal: bool = True, alpha_attr: str | None = None, hatch: bool = False):
    """A glowing paint-marker line on the road: emission over a transparent ground, soft at its edges ("across": -1..1), drawn up to
    the value "reveal" of its "s" (and from "start"), brighter at the head; the whole faded by "opacity"."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1.0)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    opacity = _value_node(nt, "opacity", 1.0)
    edge = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", _attr(nt, "across"))), 0.30, clamp=True)
    a = _math(nt, "MULTIPLY", edge, opacity.outputs[0])
    k = _value_node(nt, "strength", strength).outputs[0]
    if reveal:
        sv = _attr(nt, "s")
        rv = _value_node(nt, "reveal", 1e9).outputs[0]
        st = _value_node(nt, "start", -1e9).outputs[0]
        shown = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", sv, rv), _math(nt, "GREATER_THAN", sv, st))
        a = _math(nt, "MULTIPLY", a, shown)
        head = _math(nt, "EXPONENT", _math(nt, "DIVIDE", _math(nt, "SUBTRACT", sv, rv), 0.9))     # e^((s - reveal) / 0.9)
        k = _math(nt, "MULTIPLY", k, _math(nt, "ADD", 1.0, _math(nt, "MULTIPLY", head, 1.6)))
    if alpha_attr:
        a = _math(nt, "MULTIPLY", a, _attr(nt, alpha_attr))
    if hatch:                                                  # diagonal stripes (the truck's room: no entry)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        diag = _math(nt, "ADD", sep.outputs[0], sep.outputs[1])
        stripe = _math(nt, "SINE", _math(nt, "MULTIPLY", diag, 2 * math.pi / 0.9))
        stripe = _math(nt, "ADD", 0.45, _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", stripe, 0.0), 0.55))
        a = _math(nt, "MULTIPLY", a, stripe)
    nt.links.new(k, em.inputs["Strength"])
    nt.links.new(a, mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mt


def _set_values(mt, **vals) -> None:
    for k, v in vals.items():
        n = mt.node_tree.nodes.get(k)
        if n is not None:
            n.outputs[0].default_value = float(v)


def _strip(name: str, P: np.ndarray, width: float, mat, s_vals=None, parent=None):
    """A flat strip along road points P (n, 2), on the ground (the curb's face and top included), each point's "s" and "across"."""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)
    L, Rr = P - nrm * width / 2, P + nrm * width / 2
    V = np.concatenate([L, Rr])
    Z = ground_z(V) + DRAW_Z
    n = len(P)
    verts = [(float(x), float(y), float(z)) for (x, y), z in zip(V, Z)]
    faces = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if s_vals is not None:
        a = me.attributes.new("s", "FLOAT", "POINT")
        a.data.foreach_set("value", np.concatenate([s_vals, s_vals]).astype(np.float32))
    b = me.attributes.new("across", "FLOAT", "POINT")
    b.data.foreach_set("value", np.concatenate([-np.ones(n), np.ones(n)]).astype(np.float32))
    me.materials.append(mat)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    o["part"] = "graphic"
    o.visible_shadow = False
    return o


def _resample(P: np.ndarray, s: np.ndarray, fine: np.ndarray, step: int = 5) -> np.ndarray:
    """Sample indices: every step-th, and every one where `fine` (near the curb's face: the strip must follow its profile)."""
    keep = np.zeros(len(P), bool)
    keep[::step] = True
    keep[-1] = True
    keep |= fine
    return np.flatnonzero(keep)


def tracks(path_name: str, which=("steer_in", "drive_in", "trailer_in"), s_from: float = 70.0) -> dict:
    """The wheels' tracks of one path as glowing strips on the road (each its own material: reveal it with set_track)."""
    fl = TS.path(path_name)
    out = {}
    for k in which:
        P = fl["wheels"][k]
        sel = fl["s"] >= s_from
        P, sv = P[sel], fl["s"][sel]
        d = TS.corner_dist(P)
        idx = _resample(P, sv, np.abs(d) < 0.25)
        mt = drawn_material(f"Track {path_name} {k}", TRACK_COLOURS[k], 7.0)
        out[k] = _strip(f"Track {path_name} {k}", P[idx], TRACK_W, mt, sv[idx])
        out[k].hide_render = True
    return out


def set_track(objs: dict, reveal: float | None, start: float = -1e9, opacity: float = 1.0) -> None:
    for o in objs.values():
        o.hide_render = reveal is None
        if reveal is not None:
            _set_values(o.data.materials[0], reveal=reveal, start=start, opacity=opacity)


def offtrack_fill(path_name: str, s_from: float = 80.0, s_to: float | None = None):
    """The area between the steer axle's inside track and the trailer tandem's (the ground the trailer cuts across that the cab never
    drove over): a translucent red sheet on the road, revealed like the tracks."""
    from mathutils.geometry import tessellate_polygon
    fl = TS.path(path_name)
    sv = fl["s"]
    sel = (sv >= s_from) & (sv <= (s_to if s_to is not None else sv[-1]))
    A, B = fl["wheels"]["steer_in"][sel], fl["wheels"]["trailer_in"][sel]
    ss = sv[sel]
    step = 10
    A, B, ss = A[::step], B[::step], ss[::step]
    ring = np.concatenate([A, B[::-1]])
    s_ring = np.concatenate([ss, ss[::-1]])
    tris = tessellate_polygon([[Vector((float(x), float(y), 0.0)) for x, y in ring]])
    Z = ground_z(ring) + DRAW_Z - 0.002
    me = bpy.data.meshes.new("Off-tracking")
    me.from_pydata([(float(x), float(y), float(z)) for (x, y), z in zip(ring, Z)], [], [tuple(t) for t in tris])
    a = me.attributes.new("s", "FLOAT", "POINT")
    a.data.foreach_set("value", s_ring.astype(np.float32))
    b = me.attributes.new("across", "FLOAT", "POINT")
    b.data.foreach_set("value", np.zeros(len(ring), np.float32))
    for f in me.polygons:
        if f.normal.z < 0:
            f.flip()
    mt = drawn_material("Off-tracking", (1.0, 0.10, 0.05), 1.6)
    me.materials.append(mt)
    me.update()
    o = bpy.data.objects.new("Off-tracking", me)
    bpy.context.collection.objects.link(o)
    o["part"] = "graphic"
    o.visible_shadow = False
    o.hide_render = True
    return o


GAP_X = (G.LANE + 0.18, G.HW - G.GUTTER - 0.06)                # the right lane between its line and the gutter pan
GAP_Y = (G.STOP_Y - 34.0, G.STOP_Y - 0.10)


def gap_sheet(name: str = "Gap", colour=(0.10, 1.0, 0.35), hatch: bool = False):
    """The right lane beside the jug-handled rig (the gap that looks like a lane): a grid on the road whose vertex "a" (set each frame
    by set_gap) fades it out where the rig stands on it."""
    nx, ny = 14, 150
    xs = np.linspace(*GAP_X, nx + 1)
    ys = np.linspace(*GAP_Y, ny + 1)
    X, Y = np.meshgrid(xs, ys)
    V = np.stack([X.ravel(), Y.ravel()], 1)
    Z = ground_z(V) + DRAW_Z + 0.001
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
             for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([(float(x), float(y), float(z)) for (x, y), z in zip(V, Z)], [], faces)
    # "across": the sheet's edges soft (-1 at the lane's sides and its ends, 0 inside)
    ex = np.clip(np.minimum(V[:, 0] - GAP_X[0], GAP_X[1] - V[:, 0]) / 0.45, 0.0, 1.0)
    ey = np.clip(np.minimum(V[:, 1] - GAP_Y[0], GAP_Y[1] - V[:, 1]) / 2.0, 0.0, 1.0)
    b = me.attributes.new("across", "FLOAT", "POINT")
    b.data.foreach_set("value", (1.0 - np.minimum(ex, ey) * 0.7 - 0.3 * (np.minimum(ex, ey) > 0.999)).astype(np.float32))
    a = me.attributes.new("a", "FLOAT", "POINT")
    a.data.foreach_set("value", np.ones(len(V), np.float32))
    mt = drawn_material(name, colour, 1.5, reveal=False, alpha_attr="a", hatch=hatch)
    me.materials.append(mt)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o["part"] = "graphic"
    o.visible_shadow = False
    o.hide_render = True
    o["xy"] = V.ravel().tolist()
    return o


def _rect_dist(P: np.ndarray, origin, h: float, x0, x1, y0, y1) -> np.ndarray:
    """Signed distance (+ outside) from road points to a rectangle in a unit's frame (x across, y forward) at origin heading h."""
    c, sn = math.cos(h), math.sin(h)
    dx, dy = P[:, 0] - origin[0], P[:, 1] - origin[1]
    lx, ly = dx * c - dy * sn, dx * sn + dy * c
    qx = np.maximum(x0 - lx, lx - x1)
    qy = np.maximum(y0 - ly, ly - y1)
    out = np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None))
    return np.where((qx <= 0) & (qy <= 0), np.maximum(qx, qy), out)


def set_gap(o, fl: dict | None, i: float | None, opacity: float = 1.0, car=None) -> None:
    """Fade the gap's sheet where the rig (and the car, if given: (x, y, h)) stands on it."""
    if opacity <= 0.0:
        o.hide_render = True
        return
    o.hide_render = False
    V = np.asarray(o["xy"], float).reshape(-1, 2)
    dist = np.full(len(V), 99.0)
    if fl is not None:
        o2, h2 = _mix(TS.trailer_origin, fl, i)
        F, h1 = _mix(TS.tractor_origin, fl, i)
        hw = G.TRAILER_W / 2 + 0.05
        dist = np.minimum(dist, _rect_dist(V, o2, float(h2), -hw, hw, -0.3, G.TRAILER_L))
        dist = np.minimum(dist, _rect_dist(V, F, float(h1), -G.TRACTOR_HALF_W, G.TRACTOR_HALF_W, -G.L1 - 1.6, G.TRACTOR_NOSE))
    if car is not None:
        dist = np.minimum(dist, _rect_dist(V, car[:2], car[2], -G.CAR_HALF_W, G.CAR_HALF_W, G.CAR_TAIL, G.CAR_NOSE))
    al = np.clip((dist - 0.10) / 0.55, 0.0, 1.0)
    o.data.attributes["a"].data.foreach_set("value", al.astype(np.float32))
    o.data.update()
    _set_values(o.data.materials[0], opacity=opacity)


# ------------------------------------------------------------------------------------------------ the sign and the blinkers

SIGN_BOX = ((0.33, 0.0172, 1.93), (0.83, 0.0194, 2.27))       # the plate on the right rear door (rig frame; the door's face at y 0.02)


def door_sign(r: dict) -> list:
    """A "CAUTION / THIS VEHICLE MAKES / WIDE RIGHT TURNS" plate on the right rear door, between its lock rods: white, a black border,
    the caution in red, the rest in black (Inter Black), the letters as meshes 0.3 mm proud of the plate."""
    root = r["trailer"]["root"]
    white = R.pbr("Sign white", (0.80, 0.80, 0.78), 0.38)
    R.micro(white, scale=400.0, bump=0.05, rough_var=0.25)
    black = R.pbr("Sign black", (0.012, 0.012, 0.012), 0.45)
    red = R.pbr("Sign red", (0.55, 0.015, 0.01), 0.42)
    (x0, y0, z0), (x1, y1, z1) = SIGN_BOX
    out = [RG.boxes("Sign plate", [SIGN_BOX], white, "sign", root, r=0.0008, seg=2)]
    yf = y0 - 0.0003
    bw = 0.007
    rim = [((x0 + 0.012, yf, z0 + 0.012), (x1 - 0.012, y0, z0 + 0.012 + bw)),
           ((x0 + 0.012, yf, z1 - 0.012 - bw), (x1 - 0.012, y0, z1 - 0.012)),
           ((x0 + 0.012, yf, z0 + 0.012), (x0 + 0.012 + bw, y0, z1 - 0.012)),
           ((x1 - 0.012 - bw, yf, z0 + 0.012), (x1 - 0.012, y0, z1 - 0.012))]
    out.append(RG.boxes("Sign border", rim, black, "sign", root))
    face = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # text's x along the door, its up the door's up, facing -y
    xm = (x0 + x1) / 2
    width = (x1 - x0) - 0.07
    for txt, z, size, mat in (("CAUTION", z1 - 0.080, 0.068, red), ("THIS VEHICLE MAKES", z0 + 0.162, 0.040, black),
                              ("WIDE RIGHT TURNS", z0 + 0.085, 0.052, black)):
        out.append(_text_mesh(f"Sign {txt.lower()}", txt, size, width, mat, root, Matrix.Translation((xm, yf, z)) @ face))
    return out


def _text_mesh(name, text, size, max_w, mat, parent, mb):
    from benchmarks.doorhandle import door_real as DR
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    try:
        cu.font = bpy.data.fonts.load(str(DR.ROOT / "assets/fonts/InterDisplay-Black.otf"), check_existing=True)
    except RuntimeError:
        pass
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude = 0.00015
    tmp = bpy.data.objects.new(name + " curve", cu)
    bpy.context.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    w = tmp.dimensions.x
    if w > max_w:
        cu.size = size * max_w / w
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp, do_unlink=True)
    me.materials.clear()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.matrix_basis = mb @ Matrix.Translation((0.0, 0.0, 0.00015))
    o["part"] = "sign"
    return o


BLINK_HZ = 1.5


def blinkers(r: dict) -> dict:
    """The right-hand turn signal: the trailer's right tail lamps, its right mid-turn lamp and the tractor's right tail lamp as meshes
    of their own with glowing lenses (their "blink" value set each frame)."""
    lit = {}
    red = bpy.data.materials["Red lens"].copy()
    red.name = "Red lens blinking"
    amber = bpy.data.materials["Amber lens"].copy()
    amber.name = "Amber lens blinking"
    for mt, col in ((red, (1.0, 0.03, 0.01)), (amber, (1.0, 0.38, 0.02))):
        b = mt.node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        v = _value_node(mt.node_tree, "blink", 0.0)
        k = _math(mt.node_tree, "MULTIPLY", v.outputs[0], 9.0)
        mt.node_tree.links.new(k, b.inputs["Emission Strength"])
        lit[mt.name] = mt
    for base, keep, mat in (("Tail lamps", lambda c: c.x > 0.0, red), ("Side markers", lambda c: c.x > 0.0 and c.y > 2.0, amber),
                            ("Tractor tail lamps", lambda c: c.x > 0.0, red)):
        o = bpy.data.objects[base]
        on = _split_mesh(o, keep, base + " R blink")
        rest = _split_mesh(o, lambda c, kp=keep: not kp(c), base)
        bpy.data.objects.remove(o, do_unlink=True)
        rest.name = base
        on.data.materials[0] = mat
    return lit


def set_blink(lit: dict, film_t: float, on: bool = True) -> float:
    """The blinkers at film time t (1.5 flashes a second, LEDs: on and off within a frame or so)."""
    ph = (film_t * BLINK_HZ) % 1.0
    v = (1.0 if ph < 0.5 else 0.0) if on else 0.0
    for mt in lit.values():
        _set_values(mt, blink=v)
    return v


def set_brakes(C: dict, on: bool) -> None:
    tail = bpy.data.materials.get("tail")
    if tail is not None and tail.use_nodes:
        tail.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0 if on else 0.0


def roll_car_wheels(C: dict, dist: float) -> None:
    for w in C["wheels"].values():
        n = w["node"]
        n.matrix_basis = Matrix.Translation(n.matrix_basis.translation) @ _rx(-dist / G.CAR_TYRE_R)
