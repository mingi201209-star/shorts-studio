"""EP.69 brake squeal: the timeline's gates, the tab's geometry, the edit layer and the sound's plan, without Blender."""
from __future__ import annotations

from PIL import Image

from benchmarks.brake_squeal import assemble_squeal_film as A
from benchmarks.brake_squeal import squeal_geom as SG
from benchmarks.brake_squeal import squeal_overlay as ov
from benchmarks.brake_squeal import squeal_sim as SIM
from benchmarks.brake_squeal import squeal_timeline as tl
from benchmarks.brake_vanes import vane_geom as G
from benchmarks.hook_gate import first_second


def test_timeline_gates_pass():
    segs = tl.segments()
    for gate in (tl.pace(segs), tl.scene_alignment(segs), tl.visible_action(segs), tl.loop_seam(), tl.every_frame(segs)):
        assert gate["status"] == "PASS", gate["problems"]
    assert first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert tl.total_seconds() <= 60.0


def test_frame_one_is_the_grinding_brake():
    st = tl.frame_state(0)
    assert st["segment"] == "A1-hook" and st["card"] == "STEEL ON STEEL"
    assert st["t_block"] == 0.0 and st["sparks"] > 0.5 and st["scored"]


def test_reveal_on_the_tab():
    segs = tl.segments()
    rev = next(s for s in segs if s["label"] == tl.REVEAL)
    assert rev["t0"] <= tl.word_at(4, "tab") < rev["t1"]


def test_tab_geometry():
    assert SG.tab_clear_of_block() > 0 and SG.tab_inside_plate() > 0
    new = SG.state(SG.PAD_T, 1.0)
    assert new["tab_gap"] > 0.005                                   # a new pad: the tab far from the disc
    touch = SG.state(SG.TAB_AT, 1.0)
    assert abs(touch["tab_gap"] - G.GAP_APP) < 1e-9                 # worn to the tab: the tab on the disc (the film's contact gap)
    gone = SG.state(0.0, 1.0)
    assert gone["tab_h"] == 0.0 and abs(gone["plate_gap"] - G.GAP_APP) < 1e-9


def test_sparks_deterministic():
    a, ca = SIM.sparks(1.0, 1.0)
    b, cb = SIM.sparks(1.0, 1.0)
    assert len(a) > 100 and (a == b).all() and (ca == cb).all()
    assert len(SIM.sparks(1.0, 0.0)[0]) == 0


def test_text_only_from_cards():
    assert A.text_on_screen()["status"] == "PASS"


def test_overlay_draws_the_circle_and_waves():
    im = Image.new("RGB", (1080, 1920), (60, 60, 60))
    st = dict(tl.frame_state(580), fx={"draw": [{"kind": "circle", "on": "tab", "progress": 1.0},
                                                {"kind": "waves", "on": "tab", "age": 0.5}], "trans": None, "flash": 0.0}, card=None)
    out = ov.frame(im, [], st, {"tab": [540.0, 900.0]})
    bare = ov.frame(im, [], dict(st, fx={"draw": [], "trans": None, "flash": 0.0}), {})
    diff = [abs(a - b) for a, b in zip(out.crop((340, 600, 940, 1100)).tobytes(), bare.crop((340, 600, 940, 1100)).tobytes())]
    assert max(diff) > 80
