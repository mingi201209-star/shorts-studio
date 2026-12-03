"""Long-form 2 render helpers shared by the sets (Blender only)."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

FRAME = (1920, 1080)


def scene_setup(samples: int, exposure: float = -0.2):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Base Contrast"
    sc.view_settings.exposure = exposure
    sc.render.use_persistent_data = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


def smooth(u: float) -> float:
    return 0.5 * u + 0.5 * u * u * (3 - 2 * u)


def lerp_cam(a: dict, b: dict, u: float, ease: bool = True) -> dict:
    uc = smooth(u) if ease else min(1.0, max(0.0, u))             # linear: a drift that never comes to rest (no held frames at the ends)
    mix = lambda x, y: tuple(p + (q - p) * uc for p, q in zip(x, y))       # noqa: E731
    return {"loc": mix(a["loc"], b["loc"]), "target": mix(a["target"], b["target"]), "lens": a["lens"] + (b["lens"] - a["lens"]) * uc,
            "fstop": a["fstop"], "roll": a.get("roll", 0.0) + (b.get("roll", 0.0) - a.get("roll", 0.0)) * uc}


def apply_cam(camob, c: dict, offset=Vector((0, 0, 0)), clip=(0.02, 2.0e7), shake: Vector | None = None):
    loc = Vector(c["loc"]) + offset + (shake if shake is not None else Vector())
    tgt = Vector(c["target"]) + offset
    d = camob.data
    d.sensor_fit, d.sensor_width, d.lens = "HORIZONTAL", 36.0, c["lens"]
    d.clip_start, d.clip_end = clip
    d.dof.use_dof = c["fstop"] > 0
    if d.dof.use_dof:
        d.dof.focus_distance = (tgt - loc).length
        d.dof.aperture_fstop = c["fstop"]
    camob.location = loc
    q = (tgt - loc).to_track_quat("-Z", "Y")
    camob.rotation_euler = q.to_euler()
    if c.get("roll"):
        camob.rotation_euler.rotate_axis("Z", math.radians(c["roll"]))


def jitter(t: float, k: float) -> Vector:
    return Vector((math.sin(37.0 * t) + 0.5 * math.sin(91.0 * t + 1.0), math.sin(43.0 * t + 2.0), math.sin(29.0 * t + 0.4) + 0.4 * math.sin(77.0 * t))) * k


def mat(name, colour, rough=0.5, metal=0.0, emit=None, strength=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return mt


def show(objs, on: bool):
    for o in objs:
        o.hide_render = not on
        o.hide_viewport = not on


def bloom(sc, threshold: float = 1.0, strength: float = 0.35, size: float = 0.6):
    """A camera's glow around very bright things (the plasma, the sun on metal): the compositor's bloom on the render."""
    ng = bpy.data.node_groups.new("LF02 bloom", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Threshold"].default_value = threshold
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = size
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    ng.links.new(g.outputs["Image"], out.inputs[0])
    sc.render.use_compositing = True
    return g


def sky(sc, elevation_deg: float, rotation_deg: float, strength: float = 0.25, altitude: float = 0.0, sun_size: float = 0.545):
    """A physical sky (multiple scattering): the sun's height and bearing set the colour of the whole sky."""
    w = bpy.data.worlds.new("Sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    s = nt.nodes.new("ShaderNodeTexSky")
    s.sky_type = "MULTIPLE_SCATTERING"
    s.sun_elevation = math.radians(elevation_deg)
    s.sun_rotation = math.radians(rotation_deg)
    s.altitude = altitude
    s.sun_size = math.radians(sun_size)
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(s.outputs["Color"], bg.inputs["Color"])
    return s


def sun_lamp(elevation_deg: float, rotation_deg: float, energy: float, colour=(1.0, 0.97, 0.92), angle_deg=0.53):
    """A sun lamp matching sky(): light travelling down from that elevation and bearing."""
    el, ro = math.radians(elevation_deg), math.radians(rotation_deg)
    d = Vector((-math.sin(ro) * math.cos(el), math.cos(ro) * math.cos(el) * -1.0, -math.sin(el)))
    bpy.ops.object.light_add(type="SUN")
    s = bpy.context.object
    s.data.energy, s.data.color, s.data.angle = energy, colour, math.radians(angle_deg)
    s.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return s


def ocean(name: str, size: float, wave_scale: float, choppiness: float = 1.0, resolution: int = 12, colour=(0.008, 0.03, 0.05)):
    """Open water: the ocean modifier's waves, a dark blue-green glossy surface with foam on the crests."""
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    o = bpy.context.object
    o.name = name
    md = o.modifiers.new("Ocean", "OCEAN")
    md.geometry_mode = "GENERATE"
    md.size = size / 50.0
    md.spatial_size = 50
    md.repeat_x = md.repeat_y = 1
    md.resolution = resolution
    md.wave_scale = wave_scale
    md.choppiness = choppiness
    md.wind_velocity = 9.0
    md.use_foam = True
    md.foam_layer_name = "foam"
    md.foam_coverage = 0.25
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["IOR"].default_value = 1.33
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "foam"
    fm = nt.nodes.new("ShaderNodeMapRange")
    fm.inputs["From Min"].default_value, fm.inputs["From Max"].default_value = 0.3, 0.9
    nt.links.new(at.outputs["Fac"], fm.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(fm.outputs["Result"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*colour, 1)
    mix.inputs["B"].default_value = (0.8, 0.82, 0.83, 1)
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.05, 0.7
    nt.links.new(fm.outputs["Result"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    o.data.materials.append(mt)
    return o, md
