# EP.75 · How One Tiny Steel Pin Holds a 40-Ton Semi Truck 🔩

Stage 1 build on branch `ep75-kingpin-coupling`, from `12e2d562` (EP.73's branch; EP.74's modules were read as the template).
Look: EP.66's daylight and worn metal, lit by a real sky and surfaced with scanned maps. Package and gates: EP.73/EP.74.

**First frame:** the drop itself — the tractor has eased out from under the 53-ft van, its kingpin has left the fifth wheel, and the nose is
coming down onto the landing gear (yard, rear three-quarter, the same framing as `OPEN`); card `40 TONS`.
**Last frame:** the same shot one frame before frame 0 (loop seam).

[Narration plan](../../examples/episodes/ep75-audio/plan.json) · [Sources & facts](../../examples/episodes/ep75-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | A giant rig is held together by a sliver of steel. | The nose dropping from frame 0; the x-ray dive to the greasy pin in the fifth wheel; a ghost mug silhouette around it. |
| B1–B3 | How crazy is the scale? | 53 ft of trailer passes by; the pin stands by a ruler (2.00 in · 50.8 mm); a diner mug tips and swallows it. |
| C1–C6 | "Why doesn't it snap?" The pin is not carrying the weight. | The load column stops on the greased plate, not the pin; `FIFTH WHEEL`; push / pull / steer / lift arrows; finger-through-a-ring. |
| D1–D7 | The cutaway payoff: locking jaws and the plunger. | Swoop underneath; open jaws; slow-mo snap into the neck groove; **CLANK** + `LOCKING JAWS`; spring-loaded plunger locks; a gloved hand pulls the release and it stays shut. |
| E1–E8 | "Back in too high" — the high hook and the checks that catch it. | Air gap; pin skates across the top; jaws clamp on air; `HIGH HOOK`; the nose drops onto the landing gear; tug test; flashlight on the shut jaws, then a closer look down the throat: the jaws hide the pin. |
| F1–F4 | Payoff name and the loop. | Back on the highway with the pin ghost; push/pull arrows; **"That's the kingpin."** + `KINGPIN`; the loop framing and question. |

Cards: `40 TONS`, `FIFTH WHEEL`, `LOCKING JAWS`, `HIGH HOOK`, `KINGPIN`. Nothing else is written on screen
(one thin dimension line on B1 and a 2.00 in · 50.8 mm tag on B2 are measurement marks).

## Decisions

- **Hook without spoiling.** Line 1 ("This 40-ton rig is held together by steel smaller than a coffee mug.") names neither
  kingpin nor locking jaw. The title's payoff word **kingpin** is first said in line 6: line 6 starts at 83.8 %
  and the word lands at 92.8 % of the narration (hook gate wants ≥ 70 %).
- **What carries the weight.** SAF-HOLLAND: "There is no vertical load applied through the kingpin." The
  film draws a load column stopping on the greased fifth-wheel plate and keeps the pin dim in that shot.
- **What the pin does.** The pin only pushes, pulls, steers, and holds: push (the wear ring ahead of it, braking), pull (the jaws
  behind it, accelerating), steer (pivot), resist lift — the D-value the manufacturer describes. The line names the pin, not "it"
  (the fifth wheel), so the reversal of line 3b is not undone by a pronoun.
- **"No gap up top"** — the two flashlight shots of the old cut ("the jaws hide the pin") could not tell a good lock from a high hook:
  a high-hooked fifth wheel has its jaws shut too. The new line is what an inspector checks: the joint is flush and the jaws sit around
  the neck.
- **The 2-inch pin is real size.** SAE J700: neck 2.000 in (50.80 mm), head 2.875 in, shoulder 2.812 in.
- **Spring-loaded plunger, not spring-loaded jaws.** CHP 83.2: the locking device is held by spring force.
- **Two jaw halves** (the common type); the single-jaw type exists (US 5,257,796) and is noted in the facts.
- **"40-ton"** = 80,000 lb = 40 US short tons, the legal **gross combination** weight (23 CFR 658.17(b)); the
  script says "40-ton rig" / "eighty thousand pounds", never "a 40-ton trailer alone".
- **The drop is an illustration.** CDL: a high-hooked trailer "would come loose very easily". No statistics
  quoted (none readable).
- **Pace, measured.** 30 shots in 56.56 s (1,357 frames, 31.8 cuts a minute, 0.98-3.49 s each); 164 words at 174.0 wpm as the pace gate
  counts them (179.3 with the free-standing dashes counted) on Andrew's own timings (Edge-TTS `en-US-AndrewNeural`, rate
  -10 %, the third capture on the build server, 2026-12-26). *kingpin* lands at 92.8 % of the narration.
