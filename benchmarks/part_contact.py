"""No floating parts: every part sits on what holds it (owner, 2026-12-19: "클로드가 가끔 부품을 떨어지게 붙여놔").

Some parts were placed a little off the part that carries them: a bracket a few millimetres off the panel it is bolted to, a pin
short of its hole, a hook hanging in the air beside its pivot. no_clipping cannot see that (nothing crosses); this can.

The rule, from EP.71 on: a part touches its parent, its support or the part next to it. The only gap allowed is a moving clearance
the renderer declares (a hinge's play, a pawl swinging clear of a gear), and then no more than it.

What a renderer gives (beside its clip_check):

    from benchmarks import part_contact as PC
    JOINTS = [PC.joint("bracket", "apron"),                          # bolted on: touching (gap <= CONTACT_TOL)
              PC.joint("hook", "pivot_pin", clearance=0.0008, why="the hook turns on its pin")]
    ANCHORS = ("car", "apron")                                       # what the world holds (the body, the road, the frame)

    def contact_check(ctx, st=None) -> list[str]:
        objs = [o for o in ctx["objs"][st["set"]] if o.type == "MESH" and not o.hide_render and o.get("part") not in NOT_PARTS]
        return PC.check(objs, JOINTS, ANCHORS, free=("debris",) if st["segment"] == "D3-fly" else ())

It returns a frame's problems, one string each ("hook ~ pivot_pin: 2.4 mm apart (allowed 0.8 mm: the hook turns on its pin)",
"bracket floats: 3.1 mm from apron, the nearest part that holds"); [] when every part is seated. The still check calls
contact_check and each contact_check_<name> beside it on the same frames as the clip check (its no_floating gate); the renderer's
main() puts the list in each frame's record as info["gaps"] and the assembly runs no_floating(frames) beside no_clipping.

Two tests, both on the meshes as shown (the evaluated meshes: bevels and other modifiers included):
- seats: each declared joint whose two parts are shown is no farther apart than its clearance + CONTACT_TOL;
- islands: the parts that touch (gap <= CONTACT_TOL) or sit in a declared joint form groups; every group holds an anchor or a part
  declared free for the frame (thrown debris, a part in mid-flight). Any other group floats. With no anchor shown in a set (a
  close-up of one mechanism), the parts shown must all hang together as one group.

The distance between two parts is the least distance from a vertex or face centre of one to the surface of the other, both ways
(BVH, world space); pairs whose boxes are farther apart than SEARCH are not measured and count as apart."""
from __future__ import annotations

import math
import re
from collections import defaultdict

from benchmarks.realism.params import LEGACY_DIRS, episode_dir

CONTACT_TOL = 0.0005       # m: closer than half a millimetre counts as touching (a seated part's faces meet within float noise)
SEARCH = 0.02              # m: parts farther apart than 2 cm are not measured (apart)
LEGACY = LEGACY_DIRS | {"hood_latch"}       # made before EP.71: no contact_check needed (EP.70 was in its full render)
GATE = "no_floating"


def joint(a: str, b: str, clearance: float = 0.0, why: str = "") -> dict:
    """A seat between two parts: touching (clearance 0), or a moving clearance in metres (a hinge's play, a swing clear)."""
    if clearance < 0:
        raise ValueError(f"{a} ~ {b}: a clearance is never negative ({clearance})")
    return {"a": str(a), "b": str(b), "clearance": float(clearance), "why": why}


