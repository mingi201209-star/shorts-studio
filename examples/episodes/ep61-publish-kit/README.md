# EP.61 publish kit: why you never open a hot radiator cap

**Upload this one: `ep05-review/EP61-radiator-cap.mp4`** (1080x1920, 24 fps, 55.0 s, 1320 frames; mp4 sha256 0c3f73d0d0e34159...).
Full CI render run 48819928760 (16 samples a pixel), all 17 gates PASS, 0 clips in 1320 frames. The run's report is
`film-report.json`. Nobody has listened to the mix yet.

Rules this episode follows (owner, 2026-12-11): a chain Short (problem → fix → new problem → its fix, like EP.59 v3), 45-55 s, never
over 60 s; car topics only; frame 1 is the event's peak (the geyser out of the radiator neck); the last shot loops into frame 1;
edited like a person would edit it (speed ramps, freeze frames, a rewind, hand-drawn circles, whip and zoom cuts); no parts passing
through each other (a clip check on every frame).

- 8 lines, 55.0 s, 181 wpm; 28 shots, 30.5 cuts/min.
- The chain: the geyser (problem) → engines are cooled with water (fix) → water boils at 212 °F (new problem) → the sealed cap raises
  it to about 250 °F (fix) → open it hot and it all boils at once (the trick, and the reveal) → winter freezes and cracks the block
  (new problem) → half antifreeze (fix) → never open it hot, the cap holds back a geyser (loop into frame 1).
- Sets: the summer driveway with the hood up on a CC0 car; the snowy field; the engine cut through one cylinder (the water jacket with
  its coolant, bubbles, ice and crack); the radiator cap cut in half (its spring, seal and pressure valve).

## Title

**Never Open This Cap When It's Hot 🔥**

Alternatives:
- Why Radiator Caps Explode Like a Geyser 🌋
- This Little Cap Is Holding Back a Geyser 😳

## Description

```
Open the radiator cap on a hot engine, and boiling coolant shoots out like a geyser. A second earlier, it wasn't even boiling.

The cap seals the cooling system, so pressure builds as it heats up. Under about 15 psi, water won't boil until roughly 250°F instead of 212°F. Pop the cap and the pressure is gone, so the overheated coolant boils all at once. Antifreeze (a 50/50 mix) pushes the boiling point higher still and keeps winter ice from cracking the engine.

On many newer cars the pressure cap sits on the coolant reservoir instead of the radiator. Same rule: never open it hot. Wait until the engine has cooled.

The 3D scenes come from a simple model of a cooling system and a radiator cap with a CC0 car (not any carmaker's parts).

#shorts #cars #carfacts #engineering #howitworks #carmaintenance
```

## Pinned comment

Ever seen steam pour out of a car on the side of the road? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep61-facts/README.md` (Caltech, USGS, ALLDATA, MOTOR, Engineering ToolBox, US Navy and US Army manuals,
Ram, Kia and GM owner's manuals, the Prestone label, AAA): every number and claim, with its quote matched against the source.

| Claim in the narration | Source (facts row) |
|---|---|
| engines are cooled with water that flows through the engine, then the radiator, where air carries the heat away | Caltech; US Navy (1) |
| water boils at 212 degrees | USGS (2) |
| a hot engine runs its coolant close to that | ALLDATA (3) |
| the cap seals the system; pressure builds as it heats | US Navy; Ram (4) |
| under pressure, about 250 degrees before it boils | MOTOR; steam table (5) |
| pop the cap, the pressure's gone, and it boils all at once | ALLDATA; US Army (6) |
| freezing water expands (9 %) and can crack the engine | US Army TM 750-254; GM (7) |
| half antifreeze: liquid far below freezing (-34 °F), boils higher (265 °F) | GM; Prestone (8) |
| never open it hot; wait until it cools | Ram; Kia; AAA (9) |

Not claimed: an exact operating temperature (it varies by engine), a cap rating for every car, that every overheated engine erupts.
Noted in the description: many newer cars put the pressure cap on the coolant reservoir.

## Thumbnail

`EP61-thumb-1080x1920.png`: the geyser over the open hood at its height (frame 60, shot A1, rendered on its own at 1080x1920 with 32
samples, before the edit layer), with "WHY THE / GEYSER?" (the film's opening card) in the caption font
(`python -m benchmarks.radiator_cap.thumb_text`). `EP61-thumb-photo-1080x1920.png` is the same frame without words.

## Gates

All 17 gates PASS on the CI film (run 48819928760; 1080x1920, 1320 frames, 55.0 s; mp4 sha256 0c3f73d0d0e341590d2ca1a9fcf278f0...):
part_closeup, part_visible, pace (30.5 cuts/min, 181 wpm), opening_hook (held 2.76 s; the eruption 99.8 % in frame and at least
56.7 % of the width in the first second), first_second ("WHY THE GEYSER?" from frame 0, the voice at 0.06 s), no_clipping (all
1320 frames checked with the BVH test, none crossed), no_sky_writing, scene_alignment, telemetry_matches_timeline, visible_action,
reveal_sting, text_on_screen, smoothness, black_opening, captions_visible, audio_mix (-15.2 LUFS, true peak -1.5 dBFS, the voice at
least 12.7 dB over the effects), loop.

The low-res preview (run 48805850361) failed two gates, both fixed before this render: opening_hook measured the eruption by its
meshes' boxes (now `eruption_box`), and D3 kept one bubble on its last frame (now gone on "boil").


## After the upload

- First hour (owner's Studio screenshot, 2026-12-12 06:16 KST, the 60-minute chart): average view duration 0:32 of 55.0 s (about
  58 %), 0:03 above the channel's usual; viewed vs swiped away 34.8 % / 65.2 % (the labels were cut off in the screenshot; read with
  Studio's layout, viewed on the left); hype 0. A first-hour sample: judge at 48 h and 7 days (playbook section 8), against EP.59 v3
  (68.6 % viewed at 24 h) and EP.60 (57.8 % at 2 h).

## Audience data

- Owner's Studio, 2026-12-15 11:05 KST, about 3 days: 49.0 % viewed (51.0 % swiped), average view duration 0:33 of 55.0 s (60 %), "0:00 over the usual"; 1.1K views, 9 likes; hype 0.
