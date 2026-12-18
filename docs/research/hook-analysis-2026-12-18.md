# Hook analysis, 2026-12-18: our hits and the niche's outliers, applied to EP.68 and the next topics

Asked by the owner on 2026-12-18: study our own hits in this family and what takes off in the niche outside the channel, then
apply hooks, pacing and frame-1 framing to EP.68 and to the next Shorts. The topic rule from the same day applies to the next
topics: every Short is a curious part inside a car.

## 1. Our hits (the owner's numbers, the publish kits, `docs/series-plan.md`)

| Episode | Views | Frame 1 | Line 1 (spoken from 0.06 s) | Length | Opening held |
| --- | --- | --- | --- | --- | --- |
| EP.21 rockfall net | 33K | a 20-ton boulder already deep in the net, chips and dust in the air, the whole net in frame | "How does a net stop a twenty-ton boulder?" | 35.1 s | 2.31 s |
| EP.66 truck mud flaps | 19K (78.2 % kept at 26 h, about 99 % of the length watched on average) | the driver's own view, windshield just cracked by a stone off the trailer ahead | "This truck lost its mud flaps, and the car behind it just caught a rock with its windshield." | 53.5 s | yes |
| EP.13 guardrail end | 17K | the car on the terminal head, the rail peeling out in a steel ribbon | "Why does this guardrail end peel into a steel ribbon?" | 29.6 s | 3.26 s |
| EP.62 truck wheel arrows | 6.6K (64-72 % kept) | the dual pair leaving the trailer at 60 mph, the outer wheel in the air; card "ALMOST 400 LB" | "Almost four hundred pounds of wheels just flew off this truck at highway speed." | 48.5 s | 3.22 s |

What the four share:
1. **Frame 1 shows the damage or the deformation at its peak, with things in the air** (chips, the peeling ribbon, the wheels,
   the crack). The whole subject is in frame and readable at 270x480. Where the event can happen to the viewer, the camera is
   their own driver's seat (EP.66).
2. **Line 1 names the object and the event in plain words within about 2.5 s.** The two biggest put a big plain number in it
   (twenty-ton, four hundred pounds) or the viewer's own loss (your windshield).
3. **The title names a thing people have seen** ("Why Trucks Have Mud Flaps 🤔", "Why Guardrail Ends Peel Into a Steel
   Ribbon"); frame 1 is that thing failing.
4. **The opening shot is held 2.2-3.3 s** with a card from frame 0, then about 32-40 cuts a minute at 184-194 words a minute.
5. **The last line loops into frame 1** (EP.66: "...the car behind becomes the mud flap").

The misses confirm it: EP.67 (18.2 % in its first hour) opened on damage hidden behind the wheels that caused it; EP.56/57 opened
on parts at rest (48-53 %).

## 2. Outside the channel (YouTube Data API scan, `scripts/research/competitor_scan.py`)

Scan of 2026-12-18 (data: `competitor-scan-2026-12-18-summary.json`, `competitor-scan-2026-12-18-outliers.json`): 16 searches in
our niche ("why trucks have", "how air brakes work", "hidden car feature", "car mechanism", ...), Shorts from the last 365 days,
by views; 662 Shorts from 512 channels. Each Short is measured against its own channel's last 50 uploads: views over the
channel's **median** Short (viral-scout's measure; 3x or more = outlier) and over its **mean** (analyze.py's; 2x or more).
Search by views favours hits, so most results are outliers; read the multiples, not the count.

The niche's outliers (car or truck parts in the title, at least 300K views, at least 3x their channel's median, at most 90 s:
275 in English):
- **Short:** median 26 s; 57 % are 30 s or less, 27 % are 31-60 s, 16 % over 60 s. The biggest multiples (1,000x-70,000x the channel's
  usual, on channels of 400-25,000 subscribers) are 4-11 s 3D loops of one mechanism working: "How Drum Brakes Work - In 10
  Seconds!" (x3,114), "How a Manual Transmission Works (3D Animation)" (x70,069), "How a 4-Stroke Engine Works" (x5,445), "Inside
  a Gasoline Engine ... in Slow Motion" (x4,443). The mechanism itself is the show, moving, close and cut open.
