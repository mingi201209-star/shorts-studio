"""EP.42 photoreal base (Blender only): the Earth at true scale 420 km below, from NASA imagery (Blue Marble day map, its water
mask for the oceans' sun glint, a cloud layer that casts shadows, the atmosphere's thin blue limb), black space, hard sunlight,
and the whole International Space Station from NASA's model (assets/nasa_iss; materials assigned here: solar arrays with NASA's
cell texture, white beta-cloth on the pressurised modules with real wrinkles, brushed aluminium truss, white radiators).

World frame: the station's centre at the origin, flying toward +y, the truss along x, the Earth's centre straight down (-z).
No text anywhere."""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ASSETS = Path(__file__).resolve().parents[2] / "assets/nasa_iss"
R_EARTH = 6_371_000.0
ALT = 420_000.0
EARTH_C = (0.0, 0.0, -(R_EARTH + ALT))
ISS_SCALE = 2.4                    # NASA's model (B) is 45 m across the arrays; the real station is about 109 m
MODULE_MATS = ("blinn1SG", "blinn3SG", "lambert4SG", "lambert6SG", "initialShadingGr")
TRUSS_MATS = ("lambert3SG", "anisotropic1SG", "apollohorns_blin", "bendedtruss_blin")
SOLAR_MATS = ("lambert7SG",)
RADIATOR_MATS = ("soyuz_blinn4SG",)
STRAY_MAT = "bendedtruss_bli1"     # a stray shape floating above the model


def _img(name: str, non_color: bool = False):
    im = bpy.data.images.load(str(name if Path(name).is_absolute() else ASSETS / name), check_existing=True)
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    return im


def _new_mat(name):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    return mt, mt.node_tree, mt.node_tree.nodes.get("Principled BSDF")


def world(scene, stars: float = 0.5):
    """Black space with faint stars (a camera exposed for sunlight barely records them)."""
    scene.world = bpy.data.worlds.new("Space")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = nt.nodes.get("Background")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 900.0
    nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.02, (0, 0, 0, 1)
    nt.links.new(vo.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = stars


def sun(name="Sun", direction=(0.55, 0.35, -0.75), energy=6.0):
    """A sun lamp: direction is where its light travels. The scene uses two linked to their receivers (light linking): one
    lights the station and nearby things, one the planet, so the station never throws a (float-precision) shadow 420 km down."""
    bpy.ops.object.light_add(type="SUN")
    s = bpy.context.object
    s.name = name
    s.data.energy, s.data.angle, s.data.color = energy, math.radians(0.53), (1.0, 0.98, 0.95)
    s.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return s


def link_light(light, objects, name):
    """Light linking: the lamp lights only these objects (and only they shadow its light)."""
    col = bpy.data.collections.new(name)
    for o in objects:
        col.objects.link(o)
    light.light_linking.receiver_collection = col
    light.light_linking.blocker_collection = col
    return col


def _sphere(name, r, segs=384, rings=192, centre=EARTH_C):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=centre)
    ob = bpy.context.object
    ob.name = name
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


REGION = {"file": "region_viirs_2024-03-10.jpg", "lat": (10.0, 42.0), "lon": (-95.0, -60.0)}   # NOAA-20 VIIRS true colour (NASA GIBS)
NADIR = (21.0, -78.0)              # the station is over eastern Cuba, flying north (+y): the Bahamas and Florida ahead


