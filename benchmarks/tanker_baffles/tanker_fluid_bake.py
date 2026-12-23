"""EP.74. Bakes the fuel: Mantaflow liquid (FLIP) in Blender 5.0.1, once for the bare tank and once for the tank with perforated walls.

  blender -b --factory-startup -P benchmarks/tanker_baffles/tanker_fluid_bake.py -- --mode bare --res 220 --frames 170 --work DIR
  blender -b --factory-startup -P benchmarks/tanker_baffles/tanker_fluid_bake.py -- --mode baffled --res 220 --frames 170 --work DIR

The simulation runs in the truck's own frame. Braking is the pseudo-force the fuel feels there: the domain's gravity, keyed every
frame, leans forward by tanker_tank.decel(t). The barrel (less the sawn side) and the walls are collision effectors; the walls stand
two cells thick in the solver because a 7 mm plate would leak through a 5 cm grid, and are drawn at their real thickness.

What is committed is the solver's own surface, not its cache: every frame's liquid mesh is turned into a narrow-band signed distance
on a fixed grid (VOXEL), quantised to LEVELS steps and packed into fluid_cache/<mode>.npz. tanker_sim.fuel_mesh() draws from that, so
CI never bakes. --work holds the raw solver cache and can be deleted."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.tanker_baffles import tanker_tank as K  # noqa: E402

VOXEL = 0.045
BAND = 2.0  # voxels either side of the surface that are kept
LEVELS = 14  # quantisation steps over the whole band
OUT = Path(__file__).with_name("fluid_cache")

# At the default particle radius (1.0) the solver gained fuel once the wave broke: 63 % of the tank at rest, 78 % by frame 60, 98 % by frame 170.
RADIUS, BAND_CELLS, SKIN = 0.65, 3.0, 2.0
MAX_SHIFT = 1.0  # voxels: what is left of the gain or loss is taken out by moving the whole surface in or out, at most this far


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("bare", "baffled"), required=True)
    p.add_argument("--res", type=int, default=220)
    p.add_argument("--frames", type=int, default=100)
    p.add_argument("--radius", type=float, default=RADIUS)
    p.add_argument("--band", type=float, default=BAND_CELLS)
    p.add_argument("--skin", type=float, default=SKIN)
    p.add_argument("--steps", type=int, default=4)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--out", type=Path, default=OUT)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def grid():
    """(origin, shape) of the committed field: a voxel of margin round the kept part of the barrel."""
    lo = np.array([K.CUT_X, -K.LENGTH, -K.B]) - VOXEL
    hi = np.array([K.A, 0.0, K.B]) + VOXEL
    return lo, tuple(int(math.ceil(v)) + 1 for v in (hi - lo) / VOXEL)


def settle(phi, cell, walls):
    """The solver leaves about a cell of air against every solid. Carry the surface on into that gap from the nearest free voxel, so
    that the drawn fuel can be trimmed by the real shell and meets the real (thin) walls."""
    lo, shape = grid()
    x, y, z = (lo[i] + VOXEL * np.arange(shape[i]) for i in range(3))
    X, Z = np.meshgrid(x, z, indexing="ij")
    safe = (K.ellipse(X, Z) < -1.3 * cell) & (X > K.CUT_X + 1.1 * cell)
    P, Q = np.argwhere(~safe), np.argwhere(safe)
    near = Q[np.argmin(((P[:, None] - Q[None]) ** 2).sum(2), 1)]
    phi[P[:, 0], :, P[:, 1]] = phi[near[:, 0], :, near[:, 1]]
    ok = (y < -1.1 * cell) & (y > -K.LENGTH + 1.1 * cell)
    j = np.where(ok)[0]
    phi = phi[:, j[np.argmin(np.abs(np.arange(len(y))[:, None] - j[None]), 1)], :]
    plate = K.holes(X, Z) > -0.5 * cell
    for w in walls:
        gap = np.abs(y - w) < 2.1 * cell
        front, rear = np.where(y >= w + 2.1 * cell)[0][0], np.where(y <= w - 2.1 * cell)[0][-1]
        for q in np.where(gap)[0]:
            src = front if y[q] > w else rear
            phi[:, q, :] = np.where(plate, phi[:, src, :], phi[:, q, :])
    return phi


def volume_share(phi, tank) -> float:
    """The share of the tank that is wet; cells at the surface count in part."""
    return float(np.clip(0.5 - phi[tank], 0, 1).mean())


def keep_volume(phi, tank, share) -> tuple:
    """The field moved in or out as a whole until the tank holds as much as it did at rest."""
    lo, hi = -MAX_SHIFT, MAX_SHIFT
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if volume_share(phi + mid, tank) < share else (mid, hi)
    return phi + (lo + hi) / 2, (lo + hi) / 2


def main():
    import bpy
    import openvdb as vdb

    a = arguments()
    t_all = time.time()
    a.work.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = K.FPS
    sc.frame_start, sc.frame_end = 1, a.frames
    walls = K.WALL_YS if a.mode == "baffled" else ()
    cell = K.LENGTH / a.res

    def solid(name, V, F):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
        me.validate()
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    def box(lo, hi):
        V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        return V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    dom = solid("Domain", *box((K.CUT_X, -K.LENGTH, -K.B), (K.A, 0.0, K.B)))
    m = dom.modifiers.new("Fluid", "FLUID")
    m.fluid_type = "DOMAIN"
    s = m.domain_settings
    s.domain_type = "LIQUID"
    s.cache_directory = str(a.work / a.mode)
    s.cache_type = "ALL"
    s.cache_frame_start, s.cache_frame_end = 1, a.frames
    s.cache_data_format, s.cache_mesh_format = "UNI", "BOBJECT"
    s.resolution_max = a.res
    s.flip_ratio = 0.97
    s.particle_radius, s.particle_band_width = a.radius, a.band
    s.use_mesh, s.mesh_scale, s.mesh_particle_radius = True, 2, a.skin
    s.mesh_generator = "IMPROVED"
    s.use_adaptive_timesteps, s.cfl_condition, s.timesteps_min, s.timesteps_max = True, 4.0, 1, a.steps
    s.time_scale = 1.0
    sc.use_gravity = False
    for f in range(1, a.frames + 1):
        s.gravity = (0.0, float(K.decel((f - 1) / K.FPS)), -K.G0)
        s.keyframe_insert("gravity", frame=f)

    def effector(o, distance=0.0):
        q = o.modifiers.new("Fluid", "FLUID")
        q.fluid_type = "EFFECTOR"
        q.effector_settings.effector_type = "COLLISION"
        q.effector_settings.surface_distance = distance

    # the barrel: what is left of the domain's box above and below the ellipse
    e = 0.25
    xs = np.linspace(K.CUT_X, K.A, 49)
    arc = K.B * np.sqrt(np.clip(1 - (xs / K.A) ** 2, 0, 1))
    for name, sign in (("Barrel top", 1), ("Barrel bottom", -1)):
        n = len(xs)
        px = np.concatenate([[xs[0] - e], xs, [xs[-1] + e]])
        pz = np.concatenate([[arc[0]], arc, [0.0]])
        n = len(px)
        V, F = [], []
        for y in (-K.LENGTH - e, e):
            V += [(x, y, sign * z) for x, z in zip(px, pz)] + [(x, y, sign * (K.B + e)) for x in px]
        k = 2 * n
        for i in range(n - 1):
            F += [(i, i + 1, i + 1 + k, i + k), (n + i + 1, n + i, n + i + k, n + i + 1 + k), (i + 1, i, n + i, n + i + 1), (k + i, k + i + 1, k + n + i + 1, k + n + i)]
        F += [(0, k, k + n, n), (n - 1, 2 * n - 1, k + 2 * n - 1, k + n - 1)]
        o = solid(name, V, F)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        effector(o)
    for k, y in enumerate(walls):
        P2, F = K.sheet(lambda x, z: -K.holes(x, z), 0.03, (K.CUT_X - 0.1, -K.B - 0.05), (K.A + 0.1, K.B + 0.05))
        effector(solid(f"Wall {k + 1}", *K.slab(P2, F, y - cell, y + cell)))

    z0 = K.level_z(K.FILL)
    pool = solid("Fuel", *box((K.CUT_X, -K.LENGTH, -K.B), (K.A, 0.0, z0)))
    q = pool.modifiers.new("Fluid", "FLUID")
    q.fluid_type = "FLOW"
    q.flow_settings.flow_type, q.flow_settings.flow_behavior = "LIQUID", "GEOMETRY"

    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)
    t0 = time.time()
    print("BAKE start", a.mode, a.res, a.frames, flush=True)
    bpy.ops.fluid.bake_all()
    baked = time.time() - t0
    print(f"BAKE done {baked:.1f} s, {baked / a.frames:.2f} s a frame", flush=True)

    lo, shape = grid()
    T = vdb.createLinearTransform(VOXEL)
    pages, com, raw, shifts = [], [], [], []
    X, Y, Z = np.meshgrid(*(lo[i] + VOXEL * np.arange(shape[i]) for i in range(3)), indexing="ij")
    tank = K.container(X, Y, Z) < 0
    for f in range(1, a.frames + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        me = dom.evaluated_get(dg).to_mesh()
        V = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3)
        me.calc_loop_triangles()
        F = np.empty(3 * len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get("vertices", F)
        F = F.reshape(-1, 3)
        if len(V) <= 8:
            raise SystemExit(f"frame {f}: no liquid mesh ({len(V)} vertices)")
        g = vdb.FloatGrid.createLevelSetFromPolygons((V - lo).astype(np.float64), triangles=F.astype(np.uint32), transform=T, halfWidth=3.0)
        phi = np.full(shape, 3.0 * VOXEL, np.float32)
        g.copyToArray(phi)
        phi = settle(phi / VOXEL, cell, walls)
        raw.append(volume_share(phi, tank))
        phi, d = keep_volume(phi, tank, raw[0])
        shifts.append(d)
        wet = (phi < 0) & tank  # (its middle, and its share of the tank, for the gates)
        c = np.argwhere(wet).mean(0) * VOXEL + lo
        com.append([float(v) for v in c] + [float(wet.sum() / tank.sum())])
        pages.append(np.round((np.clip(phi, -BAND, BAND) + BAND) / (2 * BAND) * LEVELS).astype(np.uint8))
        dom.evaluated_get(dg).to_mesh_clear()
    Q = np.stack(pages)
    D = Q.copy()  # each frame as its difference from the last: what stands still packs to nothing
    D[1:] -= Q[:-1]
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"{a.mode}.npz"
    np.savez_compressed(path, field=D, origin=lo, voxel=VOXEL, band=BAND, levels=LEVELS, com=np.array(com, np.float32), fps=K.FPS)
    note = {"mode": a.mode, "volume_share_raw": [round(min(raw), 3), round(max(raw), 3)], "volume_share_at_rest": round(raw[0], 3), "volume_shift_voxels": [round(min(shifts), 2), round(max(shifts), 2)],
            "particle_radius": a.radius, "solver": "Mantaflow FLIP, Blender " + bpy.app.version_string, "resolution_max": a.res, "solver_grid": [round(v / cell) for v in (K.A - K.CUT_X, K.LENGTH, 2 * K.B)], "cell_m": round(cell, 4),
            "mesh_scale": 2, "frames": a.frames, "fps": K.FPS, "bake_seconds": round(baked, 1), "seconds_a_frame": round(baked / a.frames, 2), "total_seconds": round(time.time() - t_all, 1),
            "field_voxel_m": VOXEL, "field_shape": list(shape), "field_bits": round(math.log2(LEVELS + 1), 1), "file_bytes": path.stat().st_size, "fill": K.FILL}
    path.with_suffix(".json").write_text(json.dumps(note, indent=1) + "\n")
    print("BAKE", json.dumps(note), flush=True)


if __name__ == "__main__":
    main()
