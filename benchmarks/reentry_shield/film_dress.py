"""EP.43 "dressing" over Long-form 2's sets (owner, 2026-12-03: "quality like GTA 6"): applied after a set is built, without changing
the set files. A real sky (Poly Haven's CC0 HDRI "Kloofendal 48d Partly Cloudy (Pure Sky)", its clouds and its sun, which then lights
the ocean and the parachutes), a detailed recovery boat (rigid-hulled inflatable: tapered tubes, V hull, console, outboard) with navy
divers in wetsuits and masks, a cabin with live glass-cockpit screens (graphics only, no text) and warm practical light, the cut-open
shield's embers, and a film grade on every frame (bloom, slight lens dispersion, vignette). No text anywhere.

The HDRI is fetched by fetch_assets() (pinned SHA-256) and is not in git."""
from __future__ import annotations

import hashlib
import math
import urllib.request
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.identity import dummy
from benchmarks.lf02_moon import common as c

ROOT = Path(__file__).resolve().parents[2]
HDRI = ROOT / "assets/polyhaven/kloofendal_48d_partly_cloudy_puresky_4k.exr"
HDRI_URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/kloofendal_48d_partly_cloudy_puresky_4k.exr"
HDRI_SHA256 = "c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16"
SUN_FROM = Vector((0.45, -1.0, 0.0)).normalized()        # the ocean's sun: behind the cameras' right shoulder (they look +y)


def fetch_assets() -> None:
    if HDRI.exists() and hashlib.sha256(HDRI.read_bytes()).hexdigest() == HDRI_SHA256:
        return
    HDRI.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(HDRI_URL, HDRI)
    if hashlib.sha256(HDRI.read_bytes()).hexdigest() != HDRI_SHA256:
        raise SystemExit("the HDRI does not match its pinned hash")


# ------------------------------------------------------------------------------------------------------------------- the grade
def grade(sc, bloom=(1.2, 0.3, 0.6), dispersion=0.012, vignette=0.0, haze=None):
    """The compositor: bloom on the brights, a touch of lens dispersion at the edges, a soft vignette; with haze=(colour, start, depth,
    amount) the air's own haze over distance (the mist pass), so far things fade into the sky."""
    ng = bpy.data.node_groups.new("EP43 grade", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Threshold"].default_value, g.inputs["Strength"].default_value, g.inputs["Size"].default_value = bloom
    src = rl.outputs["Image"]
    if haze:
        colour, start, depth, amount = haze
        sc.view_layers[0].use_pass_mist = True
        if sc.world:
            sc.world.mist_settings.start, sc.world.mist_settings.depth = start, depth
            sc.world.mist_settings.falloff = "QUADRATIC"
        mr = ng.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Max"].default_value = amount
        ng.links.new(rl.outputs["Mist"], mr.inputs["Value"])
        hz = ng.nodes.new("ShaderNodeMix")
        hz.data_type = "RGBA"
        hz.inputs["B"].default_value = (*colour, 1)
        ng.links.new(mr.outputs["Result"], hz.inputs["Factor"])
        ng.links.new(src, hz.inputs["A"])
        src = hz.outputs["Result"]
    ng.links.new(src, g.inputs["Image"])
    last = g.outputs["Image"]
    if dispersion:
        ld = ng.nodes.new("CompositorNodeLensdist")
        ld.inputs["Dispersion"].default_value = dispersion
        ng.links.new(last, ld.inputs["Image"])
        last = ld.outputs["Image"]
    if vignette:
        em = ng.nodes.new("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.95, 0.85)
        bl = ng.nodes.new("CompositorNodeBlur")
        bl.inputs["Size"].default_value = (0.35, 0.35) if bl.inputs["Size"].type == "VECTOR" else 0.35
        try:
            bl.inputs["Type"].default_value = "Fast Gaussian"
        except Exception:
            pass
        ng.links.new(em.outputs["Mask"], bl.inputs["Image"])
        mr = ng.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0 - vignette, 1.0
        ng.links.new(bl.outputs["Image"], mr.inputs["Value"])
        mx = ng.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        ng.links.new(last, mx.inputs["A"])
        ng.links.new(mr.outputs["Result"], mx.inputs["B"])
        last = mx.outputs["Result"]
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(last, out.inputs[0])
    sc.render.use_compositing = True


# ------------------------------------------------------------------------------------------------------------------- the sky
def _hdri_sun(img) -> tuple[float, float]:
    """Longitude and latitude (radians) of the HDRI's sun: its brightest pixel."""
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    lum = px.reshape(h, w, 4)[..., :3].sum(-1)
    y, x = np.unravel_index(int(np.argmax(lum)), lum.shape)
    return (x + 0.5) / w * 2 * math.pi - math.pi, (y + 0.5) / h * math.pi - math.pi / 2


def hdri_sky(sc, sun_from: Vector, strength: float = 1.0):
    """The HDRI as the world, turned so its sun stands in the direction sun_from (horizontal bearing). Returns the sun's direction."""
    fetch_assets()
    w = bpy.data.worlds.new("Sky HDRI")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(HDRI))
    lon, lat = _hdri_sun(env.image)
    # Blender's equirect: u = atan2(d.y, -d.x)/2pi + 0.5, so a pixel at longitude lon is the direction (-cos lon, sin lon)
    want = math.atan2(sun_from.y, -sun_from.x)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, lon - want)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    d = Vector((-math.cos(want) * math.cos(lat), math.sin(want) * math.cos(lat), math.sin(lat)))
    return d.normalized()


