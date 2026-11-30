"""EP.37 elevator safety gear: the model behind every claim, the frozen opening, the timeline rules and the gates."""
import math

from benchmarks.elevator_safety import car_motion as m
from benchmarks.elevator_safety import car_timeline as tl


def test_gate_passes():
    r = m.car_physics()
    assert r["status"] == "PASS", r["problems"]
    assert 3.4 <= r["drop_ft"] <= 3.8                                   # "stops in about three and a half feet"
    assert r["avg_g"] <= 1.0                                            # "a hard squeeze, not a crash"


def test_governor_trips_and_locks():
    t_trip = next(r[0] for r in m.fall() if r[4] != "free")
    assert m.governor(-1.0)["locked"] is False and m.governor(-1.0)["fly"] <= 0.5 + 1e-9   # at the rated speed the weights are half out
    assert m.governor(t_trip)["locked"] and m.governor(t_trip)["fly"] == 1.0
    assert m.governor(0.5)["angle"] == m.governor(t_trip)["angle"]                 # the locked sheave stops turning
    assert m.state(t_trip + m.PULL_THROUGH_S + 1e-3)["gripping"]                  # then the wedges grip


def test_otis_platform_is_caught():
    assert m.otis(-0.5)["z"] == m.OTIS_Z0 and not m.otis(-0.5)["cut"]
    assert m.otis(1.0)["caught"] and math.isclose(m.otis(1.0)["z"], m.OTIS_Z0 - m.OTIS_PITCH / 2)


def test_timeline_rules_and_frozen_opening():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert [s["label"] for s in segs[:2]] == ["A1-caught", "A2-wedge"] and segs[1]["t0"] == 3.6
    assert segs[2]["t0"] >= 4.5                                          # frames 0-107 (EP.36's teaser) are the opening's own
    assert tl.total_seconds() + 4.25 <= 40.0                             # room for the part-seven teaser
    seg = next(s for s in segs if s["label"] == "H-otis")
    cut = tl.sim_time(seg, next(c["start"] for c in tl._audio()["cues"] if c["text"].startswith("by cutting")))
    assert abs(cut) < 0.15                                               # the rope is cut on "cutting"


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.elevator_safety import assemble_car_film as asm
    segs = tl.segments()
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        t = sh["t"]
        p = {"t": round(t, 6), "variant": sh["variant"], "xray": bool(sh.get("xray")), "marker": bool(sh.get("marker")),
             "glow_rope": bool(sh.get("glow_rope"))}
        if sh["variant"] == "car":
            st = m.state(t)
            p.update(car_z=st["car_z"], wedge=st["wedge"], gripping=st["gripping"], speed=st["speed"], ropes_whole=t < 0,
                     sparks=120 if st["gripping"] else 0, lever=-0.55 * max(0.0, st["wedge"]), wave=1.0 if (sh.get("wave") and t > 1.6) else 0.0)
        elif sh["variant"] == "gov":
            g = m.governor(t)
            p.update(angle=g["angle"], fly=g["fly"], locked=g["locked"])
        else:
            o = m.otis(t)
            p.update(platform_z=o["z"], cut=o["cut"], caught=o["caught"])
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    assert asm.telemetry_matches_model(frames, segs)["status"] == "PASS"
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
