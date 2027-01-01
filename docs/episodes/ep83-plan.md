# EP.83 · Why Your Starter Motor Doesn't Tear Itself Apart 🤔 (starter motor pinion)

한국어 가제: 「왜 시동 모터는 엔진이 걸려도 부서지지 않을까 — 스타터 피니언과 오버러닝 클러치」. Other titles in the source package: `Why the Engine Doesn't Destroy Your Starter 🤔`, `How a Tiny Motor Spins a Whole Engine 🤔`.

Branch `ep83-starter-pinion` from `rnd-detail-assets` at `b3800b4`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: the shared detail package (`benchmarks/detail`) from the first mesh on, EP.74's real sky and asphalt, EP.79's package and gates.

**First frame:** a real small car on its driveway in the morning, three quarters from the front, 86 % of the picture's width, being cranked: its body rocks on its springs (five to seven pixels of 540 at the lamps), and its headlamps go nearly out once as the starter bites. No cutaway, no bench. Card `30,000+ RPM`.
"You turn the key, and a tiny electric motor spins a heavy engine to life. How?" The last shot is the same picture, one frame before frame 0: "it out-gears it, then lets it win" runs into "You turn the key".

[Script](../../examples/episodes/ep83-audio/plan.json) · [Sources](../../examples/episodes/ep83-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: a palm-sized motor turns a whole engine. How? | The car rocking on its driveway from frame 0; then its skin clears, the engine stands on the car's own frame, and the near half of the starter's housings goes from its far end to its nose. |
| B1–B3 | **The first turn (4.92 s):** it does not out-muscle the engine, it out-gears it. | A small amber arrow at the starter against a thick iron one beside the ring; the little gear in the big ring; ten of its teeth painted one by one, then the ring's hundred and thirty on a counter. |
| C1–C3 | Thirteen to one, and once more inside. | The ring's hundred and thirty teeth told off in thirteen tens round the little gear; three planets round a sun, seen along the shaft; a needle that climbs to the sixth mark. |
| D1–D3 | **Problem 1:** first the teeth have to meet, and they mostly meet head-on. | The gear sliding up to the ring and stopping on its face, seen from the side it goes in; the 0.4 mm between two flanks as a dimension whose lines stand on the two teeth; ten tries, the first three slow, seven of them stopped by a tooth, three let in. |
| E1–E4 | **Fix 1:** keep pushing, turn, drop in, screw home. | The plunger drawn in and the lever pressing the spring behind a gear that cannot move; the contact shut and the current's arrows running, the armature starting; the gear dropping into a gap; the shaft's helix driving it to its stop. |
| F1–F3 | **Problem 2:** the engine fires and drives the starter. | The ring's teeth going into a blur, the amber arrows giving way to red ones the other way round; the red ones reaching the motor; the rpm needle past its red mark. |
| G1–G3 | What that means, and why switching off is no help. | A hundred ticks a turn, five turns a second of film; two needles on one scale, the idle's hardly off its stop; the contact opening and the current gone, the teeth still in mesh and the red arrows still there. |
| H1–H3 | **Fix 2:** stop fighting: a clutch that locks one way. | The clutch sliced across: six rollers in six ramps; they run into the narrow ends and the inner ring is taken along; they roll out, and the inner ring runs free. |
| I1–I3 | Letting go. | The switch's bridge springing off its contacts by itself; the solenoid's contact opening; the return spring pulling the gear out of the ring. |
| J1–J4 | The names, and the question again. | The little gear, the ring, the open clutch, each with its card; the car from the first frame, idling. |
| J5–J7 | It out-gears it, then lets it win. | The whole train with its amber arrows; the rollers rolling free; the first frame's car, cranked again. |

## Decisions

- **Script.** Ten lines, 174 words, as the source package gives them; no word changed. The captions carry a comma where the package has a dash (`build_audio.spoken_text`).
- **Voice.** Andrew (edge-tts) at −8 %, take 1 (run 52893077082): 56.59 s, 184.5 words a minute, 1,358 frames, no trim. Later the voice is to be swapped for ElevenLabs' Christopher; that account is blocked on a payment now. If his words fall where these do, only the sound is changed (`-c:v copy`); if they do not, the cut is timed again.
- **The clock, on the recording's own words.** The second line starts at 4.915 s (asked: 4.0 to 6.0), "out-gears" at 6.617 s. Of seconds 4 to 10, 76.7 % bring something new (asked: 60 %). "Pinion" falls at 83.1 % of the film, "ring gear" at 84.8 %, "overrunning" at 86.8 %.
- **34 shots, 36.1 cuts a minute**, 87.7 % of the film in close-ups (the first and the two last looks at the car are the wide ones).
- **Names.** Pinion, ring gear and overrunning clutch are not said, written or carded before the tenth line. Until then the lines say teeth, steel and rollers. The files of this package use the names; the picture does not.
- **The car is this film's own.** The brief allowed the pinned CC0 sedan; it is a box with flat doors, and as the first frame of a film about a real car it read as a toy. `starter_pinion_car.py` draws a small five-door hatchback of no make, in five modules: the body (`_body`), what is inside it (`_cabin`), its yard and house (`_yard`), the knife that cuts them (`_cut`) and the list of them all (`_car`). No badge, no plate text. The renderer still takes `--source` (the workflows pass it) and does not open it.
- **What makes it a car and not a toy** (the first review of the stills, 2026-12-31). The shut lines are cut into the skin: grooves 4 mm wide and 6 mm deep with a floor, rounded lips and a breath of dirt along them, the bonnet's one curve. The lacquer has an orange peel (Coat Normal, 400 waves a metre, 0.024 mm, strength 0.09), roughness 0.05, dust and dried drops. The glass is glass: transmission 1, IOR 1.5, a pane 4.5 mm thick, 3.5 mm inside the skin, in a rubber 11 mm wide; behind it stand two seats and a bench, a dashboard, a wheel, a mirror and a lining (`Car cabin`), which clear with the skin. The lamps have a bowl, a projector's lens, an amber bulb and a clear cover, and shine at 2.5 and 1.5 (9 and 5 before). The grille is a net of six-sided cells, 32 and 34 mm deep, with chrome strips; there are fog lamps, a plate in its frame with two bolts, handles in their dishes with a lock, indicators in the mirrors, wipers with arm and blade, wheels with nuts, valve, caliper and disc.
- **The house and the drive have seen weather.** The render is a third plain colour and the rest its own scan, with runs under the sills and the gutter, hair cracks, an old mend that has all but run out and splashed earth at its foot; the windows stand 11 cm deep in the wall, with curtains behind clear glass; the door has a frame, a handle and a lamp; the tiles are laid half a tile over from row to row; the drive has two tracks, an oil stain, joints and moss at the kerb; the hedge is leaves. No two faces of a mesh lie in one place (`test_nothing_stands_twice_in_one_place`).
- **Under the skin** stands what stands there in a car: two rails, a subframe, lower arms, struts with their springs, a radiator's frame, a bumper beam, a bulkhead with a brake servo, a battery. The lamps go out with the skin.
- **What a shot shows is one list.** `starter_pinion_timeline.MANIFEST` names every object of every shot. `starter_pinion_sim.pose` places exactly those, the renderer switches every other object off by it, every frame's record carries what was really on (`shows`), and the assembly compares the two (`parts_list`). A part of another shot cannot stick into a picture (EP.81's third review found one).
- **The cutaway is cut in the mesh.** The near half of every housing is gone (`starter_pinion_geom.sector`), its cut faces are faces, bright and matt with one way of saw marks. Turning parts stay whole. The clutch has a window that stands still while its pockets turn past it.
- **Numbers drawn.** 10 and 130 teeth, 0.4 mm between their flanks at the part's own size; sun 12, planets 24, ring 60 teeth: 1 + 60 ÷ 12 = 6, the top of Bosch's range. The bench is built 2.5 times life size; in the car the same meshes stand at life size.
- **Slow motion.** An engine cranked at 150 rpm, drawn 55 times slower: 0.246 of a tooth a frame for both gears, never over a quarter, or they would seem to stand or run backward (`no_strobe`). The two gears' name shots run at four tenths of that. Beside the cutaway the shutter is a fifth of a frame, as high-speed film has it, so a turning tooth keeps its edges; the car keeps the realism layer's own. What is faster is not drawn tooth by tooth: the armature and the planets become smooth bodies, and from "fires" on both gears' teeth dissolve into a haze.
- **What hangs together is worked out from the parts** (`starter_pinion_sim`): the lever's angle and the plunger from the collar, the contact bridge from the plunger, the drive's turn on the shaft from the helix, the planets from the sun, the rollers from their ramps. Nothing is simulated, and nothing that moves is random (the lawn's blades are strewn once, from a fixed seed).
- **D3's ten tries** are a fixed row: hit, hit, gap, hit, hit, hit, gap, hit, hit, gap. Seven and three, a diagram of Bosch's figure. The first three (a tooth, a tooth, a gap) are given 6.9 frames each, so that the gear is seen to stand three to four frames against the tooth; the other seven share what is left. A red tick for a hit, an amber one for a gap, no figures.
- **F: the engine fires.** No flame, no smoke, no spark. The ring runs away into its blur, the arrows change colour and way and swell 2.5 times a second (never three), and the side of the starter that faces the engine is lit warm by a lamp the camera does not see: a diagram's glow.
- **G3: switched off.** The contact opens and the blue arrows go, all along the cable, because the drive has let the lever come back by 4.6 mm; 8.4 mm of the teeth are still in mesh, and the red arrows run on.
- **I1: nobody turns the key.** The switch is seen cut open from its back. Its bridge springs off the two contacts by itself; there is no key, no hand, no person anywhere in the film.
- **G2's two needles read one scale.** Both dials run to 30,000 and a little over; at idle (1,000 rpm) the small one stands at 0.032 of its way, 8 degrees, the starter's at 0.95, 248 degrees: thirty times. The gate asks for 25 to 43 (30,000 over 1,200 and over 700).
- **Counters and dials carry ticks and needles only.** All figures are on the cards: `30,000+ RPM`, `13 : 1`, `3.3–6 : 1`, `0.4 MM PLAY`, `70% HEAD-ON`, `HELICAL SPLINE`, `30,000+ RPM` again, `500 TURNS / SECOND`, `≈ 30× IDLE`, `PINION`, `RING GEAR`, `OVERRUNNING CLUTCH`; seven of them with the brief's second line (`starter_pinion_timeline.SUBLINES`), which names whose figure it is. `13 : 1` leaves on "inside" and `OVERRUNNING CLUTCH` on "so": neither stands over the next thing (`shot_plan.md` had asked for both to stay, and is changed with it; the ratio's second line reads `ABOUT 130 : 10 · BOSCH`, as Bosch has it).
- **What shines.** The torque arrows (amber), the current's (blue), the back-drive's (red), the dimension line and the needles; and, declared, the car's own headlamps. Tooth, ratio and try marks are paint. An arrow grows out of a point, and none of current runs without a current.
- **Light.** One real sky and its sun for the driveway and for the workshop (its door is open behind the lens), a broad fill on the lens's side, a lamp behind the subject for an edge (61 W at a metre; 9 in the drive, where the sun draws the edge, and 32 in the planets' two shots, where it looks at the plate: `EDGE`). What the lens itself sees of the sky goes through a filter (a clear blue, no violet over the hedge); what lights the film is the sky as it is. The driveway's shots hide the workshop, the bench's shots hide the driveway. The clutch's slice is turned to the open door, so that the workshop stands behind it and not the sky.
- **The detail package.** From `DG`: ball and roller bearings, coil springs, hex bolts, a nut and washer, socket screws, snap rings, the braided cable and its clamp. From `DL`: cast iron (housings, bell housing, engine), turned steel (shafts, clutch, flywheel, laminations), tempered steel (both gears' teeth, rollers), plated steel (case, bolts, springs, lever), aged brass and bronze (commutator, windings, terminals), sawn steel (every cut face), old rubber (boot, tyres), braided hose (cable). From `DD`: the garage, without its trolley jack (its bright handle stood behind a card). `DL.obj` keeps the cable's weave on it. The package itself is not changed.
- **`look.steady()`** runs over every material of the scene after the realism layer (`build()`): each metal's roughness stays on its own side of 0.274, where Cycles changes how it hands on colour. Plastics, paint, glass and ground have no metal in them and need nothing; the detail materials bring it along. Of the rest it takes hold of two, the alloy wheels and the dials' cases.
- **The graphics card.** `gpu_guard.guard_after_reset` is the last step of `build()`, `gpu_guard.force_gpu` runs again in `main()`, and with `--require-gpu` a machine without a card stops with exit code 1 before the first frame. Every record carries `gpu_guard.device_record`. No card was rented in this round.
- **The full render cannot start by itself.** Three locks in the workflow: no push reaches the film (its request and the verdict are not among the push paths, and `plan` stops a push that asks for it); `EP83_CI_CPU_FILM` is `deny`; and the first step of each film job is a gate that fails closed on the event, the tick, that setting, the request alone in HEAD and the verdict alone before it. GitHub gives a job's `if:` no `env`, so `plan` hands the setting on as an output and the gate reads it itself. The half-size silent review still starts from its own request file, later.
- **The loop.** The last frame is one frame before frame 0: the same lens, light and lamps, the body one step back on its own swing. It heaves in 24 slow and 288 quick cycles over the film and rolls at half the quick beat, whole numbers all, each at its end in frame 0: the first picture is sharp. From the last frame to the first the car moves 3.66 px, and from the first to the second as much.
- **Captions.** One to four words, a number kept with its unit, the parts' names never parted, at most two rows, low in the picture. `starter_pinion_overlay.caption_check` fails a dash, a row over 900 px as drawn, a missing word, or a hidden name before the last line. Widest row: 865 px.
- **Not claimed.** That every starter has 10 and 130 teeth, or planets; that a start spins the motor at 30,000 rpm (the engine *would* drive it there); that seven in ten holds for every car; that switching off keeps a starter turning; that every starter has two springs, or this clutch; any current, force or torque; that this car or this starter is any maker's.

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `starter_pinion_assets.fetch()`, never committed. URLs: `starter_pinion_assets.url(name)`. Earlier films pinned the same files (`tanker_assets`, `sync_assets`).

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `asphalt_02_diff_2k.jpg` | the driveway | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | the driveway | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | the driveway | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `concrete_floor_worn_001_diff_2k.jpg` | the workshop's floor | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the workshop's floor | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the workshop's floor | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
| `withered_grass_diff_2k.jpg` | the lawn (its light and dark, laid out in two greens) | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `withered_grass_nor_gl_2k.jpg` | the lawn (its light and dark, laid out in two greens) | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `painted_plaster_wall_diff_2k.jpg` | the house's render | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |

## Sound

Made in `starter_pinion_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. 72 sounds; the mix stands at −15.1 LUFS with a true peak of −2.2 dBTP, the voice alone at −16.3 and −1.4; no word of the recording is less than 6 dB over what lies under it.

| Shot | Heard |
|---|---|
| A1-hook | the starter's cranking whine climbing, the engine turning over, morning air |
| A2-dive | a whoosh into the cutaway, the crank running on underneath |
| B1-muscle | a low engine hum, the gears' whirr |
| B2-gears | the gears' whirr |
| B3-teeth | ten ticks, then the counter's climb and a click as it fills |
| C1-ratio | thirteen quick ticks and one low one |
| C2-planetary | a finer gear whine |
| C3-six | the ratio needle's tick, a low tone |
| D1-meet | a slow slide, a clack as the teeth meet |
| D2-play | a clear ping as the dimension line closes |
| D3-headon | seven hard clacks and three soft slides |
| E1-solenoid | the solenoid's thunk, a spring pressed together |
| E2-turns | the contact's clack, the motor spinning up |
| E3-drop | a click and a spring's snap |
| E4-helix | a screw's slide, a clunk as the teeth are home |
| F1-fire | the engine catches: the cranking whine is cut and the revs rise |
| F2-drag | the motor's whine climbing |
| F3-30k | the whine at its peak, a hard tick as the needle stops |
| G1-500 | a blur of ticks |
| G2-idle | two tones, a low one and a high one |
| G3-switchoff | a switch's click, the current's hum gone, the whine still climbing |
| H1-clutch | a small spring's ring |
| H2-lock | the rollers' zip into their jam, a clack |
| H3-free | the rollers' zip out, a light free whirr |
| I1-letgo | the switch springing back |
| I2-cutout | the contact letting go, the plunger's clack |
| I3-spring | a spring's twang, the drive's slide home, the gear running down |
| J1-pinion | a small ping with the name |
| J2-ring | a small ping with the name |
| J3-clutch | the reveal's sting on the last name |
| J4-how | the crank, then the engine idling, morning air |
| J5-gears | the gears' whirr |
| J6-win | the rollers' zip out, a free whirr |
| J7-loop | the crank's whine starting again, into frame 0's own |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-31** (a quarter of full size, 6 samples; opened one by one: 0, 80, 112, 139, 212, 345, 360, 520, 725, 1006). Seen and put right: the ring's temper colour was violet (its peak is lower now), the bell housing looked like rusty sheet (aluminium now), the lawn was yellow (greener), the dials stood on posts that ran through the gears (they hang on side arms where they have to). The sky side of the workshop is out of focus behind the clutch's shots; it stays.
- **Clipping and contact, measured here** on all 35 stills before the first request: eleven pairs of parts crossed and several seats stood open in the first build (the front half's brushes, the roller springs, the bearings' bores, the engine's stand). Put right in the dimensions, measured again: no clip, no gap.
- **Still check, take 1** (run 52922071684, `bd3da3e`): five of six passed. say_show: on "spins" the engine was asked to be seen half and more while the car's skin still stood before it. What happens on that word is the skin clearing, so the claim is the car's now; the engine is asked for on its own word, 0.8 s later. The motor's start in E2 was put in phase with its planets in the same round, and its gate reads the first step instead of the angle.
- **Between the stills.** The still check looks at every twelfth or twenty-fourth frame, so the renderer's own clip and seat checks were run here on bare meshes too: every seventh frame of the film (194), all 51 of D3, a dozen of the dive. Three things came out of it. The car's frame rocked and the engine that hangs in it did not (0.9 mm of air at 85): it rocks with the car now, less as the lens comes near. In D3 a try began to turn while it was still half in the ring (481): it turns only once it is out, and a test now holds the two gears' teeth against each other on every frame of the film. Equal poses did not compare equal (a zero's sign), so that nothing was ever reused: a frame of the dive takes 8 s to check instead of 16.
- **Still check, take 2** (run 52925442395, `6076f8f`): PASS, all six.
- **Local probes** of 25 more frames (a quarter of full size, 6 samples; nine of them with the film's own cards and captions on). One thing put right: the teeth had so much temper colour that both gears read as brass. A breath of straw is left, the teeth are steel, and the amber paint on ten of them stands out.
- **No graphics card, `--require-gpu`** (real Blender on this server, no card in it): the renderer stops with exit code 1 before its first frame, after building the scene, and writes nothing; the same with `--film-light`.
- **The release, line 9.** The engine has been running since line 6, but in I2 and I3 its ring stood still and the shaft was wound backwards by the helix. Now the ring turns on at the slow motion's pace and drives the teeth it is in, the clutch lets them run ahead, the shaft coasts once its current is off, and the little gear runs down after it has left the ring. The gates of both shots ask for it, and four wrong versions fail them.
- **Sound against picture.** Six sounds were placed by the clock and not by the movement: the return spring was heard half a second before it pulled, the solenoid's spring before the plunger moved. A movement's sound now starts with the movement and lasts as long; a test holds it to two frames. The mix was built again: -15.1 LUFS, -2.2 dBTP, no word under 6 dB. Nobody has listened to it.
- **Between the stills, once more.** Another every-seventh-frame scan from 118 to the end (178 frames): one crossing, in I1 at 1035. The switch's bridge had square corners that turned a quarter of a millimetre into its contacts. Its ends are round about the shaft now; 57 frames of the changed shots and eight of I1 were measured again: none.
- **Review stills, take 1** (run 52926974706, `74975ba`: 213 frames at half size, 32 samples; both sides of every cut, every key still, every third frame of D3). Every key still was opened with the film's cards and captions on, and both sides of every cut. The cuts hold their picture, the last frame meets the first. Seen and put right: the lawn in the first frame was a flat mustard yellow (green now, its near corner blade by blade); hair cracks ran across the little gear's face from every tooth's foot (a strip of the mesh had no width); the gears' teeth were smeared in the shots that name them (shorter shutter, slower turn); the clutch's slice stood half before the sky (it faces the workshop now); a rod in the workshop crossed the "÷" of G1's second line; the switch's wires were bent like pipes. Ten probes at three tenths of full size show each of them put right.
- **Still check, take 3** (run 52933176520, `0247f60`, before the new nose): PASS, all six (no_clipping, no_floating, opening_hook, part_visible, say_show, realism); 35 stills without a crossing or a gap.
- **Review stills, take 2** (run 52933229592, `941b974`: 247 frames at half size; the first list and every third frame of I2 and I3, every fourth of H2 and H3). The key stills opened again with cards and captions, the release and the clutch step by step: the contact opens and the arrows go, the lever swings, the gear leaves the ring while the ring turns on; the rollers run into their narrow ends under the amber arrow and out of them under the red one. One thing was left in the first frame: the car's nose was a single bent face with a hundred and thirty corners, drawn in waves with a hard edge round it. It is a net of its own now, a little rounder, with the dark sill carried round it; a close look at frame 0 shows a smooth nose and straight grilles, and 20 frames of the car's shots were measured again: no crossing, no gap.
- **Still check, take 4** (run 52938773087, `8d7b009`, with the new nose: the final code): PASS, all six again; 35 stills without a crossing or a gap.
- **Review stills, take 3** (run 52938783429, `b37b535`, the final code: 67 frames of the car's shots at half size). Opened: the first and the wide shot with card and caption, the dive in steps of five frames, the loop's two ends. The nose is smooth, the headlamps dip once at 9, the skin clears, the engine stands on the car's frame, the starter opens from its far end, and 1357 meets 0. The car stands in no other shot, so take 2's pictures of the rest are those of the final code too.
- **The whole test suite** on the final code, here: 2,889 passed, 6 skipped. Nobody has played the film (there is none yet, only stills) or listened to the mix.

### R2: the first level C review of the stills (2026-12-31 to 2027-01-01)

**Level C 1차 스틸 검수: 반려 (필수 17건, P0 9 · P1 8).** The 270 stills of `860a1b9` were turned down: the car, its glass and its house read as a game's, one shot (G2) did not say what it should, two cards stood over the wrong thing, and five meshes had faces or springs where none can be. Pictures only: script, recording, word times, the 34 shots' borders and lengths, and every shot's list of parts are what they were. "Before" is take 2's or 3's still, "now" take 5's, both at 540 x 960, measured the same way. (The first numbers in this table came from a quick scene of its own that had neither the film's edge lamp nor its samples: darker by a seventh, and its noise counted as detail. They flattered the new pictures and are gone.)

| No. | What was found | What it is now | Measured |
|---|---|---|---|
| 1 | no orange peel | Coat Normal: 400 waves a metre, 0.024 mm, strength 0.09, over a slow swell; coat 0.05, dust 0.55 | what is left on a flat piece of bumper when its curve is taken away: 0.54 to 1.47 (EP.82's bed, the same way: 0.64 to 1.02) |
| 2 | black ribbons over the paint | grooves in the skin, 4 mm wide, 6 mm deep, with lips and a floor; the bonnet's one curve | door gaps 16 % and 16 % darker than the paint beside them before, 21 % and 24 % now |
| 3 | two white discs | bowl, projector, amber bulb, clear cover; light 2.5 and 1.5 (9 and 5) | pixels over 250 in the lamp's box: 227 to 9; in frame 0: 588 to 194 |
| 4 | flat plates | nets of cells 32 and 34 mm deep, chrome strips, fog lamps, a plate in a frame with two bolts, no letter on it | opened at full size |
| 5 | painted-on glass | transmission 1, IOR 1.5, 4.5 mm, 3.5 mm inside the skin, in 11 mm of rubber; seats, dashboard, wheel, mirror behind it; `transmission_bounces` 6 | the windscreen's spread of light 4.6 to 35; within 6 levels of its middle 84 % of it before, 17 % now; six in ten rays through it meet the cabin |
| 6 | a plain wall | a third plain colour, runs, hair cracks, a patch, splashed earth; frames 11 cm deep in the wall, curtains, clear panes | the wall's own detail on a flat piece (40 x 40 px): 0.70 to 1.81 |
| 7 | black strip and squares | the frames stand inside their openings, no two faces in one place, in any mesh of the car's set or the bench's | the detector: 0 pairs (745 were found in the first new house) |
| 8 | bare finish near the lens | handles in dishes with a lock, indicators, wiper arm and blade, wheel nuts, valve, caliper, ribbed tyres, door with frame, handle and lamp, leaves for a hedge, tiles laid over, tracks, oil, joints, moss | the drive's detail 6.1 to 7.4, the hedge's 13.3 to 15.6; frame 0: light 123.6 to 116 (EP.82: 111), fine detail 7.8 to 9.0 (EP.82: 7.7) |
| 9 | a parked car | the body swings 2.1 times as far, at rest in frame 0; the lamps go to 0.07 | the lamps' swing 3 to between 5 and 7 px each way; the lens in frame 9: 203 to 121, 40 % down (5 % before), read off the review's own pictures by `silent_review.lamp_dip` |
| 10 | a black hole in F1's shaft | the blurred gear's neck lies 0.05 mm, its end 0.02 mm inside the real one | 0 pairs of faces in one place (216 and 780 before) |
| 11 | black strip and squares in the housing | its walls no longer share a plane | 0 (four patches, up to 299 mm2, before) |
| 12 | springs in the air | in the slice they stand inside its two faces, every pocket has its seat | each of the twelve within 0.121 mm of its wall and its roller (1.24 mm before) |
| 13 | G2: 1.14 times | both needles on one scale | 0.0317 against 0.95: 30 times; the gate asks for 25 to 43 |
| 14 | `13 : 1` over the planets | it leaves on "inside"; second line `ABOUT 130 : 10 · BOSCH` | frames 236 to 259 |
| 15 | `OVERRUNNING CLUTCH` over the car | it leaves on "so" | frames 1168 to 1203 |
| 16 | an engine on two bars | rails, subframe, arms, struts, a radiator's frame, beam, bulkhead, battery | under 12 % of the starter hidden from 81 on |
| 17 | a flat grey arrow | a casting 26 mm thick with turned edges, beside the ring | under 10 % of ring and engine hidden |

**The review's recommended and minor items.** Done: D2's two lines stand on the teeth's own edges (24 px of 1080 beside them before, under 2 now); D3's first three tries are slow; C1 tells the ring's teeth off in tens; the current crosses the contact on the face the lens sees, and goes with the current all along the cable (G3, I2, E2); no scrap of an arrow at the start of a shot; the red arrows swell 2.5 times a second, not four; D1, D3 and E3 are seen from the side the gear goes in, where the ring's teeth and gaps face the lens (D3's board of tries hangs under the gears now, before the dark floor); I3 keeps the ring in the picture; the plates behind the gears are die cast, not sand; the sky over the hedge is blue; three words the say-and-show list had missed ("heavy", "out-muscle", "live"). The other two new tests it asked for are there (faces in one place, spring by spring). Not done: F1 without its engine, G3's small gap, I1's switch, J4's three seconds of a standing car, E4's helix without the gears; F3's second line stays as the source package scopes it.

**Seen on the way and put right.** The car's lining ran through the rear tyres and a long shaft through the engine's plate (the clip check found both). The camera's three degrees of roll in the car's shots had been declared and never drawn: declared as nothing now, so that what is predicted is what is drawn. 41 faces of the cut skin had a corner twice, and Blender hung on them.

**`shot_plan.md`** (the source package, outside this repository) is changed with it: rows 6, 7, 30 and 31, the two cards' spans and the ratio's second line in section 3c, the ratio ring.

**What take 4's stills showed that the probes had not, and what was done.** Five things this round had brought in itself, and one it had left. The old oil stain mirrored the sky as the lens came in low over it: a white smear at the lower left from 59 to 70 (everything on the drive is dull now). The plate behind the planets was burnt out over 2 % of the picture in C2 and C3, 1 % before the round: the lamp behind the subject looks straight at it (32 W there instead of 61; a duller, a little darker plate). The wall's mended patch had ruled edges (it has run out into the render now). The frame under the skin was one even grey (road dirt on it now). With the words laid on the stills, D3's board of tries stood 25 px of 1920 deep in the captions (it hangs between the gear and the words now, a little smaller: 15 px and more from both, all 51 frames without a crossing or a gap). And the same lamp had always left the car's roof white, as the first review noted twice: in the open it is 9 W now, the sun does the rest. Probes at 0, 62, 65, 112, 224, 260, 305, 347 and 496: no smear; pixels over 250 in 305 from 16 in a thousand to 0.3, in 65 from 2 to none, in frame 0 from 327 to 196 (588 in the first review); frame 0's light 116 (EP.82: 111).

**Tests.** The episode's own file grew from 366 to 541; seventeen findings, each held by a test. Here, on `01077cd`, the rest of the suite: 2,523 passed, 6 skipped; the episode's own 541 on the final code.

**CI of this round.**

- **Tests**: every head from `2b4a962` on passed (53018340040, 53047718685, 53049532312, 53050685600, 53065321903; `17a7250`, the final code: 53073244410). The round's first two commits fail on their own: `7a911c1` (53018321988) names a module that came one commit later, `ad1bce7` (53018331564) came one commit before its tests.
- **Still check, take 5** (run 53054039834, `b595c9e`) and **take 6** (run 53067628310, `8bcd81f`): PASS, all six, 35 stills each without a crossing or a gap. Before the first of them the same look here at every 24th frame and at each shot's first and last (122 frames): none.
- **Review stills, take 4** (run 53055732392, `b9f1d1c`: 340 frames at half size, 32 samples): its own six checks passed (opening_hook, loop, lamp_dip, no_clipping, no_floating, parts_list). All 34 shots were opened; what they showed is above.
- **Review stills, take 5** (run 53069422976, `9242cdb`: 259 frames, every shot, both sides of every cut): the same six passed. The drive's stain is a dark stain from 59 to 72, the roof keeps its blue, the plate behind the planets has 0.3 pixels in a thousand over 250 (20 in take 4), the frame under the skin is a used car's.
- **Still check, take 7** (run 53076262834, `13ac1ca`, the final code): PASS, all six (no_clipping, no_floating, opening_hook, part_visible, say_show, realism); 35 stills without a crossing or a gap.
- **Review stills, take 6** are what the commit after this one asks for (113 frames of the final code: D3 whole, the opening's first second, the loop's two ends and every key still), because D3's board moved after take 5. These lines were written before they were back; what they say is in that run's own report.
- **From one frame to the next** (0 to 23, each patch's own movement taken out) the picture changes by about what it did before, or less: front door 2.9 and now 3.0 of 255, rear door 3.5 and 2.4, bonnet 11.1 and 6.1, drive 3.0 and 3.3. That is arithmetic on stills, not somebody who has watched it.
- **Nobody has** played the film (there is none yet, only stills) or listened to the mix. Full-size texture at 64 samples, a graphics card, and whether paint, hedge and tiles shimmer in motion are still unseen. No card was rented: $0.
