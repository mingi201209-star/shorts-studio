# EP.62 handoff: why truck wheels wear little orange arrows

Built from scratch on 2026-12-12 (KST) on branch `claude/cool-pascal-2362wg`, after EP.61 was delivered. Read
`docs/claude-working-method.md` first (talking to the owner, the order of work, checks, mistakes already paid for), then
`docs/episode-playbook.md`.

## What the owner asked for

- "훅도 좋게 만들고 내용도 계속 보고 싶게 자동차 주제로 최선을 다해 만들어": a strong hook, content that keeps people watching, a
  car topic, full effort.
- The standing rules: a chain Short (problem → fix → new problem), 45-55 s, never over 60 s; frame 1 is the event's peak; the last
  shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking.
- Short Korean messages, conclusion first, times in KST. The owner uploads; never upload or post.

## The episode

8 lines, 158 words, 48.449 s (1163 frames at 24 fps), 194 wpm; 32 shots (39.6 cuts a minute); 15 cards.

The chain: almost 400 lb of wheels fly off a rig at highway speed, held by ten nuts (problem) → each nut stretches its stud like a
spring, 50,000 lb of clamp (fix) → the stretch is only about two sheets of paper, so paint in the joint squashing flat drains it
(new problem) → the wheel shifts, works the nuts loose, snaps the studs → re-torque after 50-100 miles (fix) → a big rig has ten
hubs and a hundred nuts (new problem) → orange arrows in pairs; a turned nut breaks the line (fix) → one crooked arrow may be the
only warning (loops into frame 1).

## Where things are

| What | Where |
| --- | --- |
| Facts and sources (11 rows; quotes are web-search extracts, see its header) | `examples/episodes/ep62-facts/README.md` |
| Script and Andrew narration (frozen) | `examples/episodes/ep62-audio/` (`benchmarks/wheel_off/build_audio.py`) |
| Numbers model and its gate (pair weight, stretch, paint, flight of the pair) | `benchmarks/wheel_off/wheel_model.py` |
| Dimensions: hub, drum, wheels, tyres, studs, nuts, indicators; the rig's | `benchmarks/wheel_off/wheel_geom.py`, `rig.py` |
| The clock: nuts loosening and flying, studs snapping, the pair's slide and flight, landings | `benchmarks/wheel_off/wheel_sim.py` |
| Placing it all in Blender each frame | `benchmarks/wheel_off/wheel_place.py` |
| Road, yard and the section studio; the cut joint | `wheel_world.py`, `wheel_set.py`, `wheel_section.py` |
| Shot list (`SHOTS`), cameras, cards, `frame_state()`, gates | `benchmarks/wheel_off/wheel_timeline.py` |
| Renderer (telemetry, clip check, part visibility) | `benchmarks/wheel_off/render_wheel_film.py` |
| Edit layer | `benchmarks/wheel_off/wheel_overlay.py` |
| Sound (pure numpy) | `benchmarks/wheel_off/wheel_sfx.py` |
| Captions, gates, final mp4 | `benchmarks/wheel_off/assemble_wheel_film.py` |
| CI (stills, previews, the full render) | `.github/workflows/ep62-wheel-film.yml`, request `examples/experiments/wheel-film-request.json` |
| Thumbnail words | `benchmarks/wheel_off/thumb_text.py` |
| Tests | `tests/test_ep62_wheel.py` |
| Storyboard sheet | `scripts/episode/ep62_contact_sheet.py` |

## How to run it

```bash
PYTHONPATH=$PWD python3 -m benchmarks.wheel_off.wheel_timeline          # timeline gates
PYTHONPATH=$PWD python3 -m benchmarks.wheel_off.wheel_model             # the numbers' gate
/opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup -t 1 -P benchmarks/wheel_off/render_wheel_film.py -- \
  --frames 0-163 --telemetry-only --clip-check --no-trees --res-scale 0.3 --out /tmp/tel     # parts, visibility, clips
```

