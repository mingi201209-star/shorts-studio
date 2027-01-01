"""EP.84's shots for the shared range and shard rules: what the workflow's plan step asks for. (Every cut is a plain one: no frame needs its neighbour's picture.)

  python -m benchmarks.rain_sensor.review_request   prints the frames round the cuts and the loop, for a stills request"""

from __future__ import annotations

import json
import math
from pathlib import Path

from benchmarks import review_ranges as RR
from benchmarks import shard_plan

from . import rain_sensor_timeline as tl

REEL_PATH = "examples/experiments/rain-sensor-review-reel.json"
STILLS_PATH = "examples/experiments/rain-sensor-review-stills.json"
COSTS = Path(__file__).with_name("shard_costs.json")  # absent until a render's shards have been measured
STILLS_SHARD = 31  # the full silent review's own shard


def shots() -> dict[str, tuple[int, int]]:
    n = tl.frame_count()
    return {s["label"]: (math.ceil(s["t0"] * tl.FPS - 1e-9), min(n, math.ceil(s["t1"] * tl.FPS - 1e-9)) - 1) for s in tl.segments()}


def reel(request: dict) -> dict:
    return RR.reel(request, shots(), tl.frame_count(), lambda f: None)


def stills(request: dict) -> list[int]:
    return RR.stills(request, tl.frame_count())


def dive() -> list[int]:
    """The second shot's way into the sensor and the hidden cut inside it, which the list of shots does not know: every fourth frame, and two either side."""
    first, last = shots()[tl.DIVE_SHOT]
    cut = math.ceil(tl.opens() * tl.FPS - 1e-9)
    return sorted(set(range(first, last, 4)) | set(range(cut - 2, cut + 2)))


def boundary() -> list[int]:
    return sorted(set(RR.boundary_frames(shots(), tl.frame_count())) | set(dive()))


def plan(path: str, request: dict) -> dict:
    """The plan step's request for a partial review: the jobs' frames, never a film and never the full review."""
    if tl.estimated():
        raise ValueError("The cut still runs on estimated words")
    if path == REEL_PATH:
        r = reel(request)
        runs = RR.runs(RR.frames_of(r["ranges"]) + r["context_frames"])
        jobs = shard_plan.pack(runs, shard_plan.reel_size(runs))
    elif path == STILLS_PATH:
        jobs = shard_plan.pack(RR.runs(stills(request)), STILLS_SHARD)
    else:
        raise ValueError(f"Not a partial review: {path}")
    return dict(jobs=jobs, samples=RR.SAMPLES, res_scale=RR.RES_SCALE, film=False)


def shard_ranges(size: int, res_scale: float, samples: int) -> tuple[list[dict], dict]:
    return shard_plan.shard_ranges(COSTS, tl.frame_count(), size, res_scale, samples)


if __name__ == "__main__":
    print(json.dumps({"stills": boundary(), "res_scale": RR.RES_SCALE, "samples": RR.SAMPLES}))
