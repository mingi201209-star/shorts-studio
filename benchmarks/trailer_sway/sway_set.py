"""EP.64 set (Blender): the cherry sedan with a hitch, the small travel trailer it tows, the one heavy box, the friction-pad
coupling and the brake controller.

- The car: the pinned CC0 sedan (radiator_cap.cap_set.car_load: cherry paint). Under its rear bumper a 2 in receiver, a ball mount
  with a rise and a 2 in ball (sway_geom.BALL, RECEIVER). Its tail lamps light when it brakes.
- The trailer, built in its own frame (sway_geom: the road under the ball's centre at the origin, +y towards the car, +x its right):
  a 16 ft white fibreglass shell (a loft of rounded sections: a big radius over the front, smaller at the back; its windows, the
  door and a two-colour stripe are in the shell's material, so they sit flush as a moulded shell's do), the wheel wells cut into
  its sides, a frame, a torsion axle and two 14 in wheels, the A-frame tongue with its coupler, a tongue jack and two propane
  bottles, tail lamps, side markers, a roof air conditioner and a vent; inside (seen when the shell turns to glass) a floor, the
  front locker, the galley and the bed's base. No lettering anywhere.
- The box: a 200 lb wooden crate (sway_geom.BOX) on the floor, at BOX_FRONT or BOX_BACK.
- The friction-pad coupling (shown in line 8 in place of the plain coupler): a longer head with a lever on top and a pad on each
  side of the ball, two more front and back (its cut-away shows them gripping the ball).
- The brake controller (line 10, a studio shot): a small dash unit with a slide lever along its bottom edge and a row of lamps.

Every mesh carries "part": car, hitch, trailer, wheel, coupler, glass (none: the glass is in the shell), interior, box, pads,
controller. The trailer's nodes: root (the ball's centre on the road), spin nodes for its wheels."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.radiator_cap import cap_set as CS
from benchmarks.trailer_sway import sway_geom as g
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_geom as WG
from benchmarks.wheel_off import wheel_set as S

_n, _l = S._n, S._l

# the shell's shape (the trailer's frame)
Y0, Y1 = g.BODY_Y0, g.BODY_Y1                     # the front wall and the back wall (at their flat parts)
ZB, ZT = g.BODY_Z0, g.BODY_Z1
HALF = g.BODY_W / 2
R_FRONT_TOP, R_BACK_TOP = 0.95, 0.55              # the roof's edge over the front and the back (side view)
R_FRONT_LOW, R_BACK_LOW = 0.22, 0.18              # the bottom edges
R_PLAN_FRONT, R_PLAN_BACK = 0.42, 0.34            # the corners seen from above
R_SEC_TOP, R_SEC_LOW = 0.36, 0.10                 # the cross-section's corners (the roof's sides, the floor's)
WELL_R = 0.405                                    # the wheel wells' arches (over the 0.333 tyre)
AXLE_Y = -g.AXLE_E
WHEEL_X = g.TRAILER_TRACK
COUPLER_Y = (-0.26, 0.055)                        # the coupler's housing along y (its nose ahead of the ball)


# ------------------------------------------------------------------------------------------------ small helpers

def _m(mt, op, a, b=None, clamp=False):
    """A math node on sockets or numbers; returns its output."""
    n = mt.node_tree.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            mt.node_tree.links.new(v, n.inputs[i])
    return n.outputs[0]


def _mixc(mt, fac, a, b):
    """Colour mix: a where fac is 0, b where 1 (a and b sockets or RGB tuples)."""
    mx = _n(mt, "ShaderNodeMix", data_type="RGBA")
    for idx, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            mx.inputs[idx].default_value = (*v[:3], 1)
        else:
            _l(mt, v, mx.inputs[idx])
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = fac
    else:
        _l(mt, fac, mx.inputs[0])
    return mx.outputs[2]


def _mixf(mt, fac, a, b):
    """Float mix: a + (b - a) fac."""
    return _m(mt, "ADD", a if not isinstance(a, (int, float)) else float(a),
              _m(mt, "MULTIPLY", fac, _m(mt, "SUBTRACT", b, a)))


def _rr_sdf(mt, u, v, cu, cv, hu, hv, r):
    """The signed distance (m) from a rounded rectangle (centre cu, cv; half sizes hu, hv; corner radius r) in the (u, v) plane."""
    du = _m(mt, "ADD", _m(mt, "ABSOLUTE", _m(mt, "SUBTRACT", u, cu)), r - hu)
    dv = _m(mt, "ADD", _m(mt, "ABSOLUTE", _m(mt, "SUBTRACT", v, cv)), r - hv)
    ou, ov = _m(mt, "MAXIMUM", du, 0.0), _m(mt, "MAXIMUM", dv, 0.0)
    outside = _m(mt, "SQRT", _m(mt, "ADD", _m(mt, "MULTIPLY", ou, ou), _m(mt, "MULTIPLY", ov, ov)))
    inside = _m(mt, "MINIMUM", _m(mt, "MAXIMUM", du, dv), 0.0)
    return _m(mt, "SUBTRACT", _m(mt, "ADD", outside, inside), r)


def _emissive(name, colour, base=(0.3, 0.02, 0.02), rough=0.25, strength=0.0):
    mt = R.pbr(name, base, rough, 0.0, Coat_Weight=1.0, Coat_Roughness=0.02)
    b = R.bsdf(mt)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength
    return mt


def set_emission(mt, strength: float) -> None:
    R.bsdf(mt).inputs["Emission Strength"].default_value = strength


# ------------------------------------------------------------------------------------------------ materials

def shell_mat(name="Trailer gel coat"):
    """The shell: a warm white gel coat (glossy, a faint orange peel), a two-colour stripe round its waist, the windows (black-tinted
    glass in black gaskets), the door's seam and its window, all by the surface's position in the trailer's frame. A value node
    "X-ray" turns the whole shell to a glass ghost (the box inside it shows)."""
    mt = R.pbr(name, (0.86, 0.84, 0.80), 0.22, 0.0, Coat_Weight=0.6, Coat_Roughness=0.06)
    b = R.bsdf(mt)
    tc = _n(mt, "ShaderNodeTexCoord")
    sp = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, tc.outputs["Object"], sp.inputs[0])
    sn = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, tc.outputs["Normal"], sn.inputs[0])
    x, y, z = sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]
    nx, ny = sn.outputs["X"], sn.outputs["Y"]
    # the stripe: a teal band and a thin orange one under it, all the way round
    band = _m(mt, "MULTIPLY", _m(mt, "GREATER_THAN", z, 1.06), _m(mt, "LESS_THAN", z, 1.16))
    thin = _m(mt, "MULTIPLY", _m(mt, "GREATER_THAN", z, 0.985), _m(mt, "LESS_THAN", z, 1.025))
    col = _mixc(mt, band, (0.86, 0.84, 0.80), (0.035, 0.27, 0.30))
    col = _mixc(mt, thin, col, (0.85, 0.30, 0.05))
    # the windows: (selector, u, v, centre u, centre v, half u, half v, radius)
    right = _m(mt, "GREATER_THAN", nx, 0.55)
    left = _m(mt, "LESS_THAN", nx, -0.55)
    front = _m(mt, "GREATER_THAN", ny, 0.35)
    back = _m(mt, "LESS_THAN", ny, -0.45)
    wins = [(left, y, z, -2.30, 1.62, 0.52, 0.27, 0.11), (left, y, z, -5.10, 1.62, 0.48, 0.27, 0.11),
            (right, y, z, -1.78, 1.62, 0.26, 0.27, 0.10), (right, y, z, -5.10, 1.62, 0.48, 0.27, 0.11),
            (right, y, z, -2.63, 1.70, 0.17, 0.21, 0.07),                      # the door's window
            (front, x, z, 0.0, 2.03, 0.62, 0.20, 0.10), (back, x, z, 0.0, 1.66, 0.46, 0.20, 0.09)]
    glass = ring = None
    for sel, u, v, cu, cv, hu, hv, r in wins:
        d = _rr_sdf(mt, u, v, cu, cv, hu, hv, r)
        w = _m(mt, "MULTIPLY", sel, _m(mt, "LESS_THAN", d, 0.0))
        rg = _m(mt, "MULTIPLY", sel, _m(mt, "LESS_THAN", _m(mt, "ABSOLUTE", _m(mt, "SUBTRACT", d, 0.009)), 0.010))
        glass = w if glass is None else _m(mt, "MAXIMUM", glass, w)
        ring = rg if ring is None else _m(mt, "MAXIMUM", ring, rg)
    # the door's seam (a dark line) and its handle's escutcheon
    dd = _rr_sdf(mt, y, z, -2.63, 1.40, 0.34, 0.77, 0.12)
    seam = _m(mt, "MULTIPLY", right, _m(mt, "LESS_THAN", _m(mt, "ABSOLUTE", dd), 0.0035))
    col = _mixc(mt, glass, col, (0.012, 0.014, 0.016))
    col = _mixc(mt, ring, col, (0.02, 0.02, 0.021))
    col = _mixc(mt, seam, col, (0.05, 0.05, 0.05))
    _l(mt, col, b.inputs["Base Color"])
    rough = _mixf(mt, glass, 0.22, 0.03)
    rough = _mixf(mt, ring, rough, 0.55)
    _l(mt, rough, b.inputs["Roughness"])
    # a faint orange peel on the gel coat
    nz = _n(mt, "ShaderNodeTexNoise", Scale=180.0, Detail=3.0)
    _l(mt, tc.outputs["Object"], nz.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.04, Distance=0.001)
    _l(mt, nz.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    _xray(mt, b)
    return mt


def _xray(mt, b, colour=(0.55, 0.85, 1.0)):
    """Mix the material's surface into a glass ghost by a value node named "X-ray" (0: solid, 1: ghost): clear, its edges glowing."""
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.2
    edge = _m(mt, "POWER", lw.outputs["Facing"], 3.0)
    _l(mt, _m(mt, "MULTIPLY", edge, 1.6), em.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0])
    nt.links.new(em.outputs[0], ad.inputs[1])
    mx = nt.nodes.new("ShaderNodeMixShader")
    v = nt.nodes.new("ShaderNodeValue")
    v.name = "X-ray"
    v.outputs[0].default_value = 0.0
    nt.links.new(v.outputs[0], mx.inputs["Fac"])
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(ad.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


def set_xray(mt, f: float) -> None:
    mt.node_tree.nodes["X-ray"].outputs[0].default_value = f


def crate_mat(name="Crate wood"):
    """Pine boards (a grain along the boards, darker knots), an orange glow mixed in by "Emission Strength" (the reveal)."""
    mt = R.pbr(name, (0.62, 0.43, 0.24), 0.62, 0.0)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    wave = _n(mt, "ShaderNodeTexWave", Scale=3.0, Distortion=6.0, Detail=3.0)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    _l(mt, co, wave.inputs["Vector"])
    col = _mixc(mt, _m(mt, "MULTIPLY", wave.outputs["Fac"], 0.55), (0.66, 0.47, 0.27), (0.42, 0.26, 0.12))
    _l(mt, col, b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (1.0, 0.42, 0.06, 1)
    b.inputs["Emission Strength"].default_value = 0.0
    return mt


def materials() -> dict:
    M = {}
    M["shell"] = shell_mat()
    M["tyre"] = S.rubber("Trailer tyre rubber")
    M["wheel"] = VS.coated("Wheel silver", (0.62, 0.63, 0.64), rough=0.35, metal=0.8, flake=False)
    M["hubcap"] = VS.coated("Hub cap chrome", (0.86, 0.86, 0.88), rough=0.08, metal=1.0, flake=False)
    M["frame"] = VS.coated("Frame black", (0.03, 0.03, 0.032), rough=0.5, metal=0.15, flake=False)
    M["galv"] = VS.coated("Galvanised", (0.55, 0.56, 0.56), rough=0.45, metal=0.85, flake=False)
    M["steel"] = VS.coated("Hitch steel", (0.07, 0.07, 0.075), rough=0.38, metal=0.6, flake=False)
    M["ball"] = VS.coated("Ball chrome", (0.90, 0.90, 0.92), rough=0.06, metal=1.0, flake=False)
    M["well"] = R.pbr("Wheel well black", (0.02, 0.02, 0.021), 0.7, 0.0)
    M["propane"] = R.pbr("Propane white", (0.80, 0.80, 0.78), 0.35, 0.1, Coat_Weight=0.4)
    M["brass"] = VS.coated("Valve brass", (0.75, 0.55, 0.25), rough=0.3, metal=1.0, flake=False)
    M["tail"] = _emissive("Trailer tail lamp", (1.0, 0.02, 0.01), base=(0.35, 0.015, 0.01))
    M["amber"] = _emissive("Trailer marker amber", (1.0, 0.35, 0.02), base=(0.55, 0.22, 0.02), strength=0.6)
    M["ac"] = R.pbr("Roof unit white", (0.80, 0.79, 0.76), 0.4, 0.0)
    M["grille"] = R.pbr("Vent grey", (0.12, 0.12, 0.12), 0.6, 0.0)
    M["floor"] = R.pbr("Floor vinyl", (0.36, 0.30, 0.24), 0.5, 0.0)
    M["cabinet"] = R.pbr("Cabinet birch", (0.62, 0.50, 0.36), 0.45, 0.0)
    M["cushion"] = R.pbr("Cushion blue", (0.10, 0.18, 0.30), 0.8, 0.0)
    M["crate"] = crate_mat()
    M["pad"] = _emissive("Friction pad", (1.0, 0.40, 0.05), base=(0.12, 0.10, 0.09), rough=0.7)
    M["head"] = VS.coated("Coupling head red", (0.40, 0.025, 0.02), rough=0.3, metal=0.3, flake=False)
    M["plastic"] = R.pbr("Controller plastic", (0.02, 0.02, 0.022), 0.45, 0.0)
    M["led_red"] = _emissive("LED red", (1.0, 0.03, 0.01), base=(0.08, 0.0, 0.0))
    M["led_green"] = _emissive("LED green", (0.05, 1.0, 0.25), base=(0.0, 0.05, 0.0))
    M["knob"] = VS.coated("Lever grey", (0.30, 0.30, 0.32), rough=0.35, metal=0.4, flake=False)
    for k in ("crate", "frame", "galv", "steel", "tyre", "wheel", "floor", "cabinet", "cushion", "propane", "well"):
        pass
    return M


# ------------------------------------------------------------------------------------------------ the shell

def _arc_in(s: float, rad: float) -> float:
    """How far a rounded edge of radius rad has come in at distance s from the end (0 at s >= rad, rad at s = 0)."""
    s = min(max(s, 0.0), rad)
    return rad - math.sqrt(max(rad * rad - (rad - s) ** 2, 0.0))


def _section(y: float, n: int = 72):
    """The shell's cross-section at y: a rounded rectangle (its half-width, bottom and top come in at the ends)."""
    sf, sb = Y0 - y, y - Y1                       # distance from the front and from the back wall
    a = HALF - _arc_in(sf, R_PLAN_FRONT) - _arc_in(sb, R_PLAN_BACK)
    zt = ZT - _arc_in(sf, R_FRONT_TOP) - _arc_in(sb, R_BACK_TOP)
    zb = ZB + _arc_in(sf, R_FRONT_LOW) + _arc_in(sb, R_BACK_LOW)
    crown = 0.05 * min(1.0, sf / 1.2, sb / 0.8)  # the roof's crown, fading at the ends
    rt = min(R_SEC_TOP, 0.45 * (zt - zb), 0.9 * a)
    rb = min(R_SEC_LOW, 0.3 * (zt - zb), 0.9 * a)
    pts = []
    k = n // 4
    for cx, cz, r, a0 in ((a - rt, zt - rt, rt, 0.0), (-a + rt, zt - rt, rt, 90.0), (-a + rb, zb + rb, rb, 180.0),
                          (a - rb, zb + rb, rb, 270.0)):
        for i in range(k):
            ang = math.radians(a0 + 90.0 * i / (k - 1))
            px, pz = cx + r * math.cos(ang), cz + r * math.sin(ang)
            if pz > zt - rt - 1e-9:
                pz += crown * max(0.0, 1.0 - (px / max(a, 1e-3)) ** 2)
            pts.append((px, y, pz))
    return pts


def shell_sections():
    ys = []
    for e, rad, sign in ((Y0, max(R_FRONT_TOP, R_PLAN_FRONT), -1.0), (Y1, max(R_BACK_TOP, R_PLAN_BACK), 1.0)):
        for i in range(18):
            u = (i / 17.0) ** 1.6
            ys.append(e + sign * (0.004 + u * (rad - 0.004)))
    ys += list(np.linspace(Y0 - R_FRONT_TOP, Y1 + R_BACK_TOP, 30)[1:-1])
    ys = sorted(set(round(v, 5) for v in ys), reverse=True)
    return [_section(y) for y in ys]


def shell(M, parent):
    o = RG.loft("Trailer shell", shell_sections(), [M["shell"], M["well"]], "trailer", parent, sharp=60.0)
    # the wheel wells: arches over the tyres, cut through the shell's lower sides
    cutters = []
    for sx in (-1, 1):
        c = bpy.data.objects.new(f"Well cutter {sx}", bpy.data.meshes.new(f"Well cutter {sx}"))
        bpy.context.collection.objects.link(c)
        bm = bmesh.new()
        geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=WELL_R, radius2=WELL_R, depth=0.62)
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        for v in geom["verts"]:
            v.co = rot @ v.co + Vector((sx * 0.985, AXLE_Y, g.TRAILER_TYRE_R))
        bm.to_mesh(c.data)
        bm.free()
        c.data.materials.append(M["well"])
        c.parent = parent
        cutters.append(c)
    bpy.context.view_layer.update()
    RG.boolean_cut(o, cutters)
    return o


# ------------------------------------------------------------------------------------------------ the running gear

def wheel(M, parent, sx: int) -> dict:
    """A 14 in silver steel wheel on an ST205/75R14 tyre, its hub cap; spins about x on its node."""
    node = VS.empty(f"Trailer wheel {sx}", parent=parent, mb=Matrix.Translation((sx * WHEEL_X, AXLE_Y, g.TRAILER_TYRE_R)))
    node["part"] = "wheel"
    rt, w = g.TRAILER_TYRE_R, g.TRAILER_TYRE_W
    rim = 0.178                                      # 14 in bead seat
    prof = [(rim + 0.004, -w * 0.42), (rim + 0.02, -w * 0.5), (rt - 0.05, -w * 0.52), (rt - 0.018, -w * 0.47), (rt, -w * 0.36),
            (rt + 0.0005, 0.0), (rt, w * 0.36), (rt - 0.018, w * 0.47), (rt - 0.05, w * 0.52), (rim + 0.02, w * 0.5),
            (rim + 0.004, w * 0.42)]
    tyre = S.obj(f"Trailer tyre {sx}", WG.revolve(prof + [(rim + 0.004, -w * 0.42)], n=72), [M["tyre"]], "wheel", node)
    tyre.matrix_basis = Matrix.Scale(sx, 4, (1, 0, 0)) if sx < 0 else Matrix.Identity(4)
    # the wheel: the rim's barrel and its flanges, the disc dished out to the hub, five nuts
    rp = [(rim + 0.012, -w * 0.45), (rim, -w * 0.40), (rim - 0.008, -w * 0.30), (rim - 0.008, w * 0.30), (rim, w * 0.40),
          (rim + 0.012, w * 0.45), (rim + 0.004, w * 0.46), (rim - 0.006, w * 0.42), (rim - 0.016, w * 0.30), (0.12, w * 0.24),
          (0.07, w * 0.30), (0.045, w * 0.30), (0.045, w * 0.22), (0.07, w * 0.20), (0.12, w * 0.15), (rim - 0.02, w * 0.22),
          (rim - 0.02, -w * 0.40), (rim + 0.004, -w * 0.46)]
    disc = S.obj(f"Trailer wheel disc {sx}", WG.revolve(rp + [rp[0]], n=72), [M["wheel"]], "wheel", node, sharp=30.0)
    cap = S.obj(f"Trailer hub cap {sx}", WG.revolve([(0.0, w * 0.30), (0.04, w * 0.30), (0.038, w * 0.36), (0.02, w * 0.40),
                                                     (0.0, w * 0.41), (0.0, w * 0.30)], n=48), [M["hubcap"]], "wheel", node)
    nuts = RG.cyls(f"Trailer wheel nuts {sx}", [((w * 0.31, 0.095 * math.cos(a), 0.095 * math.sin(a)), (1, 0, 0), 0.011, 0.022)
                                               for a in [math.radians(90 + 72 * k) for k in range(5)]], M["hubcap"], "wheel", node,
                   seg=6)
    for o in (disc, cap, nuts):
        if sx < 0:
            o.matrix_basis = Matrix.Scale(-1, 4, (1, 0, 0))
    return {"node": node, "parts": [tyre, disc, cap, nuts]}


def running_gear(M, parent) -> list:
    parts = []
    # two frame rails under the shell (3 in channels) from the A-frame's root to the back, and crossmembers
    rails = [((sx * 0.56 - 0.038, -6.02, 0.405), (sx * 0.56 + 0.038, -1.30, 0.505)) for sx in (-1, 1)]
    xm = [((-0.60, y - 0.03, 0.43), (0.60, y + 0.03, 0.50)) for y in (-1.45, -2.7, -5.2, -5.95)]
    parts.append(RG.boxes("Trailer frame", rails + xm, M["frame"], "trailer", parent))
    # the torsion axle: a square tube across, two trailing arms down to the spindles
    parts.append(RG.boxes("Torsion axle", [((-0.62, AXLE_Y + 0.12, 0.39), (0.62, AXLE_Y + 0.22, 0.47))], M["frame"], "trailer", parent,
                          r=0.008))
    arms = []
    for sx in (-1, 1):
        x0 = sx * 0.66
        arms.append(((x0 - 0.035, AXLE_Y - 0.01, 0.30), (x0 + 0.035, AXLE_Y + 0.19, 0.37)))
    parts.append(RG.boxes("Torsion arms", arms, M["frame"], "trailer", parent, r=0.01))
    parts.append(RG.cyls("Spindles", [((sx * 0.70, AXLE_Y, g.TRAILER_TYRE_R), (1, 0, 0), 0.04, 0.08) for sx in (-1, 1)], M["steel"],
                         "trailer", parent))
    # a bumper across the back (a square tube) on two brackets
    parts.append(RG.boxes("Rear bumper", [((-0.92, Y1 - 0.13, 0.42), (0.92, Y1 - 0.05, 0.50)),
                                          ((-0.6, Y1 - 0.07, 0.43), (-0.54, -6.02, 0.49)), ((0.54, Y1 - 0.07, 0.43), (0.6, -6.02, 0.49))],
                          M["galv"], "trailer", parent, r=0.006))
    return parts


def tongue(M, parent) -> dict:
    """The A-frame (two channels from the frame's front to the coupler), the coupler on the ball, the jack, two propane bottles."""
    parts = []
    tip_y, root_y = COUPLER_Y[0] + 0.02, -1.32
    specs = []
    for sx in (-1, 1):
        a = Vector((sx * 0.07, tip_y, 0.395))
        b = Vector((sx * 0.56, root_y, 0.455))
        d = b - a
        L = d.length
        yaw = math.atan2(d.x, d.y)
        pitch = math.atan2(d.z, math.hypot(d.x, d.y))
        M4 = Matrix.Translation(a) @ Matrix.Rotation(-yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "X")
        specs.append(((-0.038, 0.0, -0.05), (0.038, L, 0.05), M4))
    parts.append(RG.boxes("A-frame", specs, M["frame"], "trailer", parent, r=0.004))
    parts.append(RG.boxes("A-frame plates", [((-0.30, -0.62, 0.43), (0.30, -0.50, 0.445)),        # the jack's plate
                                              ((-0.38, -1.20, 0.43), (0.38, -0.82, 0.445))],        # the bottles' tray
                          M["frame"], "trailer", parent, r=0.003))
    # the coupler: a cast housing over the ball (its socket clear of the ball by a millimetre), its latch lever on top
    cz = g.BALL[2]
    housing = RG.boxes("Coupler housing", [((-0.058, COUPLER_Y[0], cz - 0.012), (0.058, COUPLER_Y[1] - 0.04, cz + 0.055))],
                       M["galv"], "coupler", parent, r=0.012, seg=3)
    nose = RG.cyls("Coupler nose", [((0.0, COUPLER_Y[1] - 0.045, cz + 0.022), (0, 0, 1), 0.050, 0.066)], M["galv"], "coupler", parent,
                   seg=40, r_bevel=0.008)
    sock = bpy.data.objects.new("Socket cutter", bpy.data.meshes.new("Socket cutter"))
    bpy.context.collection.objects.link(sock)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=g.BALL_R + 0.0012)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, cz))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.019, radius2=0.019, depth=0.06,
                          matrix=Matrix.Translation((0.0, 0.0, cz - 0.03)))
    bm.to_mesh(sock.data)
    bm.free()
    sock.parent = parent
    nose.data.materials.append(M["galv"])
    bpy.context.view_layer.update()
    RG.boolean_cut(nose, [sock])
    lever = RG.boxes("Coupler latch", [((-0.016, -0.17, cz + 0.055), (0.016, -0.02, cz + 0.075))], M["steel"], "coupler", parent, r=0.006)
    parts += [housing, nose, lever]
    # the tongue jack: a tube on the plate, its crank on top, a small foot (raised for the road)
    jy = -0.56
    parts.append(RG.cyls("Tongue jack", [((0.0, jy, 0.62), (0, 0, 1), 0.032, 0.40), ((0.0, jy, 0.33), (0, 0, 1), 0.024, 0.24),
                                          ((0.0, jy, 0.835), (0, 0, 1), 0.04, 0.03)], M["galv"], "trailer", parent))
    parts.append(RG.boxes("Jack crank", [((-0.006, jy - 0.006, 0.85), (0.006, jy + 0.006, 0.92)),
                                         ((-0.006, jy, 0.912), (0.006, jy + 0.16, 0.924)),
                                         ((-0.012, jy + 0.15, 0.85), (0.012, jy + 0.17, 0.918))], M["steel"], "trailer", parent))
    parts.append(RG.cyls("Jack foot", [((0.0, jy, 0.205), (0, 0, 1), 0.05, 0.012)], M["steel"], "trailer", parent))
    # two 20 lb propane bottles on the tray, their valves and collars
    prof = [(0.0, 0.0), (0.145, 0.0), (0.152, 0.02), (0.152, 0.38), (0.13, 0.43), (0.06, 0.46), (0.03, 0.47), (0.0, 0.47)]
    for sx in (-1, 1):
        b = S.obj(f"Propane bottle {sx}", WG.revolve(prof + [(0.0, 0.0)], n=48), [M["propane"]], "trailer", parent)
        b.matrix_basis = Matrix.Translation((sx * 0.175, -1.01, 0.447)) @ Matrix.Rotation(math.radians(-90), 4, "Y")
        parts.append(b)
        parts.append(RG.cyls(f"Propane valve {sx}", [((sx * 0.175, -1.01, 0.945), (0, 0, 1), 0.018, 0.05)], M["brass"], "trailer",
                             parent))
        parts.append(RG.cyls(f"Propane collar {sx}", [((sx * 0.175, -1.01, 1.0), (0, 0, 1), 0.075, 0.012)], M["propane"], "trailer",
                             parent))
    return {"parts": parts, "coupler": [housing, nose, lever]}


