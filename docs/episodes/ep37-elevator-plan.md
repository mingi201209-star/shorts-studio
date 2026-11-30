# EP.37 plan: what stops an elevator from falling if every cable snaps? (Built to Get Hit part 6)

Owner: go-ahead for parts 4-6 (2026-11-27); "시작" (2026-11-28). Rules this film follows from the first build:
- the next part's teaser comes with the first build (2026-11-28: "처음 만들 때부터 예고를 붙여");
- earlier episodes are not rebuilt (2026-11-30: "이전편은 고치지 말고 한번 만들 때 예고까지 한번에 넣어");
- "디테일을 살리고 재밌게" (2026-11-30).

## Facts (sources in the publish kit's claims check)
- Traction elevators hang on several steel hoist ropes, typically four to eight. The set is sized with a large safety factor,
  so a single rope can hold a loaded car.
- The overspeed governor in the machine room carries a separate rope loop tied to the car's safety linkage. When the car
  overspeeds (here 115 % of the rated speed), flyweights on the governor sheave swing out and a pawl locks the sheave. The stopped
  rope then pulls the linkage on the still-moving car, and wedges in the safety gear jam against the guide rails.
- Progressive safety gear stops the car at an average of 0.2-1 g.
- Elisha Otis demonstrated the safety brake at the 1854 New York exhibition (Crystal Palace) by having the hoist rope of his own
  platform cut. A wagon spring engaged ratchet teeth on the guide rails.

## Narration (Bumper, ElevenLabs eleven_multilingual_v2; 113 words, 35.7 s, 190 wpm; examples/episodes/ep37-audio)
1. What stops an elevator full of people from falling if every one of its cables snaps? (frozen first, EP.36's teaser)
2. There are four to eight cables, and any one could hold the car alone.
3. If they all broke, a second rope would catch you, the governor rope.
4. It loops up to a wheel in the machine room. Spin it too fast, and weights fly out and lock it.
5. The locked rope yanks a lever on the car, and steel wedges jam against the guide rails.
6. It stops in about three and a half feet: a hard squeeze, not a crash.
7. Yes, that's me in there, again.
8. Elisha Otis proved it in 1854 by cutting his own rope.

Pace: the first takes read at 209 wpm, over the 200 limit. Lines 2 and 4-8 were re-recorded at speed 0.92 (eleven.py capture now
takes an optional speed in the plan), and two words were trimmed ("First," and "The car"). Line 3 keeps a default-speed take.

## Shots (benchmarks/elevator_safety/car_timeline.py; rows start on the voice's cues)
| Row | Shot |
|---|---|
| A1-caught (frozen) | The cutaway shaft: the car behind glass with Bumper and two passengers, the wedges biting the rails in sparks, the broken rope ends whipping. |
| A2-wedge (frozen) | Close: a wedge on the rail. |
| B1-ropes | From the cutaway at the car's top: the hitch and the five hoist ropes running up, lit by the car-top light. |
| B2-one-rope | Up the ropes from the hitch; one rope glows: it alone holds the car. |
| C1-snap | The ropes snap above the car. |
| C2-governor-rope (reveal) | X-ray with the sting: the governor rope and the safety gear glow beside the car. |
| D1-machine-room | The machine room: traction machine (motor, brake drum and shoes, drive sheave, five ropes down through the floor), controller, the governor on its stand with its rope loop. |
| D2-flyweights | Close: the red toothed governor sheave turns, its flyweights swing out, the pawl drops into a tooth and locks it. |
| E1-lever | X-ray under the car: the locked rope pulls the lever up. |
| E2-wedges | From below: a wedge jammed on the rail, sparks. |
| F-drop | The drop laid out in safety yellow beside the car (3.6 ft from the break), the car stopping on it. |
| G-thats-me | Through the glass: Bumper waves. |
| H-otis | 1854: the open platform on its toothed tower, a man in a dark coat on it, a crowd below; the rope is cut on "cutting" and the platform is caught. |

## Model (benchmarks/elevator_safety/car_motion.py)
- The car runs down at 2.0 m/s when every rope breaks. It falls free until 2.3 m/s, when the governor trips. The pawl and the
  rope pull the wedges shut in 0.08 s, then the gear holds 0.6 g. Result: 1.09 m (3.6 ft) from the break to the stop, in 0.64 s.
- The governor: the sheave (0.30 m) turns with the rope until the trip and then stays locked. The flyweights are half out at
  the rated speed and fully out at the trip.
- 1854: the cut platform falls free until the pawls catch the next teeth, half the 0.3 m tooth pitch on average.
- Gates: the drop, the 0.2-1 g band, the governor's trip and lock, the platform's catch (tests/test_ep37_elevator.py).

## Storyboard notes
- The opening (frames 0-107) is frozen. It was rendered first as EP.36's teaser, and its code path is unchanged:
  - the governor rope keeps its opening thickness there;
  - the car-top and shaft lights are off there.
- First passes:
  - the car-top shot was dark: a car-top inspection light and a light at the top of the shaft;
  - the governor read as a toy: a red sheave with steel teeth round the rim, two orange flyweights along its face, and a pawl
    that drops into a tooth;
  - the machine room was bare: a ceiling, a hoist beam, a controller cabinet with a green status lamp, a strip light, and the
    traction machine with its brake shoes and five ropes;
  - the drop marker was hard to see: a wider sheet, the camera closer;
  - a crowd member in 1854 was too close to the camera.

## The part-seven teaser, in the first build
- EP.38's first line was recorded first and frozen (examples/episodes/ep38-audio/line1): "What stops a roller coaster at sixty
  miles an hour when the power goes out?" (3.70 s).
- EP.38's opening (frames 0-107) is built and rendered first: a train full of crash-test dummies with Bumper in front dives off
  the last drop as the park's lamps go out, then a copper fin slides between the magnets.
- The line: "Subscribe for part seven: what stops a roller coaster with no power?" (3.80 s), frozen in
  examples/episodes/ep37-audio/tail. The tail is EP.38's frames 0-101 (4.25 s); the film with it is 39.9 s.
- Built from CI run 46512625234 (EP.38's opening shards) on the CI final of run 46516747795: the tail gates all PASS (film part
  unchanged at 53.6 dB PSNR, tail frames hash-matched to EP.38's frame records, captions say the line, no frozen frame, the mix
  at -15.2 LUFS, true peak -1.7 dBFS, the line 8.6 dB over the effects). 958 frames, 39.92 s.

## CI result (run 46516747795, 1080x1920, 16 samples)
- Every gate PASS: physics, pace (190 wpm, 21.9 cuts a minute), opening hook (subject 100 % in frame, 44 % of the width),
  scene alignment, telemetry, visible action, no scene text, smoothness, black opening, captions (widest 683 px), audio
  (-15.1 LUFS, true peak -1.7 dBFS, the lines 9.3 dB over the effects). 856 frames, 35.67 s.
- Delivered: ep05-review/EP37-elevator-safety-gear.mp4 (sha256 06d93265...), with part seven's teaser.
