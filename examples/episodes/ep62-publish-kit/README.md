# EP.62 publish kit: why truck wheels wear little orange arrows

**Upload this one: `ep05-review/EP62-wheel-arrows.mp4`** (1080x1920, 24 fps, 48.5 s, 1163 frames, 215.6 MB; mp4 sha256 d98145b72bcd4d8c...).
Full CI render run 48942449481 (16 samples a pixel), all 16 gates PASS, 0 clips in 1163 frames. The run's report is
`film-report.json`. Nobody has listened to the mix or watched the film end to end yet.

Rules this episode follows (owner, 2026-12-12: "훅도 좋게 만들고 내용도 계속 보고 싶게 자동차 주제로 최선을 다해 만들어"): a chain
Short (problem → fix → new problem → its fix), 45-55 s, never over 60 s; car topics only; frame 1 is the event's peak (the dual pair
leaving the trailer at highway speed, the outer wheel in the air); the last shot loops into frame 1; edited like a person would edit
it (a rewind, freeze frames, speed ramps, hand-drawn circles and traces, whip and zoom cuts); no parts passing through each other (a
clip check on every frame).

- 8 lines, 48.4 s, 194 wpm; 32 shots, 39.6 cuts/min.
- The chain: the wheels fly off (problem) → ten nuts hold them (fix: each stud stretched like a spring, 50,000 lb of clamp) → the
  stretch is only about two sheets of paper, so paint squashing flat drains the clamp (new problem) → the wheel shifts, works the nuts
  loose and snaps the studs → re-torque after 50-100 miles (fix) → a big rig has ten hubs and a hundred nuts (new problem) → the
  orange arrows in pairs, a turned nut breaks the line (fix) → one crooked arrow may be the only warning (loop into frame 1).
- Sets: a five-axle rig at 60 mph on a two-lane highway (the trailer's rear left dual pair coming off); the cut wheel end in a dark
  studio (stud, nut, the two wheel discs, the paint layer; the stretch and the paper); a truck yard in the morning (the torque wrench,
  the indicators).

## Title

**Why Truck Wheels Have Little Orange Arrows 🛞**

Alternatives:
- 400 Pounds of Wheels, Held On by Just 10 Nuts 😳
- The Tiny Warning That Stops Truck Wheels Flying Off ⚠️

## Description

```
Almost 400 pounds of wheels can come off a big rig at highway speed. All that holds a dual pair on is ten wheel nuts.

Tightening a nut stretches its stud like a spring, and that stretch clamps the wheel with about 50,000 pounds per stud. But the stretch is tiny, about a quarter of a millimetre, roughly two sheets of paper. If paint, rust or dirt in the joint settles or squashes flat, the clamp drains away even though the nut never turned. Then the wheel shifts a little on every turn, working the nuts loose and fatiguing the studs. That's why wheel nuts are re-torqued after the first 50 to 100 miles.

A big rig has about ten hubs and a hundred nuts, so many fleets fit loose wheel nut indicators: little arrows in pairs, pointing at each other. If a nut turns, its arrow breaks the line, and a driver can spot it on a walk-around.

The arrows show a nut that has turned, not one that lost its clamp without turning, and they come in other colours too. The 3D scenes come from a simple model of a trailer wheel end and its dual wheels (not any maker's parts).

#shorts #trucks #trucking #carfacts #engineering #howitworks
```

## Pinned comment

Ever noticed these little arrows on a truck's wheels? 👀 Which part of a big rig should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep62-facts/README.md` (Accuride, Alcoa via Heavy Duty Trucking, SAE 2009-01-0111, the forensic engineers'
journal, Fleet Owner, Wikipedia, IMI, Jalopnik): every number and claim with the source text it rests on. Those quotes are the web
search's extracts of each page (this session could not download the pages), so check the page before quoting one elsewhere.

| Claim in the narration | Source (facts row) |
|---|---|
| almost four hundred pounds of wheels (a dual pair, two wheels and two tyres) | Accuride spec sheet; Goodyear, Sailun tyre weights (1) |
| all that held them on: ten nuts | Accuride spec sheet, hub-piloted, ten bolt holes (2) |
| tighten one and its bolt stretches like a spring | Alcoa's Walters, Heavy Duty Trucking (3) |
| clamping the wheel with fifty thousand pounds | Accuride, about 50,000 lb per stud and nut (4) |
| the stretch is tiny, about two sheets of paper | model (0.24 mm for an M22 stud at 50,000 lbf); paper 0.07-0.18 mm a sheet (5) |
| paint in the joint squashing flat drains the clamp | Accuride engineer, Heavy Duty Trucking; SAE 2009-01-0111 (6) |
| the nut never moved, but the wheel shifts, working nuts loose and snapping bolts | SAE 2009-01-0111; forensic study; Fleet Owner (7) |
| tighten wheel nuts again after the first 50-100 miles | Accuride; Alcoa (8) |
| a big rig has ten hubs and a hundred nuts | count for a five-axle tractor-semitrailer with hub-piloted wheels (9) |
| little orange arrows pointed at each other; a turned nut breaks the line | Wikipedia; IMI; Modern Tire Dealer; Jalopnik (10) |
| one crooked arrow may be the only warning | (10); other signs exist, hence "may be" (11) |

