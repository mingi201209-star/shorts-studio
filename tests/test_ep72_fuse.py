"""EP.72 regressions. Numeric checks cannot stand in for the muted picture review."""

from PIL import Image

from benchmarks import hook_gate
from benchmarks.blade_fuse import assemble_fuse_film as edit
from benchmarks.blade_fuse import fuse_overlay as overlay
from benchmarks.blade_fuse import fuse_say_show as sync
from benchmarks.blade_fuse import fuse_sim as sim
from benchmarks.blade_fuse import fuse_timeline as tl


def test_late_name_cannot_be_moved_to_hook():
    result = tl.pace()
    assert result["status"] == "PASS" and result["script"]["payoff_line"] == 8
    assert set(result["script"]["named_in_line"]) == {"blade fuse", "short circuit", "insulation"}
    assert sync.LINES[-1].endswith("That's the blade fuse.")
    assert not {"why", "cars", "have", "blade", "fuses", "fuse"} & set(
        sync.LINES[0].lower().split()
    )
    assert hook_gate.length_rule(60.01)
    assert (
        hook_gate.script_rule(
            ["blade fuse"] + sync.LINES[1:],
            ["blade", "fuse"],
            [],
            tl.line_starts(),
            tl.total_seconds(),
        )["status"]
        == "FAIL"
    )
    assert hook_gate.first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert edit.voice_onset(tl._audio())["status"] == "PASS"
    assert tl.frame_state(round(tl.word_at(8, "blade") * tl.FPS))["segment"] == tl.REVEAL
    assert all(
        s["shot"]["stage"] != "fuse" for s in tl.segments() if s["t0"] < 0.7 * tl.total_seconds()
    )


def test_fault_before_open():
    assert (
        sim.fuse_physics()["status"]
        == tl.scene_alignment()["status"]
        == tl.loop_seam()["status"]
        == "PASS"
    )
    rows = [tl.frame_state(i) for i in range(tl.frame_count())]
    assert tl.visible_action(rows)["status"] == "PASS"
    assert rows[0]["sparks"] == 1
    assert abs(rows[-1]["phase"] + 1 / tl.FPS) < 1e-7
    assert all(0.9 <= s["t1"] - s["t0"] <= 3.3 for s in tl.segments())
    assert min(r["t"] for r in rows if r["set"] == "loom" and r["clearance"] == 0) >= tl.word_at(
        4, "touches"
    )
    assert min(r["t"] for r in rows if r["gap"] > 0) >= tl.word_at(8, "melts")
    assert all(s["part"]["groups"] for s in tl.segments())


def test_every_word_and_card():
    p = sync.prediction()
    assert p["status"] == "PASS" and not p["uncovered"] and p["visibility"] == "UNMEASURED", p[
        "problems"
    ]
    assert {c["card"] for c in sync.CLAIMS if c["card"]} == {c["text"] for c in tl.cards()}
    events = {c["word"] for c in sync.CLAIMS if c["kind"] == "event"}
    assert {
        "switch",
        "flows",
        "rubs",
        "touches",
        "surges",
        "heats",
        "melt",
        "melts",
        "gap",
        "breaks",
        "lose",
        "save",
    } <= events
    assert len([c for c in sync.CLAIMS if c["kind"] == "exempt"]) <= 2


def test_no_substitution_for_measured_motion():
    rows = [sync.show_state(i) for i in range(tl.frame_count())]
    frames = [{"parts": [{"show": row}]} for row in rows]
    assert edit.measured_sync(frames)["status"] == "FAIL"
    for row in rows:
        for o in row["objects"].values():
            o["visible"] = 0.85
    assert edit.measured_sync(frames)["status"] == "PASS"
    for row in rows:
        row["state"]["open"] = False
    assert edit.measured_sync(frames)["status"] == "FAIL"
    assert edit.measured_sync([{"parts": [{}]}])["status"] == "FAIL"


