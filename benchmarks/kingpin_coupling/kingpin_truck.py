"""EP.75. The tractor, the trailer, the coupling and the studio's props as Blender objects: kingpin_rig's registry with kingpin_set's
materials. A part the saw cut changes is there twice, whole and sawn, and its sawn faces are bright steel."""

from __future__ import annotations

import numpy as np

import bpy

from . import kingpin_fifthwheel as F
from . import kingpin_pin as P
from . import kingpin_rig as rig
from . import kingpin_set as TS
from . import kingpin_tractor as T

SAWN = ("Cut frame", "Throat ring", "Ring stand", "Fifth wheel half", "Mount half", "Coupler cut", "Van skin cut", "Van posts cut", "Van rails cut", "Van beams cut", "Van deck cut")


def sawn_faces(name, V, Fs):
    """1 for the faces that lie in the saw cut, 0 for the rest."""
    V = np.asarray(V, float)
    lo, hi = (np.array([op(V[np.asarray(f)], 0) for f in Fs]) for op in (np.min, np.max))
    if name in SAWN:
        return ((lo[:, 0] > -2e-4) & (hi[:, 0] < 2e-4)).astype(int)
    if name == "Fifth wheel window":
        w, y0, y1 = F.WINDOW
        on = np.zeros(len(lo), bool)
        for ax, at in ((0, w), (0, -w), (1, y0), (1, y1)):
            on |= (np.abs(lo[:, ax] - at) < 4e-4) & (np.abs(hi[:, ax] - at) < 4e-4)
        inside = (lo[:, 0] > -w - 4e-4) & (hi[:, 0] < w + 4e-4) & (lo[:, 1] > y0 - 4e-4) & (hi[:, 1] < y1 + 4e-4)
        return (inside & (on & (lo[:, 2] > -F.SKIN - 1e-3) | (np.abs(lo[:, 2] + 0.026) < 6e-4) & (np.abs(hi[:, 2] + 0.026) < 6e-4))).astype(int)
    return None


def build_truck(Mt) -> dict:
    """Every object by its registry name, its mesh in its own frame."""
    out = {}
    for name, (make, mat, part, sharp, _) in rig.REG.items():
        V, Fs = make()
        fm = sawn_faces(name, V, Fs)
        mats = [Mt[mat]] + ([Mt["sawn"]] if fm is not None else [])
        if name == "Torch":  # (the lens rim is its own material: the lit rim on E7, the same anodised face when off)
            fm = P.torch_rim_faces(V, Fs)
            mats = [Mt[mat], Mt["torchrim"]]
        out[name] = TS.obj(name, V, Fs, mats, part, fm, sharp=sharp)
    for piece, mat in rig.CAB_PIECES.items():
        V, Fs, N = rig.cab()[piece]
        out["Cab " + piece] = TS.obj("Cab " + piece, V, Fs, [Mt[mat]], "cab", normals=N)
    meshes = {}
    for key, (_, side, dual) in {**T.WHEELS, **T.VAN_WHEELS}.items():
        for piece, tail, mat in (("tyre", "tyre", "rubber"), ("rim", "rim", "alloy"), ("nuts", "lug nuts", "chrome")):
            name, at = f"Wheel {key} {tail}", (dual, side, piece)
            if at not in meshes:
                V, Fs = T.wheel_pieces(dual)[piece]
                if side < 0:
                    V, Fs = V * (-1, 1, 1), [f[::-1] for f in Fs]
                o = TS.obj(name, V, Fs, [Mt[mat]], rig.wheel_part(key), sharp=30)
                meshes[at] = o.data
            else:
                o = bpy.data.objects.new(name, meshes[at])
                bpy.context.collection.objects.link(o)
                o["part"] = rig.wheel_part(key)
            out[name] = o
    for name, o in out.items():
        o.rotation_mode = "QUATERNION"
        if o["part"] in ("fx", "graphic") and not name.startswith("Grease"):
            o.visible_shadow = False
    return out
