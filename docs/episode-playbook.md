# Episode playbook and scene checklist

Follow this top to bottom for every new Short. It holds the rules from the channel data and the competitor research
(docs/series-plan.md, docs/competitor-analysis-2026-11-21.md) and every mistake found by eye so far, so the work can be done without
re-deriving them. Reference implementation: EP.14 (benchmarks/tempered_glass/: glass_motion, glass_timeline, render_glass_3d,
glass_sfx, assemble_glass_film; .github/workflows/ep14-film.yml; tests/test_ep14_glass.py). Copy it and change the content, not the
structure.

## 1. Pick the topic (before any code)
- [ ] **Topic rule (owner, 2026-12-18, replaces the car-topics rule below): every Short is about a curious part inside a car**
      ("자동차 속 신기한 부품"): one real part of a car or truck (a valve, a spring, a sensor, a hidden mechanism) that most
      people own or ride with but cannot explain, its failure or most dramatic moment in frame 1, the part itself named in the
      title ("Why [cars/trucks] have [part] 🤔") and shown big in its own cut-open reveal. Road hardware (guardrails, nets,
      barriers), road behaviour (wide turns) and crashes without a part at their centre are out, even if they did well before.
      EP.68 (the truck's spring brake chamber) already fits.
- [ ] Car topics only (owner, 2026-12-10, after candidates about fire sprinklers and earthquake-proof buildings): a car or truck, its
      parts, or what happens to a car on the road (a car hitting road hardware counts). An everyday mystery: something people see
      but cannot explain (glass cubes on the road, the yellow head on a guardrail end). Not a safety lecture.
- [ ] Overlap check: the main event and the main mechanism are not an earlier upload's. Done: breakaway road signs, rumble strips, speed
      bump, crumple zone, seatbelt load limiter, ABS, ESC, airbag, hydroplaning, following distance, headrest, guardrail end terminal,
      tempered glass; also made: jersey barrier, sand barrels, road paint, runaway ramp, train wheels. (EP.11 crash speed was shelved
      because it repeated EP.04.) Since then: cable barrier, tire blowout, road zipper, wedge barrier, spike strip, can-opener bridge,
      rockfall net, runway arrestor, manhole covers, musical road, moveable bridges, roller barrier, parking tower, blade lifter,
      snow-melting road, truck-mounted attenuator, ship-impact dolphins, arrester net, carrier wire, buffer stop, elevator, coaster
      brakes, tuned mass damper, bird strike, lightning, space junk, heat shield, launch deluge, SAFER barrier, truck underride, side
      pole crash, security bollard, rollover, moose collision, one-corner crash test, elk test, ignition switch, door handles, Cybertruck pedal,
      windshield frit dots, tire vent hairs, vented brake discs, fuel hose breakaway, radiator cap, loose wheel nut indicators.
- [ ] Interesting to most viewers (owner, 2026-12-12, after EP.62's orange arrows on truck wheel nuts: "다음 영상은 좀더 흥미로운
      주제로"): something most people have met themselves (a sound every driver hears, a line on every road, a part on every car)
      behind an event most have never seen. Offer the owner numbered candidates with one recommended (the topic is the owner's
      decision).
- [ ] The numbers so far (Studio, 2026-12-17): views follow the share kept almost step for step. EP.66 truck mud flaps 78.2 %
      → 11K at 26 h and still climbing, watched 99 % on average (the channel's best kept share; frame 1 the windshield just cracked by a stone off the
      trailer's tyres, seen from the driver's seat); EP.62 orange wheel-nut arrows
      71.8 % → 6.4K; EP.59 hollow brake discs 68.6 % → 3.8K; EP.60 fuel hose breakaway 63.7 % → 2.1K; EP.64 trailer flip 61.4 %,
      EP.63 hydrolock 60.2 % → 1.3K each; EP.61 radiator cap 49.0 % → 1.1K; EP.67 truck wide turns 18.2 % in its first
      55 min (the lowest first hour: its frame 1 did not read as a crash, see the next rule). The three best were all "Why [a thing you have seen]
      [does this odd thing]": an odd detail people have noticed on real cars and roads (arrows on truck wheels, holes in a brake
      disc, a joint in a pump hose), opened on that detail's failure at its peak. A crash on its own (EP.64), a hazard
      warning (EP.61) or a cause you cannot see (EP.63) kept about 60 % or less. Pick the noticed detail first, then its failure
      for frame 1, and title it "Why ...". (EP.56 frit dots and EP.57 tyre hairs were noticed details too, but opened on parts
      at rest: 48-53 %.)
- [ ] The first frame can be an outdoor event on a whole car or road hardware, already happening, filling the frame, and it reads as
      violent as a still at phone size: debris or parts in the air, a big deformation, side or high 3/4 view, never head-on (EP.15
      13.7 %: the caught car looked parked; EP.67 18.2 % in its first hour: the trailer's wheels hid the crushed hood, a blank
      trailer side filled the top, nothing was in the air, and it read as a truck beside a parked car). The damage itself must be
      in sight, not behind the thing that did it. Never a cabin or a
      person (EP.05 23.4 %, EP.12 21.2 % viewed; outdoor events 48-70 %). Looking out through the viewer's own windshield at the
      event is not a cabin shot: EP.66 (78.2 %, the best) opened on the driver's view of the windshield just cracked by a stone
      off the truck ahead. When the event can happen to the viewer's car, open from that driver's seat.
- [ ] Before any render past the storyboard, look at frame 1 alone at 270x480 beside EP.66's frame 1 and say in one sentence
      what a stranger sees in half a second. If the answer is not the event ("a truck parked by a car"), change the shot. Show the failure itself, not its cause (a guess from
      EP.63, 57.5 % at about 4 h against EP.62's 64.4 %: the car ploughing into flood water showed the cause, the damage was
      inside the engine).

## 2. Script (one thread)
- [ ] **Quality first** (owner, 2026-12-20, “영상 개수가 적어도 퀄리티 좋은 영상을 올리는 거야”). Allow extra
      render and review time for scene detail, 3D polish and motion that reads on the spoken word. Make fewer films if needed.
- [ ] **Say-Show Sync** (owner, 2026-12-20, after EP.71, from EP.72). Give every sentence, action word and card a
      claim naming the object, action and cue. Judge the motion drawn after tracking. It must read with sound, captions
      and cards off. See [the say_show contract](say-show-sync.md).
- [ ] Line 1 is the question. Every next line is the next step of one cause-and-effect chain. End on the answer, with a "that's why"
      twist if there is one, and loop back to the first frame.
- [ ] About 150-170 words, 8 lines; target 45-55 s at 170-200 words a minute. Never over 60 s: call
      `hook_gate.length_rule(seconds)` in the episode's pace gate. Tell it as one chain: the problem, the fix, the new problem the fix
      brings, its fix (owner, 2026-12-11: "길게 가는거 어때?" -> 50 s Shorts in EP.59's format). History: 30-36 s on 2026-12-10 after
      EP.56-EP.57 (50-51 s, a part at rest in frame 1, 48-53 % of the feed kept); then EP.59 v3 (53.8 s chain, frame 1 the glowing
      disc) kept 68.6 % of the feed and 76 % of its length at 24 h, and EP.60 (32 s, frame 1 before the event) 57.8 % at 2 h. The
      swipe is decided by frame 1, not by the length. EP.62 (48.5 s chain, frame 1 the wheels leaving a trailer at 60 mph, a
      number card from frame 0) kept 64.4 % at about 15 h, average view 0:28 (58 % of its length). EP.63 (47.1 s chain, frame 1
      the car ploughing into the flood, "1/4 CUP" from frame 0, the voice at 0.06 s) kept 57.5 % at about 4 h; its average view
      read 0:49, but only one hour was high (about 1:52); the others 0:26-0:30. Next (owner, 2026-12-13: "이번엔 영상
      지속시간을 길게 끌어봐"): proposed about 58 s inside the 60 s cap, a five-step chain, a rewind right after frame 1, the
      reveal before 0:28.
- [ ] **From EP.71: the domino chain and a late payoff** (owner, 2026-12-19, from a reference video: "병아리 상자에 모서리가 있으면 안 되는 진짜 이유", 2:46, about 260k views: a 0-7 s hook, a nine-step chain where each fix brings the next failure, the title's promise paid off at 2:15, every step stamped with one line, "이게 ○○이에요").
      - Hook (0-7 s): frame 1 is still the event's peak and line 1 the stakes; what the title promises is shown, not explained.
      - Chain: a simple problem -> its fix -> the new failure or danger that fix brings -> its fix -> ... at least four links in a
        Short (problem, fix, new problem, fix), each link its own shot and its own line.
      - Payoff late: the title's key reason or part (the answer the title teases) is not said in the first 10 s and first lands in
        the last 30 % of the narration, after the chain has built up to it; the earlier lines lead to it, they do not give it away.
        This replaces the older "reveal before 0:28" plan. The reveal sting goes on the payoff line.
      - Gate: `hook_gate.script_rule(lines, payoff=[the title's key words], parts=[every part the film explains], starts,
        seconds)` in the episode's pace gate (with tests): FAIL when the payoff comes before 70 % or is never said.
- [ ] **One line stamps each part's name** (same reference, from EP.71): every part or device the film explains gets a short sentence
      of its own the moment it is shown: "That's the safety catch." / "This is the pawl." / "It's called the striker." (at most 8
      words; the part on screen and in the caption as it is said). Name it once, then keep the same name in every later line. Gate:
      `script_rule`'s `parts` (FAIL for a part without its stamp line).
- [ ] **Domino format, longer Shorts (optional, the owner's go-ahead per episode):** when one fix truly brings the next danger
      through five or more links (a safety system built in layers), the Short may run 1-2 min: `hook_gate.length_rule(seconds,
      extended=True)` (at most 120 s). Same rules as the 45-55 s Short: the peak in frame 1, a cut at least every 3.3 s, one stamp
      line a part, the payoff in the last 30 %; a recap shot of the whole chain just before the payoff helps the viewer hold it. The
      default stays 45-55 s.
- [ ] Every number comes from the model or from common reference values; write the claims check in the publish kit.
- [ ] Avoid a comma right after a line's first word ("And close, a..." merged into one word and failed the timing check, EP.12).
- [ ] Show exactly what each line says (owner rule 2026-11-25, after EP.29: "almost as long as a football field" was shown as the
      rig in the valley, with no football field). For every line, write the shot that makes the sentence literally visible, part by
      part: a comparison names its object, so the object is on screen next to the subject (a football field under the blade); a number
      of degrees is drawn as the angle being swept; "built into the street" shows the nozzles in the street, not a town from 40 m up;
      "in the 1960s" looks like the past. A line with two halves gets a cut at the word where the picture must change. Captions are the
      only text, so numbers come from the shot itself (the angle, the length against the field) and the caption.

## 3. Narration (first: its timing sets every cut)
```
SPEECH_RATE=+3% SPEECH_REQUEST_GAP=4 PYTHONPATH=$PWD python3 scripts/episode/tts_proxy_run.py benchmarks/road_safety/curious_mechanics_speech.py --plan examples/experiments/<ep>-speech-plan.json --target-seconds 60 --out <scratch>/speech
PYTHONPATH=$PWD python3 -m benchmarks.crumple_zone.level_beats --folder <scratch>/speech/<id>
PYTHONPATH=$PWD python3 -c "from pathlib import Path; from benchmarks.road_safety import curious_mechanics_audio as ca; ca.build(Path('<scratch>/speech/<id>'), Path('<scratch>/audio'), 60, trim=True, gap_s=0.06)"
```
- [ ] If one line keeps failing with NoAudioReceived, reword that line (EP.13 line 8); retrying does not help.
- [ ] Every beat has word timings that match its words (the capture prints `fit True`; a mismatch fails the build).
- [ ] EXCESSIVE_TOTAL_SILENCE: lower gap_s (0.25 -> 0.06).
- [ ] Copy audio-validation.json, film.ass, narration.wav into examples/episodes/<ep>-audio/ (frozen).

## 4. Model and timeline
- [ ] From EP.72 use the [QUALITY tier](realism-upgrades.md) on the first still. Check bevels, contact shadows,
      material wear, sharp markers and the active sample budget at full detail. Keep the hero in focus throughout the action.
- [ ] Model module with a `<x>_physics()` gate that checks every number the narration says, plus tests.
- [ ] Timeline: one row per shot, start at the line's cue (or a word's cue for a mid-line cut), knots map film time to simulated time
      per shot (slow motion where the event is fast).
- [ ] `pace()` gate passes: the opening shot is HELD through the first line (2-3.6 s; benchmarks/hook_gate.py), at least 18 cuts a
      minute, 160-200 wpm, at most 60 s. (The old "first cut by 1.5 s" cut away from the money shot: EP.14-EP.19, 2026-11-22.)
- [ ] The first second (owner's Studio 2026-12-09, EP.56: 51.8 % swiped away though viewers who stayed watched 88 %): a keyword or
      question card on screen from frame 0 through 1.0 s; the narrator's first word by 0.15 s (no scene-sound lead-in; effects play
      under the voice); line 1 states the stakes or the surprise, not only a question. Gate: `hook_gate.first_second(cards,
      first_word_s)` in the assembly. The held, readable opening shot (rules 1-2) stays.
- [ ] Opening framing: the whole car (or machine) in the middle of the event, hero 3/4 or mid-wide, readable at phone size; never an
      extreme close-up or an abstract top-down view as frame 1. The renderer reports "subject_box"; the assembly's opening_hook gate
      checks the first second.
- [ ] An everyday part (EP.56-59) opens in its most dramatic state from the story, not at rest (owner's Studio 2026-12-10: EP.57,
      hairs on a tread at rest, 52.7 % stayed; EP.21, the boulder already deep in the net, 73 %). EP.59 v2 opens on the disc glowing
      after hard stops, hot air leaving its edge, and v3 kept that opening: 65.0 % stayed at 3 h and 69.0 % at 13.5 h (EP.57 52.7 %). Required
      from now on. Frame 1 is the peak, not its set-up: EP.60 opened on the car pulling away with the hose still whole (the
      snap at 2.3 s) and 57.8 % stayed at 2 h; judge frame 1 as a still at phone size (EP.15). No generic gate can judge "most dramatic", so the episode's visible_action rule checks that frame 1 shows that state (as
      EP.59's rule for A1 checks the disc's heat).
- [ ] The last shot runs into the first frame's moment from the first frame's camera (loop), with no read-outs at the seam.
- [ ] The look (owner, 2026-12-19: from EP.70, from the first still check on): the renderer's `build()` calls
      `benchmarks.realism.look.upgrade()` (bevels, wear, background separation, rim, AgX grade) and its `main()` renders each frame
      with `look.render_frame()` (motion blur, focus on the hero, drift). Studs, bolts, nuts, pins and rivets stay sharp by name;
      give `no_blur(ctx, st)` for any other part that must not smear, and `hero(ctx, st)` for the part to focus on. Gate: the
      still check's `realism` (FAIL for a renderer outside params.LEGACY_DIRS without it) and tests/test_realism_upgrades.py.
      How: docs/realism-upgrades.md.
- [ ] Parts seated, nothing floating (owner, 2026-12-19: "클로드가 가끔 부품을 떨어지게 붙여놔"; every episode from EP.71): each
      part is placed so it really touches the contact face of its parent, its support or the part next to it (positions computed
      from the other part's surface, not by eye). Only a moving clearance the mechanism needs is allowed (a hinge's play, a pawl
      swinging clear), declared in the renderer's `JOINTS` with its size and reason; never declare one to hide a gap. Gate:
      `benchmarks/part_contact.py`: the renderer's `contact_check(ctx, st)` (seats in `JOINTS`, `ANCHORS`, `free` parts in mid-air),
      `info["gaps"]` in every frame's record, `no_floating(frames)` in the assembly and the still check's `no_floating` row (FAIL for
      a renderer after EP.70 without it; tests/test_part_contact.py). How: docs/episode-production-guide.md step 6.7.

## 5. Storyboard review (where the quality comes from)
- [ ] Review before, on and after each word on a silent sheet with captions and cards off. Can a viewer point to
      the action and tell which side changed? Check the `say_show` prediction and measured still gate.
- [ ] Codex persistent `/goal` (∞) polishing loop. Render stills, run gates, inspect, correct the model, materials,
      timing or camera, then render and review again. Keep going until all gates pass and Claude approves the silent sheet.
- [ ] Use the installed skills for each pass (`cinetic-studio` for pace, the Blender skills for model, material, light and
      camera): docs/episode-production-guide.md step 7.10.
Set up Blender if the container is fresh: `scripts/episode/setup_blender.sh`. Render one frame per shot (two for long shots) and look:
```
/opt/bl/blender-5.0.1-linux-x64/blender -b -t 4 -P benchmarks/<ep>/render_<x>_3d.py -- --source /opt/bl/car.blend --list 0,30,90,... --res-scale 0.3 --samples 8 --out <dir>
python3 scripts/episode/contact_sheet.py frames <dir> 0,30,90,... <dir>/sheet.png
```
Check every frame against this list (each item is a mistake that happened):
- [ ] Read each line next to its shot: could a viewer with the sound off point at what the sentence is about? If not, change the shot
      (owner rule 2026-11-25; see section 2).
- [ ] The key subject is big: at least a third of the frame width in close shots (EP.14 burst and ball were too small at first).
- [ ] Part close-ups (owner rule 2026-12-05: "when explaining an important part, zoom in on it"): every line that names or explains a
      part (a brake, the stability computer, a spring, a pin) gets a shot that cuts or pushes in until that part fills at least 35 %
      of the picture's width or height, mostly in frame (EP.52 F2-brake is the model; its E3-computer shot was too wide). Record the
      part's projected box per frame as `part_box` and run `hook_gate.part_closeup` in the assembly gates.
- [ ] Nothing in front of it: mirrors, posts, pillars, nozzle rows (EP.14 mirror over the burst; EP.13 post over the rail end; EP.14
      furnace pipes).
- [ ] A moving subject stays in frame for the whole shot: follow it ("head"/"car"/"lag" cameras) (EP.12 driver slid out).
- [ ] The camera is not inside anything that moves through its position (EP.13 coil vs camera; EP.15 shot H went black as the car
      drove into a world-fixed camera: tests/test_ep15_cable.py checks every frame).
- [ ] No straight-down camera: the roll is unstable; use a high oblique (EP.13 aerial).
- [ ] No lamp panels in shot: every area light has `visible_camera = False` (EP.12 black box at the roof edge).
- [ ] Glow is not washed out: under AgX keep emission low (3-6) with a deep colour (EP.14 furnace turned white).
- [ ] CC0 sedan limits (roof 1.26 m, lower body 0.34-0.84 m): the generic cabin set's headrests, dashboard top and floor poke
      through it (EP.14 v2); the cab is solid behind its glass and the body is a solid block below the windows; the generic cabin set's door
      panels and roof liner stick out of this car. Prefer outside shots; if the camera must see through a window, cut an opening
      (EP.14 `cut_window`) and check what is behind it (EP.14 "wall" was the road).
- [ ] X-ray shots: nothing solid hides the subject; the key part glows orange (EP.13 spear).
- [ ] Particles and pieces do not pass through the car or the ground (model gate, EP.14 ledge).
- [ ] No part hangs in the air or stands off its seat: look along each joint at full size for a sliver of background between a part
      and what holds it (owner, 2026-12-19); the contact check (section 4) measures it, the eye confirms it.
- [ ] No text anywhere but the captions (owner decision 2026-11-21).
- [ ] House style: golden-hour sun, red car (ghost tint), depth of field, AgX Punchy, white balance 7600.

## 6. Sound
- [ ] Every effect is placed from the model at the film moment it happens (impacts, landings, cracks), plus cut whooshes, wind and a
      low pulse; ducked under the voice.
- [ ] Mix -15 LUFS (+-1.5), true peak at most -1 dBFS, every line at least 8 dB above the effects (audio_mix gate).
- [ ] Draw a spectrogram once: regular stripes mean aliasing (EP.13: the wobble was on the phase instead of the frequency).
- [ ] Nobody has listened yet: always say so when sending.

## 7. Whole film locally, then CI
- [ ] From EP.72 rerun `say_show` on measured poses in assembly. Review the silent, caption-free and card-free
      storyboard against those poses again. Reopen any shot whose movement is unclear at phone size.
```
scripts/episode/lowres_render.sh benchmarks/<ep>/render_<x>_3d.py <frames> <dir>
PYTHONPATH=$PWD python3 benchmarks/<ep>/assemble_<x>_film.py --panels <dir> --frames-dir <dir>/composed --out <dir>/final
python3 scripts/episode/contact_sheet.py video <dir>/final/<x>-film-1080x1920.mp4 <dir>/sheet.jpg
```
- [ ] Every gate PASS (physics, pace, alignment, telemetry, visible action, no text, no clipping, no floating (EP.71 on), loop, smoothness,
      black opening, captions, audio).
      Frozen frames: keep the camera moving (half-linear ease) where the subject stops (EP.10/EP.12 loop run-ins).
- [ ] Look at the 1 fps sheet: the story reads without sound, the first frame is the event.
- [ ] Before the first CI preview, the still check passed and its sheet was looked at (owner, 2026-12-18;
      `.github/workflows/still-check.yml`, production guide step 10.0).
      - Frame 1 at 270x480 reads as the event.
      - Each contact frame's wire views show nothing through anything.
      - The subject is clear of the caption band and the part is in view.
- [ ] Commit, then write examples/experiments/<x>-film-request.json and push it (that starts the CI render). Schedule a check in ~40 min.
- [ ] CI done: download the final artifact, look at the 1 fps sheet and the first frame at full size, copy the mp4 to ep05-review/,
      record the preview in the episode plan, send it with the title and description.
- [ ] Only overlays changed? Re-assemble with `"frames_run": "<run id>"` in the request instead of re-rendering.

## 8. Publish kit and after the upload
- [ ] Title: a few words, exactly one emoji. Description short; it barely matters. Pinned comment asks what to explain next.
- [ ] Read the numbers at 48 h and 7 days, not in the first hour; record them in the episode plan and in the series table.

## 9. Retention plan (owner, 2026-11-26: "make people like the videos, keep watching, and look forward to the next one")
Applied from EP.32 on, on top of sections 1-8:
- [ ] Topic shape of the two hits (EP.21 rockfall net, EP.13 guardrail end): a big piece of road hardware catching something huge
      by giving way (peeling, stretching, crushing), shown mid-catch in frame 1, one counter-intuitive idea, big plain numbers.
- [ ] One signature reveal shot per Short: the device opened up to show its hidden mechanism (cut-away, x-ray, parts sliding apart),
      flagged `reveal` in the timeline. Its sound is always the channel sting (benchmarks/signature_sting.py, placed RISE_S before
      the cut, replacing that cut's whoosh), so viewers learn the beat. Look at the reveal at full size: it must read at phone size
      (EP.32: honeycomb seen side-on looked like white boxes; straight into the cells with bright rims and dark wells reads at once).
- [ ] With-vs-without or a familiar comparison where the line makes one (show it literally: section 2).
- [ ] End punch: the last line is the most surprising fact or number (it plays as the loop runs into frame 1).
- [ ] Next-episode teaser in the pinned comment ("Next: ..."); from EP.32 v2 also at the end of the film (section 10). Long videos
      tease the next long video in the outro and point the end screen at it.
- [ ] Publish kit: Related video = the long video on the same theme; keep upload days steady (e.g. Shorts Mon/Wed/Fri, US evening).

## 10. Subscriber plan (owner, 2026-11-26: "views are quite high but almost nobody subscribes")
Diagnosis: one-off "wow" Shorts answer their question completely and end, so a viewer has no reason to come back. On top of
section 9, from EP.32 v2 on:
- [ ] Runs, not one-offs: three or so Shorts on one theme, numbered parts ("Built to Get Hit": EP.32 truck, EP.33 ship dolphins,
      EP.34 runaway-truck net), each a complete Short on its own.
- [ ] Series tail: after the last frame, about 3.5 s of the next part's opening shot (its clean rendered frames, no captions) with
      its effects ducked under one line in the narration voice, "Subscribe for part N: <the next question>.", captioned like the
      film. Built by benchmarks/series_tail.py from the two CI renders; the line is frozen next to the film's audio (epNN-audio/tail).
      The loop is given up for it (owner accepted). The end punch stays the last narrated line, before the tail.
- [ ] So the next part is rendered before the current one is uploaded; the pinned comment says "Part N is next: ...".
- [ ] The tail comes with the first build (owner, 2026-11-28: "처음 만들 때부터 예고를 붙여", attach the teaser from the very first
      build). The first delivered file already ends with the next part's teaser, never a later v2. So the next part's opening
      shot (its frame-1 money shot and its first line) is designed, recorded and rendered at final quality before or while the
      current film is made, and then frozen: the next film keeps it unchanged. If that opening ever has to change before the
      current film is uploaded, the current film's tail is rebuilt.
- [ ] Publish kit: "Part N of <run>" in the description, a playlist per run, upload the parts in order on the steady days.

## 11. Channel identity (owner, 2026-11-27: "without our own character the channel gets buried")
Proposed together, from EP.35 on (EP.32-EP.34 stay as rendered):
- [ ] One promise: hidden machines built to take the hit (the "Built to Get Hit" idea as the channel's subject, the shape of the best
      Shorts). Channel description line: "Hidden machines built to take the hit, every crash simulated with real numbers."
- [ ] One look for the reveal: the scene turns blueprint blue and the hidden mechanism glows safety orange, with the channel's sting.
- [ ] One character: an original crash-test dummy (yellow and black targets, working name "Bumper") takes the hit in every film and
      is shown fine at the end; also the channel's profile picture.
- [ ] One caption look: a heavy font with the key number in safety yellow (captions remain the only words on screen).
- [x] One voice: a designed voice of the channel's own (owner chose it over a common or accented TTS voice, 2026-11-27):
      ElevenLabs voice design, benchmarks/voice/eleven.py (design -> create -> capture with measured word timings). The key is a
      network secret on the shorts-studio cloud environment (host api.elevenlabs.io, header xi-api-key); the voice id is kept in
      examples/voice/channel-voice.json. Owner's pick 2026-11-27: candidate 2B, "Crash-test dummy" (cheerful, curious, a faint
      synthetic sheen), saved as "Curious Mechanics - Bumper": the narrator is the dummy character. Tested through capture,
      level_beats and the caption build: word timings measured per word.


Owner, 2026-11-28: "이전편은 고치지 말고 한번 만들 때 예고까지 한번에 넣어". An episode is delivered once, teaser included, and
is not reopened afterwards. A later change to the next episode never sends an earlier one back for a rebuild. So the next
episode's opening is built and frozen before the current episode is finished, and that frozen opening is what the teaser shows.

## 12. Long-form (owner, 2026-12-02: "analyse other channels' long-form; the engine is built for Shorts")
From docs/longform/competitor-analysis-2026-12-02.md (187 long videos from the leading explainer channels and our topic). Shorts rules
above stay as they are; long-form differs where the analysis says so:
- Length 9-15 minutes (the 3D explainer hits: Primal Space 9, Kurzgesagt 11, Mustard 14, Jared Owen 15); never under 8 (mid-rolls).
- Real footage where it exists, our animation for what no camera can show: benchmarks/longform/archive.py (assets pinned by hash and
  fetched, crops that keep slates, timestamps and insignia out; "Footage: NASA" / "Photo: NASA" credit on the picture and in the
  description). NASA, ESA, NOAA and other public-domain agency media only; nothing under copyright.
- Words on the picture are allowed in long-form, only through benchmarks/longform/graphics.py: chapter cards, labels on parts, live
  readouts, counts and comparisons, credits. One look (Inter Display Black, white on dark panels, one orange accent). Narration
  captions stay in the .srt.
- A score under the whole film (benchmarks/longform/score.py): chords per chapter, a pulse in the tense chapters, risers into the
  reveals, silence before the twist; the real footage keeps its own sound under the narration.
- Structure: open on the strongest real image with the stakes in the first 30 s; the title promise paid off at the end; a re-hook at
  every chapter end (a question, a "or so everyone thought"); the twist near the middle-to-two-thirds; chapters in the description.
- Every line still shows what it says; real footage counts when it shows exactly that.
- Thumbnail: one hero object and 2-4 words or one number.