`--telemetry-only --clip-check` prints `WHEEL_CLIP` (must be empty) and `WHEEL_TELEMETRY` (part box, part visibility) for each
frame: 8-15 s a frame on one core, about a minute for D3 (586-613). Road frames need `wheel_set.fetch(); wheel_world.fetch()`
(Poly Haven) once. Request modes for CI: `"stills": [frames]` (one frame a job, nothing assembled), `"film": true` with `shard`,
`res_scale`, `samples`, optional `shard_ranges`.

## What was found and fixed (2026-12-12)

- The freed pair's two wheels cut through each other for half a second after release (the outer one's lean brought its lower half
  in faster than they parted): they now part at 1.2 m/s. The outer wheel hopped into the trailer's bottom rail: it now rolls out from
  under it for 0.07 s first. The pair slid off through nuts 6 and 9 before their studs snapped: it now waits at the loose nuts.
- Shed nuts went through the outer wheel's cone: the cup follows the disc's and the rim's real inside. Pieces on the road sank with
  the axle's droop. Snapped stud ends now ride out in the wheel with their nuts.
- Part checks: the nut's bore round its stud counted as hidden (touching-by-design parts are now not occluders); spun-off nuts counted
  as "the nuts" (now left out); D3 was too far (21 % of the picture), B4a just under the rule (33 %).

## CI runs (2026-12-12 KST)

- Stills 48922244485 (frames 0, 12, 24, 278, 432, 600, 925 at 1080x1920, 32 samples): they look right; frame 12 is the thumbnail.
- Low-res preview 48922369904 (0.3 scale, 12 samples, the whole film assembled): every gate PASS but part_closeup (A4, E1, H2) and
  no_clipping (frames 623-628 met the trees' source mesh, which sits at the world's origin outside the scene). Fixed in af021a3,
  checked locally with the same telemetry (and D4 with the trees built).
- Full render 48942449481 (1080x1920, 16 samples, shards of 8, 146 jobs; 15:36-17:49 KST, shards 9-19 min each): all 16 gates PASS,
  0 clips in 1163 frames; mp4 sha256 d98145b72bcd4d8c..., 215.6 MB, delivered as `ep05-review/EP62-wheel-arrows.mp4` (2026-12-12).

Downloading artifacts: GitHub stores each on one of many hosts (productionresultssaN.blob.core.windows.net). The environment allows
sa5, sa7, sa13, sa30 and sa32; the preview's film sat on sa19. Every artifact of one run sits on the same host, so the first shard's
artifact shows where the film will be (`curl -w '%{redirect_url}'` on the artifact's zip URL with `gh auth token`): ask for it then. Add a host with update_environment (the owner approves) when a download is
refused. The final job's log carries a 1 fps contact sheet of the whole film (between SHEET_B64_START and SHEET_B64_END) and the
gates (WHEEL_FILM_REPORT; WHEEL_FILM_DETAIL holds only the failing ones), which need no artifact download.

Sound (local build, `PYTHONPATH=$PWD python3 -m benchmarks.wheel_off.wheel_sfx <dir>`): 77 events, the voice at least 11.0 dB over the
effects, -15.2 LUFS, true peak -1.7 dBFS, loop level jump -0.8 dB.

## Still to do

Delivered 2026-12-12 (see `examples/episodes/ep62-publish-kit/README.md`). Nobody has listened to the mix or watched the film end to
end: say so when sending.

Found later (2026-12-13, during EP.64): the delivered film shows a stray tyre far down the road in A2 (frames 78-105, 3.3-4.4 s,
about 15 px wide at 1080x1920, 35-55 m from the camera): the semi's wheel-end mesh templates, meant to stay hidden at the world's
origin, were made visible by `_show_set` on every road frame. In D4 and H3 they were within 3-6 m of the camera but hidden behind
the trailer's wheels (frames 616, 622, 628, 1106, 1112 and 1121 of the delivered film looked at: clean). Told to the owner; nothing re-rendered. Next: the owner's numbers at 2 h and 24 h after the upload (the kit's "After the upload" section, as EP.61's).
