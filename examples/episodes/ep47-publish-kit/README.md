# EP.47 publish kit: what happens when a car hits a pole sideways? (the owner uploads, nothing here uploads)

Series: part fourteen of "Built to Get Hit" (car crashes). This film ends with the next film's teaser: EP.48's opening, a car
hitting a steel security bollard in slow motion, and "Next: what happens when a car hits a security bollard?" (about 21.9 s in
all; the subscribe ask is in the pinned comment).

## Title (recommended)
**What Happens When a Car Hits a Pole Sideways? 💥**

Alternatives:
1. Why the Side of Your Car Is a Steel Cage 🚗
2. A Car's Side Has Just Inches to Crumple 😳

## Description
What happens when a car hits a pole sideways? All the force lands on one spot: the driver's door. The front of a car has about two feet to crumple; the side has just inches, so it's built like a steel cage. At 20 mph the side wraps around the pole, and a curtain airbag drops down to catch the head.

From the Built to Get Hit series. I'm Bumper, the crash-test dummy who narrates this channel (driver's side, soft landing, I'm fine).

Facts: 20 mph and the 10-inch pole are the US side-pole test (FMVSS 214). Simplified animation for explanation; the car is generic, without markings.

#Shorts #CarCrash #SideImpact #Airbag #Physics #HowItWorks #Engineering #CrashTest

## Pinned comment
Would you have guessed the side only has inches? 🚗👇 Next: what happens when a car hits a security bollard? 💥 Subscribe so you don't miss it 🔔

## Upload
- Upload ep05-review/EP47-car-hits-a-pole-sideways.mp4 (it already ends with the next film's "Next:" teaser).
- Add to the "Built to Get Hit" playlist.

## Tags
side pole crash, side impact, curtain airbag, B-pillar, FMVSS 214, crash test, car crash physics, crash test dummy, physics,
how it works, Built to Get Hit, Curious Mechanics

## Claims check
- "All that force lands on one spot": a pole 254 mm (10 in) across, lined up with the driver's door (the FMVSS 214 pole test).
- "The side has just inches to crumple": about 0.25 m (10 in) from the door's skin to the occupant, against about 0.61 m (2 ft) of
  crumple zone ahead of the cabin (benchmarks/side_pole/pole_motion.py, gate PASS).
- "At twenty miles an hour, the side wraps the pole": the test speed is up to 20 mph (32 km/h) at 75 degrees; in the model the door
  folds in 0.32 m round the pole. A model of one hit, not a measured crash.
- "A curtain airbag catches the head": the curtain fires within a few milliseconds and is full in under 30 ms.

## Gates
Film (CI run 47261857195): every gate PASS, 17.6 s. Tail (EP.48's opening frames 0-101 from run 47208114592): every gate PASS
(tail-report.json). The opening shot was widened to 24 mm so the whole car is in frame from the first frame (run 47255377476);
EP.46's part-fourteen teaser is rebuilt from it.

## v3 (2026-12-04): no part numbers on screen or in the text
The owner's view numbers were down. A part number tells a first-time viewer (most Shorts viewers) that they came in halfway, so the
teaser now says "Next:" and the next film's first line, and the description and pinned comment above carry no part number. Upload this
version (ep05-review/, same file name); the film part is unchanged.
