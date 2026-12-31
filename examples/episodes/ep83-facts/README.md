# EP.83 · Why your starter motor doesn't tear itself apart: pinion, ring gear, overrunning clutch

A pre-engaged starter motor sawn open beside a toothed ring, the same starter hung on a small car's engine, its roller clutch sliced across, an ignition switch cut open. The shapes are typical ones, not one maker's part and not one car's: 130 and 10 teeth are the pair Bosch prints as its example, and a 6 : 1 planetary set (12, 24
and 60 teeth) is the top of Bosch's range. Everything turns in slow motion, 55 times slower than an engine cranked at 150 rpm. Nothing here was measured, and nothing is a test of any one car.

"Read" below means that the document's own text was fetched and the parts named were read on 2026-12-31, for the episode's source package. The pages were not fetched again while the film was built.

**The voice of this round** is Andrew (edge-tts, en-US-AndrewNeural, −8 %), recorded by the repository's own capture workflow (take 1). The swap to ElevenLabs' Christopher is a separate round: that account is blocked on a payment at the time of writing. The picture is then kept only if his words fall where these do; otherwise the cuts are timed again.

## Sources

* [A] [Robert Bosch GmbH, The Bosch Yellow Jackets Edition 2003: Alternators and Starter Motors (PDF, 106 pages)](https://marinedieselbasics.com/wp-content/uploads/edd/Bosch-Alternators-Starter-Guide-2003.pdf)
  — read: the whole "Starter motors" chapter (printed pages 53 to 88). A ring gear "typically has about 130 teeth (on cars)", the pinion "typically has 10 teeth"; "0.4 mm of play between the teeth"; teeth that collide "around 70 % of the time"; the helical spline; starting and overrunning; planetary reduction "roughly 3.3 : 1 to 6 : 1"; the roller clutch.
* [B] [US 9,188,097 B2, Starter with speed sensor assembly (Remy Technologies)](https://patents.google.com/patent/US9188097B2/en), [PDF](https://patentimages.storage.googleapis.com/f5/6d/8c/bf74da55059391/US9188097.pdf)
  — read: the abstract, the claims, the whole description. "Armature speeds of the starter can reach into the 30,000+ RPM range", said of high-speed starters.
* [C] [Pearson / Halderman, Diesel Engine Starting Systems, chapter 7 (PDF)](https://www.pearsonhighered.com/assets/samplechapter/0/1/3/2/0132373629.pdf)
  — read: pages 220 to 227. Pinions of 7 to 11 teeth, a typical 15 : 1, a direct-drive starter "designed to operate at a maximum speed of 5000 rpm", the helix or very coarse thread.
* [D] [DENSO, Starters & Alternators manual (PDF)](https://assets.denso-am.eu/production/attachments/Starter-Alternator-Manual-English.pdf)
  — read: how starters work (pages 9 to 13 of the file). The spiral spline, the clutch's inner, outer, rollers and springs, a reduction to between a third and a quarter.
* [E] [MAHLE Aftermarket, Starter motors: damage prevention and diagnostics, 2020 (PDF)](https://www.mahle-aftermarket.com/media/homepage/facelift/media-center/workshop/schadensbroschuere_starter_2020_en_final_low_.pdf)
  — read: design and function, technical data (page 3). Idle 700 to 1,200 rpm; an armature at 3,000 to 6,000 rpm while starting; 0.8 to 9.0 kW.
* [F] [Buick, 1969 Chassis Manual, section 68-13 (PDF)](https://www.teambuick.com/reference/library/69_chassis/files/69-b.pdf)
  — read. "A seized overrunning clutch will cause the armature to be driven at an excessive speed which may cause the armature windings to be thrown."
* [G] [Bosch, Starter poster: working phases of the pre-engaged starter, 2020 (PDF)](https://www.boschaftermarket.com/xrm/media/images/parts/starters_and_alternators/pdf_43/en/poster_bosch_starter.pdf)
  — read. Tooth meets tooth, the meshing spring is compressed, the contact bridge closes, the tooth finds the gap, the spring pushes the pinion in along the helix.
* [L] [Poly Haven, licence](https://polyhaven.com/license)
  — the film's sky and scans are CC0.

## Every sentence

The source package's own table (its section C), as it stands. The spoken words are the frozen recording's (examples/episodes/ep83-audio/plan.json); where the table has a dash the captions have a comma.

| # | Line · sentence (spoken) | Basis (exact source) | Scope / hedge |
|---:|---|---|---|
| 1 | L1 **"You turn the key, and a tiny electric motor spins a heavy engine to life."** | [A] p.54 (driver turns the ignition key to the starting position → solenoid → pinion → motor turns the engine over); [A] pp.62–66 (DC motor design — permanent-magnet 6-pole, geared down); [E] output 0.8–9.0 kW, "The starter motor has the task of starting the combustion engine." | Frame 0 = the real car mid-crank (owner 2026-12-30 16:52). "tiny electric motor" = the starter motor; the film never calls it by its title name. No make/model. |
| 2 | L1 **"How?"** | rhetorical hook (owner 2026-12-30 16:56 "왜 굳이?" contradiction hook). | No factual claim; sets up the bookend (row 21). |
| 3 | L2 **"It doesn't out-muscle the engine."** | [A] p.54: torque to turn the engine is produced by "the transmission ratio between the pinion and the ring gear"; [A] p.68: reduction-gear starters use "a smaller and faster-running electric motor". | Reversal, no number. |
| 4 | L2 **"It out-gears it: ten teeth driving a hundred and thirty."** | [A] p.54: ring gear "typically has about 130 teeth (on cars)", pinion "typically has 10 teeth". | **First twist 4.95 s** (4.0–6.0 s rule). "typically" scoped; other sources give 7–11 teeth / 15:1 ([C]) — §E #1. |
| 5 | L3 **"Thirteen to one."** | Arithmetic 130 ÷ 10 = 13 ([A] p.54) — §D. | Card `13 : 1` sub `ABOUT 130 : 10 · BOSCH`. Not "15:1" ([C]). |
| 6 | L3 **"Inside, a tiny planetary gear cuts it again — up to six to one."** | [A] p.68: "The transmission ratio between the armature and the pinion is variable across a broad range from roughly 3.3 : 1 to 6 : 1 depending on the design of the planetary gear" (ratio `i = 1 + N_internal/N_sun`, p.70); [A] p.67: "if planetary gearing is used … a smaller and faster-running electric motor". | Card `3.3–6 : 1` sub `PLANETARY REDUCTION · BOSCH`. Not claimed: every starter has a planetary set (direct-drive < 1 kW exists, [A] p.67); Remy 3.6–5:1, DENSO 1/3–1/4 — §E #2. |
| 7 | L4 **"Before that, the teeth have to meet:"** | [A] p.54 (pinion moves outwards into contact with the ring gear); [G] working phases. | Rewind to the engagement moment (the film explains the mesh before the ratio could work). |
| 8 | L4 **"with 0.4 millimeters of play,"** | [A] p.54: "the 0.4 mm of play between the teeth of the two gears leaves very leeway for smooth meshing." | Card `0.4 MM PLAY` sub `BOSCH YELLOW JACKETS`. |
| 9 | L4 **"seven times in ten they hit head-on."** | [A] p.54: "The typical scenario (which occurs around 70 % of the time) is a situation in which the teeth of the pinion collide with those of the ring gear". | Card `70% HEAD-ON` sub `TOOTH-ON-TOOTH · BOSCH`. 70 % is Bosch's typical figure, not a universal statistic. |
| 10 | L5 **"So the solenoid keeps pushing,"** | [A] p.54: "the solenoid armature continues to be drawn further into the coil so that the engagement lever compresses the meshing spring. Consequently, the pinion is pressed with increasing force against the side of the ring gear"; [G]: "the meshing spring is compressed". | No force / current number spoken. |
| 11 | L5 **"the motor turns,"** | [A] p.54: "As it reaches the end of its travel, the solenoid closes the switch in the starter-motor main circuit… the pinion starts to turn"; [G]: "Contact bridge closes, starter begins to turn." | — |
| 12 | L5 **"a tooth drops in —"** | [A] p.54: "the pinion starts to turn and at some point reaches a position where it will mesh with the ring gear. At that point, the tension in the meshing spring forces the pinion rapidly outwards"; [G]: "Pinion tooth aligns with the gap in the ring gear. The pre-pressed meshing spring is pushing the pinion…" | — |
| 13 | L5 **"and the helix screws it home."** | [A] p.54: "when the starter motor starts to rotate, the effect of the helix throws the pinion outwards as it engages with the ring gear" (and turns it slightly on the way out); [D] p.10 spiral spline; [C] p.227 "helix or very coarse thread… slightly rotate the pinion as it is pushed into the ring gear". | Card `HELICAL SPLINE` (Bosch's term; DENSO: "spiral spline" — §E #10). Not claimed: a specific helix angle. |
| 14 | L6 **"Then the engine fires — a much faster motor —"** | [A] p.56: "As soon as fuel is injected/ignited, the internal-combustion engine starts to generate its own torque and, therefore, to increase its speed of rotation." | — |
| 15 | L6 **"and would drag it past thirty thousand rpm."** | [A] p.56: "After only a few ignition strokes, it is revving so fast that the starter motor can no longer keep up. The starter motor is thus overrunning." Back-drive arithmetic: idle 700 rpm [E, low end of 700–1,200] × 130/10 × 3.3 [A] = **30,030 rpm** (§D). Hook card `30,000+ RPM` scoped to [B] "Armature speeds of the starter can reach into the 30,000+ RPM range" (high-speed starters). | **"would"** = counterfactual (the clutch prevents it). Re-flash `30,000+ RPM`. Not claimed: every starter reaches 30,000+ rpm in normal cranking — [C] says a direct-drive starter is designed for "a maximum speed of 5000 rpm" (§E #3–#5). |
| 16 | L7 **"That's five hundred turns a second —"** | Arithmetic 30,000 ÷ 60 = 500 rev/s (§D). | Card `500 TURNS / SECOND` sub `30,000 ÷ 60`. |
| 17 | L7 **"thirty times idle."** | 30,000 ÷ 1,000 rpm (midpoint of [E] idle 700–1,200 rpm) = 30× (range 25–43×) — §D. | Card `≈ 30× IDLE` sub `IDLE 700–1,200 RPM · MAHLE`. "≈" hedges the range. |
| 18 | L7 **"Switch it off? Power doesn't unbolt the steel."** | Viewer Q&A. [A] p.56: until the key is released and the solenoid opens, the engine keeps driving (overrunning); [A] p.73: the clutch transmits drive from the motor to the pinion, "but [disengages] as soon as the ring gear is moving faster than the pinion"; [F]: "a seized overrunning clutch will cause the armature to be driven at an excessive speed". | No claim that the solenoid stays on forever. |
| 19 | L8 **"So stop fighting it: rollers lock one way, and roll free the other."** | [A] p.71: "the rollers jam between the surfaces of the roller race and the pinion shaft, so that when the motor turns the clutch driver, the pinion shaft is forced to turn as well. As soon as the pinion starts to overrun, the friction … pushes the rollers into the wider part of the roller race." [D] p.11: inner/outer/clutch rollers/springs; locked when starting, unlocked after engine start. [C] p.227: "works like a ratchet". | Roller-type (pre-engaged) clutch only; multiplate/radial-tooth types not shown (§E #9). |
| 20 | L9 **"When you let go, the solenoid cuts out, and a spring pulls it back."** | [A] p.56: "As soon as the driver releases the ignition key, the solenoid-switch circuit is broken. The return spring moves the solenoid armature back… the primary-circuit switch opens. The meshing spring completes retraction of the pinion from the ring gear with the assistance of the helical spline." [D] p.13; [F] return spring → shift lever → pinion disengages. | "a spring" = the return/meshing spring (both act, [A]); no claim about every starter's spring layout. |
| 21 | L10 **"That's the pinion."** | [A] p.54 "pinion gear"; [B] "pinion gear 40"; [D] "Pinion Gear". | Stamp line; **late name** at 82.9 %. Card `PINION`. |
| 22 | L10 **"That's the ring gear."** | [A] p.54 "ring gear"; [B] "ring gear 28"; [D] "Ring Gear". | Stamp line; **late name** at 84.8–85.3 %. Card `RING GEAR`. |
| 23 | L10 **"That's the overrunning clutch."** | [A] p.71 title "Overrunning clutches"; [B] "Overrunning clutch 38"; [D] "Overrunning clutch"; [F] "overrunning clutch". | Stamp line; **payoff** — "overrunning" at **87.0 %**, "clutch" at 88.1 % (brief window 85–95 %). Card `OVERRUNNING CLUTCH`. |
| 24 | L10 **"So how does a tiny motor spin a whole engine and live?"** | Bookend callback to the 0 s hook (owner 2026-12-30 16:56). | No new claim. |
| 25 | L10 **"It out-gears it — then lets it win…"** | Recap of rows 4–5 (gear ratio) and 19 ([A] p.71 one-way clutch "disengage the pinion … as soon as the ring gear is moving faster than the pinion"). | Loop bridge → frame 0 (real car, mid-crank). |

**Cards (sourced):** `30,000+ RPM` / `HIGH-SPEED STARTER · US9188097B2` [B] (re-flash at 31.62 s) · `13 : 1` / `ABOUT 130 : 10 · BOSCH` [A] · `3.3–6 : 1` / `PLANETARY REDUCTION · BOSCH` [A] · `0.4 MM PLAY` / `BOSCH YELLOW JACKETS` [A] · `70% HEAD-ON` / `TOOTH-ON-TOOTH · BOSCH` [A] · `HELICAL SPLINE` [A] · `500 TURNS / SECOND` / `30,000 ÷ 60` (§D) · `≈ 30× IDLE` / `IDLE 700–1,200 RPM · MAHLE` [E] · `PINION` [A][B][D] · `RING GEAR` [A][B][D] · `OVERRUNNING CLUTCH` [A][B][D].

## Arithmetic nobody prints

| Said or shown | Worked out |
|---|---|
| thirteen to one | 130 teeth ÷ 10 teeth = 13 [A] |
| up to six to one | the top of 3.3 : 1 to 6 : 1 [A]; drawn: 1 + 60 ÷ 12 = 6 |
| past thirty thousand rpm | 700 rpm [E] × 13 × 3.3 [A] = 30,030 rpm: the low end of the idle and of the reduction. The top end, 1,200 × 13 × 6, would be 93,600 |
| five hundred turns a second | 30,000 ÷ 60 = 500 |
| thirty times idle | 30,000 ÷ 1,000, the middle of 700 to 1,200 rpm [E]: 25 times at 1,200, about 43 at 700 |

## Where the documents differ

Taken: the value whose counts are printed, the one that arithmetic confirms, or the one tied to a named condition. Never two of them mixed in one sentence.

1. **Teeth.** Bosch 130 and 10 (13 : 1) [A]; Remy 10 to 15 : 1 [B]; Pearson 7 to 11 teeth, typically 15 : 1 [C]. The film uses the pair whose teeth are printed. 15 : 1 is not said.
2. **The reduction inside.** 3.3 to 6 : 1 [A], 3.6 to 5 : 1 [B], 3 to 4 : 1 [D]. Bosch's range, "up to" six; the back-drive is worked out with its low end.
3. **How fast an armature turns.** 30,000+ rpm for high-speed starters [B]; a scale up to 16,000 rpm in a schematic [A]; 5,000 rpm for a direct-drive starter [C]; 3,000 to 6,000 rpm while starting [E]. Different machines, different conditions: the card names its own (`HIGH-SPEED STARTER · US9188097B2`), and line 6 says "would".
4. **Idle.** 700 to 1,200 rpm [E], a low idle of 700 [C]: they agree.
5. **Play and head-on teeth.** Only Bosch gives numbers [A]; DENSO [D] and the poster [G] show the same event without any.
6. **Currents.** They differ with the conditions [A] [E], so none is said or shown.
7. **The clutch.** Rollers for starters of this kind [A] [D]; other kinds exist and are not drawn.
8. **The spline's name.** Helical [A], spiral [D], "helix or very coarse thread" [C]: the line says "the helix", the card Bosch's words.
9. **An older drive.** Inertia drives that throw themselves in are another mechanism with a name of their own; the film neither names nor draws one.

## Hedges

* "Typically" is Bosch's word for 130 and 10 teeth; no car is named and no badge is drawn.
* "Past thirty thousand rpm" is what the engine **would** do to it, by arithmetic. It is not the speed of a normal start.
* Seven in ten is Bosch's typical figure, and the card says whose it is. The ten tries in the picture are a fixed row of seven and three, a diagram of that figure and no recording.
* 0.4 mm is play between two teeth in mesh, not a gap between the wheels.
* "Power doesn't unbolt the steel": the film shows the contact opening while the teeth are still in mesh. It does not say that a starter keeps running.
* "A spring pulls it back": Bosch names two, the return spring at the solenoid and the meshing spring. Both are drawn, and both move.
* The warm light on the engine's side in line 6 is a diagram's glow. No combustion is shown.

## Left out

The older inertia drive and its name; 15 : 1; the claim that every start spins a motor at 30,000 rpm; that every car has a planetary starter; amperes, watts, newtons; the self-sustaining speed and the two revolutions a warm engine takes; the years 1913 and 1982; multi-plate, sprag and radial-tooth clutches; repair advice; any make or model; the battery and the alternator; synchronizers (EP.79), Torsen gears (EP.78), torque converters (EP.77), turbochargers (EP.76) and the ignition switch's own story (EP.53).