def _pair(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a <= b else (b, a)


def _mm(x: float) -> str:
    return "more than 20 mm" if not math.isfinite(x) else f"{x * 1000:.1f} mm"


def judge(parts, gaps: dict, joints=(), anchors=(), free=(), tol: float = CONTACT_TOL) -> list[str]:
    """The frame's problems from the measured gaps (no Blender).

    parts: the parts shown; gaps: {(a, b): metres} for the pairs measured (either order; a pair left out is apart); joints: joint()s;
    anchors: parts the world holds; free: parts allowed in the air this frame (they hold what touches them, as an anchor does)."""
    parts = list(dict.fromkeys(str(p) for p in parts))
    shown = set(parts)
    gap = {}
    for (a, b), g in gaps.items():
        k = _pair(str(a), str(b))
        gap[k] = min(float(g), gap.get(k, math.inf))

    def g_of(a, b):
        return gap.get(_pair(a, b), math.inf)
    problems = []
    seat = {}
    for j in joints:
        a, b, c = j["a"], j["b"], float(j.get("clearance", 0.0))
        k = _pair(a, b)
        seat[k] = max(seat.get(k, 0.0), c)
        if a in shown and b in shown and g_of(a, b) > c + tol:
            allowed = f"allowed {_mm(c)}" + (f": {j['why']}" if j.get("why") else "") if c > 0 else "should touch"
            problems.append(f"{a} ~ {b}: {_mm(g_of(a, b))} apart ({allowed})")
    # islands: touching, or within a declared seat's clearance
    nbr = defaultdict(set)
    for (a, b), g in gap.items():
        if a in shown and b in shown and a != b and g <= seat.get((a, b), 0.0) + tol:
            nbr[a].add(b)
            nbr[b].add(a)
    roots = [p for p in parts if p in set(map(str, anchors)) | set(map(str, free))]
    if not roots and parts:
        # no anchor shown (a close-up of one mechanism): the parts must hang together as one group; the biggest group holds
        groups, seen = [], set()
        for p in parts:
            if p not in seen:
                g, todo = set(), [p]
                while todo:
                    q = todo.pop()
                    if q not in g:
                        g.add(q)
                        todo.extend(nbr[q] - g)
                seen |= g
                groups.append(g)
        roots = [min(max(groups, key=len), key=parts.index)]
    held, todo = set(), list(roots)
    while todo:
        q = todo.pop()
        if q not in held:
            held.add(q)
            todo.extend(nbr[q] - held)
    for p in parts:
        if p in held:
            continue
        near = min(((g_of(p, h), h) for h in held), default=(math.inf, None))
        where = f"{_mm(near[0])} from {near[1]}, the nearest part that holds" if near[1] and math.isfinite(near[0]) \
            else "nothing that holds it within 20 mm"
        problems.append(f"{p} floats: {where}")
    return problems


def parts_named(problem: str) -> list[str]:
    """The parts a problem string names: the part off its seat first, then the part it should sit on (for a floating part, the
    nearest one that holds, when there is one). The still check colours the first magenta and aims its set views at the gap."""
    m = (re.match(r"(\S+) ~ (\S+):", problem) or re.match(r"(\S+) floats: [\d.]+ mm from (\S+),", problem)
         or re.match(r"(\S+) floats:", problem))
    return list(m.groups()) if m else []


# ---------------------------------------------------------------- the gates

def no_floating(frames: list[dict]) -> dict:
    """The assembly's gate (beside no_clipping): every rendered frame carries its contact check (info["gaps"]) and it is empty."""
    problems, bad = [], 0
    for fr in frames:
        p = fr["parts"][0]
        if "gaps" not in p:
            bad += 1
            problems.append(f"frame {fr['frame']}: no contact check recorded")
        elif p["gaps"]:
            bad += 1
            problems.append(f"frame {fr['frame']} ({fr['segment']}): {p['gaps'][:3]}")
    return {"status": "FAIL" if bad else "PASS", "frames_with_problems": bad, "problems": problems[:6], "frames_checked": len(frames)}


def scan_gate(rows: dict, has_check: bool, left_out: int = 0) -> dict:
    """The still check's gate from its frames' rows {frame: {"frame", "segment", "gaps"}} (gaps None: not checked)."""
    if not has_check:
        return {"status": "SKIP", "missing": True, "frames_checked": 0,
                "problems": ["the renderer has no contact_check (benchmarks/part_contact.py)"]}
    done = [r for r in sorted(rows.values(), key=lambda r: r["frame"]) if r.get("gaps") is not None]
    bad = [r for r in done if r["gaps"]]
    if not done:
        return {"status": "SKIP", "frames_checked": 0, "left_out_for_time": left_out, "problems": ["no frame checked"]}
    return {"status": "FAIL" if bad else "PASS", "frames_checked": len(done), "left_out_for_time": left_out,
            "problems": [f"frame {r['frame']} ({r['segment']}): {'; '.join(r['gaps'][:3])}" for r in bad[:20]]}


def contact_rule(renderer_path: str, gate: dict | None) -> dict:
    """The still sheet's no_floating row: a renderer made after EP.70 must have a contact check (FAIL without one); one made before
    reads SKIP unless it has one."""
    d = episode_dir(renderer_path)
    if gate is None or gate.get("missing"):
        if d in LEGACY:
            return {"status": "SKIP", "note": "made before EP.71", "problems": []}
        return {"status": "FAIL", "problems": [(f"{d}: no contact_check in the renderer (benchmarks/part_contact.py; "
                                                "docs/episode-production-guide.md step 6.7)")]}
    return gate


# ---------------------------------------------------------------- in Blender

def _mesh_arrays(o, dg):
    """World-space vertices and triangles of an object's evaluated mesh."""
    import numpy as np
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        n = len(me.vertices)
        co = np.empty(3 * n, np.float64)
        me.vertices.foreach_get("co", co)
        mw = np.array(o.matrix_world)
        V = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        me.calc_loop_triangles()
        t = np.empty(3 * len(me.loop_triangles), np.int64)
        me.loop_triangles.foreach_get("vertices", t)
        return V, t.reshape(-1, 3)
    finally:
        ev.to_mesh_clear()


def measure(objs, search: float = SEARCH, key=None) -> dict:
    """{(part a, part b): least surface distance in metres} for the pairs of parts within search of each other (Blender).
    key: what makes a part (default the object's "part"; o.name to check object against object)."""
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    key = key or (lambda o: str(o.get("part")))
    dg = bpy.context.evaluated_depsgraph_get()
    V, T = defaultdict(list), defaultdict(list)
    for o in objs:
        if o.type != "MESH":
            continue
        v, t = _mesh_arrays(o, dg)
        if not len(v) or not len(t):
            continue
        k = key(o)
        base = sum(len(x) for x in V[k])
        V[k].append(v)
        T[k].append(t + base)
    names = sorted(V)
    verts = {k: np.concatenate(V[k]) for k in names}
    tris = {k: np.concatenate(T[k]) for k in names}
    probe = {k: np.concatenate([verts[k], verts[k][tris[k]].mean(1)]) for k in names}     # vertices and face centres
    box = {k: (verts[k].min(0), verts[k].max(0)) for k in names}
    bvh = {}

    def tree(k):
        if k not in bvh:
            bvh[k] = BVHTree.FromPolygons([tuple(x) for x in verts[k]], [tuple(int(i) for i in t) for t in tris[k]])
        return bvh[k]
    out = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (la, ha), (lb, hb) = box[a], box[b]
            if np.any(ha < lb - search) or np.any(hb < la - search):
                continue
            if tree(a).overlap(tree(b)):
                out[(a, b)] = 0.0
                continue
            best = math.inf
            for p, q in ((a, b), (b, a)):
                lo, hi = box[q][0] - search, box[q][1] + search
                P = probe[p]
                P = P[np.all(P >= lo, 1) & np.all(P <= hi, 1)]
                tq = tree(q)
                for x in P:
                    hit = tq.find_nearest(Vector(x), search)
                    if hit[0] is not None and hit[3] < best:
                        best = hit[3]
            if math.isfinite(best):
                out[(a, b)] = float(best)
    return out


def check(objs, joints=(), anchors=(), free=(), tol: float = CONTACT_TOL, search: float = SEARCH, key=None) -> list[str]:
    """A frame's problems for the shown meshes objs (Blender): measure() then judge()."""
    key = key or (lambda o: str(o.get("part")))
    parts = sorted({key(o) for o in objs if o.type == "MESH" and len(o.data.polygons)})
    return judge(parts, measure(objs, search, key), joints, anchors, free, tol)
