# EP.53 publish kit: the GM ignition switch

Format: the real-case format (what happened, why, the fix), with the owner's rule of 2026-12-05: every line that explains a part
zooms in until that part fills the picture (the spring, the plunger, the switch, the key ring, the rev counter, the airbag; checked
by the `part_closeup` gate). Andrew's narrator voice, captions big and centred a little below the middle, two number cards
("2.6 MILLION", "124"), the bunch's pull drawn as a glowing line. No mascot, no teaser.

## Title

**A Heavy Key Ring Could Turn This Car Off 😳**

Alternatives:
- The Tiny Spring Behind GM's 2.6 Million Car Recall 🔑
- Why Your Key Ring Is Pulling on Your Engine Switch 🤯

## Description

In 2014, GM recalled 2.6 million cars over an ignition switch. Inside it, one small spring pushes a plunger into a notch, and that is
all that holds the key in "run". GM's spring was too weak: on a bumpy road, the weight of a heavy key ring could tug the key back to
"accessory". The engine cut out, power steering and power brakes went heavy, and the airbags were switched off.

GM's compensation fund paid claims for 124 deaths, and every recalled switch was replaced with one with a stronger spring.
Keep your key ring light: everything hanging from it pulls on the switch.

The 3D scenes come from a simple physics model of a key, a key ring and a detent switch (not a reconstruction of GM's part).

#shorts #cars #engineering #gm #recall #carsafety

## Pinned comment

How heavy is your key ring? 🔑👇

## Claims check

| Claim in the narration | Source |
|---|---|
| 2014: GM recalled about 2.6 million cars (Chevrolet Cobalt, HHR, Saturn Ion and others) for the ignition switch | Wikipedia "General Motors ignition switch recalls"; NPR timeline (2014-03-31) |
| the switch's detent (a spring-loaded plunger in a notch) held the key with less torque than GM's own specification | Wikipedia; GM's filing to NHTSA as reported by Consumer Reports (2014-02) |
| a heavy key ring or a jarring event (rough road) could move the key from run to accessory | Wikipedia; Consumer Reports; Cars.com recall notices |
| with the key out of run: the engine stops, power steering and power brakes are lost, the airbags may not deploy | Wikipedia; Kelley Blue Book "GM ignition switch recall: what to do" |
| GM's compensation fund (run by Kenneth Feinberg) approved claims for 124 deaths | Wikipedia (fund's final report, 2015) |
| the remedy: a new ignition switch (a stronger detent spring); GM advised removing everything else from the key ring until then | Wikipedia; Kelley Blue Book; Cars.com |

## Gates

All 13 gates PASS on the CI film (1080x1920, 892 frames, 37.2 s):
physics, part_closeup (B1-switch switch 67%, B2-spring spring 38%, B3-plunger plunger 36%, B4-run key 35%, C1-weak spring 38%, C3-ring key ring 35%, C4-tug plunger 38%, D1-revs tach 51%, D3-airbag airbag 60%, E2-new-spring spring 36%, F2-shakes key ring 36%, F3-stays plunger 38%, G2-pull switch 67%), pace (33.9 cuts/min, 194 wpm),
opening_hook (held 3.46 s, subject 46% wide), scene_alignment,
telemetry_matches_timeline, visible_action, reveal_sting, text_on_screen (2.6 MILLION, 124), smoothness (0 frozen frames),
black_opening, captions_visible, audio_mix (speech over effects 9.9 dB, -15.2 LUFS).
Full report: film-report.json. Not uploaded; first human view pending.
