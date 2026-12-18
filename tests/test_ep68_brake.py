"""EP.68 air brakes: the timeline's gates, the edit layer and the sound's plan, without Blender."""
from __future__ import annotations

from PIL import Image

from benchmarks.air_brake import assemble_brake_film as A
from benchmarks.air_brake import brake_overlay as ov
from benchmarks.air_brake import brake_timeline as tl
from benchmarks.hook_gate import first_second


def test_timeline_gates_pass():
    segs = tl.segments()
    for gate in (tl.pace(segs), tl.scene_alignment(segs), tl.visible_action(segs), tl.loop_seam(), tl.every_frame(segs)):
        assert gate["status"] == "PASS", gate["problems"]
    assert first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert 45.0 <= tl.total_seconds() <= 55.0


def test_frame_one_is_the_breakaway_peak():
    st = tl.frame_state(0)
    assert st["segment"] == "A1-pov" and st["scen"] == "break" and st["card"] == "WHO BRAKED?"
    assert st["tau"] == tl.PEAK


def test_reveal_and_transitions():
    segs = tl.segments()
    rev = next(s for s in segs if s["label"] == tl.REVEAL)
    assert rev["t0"] <= tl.word_at(5, "backwards") < rev["t1"]
    outs = [s["label"] for s in segs if s["shot"].get("out")]
    assert "J1-rip" not in outs and "J2-loop" not in outs        # nothing cuts into the loop's run-in


def test_text_only_from_cards_and_dash():
    assert A.text_on_screen()["status"] == "PASS"


def test_overlay_draws_the_circle():
    im = Image.new("RGB", (1080, 1920), (60, 60, 60))
    st = dict(tl.frame_state(90), fx={"draw": [{"kind": "circle", "on": "chamber", "progress": 1.0}], "trans": None, "flash": 0.0})
    out = ov.frame(im, [], st, {"chamber": [540.0, 900.0]})
    bare = ov.frame(im, [], dict(st, fx={"draw": [], "trans": None, "flash": 0.0}), {})
    diff = [abs(a - b) for a, b in zip(out.crop((340, 700, 740, 1100)).tobytes(), bare.crop((340, 700, 740, 1100)).tobytes())]
    assert max(diff) > 80                                                    # the red loop is there


def test_air_lines_hang_stretch_and_tear():
    import numpy as np
    from benchmarks.air_brake import brake_geom as bg
    from benchmarks.air_brake import brake_lines as BL
    a, b = np.array(bg.GLAD_TRAILER["red"]), np.array(bg.LINE_TRACTOR["red"]) + np.array([0.0, bg.TRACTOR_Y, 0.0])
    whole, _ = BL.merge(BL.line(a, b, (0, 0, -1), None))
    assert whole[:, 2].min() > 0.9 and np.linalg.norm(whole[:, :2].mean(0) - 0.5 * (a + b)[:2]) < 0.2
    far = b + np.array([-2.4, 0.6, 0.0])
    for dt in (0.0, 0.05, 0.2, 0.6):             # each torn half springs back toward its end and droops, well off the road
        torn, _ = BL.merge(BL.line(a, far, (0, 0, -1), dt, float(np.linalg.norm(far - a))))
        assert torn[:, 2].min() > 0.6
        assert np.linalg.norm(torn - a, axis=1).min() < 0.05 and np.linalg.norm(torn - far, axis=1).min() < 0.05


def test_hose_tear_on_the_word():
    st = next(tl.frame_state(f) for f in range(400, 440) if tl.frame_state(f)["segment"] == "D1-hose")
    assert st["hose_dt"] is not None and st["hose_dt"] < 0          # whole at the shot's start, torn on "tear"
