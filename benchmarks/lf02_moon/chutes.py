"""Orion's parachutes (Blender only): canopies as lathed domes with orange and white gores, a vent at the crown, a scalloped
skirt; suspension lines from the skirt to a confluence, a riser to the capsule's top. Sizes (NASA): three mains 116 ft (35.4 m),
two drogues 23 ft (7 m), three pilots 11 ft (3.4 m); the forward bay cover's three small chutes about 7 ft (2.1 m).
open_ (0..1): 0 a packed bag, about 0.3 reefed (a narrow open mouth), 1 fully open."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import common as c

SIZES = {"main": 35.4, "drogue": 7.0, "pilot": 3.4, "fbc": 2.1}
_MATS = {}


def _alive(key):
    """A cached material, unless a new scene (read_homefile) has removed it."""
    mt = _MATS.get(key)
    try:
        return mt if mt is not None and mt.name else None
    except ReferenceError:
        return None


def _canopy_mat():
    if _alive("canopy"):
        return _MATS["canopy"]
    mt = bpy.data.materials.new("Canopy")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.65
    b.inputs["Subsurface Weight"].default_value = 0.0
    b.inputs["Transmission Weight"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ang = nt.nodes.new("ShaderNodeMath")                           # gores: 24 around, every other one orange
    ang.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Y"], ang.inputs[0])
    nt.links.new(sep.outputs["X"], ang.inputs[1])
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 12.0 / math.pi
    nt.links.new(ang.outputs[0], k.inputs[0])
    fl = nt.nodes.new("ShaderNodeMath")
    fl.operation = "FLOOR"
    nt.links.new(k.outputs[0], fl.inputs[0])
    md = nt.nodes.new("ShaderNodeMath")
    md.operation = "FLOORED_MODULO"
    md.inputs[1].default_value = 2.0
    nt.links.new(fl.outputs[0], md.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(md.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.85, 0.85, 0.83, 1)
    mix.inputs["B"].default_value = (0.85, 0.22, 0.02, 1)
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (1.0, 0.85, 0.7, 1)     # sun through the cloth (translucency, cheaply)
    nt.links.new(mix.outputs["Result"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.05
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    _MATS["canopy"] = mt
    return mt


def _line_mat():
    if not _alive("line"):
        _MATS["line"] = c.mat("Suspension line", (0.85, 0.83, 0.78), rough=0.6)
    return _MATS["line"]


def canopy_mesh(name, d: float, open_: float, gores: int = 24, rings: int = 14):
    """A dome of diameter d (fully open); narrower and taller as open_ falls; a vent hole at the crown; a wavy skirt."""
    r_full = d / 2
    r = r_full * (0.08 + 0.92 * open_ ** 0.8)
    h = d * (0.42 - 0.1 * open_) * (0.5 + 0.5 * open_ ** 0.3) + d * 0.5 * (1 - open_)
    bm = bmesh.new()
    rows = []
    for i in range(rings + 1):
        v = i / rings
        rr = r * math.sin(0.1 + 0.9 * v * math.pi / 2) * (1.0 if v > 0.02 else 1.0)
        z = h * math.cos(v * math.pi / 2) - h
        row = []
        for j in range(gores * 2):
            a = 2 * math.pi * j / (gores * 2)
            bulge = 1.0 + (0.04 * (j % 2 == 1)) * open_        # each gore bulges between its seams
            sk = 1.0 + (0.05 * math.cos(gores * a)) * (v > 0.95)
            row.append(bm.verts.new((rr * bulge * sk * math.cos(a), rr * bulge * sk * math.sin(a), z)))
        rows.append(row)
    n = gores * 2
    for i in range(rings):
        for j in range(n):
            bm.faces.new((rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me, r, h


class Chute:
    """One parachute: canopy, lines to a confluence point `line_len` below the skirt, a riser from there to the attach point."""

    def __init__(self, name, kind, sc):
        self.name, self.kind, self.d = name, kind, SIZES[kind]
        me, _, _ = canopy_mesh(name, self.d, 1.0)
        self.canopy = bpy.data.objects.new(name, me)
        sc.collection.objects.link(self.canopy)
        self.canopy.data.materials.append(_canopy_mat())
        self.lines = bpy.data.objects.new(name + " lines", bpy.data.meshes.new(name + " lines"))
        sc.collection.objects.link(self.lines)
        self.lines.data.materials.append(_line_mat())
        self._open = None

    def objects(self):
        return [self.canopy, self.lines]

    def place(self, attach: Vector, direction: Vector, open_: float, line_len: float, spin: float = 0.0):
        """attach: where the riser meets the capsule; direction: unit vector from the capsule toward the canopy."""
        if self._open is None or abs(open_ - self._open) > 1e-4:
            old = self.canopy.data
            me, r, h = canopy_mesh(self.name, self.d, open_)
            me.materials.append(_canopy_mat())
            self.canopy.data = me
            if old.users == 0:
                bpy.data.meshes.remove(old)
            self._open, self._r, self._h = open_, r, h
        d = direction.normalized()
        skirt = attach + d * line_len
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
        self.canopy.matrix_world = Matrix.Translation(skirt + d * self._h) @ rot
        conf = attach + d * (line_len * 0.25)
        bm = bmesh.new()
        n = 16
        for j in range(n):
            a = 2 * math.pi * j / n
            p = self.canopy.matrix_world @ Vector((self._r * math.cos(a), self._r * math.sin(a), -self._h))
            _seg(bm, conf, p, 0.012 * max(1.0, self.d / 20))
        _seg(bm, attach, conf, 0.04 * max(1.0, self.d / 20))
        bm.to_mesh(self.lines.data)
        bm.free()


def _seg(bm, a: Vector, b: Vector, rad: float):
    """A thin four-sided tube from a to b."""
    ax = (b - a)
    if ax.length < 1e-6:
        return
    t = ax.normalized()
    s = t.orthogonal().normalized() * rad
    u = t.cross(s).normalized() * rad
    ring = lambda p: [bm.verts.new(p + s), bm.verts.new(p + u), bm.verts.new(p - s), bm.verts.new(p - u)]   # noqa: E731
    r0, r1 = ring(a), ring(b)
    for k in range(4):
        bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
