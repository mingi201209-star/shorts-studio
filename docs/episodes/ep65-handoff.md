# EP.65 handoff: why a car in Park can still roll away (the parking pawl)

Built on 2026-12-14 and 2026-12-15 (KST) on branch `claude/cool-pascal-2362wg`, after EP.64 was delivered. Read
`docs/claude-working-method.md`, then `docs/episode-production-guide.md` (every step in order), then `docs/episode-playbook.md`.

## What the owner asked for

- After EP.64: "하나 더 만들어" (make one more). Topics were offered; the owner picked "2": the parking pawl (why Park alone can
  let a car roll). Then "64설명주고 계속" and "설명 지금 채팅에 주라고": EP.64's description was sent in chat, in a code block.
- The standing rules: a chain Short (problem → fix → new problem), about 55 s and never over 60 s; frame 1 is the event's peak; the
  last shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking; short Korean
  messages, times in KST; the owner uploads.
- After a worker restart (about 05:51 KST on 2026-12-15) the owner wrote "계속".

## The episode

10 lines, 54.97 s (1319 frames at 24 fps), 195 wpm; 32 shots (34.9 cuts a minute); 10 cards.

The chain: an empty car rolled down a hill into another one, in Park (problem) → Park is one steel tooth (the pawl) dropped into a
notched wheel (the parking gear) in the transmission; on a steep hill the car leans on it with more than half a ton (1,194 lbf in the
model) → that load is why the shifter sticks, then clunks, leaving Park on a hill (torque lock) → a tooth that doesn't drop all the
way in gets shoved out, and the car rolls; two recalls about six months apart covered over a million vehicles (new problem) → set
the parking brake first, so the brakes hold the car, not the tooth (fix) → only in that order: shift first and the car has already
settled onto the tooth (new problem) → many newer cars clamp the rear brakes with motors the moment you shift into Park (fix) →
skip both and one tooth holds a ton and a half of car on a hill (loops into frame 1: the hit).

## Where things are

