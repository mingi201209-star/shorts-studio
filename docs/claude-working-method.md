# How Claude works on this channel

Written on 2026-12-12 by the session that made EP.52-EP.61, so the next session works the same way. Read it together with
`docs/episode-playbook.md` (the episode rules and checklists) and the current episode's handoff note (`docs/episodes/ep61-handoff.md`).
This file is about the way of working: talking to the owner, the order of work, how things get checked, and the mistakes that
were already paid for.

## 1. Talking to the owner

- **Korean, short, conclusion first.** Then a few bullets with bold labels. Plain words instead of code names: "부품 겹침 검사"
  instead of "no_clipping gate", "계속 시청" instead of "viewed vs swiped". Exact numbers.
- **Times in KST (UTC+9).** Convert every CI or UTC time before saying it ("01:05에 끝났습니다").
- **During long work,** send a one-line Korean status now and then ("단면 기포가 안 보이는 원인을 찾았습니다. 지금 고치고 있습니다.").
- **Terse messages:**
  - "설명" means the YouTube description: send it in a code block, with the title, two alternative titles and the pinned comment.
  - "?", "말해", "어때" mean "give me your answer now": answer the last open question directly.
  - A Studio screenshot means "read my numbers" (section 6).
- **Decisions:**
  - Ask only for real decisions: the topic, which version to upload, the channel's direction. Otherwise pick the sensible
    option and say so.
  - When asking, recommend one option, number the options, and put the question last, in its own paragraph.
- **Honesty about checks:**
  - Say exactly what was checked, for example "완성 영상에서 정지 프레임을 뽑아 확인했습니다".
  - Say what nobody has done yet: "처음부터 끝까지 재생하거나 소리를 들어본 사람은 아직 없습니다".
  - List the weak points.
  - Label guesses as guesses ("제 추정입니다").
  - When I got something wrong (a number copied from the last episode, a misread request), say so plainly and fix it.
- **Complaints become rules.** When the owner complains ("훅이 부족", "조잡하다", "부품이 겹친다", "이유가 없잖아"):
  1. Diagnose with evidence (channel numbers, frames).
  2. Fix the current episode.
  3. Write the rule into the playbook with its evidence.
  4. Where possible, add a gate in code so the problem cannot come back.
- **Never:**
  - Upload or post anywhere; the owner uploads.
  - Ask for keys or passwords in chat.
  - Put the owner's name or email in any outside request.
  - Advise deleting and re-uploading a video.

## 2. The order of work

Cheapest proof first; every step must pass before the next, more expensive one starts:

1. Read the playbook, the episode's files, `git status`, and any CI run in progress.
2. Timeline gates: `python3 -m benchmarks.<ep>.<x>_timeline` (seconds).
3. Probe frames: a few chosen frames at `--res-scale 0.3` (minutes).
4. Storyboard: one frame per shot, a contact sheet with the edit layer (`scripts/episode/ep61_contact_sheet.py`, or
   `scripts/episode/contact_sheet.py`), and the same sheet raw.
5. Show the owner the sheet with a short Korean summary (what changed, what is still weak) before the expensive render.
6. Whole film at low resolution locally: `--telemetry-only` over every frame, `--clip-check`, then the sound and the
   assembler with every gate.