def _aim_sun(lamp, sun_dir: Vector, energy: float):
    lamp.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    lamp.data.energy = energy
    lamp.data.angle = math.radians(0.53)


# ------------------------------------------------------------------------------------------------------------------- the boat
def _bump_mat(name, colour, rough, scale, strength, metal=0.0, coat=0.0):
    m = c.mat(name, colour, rough=rough, metal=metal)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 8.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough * 0.8, min(1.0, rough * 1.25)
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return m


def _wet(m, amount=0.6):
    """Wet patches: glossier where a large noise says so."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.5
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.45, 0.6
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
    b.inputs["Coat Weight"].default_value = amount
    nt.links.new(ramp.outputs["Result"], b.inputs["Coat Weight"])
    return m


def _mesh_obj(name, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    return o


def _tube_path(n=40):
    """The collar's centre line (open at the transom): straight sides, then curving in to the bow."""
    pts = []
    for k in range(n + 1):
        u = k / n                                              # 0: port transom, 0.5: bow, 1: starboard transom
        s = 1.0 - abs(2 * u - 1.0)                             # 0 at the transom, 1 at the bow
        y = -3.0 + 5.3 * s
        x = (-1.0 if u < 0.5 else 1.0) * (0.95 if y < 0.9 else 0.95 * math.cos(math.pi / 2 * (y - 0.9) / 1.45) ** 0.8)
        z = 0.42 + 0.25 * max(0.0, (y - 0.5) / 1.8) ** 2       # the bow sweeps up
        pts.append((x, y, z))
    return pts


