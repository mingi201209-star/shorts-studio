# EP.38 plan: what stops a roller coaster at 60 mph when the power goes out? (Built to Get Hit part 7)

Owner: "그렇게 해. 몇개 만들어. 디테일을 살리고 재밌게" (2026-11-30). The rules from the first build: the next part's teaser comes with
it, and earlier episodes are not rebuilt (playbook section 10).

## Facts (sources in the publish kit's claims check)
- Many coasters brake with eddy-current (magnetic) brakes: copper or aluminium fins on the train pass between rows of permanent
  magnets on the track.
- A conductor moving through a magnetic field carries eddy currents whose field opposes the motion. The force grows with speed,
  so the brakes are strongest when the train is fastest. They need no power, they don't touch the fins, and nothing wears.
- Magnetic brakes alone can't bring a train to a dead stop (the force fades to zero as the speed does). Tyres or friction brakes
  at the station take the last few mph.

## Narration (Bumper, ElevenLabs; 108 words, 35.1 s, 185 wpm; examples/episodes/ep38-audio)
1. What stops a roller coaster at sixty miles an hour when the power goes out? (frozen first, EP.37's teaser)
2. Those copper fins under the train slide between rows of magnets.
3. A metal fin moving past a magnet gets swirling eddy currents, and they push back.
4. The faster you go, the harder they push, so the train slows down smoothly.
5. They need no power, no contact, and nothing that wears out.
6. From sixty, it loses about two and a half miles an hour every ten feet.
7. But magnets alone never quite stop it, so tires at the station take the last few miles an hour.
8. And yes, I'm in the front row. Again.

## Shots (benchmarks/coaster_brakes/coaster_timeline.py; rows start on the voice's cues)
| Row | Shot |
|---|---|
| A1-dive (frozen) | Riding just ahead of the lead car, looking back: a train full of crash-test dummies, arms up, Bumper in front, diving off the last drop; the park's lamps go out as it passes. |
| A2-fin (frozen) | Low by the magnet row: a copper fin slides in between the magnets (line 2 starts here). |
| B1-fins-xray (reveal) | X-ray with the sting, beside the lead car's fin: the fins and magnets glow, the rest blueprint blue. |
| C1-eddies | X-ray close on the fin: cyan eddy-current loops swirl in it. |
| C2-push | ... and a red arrow beside the fin points back: the push. Its length follows the braking. |
| D1-slows | Tracking beside the train as it slows. |
| D2-smooth | Riding ahead again: the riders tip gently forward (0.35 rad per g of braking). |
| E1-no-power | The station end, lamps dark, the train braking in anyway. |
| E2-no-contact | In the magnet slot, looking at the oncoming train: the fin slides in between the two magnet walls without touching. |
| F-ten-feet | Overhead: the brake run marked in yellow every ten feet, the train braking along it. |
| G1-station | From the platform: the train rolls in under the canopy. |
| G2-tyres | Close: the station's tyres squeeze the fin and stop the train. |
| H-front-row | Bumper in the front row, thumbs up. |

## Model (benchmarks/coaster_brakes/coaster_motion.py)
- 5.6 t train at 60 mph (26.8 m/s). The magnets push F = C v, set to 1 g at the entry speed. The speed falls the same amount
  every metre: 2.49 mph every 10 ft. They hand over at 3 m/s (6.7 mph) after 65 m (214 ft) and 6.0 s. The station's tyres
  (0.25 g) stop the train 1.8 m later.
- Gates: the entry speed, the 0.5-1.5 g band, the even loss per metre, the run length (tests/test_ep38_coaster.py).

## Storyboard notes
- The opening (frames 0-107) is frozen (CI run 46512625234, renderer of commit 8886a25). The rest of the film is added without
  changing what those frames show: the riders' braking lean and the new parts (eddy loops, arrow, ten-foot marks, station tyres)
  are off there.
- First passes of the opening: the train was a speck on the hill, then still small; a riding camera just ahead of the lead car fills
  the portrait frame.
- The "no contact" shot took four tries: from under the track (a support blocked it), x-ray from above (unreadable), riding at the
  fin's nose (dark and blurred). It is now a camera in the magnet slot looking at the oncoming train.
- The station canopy moved to where the train stops (66.97 m), and its gates were made smaller.
- Sound: the opening's roar sat 4-6 dB under the voice; the whole effects bed sits 9 dB down in this film's mix (the opening's
  effects themselves are unchanged).

## The part-eight teaser, in the first build
- EP.39's first line was recorded first and frozen: "What stops a skyscraper from swaying in a typhoon?" (2.65 s).
- EP.39's opening (frames 0-113) is built and rendered first:
  - a supertall tower near its crown in a typhoon at night: rain, racing clouds, lightning;
  - then inside its top floors, a 660-tonne golden ball swinging over red dampers, with Bumper at the rail.
- The line: "Subscribe for part eight: what stops a skyscraper from swaying?" (4.29 s), frozen in examples/episodes/ep38-audio/tail.
  The tail is EP.39's frames 0-113 (4.75 s); the film with it is 39.8 s.
- Built from CI run 46519305517 (EP.39's opening shards) on the CI final of run 46527732994: every tail gate PASS (film part
  unchanged at 52.8 dB PSNR, tail frames hash-matched to EP.39's frame records, captions say the line, no frozen frame, the mix at
  -15.2 LUFS, true peak -1.9 dBFS). 956 frames, 39.83 s.

## CI result (run 46527732994, 1080x1920, 16 samples)
- Every gate PASS: physics, pace (185 wpm, 22.2 cuts a minute), opening hook (subject 100 % in frame, 54 % of the width), scene
  alignment, telemetry, visible action, no scene text, smoothness, black opening, captions (widest 766 px), audio (-15.2 LUFS,
  true peak -1.9 dBFS, the lines 9.0 dB over the effects). 842 frames, 35.08 s.
- Delivered: ep05-review/EP38-coaster-magnetic-brakes.mp4 (sha256 850d40bc...), with part eight's teaser.
