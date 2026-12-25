# EP.74 · Why Tanker Trucks Have Hidden Walls Inside 🚛

Branch `ep74-tanker-baffles` from `ep73-cv-boot` at `12e2d562`.
Look: EP.66's daylight and worn metal, now lit by a real sky and surfaced with scanned maps. Package and gates: EP.73.

**First frame:** a tractor and its tanker with locked wheels, the near side of the tank sawn off. A wave of amber fuel stands against the front wall, up to the roof.
"This loaded tanker brakes hard, and still lurches forward." The last shot is the same stop, ending one frame before that picture.

[Script](../../examples/episodes/ep74-audio/plan.json) · [Sources](../../examples/episodes/ep74-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The truck brakes, and something in it does not. | The skidding rig, the wave on the front wall from frame 0; close on the hit as the word lands. |
| B1–B3 | Nothing in the tank slows the fuel. | A bare bore, the fuel still level; the wave gathers over the whole length and covers the front wall. |
| C1–C3 | What such a wave can do: shove, or tip. | The standing truck slides over an icy stop line with its wheels still; the closed rig goes over on its right-hand tyres. |
| D1–D4 | Why not fill it up? Warm fuel needs room, and the room lets it move. | The level rises, swells to the roof, then the empty space is ringed; the wave runs through it. |
| E1–G1 | The answer: walls with big holes. | Five welded plates; their rolled openings; fuel pushing through; short pulses, one a bay; the last fuel leaving by the low opening. |
| H1–H7 | But some walls have no holes. | The solid plate between two perforated ones; its name; the hatches; petrol and diesel either side of one plate. |
| I1–I2 | Payoff: the name of the wall with holes. | The dry perforated plate, then closer on the word. |
| I3–I5 | It tames the big one. Take it out, and… | Short pulses; the whole truck stops flatter; the walls are gone and the opening's wave comes back. |

Cards: SLOSH, BULKHEAD, BAFFLE. One ring, round the empty space in D3. Nothing else is written on screen.

## Decisions

- **Light.** One Poly Haven sky (4K EXR) is the world: it lights the set, it is what the metal reflects, and the lens sees its clouds. Its own sun (48° up, unclipped in the file) is the only sun, turned to stand over the
  driver's side and a little ahead, so it rakes the cab and looks into the open tank. `RL.upgrade` keeps this world (`world="keep"`) and shows it to the lens at 0.62 of its light. Wall close-ups get a small sky-coloured fill of 4 to 9 W.
- **Materials.** Every large surface reads a scan through image nodes, box-mapped in the part's own space: colour, normal and roughness. Aluminium is brushed round the barrel, with road film on the belly and fuel runs under the hatches.
  Sun-dulled oxide red cab, chassis paint chipped to rust, chalky galvanised rail, dusty rubber. AgX. No lamp is lit and no material emits light, except the haze that fades far hills, fields and trees.
- **The cutaway.** The near side of the tank is sawn off 40 cm left of its middle, all along. The saw cut shows as a bright edge. The fuel ends at the cut as if at a clear pane; the simulation has a wall there too.
- **The fuel is simulated, not drawn.** See the next section. It is shaded as a clear body (IOR 1.43) that absorbs light along the real path through it: straw at a crest, amber through the full width, the plate and the walls visible behind. Four things are set by hand, not traced: sunlight passes the skin for shadow rays, a second sun along the direction the fuel bends it to lights the tank's insides only, a moving net of light lies on the plate behind, and a thin line marks where the surface meets the cut. Real petrol is much paler; the amber is for reading it on a phone.
- **The film's truck.** A 9,421 US gallon trailer 62 % full, stopping at 5 m/s². The close wave shots run in slow motion (their fuel at 15 to 38 % of real speed); the opening and the last shots start and end at full speed.
- **The names come late.** "Bulkhead" at 75 %, "baffle" at 90 % of the film. The hook says neither.
- **Loop and pace.** 29 shots in 53.1 s (32.8 a minute, 1.0 to 2.9 s each). The last frame is one baked frame before frame 0: same lens on the truck, same skid, and the hit's boom rings across the seam.
- **The empty space is drawn bigger than the law's.** The rule is 1 %; D3 leaves 10 % so it can be seen from the side, and the line gives no number.
- **Not claimed.** That every tanker has baffles or that none has, that baffles stop sideways slosh, how many rollovers slosh causes, or that a leak stays in one compartment.

## The fuel bakes

`benchmarks/tanker_baffles/tanker_fluid_bake.py` runs Blender 5.0.1's Mantaflow FLIP solver in the truck's frame: the tank stands still and gravity leans forward as the brakes go on.

    blender -b --factory-startup -P benchmarks/tanker_baffles/tanker_fluid_bake.py -- --mode bare --work /tmp/fluid
    blender -b --factory-startup -P benchmarks/tanker_baffles/tanker_fluid_bake.py -- --mode baffled --work /tmp/fluid

| Bake | Resolution | Frames | Solver | With export | Fuel volume before correction (share of the tank) | Correction, voxels | Cache |
|---|---|---|---|---|---|---|---|
| bare | 220 (32 × 220 × 34 cells of 5 cm) | 100 | 11.4 min (6.85 s a frame) | 15.4 min | 0.614–0.669 (at rest 0.628) | -0.64 to 0.4 | 2.71 MB |
| with five walls | 220 (32 × 220 × 34 cells of 5 cm) | 100 | 10.4 min (6.25 s a frame) | 13.7 min | 0.622–0.652 (at rest 0.628) | -0.17 to 0.4 | 1.97 MB |

Measured on the working server: 2 virtual CPUs, 3.8 GB of memory. The solver ran on both, sharing them with other work, so a quiet machine is faster.

- The cache keeps the solver's surface as a signed distance on a 4.5 cm grid, 15 levels (3.9 bits), each frame as the difference from the last. The renderer builds a smooth mesh from it. CI never bakes.
- A first pair of bakes (170 frames, default particle radius) was thrown away: the fuel grew from 63 % of the tank to 98 %. A smaller particle radius (0.65) cured most of it. What is left is taken out in every
  frame by moving the whole surface in or out by less than a voxel, so the drawn volume stays the same.
- The solver's cell is 5 cm, so spray and thin sheets are coarser than real fuel, and the holes' rolled lips are not in the simulation. Air is not simulated.
- D1–D3, G1, H6 and H7 show fuel standing still or rising and falling evenly; those surfaces are flat by construction, not simulated.

## Assets

All from [Poly Haven](https://polyhaven.com/license): "Our assets are all licensed as CC0". Fetched and checked by `tanker_assets.fetch()`, 160.5 MB in all, never committed. URLs: `tanker_assets.url(name)`.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `asphalt_02_diff_2k.jpg` | highway surface | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | highway surface | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | highway surface | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `worn_asphalt_diff_2k.jpg` | older patches of the highway | `8313d3f8d25515d6ef0be59d461cdeb0feb484694eae385711ecf688c0afa4de` |
| `gravel_floor_02_diff_2k.jpg` | shoulder | `27c8953655dd2f289106106bb2c2c4845f77152bf1621b3d7091bd43b5083ffc` |
| `gravel_floor_02_nor_gl_2k.jpg` | shoulder | `90f2f22016142f5ad725f8fc5540d8c9ad347db233b7540e2ab33f25ba9298e4` |
| `gravel_floor_02_rough_2k.jpg` | shoulder | `76f84ef27c72cffb1b1906c6a5b06cb06db664d2d6cb6c0ba2ee996c04e2607d` |
| `withered_grass_diff_2k.jpg` | dry verge | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `withered_grass_nor_gl_2k.jpg` | dry verge | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `sparse_grass_diff_2k.jpg` | green verge | `3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac` |
| `sparse_grass_nor_gl_2k.jpg` | green verge | `5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b` |
| `metal_plate_diff_2k.jpg` | tread plate: walkway, fenders, steps | `864c9a653acd1f5034c9bbe7f955b18cc9687a81bbdfa805e7a2319939676910` |
| `metal_plate_nor_gl_2k.jpg` | tread plate: walkway, fenders, steps | `146f8c00874a584bcc4a184643e72f160da2a7568d469198e02b26c9ff93cf43` |
| `metal_plate_rough_2k.jpg` | tread plate: walkway, fenders, steps | `3cdc139df4ec5b304dd986278c1fb026c67c42e6623f0ee5caa7f373d51c7bef` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears and gloss of the brushed aluminium | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears and gloss of the brushed aluminium | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_02_diff_2k.jpg` | galvanised rail and posts | `4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a` |
| `rusty_metal_02_nor_gl_2k.jpg` | galvanised rail and posts | `a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce` |
| `rusty_metal_02_rough_2k.jpg` | galvanised rail and posts | `1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a` |
| `rusty_metal_04_diff_2k.jpg` | chassis paint worn to rust | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | chassis paint worn to rust | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | cast iron, chassis chips | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | cast iron, chassis chips | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | cast iron, chassis chips | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |
| `rubber_tiles_diff_2k.jpg` | tyres, mud flaps | `a14ed9c9b8235a71ce2d7d0d5d0d949a07b8e895d2b78cb3589a6c755bd95215` |
| `rubber_tiles_nor_gl_2k.jpg` | tyres, mud flaps | `27b1e34b797cf4f8ccbfa8fba1736b0ec6d9e0e14522c095b68fe16d483f2aa5` |
| `rubber_tiles_rough_2k.jpg` | tyres, mud flaps | `5679ff2440d15093bd60df56460199f3b31cdee14bb7bf1983be3af8b8fa60c2` |

## Sound

Made in `tanker_sfx.py`, nothing downloaded. Hits sit on the frame their event flips. Under speech the scene drops 8 dB and a hit 16 dB; a hit in the middle of a word is 5 dB lower still. The mix aims at −15 LUFS with a −2 dB ceiling, and `audio_mix` and `voice_over_words` judge it.

| Shot | Heard |
|---|---|
| A1-lurch | air brake, locked tyres scrubbing, the wave leaning on and its boom on the word |
| A2-hit | the boom as the truck is thrown forward, spray |
| B1-empty | air brake as the pedal goes down |
| B2-wave | a long slosh gathering |
| B3-slam | boom and the shell's groan |
| C1-ice | a thud passed on to the truck, no tyre noise: it stands |
| C2-cross | rubber sliding on ice, wind |
| C3-tip | a groan from the springs, tyres |
| D1-fill | fuel running in |
| D2-warm | a low creak as it fills the last inches |
| D4-room | slosh, then the boom |
| E1-walls | plates set down, one a wall |
| F1-squeeze | wet slosh through the holes |
| F2-pulses | short soft slaps, one a bay |
| G1-drain | a gurgle as the level passes the low opening |
| H2-solid | one dull plate |
| H5-hatch | the hatch's latch |
| I1-wall | a plate |
| I2-baffle | the name's sting, one plate |
| I3-slosh | short soft slaps |
| I4-tame | engine brake and a clean stop's hiss |
| I5-loop | the wave coming back, its swell running on over frame 0 |

Under them: tyres and wind that follow the truck's speed, a low diesel in the rolling shots, and the usual beat. Nobody has listened to it yet.

## The final render

Two ways to render the 1080×1920 film; `delivery.py` accepts both (`"samples"` 64 or more).

| | Standard (no flag) | Light (`--film-light --samples 64`) |
|---|---|---|
| Samples a pixel | 256, noise threshold 0.005 (nearly every pixel takes them all) | 64 at most, 16 at least, noise threshold 0.03 (about 49 on average) |
| Bounces, lens, motion blur, light, grade, denoiser | as built | the same |
| Path tracing on | whatever the caller leaves set after `build()` | the machine's graphics card, switched on by the flag itself; `device` and `cards` are in every frame's record |

**Measured on the rented RTX 4090** (2 frames, 2026-12): the standard film took 194 and 200 s a frame, 69 hours, $29.93. That is eight times this plan's first estimate and only about 30 times this 2-CPU server. A likely cause, not proven: `build()` starts from
Blender's factory settings, which forget a card switched on before it (tested), and the shared setup then asks for the CPU; so the paths may have been traced on the host's CPU, with only the denoiser on the card.

**Expected for the light film** at $0.4322 an hour: 6–11 s a frame, 2–4 hours, **$0.9–1.7** if the card really traces the paths (an estimate from published card scores). If those two frames did run on the card, it is about 40 s a frame and $6 (the light frames took 0.20 of the standard's time on this CPU), and the flag alone does not reach $2.

**Seen side by side** at 540×960 (frames 1033 and 923, denoised on the CPU): the fuel, its line, the walls and the plate look the same; the road loses about 5 % of its finest grain. Stills do not show flicker, which is the remaining risk, on the road and the bare plate.

Render frames 1033 and 923 on the rented machine first and read `render_seconds` and `device`; over 15 s a frame, stop. A request file has no key for the
flag, so the CI film workflow still renders the standard way. No light film has been rendered yet.

## Review log

- 2026-12-23, before any CI render: every shot looked at locally as 162×288 stills with 8 samples, a few larger. Corrected from them: the sun stood on the wrong side, the ground beyond the shoulder was black (its faces looked down), the cab hid the wall shots,
  a hatch sat on top of a wall, the bumper cut into the front wheels, the springs left the frame under braking, and the solid wall and the empty space were too faint to read.
- The cut is timed from the plan's estimate until Andrew's capture is in. Then run `python -m benchmarks.tanker_baffles.build_audio`, refresh the still-check frames and check the cues again.
- Not done: nobody has watched it move or listened to it.
- 2026-12-23, recording in: 52.705 s, 1,265 frames, 29 shots, 33.0 cuts a minute (these replace the estimated 53.1 s and 1,274 frames above). The pace gate's floor went from 53.0 to 52.5 s for it; the script is unchanged. This voice is interim: the final one is recorded later and must pass the same gates. The still-check request still lists the estimate's frames, so `test_the_still_check_asks_for_this_cut` fails until they are refreshed.
- 2026-12-23, after the owner saw the 29 review stills (fuel too opaque, frame 0 cropped, cab too plain): the fuel is now a clear absorbing body; the opening camera is pulled back and leaned 11 degrees so the whole tractor and the wave share frame 0 (the last shot uses the same camera); the cab has recessed tinted glass in raised rubber with a lined cabin, seats, dash and wheel behind it, real shut lines, handles, hinges, wipers and unlit roof markers. The upper mirror arms used to end in the air ahead of the windscreen; they are now on the doors. D2 is framed higher, clear of the captions. The bakes, script, recording, cuts and still-check frames are unchanged.
- 2026-12-24, after the first 0.5× silent review was rejected (eight fixes): the marker lamps sit on the guard bar (no 0.5 mm gap); the opening keeps the wave's front in the picture to frame 56 (its own clock eases into slow motion after the loop's seam while the truck skids on
  at full speed), the lens leans 3.5 degrees instead of 11, the tractor nods 1.7 degrees about its fifth wheel over the trailer, and locked tyres leave darker marks and a thin smoke; the empty space over the fuel is bare metal (the polished plate had been mirroring the lit
  fuel); the cab has sharper edges, lamps with bowls and bulbs, a panel behind the bumper and sun visors; the walls have pressed collars and a light of their own; the trees are EP.74's own; motion blur runs on past every cut and over the loop's seam. Also the ring is an
  ellipse on the empty strip, the ice slide starts ten frames earlier and H5 shows two hatches. Not done: the walls being taken out in I5 (seen edge-on from that lens, and they would hang free of the tank). Nobody has watched it at speed or listened to it.
- 2026-12-24, after the second 0.5× silent review was rejected (five fixes): the fuel's light now dies with its depth instead of stopping at a hard edge, the bright net on the plate behind is almost gone, and the pane of the cut mirrors the clouds;
  the line where the surface meets the pane is drawn wider than a baked cell, so it has no teeth; F2 plays two dying pulses of the walled tank's first rise at a bay's own period (at most 3.8 % of the front six metres' roof is touched, the gate allows 5 %);
  the opening's fuel leans at frame 0, strikes the front head on "brakes", never runs slower than a fifth of its speed and goes on over the cut into A2, where it has half of the front roof inside "lurches"; the opening's lens is closer.
  Also one compartment holds fuel behind the solid wall in H1-H4. Not done: the walls being taken out in I5 (any wall on its way out would hang free of the tank). Nobody has watched it at speed or listened to it.
- 2026-12-24, after the third 0.5× silent review was rejected (five fixes): the fuel is a clear straw petrol and a browner diesel (about half the absorption, a third of the haze, no net on the plate), and the pane of the cut mirrors nothing any more, clouds included;
  the bubble that the baked wave shuts in under the roof is filled when the mesh is read (the bakes are unchanged); I4's fuel runs at 0.6 of its bake, so it climbs the front head and stays off the roof, and the gate now measures both; B2 and B3 run slower, so the cut between them goes 4 baked frames back instead of 24.
  Also F1's fuel is slowed (its cut into F2 goes 10 frames back instead of 28), A2, D2 and D3 are framed nearer the front head, and an open task in a table blocks the film whatever follows the word. Clear fuel also showed what opaque fuel had hidden, corrected with it: the heads were sawn toward the axis instead of along the barrel's plane, the brake hoses' feet came 3 mm through the front head, and a dotted line ran along every wall behind the fuel. Not done: D2's warmth is still only the vanishing strip, and the walls in I5 still go by a cut. Nobody has watched it at speed or listened to it.
- 2026-12-25, after the fourth silent review was rejected (seven fixes): the second sun leaves no glint on the plate behind the fuel (it had read as a sheet of brass) and that plate is a paler backing; the pane of the cut is flat and sharp to its very edge (its last cell used to slant back,
  a square band beside every wall); D2 stands close under the front hatch, and its surface climbs 11 cm up the pane from D1's level without leaving it (at the proposed 0.992 it would leave: the pane's top edge stands at 0.9918); I3's fuel stops before its crest can shut air in, and the gate measures that air on every frame;
  B2 is two thirds up the head on "wave", B3 goes on from there, and the gate compares its roof with I3's; A2 looks at the front head, its torn crest out of the picture, while the truck is thrown 20 cm forward under the lens on "lurches"; D4 ends before its crest tears.
  Also C1's crest stays whole and F2 opens on a pulse's top. Not done: the walls being taken out in I5, and D2's warmth has no cue but the rising surface. Nobody has watched it at speed or listened to it.
