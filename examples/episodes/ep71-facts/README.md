# EP.71 · Why cars have an open differential

An ideal symmetric rear drive unit, equal tire radii, no locking clutch, brake intervention or traction control.
The parking example is a possible outcome at steady wheelspin when resistance exceeds available thrust.
Equal **torque** does not imply equal power. Ignore wheel inertia and internal friction in this comparison.

* [G] [Chevrolet / Jam Handy, Around the Corner (1937)](https://archive.org/details/Aroundthe1937)
  — educational demonstration of turn geometry, the split axle and cross pin, then bevel teeth. Reference only.
* [K] [Project Chrono vehicle model, two driven wheels](https://github.com/projectchrono/chrono/blob/9a6a1ddcd7c7543bcd007f5f416e6ef8e4ca5267/src/chrono_vehicle/wheeled_vehicle/driveline/ChShaftsDriveline2WD.cpp#L73-L102)
  — rotating box and three shafts, ordinary ratio −1, lock disengaged.
* [T] [Project Chrono vehicle model, speed and torque split](https://github.com/projectchrono/chrono/blob/9a6a1ddcd7c7543bcd007f5f416e6ef8e4ca5267/src/chrono_vehicle/wheeled_vehicle/driveline/ChSimpleDriveline.cpp#L58-L130)
  — evaluate differentialSplit at max_bias = 1, so each output gets half the input torque.

| Beat and sentence | Basis |
|---|---|
| 1a–b · Two driven wheels, only one rotating | K, T. Setting one output speed to zero leaves the other at twice carrier speed. |
| 2a · Force the speeds together | K, hypothetical engaged lock. |
| 2b · Outside travels farther | G. Each path length is radius times turn angle. |
| 2c · Scrub | G. Equal rotations cannot cover unequal arcs without slip. |
| 3a · Outside running lane | Same angle and start line, as in G. A geometric analogy. |
| 3b–c · Independent wheels, need to drive both | G, design question. |
| 4a–c · Split shafts, side gears, connection | G, K. One side gear per output. |
| 5a–c · Spider gear meshes with both and orbits | G. Show a cutaway through the pin and teeth. |
| 6a–c · Carrier, straight drive and the turn question | G, K. Zero relative spin when both speeds coincide. |
| 7a–b · Pin rotation and opposite speed changes | G, K. At fixed input speed, left + right = twice carrier. |
| 8a–c · Ice, equal small torque, one spinning | T, K. Slipping contact limits sustainable torque to friction force times radius. Equal torque at the dry tire can be insufficient to move the vehicle. |
| 8d · Parking joke | Imaginary driver's predicament, not a general prediction. |
| 9 · Open differential | G, K, T. Equal bias, unlocked. |
