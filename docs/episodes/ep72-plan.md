# EP.72 · Why Cars Have Blade Fuses ⚡

**First frame** — a spark at the return tab beneath the headlight. “One spark, and your headlight goes dark?”

A single headlight fails in an instant. In a cutaway, a strand of metal melting is both a failure and the reason the rest of the harness survives. The earlier seatbelt episode already depicted the pretensioner taking up slack, followed by the load limiter. The playbook catalogue, series plan and episodes 65–71 have no headlight short cleared by a sacrificial blade link. The pawl, mudflap, truck turn, air brake chamber, brake squeal, hood catch and differential use different mechanisms.

[Script](../../examples/episodes/ep72-audio/plan.json) · [Sources](../../examples/episodes/ep72-facts/README.md) · [Copy](../../examples/episodes/ep72-publish-kit/README.md)

## Edit

| Cut | Problem and response | Visible evidence |
|---|---|---|
| A | The light goes out | The bolt and steel tab stay lit by the shop as the projector dies. |
| B | You switch it back on in a replay | Blue bands travel along the conductor to the lamp. |
| C | A steel edge lies under the wire | The jacket rests on the edge. A band of red separates copper and steel. |
| D | Vibration wears the jacket away | The harness slides, the opening widens, copper touches the edge and arcs. |
| E | Current takes a shortcut | The illuminated path turns down the grounded tab and brightens. |
| F | Without protection, the wire heats | The jacket draws back. The wire glows like a toaster. |
| G | Can you interrupt the current first? | Reverse the damage, then start the heat ramp again. |
| H | A sacrificial link opens | Show the whole part on its naming line. Push in on the neck as it separates, leaving a dark gap. |
| I | The lamp goes out and the wire survives | The exposed patch remains. Repeat the part name and loop to the arc. |

[Andrew take](https://github.com/mingi201209-star/shorts-studio/actions/runs/50567962398), 140 words in 46.196 s, 24 shots, 1,109 frames at 24 fps. First sound 0.060 s. First naming line 35.441 s. Sting on “blade”. Two exemptions cover the toaster joke and the question that sets up the reveal. All eleven cards have timed witnesses.

## Review log

- [First still](https://github.com/mingi201209-star/shorts-studio/actions/runs/50568841924) failed. At “vibration” the jacket reached only 49.3% visibility. The CI sheet process also lacked NumPy. Rebuilt the sheet from the original panels. Opened the cutaway wide over the wire and used a narrow inspection slot over the jacket. Kept the fault visible after the fuse opens, added the grille and grip details and increased contrast in the flow bands. Run the episode timeline in the shared preparation step to supply NumPy.
- [Still 2](https://github.com/mingi201209-star/shorts-studio/actions/runs/50569704157) passed all six gates, including A/B, with 101 clip/contact frames. The jacket reached 77% at frame 358. The two-line caption zone overlapped 4% of the reveal. The text proof also showed the large card across the link. Raised the cards, reframed both product views, adjusted the loop and kept every shot within 3.3 seconds.
- [Still 3](https://github.com/mingi201209-star/shorts-studio/actions/runs/50570513407) at f1fb6b64 passed the automatic checks including 101 clip frames, QUALITY and 35 claims. **Silent review rejected**. The conductor and fuse shell were incorrectly treated as supports. The jacket retracted cleanly and the gap opened early. The fourth pass seats the wire and holder, changes the link geometry on “breaks”, forms a pendant drop, and reroutes current on “short”. Fresh silent approval is required.
- [Still 4, first attempt](https://github.com/mingi201209-star/shorts-studio/actions/runs/50583750382) passed contact, hook, framing, A/B and QUALITY. The clipping check flagged the jacket and tab at 358, 360, 384, 387, 388 and 408. Moved the transition to full jacket thickness outside the inspection section and added a tangency regression test. Extended both holder leads beyond frame, rounded the molten tips and reduced the hot link's reflection.
- [Still 4, revision 2](https://github.com/mingi201209-star/shorts-studio/actions/runs/50584601790) at 1ff33f1 passed all six checks, including A/B, 104 clip/contact poses and QUALITY. Inspected all 16 four-view sheets. The wire stays seated and both leads run out of frame. The frame 929 link was still pale because the wear nodes drive the final base colour. Moved the hot tint upstream of wear, increased the saturation of the initial bypass pulse and varied the scrape marks.
- [Still 4, revision 3](https://github.com/mingi201209-star/shorts-studio/actions/runs/50585392414) at 547bc8d passed all gates. All 104 checked poses were seated and clear. A/B passed, 32-sample QUALITY had no shortfalls at 270×480 and all 16 key frames had a hero. Reviewed the four-view sheets. Frame 466 has a blue return path under the exposed conductor, 687 has two pendant tips, 929 is orange and continuous and 987 shows both ends with room on either side. Await a fresh Level C decision before preview or delivery.
- [0.5× silent review after Still 4](https://github.com/mingi201209-star/shorts-studio/actions/runs/50585838737), 356ebd20. All 1,109 poses passed the automatic checks. Claude Code gave **conditional approval only** in the second Level C review. The fuse holder, electrical timing, wire seating and molten drops read correctly. Abrasion still reached the top and the jacket changed shape abruptly between 423 and 424. The gap marker appeared above a closed link. Hold preview and full render until Claude reviews the corrected sequence.
- Still 5 targets continuous wear on the underside and a slit at “gap” before the final recoil at “breaks”. Check 420–427 and 973–990 frame by frame. Also check the lip marker, dying lamp, cool link, cable finish, H2 margins, dielectric highlight and current bands.
- [Still 5](https://github.com/mingi201209-star/shorts-studio/actions/runs/50588686241), b503ebe8. A/B and all six gates passed. Checked 109 poses and inspected 22 four-view sheets. The two-line caption reserve reaches the bottom 20% of the tab at 193, well below the contact line. The cold bridge is silver, both ends are in frame at 967, a slit is visible at 973 and the tips have recoiled at 987. The 423→424 maximum jacket step in the geometry test fell to 0.00077 mm. A fresh Level C decision is required.
- [First half-scale pass after Still 5](https://github.com/mingi201209-star/shorts-studio/actions/runs/50589472244) flagged tab-to-jacket overlap during early melt and rewind at 678–682 and 784–791. Retract the thin residual web only after the conductor lands, keeping the upper radius and contact handover unchanged. Added a clearance regression along both shoulders and sampled 679 and 786 in the revised still check. Re-render all review probes and scans with the new scene hash.
- [Still 5, revision 2](https://github.com/mingi201209-star/shorts-studio/actions/runs/50590331124), 11a7f2b5. All six gates including A/B and QUALITY passed. Inspected 24 four-view sheets, including 679 and 786. All 111 clip/contact probes passed. Rebuild the full set of silent probes and scan all 1,109 poses before requesting another Level C verdict.