- **"No gap up top, jaws shut around the pin"** (line 5) is CDL6 6.4.1 Step 13 (no space between the upper and lower fifth wheel; the
  jaws closed around the shank) with CHP 83.2 10.6.9(b) (the kingpin is not visible when the jaws are fully engaged). `E8-hidden` shows
  it and `E7-flash` keeps to it: no ray from either lens reaches the pin. The lone exemption left is `carrying` (line 3, a denial).
- **Voice switch.** `benchmarks/kingpin_coupling/build_audio.py`, constant `VOICE`: `"andrew"` now. For ElevenLabs Christopher
  (`G17SuINrv2H9FC6nvetn`) put his six beats in `examples/episodes/ep75-audio/capture-christopher/` (the same `beat_NN` files and
  `capture.json`), set `VOICE = "christopher"`, rerun `python3 -m benchmarks.kingpin_coupling.build_audio`, then the timeline's gates:
  every cut, card and sound is keyed to words, so they move with him. `kingpin_timeline` reads the same constant.
- **Loop.** `F4-loop` uses `A1-shock`'s exact camera and the same drop curve: the tractor eases out over 2.8 s, the pin leaves the plate's
  tail just before the seam, and frame 0 opens with the nose already 11 cm down; the last frame is one frame before frame 0
  (`loop_seam` reads `gap` and `dz` as one-frame steps, the rest equal).

## The cutaway

`benchmarks/kingpin_coupling/`, all numpy meshes and closed-form motion, no simulation:

- `kingpin_geom`, `kingpin_pin`, `kingpin_fifthwheel`, `kingpin_tractor`, `kingpin_van`, `kingpin_marks`: the meshes. The kingpin is SAE J700's
  (neck 50.80 mm, head 73.03, shoulder 71.43, height 85.19). The fifth wheel is a 1.00 x 1.05 m cast plate with a throat, two jaws on
  12 mm pins, a 30 mm plunger, its coil spring, a release bar with lost motion and a safety latch, on trunnion brackets bolted to the rails.
- `kingpin_rig`: one registry of objects, where each one stands (`pose`), what the claims are measured on, which parts touch.
- `kingpin_set`, `kingpin_road`, `kingpin_truck`: materials, the bent highway, the yard, the studio slab, the Blender objects.
- `render_kingpin_film`: poses, measures, checks contact and clipping on every frame, renders through `benchmarks/realism/`.

The lock is sawn in two ways: down the centreline (A2, C1, C2, D5, E1, E2, E6, F2) and with a window in the plate's top (C5, D2-D4, D7, E3); the ring in C6 is sawn
in half so the pin shows inside it. The x-ray
(A2, E6, F1, F2) fades the outer parts to clear edges; in `E6-tug` and `F2-pushpull` the cleared shell (wheels, van, frame) is left out of
 the picture rather than drawn as see-through glass. The loop: `F4-loop` runs `A1-shock`'s camera and drop into frame 0, with no drift on
either.

What the picture simplifies: the entering pin pushes the jaws shut and they snap home on the CLANK; the spring stretches as it drives the
plunger home; in the flashlight shots the jaws' raised rear lip and a roll of squeezed-out grease hide the pin, as an inspector should
find it when the lock is good; those shots have a gloved hand and a torch, no driver; the drop in E5 is staged.

## Assets

Poly Haven, all CC0, pinned by SHA-256 in `kingpin_assets.py` and fetched by the renderer itself. New here: `concrete_floor_worn_001`.
Everything else on screen is made in code.

