"""EP.74: the tank's numbers, the baked fuel, the cut's gates, the package's files. No Blender."""

import functools
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.tanker_baffles import tanker_assets as assets  # noqa: E402
from benchmarks.tanker_baffles import tanker_geom as g  # noqa: E402
from benchmarks.tanker_baffles import tanker_say_show as say  # noqa: E402
from benchmarks.tanker_baffles import tanker_sim as sim  # noqa: E402
from benchmarks.tanker_baffles import tanker_tank as K  # noqa: E402
from benchmarks.tanker_baffles import tanker_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/tanker_baffles"
REQUESTS = ("tanker-baffles-silent-review", "tanker-baffles-film-request", "tanker-baffles-review-reel", "tanker-baffles-review-stills")


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


# ---------------------------------------------------------------- the tank and the truck


def test_the_tank_is_a_petrol_trailers():
    assert 9000 <= K.gallons() <= 9500 and K.LENGTH == 11.0 and 1.55 <= 2 * K.B <= 2.0 and 2 * K.A <= 2.6
    X, Z = np.meshgrid(np.linspace(-K.A, K.A, 1201), np.linspace(-K.B, K.B, 901))
    on = K.ellipse(X, Z) < 0
    assert abs((Z[on] < K.level_z(K.FILL)).mean() - K.FILL) < 0.01
    assert 2 * g.OUTER_X + g.TYRE_W <= 2.60, "no wider than the road allows (102 in)"


def test_walls_have_the_openings_the_script_names():
    low = [h for h in K.HOLES if h[1] < -0.3]
    assert low and len(K.HOLES) == 5, "an opening at the bottom, one in the middle, one each at 3, 9 and 12 o'clock"
    x, z = np.zeros(1), np.array([-K.B + 0.03])
    assert K.holes(x, z)[0] < 0, "the low opening reaches the floor, so the tank drains"
    holed, solid = g.wall(2, True), g.wall(2, False)
    assert len(holed[1]) != len(solid[1]) and K.SOLID == (2, 4)


def test_one_hatch_and_one_outlet_a_compartment():
    edges = [0.0] + [K.WALL_YS[k - 1] for k in K.SOLID] + [-K.LENGTH]
    for a, b in zip(edges, edges[1:]):
        assert sum(b < y < a for y in g.HATCH_YS) == 1
    assert len(g.HATCH_YS) == len(g.VALVE_YS) == len(K.SOLID) + 1
    assert min(abs(h - w) for h in g.HATCH_YS for w in K.WALL_YS) > 0.32, "no wall under a hatch's collar"


@pytest.mark.parametrize("name", ["hatches", "overturn_rails", "walkway", "ladder", "trailer_frame", "valves", "mud_flaps", "tractor_frame", "bumper", "side_tanks", "springs", "exhaust", "cab_guard", "air_lines"])
def test_meshes_are_usable(name):
    V, F = getattr(g, name)()
    assert np.isfinite(V).all() and max(map(max, F)) < len(V) and V[:, 2].min() > 0.05


@pytest.mark.parametrize("front", [True, False])
def test_the_heads_are_sawn_along_the_barrels_plane(front):
    """They used to be cut like a slice of cake, toward the axis: clear fuel showed the wedge that was missing."""
    V, F = g.head(front, True)
    x, y, z = V[:, 0], np.abs(V[:, 1] + (0 if front else K.LENGTH)), V[:, 2] - g.TZ
    assert x.min() > K.CUT_X - 0.004 and max(map(max, F)) < len(V)
    for at in (-0.5, -0.3, 0.0, 0.3, 0.5):
        assert x[np.abs(z - at) < 0.06].min() < K.CUT_X + 0.01, f"the plate stops short of the saw's plane at z {at}"
    k = np.hypot(x / K.A, z / K.B)
    dish = k < 0.9
    assert np.abs(y - K.HEAD * np.sqrt(np.clip(1 - k**2, 0, 1)))[dish].max() < K.SHELL + 1e-6, "it is the same dish"


def test_the_brake_hoses_end_in_the_heads_plate():
    V = g.air_lines()[0]
    c = K.container(V[:, 0], V[:, 1], V[:, 2] - g.TZ)
    assert c.min() > 0, "nothing of them shows inside the tank"
    for x in (-0.18, 0.0, 0.18):
        assert c[np.abs(V[:, 0] - x) < 0.031].min() < K.SHELL, "each is seated in the plate"


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    truck = (PACKAGE / "tanker_truck.py").read_text()
    real = set(re.findall(r'"([a-z_]+)", (?:\d|fm|sharp)', truck)) | {"tank", "baffles", "bulkheads", "cab", "road"} | set(sim.WHEEL_PARTS)
    assert {q for j in sim.JOINTS for q in (j["a"], j["b"])} <= real
    assert all(j["clearance"] == 0.0 for j in sim.JOINTS), "nothing on this truck is declared free"
    joints = [part_contact.joint(**j) for j in sim.JOINTS]
    shown, seat = ["tank", "baffles", "trailer_frame"], {("baffles", "tank"): 0.0, ("tank", "trailer_frame"): 0.0}
    judged = part_contact.judge(shown + ["road"], {**seat, ("road", "trailer_frame"): 0.0}, joints, sim.ANCHORS)
    assert judged == []
    assert any("baffles" in p for p in part_contact.judge(shown + ["road"], {**seat, ("road", "trailer_frame"): 0.0, ("baffles", "tank"): 0.004}, joints, sim.ANCHORS))


def test_the_tyres_stand_on_the_road_level_and_tipped():
    for label in ("A1-lurch", "C3-tip"):
        st = state(label, 0.98)
        M = sim.pose(st)
        low = {k: float((sim._points(f"Wheel {k} tyre") @ M[f"Wheel {k} tyre"][:3, :3].T + M[f"Wheel {k} tyre"][:3, 3])[:, 2].min()) for k in g.WHEELS}
        assert all(abs(v) < 0.0006 for k, v in low.items() if k.startswith("dual") and "right" in k), low
        left = [v for k, v in low.items() if "left" in k]
        assert min(left) > 0.30 if st["roll"] else max(left) < 0.0006


