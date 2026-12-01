# EP.39 plan: what stops a skyscraper from swaying in a typhoon? (Built to Get Hit part 8)

Owner: "그렇게 해. 몇개 만들어. 디테일을 살리고 재밌게" (2026-11-30). The rules from the first build: the next part's teaser comes with
it, and earlier episodes are not rebuilt (playbook section 10).

## Facts (sources in the publish kit's claims check)
- Taipei 101 hangs a 660-tonne steel ball (41 plates, 5.5 m across) from 8 cables between its 87th and 92nd floors: a tuned mass
  damper. Its pendulum swings at the tower's own sway period.
- Eight hydraulic (viscous) dampers under it turn the swinging into heat.
- It cuts the tower's sway by up to about 40 %; the film says "about a third".
- In August 2015, Typhoon Soudelor swung it about 1 m (more than three feet), its largest recorded movement.
- The damper is a tourist attraction; visitors watch from a gallery (no rides).

## Narration (Bumper, ElevenLabs; 102 words, 34.6 s, 177 wpm; examples/episodes/ep39-audio)
1. What stops a skyscraper from swaying in a typhoon? (frozen first, EP.38's teaser)
2. Near the top hangs a steel ball heavier than three hundred cars.
3. Its cables are just the right length, so it swings in time with the tower.
4. When the wind shoves the tower, the ball lags behind, and its cables tug the tower back.
5. Eight giant shock absorbers under it turn that swinging into heat.
6. That cuts the sway by about a third, so people upstairs don't get seasick.
7. In 2015, a typhoon swung the real one in Taipei more than three feet.
8. And no, they won't let me ride it. I asked.

## Shots (benchmarks/tuned_damper/damper_timeline.py)
| Row | Shot |
|---|---|
| A1-storm / A2-ball (frozen) | The tower's crown in a typhoon at night; inside, the golden ball over its red dampers, Bumper at the rail. |
| B1-cars | A giant balance: the ball on one pan, 300 cars stacked on the other, tipping toward the ball. |
| C1-cables / C2-in-time | The cables measured; x-ray: ball and tower swaying together (sway exaggerated 60x). |
| D1-wind / D2-lags / D3-tug | The gust shoves the tower (arrow); the ball lags; its cables pull the tower back. |
| E1-dampers / E2-heat | The eight red dampers; thermal x-ray: they glow hot. |
| F1-third / F2-seasick | A red ghost tower sways wider than the real one; an office upstairs, a glass of juice barely moving. |
| G1-typhoon / G2-three-feet | The 2015 storm with lightning; the ball's swing marked on the deck. |
| H-not-allowed | Bumper points at the ball, then shrugs. |

## Model (benchmarks/tuned_damper/damper_motion.py)
- Mass ratio 0.25 %, cable 11.55 m (tuned to the tower), the broadband sway cut 30 % (67 % at resonance), the ball's swing 1.0 m,
  347 cars of 1.9 t equal the ball, the office lamp tilts 0.3 degrees. Tests: tests/test_ep39_damper.py.

## The part-nine teaser, in the first build
- EP.40's first line, recorded first and frozen: "What happens when a bird hits a jet engine at full power?"
- EP.40's opening (frames 0-111), CI run 46594075295. The tail is its frames 0-110 with "Subscribe for part nine: what happens
  when a bird hits a jet engine?". EP.40's opening is loud, so its effects sit 2.5 dB lower under the line (series_tail
  --tail-fx-db -2.5); every tail gate PASS. 39.25 s.

## CI result (run 46594923038, 1080x1920, 16 samples)
- Every gate PASS: physics, pace (177 wpm, 26.0 cuts a minute), opening hook, scene alignment, telemetry, visible action, no scene
  text, smoothness, black opening, captions (widest 769 px), audio (-15.2 LUFS, true peak -1.8 dBFS, the lines 9.9 dB over the
  effects). 831 frames, 34.6 s.
- Delivered: ep05-review/EP39-skyscraper-tuned-mass-damper.mp4 (sha256 231ba680...), with part nine's teaser.
