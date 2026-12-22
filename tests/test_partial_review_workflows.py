"""The workflows of partial reviews: each request's plan, what may be approved, and what starts render-smoke."""
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from benchmarks.muffler_drain import muffler_timeline

ROOT = Path(__file__).resolve().parents[1]
FILM, STILL, SMOKE = ((ROOT / ".github/workflows" / f"{n}.yml") for n in ("ep72-muffler-film", "still-check", "render-smoke"))
REQUESTS = "examples/experiments/"
HEREDOC = re.compile(r"python3 - <<'PY' >> \"\$GITHUB_OUTPUT\"\n(.*?)\n +PY\n", re.S)


def _job(text, name):
    return re.search(rf"^  {name}:\n(.*?)(?=^  \S|\Z)", text, re.S | re.M)[1]


def _script(path, job):
    return textwrap.dedent(HEREDOC.search(_job(path.read_text(), job))[1])


class Plan:
    """The film workflow's plan script on a small repository of requests, with GitHub's answers from a file."""

    def __init__(self, tmp):
        self.dir = tmp / "repo"
        (self.dir / REQUESTS).mkdir(parents=True)
        (self.dir / "docs/episodes").mkdir(parents=True)
        (tmp / "bin").mkdir()
        self.api = tmp / "api.json"
        gh = tmp / "bin/gh"
        gh.write_text(f"#!{sys.executable}\nimport json, sys\nprint(json.dumps(json.load(open({str(self.api)!r}))[sys.argv[2]]))\n")
        gh.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "GITHUB_REPOSITORY": "o/r", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.git("init", "-q")
        (self.dir / ".git/info/exclude").write_text("benchmarks\n")
        (self.dir / "benchmarks").symlink_to(ROOT / "benchmarks")
        self.costs = tmp / "costs.json"
        # EP.72's own still check: the repository's request file is the episode's in work
        still = {"renderer": "benchmarks/muffler_drain/render_muffler_film.py", "frames": [f for f, _ in muffler_timeline.still_frames()]}
        self.commit(**{REQUESTS + "still-check-request.json": still})

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dir, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, **files):
        for name, content in files.items():
            (self.dir / name).write_text(json.dumps(content, ensure_ascii=False))
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def run(self, before, answers=None):
        self.api.write_text(json.dumps(answers or {}))
        head = ("import sys; sys.path.insert(0, '.')\nfrom pathlib import Path\nfrom benchmarks.muffler_drain import review_request\n"
                f"review_request.COSTS = Path({str(self.costs)!r})\n")
        r = subprocess.run([sys.executable, "-"], input=head + _script(FILM, "plan"), cwd=self.dir, text=True, capture_output=True,
                           env={**self.env, "BEFORE": before})
        out = dict(line.split("=", 1) for line in r.stdout.splitlines())
        return (out if r.returncode == 0 else None), r.stderr


@pytest.fixture
def plan(tmp_path):
    return Plan(tmp_path)


def _spans(out):
    return [(j["start"], j["end"]) for j in json.loads(out["matrix"])["include"]]


def _still(sha, artifacts, **run):
    api = "repos/o/r/actions/runs/7"
    return {api: {"conclusion": "success", "path": ".github/workflows/still-check.yml", "head_branch": "ep72-muffler-drain", "head_sha": sha, **run},
            api + "/artifacts?name=ep72-board": {"artifacts": [{"name": a, "expired": False} for a in artifacts]}}


