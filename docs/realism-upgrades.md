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
- Fasteners stay sharp by name; pass `no_blur=[...]` (or give the renderer a `no_blur(ctx, st)`) for any other part that must not
  smear.
- Override any setting: `dataclasses.replace(RP.FAST, rim_w=0, vignette=0.15)`; `wear_bump=True` for extreme macros.
- Run the clip check after `upgrade()` as now: it sees the bevelled meshes.

## From EP.70: the still check and the rule (owner, 2026-12-19)

"EP.70부터 첫 still check부터 바로 benchmarks/realism/ 모듈을 적용해 줘. (회전 스터드/볼트처럼 뭉개지면 안 되는 부품은 필요 시
no_blur 옵션 활용해 줘.)"

- `still_check.camera_picture()`: when the renderer's `build()` returned `ctx["realism"]`, the CAMERA panel is rendered with
  `look.render_frame()` (motion blur inside the shot, drift, focus and rim on the hero). The hero is the renderer's
  `hero(ctx, st)` if it has one, else the still check's subject group. Each key frame's row in still-check.json has `realism`
  (hero, f-number, what blurred, what was kept sharp); the report has `realism.on`.
- The gate: still_sheet's verdict has a `realism` row: SKIP for the episode folders that existed before the rule
  (`params.LEGACY_DIRS`), PASS for a renderer that built with the module, FAIL otherwise. tests/test_realism_upgrades.py also
  fails if a new episode folder's code never calls `benchmarks.realism`'s `upgrade(`.
- Kept sharp: every mesh named as a fastener (`Realism.sharp_names`: stud, bolt, nut, screw, rivet, lug, pin; whole words,
  plurals too, not "plug") and whatever the renderer's `no_blur(ctx, st)` returns. It uses Cycles' per-object motion blur
  switch, so a stud stays sharp even though its parent hub spins (dropping the stud's own keys did not: it inherits the hub's
  motion). EP.69 f900: the five studs and the axle nut sharp, the friction ring still blurred by its spin
  (`docs/evidence/realism-sharp-fasteners-ep69-f654-f900.jpg`).

A renderer for EP.70 adds, beside `place()`:

```python
def hero(ctx, st):          # optional: the part to focus on and light from behind
    return [o for o in ctx["groups"]["pump gear"] if not o.hide_render]

def no_blur(ctx, st):       # optional: parts that must not smear (fasteners are already kept sharp by name)
    return ctx["groups"].get("timing marks", [])
```

Two bugs found while wiring it in, both fixed in look.py:
- The bevel modifier went last in the stack. EP.69's tab section is cut by boolean modifiers, and a boolean passes the bevel
  weight attribute to the edges it makes **uninitialised**: weights of 1e22 on some runs, a bevel that filled the picture black
  (f565: everything black but the glowing tab). The bevel now goes first in the stack, before any boolean, array or solidify.
- A flat hero facing the camera has no depth along the view, so `auto_fstop` opened to f/1.8. The depth to keep sharp is now at
  least half the hero's largest size (`params.focus_depth`); a box with non-finite or absurd corners leaves the renderer's focus.

After the fixes, EP.69's 13 key frames through the still check: realism PASS, every CAMERA panel within a few grey levels of
the plain render's brightness, no clips; 4 x 3 renders of f456/f565/f792 with blur, drift, focus and rim switched off in
turn all came out right.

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

## 2026-12-20 품질 우선 티어

From EP.72 use `RL.upgrade(sc, cam, parts, R=RP.QUALITY, world="workshop")` from the first camera still.
Keep `FAST` as the API default for existing films. Build real fillets, seats and tread at model scale before shading.
Use `world="keep"` for a location with its own HDRI. It keeps that world's source strength and applies the camera ratio.
Aim both lights and focus with a nonempty `hero` every frame. Check for double lighting if the set has its own key.

| Setting | FAST | QUALITY |
|---|---|---|
| Cycles sample budget | renderer's choice | at least 32 for probes, 64 at 1080×1920 or larger, higher requests kept |
| Sampling | renderer's choice | adaptive minimum 16, noise threshold 0.005, OIDN with albedo and normal |
| Machined edges | 2 segments | 4 up to 600k polygons, same 0.6 mm convex bevel and 2% cap |
| Wear | detail 2, no bump | detail 4, 0.05 mm bump over existing normals |
| Workshop light / seen | 1.0 / 0.6 | 0.90 / 0.40, cool 75 W rim and warm broad 95 W key at 1 m |
| Hero focus / shutter | 1.6× / 180° | 1.85× / 135°, index marks and fasteners kept sharp |
| AgX Medium High Contrast | 0 EV | −0.15 EV, high quality bloom (2.0, 0.12, 0.40), 16% vignette |

Set the output dimensions in the renderer. Preserve small stills, inspect 540×960 or larger for detail, then verify
`delivery_size` at 9:16 and at least 1080×1920. Adaptive sampling can stop before its budget. In still-check.json
inspect `realism.tier`, `quality`, `below_quality`, the actual material and bevel counts and each frame's hero.
The settings report cannot verify sharpness. Compare the same frames, including a fast marker and a dark contact,
at phone size and 1:1. Log render seconds, inspect noise, glare and smear, then repeat contact and say_show checks.
For an unupgraded scene use `ab.py --tier QUALITY --world workshop` with the arguments above and run `sheet.py`.
For the look itself use the installed `hard-surface`, `materials`, `lighting` and `lookdev` skills as checklists
(docs/episode-production-guide.md step 7.10). The `realism` gate only requires `look.upgrade`: `quality: false` is
reported, not failed, until a Blender still has verified this tier, so read it by hand.
Avoid applying the material stack twice. The EP.69 numbers above describe FAST only. QUALITY needs Blender verification.
