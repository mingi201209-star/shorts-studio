"""Long-form 2 set "cut": the heat shield cut open, close up (about 40 cm of it, true thickness): the composite carrier structure,
virgin Avcoat, the darkening pyrolysis zone where the resin breaks down into gas, and the black char on top, under a sheet of glowing
hot gas. The gas the material makes shows as glowing pockets on the cut face: in the normal case they rise and escape through the
char; when the char lets them through too slowly they gather under it, the pressure lifts and cracks it, and a piece pops out (the
Artemis I mechanism, NASA root cause, December 2024); Avcoat made to breathe lets them out freely."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Vector

from benchmarks.lf02_moon import common as c

EXPOSURE = -0.8
W, D = 0.42, 0.26                       # width and depth of the piece (m)
Z_CARRIER, Z_VIRGIN0 = -0.065, -0.045   # the carrier's top, the Avcoat's bottom
Z_TOP = 0.0                             # the char's top surface
CAMS = {
    "avcoat": (c.cam((0.05, -0.32, 0.17), (0.0, 0.02, 0.0), 45.0, 4.0), c.cam((0.04, -0.29, 0.155), (0.0, 0.02, 0.0), 45.0, 4.0), {"mode": "burn"}),
    "layers": (c.cam((0.0, -0.42, 0.03), (0.0, 0.0, -0.025), 50.0, 5.6), c.cam((0.0, -0.38, 0.03), (0.0, 0.0, -0.025), 50.0, 5.6), {"mode": "burn"}),
    "gas": (c.cam((0.03, -0.3, 0.02), (0.0, 0.0, -0.02), 60.0, 5.6), c.cam((0.025, -0.27, 0.02), (0.0, 0.0, -0.02), 60.0, 5.6), {"mode": "vent"}),
    "pressure": (c.cam((0.03, -0.3, 0.02), (0.0, 0.0, -0.02), 60.0, 5.6), c.cam((0.02, -0.26, 0.02), (0.0, 0.0, -0.02), 60.0, 5.6), {"mode": "trap"}),
    "pop": (c.cam((0.06, -0.3, 0.05), (0.0, 0.0, -0.01), 55.0, 5.6), c.cam((0.05, -0.28, 0.05), (0.0, 0.0, -0.01), 55.0, 5.6), {"mode": "pop"}),
    "honeycomb": (c.cam((0.06, -0.2, 0.16), (0.0, 0.0, 0.0), 40.0, 4.0), c.cam((0.05, -0.17, 0.14), (0.0, 0.0, 0.0), 40.0, 4.0), {"mode": "honeycomb"}),
    "breathe": (c.cam((0.0, -0.36, 0.03), (0.0, 0.0, -0.02), 50.0, 5.6), c.cam((0.0, -0.33, 0.03), (0.0, 0.0, -0.02), 50.0, 5.6), {"mode": "breathe"}),
}
N_BUB = 140


def _box(name, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (W, D, z1 - z0)
    o.data.materials.append(m)
    return o


def _char_mat():
    mt = c.mat("Char", (0.02, 0.018, 0.016), rough=0.95)
    nt = mt.node_tree
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 260.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.8
    bp.inputs["Distance"].default_value = 0.0015
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    hot = nt.nodes.new("ShaderNodeMapRange")                       # the top of the char glows
    hot.inputs["From Min"].default_value, hot.inputs["From Max"].default_value = 0.1, 0.5
    hot.inputs["To Min"].default_value, hot.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(sep.outputs["Z"], hot.inputs["Value"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 90.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(hot.outputs["Result"], mul.inputs[0])
    nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "Heat"
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    nt.links.new(mul.outputs[0], k.inputs[0])
    nt.links.new(val.outputs[0], k.inputs[1])
    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 1500.0
    nt.links.new(bb.outputs["Color"], b.inputs["Emission Color"])
    nt.links.new(k.outputs[0], b.inputs["Emission Strength"])
    return mt


def _honeycomb(cell=0.0095, rows=34, cols=40):
    """Apollo's and EFT-1's way: a fibreglass-phenolic honeycomb, each cell filled with Avcoat by hand (the fills appear row by row)."""
    import bmesh
    walls = bmesh.new()
    fills = []
    wall_m = c.mat("Honeycomb", (0.55, 0.5, 0.36), rough=0.5)
    fill_m = c.mat("Avcoat paste", (0.42, 0.38, 0.3), rough=0.9)
    r = cell / math.sqrt(3)
    hexes = []
    for i in range(rows):
        for j in range(cols):
            x = (j - cols / 2) * cell + (cell / 2 if i % 2 else 0.0)
            y = (i - rows / 2) * cell * math.sqrt(3) / 2
            hexes.append((x, y, i))
    bm = walls
    for (x, y, _) in hexes:
        ring_lo = [bm.verts.new((x + r * math.cos(math.pi / 6 + k * math.pi / 3), y + r * math.sin(math.pi / 6 + k * math.pi / 3), -0.012)) for k in range(6)]
        ring_hi = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in ring_lo]
        for k in range(6):
            bm.faces.new((ring_lo[k], ring_lo[(k + 1) % 6], ring_hi[(k + 1) % 6], ring_hi[k]))
    me = bpy.data.meshes.new("Honeycomb")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Honeycomb", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("Wall", "SOLIDIFY").thickness = 0.0006
    ob.data.materials.append(wall_m)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r * 0.97, depth=0.012)
    proto = bpy.context.object
    proto.data.materials.append(fill_m)
    proto.rotation_euler = (0, 0, math.pi / 6)
    for (x, y, i) in hexes:
        f = proto.copy()
        bpy.context.scene.collection.objects.link(f)
        f.location = (x, y, -0.006)
        f["row"] = i
        fills.append(f)
    proto.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=0.6, location=(0, 0, -0.0125))
    base = bpy.context.object
    base.data.materials.append(c.mat("Carrier", (0.18, 0.19, 0.2), rough=0.45, metal=0.5))
    return [ob, base], fills


def build(sc, camob):
    sc.world = bpy.data.worlds.new("Dark")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
    carrier = _box("Carrier structure", Z_CARRIER - 0.03, Z_CARRIER, c.mat("Carrier", (0.18, 0.19, 0.2), rough=0.45, metal=0.5))
    bond = _box("Bond line", Z_CARRIER, Z_VIRGIN0, c.mat("Bond", (0.35, 0.33, 0.28), rough=0.6))
    virgin_m = c.mat("Virgin Avcoat", (0.45, 0.41, 0.33), rough=0.85)
    nt = virgin_m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 300.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.2
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    virgin = _box("Virgin Avcoat", Z_VIRGIN0, -0.016, virgin_m)
    pyro_m = bpy.data.materials.new("Pyrolysis zone")
    pyro_m.use_nodes = True
    pn = pyro_m.node_tree
    tc = pn.nodes.new("ShaderNodeTexCoord")
    sp = pn.nodes.new("ShaderNodeSeparateXYZ")
    pn.links.new(tc.outputs["Generated"], sp.inputs[0])
    rp = pn.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.45, 0.41, 0.33, 1)
    rp.color_ramp.elements[1].color = (0.06, 0.04, 0.03, 1)
    pn.links.new(sp.outputs["Z"], rp.inputs["Fac"])
    pn.links.new(rp.outputs["Color"], pn.nodes["Principled BSDF"].inputs["Base Color"])
    pyro = _box("Pyrolysis zone", -0.016, -0.009, pyro_m)
    charm = _char_mat()
    char = _box("Char", -0.009, Z_TOP, charm)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.0045))  # the hot gas sheet over the surface
    sheet = bpy.context.object
    sheet.scale = (W * 1.4, D * 1.4, 0.008)
    vm = bpy.data.materials.new("Hot gas sheet")
    vm.use_nodes = True
    vn = vm.node_tree
    for n in list(vn.nodes):
        if n.type != "OUTPUT_MATERIAL":
            vn.nodes.remove(n)
    em = vn.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.35, 0.07, 1)
    nzv = vn.nodes.new("ShaderNodeTexNoise")
    nzv.inputs["Scale"].default_value = 40.0
    nzv.inputs["Detail"].default_value = 4.0
    mpv = vn.nodes.new("ShaderNodeMapping")
    mpv.name = "Flow"
    mpv.inputs["Scale"].default_value = (0.3, 1.0, 1.0)
    tcv = vn.nodes.new("ShaderNodeTexCoord")
    vn.links.new(tcv.outputs["Object"], mpv.inputs["Vector"])
    vn.links.new(mpv.outputs["Vector"], nzv.inputs["Vector"])
    rr = vn.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.4, 0.75
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.0, 0.7
    vn.links.new(nzv.outputs["Fac"], rr.inputs["Value"])
    vn.links.new(rr.outputs["Result"], em.inputs["Strength"])
    vn.links.new(em.outputs[0], vn.nodes["Material Output"].inputs["Volume"])
    sheet.data.materials.append(vm)
    sheet.visible_shadow = False
    bpy.ops.object.light_add(type="AREA", location=(0, 0, 0.12))
    glow = bpy.context.object
    glow.data.size, glow.data.color = 0.5, (1.0, 0.45, 0.15)
    glow.rotation_euler = (math.pi, 0, 0)
    bpy.ops.object.light_add(type="AREA", location=(0.25, -0.45, 0.2))
    key = bpy.context.object
    key.data.size, key.data.energy = 0.4, 2.5
    key.rotation_euler = (Vector((0, 0, -0.02)) - key.location).to_track_quat("-Z", "Y").to_euler()
    # gas pockets on the cut face
    bub_m = c.mat("Gas pocket", (0.0, 0.0, 0.0), rough=0.2, emit=(1.0, 0.55, 0.2), strength=2.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=8)
    proto = bpy.context.object
    proto.data.materials.append(bub_m)
    bubs = [proto] + [proto.copy() for _ in range(N_BUB - 1)]
    for b in bubs[1:]:
        sc.collection.objects.link(b)
    rng = np.random.default_rng(42)
    seeds = {"x": rng.uniform(-W / 2 * 0.95, W / 2 * 0.95, N_BUB), "ph": rng.uniform(0, 1, N_BUB), "r": rng.uniform(0.0009, 0.0026, N_BUB),
             "v": rng.uniform(0.6, 1.4, N_BUB)}
    # the piece of char that pops out (its own block, carved from the char in "pop")
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0.03, -D / 2 + 0.03, -0.004))
    chunk = bpy.context.object
    chunk.name = "Char chunk"
    chunk.scale = (0.03, 0.028, 0.006)
    chunk.data.materials.append(charm)
    hc_walls, hc_fill = _honeycomb()
    c.bloom(sc, threshold=1.0, strength=0.35, size=0.55)
    return {"hc_walls": hc_walls, "hc_fill": hc_fill, "cam": camob, "char": char, "pyro": pyro, "virgin": virgin, "sheet": sheet, "flow": mpv, "glow": glow, "charm": charm,
            "bubs": bubs, "seeds": seeds, "chunk": chunk}


def place(ctx, st):
    ca, cb, ex = CAMS[st["kind"]]
    mode = ex["mode"]
    t, u = st["shot_t"], st["u"]
    hc = mode == "honeycomb"
    c.show(ctx["hc_walls"], hc)
    rows_done = 34 * (0.25 + 0.75 * u)
    for f in ctx["hc_fill"]:
        f.hide_render = not hc or f["row"] > rows_done
    for k in ("char", "pyro", "virgin", "sheet", "chunk"):
        ctx[k].hide_render = hc
    if hc:
        for b in ctx["bubs"]:
            b.hide_render = True
        ctx["glow"].data.energy = 0.0
        c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.002, 50.0))
        return {"mode": mode, "rows_filled": round(rows_done, 1)}
    ctx["flow"].inputs["Location"].default_value = (-0.6 * st["film_t"], 0.0, 0.0)
    ctx["charm"].node_tree.nodes["Heat"].outputs[0].default_value = 3.0
    ctx["glow"].data.energy = 1.0
    # the char front creeps down as the shield burns ("layers": layer by layer)
    front = -0.009 - (0.006 * u if mode == "burn" else 0.0)
    ctx["char"].location.z, ctx["char"].scale.z = (front + Z_TOP) / 2, Z_TOP - front
    ctx["pyro"].location.z, ctx["pyro"].scale.z = (front - 0.007 + front) / 2, 0.007
    ctx["virgin"].location.z, ctx["virgin"].scale.z = (Z_VIRGIN0 + front - 0.007) / 2, front - 0.007 - Z_VIRGIN0
    s = ctx["seeds"]
    crust = front + 0.003                                             # where trapped gas gathers: just under the crust
    show_gas = mode in ("vent", "trap", "pop", "breathe")
    for i, b in enumerate(ctx["bubs"]):
        b.hide_render = not show_gas
        if not show_gas:
            continue
        rate = {"vent": 0.035, "breathe": 0.05, "trap": 0.035, "pop": 0.035}[mode] * s["v"][i]
        z0 = front - 0.007
        path = (s["ph"][i] + rate * t / 0.03) % 1.0
        z = z0 + path * 0.03
        r = s["r"][i]
        if mode in ("trap", "pop"):
            z = min(z, crust - r)                                     # the char lets it through too slowly: it gathers
            if z >= crust - r - 1e-6:
                r *= 1.0 + 0.8 * min(1.0, t / 3.0)                    # and swells with pressure
        elif z > Z_TOP:
            r *= max(0.0, 1.0 - (z - Z_TOP) / 0.006)                   # out through the surface into the hot gas
        b.location = (s["x"][i], -D / 2 - 0.0004, z)
        b.scale = (r, r * 0.4, r)
    ch = ctx["chunk"]
    ch.hide_render = mode != "pop"
    if mode == "pop":
        tp = 0.45 * st["shot_len"]
        k = max(0.0, t - tp)
        ch.location = (0.03 + 0.02 * k, -D / 2 + 0.03 - 0.01 * k, -0.004 + 0.06 * k - 0.05 * k * k + 0.006 * min(1.0, t / tp))
        ch.rotation_euler = (2.5 * k, 1.5 * k, 0.0)
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.002, 50.0))
    return {"mode": mode, "char_front_mm": round(-front * 1000, 2)}
