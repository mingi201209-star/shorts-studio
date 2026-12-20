# EP.72 · Why Cars Have a Tiny Hole Under the Muffler 💧

Branch `ep72-muffler-drain` from `main` at `b766f42e`.
Look: EP.66's sunlit road and worn metal. Package and gates: EP.71.

**First frame:** a rusted-through muffler, fallen off the car above it, has just hit the sunlit asphalt with one end. Rust chips are leaving the
contact point. "This muffler just rotted off its own car." The last shot is the same can falling, one frame short of that hit.

[Script](../../examples/episodes/ep72-audio/plan.json) · [Sources](../../examples/episodes/ep72-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The can falls off. The rust started inside. | The right end touches at frame 0, the left end slaps down, chips scatter. Close on the hole in its flank. |
| B1–B3 | Where does water come from? From burning gas. | One gallon of gasoline goes down in a pail as a little over a gallon of water comes up in the next. Vapor at the tailpipe. |
| C1–C4 | It must pass the muffler, and a short trip leaves that cool. | The can under the car; the car rolls to a stop; a magnetic thermometer's needle stops low. |
| D1–D4 | Vapor on cool metal turns back to water. | Sectioned can: vapor drifts in, drops grow on the wall, run down and fill the bottom. |
| E1–E3 | The water is not clean. | The puddle fouls; a pH strip standing in it turns a dull red; the puddle lies on the rusting steel. |
| F1–F4 | Nothing lets it out. | The light goes with the car parked; the puddle is still there at night; two nights pass and the rust spreads; the bottom opens and leaks. |
| G1–G4 | So add a hole at the lowest point. | A 1/8 in bit breaks through; a ring marks the lowest point; a drop lets go; drops wet the road as the puddle sinks. |
| H1–H3 | Payoff: the weep hole, and why it costs so little. | The hole under the car; beside a pencil point; the tailpipe's mouth. |
| I1–I3 | Leave it alone. Seal it, and the story starts again. | Drips under the car; putty closes the hole; the can falls into frame 0. |

Cards: RUSTED OFF, MUFFLER, ACID, WEEP HOLE. Nothing else is written on screen.

## Decisions

- **One light.** Low sun from behind the car's left corner (18°, strength 6, EP.66's color), so it reaches under the bumper and the floor stays in cool shade. The sectioned can stands on the same shoulder in the same sun.
- **Materials.** Brushed stainless with a faint straw heat tint, aluminised pipe, rust, black rubber, galvanised sheet, wet asphalt. No enamel colors and nothing that glows. The pool transmits light and leaves a wet line around the shell.
- **The cut.** The section runs through the weep hole. Water with a flat front on the cut plane is a cutaway convention.
- **The hole comes late.** It is first shown at about 33 s as a fix and first named at 80 % of the film.
- **Not claimed.** Noise, gas leaks and years to failure have no primary source here, so they are not in the script.

## Review log

