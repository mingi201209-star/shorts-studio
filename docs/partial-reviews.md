# Partial reviews, cost sharding and the appearance record

EP.72's seven silent reviews each rendered all 1,237 frames (60-70 min in CI), though the last three changed one to three shots.
These tools look at a change sooner. They relax no gate and approve nothing.

**The order: reel → Still check → full silent review.** Only the full review (`ep72-silent-review`) can be approved. Reel and still
frames are never mixed into it or into the film.

None of this has run in CI yet: the film workflow starts only on `ep72-muffler-drain`. The request files below are examples.
**Do not commit one until you want the render**: a merge that carries it starts one.

## A reel of the changed shots

`examples/experiments/muffler-review-reel.json`, one request a push:

```json
{"shots": ["H3-pipe", "I2-seal"], "margin": 12, "samples": 32, "res_scale": 0.5}
```

- `shots` and `ranges` (`[{"frames": "1041-1146"}]`) may both be given; the reel shows their union. At least one is needed.
- `margin` (0-24, 12 if left out) widens the shots only. Shots that meet are merged; ranges that overlap each other are refused.
- `samples` is 32 and `res_scale` 0.5. At most 480 frames are shown: beyond that, use the full review.
- The example shows 1041-1149 and 1170-1217: 157 frames, 6.5 s. Do not pad it to make it longer.
- A whip pan is drawn from the frame across the cut. If the reel does not show that frame it is rendered anyway and listed in
  `context_frames`.

The artifact `ep72-review-reel` holds `ep72-review-reel.mp4` and `ep72-review-reel-report.json` (`"level_c": "partial"`,
`"approval_eligible": false`). Each gate in the report has its `scope`. One that needs frames the reel lacks reads `NOT_EVALUATED`,
never PASS. A gate that can be judged and fails still fails the job.

## Stills, and an early look at the opening and the loop

`examples/experiments/muffler-review-stills.json`:

```json
{"stills": [0, 1, 2, 1055, 1110], "samples": 32, "res_scale": 0.5}
```

`python -m benchmarks.muffler_drain.review_request` prints a request with the frames where a cut or the loop can break: 0-23, the
last nine, and two either side of each cut (149 frames in 31 jobs). Consecutive frames share a job.

The artifact `ep72-review-stills` holds the frames as rendered (no edit layer), a sheet, `ep72-review-stills-report.json` and
`appearance.json`. `preflight` runs `opening_hook` only with all of 0-23 and `loop` only with 0-8 and the last nine; otherwise
`NOT_EVALUATED`. A FAIL there does not fail the job: read it.

## Jobs of equal cost

With `benchmarks/muffler_drain/shard_costs.json` in place, the `plan` step splits the same frames so that the slow close-ups do not
hold the run up. Take the table from a finished render's shards; the artifact lasts 7 days:

```
python -m benchmarks.shard_plan PANELS_DIR benchmarks/muffler_drain/shard_costs.json --run RUN_ID --res-scale 0.5 --samples 32
```

- Commit it **before the Still check** that the review request will name. The review request must be the only change after that
  check, and the film request takes no extra key.
- The equal split stays when there is no table, its frame count differs, a job would take over 120 min, or it is no faster. The
  plan step's log says which (`SHARD_PLAN`).
- Two estimates: 120 s of set-up a job (assumed, not measured), and the time scaled by pixels × samples when the table comes from
  another size.
- **The committed table** comes from EP.72's 7th silent review: run `50751970794`, `res_scale` 0.5, 32 samples, renderer sources
  `921f85b47a6fa4324d4246f9b7c7206541922e79ac93a29fb62720aa776bee3e`, 1,237 frames (16.7 h of rendering) from its 40 shard
  records, extracted on 2026-12-21 at 20:10 KST.
- With it in place the full silent review **and the film's final render** are both split by cost; the final render's times are the
  table's × 8 (4 × the pixels, 2 × the samples). Estimates, not yet measured in CI:

  | Render | Equal split | Cost split | Longest job, equal → cost |
  |---|---|---|---|
  | Full silent review (0.5, 32) | 40 jobs, 62.4 min | 20 jobs, 52.5 min | 39.3 → 52.5 min |
  | Final render (1.0, 64) | 104 jobs, 455.7 min | 100 jobs, 415.7 min | 121.7 → 85.3 min |

- **That a frame is pixel for pixel the same from another shard's start is not proved.** On EP.73's first use, render three or more
  of the same frames from different shard starts and compare them before saying so.

## The Still check's two optional keys

- `"board_shards": N` (2-20) renders the key frames in N jobs and the checks in one more. The `board` job puts them together and
  judges once, by the same rules. A missing, repeated or odd shard FAILs.
- `"stills_only": true` leaves out the checks without rendering. The result reads `판정 아님` and no `ep72-board` is uploaded, so the
  run cannot open a full review. Only an explicit `true` does this; a small `scan_budget` never does.

A request without them is judged as before.

## The appearance record

`benchmarks/appearance_guard.py` writes `appearance.json` beside the Still check's report, the stills and the full review (one frame
a shot). It has no limits and no verdict, and an error is written down as `ERROR`. A limit needs its own approval.

Measured on 2026-12-21 on frames decoded from the silent review videos (H.264, with the edit layer; whole picture, no part box).
Files written in CI measure the raw frames, and grain on the part's box, so compare those with each other rather than with this table.

| Frame | Review | bright (>150) | clipped (≥250) | mean luma | grain strength | grain direction |
|---|---|---|---|---|---|---|
| 1110 H3-pipe | 5 | 0.0013 | 0 | 34.5 | 2.553 | 0.067 |
| 1110 H3-pipe | 6 | 0.0091 | 0 | 42.1 | 2.630 | 0.162 |
| 1110 H3-pipe | 7 | 0.0089 | 0 | 39.4 | 2.525 | 0.134 |
| 1194 I2-seal | 5 | 0.0553 | 0 | 67.1 | 2.406 | 0.216 |
| 1194 I2-seal | 6 | 0.0000 | 0 | 48.9 | 2.342 | 0.027 |
| 1194 I2-seal | 7 | 0.0000 | 0 | 59.0 | 2.399 | 0.066 |
| 713 F1-night | 5 / 6 / 7 | 0.0050 / 0.0050 / 0.0051 | 0 | 30.9 | 2.526 / 2.554 / 2.504 | 0.338 / 0.333 / 0.345 |

- **I2's glare shows:** the bright share fell from 5.5 % to 0 between reviews 5 and 6.
- **The plate that read as wood does not:** over the whole picture its grain is nearly the same in review 6 (not approved) and 7
  (approved). Whether the part's box separates them is not measured.
- **EP.66:** 미측정. Only a phone capture with a title and captions over it was at hand.
