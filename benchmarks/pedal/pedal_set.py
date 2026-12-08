"""EP.55 the sets, built for photoreal close-ups (Blender; imported by render_pedal_film.py).

- truck(): the whole truck, closed all round: a stainless body swept from one cross-section to the next along its roof line (flat
  sides, the cabin's glass leaning in to the apex), angular wheel arches cut through it with black cladding, windscreen, side and rear
  glass, door seams, mirrors, the light bars front and rear (the rear one doubles as the brake light), four wheels with aero covers,
  the battery pack under the floor, and the two drive units (front and rear) with their orange high-voltage cables.
- lot(): the same truck again and again, parked in rows (collection instances: cheap).
- footwell(): the driver's footwell: carpeted floor and toe board, the console and door sides, the lower dash with its trim lip, the
  accelerator (arm, pad with rubber grips and side clips) and the brake pedal hanging from their pivots, a footrest; the driver's
  jeans and sneaker; a soap film and bubbles on the arm (the soapy case).
- bench(): the factory bench: a pedal arm with its pad, a pump bottle of soap and its foam, the rivet and the riveter's nose.
Lamps are never seen in glass or by the camera."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.pedal import pedal_geom as g

rbox, cylinder, ball, curve, extrude, link, mesh_from = R.rbox, R.cylinder, R.ball, R.curve, R.extrude, R.link, R.mesh_from


def empty(name, parent=None, mb=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    return link(o, parent, mb)


def emit(name, colour, strength):
    mt = R.pbr(name, colour, 0.3)
    b = R.bsdf(mt)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength
    return mt


def materials(M: dict) -> dict:
    M.update({
        "stainless": R.micro(R.pbr("Brushed stainless", (0.6, 0.61, 0.62), 0.24, 1.0, Anisotropic=0.75), 1800.0, 0.008, 0.35, 0.8),
        "carpet": R.textured("Carpet", "polar_fleece", 0.22, (0.05, 0.05, 0.055), 1.0, 0.9, sheen=0.3),
        "floor_mat": R.micro(R.pbr("Floor mat", (0.018, 0.018, 0.02), 0.75), 900.0, 0.2, 0.2, 0.5),
        "dash": R.textured("Dash", "fabric_leather_01", 0.3, (0.05, 0.05, 0.055), 1.0, 0.25),
        "pedal_arm": R.micro(R.pbr("Pedal arm", (0.02, 0.02, 0.022), 0.4, 0.6), 2500.0, 0.02, 0.3, 0.4),
        "pad": R.micro(R.pbr("Pedal pad", (0.7, 0.71, 0.72), 0.26, 1.0, Anisotropic=0.6), 2500.0, 0.008, 0.35, 0.7),
        "grip": R.micro(R.pbr("Pad grip", (0.015, 0.015, 0.016), 0.7), 3000.0, 0.15),
        "denim": R.textured("Jeans", "denim_fabric", 0.22, (0.4, 0.5, 0.75), 1.0, 0.6),
        "upper": R.textured("Sneaker upper", "cotton_jersey", 0.12, (0.2, 0.2, 0.22), 1.0, 0.5, sheen=0.3),
        "sole_w": R.micro(R.pbr("Sneaker sole", (0.78, 0.77, 0.74), 0.6), 900.0, 0.08, 0.2, 0.4),
        "lace": R.micro(R.pbr("Lace", (0.85, 0.85, 0.85), 0.6, Sheen_Weight=0.5), 2500.0, 0.1),
        "soap": R.pbr("Soap", (0.9, 0.55, 0.15), 0.04, Transmission_Weight=1.0, IOR=1.36),
        "foam": R.pbr("Foam bubble", (0.95, 0.95, 0.93), 0.08, Transmission_Weight=0.55, IOR=1.33, Thin_Film_Thickness=420.0,
                      Thin_Film_IOR=1.33),
        "soap_film": R.pbr("Soap film", (0.95, 0.72, 0.3), 0.03, Transmission_Weight=0.7, IOR=1.4, Thin_Film_Thickness=600.0,
                           Thin_Film_IOR=1.34),
        "bottle": R.pbr("Bottle", (0.95, 0.93, 0.88), 0.18, Transmission_Weight=0.85, IOR=1.46),
        "pump": R.micro(R.pbr("Pump", (0.85, 0.85, 0.84), 0.4), 2000.0, 0.02),
        "rivet": R.micro(R.pbr("Rivet", (0.86, 0.87, 0.89), 0.3, 1.0), 4000.0, 0.01, 0.3, 0.3),
        "bench": R.micro(R.pbr("Bench steel", (0.09, 0.095, 0.1), 0.42, 0.85), 700.0, 0.04, 0.35, 1.2),
        "backdrop": R.pbr("Backdrop", (0.025, 0.026, 0.03), 0.75),
        "strip": emit("Strip light", (1.0, 0.95, 0.85), 8.0),
        "lightbar": emit("Light bar", (1.0, 0.97, 0.92), 6.0),
        "tail": emit("Tail light", (1.0, 0.04, 0.02), 3.0),
        "casting": R.micro(R.pbr("Drive unit casting", (0.55, 0.56, 0.57), 0.45, 1.0), 900.0, 0.05, 0.3, 1.0),
        "hv": R.micro(R.pbr("HV cable", (0.95, 0.28, 0.02), 0.38, Coat_Weight=0.3), 2000.0, 0.01),
        "cover": R.micro(R.pbr("Aero cover", (0.05, 0.05, 0.055), 0.32, 0.3), 1500.0, 0.02),
        "pack": R.micro(R.pbr("Battery pack", (0.04, 0.04, 0.045), 0.5, 0.4), 600.0, 0.05, 0.3, 0.6),
        "truck_glass": R.glass("Truck glass", 0.07),
        "mirror": R.pbr("Mirror", (0.9, 0.9, 0.9), 0.02, 1.0),
    })
    return M


# ================================================================================================ the truck

def _section(x):
    top, belt, wt, w, zb = g.truck_profile_top(x), g.belt_z(x), g.top_half_w(x), g.HALF_W, g.SILL_Z
    return [(-w + 0.04, zb), (w - 0.04, zb), (w, zb + 0.04), (w, belt), (wt, top), (-wt, top), (-w, belt), (-w, zb + 0.04)]


def body(M, parent):
    xs = sorted(set([g.REAR_X + (g.FRONT_X - g.REAR_X) * i / 90 for i in range(91)] + [g.APEX[0]]))
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for y, z in _section(x)] for x in xs]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = link(mesh_from("Truck body", bm), parent, mat=M["stainless"])
    o.data.materials.append(M["black"])
    # angular wheel arches, cut through: the cut faces take the cutter's black
    for ax in g.AXLES:
        cut_pts = [(ax - 0.66, 0.0), (ax + 0.66, 0.0), (ax + 0.5, 1.0), (ax - 0.5, 1.0)]
        cu = extrude("Arch cutter", [(px, pz) for px, pz in cut_pts], -1.5, 1.5, M["black"], None, bevel=0.0)
        bo = o.modifiers.new("Arch", "BOOLEAN")
        bo.object, bo.operation, bo.solver = cu, "DIFFERENCE", "EXACT"
        bo.material_mode = "TRANSFER"
        bpy.context.view_layer.update()
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier="Arch")
        bpy.data.objects.remove(cu, do_unlink=True)
    o.data.shade_smooth()
    bv = o.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.012, 3, "ANGLE", math.radians(20)
    bv.harden_normals = True
    return o


def _quad(name, pts, mat, parent, thick=0.004):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    o = link(mesh_from(name, bm), parent, mat=mat)
    so = o.modifiers.new("Shell", "SOLIDIFY")
    so.thickness, so.offset = thick, 1.0
    return o


def _side_pt(x, k, side, out=0.006):
    """A point on the cabin's leaning side at fraction k from the belt (0) to the top edge (1), lifted off it by out."""
    w, wt, belt, top = g.HALF_W, g.top_half_w(x), g.belt_z(x), g.truck_profile_top(x)
    y, z = w + (wt - w) * k, belt + (top - belt) * k
    ny, nz = (top - belt), (w - wt)
    ln = math.hypot(ny, nz)
    return (x, side * (y + out * ny / ln), z + out * nz / ln)