def test_captions_and_marks():
    assert edit.text_on_screen()["status"] == "PASS"
    text = edit.captions_ass(tl._audio(), (tl.AUDIO_DIR / "film.ass").read_text())
    assert 0 < edit.base.widest_popped_px(text) <= edit.captions.MAX_LINE_PX
    for line, word in [(1, "spark"), (3, "edge"), (8, "gap")]:
        f = round((tl.word_at(line, word) + 0.16) * tl.FPS)
        st = tl.frame_state(f)
        marks = []
        im = Image.new("RGB", (1080, 1920))
        pts = {k: v["centre"] for k, v in sync.show_state(f)["objects"].items()}
        pts.update(contact_line=[547, 730], neck=[515, 854])
        pic = overlay.frame(im, st, pts, marks, muted=True)
        if line != 1:
            assert marks[0]["centre"] == pts["contact_line" if line == 3 else "neck"]
        assert bool(pic.getbbox()) == bool(marks) == (line != 1)
        assert overlay.frame(im, st, pts, []).getbbox()


def test_every_claim_has_a_silent_triptych():
    from benchmarks.blade_fuse import fuse_review

    frames = fuse_review.frame_list()
    assert set(range(420, 428)) | set(range(973, 991)) <= set(frames)
    assert frames[0] == 0 and frames[-1] == tl.frame_count() - 1
    assert len(fuse_review.probes()) == len(sync.CLAIMS)
    for row in fuse_review.probes():
        before, on, after = row["frames"]
        assert before < on < after
        assert all(tl.frame_state(f)["segment"] == row["cut"] for f in row["frames"])


def test_action_reads_shader_evidence_and_keeps_original_fault():
    frames = []
    for f in range(tl.frame_count()):
        r = tl.frame_state(f)
        if r["segment"] == "I2-spared":
            assert r["wear"] == 1 and r["clearance"] == 0
        bypass = r.pop("bypass")
        r["show"] = {"signals": {"bypass": bypass * r["flow"]}}
        frames.append({"frame": f, "parts": [r]})
    assert edit.visible_action(frames, tl.segments())["status"] == "PASS"
    for fr in frames:
        fr["parts"][0]["show"]["signals"]["bypass"] = 0
    assert edit.visible_action(frames, tl.segments())["status"] == "FAIL"


def test_channel_cards_leave_mechanism_clear():
    # Full-strength title cards must not paint over the lamp or fuse link.
    for f in [0, 110, 240, 358, 424, 582, 867, 929, 987]:
        st = tl.frame_state(f)
        im = Image.new("RGB", (1080, 1920))
        ink = overlay.frame(im, st, {}, []).getbbox()
        assert ink and ink[1] > 15
        subject = sync.show_state(f)["objects"][st["part"]["name"]]
        assert ink[3] <= subject["centre"][1] - subject["size"][1] / 2, (f, ink[3], subject)


def test_jacket_seat_survives_the_cut_and_wear():
    import math

    from benchmarks import part_contact as pc
    from benchmarks.blade_fuse import fuse_geom as g

    assert not {"feed", "conductor", "shell"} & set(g.ANCHORS)
    assert g.SEAT_TOL <= 0.00003
    for f in range(1109):
        st = tl.frame_state(f)
        if st["set"] != "loom":
            continue
        c = st["clearance"]
        if st["segment"].startswith(("B", "C")):
            assert c == 1 and st["wear"] == 0
        if c > 0:
            for side in (-1, 1):
                x, _, z = g.jacket_point(
                    side, 1.5 * math.pi, 0.0, True, st["wear"], c, st["released"]
                )
                assert abs(x + st["offset"]) <= 0.9
                assert abs(z + g.R + c) < 1e-7
        else:
            assert g.loaded_seats(st) == [("conductor", "tab")]
    # A tenth of a millimetre must fail even if the conductor is touching
    # some other part of the loom and the default tolerance would pass.
    assert pc.judge(
        ["conductor", "tab"],
        {("conductor", "tab"): 0.0001},
        [pc.joint("conductor", "tab")],
        ["tab"],
        tol=g.SEAT_TOL,
    )


