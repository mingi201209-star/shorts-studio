# EP.54 publish kit: electric door handles that won't open

Format: the real-case format (what happened, why, the fix), with the owner's rule of 2026-12-05: every line that explains a part
zooms in until that part fills the picture (the handle, the microswitch, the latch motor, the latch, the 12-volt battery, the window,
the hidden release, the cable; checked by the `part_closeup` gate). Andrew's narrator voice, captions big and centred a little below
the middle, two number cards ("174,000", "2027"), the press, the power wire and the cable drawn as glowing lines. No mascot, no teaser.

Why this one is fresher than EP.53: instead of a part that broke, a part that worked exactly as designed, and still trapped a child,
because the door has no mechanical link to the outside handle at all. The fix is not a recall but a whole country banning the design.

## Title

**Why Parents Couldn't Open This Tesla's Door 😳**

Alternatives:
- China Is Banning These Car Door Handles 🚪
- This Door Handle Is Just a Button 🤯

## Description

In 2025, U.S. regulators (NHTSA) opened an investigation into about 174,000 2021 Tesla Model Y after parents reported they could not
open the doors to get their children out. On these cars the outside handle is only a switch: a small motor in the door releases the
latch, and it runs on the 12-volt battery. When that battery ran low, the handles stopped working, with no warning beforehand. In four
of the reports, the parents had to break a window.

There is a mechanical release inside the door, but it is hidden, and a small child cannot find or pull it. China's new standard
(GB 48001-2026) requires every door to have a mechanical release that works without power, from 2027.

Find your car's manual door release in the owner's manual, before you ever need it.

The 3D scenes come from a simple model of an electric latch, a battery and a cable release (not a reconstruction of Tesla's parts).

#shorts #cars #engineering #tesla #carsafety #doorhandle

## Pinned comment

Do you know where your car's manual door release is? 🚪👇

## Claims check

| Claim in the narration | Source |
|---|---|
| 2025: NHTSA opened a probe into about 174,000 (174,290) Model Year 2021 Tesla Model Y | NHTSA ODI resume PE25010 (opened 2025-09-15); CBS News; Bloomberg |
| parents could not open the doors to get their children out | NHTSA PE25010 summary |
| the outside handle is an electronic switch; the latch is released electrically | NHTSA PE25010; Tesla Model Y owner's manual ("Opening doors") |
| it depends on the low-voltage (12 V) battery; low voltage stopped the handles working | NHTSA PE25010 |
| no warning was reported before it happened | NHTSA PE25010 ("no warning of low battery voltage") |
| four parents broke a window to get in | NHTSA PE25010 (4 of the reports) |
| there is a mechanical release inside, hard for a child to find or use | Tesla owner's manual (manual release); NHTSA PE25010 |
| China: from 2027 every door must have a mechanical release that works with no power | MIIT standard GB 48001-2026 (in force 2027-01-01; approved models until 2029); NPR; TechCrunch; CnEVPost/carnewschina |

## Gates

v3 (photoreal, every shot matched to its line), all 13 gates PASS on the CI film (1080x1920, 1001 frames, 41.7 s; run 47919677743):
physics, part_closeup, pace (33.1 cuts/min, 187 wpm), opening_hook, scene_alignment, telemetry_matches_timeline, visible_action,
reveal_sting, text_on_screen (174,000, 2027), smoothness, black_opening, captions_visible, audio_mix. Full report: film-report.json.

What v3 changed (owner, 2026-12-07: "what is said must be what is on screen"):
- v2 made the film photoreal: a real place (CC0 HDRI), real-shaped parts with PBR materials, cutaways, real depth of field.
- "174,000 Teslas" shows our red car's side with the child in the window (v2: a stranger's car in a photo).
- "couldn't open the door" and "the handle did nothing" show the handle pressed and the door staying shut.
- "no warning at all" shows the parked car looking normal (v2: an empty street); "every door" shows both doors (v2: trees).
- "a mechanical release inside" shows the red release strap uncovered, cable glowing; "tucked away", the mat back over it.
- "a small child can't find it or pull it" shows the child in the seat, the release low on the door.
- the switch close-up is tighter (v2 failed part_closeup at 33%).
Not uploaded; first human view pending.