def lamps(M, parent) -> dict:
    """Tail lamps on the back wall, amber markers at the front corners, red ones at the back."""
    tails = []
    for sx in (-1, 1):
        o = RG.boxes(f"Trailer tail lamp {sx}", [((sx * 0.56 - 0.07, Y1 - 0.012, 0.93), (sx * 0.56 + 0.07, Y1 + 0.02, 1.03))],
                     M["tail"], "trailer", parent, r=0.012)
        tails.append(o)
    marks = []
    for sx in (-1, 1):
        marks.append(RG.boxes(f"Front marker {sx}", [((sx * (HALF - 0.02) - 0.012, -1.62, 0.86), (sx * (HALF - 0.02) + 0.012, -1.56, 0.92))],
                              M["amber"], "trailer", parent, r=0.006))
    return {"tails": tails, "marks": marks}


def roof(M, parent) -> list:
    parts = [RG.boxes("Roof air conditioner", [((-0.36, -3.95, ZT + 0.02), (0.36, -3.05, ZT + 0.30))], M["ac"], "trailer", parent,
                      r=0.07, seg=4),
             RG.boxes("Air conditioner vents", [((-0.37, -3.9 + 0.12 * k, ZT + 0.10), (0.37, -3.86 + 0.12 * k, ZT + 0.22))
                                                for k in range(7)], M["grille"], "trailer", parent),
             RG.cyls("Roof vent", [((0.0, -5.35, ZT - 0.02), (0, 0, 1), 0.20, 0.10)], M["ac"], "trailer", parent, seg=32, r_bevel=0.02)]
    return parts