def test_silent_read_requires_shape_and_current_changes():
    import math

    from benchmarks.blade_fuse import fuse_geom as g

    rows = [tl.frame_state(f) for f in range(tl.frame_count())]
    assert all(r["gap"] == 0 for r in rows[:972])
    assert 0.12 < rows[973]["gap"] < sim.SLIT
    assert all(0.12 < r["gap"] <= sim.SLIT for r in rows[973:982])
    assert rows[982]["gap"] > sim.SLIT
    assert 0.02 < rows[1015]["lamp"] < rows[1012]["lamp"] < rows[1008]["lamp"] < 0.15
    assert all(rows[f]["lamp"] > rows[f + 1]["lamp"] for f in range(1008, 1018))
    assert rows[1018]["lamp"] < 0.01
    assert rows[940]["neck"] == 1.0 and rows[987]["gap"] > 1.7
    assert rows[460]["bypass"] == 0 and rows[466]["bypass"] > 0
    assert all(
        r["flow"] > 2 and r["bypass"] == 1 for r in rows if r["segment"].startswith(("F", "G"))
    )
    assert rows[240]["barrier"] == 0 and rows[269]["barrier"] == 1
    assert rows[1035]["heat"] > 0.9 and rows[1045]["heat"] == 0
    assert next(c for c in sync.CLAIMS if c["word"] == "save")["subjects"] == ("wire",)

    def lowest(f):
        st = rows[f]
        return min(
            g.jacket_point(
                -1, math.radians(258.75), u, True, st["wear"], st["clearance"], st["released"]
            )[2]
            for u in g.RINGS
        )

    assert lowest(687) < lowest(675) - 2.4
    assert g.jacket_point(-1, math.radians(240), 0, True, 0.31, 0.84)[0] < -1
    assert g.jacket_point(-1, math.pi / 2, 0, True, 0.31, 0.84)[0] == 0


def test_full_inspection_section_is_tangent_before_breach():
    import math

    from benchmarks.blade_fuse import fuse_geom as g

    for f in range(349, 424):
        st = tl.frame_state(f)
        c = st["clearance"]
        for i in range(48, 97):
            for u in (0, 0.25, 0.70, 0.85, 1):
                _, y, z = g.jacket_point(
                    1, i * math.tau / 96, u, True, st["wear"], c, st["released"]
                )
                assert z + g.R + c >= -1e-8, (f, i, u)
                assert math.hypot(y, z) >= g.R - 1e-8


def test_abrasion_motion_across_contact():
    """Track matching vertices in world mm, including the 423/424 handover."""
    import math

    from benchmarks.blade_fuse import fuse_geom as g

    poses = [tl.frame_state(f) for f in range(328, 444)]
    worst = (0.0, 0)
    for side in (-1, 1):
        for i in range(54, 139):
            a = math.tau * i / 96
            for outer in (True, False):
                for u in (0, 0.25, 0.6, 1):
                    prev = None
                    cold = g.jacket_point(side, a, u, outer, 0, 1)
                    for st in poses:
                        x, y, z = g.jacket_point(
                            side, a, u, outer, st["wear"], st["clearance"], st["released"]
                        )
                        if math.sin(a) >= 0:
                            assert (x, y, z) == cold
                        world = x + st["offset"], y, z + st["clearance"] - 1
                        if prev is not None:
                            step = math.dist(prev, world)
                            worst = max(worst, (step, st["frame"]))
                            if 420 <= st["frame"] <= 427:
                                assert step < 0.20, (st["frame"], step)
                        prev = world
    assert worst[0] < 0.60, worst


def test_early_or_missing_slit_and_early_recoil_fail():
    rows = [tl.frame_state(i) for i in range(tl.frame_count())]
    for i, gap in ((951, 0.16), (976, 1.8)):
        bad = rows.copy()
        bad[i] = dict(rows[i], gap=gap)
        assert tl.visible_action(bad)["status"] == "FAIL"
    assert (
        tl.visible_action([dict(r, gap=0) if r["frame"] < 982 else r for r in rows])["status"]
        == "FAIL"
    )