# ---------------------------------------------------------------- the baked fuel


@pytest.mark.parametrize("mode", sim.MODES)
def test_the_cache_is_a_bake_and_holds_its_fuel(mode):
    b, n = sim.bake(mode), sim.bake(mode)["note"]
    assert n["solver"].startswith("Mantaflow FLIP") and n["resolution_max"] >= 200 and n["bake_seconds"] > 60 and n["frames"] == len(b["q"]) >= 90
    assert b["q"].max() <= b["levels"] and list(b["q"].shape[1:]) == n["field_shape"] and np.isfinite(b["com"]).all()
    assert (sim.CACHE / f"{mode}.npz").stat().st_size < 7.5e6
    wet = b["com"][:, 3]
    assert np.abs(wet / wet[0] - 1).max() < 0.05, "the fuel neither grows nor drains away"
    used = [tl.frame_state(f)["bake_f"] for f in range(0, tl.frame_count(), 3) if tl.frame_state(f)["bake"] == mode]
    assert max(used) <= len(b["q"]) - 1, "no shot runs past the bake"


def test_physics():
    r = sim.tanker_physics()
    assert r["status"] == "PASS", r["problems"]


@pytest.mark.parametrize("mode,frame", [("bare", 24.5), ("baffled", 30.0)])
def test_the_fuel_mesh_is_whole_and_stays_in_the_tank(mode, frame):
    m = sim.fuel_mesh((mode, frame, -99.0, 99.0))
    V, F = m["V"], m["F"]
    assert 20_000 < len(V) < 700_000 and F.max() < len(V) and np.isfinite(V).all() and np.isfinite(m["N"]).all()
    assert np.abs(np.linalg.norm(m["N"], axis=1) - 1).max() < 1e-3
    assert V[:, 0].min() > K.CUT_X - 0.03 and K.ellipse(V[:, 0], V[:, 2] - g.TZ).max() < 0.012, "nothing pokes through the shell"
    assert V[:, 1].max() < K.HEAD + 0.02 and V[:, 1].min() > -K.LENGTH - K.HEAD - 0.02
    assert m["foam"].min() >= 0 and m["foam"].max() <= 1


@pytest.mark.parametrize("frame", [30.99, 32.0, 34.0])
def test_no_bubble_is_left_under_the_roof(frame):
    """The baked wave curls over and shuts air in from frame 31 on: on the pane of the cut it was a dark hole with a bright edge."""
    ax, h, c = sim._fine_axes(-99.0, 99.0)
    b = sim.bake("bare")
    raw = sim._resample(sim._smooth(sim.field("bare", frame)), ax, b["origin"], b["voxel"]) * b["voxel"]
    pane = int(np.argmin(np.abs(ax[0] - (K.CUT_X + 0.02))))
    hole = sim.shut_in(raw, ax[1], c)
    assert hole.sum() * h**3 > 0.015 and hole[pane].sum() * h**2 > 0.05, "the bake does shut air in"
    phi, near = sim.drawn_field("bare", frame, ax, h, c)
    assert not sim.shut_in(phi, ax[1], c).any() and (near & hole).sum() == hole.sum()
    assert ((raw >= 0) & (c < 0) & ~hole == (phi >= 0) & (c < 0)).all(), "the open air over the fuel is left as it was"
    m = sim._surface(phi, ax, h, c, near)
    V = m["V"]
    i = tuple(np.clip(np.round((V[:, d] - ax[d][0]) / h).astype(int), 2, c.shape[d] - 3) for d in range(3))  # (as _surface reads its cells)
    assert m["foam"][near[i]].max(initial=0.0) == 0.0 == m["rim"][near[i]].max(initial=0.0), "no froth and no bright line where the air was"
    assert np.abs(np.linalg.norm(m["N"], axis=1) - 1).max() < 1e-3 and K.ellipse(V[:, 0], V[:, 2]).max() < 0.012 and V[:, 0].min() > K.CUT_X - 0.03


@pytest.mark.parametrize("mode,frame", [("bare", 30.0), ("baffled", 34.0)])
def test_the_fill_leaves_the_other_bakes_alone(mode, frame):
    assert sim.drawn_field(mode, frame, *sim._fine_axes(-99.0, 99.0))[1] is None


# ---------------------------------------------------------------- the cut


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


@pytest.mark.parametrize("name", ["pace", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "loop_seam"])
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_script():
    lines = say.LINES
    n = sum(len(line.split()) for line in lines)
    assert len(lines) == 6 and 158 <= n <= 175 and 50 <= tl.total_seconds() <= 58
    assert not any(re.match(r"^\w+,", line) for line in lines), "no comma right after a line's first word"
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert "baffle" not in " ".join(lines[:5]).lower() and "bulkhead" not in " ".join(lines[:4]).lower(), "the names come late"
    assert gate("pace")["cuts_per_min"] >= 18 and gate("pace")["payoff_at"] >= 0.70
    assert lines[-1].endswith("and…") and not re.search(r"\b(steel|always|never|all tankers|percent)\b", " ".join(lines).lower())


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_tanker_film.py"):
        assert {f for f, _ in tl.still_frames()} | {0, 1} <= set(request["frames"]) and max(request["frames"]) == tl.frame_count() - 1
        assert len(request["frames"]) == len(set(request["frames"])) <= 40 and request["board_shards"] == 4 and request["fx"] is True


def test_say_show_prediction():
    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    from benchmarks.say_show import say_show

    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 7, "events that never happen are caught"


def test_visible_action_fails_on_a_frozen_film():
    still = tl.frame_state(0)
    frozen = [dict(tl.frame_state(f), **{k: still[k] for k in ("truck_y", "roll", "events")}) for f in range(0, tl.frame_count(), 6)]
    assert len(tl.visible_action(frozen)["problems"]) > 7


