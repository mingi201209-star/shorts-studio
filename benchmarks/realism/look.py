"""Realism upgrades in Blender (5.0.1, Cycles CPU): what benchmarks/realism/params.py describes, applied to a built scene.

A renderer for EP.70+ uses it in two places (docs/realism-upgrades.md):

    from benchmarks.realism import look as RL, params as RP
    RZ = RP.FAST
    # build(), after the sets exist:
    ctx["realism"] = RL.upgrade(sc, cam, parts=[...the part meshes...], R=RZ)          # materials, bevels, world, rim, grade
    # each frame, instead of place() + render():
    RL.render_frame(ctx["realism"], pose_at=lambda g: place(ctx, tl.frame_state(g, segs)), f=f, fps=tl.FPS,
                    segment_of=lambda g: tl.frame_state(g, segs)["segment"], hero=[...the hero part's objects...], path=png)

Every step is optional and safe to call on any scene: nothing here moves a part, and the bevel only takes material off convex edges,
so the clipping gates see the same parts (a gap can only grow, by at most the bevel width).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from benchmarks.realism import params as P

BEVEL_ATTR = "realism_bevel"
WORKSHOP_HDRI = ("autoshop_01_4k.exr", "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/autoshop_01_4k.exr",
                 "c482522c3508d9013c14453e93feef3aa4cbc6ecfe287efbb18ed5c52ad2a14c")   # EP.59's pin (brake_vanes/vane_set.py)


# ================================================================ 1. surface and geometry

def _principled(mt):
    if not mt or not mt.use_nodes or not mt.node_tree:
        return None
    return next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _val(sock, default=0.0):
    return default if sock is None or sock.is_linked else sock.default_value


def classify_material(mt) -> str | None:
    b = _principled(mt)
    if b is None:
        return None
    base = b.inputs["Base Color"]
    rgb = tuple(base.default_value)[:3] if not base.is_linked else (0.3, 0.3, 0.3)
    es, ec = b.inputs["Emission Strength"], b.inputs["Emission Color"]
    emission = 1.0 if es.is_linked else es.default_value if (ec.is_linked or any(ec.default_value[:3])) else 0.0
    return P.classify(_val(b.inputs["Metallic"]), _val(b.inputs["Roughness"], 0.5), rgb,
                      transmission=_val(b.inputs.get("Transmission Weight")), emission=float(emission),
                      alpha=1.0 if b.inputs["Alpha"].is_linked else _val(b.inputs["Alpha"], 1.0), name=mt.name)


class _NT:
    """Small node-building helper on one material's tree."""

    def __init__(self, mt):
        self.nt = mt.node_tree

    def n(self, kind, **inputs):
        node = self.nt.nodes.new(kind)
        node.location = (-900, -400)
        for k, v in inputs.items():
            node.inputs[k].default_value = v
        return node

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, *args, clamp=False):
        m = self.n("ShaderNodeMath")
        m.operation = op
        m.use_clamp = clamp
        for i, x in enumerate(args):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                m.inputs[i].default_value = x
            else:
                self.link(x, m.inputs[i])
        return m.outputs[0]

    def source(self, sock):
        """What feeds a socket now: its link's output, or a node holding its value."""
        if sock.is_linked:
            return sock.links[0].from_socket
        if sock.type == "RGBA":
            c = self.n("ShaderNodeRGB")
            c.outputs[0].default_value = tuple(sock.default_value)
            return c.outputs[0]
        v = self.n("ShaderNodeValue")
        v.outputs[0].default_value = sock.default_value
        return v.outputs[0]

    def smooth(self, x, lo, hi):
        mr = self.n("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = lo, hi
        self.link(x, mr.inputs["Value"])
        return mr.outputs["Result"]


def wear_material(mt, kind: str, amount: float = 1.0, bump_on: bool = False, detail: float = 2.0) -> bool:
    """Roughness variation, fine bump, grime (oil on metal/paint, dust on rubber) and fine scratches, in object coordinates."""
    b = _principled(mt)
    if b is None or amount <= 0 or mt.get("realism_wear"):
        return False
    W = P.WEAR[kind]
    T = _NT(mt)
    co = T.n("ShaderNodeTexCoord").outputs["Object"]
    fine = T.n("ShaderNodeTexNoise", Scale=W.detail_per_m, Detail=detail, Roughness=0.55)
    T.link(co, fine.inputs["Vector"])
    big = T.n("ShaderNodeTexNoise", Scale=W.grime_per_m, Detail=2.0, Roughness=0.5)
    T.link(co, big.inputs["Vector"])
    grime = T.smooth(big.outputs["Fac"], 0.52, 0.72)                        # blotches on about a third of the surface

    # fine scratches: thin lines where a stretched noise crosses its middle, in patches, in two directions
    scratch = None
    if W.scratches > 0:
        patch = T.n("ShaderNodeTexNoise", Scale=W.scratch_per_m / 12.0, Detail=1.0)
        T.link(co, patch.inputs["Vector"])
        pmask = T.smooth(patch.outputs["Fac"], 0.50, 0.66)
        for k, rot in enumerate(((0.0, 0.0, 0.0), (0.6, 0.9, 1.3))):
            mp = T.n("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = rot
            mp.inputs["Location"].default_value = (3.1 * k, 1.7 * k, 0.9 * k)
            mp.inputs["Scale"].default_value = (W.scratch_per_m * 25.0, W.scratch_per_m, W.scratch_per_m)
            T.link(co, mp.inputs["Vector"])
            nz = T.n("ShaderNodeTexNoise", Scale=1.0, Detail=1.0, Roughness=0.3)
            T.link(mp.outputs["Vector"], nz.inputs["Vector"])
            d = T.math("ABSOLUTE", T.math("SUBTRACT", nz.outputs["Fac"], 0.5))
            line = T.math("SUBTRACT", 1.0, T.smooth(d, 0.0, 0.012))
            scratch = line if scratch is None else T.math("MAXIMUM", scratch, line)
        scratch = T.math("MULTIPLY", scratch, T.math("MULTIPLY", pmask, W.scratches * amount))

    # roughness: x (1 + var * (fine - .5) * 2) + grime shift + scratches (dull lines)
    rs = T.source(b.inputs["Roughness"])
    var = T.math("MULTIPLY_ADD", T.math("SUBTRACT", fine.outputs["Fac"], 0.5), 2.0 * W.rough_var * amount, 1.0)
    r = T.math("MULTIPLY", rs, var)
    r = T.math("MULTIPLY_ADD", grime, W.grime_rough * amount, r)
    if scratch is not None:
        r = T.math("MULTIPLY_ADD", scratch, 0.35, r)
    r = T.math("MAXIMUM", T.math("MINIMUM", r, 1.0), 0.02)
    T.link(r, b.inputs["Roughness"])

    # colour: oil darkens metal and paint; dust lightens rubber; scratches lighten paint (primer)
    cs = T.source(b.inputs["Base Color"])
    mix = T.n("ShaderNodeMix")
    mix.data_type = "RGBA"
    if kind == "rubber":
        mix.blend_type = "MIX"
        mix.inputs["B"].default_value = (*P.DUST_RGB, 1.0)
        T.link(T.math("MULTIPLY", grime, 0.30 * amount), mix.inputs["Factor"])
    else:
        mix.blend_type = "MULTIPLY"
        mix.inputs["B"].default_value = (0.38, 0.34, 0.29, 1.0)
        T.link(T.math("MULTIPLY", grime, W.grime * amount / 0.62), mix.inputs["Factor"])
    T.link(cs, mix.inputs["A"])
    col = mix.outputs["Result"]
    if kind == "paint" and scratch is not None:
        mx2 = T.n("ShaderNodeMix")
        mx2.data_type = "RGBA"
        mx2.inputs["B"].default_value = (0.55, 0.55, 0.53, 1.0)
        T.link(T.math("MULTIPLY", scratch, 0.6), mx2.inputs["Factor"])
        T.link(col, mx2.inputs["A"])
        col = mx2.outputs["Result"]
    T.link(col, b.inputs["Base Color"])

    # fine bump (and the scratches cut in), on top of any normal map already there
    if not bump_on:
        mt["realism_wear"] = kind
        return True
    bump = T.n("ShaderNodeBump", Strength=min(1.0, W.bump * amount * 2.0), Distance=0.00005)
    h = fine.outputs["Fac"] if scratch is None else T.math("MULTIPLY_ADD", scratch, -0.6, fine.outputs["Fac"])
    T.link(h, bump.inputs["Height"])
    if b.inputs["Normal"].is_linked:
        T.link(b.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    T.link(bump.outputs["Normal"], b.inputs["Normal"])
    mt["realism_wear"] = kind
    return True


def wear_all(objs, amount: float = 1.0, bump_on: bool = False, detail: float = 2.0) -> dict:
    """Wear on every material of these objects, by kind. Returns {material name: kind or None}."""
    seen = {}
    for o in objs:
        for slot in getattr(o, "material_slots", []):
            mt = slot.material
            if mt is None or mt.name in seen:
                continue
            kind = classify_material(mt)
            seen[mt.name] = kind
            if kind:
                wear_material(mt, kind, amount, bump_on, detail)
    return seen


def mark_bevel_edges(me, angle_deg: float) -> int:
    """Edge attribute BEVEL_ATTR = 1 on convex edges sharper than angle_deg; returns how many."""
    bm = bmesh.new()
    bm.from_mesh(me)
    flags = [1.0 if len(e.link_faces) == 2 and P.bevel_edge(e.calc_face_angle(0.0), e.is_convex, angle_deg) else 0.0
             for e in bm.edges]
    bm.free()
    if BEVEL_ATTR in me.attributes:
        me.attributes.remove(me.attributes[BEVEL_ATTR])
    a = me.attributes.new(BEVEL_ATTR, "FLOAT", "EDGE")
    a.data.foreach_set("value", flags)
    return int(sum(flags))


def bevel_all(objs, R: P.Realism = P.FAST) -> dict:
    """A small bevel on each mesh's convex sharp edges (a modifier, last in the stack). Returns {object: edges bevelled}."""
    out, marked = {}, {}
    if R.bevel_mm <= 0:
        return out
    for o in objs:
        if o.type != "MESH" or any(m.type == "BEVEL" for m in o.modifiers) or len(o.data.polygons) > R.bevel_max_polys:
            continue
        me = o.data
        if me.name not in marked:
            marked[me.name] = mark_bevel_edges(me, R.bevel_angle_deg) if len(me.polygons) else 0
        if not marked[me.name]:
            continue
        s = o.matrix_world.to_scale()
        lo = Vector(tuple(min(v.co[i] for v in me.vertices) for i in range(3)))
        hi = Vector(tuple(max(v.co[i] for v in me.vertices) for i in range(3)))
        dims = [d for d in (hi - lo) if d > 1e-7]
        m = o.modifiers.new("Realism bevel", "BEVEL")
        m.limit_method = "WEIGHT"
        m.edge_weight = BEVEL_ATTR
        m.width = P.bevel_width_local(R.bevel_mm, (abs(s.x) + abs(s.y) + abs(s.z)) / 3.0, min(dims) if dims else 0.0)
        m.segments = R.bevel_segments
        m.use_clamp_overlap = True
        m.miter_outer = "MITER_ARC"
        # first in the stack: a later boolean/array/solidify passes the weight attribute on to the edges it makes uninitialised
        # (EP.69's tab section: garbage weights of 1e22, a bevel that filled the screen black)
        o.modifiers.move(len(o.modifiers) - 1, 0)
        out[o.name] = marked[me.name]
    return out


# ================================================================ 2. light

def fetch_workshop() -> str:
    from benchmarks.doorhandle import door_real as DR
    path = DR.PH / WORKSHOP_HDRI[0]
    DR._get(WORKSHOP_HDRI[1], path, WORKSHOP_HDRI[2])
    return str(path)


def workshop_world(sc, R: P.Realism = P.FAST, rot_z: float = 0.0):
    """The pinned workshop HDRI as the world (lighting at R.world_light), seen by the camera at R.world_seen. Returns the
    Background node (its Strength scales both)."""
    w = bpy.data.worlds.new("Realism workshop")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(fetch_workshop(), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, rot_z)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = R.world_light
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    separate_background(w, R.world_seen / max(R.world_light, 1e-6))
    return bg


def separate_background(world, seen: float) -> bool:
    """What the camera sees of the world directly, at `seen` times what the world lights with (any world, also one whose
    strength the renderer changes per frame). The parts keep their light and reflections; the background behind them drops."""
    if world is None or not world.use_nodes or abs(seen - 1.0) < 1e-3 or world.get("realism_seen") is not None:
        return False
    nt = world.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD" and n.is_active_output), None) or \
        next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return False
    src = out.inputs["Surface"].links[0].from_socket
    black = nt.nodes.new("ShaderNodeBackground")
    black.inputs["Strength"].default_value = 0.0
    dim = nt.nodes.new("ShaderNodeMixShader")
    dim.inputs["Fac"].default_value = 1.0 - max(0.0, min(1.0, seen))
    nt.links.new(src, dim.inputs[1])
    nt.links.new(black.outputs[0], dim.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    pick = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], pick.inputs["Fac"])
    nt.links.new(src, pick.inputs[1])
    nt.links.new(dim.outputs[0], pick.inputs[2])
    nt.links.new(pick.outputs[0], out.inputs["Surface"])
    world["realism_seen"] = seen
    return True


@dataclass
class Rim:
    """An area lamp behind the subject, opposite the camera, re-aimed every frame (aim). Invisible to the camera."""
    obj: object
    R: P.Realism

    @classmethod
    def new(cls, R: P.Realism = P.FAST, name: str = "Realism rim"):
        d = bpy.data.lights.new(name, "AREA")
        d.shape, d.color, d.energy = "DISK", R.rim_colour, 0.0
        o = bpy.data.objects.new(name, d)
        bpy.context.scene.collection.objects.link(o)
        o.visible_camera = False
        o.visible_diffuse = True
        o.visible_glossy = True
        o["part"] = "fx"
        return cls(o, R)

    def aim(self, cam_loc, target, size_m: float | None = None):
        cam_loc, target = Vector(cam_loc), Vector(target)
        dist = (target - cam_loc).length
        r = max(0.25, min(3.0, 0.6 * dist))
        loc, d = P.rim_pose(tuple(cam_loc), tuple(target), elevation_deg=self.R.rim_elevation_deg, side_deg=self.R.rim_side_deg,
                            distance=r)
        self.obj.location = loc
        self.obj.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
        self.obj.data.size = size_m if size_m else max(0.08, 0.35 * r)
        self.obj.data.energy = P.rim_energy(self.R.rim_w, r)
        self.obj.hide_render = self.R.rim_w <= 0


# ================================================================ 3. camera

def hero_box(objs):
    """World-space box of the hero's shown meshes: (centre, corners)."""
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type in ("MESH", "CURVE") and not o.hide_render for c in o.bound_box]
    if not pts:
        return None, []
    lo = Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    return (lo + hi) / 2, corners


def focus(cam, hero_objs, R: P.Realism = P.FAST) -> dict | None:
    """Depth of field on the hero: focus on its centre, f-number from its depth along the view (params.auto_fstop)."""
    if not R.dof:
        cam.data.dof.use_dof = False
        return None
    c, corners = hero_box(hero_objs)
    if c is None:
        return None
    m = cam.matrix_world
    fwd = (m.to_3x3() @ Vector((0, 0, -1))).normalized()
    o = m.translation
    zs = [(p - o).dot(fwd) for p in corners]
    dist = max(0.01, (c - o).dot(fwd))
    size = max((corners[-1] - corners[0])[:])
    if not all(math.isfinite(z) for z in zs) or size > 1e3:
        return None                                              # a broken box: leave the renderer's own focus
    depth = P.focus_depth(max(zs) - min(zs), size)
    d = cam.data
    d.dof.use_dof = True
    d.dof.focus_object = None
    d.dof.focus_distance = dist
    d.dof.aperture_fstop = P.auto_fstop(d.lens, dist, depth, k=R.dof_depth_k)
    return {"focus_m": round(dist, 4), "depth_m": round(depth, 4), "fstop": d.dof.aperture_fstop}


def organic(cam, t: float, R: P.Realism = P.FAST, seed: int = 0, target=None) -> None:
    """The slow drift on top of the renderer's camera (after place() aimed it). Translation scales with the distance to target."""
    if R.organic_deg <= 0 and R.organic_pos <= 0:
        return
    k = P.organic_offset(t, seed, R.organic_deg, R.organic_pos, R.organic_hz)
    m = cam.matrix_world.copy()
    dist = (Vector(target) - m.translation).length if target is not None else 1.0
    rot = Euler((math.radians(k["pitch"]), math.radians(k["yaw"]), math.radians(k["roll"])), "XYZ").to_matrix().to_4x4()
    shift = Matrix.Translation(Vector((k["dx"], k["dy"], k["dz"])) * dist)
    cam.matrix_world = m @ shift @ rot


class MotionBlur:
    """Cycles motion blur for renderers that pose the scene in Python each frame (no keyframes: Cycles sees no motion). For frame
    f the scene is posed at f-1 and f+1 too (never across a cut), every transform that changed is keyed linearly at F-1, F, F+1
    around the scene's current frame F, and the keys are removed after the render. Deforming meshes (vertices moved in place) and
    lens changes do not blur."""

    def __init__(self, sc, R: P.Realism = P.FAST):
        self.sc, self.R = sc, R
        sc.render.use_motion_blur = R.motion_blur
        sc.render.motion_blur_shutter = R.shutter
        sc.render.motion_blur_position = "CENTER"
        self.keyed: list = []

    @staticmethod
    def _pose(objs) -> dict:
        out = {}
        for o in objs:
            rot = o.rotation_quaternion.copy() if o.rotation_mode == "QUATERNION" else \
                o.rotation_axis_angle[:] if o.rotation_mode == "AXIS_ANGLE" else o.rotation_euler.copy()
            out[o.name] = (o.location.copy(), rot, o.scale.copy())
        return out

    def prepare(self, pose_at, f: int, prev: int, nxt: int, objs=None) -> int:
        """Poses at prev, nxt and then f (the scene ends posed at f) and keys what moved. Returns how many objects were keyed."""
        self.clear()
        if not self.R.motion_blur or (prev == f and nxt == f):
            pose_at(f)
            return 0
        objs = list(objs) if objs is not None else [o for o in self.sc.objects if o.type in ("MESH", "CURVE", "EMPTY", "CAMERA")]
        pose_at(prev)
        A = self._pose(objs)
        pose_at(nxt)
        C = self._pose(objs)
        pose_at(f)
        B = self._pose(objs)
        F = self.sc.frame_current
        prefs = bpy.context.preferences.edit
        old = prefs.keyframe_new_interpolation_type
        prefs.keyframe_new_interpolation_type = "LINEAR"
        try:
            for o in objs:
                b = B[o.name]
                moved = [p for p in (A[o.name], C[o.name]) if not _same(p, b)]
                if not moved:
                    continue
                prop = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(o.rotation_mode, "rotation_euler")
                for frame, pose in ((F - 1, A[o.name]), (F + 1, C[o.name]), (F, b)):
                    loc, rot, scale = pose
                    if prop == "rotation_euler":
                        rot = rot.copy()
                        rot.make_compatible(b[1])
                    elif prop == "rotation_quaternion" and rot.dot(b[1]) < 0:
                        rot = -rot
                    o.location, o.scale = loc, scale
                    setattr(o, prop, rot)
                    for path in ("location", prop, "scale"):
                        o.keyframe_insert(path, frame=frame)
                self.keyed.append(o)
        finally:
            prefs.keyframe_new_interpolation_type = old
        self.sc.frame_set(F)
        return len(self.keyed)

    def clear(self) -> None:
        for o in self.keyed:
            m = o.matrix_basis.copy()
            o.animation_data_clear()
            o.matrix_basis = m
        self.keyed = []


def _ancestors(o) -> list:
    out = []
    while o.parent is not None:
        o = o.parent
        out.append(o)
    return out


def _same(p, q, eps: float = 1e-7) -> bool:
    return all(sum((x - y) ** 2 for x, y in zip(a, b)) < eps for a, b in zip(p, q))


# ================================================================ 4. compositor and colour

def colour(sc, R: P.Realism = P.FAST) -> None:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = R.look
    sc.view_settings.exposure = R.exposure
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"


def grade(sc, R: P.Realism = P.FAST, dispersion: float = 0.0):
    """Bloom on the speculars (Glare, Bloom, high threshold) and a vignette from the image's own coordinates (no blur pass).
    Replaces the scene's compositor tree."""
    ng = bpy.data.node_groups.new("Realism grade", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    last = rl.outputs["Image"]
    th, st, size = R.bloom
    if st > 0:
        g = ng.nodes.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        g.inputs["Quality"].default_value = "High" if R.tier == "QUALITY" else "Medium"
        g.inputs["Threshold"].default_value, g.inputs["Strength"].default_value, g.inputs["Size"].default_value = th, st, size
        ng.links.new(last, g.inputs["Image"])
        last = g.outputs["Image"]
    if dispersion:
        ld = ng.nodes.new("CompositorNodeLensdist")
        ld.inputs["Dispersion"].default_value = dispersion
        ng.links.new(last, ld.inputs["Image"])
        last = ld.outputs["Image"]
    if R.vignette > 0:
        ic = ng.nodes.new("CompositorNodeImageCoordinates")
        ng.links.new(last, ic.inputs["Image"])
        ln = ng.nodes.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        ng.links.new(ic.outputs["Normalized"], ln.inputs[0])      # -1..1 on each axis: the corners at sqrt(2)
        mr = ng.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = R.vignette_start * math.sqrt(2.0)
        mr.inputs["From Max"].default_value = math.sqrt(2.0)
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 1.0 - R.vignette
        ng.links.new(ln.outputs["Value"], mr.inputs["Value"])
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
    return ng


# ================================================================ together

@dataclass
class State:
    sc: object
    cam: object
    R: P.Realism
    rim: Rim | None
    blur: MotionBlur
    report: dict = field(default_factory=dict)
    key: Rim | None = None


def sampling(sc, R):
    if R.noise_threshold > 0:
        rd, cy = sc.render, sc.cycles
        size = tuple(x * rd.resolution_percentage // 100 for x in (rd.resolution_x, rd.resolution_y))
        cy.samples = P.sample_budget(R, cy.samples, size)
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = R.noise_threshold
        cy.adaptive_min_samples = min(cy.samples, 16)


def upgrade(sc, cam, parts, R: P.Realism = P.FAST, world: str = "keep", rot_z: float = 0.0) -> State:
    """Everything that is set once: wear and bevels on the parts, the world (world='workshop': the pinned HDRI; 'keep': the
    scene's own, with the background separated), the rim lamp, colour management and the grade."""
    t0 = time.time()
    rep = {"wear": wear_all(parts, R.wear, R.wear_bump, R.fine_detail) if R.wear > 0 else {}, "bevel": bevel_all(parts, R)}
    if world == "workshop":
        workshop_world(sc, R, rot_z)
    elif sc.world is not None:
        separate_background(sc.world, R.world_seen / max(R.world_light, 1e-6))
    rim = Rim.new(R) if R.rim_w > 0 else None
    key = None
    if R.key_w > 0:
        # A broad warm disk on the camera side, across from the cooler rear rim.
        key = Rim.new(replace(R, rim_w=R.key_w, rim_colour=(1.0, 0.93, 0.84),
                              rim_elevation_deg=42.0, rim_side_deg=-145.0), "Realism key")
    sampling(sc, R)
    rep["world"] = world
    colour(sc, R)
    grade(sc, R)
    blur = MotionBlur(sc, R)
    rep["setup_seconds"] = round(time.time() - t0, 2)
    return State(sc, cam, R, rim, blur, rep, key)


def render_frame(S: State, pose_at, f: int, fps: float, segment_of=None, hero=None, path=None, seed: int = 0, last: int | None = None,
                 drift: bool = True, no_blur=()) -> dict:
    """Pose frame f (with motion blur from f-1/f+1 inside the same segment), drift the camera, focus on the hero, aim the rim,
    render to path (if given). pose_at(g) must pose the whole scene at frame g (the renderer's place()).

    Kept sharp (Cycles' per-object motion blur off, so also a child of a spinning parent, e.g. EP.69's studs on the hub): the objects
    in no_blur and every object named as a fastener (R.sharp_names: stud, bolt, nut, ...). The rest of the part still blurs."""
    sampling(S.sc, S.R)    # renderers may resize after build()
    info = {}
    hero = list(hero or [])

    def pose(g):
        info[g] = pose_at(g)
        if drift:
            c, _ = hero_box(hero) if hero else (None, None)
            organic(S.cam, g / fps, S.R, seed, target=c)

    if segment_of is not None:
        prev, nxt = P.blur_neighbour(f, segment_of, 0, last)
    else:
        prev, nxt = f, f
    keyed = S.blur.prepare(pose, f, prev, nxt)
    sharp = {o.name: o for o in no_blur}
    if S.R.sharp_names:
        sharp.update({o.name: o for o in S.sc.objects if o.type in ("MESH", "CURVE") and P.is_sharp_name(o.name, S.R.sharp_names)})
    was = {n: o.cycles.use_motion_blur for n, o in sharp.items()}
    moving = set(S.blur.keyed)
    rec = {"blur_from": [prev, nxt], "keyed": keyed,                      # kept sharp where it moves (itself or a parent)
           "kept_sharp": sorted(n for n, o in sharp.items() if moving & {o, *_ancestors(o)})}
    if hero:
        rec["dof"] = focus(S.cam, hero, S.R)
        c, _ = hero_box(hero)
        if S.rim and c is not None:
            S.rim.aim(S.cam.matrix_world.translation, c)
        if S.key and c is not None:
            S.key.aim(S.cam.matrix_world.translation, c, size_m=max(S.R.key_size_min_m, min(3.0, 0.55 * (S.cam.matrix_world.translation - c).length)))
    try:
        for o in sharp.values():
            o.cycles.use_motion_blur = False
        if path is not None:
            t0 = time.time()
            S.sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            rec["render_seconds"] = round(time.time() - t0, 2)
    finally:
        for n, o in sharp.items():
            o.cycles.use_motion_blur = was[n]
        S.blur.clear()
    rec["place"] = info.get(f)
    return rec
