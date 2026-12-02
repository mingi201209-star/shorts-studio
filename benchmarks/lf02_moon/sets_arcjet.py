"""Long-form 2 set "arcjet": a ground test of the shield's material (NASA Ames' arc jets): inside the test chamber a sample of Avcoat
on a water-cooled holder faces a nozzle that blasts it with a jet of air heated into plasma by an electric arc; the face chars and
glows. In "crack", as in the post-flight tests that reproduced Artemis I, the char cracks and a piece breaks off."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from benchmarks.lf02_moon import common as c

EXPOSURE = -1.0
SAMPLE_AT = Vector((0.55, 0.0, 0.0))
CAMS = {
    "test": (c.cam((0.25, -1.3, 0.25), (0.25, 0.0, 0.0), 35.0), c.cam((0.3, -1.15, 0.22), (0.3, 0.0, 0.0), 35.0), {"crack": False}),
    "crack": (c.cam((0.38, -0.5, 0.12), (0.52, 0.0, 0.0), 55.0, 4.0), c.cam((0.4, -0.44, 0.11), (0.52, 0.0, 0.0), 55.0, 4.0), {"crack": True}),
}


def build(sc, camob):
    sc.world = bpy.data.worlds.new("Chamber")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
    steel = c.mat("Chamber steel", (0.25, 0.25, 0.26), rough=0.35, metal=1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.4, depth=4.0, vertices=64, rotation=(0, math.pi / 2, 0), end_fill_type="NOTHING")
    ch = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
    ch.data.materials.append(steel)
    copper = c.mat("Nozzle", (0.55, 0.3, 0.18), rough=0.3, metal=1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.12, radius2=0.32, depth=0.5, location=(-0.6, 0, 0), rotation=(0, math.pi / 2, 0))
    noz = bpy.context.object
    noz.data.materials.append(copper)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.12, radius2=0.42, depth=1.1, location=(-0.0, 0, 0), rotation=(0, math.pi / 2, 0))
    jet = bpy.context.object
    jet.name = "Plasma jet"
    vm = bpy.data.materials.new("Arc jet plasma")
    vm.use_nodes = True
    vn = vm.node_tree
    for n in list(vn.nodes):
        if n.type != "OUTPUT_MATERIAL":
            vn.nodes.remove(n)
    em = vn.nodes.new("ShaderNodeEmission")
    tc = vn.nodes.new("ShaderNodeTexCoord")
    sp = vn.nodes.new("ShaderNodeSeparateXYZ")
    vn.links.new(tc.outputs["Object"], sp.inputs[0])
    ramp = vn.nodes.new("ShaderNodeValToRGB")                       # pinkish-white from the nozzle to orange at the sample
    ramp.color_ramp.elements[0].color = (1.0, 0.55, 0.75, 1)
    ramp.color_ramp.elements[1].color = (1.0, 0.45, 0.2, 1)
    mr = vn.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.55, 0.55
    vn.links.new(sp.outputs["Z"], mr.inputs["Value"])
    vn.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nz = vn.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    mpn = vn.nodes.new("ShaderNodeMapping")
    mpn.name = "Flow"
    mpn.inputs["Scale"].default_value = (2.0, 2.0, 0.3)
    vn.links.new(tc.outputs["Object"], mpn.inputs["Vector"])
    vn.links.new(mpn.outputs["Vector"], nz.inputs["Vector"])
    rr = vn.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.15, 1.3
    vn.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    vn.links.new(ramp.outputs["Color"], em.inputs["Color"])
    vn.links.new(rr.outputs["Result"], em.inputs["Strength"])
    vn.links.new(em.outputs[0], vn.nodes["Material Output"].inputs["Volume"])
    jet.data.materials.append(vm)
    jet.visible_shadow = False
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.04, vertices=64, location=SAMPLE_AT, rotation=(0, math.pi / 2, 0))
    sample = bpy.context.object
    sm = bpy.data.materials.new("Sample face")
    sm.use_nodes = True
    st = sm.node_tree
    b = st.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.03, 0.025, 0.02, 1)
    b.inputs["Roughness"].default_value = 0.9
    vo = st.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 70.0
    tco = st.nodes.new("ShaderNodeTexCoord")
    st.links.new(tco.outputs["Object"], vo.inputs["Vector"])
    crk = st.nodes.new("ShaderNodeMapRange")
    crk.inputs["From Min"].default_value, crk.inputs["From Max"].default_value = 0.0, 0.05
    crk.inputs["To Min"].default_value, crk.inputs["To Max"].default_value = 1.0, 0.0
    st.links.new(vo.outputs["Distance"], crk.inputs["Value"])
    cv = st.nodes.new("ShaderNodeValue")
    cv.name = "Crack"
    cm2 = st.nodes.new("ShaderNodeMath")
    cm2.operation = "MULTIPLY"
    st.links.new(crk.outputs["Result"], cm2.inputs[0])
    st.links.new(cv.outputs[0], cm2.inputs[1])
    base = st.nodes.new("ShaderNodeMath")
    base.operation = "MULTIPLY_ADD"
    base.inputs[1].default_value, base.inputs[2].default_value = 25.0, 2.5
    st.links.new(cm2.outputs[0], base.inputs[0])
    bb = st.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 1700.0
    st.links.new(bb.outputs["Color"], b.inputs["Emission Color"])
    st.links.new(base.outputs[0], b.inputs["Emission Strength"])
    sample.data.materials.append(sm)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.5, vertices=48, location=SAMPLE_AT + Vector((0.27, 0, 0)), rotation=(0, math.pi / 2, 0))
    holder = bpy.context.object
    holder.data.materials.append(c.mat("Holder", (0.6, 0.6, 0.62), rough=0.25, metal=1.0))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    chip = bpy.context.object
    chip.scale = (0.004, 0.012, 0.01)
    chip.data.materials.append(c.mat("Chip", (0.03, 0.02, 0.02), rough=0.9, emit=(1.0, 0.4, 0.1), strength=8.0))
    bpy.ops.object.light_add(type="POINT", location=SAMPLE_AT + Vector((-0.2, 0, 0)))
    lp = bpy.context.object
    lp.data.energy, lp.data.color = 120.0, (1.0, 0.55, 0.4)
    c.bloom(sc, threshold=0.9, strength=0.5, size=0.7)
    return {"cam": camob, "flow": mpn, "sample_mat": sm, "chip": chip}


def place(ctx, st):
    ca, cb, ex = CAMS[st["kind"]]
    t, u = st["shot_t"], st["u"]
    ctx["flow"].inputs["Location"].default_value = (0.0, 0.0, -4.0 * st["film_t"])
    crack = min(1.0, max(0.0, (u - 0.25) / 0.4)) if ex["crack"] else 0.0
    ctx["sample_mat"].node_tree.nodes["Crack"].outputs[0].default_value = crack
    chip = ctx["chip"]
    k = max(0.0, u - 0.7) * st["shot_len"]
    chip.hide_render = not ex["crack"] or k <= 0
    chip.location = SAMPLE_AT + Vector((-0.021 - 0.25 * k, -0.06 * k - 0.015, 0.012 + 0.15 * k - 0.4 * k * k))
    chip.rotation_euler = (5 * k, 3 * k, 0)
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.005, 50.0), shake=c.jitter(st["film_t"], 0.0015))
    return {"crack": round(crack, 3)}