def test_visible_action_runs_on_the_rendered_telemetry():
    """The silent review gives the gate each frame's record, which carries no fuel tuple (render_tanker_film.py, place)."""
    from benchmarks.tanker_baffles import assemble_tanker_film as film

    keys = ("t", "cam", "set", "segment", "u", "card", "shell", "walls", "bake", "bake_f", "truck_y", "pitch", "roll", "spin", "skid", "level", "events")
    frames = [{"frame": f, "segment": st["segment"], "parts": [{k: st[k] for k in keys}]} for f in range(tl.frame_count()) for st in [tl.frame_state(f)]]
    assert all("fuel" not in fr["parts"][0] for fr in frames[::97])
    seen = film.visible_action(frames, tl.segments())
    assert seen["status"] == "PASS", seen["problems"]


def _rows(**change):
    """Every frame's state, a shot's own changed by change[its label with _](state, frames into the shot)."""
    out, n = [], Counter()
    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        fn = change.get(st["segment"].replace("-", "_"))
        if fn:
            st = dict(st, **fn(st, n[st["segment"]]))
            st["events"] = tl.events(st)
        n[st["segment"]] += 1
        out.append(st)
    return out


def _said(rows, label):
    return [p for p in tl.visible_action(rows)["problems"] if p.startswith(label)]


def test_the_ceiling_share_measures_what_touches_the_roof():
    bare, held = sim.ceiling_share("bare"), sim.ceiling_share("baffled")
    assert bare[0] == held[0] == 0.0 and bare.max() == 1.0, "nothing up there at rest, all of it under the bare tank's wave"
    assert (np.diff(bare[18:40]) >= 0).all() and held[21] < 0.05 < held[23], "the wave runs back along the roof; the walled tank's first rise stays off it"


def test_the_pulses_stay_off_the_roof_and_the_gate_would_say_so():
    """The line: "the giant wave breaks into short, weak pulses". The old check (its highest front <= the bare tank's) could not fail:
    both bakes wet the whole front head at some time."""
    rows = [st for st in _rows() if st["segment"] == "F2-pulses"]
    roof = [tl._at(sim.ceiling_share, r) for r in rows]
    wet = [tl._at(sim.front_height, r) for r in rows]
    assert max(roof) <= tl.CALM == 0.05 and max(wet) - min(wet) > 0.3
    assert not _said(_rows(), "F2-pulses")
    mode = lambda f: ("baffled", f, *tl.WHOLE)  # noqa: E731
    bad = {"the cut the review rejected: the bake runs on to the roof": lambda st, n: {"fuel": mode(13.0 + 0.62 * n)}, "a tank that stands still": lambda st, n: {"fuel": mode(13.0)},
           "one slow rise and no pulse": lambda st, n: {"fuel": mode(13.0 + 0.11 * n)}, "a rise that only just goes over the limit": lambda st, n: {"fuel": mode(13 + (tl.pulse(n / tl.FPS) - 13) * 1.25)}}
    for why, fn in bad.items():
        assert _said(_rows(F2_pulses=fn), "F2-pulses"), why


def test_the_gate_reads_the_rendered_fuels_own_frame():
    rows = [{k: v for k, v in st.items() if k != "fuel"} | {"fuel_f": tl.fuel_f(st), "fuel": st["fuel"]} for st in _rows()]
    assert tl.visible_action(rows)["status"] == "PASS"
    for r in rows:
        if r["segment"] == "F2-pulses":
            r["fuel_f"] = 36.0  # (the timeline's plan says otherwise; the record wins)
    assert _said(rows, "F2-pulses")
    assert 'info["fuel_f"] = tl.fuel_f(st)' in (PACKAGE / "render_tanker_film.py").read_text()


def _clock(mode, start, rate, label):
    """A shot's fuel on another clock (counted from the cut itself, as the timeline does)."""
    t0 = next(s["t0"] for s in tl.segments() if s["label"] == label)
    return lambda st, n: {"fuel": (mode, round(start + rate * (st["t"] - t0) * tl.FPS, 2), *tl.WHOLE)}


def test_i3_still_sloshes_and_shuts_no_air_in():
    """The review found holes in the pane (f1160, f1164, f1180): the walled bake shuts air in from its frame 25 on."""
    rows = [st for st in _rows() if st["segment"] == "I3-slosh"]
    assert max(sim.trapped_air("baffled", tl.fuel_f(r)) for r in rows) == 0.0 and tl.fuel_f(rows[-1]) < 24.5
    assert 0.15 < max(tl._at(sim.ceiling_share, r) for r in rows) < 0.25
    assert not _said(_rows(), "I3-slosh")
    still = lambda f: lambda st, n: {"fuel": ("baffled", f, *tl.WHOLE)}  # noqa: E731
    bad = {"\"can't stop every slosh\" over a calm tank": still(14.0), "the clock the review rejected": _clock("baffled", 16.0, 0.62, "I3-slosh"), "a frozen wave with holes in it": still(34.0),
           "another": still(36.0), "a slosh that never reaches the roof": _clock("baffled", 16.0, 0.05, "I3-slosh")}
    for why, fn in bad.items():
        assert _said(_rows(I3_slosh=fn), "I3-slosh"), why


def test_only_the_shut_in_air_fails_the_old_i3_clock():
    """The rate the review rejected passes every other bound of the gate: the hole itself is what is measured."""
    rows = [st for st in _rows(I3_slosh=_clock("baffled", 16.0, 0.62, "I3-slosh")) if st["segment"] == "I3-slosh"]
    roof = [tl._at(sim.ceiling_share, r) for r in rows]
    assert roof[0] < 0.05 and 0.10 < max(roof) < 0.90 * sim.ceiling_share("bare").max()
    assert max(sim.trapped_air("baffled", tl.fuel_f(r)) for r in rows) > 0.3 > tl.AIR == 0.01


