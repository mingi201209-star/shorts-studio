# EP.40 plan: what happens when a bird hits a jet engine at full power? (Built to Get Hit part 9)

Owner: "그렇게 해. 몇개 만들어. 디테일을 살리고 재밌게" (2026-11-30). The rules from the first build: the next part's teaser comes with
it, and earlier episodes are not rebuilt (playbook section 10).

## Facts (sources in the publish kit's claims check)
- A big turbofan's fan tips move faster than sound at takeoff power.
- Engines are certified to swallow birds: a large bird (up to 8 lb) may wreck the engine but must not cause fire, an uncontained
  failure or the loss of its mounts; medium birds in a flock must leave it making at least 75 % of its takeoff thrust (14 CFR 33.76).
- Broken blades must stay inside the engine (blade containment, 14 CFR 33.94); fan cases are wrapped in Kevlar (or built of
  composite) to catch them.
- The tests fire real (dead) birds from a compressed-air cannon into a running engine.

## Narration (Bumper, ElevenLabs; 109 words, 33.1 s, 197 wpm; examples/episodes/ep40-audio)
1. What happens when a bird hits a jet engine at full power? (frozen first, EP.39's teaser)
2. Its fan tips move faster than sound, so about seven blades slice through it in under a hundredth of a second.
3. The blades can bend, but no piece is allowed to fly out of the engine.
4. A thick belt of Kevlar around the fan catches them.
5. To prove it, they fire dead birds into a running engine with an air cannon.
6. An eight-pound goose may wreck the engine, but it must not catch fire.
7. Smaller birds in a flock? It must keep three quarters of its thrust.
8. And yes, I had the window seat. I saw everything.

## Shots (benchmarks/bird_strike/bird_timeline.py; rows start on the voice's cues)
| Row | Shot |
|---|---|
| A1-goose (frozen) | Above and behind the climbing airliner: a flock of geese, one flying straight at the left engine. |
| A2-fan (frozen) | Inside the intake, slow motion: the fan turning, each blade going by, the goose arriving (line 2 starts here). |
| B1-tips | The blade tips with pale shock fronts riding on them (faster than sound). |
| B2-slice | The hit in slow motion: seven blades cut through, feathers burst out. |
| C1-bend | The bent blades turning, limping. |
| C2-contained (reveal) | X-ray with the sting: a tip's piece flies off and is caught by the case. |
| D1-kevlar | X-ray: the Kevlar belt glows yellow around the fan. |
| E1-cell / E2-cannon | The test cell: the engine on its stand, the air cannon fires a bird into it. |
| F1-goose / F2-no-fire | The big bird wrecks the fan; it runs down with smoke and no fire. |
| G1-flock / G2-thrust | A flock of small birds goes through; the thrust bars drop and hold at three quarters. |
| H-window | Bumper at the window over the wing, waving. |

## Model (benchmarks/bird_strike/bird_motion.py)
- 3.0 m fan, 22 blades, 2400 rpm: tips at 377 m/s (Mach 1.11). The goose (3.65 kg, 8 lb, 0.8 m long) meets them at 99 m/s
  closing: a blade passes every 1.14 ms, so 7.1 blades cut it in 8 ms.
- Gates: the tip Mach number, the blade count, the goose's mass, the thrust floor (tests/test_ep40_bird.py).

## The part-ten teaser, in the first build
- EP.41's first line, recorded first and frozen: "What happens when lightning hits a plane in flight?"
- EP.41's opening (frames 0-107): an airliner at night in a storm, a bolt hits its nose and leaves from its tail, then the strike
  again in slow motion at the nose. CI run 46597395078.
- The line: "Subscribe for part ten: what happens when lightning hits a plane?" (examples/episodes/ep40-audio/tail). The tail is
  EP.41's frames 0-103; every tail gate PASS (film part unchanged, tail frames hash-matched, the mix at -15.2 LUFS, true peak
  -1.8 dBFS). 37.46 s.

## CI result (run 46596867925, 1080x1920, 16 samples)
- Every gate PASS: physics, pace (197 wpm, 25.4 cuts a minute), opening hook, scene alignment, telemetry, visible action, no scene
  text, smoothness, black opening, captions (widest 806 px), audio (-15.2 LUFS, true peak -1.8 dBFS, the lines 9.0 dB over the
  effects). 795 frames, 33.1 s.
- Delivered: ep05-review/EP40-bird-strike-jet-engine.mp4 (sha256 8cb2bfba...), with part ten's teaser.