- **"Why [trucks/cars] have [odd part]"** keeps winning on tiny channels: "Why Do Truck Have Two Rear Back Tyres?" (3.1M, x71,
  7K subscribers), "Why Trucks Have 18 Gears! 🚛🤯" (8.8M, x305), "Why Some Garbage Trucks Have Two Steering Wheels" (8.0M),
  "Why F1 Cars Have A Wooden Plank Underneath 🤔" (12.6M, x934), "Why Speed Bumps Have Gaps 🤔" (4.8M, x190, a 50 s 3D explainer
  from a 4.7K-subscriber channel, the closest to our format).
- **Brakes:** the fail-safe angle is the one that travels. "The Genius Fail-Safe Inside Train Air Brakes! ⚙️" (0.78M, x38), "How
  Train Air Brakes Work" (x8,227), "🚨 BRAKES FAILED! Truck Coming Down a Mountain 😱" (15.1M, x14,989): brake failure is the
  stake viewers click on.
- **Titles:** 93 of 275 start with Why/How/What. Their median multiple (x28) is below the rest's (x59), but those are mostly
  4-11 s loops with label titles. 131 of 275 carry an emoji (⚙️ 🔥 😱 🚛 🤯 🤔 lead). The outliers' most common title words: car,
  trucks, explained, engine, works, animation, brake(s), air, mechanism, hidden, inside.

Not done, and why: the hook, the cuts and the on-screen text of each outside Short (watchreel, chevgan/watchreel) need the
video itself. YouTube refused every download from the GitHub runner ("Video unavailable", 0 of 14, run 50332874311), and this
container's network cannot reach youtube.com. Transcripts through the TubeTranscript MCP server
(TubeTranscript-IO/youtube-transcript-mcp) need it connected to claude.ai as a connector with the owner's sign-in. disit-tech/
viral-scout and analyze.py were read, and their measures are re-implemented in our scan (their code was not run). With watchreel
on the owner's own computer, run `uvx --python 3.12 watchreel <url> --mode reel --format md` on the 14 ids in
`examples/experiments/competitor-watch-request.json`.

## 3. Applied to EP.68 (air brakes)

Already in line with the hits (checked on the timeline and a frame-1 render at 270x480, 2026-12-18): frame 1 is the driver's own view
of the trailer that just broke loose, its nose down on the road, sparks pouring and smoke from the locked tandem, its tractor
gone into the left lane (EP.66's seat). The card is "WHO BRAKED?" from frame 0, the voice comes at 0.06 s, the opening is held
2.35 s, line 1 names the event, and 32 cuts a minute at 184 words a minute. The last line ("Rip the hose out, though, and the
springs don't wait.") loops into frame 1.

Changed or decided from this analysis:
- **Title on the fail-safe and the hiss** (the niche's brake hits sell the fail-safe; the hiss is the thing every viewer has
  heard): recommended "Why Truck Brakes Need Air to Let Go 🤯", alternatives "The Genius Fail-Safe Inside Truck Brakes ⚙️" and "Why
  Trucks Hiss When They Park 🤔".
- **The mechanism as the show:** the spring chamber cut open (E2) carries the channel's reveal sting on "work BACKWARDS"; the
  cutaways (B5, C1, E1-E4, F3) keep the brake moving in every frame, as the 3D loops that take off do.
- **Hand-edited cuts:** whip and zoom cuts added at six shot ends (A2, B1, C2, F1, G2, H4), never into the loop.

## 4. For the next Shorts (curious parts inside a car)

- Keep the 45-55 s chain for the kept share that drives our feed, and test one 25-30 s Short built as a mechanism reveal (the
  part cut open and working from frame 1, one "why" and one twist). The niche's outliers are mostly that length. This is a test
  the owner decides on.
- Title as "Why [trucks/cars] have [part] 🤔"; frame 1 that part's failure, from the driver's seat when it can happen to the viewer.
- Topic candidates from the scan's winners (each a part, not yet made): truck dual rear wheels (why two tyres side by side,
  frame 1 an inner tyre blowing on the highway); the truck's 18-speed gearbox (the splitter, frame 1 a rig stalled on a
  grade); the self-sealing or airless tyre (frame 1 a nail going in at speed). Offer them numbered, with one recommended; the
  topic is the owner's call.
