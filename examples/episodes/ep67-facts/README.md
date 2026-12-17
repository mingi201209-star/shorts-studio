# EP.67 facts: why trucks swing wide on right turns (off-tracking, the jug handle and the button hook)

Each spoken claim, the source text it rests on, and the wording the script uses. **How the quotes were taken (2026-12-16 KST):**
the Colorado 2023 CDL Manual (DR 2251, the AAMVA/FMCSA model text every state's CDL manual follows) was read in full from its PDF
(text extracted with pdftotext, sections 2.7.6 and 6.1.6 quoted below); the Georgia DDS online CDL manual has the same 2.7.6
sentences; the California DMV handbook and Utah's Truck Smart page were read in one fetch pass (quotes are fragments where a sentence
was long). FMCSA's own pages answered 403, so nothing rests on them. Numbers no page states come from the film's model
(`benchmarks/wide_turn/`), worked out there, and are kept out of the narration.

| # | Script (line) + card | Source text | Source |
|---|---|---|---|
| 1 | "This car tried to slip past a turning truck on the right, and the trailer's wheels just rolled onto its hood." (1); card "ON THE RIGHT" | The film's rig and car are staged (the model). CDL 2.7.6: "Don't turn wide to the left as you start the turn. A following driver may think you are turning left and try to pass you on the right. You may crash into the other vehicle as you complete your turn." Utah: "Never attempt to cut in along the right side as the driver maneuvers left" "or you way [sic] become sandwiched between the turning truck and the curb." | [Colorado CDL Manual 2023, 2.7.6](https://dmv.colorado.gov/sites/dmv/files/documents/2023_CDL_Manual_DR_2251.pdf); [Utah DOT Truck Smart: Wide Turns](https://trucksmart.udot.utah.gov/wide-turns) |
| 2 | "When a truck turns, its back wheels don't follow the front ones. They cut inside the corner, and the longer the trailer, the more they cut." (2); card "CUTS INSIDE" | CDL 6.1.6: "When a vehicle goes around a corner, the rear wheels follow a different path than the front wheels." "Longer vehicles will off-track more. The rear wheels of the powered unit (truck or tractor) will off-track some, and the rear wheels of the trailer will off-track even more." (Figure 6.3: the path of the innermost tire runs inside the outside tractor tire's.) California: "When a vehicle turns, the rear wheels follow a shorter path than the front wheels." "The longer the vehicle, the greater the difference in the length of the turning path." | [Colorado CDL Manual 2023, 6.1.6](https://dmv.colorado.gov/sites/dmv/files/documents/2023_CDL_Manual_DR_2251.pdf); [California Driver Handbook: Sharing the Road](https://www.dmv.ca.gov/portal/handbook/california-driver-handbook/laws-and-rules-of-the-road-cont1/) |
| 3 | "It's called off-tracking, and it can roll those wheels right over the curb." (3); card "OFF-TRACKING" | CDL 6.1.6: "This is called off-tracking or "cheating."" "Steer the front end wide enough around a corner so the rear end does not run over the curb, pedestrians, etc." | Row 2 (CDL 6.1.6) |
| 4 | "So the driver swings wide, to give the trailer room." (4); card "SWING WIDE" | California: "This is why large vehicles and truck drivers must often swing wide to complete a turn." CDL 6.1.6 (row 3): steer the front end wide enough that the rear end does not run over the curb. | Row 2 (California); row 3 |
| 5 | "But swing left first, the 'jug handle', and you leave a gap on the right that looks just like a lane." (5); card "JUG HANDLE" (✗) | CDL 2.7.6 (row 1): "Don't turn wide to the left as you start the turn. A following driver may think you are turning left and try to pass you on the right." Its Figure 2.13 (and 6.4 in 6.1.6) draws this path labelled "Jug Handle INCORRECT". California: "It may appear to be turning one direction but instead is swinging wide in the opposite direction in order to turn." Utah: trucks "will often move into adjacent lanes prior to and after a turning maneuver". | Row 1; row 2 (California); [Utah](https://trucksmart.udot.utah.gov/wide-turns) |
| 6 | "A car slips in, the truck turns, and the trailer cuts straight across that gap." (6); card "THE GAP" | CDL 2.7.6 (row 1): "You may crash into the other vehicle as you complete your turn." Utah (row 1): "sandwiched between the turning truck and the curb." Rows 2-3: the trailer's rear wheels cut inside the corner, toward the curb, which is where the gap is. | Rows 1-3 |
| 7 | "So truckers are taught the opposite, the 'button hook': keep the trailer tight to the curb, and swing wide only as you finish the turn." (7); card "BUTTON HOOK" (✓) | CDL 2.7.6: "If you are driving a truck or bus that cannot make the right turn without swinging into another lane, turn wide as you complete the turn. Keep the rear of your vehicle close to the curb. This will stop other drivers from passing you on the right." Figure 2.13: "Button Hook CORRECT". CDL 6.1.6: "If you cannot complete your turn without entering another traffic lane, turn wide as you complete the turn. This is better than swinging wide to the left before starting the turn because it will keep other drivers from passing you on the right." The same 2.7.6 sentences are in Georgia's online CDL manual. | Row 1 (CDL 2.7.6); row 2 (CDL 6.1.6); [Georgia DDS CDL manual 2.7.6](https://dds.georgia.gov/section-274) |
| 8 | "That's what 'wide right turns' signs mean: that gap is the truck's room. Never pass a turning truck on the right." (8); card "NEVER ON THE RIGHT" | The "CAUTION: THIS VEHICLE MAKES WIDE RIGHT TURNS" sign is a warning to the drivers around the truck that it needs extra room to turn right (sign makers' own descriptions: it "warns other motorists of potential dangers"; it tells nearby drivers the vehicle needs additional space when turning right). Utah: "As a general rule, avoid passing trucks while turning and never pass them on the right side." "Don't try to sneak past the right side and squeeze around them" "it may be the last mistake you'll ever make." California: "Always pass a large vehicle on the left side." | [J.J. Keller: This Vehicle Makes Wide Right Turns sign](https://jjkeller.com/shop/this-vehicle-makes-wide-right-turns-sign); [Utah](https://trucksmart.udot.utah.gov/wide-turns); row 2 (California) |
| 9 | "Squeeze in anyway, and your car becomes the curb." (9) | Rows 3 and 6: the trailer's rear wheels run over whatever is inside the corner, the curb or a car that squeezed in there. | worked out (rows 3, 6) |

**The model's numbers** (`PYTHONPATH=$PWD python3 -m benchmarks.wide_turn.turn_sim`): the EP.62 rig (a 53 ft dry van, its kingpin
11.57 m = 38 ft ahead of the tandem's centre, behind a sleeper tractor) on the film's corner (12 ft lanes, a 35 ft curb radius),
its steer axle driven round a 90° right turn three ways. Off-tracking here is how far inside the steer axle's path the trailer
tandem's centre path runs, at its worst.

- Tight (the steer axle keeps to its lane, no swing): 19.3 ft (5.89 m), and the tandem's inner tyres run 1.36 m (4.5 ft) over the
  curb. That is line 3's "right over the curb" (C2: the tandem rolling over the corner).
- Jug handle (swing left first, then turn): 19.1 ft; the inner tyres stay 0.54 m off the curb, and the gap on the right opens
  before the turn (line 5).
- Button hook (the trailer kept close to the curb, wide at the finish): the inner tyres pass 0.13 m from the curb, no room for a
  car; then the rig moves back into its own lanes. Its 20.8 ft includes that lane change after the turn, so it is not quoted.

The description says "about 19 feet" and "in our model"; the narration gives no number.

Notes kept out of the narration:

- The sign is a warning, not a traffic rule; whether a state requires it was not checked, so the film never says it is required.
- CDL 2.7.6 goes on: "If you must cross into the oncoming lane to make a turn, watch out for vehicles coming toward you." The
  button hook can put the cab into the cross street's far lanes; the film does not show oncoming traffic, so the line is not used.
- "Jug handle" and "button hook" are the manual's figure labels ("Jug Handle INCORRECT", "Button Hook CORRECT"), not road-law terms.
- No person is shown in the struck car (the frame-1 car is empty; its driver is never on screen).
