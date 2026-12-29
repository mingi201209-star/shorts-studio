# EP.79 · Why Manual Gears Don't Grind (Synchronizer)

한국어 가제: 「기어가 갈리는 걸 막는 황동 링 — 싱크로나이저」

Branch `ep79-synchronizer` from `ep77-torque-converter` at `740d25ec`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.77's garage and package, EP.75's worn concrete, EP.74's real sky and scanned maps.

**First frame:** a synchronizer with a double cone sawn open, large in the picture: the gear turning twice as fast as the shaft, the brass ring pressed over the steel one on its cone, the sleeve stopped on the ring's teeth. Card `0.27 SEC`.
"A brass ring can match a spinning gear in 0.27 seconds, before the teeth can grind." The last two shots are the same picture: the needles meet on "0.27 seconds", part again after the last word, and end one frame before frame 0: "what stops the grind" runs into "A brass ring".

[Script](../../examples/episodes/ep79-audio/plan.json) · [Sources](../../examples/episodes/ep79-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: two speeds, matched before the teeth touch. | The double cone, the unit the 0.27 s was measured on. Two needles apart from frame 0, the sleeve stopped on the brass ring; on "seconds" the needles run together in 0.27 s. |
| B1–B3 | **Fails:** the gear spins at another speed than its shaft, so teeth shoved together clash. | Gear and shaft at two speeds with no ring between; two rows of teeth going by each other, the sleeve's wall open; the sleeve thrown back by one tooth after another. |
| C1–C3 | **Fix 1:** a brass ring on the gear's cone. | The ring going home on the cone; the gear's needle dragged down to the shaft's while the cone's skin turns straw; the ring by itself. |
| D1–D4 | The ring also holds the teeth back. | The sleeve coming up and stopping, its wall open; the ring dragged round and its roofs under the sleeve's; the ram driving the fork's rail on, the fork's arm bending and the sleeve no further, the cone's skin violet; the needles still apart. |
| D5–D6 | Speeds match, and it lets go. | The needles meet, then the ring turns back, then the sleeve goes through its teeth and home over the gear's. |
| E1–E2 | **New problem 1:** low gears need more grip. **Fix 2:** a steel ring between the cones. | A gear marked `1ST` on its sawn face, its cone hot, its needle coming down too slowly to meet the shaft's; the bright steel ring sliding all its way onto the darker cone, then the brass one closing over it. |
| E3–E5 | Measured on a rig: five times the spinning mass, 0.27 s. | The unit between a motor and five plates on one shaft, seen from the side; the five beside one plate as large round as they are; the needles meet while the timer's hand runs to its mark; the steel ring by itself. |
| F1–F2 | **New problem 2:** what kills the ring is a clutch that does not let go. | A plate clutch cut open, shut, turning as one; on "fully" the plate lifts by just under half of its gap (0.45) and no more, and the disc and its shaft turn on with the engine. |
| F3–F5 | It needs its gap, or the shaft drags and the ring grinds away. | The plate lifts the whole way, the disc stops, then the engine, and a feeler blade comes down into the dark gap; the plate back against the disc and the shaft dragged along; the sleeve hammering on the ring, its teeth going blunt, curls of brass breaking off and falling. |
| G1–G4 | The parts, the number, the name, and back to the first picture. | The brass ring, the steel ring, then the opening's own view: the needles meet on the number, the card `SYNCHRONIZER`, and the needles part again into frame 0. |

## Decisions

- **Script.** 7 lines, 166 words. Take 1 of the package's 171 words ran to 62.3 s with the loop's tail. By the package's own order of cuts line 6 lost "air" and line 2 lost "In a manual,". Review 1 found two lines that said more than their sources: line 1 now says the ring *can* match a gear in 0.27 s (a rig measured it, line 5 names the rig), and line 5 says "Low gears need more grip" (Schaeffler: multi-cone systems are "preferably used" there), not that one cone is not enough. Its dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`).
- **Voice.** Andrew (edge-tts) at −8 %, take 3 (run 52330390243): 58.67 s, 170 words a minute, 1,408 frames. Pauses inside a line are cut to 0.10 s, 1.2 s run on after the last word. Later the voice is to be swapped for ElevenLabs' Christopher; that account is blocked on a payment now. If his words fall where these do, only the sound is changed
  (`-c:v copy`); if they do not, the cut is timed again.
- **The cutaway: a quarter, not a half.** The package asked for a half cut and for turning parts that stay whole. With the near half gone no tooth would be left in front to be seen turning, so only the near upper quarter is out of the picture (`sync_set.sawn`). The section above the shaft is the same as in a half cut; below it whole teeth turn. The shaft is not cut,
  as in a section drawing. The sawn faces are thin plates that slide with their part and do not turn.
- **The window.** In B2, B3, D1 to D5 and F5 the sleeve's wall is left out in front too, or nobody would see teeth meet inside it. Below, the window ends in the wall's own sawn face.
- **Which unit.** The 0.27 s belongs to a double cone, so the opening (A1, A2) and the answer (G3, G4) are on the double cone. B to E1 use the single one: that is the part they explain.
- **The answer.** G3 opens with the needles apart; they meet on "0.27" in 0.27 s. In G4 they stay together while it is said, and part over 0.9 s after the last word, so that the last frame is one step before frame 0 in every number. That parting is the loop's, not a claim.
- **The push (D3).** The sleeve must not move, so what gives is the fork: the ram drives the rail 5 units on, and the arm between rail and sleeve bends by as much. Seen from 32 degrees up, over the sleeve, where rail, arm and ring are in one picture. A real fork gives far less. D4, E1, F5 and G1 hold the same load; in D5 the arm springs back as the sleeve goes through.
- **The angle.** The opening stands 20 degrees round from straight in front, not face-on: from straight in front a wheel on this shaft shows no turning face.
- **29 shots, not 28.** "Five times the spinning mass, in 0.27 seconds" takes 4 s to say, over the 3.6 s a shot may last: E4 is the plates, then the dial and the timer. A2 starts on "seconds", so that the needles meet while the number is said.
- **C3 and E5** show the ring by itself, on two rollers. In C1 and E2 the hub, the sleeve and the ring stand off along the shaft first, and in E2 the steel ring comes 14 units along the cone in half a second before the brass one follows; in a gearbox the rings move about a millimetre.
- **Spin.** Slow motion. The gear turns 4.202° a frame and the shaft half of it, whole teeth over the film, never more than 0.4 of the way to the next tooth (12.41°), or it would seem to turn backward. Shots that look at teeth closely are slower still.
- **Teeth meet by their own shape.** How far the sleeve gets is worked out from the roofs (`sync_sim.blocked_at`, `clash_at`): B3's throwing back and F5's hammering are that number, frame by frame. F5's ring is thrown back 1.5 degrees six times a second: any faster and 24 frames a second would only show it shaking.
- **The low gear (E1).** `1ST` is engraved in the sawn face of its gear: three letters 12 units high, drawn as outlines (`sync_geom.gear_mark`; no font), filled with black and 0.04 proud of the face, so that the two never lie in one plane. It stands with the cut face and does not turn. It is the only thing written on a part, and only E1 shows it (`engraved`, `sync_sim.ENGRAVED`): the other shots stand as they were reviewed. The gear's needle comes down by 0.15 of the dial in that shot (0.03 was not seen).
- **Dials.** Two needles, strokes and a red band between; the timer has one red stroke. No numbers. Black is the gear, blue the shaft. The needles meet in 0.27 s of film time because the rig's did; the dial does not measure the cutaway.
- **The two inertias** (0.9 and 0.17 kg·m², 5.29 times) are drawn as plates of one radius: five of them on the rig's shaft, 23 units of steel in all, and one of 4.34 beside it. Two discs of one thickness had the same ratio in their radii (60 to 39.6) and looked like less than one and a half times (review 1). The single plate is only there for E4's comparison. E3 looks from the side (8 degrees round), E4 from 40.
- **The clutch.** F1 to F4 look from the engine's side (17 to 22 degrees), where the plate's working face can be seen through the gap; from the other side the gap was black between two black walls (review 1). F2 stands low, 20 degrees round: the plate, the friction disc's hub and the shaft's splines are in one picture, so that both the lift (16 pixels at the plate, over 30 at the release bearing) and the turning can be seen. A lamp the lens cannot see stands in the slot, as daylight through the cover's windows would, only as wide as the gap is open; it is dim (`GAP_LAMP` 0.12), so that the slot reads as a dark gap with walls. At 1.3 it came out brighter than the steel beside it, like a white plate (review 2). The feeler comes down from above at 45 degrees, so that it covers neither the disc nor the gap, and only once nothing turns.
- **The worn ring (F5).** The ridges of its roofs are ground to flats 1.1 units deep, and eight curls of brass break off, go round with the ring until they do, then fly outward and fall as rigid bodies, in the film's slow motion. They are the only things in the film that may be in the air (`sync_sim.free`).
- **Heat** is steel's temper colour, straw to bronze to violet, on the cone and 1.5 units into its sawn face. Nothing shines by itself, and there are no sparks.
- **Steel is grey, brass is yellow.** The sleeve is plain dark steel (it was blue), the cone darker than the steel ring that slides over it, and the oil on it has no colour of its own (amber made it look like the brass ring).
- **The lamp behind the subject** (`rim_w` 61, the tier's floor is over 60) does not light the gear, its cone, the clutch cover and the flywheel (`RIM_OFF`): it burnt their teeth white.
- **Oil** is a still film in the materials. No fluid simulation.
- **Nobody is in the picture.** The sleeve is moved by a fork on a rail and a ram, the clutch by its release bearing, the feeler blade by a carriage on a slide.
- **Captions.** One to four words, a number kept with its unit, the parts' names never parted, at most two rows. `sync_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word.
- **The graphics card.** `force_gpu` runs at the end of `build()` and again in `main()`, whatever the profile, and takes OPTIX, then CUDA; without a card the CPU keeps the work. Every frame's record has `device` and `cards`. On a rented card the film is rendered with `--require-gpu`: no card found, and it ends with exit code 1 before the first frame instead of falling back to the CPU. The assembly's `devices` gate fails a frame without a device, a GPU without a card's name, a CPU beside a card, two devices or two kinds of card in one film, and a film off another device than the planned one (`--device`: the CPU in GitHub Actions, the GPU everywhere else, unless it is said).
- **Not claimed.** That 0.27 s is any car's shift; that a double cone is always faster, or by how much; that every ring is brass; that a dragging clutch is the only thing that kills a ring; that 29 teeth, 4° of play or this sleeve's travel are any gearbox's numbers; that the rig looked like the one drawn, or had five plates; that a cone in a gearbox gets hot enough to change its colour (the colours stand for heat).

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `sync_assets.fetch()`, never committed. URLs: `sync_assets.url(name)`. The same files as EP.77's.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `concrete_floor_worn_001_diff_2k.jpg` | the garage's floor | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the garage's floor | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the garage's floor | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
| `painted_plaster_wall_diff_2k.jpg` | the garage's wall | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears and gloss of machined and cast metal | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears and gloss of machined and cast metal | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_04_diff_2k.jpg` | worn paint: chest, drums, door, dials | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | worn paint: chest, drums, door, dials | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | cast iron: grain, stains | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | cast iron: grain, stains | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | cast iron: grain, stains | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |

## Sound

Made in `sync_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. Measured on the whole mix (2026-12-29): −15.1 LUFS, true peak −2.3 dB; no word is under 6 dB over the effects.

| Shot | Heard |
|---|---|
| A1-hook | two whirrs an octave apart and the ring's friction, already up on frame 0 |
| A2-snap | the higher whirr falling into the lower, a dry clack as the needles meet |
| B1-gearbox | the two whirrs, no friction |
| B2-gap | teeth ticking past each other, out of step |
| B3-clash | a harsh grind, and a knock each time the sleeve is thrown back |
| C1-press | a brass slide and a soft seat |
| C2-friction | friction that rises, the whirrs running into one, a click |
| C3-blocker | the brass ring, tapped |
| D1-holdback | the fork's slide, a clack as the sleeve stops |
| D2-roof | a tap of steel on brass |
| D3-push | a creak of strain, the friction up |
| D4-nopass | the friction, held |
| D5-letsgo | a click as the speeds match, then a slide |
| D6-sleeve | the sleeve home: a heavy clunk |
| E1-notenough | friction that climbs and gets nowhere |
| E2-addring | a thin steel slide and a click, then the brass sliding over it |
| E3-rig | the motor and the disc's rumble |
| E4-mass | the disc's rumble, close |
| E4-027 | the whirrs meeting, and the timer's stop |
| E5-intermediate | the steel ring, tapped |
| F1-clutch | the engine's hum, the disc's with it |
| F2-release | the spring's groan on 'fully' as the plate lifts just under half its gap, the hum still up |
| F3-gap | a twang as the plate lets go, the hum running down, a blade's slide, a tin ping |
| F4-drag | plate and disc rubbing, the hum coming back |
| F5-grind | the harsh grind again |
| G1-flash1 | a stab of friction |
| G2-flash2 | the steel slide |
| G3-reveal | the whirrs running into one on the number, then the name's sting |
| G4-loop | the higher whirr climbing away again, into frame 0's own |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-28** (0.2 of full size, 6 samples; opened one by one). Seen and put right: the dials' posts crossed the teeth (now a side arm), the dials of D4, D5 and E1 were soft or hidden (moved), the sleeve's sawn teeth were black (bright plates), the feeler's arm covered F2 (hidden until F3), the gear's teeth burnt white and the steel ring read as brass (rim lamp, strip steel's tone). Rendered again after that: 0, 198, 242, 574, 624, 714, 745, 995, 1059, 1171, 1238.
- **Still check, take 1** (run 52297452166, `dd4bbc7`): no_floating, opening_hook and realism passed; three did not. no_clipping: the dials of B2, D4 and D5 stood in the gear and the sleeve (moved toward the lens), and a dog tooth's face leaned back to the web, so that the sleeve cut it in B3 (it now stands straight from its root). part_visible and say_show: the renderer measured a subject over its whole ring, not over the height the shot looks at (`sim.followed`, now one rule for both). Measured again on 21 frames: no clip, no gap, the least part 76 % in view.
- **Still check, take 2** (run 52301249260, `0df24b5`): five of six passed. no_clipping: the intermediate ring's tabs, turning through the sawn face, cut the gear's own (863, 1248). The slot now stands open in that face; 18 frames in which a tab is at the cut were measured again, no clip.
- **Still check, take 3** (run 52303307170, `8a326d9`): PASS, all six.
- **Review stills, take 1** (run 52304825911, `8e9ddfa`, 170 frames at half size, 32 samples). Opened: the key frame of each of the 29 shots, both sides of every cut, the last three frames and frame 0, as contact sheets of 250 to 300 px a frame. The loop: frame 1429 to 0 differs by 4.72 of 255 a pixel, its neighbours by 4.63 to 5.12. With the cards and captions laid on, one fault: 0.27 SEC covered the opening's sawn sleeve and ring, and BLOCKER RING touched its ring. Now this film's cards stand 72 px higher (SHIFT SLEEVE alone keeps the old height), the opening's dial 24 px higher, and A1, A2, C3 and E5 sit a little lower in the picture. Seen again at 0.25 of full size: 0, 81, 398, 942.
- **Still check, take 4** (run 52311198713, `64f2959`): PASS, all six, on the final picture. **Review stills, take 2** (run 52311211332, `25b1a8a`, 173 frames). Opened with cards and captions on: 0, 60, 71, 81, 145, 377, 398, 628, 878, 916, 942, 1101, 1268, 1335, 1353, 1429. The sleeve and the ring are clear of the card in A1; in A2 the card still touches the sleeve's top edge, the ring is clear; SHIFT SLEEVE lies on the sawn ring in D6. The loop: 1429 to 0 differs by 4.78, its neighbours by 4.65 to 5.15.
- **Correction.** The captions laid on the stills in the two entries above were the frozen `film.ass` as it stands, smaller and lower than the film's own (`assemble_sync_film.captions_ass`). Laid on again with the film's own captions, one frame of 28 shots: they cover part of the lower ring and sleeve in A1, A2, C2, C3, D3, E1 and G3; the sawn faces, the roofs, the gap and the dials stay clear. Widest row 873 px.
- **Review 1** (level C, on take 2's 173 stills): rejected, eleven faults. All eleven put right in this round (R2), and five things it recommended:
  1. The double cone's brass looked like wood: two of its parts were missing from `STATED`, so they were drawn as worn as a ring can be. They are in it now, and wear is a few fine lines at the ends of the roofs.
  2. Lines 1 and 5 said more than their sources (see Script). Andrew's take 3 is run 52330390243.
  3. F2 opened the clutch the whole way on "doesn't fully release". It opens part of the way there (0.30 of the gap in this round, 0.45 since review 2) and the disc turns on; the rest of the way, and the disc stopping, are F3's.
  4. "0.27 seconds" was said over a single cone, and in the answer the needles stood apart (see Which unit, The answer).
  5. The two discs did not look like five to one (see The two inertias).
  6. D3's push moved nothing (see The push).
  7. In B2 and D1 the sleeve's wall hid the teeth, and the cone looked like a second brass ring (see The window, Steel is grey).
  8. E2's steel ring moved 6 units in 0.24 s, grey on grey. Now 14 units in 0.50 s, a bright ring on a darker cone.
  9. The clutch was small in the picture and its gap black (see The clutch). F1 is 74 units wide (was 158), F3 24 (was 40), F4 50 (was 152).
  10. F5's ring moved 0.45 degrees and its flakes hung in the air, too small to see (see The worn ring).
  11. The sleeve was blue, and the heat had the brass's colour, 9 units deep (see Heat).

  Recommended and done: E3 and E4 look from 32 degrees apart (was 7); E4's two dials are smaller and stand below the card; D6's card is as high as the others; after a render the checks set the pose only; `sources_sha` covers four more modules.
- **Still check, take 5** (run 52350173534, `d388fe2`): five of six passed. no_clipping: E1's dial had its foot in the ram's new, wider one (666 to 700). It stands 40 units further back now and looks the same; a test holds every dial clear of the ram, the rail and the fork. E5's bright ring no longer has the lamp behind it (it bloomed white).
- **Still check, take 6** (run 52354023150, `38bd226`): PASS, all six, 195 frames for clipping and contact.
- **Review stills, take 3** (run 52355361112, `6cd14d6`, 205 frames). Opened with cards and captions on: 44 frames, one or more of every shot. Two faults, both this round's own: the sleeve's sawn face was still a quarter bluer than the gear's, and under the open window one looked into its hollow wall, half black, half sky (now neutral tones, and a plate that closes the wall there); the end of a damper spring stood under F3's gap like a white ball (the springs were solid barrels; now coils in windows of the disc's plate).
- **Still check, take 7** (run 52364696089, `783f7f3`): PASS, all six, 195 frames for clipping and contact. Scanned locally besides: 158 frames before the last change of shape (the sill's plate, the coils), 74 after it; no clip, no gap.
- **Review stills, take 4** (run 52366236217, `e7472e3`, 210 frames). Opened with cards and captions on: 32 frames, one or more of every shot; nine of them at their own size. Against take 3 only the shots with the open window and the clutch's changed. The sleeve's sawn face is nearly as neutral as the gear's (colour saturation 0.10 to 0.15, was 0.25; the gear 0.07). The loop: 1407 to 0 differs by 4.41 of 255 a pixel, its neighbours by 4.57. These are the stills for the second review.
- **Review 2** (level C, on take 4's 210 stills): rejected, three faults. The script, the recording and the other 26 shots passed. Put right in this round (R3), nothing else in the picture changed:
  1. F2: the dragging clutch could not be read. The plate moved 11 to 13 pixels and stood open for the shot's last ten frames only, and the turning was hard to see. It lifts by 0.45 of the gap now (was 0.30), on "fully" (was "release"), stands open for nineteen frames, and the lens stands lower and takes in the disc's hub and the shaft's splines, which turn on with the engine (201 degrees in the shot).
  2. F3: the gap looked like a white plate (brightness 157 to 167 of 255, the steel beside it 105 to 112). Its lamp is at 0.12 now (was 1.3).
  3. E1: nothing told a low gear, and the needle hardly moved. `1ST` is engraved in the gear's sawn face (see The low gear), and the needle comes down by 0.15 of the dial (was 0.03): its tip goes 123 pixels.

  Seen on local probes (a quarter of full size, 8 samples: 670, 685, 1021, 1030, 1042, 1053, 1095, 1124): the letters read at 270 pixels' width, 344 by 195 pixels in the film and nothing in front of them; the slot measures 35 to 38 at 1053, beside 113 (lining) and 104 (plate), 37 to 44 under the blade at 1095, 31 in F4.

  Asked for with it: `--require-gpu` and a stricter `devices` gate (see The graphics card). Tried with Blender itself on a machine without a card: exit code 1 after 6 s and no file, with and without `--film-light`; without the option it renders on the CPU as before.
- **A second look at** `E1-notenough`, `F2-release`, `F3-gap`, `F4-drag`: only these shots and the cuts round them are asked for again.
- **Round R3, checks.** Tests on the changes: run 52400976024 (`036bf63`), success; the whole suite once here: 2,246 passed, 6 skipped. The nine timeline gates and say_show pass. Every frame's state, camera and matrices held against the last round's: E1 (35 frames), F2 (49) and F3's first 10 differ, nothing else; no mesh changed, `Gear mark` is new; F4 has only the dimmer lamp. Clipping and contact scanned here on 98 frames of the four shots: none.
- **Review stills, take 5** (run 52402147331, `67e8b12`, 108 frames: E1, F2, F3, F4 every two or three frames, and two frames to either side of their cuts). Opened: 44 frames; 22 of them with cards and captions on, the four at each of the six cuts as rendered, and crops at one to two times their size (697, 1029, 1064, six from 1037 to 1045). The letters measure 67 to 77 of 255, the steel round them 146 to 148. F3's slot measures 29 to 38 until the blade comes and 24 to 25 with it in the gap, the lining 88 to 114, the plate 82 to 91; F2's slot 25 to 47 while the plate stands open. Two things to know: E2 shows the same gear without its mark, since only E1 has it, so the mark goes at that cut; and on F2's last two frames light through the turning cover's window falls on the cover's inner rim, a bright patch at the top edge.
- **Still check, take 8** (run 52406061422, `140539d`): PASS, all six, 195 frames for clipping and contact.
- **Round R4, the cameras of seven shots.** The silent review at half speed (run 52417201701) passed nine of its ten gates and failed `part_closeup`: at their smallest, the roofs took 0.3497 of the picture in D2 and 0.334 in D4, and the rule asks for 0.35. Five more shots were close to it. Only the `width` in the seven `look()` calls changed.

  | Shot | Width | The part's smallest size in the shot's last half, as rendered |
  |---|---|---|
  | C1-press | 106 → 94.3 | 0.356 → 0.404 |
  | D2-roof | 40 → 33.3 | 0.350 → 0.413 |
  | D4-nopass | 41 → 33.3 | 0.334 → 0.404 |
  | D5-letsgo | 39 → 34.4 | 0.366 → 0.411 |
  | E2-addring | 88 → 82.4 | 0.374 → 0.403 |
  | F2-release | 40 → 38.5 | 0.351 → 0.366 |
  | F5-grind | 38 → 36.5 | 0.389 → 0.404 |

  The goal was 0.39. F2 cannot reach it by its width: from 38.2 down the plate's top leaves the picture. A smaller lift would make room (0.07 with a width of 34.6 gives 0.407 by the formula); not done. The timeline's `part_closeup` had passed the old cameras because of every sixth frame in the last half it judges only the later ones, and so it saw neither D4's frame 569 nor D2's 492; the render's gate reads every frame.

  Checked here with the renderer's own telemetry: no clip and no gap on any frame of D4 and D5, whose dials move with the camera, nor on 29 frames of the other five. Ten small probes opened (258, 317, 490, 585, 626, 701, 749, 1029, 1045, 1190): the part each shot is about is whole in all of them, and no dial covers the teeth.
- **Not done:** nobody has played the film through or listened to it; the still check and the silent review have not run on R4's cameras.
