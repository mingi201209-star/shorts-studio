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

1. 8 lines, about 150-170 words, target 45-55 s (domino format: up to 2 min, see 2). Line 1 names the event the viewer is
   seeing ("…and coolant shoots out").
2. Chain: problem → fix → new problem → fix; one reveal line (the surprise) with its sting; the last line leads back to frame 1.
   **From EP.71 (owner, 2026-12-19, after the reference video "병아리 상자에 모서리가 있으면 안 되는 진짜 이유"):**
   - The title's payoff comes late: the key reason or part the title teases is not given away in the first 10 s; the script builds a
     chain first (a simple problem → its fix → the new failure or danger the fix brings → ...) and the payoff first lands in the
     last 30 % of the narration, with the reveal sting. Frame 1 stays the event's peak (show the stakes, hold the answer).
   - Each part the film explains is stamped with one short line of its own when it first shows: "That's the pawl." (at most
     8 words; the same name afterwards).
   - Gate: `hook_gate.script_rule(lines, payoff, parts, starts, seconds)` in the timeline's pace gate, beside `length_rule`.
   - Domino format (optional, the owner's go-ahead per episode): a safety system built in layers, five or more links each fix
     bringing the next danger, may run 1-2 min (`length_rule(seconds, extended=True)`, at most 120 s). Default 45-55 s.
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

**Quality first** (owner, 2026-12-20). Allow fewer episodes and longer renders to get scene detail, 3D polish and
word-timed action right. From EP.72 start with [QUALITY](realism-upgrades.md) in `look.upgrade`. Name the hero and
sharp markers, verify the sample budget, then inspect the material and lighting at delivery scale.

1. Build real-shaped parts from real dimensions (bevels, fillets, threads where seen). No boxes standing in for parts.
2. Materials: PBR (Poly Haven textures), car paint with coat, rubber rough, metal with roughness variation. HDRI lighting
   (golden hour), AgX, depth of field. Emission low with deep colour (bright emission goes pale under AgX).
3. Cutaways: opaque lit surfaces for liquids, never volumes or glass.
4. Every mesh gets `obj["part"] = "<name>"` so gates can find it.
5. Meshes parented to a root take vertices in the root's frame (EP.61 bug).
6. Nothing passes through anything: run `--static-check` (parts at rest) and later `--clip-check` (every frame). Fix by moving or
   cutting holes, never by hiding.
7. **Nothing floats (owner, 2026-12-19: "클로드가 가끔 부품을 떨어지게 붙여놔"; every episode from EP.71).** Place each part so
   that it really touches the contact face of its parent, its support or the part next to it: a bracket on its panel, a bolt
   head on its washer, a pin in its bore, a pawl on its pivot. Compute the position from the other part's surface (its face's
   coordinate plus half this part's thickness), never by eye. The only gap allowed is a moving clearance the mechanism needs
   (a hinge's play, a pawl swinging clear of a gear), declared with its size and reason. In the renderer:
   - `JOINTS = [part_contact.joint("bracket", "apron"), part_contact.joint("hook", "pin", clearance=0.0008, why="...")]`
     (every seat: touching, or a declared clearance in metres) and `ANCHORS = ("car", ...)` (what the world holds);
   - `contact_check(ctx, st=None)` returning `part_contact.check(shown_meshes, JOINTS, ANCHORS, free=...)` (`free`: parts
     allowed in the air on that frame, such as thrown debris); more checks as `contact_check_<name>` beside it;
   - its `main()` puts `info["gaps"] = contact_check(ctx, st)` in every frame's record beside `info["clips"]`, and the
     assembly adds `"no_floating": part_contact.no_floating(frames)` beside `no_clipping`.
   A seat more than its clearance + 0.5 mm (`CONTACT_TOL`) apart, or a part (or group of parts) touching nothing that leads
   to an anchor, FAILs. Fix by moving the part onto its seat, never by declaring a clearance the real part does not have.
   tests/test_part_contact.py fails a renderer after EP.70 without `contact_check`, `info["gaps"]` or the assembly's gate.

## Step 7. Timeline

1. One shot per phrase; 18+ cuts a minute; no shot under 0.9 s; shot times keyed to words: `W(line, "word", k, offset)`.
2. Shot 1: the event's peak from frame 0, held 2.0-3.6 s, subject ≥ 30 % of width, card from frame 0 ≥ 1 s.
3. Every line naming a part: a shot where the part fills ≥ 35 % of width or height, ≥ 70 % in frame (`part` key).
4. Human edit: slow motion ramp on the event, replay, rewind, freeze with a hand-drawn circle, zoom/whip cuts.
5. Last shot: the opening's scene one frame before frame 0 (loop seam).
6. Run: `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.<x>_timeline` → pace, alignment, visible_action, loop all PASS.
7. Write `still_frames()` in the timeline: `[(frame, "shot: what meets what"), ...]`, one row for each moment two parts meet
   (a collision, a tooth into its notch, a part pushed out). The still check (step 10.0) renders these with frame 1 and the
   last frame. Find them from the timeline's own state, not by eye (model: `pawl_timeline.still_frames`).
8. Before placing cameras, write `CLAIMS` for every sentence, action word and card. Use one surface marker per
   rotating part and a view that shows its face. Show an event on its word with a visible lead-in. Mark both when
   the line says “both”. Run [say_show](say-show-sync.md) in pytest before any render. Repeat on the renderer's
   `info["show"]` in the still check and again in assembly. Review the storyboard muted with captions and cards off.
9. **Codex persistent `/goal` (∞)**. Keep the same goal across passes. Save the failed frame and measurement, fix
   the scene, render the affected stills and neighbours again, rerun gates and compare at phone size and 1:1.
   Repeat even after a numeric pass if the action, contact, light or finish reads poorly. End the loop when the
   predicted and measured gates pass, nothing clips or floats, the quality settings check out and Claude has
   reviewed the code and approved the silent sheet. Record any unavailable checks as pending.
10. **Installed skills** (Hetzner server, 2026-12-20, `~/.claude/skills` and `~/.codex/skills`). Load one for its step:
    - Step 6, model and look: `hard-surface`, `vehicle-artist`, `materials`, `lighting`, `lookdev`, `realistic-style`.
    - Step 7, motion and camera: `animation`, `camera-cinematography`. Steps 8 and 10: `rendering`, `compositing`, `qa-review`.
    - Pace of a finished cut: `cinetic-studio`. `/root/venv/bin/python ~/.claude/skills/cinetic-studio/scripts/tempo.py
      <film.mp4> --out <new>.json` lists the stillest windows. On EP.71 it pointed at H4-stuck (44.8-46.2 s) and D1-split
      (15.5-16.9 s). It says where to look, not whether a shot is good.
    - The Blender skills (arjun988/blender-skills) assume a live Blender over MCP. Here they are checklists: put the result in the
      episode's scripts. This repository's rules, gates and real part dimensions win over a skill's advice.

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
2. `--clip-check` over all frames: 0 clips; every frame's `contact_check` empty (0 floating parts, step 6.7).
3. `scripts/episode/lowres_render.sh` for all frames, then `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.<x>_sfx <dir>` and
   `PYTHONPATH=$PWD python3 -m benchmarks.<pkg>.assemble_<x>_film --panels <dir> --out <dir>/final`.
4. Every gate PASS in the report. Pull stills at 1 fps from the mp4 and look.
5. The voice over the effects, word by word: `audio_mix` averages whole lines, so measure the narration and the effects stem
   (`sfx.wav` times the mix's sfx gain, -4 dB) every 50 ms around each hit and swell in `sfx-events.json`. Over the voiced
   samples the effects stay at least about 6 dB under the voice; a hit landing inside a word plays about 5 dB down, a swell rides
   under the voice (EP.66's `_word_left` and `_speaking`).

## Step 10. CI render

0. **Still check first (owner, 2026-12-18), about a minute and a half, before any preview.** It renders frame 1, each
   `still_frames()` moment and the last frame at 270x480 from four angles. The angles are the shot's camera, then front, side and
   top, which aim at where the parts meet (at where they clip, when they do). Each angle comes solid and wireframe; a part that
   clips shows red. It also runs the no_clipping test (key frames, every cut, every second), opening_hook (the first second) and
   part_visible (each part shot's last half) without rendering, and from EP.71 no_floating (step 6.7: the renderer's
   `contact_check` on the same frames as the clipping; a part off its seat shows magenta in the panels and in the header's
   GAPS). EP.65's first CI preview took over an hour and failed only its opening (13 % of the cars in frame); this finds that
   in two minutes.
   - Write `examples/experiments/still-check-request.json`, then commit and push. That starts `.github/workflows/still-check.yml`:
     `{"renderer": "benchmarks/<pkg>/render_<x>_film.py", "frames": [], "clip_every": 24, "samples": 8, "trees": true, "fx": false}`
     (`frames`: more key frames; `scan_shards`: how many processes run the checks without rendering, 3 if left out;
     `scan_budget`: their time limit, 40 s if left out).
   - From EP.72 the camera process checks every frame in the claim windows with the set dressed for the shot.
     Budget extra time. Missing `info["show"]` or unmeasured visibility fails `say_show`. Check the `realism`
     settings report and repeat the silent review after changes.
   - From EP.71 the renderer also needs `contact_check` (and any `contact_check_<name>(ctx[, st])` beside it): the verdict's
     `no_floating` row FAILs a renderer after EP.70 without one (renderers up to EP.70 read SKIP).
   - The renderer needs `build`, `place`, `clip_check` and its timeline as `tl`; each `clip_check_<name>(ctx[, st])` beside
     `clip_check` counts too (EP.68's main() adds its brake's and its cab's). EP.64's and EP.65's ran as they are
     (2026-12-18); EP.64's timeline has no `still_frames()`, so it got frame 1 and the last frame only. If the renderer's
     main() adds to ctx what `place()` needs (EP.68's smoke folder), give the same in `still_setup(ctx, out_dir)`. Files a
     module makes before Blender go in the request's `prepare`: `["benchmarks.air_brake.cab_faces"]` runs
     `python -m benchmarks.air_brake.cab_faces` (with Pillow, numpy and the DejaVu fonts) before Blender.
   - Measured on EP.65 (2026-12-18): 1 min 52 s on a branch's first run, which fills the caches (Blender, the car, the
     assets), then 1 min 39 s and 1 min 45 s; Blender itself takes 48-76 s, by the runner. Each run waited 1-3 min for a
     runner while EP.65's full render held the others.
   - A renderer's clip check can be slow: EP.64's takes 0.8 s a frame (EP.65's about 0.1 s), 97 s for its 106 frames in one
     process, and its still check took 2 min 3 s and 2 min 5 s in CI. So the checks run in three processes beside the renders.
     Each checks the key frames first; then, until 40 s, the first second spread over it (0, 16, 8, 4, 20, ...), the part
     shots a frame a round, each shot's first and last frame, every `clip_every` frames. The summary says how many frames the
     time left out; a check that got no frame at all reads SKIP, never PASS. In CI: EP.64 1 min 22 s (38 of its 106
     clipping frames), EP.65 1 min 45 s (all 121). EP.68 locally (2026-12-18): with only the clipping frames under the limit
     its first process took 401 s (81 opening and part frames); its other two checked 2-3 clipping frames each in 40 s. Keep a
     new renderer's `place()` and clip check fast.
   - From EP.70 the CAMERA panel is the film's own look (owner, 2026-12-19): the renderer's `build()` puts
     `look.upgrade()` in `ctx["realism"]` and the still check renders the camera with motion blur, focus and rim
     (`camera_picture`; the clay and wire panels stay plain). The verdict's `realism` row FAILs a new renderer without it.
     It costs time: EP.69's 13 key frames took 63 s instead of 37 s locally (place() runs three times a frame for the blur).
   - The same locally: `blender -b --factory-startup -P benchmarks/still_check.py -- --renderer <renderer> --out <dir>`, then
     `python3 -m benchmarks.still_sheet <dir>`.
   - Look at the artifact `still-check` before anything else: `still-sheet-NNNNN.png` is one key frame, `still-sheet.png` all
     of them one under another. The run's log also prints a quarter-size copy between SHEET_B64_START and SHEET_B64_END.
     - Frame 1 at 270x480 is phone size: say in one sentence what a stranger sees in half a second. If it is not the event,
       change the shot.
     - The subject sits clear of the caption band (white box). The header (orange) and the summary's warnings give how much of
       the subject, or of the part in a part shot, is under the band (two lines' worth). EP.65's frame 1: 22 % of the cars'
       height, the red car's roof.
     - In the wire views nothing passes through anything (red = the clip check's pairs).
     - In the FRONT, SIDE and TOP views every part sits on what holds it: no sliver of background between a part and its
       seat (magenta = the contact check's floating or unseated parts).
     - The part (yellow box) is not hidden.
   - Fix, push the request again, look again. Only a PASS sheet goes on to the preview.
   - Only some shots changed since the last silent review? Look at a reel of them first, then this check, then the full review
     (`docs/partial-reviews.md`; also `board_shards` and `stills_only` for this check). A reel approves nothing.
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

All gates PASS on the full CI render, 0 clipping, 0 floating parts (no_floating), you looked at stills from the final mp4, the kit is pushed, the owner has the
file, and your message says what nobody checked yet.
