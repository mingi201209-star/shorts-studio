"""EP.41 lightning strike: the model behind the claims and the frozen opening (EP.40's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_timeline as tl


def test_gate_passes():
    r = m.lightning_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.glow(0.0) == 1.0 and m.glow(m.FLASH_END + 0.01) == 0.0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-storm", "A2-nose"]
    assert tl.frame_count(opening_only=True) == 108 and abs(segs[-1]["t1"] - 4.5) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < 0.0 < segs[0]["sim1"]                       # the bolt hits during line 1
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when lightning hits a plane in flight?"


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep40-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 104 / 24 - 0.2 and 104 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.plane_lightning import lightning_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all()


def test_timeline_rules():
    segs = tl.segments()
    assert [s["label"] for s in segs[:2]] == ["A1-storm", "A2-nose"] and abs(segs[2]["t0"] - 108 / 24) < 1e-9
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS", tl.scene_alignment(segs)["problems"]
    assert tl.total_seconds() + 4.5 <= 40.0                              # room for part eleven's teaser


def test_claims_in_the_lines():
    """'about once a year', 'two hundred thousand amps', every strike shot actually strikes."""
    assert m.STRIKES_PER_YEAR == 1.0 and m.TEST_KA == 200.0
    for s in tl.segments():
        if s["label"] in ("B0-nose", "B1-wingtip", "E1-carbon", "G1-lab", "H1-hair"):
            assert s["sim0"] < 0.0 < s["sim1"], s["label"]
        if s["flags"].get("slow"):
            assert all(m.attached(x) for x in (s["sim0"], s["sim1"])), s["label"]


def _records():
    segs = tl.segments()
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        t = sh["t"]
        on = m.attached(t)
        r = {}
        v = sh["variant"]
        if sh["segment"] not in ("A1-storm", "A2-nose"):
            if sh.get("wing_bolt"):
                r["attach"] = "wingtip"
            elif v == "plane":
                r["attach"] = "nose"
            if sh.get("beads") and on:
                r["beads"] = 96
            if sh.get("cage"):
                r["cage"] = True
            if sh.get("carbon"):
                r["carbon"] = True
            if v == "panel":
                r["mesh_glow"] = round(m.glow(t), 4)
            if sh.get("xray"):
                r["tank"] = True
            if v == "cut":
                r.update(sparks_outside=36, spark_inside=False)
            if v == "lab":
                r.update(arc=on, test_ka=m.TEST_KA)
            if sh.get("window"):
                r["bumper"] = "hands on head" if sh.get("hair") else ("shrug" if sh.get("bald") else "calm")
        p = {"variant": v, "t": round(t, 6), "glow": round(m.glow(t), 4), "current_ka": round(m.current_ka(t), 3), "attached": on, "rest": r}
        if sh.get("xray"):
            p["xray"] = True
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    return segs, frames


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.plane_lightning import assemble_lightning_film as asm
    segs, frames = _records()
    r = asm.telemetry_matches_model(frames, segs)
    assert r["status"] == "PASS", r["problems"]
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
    wing = next(fr for fr in frames if fr["segment"] == "B1-wingtip")
    wing["parts"][0]["rest"]["attach"] = "nose"
    assert asm.telemetry_matches_model(frames, segs)["status"] == "FAIL"


def test_rest_sound_keeps_the_opening():
    import numpy as np
    from benchmarks.plane_lightning import lightning_sfx as sfx
    n = int(round(tl.total_seconds() * sfx.SR))
    rest, ev = sfx.render_rest(n)
    n0 = int(round(tl.opening_end() * sfx.SR))
    assert np.isfinite(rest).all() and np.max(np.abs(rest[: n0 - sfx.SR // 2])) < 1e-9
    assert any(e["sound"] == "signature reveal sting" for e in ev)
