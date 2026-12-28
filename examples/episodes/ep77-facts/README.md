# EP.77 · Why a car does not stall in Drive: the torque converter

A three-element torque converter sawn in half on a garage floor, its wheels pulled apart beside it, a plate clutch with an axle, a ship's propeller and a steam turbine for 1905, and a few dials and bars. The shape is a typical car's, not one maker's
part. The wheels are drawn in slow motion. The dials and the bars show the sources' numbers; nothing here was measured, and nothing is a test of any one car.

"Read" below means the page's or document's own text was fetched (2026-12-27, for the episode's source package) and the parts named were read. Anything less is said so. The pages were not fetched
again while the film was built.

**The voice of this round** is Andrew (edge-tts, en-US-AndrewNeural, −8 %), recorded by the repository's own capture workflow, run 52206780011 (the corrected lines; the first recording, run 52184084882, is no longer used). The package was written for ElevenLabs' Christopher; ElevenLabs could not be reached
in this round, so the swap to Christopher is a separate round, and every cut has to be timed again on that recording.

* [A] [IEEE Technology Navigator, What Are Torque Converters?](https://technav.ieee.org/topic/torque-converters/)
  — read: the pump on the engine's crankshaft, the turbine on the gearbox's input shaft, a stator between them on a one-way overrunning clutch; torque multiplied "by a ratio of up to 2.5:1 at stall"; the slip lost as heat; a lock-up clutch in virtually all modern ones, above a speed ratio of about 0.9.
* [B] [Li and Sundén, Modelling and measurement of transient torque converter characteristics, Chalmers 2016:74 (PDF)](https://publications.lib.chalmers.se/records/fulltext/245130/245130.pdf)
  — read: sections 2.1.1 to 2.1.3 (pages 3 to 9), the rest not. The two-element coupling and its slip; the stator on its one-way clutch; T_turbine = T_impeller + T_stator; the oil reaching the back of the stator's blades "typically around SR = 0.85"; the lock-up clutch.
* [C] [Ate Up With Motor, Giving Slip the Slip](https://ateupwithmotor.com/terms-technology-definitions/split-torque-lockup-converters/)
  — read: its first 12,000 characters (the slippage problem, the lock-up clutch, the Packard Ultramatic). Why a plate clutch stalls the engine at a stop; 2,500 against 2,375 rpm, 5 %; about 4 % at cruising speeds; the 1949 Packard; 15 and 13 mph.
* [D] [SAE 780100, The 1978 Chrysler Torque Converter Lock-Up Clutch](https://doi.org/10.4271/780100)
  — read: the abstract only, the paper not. A lock-up clutch "in a majority of its passenger cars in the 1978 model year". No line rests on it any more (see Left out).
* [E] [Schaeffler / LuK, Torque converters (PDF)](https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/symposia_1/downloads_11/01_Torque_converters.pdf)
  — read: the introduction and "The Fluid Circuit" up to the axial-space section. Föttinger, Stettin, 1905: a steam turbine's drive for a ship's propeller; the stator turns the flow back into the pump.
* [F] [Scientific American, Marine Propulsion with Turbo-Transformers (1910)](https://doi.org/10.1038/scientificamerican08061910-101)
  — **Excerpt only** (a search result's snippet): a pump driven by the turbine, a water wheel on the propeller's shaft, and stationary channels between them.
* [G] [H. Föttinger, British patent GB190613864A](https://exa.ai/library/legal/patent/q0fn5s7f5ny)
  — **Excerpt only** (the patent's abstract on an index page): the 1905 application, filed 1905-06-23; a closed circuit of pump and secondary turbine, "in certain cases, guide-passages are inserted".
* [H] [Strachan, Reynaud and Taylor, The hydrodynamic modelling of torque converters (PDF)](http://www.waghornswood.net.nz/Manuals_01_18/Vehicles/Allison_Automatic/The_hydrodynamic_modelling_of_torque_converters.pdf)
  — **Excerpt only** (search results' snippets): a fluid coupling passes torque on "without change in torque". A second witness to B, never a line's only basis.
* [P] [Poly Haven licence](https://polyhaven.com/license)
  — read: all its assets are CC0. The sky and the surface scans come from there; `docs/episodes/ep77-plan.md` lists them with their SHA-256.

| Line and sentence | Basis |
|---|---|
| 1a · Put it in Drive. | B 2.1.1: the coupling's slip makes it "possible to keep the engine running while holding the vehicle stationary". |
| 1b · Hold the brakes. | B 2.1.1: "for instance by applying the brakes. At this point the Speed Ratio is obviously zero." |
| 1c · This donut multiplies torque up to 2.5 times — through oil alone. | A: "up to 2.5:1 at stall". C has a real one near it, the 1949 Packard's 2.4:1. B 2.1.1: the wheels work through oil. "Alone" holds while the lock-up clutch is open, as it is at stall. |
| 2a · A clutch can't. | C: once a plate clutch is engaged, both sides turn together at one speed. |
| 2b · Connect the engine straight to the wheels — it stalls when you stop. | C: "If the engine isn't free to turn faster than the driveshaft at rest or extremely low speeds, the engine will stall!" |
| 3a · In 1905, Hermann Föttinger patented a way to link a ship's turbine to its propeller with water. | E: 1905, Dr. Hermann Föttinger, a steam turbine's drive for a ship's propeller. G (excerpt): the patent application, filed 1905-06-23. F (excerpt): a pump driven by the turbine, a water wheel on the propeller's shaft. The line says "patented", not "built" or "fitted". |
| 3b · Drop the guide vanes: a fluid coupling — two bladed wheels facing each other in oil. | B 2.1.1: the two-element coupling, two bladed wheels in one housing, usually with oil; 2.1.2: the stator is what sets the converter apart from it. F, G: the 1905 machine had guide passages. A step of thought, not a date. |
| 3c · Engine turns the pump. | A: the pump is "connected to the engine crankshaft". B 2.1.1. |
| 3d · That's the pump. | A, B: "pump or impeller". |
| 3e · Oil drives the turbine. | B 2.1.1: the driven member; the oil's flow turns it. |
| 3f · That's the turbine. | A, B. |
| 3g · Idle in gear, no stall. | C: it "slips enough to allow the engine to idle with the transmission in gear without stalling". |
| 4a · But a fluid coupling is 1 to 1. | B 2.1.2: amplifying torque is "something that the two-element fluid coupling can not". H (excerpt): "without change in torque". |
| 4b · It can't multiply torque. | B 2.1.2, as 4a. |
| 5a · So add a third wheel — held by a one-way clutch. | A: a stator between them "on a one-way overrunning clutch". B 2.1.2. |
| 5b · It throws the returning oil back into the pump. | A: it "redirects the oil returning from the turbine so that it adds momentum to the pump". E: "reflecting it back into the pump". |
| 5c · That's the stator. | A, B. |
| 5d · Torque out equals torque in, plus the stator's share. | B 2.1.2: T_turbine = T_impeller + T_stator. |
| 5e · Up to 2.5 times at stall. | A: "up to 2.5:1 at stall". |
| 6a · At speed, oil hits the back of the stator. | B 2.1.2: the flow comes to strike "the back-side of the stator blades". |
| 6b · Around 85 percent speed ratio, it spins free — multiplication ends. | B 2.1.2: "typically around SR = 0.85"; above it the stator freewheels and there is no more torque amplification. A: "eventually freewheeling". |
| 6c · But slip stays: say, 2,500 rpm in, 2,375 out. | C's own example, and the line says so ("say"): "if engine speed is 2,500 rpm, the turbine might only turn 2,375 rpm". Not a measurement of this converter. |
| 6d · Five percent, lost as heat. | C: "hydraulic slippage of 5 %", "lost to heat within the operating fluid". A. |
| 7a · So a plate clamps the pump to the turbine. | A, B 2.1.3: the lock-up clutch ties the turbine to the housing, and the housing is the pump's. |
| 7b · No slip. | C: "there is no slip". B 2.1.3: speed ratio 1. |
| 7c · That's the lock-up clutch. | A, B, C. |
| 7d · About 4 percent better fuel economy at cruising speeds. | C: "typically by around 4 % at cruising speeds". |
| 7e · Packard's 1949 Ultramatic was the first production car transmission with one. | C: "the first regular-production automotive application". Buses and rail cars had them before the war (C), so the line says "production car transmission" and nothing says "invented". |
| 8a · But locked at a stop, it stalls the engine. | C: "the engine would stall every time the vehicle came to a halt with the lockup clutch engaged unless the driver shifted to neutral each time". |
| 8b · Packard's let go below 13 mph. | C: it "would automatically disengage if road speed fell below 13 mph", on early Ultramatic Packards. No other car is meant. |
| 9a · Oil spins it. | As 3e. |
| 9b · A stator multiplies it. | As 5b and 5d. |
| 9c · A clutch locks it. | As 7a. |
| 9d · That's the torque converter. | A, B: the three-element torque converter. |

Cards: `2.5× TORQUE` A · `1905` E · `STATOR` A, B · `85%` B · `5% SLIP` C's example · `LOCK-UP CLUTCH` A, B · `1949` C · `13 MPH` C · `TORQUE CONVERTER` A, B.

## Left out

- "Most 1978 Chryslers got one" (D, the abstract only: "a majority of its passenger cars"). It stood in the first script; it is a side fact, so the sentence and its shot are gone.
- That Föttinger's machine of 1905 ran in a ship that year: what is dated 1905 is the patent application (G), so the line says "patented".
- That the fluid coupling was invented in 1905: the 1905 machine had guide passages (F, G, excerpts). The film takes them out as a step of thought.
- That Packard made the first lock-up clutch of all: only the first in a regular-production car (C).
- That every automatic has this converter, or that any one car's multiplies by 2.5. A says "up to", and only at stall.
- The Packard's own 2.4:1 at 1,600 rpm (C): true, not needed.
- The 1948 Buick's 2.25:1: its page (Hemmings, Smooth Operator) could not be read.
- What automatic transmission fluid is made of: not needed.