def interior(M, parent) -> list:
    """What the glass shell shows: the floor, the front locker (a bench box), the galley along the left side, the bed's base at
    the back. The centre aisle is left clear for the box at either end."""
    fz = ZB + 0.06
    parts = [RG.boxes("Floor", [((-0.88, Y1 + 0.20, ZB + 0.02), (0.88, Y0 - 0.20, fz))], M["floor"], "interior", parent)]
    parts.append(RG.boxes("Galley", [((-0.92, -3.55, fz), (-0.40, -2.30, 0.95))], M["cabinet"], "interior", parent, r=0.01))
    parts.append(RG.boxes("Bench left", [((-0.90, -2.05, fz), (-0.42, -1.45, 0.98))], M["cabinet"], "interior", parent, r=0.01))
    parts.append(RG.boxes("Bench right", [((0.42, -2.05, fz), (0.90, -1.45, 0.98))], M["cabinet"], "interior", parent, r=0.01))
    parts.append(RG.boxes("Cushions", [((-0.90, -2.05, 0.98), (-0.42, -1.45, 1.08)), ((0.42, -2.05, 0.98), (0.90, -1.45, 1.08))],
                          M["cushion"], "interior", parent, r=0.03))
    parts.append(RG.boxes("Bed base", [((-0.92, -5.30, fz), (-0.40, -4.45, 0.92)), ((0.40, -5.30, fz), (0.92, -4.45, 0.92))],
                          M["cabinet"], "interior", parent, r=0.01))
    return parts


