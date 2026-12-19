"""EP.71 acceptance tests independent of Blender and TTS."""

import hashlib
import json
import math
from collections import Counter

import pytest

from benchmarks import hook_gate, part_contact
from benchmarks.open_diff import diff_geom as g
from benchmarks.open_diff import diff_sim as sim
from benchmarks.open_diff import diff_timeline as tl


def test_gear_is_closed_and_flanks_indexed():
    verts, faces = g.gear(g.SHAFT)
    edges = Counter(
        tuple(sorted((a, b))) for face in faces for a, b in zip(face, face[1:] + face[:1])
    )
    assert set(edges.values()) == {2}
    assert max(z for x, y, z in verts) == g.BACK
    assert sim.diff_physics()["status"] == "PASS"


def test_ideal_motion():
    assert sim.motion("ice", 1)["right"] == 0
    assert sim.motion("straight", 1)["spider"] == 0
    for f in range(tl.frame_count()):
        s = tl.frame_state(f)
        assert math.isclose(s["left"] + s["right"], 2 * s["carrier"], abs_tol=1e-9)
        assert s["spider"] == pytest.approx(s["carrier"] - s["right"])
        assert math.dist(s["cam"]["loc"], s["cam"]["target"]) > 0


def test_pace_and_last_stamp():
    assert all(c["status"] == "PASS" for c in tl.validate().values())
    p = tl.pace()["script"]
    assert p["payoff_line"] == 9 and len(p["named_in_line"]) == 4
    assert tl.total_seconds() - tl.word_at(9, "open") <= 2
    assert hook_gate.first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert len(tl.still_frames()) >= 8
    assert not any(
        "diff" in c["text"].lower() and c["t0"] < tl.total_seconds() - 2.1 for c in tl.cards()
    )


def test_source_audio():
    d = tl.AUDIO_DIR
    assert (
        hashlib.sha256((d / "narration.wav").read_bytes()).hexdigest()
        == tl._audio()["narration_sha256"]
    )
    plan = json.loads((d / "plan.json").read_text())["variants"][0]["beats"]
    for i, (beat, capture) in enumerate(zip(plan, tl._capture()["beats"], strict=True), 1):
        assert beat["narration_en"] == capture["text"]
        assert capture["voice"] == "en-US-AndrewNeural"
        assert (
            hashlib.sha256((d / f"capture/beat_{i:02}.mp3").read_bytes()).hexdigest()
            == capture["audio_sha256"]
        )


def test_assembly_rejects_missing_contacts_and_wrong_motion():
    rows = [tl.frame_state(f) for f in range(tl.frame_count())]
    assert tl.visible_action(rows)["status"] == "PASS"
    for r in rows:
        r["spider"] = 0
    assert tl.visible_action(rows)["status"] == "FAIL"
    assert part_contact.no_floating([dict(frame=0, parts=[{}])])["status"] == "FAIL"


def test_caption_width_and_cards():
    from benchmarks.open_diff import assemble_diff_film as film

    assert film.text_on_screen()["status"] == "PASS"
    ass = film.captions_ass(tl._audio(), (tl.AUDIO_DIR / "film.ass").read_text())
    assert film.base.widest_popped_px(ass) <= film.captions.MAX_LINE_PX


def test_naming_and_reveal_on_camera():
    script = tl.pace()["script"]
    for name, beat in script["named_in_line"].items():
        stamp = f"That's the {name}."
        text = tl._audio()["beats"][beat - 1]["narration_en"]
        assert stamp in text and len(stamp.split()) <= 8
        assert name not in text.split(stamp)[0].lower()
        state = tl.frame_state(round(tl.word_at(beat, name.split()[0]) * tl.FPS))
        assert state["part"]["name"] == name
    assert tl.frame_state(round(tl.word_at(9, "open") * tl.FPS))["segment"] == tl.REVEAL


def test_dry_run_edit_all_shots():
    from PIL import Image
    from benchmarks.open_diff import diff_overlay

    points = {"mesh": [157, 187], "left": [65, 222], "right": [195, 222]}
    for shot in tl.segments():
        st = tl.frame_state(round((shot["t0"] + shot["t1"]) * 0.5 * tl.FPS))
        frame = Image.new("RGB", (270, 480), (25, 35, 65))
        assert diff_overlay.frame(frame, [], st, points).size == frame.size


def test_still_and_film_requests_share_the_renderer():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    w = (root / ".github/workflows/ep71-diff-film.yml").read_text()
    assert "branches: [codex/ep71-differential]" in w
    assert "render_diff_film.py" in w and "benchmarks/open_diff/assemble_diff_film.py" in w
    assert "--patch-frames" in w and "--patch-panels" in w