| File | SHA-256 |
|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `tex/asphalt_02_diff_2k.jpg` | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `tex/asphalt_02_nor_gl_2k.jpg` | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `tex/asphalt_02_rough_2k.jpg` | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `tex/worn_asphalt_diff_2k.jpg` | `8313d3f8d25515d6ef0be59d461cdeb0feb484694eae385711ecf688c0afa4de` |
| `tex/gravel_floor_02_diff_2k.jpg` | `27c8953655dd2f289106106bb2c2c4845f77152bf1621b3d7091bd43b5083ffc` |
| `tex/gravel_floor_02_nor_gl_2k.jpg` | `90f2f22016142f5ad725f8fc5540d8c9ad347db233b7540e2ab33f25ba9298e4` |
| `tex/gravel_floor_02_rough_2k.jpg` | `76f84ef27c72cffb1b1906c6a5b06cb06db664d2d6cb6c0ba2ee996c04e2607d` |
| `tex/withered_grass_diff_2k.jpg` | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `tex/withered_grass_nor_gl_2k.jpg` | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `tex/sparse_grass_diff_2k.jpg` | `3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac` |
| `tex/sparse_grass_nor_gl_2k.jpg` | `5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b` |
| `tex/metal_plate_diff_2k.jpg` | `864c9a653acd1f5034c9bbe7f955b18cc9687a81bbdfa805e7a2319939676910` |
| `tex/metal_plate_nor_gl_2k.jpg` | `146f8c00874a584bcc4a184643e72f160da2a7568d469198e02b26c9ff93cf43` |
| `tex/metal_plate_rough_2k.jpg` | `3cdc139df4ec5b304dd986278c1fb026c67c42e6623f0ee5caa7f373d51c7bef` |
| `tex/blue_metal_plate_nor_gl_2k.jpg` | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `tex/blue_metal_plate_rough_2k.jpg` | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `tex/rusty_metal_02_diff_2k.jpg` | `4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a` |
| `tex/rusty_metal_02_nor_gl_2k.jpg` | `a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce` |
| `tex/rusty_metal_02_rough_2k.jpg` | `1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a` |
| `tex/rusty_metal_04_diff_2k.jpg` | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `tex/rusty_metal_04_rough_2k.jpg` | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `tex/rust_coarse_01_diff_2k.jpg` | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `tex/rust_coarse_01_nor_gl_2k.jpg` | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `tex/rust_coarse_01_rough_2k.jpg` | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |
| `tex/rubber_tiles_diff_2k.jpg` | `a14ed9c9b8235a71ce2d7d0d5d0d949a07b8e895d2b78cb3589a6c755bd95215` |
| `tex/rubber_tiles_nor_gl_2k.jpg` | `27b1e34b797cf4f8ccbfa8fba1736b0ec6d9e0e14522c095b68fe16d483f2aa5` |
| `tex/rubber_tiles_rough_2k.jpg` | `5679ff2440d15093bd60df56460199f3b31cdee14bb7bf1983be3af8b8fa60c2` |
| `tex/concrete_floor_worn_001_diff_2k.jpg` | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `tex/concrete_floor_worn_001_nor_gl_2k.jpg` | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `tex/concrete_floor_worn_001_rough_2k.jpg` | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |

## Sound

`kingpin_sfx.py`, nothing downloaded; 96 beats, -15 LUFS, -2 dB ceiling; under speech the scene drops 8 dB, a cue 10 dB, a hit 16 dB. The
two loud moments: the **CLANK** on the frame the jaws come home (word at 26.20 s) and the **sting** on "That's the **kingpin**" (51.48 s).

| Shot | Sound |
|---|---|
| A1-shock | the tractor eases out, the nose drops onto its legs and rattles |
| A2-xray | a rising whoosh and a few glints as the steel clears, a breath as the mug appears |
| B1-length | 53 feet of air going by |
| B2-pin | struck steel on the cut, two ruler ticks on 'fifty-one' |
| B3-mug | the mug's knock, then the pin dropping into it |
| C1-why | the rig again, one tight tick of stress |
| C2-weight | the load lands on the plate, a low creak |
| C3-plate | grease pressed flat, twice |
| C4-fifthwheel | a soft clang |
| C5-work | a tok for the pull, a small squeal for the steer, a clunk for the hold |
| C6-ring | a slide and a clean click |
| D1-under | a deep swell, brake air, a creak |
| D2-align | three small ticks |
| D3-snap | a slow sweep and the jaws' creak |
| D4-clank | CLANK, then a splat of grease; a thud for the tug |
| D5-plunger | the plunger's slide, its spring, a click home |
| D6-release | the latch, the handle's slide and stop |
| D7-nohand | two dull tugs that move nothing |
| E1-high | a diesel idling in a yard, brake air |
| E2-skate | steel skating over greased steel |
| E3-air | a hollow snap with no ring at all |
| E4-looks | the yard, almost quiet |
| E5-drop | the nose lands on its legs and rattles |
| E6-tug | the engine lugs, the frame creaks |
| E7-flash | the torch's click |
| E8-hidden | the yard, almost quiet: only the shut jaws, then a whoosh out |
| F1-highway | the rig at speed again |
| F2-pushpull | a thump for the push, a higher one for the pull |
| F3-kingpin | the name's sting |
| F4-loop | the tractor eases out, the top of the nose tips into frame 0 |