def crate(M, parent) -> dict:
    """The 200 lb box: a crate of pine boards (four slats a side, battens at the corners); its node sits on the floor."""
    node = VS.empty("Box node", parent=parent)
    bx, by, bz = g.BOX
    specs = []
    for k in range(4):                                # the side boards (a 4 mm gap between them)
        z0 = k * bz / 4 + 0.002
        z1 = (k + 1) * bz / 4 - 0.002
        specs += [((-bx / 2, -by / 2, z0), (-bx / 2 + 0.018, by / 2, z1)), ((bx / 2 - 0.018, -by / 2, z0), (bx / 2, by / 2, z1)),
                  ((-bx / 2 + 0.018, -by / 2, z0), (bx / 2 - 0.018, -by / 2 + 0.018, z1)),
                  ((-bx / 2 + 0.018, by / 2 - 0.018, z0), (bx / 2 - 0.018, by / 2, z1))]
    specs.append(((-bx / 2 + 0.018, -by / 2 + 0.018, bz - 0.02), (bx / 2 - 0.018, by / 2 - 0.018, bz)))       # the lid
    specs.append(((-bx / 2 + 0.018, -by / 2 + 0.018, 0.0), (bx / 2 - 0.018, by / 2 - 0.018, 0.02)))            # the bottom
    body = RG.boxes("Crate", specs, M["crate"], "box", node, r=0.002)
    bat = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            bat.append(((sx * bx / 2 - (0.03 if sx > 0 else -0.0) - (0.0 if sx > 0 else 0.0) + (-0.012 if sx > 0 else 0.0),
                         sy * by / 2 + (-0.012 if sy > 0 else 0.0), 0.0),
                        (sx * bx / 2 + (0.0 if sx > 0 else 0.012) + (0.0 if sx > 0 else 0.0), sy * by / 2 + (0.0 if sy > 0 else 0.012), bz)))
    battens = RG.boxes("Crate battens", [((min(a[0], b[0]), min(a[1], b[1]), a[2]), (max(a[0], b[0]), max(a[1], b[1]), b[2]))
                                         for a, b in bat], M["crate"], "box", node, r=0.002)
    return {"node": node, "parts": [body, battens]}


