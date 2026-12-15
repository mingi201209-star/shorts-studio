# EP.66 publish kit: why trucks have mud flaps

**Status: draft. The film is not rendered yet** (CI preview 1 running since 2026-12-16 07:22 KST). The upload line, the
thumbnail and the gate results are filled in from the full render.

Rules this episode follows (owner: a chain Short of 45-55 s, never over 60 s; car topics only; frame 1 is the event's peak; the
last shot loops into frame 1; edited like a person would; no parts through each other; nothing crude or AI-looking).

- 9 lines, 53.56 s, 185 wpm; 29 shots, 32.5 cuts/min; 10 cards.
- The chain: a truck without mud flaps, and the car behind it just caught a rock with its windshield (problem) → truck tyres
  pick up stones in their tread and let go of them as the tread peels off the road → seen from the road the stone isn't thrown
  back at all: it's tossed up, and the car behind drives into it (the twist) → the mud flap catches it first (fix); Arizona:
  within 8 inches of the road → at highway speed the air blows the flap back like a sail and stones shoot out underneath (new
  problem) → anti-sail brackets, or slats that let the air through but still stop the stones (fix) → the slats even cut drag:
  one slotted design is EPA-verified at about 1 % fuel → lose the flaps and the car behind becomes the mud flap (loops into
  frame 1: the hit).

## Title

**Why Trucks Have Mud Flaps 🤔**

Alternatives:
- That Rock From a Truck Wasn't Thrown 😳
- Why Some Mud Flaps Have Slats 🚛

## Description

```
This truck lost its mud flaps, and the car behind it just caught a rock with its windshield.

Truck tires pick up stones in their tread grooves and let go of them as the tread peels away from the road. From the truck, the stone seems to fly backward. But the bottom of a rolling tire is at rest on the road, so seen from the road, the stone isn't thrown back at all: it's tossed up, and the car behind drives straight into it. In our model, both at 65 mph, the car meets the stone at 63 mph.

That's the mud flap's job: a heavy rubber curtain right behind the wheels that catches the stone first. Arizona, for example, requires splash guards that reach within eight inches of the ground.

But at highway speed, the air rushing past blows a plain flap back like a sail, and stones shoot out underneath. So many trucks bolt their flaps to stiff anti-sail brackets, or use slotted flaps that let the air through but still stop the stones. Those slats even cut drag: one slotted design is EPA-verified to save about 1% of the fuel.

The 3D scenes are a simple model of a tractor-trailer, a sedan and mud flaps (not any maker's parts). Mud flap rules differ from state to state.

#shorts #trucks #cars #mudflaps #carfacts #howitworks #engineering
```

## Pinned comment

Ever had a rock chip your windshield behind a truck? 👀 Which car part should we explain next? 👇
Subscribe for a new everyday car secret every few days 🔔

## Thumbnail

`EP66-thumb-1080x1920.png` (and `EP66-thumb-photo-1080x1920.png` without words): frame 0 of the CI film's hook rendered without
the edit layer (from the driver's seat: the windshield just cracked, the trailer without flaps ahead), "NO MUD" in white and
"FLAPS" in yellow over the dark band at the top (one picture, three words; line 1 says it).

```bash
PYTHONPATH=$PWD python3 -m benchmarks.mud_flaps.thumb_text FRAME_00000.png examples/episodes/ep66-publish-kit
```

## Claims check

See `examples/episodes/ep66-facts/README.md` (Vermont and Arizona statutes, tread patents, rolling without slipping, Fleet
Engineers and Buyers Products on anti-sail brackets, EPA SmartWay's verification of a slotted flap at 1 %): every claim with the
source text it rests on, and the model's numbers worked out (63 mph closing, 33 m behind, the stone's peak 2.5 m). Those quotes
are mostly the web search's extracts of each page, so check the page before quoting one elsewhere.

## Gates

Filled in from the full render.
