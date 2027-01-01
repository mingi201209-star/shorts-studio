# EP.84 · Why Your Windshield Knows When It's Raining (Optical rain sensor)

한국어 가제: 「비가 오면 와이퍼가 혼자 움직이는 이유 — 룸미러 뒤의 광학식 레인 센서」

Branch `ep84-rain-sensor` from `rnd-detail-assets` at `b3800b4`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.83's blue hatchback and its street, now in the rain and on a dry day; a sensor sawn through in a dark studio, its metal, rubber and screws from `benchmarks/detail`.

**First frame:** a small blue hatchback without a badge stands on a wet street in the rain, its two wipers half way up the glass and moving, nobody in it. Card `45°` with `BOSCH · US6810729B2` in the card band at the top. No cutaway, no pointer and no box over the car.
"On a rainy day, these wipers sweep by themselves. What's behind the mirror?" On "themselves" the lens goes into the wet windscreen, behind the mirror, into the black sensor, and its cut opens. The last shot is the first picture again: the same place, the wipers and the rain one step before frame 0, no card; "just like on a rainy day…" runs into "On a rainy day".

[Script](../../examples/episodes/ep84-audio/plan.json) · [Sources](../../examples/episodes/ep84-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: wipers that move by themselves. | The real car in the rain, its wipers sweeping from frame 0 (1); the dive into the windscreen, behind the mirror, and the sensor's housing sawn open (2). |
| B1–B2 | **Turn 1 (4.56 s):** not a camera: it fires light into the glass at 45 degrees. | A sign with a camera on it, struck out on "not", and the lamp coming on (on "fires"); the amber light going up through lens, gel and glass and landing on the outer face on "into". |
| B3–B5 | Dry, the glass is a mirror. | The 45 degrees drawn at the face; the light turned back on "mirrors"; it lands on the detector on "photodiode", and a line on a strip chart goes up. |
| C1–C2 | **Fails:** rain. | A drop settles where the light lands (on "breaks"); the light bends out through it on "bends". |
| C3–C5 | The limit moves. | The critical angle swings open past the ray, on to 61.6 degrees, and stays there on "62"; the way back goes dim on "no longer" (from three fifths of the light to two). |
| D1–D2 | So less light means more rain. | The line starts where C5's light ended and falls a step for each drop (0.40, 0.25, 0.10); the real wipers go over to twice their speed on "faster". |
| E1–E2 | **New problem:** sunlight. | The sun's light pours in, ten beads on a counter: nine orange, one amber; over the detector the lamp's own light is hardly to be seen. |
| E3–E4 | **Fix:** pulses. | The lamp goes over to short pulses, small peaks on the sun's level; on "own" the chip's windows light up and the sun's level is gone from the line. |
| F1–F2 | **Last trap:** air. **Fix:** a gel pad. | The sensor comes off the glass by a hair; from the shot's first frame no light is in the glass, it is thrown about at the block's top face, a red glow in the gap; the gel goes in, two springs press, and the light is back on "out", with the last bubbles. |
| G1–G2 | The names. | The light's whole way in the dry glass; the whole sensor. |
| H1–H2 | **Side effect:** new glass, and a bubble left in the gel. | A new pane, its two feet on it, comes forward in the stand's jaws and stands still on "windshield" (41.29 s); then the sensor goes up to it (seated at 41.70 s), the springs close, one bubble stays; the light is scattered at it and the line falls. |
| H3–H4 | Wipers on a dry day, and back to the first picture. | The first picture on a dry day with its wipers sweeping; the first picture again. |

## Decisions

- **Script.** 9 lines, 130 words, the package's. Two of its own trims were needed: take 1 ran to 48.53 s, over the 48 s of this format. Trim 1 ("After a new windshield,") alone gave 48.15 s. Trim 2 would have said that nine in ten photons *are* sunlight; one patent's design says so, and the brief asks for the hedge to stay, so trim 3 ("a gel pad", without "clear") was taken instead: 47.91 s. One breath in line 9 is cut to 0.06 s, so that the side effect is told within 3.6 s: **47.87 s, 1,149 frames**, 163 words a minute.
- **Voice.** Andrew (edge-tts) at −8 %, take 2 (run 53107731861). −16.3 LUFS, true peak −1.4 dB, longest silence 0.38 s. Later the voice is to be swapped for ElevenLabs' Christopher; that account was blocked on a payment when this was written. If his words fall where these do, only the sound is changed (`-c:v copy`); if they do not, the cut is timed again.
- **Pace (the dense template of 2027-01-01).** 26 shots, 32.6 cuts a minute, the longest 2.84 s. The first turn is heard at 4.62 s (line 2 starts at 4.56 s). Of seconds 4 to 10, 82.6 % is something new. 86 % of the film is close to its subject. There is no frame that repeats the one before it (`no_still_second`).
- **The names come last.** "Total internal reflection" and "optical rain sensor" are said, captioned and shown on a card for the first time in line 8 (77 % and 81 % of the film). Before that they are the trapping angle and "it". `test_neither_name_is_heard_or_read_before_the_eighth_line` holds the narration, the captions, the cards and their second lines.
- **The opening is a real car.** The owner's rule of 2027-01-01 after EP.81's first cut: no box, collage, pointer or part in the air over the real car, at 0 s, in the dry shot and at the end. So nothing of the cutaway is on any street list, and no overlay draws a line to anything; the card is a plate in its own band. In the package A2 cut on the line's second sentence; here it cuts on "themselves", so that the hidden cut from the real sensor to the sawn one falls on "mirror".
- **The dive (A2).** From the whole windscreen to the small black box under the mirror, and into one of its two lenses; the picture is black when the hidden cut comes, and the sawn sensor opens out of black. In the rain the grey sky lies on the glass like fog. So a black flag comes over the windscreen on the way, as a film crew holds one (`st["flag"]`, `_flag_over`): where the pane lies flat it mirrors cloth, and only the drops' slopes still have the sky in them. The lens opens 0.85 stops for the dark behind the glass and starts 1.5 stops down at the bench (`st["stops"]`). Both are 0 in every other shot. Tried on frame 0 as well, and left: with a clear windscreen the blades are lost among the seats. The pad's two windows have a lens's shape in the shader, dark in the middle and light round the rim.
- **Every shot has its own list of parts** (`rain_sensor_timeline.MANIFEST`). `frame_state` hands it on, `sim.pose` places exactly those names, `pose_only` in the renderer switches on what is placed and everything else off. The tests hold the 27 lists (A2 has two) against a digest of the agreed ones, run the renderer's own function over both sides of every cut, and the assembly holds every rendered frame's record against the list, so that a part of another shot cannot stick out of a picture (EP.81's third review).
- **The cutaway.** The near half is taken away and its faces closed (`rain_sensor_geom`): every cut part is a solid with a cut face of its own, no boolean in Blender. Only what is explained is there: a strip of glass in a stand, the gel, a block with two lenses, the lamp, the detector, the board with its chip, the housing, two springs.
- **The light's way is worked out, not drawn by eye** (`rain_sensor_geom.way`): n sin(angle) is the same in the lens block (1.53), the gel (1.41) and the glass (1.515), and it stands at 45 degrees on the outer face. In the drop it goes on at 53.5 degrees. At an air gap it cannot even leave the block, so F1 draws it lost there, with nothing in the glass on any frame. The way back is the way in mirrored about the point where the light lands, so the two arms meet wherever the sensor stands.
- **What a drop lets out** is traced through it ray by ray. A drop is a lens: its rays run together and cross some 5 mm out, and a strip drawn from ray to ray turned over there like a ribbon. The strip's edges are the rays' envelope now, it ends after 5.5 mm, round and soft (a material of its own, `Mark: leaking light`).
- **The light that comes back** is one falling row over four shots (`rain_sensor_timeline.LEFT`): 0.60 with a drop, 0.40 once 45 degrees no longer hold, 0.25 with a second drop, 0.10 with a third. No shot begins brighter than the last one ended (`RUNS_ON`, and a test).
- **New glass (H1).** The pane comes from behind, 26 mm, in the grooves that hold it in every other shot: they are open that way only, and its front edge is in them from the first frame, so it is never in the air. A windscreen comes with its feet glued on: feet, screws and springs slide in with it. Seen from the other side than G2, wide enough for the jaw.
- **The lens** is set by the subject's box, and no box counts as less than 2 cm from its middle (`LEAST` in the renderer): on C1's first frames, with a drop that had only begun to be there, it stood wide open and shut within four frames. The assembly now fails a film whose lens changes by more than half from one frame to the next. In D2 it is set on the windscreen, not on the blades: with them it opened and closed at every sweep.
- **The critical angle's swing** runs over C3 and C4, 0.38 degrees a frame, and passes the 45-degree ray in C3; from there on the ray gets out. The old limit stays drawn as a thin broken line, so that on "41 to 62" both can be seen.
- **The strip chart** has strokes and no numbers. Its line is the light that comes back: it rises in B5, falls a step for each drop in D1, shows small pulses on the sun's level in E3, in E4 the sun's level drops away and the pulses stand clear, and in H2 it falls again. It starts to show single pulses only when the narration says that the lamp pulses.
- **Pulses.** One every eight frames, three a second, nine frames on their way: a sign, some four hundred times slower than the patent's 1,200 a second (the card has the real numbers). Nothing flashes faster than three times a second.
- **D2 is the real car,** not a wiper beside the cutaway: the bench's own blade looked like a toy. Its blades go over to twice the speed on "faster", and back again behind the cut. The falling line is D1's.
- **Light.** The street has one weather, a node group that every outdoor material reads: how wet it is, where the wipers are, where the rain is. Wet: a grey sky made in code, brightest over the lens's left shoulder. Dry: the scanned sky with its one sun. The cutaway stands in a dark studio under a softbox, a strip that draws the glass's edges, and a low fill. AgX, bloom and a slight vignette.
- **Only signs shine:** the lamp's amber light, its angles and the chart's line; the sun's orange dots; the red of a fault; the cool panes of the chip's windows (`rain_sensor_set.ALLOWED_LIGHT`, and a test). No strip, no panel. The car's lamps are off.
- **The detail package.** `benchmarks/detail` as it is, nothing changed in it. Materials: `turned_steel` (the can, the post), `plated_steel` (the lead frame, screws, the car's zinc), `sawn_steel` (the can's cut), `aged_brass` (the gold contacts), `tempered_steel` (the springs), `old_rubber` (tyres, wiper blades, the stand's jaws). Parts: `socket_cap_screw`, `washer`, `coil_spring`. Its `LIFT` and its unit are the cutaway's.
- **`look.steady()`** is asked of every material after the realism layer (`render_rain_sensor_film.build`); the record says which ones it changed: the alloy wheel, brake disc and caliper, the car's chrome, the door furniture, the lamps' reflector and shroud, the radiator, the chip's die paste. The package's own metals are already made that way, and glass, rubber and paint have no second side to fall to.
- **The graphics card.** `gpu_guard.guard_after_reset` is the last step of `build()` and `force_gpu` runs again in `main()`; `--require-gpu` ends the run with exit code 1 when there is no card, before the first frame (tested, and tried with Blender on a machine without one: see the log). Every record has `device` and `cards`.
- **No full-size film on GitHub's processors.** Three locks (`.github/workflows/ep84-rain-sensor-film.yml`, `delivery.py`): (1) the film's request and the verdict start nothing when they are pushed; only a hand can ask for the film (`workflow_dispatch`, `film_request`, false by default). (2) `EP84_CI_CPU_FILM` stands at `deny`. A job's `if` cannot read `env` on GitHub, so the plan job hands the switch on as an output and the two full-size jobs compare that. (3) The first steps of those jobs stop unless it was asked for by hand, the switch says `allow`, HEAD is the request and nothing else, and the commit before it the approval and nothing else. Half-size reviews (0.5) go through a job of their own, which cannot draw at any other size.
- **Loop.** Same camera, same car; 43 whole cycles of the wipers and 86 beats of the rain over 1,149 frames, so the last frame is the step before frame 0. A slow push of the lens in H3 and H4 is undone by the last frame.
- **The music and the sting.** The sting sits on "optical", the second name, in G2; G1 shows the first name over a plain ping.
- **Captions.** The shared low layout (60 to 76 % of the height), not the package's 76 to 92 %: the cards' band and the players' own controls leave that one free. One to four words, at most two rows, 900 px. A dash is a comma. Line 3 starts a caption with "Dry, the glass": the one place where a comma follows a first word.
- **The thumbnail** is frame 0 with two words, "NOBODY TOUCHED IT": mine, the package has none.
- **Camera.** No roll (the package suggests 3 degrees for two shots): the sawn faces read better level.
- **The windscreen** is one pane in the cut, 5 mm thick; a real one is two panes with a film between.
- **Not claimed.** That every car has this sensor, or that it is behind every mirror; 45, 41.3 or 61.6 degrees for every glass; 100 percent; a wavelength; that water absorbs the light or the sensor sees a drop; that nine in ten is every car's share; 1,200 pulses a second in every sensor; a law between light and wiper speed; that every new windscreen leaves a bubble, or every bubble starts the wipers; how much light a drop takes (the chart's steps are signs).

## The twelve points of the real car (P0)

| No. | Point | How it is built | Held by |
|---|---|---|---|
| P0-1 | The paint | metal flakes under a clear coat of its own, with a sprayed coat's fine skin and swell; dark shut lines; a skin of over 20,000 points, so that the front has no wave | `test_p0_01_the_paint_is_a_lacquer_over_metal` |
| P0-2 | Wet and dry | beads on the lacquer, a film on tyres, road and rims when it rains; dust when it does not: one number, `wet` | `test_p0_02_wet_and_dry_are_one_cars_two_states` |
| P0-3 | The windscreen is glass | a slab with its own thickness and index, seats and wheel seen through it, the sky mirrored in it as glass does it; in the dive a flag takes the sky off it | `test_p0_03_the_windscreen_is_glass` |
| P0-4 | Mirror, dash, sensor | the cabin with a tenth of the light outside; the mirror on its foot; the sensor's black pad high up in the middle of the glass, a third of the picture wide and black in the dive | `test_p0_04_the_cabin_and_the_sensor_behind_the_mirror` |
| P0-5 | Wipers on wet glass | rubber blades on the glass, their lip dragging and turning over; drops held off where a blade has just been | `test_p0_05_the_blades_lie_on_the_glass_and_leave_it_clear` |
| P0-6 | Rain | three depths of thin soft cards, 86 beats over the film, nothing simulated; none within 1.4 m of the lens, where a drop would draw a line down the whole picture (`test_no_falling_drop_draws_a_line_down_the_picture`) | `test_p0_06_rain_falls_in_three_depths` |
| P0-7 | Street and ground | pools with rings in the road, haze between the houses; the same street dry, with the sun's shadow | `test_p0_07_the_road_has_pools_when_it_rains` |
| P0-8 | Light and ground contact | tyres end at the road, a shadow or a reflection under them; the car's lamps off | `test_p0_08_the_car_stands_on_the_road` |
| P0-9 | The first frame | the whole car, its blades under way, the card over it and not on it | `test_p0_09_frame_0_is_the_hook` |
| P0-10 | The loop | the last frame is the step before frame 0 | `test_p0_10_the_last_frame_runs_into_the_first` |
| P0-11 | The dry day | the first picture's own camera, no rain, a dry windscreen | `test_p0_11_the_dry_day_is_the_same_picture` |
| P0-12 | Nothing forbidden | no person, no hand, no badge, no liquid simulation, no splash, no spark | `test_p0_12_no_hand_no_liquid_no_spark` |

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `rain_sensor_assets.fetch()`, never committed. URLs: `rain_sensor_assets.url(name)`. The same files as EP.74's and EP.76's. The grey sky, the rain and the whole cutaway are made in code.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the dry day's sky and sun | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `asphalt_02_diff_2k.jpg` | the road | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | the road | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | the road | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `withered_grass_diff_2k.jpg` | the lawn | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `withered_grass_nor_gl_2k.jpg` | the lawn | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `painted_plaster_wall_diff_2k.jpg` | the houses' plaster | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |

## Sound

Made in `rain_sensor_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops and a hit drops more. Measured on the whole mix (2027-01-01): −15.1 LUFS, true peak −2.1 dB; no word is under 6 dB over the effects (the least is "and", 11.2 dB).

| Shot | Heard |
|---|---|
| A1-hook | rain on the roof and the glass, the wipers' wet rubber sweep and their motor, already up on frame 0 |
| A2-dive | a whoosh into the glass, the rain going dull behind it, a slide as the cut opens |
| B1-notcamera | a hard click as the camera is struck out, the lamp's tick |
| B2-beam45 | a soft whoosh of light, a ping where it lands |
| B3-at45 | a thin glass ping as the angle closes |
| B4-mirror | the bright ping of the light turned back |
| B5-photodiode | a tick at the detector and a clean tone that rises with the line |
| C1-drop | one drop's plop |
| C2-bends | a water chime as the light bends out |
| C3-angle | a tone that climbs with the angle, a tick as it passes the ray |
| C4-41to62 | the tone climbing on, a click where it stays |
| C5-45fail | the light's ping, muffled, on its way out |
| D1-less | a drop's plop for each step down, the tone falling with the line |
| D2-faster | a relay's tick, the same wipers sweeping twice as fast in the rain |
| E1-sunlight | a warm wash coming up, ten ticks for ten beads |
| E2-photons | the wash, close |
| E3-pulse | the wash and the lamp's ticks, one for every pulse |
| E4-cancel | the wash filtered away, a click as the windows catch the pulses |
| F1-air | air hissing in, a sour low note |
| F2-pad | the gel's soft slide, the springs' click, a small ping as the light is back |
| G1-tir | the ping with the name |
| G2-sensor | the reveal's sting on the name |
| H1-swap | the sensor's click on new glass, a tiny tick for the bubble |
| H2-bubble | a pop and the sour note, the tone falling with the line |
| H3-drywipers | the same sweep as a dry scrape, sunny air |
| H4-loop | the rain back, the wet sweep running on into frame 0's own |

Nobody has listened to it yet.

## Review log

- **Local probes, 2027-01-01** (0.15 to 0.4 of full size, 8 to 10 samples; opened one by one). Seen and put right:
  1. The bench's own wiper in D2 looked like a toy: the shot is now the real car, seen over its bonnet.
  2. E2: white patches of the softbox lay in the slab over the detector; the bubbles in the gel could not be seen. The softbox no longer shows inside the clear parts, and the bubbles have a rim.
  3. G2: a white box lay in the slab's top, the running lamp's own picture. That lamp no longer lights the clear parts.
  4. The rain and the blades stood still while the film's clock ran on: only the cutaway's shapes were made anew for a frame. Found by the clip check (`car_glass x wipers` on every street frame but frame 0), and seen moving now.
  5. A2: a thin dark line ran down the windscreen from the sensor, like a pointer. The pane was two halves, each closed on its own, with a wall down the middle. It is one sheet now, the rear window too; seen clean at 0.4 of full size (frame 68).
  6. F1, F2, the stand's feet, the springs and the lens block stood a hair in or off their neighbours: seated anew (`G.STANDS`, `G.MOUTH`, the spring's line).
- **Seen clean on those probes:** frame 0 (the car in the rain, blades under way, its reflection in the pool, tyres on the road), 1067 (the dry day: the same street in the sun, the car's shadow under it), 1148 (the last frame, as frame 0 without a card): nothing in the air, no line, no box.
- **The renderer's own checks here** (`--telemetry-only --clip-check`, the 28 key frames): no clip, no gap, the least named part 98 % in view.
- **`--require-gpu` on this machine, which has no card** (Blender 5.0.1, 2027-01-01): it ends with exit code 1 after the scene is built, with "--require-gpu: no graphics card found (would fall back to CPU)", and writes no frame.
- **Still check, take 1** (run 53141207127, `d6f016e`): five of six passed. no_floating: at the end of F2 the bubbles had been pressed out past the gel's edge and hung in the air beside it, too small to see, for ten frames. They end inside the gel's edge now; the whole shot measured again, and the 94 frames the check scans: no gap, no clip.
- **The wipers on the dry day** could hardly be told from the dark cabin behind them (full-size crops of 1049 and 1067). Their paint is a material of its own now, grey with dust when it is dry and as black as before when it is wet; seen again on the same crops.
- **Still check, take 2** (run 53143389797, `6092b20`): PASS, all six.
- **Review stills, take 1** (run 53144282918, `1dd593d`, 158 frames at half size): preflight 5 of 5; the loop's step is 1.90 beside 1.78 for its neighbours. Opened with the film's own cards and captions on: the key frame of every shot, both sides of every cut, the loop. Nothing wrong in them. The small dark ovals on the wet road are the rings that drops draw in the pools.
- **At full size, 1080×1920** (rendered on this machine, 12 samples, and opened one by one): frame 0, 1148 (the last one) and 1067 (the dry day). The whole car, its tyres on the road with their shadow or reflection, the blades on the glass, a plate without a letter; no box, no line, nothing in the air.
- **The dive between its two cuts** (frames 60 to 97). Neither the stills nor the still check has a picture there, so it was rendered here: the sky lay on the windscreen like fog, and the pad behind the mirror was grey on grey. The "polarising filter" in the glass did nothing: the Principled shader gives its clear part the whole mirror, whatever its specular level says. Now the flag, the iris and the way into the lens (Decisions); seen again on 20 frames from 56 to 97. Frames 0, 572 and 1067 before and after are the same picture to three steps of 255.
- **The housing's near half** stood 0.05 mm off the far one in frames 88 to 92, for the same reason: no check had looked there. It touches now. 112 more frames at the bench that no check had seen, from every shot in which something moves: no gap, no crossing. `review_request` asks for the dive's own frames from now on, and two tests hold both.
- **Still check, take 3** (run 53154707973, `e3dc0ae`, after the dive's change `1bcc3a2`): PASS, all six.
- **Review stills, take 2** (run 53154813897, `90bc873`, 249 frames at half size, no stretch of the film longer than ten frames without one): preflight 5 of 5. Opened: frames 0, 1067 and 1148 at their own size, the whole dive, the first angle's arc (170 to 192), and every frame that no earlier look had covered, with the film's cards and captions on. One fault, on frame 69: a bright line from the sensor down to the picture's foot, like a pointer. It was a card of the near rain right before the lens. Measured over every wet frame: in the dive such a card came to 0.15 m off the lens and stood over the whole height of the picture, in D2 to 0.54 m and over three quarters of it, for a frame at a time.
- **No drop falls right before the lens any more** (`70e3c0f`): the cards fade out from 2.2 to 1.4 m before it (`C.LENS_CLEAR`). The opening's and the loop's own nearest is 2.24 m off. Seen again here on 62, 69, 74, 548, 561 and 588, the frames with the longest lines: gone.
- **Still check, take 4** (run 53172422106, `3e68f39`): PASS, all six.
- **Review stills, take 3** (run 53172507804, `d930107`, 256 frames, those with the longest lines among them): preflight 5 of 5. Against take 2, frames 0, 1 and 1067 are the same to the last step of 255, and 1148 to one step, so the full-size looks above still hold. Opened: 0, 68, 85, 89, 93, 100, 170, 1067, 1140 and 1148 at their own size, and twelve frames of the dive (57 to 81) and nine of D2 with cards and captions on. No line, no box, nothing in the air, tyres on the road. The mean brightness of the street stills in A1, D2, H3 and H4 moves by less than one step of 255 from one to the next: no flicker.
- **All tests on the last code** (`d930107`, in two halves on this machine): 2,772 passed, 6 skipped.
- **First full review of the stills** (take 3, 256 frames, 2027-01-02): nothing in the accepted pictures (0, 69, 1067, 1148) to change, no wrong fact, and seven faults in the picture or on the cards, all without a new recording:
  1. F1: light still went into the glass through the gap, and its two arms stood 5.55 mm apart with a spark between them. None of it is in the glass now, from frame 788 on.
  2. C5 to D1: the light that comes back was 3.7 times as bright one frame after the cut. It goes on at 0.40.
  3. F2: 97 percent of the light was back at frame 850, with bubbles still in the gel. It comes up between 862 and 869, with the last two.
  4. C2, C5, D1: what leaks out of the drop was a ribbon that turned over and was cut off straight.
  5. C1: the lens went from f/2.25 to f/22 in its first five frames.
  6. The bubble's card claimed an equality nobody has measured.
  7. H1: no new windscreen to be seen.
- **Seen on probes here** (a quarter to half of full size, 7 or 8 samples, beside the same frames of take 3): 321, 328, 341, 357, 372, 382, 400, 420, 440, 478, 510, 511, 541, 563, 788, 796, 812, 850, 859, 865, 870, 950, 975, 985, 991, 1001, 1007, 1008, 1032. The leak's end came to a needle at first: its rays have a small spread now, and its bright thread ends inside its body. G2 is seen from lower down (9 degrees, not 20): the pad no longer shows through the pane's top like a box on it. F2 keeps its 14: from lower down the pad's cut is too thin to be read.
- **Measured here on the meshes** (`--telemetry-only --clip-check`): every frame of H1 and 120 more of the shots that changed: no crossing, no gap, every subject named in them at least 95 % in view.
- **Not done by anyone yet:** the film has not been played from its first frame to its last, nobody has listened to it, and no picture has come from a graphics card.
