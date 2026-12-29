# EP.80 · Why Your Turn Signal Suddenly Blinks Twice as Fast (Turn-signal hyperflash)

한국어 가제: 「방향지시등이 갑자기 빨라지는 이유 — 나간 전구를 차가 알리는 방법」

Branch `ep80-hyperflash` from `ep79-synchronizer` at `5b08884`. Stage 1: script, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: EP.77's garage as EP.79 built it, EP.74's real sky and scanned maps, EP.73's own car. The first episode on the new storytelling formula: situation and turn at 0 s, a turn about every ten seconds, the part's name kept for the last line.

**First frame:** an opened flasher face-on, six degrees out of level, across the picture: its board with the shunt, the comparator, the oscillator and the relay, the left bulb dead, the right bulb and the green dash arrow in the middle of a flash. Card `2.2× FLASH RATE`.
"Your turn signal suddenly blinks more than twice as fast." The last shot is the same picture with both bulbs calm; on "is..." the left filament parts, the fast clock takes over, and the last frame is one step before frame 0: "All it takes to set it off is..." runs into "Your turn signal suddenly blinks".

[Script](../../examples/episodes/ep80-audio/plan.json) · [Sources](../../examples/episodes/ep80-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A3 | The hook: the blinker races, and it is no fault: one bulb is out. | The right bulb and the arrow on the fast clock from frame 0, the left one dark; the parted coil's loose end letting go on "out"; the arrow over both bulbs in one rhythm. |
| B1–B3 | **Problem 1:** the bulbs are outside; the driver sees the arrow alone. How does the car know? | A parked car at dusk, one turn lamp flashing; the arrow by itself, no bulb in the picture; a shut box under the dash with light running from it. |
| C1–C2b | **Fix 1:** it measures the current. Two bulbs, 3.5 A. | The current's light running through the shunt; both bulbs on the calm clock beside the battery; the needle climbing to its mark as "draw" is said. |
| C3–C4 | One dies, 1.75 A. **Problem 2:** the other still shines, so the current never falls to nothing. | The left filament parting while it is lit, its end falling; the needle down to half; the right bulb still flashing beside the dead one. |
| D1–D4 | **Fix 2:** a 30-milliohm shunt turns the current into a voltage: about a tenth of a volt, or half that. | The light going through the strip; the two sense leads picking up; the column filling to 105 mV over the reference line, then falling to 52.5 mV under it. |
| E1–E3 | **Fix 3:** a comparator that trips in between: 81 mV, 2.7 A. | The column sinking under the line and the lamp coming on with it; the marker on the scale sliding past the line at 2.7 A; the block by itself. |
| E4–E5 | The oscillator runs 2.2 times faster, and the arrow with it. | The pulses on its face drawing together 2.2 times; the first card lit up once more; arrow, bulb and contact racing. |
| F1–F2 | The turn: the fast blink is the alarm. It checks the current, not the bulb. | The whole bench racing on; the leads lit on the shunt, the dead bulb standing dark beside it. |
| F3–F4 | **New problem 3:** an LED that draws too little: a good bulb reads as dead. | A clamp slides an LED bulb home and it lights; the comparator trips on it, and the arrow goes from the calm clock to the fast one while the LED stays lit. |
| G1–G3 | The parts, the name, and back to the first picture. | A light going from block to block; the open module with its contact clacking under the card `ELECTRONIC FLASHER RELAY`; both bulbs calm, the left filament parting on "is...". |

## Decisions

- **Script.** The package's 7 lines, 170 words, word for word. Its dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`). No sentence was cut: the first take fits.
- **Voice.** Andrew (edge-tts, en-US-AndrewNeural) at −8 %, take 1 (run 52485775826): 58.84 s, 173 words a minute, 1,412 frames. Pauses inside a line are cut to 0.10 s; 1.1 s run on after the last word. ElevenLabs' Christopher, the channel's usual voice, is blocked on a payment. If his words later fall where these do, only the sound is changed (`-c:v copy`); if not, the cut is timed again.
- **27 shots, not 26.** "Two 21-watt bulbs at twelve volts draw 3.5 amps" takes 4.1 s in Andrew's reading, over the 3.6 s a shot may last. C2 is the two bulbs, C2b the ammeter over them. C4 starts on "Not quite". 27.5 cuts a minute, the longest shot 3.42 s, part close-ups 80% of the film.
- **The two clocks.** Both are functions of film time alone (`hyperflash_timeline.period`). The fast one goes round 189 whole times over the film (0.3113 s a turn here) and is bright for the first 40 % of a turn; the normal one is 2.2 times as slow (0.6848 s) and bright for half of it: the datasheet's ratio and its two duty cycles. Frame 1412 would be frame 0. No dice anywhere.
- **Never more than three flashes in any second.** The film blinks from end to end, 3.2 times a second on the fast clock, and flashing can make some viewers ill. [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) allows three in any one second, a flash being a light coming on and going off again. Four of them take 25 frames here, one more than a second has; a test holds it. The clock goes round 189 times whatever the length, so a voice that brings the film under about 57.9 s breaks the rule: the test then fails, and `CYCLES` must come down.
- **Cuts wait for the light.** A shot that blinks opens on the first frame of a flash. So its cut moves to the nearest one: at most 0.15 s on the fast clock, 0.31 s on the normal one, never onto a dark frame.
- **Where an arrow or a bulb is in the picture, it blinks.** C1, D1 to E4, F2, F3 and G1 look at the board and hold the current lit; no arrow stands in them.
- **When the name comes.** "Flasher" and "relay" are neither said, written nor burned in before line 7 (`KEPT`). The card and the word come at 92% of the film.
- **The section.** The module is cut through its middle: the near half of the can is gone, its edge sawn bright and fine, and everything on the board stands behind the cut. The strip of the shunt shows its sawn face to the lens. The can is shut only in B3.
- **The blocks.** In the datasheet's chip the comparator and the oscillator are inside. Here they stand beside it as two enlarged blocks, so that each can be shown: a triangle with two inputs and an output lamp, a strip of square pulses with a dial of plain strokes. The scale of the parts is a diagram's.
- **Current** is an amber band on its track, as wide as the current is large (3.5 A the whole track, 1.75 A half of it, the LED's a hair), with arrowheads running along it. **Voltage** is a painted column, not a glowing one, beside a thin cool line at 81 mV.
- **Two of the package's directions were not followed, because they contradict its own numbers.** (1) The 81 mV line was to stand above both columns; 105 mV is more than 81, so to scale it stands between them: two bulbs over it, one bulb under it. (2) C4 was given the normal clock in one table and the fast one in another; one bulb is out in it, so it races.
- **The middle.** 2.7 A stands where it belongs on the scale, 54 % of the way from 1.75 to 3.5 A (the exact middle is 2.625 A; "in the middle of the current range" is the datasheet's wording).
- **The break.** The left filament parts while it is lit, is seen white hot for a frame, and its loose end falls (C3; A2 shows the same end letting go). In the wide pictures of A1 and G3 it hangs with a hair's gap, so that the last frame and the first are the same.
- **Meters** stand only where they are read: the ammeter in C2b, C3 and C4, the scale in E2. Plain strokes, no digits. The instruments' needles are never blurred.
- **Light.** One real sky, low, so that the film's own lamps are the brightest things in the picture. Only these shine: filaments (with the LED's dies and the car's lamp), the arrow, the current, the two reference lines, the comparator's lamp, the oscillator's pulses. `hyperflash_set.emitters()` names anything else that would, and there is nothing. The module's key and rim lamps are never seen; out of doors they are off.
- **B1.** The same sky at a third of its daylight, tinted late orange. EP.73's own coachwork, built without a car file. The lamp that flashes is the front one on the side toward the lens.
- **The LED bulb** goes in by a clamp on a rail; the old bulb's bowl is off its stand in F3 and F4 (a bulb coming down from above would pass through its rim). Nobody is in the picture, no liquid, no spark, no smoke.
- **Captions.** One to five words, a number kept with its unit, at most two rows. `hyperflash_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word.
- **The graphics card.** As in EP.79: `force_gpu` at the end of `build()` and again in `main()`, whatever the profile, OPTIX before CUDA; without a card the CPU keeps the work. Every frame's record has `device` and `cards`. With `--require-gpu` a machine without a card ends with exit code 1 before the first frame. The assembly's `devices` gate fails a film off the wrong device.
- **Not claimed.** That every car's blinker runs 2.2 times faster, or faster at all (some show a steady lamp or a message); that every car has bulbs of 21 W, or a separate flasher; that every LED sets it off, or how much one draws; any flash rate in hertz (the film's 1.5 and 3.2 a second are its own choice); that a broken filament is the only cause; that the parts look like this in any one flasher. The word "hyperflash" is never said or shown.

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `hyperflash_assets.fetch()`, never committed. URLs: `hyperflash_assets.url(name)`. The same files as EP.79's: nothing new is downloaded.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: the bench's light by day, the yard's at dusk | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `concrete_floor_worn_001_diff_2k.jpg` | the garage's floor, the yard | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the garage's floor, the yard | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the garage's floor, the yard | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
| `painted_plaster_wall_diff_2k.jpg` | the garage's wall | `6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears and gloss of machined and cast metal | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears and gloss of machined and cast metal | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_04_diff_2k.jpg` | worn paint: chest, drums, door, instruments | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | worn paint: chest, drums, door, instruments | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | cast iron: grain, stains | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | cast iron: grain, stains | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | cast iron: grain, stains | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |

## Sound

Made in `hyperflash_sfx.py`, nothing downloaded. The relay's click follows the picture's own clocks, and a hit sits on the frame its event flips. Under speech the scene drops 8 dB, a hit 16 dB, and a hit in the middle of a word 5 dB more; the click is the film's beat and drops 5 dB.
Measured on the whole mix (2026-12-29): −15.1 LUFS, true peak −2.2 dB; no word is under 6 dB over the effects.

| Shot | Heard |
|---|---|
| A1-hook | the relay's click, already racing on frame 0 |
| A2-snap | the click runs on; a dry ping as the coil's end lets go |
| A3-tell | the fast click with the arrow |
| B1-outside | soft air outside, the click far off |
| B2-arrow | the click, close and alone |
| B3-question | the click from inside the shut box |
| C1-measure | a low hum that swells as the current comes through |
| C2-twobulbs | the calm click and the filaments' hum |
| C2b-draw | the needle's climb, a tick as it lands |
| C3-onedies | a coil's tink, then the fast click; the needle's tick on 1.75 |
| C4-stillshines | the fast click, the hum of one filament |
| D1-shunt | the hum, and a contact tick as the current is through the strip |
| D2-thatshunt | a ping for the name |
| D3-tenthvolt | a tone that climbs with the column |
| D4-half | the same tone falling to half |
| E1-trip | the comparator's click and a chirp |
| E2-middle | a tone as the marker crosses the line |
| E3-thatscomp | a ping for the name |
| E4-oscillator | the pulses, one blip each, drawing together 2.2 times |
| E5-arrowraces | the fast click and the contact's chatter |
| F1-alarm | the fast click, calm |
| F2-nocheck | the low hum alone, no click |
| F3-led | the base home in its socket, a thin whine |
| F4-dead | the calm click, the comparator, then the fast click |
| G1-recap | three short pings, one a block |
| G2-relay | the name's sting over the contact's clack |
| G3-loop | the calm click, the coil's tink, and the fast click running on into frame 0 |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-29** (0.2 to 0.25 of full size, 5 or 6 samples; opened one by one).
  Round 1, one frame of every shot: 0, 129, 152, 197, 240, 277, 311, 361, 402, 449, 531, 594, 630, 672, 721, 774, 838, 872, 945, 979, 1039, 1096, 1141, 1211, 1249, 1315, 1411. Seen and put right: the car stood almost black; bulbs stood in B2, where only the arrow is to be seen; the arrow, the comparator's lamp and the LED's dies burnt to white; the dead bulb's glass shone orange as if it were lit; C3's break could not be seen; the arrow and a bulb stood lit without blinking in E2, F2 and F3; F4 cut the comparator off.
  Round 2: 129, 152, 197, 240, 347, 395, 449, 838, 1096, 1141, 1211. The parted coil and its fallen end read at a glance, the dead glass is dark, B2 shows the arrow alone, F4 holds the comparator, the arrow and the LED bulb in one picture.
- **Parts crossing or in the air.** The first look at one frame of every shot found ten pairs of parts crossing, most of them in every picture of the bench, and the comparator and the oscillator standing 0.55 mm off the board. All put right in the meshes, none declared as a seat: the wires and the two sense leads leave their bosses and blocks square (their slanted ends had cut into them); the arrow's wire goes round behind the cluster and into its back; the collar in each holder is a ring, not a lid through the bulb's cap; the coil's cheeks clear the board; the two reflectors stand 0.3 units apart; the two blocks lie on the board's white print. After it: no crossing at 50 frames (every shot's key frame and every 60th), no crossing and no gap at the 28 frames of the still check, by the renderer's own check.
  Round 3, with the film's cards and captions put on the pictures: 0, 197, 240, 277, 594, 872, 1141, 1249, 1315. No card or caption covers the part its shot is about. Put right: the parked car's lamp threw no light (its light stood 40 m away from it), now it falls on the bumper and the ground; the LED's dies were cream and are amber; the comparator's lamp was pink and is red; the arrow is a fuller green; the recap's picture is wider, so that the whole can is in it.
  Round 4, every shot again with the final lamps, and three more frames of the first and the last shot (30 in all): 0, 60, 129, 152, 197, 240, 277, 311, 347, 395, 449, 531, 594, 630, 672, 721, 774, 838, 872, 945, 979, 1039, 1096, 1141, 1211, 1249, 1315, 1345, 1380, 1411.
- **The still check rehearsed here before asking for it** (`still_check.py`, its scan of 135 frames and one key frame's sheet; the queue at CI is most of an hour). It would have failed three ways, all put right: the timeline's state had no `set`, which the check reads; the LED bulb on its way down passed through the reflector's rim; and in C3 the ammeter stood behind the reflector, so that "1.75" was said with no needle in sight. The dial now stands before the bulb at the lower right, over the caption (449 looked at again with card and caption).
- **Still check.** Take 1 (run 52494603221, on `8d0777e`) was already waiting at CI on the version before those repairs, and failed. Take 2 (run 52499361233, on `69e3808`): **PASS** on all six: no_clipping, no_floating, opening_hook, part_visible, say_show, realism.
- **Review stills** (run 52500173487, on `41306c8`: 63 frames at half size, 32 samples). Opened: the 27 key frames and 434, 1369 and 1370 beside each other, eight frames round the seam side by side, and 0, 838, 1141 and 1370 at their own size. Each shot shows what its line says: the parted coil, the arrowheads thinning to half, the bar full and then under the line, the comparator's lamp on, the pulses close together, the LED bulb lit and the lamp still on, the arrow lit again on frame 0. Nothing was changed in the scene after them, so the still check stands: it ran on the same scene files.
- **The loop gate.** The same run's report failed `loop` by the shared rule, which holds the step over the seam (5.4 grey levels) against the steady steps beside it (1.6 in the middle). Frame 0 is the start of a flash, as the pulse clock wants it, and any flash would fail that rule: the two others beside the seam start with 5.4 and 5.6. The film's own gate (`assemble_hyperflash_film.loop`) holds the seam against those, and the two pictures at the seam against the ones at the same moment of a blink on its other side. It passes on the stills of that run and fails when another frame is put last (a test holds both).
- **How much of the picture flashes.** Measured on a lit and a dark frame of each shot that blinks fast (0.15 of full size, 6 samples: 122/127, 152/156, 204/209, 242/246, 279/283, 481/485, 548/552, 981/986, 1213/1217, 1325/1329; the opening on the review stills): at most 14 % of the picture (E5), and 16 % for the saturated red of the amber glass (A2). The usual limit for faster flashing is a quarter.
- **The scene built once more and asked what is in it.** No material shines but the film's own lights (`emitters()` is empty), no text object, no particles, no fluid, no lamp the lens can see.
