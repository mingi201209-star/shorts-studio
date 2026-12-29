"""EP.80's shots and whip cuts for the shared range and shard rules: what the workflow's plan step asks for.

  python -m benchmarks.hyperflash.review_request   prints the frames round the cuts and the loop, for a stills request"""

from __future__ import annotations

import json
import math
from pathlib import Path

from benchmarks import review_ranges as RR
from benchmarks import shard_plan

from . import hyperflash_timeline as tl

REEL_PATH = "examples/experiments/hyperflash-review-reel.json"
STILLS_PATH = "examples/experiments/hyperflash-review-stills.json"
COSTS = Path(__file__).with_name("shard_costs.json")  # absent until a render's shards have been measured
STILLS_SHARD = 6  # frames a job of a stills request: the opening's first second in four jobs, not one of 24 frames


def shots() -> dict[str, tuple[int, int]]:
    n = tl.frame_count()
    return {s["label"]: (math.ceil(s["t0"] * tl.FPS - 1e-9), min(n, math.ceil(s["t1"] * tl.FPS - 1e-9)) - 1) for s in tl.segments()}


def whip_partner(f: int) -> int | None:
    """The frame across the cut that hyperflash_overlay.adjacent_picture opens to draw frame f."""
    move = tl.frame_state(f)["fx"]["trans"]
    return move["adjacent"] if move and move["kind"] == "whip" else None


def reel(request: dict) -> dict:
    return RR.reel(request, shots(), tl.frame_count(), whip_partner)


def stills(request: dict) -> list[int]:
    return RR.stills(request, tl.frame_count())


def boundary() -> list[int]:
    return RR.boundary_frames(shots(), tl.frame_count())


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
