# EP.69 publish kit: why brakes squeal (the brake pad's squealer tab)

**Upload this one: `ep05-review/EP69-brake-squeal.mp4`** (local, not in git; the same file is the artifact `squeal-film-final` of
CI run 50442502131): 42.79 s, 1080x1920, 24 fps, H.264 + AAC, 195,234,161 bytes, sha256
`6a0d14a2e66e1a23a74fb03d8fb6478e12f83ebe8fb6a237d740c56976ba4de2`.

Rules this episode follows (owner): a curious part inside a car (2026-12-18); frame 1 is the event's peak; the last shot loops
into frame 1; problem → fix → new problem; edited like a person would; no parts through each other; nothing crude.
**One rule it misses: 45-55 s.** It runs 42.8 s. The narration (8 lines, 134 words, frozen) speaks for 42.8 s; longer breaths
between lines would break the narration check's 5 s cap on total silence. Making it longer means adding a line and capturing
the voice again.

- 8 lines, 42.8 s, 188 wpm; 25 cuts a minute; 10 cards.
- The chain: sparks pour out of a brake whose pads are gone (the problem, frame 1) → every stop wears the pads a little thinner;
  new they're about half an inch, hidden behind the wheel → so engineers bend a little steel tab onto the pad, pointing at the
  disc (the fix, the reveal) → at about a tenth of an inch the tab touches the disc first and screams: your pads asking to be
  replaced → ignore it and the block runs out, the steel plate hits the disc (new problem) → metal on metal: the disc gouged,
  longer stops, sparks (loops into frame 1).

## Title

**Why Your Brakes Squeal 🤔**

Alternatives:
- Why Brake Pads Have a Tiny Metal Tab 🤔
- That Brake Squeal Is On Purpose ⚙️

(The first is the sound every driver has heard; the alternatives lead with the part, and with the surprise that it is
deliberate.)

## Description

```
Those sparks are steel grinding on steel: this car's brake pads are completely gone.

Every time you brake, the pads squeeze the spinning disc and wear a little thinner. New, they're about half an inch thick, but they hide behind the wheel where nobody looks. So engineers bend a little steel tab onto the pad, on purpose, pointing at the disc. When the pad wears down to about a tenth of an inch, the tab touches the disc first and squeals.

That high squeal when you brake isn't a broken part. It's your pads asking to be replaced. Ignore it, and the pad runs out: the steel backing plate grinds the disc, gouges it, and the stops get longer.

Not every car uses a tab: some have an electronic sensor that lights a warning on the dash.

Sources: Firestone Complete Auto Care (brake wear indicators; grinding brakes; driving with worn brakes) and Haynes (how to check brake pad thickness). The 3D scenes are a simple model of a car's front brake (not any maker's parts).

#shorts #brakes #carparts #carfacts #howitworks #engineering #mechanic
```

## Pinned comment

Heard that squeal and thought something broke? 👂 It's a tiny tab doing its job. Which car part should we explain next? 👇
Subscribe for a new curious car part every few days 🔔

## Thumbnail

`EP69-thumb-1080x1920.png` (use this one): frame 0 of the full render without the edit layer (the red car's front brake, the pads
worn to the steel, sparks pouring out of the caliper, the gouged disc), "WHY IT" in white and "SQUEALS" in yellow over the top.
`EP69-thumb-photo-1080x1920.png` is the same frame without text. Made with `benchmarks/brake_squeal/thumb_text.py`.

## Claims check

See `examples/episodes/ep69-facts/README.md`: every line with the page text it rests on (Firestone's three pages and Haynes, read
on the pages on 2026-12-19). The two that were pending (the backing plate on the disc; the gouged disc and longer stops) are
confirmed there. The tab's look (a strip on the plate with its finger bent toward the disc at the pad's outer edge) is drawn,
not any maker's part; the sparks are staging.

## Gates

From the full render's `squeal-film-report.json` (run 50442502131): all 18 PASS.

- part_closeup, part_visible, visible_action, telemetry_matches_timeline, scene_alignment: PASS.
- no_clipping: PASS, 0 problem frames out of 1027 checked.
- pace: 25.2 cuts a minute, 188 wpm, 42.81 s (the gate's limit is 60 s; the 45-55 s target is missed, above).
- opening_hook: 2.57 s opening shot, subject in frame ≥0.94. first_second, voice_onset: card "STEEL ON STEEL", first word at 0.06 s.
- reveal_sting: at 16.82 s (D1-tab, on "tab"). text_on_screen: 10 cards. captions_visible, black_opening, smoothness (0 frozen
  frames): PASS.
- audio_mix: -15.2 LUFS, true peak -1.6 dBFS, speech over effects ≥19.1 dB. voice_over_words: PASS. loop: PASS (seam step 5.82
  vs median 6.13).
- Before it: the still check (run 50437541571) PASS; preview 1 at 540x960 (run 50438695569) all 18 PASS.

Not done by anyone yet: watching the whole video through, and listening to the voice and the sound mix (the squeal and the
grind are synthesized).
