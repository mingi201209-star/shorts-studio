"""EP.50 the moose (Blender only): a photogrammetry scan of a mounted moose, "Hirvi (Alces alces)" by Juha M (cosmical) on
Sketchfab, CC Attribution 4.0 (credited in the publish kit's description), taken from the Objaverse mirror of its GLB (sha256 pinned).
Cleaned here: the label stake removed (no text on screen), the display box and its earth cut away below the hooves, turned so the
body's long axis is x (head +x), centred over the origin with the hooves at z = 0, and scaled to a grown bull (shoulder about
1.85 m; the mount is a smaller animal). The legs bend where the model says (pose): every leg vertex turns about its hip by the
sweep, and below the knee by the fold, weighted smoothly so the hide stretches instead of splitting.

Body frame: x along the body (head +x), y across it (the car's travel when it stands broadside), z up from the hooves."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

GLB_SHA256 = "5ae8b8d451ee4adc971452e524642bfa395e8c6e114e92b8879b4e8eb8b20bbc"
GLB_URL = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-034/5a6866b2912348dabcb634acf5c93221.glb"
CREDIT = '"Hirvi (Alces alces)" by Juha M (cosmical), sketchfab.com/3d-models/hirvi-alces-alces-5a6866b2912348dabcb634acf5c93221, CC BY 4.0'
SCALE = 1.23                         # length and width
Z_SCALE = 0.935                      # height overall: 1.15 in all (the mount stands lower than a grown bull)
LEG_STRETCH, LEG_TOP = 1.3, 0.767    # the legs lengthened below the belly (a moose is long-legged: belly 1.0 m, shoulder 1.9 m)
SOLE_Z = -0.778                      # the hooves' soles in the scan (the box's earth below is cut away)
YAW_DEG = 4.25                       # the scan's long axis off x
CENTRE = (-5.718, -3.093)            # the scan's mean (x, y) above the legs
SHIFT = (0.57, -0.03)                # then: the midpoint between the fore and hind legs over the origin (metres, scaled)
LEGS = {"front near": (0.57, -0.15), "front far": (0.72, 0.0), "hind near": (-0.53, -0.10), "hind far": (-0.68, 0.20)}
ROD = (0.17, 0.42)                   # the mount's support rod beside the near flank (cut away below the belly)


def load(glb: Path) -> dict:
    data = glb.read_bytes()
    if hashlib.sha256(data).hexdigest() != GLB_SHA256:
        raise ValueError("the moose scan does not match its pinned hash")
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(glb))
    new = [o.name for o in bpy.data.objects if o.name not in before]
    for n in new:
        o = bpy.data.objects[n]
        if o.type == "MESH" and len(o.data.vertices) < 1000:          # the label stake and its card
            bpy.data.objects.remove(o, do_unlink=True)
    new = [n for n in new if n in bpy.data.objects]
    meshes = [bpy.data.objects[n] for n in new if bpy.data.objects[n].type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "Moose"
    for n in new:
        o = bpy.data.objects.get(n)
        if o is not None and o != ob and o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < SOLE_Z + 0.004], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    m = (Matrix.Translation((*SHIFT, 0.0)) @ Matrix.Scale(SCALE, 4) @ Matrix.Rotation(math.radians(-YAW_DEG), 4, "Z") @
         Matrix.Translation((-CENTRE[0], -CENTRE[1], -SOLE_Z)))
    ob.data.transform(m)
    ob.data.update()
    n = len(ob.data.vertices)
    co = np.zeros(n * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    z = co[:, 2] * Z_SCALE
    soft = LEG_TOP - 0.06 * np.log1p(np.exp(-(z - LEG_TOP) / 0.06))   # min(z, LEG_TOP), eased over a few centimetres
    co[:, 2] = z + (LEG_STRETCH - 1.0) * soft
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 1.0 and math.hypot(v.co.x - ROD[0], v.co.y - ROD[1]) < 0.14],
                     context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True
    return {"ob": ob, "rig": LegRig(ob)}


class LegRig:
    """The legs' bend, done on the vertices (numpy): four legs found from the mesh below the belly; each vertex below its leg's
    hip turns about the hip (sweep) and, below the knee, about the knee too (fold). Weights ease in over 15 cm so the hide stretches."""

    def __init__(self, ob):
        self.ob = ob
        me = ob.data
        n = len(me.vertices)
        co = np.zeros(n * 3)
        me.vertices.foreach_get("co", co)
        self.co0 = co.reshape(n, 3)
        z = self.co0[:, 2]
        mid = z[(np.abs(self.co0[:, 0]) < 0.25) & (np.abs(self.co0[:, 1]) < 0.15) & (z > 0.7)]
        self.belly = float(mid.min())                                     # the underside of the mid-body
        self.legs = dict(LEGS)
        self.hip_z = self.belly + 0.05
        self.knee_z = self.belly * 0.48
        self.idx, self.w_hip, self.w_knee, self.leg_of = [], [], [], []
        names = list(self.legs)
        for k, name in enumerate(names):
            lx, ly = self.legs[name]
            d = np.hypot(self.co0[:, 0] - lx, self.co0[:, 1] - ly)
            own = (d < 0.22) & (z < self.hip_z)
            others = [np.hypot(self.co0[:, 0] - self.legs[o][0], self.co0[:, 1] - self.legs[o][1]) for o in names if o != name]
            own &= d <= np.min(others, axis=0)
            i = np.where(own)[0]
            self.idx.append(i)
            self.w_hip.append(np.clip((self.hip_z - z[i]) / 0.15, 0.0, 1.0))
            self.w_knee.append(np.clip((self.knee_z - z[i]) / 0.1, 0.0, 1.0))
        self.last = None

    def standing(self) -> dict:
        return {"belly_m": round(self.belly, 3), "hip_m": round(self.hip_z, 3), "knee_m": round(self.knee_z, 3),
                "top_m": round(float(self.co0[:, 2].max()), 3), "length_m": round(float(np.ptp(self.co0[:, 0])), 3),
                "legs": {k: [round(v, 3) for v in xy] for k, xy in self.legs.items()}}

    def pose(self, sweep: dict[str, float], fold: dict[str, float]):
        """sweep, fold: radians per leg; positive turns the hoof toward +y (the bumper pushes the legs that way)."""
        key = tuple(round(sweep[n], 4) for n in self.legs) + tuple(round(fold[n], 4) for n in self.legs)
        if key == self.last:
            return
        self.last = key
        out = self.co0.copy()
        for name, i, wh, wk in zip(self.legs, self.idx, self.w_hip, self.w_knee):
            p = self.co0[i].copy()
            a = sweep[name] * wh
            y, z = p[:, 1] - self.legs[name][1], p[:, 2] - self.hip_z
            yk = self.legs[name][1]
            p[:, 1] = yk + y * np.cos(a) - z * np.sin(a)
            p[:, 2] = self.hip_z + y * np.sin(a) + z * np.cos(a)
            # the knee: where the knee went, and the lower leg turned further about it
            kz0 = self.knee_z - self.hip_z
            ky, kz = -kz0 * np.sin(sweep[name]), self.hip_z + kz0 * np.cos(sweep[name])
            b = fold[name] * wk
            y2, z2 = p[:, 1] - (yk + ky), p[:, 2] - kz
            p[:, 1] = yk + ky + y2 * np.cos(b) - z2 * np.sin(b)
            p[:, 2] = kz + y2 * np.sin(b) + z2 * np.cos(b)
            out[i] = p
        self.ob.data.vertices.foreach_set("co", out.ravel())
        self.ob.data.update()
