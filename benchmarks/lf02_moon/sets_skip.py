"""Long-form 2 set "skip": the skip entry seen edge-on from far away, at true scale. The planet (true size, NASA imagery), the
capsule's glowing trail drawn along the real profile (benchmarks/lf02_moon/model.py: 400,000 ft down to about 200,000 ft in two
minutes, back up to about 295,000 ft, then the final descent), seen from about 1,500 km to the side and a little above the trail's
plane, so the 30 km rise shows against the atmosphere's limb (a camera exposed for the glow sees the planet dark). Artemis II's
path ("direct"): one descent, no climb. The trail is a tube a few kilometres thick, brightest at its head, fading behind."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

from benchmarks.lf02_moon import common as c
from benchmarks.lf02_moon import model as m
from benchmarks.reentry_shield.render_reentry_3d import REGION
from benchmarks.space_shield import real_scene as rs

EXPOSURE = -0.4
R = rs.R_EARTH
SPAN_KM = 3_200.0                         # ground track drawn: entry interface to the end of the climb and the fall back
ALT0 = 420_000.0                          # rs.earth's layout: the planet's centre at -(R + ALT0) on z
C = Vector((0.0, 0.0, -(R + ALT0)))
N = 400
# kind: profile, head progress (u0, u1) over the shot, camera
CAMS = {
    "down": ("skip", (0.0, 0.2), (1.0, 0.0)),
    "up": ("skip", (0.18, 0.47), (1.0, 0.0)),
    "arc": ("skip", (0.0, 1.0), (1.3, 0.12)),
    "direct": ("direct", (0.0, 0.6), (1.0, 0.0)),
    "direct_arc": ("direct", (0.2, 1.0), (1.3, 0.12)),
}


def _point(s: float, alt_ft: float) -> Vector:
    """s: 0..1 along the ground track (y-z plane, flying toward +y); altitude in feet."""
    th = (s - 0.5) * SPAN_KM * 1000.0 / R
    r = R + alt_ft * m.FT
    return C + Vector((0.0, r * math.sin(th), r * math.cos(th)))


def _path(profile: str) -> list[Vector]:
    f = m.skip_altitude_ft if profile == "skip" else m.direct_altitude_ft
    return [_point(k / (N - 1), f(k / (N - 1))) for k in range(N)]


def _at(pts, head: float) -> Vector:
    """The point a fraction `head` along pts, between its samples (a head snapped to the samples made the camera, which follows
    it, jump every other frame: the planet juddered)."""
    x = min(1.0, max(0.0, head)) * (len(pts) - 1)
    i = min(len(pts) - 2, int(x))
    return pts[i].lerp(pts[i + 1], x - i)


def _tube(name, pts, head: float, radius=2500.0):
    """A tube along pts up to the head (0..1), with a per-vertex brightness: 1 at the head, fading over the trail behind; its last
    ring sits exactly at the head, between samples."""
    me = bpy.data.meshes.get(name) or bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_all = len(pts)
    x = min(1.0, max(0.0, head)) * (n_all - 1)
    idx = list(range(int(x) + 1)) + ([x] if x > int(x) + 1e-6 else [])     # sample positions along the path, the head last
    pts = [_at(pts, k / (n_all - 1)) for k in idx]
    k_end = len(pts)
    seg = 10
    rings = []
    bright = bm.verts.layers.float.new("bright")
    for i in range(k_end):
        p = pts[i]
        t = (pts[min(i + 1, k_end - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = (p - C).normalized()
        side = t.cross(nrm).normalized()
        age = (x - idx[i]) / max(1, n_all * 0.35)                          # how far behind the head, in the whole path's samples
        b = math.exp(-age * 2.2)
        rr = radius * (0.5 + 0.5 * b)
        ring = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            v = bm.verts.new(p + (side * math.cos(a) + nrm * math.sin(a)) * rr)
            v[bright] = b
            ring.append(v)
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(seg):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % seg], rings[i + 1][(j + 1) % seg], rings[i + 1][j]))
    bm.to_mesh(me)
    bm.free()
    return me


def _trail_material():
    mt = bpy.data.materials.new("Trail")
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "bright"
    em = nt.nodes.new("ShaderNodeEmission")
    ramp = nt.nodes.new("ShaderNodeValToRGB")                      # deep red where it has cooled, orange-white at the head
    ramp.color_ramp.elements[0].color = (0.6, 0.06, 0.04, 1)
    ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.45, 1)
    nt.links.new(at.outputs["Fac"], ramp.inputs["Fac"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.6
    nt.links.new(at.outputs["Fac"], pw.inputs[0])
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 40.0
    nt.links.new(pw.outputs[0], k.inputs[0])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(k.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return mt


def build(sc, camob):
    rs.world(sc, stars=0.3)
    earth = rs.earth(28.0, -125.0, region=REGION, alt=ALT0)
    sun = rs.sun("Sun", direction=(-0.2, 0.5, -0.84), energy=2.2)
    rs.link_light(sun, earth["parts"][:2], "Lit by the sun")
    paths = {p: _path(p) for p in ("skip", "direct")}
    me = _tube("Trail", paths["skip"], 0.01)
    trail = bpy.data.objects.new("Trail", me)
    sc.collection.objects.link(trail)
    trail.data.materials.append(_trail_material())
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=4000.0)
    head = bpy.context.object
    head.data.materials.append(c.mat("Trail head", (0, 0, 0), emit=(1.0, 0.85, 0.6), strength=120.0))
    c.bloom(sc, threshold=0.8, strength=0.6, size=0.75)
    return {"cam": camob, "trail": trail, "paths": paths, "head": head, "mat": trail.data.materials[0]}


def place(ctx, st):
    profile, (h0, h1), (dist_k, rise) = CAMS[st["kind"]]
    u = st["u"]
    head = h0 + (h1 - h0) * c.smooth(u)
    pts = ctx["paths"][profile]
    old = ctx["trail"].data
    ctx["trail"].data = _tube(f"Trail {st['frame']}", pts, max(0.01, head))
    if old.users == 0:
        bpy.data.meshes.remove(old)
    ctx["trail"].data.materials.append(ctx["mat"])
    hp = _at(pts, head)
    ctx["head"].location = hp
    # the camera: off to the side (+x) and slightly above the trail's plane, aimed at the trail's middle, drifting with the head
    mid = _point(0.5, 260_000.0)
    up = (mid - C).normalized()
    side = Vector((1.0, 0.0, 0.0))
    d = 1_000_000.0 * dist_k
    loc = mid + side * d + up * (60_000.0 + rise * d)
    tgt = mid.lerp(hp, 0.5) + up * (40_000.0)
    lens = 35.0 if dist_k < 1.2 else 28.0
    c.apply_cam(ctx["cam"], c.cam(loc, tgt, lens), clip=(100.0, 3.0e7))
    return {"profile": profile, "head": round(head, 4), "head_alt_ft": round(((hp - C).length - R) / m.FT)}