def test_trapped_air_is_an_area_of_the_pane():
    ax, h, c = sim._fine_axes(-99.0, 99.0)
    for mode, frame in (("baffled", 23.0), ("baffled", 27.0), ("bare", 34.0)):  # (the bare bake's bubble is filled when it is drawn)
        phi = sim.drawn_field(mode, frame, ax, h, c)[0]
        assert sim.trapped_air(mode, frame) == pytest.approx(sim.shut_in(phi, ax[1], c)[3].sum() * h * h)
    assert sim.trapped_air("baffled", 23.0) == 0.0 == sim.trapped_air("bare", 34.0) and sim.trapped_air("baffled", 27.0) > 0.1


def test_the_giant_wave_is_the_bare_tanks():
    """Seen without sound the walled tank's slosh was wilder than "one giant wave": 79 % of the roof against 6 %."""
    rows = _rows()
    by = {k: [st for st in rows if st["segment"] == k] for k in ("B2-wave", "B3-slam", "I3-slosh", "I4-tame")}
    top = {k: max(tl._at(sim.ceiling_share, r) for r in v) for k, v in by.items()}
    said = next(r for r in by["B2-wave"] if r["t"] >= tl.word_at(2, "wave") - 1e-6)
    assert tl._at(sim.front_height, said) >= 0.65 and top["B3-slam"] > 1.2 * top["I3-slosh"] > top["I4-tame"]
    assert all(tl.fuel_f(r) < 28.0 for r in by["B2-wave"] + by["B3-slam"]), "its crest is whole"
    bare = lambda label, a, rate: _clock("bare", a, rate, label)  # noqa: E731
    assert _said(_rows(B2_wave=bare("B2-wave", 9.0, 0.25)), "B2-wave"), "the low wave the review rejected: 0.46 of the head on the word"
    assert _said(_rows(B2_wave=lambda st, n: {"fuel": ("bare", 9.0, *tl.WHOLE)}), "B2-wave"), "no wave at all"
    assert _said(_rows(I3_slosh=_clock("baffled", 16.0, 0.62, "I3-slosh")), "B3-slam"), "a walled slosh wilder than the giant wave"
    assert _said(_rows(B3_slam=bare("B3-slam", 14.0, 0.10)), "B3-slam"), "a wave that never strikes the roof"


def test_the_crests_stay_whole():
    """From the bare bake's frame 28 on the wave's crest is torn: crumpled film, not fuel. A2 shows such frames, with the crest out of the picture."""
    for st in _rows():
        if st["segment"] in ("B2-wave", "B3-slam", "C1-ice", "D4-room"):
            assert st["fuel"][0] == "bare" and tl.fuel_f(st) < 28.0, (st["frame"], tl.fuel_f(st))
        if st["segment"] == "A2-hit":
            assert _crest_px(st["frame"])[0] > 1080, f"frame {st['frame']}: the torn crest is in the picture"


def test_the_truck_lurches_on_the_word():
    """ "And still lurches forward": the review saw only the wave run back. Now the truck itself is thrown forward under its lens."""
    rows = [st for st in _rows() if st["segment"] == "A2-hit"]
    d = [tl.thrown(r) for r in rows]
    assert abs(d[0]) < 0.01 and 0.15 < max(d) < 0.35 and abs(d[-1] - tl.SHOVE) < 0.02 and np.abs(np.diff(d)).max() < 0.08, "thrown, then at rest, without a jump"
    assert math.radians(1.92) > max(r["pitch"] for r in rows) > rows[0]["pitch"] + math.radians(0.15), "its nose dips, and the cab stays off the springs (they meet at 1.95)"
    assert (np.diff([r["truck_y"] for r in rows]) > 0).all()
    on = next(r["t"] for r in rows if r["events"]["lurched"])
    assert tl.word_at(1, "lurches") <= on <= tl.word_end(1, "lurches")
    assert all(abs(tl.thrown(st)) < 1e-4 for st in _rows() if st["segment"] not in ("A2-hit", "C1-ice", "C2-cross")), "every other lens rides with its truck"
    assert not _said(_rows(), "A2-hit")

    def rides(st, n):  # the lens goes along with the throw, as in the cut the review rejected: nothing is seen of it
        return {"cam": dict(st["cam"], loc=(st["cam"]["loc"][0], st["cam"]["loc"][1] + tl.thrown(st), st["cam"]["loc"][2]))}
    bad = {"no lurch": rides, "a truck thrown back": lambda st, n: {"truck_y": st["truck_y"] - 2 * tl.thrown(st)}, "thrown before the word": lambda st, n: {"truck_y": st["truck_y"] - tl.thrown(st) + tl.SHOVE},
           "a truck that falls back again": lambda st, n: {"truck_y": st["truck_y"] - (tl.thrown(st) if n > 12 else 0.0)}, "a nose that does not dip": lambda st, n: {"pitch": rows[0]["pitch"]}}
    for why, fn in bad.items():
        assert _said(_rows(A2_hit=fn), "A2-hit"), why


def test_the_warm_fuels_line_climbs_and_stays_on_the_pane():
    """D2's surface used to leave the pane halfway: a plain panel. It rises through the shot, over a cut without a step, and never leaves."""
    rows = _rows()
    a, b = ([st for st in rows if st["segment"] == k] for k in ("D1-fill", "D2-warm"))
    edge = K.B * math.sqrt(1 - (K.CUT_X / K.A) ** 2)
    z = [K.level_z(r["level"]) for r in b]
    assert abs(a[-1]["level"] - b[0]["level"]) < 0.002 and z[-1] - z[0] > 0.10 and (np.diff(z) >= 0).all()
    assert max(z) < edge - 0.004 and b[-1]["events"]["expanded"] and not b[0]["events"]["expanded"]


