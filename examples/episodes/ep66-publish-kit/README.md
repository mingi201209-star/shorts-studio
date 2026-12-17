# EP.66 publish kit: why trucks have mud flaps

**Upload this one: `ep05-review/EP66-mud-flaps.mp4`** (local, not in git: 1080x1920, 24 fps, 53.542 s, 235.3 MB, sha256
108d56bacafd20f8314a9147289ab6d4ce7b5592e4d712fda03085a43a382f6b; CI run 49747599550, a patch on the full render 49735799348).
Thumbnail `EP66-thumb-1080x1920.png` (below).

Rules this episode follows (owner: a chain Short of 45-55 s, never over 60 s; car topics only; frame 1 is the event's peak; the
last shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking).

- 9 lines, 53.56 s, 185 wpm; 29 shots, 32.5 cuts/min; 10 cards.
- The chain: a truck without mud flaps, and the car behind it just caught a rock with its windshield (problem) → truck tyres
  pick up stones in their tread and let go of them as the tread peels off the road → seen from the road the stone isn't thrown
  back at all: it's tossed up, and the car behind drives into it (the twist) → the mud flap catches it first (fix); Arizona:
  within 8 inches of the road → at highway speed the air blows the flap back like a sail and stones shoot out underneath (new
  problem) → anti-sail brackets, or slats that let the air through but still stop the stones (fix) → the slats even cut drag:
  one slotted design is EPA-verified at about 1 % fuel → lose the flaps and the car behind becomes the mud flap (loops into
  frame 1: the hit).

## Title

**Why Trucks Have Mud Flaps 🤔**

Alternatives:
- That Rock From a Truck Wasn't Thrown 😳
- Why Some Mud Flaps Have Slats 🚛

## Description

```
This truck lost its mud flaps, and the car behind it just caught a rock with its windshield.

Truck tires pick up stones in their tread grooves and let go of them as the tread peels away from the road. From the truck, the stone seems to fly backward. But the bottom of a rolling tire is at rest on the road, so seen from the road, the stone isn't thrown back at all: it's tossed up, and the car behind drives straight into it. In our model, both at 65 mph, the car meets the stone at 63 mph.

That's the mud flap's job: a heavy rubber curtain right behind the wheels that catches the stone first. Arizona, for example, requires splash guards that reach within eight inches of the ground.

But at highway speed, the air rushing past blows a plain flap back like a sail, and stones shoot out underneath. So many trucks bolt their flaps to stiff anti-sail brackets, or use slotted flaps that let the air through but still stop the stones. Those slats even cut drag: one slotted design is EPA-verified to save about 1% of the fuel.

The 3D scenes are a simple model of a tractor-trailer, a sedan and mud flaps (not any maker's parts). Mud flap rules differ from state to state.

#shorts #trucks #cars #mudflaps #carfacts #howitworks #engineering
```

## Pinned comment

Ever had a rock chip your windshield behind a truck? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Thumbnail

