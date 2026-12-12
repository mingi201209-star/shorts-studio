# EP.61 handoff: why you never open a hot radiator cap

Handed over on 2026-12-11 (KST) because the first session ran low on its usage limit. Start from branch
`claude/focused-ptolemy-6o7vl9` at commit 6bce870 or later; push your work to the branch your own session is given.
Read `docs/claude-working-method.md` first: it says how the first session worked (talking to the owner, the order of work,
how things get checked, mistakes already paid for).

## What the owner asked for

- A chain Short (problem → fix → new problem, like EP.59 v3), 45-55 s, never over 60 s, made fun.
- Car topics only. Frame 1 is the event's peak (the geyser out of the radiator neck), judged as a still at phone size.
  The last shot loops into frame 1.
- Edited like a person would: speed ramps, freeze frames, rewinds, hand-drawn circles, whip and zoom cuts.
- No parts clipping through each other, nothing crude or "AI-looking".
- Talk to the owner in short Korean messages and give times in KST. The owner uploads; never upload to YouTube.
- The full rule list is in `docs/episode-playbook.md`; the gates in the code enforce most of it.

## Where things are

| What | Where |
| --- | --- |
| Facts and sources | `examples/episodes/ep61-facts/README.md` |
| Script and Andrew narration (done: 8 lines, 54.995 s, 1320 frames at 24 fps) | `examples/episodes/ep61-audio/` (`build_audio.py` rebuilds it from the CI capture) |
| Dimensions and places (bay, engine section `STUDIO`, cap section `CAPCUT`) | `benchmarks/radiator_cap/cap_geom.py` |
| Simulation: jet and droplets, steam puffs, bubbles, ice, crack, pour, air | `benchmarks/radiator_cap/cap_sim.py` |
| Blender scene: bay on the CC0 car, engine cutaway, cap cutaway, materials, Poly Haven assets (`fetch()`) | `benchmarks/radiator_cap/cap_set.py` |
| Shot list (`SHOTS`), cards, cameras, `frame_state()`, gates | `benchmarks/radiator_cap/cap_timeline.py` |
| Renderer | `benchmarks/radiator_cap/render_cap_film.py` |
| Edit layer: cards, marks, arrows, airflow arrows, freeze and rewind looks | `benchmarks/radiator_cap/cap_overlay.py` |
| Sound design | `benchmarks/radiator_cap/cap_sfx.py` |
| Captions, gates, final mp4 | `benchmarks/radiator_cap/assemble_cap_film.py` |
| Tests (7 pass) | `tests/test_ep61_cap.py` |
| Storyboard contact sheet | `scripts/episode/ep61_contact_sheet.py` |

## How to run it

```bash
scripts/episode/setup_blender.sh /opt/bl
```

That installs Blender 5.0.1 at `/opt/bl/blender-5.0.1-linux-x64/blender` and the pinned CC0 car at `/opt/bl/car.blend`.

Timeline gates (pace, line alignment, visible action, loop seam, first second):

```bash
PYTHONPATH=$PWD python3 -m benchmarks.radiator_cap.cap_timeline
```

Storyboard frames at low resolution (10-80 s a frame on 4 CPUs; bay frames are the slowest):

```bash
/opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup --python benchmarks/radiator_cap/render_cap_film.py -- --source /opt/bl/car.blend --out /tmp/sb --list 118,334,393,609,846,1032 --res-scale 0.3 --samples 24
```

```bash
python3 scripts/episode/ep61_contact_sheet.py /tmp/sb /tmp/sb.jpg
```

Other renderer flags: `--frames A-B`, `--telemetry-only` (every frame's part box, part visibility and sky-text check without
rendering), `--clip-check` (BVH test of every frame: must find 0), `--static-check` (the bay's parts at rest), `--probe states.json`.

Sound: `PYTHONPATH=$PWD python3 -m benchmarks.radiator_cap.cap_sfx <out dir>`. The last check run gave speech over effects
≥ 12.7 dB, -15.2 LUFS, true peak -1.5 dB.

Assembly: `PYTHONPATH=$PWD python3 -m benchmarks.radiator_cap.assemble_cap_film --panels <dir with cap-film-frames-*.json and frames> --out <dir>`.
It has not been run end to end yet.

## State of the look (latest probe: frames 118, 334, 393, 609, 846, 1032)

- **Fixed, not yet checked by a render:** the bubbles, the crack, the coolant in the cap's neck and the pressure arrows had
  world coordinates on meshes parented to the section roots, so they were drawn at twice the offset and never showed. Commit
  6bce870 puts them in their root's frame. Re-render C1 (393), D3 (609), E4 (846, the reveal), D2 (558), E3 (796) and F3 (the
  crack, frames 953-995) to confirm. The bubbles should show as white pearls on the coloured coolant face.
- **Airflow (B4, 334):** the overlay arrows read well (cool air in at the grille, warm air up out of the bay).
- **Section coolant (`cap_set._section_fill`):** now an opaque lit liquid face. It reads as a pale flat panel; try a deeper
  base and less emission (the factor 0.9 → about 0.5) once the bubbles show.
- **A3 froth column (118):** still looks like a glass or ice sculpture. It needs to read as foam and spray: more broken up,
  softer edges, more droplets around it.
- **G1 pour (1032):** the jug still reads as a white glove. It is cut off at the top left (its part box is 2.04 frames wide) and
  the hood prop rod crosses the frame. Pull the `POUR`/`POUR_END` cameras back so the whole jug and the neck are in frame, and
  keep `part_closeup` (the part ≥ 35 % of the frame's width or height, ≥ 70 % of it in frame).
- **B3:** the radiator is hidden from above (part visibility 0.138); consider making the part the hoses only.
- **Captions:** a number and its unit come as one timed word from the voice ("212 degrees"); `cap_timeline.words` splits them.
  The wrap now leaves room for the popped word, so 14 of 58 chunks take two lines.

## Still to do

1. Finish the look fixes above. Render one frame per shot (about 28) at `--res-scale 0.3` and send the owner a contact sheet
   with a short Korean summary.
2. `--telemetry-only` over all 1320 frames (part_closeup, part_visible, sky text), `--static-check`, `--clip-check` (0).
3. Low-res local frames → `cap_sfx` → `assemble_cap_film`: every gate PASS.
4. CI: copy `.github/workflows/ep60-fuel-film.yml` to `ep61-cap-film.yml` (request file
   `examples/experiments/cap-film-request.json`, script `render_cap_film.py`, grep `CAP_FILM_FRAME`, artifacts
   `cap-film-panels-*`, the final job runs `assemble_cap_film.py`). Add a step that fetches the Poly Haven assets with retries
   (`cap_set.fetch()` through Blender) before rendering: the download helper `door_real._get` has no retry.
5. A low-res CI preview, then the full render (EP.60 used shard size 12, `--res-scale 0.6667`, 12 samples).
6. Thumbnail from the eruption, publish kit `examples/episodes/ep61-publish-kit/README.md` (title, description, pinned comment,
   claims table; note that many newer cars put the pressure cap on the coolant reservoir instead of the radiator), and deliver
   `ep05-review/EP61-radiator-cap.mp4` (that folder is git-ignored).

## Waiting on the owner

- EP.60's 24-hour numbers and EP.59's view count: record them in those episodes' publish kits when the owner sends them.
