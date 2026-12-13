# EP.64 handoff: why one box in the wrong spot can make a trailer flip the car towing it (trailer sway)

Built on 2026-12-13 (KST) on branch `claude/cool-pascal-2362wg`, after EP.63 was delivered. Read `docs/claude-working-method.md`,
then `docs/episode-production-guide.md` (every step in order), then `docs/episode-playbook.md`.

## What the owner asked for

- After EP.63: "다음 영상 주제 추천해줘", then "이번엔 영상 지속시간을 길게 끌어봐. 차 주제로" (make it longer this time, a car
  topic). Topics were offered; the owner picked "1": trailer sway.
- The standing rules: a chain Short (problem → fix → new problem), never over 60 s (this one runs longer than usual, 55.9 s, as
  asked); frame 1 is the event's peak; the last shot loops into frame 1; edited like a person would; no parts through each other;
  nothing crude or AI-looking; short Korean messages, times in KST; the owner uploads.
- After a worker restart left about three hours of silence (about 15:30 to 18:28 KST), the owner wrote "계속".

## The episode

11 lines, 55.9 s (1340 frames at 24 fps), 194 wpm; 26 shots (27.9 cuts a minute); 15 cards.

The chain: a trailer flipped the car towing it, and one box in the wrong spot started it (problem) → a trailer hangs on the ball
like a pendulum; with its weight too far back every swing comes back bigger: the box behind the wheels lifts the nose, almost
nothing presses on the ball → load it ahead of the axle, about a tenth on the ball, every swing dies out (fix) → a passing semi
shoves a wall of air into even a well-loaded trailer (new problem) → friction pads clamp the ball, every swing gets braked (fix) →
if it sways anyway, braking the car lets the trailer shove it sideways (new problem) → brake only the trailer with the
controller's lever: it drags like an anchor and pulls itself straight (fix) → brake the car instead and the trailer wins (loops).

## Where things are