def glasses(M, parent):
    out = []
    gl = M["truck_glass"]

    def top_pt(x, side, inset):
        return (x, side * (g.top_half_w(x) - inset), g.truck_profile_top(x) + 0.006)
    a, b = 1.12, -0.28
    out.append(_quad("Windscreen", [top_pt(a, -1, 0.05), top_pt(a, 1, 0.05), top_pt(b, 1, 0.05), top_pt(b, -1, 0.05)], gl, parent))
    a, b = -0.5, -1.2
    out.append(_quad("Rear glass", [top_pt(a, -1, 0.08), top_pt(a, 1, 0.08), top_pt(b, 1, 0.08), top_pt(b, -1, 0.08)], gl, parent))
    for side in (-1, 1):
        for nm, x0, x1 in (("front", 0.98, -0.1), ("rear", -0.2, -1.18)):
            k0, k1 = 0.12, 0.9
            pts = [_side_pt(x0, k0, side), _side_pt(x1, k0, side), _side_pt(x1, k1, side), _side_pt(x0 - 0.12, k1, side)]
            if side < 0:
                pts = list(reversed(pts))
            out.append(_quad(f"Side glass {nm} {side}", pts, gl, parent))
    return out


def wheel(M, parent, ax, side):
    wf = empty(f"Wheel {ax:+.2f} {side:+d}", parent, Matrix.Translation((ax, side * g.TRACK_Y, g.WHEEL_R)))
    parts = [cylinder("Tyre", g.WHEEL_R, 0.3, (0, 0, 0), (0, 1, 0), M["tyre"], wf, 72, 0.3)]
    tread = R.bsdf(M["tyre"])
    del tread
    parts.append(cylinder("Rim", 0.27, 0.26, (0, 0, 0), (0, 1, 0), M["rim"], wf, 48, 0.1))
    parts.append(cylinder("Aero cover", 0.3, 0.025, (0, side * 0.15, 0), (0, 1, 0), M["cover"], wf, 10, 0.25))
    parts.append(cylinder("Hub cap", 0.06, 0.03, (0, side * 0.166, 0), (0, 1, 0), M["rim"], wf, 24, 0.3))
    return wf, parts


