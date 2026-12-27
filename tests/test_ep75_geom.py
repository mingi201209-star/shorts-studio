"""EP.75: the coupling's sizes in millimetres, the lock's fit, the meshes, what touches what. No Blender."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import part_contact  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_fifthwheel as F  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_geom as K  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_pin as P  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_rig as rig  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


def test_the_kingpin_is_sae_j700s():
    r = rig.coupling_fit()
    assert r["status"] == "PASS", r["problems"]
    assert abs(r["neck_mm"] - 50.80) < 0.05 and abs(r["head_mm"] - 73.03) < 0.05 and abs(r["shoulder_mm"] - 71.43) < 0.05 and abs(r["height_mm"] - 85.19) < 0.05
    assert 0 < r["shut_gap_mm"] <= 0.5 < r["open_gap_mm"], "shut jaws hold the neck, open ones let the head by"


def test_shut_jaws_hold_the_head():
    pin = P.kingpin()[0]
    head = 1e3 * np.hypot(*pin[pin[:, 2] < K.NECK_Z[1] - 0.003][:, :2].T).max()
    bore = min(1e3 * np.hypot(*F.jaw(s)[0][:, :2].T).min() for s in (-1, 1))
    assert bore < head - 8, "the head cannot pull through"


def test_shut_jaws_and_grease_leave_no_slit_onto_the_pin():
    """From behind, down the throat: the jaws' lip and the grease on it cover the pin's whole height ("the jaws hide the pin")."""
    jaws = np.concatenate([F.jaw(s)[0] for s in (-1, 1)])
    lip = jaws[jaws[:, 2] > K.JAW_Z[2] + 0.002]
    assert abs(lip[:, 2].max() - K.LIP_Z) < 5e-4 and K.LIP_Z < -K.SKIN, "it swings under the plate's skin"
    assert np.hypot(*lip[:, :2].T).min() > K.SHOULDER_D / 2 + 0.001 and lip[:, 1].max() < 0.0, "it clears the shoulder, and stands behind the pin only"
    assert jaws[:, 2].min() < -K.PIN_H and lip[:, 0].max() > K.SHOULDER_D / 2 and lip[:, 0].min() < -K.SHOULDER_D / 2
    roll = F.lip_grease()[0]
    assert roll[:, 2].min() - K.LIP_Z < 5e-4 and roll[:, 2].max() > -5e-4 and roll[:, 0].max() > K.THROAT - 0.001 and roll[:, 0].min() < -K.THROAT + 0.001
    for label in ("E7-flash", "E8-hidden"):
        assert "Lip grease" in state(label)["props"] and state(label)["jaw"] == 0.0


def test_plate_van_and_mug_sizes():
    V = F.top_plate("full")[0]
    size = 1e3 * (V.max(0) - V.min(0))
    assert abs(size[0] - 1000) < 40 and abs(size[1] - 1050) < 60 and abs(V[:, 2].max()) < 1e-6
    mug = P.mug()[0]
    assert np.hypot(mug[:, 0], mug[:, 1]).max() > P.kingpin()[0][:, 0].max() + 0.004 and mug[:, 2].max() - mug[:, 2].min() > 0.085
    assert abs(K.VAN_L - 53 * 0.3048) < 0.03
    Y = rig.points("Van skin")[:, 1]
    assert abs(Y.max() - Y.min() - K.VAN_L) < 0.12


@pytest.mark.parametrize("name", sorted(rig.REG))
def test_meshes_are_usable(name):
    V, Fs = rig.REG[name][0]()[:2]
    assert len(V) and np.isfinite(V).all() and max(map(max, Fs)) < len(V) and min(map(min, Fs)) >= 0


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {r[2] for r in rig.REG.values()} | {"road", "cab"} | {rig.wheel_part(k) for k in {**rig.T.WHEELS, **rig.T.VAN_WHEELS}}
    assert {q for j in rig.JOINTS + rig.COUPLED for q in (j["a"], j["b"])} <= real
    assert [j["a"] for j in rig.JOINTS if j["clearance"]] == ["latch"], "only the latch swings"
    joints = [part_contact.joint(**j) for j in rig.JOINTS]
    shown = ["road", "tractor_frame", "mount", "fifth_wheel"]
    near = {("road", "tractor_frame"): 0.0, ("mount", "tractor_frame"): 0.0, ("fifth_wheel", "mount"): 0.0}
    assert part_contact.judge(shown, near, joints, ("road",)) == []
    assert part_contact.judge(shown, {**near, ("fifth_wheel", "mount"): 0.004}, joints, ("road",))


@pytest.mark.parametrize("label", ["A1-shock", "E1-high", "E6-tug", "F4-loop"])
def test_every_tyre_stands_on_the_road(label):
    st = state(label)
    M = rig.pose(st)
    for name in M:
        if name.endswith("tyre"):
            low = (rig.points(name) @ M[name][:3, :3].T + M[name][:3, 3])[:, 2].min()
            assert abs(low) < 0.002, (name, low)


def test_the_parked_trailers_feet_reach_the_ground():
    st = state("E5-drop")  # (the parked trailer standing on its landing gear; D1-under is a cutaway without it)
    M = rig.pose(st)["Landing legs"]
    assert abs((rig.points("Landing legs") @ M[:3, :3].T + M[:3, 3])[:, 2].min()) < 0.004


def test_the_highway_bends_to_the_left():
    x, y, a = rig.on_curve(100.0)
    assert x < -9 and y > 98 and a > 0.18 and rig.on_curve(0.0) == (0.0, 0.0, 0.0)
