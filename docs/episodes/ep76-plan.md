# EP.76 · Why a Tiny Fan Spins at 200,000 RPM (Turbocharger)

한국어 가제: 「20만 RPM 작은 팬 — 터보차저」

Branch `ep76-turbocharger` from `ep74-tanker-baffles` at `183f5d82`. Stage 1: script, cut, set, sound, gates, stills. No film render, no review verdict, no upload.
Look: EP.66's daylight and worn metal, EP.74's real sky and scanned maps. Package and gates: EP.74.

**First frame:** the turbine wheel of a turbocharger sawn in half, large in the picture, its blades turning and red at their tips, hot arrows going in and out of it; beside it a coin on a little stand, half the wheel's width. Card `200,000 RPM`.
"This tiny fan can spin 200,000 RPM. That's 25 times an engine at 8,000." The last shot is the same picture, ending one frame before it; its line, "And it all hangs on one part", runs into "This tiny fan": both point at the turbine wheel.

[Script](../../examples/episodes/ep76-audio/plan.json) · [Sources](../../examples/episodes/ep76-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: a small wheel, far faster than its engine. | The turbine wheel turning from frame 0 beside a 24.3 mm coin, the picture pushing in and swinging round it; the crank turning at a 25th of the wheel's drawn pace. |
| B1–B4 | **Fails:** more power needs more fuel, that needs more air, and a normal engine only gets what the atmosphere pushes in. | Embers in the cylinder; the inlet valve opening on "air"; a thin stream in the runner; a cylinder with a few motes in it. |
| C1–C7 | **Fix 1:** waste exhaust turns a wheel; a second one on its shaft packs air in. | Hot arrows out of the engine and through the turbine; the shaft with both wheels; cool arrows into the compressor's scroll; the same cylinder filling up. |
| D1–D3 | **New problem 1:** that shaft spins beside 1,050 °C exhaust. **Fix:** it rides on oil. | The glowing wheel by the bearing; the oil's cut face, above and below the shaft. |
| D4–D6 | Two films, one either side of the journal bearing. | The slice end-on: the outer film fills from the feed while the inner gap is dry; then, closer and from the other side, the inner one fills; then the bronze ring between them. |
| D7–D9 | Shut off hot, the oil bakes; coolant and a shield hold the heat back. | The shaft runs down, the film turns to black crust; arrows in the water jacket, beside a wheel gone cold and still; the turbine side taken off to show the heat shield. |
| E1–E3 | **New problem 2:** too much boost, and the engine knocks. | Bigger, faster arrows and a boost gauge's needle running into the red; on "knock" a second flame front crossing the chamber and a jolt of the piston, on "damaged" a bite burnt out of its crown; pressure climbing a sawn-open hose, and on "one bar" the can's plate and rod starting down, the flap still shut. |
| E4–E7 | **Fix:** a flap lets exhaust go round the turbine. | The flap swinging open on "opens"; most of the arrows leaving by it, thinner ones still going through the wheel; the gauge's needle climbing and standing still on "stops". |
| E8–E9 | 1962: 6 psi, and a spray of water and alcohol. | One wide shot under the card `1962` (no Oldsmobile is drawn): the boost gauge standing at 0.41 bar, 6 psi, and the wastegate held partly open, both whole between the card and the captions; mist from the nozzle on "sprayed". |
| F1–F4 | **New problem 3:** squeezed air is hot, thinner, and the engine knocks sooner. | The scroll's arrows turning from pale to orange on "gets hot"; hot air reaching the cooler; a full cylinder thinning to a third in front of us, then, still on its way up, knocking on "knocks". |
| F5–F7 | **Fix:** thin fins cool it on the way. | Arrows through three opened tubes, losing three quarters of their colour; the opened tank, its air cooled up to a level at 75 % while the arrows that leave it turn from orange to the same share of cool; the whole intercooler. |
| G1–G4 | The four parts again, a short line each. | Turbine, inner film, flap, fins: each in the state its line names. |
| G5–G6 | Payoff, and the loop. | The whole sectioned unit with its name; then the opening. |

Cards: 200,000 RPM, 1,050°C, WASTEGATE, 1962, INTERCOOLER, TURBOCHARGER. Nothing else is written on screen but the captions.

## Decisions

- **Script.** 7 lines, 247 words. The first Andrew take ran 91.5 s, past the 60 to 90 s asked for, so lines 4 and 5 were cut down and read again: 88.6 s, 163.9 words a minute. After the first Level C review five sentences were rewritten (a naturally aspirated engine at 8,000 rpm; "that fast"; "Extra exhaust"; "the engine knocks sooner"; the turbine wheel as the one part) and read again at −8 % (at −10 % the rewritten lines ran 90.26 s, past the 90 s bound); with the pauses tightened (`GAP_S` 0.22, `MAX_PAUSE` 0.13) it runs 86.97 s, 170.4 words a minute. Longer than a usual episode by the owner's go-ahead for a domino chain (`length_rule(extended=True)`).
- **Light.** One Poly Haven sky (4K EXR) is the world, and its own sun is the only sun. `RL.upgrade` keeps it (`world="keep"`). AgX. The two lamps of the shared look only fill the sawn faces and draw an edge, at EP.74's power.
- **Materials.** Cast iron, cast and milled aluminium, bronze, zinc and stainless read scans or brushed grain through image nodes, box-mapped in the part's own space. Every edge carries a 0.6 mm bevel (at the set's 2.5 times scale). Sawn faces are brighter and finer than the skin round them.
- **The cutaway.** Everything in front of the shaft's middle plane is sawn off the castings, the bearing and the films; the wheels and the shaft stay whole, so that they can turn. In D9 the turbine's side is taken off, or the shield could not be seen.
- **Spin and glow.** At 200,000 rpm a wheel turns 139 times between two frames, so the wheels are drawn in slow motion, about 12° a frame. The turbine's 11 blades stand 32.7° apart and the compressor's 12 stand 30° apart: at the first cut's 24° both seemed to turn backward (8.7° and 6° a frame) and were a smear; under half a gap they read forward.
  The crank turns at exactly a 25th of that, 0.48° a frame, so A2 is framed close enough for it to be seen moving. Only the outer tips of the turbine's blades glow (`turbo_geom.wheel_glow`), dull red, and nothing glows once the engine is off (D8, D9).
