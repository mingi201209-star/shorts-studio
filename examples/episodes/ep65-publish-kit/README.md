# EP.65 publish kit: why a car in Park can still roll away (the parking pawl)

**Upload this one: `ep05-review/EP65-parking-pawl.mp4`** (local, not in git: 1080x1920, 24 fps, 54.958 s, 255.6 MB, sha256
f925b71e6043767c5802bcc926710c5b73ac353edc58860871691c15ccef48f8; CI run 49424187637). Thumbnail `EP65-thumb-1080x1920.png` (below).

Rules this episode follows (owner: a chain Short of about 55 s, never over 60 s; car topics only; frame 1 is the event's peak; the
last shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking).

- 10 lines, 54.97 s, 195 wpm; 32 shots, 34.9 cuts/min; 10 cards.
- The chain: an empty car rolled down a hill into another one, in Park (problem) → Park is one steel tooth (the pawl) dropped into a
  notched wheel (the parking gear); on a steep hill the car leans on it with more than half a ton → that load is why the shifter
  sticks, then clunks, leaving Park on a hill (torque lock) → a tooth that doesn't drop all the way in gets shoved out and the car
  rolls; two recalls covered over a million vehicles (new problem) → set the parking brake first, so the brakes hold the car (fix) →
  only in that order (new problem) → many newer cars clamp the rear brakes with motors the moment you shift into Park (fix) → skip
  both and one tooth holds a ton and a half of car (loops into frame 1: the hit).

## Title

**This Car Was in Park 😳**

Alternatives:
- Why a Car in Park Can Still Roll Away 🚗
- The One Tooth Holding Your Car on a Hill ⚙️

## Description

```
This empty car rolled down a hill and smashed into another one. And it was in Park.

Park is just one steel tooth, the parking pawl, dropped into a notched wheel inside the transmission. On a steep hill the whole car leans on that tooth: in our model, about 1,200 pounds of force. That load is why the shifter sticks and then clunks when you leave Park on a hill (torque lock). And if the tooth doesn't drop all the way in, the force can shove it back out, and the car rolls. Two recalls about six months apart covered over a million vehicles that might roll away in Park.

The fix: set the parking brake first, then shift into Park, so the brakes hold the car, not the tooth. The order matters: shift first and the car has already settled onto the tooth. Many newer cars do it for you: shift into Park and motors clamp the rear brakes.

The 3D scenes are a simple model of a mid-size sedan on a 20% street and a parking gear (not any maker's parts). Follow your owner's manual.

#shorts #cars #carfacts #parking #transmission #howitworks #engineering
```

## Pinned comment

Do you set the parking brake before Park, or after? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Thumbnail

`EP65-thumb-1080x1920.png` (and `EP65-thumb-photo-1080x1920.png` without words): frame 6 of the CI film's hook (shard 0, full
size, without the edit layer), the red car's folded hood in the white car's lifted trunk, cropped to (0.06, 0.12, 0.94) so the
hit sits under the words; "IT WAS" in white and "IN PARK" in yellow over the lawn (one hit, four words). A first crop of
(0.0, 0.12, 1.0) ran past the frame's foot and left a black band; the crop's height follows its width, so keep
top + (right - left) at 1.0 or less.

```bash
PYTHONPATH=$PWD python3 -m benchmarks.parking_pawl.thumb_text FRAME_00006.png examples/episodes/ep65-publish-kit 0.06,0.12,0.94
```

## Claims check

See `examples/episodes/ep65-facts/README.md` (GM, Ram, Jeep and Toyota manuals, two Ford recalls, patents): every claim with the
source text it rests on, and the model's numbers worked out (1,194 lbf on the tooth on a 20 % street). Those quotes are the web
search's extracts of each page, so check the page before quoting one elsewhere.

## Gates

All 16 gates PASS on the CI film (run 49424187637: 1080x1920, 16 samples, shards of 10; 1319 frames, 54.958 s; report
`film-report.json`, problems none; the renderer sources' sha256 e87dfebc… matches the branch): part_closeup (18 shots; the
smallest part A3's shift lever at 37.1 % of the picture, the least in frame B2's pawl at 79.7 %), part_visible (the lowest
median G3 at 84.7 %, the lowest frame E2 at 78.1 %), pace (34.9 cuts/min, 195 wpm), opening_hook (held 2.07 s; the two crush
zones 100 % in frame and 85.7 % of the width), first_second ("IN PARK" from frame 0, the voice at 0.06 s), no_clipping (all
1319 frames checked, none crossed), scene_alignment (10 lines), telemetry_matches_timeline, visible_action, reveal_sting (the
cutaway case at 9.2 s), text_on_screen (10 cards), smoothness (0 frozen frames, median step 3.03), black_opening,
captions_visible (64 samples, each in its band; the widest line 898 px), audio_mix (85 events; speech over effects at least
17.3 dB; -15.2 LUFS, true peak -1.5 dBFS), loop (the last frame runs into the first: seam step 8.64, the median step 8.67; the
crash clock 5.853 s both sides).

Looked at: 32 stills from the final mp4 at 0, 0.5, 1.5, 2.5, 3.2, 4.5 s and every 2 s to 54 s, plus 54.9 s (cards, captions,
the drawn circle and arrow in place; the last frame matches the first), and full-size frame 0 of shard 0. The decode of the
whole mp4 ran clean. Known and left: a thin bright glint on the red car's windscreen pillar in the opening (the low sun on the
CC0 model's pillar edge). Nobody has yet: played the whole film start to finish at full size, or listened to it with sound.
