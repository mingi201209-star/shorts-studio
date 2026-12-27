"""EP.75: the look's rules, the pinned files, the edit layer, the review and film requests, the workflow. No Blender."""

import hashlib
import json
import math
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.kingpin_coupling import kingpin_assets as assets  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_rig as rig  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_say_show as say  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/kingpin_coupling"
REQUESTS = ("kingpin-silent-review", "kingpin-film-request", "kingpin-review-reel", "kingpin-review-stills")
LOOK = (PACKAGE / "kingpin_set.py").read_text() + (PACKAGE / "kingpin_road.py").read_text()


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


def dots(st):
    return {k: [135 + 30 * i, 240] for i, k in enumerate(st["points"])}


def test_assets_are_pinned_and_listed():
    plan = (ROOT / "docs/episodes/ep75-plan.md").read_text()
    assert len(assets.PINS) >= 20 and "CC0" in assets.LICENSE
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and name in plan, name
    skies = [n for n in assets.PINS if n.endswith("_4k.exr")]
    assert len(skies) == 1 and sum("concrete_floor_worn_001" in n for n in assets.PINS) == 3
    for scan in {Path(n).name.rsplit("_", 2)[0].removesuffix("_nor").removesuffix("_diff").removesuffix("_rough") for n in assets.PINS if n not in skies}:
        assert f'"{scan}"' in LOOK, f"{scan} is fetched but never used"


def test_no_toy_colours_and_nothing_glows():
    # (R12: E7's torch is the one thing in the film that lights — its lens rim and glass glow warm white from the click, driven by
    # the timeline's Lens glow value; nothing else in the look emits)
    glow = re.search(r"def _lens_glow\(.*?\n\n\n", LOOK, flags=re.S)
    assert glow and "Emission" in glow.group(0) and "\"Lens glow\"" in glow.group(0)
    rest = LOOK.replace(glow.group(0), "")
    assert "Emission" not in rest and "ShaderNodeEmission" not in rest
    for rgb in re.findall(r"\((0\.\d+), (0\.\d+), (0\.\d+)\)", rest):
        v = list(map(float, rgb))
        assert max(v) - min(v) <= 0.27 or v == [0.50, 0.315, 0.055], rgb  # (a road's worn yellow paint)
    from benchmarks.kingpin_coupling.render_kingpin_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    render = (PACKAGE / "render_kingpin_film.py").read_text()
    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert "R=DAYLIGHT" in render and 'world="keep"' in render


def test_every_material_exists():
    named = {r[1] for r in rig.REG.values()} | set(rig.CAB_PIECES.values()) | {"rubber", "alloy", "chrome", "sawn", "dust"}
    made = set(re.findall(r'"(\w+)": ', LOOK[LOOK.index("def materials()"):LOOK.index("# ---------------------------------------------------------------- objects")]))
    assert named <= made, named - made


def test_renderer_reads_without_blender():
    from benchmarks.kingpin_coupling import render_kingpin_film as R

    assert len(R.sources_sha()) == 64 and R.SEATS is rig.SEATS and R.tl is tl and R.STILL == ("A1-shock", "F4-loop")
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))
    assert set(R.FILL) | set(R.EXPOSE) <= {s["label"] for s in tl.segments()} and set(R.INFO) <= set(tl.frame_state(0))
    assert "kingpin_assets.fetch()" in (PACKAGE / "render_kingpin_film.py").read_text()


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.kingpin_coupling import assemble_kingpin_film as film
    from benchmarks.kingpin_coupling import kingpin_overlay

    r = film.text_on_screen()
    assert r["status"] == "PASS", r["problems"]
    for s in tl.segments():
        st = state(s["label"], 0.96)
        im = Image.new("RGB", (270, 480), (90, 86, 80))
        out = kingpin_overlay.frame(im, [], st, dots(st), im)
        assert out.size == im.size
        if s["shot"].get("circle") or st["mark"]:
            assert out.tobytes() != kingpin_overlay.frame(im, [], st, {}, im).tobytes(), s["label"]


def test_review_keeps_the_ring_and_the_line_but_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.kingpin_coupling import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    monkeypatch.setattr(review.overlay.ImageFont, "truetype", lambda *a: pytest.fail("Words in silent review"))
    raw = Image.new("RGB", review.SIZE, (80, 80, 80))
    review.picture(raw, tl.frame_state(0), {})
    for label in ("A2-xray", "B2-pin"):
        st = state(label, 0.96)
        with pytest.raises(ValueError, match="Missing screen position"):
            review.picture(raw, st, {k: None for k in st["points"]})
        pts = {k: [400 + 200 * i, 900] for i, k in enumerate(st["points"])}
        bare = dict(st, fx=dict(st["fx"], draw=[]), mark=None)
        assert review.picture(raw, st, pts).tobytes() != review.picture(raw, bare, pts).tobytes()


def test_review_request_plans_whole_shots():
    from benchmarks.kingpin_coupling import review_request as rr

    assert rr.STILLS_PATH == "examples/experiments/kingpin-review-stills.json" and rr.REEL_PATH == "examples/experiments/kingpin-review-reel.json"
    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    ranges, _ = rr.shard_ranges(12, 0.5, 32)
    assert ranges == [] or all("frames" in r for r in ranges)
    assert not (PACKAGE / "shard_costs.json").exists(), "costs are measured, not guessed"


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.kingpin_coupling.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep75-level-c.json"
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep75-kingpin-coupling", head_sha="a" * 40, path=".github/workflows/ep75-kingpin-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/kingpin-film-request.json", run, [dict(name="ep75-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args) == dict(film=True, res_scale=1, samples=64, shard=12)
    for bad in (dict(film=False), dict(samples=32), dict(samples="256"), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep73-cv-boot"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep75-kingpin-film.yml").read_text()
    assert w.startswith("name: EP75 trailer kingpin (silent review or approved film)\n") and "branches: [ep75-kingpin-coupling]" in w
    assert "render_kingpin_film.py" in w and "benchmarks/kingpin_coupling/assemble_kingpin_film.py" in w and "kingpin-film-1080x1920.mp4" in w
    assert not re.search(r"muffler|reassembl|ep7[234]|cv.boot|tanker|baffle", w, re.I)
    for name in REQUESTS:
        assert f"      - examples/experiments/{name}.json\n" in w
    for kind in ("review-stills", "review-reel", "silent-review"):
        assert f"name: ep75-{kind}\n" in w
    assert "/examples/episodes/ep75-audio/" in w and "kingpin_assets.fetch()" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep75-kingpin-coupling'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = (ROOT / "docs/episodes/ep75-plan.md").read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and "## Decisions" in plan and "## Review log" in plan and "VOICE" in plan
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()
    beats = json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]
    assert [b["narration_en"] for b in beats] == say.LINES


def test_nothing_private_is_published():
    for p in [*PACKAGE.glob("*.py"), *ROOT.glob("docs/episodes/ep75-*"), *ROOT.glob("examples/episodes/ep75-*/**/*.json"), *ROOT.glob("examples/episodes/ep75-*/*.md")]:
        assert not re.search(r"[\w.]+@(gmail|naver)\.|/root/", p.read_text()), p