def test_plan_of_a_reel_and_of_stills(plan):
    before = plan.git("rev-parse", "HEAD")
    head = plan.commit(**{REQUESTS + "muffler-review-reel.json": {"shots": ["H3-pipe", "I2-seal"], "margin": 0}})
    out, err = plan.run(before)
    assert out, err
    assert [out[k] for k in ("reel", "stills", "review", "film", "res_scale", "samples", "frames_run")] == ["true", "false", "false", "false", "0.5", "32", ""]
    frames = [f for a, b in _spans(out) for f in range(a, b + 1)]
    assert frames == [*range(1053, 1139), *range(1182, 1206)] and int(out["shards"]) == len(_spans(out)) <= 20
    plan.commit(**{REQUESTS + "muffler-review-stills.json": {"stills": [0, 1, 2, 500]}})
    out, err = plan.run(head)
    assert out, err
    assert [out[k] for k in ("reel", "stills", "review", "film")] == ["false", "true", "false", "false"] and _spans(out) == [(0, 2), (500, 500)]
    assert plan.run(before)[0] is None                     # two requests in one push
    bad = plan.git("rev-parse", "HEAD")
    plan.commit(**{REQUESTS + "muffler-review-reel.json": {"shots": ["H3-pipe"], "still_run": 7}})
    assert plan.run(bad)[0] is None
    gone = plan.git("rev-parse", "HEAD")
    (plan.dir / REQUESTS / "muffler-review-reel.json").unlink()
    plan.commit()
    assert plan.run(gone)[0] is None


@pytest.mark.parametrize("kind,request_", [("reel", {"shots": ["H3-pipe"], "margin": 0}), ("stills", {"stills": [0, 1, 2]})])
@pytest.mark.parametrize("other", ["docs/x.md", "examples/experiments/still-check-request.json"])
def test_a_partial_request_must_be_the_only_change_of_its_push(plan, kind, request_, other):
    path = REQUESTS + f"muffler-review-{kind}.json"
    before = plan.git("rev-parse", "HEAD")
    plan.commit(**{path: request_, other: {"changed": True}})
    out, err = plan.run(before)                            # both in one commit
    assert out is None and "only change" in err
    plan.git("reset", "-q", "--hard", before)
    plan.commit(**{other: {"changed": True}})
    alone = plan.git("rev-parse", "HEAD")
    plan.commit(**{path: request_})
    out, err = plan.run(before)                            # two commits, one push
    assert out is None and "only change" in err
    out, err = plan.run(alone)                             # the same request pushed on its own
    assert out and out[kind] == "true", err


def test_plan_of_the_full_review_is_as_it_was_and_no_reel_opens_it(plan):
    before = plan.git("rev-parse", "HEAD")
    plan.commit(**{REQUESTS + "muffler-silent-review.json": {"still_run": 7, "res_scale": 0.5}})
    out, err = plan.run(before, _still(before, ["ep72-board"]))
    assert out, err
    assert [out[k] for k in ("reel", "stills", "review", "film", "res_scale", "samples")] == ["false", "false", "true", "false", "0.5", "32"]
    assert _spans(out) == [(a, min(a + 30, 1236)) for a in range(0, 1237, 31)] and "no cost table" in err
    assert plan.run(before, _still(before, []))[0] is None                                      # stills_only leaves no board
    assert plan.run(before, _still(before, ["ep72-review-reel"], path=".github/workflows/ep72-muffler-film.yml"))[0] is None
    assert plan.run(before, _still(before, ["ep72-board"], path=".github/workflows/ep72-muffler-film.yml"))[0] is None
    seconds = [120.0 if 600 <= f < 800 else 40.0 for f in range(1237)]
    plan.costs.write_text(json.dumps({"source": {"run": 1, "res_scale": 0.5, "samples": 32}, "render_seconds": seconds}))
    split, err = plan.run(before, _still(before, ["ep72-board"]))
    assert split, err
    assert _spans(split) != _spans(out) and [f for a, b in _spans(split) for f in range(a, b + 1)] == list(range(1237))
    assert {k: v for k, v in split.items() if k not in ("matrix", "shards")} == {k: v for k, v in out.items() if k not in ("matrix", "shards")}


def _delivery(plan, **more):
    import hashlib
    reviewed = plan.git("rev-parse", "HEAD")
    text = "## 최종 판정: 승인\n## 본 렌더 허락 여부\n허락"
    before = plan.commit(**{"docs/episodes/ep72-level-c.json": {"verdict": "승인", "review_run": 7, "review_sha": reviewed, "review_text": text,
                                                              "review_sha256": hashlib.sha256(text.encode()).hexdigest()}})
    plan.commit(**{REQUESTS + "muffler-film-request.json": {"film": True, "approved_review_run": 7, "approved_review_sha": reviewed, **more}})

    def answers(artifact):
        api = "repos/o/r/actions/runs/7"
        return {api: {"id": 7, "conclusion": "success", "path": ".github/workflows/ep72-muffler-film.yml", "head_branch": "ep72-muffler-drain",
                      "head_sha": reviewed}, api + "/artifacts?name=ep72-silent-review": {"artifacts": [{"name": artifact, "expired": False}]}}
    return before, answers