def drive_unit(M, parent, x, name):
    p = []
    z = g.DRIVE_UNIT[2]
    p.append(cylinder(f"{name} motor", 0.14, 0.38, (x, 0.1, z), (0, 1, 0), M["casting"], parent, 48, 0.12))
    p.append(rbox(f"{name} gearbox", (x - 0.2, -0.22, z - 0.12), (x + 0.12, -0.05, z + 0.12), M["casting"], parent, 0.02))
    p.append(rbox(f"{name} inverter", (x - 0.12, -0.05, z + 0.1), (x + 0.16, 0.25, z + 0.2), M["casting"], parent, 0.015))
    for side in (-1, 1):
        p.append(cylinder(f"{name} shaft {side}", 0.028, g.TRACK_Y - 0.22, (x, side * (0.2 + (g.TRACK_Y - 0.22) / 2), g.WHEEL_R), (0, 1, 0),
                          M["steel"], parent, 24, 0.1))
    pts = [(x + 0.1, 0.18, z + 0.2), (x + 0.4, 0.2, z + 0.12), (x + 0.9 * (1 if x < 0 else -1), 0.2, 0.37), (0.0, 0.2, 0.37)]
    if x > 0:
        pts = [(x - 0.1, 0.18, z + 0.2), (x - 0.4, 0.2, z + 0.12), (x - 0.9, 0.2, 0.37), (0.0, 0.2, 0.37)]
    cab = [curve(f"{name} HV cable {k}", [(a, b + 0.04 * k, c) for a, b, c in pts], 0.012, M["hv"], parent) for k in (0, 1)]
    return p + cab, [pts[0], pts[1], pts[2], pts[3]]


