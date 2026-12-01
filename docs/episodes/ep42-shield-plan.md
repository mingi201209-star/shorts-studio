# EP.42 plan: what happens when space junk hits the space station? (Built to Get Hit, part eleven)

Owner: "그대로 가" (the topic EP.41's teaser promised), then "존나 사실성 있게." (2026-12-01): the film was remade photoreal before
either EP.41 or EP.42 was uploaded, and EP.41's tail rebuilt from the new opening (the one allowed exception to "earlier episodes
are not rebuilt"). The teaser for part twelve comes with this build (owner: "처음 만들 때부터 예고를 붙여").

## Facts (checked)
- Low-orbit debris hits at about 10 km/s (about 22,000 mph), roughly ten times a rifle bullet (NASA ODPO).
- Whipple shield: a thin aluminium bumper held off the hull; the station's stuffed Whipple has Nextel and Kevlar cloth between the
  2 mm bumper and the 4.8 mm wall, 11.4 cm apart (NASA JSC HVIT).
- May 2016: a 7 mm chip in a Cupola window from a flake a few thousandths of a millimetre across (ESA).
- Objects over about 10 cm are tracked; the ISS manoeuvres out of the way (NASA ODPO; NTRS 20180001749).

## Narration (Bumper, ElevenLabs; frozen in examples/episodes/ep42-audio)
1. What happens when space junk hits the space station? (frozen first, EP.41's teaser)
2. Even a paint fleck hits at twenty-two thousand miles an hour, ten times faster than a bullet.
3. So the walls wear a bumper: a thin metal sheet a few inches off the hull.
4. The junk punches through and shatters into a spray of molten bits.
5. Layers of Kevlar and ceramic cloth catch that spray before it hits the wall.
6. In 2016, a flake smaller than a grain of salt chipped this window.
7. Anything softball-sized is tracked, and the station moves out of the way.
8. Yes, it's really called a bumper. No, not after me.

## Shots (every line's shot shows what it says; no text but the captions)
| Rows | Picture |
|---|---|
| A1-orbit / A2-burst (frozen) | The whole station (NASA's model) 420 km over the Earth (Blue Marble + NOAA-20 VIIRS); a glint streaks in and hits on "hits"; the hit again in extreme slow motion at the stuffed Whipple cut away at true thickness. |
| B1-race | A paint fleck and a bullet side by side; the fleck pulls away. |
| C1-panels / C2-gap | Columbus wearing its shield panels; one panel lifted to show the gap to the hull. |
| D1-punch / D2-spray | The junk punches the bumper; behind it, the molten spray. |
| E1-cloth / E2-wall | The cloth layers bulge and hold; the wall behind untouched. |
| F1-cupola / F2-chip | The Cupola over the Earth; inside at the window, the chip. |
| G1-tracked / G2-dodge | A dead rocket stage tumbling; the station fires its thrusters and moves. |
| H1-bumper / H2-shrug | Bumper floating in the Cupola, then shrugging. |

## Model
benchmarks/space_shield/shield_motion.py: 1 cm aluminium sphere (1.41 g) at 10 km/s: 22,369 mph, 11.1 bullets, 70.7 kJ; the cloud
spreads the hit over about 83 times the area. Gate PASS.

## The part-twelve teaser, in the first build
- EP.43's first line, recorded first and frozen: "What happens when a spacecraft hits the air at twenty-five thousand miles an hour?"
- EP.43's opening (frames 0-127, CI run 46677759839): Orion's crew module at true size, 95 km over the Pacific on the day Artemis I
  came home (NOAA-20 VIIRS, 11 December 2022), wrapped in plasma that flares on "hits"; the glowing heat shield close up; the
  plasma wake from behind.
- The line: "Subscribe for part twelve: what happens when a spacecraft hits the air?" (examples/episodes/ep42-audio/tail).

## CI result (run 46652886476, 1080x1920, 32 samples)
- Frames 0-816 rendered. The final job's opening-hook gate failed on a measurement bug: the station's subject box was a hand-set
  3D box whose near corners projected far outside the picture (58 % "in frame") while the whole station is in the picture. The box
  is now measured from the station's true silhouette (hook_gate.silhouette_box, a one-sample mask through an over-wide copy of the
  camera); frames 0-23 re-measured with the renderer's --telemetry-only pass (examples/episodes/ep42-audio/opening-subject-boxes.json:
  100 % in frame, 76 % of the width), and the gates re-run on the same frames (frames_run 46652886476).
- Re-run (CI run 46697308001, the same frames): every gate PASS: physics, pace, opening hook (100 % in frame), scene alignment,
  telemetry, visible action, no scene text, smoothness, black opening, captions, audio (-15.1 LUFS, true peak -1.9 dBFS, the lines
  11.4 dB over the effects). 817 frames, 34.04 s.
- Part-twelve tail: EP.43's frames 0-127 with its opening sound 4 dB down under the line (--tail-fx-db -4: at 0 dB the line was
  only 7.4 dB over the reentry roar); every tail gate PASS. 39.38 s.
- Delivered: ep05-review/EP42-space-junk-station.mp4 (sha256 9e5da079...).
