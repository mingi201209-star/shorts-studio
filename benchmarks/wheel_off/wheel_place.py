"""EP.62: puts the rig where wheel_sim's clock says (Blender). One call a frame: every wheel end rolls, and the subject (the trailer's
rear left end) loses its nuts, its studs snap, its pair slides off and flies; the shed nuts and stud ends tumble down the road.

Frames: the rig's root sits at world (0, y, 0) on the road (its own frame is wheel_geom's); the subject end's root is the rig's
(-HUB_X, AX_TRAILER[0], R_LOADED) turned half round about z (its local x points out of the rig's left side)."""
from __future__ import annotations

import math

from mathutils import Matrix, Vector

from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_sim as ws


def _stud_end_mesh(M):
    """The outer part of a snapped stud (the fracture face to the threaded tip), its own origin on the stud's axis at u = 0."""
    face = 2 * wm.DISC
    tip = face + g.WASHER_T + g.NUT_H + 0.0075
    shank = g.revolve([(0.0001, 0.0105), (0.0094, 0.0098), (0.0109, 0.0112), (0.0109, face + g.WASHER_T + g.NUT_H - 0.004),
                       (0.0001, face + g.WASHER_T + g.NUT_H - 0.004)], n=40)
    thr = g.thread_mesh(face + g.WASHER_T + g.NUT_H - 0.004, tip - 0.0012)
    end = g.revolve([(0.0101, tip - 0.0012), (0.0094, tip), (0.0001, tip)], n=40)
    return S.obj("Stud end", g.merge(shank, thr, end), [M["stud"]], "stud", sharp=60.0)


def prepare(rig: dict, M: dict) -> dict:
    """The subject's extra pieces: a broken stub for each stud that snaps, the outer end of it (it flies with its nut)."""
    e = rig["ends"][ws.SUBJECT]
    sub = {"end": e, "stubs": {}, "tips": {}}
    for k in ws.SNAP:
        y, z = g.stud_xy(k)
        stub = S._inst(f"Subject stub {k}", "stud_broken", lambda: S._stud_mesh(M, broken=True), e["spin"],
                       Matrix.Translation((0.0, y, z)), "stud")
        tip = S._inst(f"Subject stud end {k}", "stud_end", lambda: _stud_end_mesh(M), e["spin"], Matrix.Translation((0.0, y, z)),
                      "stud")
        stub.hide_render = tip.hide_render = True
        sub["stubs"][k], sub["tips"][k] = stub, tip
    rig["subject"] = sub
    rig["ind_base"] = {o.name: o.matrix_basis.copy() for en in rig["ends"].values() for o in en["inds"] + en["ptrs"]}
    return sub


def _rot_x(a):
    return Matrix.Rotation(a, 4, "X")


CROOK_NUT = 2                       # the yard's crooked nut: the subject's top one (its arrow points at nut 3)
CROOK_DEG = 38.0                    # how far it has turned back (degrees, unscrewing)