def _rhib(name, tube_m, strake_m, hull_m, deck_m, black_m, glass_m, steel_m):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    parts = []
    cu = bpy.data.curves.new(name + " collar", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = 0.27, 6, True
    sp = cu.splines.new("POLY")
    pts = _tube_path()
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1.0)
        p.radius = 1.0 - 0.35 * max(0.0, (q[1] - 0.8) / 1.5)  # the tube tapers toward the bow
    sp.use_smooth = True
    col = bpy.data.objects.new(name + " collar", cu)
    bpy.context.scene.collection.objects.link(col)
    col.data.materials.append(tube_m)
    parts.append(col)
    cu2 = cu.copy()                                            # the rubbing strake: a thin band around the tube's outside
    cu2.bevel_depth = 0.05
    st = bpy.data.objects.new(name + " strake", cu2)
    bpy.context.scene.collection.objects.link(st)
    st.scale = (1.17, 1.0, 1.0)
    st.location = (0, 0.0, -0.08)
    cu2.materials.clear()
    cu2.materials.append(strake_m)
    parts.append(st)
    # the V hull under the collar: rings from transom to bow
    rings, verts, faces = 18, [], []
    for i in range(rings + 1):
        y = -3.05 + 5.2 * i / rings
        s = max(0.0, (y - 0.9) / 1.35)
        hw = 0.92 * (1.0 - min(1.0, s) ** 1.6)
        keel = -0.32 + 0.45 * min(1.0, s) ** 2
        verts += [(-hw, y, 0.3), (-hw * 0.9, y, 0.05), (0.0, y, keel), (hw * 0.9, y, 0.05), (hw, y, 0.3)]
    for i in range(rings):
        for k in range(4):
            a = i * 5 + k
            faces.append((a, a + 1, a + 6, a + 5))
    faces.append(tuple(range(4, -1, -1)))
    hull = _mesh_obj(name + " hull", verts, faces, hull_m)
    parts.append(hull)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.6, 0.28))   # the deck
    dk = bpy.context.object
    dk.scale = (1.7, 4.6, 0.06)
    dk.data.materials.append(deck_m)
    parts.append(dk)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.35, 0.72))   # the console
    cn = bpy.context.object
    cn.scale = (0.7, 0.55, 0.85)
    bv = cn.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = 0.05, 3
    cn.data.materials.append(black_m)
    parts.append(cn)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.66, 1.3))   # its windscreen
    ws = bpy.context.object
    ws.scale = (0.68, 0.4, 1.0)
    ws.rotation_euler = (math.radians(65), 0, 0)
    ws.data.materials.append(glass_m)
    parts.append(ws)
    for dx in (-0.36, 0.36):                                    # the console's grab rail
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.5, location=(dx, 0.1, 1.35))
        rl = bpy.context.object
        rl.data.materials.append(steel_m)
        parts.append(rl)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.74, location=(0, 0.1, 1.6), rotation=(0, math.pi / 2, 0))
    parts.append(bpy.context.object)
    bpy.context.object.data.materials.append(steel_m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.9, 0.62))   # the jockey seat
    js = bpy.context.object
    js.scale = (0.55, 0.7, 0.6)
    bv = js.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = 0.08, 4
    js.data.materials.append(black_m)
    parts.append(js)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -3.32, 0.95))  # the outboard's cowling
    ob = bpy.context.object
    ob.scale = (0.48, 0.62, 0.7)
    bv = ob.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = 0.14, 5
    ob.data.materials.append(black_m)
    parts.append(ob)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -3.3, 0.2))
    sh = bpy.context.object
    sh.scale = (0.12, 0.3, 0.9)
    sh.data.materials.append(black_m)
    parts.append(sh)
    for o in parts:
        o.parent = root
    return root, parts


def _diver(name, suit_m, mask_m, tank_m, at, turn):
    d = dummy.build(name)
    for o in d["parts"]:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(mask_m if "eye" in o.name else suit_m)
    bpy.ops.mesh.primitive_cube_add(size=1.0)                  # the mask over the eyes
    mk = bpy.context.object
    mk.scale = (0.2, 0.06, 0.08)
    mk.location = (0, 0.12, 0.13)
    bv = mk.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = 0.02, 3
    mk.data.materials.append(mask_m)
    mk.parent = d["head"]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.55, location=(0, -0.2, 0.32))   # a small air bottle on the back
    tk = bpy.context.object
    tk.data.materials.append(tank_m)
    tk.parent = d["torso"]
    dummy.pose(d, lean=0.1, seated=True)
    d["root"]["at"], d["root"]["turn"] = at, turn
    return d, d["parts"] + [mk, tk]


