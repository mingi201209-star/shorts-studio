"""EP.67 set (Blender): the rig that turns, the car that slips into the gap, and the crash (the trailer's tandem on the car's hood).

- The rig: EP.62's (wheel_off.rig: a white 53 ft van behind a red sleeper tractor), its tractor and trailer placed apart each frame
  from turn_sim (each at its own heading: the trailer pivots on the kingpin), the steer wheels turned to the path (Ackermann: each
  square to the line from the turn's centre), every wheel rolled by the distance its own contact point has travelled. A "WIDE RIGHT
  TURNS" sign on the trailer's left rear door.
- The car: the pinned CC0 sedan (scaled 0.85), deep blue metallic.
- The crash (frame 1 and the shots that lead to it): the trailer's right tandem up on the car's hood, the hood and the front end
  crushed under the duals (the sheet bent down round each tyre's tread and creased round the dent), the windshield cracked, the
  car's front pressed down on its springs, the trailer rolled onto its left duals.

Parts: car, car_wheel, glass, sign (the rest are the rig's own: trailer, tractor, glass, lamp, flap, susp, frame and the wheel ends')."""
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
    split_suspension(r)
    return r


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


def place_rig(r: dict, fl: dict, i: int, lift: dict | None = None) -> dict:
    """The tractor and the trailer at sample i of path fl; lift (the crash) raises and rolls the trailer and its tandem's ends:
    {"trailer": 4x4 extra transform in the trailer's frame, "ends": {name: z raise}}."""
    o2, h2 = TS.trailer_origin(fl, i)
    F, h1 = TS.tractor_origin(fl, i)
    extra = (lift or {}).get("trailer", Matrix.Identity(4))
    r["trailer"]["root"].matrix_basis = Matrix.Translation((o2[0], o2[1], 0.0)) @ _rz(-h2) @ extra
    r["tractor"]["root"].matrix_basis = Matrix.Translation((F[0], F[1], 0.0)) @ _rz(-h1)
    dl, dr = ackermann(fl, i)
    raises = (lift or {}).get("ends", {})
    for name, e in r["ends"].items():
        unit, x, y = _end_spot(name)
        dist = wheel_distance(fl, i, unit, x, y)
        roll = dist / G.R_LOADED
        e["spin"].matrix_basis = _rx(roll if name.endswith("L") else -roll)
        mb = e["mb0"]
        if name in STEER_ENDS:
            d = dl if name.endswith("L") else dr
            t = mb.to_translation()
            mb = Matrix.Translation(t) @ _rz(-d) @ Matrix.Translation(-t) @ mb
        if name in raises:
            mb = Matrix.Translation((0.0, 0.0, raises[name])) @ mb
        e["root"].matrix_basis = mb
    articulate(r, raises)
    return {"h1": h1, "h2": h2, "steer": (dl, dr), "F": F, "o2": o2}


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
    return rot(th), th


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
