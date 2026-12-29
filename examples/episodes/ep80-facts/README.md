# EP.80 · Why your turn signal suddenly blinks twice as fast: the electronic flasher relay

An electronic flasher relay sawn open on a garage bench, with two 21-watt bulbs and a dashboard arrow wired to it. The picture is a schematic of one datasheet's application circuit, enlarged and laid out so that it can be read; it is not one maker's relay and
not a test of any one car. Nothing here was measured. Current is a soft amber light that swells along its track, voltage is a bar beside a line: both are drawings, not something one would see.

"Read" below means the document's own text was fetched and the parts named were read on 2026-12-29, for the episode's source package. While the film was built, [A] was read again from the copy that came with the package (pages 1, 2, 4 and 6): every number in the script stands there as quoted. [B] and [C] were not fetched again.

**The voice of this round** is Andrew (edge-tts, en-US-AndrewNeural, −8 %), recorded by the repository's own capture workflow (take 2, run 52543551088, 56.21 s with the tail; take 1, run 52485775826, had other words in lines 2, 5 and 6). ElevenLabs' Christopher, the channel's usual voice, is not used: that account is blocked on a payment. The swap is a separate round. The picture is then copied (`-c:v copy`) only if the new words fall
where these do; otherwise the cuts are timed again.

* [A] [Atmel U643B, Flasher IC with 30-mΩ Shunt, datasheet 4727A–AUTO–06/03 (PDF)](https://media.digikey.com/pdf/Data%20Sheets/Atmel%20PDFs/U643B.pdf)
  — read: p.1 (features, description), p.2 (Figure 1, the application circuit), p.3 (pins), p.4 (pins 1 to 7), p.5 (pin 8, ratings), p.6 (electrical characteristics). "Frequency Doubling Indicates Lamp Outage"; "Nominal current of 2 lamps: 2 × 21 W/(VS = 12 V): Ilamp = 3.5 A"; "Nominal current of 1 lamp: 21 W/(VS = 12 V): Ilamp = 1.75 A";
  "We recommend setting the detection threshold in the middle of the current range: Ioutage ≈ 2.7 A"; "R3 = 81 mV/2.7 A = 30 mΩ"; "f2 ≈ 2.2 × f1"; "Duty cycle in normal flashing mode: 50%"; "Duty cycle in lamp outage mode: 40% (bright phase)"; frequency increase 2.15 to 2.3 f1; control signal threshold 76 / 81 / 87 mV at 12 V.
* [B] [49 CFR § 571.108, Federal Motor Vehicle Safety Standard No. 108](https://www.law.cornell.edu/cfr/text/49/571.108)
  — read: S9.3.1, S9.3.2, S9.3.4.1, S9.3.5, S9.3.6, the turn signal's pilot indicator. It flashes "at the same frequency as the turn signal lamps"; a failed lamp "must be indicated by the turn signal pilot indicator by a 'steady on', 'steady off', or by a significant change in the flashing rate", with exceptions.
* [C] [SYLVANIA Automotive, Load Equalizer Installation Guide (PDF)](https://www.sylvania-automotive.com/on/demandware.static/-/Library-Sites-RefArchSharedLibrary/default/dw0665ad36/images/installation-guide/Load%20Equalizer%20Installation%20Guide.pdf)
  — read: the FAQ in full. An LED replacement lamp "reduces operating wattage and could be misinterpreted by the vehicle as a lamp failure, triggering 'Hyper-Flash' mode".
* [D] What people type into YouTube's search box (the package's own list). It shows what is asked, not what is true. **No line rests on it.**
* [G] [Poly Haven, licence](https://polyhaven.com/license)
  — read for earlier episodes, not fetched again. The film's sky and scans are CC0.

## Every sentence

| # | Line · sentence (spoken) | Basis (exact source) | Scope / hedge |
|---:|---|---|---|
| 1 | L1 "Your turn signal suddenly blinks **more than twice as fast**." | [A] p.4: "f2 ≈ 2.2 × f1" on lamp outage; p.6: f2 = 2.15–2.3 × f1. [C]: "Hyper-Flash mode". [D] query "turn signal blinking fast" (seed `turn signal` #3). | The U643B's typical and range; **not** every car. Card `2.2× FLASH RATE` = the typical. |
| 2 | L1 "**Not a glitch** — one bulb is out, and the car is telling you." | [A] p.1 "Frequency Doubling Indicates Lamp Outage"; [C] "the flash rate increases to notify the operator of the lamp failure"; [B] S9.3.6 permits a "significant change in the flashing rate" as the failure indication. | A permitted, designed indication — not a fault of the flasher. Some cars use "steady on"/"steady off" instead ([B] S9.3.6); modern BCM cars may show a message. |
| 3 | L2 "**But it never checks the bulb.**" | [A] p.4 Pin 7: "The lamp current is monitored via an external shunt resistor R3 and an internal comparator K1…"; "Comparator K1's reference voltage is matched to the characteristics of filament lamps". No filament-sensing path in Fig. 1. | The circuit senses the lamps' current; it does not probe a bulb. |
| 4 | L2 "**Put in a brand new LED, and it can race just the same.**" | [C]: "Replacing an incandescent turn signal lamp with an LED replacement lamp reduces operating wattage and could be misinterpreted by the vehicle as a lamp failure, triggering 'Hyper-Flash' mode." [A]: the threshold is one of current; minimum lamp load 1 W (p.1, p.6). | "can": it may, not it will. No LED wattage is claimed. "Brand new" means a sound LED that works, not a kind of LED. |
| 5 | L3 "It **measures the current**." | [A] p.4 Pin 7: "The lamp current is monitored via an external shunt resistor R3 and an internal comparator K1…" | The U643B application circuit. |
| 6 | L3 "**Two 21-watt bulbs at twelve volts draw 3.5 amps**." | [A] p.4: "Nominal current of 2 lamps: 2 × 21 W/(VS = 12 V): Ilamp = 3.5 A." Figure 1 shows 21 W lamps. | This application example; not a claim about every car's bulbs. |
| 7 | L3 "**One dies — 1.75.**" | [A] p.4: "Nominal current of 1 lamp: 21 W/(VS = 12 V): Ilamp = 1.75 A." | Same example (amps implied from the previous sentence; card `3.5 A → 1.75 A`). |
| 8 | L3 "**Perfect? Not quite.**" | rhetorical beat (no number). | — |
| 9 | L3 "**The other still shines.**" | [A] Fig. 1: the two 21 W lamps are parallel branches from 49a to GND(−31) → an open filament in one leaves the other fed. [A] p.4 is written around the "outage of **one** lamp" case (threshold sits between 1 and 2 lamps). | The dead bulb does not break the circuit — the current only halves. |
| 10 | L4 "the current runs through a **30-milliohm shunt**." | [A] cover "Flasher IC with 30-mΩ Shunt"; p.4 "R3 = 81 mV/2.7 A = 30 mΩ"; Fig. 1 "R3 Shunt 30 mΩ". | The U643B application circuit. |
| 11 | L4 "**That's the shunt.**" | [A] p.4 "external shunt resistor R3"; Fig. 1 `R3 Shunt 30 mΩ`. | — |
| 12 | L4 "Two bulbs put **about a tenth of a volt** across it" | **Derived** (Ohm's law on [A] p.4 numbers): 3.5 A × 30 mΩ = **105 mV** ≈ 0.1 V. | "about" — 105 mV, not exactly 100 mV. |
| 13 | L4 "**one bulb, half that**." | **Derived**: 1.75 A × 30 mΩ = **52.5 mV** = half of 105 mV. | — |
| 14 | L5 "The comparator trips at **81 millivolts**" | [A] p.4: "internal comparator K1 with its reference voltage of typ. 81 mV (VS = 12 V)"; p.6: threshold at VS = 12 V = 76 / **81** / 87 mV. Figure 1 "Measuring comparator K1 — V6–81 mV". | Typical value at VS = 12 V (range 76–87 mV). |
| 15 | L5 "**2.7 amps, right in the middle**." | [A] p.4: "We recommend setting the detection threshold in the middle of the current range: Ioutage ≈ 2.7 A"; 81 mV / 30 mΩ = 2.7 A; midpoint of 1.75 and 3.5 A = 2.625 A. | "≈ 2.7 A" — the datasheet's recommended threshold in this example. |
| 16 | L5 "**That's the comparator.**" | [A] p.4 "internal comparator K1"; Fig. 1 "Measuring comparator K1". | — |
| 17 | L5 "The oscillator runs **2.2 times as fast**" | [A] p.4 (pins 4 & 5): "the oscillator frequency is switched to the lamp outage frequency f2 with f2 ≈ 2.2 × f1"; p.6: f2 = 2.15–2.3 × f1. Fig. 1 "Pulse generator". | Typical 2.2× (range 2.15–2.3×). "As fast", not "faster": f2 is 2.2 times f1, and "2.2 times faster" can be read as 3.2. |
| 18 | L5 "**and the arrow races with it**." | [B] S9.3.2: "The indicator must consist of one or more lights flashing **at the same frequency as the turn signal lamps**." | A regulatory requirement, not a U643B feature. |
| 19 | L6 "the fast blink isn't a failure. **It's the alarm.**" | [A] p.1 "Lamp outage is indicated by frequency doubling"; [C] "the flash rate increases to notify the operator"; [B] S9.3.6 failure indication. | Interpretation, directly supported by the three sources. |
| 20 | L6 "**Put in an LED that draws too little**," | [C]: "Replacing an incandescent turn signal lamp with an LED replacement lamp **reduces operating wattage**"; [A] threshold is a current threshold / minimum lamp load 1 W (p.1, p.6). | No LED wattage is claimed. |
| 21 | L6 "**and a good bulb reads as dead.**" | [C]: the reduced wattage "could be misinterpreted by the vehicle as a lamp failure, triggering 'Hyper-Flash' mode". | "could be" — the film shows the example; not every LED retrofit triggers it. |
| 22 | L7 "**A shunt. A comparator. An oscillator.**" | [A] Fig. 1: `R3 Shunt 30 mΩ`, `Measuring comparator K1`, `Pulse generator` (OSC pins 4, 5); p.4 "the oscillator frequency is switched…". | These are the three pieces that matter in the story; the chip also holds other blocks. |
| 23 | L7 "**That's the electronic flasher relay.**" | [A] p.1: U643B "is used in **relay-controlled automotive flashers**"; Fig. 1 shows the relay (coil from pin 3, contact in the 49a feed); [C] uses "flasher relay" / "LED Rated flasher relay". | A classic relay-controlled electronic flasher; many modern cars put this function in a body control module. |
| 24 | L7 "**All it takes to set it off is...**" | [A] p.4: the outage of **one** lamp crosses the 2.7 A threshold → frequency doubling. | The loop shows one filament snapping (the example failure). |

## Worked out from the sources' numbers, printed in none of them

| Line | Statement | Arithmetic |
|---|---|---|
| L4 | "about a tenth of a volt across it" | 3.5 A × 0.030 Ω = 0.105 V |
| L4 | "one bulb, half that" | 1.75 A × 0.030 Ω = 0.0525 V (= 105 mV / 2) |
| L5 | "81 millivolts — 2.7 amps" | 0.081 V / 0.030 Ω = 2.7 A (= [A]'s own R3 = 81 mV/2.7 A = 30 mΩ) |
| L5 | "right in the middle" | (3.5 + 1.75) / 2 = 2.625 A ≈ 2.7 A; [A] wording "in the middle of the current range" |
| L1/L5 | "more than twice as fast" / "2.2 times as fast" | f2 = 2.15–2.3 × f1; typ. 2.2 × f1 |
| animation only | normal about 1.5 Hz → fast about 3.3 Hz (2.2×) | design choice for the pulse clocks — **not spoken**; the datasheet fixes the ratio, not the rate |

## Said, and not claimed

- **`more than twice as fast` / `2.2×`** — the Atmel U643B datasheet: oscillator frequency on lamp outage f2 ≈ 2.2 × f1; electrical characteristics give f2 = **2.15–2.3 × f1**. The film's card is the typical 2.2×; "more than twice" states the range honestly. **Not claimed:** that every car's hyperflash is 2.2×.
- **`one bulb is out, and the car is telling you`** — US FMVSS 108 **S9.3.6** requires a lamp failure to be indicated by the turn-signal pilot indicator by "steady on", "steady off", or "a significant change in the flashing rate" (with an exception for certain variable-load flashers on wide vehicles/trailers). Frequency doubling is one permitted way (and the U643B's way). **Not claimed:** that every car doubles its blink rate; modern body-control-module cars may show a message or a steady lamp instead.
- **`Two 21-watt bulbs at twelve volts draw 3.5 amps` / `One dies — 1.75`** — the U643B application example (datasheet p.4): "Nominal current of 2 lamps: 2 × 21 W/(VS = 12 V): Ilamp = 3.5 A"; "Nominal current of 1 lamp: 21 W/(VS = 12 V): Ilamp = 1.75 A". **Not claimed:** these are every car's bulb wattages. The Figure 1 application circuit also shows a 5 W lamp per side — the film counts the two 21 W lamps only, as the datasheet's own calculation does.
- **`The other still shines`** — the two 21 W lamps sit in parallel across 49a → ground (U643B Figure 1); opening one filament leaves the other lamp powered (that is exactly the "outage of one lamp" case the detector is designed for).
- **`30-milliohm shunt`** — datasheet cover: "Flasher IC with 30-mΩ Shunt"; p.4: "R3 = 81 mV/2.7 A = 30 mΩ"; Figure 1: `R3 Shunt 30 mΩ`.
- **`about a tenth of a volt across it — one bulb, half that`** — **derived** (Ohm's law on the datasheet's own numbers): 3.5 A × 30 mΩ = 105 mV ≈ 0.1 V; 1.75 A × 30 mΩ = 52.5 mV = half. The datasheet prints the 81 mV reference, not these two values.
- **`trips at 81 millivolts — 2.7 amps, right in the middle`** — datasheet p.4: comparator K1 reference voltage typ. 81 mV (VS = 12 V); "We recommend setting the detection threshold in the middle of the current range: Ioutage ≈ 2.7 A"; 81 mV / 30 mΩ = 2.7 A (midpoint of 1.75 and 3.5 is 2.625 A). Electrical characteristics: control-signal threshold at VS = 12 V = 76 / 81 / 87 mV (min/typ/max).
- **`The oscillator runs 2.2 times as fast`** — datasheet p.4 (pins 4 and 5): "In case of a lamp outage (see Pin 7) the oscillator frequency is switched to the lamp outage frequency f2 with f2 ≈ 2.2 × f1." (Duty cycle: normal 50 %, outage 40 % bright phase — **not spoken**; the animation uses 40 % for the fast pulse and 50 % for the normal clock, per the datasheet.)
- **`the arrow races with it`** — FMVSS 108 **S9.3.2**: "The indicator must consist of one or more lights flashing at the same frequency as the turn signal lamps." (Green inside the vehicle, S9.3.4.1.) The film shows the dash arrow as the pilot indicator.
- **`But it never checks the bulb`** — datasheet p.4 pin 7: "The lamp current is monitored via an external shunt resistor R3 and an internal comparator K1…"; "Comparator K1's reference voltage is matched to the characteristics of filament lamps". No filament-sensing path exists in the application circuit. What it does check, the current, is the next line's first sentence.
- **`Put in a brand new LED, and it can race just the same`** — the same SYLVANIA FAQ as below: an LED replacement lamp "could be misinterpreted by the vehicle as a lamp failure". **Not claimed:** that every LED does it ("can"), or that the LED is at fault: it is new and it works.
- **`Put in an LED that draws too little, and a good bulb reads as dead`** — SYLVANIA Load Equalizer FAQ: "Replacing an incandescent turn signal lamp with an LED replacement lamp reduces operating wattage and could be misinterpreted by the vehicle as a lamp failure, triggering 'Hyper-Flash' mode." The film says "draws too little" (the datasheet's threshold is current-based; minimum lamp load for flasher operation 1 W). **Not claimed:** that every LED retrofit does this, or any LED wattage.
- **`That's the electronic flasher relay`** — the U643B is "used in relay-controlled automotive flashers" (datasheet description); the film's cutaway is a classic relay-controlled electronic flasher (chip + shunt + relay) as in the datasheet's Figure 1 application circuit. **Not claimed:** that every car has a separate replaceable flasher relay (many modern cars put this function in a body control module).
- **Not claimed:** "hyperflash" as a technical term (never spoken); any specific car model; any flash rate in Hz (the animation's 1.5 Hz / 3.3 Hz clocks are design choices, not spoken); that the failure is always a broken filament (wiring/ground faults can do it too — the film shows a filament break as the example); the 5 W lamp; duty cycle; the chip part number (no "U643B" on screen); that the dashboard arrow is the turn-signal lamp itself.

## Left out

- **"The bulbs are outside, out of sight. All you see is the arrow. So how does the car know?"** — line 2 of take 1. True ([B] S9.3.1, S9.3.2), and five seconds without anything new; taken out on 2026-12-29 for what the circuit does and does not check. Line 6's "It never checks the bulb — only the current." went with it, said in line 2 now.
- **"2.2 times faster"** — take 1's wording of line 5. The datasheet's f2 ≈ 2.2 × f1 is "2.2 times **as fast**".
- **"Every turn signal doubles its speed when a bulb dies."** — rejected universal wording. [B] S9.3.6 allows "steady on", "steady off" or a "significant change in the flashing rate", and exempts certain variable-load flashers; modern BCM cars can behave differently.
- **"2.2× is the law"** — the regulation says a *significant change*; **2.2× is the U643B's typical** frequency ratio ([A]).
- **"Hyperflash" as a technical term in the narration** — never spoken (it is an aftermarket term, [C]); the script says "the fast blink".
- **"Every LED retrofit triggers hyperflash"** — [C] says "could be misinterpreted"; no LED wattage claimed.
- **5 W lamp in Figure 1** — present in the datasheet circuit but not part of the datasheet's 3.5 A / 1.75 A example calculation; not counted or shown in the film's lamp pair.
- **Duty cycle 50 % → 40 % (bright phase)** — true ([A] p.4) and used for the animation clocks; **not spoken** (would be a spec list).
- **Normal flash rate in Hz** — not printed in [A] (f1 depends on R1·C1); the film's 1.5 Hz normal clock is an animation choice, never spoken.
- **SAE J945 / other standards** — not read this session → not used.
- **The earlier research note's phrasing** (e.g. "3.5 A → 1.75 A" card) — used only after re-verification against [A] today.
- **"the dashboard arrow is the turn signal lamp"** — not claimed: S9.3.1 makes it a separate *pilot indicator*.

## What the drawing adds

* **The threshold line.** The package put the 81 mV line above both bars. 105 mV is more than 81, so to scale the line lies between the two: with two bulbs the bar stands over it, with one it falls below. The film draws it to scale; the words are the package's.
* **"Right in the middle"** is the datasheet's own wording. 2.7 A lies 54 % of the way from 1.75 to 3.5 A (the exact middle is 2.625 A). The scale is drawn true, so the line stands a little to the 3.5 A side.
* **The blocks.** In the U643B the comparator and the oscillator are inside the chip. The film sets them beside it as two enlarged blocks, so that each can be shown by itself. Their shapes (a triangle, a strip of pulses) are the usual drawing signs.
* **The clocks.** The film's blink rates (about 1.5 and 3.3 a second) are its own choice; only their ratio, 2.2, is the datasheet's. So are the bright shares, 50 % and 40 %.
* **The LED's current** is drawn as a hair beside the one bulb's (0.16 A on its 1.75 A, so that the bar stands at 57 mV, under the line), and no number of it is given.
* **The voltage bar** follows the drawn current on every frame (30 mΩ times it). It is dark until line 4 speaks of a voltage; only the opening, which is also the loop's last picture, has it on before.
* **A broken filament** stands for "one bulb is out". Wiring and bad contacts can do the same.
