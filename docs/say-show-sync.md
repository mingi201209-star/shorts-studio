# Say-Show Sync from EP.72

Write the claims before the cameras. The question for each cut is what a viewer can point to on that word
with sound, cards and captions off. A simulation trace alone cannot answer it.

## One contract, three checks

1. **A, prediction.** Put `LINES`, `CLAIMS` and `show_state(f)` in the timeline or its sibling
   `<prefix>_say_show.py` (which can also supply `rows()`). Use the timeline's `word_at(line, word, k)`,
   `word_end`, `cards()` and `FPS`. Keep `visible=None` here. Pytest must pass with visibility UNMEASURED.
2. **B, measurement.** The renderer's `place` returns `info["show"]` from the final matrices and raycasts.
   The still camera process visits the dense word windows separately from the budgeted clip scan.
   Preserve these rows in the frame records. At assembly include the marks actually drawn and run the same gate
   over the ordered frames with `level="B"`. Missing results or visibility fail. Only `LEGACY_DIRS`, EP.70
   (`hood_latch`) and the published EP.71 (`open_diff`) skip the still gate.
3. **C, review.** Give Claude the code and a muted sequence of before, on and after frames with all words hidden.
   Keep the wordless emphasis graphics. Repeat after any camera, timing, material or edit change.

```python
from benchmarks.say_show import claim, say_show

CLAIMS = [claim(1, "spins", "spin", ("spider",), frame="carrier", card="SPIN + ORBIT"),
          claim(1, "spins", "orbit", ("spider",), axis="hub", card="SPIN + ORBIT")]
prediction = say_show(CLAIMS, predicted_rows, tl, LINES, tl.cards(), tl.FPS)
gates["say_show"] = say_show(CLAIMS, [r["show"] for r in frames], tl, LINES, tl.cards(), tl.FPS, level="B")
```

Line and occurrence `k` start at 1. Cover each sentence and action occurrence. `visible`, `mark` and `truth` cannot cover
an action word, on a card either (only "mesh" may be shown by a mark). Each card needs a claim at its own time. List additional required kinds in the card's `kinds`.
Allow at most two `exempt` claims for questions or jokes, each with a written `why`.

Each row has `frame`, seconds `t`, `segment`, `objects`, `state`, `trails` and `marks`. Each object has
`centre`, `size` (width, height), `inside` and `visible`. Use top-left 1080×1920 pixels even for small stills.
For rotation give `face`, projected `marker` and signed `drawn_rate` and `true_rate` in degrees/s.
Use `drawn_rate(previous, current, local_axis, fps)` on final poses within the cut. For relative spin pass
both carrier matrices, set `frame="carrier"` and give relative truth or a world rate plus `carrier_rate`.
Never copy the sim rate into the drawn rate. The gate compares the rate with the projected marker's own movement, so a
copied rate, or a camera that turns with the part, fails. Give `size` before clipping to the frame.

## Thresholds

Use only the word's cut, from word start −0.10 s to word end +0.25 s. Hold the evidence together for at
least six consecutive frames (0.25 s at 24 fps). Every subject needs width and height ≥108 px, ≥70% in frame
and ≥50% visible in B. A `mark` window runs to at least 0.65 s after the word starts, so a short word can hold it 0.40 s.

| Kind | Evidence |
|---|---|
| visible | Common checks for a named object |
| truth | Automatic for rotation. Same direction, ≤10% signed rate error (0.1°/s float noise on a still part), marker moves at `drawn_rate` |
| spin | Face ≥0.35 and marker relative to centre ≥120 px/s |
| together | Both spin, speed ratio ≤1.10 |
| contrast | Fast subject first, both faces ≥0.35, fast marker ≥120 px/s, ratio ≥1.40. Set `stopped=True` for a stationary second subject ≤5°/s |
| rate_change | First speeds up ≥25%, second slows ≥20% during the window, both faces ≥0.35, first marker ends ≥120 px/s |
| orbit | Centre travels ≥30° and ≥120 px around the named axis or the object's projected `axis` point |
| event | `state[key]` changes in the window and stays changed for six frames. Default `gap_m`, optional target `to` |
| trail_compare | Both trails grow in px and in metres when supplied. Longer first, final ratio ≥1.25, shorter ≥160 px |
| slip | `state.slip` ≥0.15 and `trails.skid.px` ≥160 |
| mark | All targets marked together for ≥0.40 s, onset −0.10 to +0.20 s from word start. Use `kind, on, since, size` |
| stuck | Absolute `state.body_px_s` ≤4 while the driven wheel passes spin |

## Twelve staging checks

1. Attach one bright asymmetric marker to each rotating surface.
2. Use a low side, rear three-quarter or split view. Avoid a straight rear view for spin.
3. Match the two sizes. Hold equal speeds for 0.3 s, then separate them on the word.
4. Keep housing rotation in speed and torque shots. Track the carrier only for relative pin spin.
5. Grow trails behind the wheels, then line up their lengths side by side.
6. Show contact, a growing skid, rubber dust and light smoke in close-up.
7. Encode force by arrow length. Match at “same”, shrink both at “tiny”.
8. Show the previous state for ≥0.2 s, then change on the word.
9. Dim unrelated parts. Mark both contacts for “both”.
10. Keep left yellow, right teal and spider orange across sets.
11. Reserve writing for captions and cards. Omit labels, numbers and units from the picture.
12. Seat markers and tracks on the surface. Keep `no_floating` and `no_clipping` green.

## Published negative control and separate still studies

Run `python -m benchmarks.open_diff.diff_say_show`. Expect failures in G2/H2 (tracking and timing),
G1/E3 (lost orbit), C2/F3/H3/H4 (framing), E2 (one early ring), D1 (already split), B3 (static paths)
and B4 (no skid). A1 contrast, D3, E1, F1, F2 and I1 pass prediction. Wheel centres are approximate.
The historical claim table tests those shots. The separate `uncovered` list flags gaps such as C1's running
analogy and question cards. Do not waive these on new episodes.

Run `python -m benchmarks.say_show_pilot /tmp/pilot.png` for a silent software projection of G2, B4 and C2,
top to bottom. Columns sample frames 7, 13, 20 and 29 at 24 fps. These are isolated motions with a synthetic
cue at 0.30 s. Blender visibility, contact and final lighting still need their own checks.
