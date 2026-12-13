"""EP.64 crash effects (Blender): what the flip run's crash throws off, worked out from the posed bodies once at build time (the
renderer's own pose over the run's clocks) so that every frame stands alone and the rewind runs it all backwards.

- Tyre smoke where a tyre on the ground slides sideways (the trailer's in its big swings and as it tips; the car's as it skids), and
  the black marks those tyres lay on the asphalt.
- Where a body's side scrapes the ground: sparks on the asphalt (steel and the car's shell on the road), dust and clods on the
  verge.
- The impacts (each body's first touch on its side): a burst of the shell's shards (white fibreglass, its tinted window glass), the
  car's side-window crumbs, a puff of dust.

Each particle has its birth (clock, place, velocity, size, life, seed) and flies with gravity and drag (smoke and dust rise a little
and slow at once); shards are integrated at build time with their bounces on the ground. They are drawn as meshes rebuilt for each
frame: sparks as thin streaks along their path over the shutter, smoke and dust as soft cards turned to the camera, shards as small
plates turning as they fly, the marks as flat strips laid up to the frame's clock. Part "fx" (not a solid: the clip check and the
visibility rays leave them out)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.trailer_sway import sway_geom as g
from benchmarks.wheel_off import wheel_world as WW

T0, T1, DT = 7.6, 13.5, 1.0 / 120.0                 # the flip run's clocks sampled, and the step
GRAV = 9.81
TOUCH = 0.025                                       # m: a hull point this close to the ground touches it
CAR_WHEELS = [(sx * g.TRACK_X, ay, 0.0) for sx in (-1, 1) for ay in (g.FRONT_AXLE, -g.REAR_AXLE)]
TR_WHEELS = [(sx * g.TRAILER_TRACK, -g.AXLE_E, 0.0) for sx in (-1, 1)]
TYRE_NEAR = 0.45                                    # m: hull points this close to a wheel's contact are the tyre's
SMOKE_COL = (0.78, 0.78, 0.77)
ASPHALT_DUST = (0.50, 0.49, 0.47)
EARTH_DUST = (0.52, 0.42, 0.30)
PAVE = (WW.X_LS[0], WW.X_RS[1])                    # world x of the asphalt, shoulder to shoulder


def _on_pave(x) -> bool:
    return PAVE[0] < float(x) < PAVE[1]


# ---------------------------------------------------------------- materials and objects

def _attr(mt, name):
    a = mt.node_tree.nodes.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a


def _math(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def spark_mat():
    """Hot steel: an emission whose colour and strength ride on the streak's corner attribute (rgb, strength in a)."""
    mt = bpy.data.materials.new("Spark")
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    at = _attr(mt, "fx_col")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", at.outputs["Alpha"], 60.0), em.inputs["Strength"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return mt