- 2026-12-20, before any render: 26 of the 30 shots checked as flat-shaded previews from the film's own geometry and the CC0 car (a scratch tool, not in the repo). Corrected from them: the rotted can's hole faced the road, the pH pad was hidden in the water, the perforated tubes covered the drops, the stand's cradle and the strap under the floor each cut into a neighbour.
- [First still check](https://github.com/mingi201209-star/shorts-studio/actions/runs/50627476480): the scene built and rendered, and a gate failed. Its log needs a sign-in, so the scan was repeated outside Blender on each shot's first and last frame and every 24th. It found three overlaps: rust chips flew through the fallen can, the pencil lay on an edge and dug into the can, and the putty's rim dug in as it grew. All three corrected, each with a test. Whether another gate failed too is not known from here.
- [Still check 3](https://github.com/mingi201209-star/shorts-studio/actions/runs/50641543487) passed all six checks and wrote the sheet. The small log copy shows little separation between water and zinc at 189, and bright paint and rear lenses at 348 and 670. These indices refer to the estimated cut.
- [Andrew's capture](https://github.com/mingi201209-star/shorts-studio/actions/runs/50627446952) is frozen at −10%. Run `python -m benchmarks.muffler_drain.build_audio` to rebuild. Trimming pauses and padding the loop gives 51.552 s (1,237 frames at 24 fps), 193.2 wpm and a measured onset of 0.055 s. The raw plan windows do not control the cut. The exhaust close-up starts 120 ms before “tailpipe” and the section view looks down across the vapour on “steam”.
- [First recorded 30-shot board](https://github.com/mingi201209-star/shorts-studio/actions/runs/50642956902) passed. The pails have folded wire handles, rubber grips, weathered zinc and rippling surfaces. The car and the rear lenses still caught too much softbox light. The wet patch fell inside the caption band.
- [Second recorded 30-shot board](https://github.com/mingi201209-star/shorts-studio/actions/runs/50644014352) passed all six checks, including 137 contact and clipping frames and both say-show levels. The daylight fill is lower, the pails transmit light and the last wet patch is clear of the caption band. Check the legibility of the standing water at night in motion.
- Level C is pending. The separate silent review request renders 540×960 at 24 fps and retains the ring and transitions. The review has no title cards, captions or audio. The production request stays unused until approval.
- [First silent review, dbba934f](https://github.com/mingi201209-star/shorts-studio/actions/runs/50645009486) **rejected at level C**. Nine checks passed. The seam scored 6.13 in mean absolute grey-level difference. The drift clock skipped at the cut, and the first rebound zeroed the tilt during the slap. Night detail, vapour, corrosion and the reveal were hard to read. No master approved.
- Second pass checks both ends of the can through impact and projects static landmarks with drift. The night sequence uses a single cycle. The still board includes separate 62 W rim controls at 141 and 967 against 10 W and 8 W respectively. The producer must record explicit level C approval, the successful silent review run ID and its full parent SHA in a dedicated delivery request. Only fresh frames at native resolution and at least 64 samples qualify.
- [56-frame lighting comparison](https://github.com/mingi201209-star/shorts-studio/actions/runs/50660664169) passed six checks. At 141 the road in the second tenth of the picture averaged 184 with the original rim and 113 with the flag. At 967 the fifth tenth changed from 197 to 126. The 270×480 seam measured 2.32 against a limit of 3.93. Visual review found the whole shell and exhaust bounding boxes put the focus behind the hole and the sample. The second board focuses on each local surface and breaks up the rectangular sky reflection with small travelling ripples.
- [Second silent review, b66b948](https://github.com/mingi201209-star/shorts-studio/actions/runs/50664401360) **rejected at level C** despite 10 passing automated checks. The impact and loop now read continuously. D4, E1, E3 and F2 read as boards. The other concerns include the breach, the comparison plate, the road, the seal and wrapped whip cuts. No master approved.
- [Water study A](https://github.com/mingi201209-star/shorts-studio/actions/runs/50674854522) held the cameras and existing ripples fixed. The new shader removed the brushed texture but 72 mW still flooded the reflection. At zero and 9 mW the wall was dark and the tube reflection weak. Study B changes the sight line, separates droplet impacts and narrows the reflected sky. The D4 word cue tracks the formation of a pool above the previous trickle. The visible action check also requires a full pool at the end of the shot.

- [Study B](https://github.com/mingi201209-star/shorts-studio/actions/runs/50675770127) revealed local ripples, but frame 736 averaged 31.9. [Study C](https://github.com/mingi201209-star/shorts-studio/actions/runs/50676346770) split 15 mW between the underside of the pipe and ripple crests. The reflected light bent with impacts, the clean layer changed to brown and the same night frame averaged 42.9 with road at 52.5. The full still pass excludes the tube light itself from glossy rays.

- [Third silent review, c87e17d1](https://github.com/mingi201209-star/shorts-studio/actions/runs/50679757422) **rejected at level C**. All ten checks passed and all 30 shots were at least partly readable. The water reflected flat light shapes, the breached tube was too warm and the seal appeared without a tool. Vehicle detail, water and props fell short of EP.66.
- [Light isolation, 9f01a00](https://github.com/mingi201209-star/shorts-studio/actions/runs/50689663233). With both local lamps off the pale shape, straight slash and lower white shard vanished. With only the tube lamp enabled the slash returned at 547 and 736. Block both glossy and transmission paths to the lamps. The first darker trial lost too much water detail at night.

- [Reflection test B](https://github.com/mingi201209-star/shorts-studio/actions/runs/50690746220) showed the real perforations bending across local ripples with a neutral, darker pool. The reverse angle at −57° moved the leak to the lower edge of the image, but it exposed the open side of the sectioned can. [Test C](https://github.com/mingi201209-star/shorts-studio/actions/runs/50691697286) closed that side. [Test D](https://github.com/mingi201209-star/shorts-studio/actions/runs/50692881343) separated the exterior scale from the dark recess.
- [Final comparison E](https://github.com/mingi201209-star/shorts-studio/actions/runs/50693655344) matched both sides of the shell and levelled the panel. At 547, 585, 682, 736, 776 and 784 neither the flat ellipse nor the straight white slash remained. Night reflections are deliberately subdued. The full board adds 784, 806, 812–814, 1182, 1189 and 1196 to the prior 72 stills.

- [First 80-frame board](https://github.com/mingi201209-star/shorts-studio/actions/runs/50694153527) failed measured visibility at the seal. The old stride of 64 sampled just the spoke under the blade on both 24×64 skins. The repeat traces all in-frame vertices for meshes up to 4,096 points, including all 3,072 plug vertices. Neither the tool nor the 50% visibility requirement was removed.

## Delivery interlock

Only after an actual level C approval, the producer records the decision in a separate commit changing only `docs/episodes/ep72-level-c.json` directly on the successful silent review revision. The JSON fields are `review_run` (numeric run ID), `review_sha` (the complete commit SHA reviewed) `verdict` (the decision in Korean), `review_text` (the original UTF-8 review with line breaks preserved) and `review_sha256` (the lowercase SHA-256 of that UTF-8 text). Only an explicit 승인 qualifies. The next delivery request must be a separate single-file change citing that same run and SHA. The workflow verifies the revision, run and unexpired artifact. It rejects an inline `level_c` field. The file records the decision and does not independently authenticate the reviewer.
