"""How a film's frames are split over CI jobs (no Blender, no numpy): by what each frame cost last time, so that slow close-ups do
not hold a run up, and the still check's board over several jobs.

The cost table is a file of its own, taken from the shards of an earlier render (their `render_seconds`; the artifact is gone after
7 days) and committed before the still check that a review request names. Without a table that fits, the equal split stays.
Splitting changes neither the frames, the size nor the samples. That a frame comes out pixel for pixel the same from another
shard's start is not proved yet: compare three or more frames before saying so (docs/partial-reviews.md).

  python -m benchmarks.shard_plan PANELS OUT.json --run RUN_ID --res-scale 0.5 --samples 32 [--pattern 'muffler-film-frames-*.json']"""
from __future__ import annotations

import argparse
import heapq
import json
import math
from pathlib import Path

PARALLEL = 20                       # the workflows' max-parallel
MAX_JOBS = 256                      # a GitHub matrix's limit
JOB_MAX_S = 120 * 60.0              # a job's estimated time (its limit is 170 min)
SETUP_S = 120.0                     # assumed, not measured: a job's checkout, caches and scene build before its first frame
BOARD_MAX = 20

Range = tuple[int, int]


def equal_ranges(n: int, size: int) -> list[Range]:
    return [(a, min(n, a + size) - 1) for a in range(0, n, size)]


def job_seconds(costs: list[float], ranges: list[Range]) -> list[float]:
    return [SETUP_S + sum(costs[a:b + 1]) for a, b in ranges]


def wall_seconds(jobs: list[float], parallel: int = PARALLEL) -> float:
    """When the last job ends: each starts, in order, as soon as one of `parallel` runners is free."""
    free = [0.0] * parallel
    for s in jobs:
        heapq.heappush(free, heapq.heappop(free) + s)
    return max(free)


def balanced_ranges(costs: list[float], jobs: int) -> list[Range]:
    """At most `jobs` runs of consecutive frames whose dearest is as cheap as it can be."""
    def cut(limit: float) -> list[Range]:
        out, a, total = [], 0, 0.0
        for f, c in enumerate(costs):
            if f > a and total + c > limit:
                out.append((a, f - 1))
                a, total = f, 0.0
            total += c
        return out + [(a, len(costs) - 1)]

    lo, hi = max(costs), sum(costs) + 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if len(cut(mid)) <= jobs else (mid, hi)
    return cut(hi)


def read_costs(path: Path, n: int, res_scale: float, samples: int) -> tuple[list[float], dict]:
    """Seconds a frame at this size and sample count, from the table. Raises ValueError when it does not fit the film."""
    table = json.loads(path.read_text())
    source, seconds = table["source"], table["render_seconds"]
    if len(seconds) != n:
        raise ValueError(f"the table has {len(seconds)} frames, the film {n}")
    if not all(type(s) in (int, float) and math.isfinite(s) and s > 0 for s in seconds):
        raise ValueError("a frame's cost is not a positive number")
    # A frame also spends time on work that grows with neither (its poses, its clip check): scaling by both overstates, so the
    # 120 min limit errs on the safe side.
    k = (float(res_scale) / float(source["res_scale"])) ** 2 * float(samples) / float(source["samples"])
    if not (math.isfinite(k) and k > 0):
        raise ValueError("the table's size or sample count is not usable")
    return [float(s) * k for s in seconds], source


def shard_ranges(path: Path, n: int, size: int, res_scale: float, samples: int) -> tuple[list[dict], dict]:
    """(the request's `shard_ranges`, a note for the log). An empty list keeps the equal split: no table, one that does not fit, or
    no gain. Never raises: a bad table must not stop a render."""
    if not path.is_file():
        return [], {"split": "equal", "why": "no cost table"}
    try:
        costs, source = read_costs(path, n, res_scale, samples)
    except (ValueError, KeyError, TypeError, OverflowError, ZeroDivisionError, OSError) as e:
        return [], {"split": "equal", "why": f"{type(e).__name__}: {e}"}
    equal = wall_seconds(job_seconds(costs, equal_ranges(n, size)))
    note = {"equal_min": round(equal / 60, 1), "source": source}
    best = None
    for jobs in range(min(PARALLEL, n), min(MAX_JOBS, n) + 1):
        ranges = balanced_ranges(costs, jobs)
        each = job_seconds(costs, ranges)
        if max(each) <= JOB_MAX_S and (best is None or wall_seconds(each) < best[0]):
            best = wall_seconds(each), ranges, max(each)
    if best is None:
        return [], {**note, "split": "equal", "why": f"a job would take more than {JOB_MAX_S / 60:.0f} min"}
    wall, ranges, longest = best
    note.update(cost_min=round(wall / 60, 1), longest_job_min=round(longest / 60, 1), jobs=len(ranges))
    if wall >= equal:
        return [], {**note, "split": "equal", "why": "the cost split is no faster"}
    return [{"frames": f"{a}-{b}", "shard": b - a + 1} for a, b in ranges], {**note, "split": "cost"}


