# EP.70 plan: why your hood has two latches (the secondary hood latch)

Started 2026-12-19 KST on `claude/elegant-ride-24507i` (the realism upgrades' branch, EP.69 merged in). The first episode built
with `benchmarks/realism/` from its first still check.

## Topic

**The hood's second latch** (the "safety catch"): the main latch (a sprung fork and pawl on the radiator support, a steel striker
loop on the hood, a cable to the handle by the driver's knee) plus a second hook that catches the loop after the hood rises a few
inches, released by a lever under the front edge, by hand. FMVSS 113 S4.2 requires it on front-opening hoods that could block the
view; recalls (Chevrolet Spark 14V593 / 22V640, Nissan Pathfinder 22V420) found it rusted or dirty and stuck open. Not EP.68's air
brakes or EP.69's pad wear tab. Facts: `examples/episodes/ep70-facts/README.md`.

## The film (48.7 s, 22 shots, 19 cards)

- Frame 1: the blue car at highway speed, its hood flown open and pinned flat on the windshield (card HOOD UP). The loop's last shot
  (H4) is the hood flying back up into that same picture.
- Problem (the hood up, the driver blind) → fix (the latch: loop, fork, pawl, cable, handle; then the wind and one latch's slip; the
  second catch, the rule, the lever by hand) → new problem (road salt rusts the hook open; with the main latch loose the hood flies).
- Narration: Andrew (frozen in `examples/episodes/ep70-audio/`): 48.707 s, 197 wpm, first word at 0.06 s.

## Code

`benchmarks/hood_latch/`: `latch_geom.py` (the latch in 2D: plates, fork, pawl, hook, lever; the hood's hinge and angles; the
kinematics and clearances), `latch_set.py` (Blender: the car's hood cut along its panel lines with a 3.5 mm gap, the hood's inner
panel and pad, the bay from EP.61's cap set, the latch in the car and on the studio bench, the cab's release handle),
`latch_timeline.py` (shots, cards, states, timeline gates), `render_latch_film.py` (sets, telemetry, clip check, realism),
`latch_overlay.py`, `latch_sfx.py`, `assemble_latch_film.py` (18 gates), `thumb_text.py`, `build_audio.py`.
Workflow: `.github/workflows/ep70-latch-film.yml` (request: `examples/experiments/latch-film-request.json`).
Tests: `tests/test_ep70_latch.py`.

## Clipping fixed before the still check (local telemetry, 2026-12-19)

- The hood's hinge on the skin at its back edge, no hem there (a hem under the hinge swung into the cowl when open).
- The hood's inner panel inside the fender aprons (|x| ≤ 0.60); the fender ledges end 6 cm sooner (the skin dips at the nose).
- The car's striker: its bar from w -9.5 to +6 mm, its bracket 3 mm short at the front (it reached the body's flange at the nose).
- Prism caps triangulated with `tessellate_polygon` (bmesh's triangulate bridged the fork's notch and the plates' slot).

## Runs (2026-12-19)

- Still check: 50469189596, 50472006421 (PASS: no_clipping, opening_hook, part_visible, realism).
- Preview 1, 540x960: 50472505098 (all 18 gates PASS).
- Full render, 1080x1920, 16 samples: 50478483757 (all 18 gates PASS, 0 clipping frames of 1169). Artifact `latch-film-final`;
  mp4 sha256 `3b11bd17d664bcce9dbfc27240fb135ac57d1a7fd73dc26657121ad9579a46d5`. Publish kit: `examples/episodes/ep70-publish-kit/`.
- Not done by anyone yet: full playback, listening to the voice and the mix.
