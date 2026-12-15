# EP.63 publish kit: why a quarter cup of water can kill an engine (hydrolock)

**Upload this one: `ep05-review/EP63-hydrolock.mp4`** (local, not in git: 1080x1920, 24 fps, 47.125 s, 222.1 MB, sha256
ba439849bbcff3bdfd42144b9301a4d0...; CI run 49034805825, the assembly of run 48978013193's frames). Thumbnail
`EP63-thumb-1080x1920.png` (below).

Rules this episode follows (owner, 2026-12-12: "다음 영상은 좀더 흥미로운 주제로 만들어", topic 3 picked; then the production guide,
followed step by step): a chain Short (problem → fix → new problem → its fix), 45-55 s, never over 60 s; car topics only; frame 1 is
the event's peak (the car ploughing into the flood, the water thrown white over its nose); the last shot loops into frame 1; edited
like a person would (a slow-motion opening, replays of the run, hand-drawn circles and arrows, brackets, a spin arrow, a traced
snorkel, whip and zoom cuts, the rod bending on the reveal with a flash and the sting); no parts passing through each other (a clip
check on every frame).

- 8 lines, 47.1 s, 191 wpm; 24 shots, 30.6 cuts/min.
- The chain: less than a quarter cup of water kills an engine in a split second (problem) → engines breathe through an opening low
  behind the bumper, and water there is gulped instead of air → the piston squeezes air ten times smaller, but water won't squeeze;
  the crank keeps turning and the rod buckles like a straw → a snorkel puts the engine's breath at roof height (fix) → but this water
  was only knee-deep: speed was the killer, the bow wave over the hood (new problem) → cross at a walking pace: the car pushes a
  gentle wave ahead and the water dips over the engine (fix) → go in too fast and a car makes its own flood (loops into frame 1).
- Sets: a two-lane highway in a flooded dip at golden hour (the car at 35 mph, then wading at a walk, then parked with and without
  a snorkel); a cut-open engine in a dark studio (port, valves, piston, rod, crank; the air as dots, the water as a brown layer);
  a striped straw under a steel press.

## Title

**How 1/4 Cup of Water Kills an Engine 💧**

Alternatives:
- Why Off-Roaders Wear Snorkels 🚙
- The Real Reason Cars Die in Floods 🌊

## Description

```
Less than a quarter cup of water can kill an engine in a split second.

Engines breathe through an opening up front, often low behind the bumper. If water reaches it, the engine gulps water instead of air. Every cycle the piston squeezes air into a space about ten times smaller, but water won't squeeze, and the crank is still turning. Something has to give: the connecting rod bends, like a straw pushed from both ends. Mechanics call it hydrolock.

That's why off-roaders fit a snorkel: a pipe up the windshield pillar, so the engine breathes at roof height. But speed is the real killer. Hit water fast and the bow wave goes over the hood. Off-roaders cross at a walking pace: the car pushes a gentle wave ahead, and right behind it, over the engine, the water dips.

The 3D scenes are a simple model of a small sedan and a cut-open engine (not any maker's parts). Never drive into flood water you can't see the bottom of.

#shorts #cars #carfacts #engineering #howitworks #offroad
```

## Pinned comment

Ever seen a car stall in a flood? 🌊 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep63-facts/README.md` (Wikipedia, Honda's press kits, Ford's owner's guide, Land Rover, ARB, Volvo, The AA,
Car Throttle, Parkers, Auto Express, Land Rover Monthly, UNDA): every number and claim with the source text it rests on. Those
quotes are the web search's extracts of each page (this session could not download the pages), so check the page before quoting one
elsewhere.

| Claim in the narration | Source (facts row) |
|---|---|
| less than a quarter cup of water kills an engine | hydrolock needs more liquid than the space over the piston at the top: 50.9 mL for a 2.0-liter Civic (499 cc a cylinder, 10.8:1); a quarter cup is 59.1 mL (1) |
| in a split second | one compression stroke, half a crank turn: 15 ms at 2,000 rpm (2) |
| engines breathe through an opening up front, often low behind the bumper | The AA; Car Throttle; Ford's owner's guide (3) |
| when water reaches it, the engine gulps water instead of air | Wikipedia, Hydrolock; Ford; Land Rover (4) |
| the piston squeezes air into a space ten times smaller | compression ratio 10.8:1, Honda (5) |
| but water won't squeeze at all | Wikipedia, Hydrolock; water's compressibility (6) |
| the crank keeps spinning, the rod gives: it buckles like a straw | Car Throttle; Wikipedia, Hydrolock; buckling (7) |
| off-roaders fit a snorkel, a pipe up the windshield pillar, breathing at roof height | SlashGear; RealTruck; ok4wd; ARB (8) |
| this water was only knee-deep; speed was the killer; the bow wave towers over the hood | Wikipedia, Hydrolock (speed, a tall bow wave); the scene: 13 in deep at the stop (9) |
| off-roaders cross at a walking pace | Parkers; Auto Express; Volvo (10) |
| a gentle wave ahead, and right behind it, over the engine, the water dips | Land Rover Monthly; UNDA; Land Rover (11) |
| go in too fast and a car makes its own flood | Wikipedia, Hydrolock; The AA (12) |

Not claimed: that every engine dies this way (at idle an engine can stop without damage), a depth that is safe, any maker's wading
figure.

## Thumbnail

`EP63-thumb-1080x1920.png` (and `EP63-thumb-photo-1080x1920.png` without words): frame 0 of the hook, the car ploughing into the
flood with the water thrown white over its nose, rendered at 1080x1920 with 48 samples and no edit layer, cropped to 88 % (the car
bigger, the splash kept), "KILLED BY" in white and "1/4 CUP" in yellow over the sky (one hero object, four words, one a number).

```bash
blender -b --factory-startup -P benchmarks/hydrolock/render_hydro_film.py -- --list 0 --res-scale 1.0 --samples 48 --out /tmp/th
PYTHONPATH=$PWD python3 -m benchmarks.hydrolock.thumb_text /tmp/th/frame_00000.png examples/episodes/ep63-publish-kit 0.12,0.10,1.0
```

## Gates

All 16 gates PASS on the CI film (run 49034805825, the assembly of run 48978013193's 1080x1920 frames at 16 samples; 1131 frames,
47.125 s; report `film-report.json`): part_closeup (8 shots; the smallest part D2's rod at 41.6 % of the picture, the least in
frame E2's snorkel at 87.8 %), part_visible (the lowest D1's crank: median 82.2 %, lowest 81.5 %; rule 60 % and 40 %), pace
(30.6 cuts/min, 191 wpm), opening_hook (held 2.05 s; the car at least 96 % in frame and 77 % of the width), first_second
("1/4 CUP" from frame 0, the voice at 0.06 s), no_clipping (all 1131 frames checked with the BVH test, none crossed),
scene_alignment (8 lines), telemetry_matches_timeline, visible_action, reveal_sting (the rod's bend at 21.2 s),
text_on_screen (15 cards), smoothness (0 frozen frames), black_opening, captions_visible (54 samples, each in its band; the
widest line 874 px with its word popped), audio_mix (-15.2 LUFS, true peak -1.6 dBFS, the voice at least 11.7 dB over the
effects, 56 sound events), loop (the seam's step 1.31 against a median 1.64; the clock 0.4679 at both ends).

Before it: the low-res preview of the whole film (48964603656, all 16 PASS), a full render cancelled for the spray
(48976755168), the full render (48978013193, all 16 PASS; its stills showed the captions over five shots' marks).

## Audience data

- About 4 h after the upload (owner's Studio screenshot, 2026-12-13 13:16 KST, the engagement tab; its chart runs 0 to about
  3.7 h): viewed vs swiped away 57.5 % / 42.5 % since the upload; average view duration 0:49 of 47.1 s (about 104 %), "평소 대비
  0:16 높음" (16 s over the channel's usual); hype 0. The hourly line, read off the chart: about 0:30, 0:26, then about 1:52 in
  the third hour, then about 0:28; the usual band about 0:10-0:39. Views, likes and the retention curve not seen yet.
- Against the channel: kept below EP.62 (64.4 % at about 15 h), level with EP.60 (57.8 % at 2 h). The 0:49 headline comes from
  one hour; the other hours sit at 0:26-0:30 (55-64 % of the length), the usual. A guess: while the views were few, one or two
  viewers let it loop many times. A guess at the swipes: frame 1 shows the cause (the car ploughing into the flood, white water
  over its nose), not the failure, which happens inside the engine; at phone size it can read as an ordinary flood-driving clip.
  Rule for the next: frame 1 shows the failure itself, on the whole vehicle.
- About 13 h after the upload (owner's Studio screenshot, 2026-12-13 21:18 KST, the engagement tab; its chart runs 0 to about
  12 h): viewed vs swiped away 59.8 % / 40.2 % (up from 57.5 %); average view duration 0:52 of 47.1 s (about 110 %), "평소 대비
  0:18 높음"; hype 0. The hourly line, read off the chart: about 0:20-0:30 in every hour but the third, which now reads about
  2:54 (it read about 1:52 at 4 h: more of that hour's views came in, or the earlier reading was off). The usual band about
  0:10-0:35. So the headline still rests on that one hour; the rest is the channel's usual, a little over half the length.
- Still wanted: the 24 h numbers, views, the retention curve.
- Owner's Studio, 2026-12-15 11:05 KST, about 2 days: 60.2 % viewed (39.8 % swiped), average view duration 0:49 of 47.1 s (104 %), 0:14 over the usual (the one looping hour still lifts it); 1.3K views, 14 likes; hype 0.
