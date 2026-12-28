# EP.78 · Why One Wheel on Ice Sends 4× the Torque to the Other (Torsen Differential)

한국어 가제: 「얼음 위 한 바퀴 → 다른 바퀴에 4배 토크 — 토센 디퍼렌셜」

Branch `ep78-torsen-lsd` from `ep77-torque-converter` at `740d25ec`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.66's daylight and worn metal, EP.74's real sky, EP.76's metals, EP.77's garage. Package and gates: EP.77's.

**First frame:** a worm-gear Torsen sawn in half, large in the picture, between a wheel on ice that spins and a wheel on concrete that hardly turns. Card `4:1 TORQUE`.
"One wheel on ice. This differential gives the gripping wheel up to four times the slipping wheel's torque." The last shot is the same picture, ending one frame before it: "That's the Torsen differential" runs into "One wheel on ice".

[Script](../../examples/episodes/ep78-audio/plan.json) · [Sources](../../examples/episodes/ep78-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A3 | The hook: one wheel on ice, and the other gets four times its torque. | The ice wheel spinning, the dry one creeping; the axle going on by what its dry wheel turns; one short column, one growing to four; the ratio held while the short one shivers. |
| B1–B3 | An open differential splits torque evenly. **Fails:** on ice the whole axle gets twice the ice wheel's little. | EP.71's bevel gears; one column parting into two equal ones; both shrinking together as the ice wheel spins and the dry one stands; the two stacked in a bracket two high. |
| C1–C2 | **Fix 1:** lock the axle. **New problem 1:** in a corner one tyre must scrub. | A dog-clutch collar going home, the gears standing from then on; two wheels on one shaft round a post, turning alike on two unequal arcs, black rubber behind the outer one. |
| D1–D2 | **Fix 2:** friction plates that let them slip. | Steel and paper-faced plates closing up, then slipping on each other. |
| D3–D4 | **New problem 2:** friction wears, and the preload fights the ABS. | The facings growing thin, crumbs falling; the spring pressed, and the wheel sensor's even wave, one drawn line, broken. |
| E1–E5 | **Fix 3:** worm gears, which press on the housing in proportion to the torque. | The plates sliding off, the front gear pair coming home; the pair turning in mesh; from above, a gear's end closing the gap to the housing's face, an arrow along it; a small torque and a small resistance, a big one and a big one; one against four. |
| F1–F2 | Four to one: two and a half times an open axle's pull. | The tall column locking at the fourth line; two units beside five. |
| G1–G2 | **New problem 3:** it only multiplies: a lifted wheel gives it nothing. | One arrow in, four out; the wheel leaving the ice, and both columns gone. |
| H1–H3 | **Fix 4:** the brake. Its drag is the load. | Pads closing on the lifted wheel's disc, the wheel stopping; one unit on the low side and the gears pressed again; four on the planted wheel, and the axle creeping on. |
| I1 | **New problem 4:** past four to one it opens again. | The ice's column sinking under a quarter of the other's, then the ice wheel running away. |
| I2–I4 | **Fix 5:** a locker, infinite bias. The first problem is back. | C1's view and C2's view again: the collar home, all of the torque at the wheel that grips and none at the other (nought and four), the same tyre leaving the same black arc. |
| I5 | Payoff, and the loop. | The opening's picture with its name; the name goes, and the same move runs into frame 0. |

Cards: 4:1 TORQUE, 4:1, 2×, CLUTCH PACK, WORM GEAR, 4:1, 2.5× MORE, 0 × 4 = 0, 4×, INFINITE BIAS, TORSEN DIFFERENTIAL. Nothing else is written on screen.

## Decisions

- **Script.** 9 lines, 169 words, as the package gives them but for line 5a: "So swap the plates for gears", not "swap friction for gears" (the gears work by friction too; what goes is the plates and their preload). Its dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`), so that no dash stands alone at a row's end.
- **Voice.** Andrew (edge-tts) at −8 %, 55.8 s and 182 words a minute as built; capture run 52349763475 (take 2, for line 5a; take 1 was 52288060342, and the first request of take 2, run 52348370296, failed). Take 2 has take 1's timing to the millisecond but for the words between "swap" and "gears". ElevenLabs could not be reached, so the swap to Christopher is a separate round; every cut hangs on a spoken word and moves with a new recording. Pauses inside a line are cut to 0.16 s (`build_audio.MAX_PAUSE`): at 0.10 the film is 54.5 s, under the 55 the brief asks for, and at 0.20 its silences are too long for the audio gate.
- **Light.** One Poly Haven sky (4K EXR) is the world, and its own sun is the only sun. `RL.upgrade` keeps it (`world="keep"`). AgX. The two lamps of the shared look fill the sawn faces and draw an edge; in the close shots of the gears the near one is a little brighter, into the housing (`render_torsen_film.FILL`).
- **Materials.** Rusted cast iron for the housing, its sawn faces finer and brighter; ground steel side gears, straw-coloured hardened worm gears with darker spur ends, blued steel for the collar, bronze thrust washers, cast aluminium for the open differential and the axle's case. The columns are brushed metal all through, their standing edges rounded in the mesh (the picture stretches them, so no bevel can be laid on): blued steel for the ice side, brass for the dry side, a dull rust red for the resistance, each at half the colour of round 1. The arrows are satin paint in dull steel blue, amber and red, cut from plate with chamfered edges; they throw no shadow. The friction lining, the clutch's steel plates, the blued steel, the wheels' rims and the brake's caliper carry their own wear (`torsen_set.own_wear`): on a face square to the axle the shared pass draws pale loops, not scratches. 0.6 mm bevels at the set's 2.5 times scale. No material shines by itself (`torsen_set.emitters` lists none).
- **The place.** EP.77's garage (`torque_set.garage`), behind the lens's focus, with a sheet of ice on concrete under one wheel, concrete under the other, and a round of asphalt for the corner. No car, no hands, no people, no liquid.
- **The cutaway.** The near half of the housing and of its ring gear is sawn away. The two side gears and the six worm gears stay whole and turn.
- **How the units turn.** An opened differential is drawn as one sees it riding along with its housing: the housing stands still, and the two side gears turn opposite ways by half the difference of the wheels. The wheels are drawn as the road sees them. The film says neither; the plan does.
- **Spin.** Slow motion, all by whole turns over the film: the ice wheel 21, the dry one 3, a side gear 9 (216 of its teeth), a worm gear four times that. Nothing toothed is drawn moving more than 0.4 of the way from one tooth to the next in a frame (`no_strobe`: 0.35 at most). The package's own recipe, 240° of the side gear over the film, is 0.2° a frame: over 56 s nobody would see it move.
- **Columns.** Their heights are the ratios on every frame: 1 and 1, 1 and 4, 2 against 5, 0 and 0 (`visible_action` reads them off the pose). The board has a line at each unit and no number.
- **Past four to one.** When the differential opens (I1), the tall column falls to four times the little that is left (0.55 and 2.2), as the source's T(high) = T(low) × TBR has it. The package's table left it standing at four.
- **"It only multiplies".** One arrow goes in, four come out. The package asked for a ×4 glyph on the arrow, and its own rule allows no writing but the captions and the eleven cards, so the four is counted, not written.
- **The wedge.** The gears move along their own axes onto the housing's faces, each turning with it as a screw does, so that the teeth stay in mesh. The faces are flat and square to those axes (`torsen_geom.rib`), so a pressed end lies on the iron and its pin is gone from sight. They have 3.4 mm of the set to go: far more than a real gear's play, or no picture could show it. The arrows stand where the source lists the friction: the gear's end on the housing, and the push off the side gear's teeth. The close shot (E3) looks from above, so that the closing gap lies on the picture, and has the first of the two only: from there the second would point at the lens.
- **The sensor.** A toothed ring on the plates' hub, a pickup, and a strip with a wave, one line in ink, that has no scale and no number. It breaks up on "fights": the source says the preload "may interfere", not that the ABS fails.
- **When the names come.** Clutch pack and worm gear are each named once their work has been seen or as it is shown, by a "That's a …" line. "Torsen" is neither said nor shown before the last line.
- **Same view, other state.** C1 and I2 share one camera, and so do C2 and I4: the scrub that comes back is the one that was there.
- **Pace.** 29 shots in 55.8 s, 30 a minute; 70 % of the time is close on the parts.
- **Loop.** One camera move stands still for the frames round the seam (`torsen_timeline.opening`). I5 is the opening's state counted down to frame 0. The name's card is gone before the last frame.
- **Captions.** Chunks of one to four words, a number kept with its unit, the parts' names never parted, at most two rows. `torsen_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word.
- **The graphics card.** `force_gpu` runs at the end of `build()` and again in `main()`, whatever the profile, and takes OPTIX, then CUDA; without a card the CPU keeps the work. Every frame's record has `device`, `cards` and `require_gpu`. With `--require-gpu` a run without a card stops before its first frame (exit code 3), and `assemble_torsen_film.devices` fails a film that asked for a card and was not traced on one, or asked on some frames only. The jobs here run on processors and never ask.
- **Not claimed.** That 4:1 is every Torsen's ratio; that every Torsen has worm gears, or that a car of today has this one; that the teeth's numbers (24 on a side gear, 6 on a worm gear) are a real unit's; that a real gear moves as far as these do, or a brake pad; that the columns, the arrows or the wave measure anything; that the preload breaks an ABS; that a locker always is a dog clutch.

## Assets

All from [Poly Haven](https://polyhaven.com/license): "Our assets are all licensed as CC0". Fetched and checked by `torsen_assets.fetch()`, never committed. URLs: `torsen_assets.url(name)`. They are EP.77's files, all twelve; nothing new.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `concrete_floor_worn_001_diff_2k.jpg` | the garage's floor, the dry slabs, the asphalt | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the garage's floor, the dry slabs, the asphalt | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the garage's floor, the dry slabs, the asphalt | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
| `painted_plaster_wall_diff_2k.jpg` | the garage's wall | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears and gloss of machined and cast metal | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears and gloss of machined and cast metal | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_04_diff_2k.jpg` | worn paint: chest, drums, door | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | worn paint: chest, drums, door | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | cast iron: grain, stains | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | cast iron: grain, stains | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | cast iron: grain, stains | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |

## Sound

Made in `torsen_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. Music at −30 dB. Measured on the whole mix (2026-12-29, with take 2's voice; take 1's gave the same): −15.2 LUFS, true peak −2.2 dB; no word is under 6 dB over the effects (the softest, 6.9).

| Shot | Heard |
|---|---|
| A1-hook | the gears' low hum and the tyre's hiss on the ice, already up on frame 0 |
| A2-wheels | a low swell that climbs with the long bar |
| B1-open | a small tick as one column parts into two |
| B2-ice | the swell falling with both bars |
| B3-cap | the bracket's snap |
| C1-lock | the dogs' touch, then the collar's clack |
| C2-scrub | a tyre's squeal, on the word |
| D1-stack | four plates laid on one another, then their rubbing |
| D3-wear | a dry crackle |
| D4-preload | the spring's creak, then the sensor's broken buzz |
| E1-swap | the plates sliding off, the gears' click home |
| E3-wedge | steel pressed on steel |
| E4-proportion | the creak again, stronger, with the bar |
| E5-four | the swell with the bar |
| F1-ratio | the bar's lock tick |
| F2-compare | the swell with the tall column |
| G2-zero | a clunk as the wheel leaves the ice, the swell falling to nothing |
| H1-brake | the pads' bite, the tyre's whir dying |
| H2-load | the creak of the gears taking the load |
| H3-planted | the swell with the long bar |
| I1-opens | the tyre's hiss coming back |
| I2-locker | the collar's clack, heavier |
| I3-infinite | the swell, short |
| I4-scrub | the same squeal as in C2 |
| I5-payoff | the name's sting, then the opening's hum running on over frame 0 |

Nobody has listened to it yet.

## Review log

- 2026-12-28, local probes (216×384 to 270×480, 4 to 6 samples): the key frame of nearly every shot, opened and looked at. Corrected from them: wheels that ran out of the picture on the axle's shots (seen more from the side now, the board turned to the lens), columns and arrows in toy blue, orange and red (brushed metal and dull paint now), the lower worm gears' spur ends burnt white, the corner's tyres too small, the resistance's board under the captions, the outgoing arrows cut by the edge.
- 2026-12-28, clip and contact scan of the 38 key frames here: nothing crossed but the board's foot and the dry slab in H3; the wheels stood 1.0 and 2.4 mm off their hubs. Both rebuilt; on the frames measured again nothing crosses and nothing floats.
- 2026-12-28, still check run 52294768701: 4 of 6 PASS. **no_clipping failed**: in E4 the resistance's board stood with its foot in the dry slab. **say_show failed**: in A2 the board hid more than half of the dry wheel; in D3 the friction plates were measured on their faces, which lie between the other plates.
  The board moved in both shots, A2's camera is ten degrees nearer the front, and D3's plates are measured on their rims, where the lining is seen to go. Run here afterwards with the check's own code: say_show's level A and level B PASS, nothing crosses or floats on ten frames of the changed shots.
- 2026-12-28, the film's own cards and captions laid over 19 probes: the opening's card and `WORM GEAR` stood on the upper worm gears, so both pictures came down a little. H2 speaks of the lifted wheel and showed it on its ice, still spinning: the ice is away now and the wheel is dragged to a stop.
- 2026-12-28, still check run 52299088009, on the corrected pictures: 6 of 6 PASS (39 key frames, and its scans between them).
- 2026-12-28, review stills run 52300165408: 186 frames at 540×960, 32 samples (the frames round every cut, the first 24, the last 9, the key frames, five more). 50 of them, at least one from each of the 29 shots, seen on sheets, f0, 690 and 1121 at full size: no part crossing another, none in the air, no writing. The other 136 have not been looked at one by one.
  The seam: the last frame differs from the first by 6.80 grey levels, the frames round it by 6.64 to 7.10; the workflow's own opening and loop checks PASS. The whole test suite here: 2278 passed, 6 skipped.
- 2026-12-28, review 1 (level C) on those stills: **rejected**, fifteen things to put right before a film. I3 said "infinite" over two equal bars; the cards of F1 and F2 stood on the columns; line 5a swapped "friction" for gears that work by friction; the opening's ice wheel was cut to a sliver; the closing gap (E3), the brake's pads (H1), the wear (D3) and the spring (D4) were too small to see; columns, arrows and lining looked like plastic and wood; pale scribbles ran over the lining, the plates and the caliper; a run that found no graphics card went on without a word.
- 2026-12-29, all fifteen changed, and the five things it advised (Decisions, and the commits). Line 5a recorded again: the first request, run 52348370296, failed and left no log; the second, run 52349763475, is the voice now. The cut is as long as it was, 55.8 s, 1340 frames, 29 shots, and every shot starts on the frame it did.
- 2026-12-29, still check run 52394844487: 6 of 6 PASS. Review stills run 52395787633, 257 frames, 88 of them looked at: two of the fifteen were not done yet. **In E3 the pressed gear did not touch the iron**: the ribs' faces leaned away from it, 2 to 9 mm of the set, as they had in round 1, and the contact check was content with the pin, which sits in the iron. The faces are flat and square to the gears' axes now, a pressed end lies 0.1 mm off them, no tooth enters them on any of the unit's 527 frames, and a test holds it (it fails on the old shape). **Pale loops on the wheel's rim** at the end of H1, where the camera had come close: the rims and the blued steel have their own wear now.
- 2026-12-29, on that code: still check run 52403646044, 6 of 6 PASS (39 key frames, and its scans between them); review stills run 52404521474, 236 frames at 540×960, 32 samples (the frames round every cut, the first 24, the last 10, the key frames, the closing gap and the brake's bite frame by frame, f1160 for I1's four to one passed). 51 of them, at least one from each of the 29 shots, seen on sheets, 40 with their cards and captions laid on: in E3 the gap is open at f676 and shut at f684, the pin gone; the rim is clean when the wheel has stopped; the cards of F1, F2 and I3 clear their columns. The other 185 have not been looked at one by one.
  The seam: the last frame differs from the first by 6.05 grey levels, the frames round it by 5.88 to 6.41; the camera moves by 0.0 px. The whole test suite here: 2299 passed, 9 skipped (tools and one old commit this machine has not).
- Known and left: on the shots of the whole axle the parts are small and the lower half is bare floor, where the captions stand. The cards of A1, D2 and E2 cross the top of their part, and I3's captions lie over the collar. The ice is under the wheel in H1 and away in H2. In E1 the plates are out of the picture while the line still names them. The gears' play is drawn many times too wide (Decisions).
- Nobody has played the cut through or listened to the sound, and no frame has been seen at 1080×1920.