- **Knock.** Not a simulation: a second front drawn from the chamber's far corner every 0.34 s, a soft sheet of flame about 7 to 9 mm wide wherever it stands (`turbo_sim.shock_sheet`, drawn by the renderer and measured by the gate `soft_front`), that comes up over the first quarter of its way, dies away as it crosses and makes the embers it runs through flare, with a jolt of up to 1.6° on the crank. Its light ends 3 mm over the piston's crown on every frame (`turbo_sim.shock_room`, read by the shader and by the gate). The damage is a piston of its own (`damaged_piston`) that only ever loses metal.
- **The actuator.** The rod's eye is a slot 3.5 mm long, so the rod can be seen starting down at the set pressure while the flap is still shut; then the slot's end pushes the lever. The can and its hose are sawn open like the housings. Real linkages have less play.
- **The gauge.** The picture's own measure of boost, in bar: 1.0 stands straight up, the red band starts at 1.3. No number is printed on it. It is a prop of this bench, not a claim about any car.
- **How much goes round.** With the flap open 65 % of the gas drawn at the scroll's top leaves by it and 35 % still goes to the wheel (`turbo_sim.bypass_share`). No source gives a share: it only says "part of it".
- **1962.** One shot, starting on the word "1962": from "In" to E9 it would last 4.1 s, over the 3.6 s limit of the pace gate.
- **The coin.** 24.3 mm, a plain one, no country's; it stands in the first and the last shot only.
- **Flow.** Arrows, embers and motes on fixed paths. An arrow that turns away from the lens shrinks away before it is seen edge-on (`turbo_sim.whole`); a coolant arrow also before it sinks under the water's face. No fluid simulation, and the picture is no measurement of a flow.
- **The bearing.** The kind most small passenger-car turbos have: one long bronze sleeve that does not turn, with oil outside and inside. The films are drawn far thicker than real (as thin as 7 microns), or no lens could show them. In D4 and D5 they fill one after the other so that each can be told apart; in a running turbo both are full.
- **The names come late.** "Turbocharger" is neither said nor shown before 96 % of the film. Turbine, compressor, journal bearing, wastegate and intercooler are each named once their work has been seen, by a "That's the …" line, and keep that name.
- **Pace.** 44 shots in 86.97 s, 30.4 a minute; three quarters of the time is on close-ups.
- **Loop.** One camera move stands still for the frames round the seam (`turbo_timeline.opening`): G6 dives to the turbine wheel, A1 goes on in. G6's state is A1's counted down to frame 0: the wheels make a whole number of turns over the film, and the arrows arrive where the first frame has them. The whistle's phase meets too.
- **Captions.** Chunks of one to four words, a number kept with its unit, at most two rows. `turbo_overlay.caption_check` fails a dash, a row over 900 px as drawn, or a missing word; the widest is 897 px.
- **The graphics card.** `build()` starts from Blender's factory settings, which forget a card switched on before (EP.74's bug). `force_gpu` runs at the end of `build()` and again in `main()`, whatever the profile, and takes OPTIX, then CUDA; without a card the CPU keeps the work. Every frame's record has `device` and `cards`.
- **Not claimed.** That ordinary or ball bearings cannot survive here (ball bearing turbos are sold); that every turbo has a wastegate or this bearing; that the Jetfire was the very first; how much power a turbo adds; that the one bar and the 15 pounds are the same car's.

