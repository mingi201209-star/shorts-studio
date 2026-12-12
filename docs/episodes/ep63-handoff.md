# EP.63 handoff: why a quarter cup of water can kill an engine (hydrolock)

Built on 2026-12-12 (KST) on branch `claude/cool-pascal-2362wg`, after EP.62 was delivered. Read `docs/claude-working-method.md`,
then `docs/episode-production-guide.md` (every step in order), then `docs/episode-playbook.md`.

## What the owner asked for

- After EP.62: "다음 영상은 좀더 흥미로운 주제로 만들어" (a more interesting topic). Three topics were offered; the owner picked
  "3": hydrolock and the snorkel.
- The standing rules: a chain Short (problem → fix → new problem), 45-55 s, never over 60 s; frame 1 is the event's peak; the last
  shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking; short Korean
  messages, times in KST; the owner uploads.
- 2026-12-12 21:23 KST the owner sent the production guide (`docs/episode-production-guide.md`, from a2845ee on
  `claude/focused-ptolemy-6o7vl9`) and asked that it be followed in order. It lives on this branch too since fc93e6c, its step 0
  pointing here (the other branch stops at EP.61). Its message: quality comes from step 8, looking at every frame and fixing it.

## The episode

8 lines, 47.1 s (1131 frames at 24 fps), 191 wpm; 24 shots (30.6 cuts a minute); 15 cards.

The chain: less than a quarter cup of water kills an engine in a split second (problem) → engines breathe through an opening low
behind the bumper; water there is gulped instead of air → the piston squeezes air ten times smaller, but water won't squeeze, the
crank keeps turning, the rod buckles like a straw (the reveal) → a snorkel puts the engine's breath at roof height (fix) → but this
water was only knee-deep: speed was the killer, the bow wave over the hood (new problem) → cross at a walking pace: the car pushes
a gentle wave ahead and the water dips over the engine (fix) → go in too fast and a car makes its own flood (loops into frame 1).

## Where things are

