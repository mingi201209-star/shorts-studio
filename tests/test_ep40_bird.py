"""EP.40 bird strike: the model behind the claims and the frozen opening (EP.39's teaser)."""
import json
import math

from benchmarks import hook_gate
from benchmarks.bird_strike import bird_motion as m
from benchmarks.bird_strike import bird_timeline as tl


def test_gate_passes():
    r = m.bird_physics()
    assert r["status"] == "PASS", r["problems"]
    assert r["tip_mach"] > 1.0                                             # the fan's tips are supersonic at takeoff power
    assert abs(m.GOOSE_KG / 0.45359 - 8.0) < 0.1                           # the FAA's large bird: 3.65 kg, 8 lb


def test_goose_meets_the_blades_mid_span():
    g = m.goose(0.0)
    r = math.hypot(g["x"], g["z"])
    assert m.HUB_R < r < m.FAN_D / 2 and abs(g["y"]) < 1e-9
    assert m.goose(-0.1)["y"] > 9.0                                         # a tenth of a second earlier it was ten metres out


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-goose", "A2-fan"]
    assert tl.frame_count(opening_only=True) == 112 and abs(segs[-1]["t1"] - 112 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim1"] < segs[1]["sim0"] < segs[1]["sim1"] < 0.0        # the opening ends a hair before the hit
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when a bird hits a jet engine at full power?"


def test_teaser_fits_the_frozen_frames():
    """EP.39's tail line runs inside the frames rendered for it, with the tail gate's margin."""
    cta = json.loads((tl.LINE1.parents[2] / "ep39-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 111 / 24 - 0.2
    assert 111 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.bird_strike import bird_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and {e["segment"] for e in ev} == {"A1-goose", "A2-fan"}


def test_timeline_rules():
    segs = tl.segments()
    assert [s["label"] for s in segs[:2]] == ["A1-goose", "A2-fan"] and abs(segs[2]["t0"] - 112 / 24) < 1e-9
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS", tl.scene_alignment(segs)["problems"]
    assert tl.total_seconds() + 4.75 <= 40.0


def test_claims_in_the_lines():
    """'faster than sound', 'about seven blades ... under a hundredth of a second', 'an eight-pound goose', 'three quarters'."""
    assert m.tip_mach() > 1.0 and round(m.slices()) == 7 and m.GOOSE_LEN / m.closing_speed() < 0.01
    assert m.thrust_frac(1.0) >= 0.75 and m.fragment(0.01)["caught"]


def _records():
    segs = tl.segments()
    hit_t = m.CANNON_L / m.CANNON_V
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        t = sh["t"]
        g = m.goose(t)
        r = {}
        if sh.get("shock"):
            r["shock_fronts"] = m.BLADES
        if sh.get("slice") and t > 0:
            r["blades_hit"] = m.blades_hit(t)
        if sh.get("bent"):
            r["bent_blades"] = m.HIT_BLADES
        if sh.get("frag"):
            fr = m.fragment(t)
            r.update(fragment_r=round(fr["r"], 4), caught=fr["caught"])
        if sh.get("belt"):
            r["belt"] = True
        if sh.get("window"):
            r["wave"] = round(min(1.0, max(0.0, (sh["shot_t"] - 0.3) / 0.4)), 3)
        if sh["variant"] == "cell":
            wrecked = sh.get("wreck")
            r["fan_rpm"] = round(m.fan_rpm_cell(t, hit_t if wrecked else None), 2)
            if sh.get("cannon"):
                r.update(bird_ahead_m=round(max(0.0, m.cannon_bird(t)), 4), wrecked=bool(wrecked and t > hit_t))
            if sh.get("smoke"):
                r.update(smoke=True, fire=False)
            if sh.get("flock_test"):
                r["small_birds"] = 8
            if sh.get("thrust"):
                r["thrust_frac"] = round(m.thrust_frac(sh["u"]), 4)
        p = {"variant": sh["variant"], "t": round(t, 6), "fan_angle": round(m.fan_angle(t), 5), "goose": [round(g["x"], 4), round(g["y"], 4), round(g["z"], 4)],
             "goose_ahead_m": round(g["ahead_m"], 4), "rest": r}
        if sh.get("xray"):
            p["xray"] = True
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    return segs, frames


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.bird_strike import assemble_bird_film as asm
    segs, frames = _records()
    r = asm.telemetry_matches_model(frames, segs)
    assert r["status"] == "PASS", r["problems"]
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
    cell = next(fr for fr in frames if fr["segment"] == "G2-thrust")
    cell["parts"][0]["rest"]["thrust_frac"] = 0.5
    assert asm.telemetry_matches_model(frames, segs)["status"] == "FAIL"