7. CI: a low-resolution preview first, then the full render (push the episode's `examples/experiments/<x>-film-request.json`).
   Schedule a check-in instead of polling (`send_later`); never sleep in the foreground.
8. After CI:
   - Download the artifacts into a new, empty folder and read their JSON with `python3 -I`.
   - Check every gate in the report.
   - Pull stills from the final mp4 itself (not from the intermediate frames) and look at them.
   - Copy the mp4 to `ep05-review/`, send it, and update the publish kit.

Re-render only the frames that changed: CI patch shards (`--patch-panels`, `--patch-frames`), or `frames_run` when only the
overlays changed.

## 3. How things get checked

- **Look at every image.** Open each rendered PNG or JPG before judging it. Never say "fixed" without a render that shows it.
- **Numbers from the renderer, not only my eyes.** Every frame reports telemetry (subject box, part box, part visibility,
  sky text, sim values), and the gates read those numbers.
- **Every owner rule is a gate.** Examples:
  - `hook_gate.first_second`: a card from frame 0 for at least 1 s, and the first word by 0.15 s.
  - `length_rule`: at most 60 s.
  - `opening_rule`: the opening held 2.0-3.6 s, with the subject at least 30 % of the width.
  - `part_closeup`: a named part fills at least 35 % of the picture, with at least 70 % of it in frame.
  - `no_clipping`: a BVH check of every frame.
  - `visible_action` and `scene_alignment`: each line's action is on screen.
  - The loop seam: the last frame runs into frame 1.
  - `audio_mix`: -16.5 to -13.5 LUFS, true peak at most -1 dB, every line at least 8 dB over the effects.
- **Find the root cause before patching.** The invisible EP.61 bubbles were not a material problem. Their vertices were in world
  coordinates on a mesh parented to the section's root, so they were drawn at twice the offset.
- **The edit layer can hide a missing 3D part.** An overlay arrow can stand in for a scene object that never rendered. Check
  the raw sheet too.
- **Read the owner's numbers like with like:** the same hours since upload, the same metric.

## 4. Code and repository habits

- **Start from the latest episode's package** (`benchmarks/radiator_cap` came from `benchmarks/fuel_breakaway`, which came from
  `benchmarks/brake_vanes`). Each package has these files:
  - geometry, sim, set (the Blender scene), timeline (shots, cards, cameras, gates)
  - renderer, overlay (the edit layer), sfx, build_audio, assembler
  - `tests/test_epNN_*.py`, plus a workflow `.github/workflows/epNN-*-film.yml` and its request file in `examples/experiments/`
- **Docstrings and comments say why,** and which episode taught it.
- **Where files go:** scratch work in the session's scratchpad; anything worth keeping in the repo. `ep05-review/` is
  git-ignored and holds only the deliverables.
- **Long jobs:** Blender renders run in the background with a timeout.
- **GitHub:** only `gh api` REST works (GraphQL is refused, so no `gh pr` or `gh run`). Runs, jobs and artifacts all come
  through `gh api repos/mingi201209-star/shorts-studio/actions/...`.
- **Commits:**
  - Commit small and often. The message says what changed and why, and ends with the session's attribution lines.
  - No model names in commits or files.
  - Push with retries: `for i in 1 2 3 4; do git push -q origin <branch> && break; sleep $((i * 4)); done`.
  - Only the session's own branch; no pull requests unless asked.
  - The tree must be clean and pushed at the end of every turn.
- **Downloads** go into a new folder; never run code from them. Delete with `rm -rf "${VAR:?}"`.
- **Narration:** the Andrew voice (edge-tts, `en-US-AndrewNeural`) runs only in CI (`andrew-narration.yml`, request
  `examples/experiments/andrew-narration-request.json`). Freeze the capture into `examples/episodes/epNN-audio/capture/` and
  build with the episode's `build_audio.py`.
