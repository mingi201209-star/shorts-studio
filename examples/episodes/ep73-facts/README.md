# EP.73 · Why a car clicks when it turns: the CV joint and its boot

A front-wheel-drive car in a slow, tight turn (about 9 mph, wheels at 28°), filmed three times slower than life. The film squeezes the
aging, the lost grease and the wear into seconds. It is an illustration, not how long any one boot or joint lasts.

* [N] [NAPA, Top 5 Noise Symptoms of a Worn CV Shaft](https://napacvaxles.com/wp-content/uploads/2020/05/NAPA-Top-5-Noise-Symptoms-of-a-Worn-CV-Shaft.pdf)
  — read in full: popping or clicking when turning points to a worn or damaged outer CV joint. A humming noise is more often a wheel bearing.
* [M] [Motor, CV Joints & Boots (February 1999)](https://www.motor.com/wp-content/uploads/OESM_CV-JOINTS-BOOTS021999_15.pdf)
  — read in full: "Faulty boots are the most common cause of CV joint failure." The pleats hide cracks, the turning axle throws the grease out,
  and the clamps need checking too. Check "wheel bearings, brakes and struts before assuming CV joint failure."
* [A] [Audi Technical Service Bulletin 37 25 31 / 2074822/2 (January 9, 2025), hosted by NHTSA](https://static.nhtsa.gov/odi/tsbs/2025/MC-11013709-0001.pdf)
  — read (the two technical pages; the rest is warranty text): clicking when pulling away or cornering; a damaged drive shaft boot lets water in and that damages the CV joint.
* [E] [Endurica, boot life study, Rubber & Plastics News (November 3, 2014)](https://s3-prod.rubbernews.com/s3fs-public/RN970571031.PDF)
  — read the passages on failure and cracking: the boot is packed with grease; once it tears, debris enters and grease escapes, "leading first to clicking
  noises while turning, and finally" to complete failure. Cracks start on the outside, in the crease between two segments. One turn of an angled shaft is one flex.
* [G] [GKN Automotive, CV joint basics (2011)](https://www.techtips.ie/GKN-Automotive/cv-joint-basics.pdf)
  — read in full: 64 % of the world's cars are front-wheel drive and another 13 % are four-wheel drive; joints reach up to 50°; six balls is the usual number.
* [U] [US Navy, Basic Machines, constant velocity joints](https://www.tpub.com/basae/118.htm)
  — read in full: a plain universal joint's speed fluctuates at an angle; front wheels turn up to about 30°; the Rzeppa joint has a star-shaped inner
  race, balls, a cage, an outer race and a rubber boot, and the cage holds the balls at half the angle.
* [D] [University of Denver, J. B. Calvert, constant velocity joints](https://mysite.du.edu/~etuttle/tech/cv.htm)
  — read in full: a plain joint's output speeds up and slows down twice a turn; six steel balls in grooves, held in a cage, give equal speed at every angle.
* [J] [JTEKT Engineering Journal 1013E, ball rotation in Rzeppa joints](https://www.jtekt.co.jp/e/engineering-journal/assets/1013/1013e_12.pdf)
  — read the introduction and the section on the joint's make-up: outer race, inner race, cage, six balls; six curved grooves of Gothic arch section.
* [H] [Haynes, checking CV joint boots](https://us.haynes.com/blogs/tips-tutorials/checking-and-maintaining-cv-joint-boots)
  — read the relevant sections: boots hold grease and are kept on by clips; they go dry and stiff; look for cracks in the folds.
* [T] [TrakMotive, clunks and clicks](https://www.trakmotive.com/trakacademy/understanding-customer-clunking-and-clicking-complaints/)
  — read in full: clicking in a turn is usually the outboard joint. Worn engine and transmission mounts can sound alike.
* [R] [NHTSA recall report 21V-939, Honda and Acura (2021)](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V939-1780.PDF)
  — read: "If the front drive shaft prematurely fails, the engine will not provide motive power."
* [F] [NHTSA recall report 17V-301, FCA (2017)](https://static.nhtsa.gov/odi/rcl/2017/RCLRPT-17V301-2165.PDF)
  — read: a front half shaft that breaks or comes out of its seat means a loss of motive power.
* [P] [Project Chrono vehicle model, two driven wheels](https://github.com/projectchrono/chrono/blob/9a6a1ddcd7c7543bcd007f5f416e6ef8e4ca5267/src/chrono_vehicle/wheeled_vehicle/driveline/ChShaftsDriveline2WD.cpp#L73-L102)
  — read for EP.71: an open differential gives both half shafts the same torque, so the free one limits both.

Looked for and could not read: Eaton's open differential page, Counterman's and Quadratec's articles (all refused the request), NTN-SNR's failure
guide (no connection). AA1Car's two pages were read as a cross-check only; they are not a primary source.

| Line and sentence | Basis |
|---|---|
| 1a · This car clicks every time it turns | Staged. N, T, A: clicking in a turn is the outer joint's usual sign. |
| 1b · Something behind the wheel just tore open | Staged. M, E: a torn boot. |
| 2a · On most cars, the engine spins the front wheels through a steel bar | G: 64 % front-wheel drive plus 13 % four-wheel drive. |
| 2b · The half shaft | F uses the name; A says drive shaft. |
| 3a · Those wheels also steer, so the shaft has to bend | U: front wheels turn up to about 30°. The joint bends, not the bar, and the picture shows that. |
| 3b · A simple joint pulses at steep angles | U, D: twice a turn. Shown at 38°, where its speed runs from 0.79 to 1.27 of the input. |
| 4a · Six steel balls in a cage, riding in curved grooves | J, D, G. |
| 4b · They keep both sides at the same speed | U, D. |
| 5a · Those balls need grease | E, H. |
| 5b · A ribbed rubber sleeve seals it in, clamped at both ends | H, M, E. |
| 6a · Every corner flexes that rubber | E. |
| 6b · With age, it cracks right between the ribs | E: in the crease, from the outside. H: dry, stiff rubber cracks in the folds. |
| 7a · The spinning shaft throws the grease out | M. |
| 7b · Water and sand get in | A (water), E (debris), H (dirt). |
| 7c · The grooves wear away | E: excessive wear. |
| 8a · That's the CV joint | J, G. |
| 8b · The clicking usually starts with a torn boot | M: boots are the most common cause of joint failure. E: a tear, then clicking. "Usually", because a joint can also wear out under a whole boot. |
| 9a · Ignore it, and the joint can fail completely | E. |
| 9b · With an open differential, one dead shaft leaves you going nowhere | P for the torque; R and F for the car losing its drive. A locking or limited-slip differential can still pull. |

**Clicking is a common symptom, not proof.** Wheel bearings, brakes, struts and other suspension parts [M] and engine or transmission mounts [T] can sound alike,
so a car that clicks needs a look at the boot and the joint, not a guess.

Dropped for lack of a primary source: any boot life in years or miles and any replacement interval; "the click only ever means a CV joint"; how many clicks a
minute; pitting as the exact cause of the click (E only says excessive wear, so the script says the grooves wear and the pits are the film's drawing of it).