def test_actual_tip_and_lip_markers_follow_evaluated_meshes():
    import numpy as np

    from benchmarks.blade_fuse import fuse_geom as g

    tab = np.array([[-2, 0, -8], [2, 0, -8], [-0.9, -2.4, -g.J], [0.9, 2.4, -g.J]])
    for dz in (-0.75, 0):
        # Far end of the link is much higher than the marker.
        tip = np.array([[0.16, -0.25, dz - 0.06], [0.16, 0.25, dz + 0.06], [4, 0, 2]])
        targets = g.marker_targets({"tab": tab, "link1": tip, "link-1": tip * [-1, 1, 1]})
        assert np.allclose(targets["neck"], (0, 0, dz))
        assert np.allclose(targets["contact_line"], (0, 0, -g.J))
    for f in (973, 981, 985):
        st = tl.frame_state(f)
        pts = {"link": [540, 690], "neck": [540, 830]}
        marks = []
        overlay.frame(Image.new("RGB", (1080, 1920)), st, pts, marks, muted=True)
        assert marks[0]["centre"] == pts["neck"]
        marks = []
        overlay.frame(Image.new("RGB", (1080, 1920)), dict(st, gap=0), pts, marks, muted=True)
        assert not marks


def test_no_residual_web_against_steel_during_melt_and_rewind():
    import math

    from benchmarks.blade_fuse import fuse_geom as g

    for f in [*range(419, 445), *range(676, 691), *range(780, 794)]:
        st = tl.frame_state(f)
        # Last support must still be on the flat, then clear the shoulder.
        lip = 0.32 + 1.30 * st["released"]
        if st["clearance"] > 0:
            assert lip <= 0.9 and st["clearance"] >= g.MIN_WALL
        else:
            assert lip > 0.9 + g.MIN_WALL
        if st["wear"] > 1:
            assert st["released"] == 1
            for side in (-1, 1):
                for i in range(54, 96):
                    for u in g.RINGS:
                        x, _, z = g.jacket_point(
                            side, i * math.tau / 96, u, True, st["wear"], 0, st["released"]
                        )
                        if abs(x) < g.EDGE:
                            # Clearance against both the tab top and the sloping shoulder.
                            height = -g.R - max(0, abs(x) - 0.9) * (4.4 - g.J) / (g.EDGE - 0.9)
                            assert z > height + 0.02, (f, x, z)


def test_finite_jacket_rim_and_steel_clearance():
    """Keep every section nondegenerate, even where the copper meets the steel."""
    import math

    from benchmarks.blade_fuse import fuse_geom as g

    assert g.MIN_WALL >= 0.001
    for f in [*range(418, 444), 461, 585, 636, 671, 677, 686, 786, 832, 1039]:
        st = tl.frame_state(f)
        c = st["clearance"]
        for side in (-1, 1):
            for i in range(54, 139):
                a = math.tau * i / 96
                for u in g.RINGS:
                    x, y, z = g.jacket_point(side, a, u, True, st["wear"], c, st["released"])
                    assert math.hypot(y, z) >= g.R + g.MIN_WALL - 1e-8, (f, i, u)
                    if abs(x) <= g.EDGE:
                        slope = max(0, abs(x) - 0.9) * (4.4 - g.J) / (g.EDGE - 0.9)
                        assert z + g.R + c + slope >= -1e-8, (f, i, u)


