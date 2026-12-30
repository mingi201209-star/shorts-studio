"""EP.82's shots and whip cuts for the shared range and shard rules, and what the workflow's plan step may open at all.

  python -m benchmarks.lift_axle.review_request   prints the frames round the cuts and the loop, for a stills request"""

from __future__ import annotations

import json
import math
from pathlib import Path

from benchmarks import review_ranges as RR
from benchmarks import shard_plan

from . import lift_axle_timeline as tl

REVIEW_PATH = "examples/experiments/lift-axle-silent-review.json"
FILM_PATH = "examples/experiments/lift-axle-film-request.json"
REEL_PATH = "examples/experiments/lift-axle-review-reel.json"
STILLS_PATH = "examples/experiments/lift-axle-review-stills.json"
COSTS = Path(__file__).with_name("shard_costs.json")  # absent until a render's shards have been measured
STILLS_JOBS = 20  # stills are dealt into one wave of the runners there are


def kind_of(event: str, film_request: bool, changed: list[str]) -> str:
    """Which one request a run of the workflow is about: "review", "reel", "stills" or "film". The film (hundreds of full-size frames on
    Actions' CPUs) is opened only by a run started by hand with film_request ticked; a push that touches its request stops here, whatever
    else it holds (approval pushes of EP.78 and EP.79 woke 232 such jobs)."""
    kinds = {REVIEW_PATH: "review", REEL_PATH: "reel", STILLS_PATH: "stills", FILM_PATH: "film"}
    known = [p for p in changed if p in kinds]
    if event == "workflow_dispatch":
        if not film_request:
            raise ValueError("A run started by hand renders only the approved film: tick film_request")
        if known != [FILM_PATH]:
            raise ValueError(f"The film's own request must be the last commit's only change, not {known}")
        return "film"
    if event != "push":
        raise ValueError(f"Not a way to start this workflow: {event}")
    if film_request or FILM_PATH in known:
        raise ValueError("A push never starts the film on Actions' CPUs")
    if len(known) != 1:
        raise ValueError(f"One request per push, not {known}")
    return kinds[known[0]]


def cpu_film(allowed: str) -> str:
    """The workflow's EP82_CI_CPU_FILM as its jobs read it: 'allow' only when it is exactly that, 'deny' for anything else."""
    return "allow" if allowed == "allow" else "deny"


def shots() -> dict[str, tuple[int, int]]:
    n = tl.frame_count()
    return {s["label"]: (math.ceil(s["t0"] * tl.FPS - 1e-9), min(n, math.ceil(s["t1"] * tl.FPS - 1e-9)) - 1) for s in tl.segments()}


def whip_partner(f: int) -> int | None:
    """The frame across the cut that lift_axle_overlay.adjacent_picture opens to draw frame f."""
    move = tl.frame_state(f)["fx"]["trans"]
    return move["adjacent"] if move and move["kind"] == "whip" else None


def reel(request: dict) -> dict:
    return RR.reel(request, shots(), tl.frame_count(), whip_partner)


def stills(request: dict) -> list[int]:
    return RR.stills(request, tl.frame_count())


def deal(frames: list[int], jobs: int = STILLS_JOBS) -> list[list[int]]:
    """Stills dealt round into at most `jobs` lists, so that each has its share of the slow ones. A job for every run of frames would be 63 of
    them here, each with its own Blender to fetch and its own scene to build for three or four pictures."""
    k = min(jobs, len(frames))
    return [frames[i::k] for i in range(k)]


def boundary() -> list[int]:
    return RR.boundary_frames(shots(), tl.frame_count())


def plan(path: str, request: dict) -> dict:
    """The plan step's request for a partial review: each job's list of frames, never a film and never the full review."""
    if tl.estimated():
        raise ValueError("The cut still runs on estimated words")
    if path == REEL_PATH:
        r = reel(request)
        runs = RR.runs(RR.frames_of(r["ranges"]) + r["context_frames"])
        jobs = [list(range(a, b + 1)) for a, b in shard_plan.pack(runs, shard_plan.reel_size(runs))]
    elif path == STILLS_PATH:
        jobs = deal(stills(request))
    else:
        raise ValueError(f"Not a partial review: {path}")
    return dict(jobs=jobs, samples=RR.SAMPLES, res_scale=RR.RES_SCALE, film=False)


def shard_ranges(size: int, res_scale: float, samples: int) -> tuple[list[dict], dict]:
    return shard_plan.shard_ranges(COSTS, tl.frame_count(), size, res_scale, samples)


if __name__ == "__main__":
    print(json.dumps({"stills": boundary(), "res_scale": RR.RES_SCALE, "samples": RR.SAMPLES}))