def puff_mat():
    """Smoke and dust: a soft round card (its edge fading, a cloudy noise through it), lit by the sun from either side; colour and
    opacity on the card's corner attribute, a seed on another so no two look the same."""
    mt = bpy.data.materials.new("Smoke and dust")
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    col = _attr(mt, "fx_col")
    seed = _attr(mt, "fx_seed")
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs[0], sep.inputs[0])
    du = _math(nt, "SUBTRACT", sep.outputs["X"], 0.5)
    dv = _math(nt, "SUBTRACT", sep.outputs["Y"], 0.5)
    r2 = _math(nt, "ADD", _math(nt, "MULTIPLY", du, du), _math(nt, "MULTIPLY", dv, dv))
    fall = _math(nt, "SUBTRACT", 1.0, _math(nt, "SQRT", _math(nt, "MULTIPLY", r2, 4.0)))
    fall = _math(nt, "POWER", _math(nt, "MAXIMUM", fall, 0.0), 1.6)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 3.2
    nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(uv.outputs[0], nz.inputs["Vector"])
    nt.links.new(seed.outputs["Fac"], nz.inputs["W"])
    cloud = _math(nt, "MAXIMUM", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", nz.outputs["Fac"], 0.28), 2.2), 0.0)
    alpha = _math(nt, "MINIMUM", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fall, cloud), col.outputs["Alpha"]), 1.0)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    tl_ = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(col.outputs["Color"], dif.inputs["Color"])
    nt.links.new(col.outputs["Color"], tl_.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.4
    nt.links.new(dif.outputs[0], mix.inputs[1])
    nt.links.new(tl_.outputs[0], mix.inputs[2])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    out = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, out.inputs["Fac"])
    nt.links.new(tr.outputs[0], out.inputs[1])
    nt.links.new(mix.outputs[0], out.inputs[2])
    nt.links.new(out.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return mt


def mark_mat():
    """Rubber laid on the asphalt: dark, a little glossy, its opacity on the strip's corner attribute (fading along its length)."""
    mt = bpy.data.materials.new("Tyre marks")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.012, 0.012, 1)
    b.inputs["Roughness"].default_value = 0.55
    col = _attr(mt, "fx_col")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col.outputs["Alpha"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(b.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return mt


def _mesh_obj(name, mats):
    me = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    o["part"] = "fx"
    o.visible_shadow = False
    return o


def build(M) -> dict:
    shard_mats = [R.pbr("Shard fibreglass", (0.84, 0.82, 0.78), 0.35, 0.0, Coat_Weight=0.5),
                  R.pbr("Shard glass", (0.02, 0.022, 0.025), 0.04, 0.0, Coat_Weight=1.0, Coat_Roughness=0.0),
                  R.pbr("Shard plastic", (0.03, 0.03, 0.03), 0.5, 0.0),
                  R.pbr("Clod", (0.30, 0.24, 0.15), 0.9, 0.0)]
    Fx = {"sparks": _mesh_obj("FX sparks", [spark_mat()]), "puffs": _mesh_obj("FX smoke and dust", [puff_mat()]),
          "shards": _mesh_obj("FX shards", shard_mats), "marks": _mesh_obj("FX tyre marks", [mark_mat()]), "movers": [],
          "ready": False}
    Fx["shards"].visible_shadow = True
    return Fx


# ---------------------------------------------------------------- the births (once, from the posed bodies)

def _points(m: Matrix, P: np.ndarray) -> np.ndarray:
    A = np.array(m)
    return P @ A[:3, :3].T + A[:3, 3]


def prepare(Fx, sample, hull_car: np.ndarray, hull_tr: np.ndarray, surface_h) -> None:
    """sample(t) -> (car root matrix, trailer root matrix, the run's state at t). Fills the births of every particle and the marks."""
    rng = np.random.default_rng(64)
    Fx["ground"] = surface_h
    ts = np.arange(T0, T1 + 1e-9, DT)
    poses = [sample(float(t)) for t in ts]
    near_c = np.min(np.linalg.norm(hull_car[:, None, :2] - np.array(CAR_WHEELS)[None, :, :2], axis=2), axis=1) < TYRE_NEAR
    near_t = np.min(np.linalg.norm(hull_tr[:, None, :2] - np.array(TR_WHEELS)[None, :, :2], axis=2), axis=1) < TYRE_NEAR
    sparks, puffs, shards_b, marks = [], [], [], []
    landed = {"car": False, "trailer": False}
    for k in range(len(ts) - 1):
        t = float(ts[k])
        mc, mt, r = poses[k]
        mc2, mt2, _ = poses[k + 1]
        for body, m, m2, H, near, wheels in (("car", mc, mc2, hull_car, near_c, CAR_WHEELS), ("trailer", mt, mt2, hull_tr, near_t, TR_WHEELS)):
            Wp, Wp2 = _points(m, H), _points(m2, H)
            h = surface_h(Wp[:, 0], Wp[:, 1])
            touch = Wp[:, 2] - h < TOUCH
            vel = (Wp2 - Wp) / DT
            body_pts = np.flatnonzero(touch & ~near)
            # tyres on the ground sliding sideways: smoke and marks
            for wl in wheels:
                c, c2 = _points(m, np.array([wl])), _points(m2, np.array([wl]))
                hc = float(surface_h(c[:, 0], c[:, 1])[0])
                if c[0, 2] - hc > 0.06:
                    continue
                v = (c2[0] - c[0]) / DT
                ax = np.array(m)[:3, 0]                                     # the wheel's axle (the body's x)
                side = abs(float(np.dot(v, ax)))
                if side < 1.2:
                    continue
                pave = _on_pave(c[0, 0])
                n = rng.poisson(min(0.5, side / 20.0))
                for _ in range(n):
                    puffs.append((t + rng.uniform(0, DT), c[0] + rng.normal(0, 0.08, 3) * (1, 1, 0) + (0, 0, 0.12),
                                  v * 0.25 + rng.normal(0, 0.5, 3) * (1, 1, 0.3) + (0, 0, 0.5), 0.12, 0.8, rng.uniform(1.2, 2.0),
                                  SMOKE_COL if pave else EARTH_DUST, 0.22, rng.uniform(0, 100), 2.8, 0.35))
                if pave:
                    marks.append((t, wl, body, c[0].copy(), min(1.0, side / 6.0)))
            if not len(body_pts):
                continue
            # the first touch of a body's side: the impact's burst
            if not landed[body]:
                landed[body] = True
                vc = vel[body_pts].mean(axis=0)
                c0 = Wp[body_pts].mean(axis=0)
                kinds = [0] * 34 + [1] * 14 if body == "trailer" else [1] * 26 + [2] * 6
                for kd in kinds:
                    p = Wp[body_pts[rng.integers(len(body_pts))]] + rng.normal(0, 0.25, 3) * (1, 1, 0) + (0, 0, 0.05)
                    v = vc * rng.uniform(0.5, 0.95) + rng.normal(0, 2.2, 3) * (1, 1, 0) + (0, 0, rng.uniform(0.8, 4.0))
                    size = rng.uniform(0.05, 0.16) if kd == 0 else rng.uniform(0.012, 0.04) if kd == 1 else rng.uniform(0.03, 0.07)
                    shards_b.append((t, p, v, size, kd, rng.uniform(0, 1000)))
                for _ in range(14):
                    p = c0 + rng.normal(0, 0.6, 3) * (1, 1, 0)
                    pave = _on_pave(p[0])
                    puffs.append((t + rng.uniform(0, 0.05), p + (0, 0, 0.2), vc * 0.35 + rng.normal(0, 1.4, 3) * (1, 1, 0.4) + (0, 0, 0.9),
                                  0.22, 1.1, rng.uniform(1.6, 2.6), ASPHALT_DUST if pave else EARTH_DUST, 0.26, rng.uniform(0, 100), 2.4,
                                  0.25))
            # scraping: sparks on the asphalt, dust and clods on the verge
            for j in body_pts[rng.permutation(len(body_pts))[:6]]:
                v = vel[j]
                sp = float(np.linalg.norm(v[:2]))
                if sp < 1.5:
                    continue
                pave = _on_pave(Wp[j, 0])
                if pave:
                    for _ in range(rng.poisson(min(4.0, sp * 0.3))):
                        d = rng.normal(0, 1.0, 3)
                        sparks.append((t + rng.uniform(0, DT), Wp[j] + (0, 0, 0.01), v * rng.uniform(0.35, 0.85) + d * (2.2, 2.2, 0.0) +
                                       (0, 0, rng.uniform(0.4, 3.2)), rng.uniform(0.18, 0.55)))
                    if rng.random() < 0.06:
                        puffs.append((t, Wp[j] + (0, 0, 0.1), v * 0.3 + rng.normal(0, 0.4, 3) + (0, 0, 0.4), 0.14, 0.8,
                                      rng.uniform(1.0, 1.8), ASPHALT_DUST, 0.18, rng.uniform(0, 100), 2.6, 0.2))
                else:
                    for _ in range(rng.poisson(min(0.5, sp * 0.04))):
                        puffs.append((t + rng.uniform(0, DT), Wp[j] + rng.normal(0, 0.1, 3) * (1, 1, 0) + (0, 0, 0.15),
                                      v * 0.3 + rng.normal(0, 0.8, 3) * (1, 1, 0.3) + (0, 0, 0.7), 0.18, 1.0, rng.uniform(1.4, 2.4),
                                      EARTH_DUST, 0.24, rng.uniform(0, 100), 2.4, 0.25))
                    if rng.random() < 0.15:
                        shards_b.append((t, Wp[j] + (0, 0, 0.03), v * rng.uniform(0.3, 0.7) + rng.normal(0, 1.0, 3) * (1, 1, 0) +
                                         (0, 0, rng.uniform(0.5, 2.5)), rng.uniform(0.03, 0.07), 3, rng.uniform(0, 1000)))
    Fx["sparks_b"] = sparks
    Fx["puffs_b"] = puffs
    Fx["shard_tracks"] = _fly_shards(shards_b, surface_h, rng)
    Fx["marks_b"] = _marks(marks)
    Fx["ready"] = True


def _fly_shards(births, surface_h, rng) -> list:
    """Every shard's path (clock, place, turn), all integrated together with drag, gravity and their bounces (they skid and stop)."""
    if not births:
        return []
    n = len(births)
    tb = np.array([b[0] for b in births])
    p = np.array([b[1] for b in births], float)
    v = np.array([b[2] for b in births], float)
    axis = rng.normal(0, 1, (n, 3))
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    w = rng.uniform(8.0, 30.0, n)
    dt = 1.0 / 240.0
    ts = np.arange(tb.min(), T1 + 2.0, dt)
    P, A = np.empty((len(ts), n, 3)), np.empty((len(ts), n))
    a, rest = np.zeros(n), np.zeros(n, bool)
    for k, t in enumerate(ts):
        idx = np.flatnonzero((tb <= t) & ~rest)
        if len(idx):
            vm = v[idx] * math.exp(-0.25 * dt)
            vm[:, 2] -= GRAV * dt
            pm = p[idx] + vm * dt
            wm = w[idx]
            hz = surface_h(pm[:, 0], pm[:, 1]) + 0.004
            low = pm[:, 2] < hz
            pm[low, 2] = hz[low]
            bounce = low & (np.abs(vm[:, 2]) > 1.0)
            slide = low & ~bounce
            vm[bounce] *= np.array((0.55, 0.55, -0.3))
            wm[bounce] *= 0.5
            vm[slide, 2] = 0.0
            vm[slide, :2] *= math.exp(-6.0 * dt)
            wm[slide] *= math.exp(-6.0 * dt)
            stop = slide & (np.linalg.norm(vm[:, :2], axis=1) < 0.05)
            v[idx], p[idx], w[idx] = vm, pm, wm
            rest[idx[stop]] = True
            a[idx] += wm * dt
        P[k], A[k] = p, a
    out = []
    for i, b in enumerate(births):
        k0 = int(np.searchsorted(ts, tb[i]))
        out.append({"t": ts[k0:], "p": P[k0:, i], "a": A[k0:, i], "axis": axis[i], "size": b[3], "kind": b[4], "seed": b[5]})
    return out


def _marks(marks) -> list:
    """The tyre marks: each tyre's runs of consecutive samples on the asphalt, as polylines (clock, place, strength)."""
    runs = {}
    for t, wl, body, p, s in marks:
        runs.setdefault((body, wl), []).append((t, p, s))
    out = []
    for key, pts in runs.items():
        cur = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            if b[0] - a[0] > 2.5 * DT:
                if len(cur) > 2:
                    out.append(cur)
                cur = []
            cur.append(b)
        if len(cur) > 2:
            out.append(cur)
    return out


# ---------------------------------------------------------------- one frame

def mats(Fx, run: str, clock: float, st: dict) -> dict:
    return {}


def _ballistic(p0, v0, a, k, gz):
    e = np.exp(-k * a)
    p = p0 + v0 * ((1 - e) / k)[:, None]
    p[:, 2] += gz * (a / k - (1 - e) / (k * k))
    v = v0 * e[:, None]
    v[:, 2] += gz * (1 - e) / k
    return p, v


def _set(o, V, F, attrs=None, uv=None, fmat=None) -> None:
    me = o.data
    me.clear_geometry()
    if len(V):
        me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
        if fmat is not None:
            me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
        for name, (dom, typ, vals) in (attrs or {}).items():
            at = me.color_attributes.new(name, typ, dom) if typ == "FLOAT_COLOR" else me.attributes.new(name, typ, dom)
            at.data.foreach_set("color" if typ == "FLOAT_COLOR" else "value", np.asarray(vals, np.float32).ravel())
        if uv is not None:
            lay = me.uv_layers.new(name="UVMap")
            lay.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    me.update()


def place(Fx, run: str, clock: float, st: dict) -> None:
    """The effects at this clock of the flip run (none on the other runs)."""
    on = run == "flip" and Fx.get("ready")
    for k in ("sparks", "puffs", "shards", "marks"):
        Fx[k].hide_render = not on
    if not on:
        return
    cam = np.array(st["cam"]["loc"], float)
    rate = abs(st["clock_sh"][1] - st["clock_sh"][0])          # the shutter's span on the run's clock
    _place_sparks(Fx, clock, rate)
    _place_puffs(Fx, clock, cam)
    _place_shards(Fx, clock)
    _place_marks(Fx, clock)


def _place_sparks(Fx, clock, rate):
    B = Fx["sparks_b"]
    if not B:
        _set(Fx["sparks"], [], [])
        return
    tb = np.array([b[0] for b in B])
    life = np.array([b[3] for b in B])
    a = clock - tb
    live = np.flatnonzero((a > 0) & (a < life))
    if not len(live):
        _set(Fx["sparks"], [], [])
        return
    p0 = np.array([B[i][1] for i in live])
    v0 = np.array([B[i][2] for i in live])
    aa = a[live]
    p, v = _ballistic(p0, v0, aa, 1.2, -GRAV)
    tail_a = np.maximum(aa - max(rate, 0.004), 0.0)
    q, _ = _ballistic(p0, v0, tail_a, 1.2, -GRAV)
    gr = Fx["ground"]
    p[:, 2] = np.maximum(p[:, 2], gr(p[:, 0], p[:, 1]) + 0.004)
    q[:, 2] = np.maximum(q[:, 2], gr(q[:, 0], q[:, 1]) + 0.004)
    u = aa / life[live]
    V, F, C = [], [], []
    for i in range(len(live)):
        d = p[i] - q[i]
        L = np.linalg.norm(d)
        if L < 1e-4:
            d, L = np.array((0.0, 0.0, 1.0)), 1e-3
        d = d / L
        n1 = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))
        n1 /= np.linalg.norm(n1)
        n2 = np.cross(d, n1)
        r = 0.0035
        base = len(V)
        for c in (q[i], p[i]):
            for ang in (0.0, 2.094, 4.189):
                V.append(c + r * (math.cos(ang) * n1 + math.sin(ang) * n2))
        F += [(base, base + 1, base + 4, base + 3), (base + 1, base + 2, base + 5, base + 4), (base + 2, base, base + 3, base + 5)]
        heat = 1.0 - u[i]
        col = (1.0, 0.55 + 0.4 * heat, 0.15 + 0.6 * heat * heat, heat ** 1.5)
        C += [col] * 12
    _set(Fx["sparks"], V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", C)})


def _place_puffs(Fx, clock, cam):
    B = Fx["puffs_b"]
    if not B:
        _set(Fx["puffs"], [], [])
        return
    tb = np.array([b[0] for b in B])
    life = np.array([b[5] for b in B])
    a = clock - tb
    live = np.flatnonzero((a > 0) & (a < life))
    if not len(live):
        _set(Fx["puffs"], [], [])
        return
    p0 = np.array([B[i][1] for i in live], float)
    v0 = np.array([B[i][2] for i in live], float)
    k = np.array([B[i][9] for i in live])
    rise = np.array([B[i][10] for i in live])
    aa = a[live]
    e = np.exp(-k * aa)
    p = p0 + v0 * ((1 - e) / k)[:, None]
    p[:, 2] += rise * aa
    r = np.array([B[i][3] for i in live]) + np.array([B[i][4] for i in live]) * np.sqrt(aa)
    u = aa / life[live]
    op = np.array([B[i][7] for i in live]) * np.clip(aa / 0.12, 0, 1) * (1 - u) ** 1.5
    p[:, 2] = np.maximum(p[:, 2], 0.3 * r)
    V, F, C, S, UV = [], [], [], [], []
    for i in np.argsort(-np.linalg.norm(p - cam, axis=1)):
        d = p[i] - cam
        d /= np.linalg.norm(d)
        right = np.cross(d, (0.0, 0.0, 1.0))
        right /= np.linalg.norm(right) + 1e-9
        up = np.cross(right, d)
        sd = B[live[i]][8]
        ang = sd * 2.39996
        ca, sa = math.cos(ang), math.sin(ang)
        rr, uu = ca * right + sa * up, -sa * right + ca * up
        base = len(V)
        for cu, cv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(p[i] + r[i] * (cu * rr + cv * uu))
            UV.append(((cu + 1) / 2, (cv + 1) / 2))
        F.append((base, base + 1, base + 2, base + 3))
        col = B[live[i]][6]
        C += [(col[0], col[1], col[2], float(op[i]))] * 4
        S += [sd] * 4
    _set(Fx["puffs"], V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", C), "fx_seed": ("CORNER", "FLOAT", S)}, uv=UV)


def _shard_shape(size, seed):
    rng = np.random.default_rng(int(seed))
    n = int(rng.integers(5, 8))
    ang = np.sort(rng.uniform(0, 2 * math.pi, n))
    rad = size * rng.uniform(0.45, 1.0, n)
    top = [(rad[i] * math.cos(ang[i]), rad[i] * math.sin(ang[i]), 0.0015) for i in range(n)]
    bot = [(x, y, -0.0015) for x, y, _ in top]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return np.array(top + bot), F


def _place_shards(Fx, clock):
    V, F, FM = [], [], []
    for s in Fx["shard_tracks"]:
        if clock < s["t"][0]:
            continue
        j = min(int(np.searchsorted(s["t"], clock)), len(s["t"]) - 1)
        p, a = s["p"][j], s["a"][j]
        shape, faces = _shard_shape(s["size"], s["seed"])
        R3 = np.array(Matrix.Rotation(a, 3, Vector(tuple(s["axis"]))))
        base = len(V)
        V += list(shape @ R3.T + p)
        F += [tuple(base + q for q in f) for f in faces]
        FM += [s["kind"]] * len(faces)
    _set(Fx["shards"], V, F, fmat=FM)


def _place_marks(Fx, clock):
    V, F, C = [], [], []
    for run in Fx["marks_b"]:
        pts = [(t, p, s) for t, p, s in run if t <= clock]
        if len(pts) < 2:
            continue
        P = np.array([p for _, p, _ in pts])
        for i in range(len(P)):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            d[2] = 0.0
            n = np.array((-d[1], d[0], 0.0)) / (np.linalg.norm(d) + 1e-9)
            base = P[i].copy()
            base[2] = 0.004
            V += [base - n * 0.095, base + n * 0.095]
            a = 0.55 * pts[i][2]
            C += [(0.0, 0.0, 0.0, a), (0.0, 0.0, 0.0, a)]
        n0 = len(V) - 2 * len(P)
        F += [(n0 + 2 * i, n0 + 2 * i + 1, n0 + 2 * i + 3, n0 + 2 * i + 2) for i in range(len(P) - 1)]
    # (vertex colours on corners: one per face corner)
    me_c = []
    for f in F:
        me_c += [C[q] for q in f]
    _set(Fx["marks"], V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", me_c)})
