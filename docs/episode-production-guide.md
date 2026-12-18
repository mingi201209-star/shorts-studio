# Episode production guide: every step, in order

This is the complete process the first session used for EP.52-EP.61. Follow it step by step; do not skip a step because it looks
done. Each step says what to make, the command, what to look at, and when it is finished. Rules live in `docs/episode-playbook.md`,
the way of working in `docs/claude-working-method.md`.

The model for every step is the latest finished episode: EP.60 (`benchmarks/fuel_breakaway/`) and the nearly finished EP.61
(`benchmarks/radiator_cap/`). When unsure how to do something, open the same file in those packages and copy its pattern.
On branch `claude/cool-pascal-2362wg` the latest are EP.61 (delivered), EP.62 (`benchmarks/wheel_off/`, delivered) and EP.63
(`benchmarks/hydrolock/`): open those first.

---

## Step 0. Set up the session (every new session)

```bash
git fetch origin claude/cool-pascal-2362wg && git checkout -B work FETCH_HEAD     # EP.61-EP.63 live on this branch
scripts/episode/setup_blender.sh /opt/bl
PYTHONPATH=$PWD python3 -m pytest -q tests/test_ep61_cap.py tests/test_hook_gate.py
```

Finished when: Blender runs (`/opt/bl/blender-5.0.1-linux-x64/blender -v`), `/opt/bl/car.blend` passes its hash, tests pass.
Then push to your own session's branch.

## Step 1. Topic (owner decides)

1. A curious part inside a car only (owner, 2026-12-18; `docs/episode-playbook.md` section 1). Check it was not made: `grep -ril "<keyword>" examples/episodes docs/series-plan.md`.
2. Offer the owner 2-3 topics. For each: the frame-1 still (the event at its peak, e.g. coolant geyser out of the neck), the
   chain (problem → fix → new problem → fix), why it is surprising. Recommend one. Wait for the answer.

## Step 2. Facts

Make `examples/episodes/epNN-facts/README.md`: a claims table, one row per sentence the script will say, each with an official or
primary source URL (manufacturer, government, SAE, university). US units. If a claim has no good source, drop it from the script.
Model: `examples/episodes/ep61-facts/README.md`.

## Step 3. Script