def place(rig: dict, tau: float, world_y: float = 0.0, indicators: bool = False, intact: bool = False, world_x: float = 0.0,
          roll: float | None = None, ind_scale: float = 1.0, crook: float = 0.0) -> dict:
    """Everything at tau: the rig's root at world (world_x, world_y) (world_y = V * tau on the road if the caller passes it so), all
    ends rolled (roll: the turn instead of the clock's, the parked rig's), the subject's state from wheel_sim (intact=True: the subject
    stays whole and only rolls, for shots of the rig before or without the failure). The yard's extras: the indicators grown to
    ind_scale (they pop on), the subject's top nut turned back by crook * CROOK_DEG with its indicator."""
    st = ws.state(tau)
    rig["root"].matrix_basis = Matrix.Translation((world_x, world_y, 0.0))
    roll = st["roll"] if roll is None else roll
    base = rig.get("ind_base", {})
    s = max(1e-4, ind_scale)
    for name, e in rig["ends"].items():
        side = -1 if name.endswith("L") else 1
        e["spin"].matrix_basis = _rot_x(roll if side < 0 else -roll)
        for o in e["inds"] + e["ptrs"]:
            o.hide_render = not indicators
            if o.name in base:
                o.matrix_basis = base[o.name] @ Matrix.Diagonal((s, s, s, 1.0))
    sub = rig.get("subject")
    if sub is None:
        return st
    e = sub["end"]
    spin_inv = e["spin"].matrix_basis.inverted()
    end_inv = (Matrix.Translation(ws.SUBJECT_C) @ Matrix.Rotation(math.pi, 4, "Z")).inverted()
    # the hub's droop (the bare axle end sags once the pair is gone)
    e["root"].matrix_basis = Matrix.Translation(Vector(ws.SUBJECT_C) + Vector((0.0, 0.0, 0.0 if intact else st["droop"]))) @ \
        Matrix.Rotation(math.pi, 4, "Z")
    # nuts, studs
    riders = []
    for k in range(wm.STUDS):
        y, z = g.stud_xy(k)
        nut, stud = e["nuts"][k], e["studs"][k]
        stud.hide_render = False
        if k in sub["stubs"]:
            sub["stubs"][k].hide_render = sub["tips"][k].hide_render = True
        ns = st["nuts"][k]
        if intact or ns["on"]:
            b = 0.0 if intact else ns["backoff"]
            t = 0.0 if intact else ns["turn"]
            if k == CROOK_NUT and crook:
                t += math.radians(CROOK_DEG) * crook
                b += ws.PITCH * math.radians(CROOK_DEG) * crook / (2 * math.pi)
                for o in e["inds"][k:k + 1] + e["ptrs"][k:k + 1]:
                    o.matrix_basis = Matrix.Translation((b, 0.0, 0.0)) @ Matrix.Translation((e["nut_u"], y, z)) @ \
                        _rot_x(math.radians(CROOK_DEG) * crook) @ Matrix.Translation((-e["nut_u"], -y, -z)) @ \
                        base.get(o.name, o.matrix_basis) @ Matrix.Diagonal((s, s, s, 1.0))
            nut.hide_render = False
            nut["shed"] = False
            nut.matrix_basis = Matrix.Translation((e["nut_u"] + b, y, z)) @ _rot_x(t)
            continue
        p = ns.get("piece")
        if k in ws.SNAP:                                         # snapped: the stub stays on the hub; the outer end stays in the
            stud.hide_render = True                              # wheel's holes, held by its nut, and leaves with the pair (placed
            sub["stubs"][k].hide_render = False                  # below, once the outer wheel is)
            sub["tips"][k].hide_render = nut.hide_render = False
            nut["shed"] = False
            riders.append((k, y, z))
        else:
            nut["shed"] = True                                   # (flying or gone: not "the nuts" a shot's words point at)
            if p is None:
                nut.hide_render = True
                continue
            nut.hide_render = False
            nut.matrix_basis = _piece_matrix(p, end_inv, spin_inv, k, 0.0 if intact else st["droop"]) @ Matrix.Translation((-0.0128, 0.0, 0.0))
    # the pair
    pr = st["pair"]
    for which, key in ((0, "outer"), (1, "inner")):
        w = e[key]["root"]
        flipped = which == 1
        u0 = wm.DISC + (0.0001 if flipped else 0.0002)
        base = Matrix.Translation((u0, 0.0, 0.0)) @ (Matrix.Rotation(math.pi, 4, "Z") if flipped else Matrix.Identity(4))
        if intact:
            w.matrix_basis = base
            continue
        if pr["attached"]:
            w.matrix_basis = Matrix.Translation((pr["slide"], 0.0, 0.0)) @ spin_inv @ Matrix.Rotation(pr["wobble"], 4, "Z") @ \
                e["spin"].matrix_basis @ base
            continue
        ws_ = pr["wheels"][which]
        c_local = end_inv @ Vector(ws_["c"])
        c_local.z -= st["droop"]                                 # the end's root sank with the droop; the wheels did not
        m = (Matrix.Translation(c_local) @ Matrix.Rotation(ws_["yaw"], 4, "Z") @ Matrix.Rotation(ws_["lean"], 4, "Y") @
             _rot_x(ws_["spin"]) @
             (Matrix.Rotation(math.pi, 4, "Z") if flipped else Matrix.Identity(4)) @ Matrix.Translation((-g.OFFSET, 0.0, 0.0)))
        w.matrix_basis = spin_inv @ m
    if riders:                                                   # the snapped ends and their nuts ride in the outer wheel
        ride = e["outer"]["root"].matrix_basis @ Matrix.Translation((wm.DISC + 0.0002, 0.0, 0.0)).inverted()
        for k, y, z in riders:
            sub["tips"][k].matrix_basis = ride @ Matrix.Translation((0.0, y, z))
            e["nuts"][k].matrix_basis = ride @ Matrix.Translation((e["nut_u"] + ws.LOOSE, y, z)) @ _rot_x(2 * math.pi * ws.LOOSE / ws.PITCH)
    return st


def _piece_matrix(p, end_inv, spin_inv, k, droop=0.0):
    """A shed piece's frame inside the subject's spin empty: at p (rig frame), tumbling about an axis of its own. The end's root sank
    with the droop; a piece on the road did not (as the wheels: without this the pieces lay 5 cm into the road)."""
    loc = end_inv @ Vector(p["p"])
    loc.z -= droop
    ax = Vector((0.3 + 0.1 * (k % 3), 1.0, 0.45 - 0.1 * (k % 2))).normalized()
    return spin_inv @ Matrix.Translation(loc) @ Matrix.Rotation(p["tumble"], 4, ax)
