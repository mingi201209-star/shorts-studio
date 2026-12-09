# EP.56 publish kit: the black dots on your windshield

Format: learned from the owner's reference Short (an everyday thing's secret). A big keyword card at each new idea (3 JOBS, FRIT,
GLUE, UV, OVEN, LENS, THIRD VISOR), a re-hook every few lines ("But sunlight eats that glue", "Then why fade into dots?", "And the
patch of dots behind your mirror?"), a closing summary. Andrew's narrator voice, captions big and a little below the middle, glowing
lines (the sun's UV rays stopped at the band, an orange line tracing the black band, a yellow line tracing the hidden glue bead, a ring
round the third visor). No mascot, no teaser.

v2 (owner: "less repetition, clear at a glance; when it says GLUE show the glue being squeezed, when it says UV shine the light"):
every keyword is acted out - a squeegee prints the black paint, a nozzle squeezes the glue bead round the frame, glowing shafts of
light fall on the bare glue and it cracks, the two sun visors fold down round the third-visor patch, the glue line glows and then
vanishes as the band covers it, the glass presses down onto its bead, and in the furnace the band glows red-hot with a hard edge
(G1) beside the same band fading into dots (H1).

- 10 lines, 51.2 s, 199 wpm; 29 shots, 34 cuts/min. Frame 0 is the windshield's corner from the driver's seat, its black band
  fading into dots against the sky.
- Sets: the car (the windshield, its frit band and dots, the urethane bead and the flange under it, the cabin, the sun visors and
  mirror); the bending furnace (a flat windshield sagging over its ring, the black band glowing hotter than the clear glass); a
  stripe board seen through glass (wavy through a pane with a hard edge, straight through one with dots).

## Thumbnail

`EP56-thumb-1080x1920.png`: the dots close against the sky, with "WHY THESE / BLACK DOTS?". `EP56-thumb-photo-1080x1920.png`
without words.

## Title

**Why Your Windshield Has Black Dots 🤔**

Alternatives:
- The Black Dots on Your Windshield Have 3 Jobs 🤯
- What Those Windshield Dots Are Really For 🚗

## Description

See the black dots around the edge of your windshield? That black border is called the frit: ceramic paint baked into the glass.

1. It protects the glue. A windshield isn't bolted in, it's bonded to the car with a bead of urethane adhesive, and sunlight's UV rays
   break urethane down. The black band blocks the sun, hides the glue line, and gives the adhesive a rough surface to grip.
2. The dots stop distortion. When the glass is bent in a furnace, the black paint heats faster than clear glass. A hard edge between
   them can leave a wavy, lens-like line (the "burn line"); the dots fade the band out gradually so the heat, and the glass, stay even.
3. The patch behind the mirror is the "third visor": it shades the gap between the two sun visors.

The 3D scenes come from a simple model of a windshield, its bead, a bending furnace and a stripe board (not any carmaker's parts).

#shorts #cars #engineering #windshield #howitworks #carfacts

## Pinned comment

Did you know the dots had a job? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep56-facts/README.md` (The Drive, SlashGear, Yahoo Autos, Reader's Digest, US patent 9623634).

| Claim in the narration | Source |
|---|---|
| the black border is called the frit; ceramic paint baked into the glass | The Drive; SlashGear; US 9623634 |
| the windshield is glued in with a urethane bead | The Drive; Yahoo Autos |
| UV breaks the urethane down; the band blocks the sun, hides the glue, gives it a rough surface to grip | Yahoo Autos; SlashGear |
| the black paint heats faster in the bending oven; a hard edge warps the glass into a wavy, lens-like line; the dots spread the heat | Yahoo Autos; US 9623634 ("burn line", "dot fadeout") |
| the patch behind the mirror is the third visor, filling the gap between the sun visors | Yahoo Autos; Reader's Digest |

## Gates

v2: all 12 gates PASS on the CI film (1080x1920, 1229 frames, 51.2 s; frames from run 48167212245, assembled by run 48200098348;
mp4 sha256 f5c007766be36fb6...): part_closeup, pace (34.0 cuts/min, 199 wpm), opening_hook (held 2.86 s, the dots 58% of the width),
scene_alignment, telemetry_matches_timeline, visible_action (all 29 shots, each checked for its keyword's action), reveal_sting,
text_on_screen (the 7 keyword cards), smoothness, black_opening, captions_visible, audio_mix (-15.1 LUFS, speech 19.7 dB over
effects). Full report: film-report.json.

Fixed in v2: the assembler had cut each overlay's point list to its first two points, so v1's ray rows showed one or two arrows.

Known weak spots: the furnace close-ups (F3, G1, H1) read best side by side; on its own one is a glowing strip on brick. The lens
shots (G2, G3, H2) repeat one board on purpose (wavy, wavier, straight). Nobody has watched the film or listened to the mix yet.

## Audience data

- Owner's Studio, 2026-12-09: 48.2 % viewed rather than swiped away (51.8 % swiped); average view duration 0:45 of 51.2 s (88 %),
  0:17 above the channel's usual. The swipe rate led to the first-second rule (docs/episode-playbook.md, benchmarks/hook_gate.py).