def _pane_outline(part):
    """The outer vertices of one compartment's pane: (points, their normals, how far each lies behind the cut)."""
    m = sim._surface(*sim._calm(*part), ends=part[:2])
    V, F = m["V"], m["F"]
    h = 0.045 / sim.FINE
    q = F[(V[:, 0] < K.CUT_X + 0.5 * h - 1e-6)[F].all(1)]
    E = np.sort(np.concatenate([q[:, [a, (a + 1) % 4]] for a in range(4)]), 1)
    edge, n = np.unique(E, axis=0, return_counts=True)
    rim = np.unique(edge[n == 1])
    return V[rim], m["N"][rim]


def test_the_pane_ends_in_a_straight_line_on_every_wall():
    """A strip one cell wide used to stand beside each wall, stepping with the grid: a square band with blunt ends (f1033, f1073)."""
    parts = tl.frame_state(1033)["fuel"][1]
    assert len(parts) == 3
    for part in parts:
        y0, y1, level = part[:3]
        P, N = _pane_outline(part)
        assert np.abs(P[:, 0] - K.CUT_X).max() < 1e-9 and (N[:, 0] == -1).all(), "flat to its very edge"
        y = P[:, 1] - g.dish(0.05)(K.CUT_X, P[:, 2])
        low = (P[:, 2] < level - 0.03) & (np.abs(P[:, 2]) < 0.77)
        for wall, into in ((y0, 1), (y1, -1)):
            if abs(wall) < 50:
                d = (y - wall)[low & (np.abs(y - wall) < 0.022)] * into
                assert len(d) > 30 and np.abs(d - (K.SHELL / 2 - 0.0002)).max() < 1e-4, "on the wall's near face, all the way down"
        if y1 > 50:
            head = P[:, 1] - K.HEAD * np.sqrt(np.clip(1 - np.hypot(K.CUT_X / K.A, P[:, 2] / K.B) ** 2, 0, 1))
            on = low & (np.abs(head) < 0.022) & (np.abs(P[:, 2]) < 0.6)
            assert on.sum() > 30 and np.abs(head[on]).max() < 5e-4, "and on the front head"
        top = (P[:, 1] > max(y0, -10.9) + 0.12) & (P[:, 1] < min(y1, 0.0) - 0.05) & (np.abs(P[:, 2] - level) < 0.022)
        assert top.sum() > 100 and np.abs(P[top, 2] - level).max() < 1e-4, "its upper edge is the surface itself"


def test_i4_tames_the_wave_and_the_gate_would_say_so():
    """ "But they can tame it": the old check read only the truck's nose, and passed while the fuel ran along 69 % of the roof."""
    rows = [st for st in _rows() if st["segment"] == "I4-tame"]
    wet = [tl._at(sim.front_height, r) for r in rows]
    assert max(tl._at(sim.ceiling_share, r) for r in rows) <= tl.CALM and wet[-1] - wet[0] > 0.30 and (np.diff(wet) >= 0).all()
    assert not _said(_rows(), "I4-tame")
    fuel = lambda f: {"fuel": ("baffled", f, *tl.WHOLE)}  # noqa: E731
    bad = {"the run-away wave": lambda st, n: fuel(40.0), "the cut the review rejected: the fuel on the truck's own clock": lambda st, n: fuel(2.0 + n), "fuel that stands still": lambda st, n: fuel(14.0),
           "a truck that does not brake": lambda st, n: {"pitch": 0.0}, "a tank without walls": lambda st, n: {"walls": "none"}}
    for why, fn in bad.items():
        assert _said(_rows(I4_tame=fn), "I4-tame"), why


def test_the_slam_does_not_rewind_the_wave():
    """The cut from the gathering wave to the slam: the fuel used to jump 24 baked frames back, from a full front to a half empty one."""
    rows = _rows()
    a, b = ([st for st in rows if st["segment"] == k] for k in ("B2-wave", "B3-slam"))
    step = tl.fuel_f(b[0]) - tl.fuel_f(a[-1])
    assert -0.5 <= step <= 1.0, step
    assert abs(tl._at(sim.front_height, b[0]) - tl._at(sim.front_height, a[-1])) < 0.05, "nor does it fall down the head over the cut"
    assert (np.diff([tl.fuel_f(r) for r in a]) > 0).all() and (np.diff([tl.fuel_f(r) for r in b]) > 0).all()
    assert not b[0]["events"]["slammed"] and b[-1]["events"]["slammed"] and tl._at(sim.front_height, b[-1]) == 1.0
    f1, f2 = ([st for st in rows if st["segment"] == k] for k in ("F1-squeeze", "F2-pulses"))
    assert -2.5 <= tl.fuel_f(f2[0]) - tl.fuel_f(f1[-1]) <= 1.0 and tl._at(sim.front_height, f1[-1]) - tl._at(sim.front_height, f2[0]) < 0.25, "nor does the walled tank's fuel fall from the roof to rest over a cut"


def test_the_opening_wave_runs_forward_and_never_rewinds():
    """Leans at frame 0, strikes on "brakes", runs on over the cut into A2 and has half of the front roof inside "lurches"."""
    rows = [st for st in _rows() if st["segment"] in ("A1-lurch", "A2-hit")]
    steps = np.diff([tl.fuel_f(r) for r in rows])
    assert steps.min() >= 0.19 and steps[0] == 1.0, "the fuel moves on every frame, at the bake's own speed over the loop's seam"
    front = [tl._at(sim.front_height, r) for r in rows]
    assert 0.2 < front[0] < 0.6 and (np.diff(front[:20]) >= 0).all(), "it climbs the front head, it does not fall back from it"
    hit = next(r["t"] for r in rows if r["events"]["struck"])
    assert abs(hit - tl.word_at(1, "brakes")) < 0.10
    over = next(r["t"] for r in rows if r["events"]["rolled"])
    assert tl.word_at(1, "lurches") <= over <= tl.word_end(1, "lurches")
    last = tl.frame_state(tl.frame_count() - 1)
    assert tl.fuel_f(rows[0]) - tl.fuel_f(last) == 1.0
    fuel = lambda f: {"fuel": ("bare", f, *tl.WHOLE)}  # noqa: E731
    assert _said(_rows(A1_lurch=lambda st, n: fuel(23.0 + min(n, 5) + 0.08 * n)), "A1-lurch"), "the stalled wave the review rejected"
    assert _said(_rows(A1_lurch=lambda st, n: fuel(30.0 - 0.2 * n)), "A1-lurch"), "a wave running backwards"
    assert _said(_rows(A2_hit=lambda st, n: fuel(15.0 + 0.6 * n)), "A2-hit"), "the rewind over the cut the review rejected"


