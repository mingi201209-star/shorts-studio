# EP.80 · Why Your Turn Signal Suddenly Blinks Twice as Fast (Turn-signal hyperflash)

한국어 가제: 「방향지시등이 갑자기 빨라지는 이유 — 나간 전구를 차가 알리는 방법」

Branch `ep80-hyperflash` from `ep79-synchronizer` at `5b08884`. Stage 1: script, cut, set, sound, gates, stills; its first still review sent it back with eight required fixes, made in round R2 (the log below). No film render, no silent review, no verdict, no upload.
Look: EP.77's garage as EP.79 built it and EP.74's real sky and scanned maps. The first episode on the new storytelling formula: situation and turn at 0 s, a turn about every ten seconds, the part's name kept for the last line.

**First frame:** an opened flasher face-on, six degrees out of level, across the picture: its board with the shunt, the comparator, the oscillator and the relay, the left bulb dead, the right bulb and the green dash arrow in the middle of a flash. Card `2.2× FLASH RATE`.
"Your turn signal suddenly blinks more than twice as fast." The last shot is the same picture with both bulbs calm; on "off" the left filament parts, the fast clock takes over, and the last frame is one step before frame 0: "All it takes to set it off is..." runs into "Your turn signal suddenly blinks".

[Script](../../examples/episodes/ep80-audio/plan.json) · [Sources](../../examples/episodes/ep80-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A3 | The hook: the blinker races, and it is no fault: one bulb is out. **The first turn, 4.4 s.** | The right bulb and the arrow on the fast clock from frame 0, the left one dark; the dead filament beside the live one, its loose end letting go on "one" while the lamps are lit, card `1 BULB OUT`; the arrow over both bulbs in one rhythm. |
| B1–B3 | **Problem 1, 6.9 to 11.6 s:** it never checks the bulb; a brand new LED can set it off just the same. | The two leads lit on the shunt and nowhere else, the dead bulb beside them; an LED bulb going home in a clamp with the signal off, then both lamps coming on by the calm clock; the comparator tripping on its small current, the arrow off at a run. |
| C1–C2b | **Fix 1:** it measures the current. Two bulbs, 3.5 A. | The current's light running through the shunt, the voltage bar still dark; both bulbs on the calm clock beside the battery; the needle climbing to its mark as "draw" is said. |
| C3–C4 | One dies, 1.75 A. **Problem 2:** the other still shines, so the current never falls to nothing. | The left filament parting while it is lit, its end falling; the needle down to half; the right bulb still flashing beside the dead one. |
| D1–D4 | **Fix 2:** a 30-milliohm shunt turns the current into a voltage: about a tenth of a volt, or half that. | The light going through the strip; the two sense leads picking up; the voltage bar coming on with "Two bulbs", its column filling to 105 mV over the reference line as the current swells, then falling to 52.5 mV under it. |
| E1–E3 | **Fix 3:** a comparator that trips in between: 81 mV, 2.7 A. | The column sinking under the line and the lamp coming on with it; the marker on the scale sliding past the line at 2.7 A; the block by itself. |
| E4–E5 | The oscillator runs 2.2 times as fast, and the arrow with it. | The pulses on its face drawing together 2.2 times; the first card lit up once more; arrow, bulb and contact racing. |
| F1 | The turn: the fast blink is the alarm, not the failure. | The whole bench racing on, one bulb dead. |
| F2–F3 | **New problem 3:** an LED that draws too little: a good bulb reads as dead. | The board's current thinning to one bulb and a hair, the column sinking to 57 mV, under the line; the LED bulb lit, the comparator's lamp on all the same, the arrow racing, card `FALSE ALARM`. |
| G1–G3 | The parts, the name, and back to the first picture. | A light going from block to block; the open module with its contact clacking under the card `ELECTRONIC FLASHER RELAY`; both bulbs calm, the left filament parting on "off". |

## Decisions

- **Script.** Seven lines, 163 words, word for word as the R2 brief of 2026-12-29 has them (it counts 162; its own text has 163). Line 2 is new, line 6 has lost the sentence that moved into it, line 5 says "2.2 times as fast" (the datasheet's f2 ≈ 2.2 × f1; "2.2 times faster" can be read as 3.2). The dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`).
- **Voice.** Andrew (edge-tts, en-US-AndrewNeural) at −8 %, take 2 (run 52543551088): 56.21 s, 174 words a minute, 1,349 frames. Pauses inside a line are cut to 0.10 s; 1.1 s run on after the last word. ElevenLabs' Christopher, the channel's usual voice, is blocked on a payment. If his words later fall where these do, only the sound is changed (`-c:v copy`); if not, the cut is timed again.
- **26 shots.** 27.8 cuts a minute, the longest shot 3.56 s (C3), part close-ups 83.5 % of the film. "Two 21-watt bulbs at twelve volts draw 3.5 amps" is two shots, C2 the two bulbs and C2b the ammeter over them. C4 starts on "Not quite".
- **The first ten seconds** (owner, 2026-12-29: the first turn at 4 to 6 s). "One bulb is out" is said at 4.32 s and seen at 4.38 s, on a lit frame. Then, second by second: 6.9–8.3 "it never checks the bulb" (what the circuit does not do), 8.3–10.0 "Put in a brand new LED" (a new part goes in, and both lamps blink, calm at first), 10.0–11.6 "and it can race just the same" (the comparator trips at 10.46 s). Take 1 spent 6.9 to 12.0 s on where the bulbs are. The gate `first_turn` holds the turn between the 4th and the 6th second, on a lit frame, and wants an event on a word in every shot from the 4th to the 10th.
- **The two clocks.** Both are functions of film time alone (`hyperflash_timeline.period`). The fast one goes round 183 whole times over the film (0.3072 s a turn here) and is bright for the first 40 % of a turn; the normal one is 2.2 times as slow (0.6757 s) and bright for half of it: the datasheet's ratio and its two duty cycles. Frame 1349 would be frame 0. No dice anywhere.
- **Never more than three flashes in any second.** The film blinks from end to end, 3.3 times a second on the fast clock, and flashing can make some viewers ill. [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) allows three in any one second, a flash being a light coming on and going off again. Four of them take at least 25 frames here, one more than a second has; a test holds it on the film's own frames, cuts included. 183 is the most this length carries (at 184 four flashes fit into 24 frames), so a voice that brings the film under 56.1 s breaks the rule: the test then fails, and `CYCLES` must come down.
- **No dark frame alone at a cut.** Measured cuts and all, two of them broke the rule above: the lamps went out a frame before the cut and the next picture was lit, one flash more. A steady shot now begins as the lamps go out (`steady_start`), and the normal clock's turns are counted from half a second into the film (`NORM_AT`), so that its flashes fall clear of the quick ones at the cuts.
- **Cuts wait for the light.** A shot that blinks opens on the first frame of a flash (B2 alone opens with the signal off). So its cut moves to the nearest one: at most 0.15 s on the fast clock, 0.34 s on the normal one, never onto a dark frame.
- **Where an arrow or a bulb is in the picture, it blinks.** B1, C1, D1 to E4, F2 and G1 look at the board and hold the current lit; no arrow and no burning bulb is read in them. In B2 the signal is off while the LED bulb goes in, as when anyone changes a bulb; once it is home, both lamps come on with the calm clock's next flash, and B3 takes over from there.
- **When the name comes.** "Flasher" and "relay" are neither said, written nor burned in before line 7 (`KEPT`). The word comes at 92 % of the film, its card at 91 %.
- **The section.** The module is cut through its middle: the near half of the can is gone, its edge sawn bright and fine, and everything on the board stands behind the cut. The strip of the shunt shows its sawn face to the lens. The can is never shown shut now.
- **The blocks.** In the datasheet's chip the comparator and the oscillator are inside. Here they stand beside it as two enlarged blocks, so that each can be shown: a triangle with two inputs and an output lamp, a strip of square pulses with a dial of plain strokes. The scale of the parts is a diagram's. The comparator and its lamp stand three units lower on the board than in the first round, so that E3's card lies between the two blocks and on neither.
- **Current** is one soft amber light on its track, the copper seen through it, as wide as the current is large (3.5 A the whole track, 1.75 A half of it, the LED's a hair more), gone at the edge over the last quarter of its width. Slow swells move along it, never more than twice as bright in one place as in another; no arrowheads and nothing pale (the first round's orange and cream chevrons read as hazard tape). In a wire it is a thin core. **Voltage** is a painted column, not a glowing one, beside a thin cool line at 81 mV.
- **The voltage bar follows the current** on every frame: 30 mΩ times what the board carries (gate `voltage_display`, 0.5 mV). Its column, its ticks and its line are off from B1 to D2 and come on with D3, "Two bulbs put...". Its empty case stays on the board all the while: the two sense leads end in it, and without it they would end in the air.
- **No wire ends in the air.** What a wire is plugged into is in the picture with it: gate `loose_ends`, on every frame. The shared contact check skips a joint whose other part is hidden, and had let the LED shots through with a cut wire carrying the whole current; the right bulb's stand is now in all of them.
- **Two of the package's directions were not followed, because they contradict its own numbers.** (1) The 81 mV line was to stand above both columns; 105 mV is more than 81, so to scale it stands between them: two bulbs over it, one bulb under it. (2) C4 was given the normal clock in one table and the fast one in another; one bulb is out in it, so it races.
- **The middle.** 2.7 A stands where it belongs on the scale, 54 % of the way from 1.75 to 3.5 A (the exact middle is 2.625 A; "in the middle of the current range" is the datasheet's wording).
- **The break.** The left filament parts while it is lit, is seen white hot for a frame, and its loose end falls (C3; A2 shows the same end letting go, beside the filament that still burns). In the wide pictures of A1 and G3 it hangs with a hair's gap, so that the last frame and the first are the same. In A2 and C3 the key lamp is left out of reflections (`NO_DISC`): its round face stood in the bulb's glass as a grey disc.
- **Meters** stand only where they are read: the ammeter in C2b, C3 and C4, the scale in E2. Plain strokes, no digits. The instruments' needles are never blurred.
- **Eight cards.** `2.2× FLASH RATE` 0 to 3.4 s, `1 BULB OUT` 4.3 to 5.5, `3.5 A → 1.75 A` 16.7 to 20.3, `30 mΩ SHUNT` 22.7 to 26.2, `81 mV = 2.7 A` 30.3 to 35.1, `COMPARATOR` 35.1 to 36.4, `FALSE ALARM` 46.4 to 48.2, `ELECTRONIC FLASHER RELAY` 51.0 to 53.8; the first lights up once more at 37.5 s, on its number. None lies over its shot's part, an instrument that is read, or a block it does not name (gate `card_clear`, 0 % on every frame looked at).
- **Light.** One real sky, low, so that the film's own lamps are the brightest things in the picture. Only these shine: filaments, the LED's dies, the arrow, the current, the two reference lines, the comparator's lamp, the oscillator's pulses. `hyperflash_set.emitters()` names anything else that would, and there is nothing. The module's key and rim lamps are never seen.
- **The arrow** is a lamp behind a lens: a green moulding 1.25 units (3 mm) behind the cluster's face, at the foot of a well of its own shape that opens toward the lens, under a clear cover. It is brightest in its middle, and the well's slopes catch its light.
- **The parked car** of the first round is in no shot any more. Its set stays in the code and is built only if a shot asks for it.
- **The LED bulb** is a retrofit bulb: six white boards round a black core on the same bayonet cap, 14 packages of 2.8 × 3.5 mm on each (84, of which the lens sees 42), each with a silver pad at both ends and a small amber window that shines. It goes in by a clamp on a rail; the old bulb's bowl is off its stand in B2, B3 and F3 (a bulb coming down from above would pass through its rim). Nobody is in the picture, no liquid, no spark, no smoke.
- **Captions.** One to five words, a number kept with its unit, at most two rows. `hyperflash_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word.
- **The graphics card.** As in EP.79: `force_gpu` at the end of `build()` and again in `main()`, whatever the profile, OPTIX before CUDA; without a card the CPU keeps the work. Every frame's record has `device` and `cards`. With `--require-gpu` a machine without a card ends with exit code 1 before the first frame. The assembly's `devices` gate fails a film off the wrong device.
- **No film on CI's processors.** An approved film request would start 118 render jobs there. The workflow's `frames` job now leaves a film alone unless the repository variable `EP80_CI_CPU_FILM` says `allow`; stills and the silent review run as before.
- **Not claimed.** That every car's blinker runs 2.2 times as fast, or any faster at all (some show a steady lamp or a message); that every car has bulbs of 21 W, or a separate flasher; that every LED sets it off, or how much one draws; any flash rate in hertz (the film's 1.5 and 3.3 a second are its own choice); that a broken filament is the only cause; that the parts look like this in any one flasher. The word "hyperflash" is never said or shown.

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `hyperflash_assets.fetch()`, never committed. URLs: `hyperflash_assets.url(name)`. The same files as EP.79's: nothing new is downloaded.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: the bench's light by day | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `concrete_floor_worn_001_diff_2k.jpg` | the garage's floor | `e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4` |
| `concrete_floor_worn_001_nor_gl_2k.jpg` | the garage's floor | `3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef` |
| `concrete_floor_worn_001_rough_2k.jpg` | the garage's floor | `b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e` |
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
Measured on the whole mix (2026-12-30, take 2): −15.2 LUFS, true peak −2.2 dB; no word is under 6 dB over the effects.

| Shot | Heard |
|---|---|
| A1-hook | the relay's click, already racing on frame 0 |
| A2-snap | the click runs on; a dry ping as the coil's end lets go |
| A3-tell | the fast click with the arrow |
| B1-nocheck | the low hum alone, no click |
| B2-newled | nothing but the room while the signal is off, the base home in its socket, then the calm click |
| B3-races | the calm click, the comparator, then the fast click |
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
| F2-toolittle | the hum thins out, then the comparator's click |
| F3-dead | the fast click, back at once |
| G1-recap | three short pings, one a block |
| G2-relay | the name's sting over the contact's clack |
| G3-loop | the calm click, the coil's tink, and the fast click running on into frame 0 |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-29** (0.2 to 0.25 of full size, 5 or 6 samples; opened one by one).
  Round 1, one frame of every shot: 0, 129, 152, 197, 240, 277, 311, 361, 402, 449, 531, 594, 630, 672, 721, 774, 838, 872, 945, 979, 1039, 1096, 1141, 1211, 1249, 1315, 1411. Seen and put right: the car stood almost black; bulbs stood in B2, where only the arrow is to be seen; the arrow, the comparator's lamp and the LED's dies burnt to white; the dead bulb's glass shone orange as if it were lit; C3's break could not be seen; the arrow and a bulb stood lit without blinking in E2, F2 and F3; F4 cut the comparator off.
  Round 2: 129, 152, 197, 240, 347, 395, 449, 838, 1096, 1141, 1211. The parted coil and its fallen end read at a glance, the dead glass is dark, B2 shows the arrow alone, F4 holds the comparator, the arrow and the LED bulb in one picture.
- **Parts crossing or in the air.** The first look at one frame of every shot found ten pairs of parts crossing, most of them in every picture of the bench, and the comparator and the oscillator standing 0.55 mm off the board. All put right in the meshes, none declared as a seat: the wires and the two sense leads leave their bosses and blocks square (their slanted ends had cut into them); the arrow's wire goes round behind the cluster and into its back; the collar in each holder is a ring, not a lid through the bulb's cap; the coil's cheeks clear the board; the two reflectors stand 0.3 units apart; the two blocks lie on the board's white print. After it: no crossing at 50 frames (every shot's key frame and every 60th), no crossing and no gap at the 28 frames of the still check, by the renderer's own check.
  Round 3, with the film's cards and captions put on the pictures: 0, 197, 240, 277, 594, 872, 1141, 1249, 1315. It was noted here that no card or caption covers the part its shot is about. That was wrong: the first still review measured C3's card over half of C4's ammeter and E3's over two fifths of the oscillator (R2 below). Put right: the parked car's lamp threw no light (its light stood 40 m away from it), now it falls on the bumper and the ground; the LED's dies were cream and are amber; the comparator's lamp was pink and is red; the arrow is a fuller green; the recap's picture is wider, so that the whole can is in it.
  Round 4, every shot again with the final lamps, and three more frames of the first and the last shot (30 in all): 0, 60, 129, 152, 197, 240, 277, 311, 347, 395, 449, 531, 594, 630, 672, 721, 774, 838, 872, 945, 979, 1039, 1096, 1141, 1211, 1249, 1315, 1345, 1380, 1411.
- **The still check rehearsed here before asking for it** (`still_check.py`, its scan of 135 frames and one key frame's sheet; the queue at CI is most of an hour). It would have failed three ways, all put right: the timeline's state had no `set`, which the check reads; the LED bulb on its way down passed through the reflector's rim; and in C3 the ammeter stood behind the reflector, so that "1.75" was said with no needle in sight. The dial now stands before the bulb at the lower right, over the caption (449 looked at again with card and caption).
- **Still check.** Take 1 (run 52494603221, on `8d0777e`) was already waiting at CI on the version before those repairs, and failed. Take 2 (run 52499361233, on `69e3808`): **PASS** on all six: no_clipping, no_floating, opening_hook, part_visible, say_show, realism.
- **Review stills** (run 52500173487, on `41306c8`: 63 frames at half size, 32 samples). Opened: the 27 key frames and 434, 1369 and 1370 beside each other, eight frames round the seam side by side, and 0, 838, 1141 and 1370 at their own size. Each shot shows what its line says: the parted coil, the arrowheads thinning to half, the bar full and then under the line, the comparator's lamp on, the pulses close together, the LED bulb lit and the lamp still on, the arrow lit again on frame 0. Nothing was changed in the scene after them, so the still check stands: it ran on the same scene files.
- **The loop gate.** The same run's report failed `loop` by the shared rule, which holds the step over the seam (5.4 grey levels) against the steady steps beside it (1.6 in the middle). Frame 0 is the start of a flash, as the pulse clock wants it, and any flash would fail that rule: the two others beside the seam start with 5.4 and 5.6. The film's own gate (`assemble_hyperflash_film.loop`) holds the seam against those, and the two pictures at the seam against the ones at the same moment of a blink on its other side. It passes on the stills of that run and fails when another frame is put last (a test holds both).
- **How much of the picture flashes.** Measured on a lit and a dark frame of each shot that blinks fast (0.15 of full size, 6 samples: 122/127, 152/156, 204/209, 242/246, 279/283, 481/485, 548/552, 981/986, 1213/1217, 1325/1329; the opening on the review stills): at most 14 % of the picture (E5), and 16 % for the saturated red of the amber glass (A2). The usual limit for faster flashing is a quarter.
- **The scene built once more and asked what is in it.** No material shines but the film's own lights (`emitters()` is empty), no text object, no particles, no fluid, no lamp the lens can see.

### Round R2, 2026-12-29 and 30: the first still review's eight required fixes

The first still review (63 review stills of `12fdb47`) sent the round back with eight required fixes. The owner had asked the same evening for the first turn at 4 to 6 seconds. Frame numbers below are of the new cut.

| # | What was wrong | What it is now |
|---|---|---|
| 1 | 6.9 to 12.0 s said nothing new: three shots of where the bulbs are. | Line 2 rewritten, line 6 shortened, line 5 "as fast"; Andrew's take 2; B1–B3 and F2–F3 are new shots; 183 turns of the fast clock. Gate `first_turn`. |
| 2 | The turn was a dead filament alone, falling on a dark beat, with a grey disc in the glass. | A2 is twice as wide, the dead filament beside the live one; the end lets go on "one", 4.38 s, on a lit frame; card `1 BULB OUT`; the key lamp is out of the reflections in A2 and C3. |
| 3 | In the LED shot a wire ended in the air and still carried the whole current. | The right bulb's stand is in every LED shot. Gate `loose_ends`. |
| 4 | The voltage bar read 105 mV before the current came, and 0 at 3.5 A. | Off from B1 to D2, on with D3; 30 mΩ times the frame's own current on every frame. Gate `voltage_display`. |
| 5 | The current looked like hazard tape: orange with cream arrowheads. | One soft amber light over the copper (see Decisions). |
| 6 | The arrow was a flat green plate stuck on the panel. | A lamp 3 mm behind a clear lens, brightest in its middle, lighting its own well. |
| 7 | The LED bulb was nine tiles of 12 mm on a black core. | 84 packages of 2.8 × 3.5 mm on six white boards, silver pads, small amber windows. |
| 8 | A card over 51 % of C4's ammeter, another over 42 % of E3's oscillator; an approved film would have started 118 jobs on CI's processors. | C3's card goes down with its shot; E3 is closer (44 units) and the comparator three units lower. Gate `card_clear`: 0 %. The `frames` job leaves a film alone. |

- **Measured the way the review did** (540 × 960, 32 samples, frame 0 unless said). Current: brightest to darkest 1.57 to 1.79 inside each of the four bands (the limit was 2), no cream pixel, bright (211–222, 121–140, 44–79), dark (107–173, 78–102, 29–72). Arrow: (122, 203, 126), luminance 180, spread over its face 21.5 grey levels (was 0.5 to 1.0; the limit 12), the well's slopes 46.7 over the panel beside them (was +3.6; the limit 10). LED bulb, 227 (20 samples): 8.2 % of it shines, (234, 174, 132), spread 22 (was 7.5), 51 separate lights of about 7 × 14 pixels (was nine of 60).
- **Eight more things found on the way, all put right.** (1) Two cuts broke the three-flash rule on the film's own frames, though the clock by itself kept it (see Decisions). (2) The comparator's lamp, moved down for E3, touched the armature's tip when it stood open: the still check's own scan, run here on 129 frames before CI was asked, found it; the lamp is a tenth smaller and its rim lower, and the same scan then found no crossing and no gap. (3) The current of C1 did not finish before the next cut. (4) The loop's filament broke on a dark frame. (5) The first new LED look was washed to cream by its own light: that light now leaves the white boards out. (6) The well round the arrow looked grey; it is a green moulding. (7) The thumbnail said "2.2× FASTER", the wording line 5 had just lost; it says "2.2× AS FAST". (8) With its stand back in the LED shot, the right bulb burned there for 1.6 s without blinking; now the signal is off until the LED bulb is home.
- **Kept on purpose:** the voltage bar's empty case in B1 to D2. The review asked for the whole bar to go; the two sense leads end in its case, and would have ended in the air, which is what fix 3 is about.
