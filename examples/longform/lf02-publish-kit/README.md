# Long-form 2 publish kit: coming home from the Moon (the owner uploads, nothing here uploads)

16:9, 1920x1080, 8:58 (ep05-review/LF02-coming-home-from-the-moon.mp4; CI runs 46873392065, 47031841156, 47043246663, final
47071566474; every gate PASS). Narrated by Bumper. Real NASA footage and photos cut with our photoreal animation; long-form
graphics (chapter cards, labels, speed and altitude readouts, the 103-vs-9 count); a music score. Captions are in `lf02.srt` (upload it
as English subtitles).

## Title (recommended)
**The Heat Shield That Came Back Broken (Artemis I's Return)**

Alternatives:
1. Coming Home From the Moon at 25,000 MPH
2. What Happens to a Spacecraft Hitting the Air at 25,000 MPH?

## Description
In December 2022, NASA's Orion capsule came home from the Moon at twenty-five thousand miles an hour, more than thirty times the speed of sound. In twenty minutes it had to slow down to the speed of a bicycle, with nothing but a heat shield between the cabin and air hotter than lava.

It skipped off the atmosphere like a stone on a lake, opened eleven parachutes, and splashed down perfectly west of Baja California. Then engineers looked at the shield, and found more than a hundred spots where chunks of it had broken away.

This is the story of that last hour, why the shield cracked (it took almost two years to find out), and what NASA changed before four astronauts rode the next one home on Artemis II.

0:00 Coming home from the Moon
0:39 The passenger
1:35 Letting go
2:34 Hitting the air
4:29 The skip
5:11 Eleven parachutes
5:49 Splashdown
6:37 The twist
7:57 Proof, with people

I'm Bumper, the crash-test dummy who narrates this channel. A dummy went to the Moon. Not me. I'm fine.

Footage and photos: NASA (Orion's onboard camera, the splashdown and recovery, the heat shields after flight, the Artemis I manikin, Orion's own pictures). Earth and Moon imagery courtesy NASA (Blue Marble, NOAA-20 VIIRS via NASA GIBS, the CGI Moon Kit). Animation for explanation: the outside views of the entry, the shock layer, the cutaways, the skip trajectory and the test scenes are our reconstructions.

#Artemis #NASA #Orion #Space #HeatShield #Engineering #HowItWorks

## Pinned comment
Would you ride the skip entry home, or take the shorter path down? 🚀👇

## Thumbnail (from the long-form analysis: one hero object, 2-4 words)
- A (recommended): NASA's photo of the Artemis I shield on its stand, three char-loss spots circled, "IT CAME BACK BROKEN": ep05-review/lf02-thumb-A-shield.jpg.
- B: our entry render, the capsule in plasma over the Pacific, "25,000 MPH": ep05-review/lf02-thumb-B-plasma.jpg (benchmarks/lf02_moon/thumbnail.py).

## Thumbnail round 2 (owner's analytics after 2 days: ~300 views, CTR 2.9%, 97.8% from browse and suggested)
A's damage was too small to read. New candidates for YouTube Studio's Test & Compare (benchmarks/lf02_moon/thumbnail_v2.py):
- C: split, the capsule in plasma | a gouge in the real shield circled, "IT CRACKED": ep05-review/lf02-thumb-C-split.jpg
- D: the real shield with one gouge magnified, "100+ CHUNKS GONE": ep05-review/lf02-thumb-D-lens.jpg
- E: the capsule in plasma, close, "HOTTER THAN LAVA": ep05-review/lf02-thumb-E-lava.jpg

## Upload
- Upload `LF02-coming-home-from-the-moon.mp4`; add `lf02.srt` as English subtitles; paste the chapters in the description (as above).
- Thumbnail: A or B above.
- Keep the NASA courtesy line; no NASA logo or name in the thumbnail text (nothing implies endorsement).

## Tags
Artemis I, Artemis II, Orion, NASA, heat shield, Avcoat, reentry, skip entry, plasma, parachutes, splashdown, space, engineering,
how it works, Curious Mechanics, Bumper

## Claims check (sources)
- Entry interface 400,000 ft at 12:20 p.m. EST, 11 December 2022; splashdown 12:40 p.m. EST west of Baja California (NASA Artemis I
  blog, flight day 26; Aviation Week; CBS News).
- About 24,500 mph (11 km/s), more than thirty times the speed of sound; shield about 5,000 F, "about half as hot as the surface of the
  Sun" (NASA). Model: benchmarks/lf02_moon/model.py (24,606 mph; Mach 36.7 at 300 m/s).
- 25.5 days; more than a million miles (NASA: about 1.4 million); farthest 268,563 miles from Earth, farther than any spacecraft built
  for humans (NASA, flight day 13).
- Commander Moonikin Campos in the commander's seat, in an Orion Crew Survival System suit, with radiation sensors in the suit and
  acceleration and vibration sensors under the headrest and behind the seat (NASA).
- The crew module separates from the service module about 20 minutes before entry; the service module burns up (NASA).
- Low-orbit returns about 17,500 mph; the energy per kilogram goes with the speed squared: (11 / 7.8)^2 = about 2 (model).
- Blunt bodies push the shock ahead and keep most of the heat in the air (H. Julian Allen and Alfred Eggers, NACA, 1950s).
- Orion's shield is 16.5 ft across, the largest of its kind built for crew (NASA). Avcoat ablates: it chars and wears away, carrying
  heat off (NASA).
- Communications blackout from the plasma; a second blackout after the skip (NASA coverage; CNN; Spaceflight Now).
- The skip: down to about 200,000 ft in two minutes, back up to about 295,000 ft (Spaceflight Now's pre-entry profile); the first skip
  entry for a spacecraft built for crew (NASA).
- 11 parachutes: 3 forward bay cover, 2 drogue, 3 pilot, 3 main of 116 ft; from about 12:36; splashdown at 20 mph or less (NASA).
- Navy divers checked the capsule and attached lines; it is too heavy for a helicopter; USS Portland winched it into a cradle in its
  well deck, secured about five hours after splashdown (NASA; U.S. Navy; USNI News).
- More than 100 locations of char loss (NASA: 103; OIG IG-24-011, May 2024); separation bolts with unexpected melting and erosion
  (OIG IG-24-011).
- Root cause (NASA, December 2024): gases generated inside Avcoat could not escape fast enough, building pressure that cracked and
  released char; during the skip's lower heating; more permeable areas did not crack; arc-jet tests at NASA Ames reproduced it (121
  tests in eight campaigns).
- Artemis II splashed down 10 April 2026 with four astronauts, flying a modified entry without the skip and a shorter downrange; 9
  spots of char loss versus 103, about ten times less (NASA, "Rigorous Analysis Confirms NASA's Artemis II Heat Shield Performance").
- From Artemis III, heat shields made to the permeability standards found in the investigation, for use with skip entry (NASA).