| What | Where |
| --- | --- |
| Facts and sources (10 rows; the model's numbers worked out; quotes are web-search extracts) | `examples/episodes/ep65-facts/README.md` |
| Script and Andrew narration (frozen: -9 %, 54.97 s) | `examples/episodes/ep65-audio/`, builder `benchmarks/parking_pawl/build_audio.py` |
| Sizes: the street (20 % grade), the two cars, the parking gear (21 teeth), pawl, cone and rod, the cabin, the caliper | `benchmarks/parking_pawl/pawl_geom.py` |
| The roll and the crash (one dimension along the slope); the gear, pawl and cone settled without overlap | `benchmarks/parking_pawl/pawl_sim.py` |
| Sets: hill street, the two cars and the crush, the gear cutaway, the cabin console (hand brake or the newer switch), the caliper | `pawl_world.py`, `pawl_cars.py`, `pawl_mech.py`, `pawl_cabin.py`, `pawl_brake.py`, `pawl_fx.py` |
| Shot list (`SHOTS`), cameras, cards, `frame_state()`, gates (`visible_action`, `loop_seam`, ...) | `benchmarks/parking_pawl/pawl_timeline.py` |
| Renderer (telemetry, clip check, part visibility) | `benchmarks/parking_pawl/render_pawl_film.py` |
| Edit layer, sound, assembly with every gate | `pawl_overlay.py`, `pawl_sfx.py`, `assemble_pawl_film.py` |
| CI (previews, the full render) | `.github/workflows/ep65-pawl-film.yml`, request `examples/experiments/pawl-film-request.json` |
| Thumbnail words ("IT WAS / IN PARK") | `benchmarks/parking_pawl/thumb_text.py` |
| Tests | `tests/test_ep65_pawl.py` |

## How to run it

```bash
PYTHONPATH=$PWD python3 -m pytest -q tests/test_ep65_pawl.py                 # the model's claims, gates, cards, captions, sound
PYTHONPATH=$PWD python3 -m benchmarks.parking_pawl.pawl_timeline             # every timeline gate
PYTHONPATH=$PWD /opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup --python benchmarks/parking_pawl/render_pawl_film.py -- \
  --frames 0-439 --telemetry-only --clip-check --out /tmp/tel                # parts, visibility, clips (PAWL_CLIP must be empty)
```

## The model's choices worth knowing

- The cone's limit on the pawl (`pawl_sim.cone_ceiling`) is scanned upward from the pawl's lowest angle, 0.25 degree at a time,
  not bisected: lifting, the pawl's heel swings back under the cone's nose and out ahead of it again, so a pawl clear at the top
  of its travel need not be clear on the way there. The bisection let the cone sit inside the heel in 56 frames (E1, E2, F2); a
  test now walks every angle up to the limit at seven rod places.
- "Doesn't drop all the way in": the rod stops at `TIP_EDGE` (`bound_tip(0.006)`), where the cone lets the tooth into the notch
  only about 6 mm of its 9.9 mm; there the gear's load lifts it (E2) and it ratchets over the teeth (F2).
- The crash: after the hit the two cars slide about 9 m on down together, so the opening (A1, A2) is framed with the red car
  ("frame": "red"); the last shot's camera ends where the opening's was one frame before frame 0 (`_opening_cam`), so the loop's
  seam has the same view and the same motion.
- `RG.cyls` (the shared rig) bevels its cylinders outward at the caps: each comes out longer by its bevel at each end and a little
  wider. The output shaft and the drive gear's web were moved off the shaft's bearing for that.

## Step 8, shot by shot (2026-12-15)

First storyboard (32 mid-shot frames, 0.25 scale) and three rounds of camera probes:

- A1, A2 (the hit): the hit was far away, and A2's world camera missed the cars once they slid on. Now both ride with the red car:
  close on the folded nose, then from above on the two locked together.
- G1 (the hand brake): the lever was unreadable. Now from behind its grip, the button at its end, the shift lever beyond.
- I2 (shifting into Park on the newer car): the lever was not in the picture. Now the lever and the switch together.
- E1 (the half-dropped tooth): the same camera as B3 (the full drop) so the two can be compared, and a loop round the tooth on
  "way".
- F1 (the roll), G2 (the brakes), J3 (the hold): the car was small or cut off. Closer chase, the whole car from behind with its rear
  discs glowing, the car on the hill closer at the end of J3's pull-back.
- The cabin was dim: its lights were raised and a fill light added.

The second storyboard (two frames a shot, 0.25 scale, the edit layer drawn on them) and the whole-film telemetry then found:

- The drawn marks were missing on low-resolution frames: the renderer gives the overlay's points in the 1080x1920 frame's pixels
  already, and the assembly scaled them again by the render's scale (off the picture in a 0.3 preview). Not scaled now.
- The part close-up gate (the part at least 35 % of the picture, at least 70 % in it, over a shot's last half) failed in 11 shots.
  The part boxes were wrong: a 3D bounding box's corners project far wider than the part when the camera is close, the "switch"
  group held the newer console's whole panel, armrest and cup holders, and the shift lever's group held its pivot and the stalk's
  foot inside the console. Now (`render_pawl_film.part_box`, `PART_REGIONS`) the box is the part's own vertices projected, and a
  part can be a piece of a mesh: the pawl's tooth (below its arm), the lever above the console, the lever's knob (D1). With true
  boxes the tooth shots (C2, D3, G3, H3, J2) framed the tooth too small (16-26 % of the picture): they are closer now (the tooth,
  its notch and both neighbouring gear teeth: `MECH_TOOTH_IN`, `MECH_FLANK_IN`). A first try at the rule's size, closer still,
  was a flat orange block that did not read as a tooth at all; this distance does. A3 and H2 frame the whole lever from the
  driver's side (`CAB_LEVER`), low enough that the card does not cover the knob; I1's lens is longer; I3's part is the motor (the
  caliper round it is the setting); C3's part is the pawl (its arrow needs the pawl and gear round it).
- H1's second loop (the shift lever) was drawn on the lever's middle; it is on the knob now.

While the first CI preview rendered (2026-12-15 about 06:30 KST):

- The opening was dark: the two cars sat in the shade of two street trees down the hill on the right (the low sun comes from
  there). Found by tracing rays from the cars to the sun past each tree's crown; those two trees are left out
  (`pawl_world.SUNLIT_CRASH`; their random draws are still made, so every other tree stays where it was). A1, A2, F1 and J4
  checked at low resolution: the crash is in the sun, and the last frame still matches the first. Trees are not in the clip check
  or the visibility rays, so the telemetry does not change.
- The loaded tooth's glow washed it out to a flat orange block in the close shots (D3, H3, J2). The glow's peak is 1.0 now (was
  2.6): the tooth's faces and edges read through it, and it still shows clearly in B2, C3 and E2.
- The preview failed the opening rule: the camera was so close on the folded nose that the two cars ran far off both sides.
  A1 is now high on the street side (`A1_START`): both cars whole, the red nose in the white tail, low enough in the picture that
  the first caption sits above the cars and the card over the grass; at least 90 % of the two cars in the picture over the
  first second. The close view on the folded nose moved to A2 (on "smashed"). J4 (the loop) now starts by the opening's place
  looking up the hill at the red car coming, and turns with it into the first frame. Checked: every frame gate on the whole
  film's telemetry (A1, A2, J4 re-measured), the opening rule included this time (my local gate list had left it out), 0 clips.
- Left as they are: the cabin's wide shots from the driver's seat (F3, H1, J1) are darker than the rest (mean level about 50 of
  255, like the mechanism shots); the part they show is lit, and the dark top holds the card.

Taken over by the first session (branch `claude/focused-ptolemy-6o7vl9`, 2026-12-15 about 07:20 KST; the owner: "이제 너가 해").
The first CI preview (49396810224) failed only `opening_hook` ("the subject is cut off in the first second, 13 % of it in frame"):
the low view on the street side showed two whole cars side on, far wider than a portrait picture, and read as two parked cars
touching. Tried at 0.25 scale (frames 0 and 24): a low view along the line from downhill (the white car hid the hit), a high view
down the line (the same), the old A2 view from uphill (the red car cut in half), then square to the hit from above the street side.
Now:

- A1 is above the street side, square to the hit, tilted 9 degrees so the cars run up the diagonal: the red hood folded up into the
  white boot lid. Its subject is the two crush zones (`render_pawl_film.SUBJECT_HALVES`: the red car's front half, the white car's
  rear half, from their vertices in each car's frame): 100 % in the picture, 86 % of its width. Two whole cars nose to tail are
  9 m long; no portrait picture that holds both shows the hit. J4's end follows it (the loop's seam re-checked: frames 1318 and 0).
- The debris read as nothing on a phone (lens bits of 1.6-5 cm, black plastic on black asphalt). Now: lens bits 3-8 cm, black
  plastic 6-12 cm (16), and bumper-cover pieces 10-20 cm in each car's paint (`SHARD_SIZE`); the dust is lighter, thicker, born
  higher and drifts to the street side, where the camera is.
- The thin bright line on the red car's windscreen pillar (A1, A2) is the low sun on the CC0 model's pillar edge, not the crush
  (rendered with the crush off: the same line). Left.

## No parts through each other

Found before the whole-film check: the cone inside the pawl's heel (the bisection above), the drive gear's web and the output shaft
inside the shaft's bearing (the bevel above), the carpet flush with the console and the newer console's rear panel flush with the
switch's bezel (0.4 mm and 0.2 mm gaps now).

The whole-film check (every frame, 2026-12-15 about 06:05 KST) then found the pawl in the parking gear in 2 frames of F2 (697 and
720), where the gear spins under a tooth held part way in. The gear's floor (the lowest clear angle) was not enough: with a notch
passing a little off centre, the tooth turns about its pin as it lifts and swings sideways into the notch's flank. The mechanism
now lifts the pawl to the lowest clear angle above where the cone holds it (`pawl_sim.clear_above`): the flank shoves it on up,
as a ratchet does. A test walks every mechanism frame and its shutter's ends at zero margin; the whole film re-checked: 0 clips.

Allowed (named pairs in `render_pawl_film.ALLOWED_NAMES`, parts that touch by design): the pawl's pin in its boss and the case, the
torsion spring's fixed leg on the pin's boss, the rod's collar on its spring, the cone on its rod and spring, the rod in its seal.
The tyres on the road.

## CI runs

| Run | What | Result |
| --- | --- | --- |
| 49396810224 | Preview: every frame at 0.3 scale, 12 samples, the film assembled (before the two fixes above) | failed: `opening_hook` only |
| 49415111887 | Preview 2: the opening re-framed, bigger debris | all 16 gates pass; 32 frames of the film checked by eye |
| 49424187637 | Full render: 1080x1920, 16 samples, shards of 10 (08:56-11:17 KST) | all 16 gates pass; 0 clips in 1319 frames; delivered |
| 50257703074, attempt 1 | Full render: 1080x1920, 16 samples, shards of 10 (requested 2026-12-18 17:32 KST) | Cancelled at 18:02 KST at the owner's word: the still check first |
| 50264003422, 50264869156, 50269871424, 50275103192 | The still check (`.github/workflows/still-check.yml`, new that day) on EP.65 | PASS each time, 1 min 52 s (caches cold), 1 min 39 s, 1 min 45 s, 1 min 51 s; all 121 clipping frames; the sheets show frame 1's caption band over 22 % of the cars' height (the red car's roof) |

## Delivered

2026-12-15 11:28 KST: `ep05-review/EP65-parking-pawl.mp4` (sha256 f925b71e…) and `EP65-thumb.png`; the kit in
`examples/episodes/ep65-publish-kit/` (title, description, pinned comment, thumbnail, gates). Waiting on the owner's Studio numbers.