def pack(ranges: list[Range], size: int) -> list[Range]:
    """A partial review's jobs: each run of consecutive frames in one job, cut only where it is longer than `size`."""
    out = [(f, min(b, f + size - 1)) for a, b in ranges for f in range(a, b + 1, size)]
    if len(out) > MAX_JOBS:
        raise ValueError(f"{len(out)} jobs (a matrix holds {MAX_JOBS})")
    return out


def reel_size(ranges: list[Range]) -> int:
    """The smallest shard that gives a reel one wave of jobs, or one job a run when it has more runs than runners."""
    longest = max(b - a + 1 for a, b in ranges)
    return next((k for k in range(1, longest) if sum(math.ceil((b - a + 1) / k) for a, b in ranges) <= PARALLEL), longest)


# ---------------------------------------------------------------- the still check


def still_plan(request: dict) -> dict:
    """The still check's jobs from its request: {"stills_only", "sharded", "matrix"}. Without the keys `stills_only` and
    `board_shards` it is the one job it has always been."""
    only, shards = request.get("stills_only", False), request.get("board_shards", 1)
    if type(only) is not bool:
        raise ValueError("stills_only must be true or false")
    if type(shards) is not int or not 1 <= shards <= BOARD_MAX:
        raise ValueError(f"board_shards must be 1 to {BOARD_MAX}")
    if shards == 1:
        jobs = [{"role": "all", "index": 0, "shard": "0/1"}]
    else:
        jobs = [{"role": "board", "index": i, "shard": f"{i}/{shards}"} for i in range(shards)]
        jobs += [] if only else [{"role": "scan", "index": shards, "shard": "0/1"}]
    return {"stills_only": only, "sharded": shards > 1, "matrix": {"include": jobs}}


# ---------------------------------------------------------------- the cost table


def cost_table(panels: Path, run: int, res_scale: float, samples: int, pattern: str) -> dict:
    """An earlier render's seconds a frame and where they come from. Every frame of the film exactly once, one renderer."""
    seconds, shas, files = {}, set(), sorted(panels.rglob(pattern))
    for path in files:
        shard = json.loads(path.read_text())
        shas.add(shard["renderer_source_sha256"])
        for fr in shard["frames"]:
            if fr["frame"] in seconds:
                raise ValueError(f"frame {fr['frame']} rendered twice")
            seconds[fr["frame"]] = fr["render_seconds"]
    if len(shas) != 1:
        raise ValueError(f"{len(files)} shards from {len(shas)} renderer versions (need one)")
    if sorted(seconds) != list(range(len(seconds))):
        raise ValueError("The shards leave out frames")
    if not all(type(s) in (int, float) and math.isfinite(s) and s > 0 for s in seconds.values()):
        raise ValueError("A frame has no positive render_seconds")
    return {"source": {"run": run, "renderer_source_sha256": shas.pop(), "res_scale": res_scale, "samples": samples},
            "frame_count": len(seconds), "render_seconds": [seconds[f] for f in range(len(seconds))]}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Take a cost table from a render's shards")
    p.add_argument("panels", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--run", type=int, required=True, help="the Actions run that rendered them")
    p.add_argument("--res-scale", type=float, required=True)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--pattern", default="muffler-film-frames-*.json")
    a = p.parse_args(argv)
    table = cost_table(a.panels, a.run, a.res_scale, a.samples, a.pattern)
    a.out.write_text(json.dumps(table) + "\n")
    print(f"{table['frame_count']} frames, {sum(table['render_seconds']) / 3600:.1f} h of rendering -> {a.out}")


if __name__ == "__main__":
    main()