def test_review_checks_upper_wall_colour_on_actual_contact_pair():
    from benchmarks.blade_fuse import fuse_review as review

    assert {
        *range(420, 428),
        433,
        442,
        461,
        585,
        636,
        671,
        677,
        686,
        786,
        832,
        1039,
        *range(1008, 1019),
    } <= set(review.frame_list())
    # Reproduce the third review's colour jump only on the upper face.
    for size in (270, 540):
        before = Image.new("RGB", (size, size * 16 // 9), (218, 52, 11))
        after = before.copy()
        after.paste((255, 255, 255), (0, size // 3 * 2, size, size))
        assert review.wall_colour(before, after)["status"] == "PASS"
        after.paste((254, 137, 122), (0, size * 46 // 100, size, size * 58 // 100))
        assert review.wall_colour(before, after)["status"] == "FAIL"
        after = before.copy()
        after.paste((65, 15, 0), (size * 46 // 100, size // 2, size // 2, size * 54 // 100))
        assert review.wall_colour(before, after)["status"] == "FAIL"


def test_macro_lighting_preserves_default_size_and_passes_quality():
    from dataclasses import replace

    from benchmarks.blade_fuse import fuse_finish as finish
    from benchmarks.realism import params as rp

    assert rp.FAST.key_size_min_m == rp.QUALITY.key_size_min_m == 0.20
    look = replace(rp.QUALITY, **finish.LOOK)
    assert look.key_size_min_m == 0.12 and 28 <= look.key_w <= 46
    assert -0.60 <= look.exposure <= -0.30 and look.rim_w == 62
    for samples, size in ((32, (540, 960)), (64, (1080, 1920))):
        report = rp.quality_report(look, samples, size, look.noise_threshold)
        assert report["quality"] and report["below_quality"] == []


def test_ep72_material_data_and_detail_budget():
    from benchmarks.blade_fuse import fuse_finish as finish

    assert {"sleeve", "copper", "lug"} <= finish.DETAIL.keys()
    assert {"backplate", "zinc", "recess"} <= finish.FINISHES.keys()
    assert finish.OFFSET == (17.37, 5.81, 11.43)
    for name, (_, metal, rough) in finish.FINISHES.items():
        if name not in ("projector", "arc", "white"):
            assert metal in (0, 1), name
        assert 0.04 <= rough <= 0.95
    for name, detail in finish.DETAIL.items():
        assert name in finish.FINISHES and detail["meso"] > 0
        assert detail["grain"] is None or min(detail["grain"]) > 0
        assert 0 < detail["bump"][1] <= 0.00008


def test_ep72_finish_is_in_scene_hash_and_cannot_drive_strength_or_displacement():
    import ast
    from pathlib import Path

    base = Path(tl.__file__).parent
    renderer = ast.parse((base / "render_fuse_film.py").read_text())
    source_hash = next(f for f in renderer.body if getattr(f, "name", "") == "sources_sha")
    names = ast.literal_eval(source_hash.body[0].value)
    for module in ("fuse_finish", "fuse_look"):
        assert module in names and module + ".py" in edit.SCENE_SOURCES
    finish = ast.parse((base / "fuse_look.py").read_text())
    strings = {n.value for n in ast.walk(finish) if isinstance(n, ast.Constant)}
    assert not strings.intersection({"Emission Strength", "Displacement", "ShaderNodeDisplacement"})
    assert "ep72_axis_z" in strings and "Coat Normal" in strings


def test_copper_contrast_is_continuous_at_both_heat_onsets():
    from benchmarks.blade_fuse import fuse_finish as finish

    cold = finish.FINISHES["copper"][0]
    assert finish.copper_colour(0) == cold
    for frame in (628, 823):
        heat = tl.frame_state(frame)["heat"]
        assert 0 < heat < 0.02
        colour = finish.copper_colour(heat)
        assert max(abs(a - b) for a, b in zip(cold, colour)) < 0.008
    assert finish.copper_colour(1)[0] < 0.20


def test_bridge_damps_neutral_reflection_only_while_incandescent():
    from benchmarks.blade_fuse import fuse_finish as finish

    def colours(frame):
        return finish.link_colours(tl.frame_state(frame)["link_light"])

    for frame in (906, 920, 982, 983):
        reflection, emission = colours(frame)
        assert reflection[2] < reflection[1] < 0.1 < reflection[0]
        assert emission[2] < emission[1] < emission[0] < 1
    assert colours(967) == ((1, 1, 1), (1, 1, 1))
    assert colours(984) == colours(1074) == ((1, 1, 1), (0, 0, 0))