@pytest.mark.parametrize("key", [("bare", 30.99, -99.0, 99.0), ("baffled", 21.0, -99.0, 99.0)])
def test_fuel_against_the_plate_has_no_skin(key):
    """Between fuel and plate there is no air: the light finds a skin on the free surface and on the pane of the cut alone."""
    m = sim.fuel_mesh(key)
    V, seat = m["V"] - (0, 0, g.TZ), m["seat"] > 0.5
    c = K.container(V[:, 0], V[:, 1], V[:, 2])
    pane = V[:, 0] < K.CUT_X + 0.005
    assert not seat[pane].any() and seat[(c > -0.004) & (V[:, 0] > K.CUT_X + 0.03)].mean() > 0.995 and not seat[c < -0.03].any()


def test_the_surface_line_has_no_teeth():
    """The bright line on the pane: along the free surface every vertex near it carries it, none is left dark between two bright ones."""
    m = sim.fuel_mesh(("bare", 30.0, -99.0, 99.0))
    V, rim = m["V"], m["rim"]
    on = np.abs(V[:, 0] - K.CUT_X) < 0.02
    y = np.round((V[on][:, 1]) / 0.045).astype(int)
    best = np.array([rim[on][y == k].max() for k in range(int(-9.0 / 0.045), int(-3.5 / 0.045))])
    assert sim.RIM >= sim.bake("bare")["voxel"] and best.min() > 0.45, best.min()


def test_sound_cues_sit_on_the_picture():
    from benchmarks.tanker_baffles import tanker_sfx as sfx

    stems, events = sfx.render(int(tl.film_seconds() * sfx.SR))
    assert set(sfx.CUES) <= {s["label"] for s in tl.segments()}
    for label, line, word in (("A2-hit", 1, "lurches"), ("B3-slam", 2, "slams")):
        t = [e["film_s"] for e in events if e["segment"] == label and "hits the front wall" in e["sound"]]
        assert len(t) == 1 and tl.word_at(line, word) - 0.10 <= t[0] <= tl.word_end(line, word) + 0.25
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert all(np.isfinite(v).all() and np.abs(v).max() < 1.0 for v in stems.values())
    kinds = " ".join(e["sound"] for e in events)
    assert all(w in kinds for w in ("air brakes", "tyres scrub", "groan", "squeezing through", "slosh" if "slosh" in kinds else "wave gathers"))


def test_the_marker_lamps_sit_on_the_guard_bar():
    bar = -11.16 - 0.05  # trailer_frame's bar: its rear face
    assert abs(g.lamps()[0][:, 1].max() - bar) < 1e-9 and np.abs(g.trailer_frame()[0][:, 1] - bar).min() < 1e-9, "no half millimetre between them"


def _crest_px(f):
    """Where the wave's front (the first place behind the head where the fuel no longer reaches the roof) stands across the picture."""
    st, b = tl.frame_state(f), sim.bake("bare")
    y = b["origin"][1] + b["voxel"] * np.arange(b["q"].shape[2])
    z = b["origin"][2] + b["voxel"] * np.arange(b["q"].shape[3])
    wet = sim.field("bare", st["fuel"][1])[int((-0.3 - b["origin"][0]) / b["voxel"])] < 0
    low = [v for v, w in zip(y, wet) if v < 0 and not w[(z > 0.45) & (z < 0.70)].any()]
    px, _ = say.project(st["cam"], (sim.sprung(st) @ (K.CUT_X, max(low), g.TZ + 0.5, 1.0))[:3])
    return px[0]


def test_the_opening_brakes_with_its_wave_in_the_picture():
    last = math.ceil(tl.segments()[0]["t1"] * tl.FPS - 1e-9) - 1
    for f in range(0, last + 1, 4):
        x, y = _crest_px(f)
        assert 0 < x < 1080 and 0 < y < 1160, f"frame {f}: the wave's front is out of the picture ({x:.0f}, {y:.0f})"
    a, b = tl.frame_state(0), tl.frame_state(last)
    assert 1.5 <= math.degrees(a["pitch"]) <= 2.0 and 1.5 <= math.degrees(b["pitch"]) <= 2.0 and abs(a["cam"]["roll"]) <= 4
    assert b["truck_y"] - a["truck_y"] > 25 and b["fuel"][1] > a["fuel"][1] + 5, "the truck skids on at full speed under the slowed wave"


def test_motion_blur_reads_both_sides_of_every_frame():
    segs, n = tl.segments(), tl.frame_count()
    assert tl.beside(0, -1, segs) == (n - 1, None) and tl.beside(n - 1, n, segs) == (0, None), "the loop's ends are neighbours"
    for i, s in enumerate(segs):
        first = math.ceil(s["t0"] * tl.FPS - 1e-9)
        last = (math.ceil(segs[i + 1]["t0"] * tl.FPS - 1e-9) if i + 1 < len(segs) else n) - 1
        for f, k in ((first, -1), (last, 1)):
            if not 0 <= f + k < n:
                continue
            here, in_shot, over = tl.frame_state(f, segs), tl.frame_state(f - k, segs), tl.frame_state(*[tl.beside(f, f + k, segs)[0], segs, tl.beside(f, f + k, segs)[1]])
            assert over["segment"] == here["segment"] == s["label"]
            assert abs((over["truck_y"] - here["truck_y"]) - (here["truck_y"] - in_shot["truck_y"])) < 0.06, f"{s['label']}: the truck's motion breaks at frame {f}"


# ---------------------------------------------------------------- look, files, workflow


