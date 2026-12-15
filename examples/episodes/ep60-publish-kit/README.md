# EP.60 publish kit: why a fuel hose snaps in two on purpose (the breakaway)

**Upload this one: `ep05-review/EP60-fuel-breakaway.mp4`** (1080x1920, 32.0 s, 769 frames; mp4 sha256 051b0acc623e6b57...).
Full CI render run 48561299417, all 15 gates PASS, 0 clips in 769 frames.

Rules this episode follows (owner, 2026-12-10): car topics only; a Short of 30-36 s (never over 40 s); frame 1 is the problem
already happening (the car pulling away from the pump, the hose snapping), held, with a card from frame 0 and the voice at once;
one idea and one twist; the last shot runs into the first frame (a loop); fewer parts passing through each other (a clip check on
every frame); nothing crude or "AI-looking"; and, new for this episode, cut like a human editor would cut it.

The edit: captions light up word by word (the spoken word yellow, popped and settling); the opening snap plays, a flash cut, and an
instant replay from closer in slow motion; a punch-in on "purpose"; a rewind (the picture smears and runs backwards, a blinking
rewind mark) into a freeze frame where a hand-drawn red circle rings the coupling; arrows drawn in for the tugs and the pull; a
camera shake on each snap and a hand-held drift everywhere else; zoom and whip transitions with whooshes; the "what if" (no
breakaway) in a grey, crushed grade with a heavy vignette; a light vignette and film grain over everything; a music bed that drops
out for the freeze and the what-if; the reveal sting as the valves snap shut.