Not claimed: that every truck has the arrows, that they are always orange, that they catch a stud that lost its stretch without
turning, an exact torque (450-500 ft-lb for M22 hub-piloted nuts, kept out of the narration).

## Thumbnail

`EP62-thumb-1080x1920.png`: the dual pair leaving the trailer, the outer wheel at the top of its hop (frame 12, shot A1,
rendered on its own at 1080x1920 with 32 samples in the stills run 48922244485, before the edit layer; the middle three quarters
scaled back to full size, so the wheels fill more of it), with "HELD ON BY / 10 NUTS" in the caption font
(`python -m benchmarks.wheel_off.thumb_text FRAME_00012.png examples/episodes/ep62-publish-kit`).
`EP62-thumb-photo-1080x1920.png` is the same picture without words.

## Gates

All 16 gates PASS on the CI film (run 48942449481; 1080x1920, 1163 frames, 48.5 s; mp4 sha256 d98145b72bcd4d8cede59217c556d471...):
part_closeup (15 shots; the smallest part C5's clamped stack at 36.3 % of the picture, the least in frame E1's wrench at 84.1 %),
part_visible (the lowest H2's crooked arrow: median 61.5 %, lowest 60.9 %; rule 60 % and 40 %), pace (39.6 cuts/min, 194 wpm),
opening_hook (held 3.22 s; the wheels all in frame and at least 58 % of the width), first_second ("ALMOST 400 LB" from frame 0, the
voice at 0.06 s), no_clipping (all 1163 frames checked with the BVH test, none crossed), scene_alignment (8 lines),
telemetry_matches_timeline, visible_action, reveal_sting (the stud's snap at 25.8 s), text_on_screen (15 cards), smoothness (0 frozen
frames), black_opening, captions_visible, audio_mix (-15.2 LUFS, true peak -1.7 dBFS, the voice at least 11.0 dB over the effects,
77 sound events), loop (the seam's step 1.98 against a median 1.99; the wheels' clock 0.3983 at both ends).

Before this render: a stills run (48922244485: frames 0, 12, 24, 278, 432, 600, 925 at 32 samples; frame 12 is the thumbnail) and a
low-res preview of the whole film (48922369904). The preview failed two gates, both fixed and checked locally with the same telemetry
before this render: part_closeup (A4's ten nuts 26 % of the picture, E1's wrench 42 % in frame, H2's arrow just under 35 %: new
cameras, and E1's part is now the wrench's drive end on its nut) and no_clipping (frames 623-628: the inner tyre met the trees'
source mesh, which sits at the world's origin outside the scene; the clip check now looks only at the scene's own meshes).

## Audience data

- About 15 h after the upload (owner's Studio screenshot, 2026-12-13 09:56 KST, the engagement tab; its chart runs 0-15 h):
  viewed vs swiped away 64.4 % / 35.6 % since the upload (the labels were cut off; read with Studio's layout, viewed on the left);
  average view duration 0:28 of 48.5 s (about 58 %), "평소와 거의 비슷함" (about the channel's usual); hype 0. Views, likes and the
  retention curve not seen yet.
- Against the channel: the most kept since EP.59 v3 (68.6 % at 24 h); EP.60 57.8 % at 2 h, EP.61 34.8 % in its first hour,
  EP.57 52.7 %. A guess: frame 1 was the event's peak on a whole vehicle (the dual pair leaving the trailer at highway speed, the
  outer wheel in the air) with a number card from frame 0 ("ALMOST 400 LB") and the voice at 0.06 s.
- Owner's Studio, 2026-12-15 11:05 KST, about 3 days: 71.8 % viewed (28.2 % swiped), average view duration 0:34 of 48.5 s (70 %), 0:01 over the usual; 6.4K views, 33 likes; hype 0. The channel's best since EP.21 by views; the playbook's guess that a truck indicator was too much of a trade detail was wrong.
