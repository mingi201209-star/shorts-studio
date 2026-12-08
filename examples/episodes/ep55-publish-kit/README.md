# EP.55 publish kit: the Cybertruck pedal that soap made stick

Format: the real-case format (what happened, why, the fix). Andrew's narrator voice, captions big and centred a little below the
middle, one number card ("3,878"), glowing force lines (the push, the pad sliding, the jam, the brake, the motors' power). No mascot,
no teaser.

What this one fixes from EP.54 (owner, 2026-12-08):
- **A whole vehicle.** EP.54's wide shots showed only a side of a car. EP.55 builds the whole truck, closed (body, glass, wheels, light
  bars, the drive units under it), and parks it in rows for "every Cybertruck built".
- **No toy-like people.** No faces, no hands: the driver is a sneaker and a jeans leg in the footwell, and the factory is a bench.
- **Every shot shows its line** (owner, 2026-12-07): 23 shots, each tied to the words that name it, and the `visible_action` gate
  checks every shot's frames show that thing (the push, the slide, the wedge, the foot off with the pedal still down, the soap, the
  brake, the power cut, the stop, the rivet).
- **A thumbnail of its own**, rendered as a photo (below), not a frame of the film.

## v2: a stronger hook (owner, 2026-12-08: "the hook is weak")

EP.52's numbers (0:25 average view, 39.4% swiped away) say the first second has to sell the video. v2 changes only the opening:
- **Frame 0 is the thumbnail's picture**: the footwell, the gas pedal jammed down with no foot on it, its pad under the trim, a pump
  bottle of soap beside it, a red warning glow, and a warning chime. Whoever tapped the thumbnail sees it move at once.
- **The first line says the whole surprise**: "This Cybertruck gas pedal could jam pressed down, and the cause was soap." (v1 opened
  on "In 2024, Tesla recalled...", and the soap waited until 17 s.) Then the recall and its number, then how it happened.
- 8 lines, 39.7 s, 194 wpm; 24 shots, 36 cuts/min.

## Thumbnail

Rendered separately (`benchmarks/pedal/render_pedal_thumb.py`): the footwell, the accelerator's metal pad slid up and jammed under the
trim, the pedal held down with no foot on it, a pump bottle of soap on the floor mat beside it, a red warning glow under the dash.
Files: `EP55-thumb-1080x1920.png` (the Short's cover), `EP55-thumb-1280x720.png`, and `EP55-thumb-text-1080x1920.png` (with the words
"SOAP JAMMED THE GAS PEDAL").

## Subscribe tail (owner, 2026-12-08: "add a subscribe prompt")

The delivered film ends with a 3.6 s end card (about 43 s in all): the hero truck from the recall shot pushing in, a red
SUBSCRIBE button with a bell pops up below the captions, is tapped (a click) and turns grey, SUBSCRIBED, while Andrew says "Subscribe
for more car recalls, explained." (recorded on its own: examples/episodes/ep55-subscribe), captioned in the film's style. The film
and its gates are unchanged; `benchmarks/pedal/subscribe_tail.py` joins the tail after it (report: subscribe-tail-report.json,
mix -15.3 LUFS). The pinned comment also asks for the subscription.

## Title

**Soap Made This Cybertruck's Gas Pedal Stick 😳**

Alternatives:
- Tesla Recalled Every Cybertruck Because of Soap 🧼
- Why Every Cybertruck Got Recalled 🤯

## Description

In April 2024 Tesla recalled every Cybertruck built up to then, 3,878 trucks (all 2024 Cybertrucks made from November 13, 2023 to
April 4, 2024), because the accelerator pedal could get stuck pressed down.

The pedal has a long metal pad over it. Pushed hard, the pad could slide off and get trapped in the trim above the pedal, holding the
pedal down. The cause: an unapproved change on the assembly line used soap as a lubricant to help fit the pad onto the pedal, and the
leftover soap meant the pad barely held on.

The good news: pressing the brake cuts the motors' drive torque, even with both pedals down, and the truck stops as quickly as if the
accelerator were up. Tesla reported no crashes or injuries. The fix replaces or reworks the pedal, and the service fix pins the pad on
with a rivet.

If a pedal ever sticks: stand on the brake.

The 3D scenes come from a simple model of a pedal, its pad and the trim (not a reconstruction of Tesla's parts).

#shorts #cars #engineering #tesla #cybertruck #recall #carsafety

## Pinned comment

Would you know to stand on the brake if your pedal stuck? 🦶👇
Subscribe for a new car recall, explained, every few days 🔔

## Claims check

| Claim in the narration | Source |
|---|---|
| 2024: Tesla recalled every Cybertruck built so far, 3,878 trucks | NHTSA recall 24V-276, Part 573 report (2024-04-17): 3,878 vehicles, all MY2024 Cybertrucks built 2023-11-13 to 2024-04-04, 100% with the defect |
| the accelerator could get stuck pressed down | Part 573: the pedal "may become trapped in the interior trim above the pedal" |
| a long metal pad on top; a hard push could slide it off and wedge it into the trim above | Part 573: "when high force is applied to the pad on the accelerator pedal, the pad may dislodge" and become trapped in the trim |
| the cause was soap, used to help fit the pad, in a change that was never approved | Part 573: "An unapproved change introduced lubricant (soap) to aid in the component assembly of the pad onto the accelerator pedal" |
| the leftover soap made the pad barely hold on | Part 573: "Residual lubricant reduced the retention of the pad to the pedal" |
| pressing the brake cuts the motors' power even with both pedals down; the truck still stops | Part 573: "application of the brake pedal will cut drive torque, including when both brake and accelerator pedals are pressed" and stops the vehicle "as quickly as if the accelerator pedal was not pressed" |
| no crashes were reported | Part 573: "As of April 15, 2024, Tesla is not aware of any collisions, injuries or deaths" |
| the fix is a rivet that pins the pad on | Part 573 remedy: replace or rework the pedal assembly; Tesla service bulletin SB-24-33-003 rework ("secure pedal pad with rivet"), as reported by the press |

The supplier named in the report is KSR International; the narration does not name it.

## Gates

All 13 gates PASS on the v2 CI film (1080x1920, 952 frames, 39.7 s; run 48013508379; mp4 sha256 2ecd66a0b0152bca...): physics,
part_closeup, pace (36.3 cuts/min, 194 wpm), opening_hook (held 3.24 s, the pedal 38% of the width), scene_alignment,
telemetry_matches_timeline, visible_action (all 24 shots show their line), reveal_sting, text_on_screen (3,878), smoothness,
black_opening, captions_visible, audio_mix (-15.2 LUFS, speech 18.6 dB over effects). Full report: film-report.json. With the
subscribe tail: 43.25 s, 1038 frames (subscribe-tail-report.json). v1 (run 47982047869) opened on the recall; v2 replaces it.

Known weak spot: "cuts the motors' power" is a low shot under the truck; the drive unit is not crisp, so a ring on the motor glows
orange and goes dark as the brake cuts the power.