def _geo(nt):
    """Latitude and longitude (radians) of the shaded point, from its object-space direction."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    nt.links.new(tc.outputs["Object"], nrm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nrm.outputs["Vector"], sep.inputs[0])
    lon = nt.nodes.new("ShaderNodeMath")
    lon.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Y"], lon.inputs[0])
    nt.links.new(sep.outputs["X"], lon.inputs[1])
    lat = nt.nodes.new("ShaderNodeMath")
    lat.operation = "ARCSINE"
    nt.links.new(sep.outputs["Z"], lat.inputs[0])
    return lat, lon


def _lin(nt, src, mul, add):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY_ADD"
    nt.links.new(src.outputs[0], n.inputs[0])
    n.inputs[1].default_value, n.inputs[2].default_value = mul, add
    return n


def _uv(nt, u, v):
    c = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u.outputs[0], c.inputs[0])
    nt.links.new(v.outputs[0], c.inputs[1])
    return c


def _region_mask(nt, ur, vr, edge=0.04):
    """1 inside the regional image, easing to 0 over its outer `edge` (in its own 0..1 coordinates)."""
    parts = []
    for src in (ur, vr):
        for flip in (False, True):
            x = _lin(nt, src, -1.0, 1.0) if flip else src
            sm = nt.nodes.new("ShaderNodeMapRange")
            sm.interpolation_type = "SMOOTHSTEP"
            sm.inputs["From Min"].default_value, sm.inputs["From Max"].default_value = 0.0, edge
            nt.links.new(x.outputs[0], sm.inputs["Value"])
            parts.append(sm)
    acc = parts[0]
    for p in parts[1:]:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(acc.outputs[0], mul.inputs[0])
        nt.links.new(p.outputs[0], mul.inputs[1])
        acc = mul
    return acc


def earth(lat_c: float = NADIR[0], lon_c: float = NADIR[1], region: dict | None = None, alt: float = ALT, heading: float = 0.0):
    """The planet: NASA's Blue Marble everywhere, and under the station a real day's NOAA-20 VIIRS image (about 460 m a pixel,
    clouds and all) blended in; the oceans glossy (sun glint) from the water mask; outside the regional image a cloud layer 10 km up;
    the atmosphere's blue limb 90 km up. The globe is turned so (lat_c, lon_c) lies straight below the station (alt metres up),
    north ahead (+y), or `heading` degrees east of north ahead (EP.43 uses its own region, altitude and heading)."""
    region = region or REGION
    centre = (0.0, 0.0, -(R_EARTH + alt))
    mt, nt, b = _new_mat("Earth")
    lat, lon = _geo(nt)
    u = _lin(nt, lon, 1.0 / (2 * math.pi), 0.5)
    v = _lin(nt, lat, 1.0 / math.pi, 0.5)
    day = nt.nodes.new("ShaderNodeTexImage")
    day.image = _img("earth_day.jpg")
    day.interpolation = "Cubic"
    nt.links.new(_uv(nt, u, v).outputs[0], day.inputs["Vector"])
    (la0, la1), (lo0, lo1) = region["lat"], region["lon"]
    ur = _lin(nt, lon, 180.0 / math.pi / (lo1 - lo0), -lo0 / (lo1 - lo0))
    vr = _lin(nt, lat, 180.0 / math.pi / (la1 - la0), -la0 / (la1 - la0))
    reg = nt.nodes.new("ShaderNodeTexImage")
    reg.image = _img(region["file"])
    reg.interpolation = "Cubic"
    reg.extension = "EXTEND"
    nt.links.new(_uv(nt, ur, vr).outputs[0], reg.inputs["Vector"])
    mask = _region_mask(nt, ur, vr)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(mask.outputs[0], mix.inputs["Factor"])
    nt.links.new(day.outputs["Color"], mix.inputs["A"])
    nt.links.new(reg.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    water = nt.nodes.new("ShaderNodeTexImage")
    water.image = _img("earth_water.png", non_color=True)
    nt.links.new(_uv(nt, u, v).outputs[0], water.inputs["Vector"])
    rough = nt.nodes.new("ShaderNodeMapRange")                       # land rough, ocean glossy
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.85, 0.3
    nt.links.new(water.outputs["Color"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.5
    planet = _sphere("Earth", R_EARTH, centre=centre)
    planet.data.materials.append(mt)
    cm, nt, b = _new_mat("Clouds")
    lat, lon = _geo(nt)
    u = _lin(nt, lon, 1.0 / (2 * math.pi), 0.5)
    v = _lin(nt, lat, 1.0 / math.pi, 0.5)
    cl = nt.nodes.new("ShaderNodeTexImage")
    cl.image = _img("earth_clouds.jpg", non_color=True)
    cl.interpolation = "Cubic"
    nt.links.new(_uv(nt, u, v).outputs[0], cl.inputs["Vector"])
    b.inputs["Base Color"].default_value = (0.92, 0.93, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.95
    ur = _lin(nt, lon, 180.0 / math.pi / (lo1 - lo0), -lo0 / (lo1 - lo0))
    vr = _lin(nt, lat, 180.0 / math.pi / (la1 - la0), -la0 / (la1 - la0))
    inv = _lin(nt, _region_mask(nt, ur, vr), -1.0, 1.0)              # the regional image has its own clouds
    ca = nt.nodes.new("ShaderNodeMath")
    ca.operation = "MULTIPLY"
    nt.links.new(cl.outputs["Color"], ca.inputs[0])
    nt.links.new(inv.outputs[0], ca.inputs[1])
    nt.links.new(ca.outputs[0], b.inputs["Alpha"])
    clouds = _sphere("Earth clouds", R_EARTH + 10_000.0, centre=centre)
    clouds.data.materials.append(cm)
    am = bpy.data.materials.new("Atmosphere")
    am.use_nodes = True
    nt = am.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.25, 0.5, 1.0, 1)
    em.inputs["Strength"].default_value = 3.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.02
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 3.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs["Value"], mixs.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mixs.inputs[1])
    nt.links.new(em.outputs["Emission"], mixs.inputs[2])
    nt.links.new(mixs.outputs["Shader"], out.inputs["Surface"])
    atmo = _sphere("Atmosphere", R_EARTH + 90_000.0, centre=centre)
    atmo.data.materials.append(am)
    rot = (Matrix.Rotation(math.radians(heading), 4, "Z") @ Matrix.Rotation(math.radians(-90.0), 4, "Z") @ Matrix.Rotation(math.radians(lat_c - 90.0), 4, "Y")
           @ Matrix.Rotation(math.radians(-lon_c), 4, "Z"))
    for ob in (planet, clouds, atmo):
        ob.matrix_world = Matrix.Translation(centre) @ rot
    atmo.visible_shadow = False
    return {"parts": [planet, clouds, atmo], "planet": planet, "clouds": clouds, "atmo": atmo}


def _iss_materials():
    mod, nt, b = _new_mat("ISS beta cloth")
    b.inputs["Base Color"].default_value = (0.82, 0.81, 0.78, 1)
    b.inputs["Roughness"].default_value = 0.7
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wr = nt.nodes.new("ShaderNodeTexImage")
    wr.image = _img("mli_wrinkles.png", non_color=True)
    wr.projection = "BOX"
    wr.projection_blend = 0.3
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.35, 0.35, 0.35)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wr.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(wr.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.7, 0.69, 0.66, 1)
    mix.inputs["B"].default_value = (0.86, 0.85, 0.82, 1)
    nt.links.new(wr.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    truss, _, b = _new_mat("ISS aluminium")
    b.inputs["Base Color"].default_value = (0.62, 0.63, 0.65, 1)
    b.inputs["Metallic"].default_value = 0.85
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Anisotropic"].default_value = 0.5
    rad, _, b = _new_mat("ISS radiator")
    b.inputs["Base Color"].default_value = (0.9, 0.9, 0.88, 1)
    b.inputs["Roughness"].default_value = 0.45
    sol, nt, b = _new_mat("ISS solar array")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = _img("solar_cell.png")
    im.projection = "BOX"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.9, 0.9, 0.45)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    nt.links.new(im.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.3
    b.inputs["Roughness"].default_value = 0.25
    dark, _, b = _new_mat("ISS dark")
    b.inputs["Base Color"].default_value = (0.12, 0.12, 0.13, 1)
    b.inputs["Roughness"].default_value = 0.5
    return mod, truss, rad, sol, dark


def station():
    """NASA's ISS model, scaled to the real size, turned so its modules point along +y (the direction of flight), the truss
    along x, and dressed in realistic materials. Returns its parts and a root empty."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "iss_b.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    mod, truss, rad, sol, dark = _iss_materials()
    root = bpy.data.objects.new("ISS root", None)
    bpy.context.collection.objects.link(root)
    # model axes -> world: model y (truss) -> world x, model z (module stack) -> world y, model x -> world z
    turn = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    keep, gone = [], set()
    others = [o for o in new if o.type != "MESH"]
    for o in list(new):
        if o.type != "MESH":
            continue
        names = [s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
        if names and all(n == STRAY_MAT for n in names):
            gone.add(o.name)
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        for s in o.material_slots:
            n = s.material.name.split(".")[0] if s.material else ""
            s.material = mod if n in MODULE_MATS else truss if n in TRUSS_MATS else sol if n in SOLAR_MATS else rad if n in RADIATOR_MATS else dark
        keep.append(o)
    new = keep + others
    for o in new:
        if o.parent is None:
            o.matrix_world = turn @ Matrix.Scale(ISS_SCALE, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in keep:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    ctr = (lo + hi) / 2
    for o in new:
        if o.parent is None:
            o.matrix_world = Matrix.Translation(-ctr) @ o.matrix_world
            o.parent = root
    bpy.context.view_layer.update()
    return {"root": root, "parts": keep, "box": (lo - ctr, hi - ctr)}
