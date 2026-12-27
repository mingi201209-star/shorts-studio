# EP.76 · Why a Tiny Fan Spins at 200,000 RPM (Turbocharger)

한국어 가제: 「20만 RPM 작은 팬 — 터보차저」

Branch `ep76-turbocharger` from `ep74-tanker-baffles` at `183f5d82`. Stage 1: script, cut, set, sound, gates, stills. No film render, no review verdict, no upload.
Look: EP.66's daylight and worn metal, EP.74's real sky and scanned maps. Package and gates: EP.74.

**First frame:** a turbocharger sawn in half, seen from the front: the silver compressor wheel on the left, the glowing turbine wheel on the right, one shaft between them, both streaking round. Card `200,000 RPM`.
"This tiny fan can spin 200,000 RPM. That's 25 times an engine at 8,000." The last shot is the same picture, ending one frame before it; its line, "And it all hangs on one part", runs into "This tiny fan": both point at the turbine wheel.

[Script](../../examples/episodes/ep76-audio/plan.json) · [Sources](../../examples/episodes/ep76-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The hook: a small wheel, far faster than its engine. | Both wheels streaking from frame 0; the crank turning at a 25th of the wheel's drawn pace. |
| B1–B4 | **Fails:** more power needs more fuel, that needs more air, and a normal engine only gets what the atmosphere pushes in. | Embers in the cylinder; the inlet valve opening on "air"; a thin stream in the runner; a cylinder with a few motes in it. |
| C1–C7 | **Fix 1:** waste exhaust turns a wheel; a second one on its shaft packs air in. | Hot arrows out of the engine and through the turbine; the shaft with both wheels; cool arrows into the compressor's scroll; the same cylinder filling up. |
| D1–D3 | **New problem 1:** that shaft spins beside 1,050 °C exhaust. **Fix:** it rides on oil. | The glowing wheel by the bearing; the oil's cut face, above and below the shaft. |
| D4–D6 | Two films, one either side of the journal bearing. | The slice end-on: outer film, inner film, the bronze ring between them. |
| D7–D9 | Shut off hot, the oil bakes; coolant and a shield hold the heat back. | The shaft runs down, the film turns to black crust; arrows in the water jacket; the turbine side taken off to show the heat shield. |
| E1–E3 | **New problem 2:** too much boost, and the engine knocks. | More arrows in the scroll; the burn jumping bright and jittering on "knock"; the actuator and its rod. |
| E4–E7 | **Fix:** a flap lets exhaust go round the turbine. | The flap swinging open on "opens"; hot arrows leaving by it; fewer arrows in the compressor. |
| E8–E9 | 1962: 6 psi, and a spray of water and alcohol. | The wastegate again (no Oldsmobile is drawn); mist from the nozzle on "sprayed". |
| F1–F4 | **New problem 3:** squeezed air is hot, thinner, and the engine knocks sooner. | The scroll's arrows turning from pale to orange on "gets hot"; hot air reaching the cooler; the cylinder a third full of orange motes. |
| F5–F7 | **Fix:** thin fins cool it on the way. | Arrows through three opened tubes, orange to blue; the cool tank; the whole intercooler. |
| G1–G4 | The four parts again, a short line each. | Turbine, inner film, flap, fins: each in the state its line names. |
| G5–G6 | Payoff, and the loop. | The whole sectioned unit with its name; then the opening. |

Cards: 200,000 RPM, 1,050°C, WASTEGATE, INTERCOOLER, TURBOCHARGER. Nothing else is written on screen but the captions.

## Decisions

- **Script.** 7 lines, 247 words. The first Andrew take ran 91.5 s, past the 60 to 90 s asked for, so lines 4 and 5 were cut down and read again: 88.6 s, 163.9 words a minute. After the first Level C review five sentences were rewritten (a naturally aspirated engine at 8,000 rpm; "that fast"; "Extra exhaust"; "the engine knocks sooner"; the turbine wheel as the one part) and read again at −8 % (at −10 % the rewritten lines ran 90.26 s, past the 90 s bound); with the pauses tightened (`GAP_S` 0.22, `MAX_PAUSE` 0.13) it runs 86.97 s, 170.4 words a minute. Longer than a usual episode by the owner's go-ahead for a domino chain (`length_rule(extended=True)`).
- **Light.** One Poly Haven sky (4K EXR) is the world, and its own sun is the only sun. `RL.upgrade` keeps it (`world="keep"`). AgX. The two lamps of the shared look only fill the sawn faces and draw an edge, at EP.74's power.
- **Materials.** Cast iron, cast and milled aluminium, bronze, zinc and stainless read scans or brushed grain through image nodes, box-mapped in the part's own space. Every edge carries a 0.6 mm bevel (at the set's 2.5 times scale). Sawn faces are brighter and finer than the skin round them.
- **The cutaway.** Everything in front of the shaft's middle plane is sawn off the castings, the bearing and the films; the wheels and the shaft stay whole, so that they can turn. In D9 the turbine's side is taken off, or the shield could not be seen.
- **Spin and glow.** At 200,000 rpm a wheel turns 139 times between two frames, so the wheels are drawn in slow motion, about 24° a frame, with the shutter's own streaks. 40° was tried first: the turbine became one glowing lump. The turbine's glow is a gradient,
  hottest where the gas arrives; besides it only the scroll's skin, the embers and the small arrows give light, and all of it little.
- **Flow.** Arrows, embers and motes on fixed paths. No fluid simulation, and the picture is no measurement of a flow.
- **The bearing.** The kind most small passenger-car turbos have: one long bronze sleeve that does not turn, with oil outside and inside. The films are drawn far thicker than real (as thin as 7 microns), or no lens could show them.
- **The names come late.** "Turbocharger" is neither said nor shown before 96 % of the film. Turbine, compressor, journal bearing, wastegate and intercooler are each named once their work has been seen, by a "That's the …" line, and keep that name.
- **Pace.** 45 shots in 88.6 s, 30.5 a minute; three quarters of the time is on close-ups.
- **Loop.** G6 is A1's camera and state counted down to frame 0: the wheels make a whole number of turns over the film, and the arrows arrive where the first frame has them. The whistle's phase meets too.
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

Made in `turbo_sfx.py`, nothing downloaded. A hit sits on the frame its event flips. Under speech the scene drops 8 dB and a hit 16 dB, and a hit in the middle of a word 5 dB more. Measured: −15.2 LUFS, true peak −2.1 dB; the voice stands at least 6 dB over the effects in every word.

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
| E4-flap | the flap's click and gas let out |
| E7-gate | gas by the open flap |
| E9-spray | a fine spray |
| F1-heats | air squeezed: a rising rush |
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
- Not done: nobody has watched it move or listened to it.
