# EP.82 · Why Some Trucks Drive With a Wheel in the Air (Lift Axle)

한국어 가제: 「왜 어떤 세미 트럭은 바퀴를 공중에 띄우고 달릴까 — 리프트 액슬」. Recommended title: `Why Some Semi Trucks Have Floating Wheels 🤔`.

Branch `ep82-lift-axle` from `rnd-detail-assets` at `b3800b4`. Stage 1: script, narration, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.74's highway, truck cab and real sky; the shared detail package's metals, paints, hoses and garage (`benchmarks/detail`); EP.79's worn concrete.

**First frame:** a real Class 8 roll-off truck on its road, seen from low beside its near side: the cab, the box, the two turning drive axles, and behind them a single wheel, its polished disc dished in, that hangs 8.5 inches off the asphalt, daylight and its own shadow under it, and does not turn. Card `13,500 LB CAPACITY`, small line `HENDRICKSON EXS13`.
"A heavy truck rolls past with a wheel hanging in the air. Why haul it?" The last shot is the same picture: the loaded axle has gone, the beam swings up again, and the last frame is one step before frame 0: "an empty truck doesn't…" runs into "A heavy truck rolls past".

[Script](../../examples/episodes/ep82-audio/plan.json) · [Sources](../../examples/episodes/ep82-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: a truck pays to carry a wheel that touches nothing. | The truck rolling, the gap and the parted shadow under the raised wheel, which stands still while the others turn. Then the lens goes in: the wheel's front half dissolves and the suspension stands sawn open over a piece of road. |
| B1–B3 | **First turn (4.26 s):** it is not cargo. Loaded, it comes down and carries. | The load comes on from "not being hauled", first small arrows over the frame and then larger, and presses on "loaded"; on "drops" the beam swings down and the tyres land; amber patches light under the tyres on "carries" and the gauge starts up. |
| C1–C2 | How much. | The needle climbs to 13,500 lb as it is said; four crossovers of a RAV4's size come up on a weighbridge in the yard one by one, each growing where it stands, its tyres on the deck, and a large gauge of the same kind stands at 13,480. |
| D1–D4 | **Problem 1:** one axle may carry only 20,000 lb, and the Bridge Formula counts axles and their spacing. | Arrows press on one axle and a weight bar fills with them to its red cap; the film's own truck, small, on a bridge, its lift axle up, with a line along its wheelbase and a bar of legal weight; on "count" the lift axle comes down and a fourth lamp lights, on "spacing" the line runs on to it. |
| E1–E3 | **Fix 1:** one more axle, more wheels, a longer span. | The beam down again under load; every tyre's patch lights on "spreads"; the same truck on its bridge, loaded now and on four axles, and on "longer" the piece of span the extra axle adds lights up. |
| F1–F3 | **New problem 1 (the viewer's question):** empty, the extra wheels only drag. | The arrows go out on "empty"; the truck rolls with the wheel down and an arrow pulls back at it; the fuel gauge runs down and a sawn tyre's tread wears to a line. |
| G1–G3 | **The two easy answers fail:** bigger tyres, or no axle. | A tyre swells, and swells on in the next shot, and the bar beside it does not move; the axle fades to a ghost and the bar goes over the cap in red, and falls back when the axle returns on "need". |
| H1–H5 | **Fix 2:** air lifts it. | The valve sawn open, its spool sliding over by itself, air's arrows out of one hose and into the other; the ride spring goes slack (`RIDE SPRING`), the lift spring fills (`LIFT SPRING`). |
| I1–I3 | How far. | The beam turns up on its hanger's bolt; a dimension line opens under the tyre and stops at 8.5 in (`8.5 IN LIFT`, `HENDRICKSON EXS13 · ±1 IN`). |
| J1–J4 | The name, the question again, the answer, and back to the first picture. | The whole assembly by itself, hanger, beam, both springs, axle and wheels, with `LIFT AXLE`; the empty truck with its wheel up on "why haul"; the same truck loaded, wheel down, on "loaded"; the beam swinging up on "empty", into frame 0. |

## Decisions

- **Script.** The package's ten lines, word for word: 170 words. The part's name is said for the first time in line 10 (49.9 s); no line, caption or card before it has it, and line 1 has none of `spring`, `lift`, `axle`, `beam`, `pivot`, `bridge`, `bellows` (tested, with a name put in too early as the counter-example).
- **Voice.** Andrew (edge-tts) at −8 %, take 1 (run 52711990120): 57.13 s with the loop's tail, 178.5 words a minute, 1,371 frames, −16.2 LUFS, true peak −1.5 dB. No line was cut or said again; pauses inside a line are held to the builder's limits, 0.22 s between lines and 0.25 s more after line 1, 1.10 s after the last word. The swap to ElevenLabs' Christopher is
  a separate round (that account is past due, $6.60). If his words fall where these do, only the sound is changed (`-c:v copy`); if they do not, the cut is timed again.
- **The first turn, measured.** Line 2 starts at **4.255 s** (the rule: 4.0 to 6.0). "Loaded" is said at 5.29 s and "drops" at 6.11. Of the seconds from 4 to 10, **87.8 %** are words that tell something new (lines 2 and 3; the rule: at least 60 %). The gates `first_twist` and `new_info` read these from the recording, not from the plan's estimate.
- **Frame 0 is the truck** (owner, 2026-12-30: "차에 적용된걸 첨에 보여줬으면 좋을텐데"). The road, the truck and the raised wheel first; the cutaway only from 2.4 s on. The gate `real_truck_first` fails a first shot that is not on the road, a wheel that touches it, a wheel that turns, or a gap too small to see.
- **The gap is 4 % of the picture's height**, 76 to 78 pixels, not the package's 6 %: 8.5 inches at a distance from which nearly the whole truck is in a picture 1,080 wide (its tail runs out on the right) are no larger. `real_truck_first` fails under 58 pixels, 3 %. Closer, the picture would be a wheel. A 24 mm lens stands 45 cm over the road beside the wheel, tilted by 4 degrees.
- **Two places.** The road (A1, F2, J2 to J4) and the garage. The cutaway (A2 to C1, E1, E2, F1, G3 to J1) is the same suspension, part for part and at real size, on a sawn piece of road (EP.74's asphalt, with its layers in the cut); the diagrams (C2 to D4, E3, F3 to G2) stand on the garage's own floor and, for the four cars, on the yard before it. One sky lights both, turned for each; each place has its own exposure
  and rim lamp, set by the frame.
- **One tyre a side.** The lift axle carries single wheels, dished in: Hendrickson's own bulletin for the EXS13 allows nothing else at 13,500 lb (H819, pages 52 and 53). The first build had given it the drive axles' dual wheels, and the first review sent that back. The disc is bolted to the hub well inside the tyre, so the drum and its bearings stand right behind it;
  the axle has two footprints of its own (ten under the group, not twelve), and the model axle of D1 and D2 is the same one. Only the drive tandem has duals.
- **The wheel's cut.** In the dive the near wheel is whole until its front half begins to go. It is sawn through its middle, across the truck: one tyre with its belts and beads, the rim, hub, bearings and drum. It does not turn, whole or sawn: it hangs on its bearings, so its cut stays upright while the beam swings and its lowest edge is the tyre's own foot, 8.5 inches up. The two near drive wheels are left off the sawn
  views, or they would stand in front of it; E2 looks down from the other side with every wheel on.
- **A schematic.** One beam turns on one bolt (US 5,505,481 and US 2012/0126504 describe it so); the EXS13 has a parallelogram of two. The beam's arm is 42 inches, so that 8.5 inches of lift are 11.7 degrees: a drawing's number, not a source's.
- **Room for everything.** With the axle up, the ride spring is pressed to 72 mm and its rubber stands out farthest. The axle's tube is therefore cranked up outside the springs (from x = 0.56 m), the ride spring's air line goes in from the front, under the rail, the two boards over the bridge stand on posts of their own behind it, and the gauge between the four cars
  on the weighbridge itself, clear of all four. Two tests hold these clearances; the still check reads every pair of parts.
- **No flow, no force is simulated.** Air is a row of blue chevrons moving along the hoses, load is amber arrows, the lit patches under the tyres are where it goes. Their number and speed are drawn. Nothing is liquid, nothing sparks or smokes, and nobody is in the picture: the valve's spool moves by itself and the film does not say who asks it to.
- **Gauges have ticks and no figures.** The load gauge reads 13,500 lb of a scale of 15,000 and, with four cars on, 13,480; the weight bar's cap is 20,000 lb; the bridge's bar runs from 0 to 80,000 lb and shows the Bridge Formula's own results, 51,000 lb for 3 axles over 20 ft and 58,500 for 4 over 25 (the truck standing under it has 19.6 and 26.7 ft there: the line ends on its axles, and nobody says what this truck may weigh). In G3 the bar stands at 0.86 of the cap with the axle and at 1.15 without
  it: a sketch, and nobody says a number there.
- **The film's own truck on the bridge.** D3, D4 and E3 show every part of the road's truck at 0.235 of its size, side on, its tyres on the deck, and its lift axle really comes down. A cut-out of blue board on toy wheels stood there before. The dimension line hangs under the deck and its two ticks run up to the middles of the wheels it is taken from, as the lens sees them. E3
  begins where D4 ended: four lamps, 58,500 lb, 25 ft, and nothing on the board runs back; the piece the extra axle adds lights in amber.
- **Four crossovers, 1:1.** A RAV4's length, width, height and wheelbase (4.60, 1.855, 1.70 and 2.69 m), two boxes, squared black arches, a raked screen, rails, five-twin-spoke wheels, lamps, grille, door and bonnet gaps, handles, mirrors; one mesh, four muted paints, no badge, no letters and nobody's face. The body is one smooth surface with its own normals; panes, lamps and gaps are
  parted out of it along curves. They stand on a low steel weighbridge in the yard, each at least 387 pixels wide, and the gauge between them is clear of the card by 32.
- **The springs are black rubber** with three deep lobes (the ride spring) or two, held by bands of the same rubber, matt. Emptied they do not become tubes: the lobes hang and crease. Straight, grey and in bright steel hoops, the empty ride spring had been an oil drum. H2 looks at it from in front of the truck and H3 from between the rails, so that neither the garage's own drums nor the far spring stand behind it.
- **The first turn moves.** From "not" the load comes on over the frame, 45 % of it before "Loaded" and all of it before the beam lets go; `first_twist` counts the longest run of frames between 4 and 6 s on which nothing moves (4; at most 8). A2's end, B1 and B2 look from 34 and 30 degrees apart.
- **Cuts.** From one shot to the next in one place the view turns by 29.5 degrees or more, or the picture grows or shrinks by 1.45, or the lens looks at another spot (a test holds it: `test_no_cut_jumps`).
- **What shines.** Air (pale blue), load (amber), the dimension lines (white), the cap line (red) and the gauges' fills; nothing else (`lift_axle_set.GLOWS`, the build stops on any other emitter). The cap line is the only red in the film: the garage's red tins and chest are umber and slate here, and the cab is an old fleet white, not EP.74's oxide red. The four colours were chosen
  from swatches rendered through the film's own tone curve, which washes a bright amber out to peach.
- **32 shots, not 31.** "The Bridge Formula then ties legal weight to axle count and spacing" takes 4.2 s, over the 3.6 s a shot may last, so D3 is the formula and D4 the count and the spacing. 33.6 cuts a minute; close shots are 88 % of the film.
- **One speed.** Every road shot runs at 14.9 mph (227 pitches of the dotted lane line over the film), because the last shot raises the axle as it rolls and the operator's manual allows it to be moved only up to 15 mph. The dotted line beside an extra lane is scenery. In every other shot in which the axle moves, the road under it stands still.
- **One lift, seen twice.** I1 shows it at the pivot and I2 at the tyre, as the package's table of states has it: at I2's first frame the wheel is on the road again. H2 and H4, before them, show the two springs one after the other.
- **Turning wheels** are blurred over one hand hole's pitch, or at 24 frames a second the holes would seem to run backward; the true rate stays in every frame's record.
- **The loop.** J4 is A1's own shot running into it: the same camera, road clock and sway, all meeting at the seam (0.005 pixels off). The raised wheel stops turning well before the last frame.
- **One list of parts a shot.** `lift_axle_timeline.MANIFEST` names what is in each picture. The renderer has one place that shows or hides anything (`show_only`) and shows that list and nothing else; every frame's record carries what was shown, and the assembly, the silent review and the stills compare it with the list (`parts_declared`). The tests put a part of another shot into a
  picture and expect it to be caught: in EP.81 a part of another shot stood in a picture and nobody's gate saw it.
- **The detail package** (`benchmarks/detail`) from the first build on, unchanged: its cast iron (beam, hangers, drums, drive axles), plated and turned steel (bolts, axle, pivot, spool, polished wheels), aged bronze and brass (bushings, unions), old rubber (tyres and, blacker and duller, the springs and their bands), braided hoses with crimped ends, sawn faces, its paints (frame, container, hoist, every prop's stand) and its garage.
  Three things had to be asked of it differently, on this film's side: a paint's `edge_mm` must be thinner than the plate it is on (14 mm on the container's 5 mm walls made it all edge, chipped like camouflage), and shrinks with the truck on the bridge (`lift_axle_set.to_size`); and the polished rim is its turned steel, not its plated one.
- **`look.steady()`** runs on every material after the realism pass, or the denoiser would break up a metal's grain from frame to frame. It changed seven: Chrome, Fuel tank aluminium, Galvanised steel, Lamp bezel, Mirror silver, Tail lamp smoked amber, Tread plate; the package's own metals hold to it already.
- **The graphics card.** `gpu_guard.guard_after_reset()` is the last thing `build()` does and `force_gpu()` runs again in `main()`, whatever the profile. `--require-gpu` ends a run without a card with exit code 1 before its first frame. Every frame's record has `device` and `cards`, and the assembly's `devices` gate fails a film off another device than the planned one, off two kinds of
  card, or with a CPU beside a card.
- **No push can start the full render.** In EP.78 and EP.79 an approval's push woke 232 CPU jobs. Here the film's own request file is in no push path; a film starts by hand only (`workflow_dispatch` with its box ticked, which is off by default), and then only if `EP82_CI_CPU_FILM` says `allow`, which it does not. Three locks, each closed by itself: the trigger, the plan step (it stops
  with an error) and the `if:` on the render and the final job. The tests read the workflow and run its plan step in a small repository, for a push and by hand.
- **Captions.** One to four words, a number kept with its unit, at most two rows, no lone dash; the widest is 894 pixels of the 900 allowed. The card's small line (`HENDRICKSON EXS13` and so on) is set under it in smaller letters. No card stands on the marks its shot is about: the gauge's face, the cap line, the lamps, the dimension line, the sawn wheel in I3, the springs named in H3 and H5 (`cards_clear`).
- **The load** in J3 is a heap of earth with 490 broken pieces of concrete lying in it, each a closed, angular body with a tone of its own. The four arrows end on the piece under them.
- **Not claimed.** That every truck has such an axle, or that every extra wheel is one; that 13,500 lb is what it lifts (it is what it may carry, for the EXS13); that 20,000 lb holds on every road or in every state; what any one truck may weigh; how much fuel or rubber is saved; that the truck feels its own load; that a larger tyre never matters; that a truck without the axle is always illegal;
  any air pressure; that the EXS13 looks inside like the one drawn; that it steers.

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0, the same files as EP.74's and EP.79's: nothing new was downloaded for this film. Fetched and checked by `lift_axle_assets.fetch()`, never committed. URLs: `tanker_assets.url(name)`. The detail package reads no file.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky of both places: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `asphalt_02_diff_2k.jpg` | the highway, and the sawn piece of it in the garage | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | the highway, and the sawn piece of it in the garage | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | the highway, and the sawn piece of it in the garage | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `worn_asphalt_diff_2k.jpg` | the highway's worn wheel tracks, on both | `8313d3f8d25515d6ef0be59d461cdeb0feb484694eae385711ecf688c0afa4de` |
| `gravel_floor_02_diff_2k.jpg` | the shoulder, the verge and the load's stones | `27c8953655dd2f289106106bb2c2c4845f77152bf1621b3d7091bd43b5083ffc` |
| `gravel_floor_02_nor_gl_2k.jpg` | nothing in this film: it comes with EP.74's set | `90f2f22016142f5ad725f8fc5540d8c9ad347db233b7540e2ab33f25ba9298e4` |
| `gravel_floor_02_rough_2k.jpg` | nothing in this film: it comes with EP.74's set | `76f84ef27c72cffb1b1906c6a5b06cb06db664d2d6cb6c0ba2ee996c04e2607d` |
| `withered_grass_diff_2k.jpg` | the verge | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `withered_grass_nor_gl_2k.jpg` | the verge | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `sparse_grass_diff_2k.jpg` | the verge | `3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac` |
| `sparse_grass_nor_gl_2k.jpg` | the verge | `5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b` |
| `metal_plate_diff_2k.jpg` | tread plate: the cab's steps, the drive wheels' fenders | `864c9a653acd1f5034c9bbe7f955b18cc9687a81bbdfa805e7a2319939676910` |
| `metal_plate_nor_gl_2k.jpg` | tread plate: the cab's steps, the drive wheels' fenders | `146f8c00874a584bcc4a184643e72f160da2a7568d469198e02b26c9ff93cf43` |
| `metal_plate_rough_2k.jpg` | tread plate: the cab's steps, the drive wheels' fenders | `3cdc139df4ec5b304dd986278c1fb026c67c42e6623f0ee5caa7f373d51c7bef` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears on the fuel tanks | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears on the fuel tanks | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_02_diff_2k.jpg` | the guardrails' zinc | `4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a` |
| `rusty_metal_02_nor_gl_2k.jpg` | the guardrails' zinc | `a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce` |
| `rusty_metal_02_rough_2k.jpg` | the guardrails' zinc | `1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a` |
| `rusty_metal_04_diff_2k.jpg` | nothing in this film: it comes with EP.74's set | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | the cab's worn enamel | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | nothing in this film: it comes with EP.74's set | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | nothing in this film: it comes with EP.74's set | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | nothing in this film: it comes with EP.74's set | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |
| `rubber_tiles_diff_2k.jpg` | the mud flaps | `a14ed9c9b8235a71ce2d7d0d5d0d949a07b8e895d2b78cb3589a6c755bd95215` |
| `rubber_tiles_nor_gl_2k.jpg` | nothing in this film: it comes with EP.74's set | `27b1e34b797cf4f8ccbfa8fba1736b0ec6d9e0e14522c095b68fe16d483f2aa5` |
| `rubber_tiles_rough_2k.jpg` | the mud flaps | `5679ff2440d15093bd60df56460199f3b31cdee14bb7bf1983be3af8b8fa60c2` |
| `concrete_floor_worn_001_diff_2k.jpg` | the garage's floor, the model bridge's piers | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the garage's floor, the model bridge's piers | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the garage's floor | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
| `painted_plaster_wall_diff_2k.jpg` | nothing in this film: the package's own wall stands there (it comes with EP.79's floor) | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |

## Sound

Made in `lift_axle_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops and a hit drops further, and further still in the middle of a word. Measured on the whole mix (2026-12-30, and the same again on the 31st with the cues moved to the new pictures): −15.2 LUFS, true peak −2.0 dB; the least any word stands over the effects is 11.7 dB on the mean of its own length ("vent"), and none is under 6 dB. Over the loop's seam
the level steps by 5.4 dB.

| Shot | Heard |
|---|---|
| A1-hook | a diesel's cruise, tyres humming on asphalt, the last of an air hiss |
| A2-dive | the road falling away, a whoosh into the cutaway |
| B1-drop | air under pressure, a dry metallic tick |
| B2-loaded | the pshh-clunk: air let go, the tyres land |
| B3-share | the weight's thud, the gauge ticking up |
| C1-13500 | ticks that climb and land on 13,500 |
| C2-rav4 | four light pops, one a car |
| D1-limit | the bar's ticks, a low tone |
| D2-20000 | a clack at the cap line |
| D3-bridge | a ping as the span is measured |
| D4-spacing | a tick for the fourth axle, a ping as the span grows |
| E1-drops | the pshh-clunk again |
| E2-spread | a tick as the load spreads |
| E3-span | a rising ping as the span grows |
| F1-empty | a hollow tone as the load goes |
| F2-drag | the road again, one tyre's whirr on top |
| F3-wear | the fuel's ticks going down, rubber on stone |
| G1-bigtire | a rubber groan as the tyre swells |
| G2-notire | one flat tick: nothing has moved |
| G3-takeoff | an alarm's blip over the line, a thump as the axle is back |
| H1-airlift | the valve's knock, air both ways |
| H2-vent | the long pshh of the ride spring |
| H3-ridestamp | a ping with the name |
| H4-fill | the rising hiss of the lift spring |
| H5-liftstamp | a ping with the name |
| I1-pivot | the beam's creak on its bolt |
| I2-rise | the hiss under it, a tick as the gap is complete |
| I3-clear | a chime |
| J1-name | the signature sting on the name |
| J2-why | the cruise again |
| J3-loaded | the same road, heavier |
| J4-loop | the rising hiss and the creak, running on over frame 0 |

Nobody has listened to it yet, nor to the narration.

## Review log

- **Local probes, 2026-12-30** (at 0.2 to 0.8 of full size, 4 to 16 samples, on the CPU; every picture opened, one or more of each shot). Seen and put right, each looked at again after the change:
  1. The gauges' amber and the cap line were washed out to peach and pink by the tone curve. Four colours and strengths were picked from swatches rendered through it.
  2. The container looked like camouflage: its paint's edges were set wider than its walls are thick (see The detail package).
  3. The polished rim looked like crumpled foil. It is the package's turned steel now, with rings round its own axis.
  4. The sawn wheel turned with the beam, so that its lowest edge was 8.94 inches up and not the 8.5 on the card. A test found it. It hangs upright now and the dimension line ends at the tyre's foot (1150, 1180).
  5. Fine curls like hair lay on the frame rail close up (936, 1026, 1051): the realism module's scratches on EP.74's frame paint. The rail has the package's paint now, the drive axles its cast iron, and thirteen more materials with a finish of their own are kept from those scratches (`lift_axle_set.OWN_FINISH`).
  6. In A2 the wheel's two halves showed a line down its middle before anything was cut (68). The whole wheel stands there until the front half begins to go (60, 76).
  7. In G1 the weight bar's ticks were cut by the picture's edge (834): the lens takes in 2.34 m instead of 2.16. In C1 the gauge touched it (236): the lens looks 5 cm further left.
  8. With the cards laid on, `3,370 LB EACH` stood on the gauge's own face in C2 (300) and `8.5 IN LIFT` on the sawn hub in I3 (1180): a lower rack and a smaller gauge, and the wheel lower in the picture.
- **Clips and gaps, before the first still check** (the renderer's own check, 50 frames). Every cutaway shot failed: the axle's tube and the ride spring's air line ran through the pressed ride spring, the spring's seat stood one millimetre in the axle's boss, and the beam's web was closed by a stray triangle through the lift spring's seat. So did the diagrams: the posts of the two boards went through the
  bridge's deck, the gauge's through the cars' rack, the girders had no bearings on their piers, the sawn tyre hung 3 mm over its block; and in J3 the hoist's hook reached through the container's front wall into the load. All moved apart or seated (see Room for everything). Checked again on 64 frames, the beam's whole swing among them: no clip, no gap.
- **Still check, take 1** (run 52744653813, commit `ee91955`): five of six. `no_clipping`, `no_floating`, `opening_hook`, `part_visible` and `realism` passed. `say_show` failed on three claims, and in all three the picture was right and the subject was named wrongly: the dimension line in I2 and I3 was measured on the two ends of its rod, which stand inside its own arrow heads, and the lit wheels in E2 on
  the patches under the tyres, which no ray from the lens can reach. The line's own parts no longer count as something in its way, and the wheels are measured on the two near tyres over their lit patches. The same measurement, run here on the built scene: all 67 claims pass, and the subject least in view shows 54 % (the turning drive wheel on "rolls").
- **The repository's tests on `614d67f` and `ee91955`**: 2,739 passed, one failed (runs 52744472480, 52744653821): this film's test of the recording asks ffmpeg where the voice begins, and that machine has no ffmpeg. It asks only where there is one now; everything else in that test runs everywhere.
- **Still check, take 2** (run 52747387608, commit `cfbdfee`): six of six, `say_show` too. The repository's tests pass on it as well (run 52747387615).
- **All 32 shots looked at again side by side, with their cards and captions on**, and four things put right before the review stills:
  1. The card stood on what its shot is about in four places: the small line on the lamps in D3 and D4 and on the gauge's rim in C2, `20,000 LB PER AXLE` on the red cap line in D2 (12 to 32 pixels). The four pictures sit lower now, and a new gate, `cards_clear`, measures it on every third frame.
  2. The load in J3 was one sheet of spikes, like a row of snowy peaks. It is a heap with 490 broken pieces of concrete in it now, and the arrows end on them instead of hanging over them.
  3. The air's arrows shrank to nothing well before they reached a spring, so that "Lift springs fill" showed one. They keep their size to within 5 cm of it.
  4. In E1 the picture's edge cut the sawn wheel as it came down; the lens stands a little further back.
- **Still check, take 3** (run 52750094904, commit `c926b7e`): six of six; the repository's tests pass on it too (run 52750094697).
- **One more moment of every shot, away from its key frame** (31 frames, small). Three things put right:
  1. One of the load's arrows stood behind the sawn wheel in B2, E1 and F1, so that a stump of it stuck out over the tyre. In the views from the front they are a row on the near rail now, clear of the wheel; E2 has them along both rails.
  2. In B1, the first turn, the picture's edge cut the sawn wheel: the lens stands a little further back, as in E1.
  3. A white spot burned on the truck's underside, in frame 0 too, and larger in J4 (1323): the realism module's lamp behind the hero stands right under the box when that hero is a wheel. It does not light the box any more (`lift_axle_set.spare`), and the box's underside is dull dirt.
- **2026-12-31, before the fourth still check.** The three changes above looked at in renders (0, 116, 152, 184, 886, 1323): the spot is gone, the arrows stand clear. Then every shot's parts measured against the picture's edge, first, middle and last frame, and the views changed where something was cut that is what the shot is about:
  1. In J1, where the name is said, the lift spring named ten seconds before was out of the picture on the left and the wheel ran out on the right. The whole assembly is in it now, 39 to 1,039 pixels across. The drive axles and their far wheels are off this shot's parts list: a rusty drum without its wheel had come into the picture's corner (1209).
  2. The slow push took the sawn wheel's edge out of the picture by up to 26 pixels in B1, B2, B3, E1, F1 and G3, and G3's weight bar on the other side. They stand a little further back.
  3. In I1 a sliver of the wheel's rim showed at the edge like a white hook; it is out, and the lift spring is whole.
- **Strips of small frames, 2026-12-31** (every fourth to twentieth frame of A2 to B2, C1 to G3, H1 to I2 and J4 at a fifth of the size, side by side), to see what moves. They stopped the renderer at 266: C2 begins with an empty rack, and with no car there yet the lens had nothing to focus on, so frames 262 to 267 could not be rendered at all. No still had asked for one of them; a full render would have
  lost that whole shard. The lens is now set from C2's first frame to where all four cars will stand, which also keeps the focus from jumping as each one comes (`focus_box`, tested on every third frame and all of C2). Then **all 1,371 frames went through the renderer's own path here**, posed, measured, focused and keyed for their blur, everything but the picture: none fails, each shows exactly its list
  of parts, and neither the focus nor the lens opening jumps inside a shot.
- **Still check, take 4** (run 52787731710, commit `c8cda86`): six of six. It asked for one frame of each shot, so it did not see that C2's first frames could not be rendered.
- **Still check, take 5** (run 52799692143, commit `d82bfaa`, 33 frames, on the code that renders those frames): six of six, no clip, no gap.
- **The repository's tests** on that code, here in two halves: 2,827 passed, 6 skipped, none failed. On GitHub they pass on every commit since `f1a39d3` (52747323887, 52747387615, 52749993253, 52750094697, 52787445611, 52787731702, 52798505259, 52799691926, 52801176181).
- **Review stills, take 1** (run 52801176304, commit `2148a05`, 227 frames at half size). Every one of them opened: the 32 key frames with their cards and captions on, the four frames round each of the 31 cuts, the loop, and the rest. The pictures read as meant. The run ended as a success, **but its own report did not pass**: `no_floating` failed on frame 270. The four RAV4s came down through the air on to their rack, 55 mm in a
  quarter of a second, and no still check had asked for a frame in which one was on its way; the exemption meant for that moment did not cover it either. They grow where they stand now, their tyres on the shelf from the first frame (268 to 288 looked at in renders). The exemption is gone: the renderer's check lets nothing be in the air in any frame, and a test follows each car through the shot.
- **Every shown part followed from frame to frame** (all 1,371 frames, 1,076 pairs of a part and a shot), to find what jumps inside a shot. Only the air's arrows do, and they are meant to: one that reaches a hose's end starts over at the other. The shutter drew a faint dotted line between the two ends, though, up to half a metre long, for a frame each time. It does not any more (942 looked at before and after; tested on every frame with air in it).
- **Clips and gaps over the whole film**, with the renderer's own check: 668 frames (every frame of C2, every second one of the other garage shots, every fourth on the road). No clip, no gap.
- **Still check, take 6** (run 52808854483, commit `f8028c5`, 37 frames, one of each RAV4 on its way among them): six of six, no clip, no gap. The repository's tests pass on the fix and on both requests after it (52808781994, 52808854491, 52808975217).
- **Review stills, take 2** (run 52808975221, commit `2f62e75`, 235 frames): `opening_hook`, `loop`, `parts_declared`, `no_clipping` and `no_floating` pass in its report. The cars' eight frames and two of the arrows' restarts opened; the others compared with take 1 pixel by pixel, and they are the same pictures but for grain. One was not: in 1150 a thin black wedge between the sawn hub and its brake drum had gone. **The two were
  sawn in one plane and overlapped there**, so that the rounding of the machine that drew the frame chose which was seen, and each stood in the other's light; in a film it could have flickered in all twelve shots with the sawn wheel. The whole film was then searched for faces in one place (a frame of every shot, a ray through every fourth pixel). It also turned up the fuel gauge's head, where brown squares
  stood at its two lower corners, its pump, the frames of the two bars, the lift spring's bracket and the container's rear corners. The hub's flange is flat now and its neck goes through the drum's bore; the others' boxes meet instead of running into each other. Searched again, only single pixels are left. 772 and 1180 looked at before and after; the hub, the drum and the five boxed parts are tested.
- **Clips and gaps again on that geometry**, on 407 other frames of the film (every third in the garage, every eighth on the road): none.
- **Still check, take 7** (run 52818813365, commit `45ea828`, 37 frames): six of six, no clip, no gap. The repository's tests pass on the three commits (52818734108, 52818813403, 52818891765).
- **Review stills, take 3** (run 52818891379, commit `32c1877`, 239 frames at half size, 32 samples): `opening_hook`, `loop` (the step over the seam 2.69 against 2.73 inside the film, the camera 0.005 pixels off), `parts_declared`, `no_clipping` and `no_floating` pass in its report. Compared with take 2 pixel by pixel, the pictures differ at the hub and its drum, the fuel gauge's head, the bars' frames and the lift spring's bracket, and
  nowhere else. The hub looked at close up in six frames (1123, 1150, 1159, 1162, 1180, 1190; take 2 had the black wedge in four of them): clean in all six. Sixteen frames opened with their cards and captions on, frame 0 by itself.
- **Still check, takes 8 and 9** (runs 52825296299 and 52825662886, commits `27a8378` and `1737be0`, the end of stage 1): six of six, twice.
- **First still review, 2026-12-31** (on the stills of take 3): **sent back, five things to put right.** The opening, the script, the facts it says, the sound and the locks on the render were passed as they were. All five are pictures: nothing was recorded again and no cut was moved by a frame. Each was looked at in renders here after the change (0.24 to 0.5 of the size, on the CPU):
  1. *Dual wheels on the EXS13* (0, 84, 236, 1180). Hendrickson's bulletin allows it single wheels, dished in, and nothing else at 13,500 lb (H819, pages 52 and 53), and our own table of disagreements had no such row. It has one tyre a side now, whole and sawn, with the drum and the bearings in behind the disc, and two footprints instead of four. In frame 0 it is 355 pixels wide, not 390, and its foot is on
     the same line of the picture as before, so the gap that was passed is the same gap. Looked at in 0, 72, 84, 116, 142, 235, 562, 610, 1150, 1180, 1200 and 1290.
  2. *Four toy RAV4s* (268 to 327: 185 by 75 pixels each, the glass in steps, no doors, handles, mirrors or lamps). Four crossovers at 1:1 on a weighbridge in the yard, 422, 387, 505 and 454 pixels wide at the shot's end, with all of these and smooth panes (see Four crossovers). Looked at in 270, 284 and 326, and one car at the final size.
  3. *The truck on the bridge was cut out of blue board* (462, 520, 655). It is the film's own truck, every part of it, at 0.235 of its size, side on, and its lift axle comes down on "count" (see The film's own truck). Looked at in 462, 505, 520, 531, 655 and 665.
  4. *The first turn stood still for 1.46 s* (3.83 to 5.29) and looked from where the shot before it had. The load comes on from "not" (4.39 s), 45 % of it by the end of the shot, and presses on "Loaded"; the longest run of frames without a move between 4 and 6 s is 4. The cuts into it and out of it turn by 33.9 and 30.0 degrees; they had turned by 1.0 and 4.5. Looked at in 100, 101, 107, 109, 112, 125, 126, 139 and 152.
  5. *The emptied ride spring was an oil drum with steel hoops* (965, 990: the hoops at 86 to 91 of 255). Black creased rubber with three lobes; at the same size the spring reads 46 and 29 on average, its bands no lighter than the rest of it, and neither the garage's drums nor the far spring stand behind it. Looked at in 958, 965, 975 and 990, and the lift spring in 1026 and 1051.
- **What else that review had asked for, done with it.** D1's bar starts on "On" (13.78 s) and two arrows press on the axle's spring seats; G2's tyre swells on while the bar stays; E3 goes on from where D4 ended; the card in I3 is clear of the wheel by 23 pixels (it had covered 15 % of it) and G1's of the bar by 54; the six cuts that jumped turn by 29.8 degrees or more; the cups of drive springs that are not there
  are off J1; `first_twist` counts the frames that stand still, `real_truck_first` the pixels of light under the wheel, and `cards_clear` knows the bar's frame, the sawn wheel and the named springs. **Not done:** A1's end does not close in on the wheel, because the opening was passed as it is; the arrows and bars are still flat colour, the drum still smooth; the 20,000 lb card's wording is the same.
- **Found on the way, in the new pictures themselves.** The container was brown on the bridge: a paint looks a fixed distance round itself for the edges it is worn at, and at a quarter of the size its 5 mm walls were all edge (531 and 665 before and after). The cars' roofs were burned white by the lamp that stands behind the hero, which leaves them out now. The load's arrows began as flat lines (108); a short
  one is a small one now. The gauge's foot stood against the first car; it stands on the weighbridge itself.
- **Before the next still check.** The renderer's own check of clips and gaps on 43 frames, at least one of every shot: none. All 67 claims of the sentences pass on the built scene, the subject least in view being 54 % (the turning drive wheel on "rolls"), and the 14 gates pass.
  The repository's tests on that code: 2,844 passed, 6 skipped, none failed here, and they pass on GitHub (run 52855004821, commit `2ee5ee8`).
- **Still check, take 10** (run 52856088457, commit `a937cbf`, the same 37 frames): six of six, no clip, no gap.
- **The changed shots looked at once more with their cards and captions on** (14 of them), and five things put right before the round's last stills:
  1. In H3 the lamp behind the hero burned the frame white right behind `RIDE SPRING`. It stands at 0.3 of its power in H2 and H3 now, and the name is read against grey (965, 990).
  2. In G2 four fifths of the tyre were outside the picture while the voice says "not the tire". Bar and tyre stand in it whole now, 44 degrees round from G1; the tyre grows by another 15 % (845 to 865), the bar stays at its cap, and the sentence's check looks for the tyre, not only for the bar.
  3. In C1 the card's small line touched the corner of the sawn tyre. The lens looks 8 cm further left; the wheel is clear of the card by 25 pixels or more, and `cards_clear` measures it (236).
  4. C2 was dull, its yard lying in the garage's shadow: a third of a stop more (300).
  5. The same lamp's glare on the garage's floor and on E2's far tyre, a small point of that review (57, 622), is down to a third.
- **Review stills, take 4** (run 52857299691, commit `0e57d52`, 338 frames): **it stopped at frame 125**, the last one of B1. The shutter asks for the frame after it too, one past the shot's end, and there the load's new curve was a power of a negative number. The still check had not asked for that frame; a full render would have lost its shard. The curve holds at its end now,
  every shot is tested past both of its cuts, state and pose, and all 1,371 frames went through the renderer's own path here once more, everything but the picture: none fails, each shows exactly its list of parts, and the focus does not jump. 125 drawn with its blur.
- **Still check, take 11** (run 52861810354, commit `39621a0`, the same 37 frames): six of six, no clip, no gap. The repository's tests pass on that round, on the fix and on both requests after it (52860298593, 52860988920, 52861810528, 52863055884).
- **Clips, gaps and faces in one place on the final geometry**, here: 370 frames (every second one of the ten shots whose parts are new, every sixth of the others) without a clip or a gap; and a frame of every shot, a ray through every fourth pixel, for two faces that lie in each other: single pixels only, but for a car's black trim against itself, where nothing can be seen of it.
- **Review stills, take 5** (run 52863055842, commit `7b8e20e`, 344 frames at half size, 32 samples): `opening_hook`, `loop` (the step over the seam 2.66 against 2.69 inside the film, the camera 0.005 pixels off), `parts_declared`, `no_clipping` and `no_floating`, on all 344, pass in its report. Opened: a still of each of the 32 shots with its cards and captions on, and 55 more in rows, through A2's dissolve, B1's arrows,
  the cars, D4's axle, E3, G2 and the spring going slack. They read as meant, and nothing was found to put right. Against take 3, the one shot nobody had touched (F3) is the same picture to 0.15 of 255.
- **What nobody has done yet.** Nobody but their maker has looked at this round's pictures: the second still review comes next. Nobody has played the film from end to end or listened to it: there are stills and small strips of it, and no film. The stills are half the final size at 32 samples, drawn on CPUs; there is no measurement on a graphics card, neither of the detail package nor of this film. `--require-gpu` has been tried with pretended cards (the tests) and, in Blender itself, on a machine without one: it ended with exit code 1 and drew nothing.
