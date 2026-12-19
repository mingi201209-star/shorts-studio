# Realism upgrades for EP.70+ (`benchmarks/realism/`)

Written 2026-12-19. Shared code for the renderers from EP.70 on. Nothing here changes EP.69 or any earlier episode: no
existing renderer imports it, and the before/after below only *reads* EP.69's renderer.

## What there was already

The look was spread over episode folders: `lf02_moon/common.py` (scene setup: Cycles CPU, AgX), `reentry_shield/film_dress.py`
(bloom grade), `brake_vanes/vane_set.py` (the pinned Poly Haven `autoshop_01` workshop HDRI), `doorhandle/door_real.py`
(micro-wear on a few hand-built materials) and each renderer's own `_dof`. EP.69 already had AgX "Medium High Contrast", bloom,
the workshop HDRI and an f-number from the camera distance. What was missing:

- **no motion blur at all**: renderers pose the scene in Python each frame (no keyframes), so Cycles sees nothing moving;
- no bevels: every machined edge was a razor edge with no highlight;
- wear only where a material was hand-made for it;
- the HDRI lit the parts and filled the background at the same strength;
- no vignette, no camera life between keyframed moves.

## The module

| file | what |
|---|---|
| `benchmarks/realism/params.py` | `Realism` settings (`FAST` = tested defaults, `.off()` = before) and the pure maths: material kinds, convex-edge rule, bevel width, rim lamp pose, `auto_fstop`, the organic drift, blur neighbours, vignette curve. No Blender import: `tests/test_realism_upgrades.py`. |
| `benchmarks/realism/look.py` | applies it in Blender 5.0.1: `upgrade()` once after `build()`, `render_frame()` per frame. |
| `benchmarks/realism/ab.py` | before/after on any renderer with the still check's interface (`build`, `place`, `tl`). |
| `benchmarks/realism/sheet.py` | the side-by-side sheet (plain Python + Pillow). |

The four upgrades:

1. **Surface and geometry.** A 0.6 mm bevel (2 segments, capped at 2 % of the part's smallest size) on *convex* edges sharper than
   35 degrees only, so a bevel only removes material: it cannot make two parts touch. Procedural wear on every Principled material,
   by kind (metal / paint / rubber; glass, lamps, hot parts, cut faces and graphics are left alone): roughness variation, oil/grime
   blotches (dust on rubber), fine scratches in patches on metal and paint. All in object coordinates, so the wear rides with the part.
   Any existing roughness/colour/normal link is kept and modulated, not replaced.
2. **Light.** `world="workshop"` puts in the pinned `autoshop_01` HDRI; `world="keep"` keeps the episode's own world. Either way
   the camera sees the background at 0.6x of what lights the parts (Light Path "Is Camera Ray"), so parts separate from it,
   and the per-frame strength the renderer sets still works. A disk rim lamp behind the hero, opposite the camera, re-aimed every
   frame, invisible to the camera.
3. **Camera.** Depth of field on the hero's box: focus on its centre, f-number so that 1.6x the hero's depth is sharp
   (`auto_fstop`, clamped f/1.8-f/22). Motion blur (180 degree shutter): `MotionBlur` poses the scene at f-1 and f+1 (never across a
   cut), keys every transform that changed linearly around the current frame, renders, removes the keys. An organic drift
   (0.18 degree peak, under 1 degree/s, a pure function of time, so shards agree).
4. **Compositor.** AgX + look, OIDN with albedo/normal, Glare (Bloom) at threshold 1.6 (speculars only), a 22 % vignette from
   `Image Coordinates` (math only, no blur pass).

## Using it in an EP.70+ renderer

```python
from benchmarks.realism import look as RL, params as RP

def build(...):
    ...                                                   # the sets, as now
    ctx["realism"] = RL.upgrade(sc, cam, parts=ctx["all"], R=RP.FAST, world="keep")
    return ctx

# main(), instead of place() + bpy.ops.render.render():
rec = RL.render_frame(ctx["realism"], pose_at=lambda g: place(ctx, tl.frame_state(g, segs)), f=f, fps=tl.FPS,
                      segment_of=lambda g: tl.frame_state(g, segs)["segment"], hero=hero_objs, path=png,
                      last=tl.frame_count() - 1, no_blur=[])
info = rec["place"]                                        # what place() returned for frame f
```

Notes for the renderer author:
- `place()` runs three times per frame with motion blur on (f-1, f+1, f). It must be a pure function of the frame (it is, in every
  renderer since EP.63). Expensive telemetry inside place() costs 3x: EP.69 frame 147 spent 6 s there.
- Deforming meshes (vertices moved in place) and lens changes do not blur; transforms do.
- Pass `no_blur=[...]` for a hero detail on a fast-spinning part (EP.69's gouge on the disc, f900, smears with the disc).
- Override any setting: `dataclasses.replace(RP.FAST, rim_w=0, vignette=0.15)`; `wear_bump=True` for extreme macros.
- Run the clip check after `upgrade()` as now: it sees the bevelled meshes.

## Before / after on EP.69's scene (local, 2026-12-19)

```bash
blender -b --factory-startup -t 4 -P benchmarks/realism/ab.py -- --renderer benchmarks/brake_squeal/render_squeal_film.py \
        --out DIR --frames 0,147,201,260,318,456,565,654,792,900 --size 540x960 --samples 16
python3 -m benchmarks.realism.sheet DIR
```

Blender 5.0.1, Cycles CPU, 4 threads, 540x960, 16 samples + OIDN, world "keep". Sheet:
`docs/evidence/realism-upgrades-ep69-ab-540x960.jpg` (left before, right after); numbers: `docs/evidence/realism-upgrades-ep69-ab.json`.

- **Render time: +23 %** (render only, 120.7 s -> 148.0 s over 10 frames; +30 % wall time with the two extra place() calls).
- **Clipping: no new overlaps** on any of the 10 key frames (EP.69's own clip checks before and after; 87 objects, 16,420 edges
  bevelled).
- Where the time went (4-6 frames, one thing switched off at a time; single runs, so +-5 % noise): the first wear (8-octave
  noise plus a bump) cost +27 %; 2 octaves saved about 11 points, and the bump, which changed the picture by only 0.15-0.5 of 255
  grey levels, another 10, so it is off by default (`wear_bump`). Motion blur about +9 %, bevels about +5 %, the rim lamp no
  measurable cost.
- What shows: rounded highlights along the section's machined edges (f201, f792), the wheel and disc blurred in their spin (f654,
  f900), the background behind the parts darker and calmer, corners darkened, the bench's foreground softer (f260).

Honest limits:
- Judged on stills at 540x960 by one look. Nobody has watched it in motion or at 1080x1920; the drift and the blur only matter in motion.
- The wear is subtle at phone size by design; at 270x480 most of it is below a pixel.
- EP.69's world already lit with the workshop HDRI, so the world change there is only the background separation.
- At macro distances `auto_fstop` hits f/22 (physics: a 0.2 m focus has little depth of field), so the hero stays sharp but the blur
  of the background is modest.
- Not run in CI yet; the first EP.70 preview is the real test of the time budget on a free runner.
