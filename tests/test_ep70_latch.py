"""EP.70 hood latch: the timeline's gates, the latch's 2D clearances, the edit layer and the sound's plan, without Blender."""
from __future__ import annotations

from PIL import Image

from benchmarks.hood_latch import assemble_latch_film as A
from benchmarks.hood_latch import latch_geom as L
from benchmarks.hood_latch import latch_overlay as ov
from benchmarks.hood_latch import latch_timeline as tl
from benchmarks.hook_gate import first_second


def test_timeline_gates_pass():
    segs = tl.segments()
    for gate in (tl.pace(segs), tl.scene_alignment(segs), tl.visible_action(segs), tl.loop_seam(), tl.every_frame(segs),
                 tl.latch_poses(segs)):
        assert gate["status"] == "PASS", gate["problems"]
    assert first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert 45.0 <= tl.total_seconds() <= 55.0


def test_frame_one_is_the_hood_on_the_glass():
    st = tl.frame_state(0)
    assert st["segment"] == "A1-hook" and st["card"] == "HOOD UP"
    assert st["hood"] >= L.OPEN_DEG - 1.5 and st["v"] > 20.0


def test_reveal_on_the_second_catch():
    segs = tl.segments()
    rev = next(s for s in segs if s["label"] == tl.REVEAL)
    assert rev["t0"] <= tl.word_at(5, "second") < rev["t1"]


def test_latch_kinematics():
    assert abs(L.fork_angle(0.0)) < 1e-9                               # shut: the fork holds the bar in its notch
    assert abs(L.FORK_OPEN) > 0.5                                     # freed: it has turned well round
    caught = L.bar_limit(0.0, False)
    assert 0.02 < caught < L.POP_H + 1e-9                             # the hook's lip stops the bar a few cm up
    assert L.bar_limit(1.0, False) == 1.0 and L.bar_limit(0.0, True) == 1.0   # the lever pushed, or rusted open: nothing stops it
    assert L.flight(0.0) == 0.0 and L.flight(1e-3) >= L.POP_DEG - 1e-9 and abs(L.flight(2.0) - L.OPEN_DEG) < 1e-9


def test_text_only_from_cards():
    assert A.text_on_screen()["status"] == "PASS"


def test_overlay_draws_the_circle():
    im = Image.new("RGB", (1080, 1920), (60, 60, 60))
    st = dict(tl.frame_state(615), fx={"draw": [{"kind": "circle", "on": "lip", "progress": 1.0}], "trans": None, "flash": 0.0}, card=None)
    out = ov.frame(im, [], st, {"lip": [540.0, 900.0]})
    bare = ov.frame(im, [], dict(st, fx={"draw": [], "trans": None, "flash": 0.0}), {})
    diff = [abs(a - b) for a, b in zip(out.crop((340, 700, 740, 1100)).tobytes(), bare.crop((340, 700, 740, 1100)).tobytes())]
    assert max(diff) > 80
