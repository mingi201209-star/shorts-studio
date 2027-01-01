# EP.81 · Why This Truck Engine Can Brake With 600 Horsepower (Jake Brake)

한국어 가제: 「왜 트럭 엔진은 600마력으로 브레이크를 걸 수 있을까 — 압축 해제식 엔진 브레이크」

Branch `ep81-jake-brake` from `rnd-detail-assets` at `b3800b4`. Stage 1: script, voice, cut, set, sound, gates, stills. No film render, no silent review, no verdict, no upload.
Look: the shared detail package (`benchmarks/detail`) from the first still on, EP.77/79's garage, EP.74's highway, sky and scanned maps.

**First frame:** a 40-ton tractor-trailer rolling down a mountain grade, almost as wide as the picture, the truck alone between the sky and the highway's near verge. Card `600 BRAKING HP`, below it `CUMMINS X15 · 2,100 RPM`.
"A 40-ton truck rolls down a mountain, barely touching its brakes." The last shot is the same picture one slow crank step earlier: the crank comes round to frame 0's top of compression, so "And it starts as the piston reaches..." runs into the loop.

[Script](../../examples/episodes/ep81-audio/plan.json) · [Sources](../../examples/episodes/ep81-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: 40 tons going downhill, hardly any brake. | The whole truck alone on the grade, across the middle of the picture. Then the drum brake: shoes off the drum, no heat, the drum turning. |
| B1–B3 | **First twist, 4.07 s:** the brakes overheat and fade. | On "lean" the shoes go out onto the drum; it reddens to orange by "overheat"; on "fade" the force needle falls and the rim turns blue, while the heat needle stays at its stop. |
| C1–C2 | **Fix:** the engine slows the truck, with up to 600 hp. | The six sawn open, six pistons and six exhaust valves at work, a burst at each cylinder's top; the power needle climbs and reaches its mark on "600". |
| D1–D3 | Downhill the wheels drive the engine, and its pistons press air together. | Arrows on the propeller shaft run from the wheels to the engine and reach it on "drive"; one cylinder: the piston rises, the arrows crowd; the work bar fills up on "work". |
| E1–E4 | **New problem 1:** pressed air is a spring and gives the work back. | The piston over the top, the bar still full; the piston bouncing on the arrows on "spring"; the arrows turn round and push it down; the bar runs down with it. |
| F1–F4 | **Fix:** open the exhaust valve at the top. | The front exhaust valve opens on "opens"; the valve close up; the arrows go out through the port; the piston goes down alone, the bar already empty. |
| G1–G3 | **New problem 2:** the valve opens too late by itself. **Fix:** a lobe of its own. | A chart of the two valves' lift: the dot passes the top with nothing there and climbs the exhaust hump after the power stroke. Then the camshaft: a third lobe slides home on "lobe" and lights up, its rocker on it. |
| H1–H4 | The lobe opens the valve twice, and only when the switch is on. | The chart again: two more humps come up on "twice"; the valve opens on the intake stroke, then at the top; the lever goes through three stages by itself, the solenoid and one line of oil light up. |
| I1–I4 | Recap, the name, and back to the first picture. | Valve, lobe and air in one picture; the whole cylinder with the card `COMPRESSION-RELEASE ENGINE BRAKE`; the six with `JAKE BRAKE`; the road again, the piston climbing. |

## Decisions

- **Script.** The package's nine lines, 163 words, unchanged. No trim was needed. Its dashes are breaths for the voice; in the captions a comma stands in their place (`build_audio.spoken_text`).
- **Voice.** Andrew (edge-tts) at −8 %, lines 1–4 in run 52543226048 (`58d726f`), lines 5–9 in run 52543814592 (`d9f48f3`); one request for all nine lines had failed twice with no audio. 55.92 s, 174.9 words a minute, 1,342 frames. ElevenLabs' Christopher is a separate round: that account is blocked on a payment. If his words fall where these do, only the sound is changed (`-c:v copy`); if they do not, the cut is timed again.
- **First twist, measured on the recording.** Line 2 would have started at 3.937 s, before the 4.0–6.0 s window. 0.13 s of rest was put after line 1 (`build_audio.REST`), no word was added: line 2 starts at **4.067 s**, "overheat" at 5.70 s, "fade" at 6.39 s. `jake_brake_timeline.first_twist` fails outside the window, and fails on estimated words.
- **Cut.** 29 shots, 31 cuts a minute, none under 0.9 s or over 3.6 s; close-ups fill 89 % of the film. Every cut falls on a word of the recording.
- **The name is held back.** `jake`, `compression-release` and `engine brake` are not said, captioned, carded or drawn before line 9 (`kept_secret`, and the captions' own check). The first name comes at 88.6 % of the film, the second at 92.3 %.
- **The shared detail package, from the start** (`docs/detail-assets.md`), and nothing of it was changed:
  - *Units:* `DP.UNIT` (2.5 mm of the scene for a part's millimetre) for the cylinder, the drum brake and the chart; `DP.LIFT` between faces that touch.
  - *Materials:* `cast_iron` (block, head, exhaust pipe, rods and crank webs, rockers, drum, stands, dial cases), `turned_steel` (pistons, honed bore, valves, crank and rocker shafts, lobes, hub, flywheel, propeller shaft), `tempered_steel` (the exhaust valves' heads: straw to bronze from the gas), `plated_steel` (bolts, washers, rings, springs, milled faces), `sawn_steel` (every sawn face: one bright, clean plane with fine saw marks one way), `aged_bronze` (valve guides, bushes), `aged_brass` (the solenoid), `tool_chest_paint` (the brake shoes), `hose` (the switch's cable in its braided sleeve).
  - *Parts:* `hex_bolt`, `socket_cap_screw`, `washer`, `snap_ring`, `coil_spring` (valve springs, the shoes' return spring), `circle`; seen small, they are built with fewer faces (`detail=` 0.5 to 0.8).
  - *Garage:* `props.build()`, with EP.79's worn concrete floor under it.
  - *`look.steady()`* runs on every material in the file, after `RL.upgrade(..., world="keep")`. It holds a metal on one side of the threshold where a mirror's light is counted as a blurred one, so that a shaft does not break up into streaks. The bench's metals are the package's own and stood on one side already, so it changed none of them; on the road it held five of the truck's: `Polished wheel`, `Trailer rail`, `Tread plate`, `Galvanised steel`, `Cast fitting` (the renderer prints the list as `JAKE_DEVICE`).
  - *`gpu_guard`:* `guard_after_reset` is the last line of `build()`, `main()` calls `force_gpu` again whatever the profile, `--require-gpu` ends the run before the first frame when there is no card, and every frame's record holds `device_record`. A test reads the order from the source. No graphics card has been used in this round.
- **The cylinder is sawn, not see-through.** The saw goes through the front pair of valves, the port and the camshaft's side, so that valve, seat, port and pipe are open to the lens. The sawn faces are bright and plain; piston, rod, crank, valves and rockers are whole. The far pair of valves stands behind.
- **One valve of two.** The brake opens the front exhaust valve only, through a pin in the bridge between the two; the normal lobe opens both. That is the sources' own arrangement ([F], facts README).
- **The crank's clock.** Theta 0 is the top of compression at frame 0. Over the film the crank goes through 24 whole four-stroke cycles (17,280 degrees). In the first and the last shot it turns 2.093 degrees a frame; the last frame stands at 717.9. In the shots that explain a stroke it follows the words. Nothing turns more than 0.35 of its own pitch a frame, or it would seem to turn backward.
- **The chart's order** is intake, compression, the top, power, exhaust, from left to right: one cycle around the top, as the crank goes. The package's shot plan had the exhaust hump on the left of the top; then "after the power stroke" would have been before it.
- **The road is the truck alone.** The opening and the loop show a 40-ton tractor-trailer on the mountain grade and nothing else. The x-ray panel with the engine that once stood on two struts over the hood was taken out on the owner's word (2027-01-01): floating over the truck it read as a collage, a black box hung in the sky with two grey rods stuck down onto the bonnet. The truck stands at the picture's centre now, 0.88 of its width with the middle of its box at row 800 (was 0.86 at row 1010, under the panel). The engine and the six are still shown on their own bench (C1–C2, D1, I3).
- **The driveline.** Only the far pair of wheels is there and the near half of the axle is sawn off, so that the propeller shaft with its arrows is open to the lens.
- **Air** is arrows: 36 in the cylinder, six over each piston of the six, a burst of the same arrows at a valve that opens. They are placed by formulas; no particles, no fluid, no smoke, no sparks. Where they leave through the port they go in two files with a clear gap from arrow to arrow, or they would read as something poured; as a spring they wind along the bore into a coil of two and a half turns between crown and head, from one side of the bore to the other, its radius 0.38 of the room under the head, so that it squashes and stretches as the piston bounces on it (E2: wound before `spring`, unwound again on the way back in E3). In the six, each cylinder's six arrows keep their own slots (`AIR[i * 6 + j]`), so a frame's blur never joins an arrow to the neighbouring cylinder. **Oil** is one line of a fixed colour that lights up with the switch.
- **Light.** The garage's own scan lights the bench, with a key lamp from the lens's side and a rim lamp behind; the road has the sky and a key only. The lamps are the ones of the shared look (`realism`), their watts are set by set (`LAMPS`): over the sawn cylinder both are low, because a bright key made its sawn face as white as the cards over it. No strip of light, no light panel, nothing that shines for show.
- **What shines** (`jake_brake_set.GLOWS`): the hot drum and its linings, the air's arrows, the brake's own lobe, the oil's line, the dials' bands and the work bar. The renderer lists every material that gives off light and fails on any other. EP.74's far landscape mixes in the sky's light with distance (`HAZED`): that is air, not a lamp.
- **Nothing is written in the picture.** Dials, chart, bar and switch have strokes and needles only. Words are captions and cards.
- **Nobody is in the picture.** The lever moves by itself, no pedal is shown.
- **Cards** stand 270 px from the top, clear of the subject; the opening's has the scope of its number under it. `COMPRESSION-RELEASE ENGINE BRAKE` is set in two rows. **Captions** have one to six words and at most two rows; `jake_brake_overlay.caption_check` fails a dash, a row over 900 px as drawn, a missing word, and the name before line 9. The widest row is 894 px.
- **Clearances.** Two parts that turn in one another are drawn with 0.12 mm of air, 0.30 mm where the hole was traced; less would let the corners of many-sided bodies cut into each other, more would read as a gap (the contact check allows 0.5 mm of the scene).
- **Weak claims (`say_show`).** Six of the 64 claims (`ton`, `mountain`, `quite`, `top`, and `brakes` twice) only say that their subject is in view, and `spring` is an event on the coil reaching 1.0 — that the arrows are wound, not that the picture reads as a spring. The picture is the judge there; the level-C review read it.
- **The film workflow cannot be started by a push.** `.github/workflows/ep81-jake-brake-film.yml` runs on a push for the three review requests only. The film request and the verdict are not among its paths; the film opens only by hand (`workflow_dispatch` with `film_request`), and then only if HEAD is the request alone, HEAD^ the verdict alone, and the silent review of HEAD^^ was approved. In EP.78 and EP.79 the push of an approval had started a full-size render on Actions' CPUs.
- **Not claimed.** That every truck engine brakes with 600 hp; that the engine brake replaces the brakes; how far, how long or at what angle the brake's lobe opens the valve; a compression ratio, a pressure, a temperature, a noise level; that a drum glows whenever a truck goes downhill; that the picture shows Cummins' own parts. The facts README lists what is drawn larger, slower or simpler than it is.

## Assets

All from [Poly Haven](https://polyhaven.com/license), CC0. Fetched and checked by `jake_brake_assets.fetch()`, never committed. URLs: `jake_brake_assets.url(name)`. The files EP.74 and EP.79 pinned; nothing new.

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
| `asphalt_02_diff_2k.jpg` | the highway | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | the highway | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | the highway | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `worn_asphalt_diff_2k.jpg` | the highway's patches | `8313d3f8d25515d6ef0be59d461cdeb0feb484694eae385711ecf688c0afa4de` |
| `gravel_floor_02_diff_2k.jpg` | the verge | `27c8953655dd2f289106106bb2c2c4845f77152bf1621b3d7091bd43b5083ffc` |
| `withered_grass_diff_2k.jpg` | the slope | `0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e` |
| `withered_grass_nor_gl_2k.jpg` | the slope | `5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9` |
| `sparse_grass_diff_2k.jpg` | the slope | `3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac` |
| `sparse_grass_nor_gl_2k.jpg` | the slope | `5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b` |
| `metal_plate_diff_2k.jpg` | tread plate, trailer metal | `864c9a653acd1f5034c9bbe7f955b18cc9687a81bbdfa805e7a2319939676910` |
| `metal_plate_nor_gl_2k.jpg` | tread plate, trailer metal | `146f8c00874a584bcc4a184643e72f160da2a7568d469198e02b26c9ff93cf43` |
| `metal_plate_rough_2k.jpg` | tread plate, trailer metal | `3cdc139df4ec5b304dd986278c1fb026c67c42e6623f0ee5caa7f373d51c7bef` |
| `rusty_metal_02_diff_2k.jpg` | truck castings, rust | `4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a` |
| `rusty_metal_02_nor_gl_2k.jpg` | truck castings, rust | `a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce` |
| `rusty_metal_02_rough_2k.jpg` | truck castings, rust | `1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a` |
| `rubber_tiles_diff_2k.jpg` | tyres, mud flaps | `a14ed9c9b8235a71ce2d7d0d5d0d949a07b8e895d2b78cb3589a6c755bd95215` |
| `rubber_tiles_nor_gl_2k.jpg` | tyres, mud flaps | `27b1e34b797cf4f8ccbfa8fba1736b0ec6d9e0e14522c095b68fe16d483f2aa5` |
| `rubber_tiles_rough_2k.jpg` | tyres, mud flaps | `5679ff2440d15093bd60df56460199f3b31cdee14bb7bf1983be3af8b8fa60c2` |

## Sound

Made in `jake_brake_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. The engine brake's sound is a run of low pops, a pop for each cylinder's opening, with a flutter and a tick of the valve on it; it sounds on frame 0 already and runs on over the seam. Measured on the whole mix (2026-12-30): −15.2 LUFS, true peak −2.2 dBFS; the voice stands 22.6 dB over the effects in the worst line, 19.3 dB at the worst of the words that matter.

| Shot | Heard |
|---|---|
| A1-hook | BRAAPPP, already up on frame 0, over the road's rumble and the tyres' hum |
| A2-brake | the tyres' hum, a faint shoosh as the shoes come on |
| B1-heat | a metal tick, a hot hiss |
| B2-fade | a whine that sinks with the needle |
| B3-heat | the hot hiss, a tick as the heat needle settles |
| C1-eng | BRAAPPP growing thicker, the needle ticking up |
| C2-hp | the last ticks up to the mark, a ping on it, BRAAPPP under it |
| D1-drive | the driveline's whirr, pulsing as the arrows go by |
| D2-piston | air hissing higher as it is squeezed |
| D3-work | ticks that climb with the bar |
| E1-perfect | the beat alone, a small creak |
| E2-spring | a spring's creak, a hum under pressure |
| E3-return | a tone that falls back |
| E4-allback | the bar ticking down |
| F1-valve | the valve's crack, a burst of BRAAPPP |
| F2-stamp | a ping with the name card |
| F3-escape | a burst of air down the exhaust |
| F4-noreturn | a hollow stroke, a low tone |
| G1-timing | ticks as the dot goes by the marks, a ping at the late hump |
| G2-cam | the lobe, tapped, a soft tone as it lights |
| G3-stamp | a ping with the name card |
| H1-twice | two notes, one a bump |
| H2-precharge | a short puff, backwards |
| H3-release | the valve's crack, a short BRAAPPP |
| H4-switch | the switch: three clicks; the solenoid's clack |
| I1-recap | three short pings, one a phrase |
| I2-name | the channel's sting on the name |
| I3-jake | BRAAPPP in six bursts |
| I4-loop | the opening's BRAAPPP, coming up and running on over frame 0 |

Nobody has listened to it yet.

## Review log

- **Local probes, 2026-12-30** (0.25 of full size, 6 samples, CPU; each opened). Seen and put right: the opening was dark and half under the road's bank (the lens stood inside it; the bank now keeps clear of the lens), the air's arrows burnt to white (3.2 to 1.9), the drum's glow burnt to a pinkish white (4.2 to 1.7, a deeper orange), the bursts over the stack were three bars (rings seen from the side; now gusts of three arrows, and they fade before they reach the card). Opened again after that: 0, 130, 190, 269, 682, 739, 918, 1107, and 0, 130, 190, 269 with the film's own card and captions laid on: nothing covers the drum, the dial or the pistons' tops.
- **Crossings and seats, measured locally** on frames of all seven sets (every pair of parts, triangle against triangle). The first pass found about ninety crossings and five floating parts. Real faults among them: the six's crank and camshaft turned against its rods; the rods' feet went through the crank room's back wall and the floor; the exhaust stack stood in the camshaft; the head was solid round the valves; the normal exhaust lobe cut 2.3 mm into its rocker at full lift; the brake's small piston went into the bridge; the S-cam's flanks cut the shoes' rollers. All were put right in the shapes, none by declaring it a seat. Last pass, 21 frames: no crossing, no gap.
- **Still check, take 1** (run 52601402153, `0895247`): it stopped before it judged anything. The shared check reads `still_frames()` as a list of (frame, shot); this film's gave a dict. The same crash was seen here a minute later; a test now runs the check's own reader on this film's frames.
- **Still check, take 2** (run 52602630705, `7e4df4f`): 6 of 6 PASS (no_clipping, no_floating, opening_hook, part_visible, say_show, realism), 31 key frames. Its pictures do not reach this server, only its verdict.
- **What the gates did not see:** the first frame drawn at half size (430, 32 samples) showed small black notches in the sawn head and block, at the water rooms, the ports' corners and the liner's foot, and four water rooms with a black floor. The flat faces had been cut from a 6 to 12 mm grid, and an ear-cutting triangulation had stopped where a rounded corner's points met. The faces are now cut along their own outlines and the floors fanned from their middle (`jake_brake_mesh.pieces`, `pocket`; `test_flat_faces_are_whole`).
- **Still check, take 3** (run 52605200423, `c16795f`): 5 of 6, no_clipping FAIL: the exact sawn face showed what the coarse grid had hidden, a wedge 0.2 mm high of the head's face lying across both open valves, because the ports' rims stood askew on their seats. The rims are level now (`jake_brake_mesh.port`, `test_the_valves_stand_clear_in_the_sawn_head`).
- **Review stills, take 1** (run 52605272449, `5352bd2`): 34 frames at half size, 32 samples, each shot's key frame; every one opened, the card frames with their card and captions laid on. Put right after it: (a) in the release shots 36 arrows left through the port in 0.6 s, one on top of the other, and read as poured water: they go in two files now, at least 16 mm apart, a third of their distance a frame; (b) at "spring" the arrows lay sideways in clumps: a coil of two turns, its far half dimmer, and they turn over toward the lens instead of through each other; (c) the rim lamp burnt the head's left side white and the key made the sawn face as bright as the cards on it: both are lower for the cylinder set; (d) the gusts over the truck's own exhaust pipes ran into the panel above them and showed as two cyan specks in frame 0: gone, the panel stands right over the pipes; (e) creases in two water rooms' floors; (f) the rocker touched the reveal's card: the camera looks a little higher.
- **Still check, take 4** (run 52609483839, `b985eb6`): 6 of 6 PASS after those changes (no_clipping, no_floating, opening_hook, part_visible, say_show, realism), 31 key frames.
- **The driveline's shot, seen again** (318, take 1): its lower half was bare floor and the wheels stood small beside the engine. Five cameras were tried on it, one build, and opened side by side; the one from the engine's end (52 degrees round, 24 up) shows wheels, axle, shaft and engine on one diagonal, 1.4 times larger, and the painted arrows running all the way from the hub to the flywheel. Opened with its captions at 289, 318 and 335.
- **Review stills, take 2** (run 52609552547, `b20b34c`): 173 frames at half size, 32 samples: the first second, both sides of all 28 cuts, the loop, each shot's key frame. Its own report judged the opening (PASS: the truck 0.87 of the picture's width) and the loop (PASS: the picture changes as much over the seam, 3.2, as between any two frames beside it). Both sides of every cut were opened small, the changed shots at their own size, five card frames with card and captions. Seen to be right now: the air leaves in two files, the coil has two turns, no glare on the head, no specks on the road, the rocker stands clear of the reveal's card. Seen to be wrong and put right after it: over the first shot the truck slid 217 pixels to the left, so that its nose and the first cylinder were out of the picture from the middle of the shot on, and the last shot began with the trailer cut off; the lens now goes 0.90 of the truck's way with it instead of 0.55, and truck and panel stay whole in both shots (30, 57, 1257, 1300 drawn again and opened with card and captions).
- **The extra lobe's way onto the shaft** (strips of 858 to 914 and 1077 to 1115, small, opened): the lobe came in through the air, 5 frames in front of the shaft's end. The contact check had been told to excuse it. It now grows out of the shaft's own end and slides home along it, the excuse is gone from the code (`test_the_extra_lobe_is_never_in_the_air`), and nine frames of the slide were measured: no crossing, no gap. The lever's shot had nothing wrong.
- **Silent review, level C** (run 52646055558, `94c2abe`, 540×960 at 0.5×, CI, $0): 10 of 10 automatic gates PASS, 28 of 29 shots read, 12.1–18.5 s not stretched, facts 26/26, but **three motion faults** the gates cannot see → refused: (1) E2 `spring` (477–513) only partly read: the arrow cloud overlapped, the 8 frames of turning to the coil blurred, and the coil (a vertical helix) stood as two rows of dots and sideways arrows, the bounce only 10–23 px; (2) G2 f914→915: the brake rocker, its roller and the small piston appeared whole in one frame (4.9 % of the picture); (3) in the six (A1 f12, C1, C2, D1, I3, I4) the air arrows smeared sideways onto the neighbour cylinder in 34 frames, `AIR[n % ARROWS]` numbering them afresh each frame.
- **R2, the three motion faults** (`test_ep81_jake_brake` 192 passed): E2 turns the crank 42.4° + 20° damped (crown travel 165 px at 540 wide, 92–100 px of it while `spring` is said); the arrows reorder by where they stand across the bore and wind into a coil of 2½ turns along the bore (radius 0.38 of the room; `jake_brake_sim._coil_order`), formed before `spring` (f500, word at f501), held on the word, unwound through E3 before `pushes`; E3 now starts where E2 ends (θ 754.0; camera lift 0.09→0.11 so the piston still stands clear of the captions) and its way is re-cut so E3 and E4 each still drain their share of the work bar. G2: the lobe, the brake rocker, its roller and the small piston are shown from f900 on (thin at the shaft's end, sharing the lobe's slide along the shaft) and seat at f915; the pin and valve train follows the lobe lift through the slide (`on`: `fitted > 0`); frames 897–922 measured: no crossing, no gap. The six: `AIR[i * 6 + j]` keeps each cylinder's six arrows (34 smeared frames → 0). Three regression tests: `test_the_air_is_a_spring_before_the_word`, `test_the_brake_parts_slide_in_with_the_lobe`, `test_every_air_arrow_keeps_to_its_own_cylinder`.
- **R3, the brake's parts at G2-cam's first frame** (`test_ep81_jake_brake` 193 passed): the level C review of take 7 (`f5a1f80`) still found the brake's lobe, rocker, roller and small piston absent until f900 and all four shown in one frame (5.40 % of the picture changed at f899→900, 3.15× the frames beside it); the rest of the film passed (29/29 shots read, E2 spring and the six's arrows clear). They now rest, whole, at the camshaft's end from G2-cam's first frame (f858; `G2_WAIT` = 0.28: full thickness, 17.3 mm short of its lane, on the shaft) and slide home together on "gets an extra lobe", seating at f915 (99.6 % at f914). A frame's move is no faster than before (lobe centre ≤ 6.7 px at 1080 wide). Frames 858–923 measured: no crossing, no gap. A 0.25× probe of f894–923: a frame's changed area is 0.78–1.19× the median of the five frames either side (f899→900: 0.93×, was 3.15×). A new regression test reads every shot's parts on every frame: no part arrives or leaves inside a shot (`test_a_shot_shows_the_same_parts_from_its_first_frame_to_its_last`); `visible_action` now asks for 90 % of the real slide width (0.72) since the pose waits at `G2_WAIT`. Still check take 8: 50 key frames (G2: 850, 858, 880, 899, 900, 903, 906, 910, 913, 914, 915, 918).
- **R4, the hook and the loop without the x-ray panel** (`test_ep81_jake_brake` 191 passed, 2027-01-01): the owner opened the 1080 master's frame 0 and saw a great black box of the six hanging over the truck's roof, with two thin grey rods stuck down onto its bonnet. The panel, its struts and the engine posed in it are gone from the road set (`jake_brake_road.panel`/`struts`, `jake_brake_sim.road_pose`): the truck alone is drawn, larger and at the centre of the picture (0.88 of its width, the middle of its box at row 800; was 0.86 at row 1010, under the panel). The panel's board, its rods' windowed materials, its seat pairs and the running-fit joints it alone needed went with it; no gap is declared at the bench now. `say_show`: the last two words of line 9 fall on the loop shot, which no longer draws a piston: `reaches` reads the loop's own reset event (the crank passes 630°) on the truck, and `piston` is one exempt claim (1 of the 2 allowed) with its reason written. Gates 11/11 PASS (`opening_hook`: the truck 1.0 in frame and 0.88 of the width; `caption_clear` 1.0 in both road shots; `loop_seam` PASS). Changed frames: **0–58** (A1-hook, 59) and **1257–1341** (I4-loop, 85) — 144 of 1,342; the other 1,198 frames stand as rendered. Still check take 9 (run 53106629899, `065d31d`): 6 of 6 PASS (no_clipping, no_floating, opening_hook, part_visible, say_show, realism), 57 key frames with no crossing or gap, 158 scanned frames; say_show level B PASS on the rendered frames. Review stills take 9 (run 53105401918, `b6f3cbb`, 45 frames at 0.5×, 32 samples): opening_hook PASS (the truck 1.0 in frame, 0.862 of the width), loop PASS (the seam's change 2.63 against 2.67 beside it).

## Not done

- Nobody has played the film from start to end: there is no film yet, only stills.
- Nobody has listened to the voice or the mix.
- No silent review, no full-size render, no graphics card, no upload. Christopher's voice is a later round.
