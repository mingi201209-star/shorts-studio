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
        pic = overlay.frame(im, st, pts, marks, muted=True)
        assert bool(pic.getbbox()) == bool(marks) == (line != 1)
        assert overlay.frame(im, st, pts, []).getbbox()


def test_every_claim_has_a_silent_triptych():
    from benchmarks.blade_fuse import fuse_review

    frames = fuse_review.frame_list()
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