def place_box(T, box_y: float) -> None:
    T["box"]["node"].matrix_basis = Matrix.Translation((0.0, box_y, g.BOX_Z - g.BOX[2] / 2))


# ------------------------------------------------------------------------------------------------ the friction-pad coupling

def stabiliser(M, parent) -> dict:
    """The friction-pad coupling's head (in place of the plain coupler): a longer red housing over the ball, its clamping lever on
    top, a round pad housing either side; inside, four pads round the ball (front, back, left, right), each 1.5 mm off it until
    clamped (the renderer closes them to 0.3 mm)."""
    cz = g.BALL[2]
    parts = []
    head = RG.boxes("Stabiliser head", [((-0.066, COUPLER_Y[0] - 0.05, cz - 0.018), (0.066, COUPLER_Y[1] - 0.03, cz + 0.062))], M["head"],
                    "pads", parent, r=0.018, seg=3)
    nose = RG.cyls("Stabiliser nose", [((0.0, COUPLER_Y[1] - 0.045, cz + 0.022), (0, 0, 1), 0.056, 0.08)], M["head"], "pads", parent,
                   seg=40, r_bevel=0.01)
    sock = bpy.data.objects.new("Stab socket cutter", bpy.data.meshes.new("Stab socket cutter"))
    bpy.context.collection.objects.link(sock)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=g.BALL_R + 0.0012)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, cz))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.02, radius2=0.02, depth=0.08,
                          matrix=Matrix.Translation((0.0, 0.0, cz - 0.04)))
    bm.to_mesh(sock.data)
    bm.free()
    sock.parent = parent
    bpy.context.view_layer.update()
    RG.boolean_cut(nose, [sock])
    lever = RG.boxes("Stabiliser lever", [((-0.02, -0.30, cz + 0.062), (0.02, -0.04, cz + 0.088))], M["galv"], "pads", parent, r=0.009)
    pods = RG.cyls("Pad housings", [((sx * 0.066, COUPLER_Y[1] - 0.045, cz + 0.005), (1, 0, 0), 0.03, 0.03) for sx in (-1, 1)],
                   M["galv"], "pads", parent, seg=32, r_bevel=0.004)
    pads = []
    for ang in (0.0, 90.0, 180.0, 270.0):            # the pads: curved shoes round the ball's equator
        a = math.radians(ang)
        d = Vector((math.sin(a), math.cos(a), 0.0))
        c = Vector((0.0, 0.0, cz)) + d * (g.BALL_R + 0.0015 + 0.004)
        q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        pads.append(((-0.012, -0.008, -0.004), (0.012, 0.008, 0.004), Matrix.Translation(c) @ q))
    pad = RG.boxes("Friction pads", pads, M["pad"], "pads", parent, r=0.002)
    parts += [head, nose, lever, pods, pad]
    return {"parts": parts, "pads": pad}


