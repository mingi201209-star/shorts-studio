# EP.57 publish kit: the rubber hairs on a new tyre

Format: an everyday thing's secret (the reference format), with the hook rules learned from EP.56's numbers (48% stayed to watch in
the feed): a card ("WHY HAIRS?") from the first frame and the voice from the first frame, line 1 states the surprise ("They don't add
grip. They're scars from air the tire had to squeeze out."). Keyword cards (MOLD, AIR, VENTS, VENT SPEWS, NO GRIP, SPRING VENT,
TRIMMED), Andrew's narrator voice, captions big and a little below the middle, glowing lines for the air. No mascot, no teaser.

Owner notes for this episode: fewer parts passing through each other, nothing crude or AI-looking.

- No clipping: every frame is rendered with a BVH check that no two parts cross (the side plates, the nine segments, the tyre, the
  hairs, the trimmer's blade and holder, the spring vent's head, stem and spring); one crossing in any frame fails the film (the
  no_clipping gate). The check found real faults, all fixed before the render: the side plates' profile wound backwards through the
  tyre; the segments overlapped the plates' faces by 3.6 mm; hairs just behind the trimmer's edge passed through the blade; the tyre
  and the segments, sampled on different grids, crossed where the steel slid out. The segment faces are now built on the tyre's own
  grid, a hair grows only as far as the steel above it has lifted, and the trimmer cuts each hair before it reaches the blade.
- Look: a plant bay (concrete floor, painted walls and ceiling) round the press and the trimmer instead of sky; the press in a dark
  machine grey-green with chamfered platens and black-oxide cap screws; bead-blasted mould aluminium; ground-steel streaks on the
  cutaways' cut faces, with a grey card behind them and the lights set so the black rubber reads as rubber, not paper; about 500
  hairs on the new tyre (one per vent), backlit by a low sun in the opening.

- 8 lines, 50.3 s, 199 wpm; 24 shots, 28.6 cuts/min. Frame 0: the low sun through the hairs standing up on a new tyre's tread.
- Sets: a new 225/45 R17 tyre on asphalt (about 500 hairs, one per vent); the curing press (nine tread segments, two side plates);
  a cutaway across the tread (mould steel, rubber, bladder, a vent bore with the rubber thread rising in it); a spring vent in
  cutaway (valve head, stem, spring); the trimming spindle with its fixed blade.

## Thumbnail

`EP57-thumb-1080x1920.png`: a row of hairs standing on the new tyre's tread against a low sun, with "WHY THE / RUBBER HAIRS?".
`EP57-thumb-photo-1080x1920.png` without words.

## Title

**Why New Tires Have Rubber Hairs 🤔**

Alternatives:
- Those Rubber Hairs on New Tires Aren't for Grip 🤯
- What the Little Hairs on New Tires Really Are 🛞

## Description

Those tiny rubber hairs on a new tire don't add grip. They're called vent spews, and they're left over from air the tire had to
squeeze out.

A tire is cured in a hot steel mold while a rubber bladder inflates inside and presses it into the tread pattern. Air trapped between
the rubber and the steel would leave the tread full of air pockets, so the mold is drilled with tiny vent holes and the air escapes
through them. The soft rubber follows the air into the holes and cures there as thin hairs.

They don't help grip or reduce noise, and they wear off in the first few miles. Some molds use spring vents, small valves that let the
air out and then close when the rubber arrives, so no hair forms. Other tires just have the hairs trimmed off.

The 3D scenes come from a simple model of a tire, a curing mold, a mold vent and a trimmer (not any tire maker's parts).

#shorts #cars #tires #engineering #howitworks #carfacts

## Pinned comment

Did you think the hairs were for grip? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep57-facts/README.md` (Motor1, YourMechanic, Jalopnik/Bridgestone, SlashGear, Toyo Tires AU, US patents
5939101, 5922237, 7607908).

| Claim in the narration | Source |
|---|---|
| the hairs don't add grip; they're left by air squeezed out | Motor1; YourMechanic; Toyo Tires AU |
| a tire is baked in a hot steel mold; a rubber bladder inflates and presses it into the tread | YourMechanic; Jalopnik; US 5939101 |
| trapped air would leave air pockets; the mold has tiny vent holes the air escapes through | YourMechanic; Motor1; Toyo Tires AU |
| the rubber follows the air into the holes and cures as a thin hair; they're called vent spews | Motor1; YourMechanic; Bridgestone (via Jalopnik) |
| they don't help grip or cut noise; they wear off in the first few miles | Motor1; Toyo Tires AU; SlashGear |
| some molds use spring vents: a valve that lets air out, then shuts when the rubber arrives | US 5939101, 5922237, 7607908 |
| others trim the hairs off; the tire grips the same either way | Motor1; Performance Plus Tire |

Not claimed: which brands use spring vents, how many vents a mold has.

## Gates

All 14 gates PASS on the CI film (1080x1920, 1208 frames, 50.3 s; mp4 sha256 e8cbbf6145a6dce2...): part_closeup, pace (28.6
cuts/min, 199 wpm), opening_hook (held 2.47 s, the hairs 61% of the width), first_second ("WHY HAIRS?" from frame 0, the voice at
0.06 s), no_clipping (all 1208 frames checked with the BVH test, none crossed), scene_alignment, telemetry_matches_timeline,
visible_action, reveal_sting, text_on_screen (the 8 keyword cards), smoothness, black_opening, captions_visible, audio_mix (-15.2
LUFS, speech 20.7 dB over effects). Full report: film-report.json.

How it was rendered: run 48269955166 rendered every frame; its clip check found 17 frames where parts touched, all in two shots
(G4: the spring vent's head lay face to face on its seat when shut; H1/H2: the stub a cut hair left brushed the trimmer's blade).
After the fix (the head stops 0.02 mm short of its seat; a cut hair is gone, cut before any of it reaches the blade) run 48297265632
re-rendered those shots (frames 1016-1167, the same renderer settings) and assembled the film with run 48269955166's other frames.
The report names both renderer versions; a test checks that the vent's head moves only in G4 and the trimmer is seen only in H1/H2.

Known weak spots: the mould cutaways (B2, B3) are a thin strip of steel and rubber in a tall frame; D1 shows the mould's face
with its vent holes, which reads as a pattern more than a part; the press is simpler than a real curing press (seen close, it reads
as the mould). Nobody has watched the film through or listened to the mix yet.

## Audience data

- Owner's Studio, 2026-12-10 05:38 KST (about 7 h after posting): 52.7 % viewed rather than swiped away (47.3 % swiped); average
  view duration 0:31 of 50.3 s (62 %), 0:01 above the channel's usual.
- Against EP.56 (48.2 % / 0:45 of 51.2 s, 88 %), the first upload without the first-second rule: 4.5 points more viewers stayed, but
  those who stayed left earlier. One episode, a different topic and 7 hours of data, so not yet proof that the rule did it. The best
  uploads stay well ahead: EP.21 73 % / 93 %, EP.13 69.2 % / 90 %; EP.21's frame 1 is the event already happening (a boulder deep in
  a bagging net), EP.56's and EP.57's are a part at rest (dots on glass, hairs on a tread).