def truck(M):
    root = empty("Truck", None, Matrix.Translation(g.TRUCK_ORIGIN))
    parts = [body(M, root)]
    parts += glasses(M, root)
    for x in (1.0, -0.15, -1.3):                                         # door seams
        for side in (-1, 1):
            parts.append(rbox(f"Seam {x} {side}", (x - 0.002, side * g.HALF_W - 0.004, g.SILL_Z + 0.05),
                              (x + 0.002, side * g.HALF_W + 0.001, g.belt_z(x) - 0.01), M["gloss_black"], root, 0.0005))
    for side in (-1, 1):                                                 # mirrors
        mx = 0.92
        bz = g.belt_z(mx) + 0.05
        parts.append(rbox(f"Mirror stalk {side}", (mx - 0.03, side * 0.98, bz - 0.02), (mx + 0.03, side * 1.08, bz + 0.0), M["black"], root, 0.008))
        parts.append(rbox(f"Mirror head {side}", (mx - 0.06, side * 1.06, bz - 0.05), (mx + 0.03, side * 1.2, bz + 0.08), M["black"], root, 0.02))
    parts.append(rbox("Front light bar", (g.FRONT_X - 0.004, -0.95, g.NOSE[1] - 0.03), (g.FRONT_X + 0.006, 0.95, g.NOSE[1] - 0.01), M["lightbar"], root, 0.002))
    tail = rbox("Rear light bar", (g.REAR_X - 0.006, -0.96, g.TAIL[1] - 0.06), (g.REAR_X + 0.004, 0.96, g.TAIL[1] - 0.035), M["tail"], root, 0.002)
    parts.append(tail)
    parts.append(rbox("Front lower", (g.FRONT_X - 0.05, -0.9, g.SILL_Z - 0.02), (g.FRONT_X + 0.004, 0.9, g.SILL_Z + 0.16), M["black"], root, 0.01))
    parts.append(rbox("Rear lower", (g.REAR_X - 0.004, -0.9, g.SILL_Z - 0.02), (g.REAR_X + 0.05, 0.9, g.SILL_Z + 0.14), M["black"], root, 0.01))
    for ax in g.AXLES:                                                   # the arches' black cladding
        for side in (-1, 1):
            outer = [(ax - 0.74, g.SILL_Z - 0.02), (ax - 0.56, 1.08), (ax + 0.56, 1.08), (ax + 0.74, g.SILL_Z - 0.02)]
            inner = [(ax + 0.66, g.SILL_Z - 0.02), (ax + 0.5, 1.0), (ax - 0.5, 1.0), (ax - 0.66, g.SILL_Z - 0.02)]
            y0, y1 = (g.HALF_W - 0.01, g.HALF_W + 0.025) if side > 0 else (-g.HALF_W - 0.025, -g.HALF_W + 0.01)
            parts.append(extrude(f"Arch cladding {ax:+.1f} {side}", outer + inner, y0, y1, M["black"], root, bevel=0.004))
    parts.append(rbox("Battery pack", (-1.6, -0.78, 0.28), (1.6, 0.78, g.SILL_Z + 0.01), M["pack"], root, 0.01))
    wheels = []
    for ax in g.AXLES:
        for side in (-1, 1):
            wf, wp = wheel(M, root, ax, side)
            wheels.append(wf)
            parts += wp
    du_r, hv_r = drive_unit(M, root, g.DRIVE_UNIT[0], "Rear drive unit")
    du_f, hv_f = drive_unit(M, root, -g.DRIVE_UNIT[0], "Front drive unit")
    parts += du_r + du_f
    return {"root": root, "parts": parts, "wheels": wheels, "tail": tail, "drive_unit": du_r[:3], "hv_pts": hv_r, "body": parts[0]}


def lot(truck_parts, hero_root):
    """The same truck in rows: one collection instanced; the hero stays the real objects."""
    col = bpy.data.collections.new("Truck instance")
    for o in truck_parts:
        col.objects.link(o)
    col.instance_offset = g.TRUCK_ORIGIN
    del hero_root
    inst = []
    for r in range(g.LOT_ROWS):
        for c in range(g.LOT_COLS):
            if r == 0 and c == 0:
                continue
            x = g.LOT_START[0] - c * g.LOT_DX
            y = 0.0 if r == 0 else g.LOT_START[1] + (r - 1) * g.LOT_DY
            o = bpy.data.objects.new(f"Lot truck {r}-{c}", None)
            o.instance_type = "COLLECTION"
            o.instance_collection = col
            o.location = (g.TRUCK_ORIGIN[0] + x, g.TRUCK_ORIGIN[1] + y, 0.0)
            o.rotation_euler.z = math.radians((c * 37 % 5) - 2.0)
            bpy.context.collection.objects.link(o)
            inst.append(o)
    return inst


# ================================================================================================ the footwell

def _arm_frame(name, parent, pivot, end):
    d = (Vector(end) - Vector(pivot)).normalized()
    alpha = math.atan2(-d.x, -d.z)                           # R_y(alpha) takes -Z to the arm's direction
    return empty(name, parent, Matrix.Translation(pivot) @ Matrix.Rotation(alpha, 4, "Y")), alpha