# ------------------------------------------------------------------------------------------------ the car's hitch

def hitch(C, M) -> dict:
    """The receiver under the car's bumper, the ball mount in it (its pin), the ball on the mount; in the car's frame."""
    body = C["body"]
    rc = g.RECEIVER
    z = rc["z"]
    h = rc["half"]
    parts = []
    tube = []
    t = 0.006
    for (lo, hi) in (((-h, rc["y1"], z + h - t), (h, rc["y0"], z + h)), ((-h, rc["y1"], z - h), (h, rc["y0"], z - h + t)),
                     ((-h, rc["y1"], z - h), (-h + t, rc["y0"], z + h)), ((h - t, rc["y1"], z - h), (h, rc["y0"], z + h))):
        tube.append((lo, hi))
    tube.append(((-h - 0.012, rc["y1"] - 0.004, z - h - 0.012), (h + 0.012, rc["y1"] + 0.02, z + h + 0.012)))     # its collar
    parts.append(RG.boxes("Receiver", tube, M["steel"], "hitch", body, r=0.002))
    parts.append(RG.boxes("Hitch crossbar", [((-0.52, rc["y0"] - 0.05, z - 0.03), (0.52, rc["y0"] + 0.03, z + 0.03))], M["steel"],
                          "hitch", body, r=0.006))
    # the ball mount: its shank in the tube, a rise to the ball's platform
    s = 0.0254 - 0.0005                                  # (2 in square less a little)
    by = g.BALL[1]
    plat_top = g.BALL[2] - g.BALL_R - 0.022
    parts.append(RG.boxes("Ball mount", [((-s, rc["y0"] + 0.06, z - s), (s, rc["y1"] - 0.07, z + s)),
                                         ((-0.03, rc["y1"] - 0.10, z - s), (0.03, rc["y1"] - 0.06, plat_top)),
                                         ((-0.042, by - 0.05, plat_top - 0.024), (0.042, rc["y1"] - 0.06, plat_top))],
                          M["steel"], "hitch", body, r=0.004))
    parts.append(RG.cyls("Hitch pin", [((0.0, rc["y1"] + 0.035, z), (1, 0, 0), 0.008, 0.11)], M["galv"], "hitch", body))
    # the ball: a sphere, its collar (a hex) on the platform, its shank and nut under it
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=g.BALL_R)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, by, g.BALL[2]))
    ball = RG._finish("Hitch ball", bm, [M["ball"]], "hitch", body)
    neck = RG.cyls("Ball neck", [((0.0, by, plat_top + 0.012), (0, 0, 1), 0.017, 0.024)], M["ball"], "hitch", body, seg=32)
    hexn = RG.cyls("Ball collar", [((0.0, by, plat_top + 0.004), (0, 0, 1), 0.030, 0.008)], M["ball"], "hitch", body, seg=6)
    nut = RG.cyls("Ball nut", [((0.0, by, plat_top - 0.036), (0, 0, 1), 0.024, 0.022)], M["galv"], "hitch", body, seg=6)
    parts += [ball, neck, hexn, nut]
    return {"parts": parts, "ball": ball}


