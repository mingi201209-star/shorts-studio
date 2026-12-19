# EP.69 plan: why brakes squeal (the brake pad's wear-indicator tab)

Started 2026-12-19 KST on `claude/great-archimedes-2rofey`, right after EP.68 (air brakes) was uploaded. That branch holds
`claude/keen-brown-qkbo93` (EP.68 delivered, the hook analysis) merged with `claude/cool-pascal-2362wg` (the still check).

## Topic (picked by the session at the owner's word: "a curious part not yet made")

**The squealer tab**: a thin spring-steel tab on the brake pad's backing plate that touches the disc when the pad is about
2-3 mm thin and makes the high squeal every driver has heard. Why this one:
- The playbook's best shape: a sound every driver has heard (the squeal), a part people own but cannot explain, and a failure
  with things in the air for frame 1 (the pad gone, the steel plate grinding the disc, sparks pouring out).
- Not made yet: EP.59 was the vented disc (the heat and the vanes); the pads' wear and their tab were never the subject.
  The scene can reuse EP.59's corner set (`benchmarks/brake_vanes/vane_set.py`: disc, floating caliper, bracket, pads with
  their backing plates, knuckle, strut, wheel arch), so the model starts from parts already checked for clipping.
- Considered and not picked: truck dual rear wheels and the 18-speed gearbox (the hook analysis's candidates); the dual wheels'
  blowout repeats EP.16, the gearbox has no failure that reads as a still.

## Frame 1 and the chain

- Frame 1 (held 2.0-3.6 s, card "STEEL ON STEEL" or "NO PADS" from frame 0): the red car's front corner, wheel off (EP.59's
  view, which kept 68.6 %), the disc turning, the bare backing plate on it, a fan of sparks out of the caliper and deep grooves
  in the disc's face. At 270x480 it must read as "sparks out of a brake" in half a second.
- Title: **Why Your Brakes Squeal 🤔** (alternatives: "Why Brake Pads Have a Tiny Metal Tab 🤔", "That Brake Squeal Is On
  Purpose ⚙️").
- Lines (`examples/episodes/ep69-audio/plan.json`, 134 words, about 47 s at the Andrew rate -9 %); facts in
  `examples/episodes/ep69-facts/README.md`:
  1. Those sparks are steel grinding on steel. This car's brake pads are completely gone. — A0 the hook (held).
  2. Every time you brake, the pads squeeze the spinning disc, and they wear a little thinner. — B1 the caliper clamping; B2
     EP.59's section through the caliper, the pads closing, the friction block shrinking.
  3. New, they're about half an inch thick. But they hide behind the wheel, where nobody looks. — C1 a new pad with a ruler
     line ("1/2 INCH"); C2 the wheel going on, the pads gone from view.
  4. So engineers bend a little steel tab onto the pad, on purpose, pointing at the disc. — D1 (the reveal, sting) the pad cut
     open, the tab glowing safety orange; D2 the tab close, its gap to the disc.
  5. When the pad wears down to about a tenth of an inch, the tab touches the disc first, and it screams. — E1 the section: the
     block wearing, the gap closing ("1/10 INCH"); E2 the tab on the disc, its vibration drawn, the squeal in the mix.
  6. That high squeal when you brake isn't a broken part. It's your pads asking to be replaced. — F1 the car stopping at a
     light, the squeal; F2 the tab on the disc again ("REPLACE ME").
  7. Ignore it, and the pad runs out, and the steel plate behind it hits the disc. — G1 the block gone, the plate closing; G2
     the plate on the disc, the first sparks.
  8. Now it's metal on metal: the disc gets gouged, the stops get longer, and the sparks start flying. — H1 the grooves; H2 the
     stop line passing ("LONGER STOPS"); H3 runs into frame 1's camera (the loop).

## Status

- [x] Topic, script, facts (from search extracts; to confirm on the pages: see the facts note).
- [x] Narration captured (CI run 50408359471, 8 lines, 42.8 s of speech; frozen in `examples/episodes/ep69-audio/capture/`). Request pushed (`examples/experiments/andrew-narration-request.json`; `andrew-narration.yml` now runs on any
      `claude/**` branch).
- [x] Facts read on the pages (2026-12-19 KST ~11:50): all 8 lines confirmed, the two pending claims included.
- [x] Package `benchmarks/brake_squeal/` (sets on EP.59's, a section cut through the tab, sparks, timeline, renderer, overlay,
      sound, assembler, tests, `.github/workflows/ep69-squeal-film.yml`) on `claude/epic-ramanujan-c8s1d3`.
- [x] Still check (run 50437541571) PASS; preview 1 (run 50438695569) and the full render (run 50442502131): all 18 gates PASS.
- [x] Publish kit `examples/episodes/ep69-publish-kit/` (title, description, pinned comment, thumbnail, gates).
- Length 42.8 s: under the 45-55 s target (the narration's own length; see the kit). Not done: a human watch and listen.
