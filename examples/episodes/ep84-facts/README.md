# EP.84 · Why your windshield knows it's raining: the optical rain sensor

A small blue hatchback without a badge on a street, in the rain and on a dry day, and the sensor behind its mirror: a strip of windscreen in a stand, sawn through, a gel pad under it, a block of two lenses, a lamp, a detector and a circuit board in a black housing that is sawn through too. The shape is a typical one, not one maker's part,
and it is not a service drawing. The light is drawn as an amber beam because nobody can see infrared light; its brightness, its arrows and its pulses are signs, not a measurement. Nothing here was measured, and nothing is a test of any one car.

"Read" below means the page's or document's own text was fetched (2027-01-01, for the episode's source package) and the parts named were read. Where only an excerpt or the abstract was read, it says so. The pages were not fetched again while the film was built.

**The voice of this round** is Andrew (edge-tts, en-US-AndrewNeural, −8 %), recorded by the repository's own capture workflow, run 53107731861 (take 2). Take 1 (run 53106331444) ran to 48.53 s, over this format's 48 s, and is not used (see Left out). The swap to ElevenLabs' Christopher is a separate round: that account was blocked on a payment when this was written. The picture is then
copied (`-c:v copy`) only if the new words fall where these do; otherwise the cuts are timed again.

* [A] [WO 2004/060730 A1, Rain sensor, in particular for a motor vehicle, Robert Bosch GmbH](https://patentscope.wipo.int/search/en/WO2004060730)
  — **Abstract only.** A transmitter and a receiver of light in a measuring section that the windscreen lies in. No number rests on it.
* [B] [US 6,810,729 B2, Rain sensor with a light-conducting body for a motor vehicle, Robert Bosch GmbH](https://patents.justia.com/patent/6810729)
  — read: the abstract, the description and the text to figure 1. "The radiation from the transmitter 20 is directed toward the window pane 12 at an angle of approximately 45°, reflected at least partially on the wettable surface of the window pane 12 depending on the amount of wetting … and sent to the receiver 22"; the body is "adhered to the window pane 12 via a coupling medium 16"; a slight convex arch prevents "air bubbles that can form in the coupling region".
* [C] [US 6,765,631 B2, Vehicle windshield rain sensor, Denso](https://patents.justia.com/patent/6765631)
  — read: the abstract, the background and the embodiment. A light emitting diode, its beam "incident on the inner surface of the windshield glass via a prism", "a photoelectric transducer such as a photodiode"; "the sensor is installed near the rearview mirror installation location".
* [D] [US 2005/0082499 A1, Optical precipitation sensor for monitoring the accumulation of precipitation upon automotive glass](https://patents.justia.com/patent/20050082499)
  — read: the background and the arithmetic. With the glass at n = 1.515 and air at 1, "α = 41.30°"; "An angle 'α' was selected to be 45°"; dry, the light "reflects completely"; "water has a refractive index close to that of glass"; a clear adhesive tape of nearly the glass's index; ambient light desensitises the receiver.
* [E] [EP 0 840 888 B1, Compact moisture sensor with collimator lenses and prismatic coupler, Libbey-Owens-Ford](https://data.epo.org/publication-server/rest/v1.2/publication-dates/20020807/patents/EP0840888NWB1/document.html)
  — read: the claims and the description. "The preferred angle for the light beam 60 to enter the windshield 18 is forty-five degrees. In general, acceptable signals can be generated for an entry angle between forty and fifty degrees"; "the beam is totally reflected"; with moisture "a portion of the light beam 60 is not reflected and passes through the windshield 18".
* [F] [US 5,998,782, Water drop detector on transparent substrate, Nippon Sheet Glass (PDF)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5998782)
  — **Excerpt only.** For glass of n = 1.48 the limits are 42.5° against air and 64.0° against water (1.33); between them the light is held in when it is dry and "will escape to the outside through the water". Adhesive tape of about 1.48.
* [G] [US 6,285,037, Liquid drop detection method and apparatus therefor, Nippon Sheet Glass (PDF)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6285037)
  — **Excerpt only.** The term "total internal reflection"; a design in which the light is turned back many times along the glass.
* [H] [US 6,124,691, Moisture sensor with pre-demodulation gain and high-order filtering, Libbey-Owens-Ford](https://patents.justia.com/patent/6124691)
  — read. "Bright sunlight presents a difficult working environment for an optical moisture sensor": emitters give "a few milliwatts", the sun "roughly 1000 watts of optical energy per square meter". Pulses of a "50-microsecond duration, and are repeated at a frequency of 1200 Hz", an interval of "approximately 833 microseconds"; then demodulation.
* [I] [US 7,507,982 B2, Rain sensor with ambient light compensation, Niles](https://patents.justia.com/patent/7507982)
  — read. "about as much as 90% of the light received by the PD is this outside light component"; the circuit "irradiates a pulse light from an LED"; a band-pass filter and an "outside-light component reducing circuit".
* [J] [US 4,859,867, Windshield moisture sensing control circuit (PDF)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4859867)
  — **Excerpt only.** "separating the steady-state portion of each detector signal due to ambient light from the modulated infrared IR signal".
* [K] [US 6,331,819, Device and method for operating a rain detector (PDF)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6331819)
  — **Excerpt only.** The ambient part of the signal is "virtually eliminated" in a first interval, the lamp's own light is read in the next.
* [L] [US 6,603,137, Differential imaging rain sensor](https://patents.justia.com/patent/6603137)
  — **Excerpt only.** Pictures with and without the lamp's pulse, subtracted. This one is a camera: see "It's not a camera" below.
* [M] [US 2023/0296431 A1, Vehicle rain sensing using modulated infrared transmission (PDF)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/20230296431)
  — **Excerpt only.** Pulses at pseudorandom times, and a receiver that is active only for a specified period.
* [N] [EP 0 774 657 A2, Liquid detection method and device therefor](https://data.epo.org/publication-server/rest/v1.2/publication-dates/19970521/patents/EP0774657NWA2/document.html)
  — **Excerpt only.** Glass 1.52 and water 1.33: the limit is "about 62 deg."; below it the light is "reflected not totally but partially".
* [O] [Renesas, application note AN-CM-219, IR Windshield Rain Sensor](https://www.renesas.com/en/document/apn/cm-219-ir-windshield-rain-sensor)
  — **Excerpt only.** "the light beam is injected to the glass at an angle of 45°"; pulses at one percent duty; a constant light "could be used".
* [P] [HELLA, Comfort and safety: functions of rain and light sensors](https://www.hella.com/partnerworld/us/News-Page/Light-sensor-rain-sensor-functions-43497/)
  — read. It "sits discreetly hidden behind the blackened area of the windshield, at the level of the rear-view mirror"; "If the pane is dry, it reflects the infrared light almost completely"; wet, "the infrared light escapes from the front pane as a result of the refraction caused"; "various wiping frequencies up to continuous wiping in heavy rain".
* [Q] [Hamamatsu Photonics, Automatic wiper](https://www.hamamatsu.com/us/en/applications/automotive/automatic-wiper.html)
  — read. An infrared LED and a silicon photodiode; "less infrared light strikes the Si photodiode" when there are raindrops; heavy rain told from light rain by the amount of light, "in order to automatically control the speed of the wiper".
* [R] [ams OSRAM, Automotive rain light tunnel sensing](https://ams-osram.com/applications/automotive-mobility/rain-light-tunnel-sensing)
  — read. An infrared LED "located just behind the rear-view mirror". It says the dry windscreen "reflects 100 % of this NIR light back": not used (see the table of contradictions).
* [S] [Pilkington, Martin's ADAS Blog: Chapter 6, Rain Light Sensor](https://natchnieniszklem.pilkington.com/en-us/pilkington/united-states-and-canada/news/articles/agre_adas_chapter-6-rain-light-sensor)
  — read. "almost completely reflected"; with drops "a part of the emitted light is refracted away"; "If very little light gets back to the sensor this means that the windscreen is very wet"; "When replacing a windscreen, it is essential to ensure that no large air bubbles remain between the sensor and the windscreen"; bubbles are to be massaged or brushed out.
* [T] [RAA, How windscreen rain sensors work](https://samove.raa.com.au/how-do-windscreen-rain-sensors-work/)
  — read. An angle at which "the glass becomes a mirror"; "To ensure there's no air between the sensor module and the windscreen … the sensor sits on a gel pad". Its sentence that infrared "isn't affected by other light sources, such as the sun" is contradicted by [D], [H] and [I] and is not used.
* [U] [AGRR magazine, Bob Beranek, Prepping a Windshield with a Rain Sensor, 2015](https://beranek.agrrmag.com/2015/11/prepping-a-windshield-with-a-rain-sensor/)
  — read. "If there are any bubbles or other debris between the lens surface and the glass surface, the sensor will not operate properly because condensation can occur causing drops of water that will be detected by sensor. This leads to a malfunction."
* [V] [Nissan, 2024 Juke owner's manual, Rain sensor](https://www.nissan.co.uk/owners/car-repair/car-owner-manual/manuals/iom/juke/0f16/e1/2024/rain-sensor-where-fitted-1.shtml)
  — read. The sensor is "in front of the rear view mirror"; the wipers "may operate unexpectedly when dirt, fingerprints, oil film or insects are covering the windscreen of the rain sensor location".
* [W] [Kia, 2026 owner's manual, AUTO control](https://ownersmanual.kia.com/full_webhelp/CV1/2026/en_US/topics/t00168.html)
  — **Excerpt only.** In a car wash "The wiper may operate and be damaged if the switch is set in the AUTO mode".
* [X] Trade pages and one owner's account of a dry screen being wiped: [Suncoast Auto Glass](https://suncoastautoglass.com/rain-sensor-windshield-replacement/), [Skyview Auto Glass](https://www.skyviewautoglass.com/answers/what-is-a-rain-sensor-gel-pad/), [a Mach-E owner, 2023](https://www.macheforum.com/site/threads/after-new-windshield-replacement-automatic-windshield-wiper-behaving-differently.29818/)
  — read. "Old or wrong gel pad / air bubble → Wipers fire on a dry windshield"; "Air trapped under a bubbled or reused pad scatters the sensor's infrared light, so automatic wipers run dry or never trigger." **Second-hand:** they only stand beside [S] and [U].
* [Y] [Hoffer Products, focus 2026-05 (PDF)](https://hoffer-products.com/sites/default/files/focus/focus_202605_en.pdf)
  — **Excerpt only.** Background: air bubbles between sensor and glass in its list of faults.
* [Z] Robert Bosch GmbH (ed.), *Bosch Automotive Electrics and Automotive Electronics*, 5th ed., 2007, the section "Rain/light sensor"
  — the section was read. Light is "reflected on the outer boundary layer (glass/air) (total reflection)"; with moisture "a part of the light is coupled out as a function of the droplet size and number, which attenuates the return signal".
* [PH] [Poly Haven, licence](https://polyhaven.com/license)
  — read. The film's skies and scans are CC0.

## Every sentence

| Line | Rests on |
|---|---|
| 1a · On a rainy day, these wipers sweep by themselves. | [P], [Q] and [V]: wipers that are switched on by the sensor. "These" are the film's own car's |
| 1b · What's behind the mirror? | [P] "at the level of the rear-view mirror"; [R] "just behind the rear-view mirror"; [C] near its place; [V] "in front of" it, seen from the seat |
| 2a · It's not a camera. | [B], [C] and [Q]: a lamp, a lens block and a photodiode. It says what this part is, not that a car has no camera there; [L] is a rain sensor that is one |
| 2b · It fires infrared light into the glass at 45 degrees. | [B] "at an angle of approximately 45°", and the card names it; [E] forty-five preferred, forty to fifty possible; [D] 45° selected; [O] 45° |
| 3a · Dry, the glass mirrors it straight back to a photodiode. | [B] "totally-reflected"; [E] "the beam is totally reflected"; [D] "reflects completely"; [P] and [S] "almost completely"; the photodiode [C], [Q] |
| 4a · Rain breaks it: water bends light like glass, pushing the trapping angle from 41 to 62 — 45 no longer works. | [D] water's index is "close to that of glass", 41.30° at n = 1.515; worked out below, 61.6° against water; [N] "about 62 deg."; [F] between the two limits the light escapes through the water; [P] it "escapes … as a result of the refraction" |
| 5a · Less light returns: more drops, faster wipers. | [S] very little light means very wet; [Z] by "droplet size and number"; [Q] the wiper's speed from the amount of light; [P] "various wiping frequencies up to continuous wiping" |
| 6a · Sunlight? | the question of 6b |
| 6b · Nine in ten photons hitting the detector can be sunlight. | [I] "about as much as 90% of the light received by the PD"; one design, so the line says "can be" and the card "ONE DESIGN"; [H] a few milliwatts against the sun's 1000 W/m²; [D] |
| 6c · So the LED pulses, and the chip listens only for its own pulse. | [I] pulse light, a band-pass filter, a circuit against outside light; [H] pulses and demodulation; [J], [K] and [M]; other ways exist: [O] |
| 7a · Air is the last trap: a gel pad presses every bubble out. | [B] the coupling medium, and air bubbles in the coupling region; [S] no large air bubbles may remain, they are pressed out; [T] the gel pad keeps air out; [U] |
| 8a · That's total internal reflection. | [G] the term; [D], [E], [B] and [Z] "total reflection" |
| 8b · That's the optical rain sensor. | [C] "an optical rain sensor"; [P] and [Q], the name |
| 9a · After a new windshield, a trapped bubble fakes rain — wipers sweep on a dry day, just like on a rainy day… | [S] bubbles after a windscreen is replaced; [U] with bubbles the sensor detects what is no rain; [V] wipers that "may operate unexpectedly"; [X] "Wipers fire on a dry windshield", second-hand. The last words are the film's own loop into 1a |

## Worked out here

No source prints these; anybody can check them.

* Glass against air: asin(1 / 1.515) = 41.30°, the card's 41.3° and the narration's 41. [D] prints the same number.
* Glass against water: asin(1.333 / 1.515) = 61.6°, the card's 61.6° and the narration's 62.
* 45° is 3.7° over the first limit (held in) and 16.6° under the second (let out).
* Light at 45° in the glass goes on at 53.5° in water. Against a flat face of the water it would be held once more (48.6°); a drop's face is round, and the film's light leaves through its side.
* 50 µs × 1,200 Hz = 6 % of the time, one pulse in 833 µs ([H]). On the screen the lamp flashes three times a second, some four hundred times slower: a real pulse could not be seen, nor its way through the glass.
* At an air gap under the pad the light does not even leave the lens block: it meets the gap at 44.4°, and a plastic of n = 1.53 holds it from 40.8° on. So F1 draws the light lost at the gap, not in the glass. The block's 1.53 and the gel's 1.41 are the film's own values for a clear plastic and a clear gel; no source here names them, and no line says them.

## Where the sources disagree

| Point | They say | The film |
|---|---|---|
| the beam's angle | about 45° [B]; 45° preferred, 40 to 50° possible [E]; 45° chosen [D]; 45° [O] | 45° with `BOSCH · US6810729B2` on the card; not that every sensor has exactly 45° |
| the limit against air | 41.30° at n = 1.515 [D]; 42.5° at 1.48 [F] | 41.3°, and the card says between which two materials |
| the limit against water | 64.0° at 1.48 [F]; "about 62" at 1.52 [N]; 61.6° at 1.515 and 1.333 (worked out) | 61.6°, the same card |
| how much a dry pane returns | "100 %" [R]; "almost completely" [P] [S]; "totally reflected" [B] [E] | "mirrors it straight back"; no percentage |
| the wavelength | 700 to 780 nm [G]; 880 [L]; 940 [D]; 850 and 940 nm parts [R] | "infrared light"; no number anywhere |
| does sunlight matter | "isn't affected" [T]; 90 % of the light is from outside [I], a difficult environment [H], the receiver is desensitised [D] | the patents' side: line 6 is there because of it |
| how the lamp is pulsed | 50 µs at 1,200 Hz [H]; one percent duty, or constant light [O]; pseudorandom [M] | "pulses"; the numbers stand on the card with their patent |
| where the light goes in a drop | "has to pass through the raindrops" [Q]; "refracted away" [S]; "coupled out" [Z] | it bends out through the drop; nothing is absorbed |
| how a sensor is built | one reflection at the outer face [B] [C] [E]; many along the glass [G]; a camera [L] | the first kind |
| where it sits | level with [P], just behind [R], near [C], in front of [V] the mirror | behind the mirror, seen from the seat |
| what joins it to the glass | a coupling medium [B]; clear adhesive tape [D] [F]; a gel pad [S] [T] [U] | a gel pad |
| how a bubble fakes rain | water condenses in it [U]; it scatters the light [X] | the light is lost at a bubble as at a drop; the card says only what the picture shows, "BUBBLE = FAKE RAIN", "LESS LIGHT COMES BACK": no measured equality with a drop, and it rests on [X] and [U] |

## What the picture adds

The film's own choices, not anybody's figures: how much light is left after one, two and three drops and with a bubble under the pad (the sources say "a part"); the size, number and place of the drops and bubbles; the strip chart, which has strokes and no numbers; the counter with ten beads, nine orange and one amber, for "nine in ten"; the
orange dots for the sun's light; the windows in which the chip listens; the cut's stand and its two jaws; the two springs that press the sensor on; the black box under the mirror with two round lenses side by side, as the street sees it; 43 wiper cycles in the film, 1.11 s each, and in D2 twice that speed.

The red glow marks a fault (the air gap, the bubble). Nothing in a real sensor glows.

## Left out

* Two changes of the package's script, because take 1 ran to 48.53 s, over the 48 s of this format: "After a windshield replacement" became "After a new windshield", and "a clear gel pad" became "a gel pad". Pauses inside a line are cut to 0.10 s, one in line 9 to 0.06 s (`benchmarks/rain_sensor/build_audio.py`).
* The package's list had "are sunlight" before the gel pad's change. It was left out of its turn: [I] is one design, and "can be" says so.
* That every car has a rain sensor, or every windscreen a black pad; any make or model.
* "100 %" of the light; any wavelength; 45°, 41.3° or 61.6° as every car's numbers; 1,200 Hz or 50 µs as every sensor's.
* That water absorbs the light, or that the sensor sees a drop: it measures the light that is missing.
* That every new windscreen brings a bubble, or that every bubble starts the wipers ([X]: "run dry or never trigger").
* A law between the light and the wipers' speed, or a rain rate.
* Small bubbles that leave by themselves after a day or two, and a sensor that has to be set up anew [S]: true, cut for length, and the film gives no advice on repairs.
* Car washes and ice [V] [W] [P]; lights, windows and roofs that the same part may also control [Z]; the first car to have one in 1994 [P].
* The black band and its dots round the sensor: EP.56.
* That a windscreen is two panes with a clear film between them: the cut shows one pane, 5 mm thick, as in [F].
* Four measuring paths side by side [B]: the cut shows one.
