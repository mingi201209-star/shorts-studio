# Shared detail assets for EP.81+ (`benchmarks/detail/`)

Written 2026-12-29. Parts, materials, garage props and the graphics card's rule that every episode has been drawing again for itself.
Nothing here changes an existing episode: no existing file was edited, and no existing renderer imports it.

## 1. Why the metal stays at "close, not there": the diagnosis

The level C reviews of EP.77, 78 and 79 end with most items at 근접 ("close") and few at 도달 ("there"): EP.77 4 / 8, EP.78 4 / 8,
EP.79 1 / 11 (there / close). The same things come back. Read in the code, these are the causes:

| # | what the review said | cause | where |
|---|---|---|---|
| 1 | "세로로 늘어진 얼룩만 있고 톱자국이 없어 회색 판 느낌" (EP.79 1st) | One recipe draws every milled, turned and sawn face: a noise stretched along the object's own x, y, z. On a face across the axis that gives smears that run straight over it. A lathe leaves rings round the axis; a saw leaves one even set of strokes. Neither can come out of it. | `turbo_set.py:121-129` `machined()`, `:49-53` `stretched()`; the sawn faces use it at `sync_set.py:196-212` |
| 2 | "곱슬 머리카락 같은 긁힘(f1101·1171)" (EP.79 1st) | The wear layer's scratches are the places where a noise crosses its middle (`abs(n - 0.5) < 0.012`). Such a contour line closes on itself, so it is a curl by nature, however far the noise is stretched. What the eye met in those frames was mostly row 9, though: held on one side, the same material with the same scratches shows none of it. | `realism/look.py:121-138` |
| 3 | the same curls on cut faces, which should be clean | `classify()` leaves out "section face", "cut face" and "cutaway", but the films call theirs "Sawn hub", "Sawn iron" ...: they count as metal and get scratches, oil and grime. | `realism/params.py:118-125`, names at `sync_set.py:196-212` |
| 4 | "보라 띠가 (살짝) 테이프 같음" (EP.79 2nd and 4th) | Three even ramps on a smooth field: every colour's edge is a ruled line of the same softness, one after the other, violet last and widest. Real films wander, because heat, oil and scale differ from place to place; and after violet come blue and pale grey, which are missing. | `sync_set.py:71-86` `temper()`, colours at `:68` (`turbo_set.py:178-186` `scorched()` does put a noise in) |
| 5 | "표면이 조금 매끈함" (EP.79 4th, castings) | One 2 K scan stretched over 16 cm plus one noise in the relief. No gas pits, no edge rubbed bright, no dirt in the corners: nothing that tells the eye how big the casting is, and nothing where a hand or a tool has been. | `turbo_set.py:107-118` `cast()` |
| 6 | (not in the quotes: found in the code) fasteners as plain prisms | `hexagon()` is six corners pushed along an axis: no chamfer to catch the light, no washer face, no dish, no thread. It is called 15 times for flywheel, clutch cover, housing and stand bolts. | `turbo_geom.py:94-97`; `torque_geom.py:266-274` |
| 7 | "상자·드럼이 민무늬(f801·995)", "배경 상자는 단순함" (EP.79 1st and 4th) | The chest, the cans, the crates and the cartons are boxes and lathed outlines; one paint recipe with noise-shaped chips anywhere on the face, not where things knock against each other. | `sync_set.py:274` `_box`, `:308-315` `_drum`, `:330-331` `_can`, `:334-447` `garage()`, `:159-165` `worn_paint()` |
| 8 | (cost, not a review) | Every episode winds its own springs and bearings, so a better one never reaches the next film: springs at `sync_geom.py:134, 562, 630`, `torque_geom.py:163`, `turbo_geom.py:352, 553`, `wheel_section.py:502`; bearings at `sync_geom.py:653-663`, `torque_geom.py:154`, `turbo_geom.py:200`; clamps at `cv_boot_geom.py:548`, `muffler_geom.py:420`. | those lines |
| 9 | the stains of row 1, and a good part of "렌더 인공감" (found by trying the package in EP.79's own scene) | Under a roughness of 0.274 Cycles takes a metal for a mirror: it hands the denoiser the colour and the normal of what is seen in it, not the metal's own (measured in 5.0.1: 0.273 the mirrored, 0.274 its own). `machined()` carries a face's roughness from 0.06 under to 0.10 over the number it is given, the tool lines and the wear layer add their own: a face made with 0.32 goes back and forth over that edge, and the denoiser turns it into stains and dashes, at 14 samples and still at the film's 64. | `turbo_set.py:127`, `realism/look.py:141-148`; most metals of `sync_set.py:196-210` are made with 0.20 to 0.40 |

**Row 9 can be mended in any renderer without a new material**: `look.steady(mt)` puts one node in front of the roughness (section 3).

Found on the way: `muffler_geom.lathe()` and `ring()` return bodies that are inside out, and `lathe()`'s end caps disagree with its
sides. The films never showed it, because `turbo_set.obj()` recalculates every normal. A mesh that is used without `obj()` (an export, a
boolean, a volume) would be wrong. Not changed here (existing file); `benchmarks/detail` builds its own rings and checks them.

## 2. What is in the package

| file | what it holds | needs Blender |
|---|---|---|
| `__init__.py` | one line | no |
| `params.py` | the numbers (materials, sizes, temper colours, face budgets) and the checks on meshes | no |
| `geom.py` | the parts, as closed solids in part millimetres: `(V, F)` | no |
| `look.py` | the materials, and `obj()`, which puts a part in the scene | yes |
| `props.py` | the garage: chest, bench, vice, drums, tyres, shelves, tools, jack, roller door, walls | meshes no, materials yes |
| `gpu_guard.py` | taking the graphics card, keeping it, refusing to run without it, and reading a renderer's source for the mistake | only inside its functions |
| `demo_still.py` | the before / after pictures of section 6 | yes |
| `in_film.py` | EP.79's own frames with the package's metals and garage in them: a look in a film's light, and the longest example of its use | yes |

### Parts (`geom.py`)

Each returns `(V, F)`: numpy points in millimetres and tuples of indices, faces outward, two faces on every edge. `axis="x" | "y" | "z"` turns the
part's own axis; `detail=` (1.0, 0.5, 0.25) thins the mesh for a part that stays small in the picture. Sizes are the usual metric ones,
rounded: illustrative, not one maker's part.

| function | what is drawn | faces at detail 1 / 0.5 / 0.25 | budget |
|---|---|---|---|
| `hex_bolt(d, length, thread="helix"\|"rings"\|"none", flange=)` | corner-cut head with its curved line, dish, washer face or flange, fillet, shank, thread, chamfered tip; `length=0`: the head alone (218 faces) | 2,530 / 1,310 / 984 | 3,600 |
| `socket_cap_screw(d, length, knurl=36)` | knurled round head, chamfer, hexagon socket with the drill's cone; head alone 553 | 2,901 / 1,735 / 997 | 4,200 |
| `hex_nut(d)` | chamfers, countersink, grooved bore | 724 / 392 / 294 | 2,600 |
| `washer(d=8, kind="flat"\|"spring", rise=)` | cut corners; a split ring whose ends stand apart | 448 / 224 / 160 | 700 |
| `snap_ring(d_shaft)` | a circlip: uneven width, two lugs with the pliers' holes | 762 / 442 / 362 | 900 |
| `coil_spring(d_wire, d_outer, turns, free_length, ends="ground"\|"closed"\|"open")` | dead end coils, ground flat; the same points at any length, so a film can press it | 2,354 / 590 / 506 | 4,200 |
| `ball_bearing(d_bore, d_outer, width, balls)` | chamfered rings with the race let in, balls, a riveted ribbon cage; `shield=True` | 6,080 / 2,752 / 2,368 | 9,000 |
| `roller_bearing(..., kind="cylindrical"\|"tapered")` | ribs, crowned rollers, a cage with windows | 3,456 / 1,752 / 1,200 | 7,000 |
| `braided_hose(path, d)` | a hose along any line with crimped collars, nuts and pipe ends | 3,862 / 1,492 / 982 | 6,500 |
| `hose_clamp(d_hose, w)` | band, slotted tail, pressed housing, worm with its slotted hexagon head | 1,772 / 1,030 / 894 | 3,200 |

`ball_bearing_parts`, `roller_bearing_parts`, `braided_hose_parts` and `hose_clamp_parts` give the same as a dictionary, one mesh for each
material. `circle(mesh, r, count)` sets out a bolt circle, each head turned by a throw of the dice. `plate()`, `terraces()` and `Skin` are the
tools for a part that is not here.

### Materials (`look.py`)

| builder | what it does | the old way |
|---|---|---|
| `cast_iron` | sand lumps and three finer sizes on them, gas pits, edges rubbed bright, dirt in the corners, a breath of rust | `turbo_set.cast` |
| `turned_steel(axis=)` | rings round the axis on faces, bores and cones alike, hairs along them, a highlight drawn out across them | `turbo_set.machined` |
| `plated_steel` | small things, pressed, rolled or forged, then zinc or black oxide: dull and bright in small clouds, dried oil, edges rubbed through; no axis | `machined`, `cast("Black steel")` |
| `tempered_steel(axis=, field=, span=, peak=)` | straw, bronze, violet, blue, pale grey, their edges carried about by two noises (`params.temper_colour`, `broken_heat`); heat by radius, along the axis, from the mesh or from the object's colour | `sync_set.temper` |
| `aged_brass`, `aged_bronze` | a brown film in stains with a darker rim, spots, tanned corners, edges rubbed bare | `sync_set.brass` |
| `sawn_steel(across=)`, `as_sawn(mt, facing=, level_mm=)` | one set of faint strokes, matt, a wide soft oil stain, nothing else; `as_sawn` puts it on a material that is there | `machined("Sawn ...")` |
| `braided_hose_material("steel"\|"nylon")` | over-and-under weave of several wires; reads the hose's own UV map (`hose()` does both) | `turbo_set.rubber` |
| `tool_chest_paint`, `oil_can_tin`, `tyre_rack` | paint chipped where things knock (edges), scratches, dust on top, rust, ghosts of peeled stickers (never a letter) | `sync_set.worn_paint` |
| `bench_wood`, `crate`, `cardboard`, `old_rubber`, `garage_wall` | boards with the year's lines and pores, flutes and tape, dusty rubber, two paints and runs | the same |

`params.PRESETS` has a row for each (`cast_iron`, `turned_steel`, `plated_steel`, `tempered_steel`, `aged_brass`, `aged_bronze`, `sawn_steel`, `braided_hose`,
`braided_nylon`, `tool_chest_paint`, `oil_can_tin`, `tyre_rack`, `bench_wood`, `crate`, `cardboard`, `old_rubber`, `garage_wall`); every field of a row is a
keyword of its builder: `cast_iron("Detail housing", rust=0.3)`. `apply(mt, kind, **kw)` makes an existing material over in place. No material
reads a scan or any other file, and none shines (`sync_set.emitters()` finds nothing among the package's, the garage's and the demo's 59).

## 3. In an EP.81 renderer

```python
import argparse

import bpy

from benchmarks.detail import geom as DG
from benchmarks.detail import gpu_guard as GG
from benchmarks.detail import look as DL
from benchmarks.detail import params as DP
from benchmarks.detail import props as DD
from benchmarks.realism import look as RL
from benchmarks.wheel_off import wheel_set as WS

K = DP.UNIT  # 2.5 mm of the scene to a part's millimetre, as the films draw


def build(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)  # (this forgets the card)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)  # (and this asks for the CPU)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    iron = DL.as_sawn(DL.cast_iron("Detail housing iron", unit=K), facing="x", level_mm=0.0, across="z", unit=K)
    parts = [
        DL.obj("Return spring", DG.coil_spring(3.0, 23.0, 7.0, 44.0, axis="x"), DL.plated_steel("Detail spring wire", unit=K, tone=(0.13, 0.13, 0.14)), unit=K, part="spring"),
        DL.obj("Cover bolts", DG.circle(DG.hex_bolt(8, 0, axis="x"), 42.0, 8), DL.plated_steel("Detail bolt steel", unit=K), unit=K, part="cover"),
        DL.obj("Housing", DG.washer(60.0, 90.0, 12.0, axis="x"), iron, unit=K, part="housing"),  # (the film's own mesh goes here)
    ]
    DD.build()  # the garage, where sync_set.build_yard(Mt) stood
    state = RL.upgrade(sc, cam, parts, world="keep")
    for mt in bpy.data.materials:  # after the wear layer: no metal back and forth over a mirror's edge, the film's own ones too
        DL.steady(mt)
    return dict(sc=sc, realism=state, cards=GG.guard_after_reset(sc))  # last: takes the card again


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--require-gpu", action="store_true")
    a = p.parse_args()
    ctx = build(a.samples)
    ctx["cards"] = GG.force_gpu(ctx["sc"])
    if a.require_gpu:
        GG.require_gpu(ctx["cards"])
    for f in range(3):
        RL.render_frame(ctx["realism"], lambda g: None, f, 60.0, path=f"/tmp/frame_{f:05d}.png")
```

`in_film.py` does the same to a whole film: `metals()` answers EP.79's table of materials key by key, `props.build()` its garage.

What to keep in mind:

- **Millimetres.** Meshes and marks are in part millimetres; `unit` says how many metres of object space one takes. The films draw 2.5 times as
  large (`UNIT = 0.0025`); a prop at its real size has `unit=params.MM`. A wrong `unit` makes the marks 2.5 times too fine or too coarse.
- **The axis.** `turned_steel`, `tempered_steel`, `aged_brass` and `aged_bronze` turn round an axis through the object's own origin. Leave a
  turned part's mesh on its axis and move the object, not the points. A mesh that holds many round things (a bolt circle) has no one axis, and
  a bolt was never on a lathe: `plated_steel` is for those.
- **A section.** Give the saw's cap mesh `sawn_steel()`, or let `as_sawn(mt, facing="x", level_mm=...)` find the flat faces that lie in the cut's
  plane. The marks need a cut that is in the mesh.
- **Wear and bevels.** `realism.upgrade()` may be handed everything as before. Each material carries `mt["realism_wear"] = "detail"`, which
  `wear_material()` takes for "done", and `obj()` leaves a bevel modifier that does nothing, which `bevel_all()` takes for "has one". So
  neither adds a second layer. (`upgrade()`'s wear report still lists the materials' names; nothing was added to them.)
- **A mirror's edge.** Never let a metal's roughness wander over 0.274 (section 1, row 9). `steady(mt)`, after `upgrade()`, holds every metal on
  the side it was made with: at 0.285 or more, or at 0.262 or less. The package's own materials do it as they come. Which side: a face with rings or
  strokes on the matt one, or the denoiser never sees them (and draw them in the colour and the relief more than in the roughness, which it is not
  shown either); a small bright thing (`plated_steel`, a ball, a roller) on the polished one, or it looks like white plastic.
- **Marks and distance.** A material reads the lens and the picture's size while it renders and lets a mark fade out between two and a half
  pixels and one (`params.DRAWN`; a scratch between two and 0.7). Nothing to set: a shot that goes closer gets its marks back. It takes the lens as fitted to the
  picture's width (`sensor_fit = "HORIZONTAL"`, as the films do). EP.79's close shots are 50 to 120 mm of the part wide: 0.05 to 0.11 mm a pixel.
- **neighbours=True** lets other objects make a corner dirty too (a washer on its casting). Only for things that stand still together.
- **The garage.** `props.garage_detail()` is `{key: (V, F)}` in metres, with the room, the places and the keys of `sync_set.garage()` (and some more);
  `garage_detail_materials()` has the materials; `props.build()` does both. `build(kit=props.tool_chest())` puts up one prop alone.
- **The report's hash.** A renderer that lists its sources (as `sources_sha()` does) has to add `../detail/params`, `../detail/geom`, `../detail/look`, `../detail/props` and
  `../detail/gpu_guard`.
- **Checks for a new part.** `params.solid_problems(V, F)`, `self_crossings`, `crossings_between(A, B)` and `floating(V, F)` say in words what is
  wrong; the last two are the owner's rules "nothing through anything" and "nothing in the air".

## 4. What it costs

Measured on this machine (2 threads, no graphics card), the same picture, lens, light and samples before and after:

| what | before | after | times |
|---|---|---|---|
| EP.79's f1101, f995, f801, 360 pixels wide, 16 samples | 59.5, 61.0, 36.2 s | 78.5, 83.1, 59.5 s | 1.3, 1.4, 1.6 |
| the bench of section 6, 540 x 600, 24 samples | 72.6 s, 19,051 faces | 157.9 s, 31,650 faces | 2.2 |
| the same, 6 samples for every pixel, no denoiser (processor time) | 17.9 s | 22.7 s | 1.3 |
| the garage alone, 540 x 400, 20 samples | 26.4 s, 73,274 faces | 66.0 s, 86,223 faces | 2.5 |

One material on one body, 160 x 120, 6 samples, processor time (a plain Principled: 0.24 s): `cast_iron` 2.85 s against 1.55 for `cast` with its
wear layer, `turned_steel` 2.34 and `plated_steel` 2.28 against 1.61 for `machined`, `tempered_steel` 2.56, `aged_brass` 2.60 against 1.71 for `brass`,
`tool_chest_paint` 2.21 against 0.48 for `worn_paint`, `sawn_steel` 0.81. So a sawn face costs half of what it did, and the rest half as much again or more.

- **Where it goes.** Into the short rays that look for edges and corners (four each at every point, `look.RAYS`), hardly into the faces. A picture with
  more on it also takes more samples before the renderer lets a pixel stop, which is why the bench takes 2.2 times as long and not 1.3.
- **Faces.** `params.POLY_BUDGET` holds every part to its budget (the table in section 2), and the whole garage to 90,000: it has 86,223. A part that stays
  small in the picture: `detail=0.5` or `0.25`.
- **Samples.** `realism.params.QUALITY` asks for 64 at 1080 x 1920 and may stop earlier (`sample_budget`, `noise_threshold`); nothing here changes
  that. The marks came out clean from 14 samples on, once no metal stood on a mirror's edge. Reckon with 1.3 to 1.6 times a film's rendering time, and
  try one frame on the card first: that was not measured on one.
- **`steady()`** costs nothing that could be measured (64.7, 59.4 and 35.3 s for the three frames of EP.79).

## 5. The graphics card

`read_factory_settings()` puts Cycles' preferences back to "no card", and `wheel_set.render_setup()` asks for the CPU. EP.74's film was traced on
a rented machine's CPU because of it, without a word. The rule, in `gpu_guard.py`:

1. `build()` ends with `guard_after_reset(sc)`: takes OptiX, else CUDA, and reads back that it stuck.
2. `main()` calls `force_gpu(sc)` again, whatever the profile, and keeps what it returns.
3. `--require-gpu` gives that to `require_gpu()`, before the first frame: no card, `SystemExit`.

`check_renderer_gpu_order(source)` reads a renderer's source and returns what breaks this, in words. In a test:
`assert check_renderer_gpu_order(Path(".../render_x_film.py").read_text()) == []`. EP.79's `render_sync_film.py` passes. Said about older ones, which were left as they
are: `render_torque_film.py`, `render_turbo_film.py`, `render_cv_boot_film.py` and `render_tanker_film.py` have no `--require-gpu`; the last two do not take the card
again in `main()`, and the tanker's not even at the end of `build()`.

## 6. Before and after

- `docs/evidence/detail-assets-in-ep79.jpg`: three frames the reviews of EP.79 named, at a third of the film's size: as the film drew them, the same
  with `steady()` alone, and with the package's metals and garage. Everything else is EP.79's own renderer, untouched.
- `docs/evidence/detail-assets-before-after.jpg`: one bench drawn twice, and six of its materials from close by. The pedestal, the shaft, the hot
  ring, the bush and the bar are the very same meshes in both; the lens, the light and the finish (`realism.upgrade`, `render_frame`) are the same too.
- `docs/evidence/detail-assets-parts-garage.jpg`: the garage, and six of the parts.

Seen by the one who made them, not by a reviewer.

- **Better, in EP.79's own frames.** f1101: the scratches like curly hair on the pressure plate are gone with `steady()` alone; with the package a saw's
  strokes are there instead. f995: the stains like the grain of wood on both sawn faces, the same. f801: rings and their sheen on the discs, and behind
  them labelled cans without a letter on them, cartons and tyres with grooves. The film's clip and contact checks found nothing in these three.
- **Steadier.** The same cut-outs of f995 and f1101 drawn twice with another seed for the noise and nothing else changed differ by 3.64 and 2.31 of 255
  as EP.79 is, by 2.21 and 1.17 with `steady()`, by 2.36 and 1.48 with the package (16 samples): what would boil in a clip is a third to a half less.
- **Better, on the bench.** Lumps, pits and rubbed edges on the casting; one set of strokes on its cut; rings on the shaft; blue after violet, with a ragged
  edge; stains with a rim on the brass; chamfer, dish, thread and socket on the fasteners; a weave on the hoses; a cage in each bearing.
- **Still weak.** From far off (3 pixels to a millimetre) turned steel goes plain and only its sheen is left. In low sun a casting's relief gets loud: 0.19 mm
  looked like crumpled foil on EP.79's fork, 0.13 is a middle way. The bar's black skin says little. A window or the rim lamp burns the hot ring and the
  bolts' heads out to white in some views, before and after alike. The rig's shapes in f801 are EP.79's own and as simple as they were.

```
blender -b --factory-startup -t 2 -P benchmarks/detail/demo_still.py -- --before --views all --samples 24 --out DIR      (and --after)
blender -b --factory-startup -t 2 -P benchmarks/detail/in_film.py -- --how before --out DIR      (and steady, after)
python -m benchmarks.detail.demo_still --sheets DIR docs/evidence
python -m benchmarks.detail.in_film --sheet DIR docs/evidence
```

## 7. What nobody has done yet

- **No film of its own.** It has run inside EP.79's renderer (its poses, light, clip and contact checks), never in an EP.81 one with its workflow.
- **No graphics card.** This machine has none. `force_gpu` was tested against made-up preferences only. How long the edge and corner rays
  (Ambient Occlusion nodes) take on a card has not been measured.
- **No whole 1080 x 1920 picture.** Cut-outs of EP.79's frames were looked at with the film's own pixels, at 14 and at 64 samples; a whole delivery
  frame was not.
- **No movement.** Nothing was rendered as a clip: whether a mark crawls or an edge flickers when a part turns is not known.
- **No level C review.** Whether an item goes from 근접 to 도달 is the reviewer's to say.
- `metals()` leaves out what EP.79's brass tells with its colour (the teeth's worn roofs, `sync_set.brass`): a film's own story goes on top.
- The dials, the oil film, the brass chips and the test rig that the reviews also name were not part of this round.

## 8. Where the sizes come from

- Cap screws, heads and keys: https://www.farnell.com/datasheets/11699.pdf, https://us.misumi-ec.com/blog/metric-socket-head-cap-screws-dimensions/
- Flange bolts: https://eshop-cz.boellhoff.com/out/media/pdf/DIN_6921_Stahl_8.8___en.pdf, https://www.westfieldfasteners.co.uk/BZP-8.8-ScrewBolt-HexHdFlgPln-M6.html
- Snap rings (the 30 mm row): https://westfieldfasteners.co.uk/Standards/Clip-CircExt.pdf
- Temper colours by temperature: https://navyaviation.tpub.com/14315/Table-6-2-Color-Chart-For-Various-Tempering-Temperatures-Of-Carbon-Steel-251.html,
  https://www.westyorkssteel.com/technical-information/steel-heat-treatment/tempering-temperatures/
- From memory, not looked up: the sockets' depths, the heights of hexagon heads and nuts, the washers, the snap rings' other rows. Good
  enough to look right; not to be quoted in a film.
