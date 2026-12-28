# EP.79 · Why Manual Gears Don't Grind (Synchronizer)

한국어 가제: 「기어가 갈리는 걸 막는 황동 링 — 싱크로나이저」

Branch `ep79-synchronizer` from `ep77-torque-converter` at `740d25ec`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.77's garage and package, EP.75's worn concrete, EP.74's real sky and scanned maps.

**First frame:** a synchronizer sawn open, large in the picture: the gear turning twice as fast as the shaft, a brass ring pressed on its cone, the sleeve stopped on the ring's teeth. Card `0.27 SEC`.
"A brass ring can match a spinning gear in 0.27 seconds, before the teeth can grind." The last shot is the same picture, ending one frame before it: "what stops the grind" runs into "A brass ring".

[Script](../../examples/episodes/ep79-audio/plan.json) · [Sources](../../examples/episodes/ep79-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: two speeds, matched before the teeth touch. | Two needles apart from frame 0, the sleeve stopped on the brass ring; on "seconds" the needles run together in 0.27 s. |
| B1–B3 | **Fails:** the gear spins at another speed than its shaft, so teeth shoved together clash. | Gear and shaft at two speeds with no ring between; two rows of teeth going by each other; the sleeve thrown back by one tooth after another. |
| C1–C3 | **Fix 1:** a brass ring on the gear's cone. | The ring going home on the cone; the gear's needle dragged down to the shaft's while the cone turns straw; the ring by itself. |
| D1–D4 | The ring also holds the teeth back. | The sleeve coming up and stopping; the ring dragged round and its roofs under the sleeve's; pushed harder, the cone browner and the sleeve no further; the needles still apart. |
| D5–D6 | Speeds match, and it lets go. | The needles meet, then the ring turns back, then the sleeve goes through its teeth and home over the gear's. |
| E1–E2 | **New problem 1:** low gears need more grip. **Fix 2:** a steel ring between the cones. | The cone hot and the needles apart; the steel ring home first, the brass one closing over it. |
| E3–E5 | Measured on a rig: five times the spinning mass, 0.27 s. | The unit between a motor and a heavy disc, a small disc beside it; the needles meet while the timer's hand runs to its mark; the steel ring by itself. |
| F1–F2 | **New problem 2:** what kills the ring is a clutch that does not let go. | A plate clutch cut open, turning; the plate lifts, and the disc runs down while the engine turns on. |
| F3–F5 | It needs its gap, or the shaft drags and the ring grinds away. | A feeler blade in the gap; the plate back against the disc and the shaft dragged along; the sleeve hammering on the ring, chips on its teeth. |
| G1–G4 | The parts, the number, the name, and back to the first picture. | The brass ring, the steel ring, then the opening's own view and state with the card `SYNCHRONIZER`, turning on into frame 0. |

## Decisions

- **Script.** 7 lines, 166 words. Take 1 of the package's 171 words ran to 62.3 s with the loop's tail. By the package's own order of cuts line 6 lost "air" and line 2 lost "In a manual,". Review 1 found two lines that said more than their sources: line 1 now says the ring *can* match a gear in 0.27 s (a rig measured it, line 5 names the rig), and line 5 says "Low gears need more grip" (Schaeffler: multi-cone systems are "preferably used" there), not that one cone is not enough. Its dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`).
- **Voice.** Andrew (edge-tts) at −8 %, take 3 (run 52330390243): 58.67 s, 170 words a minute, 1,408 frames. Pauses inside a line are cut to 0.10 s, 1.2 s run on after the last word. Later the voice is to be swapped for ElevenLabs' Christopher; that account is blocked on a payment now. If his words fall where these do, only the sound is changed
  (`-c:v copy`); if they do not, the cut is timed again.
- **The cutaway: a quarter, not a half.** The package asked for a half cut and for turning parts that stay whole. With the near half gone no tooth would be left in front to be seen turning, so only the near upper quarter is out of the picture (`sync_set.sawn`). The section above the shaft is the same as in a half cut; below it whole teeth turn. The shaft is not cut,
  as in a section drawing. The sawn faces are thin plates that slide with their part and do not turn.
- **The window.** In B3, D2, D4, D5 and F5 the sleeve's wall is left out in front too, or nobody would see teeth meet inside it.
- **The angle.** The opening stands 20 degrees round from straight in front, not face-on: from straight in front a wheel on this shaft shows no turning face.
- **29 shots, not 28.** "Five times the spinning mass, in 0.27 seconds" takes 4 s to say, over the 3.6 s a shot may last: E4 is the two discs, then the dial and the timer. A2 starts on "seconds", so that the needles meet while the number is said.
- **C3 and E5** show the ring by itself, on two rollers. In C1 and E2 the hub, the sleeve and the ring stand off along the shaft first; in a gearbox the ring moves about a millimetre.
- **Spin.** Slow motion. The gear turns 4.202° a frame and the shaft half of it, whole teeth over the film, never more than 0.4 of the way to the next tooth (12.41°), or it would seem to turn backward. Shots that look at teeth closely are slower still.
- **Teeth meet by their own shape.** How far the sleeve gets is worked out from the roofs (`sync_sim.blocked_at`, `clash_at`): B3's throwing back and F5's hammering are that number, frame by frame.
- **Dials.** Two needles, strokes and a red band between; the timer has one red stroke. No numbers. Black is the gear, blue the shaft. The needles meet in 0.27 s of film time because the rig's did; the dial does not measure the cutaway.
- **The two discs** have one thickness, and radii whose inertias stand as 0.9 to 0.17.
- **Heat** is steel's temper colour, straw to bronze, on the cone and a little way into its sawn face. Nothing shines by itself, and there are no sparks.
- **The lamp behind the subject** (`rim_w` 61, the tier's floor is over 60) does not light the gear, its cone, the clutch cover and the flywheel (`RIM_OFF`): it burnt their teeth white.
- **Oil** is a still film in the cone's material. No fluid simulation.
- **Nobody is in the picture.** The sleeve is moved by a fork on a rail and a ram, the clutch by its release bearing, the feeler blade by a carriage on a rail.
- **Captions.** One to four words, a number kept with its unit, the parts' names never parted, at most two rows. `sync_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word.
- **The graphics card.** `force_gpu` runs at the end of `build()` and again in `main()`, whatever the profile, and takes OPTIX, then CUDA; without a card the CPU keeps the work. Every frame's record has `device` and `cards`.
- **Not claimed.** That 0.27 s is any car's shift; that a double cone is always faster, or by how much; that every ring is brass; that a dragging clutch is the only thing that kills a ring; that 29 teeth, 4° of play or this sleeve's travel are any gearbox's numbers; that the rig looked like the one drawn.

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

Made in `sync_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. Measured on the whole mix (2026-12-28): −15.1 LUFS, true peak −2.1 dB; no word is under 6 dB over the effects.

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
| E2-addring | a thin steel slide and a click |
| E3-rig | the motor and the disc's rumble |
| E4-mass | the disc's rumble, close |
| E4-027 | the whirrs meeting, and the timer's stop |
| E5-intermediate | the steel ring, tapped |
| F1-clutch | the spring's groan |
| F2-release | a twang as the plate lets go, the hum running down |
| F3-gap | a blade's slide, a tin ping |
| F4-drag | plate and disc rubbing, the hum coming back |
| F5-grind | the harsh grind again |
| G1-flash1 | a stab of friction |
| G2-flash2 | the steel slide |
| G3-reveal | the name's sting |
| G4-loop | the opening's whirr, running on over frame 0 |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-28** (0.2 of full size, 6 samples; opened one by one). Seen and put right: the dials' posts crossed the teeth (now a side arm), the dials of D4, D5 and E1 were soft or hidden (moved), the sleeve's sawn teeth were black (bright plates), the feeler's arm covered F2 (hidden until F3), the gear's teeth burnt white and the steel ring read as brass (rim lamp, strip steel's tone). Rendered again after that: 0, 198, 242, 574, 624, 714, 745, 995, 1059, 1171, 1238.
- **Still check, take 1** (run 52297452166, `dd4bbc7`): no_floating, opening_hook and realism passed; three did not. no_clipping: the dials of B2, D4 and D5 stood in the gear and the sleeve (moved toward the lens), and a dog tooth's face leaned back to the web, so that the sleeve cut it in B3 (it now stands straight from its root). part_visible and say_show: the renderer measured a subject over its whole ring, not over the height the shot looks at (`sim.followed`, now one rule for both). Measured again on 21 frames: no clip, no gap, the least part 76 % in view.
- **Still check, take 2** (run 52301249260, `0df24b5`): five of six passed. no_clipping: the intermediate ring's tabs, turning through the sawn face, cut the gear's own (863, 1248). The slot now stands open in that face; 18 frames in which a tab is at the cut were measured again, no clip.
- **Still check, take 3** (run 52303307170, `8a326d9`): PASS, all six.
- **Review stills, take 1** (run 52304825911, `8e9ddfa`, 170 frames at half size, 32 samples). Opened: the key frame of each of the 29 shots, both sides of every cut, the last three frames and frame 0, as contact sheets of 250 to 300 px a frame. The loop: frame 1429 to 0 differs by 4.72 of 255 a pixel, its neighbours by 4.63 to 5.12. With the cards and captions laid on, one fault: 0.27 SEC covered the opening's sawn sleeve and ring, and BLOCKER RING touched its ring. Now this film's cards stand 72 px higher (SHIFT SLEEVE alone keeps the old height), the opening's dial 24 px higher, and A1, A2, C3 and E5 sit a little lower in the picture. Seen again at 0.25 of full size: 0, 81, 398, 942.
- **Still check, take 4** (run 52311198713, `64f2959`): PASS, all six, on the final picture. **Review stills, take 2** (run 52311211332, `25b1a8a`, 173 frames). Opened with cards and captions on: 0, 60, 71, 81, 145, 377, 398, 628, 878, 916, 942, 1101, 1268, 1335, 1353, 1429. The sleeve and the ring are clear of the card in A1; in A2 the card still touches the sleeve's top edge, the ring is clear; SHIFT SLEEVE lies on the sawn ring in D6. The loop: 1429 to 0 differs by 4.78, its neighbours by 4.65 to 5.15.
- **Correction.** The captions laid on the stills in the two entries above were the frozen `film.ass` as it stands, smaller and lower than the film's own (`assemble_sync_film.captions_ass`). Laid on again with the film's own captions, one frame of 28 shots: they cover part of the lower ring and sleeve in A1, A2, C2, C3, D3, E1 and G3; the sawn faces, the roofs, the gap and the dials stay clear. Widest row 873 px.
- **Open:** the still check and the review stills of this cut are still to be asked for.
- **Not done:** nobody has played the film through or listened to it; there is no moving picture yet, only stills.
