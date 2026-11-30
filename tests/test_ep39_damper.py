"""EP.39 skyscraper tuned mass damper: the model behind the claims, the frozen opening (EP.38's teaser), the whole film's timeline
and its gates."""
import json
import math

from benchmarks import hook_gate
from benchmarks.tuned_damper import damper_motion as m
from benchmarks.tuned_damper import damper_timeline as tl


def test_gate_passes():
    r = m.damper_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.TMD_KG == 660e3                                              # Taipei 101's damper, 660 tonnes
    assert 0.3 <= r["sway_cut_broadband"] <= 0.5


def test_ball_swings_against_the_tower():
    """A quarter cycle behind: when the tower is at its furthest, the ball is crossing the middle, pulling it back."""
    ext = max((m.state(i * 0.01) for i in range(700)), key=lambda s: s["tower"])
    assert abs(ext["ball_rel"]) < 0.2 * m.BALL_SWING
    assert max(abs(m.state(i * 0.01)["ball_rel"]) for i in range(700)) <= m.BALL_SWING + 1e-6


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-storm", "A2-ball"]
    assert tl.frame_count(opening_only=True) == 114 and segs[-1]["t1"] == 4.75
    assert tl.segments()[2]["t0"] == 4.75                               # the rest of the film starts after the frozen frames
    assert [s["label"] for s in tl.segments()[:2]] == ["A1-storm", "A2-ball"]
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] <= tl.LIGHTNING[0] < tl.LIGHTNING[1] <= segs[0]["t1"]
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What stops a skyscraper from swaying in a typhoon?"


def test_timeline_rules():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS", tl.scene_alignment(segs)["problems"]
    assert tl.total_seconds() + 4.75 <= 40.0                                   # room for the part-nine teaser


def test_claims_in_the_lines():
    """'heavier than three hundred cars', 'about a third', 'more than three feet'."""
    assert m.CARS_SHOWN * m.CAR_KG < m.TMD_KG
    assert abs(m.reduction_broadband() - 1 / 3) < 0.05
    assert m.BALL_SWING / 0.3048 > 3.0
    assert m.damper_physics()["office_lamp_tilt_deg"] < 0.5                    # nobody upstairs gets seasick


def _records():
    """Frame records as the renderer writes them (its telemetry is the model's)."""
    segs = tl.segments()
    t0_of = {s["label"]: s["sim0"] for s in segs}
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        t = sh["t"]
        st = m.state(t)
        r = {}
        k = sh.get("sway", 0.0)
        if k:
            r.update(sway_x=k, top_shown_m=round(k * st["tower"], 4))
        if sh.get("scale"):
            tip = math.radians(9.0) * tl._smooth(min(1.0, max(0.0, (sh["shot_t"] - 0.3) / 1.4)))
            r.update(tip_deg=round(math.degrees(tip), 4), cars=300, ball_t=m.TMD_KG / 1e3, cars_t=300 * m.CAR_KG / 1e3)
        if sh.get("measure"):
            r.update(measure_frac=round(min(1.0, max(0.0, (sh["shot_t"] - 0.25) / 1.5)), 4))
        if sh.get("gust"):
            r.update(gust_frac=round(m.force_frac(t), 4))
        if sh.get("pull"):
            r.update(pull_kn=round(m.cable_pull_kn(t), 2))
        if sh.get("ghost"):
            r.update(ghost_top_shown_m=round(k * m.ghost_x(t), 4))
        if sh.get("office"):
            r.update(lamp_tilt_deg=round(math.degrees(m.lamp_tilt(t)), 5))
        if sh.get("thermal"):
            r.update(heat=round(m.heat_shown(t0_of[sh["segment"]], t), 4))
        if sh.get("shrug"):
            r.update(bumper="shrugging" if sh["shot_t"] > 1.55 else "pointing")
        if sh.get("marker"):
            r.update(pointer_x_m=round(st["ball_rel"], 4), swing_ft=round(abs(st["ball_rel"]) / 0.3048, 3))
        p = {"variant": sh["variant"], "t": round(t, 6), "tower": round(st["tower"], 5), "ball_rel": round(st["ball_rel"], 5),
             "lightning": bool(sh.get("lightning")), "rest": r}
        if sh.get("xray"):
            p["xray"] = True
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    return segs, frames


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.tuned_damper import assemble_damper_film as asm
    segs, frames = _records()
    r = asm.telemetry_matches_model(frames, segs)
    assert r["status"] == "PASS", r["problems"]
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
    tug = next(fr for fr in frames if fr["segment"] == "D3-tug" and abs(fr["parts"][0]["rest"]["pull_kn"]) > 50)
    tug["parts"][0]["rest"]["pull_kn"] = 0.0
    assert asm.telemetry_matches_model(frames, segs)["status"] == "FAIL"


def test_opening_sound_is_frozen():
    """The opening's effects come from the opening's rows only (EP.38's teaser carries them)."""
    import numpy as np
    from benchmarks.tuned_damper import damper_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and {e["segment"] for e in ev} == {"A1-storm", "A2-ball"}
    assert np.isfinite(a).all()