def dress_ocean(ctx, sc):
    sun_dir = hdri_sky(sc, SUN_FROM, strength=1.0)
    _aim_sun(ctx["sun"], sun_dir, 3.5)
    ctx["sun_dir"] = sun_dir
    snt = ctx["sea"].data.materials[0].node_tree
    sea = snt.nodes["Principled BSDF"]
    sea.inputs["Base Color"].default_value = (0.004, 0.03, 0.045, 1)
    tc = snt.nodes.new("ShaderNodeTexCoord")                   # the small waves and ripples the modifier is too coarse for
    n1 = snt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 0.35, 12.0, 0.62
    snt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    bp = snt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.4
    snt.links.new(n1.outputs["Fac"], bp.inputs["Height"])
    snt.links.new(bp.outputs["Normal"], sea.inputs["Normal"])
    sc.view_settings.look = "AgX - Medium High Contrast"
    ctx["md"].wave_scale = 1.6
    ctx["md"].resolution = 18
    mats = dict(tube_m=_wet(_bump_mat("Hypalon", (0.055, 0.06, 0.065), 0.55, 18.0, 0.08)),
                strake_m=_bump_mat("Strake", (0.85, 0.32, 0.05), 0.5, 30.0, 0.05),
                hull_m=_bump_mat("RHIB glass fibre", (0.42, 0.44, 0.46), 0.3, 6.0, 0.02, coat=0.4),
                deck_m=_bump_mat("Non-skid deck", (0.3, 0.31, 0.32), 0.8, 220.0, 0.4),
                black_m=_bump_mat("Outboard", (0.02, 0.02, 0.022), 0.25, 4.0, 0.02, coat=0.8),
                glass_m=c.mat("Windscreen", (0.6, 0.65, 0.7), rough=0.02),
                steel_m=c.mat("Rail", (0.8, 0.8, 0.82), rough=0.15, metal=1.0))
    mats["glass_m"].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
    suit_m = _wet(_bump_mat("Navy wetsuit", (0.012, 0.012, 0.015), 0.45, 60.0, 0.15), 0.8)
    mask_m = c.mat("Dive mask", (0.02, 0.03, 0.04), rough=0.03, metal=0.6)
    tank_m = _bump_mat("Air bottle", (0.55, 0.56, 0.58), 0.3, 10.0, 0.05, metal=0.8)
    for root, parts in ctx["boats"]:                            # the set's simple boats: replaced
        for o in parts:
            o.hide_render = o.hide_viewport = True
    boats = []
    seats = [((0.6, -1.9), 1.6), ((-0.55, 1.3), -1.3), ((0.6, 1.0), 1.5)]
    for k in range(2):
        root, parts = _rhib(f"RHIB {k}", **mats)
        for j, ((x, y), turn) in enumerate(seats[(1 if k == 0 else 0):]):
            d, dp = _diver(f"Diver {k}{j}", suit_m, mask_m, tank_m, (x, y), turn)
            d["root"].parent = root
            d["root"].matrix_parent_inverse = Matrix.Identity(4)
            d["root"].location = (x, y, 0.42)
            d["root"].rotation_euler = (0, 0, turn)
            parts += dp
        boats.append((root, parts))
    ctx["boats"] = boats
    ctx["crown"] = _splash_crown()


def _splash_crown():
    """The splash's crown: a thin, torn sheet of white water thrown up and out around the capsule's base."""
    rings, seg = 10, 96
    verts, faces = [], []
    rng = np.random.default_rng(5)
    jag = rng.uniform(0.6, 1.0, seg)
    for i in range(rings + 1):
        v = i / rings
        for k in range(seg):
            a = 2 * math.pi * k / seg
            r = 1.0 + 0.55 * v
            z = v * jag[k]
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(rings):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    m = bpy.data.materials.new("Splash sheet")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.92, 0.95, 0.97, 1)
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Subsurface Weight"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 6.0, 10.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    hi = nt.nodes.new("ShaderNodeMath")                        # torn toward the top
    hi.operation = "SUBTRACT"
    nt.links.new(nz.outputs["Fac"], hi.inputs[0])
    hm = nt.nodes.new("ShaderNodeMath")
    hm.operation = "MULTIPLY"
    hm.inputs[1].default_value = 0.45
    nt.links.new(sep.outputs["Z"], hm.inputs[0])
    nt.links.new(hm.outputs[0], hi.inputs[1])
    a = nt.nodes.new("ShaderNodeMapRange")
    a.inputs["From Min"].default_value, a.inputs["From Max"].default_value = 0.3, 0.36
    nt.links.new(hi.outputs[0], a.inputs["Value"])
    nt.links.new(a.outputs["Result"], b.inputs["Alpha"])
    o = _mesh_obj("Splash crown", verts, faces, m)
    d = o.modifiers.new("Torn", "DISPLACE")
    tx = bpy.data.textures.new("Splash noise", "CLOUDS")
    tx.noise_scale = 0.25
    d.texture, d.strength = tx, 0.25
    o.hide_render = True
    return o