| What | Where |
| --- | --- |
| Facts and sources (12 rows; manufacturers' sources added; quotes are web-search extracts) | `examples/episodes/ep63-facts/README.md` |
| Script and Andrew narration (frozen) | `examples/episodes/ep63-audio/` (`benchmarks/hydrolock/build_audio.py`) |
| Sizes: the car's intake slot, the snorkel, the flooded dip, the engine cut to a 9.9:1 chamber, 58 mL of water | `benchmarks/hydrolock/hydro_geom.py` |
| The runs (fast, wade, parked), the water's surface (bow wave and trough), the spray, the engine, the rod and the straw | `benchmarks/hydrolock/hydro_sim.py` |
| The car (intake, snorkel), the materials, the spray as point clouds, the cut engine, the straw | `benchmarks/hydrolock/hydro_set.py` |
| The flooded road (EP.62's world without its tar lines, the water grid) | `benchmarks/hydrolock/hydro_world.py` |
| Shot list (`SHOTS`), cameras, cards, `frame_state()`, gates | `benchmarks/hydrolock/hydro_timeline.py` |
| Renderer (telemetry, clip check, part visibility) | `benchmarks/hydrolock/render_hydro_film.py` |
| Edit layer, sound, assembly with every gate | `hydro_overlay.py`, `hydro_sfx.py`, `assemble_hydro_film.py` |
| CI (previews, the full render) | `.github/workflows/ep63-hydro-film.yml`, request `examples/experiments/hydro-film-request.json` |
| Thumbnail words | `benchmarks/hydrolock/thumb_text.py` |
| Tests | `tests/test_ep63_hydrolock.py` |

## How to run it

```bash
PYTHONPATH=$PWD python3 -m benchmarks.hydrolock.hydro_timeline           # timeline gates
PYTHONPATH=$PWD python3 -m pytest -q tests/test_ep63_hydrolock.py         # sizes, the engine, the runs, cards, sound
/opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup -t 1 -P benchmarks/hydrolock/render_hydro_film.py -- \
  --frames 0-376 --telemetry-only --clip-check --out /tmp/tel                 # parts, visibility, clips (HYDRO_CLIP must be empty)
PYTHONPATH=$PWD python3 benchmarks/hydrolock/hydro_sfx.py /tmp/sfx         # the mix
```

Telemetry runs about 1 s a road frame and 0.2 s a studio frame on one core; three processes cover the film in about 15 minutes.

## Step 8, shot by shot (2026-12-12)

The first storyboard (sent 19:41 KST) had six shots that failed the sound-off test or looked crude. After the guide arrived they were
fixed and checked again on probe renders at 0.3 scale:

- A2 (the nose): the spray read as cotton puffs from 3.4 m. Now from further back and higher, 0.12-0.34 s into the run: water.
- B2 (the slot): the headlamp above it read as crumpled foil (EP.61's Voronoi bumps). Now an 80s lamp's glass: a grid of small
  rectangular prisms over the reflector (`hydro_set._lamp_lens`).
- B3 ("when water reaches it"): showed the car before the water got there. Now 0.12-0.30 s, the sheet climbing the bumper to the
  slot, circled on "reaches".
- E1 (the snorkel): a sealed crack ran out from under the parked car like a dropped hose. EP.63's road has no tar lines
  (`hydro_world._no_tar`).
- F3 ("the bow wave towers over the hood"): the car was cut off at the frame's edge. Now from ahead on the right, the whole car,
  the plume over the hood.
- G2 ("a gentle wave ahead"): the swell (13 cm) is invisible on mirror water from low angles; a line drawn on it read as a bumper
  underline. Now from high ahead on the left (`WAVE_LOW`): the wave's V shows in the sky's reflection, the crest is traced in
  white across the bumper (`crest_line`) and a red arrow points at it.
- G3 ("behind it, over the engine, the water dips"): from 0.2 m over the water the still water nearer the camera hid the trough
  (10 cm) behind it. Now from 0.85 m up at the side (`DIP_SIDE`): the waterline runs over the dashed still level at the bumper's
  corner (+13 cm) and under it at the front wheel (-10 cm).

- The spray, at full size (frame 0 at 1080x1920, 48 samples, for the thumbnail): the drops were sharp white points, snowflakes
  over the car's side. Each drop now carries a "velocity" attribute (its path over the exposure), so Cycles' motion blur streaks it
  (`hydro_set.place_spray`; a one-point test showed Cycles reads the attribute in m/s). At full speed (F3) the plume reads as flying
  water; in A1's 20x slow motion the drops barely move in an exposure and still read as specks up close (fine at phone size).

Tried and dropped: foam on the water where it heaps up (made the fast shots' water look like gravel); smaller, part see-through
drops (0.6-3.2 mm, 60 % opaque: the splash lost its body, F3's plume all but vanished).

## CI runs

| Run | What | Result |
| --- | --- | --- |
| 48964603656 | low-res preview of the whole film (0.3 scale, 12 samples), before the step 8 fixes | all 16 gates PASS |
| 48976755168 | full render (1080x1920, 16 samples, shards of 8) | cancelled after 10 minutes: the full-size probe showed the snowflake spray |
| 48978013193 | full render again with the streaked spray (22:08-23:51 KST) | all 16 gates PASS, 1131 frames, 47.125 s, 222 MB |
| 49034805825 | the assembly only, from 48978013193's frames (`frames_run`), with the lower captions | all 16 gates PASS; the delivered film (222.1 MB, sha256 ba439849...) |

The final film's stills (1 a second, and the marked shots at full size) showed the captions on top of the drawn marks in B2 (the
circled slot), B3 (the slot as the water reaches it), C3 (the water's bracket), D2 (the bent rod) and G3 (the dashed level and
the arrow). Those shots are listed in `hydro_timeline.CAPTION_LOW`: their captions sit lower (bottom at 1460 px instead of
1180 px, `assemble_hydro_film.CAPTION_MARGIN_V_LOW`), a caption that runs over the cut moves with it (without a second pop),
and the caption check looks for them in their own band. Checked first by burning the new captions onto composed frames of
the five shots. Downloading the final artifact needed one more storage host (`productionresultssa11`), allowed by the owner.

The guide's step 9 (the whole film low-res on this machine) was covered by the CI preview, which renders every frame, assembles
the film with sound and runs every gate; this machine ran the telemetry and the clip check over every frame after each change.

## Delivered (2026-12-13 KST)

`ep05-review/EP63-hydrolock.mp4` (local only) and the thumbnail, with the publish kit
(`examples/episodes/ep63-publish-kit/`). Looked at: the film's stills one a second, and at full size the opening, the spray
shots (A1, B3, F3, H2) and the five shots with lower captions.

Still to do:

- The owner's Studio numbers at 2 h and 24 h, into the kit's "Audience data" (EP.62's too, still owed).
- Nobody has played the film end to end or listened to it yet (the mix passed its gate only).
- Known weak spots: A1's slow-motion drops still read as specks up close; F2's car is small; "knee-deep" is loose (0.34 m is
  mid-shin); G2's swell is subtle (13 cm), carried by the traced crest.
- Each CI run's files may sit on a storage host this environment does not allow yet (sa0 and sa11 were added this episode);
  the owner approves each one.