1. 8 lines, about 150-170 words, target 45-55 s. Line 1 names the event the viewer is seeing ("…and coolant shoots out").
2. Chain: problem → fix → new problem → fix; one reveal line (the surprise) with its sting; the last line leads back to frame 1.
3. Write `examples/episodes/epNN-audio/plan.json` (copy EP.61's): lines, cards, rate.
4. Show the owner the 8 lines in Korean summary + English text before recording if the topic is new.

## Step 4. Narration (CI only; edge-tts never runs locally)

1. Put the lines into `examples/experiments/andrew-narration-request.json` (copy the EP.61 commit of that file:
   `git log --oneline -- examples/experiments/andrew-narration-request.json`). Voice `en-US-AndrewNeural`, rate about -5 %.
2. Commit and push: that starts `.github/workflows/andrew-narration.yml`.
3. When it finishes, download the artifact into a new folder:
   `gh api repos/mingi201209-star/shorts-studio/actions/runs/<id>/artifacts` then `gh api .../artifacts/<aid>/zip > n.zip`.
4. Copy the capture into `examples/episodes/epNN-audio/capture/` (capture.json + voice wavs).
5. Copy `benchmarks/wide_turn/build_audio.py` (EP.67: it times each line's first word from the audio, `voice_onset`; the
   service's own word times put it about 0.17 s early) into the new package, change paths, run it:
   `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.build_audio` → `narration.wav`, `audio-validation.json`, `film.ass`.

Finished when: total 45-55 s, 150-200 wpm, first word heard by 0.15 s (`voice_onset_s` in `audio-validation.json`, measured from
the sound, not the service's word time). If a line fails to record, rerun the workflow (retries exist).

## Step 5. New package

`cp -r benchmarks/radiator_cap benchmarks/<pkg>` and rename the files and prefixes (`cap_` → yours, `CAP_FILM_` → yours). Files:

| File | Job |
| --- | --- |
| `*_geom.py` | every dimension and place in metres; one source of truth |
| `*_sim.py` | anything that moves: physics, particles, timings of events |
| `*_set.py` | the Blender scene: CC0 car + dressing, close-up studio sets, PBR materials, Poly Haven `fetch()` |
| `*_timeline.py` | `SHOTS` (label, line, set, camera keys, values), `CARDS`, `frame_state(f)`, gates |
| `render_*_film.py` | builds the scene once, places each frame from `frame_state`, renders, prints per-frame telemetry JSON |
| `*_overlay.py` | the edit layer drawn on each frame: cards, hand-drawn circles, arrows, freeze/rewind looks |
| `*_sfx.py` | sound effects placed at the model's event times, music bed, mix |
| `assemble_*_film.py` | composes frames, word-by-word captions, all gates, final mp4 and report |
| `tests/test_epNN_*.py` | copy `tests/test_ep61_cap.py` |

## Step 6. Model and scene (where quality comes from)

1. Build real-shaped parts from real dimensions (bevels, fillets, threads where seen). No boxes standing in for parts.
2. Materials: PBR (Poly Haven textures), car paint with coat, rubber rough, metal with roughness variation. HDRI lighting
   (golden hour), AgX, depth of field. Emission low with deep colour (bright emission goes pale under AgX).
3. Cutaways: opaque lit surfaces for liquids, never volumes or glass.
4. Every mesh gets `obj["part"] = "<name>"` so gates can find it.
5. Meshes parented to a root take vertices in the root's frame (EP.61 bug).
6. Nothing passes through anything: run `--static-check` (parts at rest) and later `--clip-check` (every frame). Fix by moving or
   cutting holes, never by hiding.

## Step 7. Timeline

1. One shot per phrase; 18+ cuts a minute; no shot under 0.9 s; shot times keyed to words: `W(line, "word", k, offset)`.
2. Shot 1: the event's peak from frame 0, held 2.0-3.6 s, subject ≥ 30 % of width, card from frame 0 ≥ 1 s.
3. Every line naming a part: a shot where the part fills ≥ 35 % of width or height, ≥ 70 % in frame (`part` key).
4. Human edit: slow motion ramp on the event, replay, rewind, freeze with a hand-drawn circle, zoom/whip cuts.
5. Last shot: the opening's scene one frame before frame 0 (loop seam).
6. Run: `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.<x>_timeline` → pace, alignment, visible_action, loop all PASS.

## Step 8. Probe and storyboard (look at every frame yourself)

```bash
/opt/bl/blender-5.0.1-linux-x64/blender -b --factory-startup --python benchmarks/<pkg>/render_<x>_film.py -- \
  --source /opt/bl/car.blend --out /tmp/sb --list <one late frame per shot> --res-scale 0.3 --samples 24
python3 scripts/episode/ep61_contact_sheet.py /tmp/sb /tmp/sb.jpg        # with edit layer
python3 scripts/episode/ep61_contact_sheet.py /tmp/sb /tmp/sb_raw.jpg raw
```

Run renders in the background. Open both sheets and every questionable frame at full size. For each shot write: does the picture
show what the line says with sound off? is the part big and in frame? anything clipping, floating, glassy, toy-like, washed out,
cut off? Fix, re-render those frames, look again. Repeat until nothing is wrong. Then send the owner the sheet with a short Korean
summary (changed / still weak) and continue unless they object.

## Step 9. Whole film locally (low res)

1. `--telemetry-only --frames 0-<last>`: every frame's part box/visibility; fix failing shots.
2. `--clip-check` over all frames: 0 clips.
3. `scripts/episode/lowres_render.sh` for all frames, then `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.<x>_sfx <dir>` and
   `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.assemble_<x>_film --panels <dir> --out <dir>/final`.
4. Every gate PASS in the report. Pull stills at 1 fps from the mp4 and look.
5. The voice over the effects, word by word: `audio_mix` averages whole lines, so measure the narration and the effects stem
   (`sfx.wav` times the mix's sfx gain, -4 dB) every 50 ms around each hit and swell in `sfx-events.json`. Over the voiced
   samples the effects stay at least about 6 dB under the voice; a hit landing inside a word plays about 5 dB down, a swell rides
   under the voice (EP.66's `_word_left` and `_speaking`).

## Step 10. CI render

1. Copy `.github/workflows/ep60-fuel-film.yml` → `epNN-<x>-film.yml`; change script, grep tag, artifact names, request path.
   Add a retrying asset-fetch step before rendering.
2. Write `examples/experiments/<x>-film-request.json` (low res first), commit, push. Schedule a check-in (`send_later`), do not
   poll.
3. Preview passes → request full res (EP.60: shard 12, res 0.6667, 12 samples).
4. Failed frames: re-render only those with patch shards.
5. Download final artifact into a new folder, read the report with `python3 -I`, extract stills from the final mp4, look.

## Step 11. Thumbnail, publish kit, delivery

1. Thumbnail: a full-res frame of the peak + 2-4 big words.
2. `examples/episodes/epNN-publish-kit/README.md`: title (one emoji) + 2 alternatives, description, pinned comment, hashtags,
   claims check, gate results. Copy EP.60's kit.
3. Copy the mp4 to `ep05-review/EPNN-<name>.mp4`, send it and the thumbnail with SendUserFile, message per working method §7.
4. Later: record the owner's Studio numbers in the kit's "Audience data".

## Definition of done

All gates PASS on the full CI render, 0 clipping, you looked at stills from the final mp4, the kit is pushed, the owner has the
file, and your message says what nobody checked yet.
