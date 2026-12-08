import json
import shutil
from pathlib import Path

import pytest

from benchmarks.pedal import pedal_model as pm
from benchmarks.pedal import pedal_timeline as tl


def test_pedal_model_tells_the_story():
    g = pm.gate()
    assert g["status"] == "PASS", g["problems"]
    assert not pm.summary("dry")["wedged"]
    assert pm.summary("soapy")["wedged"] and pm.summary("soapy")["travel_after_lift"] > 0.9   # held down after the foot lifts
    assert pm.summary("riveted")["slide_m"] == 0
    assert pm.drive_torque_frac(1.0, True) == 0.0                   # the brake cuts drive torque, even with the accelerator down


def test_pace_voice_and_card():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert [c["text"] for c in tl.cards()] == ["3,878"]
    assert tl.frame_count() == round(json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())["seconds"] * tl.FPS)


def test_every_part_line_has_a_close_up():
    """The owner's rule (2026-12-05): the lines that explain a part have a shot that names it (checked on the pictures in assembly)."""
    parts = {s["label"]: s["part"] for s in tl.segments() if s["part"]}
    assert {"pedal", "bottle", "pad", "lip", "soap", "brake", "motor", "rivet"} <= set(parts.values())


def test_the_words_land_on_their_shots():
    """The owner's rule (2026-12-07): what is said is on screen. Key words fall inside the shot that shows them."""
    segs = {s["label"]: s for s in tl.segments()}
    for label, (line, word) in {"A0-soap": (1, "soap."), "A3-lot-high": (2, "3,878"), "B2-push": (3, "push"), "B3-slide": (3, "up"),
                                "B4-wedge": (3, "wedge"), "C1-soap": (4, "soap"), "E2-power": (6, "power"), "F2-rivet": (7, "rivet"),
                                "G2-brake": (8, "brake.")}.items():
        t = tl.word_at(line, word.strip(".,"))
        assert segs[label]["t0"] <= t < segs[label]["t1"], (label, word, t)


def test_frame_zero_is_the_thumbnail_picture():
    """v2 (owner: the hook is weak): frame 0 is the thumbnail's picture, the pedal jammed down with no foot, the soap beside it."""
    st = tl.frame_state(0)
    assert st["segment"] == "A0-hook" and st["set"] == "foot" and st["bottle"] and st["glow"] and st["foot"]["wedged"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_sound(tmp_path: Path):
    from benchmarks.pedal import pedal_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    assert r["speech_over_effects_db_min"] >= 8.0
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [tl.REVEAL]