## Assets

All from [Poly Haven](https://polyhaven.com/license): "Our assets are all licensed as CC0". Fetched and checked by `turbo_assets.fetch()`, 104.5 MB in all, never committed. URLs: `turbo_assets.url(name)`. The files are EP.74's.

| File | Used for | SHA-256 |
|---|---|---|
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | the sky: light, reflections and what the lens sees | `c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16` |
| `asphalt_02_diff_2k.jpg` | the yard's ground | `28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c` |
| `asphalt_02_nor_gl_2k.jpg` | the yard's ground | `ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21` |
| `asphalt_02_rough_2k.jpg` | the yard's ground | `b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c` |
| `blue_metal_plate_nor_gl_2k.jpg` | smears and gloss of machined and cast metal | `4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550` |
| `blue_metal_plate_rough_2k.jpg` | smears and gloss of machined and cast metal | `dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69` |
| `rusty_metal_04_diff_2k.jpg` | the bench's plate, worn paint | `dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22` |
| `rusty_metal_04_rough_2k.jpg` | the bench's plate, worn paint | `b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d` |
| `rust_coarse_01_diff_2k.jpg` | cast iron: grain, stains | `5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392` |
| `rust_coarse_01_nor_gl_2k.jpg` | cast iron: grain, stains | `495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b` |
| `rust_coarse_01_rough_2k.jpg` | cast iron: grain, stains | `652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885` |

## Sound

Made in `turbo_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. Measured on this cut: −15.2 LUFS, true peak −2.1 dB; no word under 6 dB on average over the effects (the softest instant is 4.8 dB, in "opens", under the flap's click).

| Shot | Heard |
|---|---|
| A1-hook | the wheels' whistle and the gas, already up on frame 0 |
| A2-engine | a slow engine turning over |
| B1-burn | the fuel catching: a soft thump |
| B2-need | the inlet valve's click, a breath of air |
| B4-empty | the breath running out |
| C1-waste | exhaust rushing out |
| C2-spins | the whistle comes in with the gas |
| C7-more | a full breath rushing in |
| D7-coke | the whistle running down, oil sizzling |
| D8-coolant | a low trickle |
| E2-knock | hard metallic taps |
| E3-pressure | the rod's click as it starts down |
| E4-flap | the flap's click and gas let out |
| E7-gate | gas by the open flap |
| E9-spray | a fine spray |
| F1-heats | air squeezed: a rising rush |
| F4-thin | the taps again |
| F5-fins | air through the fins |
| G3-limits | the flap's click |
| G5-reveal | the name's sting |
| G6-loop | the opening's whistle, running on over frame 0 |

Nobody has listened to it yet.

## Review log

- 2026-12-26 and 27, local probes (162×288 to 540×960, 4 to 8 samples), all opened and looked at: one key frame of every shot, frame 0 at half size. Corrected from them: the wheel's step (above); a pink glow; a flat, dark yard; embers like white popcorn in E2; a reveal that hid the compressor wheel (24° to 8° round);
  the shaft's nose hid part of the inner film, so it is shorter; an edge light under the QUALITY tier's floor (16 W, now 62 W: the test caught it).
- 2026-12-27, clip and contact scan of all 45 key frames: the compressor's cover cut into its wheel, the crank's pin and web into the rod and the crankcase's foot, the oil ways ran through the water, the piston stood 0.7 mm off its wall. All rebuilt; the scan now lists nothing.
- 2026-12-27, still check run 51969977011: 6 of 6 PASS (46 key frames, clipping on 218). Review stills run 51970665221: 45 frames at 540×960, 32 samples; nine opened at full size, all 45 seen on the sheets. Corrected from them: flat black patches on the wastegate's pin, the rod's neck and the bracket
  (two faces of one part in the same plane; every part was then searched for such pairs), and E2's embers, which looked like faceted balls and touched the wall (smaller, rounder, held inside the liner). Both runs were asked for again after that.
- 2026-12-27, on the fixed parts: still check run 51972045070, 6 of 6 PASS (46 key frames, clipping on 218). Review stills run 51972067506: 76 frames (one a shot, the first 24, the last 9). On those pictures the opening and the loop gates PASS: the last frame differs from the first by 2.35 grey levels, the frames around the seam by 2.31.
  Eight of these frames were opened (0, 1, 12, 1189, 1327, 1441, 2058, 2126): no black patches, and the embers stay in the cylinder.
- 2026-12-27, Level C review 1 of the 0.5× silent cut (2,127 frames, head `ac99e20b`): **rejected**, 18 of 45 shots "partly", 6 of 12 realism items short, 22 fixes asked for. Its frame numbers belong to that cut. Done on the re-recorded narration (2,087 frames, 44 shots):
  the wheels' step 24° → 12°; the turbine's glow 1.25 over the whole wheel → 0.55 at the blades' tips; the compressor's roughness 0.20 → 0.35 with a dark hub; the coolant's arrows round behind the oil ways, its colour from 0.47–0.53 saturation to 0.14 (HSV of the water's own pixels on two 270×480 probes);
  exhaust and packed-air arrows no deeper than 8 and 12 mm behind the sawn face and at least 13 mm apart; the bypass a part of the exhaust; a knock with a front, a jolt and a damaged piston; pressure in the hose and a rod that moves; E1 and E6 on a gauge; one shot and a card for 1962;
  the two films filled in turn; F4 thinning, then knocking; F6 at 75 %; the opening and the loop on the turbine wheel beside a coin; the stand's black steel read as metal; a flush pipe joint; specks for beads (radii under half, 520 → 1,500 and 360 → 2,200); darker oil.
  Same-part cuts turn at least 30° now. Not done: moving the cards (the shared drawing has one place for them), the wastegate's angular ear and the empty yard (low priority).
- 2026-12-27, local probes of the fixed cut, one or more of every shot (270×480, 6 samples; the first frame and A1's last at 432×768, 10 samples), all looked at. Corrected from them: oil that read as rust, the knock's front showing through the head's ports and beside the barrel, a pink bite in the piston, coolant arrows that shrank away at their paths' ends, a coin cut off at G5's edge, the opening's card over the wheel's top.
  Clip and contact scan of 61 frames (every shot's key frame and the frames round each new motion): nothing crosses, nothing floats. The scan first found the actuator's rod cutting 0.1 mm into the lever's pin; it now slides along its own axis.
- 2026-12-27, Level C review 2 of the 0.5× silent cut (2,087 frames, head `e8ebcc33`): **rejected**, 5 of 44 shots "partly" (D8, E2, E8, F4, F6), 2 of 12 realism items short, 7 fixes asked for; 40 of 40 facts verified, 17 of review 1's 22 fixes stand. Done, with the script, the sound and the cut untouched:
  (1) the front's light and every ember stay over the piston (it had shone in the crankcase at f1162, f1721, f1729); (2) the front's strength 3.2 → 1.5, its band 0.50 → 0.13 of its radius, a torn edge, a fade to nothing at the far wall, a bow bent to the depth of the chamber on each frame, and embers dimmed to half so that it stands out; (3) the piston's bite 0.75 → 0.14 of glow, grey torn metal;
  (4) the tank's grains 0.55 + 0.45 → 0.17 + 0.26 mm, 1,100 → 4,400, in muted colours (saturation 0.72 and 0.96 → 0.45 and 0.45); (5) the arrows out of the tubes and out of the tank as cool as the tank on every frame; (6) E8 at 180 mm instead of 92, on the gauge and the wastegate; its part is now the pair, since the wastegate alone would be 26 % of the picture, under the close-up rule's 35 %;
  (7) the coolant's paths straight in the cut face with short turns behind it, the arrows gone by 34° of turning (at the 50° asked for the water's face had already cut their noses off), at least four whole ones on every frame (0.36 → 0.30 in size).
  Each has a gate in `visible_action` or a test, and the old picture fails it. Also: C4 to C5 6.3° → 31.9° and F1 to F2 8.2° → 33.6° (the entry above said that every same-part cut turned 30°; these two did not); E1 0.45 and C3, D2, F1, F2 0.35 stops darker; the coin's right edge at the end of A1 0.975 → 0.925; arrows that fly straight at the lens shrink away on every path.
- 2026-12-27, local probes of these fixes (238×422 to 540×960, 4 to 28 samples), all looked at: E2 f1158, 1160, 1162, 1168, 1170, 1176, 1180, 1185 and F4 f1717, 1719, 1721, 1725, 1729 (nothing lit under the crown, a thin bow crossing, a grey bite); F6 f1792, 1800, 1810, 1822, 1843 and F7 f1877; E8 f1400, 1447, 1460 (needle left of upright, flap open, both whole);
  D8 f1025, 1029, 1035, 1040; the new angles and exposures f530, 588, 501, 1137, 1555, 1600; the opening f0 and 81. Corrected from them: a front so thin and dim that the embers hid it, then one with an even zigzag, then one that was still a short column in F4 at 540×960 (halved in width and bent); a tank so pale that its level was lost; end-on arrows in C5's scroll from its new angle; crumbs of coolant arrows at the pockets' ends.
  Clip and contact scan of 14 frames in the changed shots (0, 81, 532, 588, 1029, 1160, 1185, 1395, 1447, 1479, 1600, 1719, 1843, 1877): nothing crosses, nothing floats; E8's gauge and wastegate are 73 % visible to the ray casts (the rule: 60 %).
- Not done from review 2's recommended and low rows: a longer shutter on the opening's wheel, the wastegate's angular ear, light in the scrolls' black insides, the oil outlet's flat face and the compressor's gloss, the small gap at the exhaust port, the empty bearing in D9, the bare yard.
- 2026-12-27, Level C review 3 of the 0.5× silent cut (2,087 frames, head `303ae3e7`): **rejected**, 2 of 44 shots "partly" (E2, F4), 1 of 12 realism items short, 1 fix asked for; 40 of 40 facts verified, 6 of review 2's 7 fixes stand. The knock's front, no pillar any more, had become a wire loop and then lightning: a bright band of 0.9 to 3.1 mm with teeth 1.7 times as big.
- **Review 4** (the work on review 3; no new review has been held). Only E2, F4 and F2's hot arrows changed; script, sound, cut, cameras and the blow's timing are untouched.
  (1) The front is a sheet shaped afresh on every frame in millimetres. The part at least half as bright as its brightest is 6.8 to 8.6 mm wide on every frame that shows its edge (31 of 35; on the other four it has run into the far wall or has not come up yet), its edge strays 0.5 to 2.2 mm from a smooth bow, at most 0.30 of the width (0.030 → 0.010 of waviness, 70 pitches → the 22 longest);
  crisp in front, a glow of 38 mm behind; strength 1.5 → 0.85, covering at most 75 % of what is behind it; a fade-in over the first quarter of its way; while small, a filled pocket of fire and no ring; it stands 3 mm behind the sawn face, where it no longer lies over the barrel's edge.
  (2) The embers it runs through flare to 2.1 to 3.2 times the light of those ahead of it (it used to put them out). (3) The embers' colour follows the knock over f1157, 1158 and 1159 (red 0.95, 0.88, 0.66, 0.51, 0.50 from f1156 to f1160) instead of jumping at f1158.
  (4) F2: the red smudges were the hot arrows' mirror images in the sawn face; those arrows are hidden from glossy rays in that shot.
  Gate `soft_front` in `visible_action`, for E2 and F4: width 5 to 9 mm, straying at most half the width, no dark middle while small, no popping in, embers brighter in the front than ahead of it. Review 3's thin torn line, a smooth wire, a torn wide band, review 2's pillar, a ring without a fade-in, a hollow start and the dark lane each fail it in the tests.
- 2026-12-27, local probes of these fixes, all looked at: the chamber's strip at 324 wide, 6 samples, of E2 f1157 to 1162, 1166, 1170, 1176, 1185 and F4 f1717 to 1721, 1725, 1729, 1733 (a wide bowed sheet with a trail, no wire, loop or pillar); f1158, 1160, 1176, 1717 at 540 wide, 8 samples; F2 f1575, 1607, 1620 beside the old stills (no red on the cut face).
  Nine frames down to the crankcase: no orange pixel under the piston's rim. Corrected from the probes: a flat mustard strip, dark spikes from the front's corner, light on the barrel's sawn edge. Clip and contact scan of 14 frames (1157, 1158, 1160, 1166, 1176, 1185, 1190, 1607, 1717, 1719, 1721, 1725, 1729, 1733): nothing crosses, nothing floats.
- Weak points: a blow's first frame (f1158, 1717, 1725) is a rounded pocket with a fairly firm edge. The stills at 540×960 with 32 samples are still to be made in CI.
- Not done: nobody has watched it move or listened to it.
