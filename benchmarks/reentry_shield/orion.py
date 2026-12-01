"""EP.43 (Blender only): Orion's crew module at true size, and the plasma it wears coming home.

Built here from NASA's published shape (there is no detailed public mesh): a 5.03 m heat shield, a shallow spherical cap of
radius 1.2 diameters, made of Avcoat blocks; a rounded shoulder; the backshell, a 32.5 degree cone covered in silver-coated
thermal tiles, with its four side windows, reaction-control thruster ports and the docking tunnel on top.

The plasma: a bow shock 0.29 m ahead of the shield (Billig's standoff, reentry_motion) that glows yellow-white at the shield and
the shoulder; a sheath that wraps the shoulder and stretches behind into a long wake, orange near the capsule, pink and violet
further back (the colours of hot nitrogen and oxygen in the films of real entries), streaked and flickering.

Local frame: the capsule's axis is +z (heat shield at the bottom, docking tunnel on top); the heat shield's rim is at z = 0."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

from benchmarks.reentry_shield import reentry_motion as m

SEG = 192
RIM = m.D_CAPSULE / 2


def _cap_z(r: float) -> float:
    return -(m.R_SHIELD - math.sqrt(m.R_SHIELD ** 2 - r * r)) + (m.R_SHIELD - math.sqrt(m.R_SHIELD ** 2 - RIM * RIM))


def shield_profile(n: int = 40):
    return [(RIM * i / n, _cap_z(RIM * i / n)) for i in range(n + 1)]


def backshell_profile():
    pts = []
    sh = 0.12                                          # the shoulder's radius
    for k in range(9):                                 # the shoulder: from the rim round to the cone
        a = -math.pi / 2 + (math.pi / 2 + m.CONE_HALF) * k / 8
        pts.append((RIM - sh + sh * math.cos(a), sh + sh * math.sin(a)))
    r0, z0 = pts[-1]
    top_z = 2.72
    for k in range(1, 13):
        z = z0 + (top_z - z0) * k / 12
        pts.append((r0 - math.tan(m.CONE_HALF) * (z - z0), z))
    return pts


def _lathe(name, prof, closed_top=False, uv_tile=None):
    """A surface of revolution; UVs: u around (metres along the circumference), v along the profile (metres)."""
    me = bpy.data.meshes.new(name)
    verts, faces = [], []
    for (r, z) in prof:
        for j in range(SEG):
            a = 2 * math.pi * j / SEG
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(prof) - 1):
        for j in range(SEG):
            a, b = i * SEG + j, i * SEG + (j + 1) % SEG
            faces.append((a, b, b + SEG, a + SEG))
    if closed_top:
        c = len(verts)
        verts.append((0.0, 0.0, prof[-1][1]))
        base = (len(prof) - 1) * SEG
        for j in range(SEG):
            faces.append((base + j, base + (j + 1) % SEG, c))
    me.from_pydata(verts, [], faces)
    me.update()
    uv = me.uv_layers.new(name="UV")
    s = [0.0]
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        s.append(s[-1] + math.hypot(r1 - r0, z1 - z0))
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            if vi >= len(prof) * SEG:
                uv.data[li].uv = (0.0, s[-1])
                continue
            i, j = divmod(vi, SEG)
            x, y, _ = verts[vi]
            if uv_tile == "planar":
                uv.data[li].uv = (x, y)
            else:
                ang = 2 * math.pi * j / SEG
                if poly.index % SEG == SEG - 1 and j == 0:
                    ang = 2 * math.pi
                uv.data[li].uv = (ang * RIM, s[i])
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _nodes(name):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    return mt, mt.node_tree, mt.node_tree.nodes.get("Principled BSDF")


def _tiles(nt, size, mortar, uvname="UV"):
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = uvname
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0 / size
    br.inputs["Mortar Size"].default_value = mortar
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (0.82, 0.82, 0.82, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    br.offset = 0.5
    br.squash = 1.0
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    nt.links.new(uv.outputs["UV"], br.inputs["Vector"])
    return br


def backshell_material():
    """Silver-coated thermal tiles (Artemis I's backshell), the seams between them, soot streaks near the shoulder."""
    mt, nt, b = _nodes("Orion backshell tiles")
    br = _tiles(nt, 0.30, 0.012)
    col = nt.nodes.new("ShaderNodeMix")                            # (Fac is 1 in the seams)
    col.data_type = "RGBA"
    nt.links.new(br.outputs["Fac"], col.inputs["Factor"])
    col.inputs["A"].default_value = (0.78, 0.78, 0.76, 1)
    col.inputs["B"].default_value = (0.12, 0.12, 0.12, 1)
    soot = nt.nodes.new("ShaderNodeTexNoise")
    soot.inputs["Scale"].default_value = 3.0
    soot.inputs["Detail"].default_value = 8.0
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UV"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])
    near = nt.nodes.new("ShaderNodeMapRange")                     # within half a metre of the shoulder: soot
    near.inputs["From Min"].default_value, near.inputs["From Max"].default_value = 0.0, 0.9
    near.inputs["To Min"].default_value, near.inputs["To Max"].default_value = 0.75, 0.0
    nt.links.new(sep.outputs["Y"], near.inputs["Value"])
    sm = nt.nodes.new("ShaderNodeMath")
    sm.operation = "MULTIPLY"
    nt.links.new(near.outputs["Result"], sm.inputs[0])
    nt.links.new(soot.outputs["Fac"], sm.inputs[1])
    dark = nt.nodes.new("ShaderNodeMix")
    dark.data_type = "RGBA"
    nt.links.new(sm.outputs[0], dark.inputs["Factor"])
    nt.links.new(col.outputs["Result"], dark.inputs["A"])
    dark.inputs["B"].default_value = (0.05, 0.045, 0.04, 1)
    nt.links.new(dark.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.85
    b.inputs["Roughness"].default_value = 0.38
    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = 0.4
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def shield_material():
    """Avcoat blocks, charring and glowing: a blackbody emission whose strength the renderer drives (input "Glow")."""
    mt, nt, b = _nodes("Orion heat shield")
    br = _tiles(nt, 0.42, 0.006)
    b.inputs["Roughness"].default_value = 0.9
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 1.2
    tex.inputs["Detail"].default_value = 3.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(tex.outputs["Fac"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.09, 0.07, 0.055, 1)
    mix.inputs["B"].default_value = (0.05, 0.04, 0.035, 1)
    seams = nt.nodes.new("ShaderNodeMix")
    seams.data_type = "RGBA"
    nt.links.new(br.outputs["Fac"], seams.inputs["Factor"])
    seams.inputs["B"].default_value = (0.03, 0.025, 0.02, 1)
    nt.links.new(mix.outputs["Result"], seams.inputs["A"])
    nt.links.new(seams.outputs["Result"], b.inputs["Base Color"])
    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 1350.0
    nt.links.new(bb.outputs["Color"], b.inputs["Emission Color"])
    flick = nt.nodes.new("ShaderNodeMapRange")                     # hotter blocks and cooler seams
    flick.inputs["To Min"].default_value, flick.inputs["To Max"].default_value = 0.85, 1.1
    nt.links.new(tex.outputs["Fac"], flick.inputs["Value"])
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "Glow"
    val.outputs[0].default_value = 0.0
    em = nt.nodes.new("ShaderNodeMath")
    em.operation = "MULTIPLY"
    nt.links.new(flick.outputs["Result"], em.inputs[0])
    nt.links.new(val.outputs[0], em.inputs[1])
    seam = nt.nodes.new("ShaderNodeMath")                          # the brick texture's Fac is 1 in the seams: they glow less
    seam.operation = "MULTIPLY_ADD"
    seam.inputs[1].default_value, seam.inputs[2].default_value = -0.7, 1.0
    nt.links.new(br.outputs["Fac"], seam.inputs[0])
    tco = nt.nodes.new("ShaderNodeTexCoord")                        # hottest near the stagnation point, cooler to the rim
    sxy = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tco.outputs["Object"], sxy.inputs[0])
    cxy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sxy.outputs["X"], cxy.inputs["X"])
    nt.links.new(sxy.outputs["Y"], cxy.inputs["Y"])
    rl = nt.nodes.new("ShaderNodeVectorMath")
    rl.operation = "LENGTH"
    nt.links.new(cxy.outputs[0], rl.inputs[0])
    rad = nt.nodes.new("ShaderNodeMapRange")
    rad.interpolation_type = "SMOOTHSTEP"
    rad.inputs["From Min"].default_value, rad.inputs["From Max"].default_value = 0.0, RIM
    rad.inputs["To Min"].default_value, rad.inputs["To Max"].default_value = 1.6, 0.45
    nt.links.new(rl.outputs["Value"], rad.inputs["Value"])
    seam2 = nt.nodes.new("ShaderNodeMath")
    seam2.operation = "MULTIPLY"
    nt.links.new(seam.outputs[0], seam2.inputs[0])
    nt.links.new(rad.outputs["Result"], seam2.inputs[1])
    em2 = nt.nodes.new("ShaderNodeMath")
    em2.operation = "MULTIPLY"
    nt.links.new(em.outputs[0], em2.inputs[0])
    nt.links.new(seam2.outputs[0], em2.inputs[1])
    nt.links.new(em2.outputs[0], b.inputs["Emission Strength"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = True                                             # seams sunk, blocks proud
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt, val


def plasma_material(name, inner, outer, strength, length, streak_scale):
    """Glowing, see-through gas: brightest where the shell is seen edge-on, fading toward the wake's end (object z), streaked
    along the flow by stretched noise whose phase the renderer moves ("Flow")."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    along = nt.nodes.new("ShaderNodeMapRange")                     # 0 at the shield, 1 at the wake's end
    along.inputs["From Min"].default_value, along.inputs["From Max"].default_value = 0.0, length
    nt.links.new(sep.outputs["Z"], along.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*inner, 1)
    ramp.color_ramp.elements[1].color = (*outer, 1)
    ramp.color_ramp.elements[1].position = 0.6
    nt.links.new(along.outputs["Result"], ramp.inputs["Fac"])
    flow = nt.nodes.new("ShaderNodeValue")
    flow.name = "Flow"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (streak_scale, streak_scale, streak_scale * 0.08)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(flow.outputs[0], comb.inputs["Z"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(comb.outputs[0], mp.inputs["Location"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nzr = nt.nodes.new("ShaderNodeMapRange")
    nzr.inputs["From Min"].default_value, nzr.inputs["From Max"].default_value = 0.35, 0.75
    nzr.inputs["To Min"].default_value, nzr.inputs["To Max"].default_value = 0.25, 1.4
    nt.links.new(nz.outputs["Fac"], nzr.inputs["Value"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    edge = nt.nodes.new("ShaderNodeMath")
    edge.operation = "POWER"
    edge.inputs[1].default_value = 1.6
    nt.links.new(lw.outputs["Facing"], edge.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(along.outputs["Result"], fade.inputs["Value"])
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    nt.links.new(edge.outputs[0], k.inputs[0])
    nt.links.new(fade.outputs["Result"], k.inputs[1])
    k2 = nt.nodes.new("ShaderNodeMath")
    k2.operation = "MULTIPLY"
    nt.links.new(k.outputs[0], k2.inputs[0])
    nt.links.new(nzr.outputs["Result"], k2.inputs[1])
    gl = nt.nodes.new("ShaderNodeValue")
    gl.name = "Glow"
    gl.outputs[0].default_value = 1.0
    k3 = nt.nodes.new("ShaderNodeMath")
    k3.operation = "MULTIPLY"
    nt.links.new(k2.outputs[0], k3.inputs[0])
    nt.links.new(gl.outputs[0], k3.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    s = nt.nodes.new("ShaderNodeMath")
    s.operation = "MULTIPLY"
    s.inputs[1].default_value = strength
    nt.links.new(k3.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[0], em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return mt


def plasma_volume(name, inner, outer, strength, length, streak_scale, bounds):
    """Glowing gas filling the hull: no scattering, emission only (cheap), streaked along the flow by stretched noise whose
    phase the renderer moves ("Flow"); brightest at the shock and the shoulder, fading and cooling (orange to violet) down the
    wake (object z)."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    along = nt.nodes.new("ShaderNodeMapRange")
    along.inputs["From Min"].default_value, along.inputs["From Max"].default_value = 0.0, length
    nt.links.new(sep.outputs["Z"], along.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*inner, 1)
    ramp.color_ramp.elements[1].color = (*outer, 1)
    ramp.color_ramp.elements[1].position = 0.55
    nt.links.new(along.outputs["Result"], ramp.inputs["Fac"])
    flow = nt.nodes.new("ShaderNodeValue")
    flow.name = "Flow"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (streak_scale, streak_scale, streak_scale * 0.07)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(flow.outputs[0], comb.inputs["Z"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(comb.outputs[0], mp.inputs["Location"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nzr = nt.nodes.new("ShaderNodeMapRange")
    nzr.interpolation_type = "SMOOTHSTEP"
    nzr.inputs["From Min"].default_value, nzr.inputs["From Max"].default_value = 0.45, 0.7
    nzr.inputs["To Min"].default_value, nzr.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(nz.outputs["Fac"], nzr.inputs["Value"])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(along.outputs["Result"], fade.inputs["Value"])
    hot = nt.nodes.new("ShaderNodeMath")                               # the shock layer and the shoulder: hottest
    hot.operation = "MULTIPLY"
    hot.inputs[1].default_value = -1.0 / 1.2
    nt.links.new(sep.outputs["Z"], hot.inputs[0])
    hexp = nt.nodes.new("ShaderNodeMath")
    hexp.operation = "EXPONENT"
    nt.links.new(hot.outputs[0], hexp.inputs[0])
    hk = nt.nodes.new("ShaderNodeMath")
    hk.operation = "MULTIPLY_ADD"
    hk.inputs[1].default_value, hk.inputs[2].default_value = 3.0, 0.35
    nt.links.new(hexp.outputs[0], hk.inputs[0])
    # a bounding mask (cylinder r < rmax, zmin < z < zmax): the gas glows only where its hull is, even if a ray's volume stack
    # goes wrong where the hull nears other surfaces (Cycles then integrates the emission to the far Earth: a white streak)
    rmax, zmin, zmax = bounds
    rad = nt.nodes.new("ShaderNodeVectorMath")
    rad.operation = "LENGTH"
    cxy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], cxy.inputs["X"])
    nt.links.new(sep.outputs["Y"], cxy.inputs["Y"])
    nt.links.new(cxy.outputs[0], rad.inputs[0])
    masks = []
    for src, op, lim in ((rad, "LESS_THAN", rmax), (sep, "GREATER_THAN", zmin), (sep, "LESS_THAN", zmax)):
        c = nt.nodes.new("ShaderNodeMath")
        c.operation = op
        c.inputs[1].default_value = lim
        nt.links.new(src.outputs["Value"] if src is rad else src.outputs["Z"], c.inputs[0])
        masks.append(c)
    acc = nzr
    for other in (fade, hk, *masks):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(acc.outputs[0], mul.inputs[0])
        nt.links.new(other.outputs[0], mul.inputs[1])
        acc = mul
    gl = nt.nodes.new("ShaderNodeValue")
    gl.name = "Glow"
    gl.outputs[0].default_value = 1.0
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    nt.links.new(acc.outputs[0], k.inputs[0])
    nt.links.new(gl.outputs[0], k.inputs[1])
    s = nt.nodes.new("ShaderNodeMath")
    s.operation = "MULTIPLY"
    s.inputs[1].default_value = strength
    nt.links.new(k.outputs[0], s.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(s.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Volume"])
    return mt


def _ring(name, loop):
    """A closed solid of revolution from a closed (r, z) loop (spun about z, poles merged): the hull of a volume."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((max(r, 0.0), 0.0, z)) for r, z in loop]
    n = len(vs)
    edges = [bm.edges.new((vs[k], vs[(k + 1) % n])) for k in range(n)
             if not (loop[k][0] <= 0.0 and loop[(k + 1) % n][0] <= 0.0)]        # no edge along the axis itself
    bmesh.ops.spin(bm, geom=vs + edges, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=SEG, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shock_loop(n: int = 24):
    """The shock layer: the gas between the bow shock (0.29 m ahead of the shield's centre, closer toward the rim) and the
    shield's face. It stops just short of the face and the shoulder: a volume must not overlap the capsule's surfaces."""
    d = m.shock_standoff_m()
    rr = RIM - 0.03
    outer = [(rr * k / n, _cap_z(rr * k / n) - d * (1.0 - 0.7 * (k / n) ** 2) - 0.006) for k in range(n + 1)]
    inner = [(rr * k / n, _cap_z(rr * k / n) - 0.006) for k in range(n, -1, -1)]
    return outer + inner


def sheet_loop(length=11.0, n=36):
    """The shear layer peeling off the shoulder: a hollow cone of hot gas wrapping the backshell at a distance, closing to a
    neck about two diameters behind; thin at the shoulder, thicker downstream."""
    cl = []
    for k in range(n + 1):
        u = k / n
        z = 0.1 + length * u ** 1.25
        r = (RIM + 0.12) + 0.65 * math.sin(math.pi * min(1.0, u * 1.4) / 2) * (1 - u) - (RIM - 0.25) * u ** 1.6
        th = 0.08 + 0.55 * u
        cl.append((r, z, th))
    outer = [(r + th / 2, z) for r, z, th in cl]
    inner = [(max(0.02, r - th / 2), z) for r, z, th in reversed(cl)]
    return outer + inner


def wake_loop(z0=8.0, length=60.0, n=30):
    """The wake behind the neck: a narrowing column of glowing gas."""
    pts = [(0.0, z0)]
    for k in range(n + 1):
        u = k / n
        pts.append(((0.55 + 0.9 * math.sin(math.pi * min(1.0, u * 3)) * 0.5) * (1 - u) + 0.08, z0 + length * u))
    pts.append((0.0, z0 + length))
    return pts


def build():
    """Returns the capsule's root (an empty: its local axes are the capsule's), its parts, the plasma shells and the shield's
    glow control."""
    root = bpy.data.objects.new("Orion", None)
    bpy.context.scene.collection.objects.link(root)
    shield = _lathe("Orion heat shield", shield_profile(), uv_tile="planar")
    smat, sglow = shield_material()
    shield.data.materials.append(smat)
    back = _lathe("Orion backshell", backshell_profile())
    back.data.materials.append(backshell_material())
    tun_prof = [(0.86, 2.72), (0.70, 2.74), (0.62, 2.76), (0.62, 3.06), (0.55, 3.10)]
    tunnel = _lathe("Orion docking tunnel", tun_prof, closed_top=True)
    tm, _, tb = _nodes("Orion tunnel")
    tb.inputs["Base Color"].default_value = (0.55, 0.55, 0.56, 1)
    tb.inputs["Metallic"].default_value = 0.9
    tb.inputs["Roughness"].default_value = 0.3
    tunnel.data.materials.append(tm)
    parts = [shield, back, tunnel]
    # four side windows, thruster ports: dark glass set into the cone
    gm, _, gb = _nodes("Orion window")
    gb.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1)
    gb.inputs["Roughness"].default_value = 0.05
    gb.inputs["Specular IOR Level"].default_value = 1.0
    pm, _, pb = _nodes("Orion thruster port")
    pb.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    pb.inputs["Roughness"].default_value = 0.6
    z_w = 1.05
    r_w = backshell_profile()[8][0] - math.tan(m.CONE_HALF) * (z_w - backshell_profile()[8][1])
    for k, ang in enumerate((20, 70, 200, 250)):
        a = math.radians(ang)
        n = Vector((math.cos(a) * math.cos(m.CONE_HALF), math.sin(a) * math.cos(m.CONE_HALF), math.sin(m.CONE_HALF)))
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        w = bpy.context.object
        w.name = f"Orion window {k}"
        w.scale = (0.23, 0.30, 0.02)
        w.location = Vector((r_w * math.cos(a), r_w * math.sin(a), z_w)) + n * 0.002
        w.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        w.data.materials.append(gm)
        parts.append(w)
    for k in range(12):
        a = math.radians(15 + 30 * k)
        z = 2.1
        r = backshell_profile()[8][0] - math.tan(m.CONE_HALF) * (z - backshell_profile()[8][1])
        n = Vector((math.cos(a) * math.cos(m.CONE_HALF), math.sin(a) * math.cos(m.CONE_HALF), math.sin(m.CONE_HALF)))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.02, vertices=16)
        p = bpy.context.object
        p.name = f"Orion thruster {k}"
        p.location = Vector((r * math.cos(a), r * math.sin(a), z)) + n * 0.005
        p.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        p.data.materials.append(pm)
        parts.append(p)
    # the plasma: bow shock and sheath (bright, short), the wake (long, cooler colours), and an outer glow
    shells = []
    for name, loop, ln, inner, outer, st, sc in (
            ("Plasma shock layer", shock_loop(), 1.0, (1.0, 0.3, 0.05), (1.0, 0.24, 0.04), 7.0, 3.0),
            ("Plasma shear layer", sheet_loop(), 12.0, (1.0, 0.32, 0.06), (1.0, 0.2, 0.12), 12.0, 1.3),
            ("Plasma wake", wake_loop(), 68.0, (1.0, 0.28, 0.08), (0.75, 0.22, 0.4), 6.0, 0.7)):
        ob = _ring(name, loop)
        rs_, zs = [p[0] for p in loop], [p[1] for p in loop]
        ob.data.materials.append(plasma_volume(name, inner, outer, st, ln, sc, (max(rs_) + 0.02, min(zs) - 0.02, max(zs) + 0.02)))
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False
        shells.append(ob)
    lamps = []                                                     # the hot gas at the shoulder lights the backshell orange
    for k in range(8):
        a = 2 * math.pi * k / 8
        bpy.ops.object.light_add(type="POINT", location=(3.1 * math.cos(a), 3.1 * math.sin(a), 0.8))
        lp = bpy.context.object
        lp.name = f"Plasma light {k}"
        lp.data.color, lp.data.shadow_soft_size = (1.0, 0.55, 0.32), 0.8
        lamps.append(lp)
    for ob in parts + shells + lamps:
        ob.parent = root
    return {"root": root, "parts": parts, "shells": shells, "shield": shield, "shield_glow": sglow, "lamps": lamps,
            "back": [back, tunnel] + parts[3:], "all": parts + shells + lamps}


def set_glow(cap: dict, g: float, flow: float):
    cap["shield_glow"].outputs[0].default_value = 1.1 * g
    for ob in cap["shells"]:
        nt = ob.data.materials[0].node_tree
        nt.nodes["Glow"].outputs[0].default_value = g
        nt.nodes["Flow"].outputs[0].default_value = flow
    for lp in cap["lamps"]:
        lp.data.energy = 900.0 * g
