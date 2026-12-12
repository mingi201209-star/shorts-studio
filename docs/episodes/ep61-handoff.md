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

## Second session (2026-12-11 23:00 - 12-12 KST), branch `claude/cool-pascal-2362wg`

Environment: the cloud environment "shorts-studio" (personal, saved for this repository) allows download.blender.org,
dl.polyhaven.org and two GitHub artifact storage hosts (productionresultssa13/sa30.blob.core.windows.net). GitHub puts each
artifact on one of many such hosts (run 48805850361's final artifact sat on productionresultssa11, which is not allowed): downloading
an artifact may need its host added (update_environment, the owner approves). `ep05-review/` is now in .gitignore (it was not).

Done:
- The look: the bubbles, the crack, the neck's coolant and the pressure arrows render (the 6bce870 fix works); the section coolant is
  deeper (base x0.38, glow x0.5); the bubbles are smooth (icosphere subdivision 2); the jet is a matte foam whose edge dissolves,
  narrower (radius growth 1.7), with 5400 droplets; the pour comes from the neck's left and the POUR cameras stand front left, so
  the whole jug and the neck are in frame and the prop rod is off to the right; B3 is on the upper hose from over the left fender
  (part HOSES, named by object); the headlamp backs sit under the support bar (the prop rod's pivot was inside one).
- Measurements fixed: part visibility sampled a stride of a swept tube's vertices (one side of each ring only): now a seeded spread
  of 160; the opening's subject for an eruption is `eruption_box` (the neck, the jet, the central 90 % of the droplets on screen, each
  dense puff's core), not the meshes' boxes (droplets landed on the ground by the camera put it 18 % in frame); the shut hood's skin
  against the body it was cut from is skipped by the clip check (they share the seam).
- Checks: clip check 0 over 1320 frames; static check: the engine and the cutaways clean, the bay's pairs are the car's solid lower
  body block and the underbody (as the playbook says). Storyboard of 28 frames sent to the owner (ep05-review/EP61-storyboard.jpg).
- CI: `.github/workflows/ep61-cap-film.yml` (asset fetch with retries; a 1 fps whole-film contact sheet in the log, decoded from
  SHEET_B64). Low-res preview run 48805850361: 15 of 17 gates PASS; opening_hook and visible_action (one bubble on D3's last frame)
  failed and are fixed in b534725 (local telemetry over all frames: both PASS).
- Publish kit draft: `examples/episodes/ep61-publish-kit/README.md`.

Render cost: the steam is volumetric (46 puffs, volume bounces 3). CI's heaviest shard (frames 56-63, A1) took 21 min at 0.3 scale
and 12 samples, so 1080x1920 at 32 samples (EP.60's full render: shard 8, res 1.0, 32 samples, per the request file's history; the
first handoff's "shard 12, 0.6667, 12" is not what EP.60 used) would take hours a frame there.

## Still to do

Delivered 2026-12-12 KST: the full render (run 48819928760: 1080x1920, 16 samples; shards of 2 for frames 0-71, of 4 for 96-127
and 1288-1319, of 8 elsewhere, set by `shard_ranges` in the request; 200 jobs, about 2 h 20 min plus a 30-minute assembly), all 17
gates PASS; `ep05-review/EP61-radiator-cap.mp4` (sha256 0c3f73d0...), the thumbnail and the publish kit
(`examples/episodes/ep61-publish-kit/`). The owner uploads.

1. Nobody has listened to the mix: say so when sending, and fix what the owner hears.
2. The environment now has a setup script (Blender and the car via `scripts/episode/setup_blender.sh`); it is unproven until a
   fresh session starts on "shorts-studio". Artifact downloads went through productionresultssa32 (allowed); another run's
   artifact may sit on another storage host.

## Waiting on the owner

- EP.60's 24-hour numbers and EP.59's view count: record them in those episodes' publish kits when the owner sends them.
