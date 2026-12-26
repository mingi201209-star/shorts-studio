"""EP.75: the cut on Andrew's measured words, its states and its review plumbing. No Blender."""

import functools
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.kingpin_coupling import build_audio  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402
from benchmarks.kingpin_coupling.kingpin_say_show import box01  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/kingpin_coupling"


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


@functools.lru_cache(maxsize=None)
def rows():
    segs = tl.segments()
    return [tl.frame_state(f, segs) for f in range(tl.frame_count())]


@pytest.mark.parametrize("name", ["pace", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "loop_seam", "coupling_fit"])
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_words_are_measured():
    assert not tl.estimated() and tl.frame_count() == 1357 and 53 <= tl.film_seconds() <= 57 and tl.first_word_s() < 0.15
    assert len(tl.segments()) == 30 and [c["text"] for c in tl.cards()] == ["40 TONS", "FIFTH WHEEL", "LOCKING JAWS", "HIGH HOOK", "KINGPIN"]


def test_the_voice_is_one_constant():
    assert build_audio.VOICE == "andrew" and build_audio.VOICES["christopher"] == ("capture-christopher", "G17SuINrv2H9FC6nvetn")
    assert build_audio.CAPTURE == tl.AUDIO_DIR / "capture" and "CAPTURE" in (PACKAGE / "kingpin_timeline.py").read_text()


def test_the_clank_is_on_its_word():
    at = next(r["t"] for r in rows() if r["segment"] == "D4-clank" and r["events"]["jaw_home"])
    assert 0 <= at - tl.word_at(4, "clank") < 1.01 / tl.FPS


def test_events_flip_inside_their_shots():
    want = {"mug_swallowed": "B3-mug", "plate_loaded": "C2-weight", "seated": "C6-ring", "backing": "D1-under", "plunger_locked": "D5-plunger", "handle_pulled": "D6-release", "skated": "E2-skate", "jaws_empty": "E3-air", "dropped": "E5-drop", "tugged": "E6-tug", "checked": "E7-flash", "pushed": "F2-pushpull"}
    for name, label in want.items():
        flips = [b["segment"] for a, b in zip(rows(), rows()[1:]) if a["segment"] == b["segment"] and b["events"][name] and not a["events"][name]]
        assert label in flips, (name, flips)


def test_the_loaded_pin_is_never_shown_carrying_weight():
    st = [r for r in rows() if r["segment"] == "C2-weight"][-1]
    assert st["load"] == 1.0 and "Load arrows" in st["props"] and st["coupled"]


def test_the_load_arrows_are_whole_in_every_frame():
    for r in rows():
        if r["segment"] == "C2-weight":
            x0, x1, y0, y1 = box01(r, "load")
            assert 0.02 < x0 and x1 < 0.98 and 0.40 < y0 and y1 < 0.97, (r["frame"], x0, x1, y0, y1)


def test_the_torch_is_on_from_e8s_first_frame():
    assert all(r["beam"] == 1.0 for r in rows() if r["segment"] == "E8-hidden")
    assert [r["beam"] for r in rows() if r["segment"] == "E7-flash"][0] == 0.0


def test_visible_action_fails_on_a_frozen_film():
    still = tl.frame_state(0)
    frozen = [dict(r, **{k: v for k, v in still.items() if k not in ("frame", "segment", "t", "film_t", "u")}) for r in rows()[::6]]
    assert len(tl.visible_action(frozen)["problems"]) > 5


def test_visible_action_runs_on_the_renderers_info_keys_alone():
    """The silent review's rows hold only what render_kingpin_film.INFO writes: the render record carries nothing else."""
    from benchmarks.kingpin_coupling import render_kingpin_film as R

    info = [{k: r[k] for k in R.INFO} for r in rows()]
    assert set(R.INFO) == set(info[0]) and "locked" in R.INFO
    assert tl.visible_action(info)["status"] == "PASS", tl.visible_action(info)["problems"]


def test_captions_build_from_the_audio_and_fit_the_margins():
    """The final assembly's captions: every caption chunk matches the spoken words (no lone dash), and no line passes the margins."""
    import re as _re

    from benchmarks.kingpin_coupling import assemble_kingpin_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    for cue in audio["cues"]:
        tokens = cue["text"].replace(r"\N", " ").split(" ")
        assert "\u2014" not in tokens, cue["text"]
        assert not _re.search(r"(^|\s)\u2014", cue["text"]), cue["text"]
    ass = film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text(encoding="utf8"))
    widest = film.base.widest_popped_px(ass)
    assert widest <= film.base.captions.MAX_LINE_PX, f"a caption line is {widest:.0f} px with its word popped (max {film.base.captions.MAX_LINE_PX})"


def test_stills_cover_the_film_and_the_request_asks_for_them():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(rows()[f]["segment"] == label for f, label in frames)
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_kingpin_film.py"):
        assert {f for f, _ in frames} | {0, 1} <= set(request["frames"]) and max(request["frames"]) == tl.frame_count() - 1
        assert len(request["frames"]) == len(set(request["frames"])) <= 40 and request["board_shards"] == 4 and request["fx"] is True


def test_measurement_marks_have_their_points():
    for r in rows():
        if r["mark"]:
            assert {"line a", "line b"} <= set(r["points"]) and r["segment"] in tl.MARKS and math.isfinite(r["mark"]["age"])