`EP66-thumb-1080x1920.png` (and `EP66-thumb-photo-1080x1920.png` without words): frame 0 of the CI film's hook rendered without
the edit layer (from the driver's seat: the windshield just cracked, the trailer without flaps ahead), "NO MUD" in white and
"FLAPS" in yellow over the dark band at the top (one picture, three words; line 1 says it).

```bash
PYTHONPATH=$PWD python3 -m benchmarks.mud_flaps.thumb_text FRAME_00000.png examples/episodes/ep66-publish-kit
```

## Claims check

See `examples/episodes/ep66-facts/README.md` (Vermont and Arizona statutes, tread patents, rolling without slipping, Fleet
Engineers and Buyers Products on anti-sail brackets, EPA SmartWay's verification of a slotted flap at 1 %): every claim with the
source text it rests on, and the model's numbers worked out (63 mph closing, 33 m behind, the stone's peak 2.5 m). Those quotes
are mostly the web search's extracts of each page, so check the page before quoting one elsewhere.

## Gates

All 16 gates PASS on the CI film (run 49747599550; 1285 frames, 53.542 s; report `film-report.json`, problems none). Its frames
come from two renders, both at 1080x1920 and 16 samples: the full render (run 49735799348, 129 shards of 10 frames, the renderer
sources' sha256 70113d39… = commit df356ea) and the patch (frames 0-59, the hook, sha256 e669eae0… = commit 50687b0) that
re-rendered the windshield's glass flakes smaller and glassier: at full size the old ones read as white paper triangles. The
same final job mixed the sound with the voice kept clear over the two windshield moments: the hit 5 dB down when it lands
mid-word (A3's replay, under "windshield") and the car's swell 6 dB under the voice (C4, under "into it.").

part_closeup (16 shots; the smallest part D1's mud flap at 50.9 % of the picture, the least in frame G2's bracket at 72.2 %),
part_visible (the lowest median G2 at 71.4 %, the lowest frame G2 at 70.6 %), pace (32.5 cuts/min, 185 wpm), opening_hook (held
2.23 s; the crack 100 % in frame and 67.8 % of the width), first_second ("NO MUD FLAPS" from frame 0, the voice at 0.06 s),
no_clipping (all 1285 frames checked, none crossed), scene_alignment (9 lines), telemetry_matches_timeline, visible_action,
reveal_sting (the freeze behind the hanging stone at 13.2 s), text_on_screen (10 cards), smoothness (0 frozen frames, median step
3.03), black_opening, captions_visible (57 samples, each in its band; the widest line 888 px), audio_mix (88 events; speech over
effects at least 16.5 dB; -15.1 LUFS, true peak -1.6 dBFS), loop (the last frame runs into the first: seam step 0.61, the median
step 0.64; the stone's clock 1.267 s both sides).

The voice over the effects, every 50 ms (sfx.wav at its -4 dB in the mix, against narration.wav): "windshield" 11-15 dB over its
loud part (4.75-4.95 s), "into" 10-13 dB, "it." 4-7 dB, then the hit at 17.90 s after the word.

Looked at: 40 stills from the final mp4 at 0, 0.5, 1.5, 2.5, 3.3, 4.5, 5.6, 7, 8.5, 10 s, every 1.5 s to 53 s, and 53.45 s (cards,
captions, the drawn circles, arrows and the stone's path in place), the hit and the first two seconds cropped at full size (53.3,
53.4, 0, 0.125, 0.25, 0.5, 1 and 2 s: the crack runs up the glass in 0.2 s, then holds; the flakes read as fine glass dust), the
last frame beside the first, and full-size frames from 26 shards of the full render (0 to 1250) and both ends of the patch. The
decode of the whole mp4 ran clean. Known and left: the anti-sail bracket is a plain light-grey bar; the torn flap lying on the road
in J1 reads as a brown shape. Nobody has yet: played the whole film start to finish at full size, or listened to it with sound.

## Audience data

- Owner's Studio, 2026-12-16 22:08 KST (about 3 h after posting; its charts run 0 to about 3.3 h): 72.8 % viewed rather than
  swiped away (27.2 % swiped) since the upload; average view duration 0:41 of 53.5 s (77 %), over the channel's usual (Studio:
  "평소 대비 0:00회 높음", the green arrow up; the hourly line about 0:38-0:44 over the usual band of about 0:18-0:40); 1,109 views,
  "평소 조회수(920~1,200)와 비슷"; +2 subscribers; hype 0. The all-time watch-time card and the retention curve not processed yet
  (up to 2 days).
- Owner's Studio, 2026-12-17 15:24 KST (about 20 h after posting; its charts run 0 to about 20 h): 77.0 % viewed rather than
  swiped away (23.0 % swiped), up from 72.8 % at 3 h; average view duration 0:50 of 53.5 s (93 %), "평소 대비 0:09회 높음"
  (the hourly line about 0:38-1:13, over the usual band of about 0:15-0:40 every hour); 7.9K views, "평소 대비 6.4천회 높음",
  and Studio's headline "아주 좋습니다. 조회수가 다른 Shorts 동영상보다 5.3배 더 많고 Shorts 동영상 공유 횟수도 더 많습니다."
  The views line: about 1K by 2-3 h, a slow climb, steeper from about 10 h, still rising at 20 h. +6 subscribers; hype 0. The
  all-time watch-time card and the retention curve not processed yet (up to 2 days).
- Owner's Studio, 2026-12-17 21:10 KST (about 26 h after posting; its charts run 0 to about 26 h): 78.2 % viewed rather than
  swiped away (21.8 % swiped), up from 77.0 % at 20 h; average view duration 0:53 of 53.5 s (99 %: rewatches loop it), "평소 대비
  0:10회 높음" (the hourly line rising to about 0:53 and flat over the last hours); 1.1만 (11K) views, "평소 대비 9.7천회 높음",
  and Studio's headline "아주 좋습니다. 조회수가 다른 Shorts 동영상보다 7.5배 더 많고 Shorts 동영상 공유 횟수도 더 많습니다."
  The views line climbs steadily from about 2 h and is still rising at 26 h, no plateau. +8 subscribers; hype 0 (first 7 days).
  The all-time watch-time card and the retention curve not processed yet (up to 2 days).
- At 20 h the channel's most kept Short ever (EP.21 73 %, EP.62 71.8 % at 3 days, EP.59 68.6 % at 24 h) and already more views
  than EP.62's 6.4K at 3 days. What it repeats from the rules: a detail every driver has seen (flaps on every truck) behind an
  event few have seen (a stone off a trailer's tyres cracking the windshield), frame 1 at that event's peak from the driver's
  seat, the card from frame 0, the voice at 0.06 s, and a chain that kept 93 % of a 53.5 s film.
- Against the channel: the most kept of any recent upload at this age, level with EP.21 (73 %), the channel's best: EP.59 65.0 %
  at 3 h (68.6 % at 24 h), EP.60 57.8 % at 2 h, EP.63 57.5 % at 4 h, EP.62 64.4 % at 15 h (71.8 % and 6.4K views at 3 days),
  EP.64 61.4 % at 1 day. A guess: frame 1 is the event's peak on the whole scene (from the driver's seat, the windshield just
  cracked, the stone still bouncing off, the trailer without flaps ahead) with "NO MUD FLAPS" from frame 0 and the voice at
  0.06 s; and the chain held 77 % of a 53.5 s film (EP.59 at 3 h: 61 %). Views are still the usual at 3 h; whether they grow is
  the 24 h check.