def test_plan_of_the_film_changes_only_its_split(plan):
    before, answers = _delivery(plan)
    out, err = plan.run(before, answers("ep72-silent-review"))
    assert out, err
    assert [out[k] for k in ("reel", "stills", "review", "film", "res_scale", "samples")] == ["false", "false", "false", "true", "1.0", "64"]
    assert _spans(out) == [(a, min(a + 11, 1236)) for a in range(0, 1237, 12)]
    for partial in ("ep72-review-reel", "ep72-review-stills"):
        assert plan.run(before, answers(partial))[0] is None
    seconds = [120.0 if 600 <= f < 800 else 40.0 for f in range(1237)]
    plan.costs.write_text(json.dumps({"source": {"run": 1, "res_scale": 1, "samples": 64}, "render_seconds": seconds}))
    split, err = plan.run(before, answers("ep72-silent-review"))
    assert split, err
    assert _spans(split) != _spans(out) and [f for a, b in _spans(split) for f in range(a, b + 1)] == list(range(1237))
    assert {k: v for k, v in split.items() if k not in ("matrix", "shards")} == {k: v for k, v in out.items() if k not in ("matrix", "shards")}


def test_the_film_request_takes_no_cost_key(plan):
    before, answers = _delivery(plan, cost_table="x")
    assert plan.run(before, answers("ep72-silent-review"))[0] is None


def test_film_workflow_keeps_its_triggers_and_conditions():
    w = FILM.read_text()
    assert "    branches: [ep72-muffler-drain]\n" in w
    paths = re.findall(r"^      - (examples/\S+)$", w.split("permissions:")[0], re.M)
    assert paths == [REQUESTS + f"muffler-{n}.json" for n in ("silent-review", "film-request", "review-reel", "review-stills", "reassembly")]
    assert 'if not req.get("jobs") and not req.get("frames_run"):' in w
    full, final = _job(w, "silent-review"), _job(w, "final")
    assert "    if: needs.plan.outputs.review == 'true' && needs.plan.outputs.film == 'false' && needs.plan.outputs.res_scale == '0.5'\n" in full
    assert ("    if: ${{ !cancelled() && needs.plan.outputs.review == 'false' && needs.plan.outputs.film == 'true' && needs.plan.result == 'success' "
            "&& (needs.frames.result == 'success' || needs.frames.result == 'skipped') }}\n") in final
    assert full.count("name: ep72-silent-review\n") == w.count("name: ep72-silent-review\n") == 1
    for kind in ("reel", "stills"):
        job = _job(w, f"review-{kind}")
        assert f"    if: needs.plan.outputs.{kind} == 'true' && needs.plan.outputs.review == 'false' && needs.plan.outputs.film == 'false'\n" in job
        assert f"name: ep72-review-{kind}\n" in job and "ep72-silent-review" not in job and f"--{kind} {REQUESTS}muffler-review-{kind}.json" in job


def test_partial_review_requests_are_not_in_the_repository():
    for kind in ("reel", "stills"):
        assert not (ROOT / REQUESTS / f"muffler-review-{kind}.json").exists()


def _still_plan(tmp_path, request):
    (tmp_path / REQUESTS).mkdir(parents=True, exist_ok=True)
    (tmp_path / REQUESTS / "still-check-request.json").write_text(json.dumps(request))
    if not (tmp_path / "benchmarks").exists():
        (tmp_path / "benchmarks").symlink_to(ROOT / "benchmarks")
    r = subprocess.run([sys.executable, "-"], input=_script(STILL, "plan"), cwd=tmp_path, text=True, capture_output=True)
    return dict(line.split("=", 1) for line in r.stdout.splitlines()) if r.returncode == 0 else None