def car_lamps(C) -> dict:
    """The car's tail lamps: their material made to glow when it brakes (set_emission)."""
    mt = bpy.data.materials.get("tail")
    if mt is None or not mt.use_nodes:
        raise ValueError("missing the CC0 car's tail lamp material")
    b = R.bsdf(mt)
    b.inputs["Emission Color"].default_value = (1.0, 0.03, 0.015, 1)
    b.inputs["Emission Strength"].default_value = 0.0
    return {"tail": mt}


# ------------------------------------------------------------------------------------------------ the brake controller

def controller(M, parent=None) -> dict:
    """A small dash unit (its own frame: its face towards +y, centred at the origin): a black body, a row of five lamps over a
    dark window, the slide lever along its bottom edge (its knob moves along x: lever_node)."""
    root = VS.empty("Controller", parent=parent)
    parts = [RG.boxes("Controller body", [((-0.075, -0.06, -0.025), (0.075, 0.0, 0.025))], M["plastic"], "controller", root, r=0.008,
                      seg=3),
             RG.boxes("Controller window", [((-0.055, -0.0005, -0.002), (0.055, 0.003, 0.018))], M["plastic"], "controller", root,
                      r=0.003)]
    leds = []
    for k in range(5):
        mt = M["led_green"] if k < 4 else M["led_red"]
        leds.append(RG.cyls(f"Controller lamp {k}", [((-0.04 + 0.02 * k, 0.0035, 0.008), (0, 1, 0), 0.004, 0.002)], mt, "controller",
                            root, seg=16))
    parts.append(RG.boxes("Lever slot", [((-0.06, -0.004, -0.024), (0.06, 0.001, -0.016))], M["grille"], "controller", root))
    lever = VS.empty("Controller lever", parent=root)
    knob = RG.boxes("Lever knob", [((-0.008, -0.010, -0.034), (0.008, 0.012, -0.012))], M["knob"], "controller", lever, r=0.004)
    return {"root": root, "parts": parts + leds + [knob], "lever": lever, "leds": leds}