def place_ocean(ctx, st):
    cr = ctx["crown"]
    kind_len = st["shot_len"]
    k = st["shot_t"] - 0.35 * kind_len if st["kind"] == "v_splash" else -1.0
    cr.hide_render = not (0.0 <= k < 1.8)
    if 0.0 <= k < 1.8:
        ring = ctx["ring"]
        grow = 1.0 - math.exp(-k / 0.35)
        r = 2.2 + 1.8 * grow
        h = 3.6 * min(1.0, k / 0.4) ** 0.6 * max(0.15, 1.0 - k / 2.2)
        cr.location = (ring.location.x, ring.location.y, -0.1)
        cr.scale = (r, r, max(0.05, h))


def dress_chutes(ctx, sc):
    lamp = next((o for o in bpy.context.scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
    sun_dir = hdri_sky(sc, Vector((0.6, -1.0, 0.0)).normalized(), strength=1.0)
    if lamp:
        _aim_sun(lamp, sun_dir, 3.5)


# ------------------------------------------------------------------------------------------------------------------- the cabin
def _screen_mat(k):
    """A glass-cockpit display: dark glass over glowing graphics (bands, a horizon, gauge rings), no text."""
    m = bpy.data.materials.new(f"Display {k}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.005, 0.006, 0.008, 1)
    b.inputs["Roughness"].default_value = 0.05
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    def math_node(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    cx = math_node("SUBTRACT", sep.outputs["X"], 0.3 + 0.4 * (k % 2))
    cz = math_node("SUBTRACT", sep.outputs["Z"], 0.5)
    r = math_node("SQRT", math_node("ADD", math_node("MULTIPLY", cx, cx), math_node("MULTIPLY", cz, cz)), 0.0)
    inside = math_node("LESS_THAN", r, 0.26)                   # the attitude ball: a round instrument
    ring = math_node("MULTIPLY", math_node("GREATER_THAN", r, 0.27), math_node("LESS_THAN", r, 0.285))
    sky = math_node("GREATER_THAN", sep.outputs["Z"], 0.47 + 0.06 * k)
    ball = nt.nodes.new("ShaderNodeMix")
    ball.data_type = "RGBA"
    ball.inputs["A"].default_value = (0.3, 0.14, 0.04, 1)
    ball.inputs["B"].default_value = (0.04, 0.22, 0.6, 1)
    nt.links.new(sky, ball.inputs["Factor"])
    wave = nt.nodes.new("ShaderNodeTexWave")                   # a faint grid of the display's bars
    wave.inputs["Scale"].default_value = 14.0
    grid = math_node("GREATER_THAN", wave.outputs["Fac"], 0.97)
    bg = nt.nodes.new("ShaderNodeMix")
    bg.data_type = "RGBA"
    bg.inputs["A"].default_value = (0.004, 0.012, 0.03, 1)
    bg.inputs["B"].default_value = (0.05, 0.25, 0.12, 1)
    nt.links.new(math_node("MULTIPLY", grid, 0.6), bg.inputs["Factor"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(inside, mix.inputs["Factor"])
    nt.links.new(bg.outputs["Result"], mix.inputs["A"])
    nt.links.new(ball.outputs["Result"], mix.inputs["B"])
    rim = nt.nodes.new("ShaderNodeMix")
    rim.data_type = "RGBA"
    rim.inputs["B"].default_value = (0.6, 0.7, 0.75, 1)
    nt.links.new(ring, rim.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], rim.inputs["A"])
    nt.links.new(rim.outputs["Result"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.6
    b.inputs["Coat Weight"].default_value = 1.0
    return m


def _cone_r(z):
    return 2.45 - (z + 0.2) * (1.2 / 3.1)


def dress_cabin(ctx, sc):
    """Panels, lockers, latches, handholds and cable runs on the walls; harnesses on the seats; live displays; a darker, contrasty
    light: the crew's lamps low, the displays' cool glow, and during entry the windows' orange plasma light raking across."""
    k = 0
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o.active_material and o.active_material.name.startswith("Screen"):
            o.data.materials.clear()
            o.data.materials.append(_screen_mat(k))
            k += 1
        elif o.type == "MESH" and o.active_material and o.active_material.name.startswith("Cabin wall"):
            nt = o.active_material.node_tree
            b = nt.nodes["Principled BSDF"]
            for n in nt.nodes:
                if n.type == "TEX_BRICK":
                    n.inputs["Color1"].default_value = (0.5, 0.5, 0.49, 1)
                    n.inputs["Color2"].default_value = (0.44, 0.44, 0.43, 1)
                    n.inputs["Mortar"].default_value = (0.08, 0.08, 0.08, 1)
            b.inputs["Roughness"].default_value = 0.45
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 90.0
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = 0.08
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    shell = bpy.data.objects.get("Cabin shell")
    if shell:                                                  # the ceiling: the docking tunnel's hatch, not a void
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.27, fill_type="NGON", location=(0, 0, 2.89))
        cap = bpy.context.object
        cap.data.materials.append(shell.active_material)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.06, location=(0, 0, 2.86))
        bpy.context.object.data.materials.append(c.mat("Hatch", (0.35, 0.36, 0.37), rough=0.35, metal=0.7))
    rng = np.random.default_rng(4301)
    mats = [_bump_mat("Locker", (0.62, 0.62, 0.6), 0.4, 40.0, 0.03), _bump_mat("Panel dark", (0.12, 0.125, 0.13), 0.35, 30.0, 0.03),
            _bump_mat("Panel mid", (0.3, 0.31, 0.32), 0.5, 30.0, 0.03)]
    latch = c.mat("Latch", (0.75, 0.75, 0.77), rough=0.2, metal=1.0)
    strap = _bump_mat("Harness", (0.03, 0.035, 0.05), 0.7, 200.0, 0.2)
    accent = c.mat("Handhold", (0.85, 0.55, 0.08), rough=0.4)
    for i in range(170):                                       # lockers and panels on the cone's inside
        z = rng.uniform(0.0, 2.6)
        a = rng.uniform(0, 2 * math.pi)
        r = _cone_r(z) - 0.02
        w, h, d = rng.uniform(0.08, 0.38), rng.uniform(0.06, 0.32), rng.uniform(0.015, 0.07)
        n = Vector((math.cos(a), math.sin(a), 0.39)).normalized()
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r * math.cos(a), r * math.sin(a), z))
        o = bpy.context.object
        o.scale = (w, d * 2, h)
        o.rotation_euler = (-n).to_track_quat("Y", "Z").to_euler()
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = 0.006, 2
        o.data.materials.append(mats[i % 3])
        if i % 4 == 0:                                         # a latch or two
            bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.03, location=o.location - n * (d + 0.01))
            lt = bpy.context.object
            lt.rotation_euler = o.rotation_euler
            lt.data.materials.append(latch)
    for i in range(10):                                        # handholds
        z = rng.uniform(0.6, 2.2)
        a = rng.uniform(0, 2 * math.pi)
        r = _cone_r(z) - 0.09
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.014, location=(r * math.cos(a), r * math.sin(a), z))
        o = bpy.context.object
        o.rotation_euler = (0, math.pi / 2, a)
        o.data.materials.append(accent)
    for i in range(14):                                        # cable runs along the wall
        a = rng.uniform(0, 2 * math.pi)
        z0, z1 = rng.uniform(0.0, 0.6), rng.uniform(1.8, 2.6)
        p0 = Vector(((_cone_r(z0) - 0.04) * math.cos(a), (_cone_r(z0) - 0.04) * math.sin(a), z0))
        p1 = Vector(((_cone_r(z1) - 0.04) * math.cos(a + 0.1), (_cone_r(z1) - 0.04) * math.sin(a + 0.1), z1))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=(p1 - p0).length, location=(p0 + p1) / 2)
        o = bpy.context.object
        o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(mats[1])
    from benchmarks.lf02_moon import sets_cabin
    for st in sets_cabin.SEATS:                                # five-point harness straps over each seat
        for dx in (-0.12, 0.12):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=st + Vector((dx, -0.22, 0.42)))
            o = bpy.context.object
            o.scale = (0.05, 0.012, 0.62)
            o.rotation_euler = (-0.35, 0, 0)
            o.data.materials.append(strap)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.02, location=st + Vector((0, -0.12, 0.12)), rotation=(math.pi / 2 - 0.35, 0, 0))
        bpy.context.object.data.materials.append(latch)
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0
    for lp in ctx["lights"]:                                   # warmer, dimmer practical light: contrast
        lp.data.color = (1.0, 0.88, 0.74)
        lp.data.size = 0.6
    ctx["light_scale"] = 0.45
    bpy.ops.object.light_add(type="AREA", location=(0.0, 0.9, 1.9))     # the displays' glow on the crew
    sg = bpy.context.object
    sg.data.size, sg.data.energy, sg.data.color = 1.2, 30.0, (0.35, 0.6, 1.0)
    sg.rotation_euler = (math.radians(120), 0, 0)
    for g in ctx["glows"]:                                     # the windows' plasma light: a hard raking spot from each
        g.data.type = "SPOT"
        g.data.spot_size = math.radians(70)
        g.data.shadow_soft_size = 0.05
        g.rotation_euler = (-g.location).to_track_quat("-Z", "Y").to_euler()