def test_assets_are_pinned_and_listed():
    plan = (ROOT / "docs/episodes/ep74-plan.md").read_text()
    assert len(assets.PINS) >= 20 and "CC0" in assets.LICENSE
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha[:16] in plan and name.split("/")[-1] in plan, name
    skies = [n for n in assets.PINS if n.endswith("_4k.exr")]
    assert len(skies) == 1
    used = (PACKAGE / "tanker_set.py").read_text() + (PACKAGE / "tanker_road.py").read_text()
    for scan in {Path(n).name.rsplit("_", 2)[0].removesuffix("_nor").removesuffix("_diff").removesuffix("_rough") for n in assets.PINS if n not in skies}:
        assert f'"{scan}"' in used, f"{scan} is fetched but never used"


def test_no_toy_colours_and_nothing_glows():
    src = (PACKAGE / "tanker_set.py").read_text() + (PACKAGE / "tanker_road.py").read_text()
    assert "Emission" not in src
    body = re.sub(r"(?m)^FUEL = .*$", "", src)
    for rgb in re.findall(r"\((0\.\d+), (0\.\d+), (0\.\d+)\)", body):
        v = list(map(float, rgb))
        assert max(v) - min(v) <= 0.27 or v in ([0.50, 0.315, 0.055], [0.80, 0.66, 0.44]), rgb  # (a road's worn yellow paint, the fuel's froth)
    from benchmarks.realism.params import quality_report
    from benchmarks.tanker_baffles.render_tanker_film import DAYLIGHT

    render = (PACKAGE / "render_tanker_film.py").read_text()
    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert "R=DAYLIGHT" in render and 'world="keep"' in render


def test_the_pane_of_the_cut_mirrors_nothing():
    """The owner's note: clouds stood on the sawn face of the fuel, as on a shop window. Its real surface keeps its mirror."""
    src = (PACKAGE / "tanker_set.py").read_text()
    body = src[src.index("def fuel("):src.index("def materials(")]
    assert "BsdfGlossy" not in body and "ShaderNodeFresnel" not in body and not re.search(r"SHEEN|SKY_TINT|LEAN", src)
    assert 'on_the_cut(mt), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)), b.inputs["Specular Tint"]' in body and "(body.outputs[0], skin.inputs[1])" in body


def test_renderer_reads_without_blender():
    from benchmarks.tanker_baffles import render_tanker_film as R

    assert len(R.sources_sha()) == 64 and R.JOINTS and R.ANCHORS == sim.ANCHORS and R.SEATS is sim.SEATS and R.tl is tl
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))
    assert set(R.FILL) | set(R.EXPOSE) <= {s["label"] for s in tl.segments()}
    r = (PACKAGE / "render_tanker_film.py").read_text()
    assert 'ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}' in r and 'ctx["points"][st["subject"][0]]' in r


def test_the_light_film_profile_is_a_flag_and_changes_nothing_else(monkeypatch):
    """The 1080 x 1920 film for a dollar or two: --film-light. Without the flag every render is the one the reviews judged."""
    from dataclasses import asdict
    from types import SimpleNamespace as NS

    from benchmarks.realism import params as RP
    from benchmarks.tanker_baffles import render_tanker_film as R

    std, light = asdict(R.DAYLIGHT), asdict(R.FILM_LIGHT)
    assert std["noise_threshold"] == RP.QUALITY.noise_threshold == 0.005 and std["still_samples"] == 32, "the default is what it was"
    assert RP.quality_report(R.DAYLIGHT, 256, R.FRAME, std["noise_threshold"])["quality"] is True
    assert RP.quality_report(R.FILM_LIGHT, 64, R.FRAME, light["noise_threshold"])["below_quality"] == ["sampling"], "the noise threshold alone is under the tier, and it says so"
    assert {k for k in std if std[k] != light[k]} == {"noise_threshold"} and light["noise_threshold"] == 0.03, "same lens, blur, light and grade"
    assert R.LIGHT_MIN >= 16, "no pixel stops on a guess"
    monkeypatch.setattr(sys, "argv", ["blender", "--", "--out", "x"])
    assert R.arguments().film_light is False
    monkeypatch.setattr(sys, "argv", ["blender", "--", "--out", "x", "--film-light", "--samples", "64", "--res-scale", "1"])
    assert R.arguments().film_light is True
    for asked in (64, 96, 256):
        assert RP.sample_budget(R.DAYLIGHT, asked, R.FRAME) == asked, "never under the samples asked for"
    assert RP.sample_budget(R.DAYLIGHT, 16, R.FRAME) == 64

    class Cards(list):
        """Blender's Cycles preferences on a machine with these devices."""
        compute_device_type = "NONE"
        devices = property(lambda self: self)

        def get_devices_for_type(self, kind):
            return [d for d in self if d.type in (kind, "CPU")]

    def scene(*kinds):
        cards = Cards(NS(name=f"{k} device", type=k, use=False) for k in kinds)
        monkeypatch.setattr(R, "bpy", NS(context=NS(preferences=NS(addons={"cycles": NS(preferences=cards)}))), raising=False)
        cy = NS(device="CPU", denoiser="OPENIMAGEDENOISE", samples=64, adaptive_threshold=0.03, adaptive_min_samples=16, max_bounces=9, transmission_bounces=7)
        return cards, dict(realism=NS(R=R.DAYLIGHT), sc=NS(cycles=cy))

    cards, ctx = scene("CPU", "CUDA", "OPTIX")
    before = dict(vars(ctx["sc"].cycles))
    assert R.light_record(ctx) == {}, "a standard frame's record is what it was"
    R.film_light(ctx)
    after = vars(ctx["sc"].cycles)
    assert ctx["realism"].R is R.FILM_LIGHT and {k for k in after if after[k] != before[k]} == {"device"} and after["device"] == "GPU"
    assert cards.compute_device_type == "OPTIX" and [d.type for d in cards if d.use] == ["OPTIX"]
    assert R.light_record(ctx)["cards"] == ["OPTIX device"] and R.light_record(ctx)["device"] == "GPU"
    cards, ctx = scene("CPU")
    R.film_light(ctx)
    assert ctx["sc"].cycles.device == "CPU" and ctx["cards"] == [] and cards.compute_device_type == "NONE", "no card: the CPU, and the record says so"

    src = (PACKAGE / "render_tanker_film.py").read_text()
    main = src[src.index("def main("):]
    assert main.index("build(a.source") < main.index("    if a.film_light:\n        film_light(ctx)") < main.index("render_one("), "after build(), which forgets the card"
    assert src.count("film_light(ctx)") == 2, "the flag is the only way in"
    assert "read_factory_settings" in src[src.index("def build("):src.index("def graphics_card(")]
    assert "--film-light" in (ROOT / "docs/episodes/ep74-plan.md").read_text()
    assert "film-light" not in (ROOT / ".github/workflows/ep74-tanker-baffles-film.yml").read_text()


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.tanker_baffles import assemble_tanker_film as film
    from benchmarks.tanker_baffles import tanker_overlay

    assert film.text_on_screen()["status"] == "PASS"
    for s in tl.segments():
        st = state(s["label"], 0.96)
        im = Image.new("RGB", (270, 480), (90, 86, 80))
        out = tanker_overlay.frame(im, [], st, {"gap": [135, 240]}, im)
        assert out.size == im.size
        if s["shot"].get("circle"):
            assert out.tobytes() != tanker_overlay.frame(im, [], st, {"gap": None}, im).tobytes()