## Review log

- 2026-12-23, design pack: facts read, script, storyboard, cue sheet and scene plan. No scene, no audio.
- 2026-12-23, stage 1: package, narration capture, tests, workflow. Local Cycles probes at 270x480 (10 samples) of every
  shot but D2, looked at and corrected: the grease (it read as marble; now scraped in arcs round the pin), the coupler strip over the jaws
  (too wide), D1 (hidden by the frame; the lens now skims the trailer's floor), C1 (black under the trailer; now the sawn lock up close),
  E1 (now sawn: the air gap shows), E7 (the arm filled the picture), the glove (its cuff was full of holes; it has a sleeve now), the wheels
  (they lifted with the trailer's nose), the jaws' bore (it cut the neck's fillets).
- 2026-12-24, after the first 540x960 stills (run 51371107968): the reworked script on a second capture, and the owner's notes.
  Before -> after are the picture's mean luma, share of one colour and clipped share (appearance.json's measures).
  - Too dark: `D1-under` 29.8 / 0.47 -> 61.7 / 0.13 (daylight comes back up off the ground at the rig's side), `C1-why` 45.9 / 0.43 -> 65.2 / 0.20 (half a stop
    and the same bounce), `E7-flash` 28.9 / 0.54 / 0.52 % -> 48.0 / 0.20 / 0.56 % (a softer, weaker spot; the house and the frame read round it). `E8-hidden`: 53.2 / 0.25 / 0.49 %.
  - Grease read as marble: `greased_plate` is now a brown-black film wiped round the pin, wet and dull without hard edges, with thin broken
    scratches down to dull steel. On the way it read as planks and as granite at 540 px; judge it at full size, not at 270.
  - `C2-weight`: the arrows started 1.15 m up, over the picture's top edge; they start 0.40 m up and are whole in every frame.
  - Found here: in `E7-flash` 18 % of the pin was in plain sight, its shoulder over the jaws' top. The jaws have a rear lip now, and the slit
    between lip and trailer is packed with grease; no ray from either torch shot reaches the pin.
- 2026-12-26, R3 after the level-C rejection of run 51466284152 (`work/ep75/claude-review-1.txt`): the three stop bugs (INFO `locked`,
  a lone dash caption chunk, the 1,100 px word "eighty-thousand-pound"), the fact-fixed script on its third Andrew capture (1,357 frames,
  56.56 s), frame 1 is the drop itself (`A1-shock`/`F4-loop` share one drop curve), `C5-work` now pushes as well as pulls, steers and
  holds, `F2-pushpull`'s two arrows point opposite ways, `E6-tug`/`F2-pushpull` leave the cleared shell out instead of drawing see-through
  glass, `E6-tug` re-framed taller, `D6-release` pulls 50 mm and the plunger rides back, `D7-nohand` homes the plunger, `E8-hidden` torch
  5 W / 34 deg / 24 W bounce, the blur at a cut reads the shot's own motion carried one frame past the cut (`carried_state`).
  Still open: the gloves' clay fingers, the tyre tread, D1-under's and C5-work's framing (their taller framings failed `part_visible`
  in still-check run 51967833332 and were put back), the floating pin and the dust dome, and the grade-C look at 540x960.
- Nobody has yet: watched the film play, listened to the voice or the mix, or seen a frame at delivery size. The still check on CI is the
  next look; the silent review, the level-C verdict and the final render come after it.