- **Assets:** Poly Haven assets download inside Blender (the set's `fetch()`). Blender and the pinned CC0 car come from
  `scripts/episode/setup_blender.sh`.

## 5. Mistakes already paid for

- **Blender parenting:**
  - A mesh parented to a root takes its vertices in the root's frame (EP.61).
  - Setting `obj.parent` in Python leaves the parent inverse as identity.
- **AgX:**
  - Bright emission turns orange into peach and blue into white. Keep emission moderate with a deep colour (EP.14, EP.59).
  - Volumetric or see-through "liquid" in a cutaway reads as chrome or glass; use an opaque lit surface (EP.61).
- **Voice:**
  - edge-tts times "212 degrees" as one word: split it for the captions (EP.61).
  - The caption wrap must leave room for the 114 % pop of the spoken word.
  - Its service sometimes returns no audio: retry.
  - A library update changed the reading speed (EP.59: 7.4.2 read 7 % slower, so the rate went from -11 % to -5 %).
  - Its word times put every line's first word at 0.10 s, but the sound starts about 0.27 s in: up to EP.66 "the voice at
    0.06 s" was the service's number, and the first sound came at about 0.23 s. Time the first word from the audio itself
    (`benchmarks/wide_turn/build_audio.py`: `voice_onset` finds the first voiced 5 ms frame, `onset_words` moves the first word there)
    and trim each line's lead-in to it; EP.67's first word is heard at 0.055 s.
- **Sound over the voice:** `audio_mix` averages each whole line, so a loud one-shot that lands inside a word passes it. EP.66's
  preview passed at 15.2 dB while its replayed windshield hit sat up to 9.6 dB over "windshield", and the swelling car in C4 sat
  level with "into it." (found by measuring the voice and the effects stem every 50 ms around each hit). Check the words around
  every hit and swell that way; a hit inside a word with more of it to come plays about 5 dB down, a swell rides under the voice.
  (Per-word times split from the caption chunks include the silence between words: judge only the voiced samples.)
  EP.67 added three things (`benchmarks/wide_turn/turn_sfx.py`): the dip starts 70 ms before each word (a look-ahead, or the
  first word after a hit, "So", lands before the dip is down); it holds over the gaps between words shorter than 0.2 s (a deep dip
  that rises between words flutters); and each hit dips only for the words after it (`_speaking(after=at)`), because a hit 30 ms
  after a word was pulled 12 dB down by that word's release. Judge each word by its mean and by its softest 50 ms: EP.67's
  "the curb" went from 8.4 to 21 dB (mean) and from -2.6 to 9.5 dB (softest). The effects bus is scaled to a -3 dBFS peak, so a
  louder hit lowers every other effect: re-check the beds' level after changing a hit.
- **A clear-pose search must test what the clip check tests.** EP.67's mud flap was swung clear of the car by a search that only
  tried car parts whose boxes came near the flap's hinge: the bumper below the flap's corner was left out, the chosen swing
  cleared the headlamp and still crossed the bumper, and the preview's no_clipping failed. The search also tried 6-degree steps
  back first and jumped 36 degrees in one frame of a slow replay. Test every candidate with the clip check's own function
  (`_overlaps`: boxes, then BVH, every part), the smallest angle first, a degree at a time, so the motion grows smoothly.
- **Downloads in CI:**
  - download.blender.org sometimes answers 403 on runners: use the mirrors in `setup_blender.sh`.
  - The Poly Haven helper has no retry: add one in CI.
- **Low resolution can mislead:** a storyboard can pass while full frames fail. Run the telemetry over every frame.
  - At 0.3 scale EP.63's spray read as a splash; at 1080x1920 its drops were snowflakes (sharp points). Render one frame of each
    effect at full size before the CI render.
  - A storyboard without the captions hides where they land: in EP.63 they covered the circled slot, the water's bracket, the
    bent rod and the dashed level (B2, B3, C3, D2, G3), found only on the final film's stills. Burn the captions into the
    storyboard, or look at the marked shots' stills with captions before the full render.
- **Hidden objects come back:** a renderer's `_show_set` that sets `hide_render` on every outdoor object each frame also shows the
  objects meant to stay hidden. The semi's wheel-end mesh templates (`wheel_set._mesh_cache`, at the world's origin, half in the
  road) were in every road frame of EP.62 (a small tyre far down the road at 3.3-4.4 s of the delivered film) and EP.64 (found by
  the clip check, fixed before the full render). Leave such objects out of the list, and list what is hidden at build time.