# ------------------------------------------------------------------------------------------------ the whole trailer

def trailer(M) -> dict:
    """The trailer in its frame under a root node (the renderer poses it at the ball)."""
    root = VS.empty("Trailer root")
    T = {"root": root}
    T["shell"] = shell(M, root)
    T["wheels"] = [wheel(M, root, sx) for sx in (-1, 1)]
    T["gear"] = running_gear(M, root)
    tg = tongue(M, root)
    T["tongue"] = tg["parts"]
    T["coupler"] = tg["coupler"]
    T["lamps"] = lamps(M, root)
    T["roof"] = roof(M, root)
    T["interior"] = interior(M, root)
    T["box"] = crate(M, root)
    T["stab"] = stabiliser(M, root)
    place_box(T, g.BOX_BACK)
    show_stabiliser(T, False)
    return T


def show_stabiliser(T, on: bool) -> None:
    for o in T["stab"]["parts"]:
        o.hide_render = not on
    for o in T["coupler"]:
        o.hide_render = on


def load(source):
    """The cherry car (EP.61's car_load opens the car's file: first), its hitch and lamps, the materials, the trailer."""
    C = CS.car_load(source)
    M = materials()
    C["hitch"] = hitch(C, M)
    C["lamps"] = car_lamps(C)
    T = trailer(M)
    return C, M, T
