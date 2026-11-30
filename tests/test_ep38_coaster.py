"""EP.38 roller coaster magnetic brakes: the model behind the claims and the frozen opening (EP.37's teaser)."""
import json
import math

from benchmarks import hook_gate
from benchmarks.coaster_brakes import coaster_motion as m
from benchmarks.coaster_brakes import coaster_timeline as tl


def test_gate_passes():
    r = m.coaster_physics()
    assert r["status"] == "PASS", r["problems"]
    assert r["v0_mph"] == 60.0                                         # "at sixty miles an hour"


def test_magnets_take_the_same_speed_off_every_metre():
    """F = C v: the train loses speed evenly with distance, fastest deceleration at the entry, and never reaches zero in the
    magnets alone."""
    prev = None
    for t in (0.0, 0.5, 1.0, 2.0, 4.0):
        st = m.state(t)
        assert math.isclose(st["speed"], m.V0 - m.K * st["s"], rel_tol=1e-9)
        if prev:
            assert st["decel_g"] < prev
        prev = st["decel_g"]
    assert m.state(0.0)["decel_g"] == m.PEAK_G
    assert m.state(m.brake_time() - 1e-6)["speed"] > 0


def test_track_path_is_continuous():
    ys = [m.at_s(s)[0] for s in range(-60, 70)]
    assert all(b > a for a, b in zip(ys, ys[1:]))
    assert m.at_s(0.0)[1] == m.TRACK_Z and m.at_s(-40)[1] > 15


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-dive", "A2-fin"]
    assert tl.frame_count(opening_only=True) == 108 and segs[-1]["t1"] == 4.5
    assert tl.segments()[2]["t0"] == 4.5                                # the rest of the film starts after the frozen frames
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < tl.POWER_OFF_T < segs[0]["sim1"]            # the lamps go out on line 1
    assert segs[1]["sim0"] < 0 < segs[1]["sim1"]                        # the first fin meets the magnets in the close shot
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What stops a roller coaster at sixty miles an hour when the power goes out?"


def test_timeline_rules():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)["problems"]
    assert tl.scene_alignment(segs)["status"] == "PASS", tl.scene_alignment(segs)["problems"]
    assert tl.total_seconds() + 4.75 <= 40.0                                   # room for the part-eight teaser


def test_stops_at_the_station():
    assert 0 < m.state(m.brake_time() + 0.5)["speed"] < m.EXIT_V and m.state(m.brake_time() + 0.5)["tyres"]
    assert m.state(9.0)["stopped"] and math.isclose(m.state(9.0)["s"], m.stop_s())


def test_telemetry_and_action_gates_take_model_records():
    from benchmarks.coaster_brakes import assemble_coaster_film as asm
    segs = tl.segments()
    frames = []
    for f in range(tl.frame_count()):
        sh = tl.frame_state(f, segs)
        st = m.state(sh["t"])
        fins = sum(1 for k in range(m.CARS) if 0.0 <= st["s"] - 1.7 - k * m.CAR_PITCH <= m.brake_length())
        p = {"t": round(sh["t"], 6), "s": st["s"], "speed": st["speed"], "braking": st["braking"], "lamps_on": sh["t"] < tl.POWER_OFF_T,
             "fins_in_magnets": fins, "xray": bool(sh.get("xray")), "eddy": bool(sh.get("eddy")), "arrow": bool(sh.get("arrow")),
             "marker": bool(sh.get("marker")), "tyres": st["tyres"], "stopped": st["stopped"], "thumbs": bool(sh.get("thumbs"))}
        frames.append({"frame": f, "segment": sh["segment"], "parts": [p]})
    assert asm.telemetry_matches_model(frames, segs)["status"] == "PASS"
    r = asm.visible_action(frames)
    assert r["status"] == "PASS", r["problems"]