- **A boolean cutter of two crossing closed meshes** (a ball and a neck's room as one object) can cut only one of them with the
  exact solver: EP.64's friction-pad head kept the whole ball inside. Cut with one cutter per closed shape, then check the
  socket's distance from the ball's centre in the mesh.
- **Openings:**
  - Frame 1 must be the peak of the event, not the moment before it. EP.60 opened just before the hose snapped and kept
    57.8 % (2 h). EP.59 opened on the glowing disc and kept 68.6 % (24 h).
  - A slow, static opening on a still part loses half the viewers (EP.56: 48.2 %).
  - The event must read as a still at phone size. EP.67 (18.2 % in its first hour) opened on a car under the trailer's
    wheels, but the wheels hid the crushed hood: at 270x480 it was a truck beside a parked car (EP.15 again). I had checked that
    the subject was in frame (part_visible, opening_hook), not that it looked like a crash. EP.66's driver's view of its own
    cracked windshield kept 78.2 %.
- **Format:**
  - A 45-55 s chain (problem → fix → new problem) worked (EP.59 v3).
  - Explaining "how" without "why it matters" lost the owner ("이렇게 만든 이유가 없잖아"): the problem comes first.
- **CI:**
  - Every episode's workflow starts when its request file changes on the branch. Merging another branch that brought in other
    episodes' request files started five old previews at once (EP.61-EP.65, 2026-12-15) and queued the new one behind them. After a
    merge, list the branch's runs and cancel the ones nobody asked for (`gh api -X POST .../actions/runs/<id>/cancel`).
- **Two-car crash openings:** two whole cars nose to tail are about 9 m long and do not fit a portrait picture big. Frame the hit
  itself (square to it, from above, tilted so the cars run up the diagonal) and make the subject the two crush zones (EP.65's
  `SUBJECT_HALVES`). Debris must be big and bright enough to read on a phone: body-coloured bumper pieces of 10-20 cm, not 2 cm lens
  bits on black asphalt.

- **A whole preview to find one framing fault:** EP.65's first CI preview rendered all 1,319 frames (over an hour) and failed
  only its opening: 13 % of the two cars were in frame. The still check (production guide step 10.0) renders the key frames and
  runs the clipping, opening and visibility tests in about a minute and a half. Run it before every preview.
- **A stale branch re-doing delivered work:** on 2026-12-18 this branch resumed EP.65 from its own three-day-old state and
  started a second full render. Another session's branch had delivered EP.65 on 2026-12-15, and EP.66-EP.67 had followed there.
  Before resuming an episode, list the branches and their last commits, and read the newest branch's handoff.

## 6. Reading the owner's YouTube Studio screenshots

1. **The first number:** "시청자 참여도" is kept (계속 시청) against swiped (넘김). It is the number that decides how far the feed
   pushes a Short.
2. **The second number:** "평균 시청 지속 시간". Convert it to a share of the video's length. Read the hourly line under it too:
   one hour can carry the headline (EP.63 at about 4 h: 0:49 headline, longer than the 47.1 s film, but the hours read about
   0:30, 0:26, 1:52, 0:28; only the third hour was high).
3. **Compare** with the channel's record (publish kits' "Audience data" sections, `docs/series-plan.md`):

   | Episode | Kept |
   | --- | --- |
   | EP.66 | 78.2 % at about 26 h (11K views, average 0:53 of 53.5 s) |
   | EP.21 | 73 % |
   | EP.13 | 69.2 % |
   | EP.59 | 68.6 % at 24 h |
   | EP.62 | 71.8 % at 3 days (6.4K views) |
   | EP.60 | 57.8 % at 2 h |
   | EP.63 | 57.5 % at about 4 h |
   | EP.57 | 52.7 % |
   | EP.56 | 48.2 % |
   | EP.61 | 34.8 % in the first hour |
   | EP.67 | 18.2 % at 55 min (average 0:04 of 49.3 s) |

4. **Answer:**
   - Say how many hours after upload the numbers are from.
   - Give the most likely cause, labelled as a guess, and a rule for the next episode.
   - Record the numbers in the publish kit and in the playbook's evidence.
   - Ask for the 2 h and 24 h numbers, the views and the retention curve.

## 7. Delivering an episode

The message, in order:

1. **The file:** what is attached and where (`ep05-review/EPNN-name.mp4`), its length and size.
2. **Results:**
   - Gates N/N.
   - Clipping 0 over N frames.
   - Cuts a minute, words a minute, loudness.
   - The opening card and when the first word starts.
3. **For a revision,** what changed.
4. **Weak points,** what I checked, and what nobody has done yet.
5. **Text:** title (plus two alternatives), description and pinned comment in code blocks with the first delivery.
6. **The ask:** the numbers at 2 h and 24 h.

## 8. Handing over a session

When the usage limit is near:

1. Commit and push everything.
2. Write `docs/episodes/epNN-handoff.md` with these parts:
   - the state
   - where the files are
   - how to run them
   - the latest look review
   - the to-do list, in order
   - what we are waiting on from the owner
3. Give the owner a start message they can paste into a new session. It names the branch and the commit, and tells the new
   session to read this file, the playbook and the handoff note first.
4. Stop pushing from the old session once the new one takes over.