- 5 lines, 32.0 s, 189 wpm; 18 shots, 33.7 cuts/min.
- Frame 0: behind the car's right at eye level, the car pulling away from the pump with the nozzle still in its filler, the hose
  running up to the pump's high outlet, the breakaway near the top; "WATCH THE HOSE" from frame 0 with a hand-drawn arrow onto the
  breakaway, the voice at 0.06 s. The hose comes taut and snaps at 2.3 s. The last shot (the nozzle back in a car, the camera pulling
  back to the opening's view) runs into frame 0.
- Sets: a fuel island (dispenser with its hose, breakaway and nozzle; the island's curb; the fuel lines under the cabinet) under a
  canopy, a CC0 car; the section studio (the breakaway cut through its middle, both spring-loaded poppet valves).
- The hose is simulated (a chain of links with gravity, bending stiffness and collisions with the car, the island and the cabinet):
  the drive-off, two normal tugs, a hard pull, the what-if where the cabinet tips about its front edge, and the halves clicking back.

## Thumbnail

`EP60-thumb-1080x1920.png`: the instant replay's close-up as the breakaway parts (frame 72 of the CI render, shot A2, before the
edit layer): the upper half with its red ring and the brass poppet valve, the lower half dropping away below, with "BUILT TO /
BREAK?". `EP60-thumb-photo-1080x1920.png` is the same frame without words.

## Title

**Why Gas Pump Hoses Snap On Purpose 🤔**

Alternatives:
- This Gas Pump Hose Is Built to Break 🤯
- What Happens If You Drive Off With the Nozzle In ⛽

## Description

```
Drive off with the nozzle still in, and this hose snaps in two. On purpose.

That joint is a breakaway: two halves that hold through normal tugs but let go under a hard pull. Each half hides a spring-loaded valve. The moment they part, both snap shut, so the fuel stays in the hose.

Why build in a weak spot? Without it, the car could rip the whole pump off its base, right on top of the fuel lines. So the hose gives way, the pump stays standing, and on reconnectable breakaways the halves click back together for the next driver who forgets.

The 3D scenes come from a simple model of a fuel dispenser, its hose and a breakaway coupling, with a CC0 car (not any pump maker's parts).

#shorts #cars #gasstation #engineering #howitworks #carfacts
```

## Pinned comment

Ever seen someone drive off with the nozzle still in? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Claims check

See `examples/episodes/ep60-facts/README.md` (PEI, OPW, UL 567, US patents 5135029 and 4827977, Mental Floss, Dayton Daily News).

| Claim in the narration | Source |
|---|---|
| drive off with the nozzle in, and the hose pulls apart at a joint, on purpose | PEI, "Breakaway Connector"; OPW, "What is a safety breakaway" |
| the joint is a breakaway: two halves that hold through normal handling and let go under a hard pull | PEI (a predetermined pull, usually 250 lb); OPW (a designated pull force) |
| each half has a spring-loaded valve; the moment they part, both close, so the fuel stays in the hose | PEI ("a valve closes in each of the two now-separate parts"); US 5135029, US 4827977 |
| without it, the car could pull the whole pump off its base, over the fuel lines | PEI ("prevents the motorist from pulling the dispenser off the pump island"; the dispenser piping) |
| the halves can click back together | OPW (reconnectable models: push, twist, an audible click) |

Not claimed: a pull-force number, that every breakaway reconnects (some are single-use, hence "can"), how often drive-offs happen,
that a drive-off without a breakaway always ends in a fire.

## Gates

All 15 gates PASS on the CI film (1080x1920, 769 frames, 32.04 s; mp4 sha256 051b0acc623e6b57...): part_closeup, pace (33.7
cuts/min, 189 wpm), opening_hook (held 2.48 s, the subject fully in frame and at least 31.5 % of the width), first_second ("WATCH
THE HOSE" from frame 0, the voice at 0.06 s), no_clipping (all 769 frames checked with the BVH test, none crossed), scene_alignment,
telemetry_matches_timeline, visible_action, reveal_sting, text_on_screen (the 13 keyword cards), smoothness (no frozen frames),
black_opening, captions_visible (widest caption line 880 px), audio_mix (-15.2 LUFS, true peak -1.6 dBFS, speech at least 12.2 dB
over the effects, 46 sound events), loop (the step from the last frame into frame 0 is 1.63 against a median frame step of 1.65).
Full report: film-report.json.

How it was rendered: run 48561299417 rendered every frame in one pass (97 jobs of 8 frames, 1080x1920, 32 samples, the clip check
on each frame). Its assembly job failed on the first attempt when GitHub answered one shard download with HTTP 503; re-running only
that job (attempt 2) assembled the film from the same frames, and the workflow now retries those downloads. The low-res preview
(run 48555366550, 0.3 scale, 12 samples) had passed the same 15 gates.

Known weak spots: the CC0 car is a plain, boxy white sedan; in C3/C4 the "SNAP SHUT" and "NO SPILL" cards cover the top of the
upper half (the valve closing shows below the card); D3's two fuel-line stubs under the tipped cabinet read a little abstract (the
"FUEL LINES" card and the glowing lines carry it); the film grain makes the file large (139 MB for 32 s at CRF 17, about four times
EP.59's rate per second). Only still frames were checked: nobody has watched the film through or listened to the mix yet.

## Audience data

- Owner's Studio, 2026-12-11 16:27 KST (about 2 h after posting): 57.8 % viewed rather than swiped away (42.2 % swiped); average
  view duration 0:19 of 32.0 s (59 %), about the channel's usual; no Hype.
- Against EP.59 at 3 h (65.0 %, 61 % of its length): 7 points fewer stayed; the share of the film watched is about the same.
  Frame 1 here is the set-up, not the peak: the car pulling away with the hose still whole (the snap comes at 2.3 s), which as a
  still at phone size reads as a car parked at a pump (EP.15's lesson). EP.59's frame 1 was the problem at its peak (the disc
  glowing). Better than EP.56 (48.2 %) and EP.57 (52.7 %), whose parts were at rest.
- Owner's Studio, 2026-12-15 11:05 KST, about 4 days: 63.7 % viewed (36.3 % swiped), average view duration 0:22 of 32.0 s (69 %), "about the usual"; 2.1K views, 16 likes; hype 0.
