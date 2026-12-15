# EP.64 publish kit: why one box in the wrong spot can make a trailer flip the car towing it (trailer sway)

**Upload this one: `ep05-review/EP64-trailer-sway.mp4`** (local, not in git: 1080x1920, 24 fps, 55.833 s, 250.1 MB, sha256
220bf572e2d756bd1ea68daadbc686594341461b1837593bf3ae9dde04928dfb; CI run 49100174514). Thumbnail `EP64-thumb-1080x1920.png` (below).

Rules this episode follows (owner, 2026-12-13: "이번엔 영상 지속시간을 길게 끌어봐. 차 주제로", topic 1 picked; then the production
guide, followed step by step): a chain Short (problem → fix → new problem → fix → new problem → fix), longer than the last ones but
never over 60 s; car topics only; frame 1 is the event's peak (the camper slamming onto its side, the cherry sedan half over with
it); the last shot loops into frame 1; edited like a person would (a slow-motion opening, a rewind, hand-drawn circles and arrows,
swing arcs, a lever drawing, a load arrow, air streams, the pads' jaws, whip and zoom cuts, the sting on the reveal); no parts
passing through each other (a clip check on every frame).

- 11 lines, 55.9 s, 194 wpm; 26 shots, 27.9 cuts/min.
- The chain: a trailer flipped the car towing it, and one box in the wrong spot started it (problem) → a trailer hangs on the ball
  like a pendulum; with its weight too far back every swing comes back bigger: the box behind the wheels lifts the nose, so almost
  nothing presses on the ball → load it ahead of the axle, about a tenth of the weight on the ball, and every swing dies out (fix) →
  but a passing semi shoves a wall of air into even a well-loaded trailer (new problem) → friction pads clamp the ball: the trailer
  still turns, every swing gets braked (fix) → if it sways anyway, braking the car lets the trailer push it sideways (new problem) →
  brake only the trailer with the controller's lever: it drags like an anchor and pulls itself straight (fix) → brake the car
  instead and the trailer wins (loops into frame 1).
- Sets: a highway between grass verges and trees (a cherry sedan towing a white travel trailer at 60 mph; the shell turns to glass to
  show the box; a blue semi passing in the next lane); the friction-pad coupling on the ball, its pads seen through it; a brake
  controller under a dash in a dark studio.

## Title

**How One Box Flipped This Car 📦**

Alternatives:
- Why Trailers Sway (and How to Stop It) 🚐
- Why You Don't Brake the Car When a Trailer Sways 🚗

## Description

```
This trailer just flipped the car towing it, and it all started with one heavy box in the wrong spot.

A trailer hangs on the hitch ball like a pendulum. With its weight too far back, every swing comes back bigger: a box behind the wheels lifts weight off the trailer's nose, so almost nothing presses down on the ball. Load it ahead of the axle instead, so about a tenth of the trailer's weight presses on the ball, and every swing dies out.

But a passing semi shoves a wall of air into even a well-loaded trailer. That's why many hitches clamp the ball between friction pads: the trailer still turns, but every swing gets braked. And if it sways anyway, don't hit the car's brakes: the trailer keeps coming and shoves the car sideways. Brake only the trailer, with the lever on the brake controller: it drags behind like an anchor and pulls itself straight.

The 3D scenes are a simple model of a small sedan and a travel trailer (not any maker's). Follow your trailer's, hitch's and brake controller's manuals.

#shorts #cars #carfacts #towing #trailer #howitworks #engineering
```

## Pinned comment

Ever towed a trailer that started to sway? 🚐 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep64-facts/README.md` (Honda, U-Haul, Ram and Dodge manuals, Airstream, AL-KO, RV Travel, etrailer, CARiD,
the University of Padua, Politecnico di Milano, the University of Bath, a US patent): every number and claim with the source text it
rests on, and the model's numbers worked out. Those quotes are the web search's extracts of each page (this session could not
download the pages), so check the page before quoting one elsewhere.

| Claim in the narration | Source (facts row) |
|---|---|
| this trailer just flipped the car towing it | the film's crash is the model's; sway can end in a rollover: Padua, AHFE paper, Ljubljana study (1) |
| it all started with one heavy box in the wrong spot | Honda: too little tongue load can make the trailer sway; U-Haul (2) |
| a little wiggle at sixty miles an hour, ten seconds earlier | the model's "flip" run (3) |
| a trailer hangs on the hitch ball like a pendulum | US patent 3,891,237 (4) |
| with its weight too far back, every swing comes back bigger | Politecnico di Milano (snaking above a critical speed, growing); Bath (nose mass and yaw inertia); the model: 52 mph with the box at the back (5) |
| behind the wheels the box lifts weight off the nose, almost nothing presses on the ball | statics about the axle: 196 lb becomes -9 lb (6) |
| ahead of the axle, about a tenth of the trailer's weight on the ball | Ram and Dodge manuals (10 to 15 %); U-Haul's 60/40 (7) |
| and every swing dies out | the model at 60 mph with the box in front: 0.74 a swing (8) |
| a passing semi shoves a wall of air into even a well-loaded trailer | Politecnico di Milano; Airstream; Fleet Complete (9) |
| many hitches clamp the ball between friction pads; every swing gets braked | AL-KO AKS 3004; Bath (10) |
| don't hit the car's brakes: the trailer keeps coming and shoves the car sideways | Airstream (avoid the tow vehicle's brakes; they can exaggerate it); etrailer (11) |
| brake only the trailer with the lever on the brake controller; it pulls itself straight | Airstream; RV Travel; CARiD; etrailer (Tekonsha, REDARC) (12) |
| brake the car instead, and the trailer wins | rows 11 and 1 (13) |

Not claimed: a safe speed, a tongue weight for any particular trailer, that every sway ends in a rollover, that friction pads stop
all sway; electronic trailer sway control left out (the channel's ESC episode covered wheel-by-wheel braking).

## Thumbnail

`EP64-thumb-1080x1920.png` (and `EP64-thumb-photo-1080x1920.png` without words): frame 0 of the hook, the camper slamming onto its
side and the sedan half over with it, rendered at 1080x1920 without the edit layer, "FLIPPED BY" in white and "ONE BOX" in yellow
over the sky (one hero object, four words).

```bash
blender -b --factory-startup -P benchmarks/trailer_sway/render_sway_film.py -- --list 0 --res-scale 1.0 --samples 48 --out /tmp/th
PYTHONPATH=$PWD python3 -m benchmarks.trailer_sway.thumb_text /tmp/th/frame_00000.png examples/episodes/ep64-publish-kit
```

## Gates

All 16 gates PASS on the CI film (run 49100174514: 1080x1920, 16 samples, shards of 10; 1340 frames, 55.833 s; report
`film-report.json`, problems none): part_closeup (7 shots; the smallest part B1's box at 46.1 % of the picture, the least in
frame J1's lever at 73.9 %), part_visible (the lowest H1's pads through the glass head: median 75.6 %, lowest 75.0 %; rule 60 %
and 40 %), pace (27.9 cuts/min, 194 wpm), opening_hook (held 2.31 s; the rig at least 91.9 % in frame and 74 % of the width),
first_second ("ONE BOX" from frame 0, the voice at 0.06 s), no_clipping (all 1340 frames checked with the BVH test, none
crossed; the coupler jammed on the ball is allowed in the crash frames only, see the handoff), scene_alignment (11 lines),
telemetry_matches_timeline, visible_action, reveal_sting (the box behind the wheels at 17.0 s), text_on_screen (15 cards),
smoothness (0 frozen frames), black_opening, captions_visible (64 samples, each in its band; the widest line 874 px),
audio_mix (94 events; speech over effects at least 8.4 dB; -15.2 LUFS, true peak -1.7 dBFS), loop (the last frame runs into
the first: seam step 3.35, the median step 3.35; the sim clock 10.437 s both sides).

Looked at: the CI's 1 fps contact sheet (56 stills) and full-size stills from the final mp4 at frames 0, 95, 250, 400, 545,
700, 830, 1000, 1135, 1195, 1330 and 1339 (the low captions clear of the drawn marks; the last frame matches the first).
Nobody has yet: played the whole film start to finish at full size, or listened to it with sound.

## Audience data

(after the upload: the owner's Studio numbers)
- Owner's Studio, 2026-12-15 11:05 KST, about 1 day: 61.4 % viewed (38.6 % swiped), average view duration 0:45 of 55.8 s (81 %), 0:09 over the usual; 1.3K views, 27 likes; hype 0.
