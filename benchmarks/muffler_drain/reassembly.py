"""EP.72. Validate a sound-only re-assembly request against the approved full render's finished frame run.

The approved full render (run 50777441636, commit 86ef9bb2) rendered every frame and failed only the
voice_over_words gate.  A re-mix must not render a frame again: it re-uses that run's frame shards, and
the unchanged assembly still checks every frame (completeness, PNG hash, one renderer source hash equal
to the frozen cut's sources_sha()) before it composes or runs any gate.

The request is a push that changes only examples/experiments/muffler-reassembly.json.  Since the
approved full render, only the sound mix, this validator, the workflow's plan and the tests may have
changed; any other change voids the re-assembly.
"""

from __future__ import annotations

import re

WORKFLOW_PATH = ".github/workflows/ep72-muffler-film.yml"
BRANCH = "ep72-muffler-drain"
PANEL_PREFIX = "muffler-film-panels-"
REASSEMBLY_PATH = "examples/experiments/muffler-reassembly.json"
FRAME_JOB = re.compile(r"frames \((\d+), (\d+), render_muffler_film\.py\)")
ALLOWED_CHANGES = frozenset(
    {
        "benchmarks/muffler_drain/muffler_sfx.py",
        "benchmarks/muffler_drain/reassembly.py",
        ".github/workflows/ep72-muffler-film.yml",
        "tests/test_ep72_muffler.py",
        REASSEMBLY_PATH,
    }
)


def expected_shards(frames: int, shard: int) -> list[tuple[int, int]]:
    """The frame ranges of the film request's sharding: whole shards of `shard` frames."""
    if frames < 1 or shard < 1:
        raise ValueError("frames and shard must be positive")
    out, first = [], 0
    while first < frames:
        last = min(first + shard - 1, frames - 1)
        out.append((first, last))
        first = last + 1
    return out


def _all_pages(pages, key):
    """Every item of a --paginate --slurp listing, only when total_count agrees with what arrived."""
    if not isinstance(pages, list) or not pages:
        raise ValueError(f"missing {key} pages")
    totals = {p.get("total_count") for p in pages if isinstance(p, dict)}
    if len(totals) != 1 or None in totals:
        raise ValueError(f"inconsistent {key} total_count")
    total = next(iter(totals))
    items = [x for p in pages for x in p.get(key, [])]
    if total != len(items):
        raise ValueError(f"incomplete {key} listing: {len(items)} of {total}")
    return items


def reassembly_request(
    request,
    film_request,
    approved,
    film_commit,
    film_parent,
    verdict,
    verdict_commit,
    verdict_parent,
    reviewed,
    changed_in_push,
    changed_since_film,
    run,
    job_pages,
    artifact_pages,
    frames,
):
    """Only the approved full render's own first-attempt finished frame run may re-assemble without frames.

    `changed_in_push` is the complete file list of the triggering push (`before..HEAD`); it must be
    exactly the reassembly request.  `changed_since_film` is the complete file list since the approved
    full render commit; every entry must be one of the five allowed files.
    """
    if not isinstance(request, dict) or set(request) != {"reassemble_from_run"}:
        raise ValueError("A reassembly request has one key, reassemble_from_run")
    run_id = request["reassemble_from_run"]
    if type(run_id) is not int or run_id < 1:
        raise ValueError("reassemble_from_run must be a run id")
    if approved != dict(film=True, res_scale=1, samples=64, shard=12):
        raise ValueError("Require the approved full film request")
    if list(changed_in_push) != [REASSEMBLY_PATH]:
        raise ValueError("The push must change only the reassembly request")
    if not set(changed_since_film) <= ALLOWED_CHANGES or REASSEMBLY_PATH not in changed_since_film:
        raise ValueError("Files outside the permitted re-assembly change set changed since the approved render")
    if (
        film_parent != verdict_commit
        or verdict_parent != reviewed
        or not isinstance(verdict, dict)
        or verdict.get("review_sha") != reviewed
        or film_request.get("approved_review_sha") != reviewed
    ):
        raise ValueError("The approval commit chain does not bind the film request to the reviewed cut")
    if (
        not isinstance(run, dict)
        or run.get("id") != run_id
        or run.get("path") != WORKFLOW_PATH
        or run.get("head_branch") != BRANCH
        or run.get("event") != "push"
        or run.get("status") != "completed"
        or run.get("run_attempt") != 1
        or run.get("head_sha") != film_commit
    ):
        raise ValueError("The frames run must be the approved full render's own first-attempt run on this cut")
    ranges = expected_shards(frames, int(film_request["shard"]))
    jobs = _all_pages(job_pages, "jobs")
    plans = [j for j in jobs if j.get("name") == "plan"]
    if len(plans) != 1 or plans[0].get("conclusion") != "success":
        raise ValueError("The frames run's plan job did not succeed")
    done = []
    for job in jobs:
        name = job.get("name", "")
        if name.startswith("frames"):
            m = FRAME_JOB.fullmatch(name)
            if not m:
                raise ValueError(f"Unexpected frame job name {name!r}")
            if job.get("conclusion") != "success":
                raise ValueError(f"Frame job {name} did not succeed")
            done.append((int(m[1]), int(m[2])))
    if sorted(done) != ranges:
        raise ValueError("The frames run does not hold exactly the film's frame shards")
    panels = [a for a in _all_pages(artifact_pages, "artifacts") if a.get("name", "").startswith(PANEL_PREFIX)]
    want = {f"{PANEL_PREFIX}{a}" for a, _ in ranges}
    if len(panels) != len(want) or {a.get("name") for a in panels} != want:
        raise ValueError("The frames run's panel artifacts do not match the film's shards")
    if any(a.get("expired") for a in panels):
        raise ValueError("A frame shard artifact has expired")
    return run_id