def test_review_keeps_the_ring_but_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.tanker_baffles import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    raw = Image.new("RGB", review.SIZE, (80, 80, 80))
    review.picture(raw, tl.frame_state(0), {"gap": None})
    st = state("D3-law", 0.96)
    with pytest.raises(ValueError, match="Missing screen position"):
        review.picture(raw, st, {"gap": None})
    marked = review.picture(raw, st, {"gap": [540, 960]})
    assert marked.tobytes() != review.picture(raw, dict(st, fx=dict(st["fx"], draw=[])), {"gap": None}).tobytes()


def test_review_request_plans_whole_shots():
    from benchmarks.tanker_baffles import review_request as rr

    assert rr.STILLS_PATH == "examples/experiments/tanker-baffles-review-stills.json" and rr.REEL_PATH == "examples/experiments/tanker-baffles-review-reel.json"
    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    ranges, _ = rr.shard_ranges(12, 0.5, 32)
    assert ranges == [] or all("frames" in r for r in ranges)
    assert not (PACKAGE / "shard_costs.json").exists(), "costs are measured, not guessed"


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.tanker_baffles.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep74-level-c.json"
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep74-tanker-baffles", head_sha="a" * 40, path=".github/workflows/ep74-tanker-baffles-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/tanker-baffles-film-request.json", run, [dict(name="ep74-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    monkeypatch.setattr(tl, "estimated", lambda: False)
    assert delivery_request(request, *args) == dict(film=True, res_scale=1, samples=64, shard=12)
    assert delivery_request(dict(request, samples=256), *args)["samples"] == 256, "the GPU film's sample count is accepted"
    for bad in (dict(film=False), dict(samples=32), dict(samples="256"), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep73-cv-boot"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


@pytest.mark.parametrize("row,open_", [("| 필수 1 | 연료 | 고칠 것 |", True), ("| 필수 수정 | 연료 | 고칠 것 |", True), ("| **필수1** | 연료 |", True), ("| 필수(본 렌더 전) | 연료 |", True), ("| 필수 | 연료 |", True),
                                       ("| 권장 | 연료 |", False), ("| 필수 없음 | - |", False), ("| 필수적이지 않음 | - |", False)])
def test_an_open_task_in_a_table_blocks_the_film(row, open_):
    from benchmarks.tanker_baffles.delivery import _check_permission, _report_lines

    lines = list(_report_lines("## 최종 판정: 승인\n## 남은 수정\n| 우선순위 | 항목 |\n|---|---|\n" + row + "\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"))
    if open_:
        with pytest.raises(ValueError, match="permission must agree"):
            _check_permission(lines)
    else:
        _check_permission(lines)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep74-tanker-baffles-film.yml").read_text()
    assert "branches: [ep74-tanker-baffles]" in w and "render_tanker_film.py" in w and "benchmarks/tanker_baffles/assemble_tanker_film.py" in w
    assert not re.search(r"muffler|reassembl|ep7[23]|cv.boot|frames_run", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
        assert not (ROOT / f"examples/experiments/{name}.json").exists() or not tl.estimated(), "no review or film before the recording"
    assert "artifacts?name=still-check" in w and 'assert not still.get("stills_only", False)' in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep74-tanker-baffles'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    for text in (w, (ROOT / ".github/workflows/still-check.yml").read_text()):
        assert text.count("'benchmarks/tanker_baffles/tanker_assets.py'") == 2 and "tanker_assets.fetch()" in text
    plan = (ROOT / "docs/episodes/ep74-plan.md").read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and "## Decisions" in plan and "## Review log" in plan
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()
    beats = json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]
    assert [b["narration_en"] for b in beats] == say.LINES


def test_every_sentence_has_a_source():
    facts = (ROOT / "examples/episodes/ep74-facts/README.md").read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) · ([^|]+)\| ([^|]+)\|", facts, re.M)
    spoken = [(i, k.strip()) for i, line in enumerate(say.LINES, 1) for k in re.findall(r"[^.!?…]+[.!?…]+", line)]
    rows = [(int(i), text.strip()) for i, _, text, _ in table]
    assert rows == [q for q in spoken if not q[1].endswith("…")], "each sentence word for word (the last one only runs into the opening)"
    for i, k, _, basis in table:
        assert set(re.findall(r"\b([A-Z])\b", basis)) & tags, f"{i}{k} names no source"
    assert Counter(i for i, _ in rows)[4] == 3