def accelerator(M, parent):
    af, alpha = _arm_frame("Accelerator", parent, g.PIVOT, g.ARM_END)
    arm = [rbox("Accelerator arm", (-0.006, -0.016, -g.ARM_LEN), (0.006, 0.016, 0.02), M["pedal_arm"], af, 0.003)]
    arm.append(cylinder("Accelerator pivot", 0.018, 0.06, (0, 0, 0), (0, 1, 0), M["pedal_arm"], af, 32, 0.2))
    arm.append(rbox("Accelerator spring box", (0.006, -0.03, -0.05), (0.05, 0.03, 0.03), M["housing"], af, 0.006))
    pf = empty("Accelerator pad frame", af)
    s0, s1 = g.PAD_S
    w = g.PAD_W / 2
    pad = [rbox("Accelerator pad", (-0.017, -w, -s1), (-0.006, w, -s0), M["pad"], pf, 0.003)]
    for k in range(4):                                                  # rubber grip strips on its face
        y = -w + 0.012 + k * (2 * w - 0.024) / 3
        pad.append(rbox(f"Pad grip {k}", (-0.0195, y - 0.0045, -s1 + 0.02), (-0.0165, y + 0.0045, -s0 - 0.02), M["grip"], pf, 0.0012))
    for side in (-1, 1):                                                # the clips that wrap the arm's edges
        for s in (s0 + 0.04, s1 - 0.04):
            y0, y1 = (w - 0.004, w) if side > 0 else (-w, -w + 0.004)
            pad.append(rbox(f"Pad clip {side} {s:.2f}", (-0.008, y0, -s - 0.012), (0.008, y1, -s + 0.012), M["pad"], pf, 0.001))
            yi0, yi1 = (0.016, w) if side > 0 else (-w, -0.016)
            pad.append(rbox(f"Pad clip lip {side} {s:.2f}", (0.006, yi0, -s - 0.012), (0.009, yi1, -s + 0.012), M["pad"], pf, 0.001))
    # the soapy case: a film and bubbles at the pad's edges (shown only then)
    soap = []
    for side in (-1, 1):
        soap.append(rbox(f"Soap film {side}", (-0.0075, side * w - 0.003 if side > 0 else -w - 0.003, -s1 + 0.01),
                         (0.0075, side * w + 0.003 if side > 0 else -w + 0.003, -s0 - 0.005), M["soap_film"], pf, 0.001))
    import random
    rnd = random.Random(55)
    for k in range(26):
        side = rnd.choice((-1, 1))
        r = rnd.uniform(0.0012, 0.0035)
        soap.append(ball(f"Soap bubble {k}", r, (rnd.uniform(-0.012, 0.004), side * (w + r * 0.6), -rnd.uniform(s0 + 0.01, s1 - 0.01)),
                         M["foam"], pf))
    rivet = [cylinder("Pad rivet head", 0.0055, 0.0025, (-0.0185, 0.0, -(s0 + s1) / 2), (1, 0, 0), M["rivet"], pf, 32, 0.4)]
    return {"af": af, "alpha": alpha, "pf": pf, "arm": arm, "pad": pad, "soap": soap, "rivet": rivet}


def brake(M, parent):
    bf, alpha = _arm_frame("Brake", parent, g.BRAKE_PIVOT, g.BRAKE_END)
    ln = (Vector(g.BRAKE_END) - Vector(g.BRAKE_PIVOT)).length
    p = [rbox("Brake arm", (-0.007, -0.012, -ln + 0.02), (0.007, 0.012, 0.02), M["pedal_arm"], bf, 0.003)]
    p.append(cylinder("Brake pivot", 0.02, 0.07, (0, 0, 0), (0, 1, 0), M["pedal_arm"], bf, 32, 0.2))
    p.append(rbox("Brake pad", (-0.024, -0.05, -ln), (-0.007, 0.05, -ln + 0.085), M["rubber"], bf, 0.008))
    for k in range(5):
        z = -ln + 0.012 + k * 0.015
        p.append(rbox(f"Brake rib {k}", (-0.027, -0.045, z), (-0.0235, 0.045, z + 0.005), M["rubber"], bf, 0.0015))
    return {"bf": bf, "alpha": alpha, "parts": p, "len": ln}