def test_still_check_plan(tmp_path):
    assert _still_plan(tmp_path, json.loads((ROOT / REQUESTS / "still-check-request.json").read_text()))   # the episode's in work
    now = {"renderer": "benchmarks/muffler_drain/render_muffler_film.py", "frames": [0, 1], "scan_budget": 40}
    out = _still_plan(tmp_path, now)
    assert out["stills_only"] == out["sharded"] == "false" and [j["role"] for j in json.loads(out["matrix"])["include"]] == ["all"]
    assert _still_plan(tmp_path, {**now, "scan_budget": 5})["stills_only"] == "false"
    assert _still_plan(tmp_path, {**now, "stills_only": True})["stills_only"] == "true"
    assert _still_plan(tmp_path, {**now, "stills_only": "true"}) is None
    assert len(json.loads(_still_plan(tmp_path, {**now, "board_shards": 8})["matrix"])["include"]) == 9


def test_stills_only_never_uploads_the_board():
    w = STILL.read_text()
    assert "'ep72-muffler-drain'" in re.search(r"^    branches: \[(.*)\]$", w, re.M)[1]
    steps = [s for s in re.split(r"\n      - ", w) if "name: ep72-board\n" in s]
    assert len(steps) == 2
    for s in steps:
        condition = re.search(r"if: (.*)", s)[1]
        assert "needs.plan.outputs.stills_only == 'false' &&" in condition and "||" not in condition
    assert "matrix.role == 'all'" in steps[0] and "name: ep72-board" in _job(w, "board")
    assert _job(w, "still").count("--part scan") == 1 and '[ "$ROLE" != board ] && [ "$STILLS_ONLY" != true ]' in w


def _starts(files):
    """GitHub's rule for `paths`: the last pattern that matches a file decides, and one file left in starts the workflow."""
    block = re.search(r"  push:\n    paths:\n((?:      - .*\n)+)", SMOKE.read_text())[1]
    patterns = re.findall(r"- '(.*)'", block)
    assert len(patterns) == block.count("\n")

    def regex(p):
        return re.sub(r"\*\*|\*|[.+?]", lambda m: {"**": ".*", "*": "[^/]*"}.get(m[0], "\\" + m[0]), p)

    def included(f):
        kept = False
        for p in patterns:
            if re.fullmatch(regex(p.lstrip("!")), f):
                kept = not p.startswith("!")
        return kept
    return any(included(f) for f in files)


def test_what_starts_render_smoke():
    for f in ("shorts_studio/render.py", "shorts_studio/factory/cadence.py", "assets/fonts/x.otf", "examples/comet.json", "pyproject.toml",
              "examples/comet_upload_description.txt", "tests/test_scene_spec.py", "tests/test_episode_rules.py", "tests/data/x.json",
              ".github/workflows/render-smoke.yml"):
        assert _starts([f]), f
    for f in ("benchmarks/muffler_drain/muffler_set.py", "tests/test_ep72_muffler.py", "tests/test_ep45_film.py", "docs/x.md", "README.md",
              "examples/experiments/still-check-request.json", ".github/workflows/ep72-muffler-film.yml"):
        assert not _starts([f]), f
    assert _starts(["tests/test_ep72_muffler.py", "shorts_studio/render.py"])
    head = SMOKE.read_text().split("jobs:")[0]
    assert "  pull_request:\n    types: [opened, reopened, ready_for_review]\n  workflow_dispatch:\n" in head and head.count("paths:") == 1


@pytest.mark.parametrize("path", [FILM, STILL, SMOKE], ids=lambda p: p.stem)
def test_workflows_parse(path):
    yaml = pytest.importorskip("yaml")          # (render-smoke's vision extras bring it; the plain dev install does not)
    w = yaml.safe_load(path.read_text())
    assert set(w) >= {"name", "jobs"} and all(j["steps"] for j in w["jobs"].values())
    for j in w["jobs"].values():
        needs = j.get("needs", [])
        assert set([needs] if isinstance(needs, str) else needs) <= set(w["jobs"])
        assert set(re.findall(r"needs\.(\w+)\.", json.dumps(j))) <= set([needs] if isinstance(needs, str) else needs)