def place_cabin(ctx, st):
    k = ctx.get("light_scale", 1.0)
    for lp in ctx["lights"]:
        lp.data.energy *= k
    for g in ctx["glows"]:
        g.data.energy *= 12.0
    em = ctx["win_mat"].node_tree.nodes["Principled BSDF"]
    em.inputs["Emission Strength"].default_value *= 4.0


# ------------------------------------------------------------------------------------------------------------------- the cut
def dress_cut(ctx, sc):
    """Embers lifting off the charring face: small hot specks above the cut, drifting with the flow."""
    rng = np.random.default_rng(43)
    em = c.mat("Ember", (0.0, 0.0, 0.0), emit=(1.0, 0.42, 0.08), strength=40.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0016)
    proto = bpy.context.object
    proto.data.materials.append(em)
    embers = [proto] + [proto.copy() for _ in range(119)]
    for e in embers[1:]:
        sc.collection.objects.link(e)
    ctx["embers"] = embers
    ctx["ember_seed"] = rng.uniform(0, 1, (120, 4))
    sc.view_settings.look = "AgX - Medium High Contrast"
    nt = ctx["charm"].node_tree                                # the char: black, crazed, glowing in its cracks
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.011, 0.01, 1)
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 16.0
    vo.inputs["Randomness"].default_value = 0.9
    cr = nt.nodes.new("ShaderNodeMapRange")
    cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.0, 0.016
    cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 9.0, 0.03
    nt.links.new(vo.outputs["Distance"], cr.inputs["Value"])
    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 1700.0
    nt.links.new(bb.outputs["Color"], b.inputs["Emission Color"])
    nt.links.new(cr.outputs["Result"], b.inputs["Emission Strength"])
    for n in ctx["sheet"].data.materials[0].node_tree.nodes:   # the hot gas sheet thinner, so the char reads
        if n.type == "MAP_RANGE":
            n.inputs["To Max"].default_value = 0.06
    ctx["proto_ember_r"] = 0.002


def place_cut(ctx, st):
    t = st["film_t"]
    for e, (a, b, cc, d) in zip(ctx["embers"], ctx["ember_seed"]):
        life = (t * (0.6 + 0.6 * a) + d) % 1.0
        e.location = (-0.15 + 0.3 * b - 0.04 * life, -0.11 + 0.2 * cc, 0.002 + 0.09 * life ** 0.8)
        s = 1.0 - life
        e.scale = (s, s, s)


DRESS = {"ocean": dress_ocean, "chutes": dress_chutes, "cabin": dress_cabin, "cut": dress_cut}
PLACE = {"cut": place_cut, "ocean": place_ocean, "cabin": place_cabin}