def shoe(M, parent, name="Driver"):
    """A sneaker (origin under the heel; x toward the toe) and the jeans' leg above it (posed per frame)."""
    sf = empty(f"{name} shoe", parent)
    p = [rbox("Sole", (-0.055, -0.048, 0.0), (0.235, 0.048, 0.03), M["sole_w"], sf, 0.012, 3, 2)]
    p.append(rbox("Upper", (-0.05, -0.044, 0.022), (0.2, 0.044, 0.1), M["upper"], sf, 0.03, 3, 2))
    p.append(rbox("Toe box", (0.1, -0.046, 0.022), (0.232, 0.046, 0.068), M["upper"], sf, 0.025, 3, 2))
    p.append(rbox("Heel counter", (-0.058, -0.046, 0.02), (0.0, 0.046, 0.085), M["sole_w"], sf, 0.02, 3, 2))
    p.append(cylinder("Collar", 0.047, 0.03, (-0.015, 0, 0.105), (0, 0, 1), M["upper"], sf, 32, 0.3))
    for k in range(5):
        x = 0.05 + k * 0.025
        p.append(rbox(f"Lace {k}", (x - 0.004, -0.03, 0.098), (x + 0.004, 0.03, 0.104), M["lace"], sf, 0.002))
    for k in range(9):                                                   # the sole's tread
        x = -0.04 + k * 0.03
        p.append(rbox(f"Tread {k}", (x, -0.046, -0.003), (x + 0.012, 0.046, 0.002), M["sole_w"], sf, 0.002))
    leg = cylinder(f"{name} leg", 0.062, 1.0, (0, 0, 0.5), (0, 0, 1), M["denim"], None, 40, 0.0)
    leg_f = empty(f"{name} leg frame", parent)
    leg.parent = leg_f
    hem = cylinder(f"{name} hem", 0.066, 0.03, (0, 0, 0.02), (0, 0, 1), M["denim"], leg_f, 40, 0.3)
    return {"sf": sf, "parts": p + [leg, hem], "leg_f": leg_f}


def footwell(M):
    root = empty("Footwell", None, Matrix.Translation(g.FOOT_ORIGIN))
    p = []
    outline = [(-0.75, -0.02), (0.22, -0.02), (0.56, 0.26), (0.66, 0.75), (0.7, 0.75), (0.6, 0.26), (0.24, 0.0), (-0.75, 0.0)]
    p.append(extrude("Floor", [(x, z) for x, z in outline], -0.42, 0.6, M["carpet"], root, bevel=0.01))
    p.append(rbox("Floor mat", (-0.6, -0.3, 0.0), (0.2, 0.5, 0.012), M["floor_mat"], root, 0.006))
    for k in range(10):
        x = -0.55 + k * 0.07
        p.append(rbox(f"Mat rib {k}", (x, -0.26, 0.011), (x + 0.03, 0.46, 0.017), M["floor_mat"], root, 0.003))
    p.append(rbox("Console side", (-0.75, -0.5, 0.0), (0.62, -0.42, 0.62), M["dash"], root, 0.02))
    p.append(rbox("Door sill", (-0.75, 0.6, 0.0), (0.62, 0.7, 0.18), M["plastic"], root, 0.02))
    p.append(rbox("Door trim lower", (-0.75, 0.66, 0.18), (0.55, 0.72, 0.75), M["dash"], root, 0.03))
    p.append(rbox("Footrest", (0.2, 0.38, 0.02), (0.46, 0.5, 0.2), M["floor_mat"], root, 0.01))
    # the lower dash: a cover in the accelerator's rest plane, ending in a lip just above the pad (with a hook each side of the arm)
    d = Vector(g.ARM_DIR)
    alpha = math.atan2(-d.x, -d.z)
    tf = empty("Dash trim frame", root, Matrix.Translation(g.PIVOT) @ Matrix.Rotation(alpha, 4, "Y"))
    trim = [rbox("Lower dash cover", (-0.05, -0.26, -g.LIP_S), (-0.026, 0.3, 0.06), M["plastic"], tf, 0.006)]
    for side in (-1, 1):
        y0, y1 = (0.019, 0.05) if side > 0 else (-0.05, -0.019)
        trim.append(rbox(f"Trim lip hook {side}", (-0.03, y0, -g.LIP_S - 0.004), (0.011, y1, -g.LIP_S + 0.008), M["plastic"], tf, 0.002))
    p += trim
    # the cabin around the footwell (the door, the roof, the seat's front): no sky through the gaps
    p.append(rbox("Cabin door", (-1.2, 0.72, 0.0), (0.9, 0.8, 1.5), M["dash"], root, 0.02))
    p.append(rbox("Cabin roof", (-1.2, -0.9, 1.2), (0.9, 0.8, 1.26), M["dash"], root, 0.02))
    p.append(rbox("Cabin front", (0.75, -0.9, 0.0), (0.82, 0.8, 1.2), M["dash"], root, 0.02))
    p.append(rbox("Cabin console top", (-1.2, -0.9, 0.62), (0.62, -0.42, 0.7), M["dash"], root, 0.02))
    p.append(rbox("Seat front", (-1.2, -0.4, 0.0), (-0.78, 0.7, 0.55), M["dash"], root, 0.04))
    p.append(rbox("Knee bolster", (0.1, -0.42, 0.52), (0.62, 0.6, 0.66), M["dash"], root, 0.04))
    p.append(rbox("Dash upper", (0.35, -0.42, 0.66), (0.75, 0.6, 0.95), M["dash"], root, 0.04))
    acc = accelerator(M, root)
    br = brake(M, root)
    driver = shoe(M, root)
    return {"root": root, "parts": p, "trim": trim, "tf": tf, "acc": acc, "brake": br, "shoe": driver}


