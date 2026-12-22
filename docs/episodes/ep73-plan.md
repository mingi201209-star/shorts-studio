# EP.73 · Why Your Car Clicks When You Turn 🔩

Branch `ep73-cv-boot` from `ep72-muffler-drain` at `c93f2d9d`.
Look: EP.66's sunlit road and worn metal. Package and gates: EP.72.

**First frame:** behind a steered front wheel, the ribbed rubber boot on the drive shaft is torn open and turning. Black grease leaves the tear in strings
and spatters the lower arm. "This car clicks every time it turns." The last shot is the same boot, one frame of its turn earlier.

[Script](../../examples/episodes/ep73-audio/plan.json) · [Sources](../../examples/episodes/ep73-facts/README.md)

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A1–A2 | The car clicks in a turn. Something tore. | The torn boot turns and throws strings of grease from frame 0; close on the tear, its frayed lips and the grease on the ribs. |
| B1–B3 | The engine drives the front wheels through a bar. | The car rolls by; the half shaft turns behind the wheel, a worn paint dab marking its speed. |
| C1–C3 | The wheels steer too, so the shaft must bend, and a simple joint pulses. | The wheel swings to 28°; the whole boot folds; a universal joint at 38° hurries and drags twice a turn. |
| D1–D4 | The answer: six balls that sit halfway between the two shafts. | Balls and cage alone; the sectioned bell with its Gothic arch grooves; both shaft ends turning together. |
| E1–E3 | The balls need grease, and the grease needs a cover. | Black grease rises round the balls; the boot slides home over the bell; the crimped stainless band. |
| F1–F2 | Every corner folds the rubber. | The pleats close on one side and open on the other; the crease between two ribs cracks and opens under a ring. |
| G1–G3 | Grease out, water and sand in. | Grease thrown on the arch, the arm and the strut; muddy drops and grains land in the tear; the tracks go dull, scored and pitted. |
| H1–H3 | Payoff: the CV joint, and the boot where it started. | The opened joint beside its torn boot; a ball lets go on the word; back to the tear. |
| I1–I4 | Ignore it and the joint lets go. | The broken cage drops two balls; the shaft spins and the wheel side stands still; the car stays put; the opening again. |

Cards: CLICK CLICK, HALF SHAFT, CV JOINT. Nothing else is written on screen.

## Decisions

- **One light.** Low sun from behind on the open side (24°, strength 6, EP.66's strength) with EP.66's sky. The corner and the rig share it; the arch, the arm and the wheel's
  inside stay in cool shade. The two car shots turn the sun and the sky together to rake the car's near side,
  and leave out the close-ups' edge lamps, which burned out the bonnet.
- **Materials.** Matte black rubber with hairline cracks in the creases and road dust on the ribs, near-black grease, ground and worn steel, stainless bands, cast and rusted iron, dusty alloy.
  No enamel colors, nothing that glows, no clear liquid: grease, mud and sand are opaque lit surfaces.
- **The cutaway.** The engine bay and the inner wing are left out so the sun and the lens reach the joint. On the rig a window is sawn out of the bell; the saw cut stays put while the
  bell's tracks and its stub shaft turn past it. On the reveal the boot is slid back along the bar.
- **Slow motion.** The wheel turns three times slower than at 9 mph, so its clicks can be counted: one for each of the six balls. The balls fall 2.4 times slower.
- **The names come late.** The half shaft is named at 9 s because the chain needs it. The CV joint is first named at 77 % of the film.
- **Not claimed.** How long a boot lasts, that a click always means this joint, or that the car is stranded with any other kind of differential.

## Review log

- 2026-12-22, before any render: every shot except the two car shots checked as flat-shaded previews from the film's own geometry (a scratch tool, not in the repo), and three frames a shot
  tested for overlaps, gaps and hidden subjects. Corrected from them: the folded boot cut into the bar, the bar ran into its bearing block and the inner joint, the control arm's plate crossed its bolts,
  the tie rod ended in the air, a worn ball dug into its track, a falling ball caught the cage, and the tear faced away from the lens. Nothing has been rendered yet: materials, light and the car shots are unseen.
- The cut is timed from the plan's estimate until Andrew's capture is in. Then run `python -m benchmarks.cv_boot.build_audio` and check the cues again.
- [Andrew's capture](https://github.com/mingi201209-star/shorts-studio/actions/runs/50934247090) is frozen at -10%. Run `python -m benchmarks.cv_boot.build_audio` to rebuild. 51.685 s (1,240 frames at 24 fps), 182.3 wpm, measured onset 0.06 s. The plan windows do not control the cut; the cues follow the measured words.
- 2026-12-22, revision 3, from the review stills of run 50938151833. The CC0 sedan's box body and its loose mirror are gone: `cv_boot_car.py` builds a curved hatchback on the same hubs (panels,
  lamps, grille and glass cut out of one smooth surface; mirror feet start inside the door) and `cv_boot_road.py` gives the two car shots their own road, verge, fence, power line, trees and hills.
  The hills, fields and trees fade by distance with a haze shader; nothing on the car emits light. The car rolls in at 1.5 m/s (was 1.9) so its front wheel is in the picture sooner.
- Same revision: the packed grease is pushed in as a plug that spreads over the balls (it used to rise as a sheet through the cage, 38 % visible on its word; now 69 %) and is a dull black paste, not chrome.
  The crack and the throw got more sky fill and 0.6 and 0.3 stops. Checked on five local stills; the moving shots and the full playback have not been watched.
- 2026-12-22, first level-C silent review (Claude, at `f33884d4`): **반려** (rejected). 18 of 26 shots read, 8 partly, none unread; two materials below the EP.66 mark.
  Five required items: the worn balls looked like speckled stone (H1, H2, I1); G3's middle was a smear; F2's rib crowns shone like metal tape; a stain spread over F2's ribs and the arm
  before any grease was thrown; G2's sand and water looked like gold beads and beans.
- Same day, the fix pass for it. Causes found, each checked on local stills:
  - The sectioned bell's hard edges were marked once, at rest, while its grooves turn through the mesh; and its flat floor was shaded smoothly into its walls. The edges are now found again in every frame, the
    grooves' lips have a fine chamfer, the mesh is finer and the lands between the grooves go dull with wear.
  - An opening tear pushed the pleats by row number and folded the next rib's crown over itself: that fold was the bright ribbon. The push now follows the distance along the boot, the crowns are round and rubbed clean (crest over valley at f787 and f800: about 1.5, was 2.7).
  - Worn balls stay steel (a dull running belt, softer reflections, a few separate spalls). No grease film before G1. Sand is half as bright and lies in clots; the water is short drawn-out drops with finer ones behind them.
  - Also: thrown grease has tails and many sizes; the saw marks are faint and uneven; H2, D1 and G3 sit about 50, 55 and 90 px (of 960) higher, with 18, 9 and 25 % of the subject's box behind the captions (was 28, 23, 32); D4 is wider, both paint marks inside the picture; the failed joint's balls
    roll out over the cage and bounce once; the car shots are darker (0.27 stop less exposure, their sky dimmed to 0.76 and its colour to 0.70: f138 Y 105.6 → 98.2, f1189 97.8 → 90.3), B2, B3 and I2 0.25 stop lighter; the rig's bright scratches are gone; the road repair has a crumbled edge;
    a "필수" row in a review's task table now blocks the full render.
  - Not done: E3 still shows only the big band, although the line says both ends. Nobody has watched the new shots move; the stills, the half-scale silent review and a second level-C verdict have to be run again.