| What | Where |
| --- | --- |
| Facts and sources (13 rows; the model's numbers worked out; quotes are web-search extracts) | `examples/episodes/ep64-facts/README.md` |
| Script and Andrew narration (frozen) | `examples/episodes/ep64-audio/` |
| Sizes: the car, the hitch (receiver, ball mount, 2 in ball), the trailer, the box's two places, the semi | `benchmarks/trailer_sway/sway_geom.py` |
| The car-trailer model and its runs (flip, front, semi, pads, carbrake, trailerbrake, turn, steady); the lane hold | `benchmarks/trailer_sway/sway_sim.py` |
| The rig, the trailer's shell (turns to glass), interior and crate, the coupler, the friction-pad head, the controller | `benchmarks/trailer_sway/sway_set.py` |
| Shot list (`SHOTS`), cameras, cards, `frame_state()`, gates (`visible_action`, `semi_gap`, ...) | `benchmarks/trailer_sway/sway_timeline.py` |
| Renderer (telemetry, clip check, part visibility; the crash's poses) | `benchmarks/trailer_sway/render_sway_film.py`, `sway_fx.py` |
| Edit layer, sound, assembly with every gate | `sway_overlay.py`, `sway_sfx.py`, `assemble_sway_film.py` |
| CI (previews, the full render) | `.github/workflows/ep64-sway-film.yml`, request `examples/experiments/sway-film-request.json` |
| Thumbnail words | `benchmarks/trailer_sway/thumb_text.py` |
| Tests | `tests/test_ep64_sway.py` |

## How to run it

```bash
PYTHONPATH=$PWD python3 -m pytest -q tests/test_ep64_sway.py                # the model's claims, gates, cards, captions, sound
/opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup -P benchmarks/trailer_sway/render_sway_film.py -- \
  --frames 0-669 --telemetry-only --clip-check --out /tmp/tel               # parts, visibility, clips (SWAY_CLIP must be empty)
```

The model's tables are cached in `~/.cache/ep64-sway`, keyed by the hash of `sway_sim.py` and `sway_geom.py`.

## The model's choices worth knowing

- The lane: a driver holding the wheel still lets the rig drift several metres (the semi's bow wave yaws the car through the
  hitch). Every closed-loop driver tried changed the sway itself, so the runs with the box in front are post-processed instead
  (`sway_sim._hold_lane`): the car's heading and lateral position, averaged over one sway cycle, are taken away (the rig turned
  about the car's centre of mass). The hitch angle and every force stay as computed; the car's centre stays within 0.5 m of its
  line; a test checks the hitch is untouched.
- The crash ("flip" run, the box at the back): staged from the model (the trailer's tyres trip it over); the coupler binds against
  the car's roll. In the picture, when both bodies are on their sides and the ground holds the trailer's front higher than the car
  holds the ball, the tongue holds the car's tail up (`render_sway_film._tongue_holds_tail`) rather than the coupler leaving the
  ball.

## Step 8, shot by shot (2026-12-13)

Fixed and checked on probe renders (0.35 scale) with the edit layer drawn on them:

- H1 (the friction pads): opened on an unreadable red mass. Now it opens wide on the car's tail and the coupling on the ball
  (`PADS_WIDE`), then closes in.
- J1 (the controller's lever): the controller sat in the dark (its key light was shaded by the dash's lip). Lamps moved under the
  lip; the camera re-aimed at the knob's end of the slot; the circle is drawn round the knob (it was a huge loop off the frame).
- I3 (the car's tail shoved): the arrows were red on the red car. Now amber (the overlay's colour for forces), longer, and the
  shove arrow starts on "sideways": started on "shoves" it jumped across the car when the push changed side at frame 1073
  (`visible_action` now fails if it changes side while drawn).

## No parts through each other

The clip check over every frame (2026-12-13 evening) found, on every road frame: the receiver, crossbar and ball mount inside the
car's lower body (2.8 cm), the trailer's floor through its wheel arches and tyres; with the box in front, the crate's bottom edge
4 mm out through the shell's rounded front-bottom corner; in the crash, the coupler lifted off the ball into its own body (17 mm).
Fixed: the receiver 4.5 cm lower (`sway_geom.RECEIVER`); the floor in five pieces round the arches (`sway_set.interior`); the crate
in front 8 cm further back (`BOX_FRONT`: 196 lb on the ball, 9.8 %; the empty trailer's centre of mass left as it was so the
crash run is unchanged; the facts updated); the tongue holds the car's tail up in the crash.

The same check over the pads shots (H1-H3) then found the whole ball inside the friction-pad head: its box was never cut, and
the nose's socket cutter (the ball and the neck's room as one mesh, two closed surfaces crossing) cut only the neck's room. Now
each is cut with two separate cutters (`sway_set._socket_cutters`); a mesh probe shows the socket in both (closest point 26.5 mm
from the ball's centre, the ball 25.4 mm). The probe that measures which vertices are inside which part (ray parity) found it
in seconds; the touch test alone only says that two surfaces cross.

The whole-film check also found the car and the trailer running through a whole semi wheel end (tyre, rim, drum, hub) in F3 (frames 660-662). Those
are the semi's mesh templates (`wheel_set._mesh_cache`): hidden when built, at the world's origin, half in the road. But
`_show_set` sets every outdoor object visible on every road frame, so they were in every road frame: hundreds of metres off in
most shots, about 25 m from the camera in F3 and 120 m in G1. The renderer's outdoor list leaves them out now; F3 re-checked
(frames 655-668, 0 clips). EP.62's renderer (`render_wheel_film.py`) built its outdoor list the same way; whether its delivered
film shows them was not checked here.

The whole film after these fixes: 0 clips (H1-H3 and F3 re-checked after the fixes, the rest unchanged by them).

Allowed, in the crash only (from the trailer's first tip-up, `sway_timeline.CRASH_FROM`): the coupler jammed on the ball's neck and
collar. The trailer rolls up to 48 degrees against the car, past what a coupler turns on a ball: a few mm of overlap at the 2 in
ball (measured), too small to see in those wide shots; that bind is what rolls the car.

The check used to spend 25 s on each semi frame (the semi's parts against the distant hills and the ground under the asphalt);
those pairs are skipped now (`NOT_PARTS`, `ALLOWED`), and a test keeps the semi inside its lane.

## CI runs

| Run | What | Result |
| --- | --- | --- |
| 49094661517 | low-res preview of the whole film (0.3 scale, 12 samples), before the clip fixes | 15 of 16 gates PASS; no_clipping FAIL on 1264 frames (the old geometry, fixed since); 55.833 s, 1340 frames; the 1 fps sheet reads line by line |
| 49099402725 | full render (1080x1920, 16 samples, shards of 10: a patch can cover any frames) | cancelled after 8 minutes: the preview's captioned stills showed the middle captions on drawn marks in nine shots (now in `sway_timeline.CAPTION_LOW`) |
| 49100174514 | full render again, with the lower captions | all 16 gates PASS (no_clipping: 0 of 1340 frames); 55.833 s; mp4 250,097,785 bytes, sha256 220bf572...; the sheet and 12 full-size stills looked at |

## Delivered

2026-12-13 about 22:30 KST: `ep05-review/EP64-trailer-sway.mp4` (run 49100174514) sent to the owner with the thumbnail (sent
earlier). Kit: `examples/episodes/ep64-publish-kit/` (title "How One Box Flipped This Car 📦", gates, `film-report.json`).
Told the owner nobody has played the whole film at full size or listened to it, that the coupler's jam on the ball is allowed in
the crash frames only, and that the owner uploads.

Next: the owner's Studio numbers for EP.64 (2 h, 24 h) into the kit's "Audience data"; EP.62's and EP.63's 24 h numbers too.