# ================================================================================================ the bench

def bench(M):
    root = empty("Bench", None, Matrix.Translation(g.BENCH_ORIGIN))
    p = [rbox("Bench top", (-0.8, -0.45, -0.05), (0.8, 0.45, 0.0), M["bench"], root, 0.006)]
    p.append(rbox("Backdrop", (0.9, -3.0, -1.0), (0.95, 3.0, 2.5), M["backdrop"], root, 0.0))
    p.append(rbox("Floor", (-3.0, -3.0, -1.0), (0.95, 3.0, -0.95), M["backdrop"], root, 0.0))
    p.append(rbox("Back wall", (-3.0, 1.0, -1.0), (0.95, 1.05, 2.5), M["backdrop"], root, 0.0))
    p.append(rbox("Side wall", (-3.0, -3.0, -1.0), (-2.95, 1.0, 2.5), M["backdrop"], root, 0.0))
    p.append(rbox("Ceiling", (-3.0, -3.0, 2.5), (0.95, 1.05, 2.55), M["backdrop"], root, 0.0))
    for k in range(5):                                                   # the factory's strip lights, far and soft behind the bench
        x = -2.4 + k * 0.75
        p.append(rbox(f"Strip light {k}", (x, 0.9, 1.5), (x + 0.5, 0.98, 1.54), M["strip"], root, 0.0))
        p.append(rbox(f"Strip light wall {k}", (0.85, -2.2 + k * 0.8, 1.6), (0.9, -1.8 + k * 0.8, 1.64), M["strip"], root, 0.0))
    # a pedal arm lying along x (its pad side up); the pad slides on from the +x end
    af = empty("Bench arm", root, Matrix.Translation((0.25, 0.0, 0.012)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    p.append(rbox("Bench pedal arm", (-0.006, -0.016, -g.ARM_LEN), (0.006, 0.016, 0.02), M["pedal_arm"], af, 0.003))
    pf = empty("Bench pad frame", af)
    s0, s1 = g.PAD_S
    w = g.PAD_W / 2
    pad = [rbox("Bench pad", (-0.017, -w, -s1), (-0.006, w, -s0), M["pad"], pf, 0.003)]
    for k in range(4):
        y = -w + 0.012 + k * (2 * w - 0.024) / 3
        pad.append(rbox(f"Bench grip {k}", (-0.0195, y - 0.0045, -s1 + 0.02), (-0.0165, y + 0.0045, -s0 - 0.02), M["grip"], pf, 0.0012))
    for side in (-1, 1):
        for s in (s0 + 0.04, s1 - 0.04):
            yi0, yi1 = (0.016, w) if side > 0 else (-w, -0.016)
            pad.append(rbox(f"Bench clip {side} {s:.2f}", (0.006, yi0, -s - 0.012), (0.009, yi1, -s + 0.012), M["pad"], pf, 0.001))
            y0, y1 = (w - 0.004, w) if side > 0 else (-w, -w + 0.004)
            pad.append(rbox(f"Bench clip side {side} {s:.2f}", (-0.008, y0, -s - 0.012), (0.008, y1, -s + 0.012), M["pad"], pf, 0.001))
    p += pad
    # the soap: a pump bottle, a puddle, foam on the arm where the pad goes
    bx, by = 0.22, 0.2
    bottle = [cylinder("Soap bottle", 0.042, 0.19, (bx, by, 0.095), (0, 0, 1), M["bottle"], root, 64, 0.2)]
    bottle.append(cylinder("Soap inside", 0.039, 0.15, (bx, by, 0.078), (0, 0, 1), M["soap"], root, 64, 0.2))
    bottle.append(cylinder("Pump collar", 0.02, 0.025, (bx, by, 0.2), (0, 0, 1), M["pump"], root, 32, 0.3))
    bottle.append(cylinder("Pump stem", 0.006, 0.04, (bx, by, 0.23), (0, 0, 1), M["pump"], root, 24, 0.3))
    bottle.append(rbox("Pump head", (bx - 0.012, by - 0.012, 0.245), (bx + 0.05, by + 0.012, 0.262), M["pump"], root, 0.005))
    p += bottle
    import random
    rnd = random.Random(5)
    foam = []
    for k in range(140):
        r = rnd.uniform(0.0015, 0.006)
        x = rnd.uniform(0.25 - g.PAD_S[1] - 0.02, 0.25 - g.PAD_S[0] + 0.02)
        foam.append(ball(f"Foam {k}", r, (x, rnd.gauss(0, 0.014), 0.018 + r * 0.6 + rnd.uniform(0, 0.003)), M["foam"], root))
    foam.append(rbox("Soap smear", (0.25 - g.PAD_S[1] - 0.03, -0.022, 0.017), (0.25 - g.PAD_S[0] + 0.03, 0.022, 0.0195), M["soap_film"], root, 0.001))
    foam.append(rbox("Soap puddle", (0.12, 0.12, 0.0), (0.33, 0.3, 0.0015), M["soap_film"], root, 0.0007))
    p += foam
    rf = empty("Rivet frame", root)
    rivet = [cylinder("Rivet head", 0.0055, 0.0025, (0, 0, 0.0), (0, 0, 1), M["rivet"], rf, 32, 0.4),
             cylinder("Rivet body", 0.0024, 0.014, (0, 0, -0.007), (0, 0, 1), M["rivet"], rf, 24, 0.2)]
    tool = empty("Riveter frame", root)
    nose = [cylinder("Riveter nose", 0.012, 0.08, (0, 0, 0.045), (0, 0, 1), M["steel"], tool, 48, 0.2),
            cylinder("Riveter body", 0.03, 0.18, (0, 0, 0.17), (0, 0, 1), M["housing"], tool, 48, 0.15)]
    p += rivet + nose
    return {"root": root, "parts": p, "af": af, "pf": pf, "pad": pad, "bottle": bottle, "foam": foam, "rf": rf, "rivet": rivet,
            "tool": tool, "nose": nose}


# ================================================================================================ lamps

def lamps():
    L = {}
    spec = {"foot_key": (g.world(g.FOOT_ORIGIN, (-0.45, 0.55, 1.0)), 0.6, (1.0, 0.95, 0.88), g.world(g.FOOT_ORIGIN, (0.3, 0.0, 0.2))),
            "foot_fill": (g.world(g.FOOT_ORIGIN, (-0.3, -0.36, 0.55)), 0.4, (0.9, 0.95, 1.0), g.world(g.FOOT_ORIGIN, (0.3, 0.1, 0.15))),
            "bench_key": (g.world(g.BENCH_ORIGIN, (-0.5, 0.6, 0.9)), 0.8, (1.0, 0.96, 0.9), g.world(g.BENCH_ORIGIN, (0.0, 0.0, 0.0))),
            "bench_rim": (g.world(g.BENCH_ORIGIN, (0.6, -0.5, 0.5)), 0.5, (0.85, 0.92, 1.0), g.world(g.BENCH_ORIGIN, (0.0, 0.0, 0.0))),
            "under": (g.world(g.TRUCK_ORIGIN, (-1.0, -1.2, 0.08)), 0.4, (1.0, 0.95, 0.9), g.world(g.TRUCK_ORIGIN, g.DRIVE_UNIT))}
    for name, (loc, size, col, aim) in spec.items():
        bpy.ops.object.light_add(type="AREA", location=loc)
        lo = bpy.context.object
        lo.name = "Lamp " + name
        lo.data.size, lo.data.energy, lo.data.color = size, 0.0, col
        lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
        lo.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = lo
    return L


def build(M):
    materials(M)
    t = truck(M)
    inst = lot(t["parts"], t["root"])
    f = footwell(M)
    b = bench(M)
    L = lamps()
    return {"truck": t, "lot": inst, "foot": f, "bench": b, "lamps": L}
