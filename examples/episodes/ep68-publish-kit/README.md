# EP.68 publish kit: why truck brakes need air to let go

**Upload this one: `ep05-review/EP68-air-brakes.mp4`** (local, not in git): 50.542 s, 1080x1920, 24 fps, H.264 + AAC,
220,991,017 bytes, sha256 `3c8f5f1584d90dde425aeef5c4499cdd44aa865c8764b664f97dff39df2dbf83`; CI run 50371983718 (attempt 2),
artifact `brake-film-final`.

Rules this episode follows (owner): a chain Short of 45-55 s, never over 60 s; a curious part inside a car or truck (from
2026-12-18); frame 1 is the event's peak; the last shot loops into frame 1; edited like a person would; no parts through each
other; nothing crude or AI-looking.

- 9 lines, 50.5 s, 184 wpm; 32 cuts a minute; 10 cards.
- The chain: a trailer breaks loose and its brakes slam on with no driver (the problem, frame 1) → big rigs brake with air,
  about 125 psi: air pushes the brakes on, and letting off lets it hiss out (how it works) → but hoses tear and air leaks away,
  and brakes that need air would quit (new problem) → so the parking and emergency brakes work backwards: springs clamp them on
  and air holds them off (the fix, the reveal) → the long hiss when a truck parks is that air leaving the springs → but springs
  grabbing at speed can skid a light rig (new problem) → a red light and a buzzer warn below 55 psi, while there's still air to
  stop (fix) → rip the hose out, though, and the springs don't wait (loops into frame 1: the trailer sliding on its locked
  wheels).

## Title

**Why Truck Brakes Need Air to Let Go 🤯**

Alternatives:
- The Genius Fail-Safe Inside Truck Brakes ⚙️
- Why Trucks Hiss When They Park 🤔

(Why this one: in the outside scan (`docs/research/hook-analysis-2026-12-18.md`) "Why [trucks] have X" titles win on small
channels, and in brakes the fail-safe angle travels best. The first alternative is that angle word for word; the second is the
everyday sound people already know.)

## Description

```
This trailer just broke loose from its truck, and its brakes slammed on by themselves. Nobody pressed a pedal.

Big rigs brake with compressed air, pumped up to about 125 psi. Press the pedal, and air pushes the brakes on. Let off, and the air rushes out: that's the hiss you hear from trucks in traffic.

But hoses can tear and air can leak away, and brakes that need air would just quit. So the parking and emergency brakes work backwards: powerful springs clamp them on, and air pressure holds them off. That long hiss when a truck parks is the driver letting the air out of the spring brakes, so the springs hold it.

That has its own danger: if the springs grab at speed, a lightly loaded rig can skid out of control. So a red low-air light, often with a buzzer, comes on before the air drops below 55 psi, while there's still enough to stop. Rip the trailer's air hose out, though, and the springs don't wait.

Sources: the CDL manual's air brakes chapter (the model text every state's manual follows) and 49 CFR 393.43. The 3D scenes are a simple model of a tractor-trailer, its brakes and a car (not any maker's parts).

#shorts #trucks #airbrakes #truckparts #carfacts #howitworks #engineering
```

## Pinned comment

Ever heard that big PSSSHHH when a truck parks? 👀 Which car or truck part should we explain next? 👇
Subscribe for a new curious car part every few days 🔔

## Thumbnail

`EP68-thumb-1080x1920.png` (use this one): frame 0 of the full render without the edit layer (from the driver's seat of the car
behind: the trailer sliding on its locked wheels, sparks under its nose, the tractor gone into the left lane), "WHO" in white
and "BRAKED?" in yellow over the dark band at the top, like EP.66's. `EP68-thumb-photo-1080x1920.png` is the same frame without
text. Made with `benchmarks/air_brake/thumb_text.py`.

## Claims check

See `examples/episodes/ep68-facts/README.md` (the CDL manual's air brake sections 5.1-5.4 and 6.2, Oregon's online manual with
the same sentences, 49 CFR 393.43): every line with the source text it rests on. The red emergency line and the blue service
line on screen, and their glad hands, follow CDL 6.2.4-6.2.5.

## Gates

From the full render's `brake-film-report.json` (run 50371983718): all 18 PASS.

- part_closeup, part_visible, visible_action, telemetry_matches_timeline, scene_alignment: PASS.
- no_clipping: PASS, 0 problem frames out of 1213 checked.
- pace: 32 cuts a minute, 184 wpm, 50.56 s. opening_hook: 2.35 s opening shot, subject in frame ≥0.97.
- first_second, voice_onset: card "WHO BRAKED?" and the first word at 0.06 s.
- reveal_sting: at 23.79 s (E2-cut). text_on_screen: 10 cards. captions_visible, black_opening, smoothness (0 frozen frames): PASS.
- audio_mix: -15.2 LUFS, true peak -1.8 dBFS, speech over effects ≥17.2 dB. voice_over_words: PASS. loop: PASS (seam step 0.85
  vs median 0.94).

Not done by anyone yet: watching the whole video through, and listening to the voice and the sound mix.
