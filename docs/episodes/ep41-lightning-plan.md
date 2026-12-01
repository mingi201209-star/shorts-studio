# EP.41 plan: what happens when lightning hits a plane in flight? (Built to Get Hit part 10)

Owner: "그렇게 해. 몇개 만들어. 디테일을 살리고 재밌게" (2026-11-30). The rules from the first build: the next part's teaser comes with
it, and earlier episodes are not rebuilt (playbook section 10). On 2026-12-01 the owner said to finish the episodes in progress and
plan the next one together ("원래 만들고 있던거까지만 만들고 그 다음 영상은 나랑 같이 상의해서 최상급으로 만들자"), and kept EP.42's
topic for this film's teaser ("그대로 가").

## Facts (sources in the publish kit's claims check)
- An airliner is struck by lightning about once a year on average; the bolt usually attaches at the nose or a wingtip and leaves
  from the tail (or the other wingtip).
- The current runs through the conductive skin around the cabin (a Faraday cage), so nothing reaches the people inside.
- Composite (carbon-fibre) airliners embed a fine copper (or other metal) mesh or foil in the skin to carry the current.
- Fuel tanks are designed so no spark can form inside (bonded and sealed fasteners, thicker skins, sealant caps).
- Parts are certified with test strokes up to 200,000 amps (SAE ARP5412 waveform A).

## Narration (Bumper, ElevenLabs; 97 words, 31.2 s, 194 wpm; examples/episodes/ep41-audio)
1. What happens when lightning hits a plane in flight? (frozen first, EP.40's teaser)
2. Most planes get hit about once a year, usually on the nose or a wingtip.
3. The current races along the metal skin and leaves from the tail.
4. The skin works like a cage, so nothing reaches the people inside.
5. Carbon fiber planes hide a copper mesh in the skin to do the same job.
6. The fuel tanks are built so not even a tiny spark can form inside.
7. To prove it, they blast parts with two hundred thousand amps of fake lightning.
8. And yes, my hair stood up. I don't have hair.

## Shots (benchmarks/plane_lightning/lightning_timeline.py)
| Row | Shot |
|---|---|
| A1-storm / A2-nose (frozen) | An airliner at night in a storm; a bolt hits its nose and leaves from its tail; the strike again in slow motion at the nose. |
| B0-nose | From ahead and below: the nose is hit again, on "nose". |
| B1-wingtip | From behind the left wing: a bolt hits the winglet. |
| C1-current / C2-tail | Bright beads race over the skin from nose to tail; the exit at the tail. |
| D1-cage | The fuselage as a glowing wire cage, the cabin's seats and passengers safe inside. |
| D2-people | Bumper calm at his window, the current racing round it. |
| E1-carbon / E2-mesh | The airliner in black woven carbon, struck; a skin panel with its top ply peeled back, the copper mesh glowing. |
| F1-tank / F2-sealed | X-ray with the sting: the fuel tank in the wing; a cut-away: sparks on the outside, the fasteners sealed, the fuel calm. |
| G1-lab / G2-arc | The test lab: a skin panel under the electrode, the capacitor bank; the arc hits the panel. |
| H1-hair / H2-bald | Inside: Bumper pats his head on a flash; then shrugs, bald. |

## Model (benchmarks/plane_lightning/lightning_motion.py)
- A flash of four return strokes in 0.45 s, each peaking at about 30 kA (typical); the test stroke 200 kA. The current beads are a
  picture of the path (the real current crosses the plane in microseconds). Tests: tests/test_ep41_lightning.py.

## The part-eleven teaser, in the first build
- EP.42's first line, recorded first and frozen: "What happens when space junk hits the space station?"
- EP.42's opening (frames 0-123, CI run 46621895267): a station module over the Earth, a chip of junk streaks in and hits on
  "hits"; then the hit in extreme slow motion at the shield cut away (bumper sheet, gap, wall), the cloud spreading to the wall.
- The line: "Subscribe for part eleven: what happens when space junk hits the space station?" (examples/episodes/ep41-audio/tail).
  The tail is EP.42's frames 0-121; every tail gate PASS (the mix at -15.1 LUFS, true peak -1.9 dBFS, the line 15.8 dB over the
  effects). 36.29 s.

## CI result (run 46618661378, 1080x1920, 16 samples)
- Every gate PASS: physics, pace (194 wpm, 30.8 cuts a minute), opening hook, scene alignment, telemetry, visible action, no scene
  text, smoothness, black opening, captions (widest 739 px), audio (-15.2 LUFS, true peak -1.9 dBFS, the lines 10.9 dB over the
  effects). 749 frames, 31.2 s.
- Delivered: ep05-review/EP41-lightning-hits-plane.mp4 (sha256 3b90b52a...), with part eleven's teaser.

## Teaser rebuilt with EP.42's photoreal opening (2026-12-01, before upload)
- The owner asked for EP.42 to be remade photoreal ("존나 사실성 있게"), and allowed EP.41's tail to be rebuilt from the new opening
  (EP.41 had not been uploaded). The tail is now EP.42's photoreal frames 0-121 (CI run 46652886476: the whole station from NASA's
  model, 420 km over the Earth from NASA imagery, the junk's glint, then the stuffed Whipple shield cut away) with EP.42's opening
  sound; the line and the film part are unchanged. Every tail gate PASS.
- Delivered: ep05-review/EP41-lightning-hits-plane.mp4 (sha256 4e958aae...), 36.29 s.
