"""EP.42 space junk: the model behind the claims and the frozen opening (EP.41's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.space_shield import shield_motion as m
from benchmarks.space_shield import shield_timeline as tl


def test_gate_passes():
    r = m.shield_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.cloud(1.0)["at_cloth"] and not m.cloud(m.STUFF_X / m.CLOUD_V_AXIAL * 0.5)["at_cloth"]
    assert not m.caught(1.0)["wall_hit"] and m.caught(1.0)["bulge"] == m.BULGE_MAX


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-orbit", "A2-burst"]
    assert tl.frame_count(opening_only=True) == 124 and abs(segs[-1]["t1"] - 124 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < 0.0 < segs[0]["sim1"] and segs[1]["sim0"] < 0.0 < segs[1]["sim1"]   # the hit in both shots
    assert segs[1]["sim1"] > m.STUFF_X / m.CLOUD_V_AXIAL                                          # the spray reaches the cloth
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when space junk hits the space station?"


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep41-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 122 / 24 - 0.2 and 122 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.space_shield import shield_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all()


def test_timeline_rules():
    segs = tl.segments()
    assert [s["label"] for s in segs[:2]] == ["A1-orbit", "A2-burst"] and abs(segs[2]["t0"] - 124 / 24) < 1e-9
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS", tl.scene_alignment(segs)["problems"]


def test_claims_in_the_lines():
    """'twenty-two thousand miles an hour, ten times faster than a bullet', 'a few inches off the hull'."""
    r = m.shield_physics()
    assert 21_000 <= r["mph"] <= 23_000 and r["times_bullet"] >= 10
    assert 2 * 0.0254 <= m.STANDOFF <= 6 * 0.0254


def _records():
    segs = tl.segments()
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        t = sh["t"]
        p = {"variant": sh["variant"], "t": round(t, 9)}
        if sh["segment"] == "A1-orbit":
            p.update(hit=t >= 0, junk_dist_m=round(-m.V_IMPACT * t, 4) if t < 0 else 0.0)
        if sh["variant"] == "whipple":
            cl, ca = m.cloud(t), m.caught(t)
            hole = 0.0 if t < 0 else min(0.0095, m.D_PELLET / 2 + 0.25 * m.V_IMPACT * t)
            p.update(pellet_x=round(m.pellet_x(t), 6), hole_r=round(hole, 5), cloud_front=round(cl["front"], 5), cloud_r=round(cl["radius"], 5),
                     bulge_m=round(ca["bulge"], 5), wall_hit=False)
        if sh["variant"] == "race":
            p.update(fleck_m=round(m.fleck_y(t), 5), bullet_m=round(m.bullet_y(t), 5))
        if sh.get("lift"):
            p["panel_lifted"] = True
        if sh["variant"] == "cupola":
            p["chip_mm"] = 7.0
            if sh.get("bumper"):
                p["bumper"] = "shrug" if sh.get("shrug") else "looking out"
        if sh["variant"] == "stage":
            p["stage_tumble"] = 0.1
        if sh.get("burn"):
            p["station_dz_m"] = round(1.5 * sh["u"] ** 2, 4)
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    return segs, frames


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.space_shield import assemble_shield_film as asm
    segs, frames = _records()
    r = asm.telemetry_matches_model(frames, segs)
    assert r["status"] == "PASS", r["problems"]
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
    w = next(fr for fr in frames if fr["segment"] == "E1-cloth")
    w["parts"][0]["wall_hit"] = True
    assert asm.telemetry_matches_model(frames, segs)["status"] == "FAIL"


def test_remeasured_opening_boxes_pass_the_hook():
    import json
    from benchmarks import hook_gate
    from benchmarks.space_shield import shield_timeline as tl
    from benchmarks.space_shield.assemble_shield_film import AUDIO_DIR
    rec = json.loads((AUDIO_DIR / "opening-subject-boxes.json").read_text())
    assert [b["frame"] for b in rec["frames"]] == list(range(24)) and {b["segment"] for b in rec["frames"]} == {"A1-orbit"}
    frames = [{"frame": b["frame"], "parts": [{"subject_box": b["subject_box"]}]} for b in rec["frames"]]
    assert hook_gate.opening_hook(frames, tl.segments(), tl.line_starts()[1], tl.FPS)["status"] == "PASS"
