# EP.49 publish kit: what happens when a car rolls over? (the owner uploads, nothing here uploads)

Series: part sixteen of "Built to Get Hit" (car crashes). This film ends with part seventeen's teaser: EP.50's opening, a car
ploughing into a gore of yellow sand barrels under an overpass, and "Part seventeen: what happens when a car hits sand barrels?"
(about 21.5 s in all; the subscribe ask is in the pinned comment).

## Title (recommended)
**What Happens When a Car Rolls Over? 💥**

Alternatives:
1. Why Your Car's Roof Can Hold Up the Whole Car 🚗
2. This Is What Keeps You Safe Upside Down 😳

## Description
What happens when a car rolls over? The roof has to hold up the whole car, every time it lands. The pillars are the strongest steel: good roofs hold four times the car's weight. Curtain airbags stay inflated for seconds, so nobody gets thrown out.

Part 16 of Built to Get Hit. I'm Bumper, the crash-test dummy who narrates this channel (upside down, belted in, I'm fine).

Facts: "good" is the IIHS roof-strength rating (4 times the car's weight); the US rule (FMVSS 216a) asks for 3 times. Simplified animation for explanation; the car is generic, without markings.

#Shorts #CarCrash #Rollover #Airbag #CrashTest #Physics #HowItWorks #Engineering

## Pinned comment
Would you have trusted the roof? 🚗👇 Part 17 is next: what happens when a car hits sand barrels? 💥 Subscribe so you don't miss it 🔔

## Upload
- Upload ep05-review/EP49-car-rolls-over.mp4 (it already ends with part seventeen's teaser).
- Add to the "Built to Get Hit" playlist.

## Tags
rollover, car rollover, roof strength, roof crush, curtain airbag, IIHS, FMVSS 216, crash test, car crash physics,
crash test dummy, physics, how it works, Built to Get Hit, Curious Mechanics

## Claims check
- "The roof has to hold up the whole car, every time it lands": in the model the car trips at 25 mph sideways and rolls a turn and a
  half, landing on its roof twice (benchmarks/rollover/rollover_motion.py, gate PASS). A model of one roll, not a measured crash.
- "The pillars are the strongest steel": roof pillars in modern cars are typically ultra-high-strength or hot-stamped boron steel.
- "Good roofs hold four times the car's weight": the IIHS "good" rating is a strength-to-weight ratio of at least 4 before the plate
  has pushed in 5 inches; the US rule (FMVSS 216a) asks for 3.
- "Curtain airbags stay inflated for seconds": rollover-rated curtains hold their pressure for several seconds (about 6 s), so
  they still cover the windows as the car keeps rolling.

## Gates
Film (CI run 47229885281): every gate PASS, 17.3 s. Tail (EP.50's opening frames 0-101 from run 47261786509): every gate PASS
(tail-report.json).
