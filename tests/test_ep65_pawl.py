"""EP.65 why a car in Park can still roll away: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a Short of
45-60 s, a card and the voice from frame 0), every frame's state can be built, every line's action is on screen, the opening is the
hit at its deepest, the model says what the narration says (one tooth holds the parked car with more than half a ton; the cone can
leave it part way in, where the gear shoves it out; torque lock wedges it until the cone is pulled; the struck car is shoved on down
the hill), the order's drawing has no numbers, the word-by-word captions follow the spoken words, and the sound's mix keeps the voice
over the effects with the hit as one sound across the loop's seam."""
from __future__ import annotations

import json
import math
import shutil

import pytest

from benchmarks.parking_pawl import assemble_pawl_film as A
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.parking_pawl import pawl_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def test_cut_keeps_the_channel_rules():
    p = tl.pace()
    assert p["status"] == "PASS", p
    assert 45.0 <= p["seconds"] <= 60.0                          # the owner's longer Short: still never over 60
    assert tl.scene_alignment()["status"] == "PASS"
    ls = tl.loop_seam()
    assert ls["status"] == "PASS", ls
    assert tl.first_word_s() <= 0.15                             # the voice starts at once
    first = tl.cards()[0]
    assert first["t0"] == 0.0 and first["t1"] - first["t0"] >= 1.0   # a card from frame 0 for at least a second


def test_every_frame_can_be_built():
    ef = tl.every_frame()
    assert ef["status"] == "PASS", ef


def test_every_lines_action_is_on_screen():
    va = tl.visible_action()
    assert va["status"] == "PASS", va


def test_opening_is_the_hit_at_its_deepest():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["set"] == "street"
    assert st["clock"] == pytest.approx(ps.deepest(), abs=1e-6)
    a = ps.at(st["clock"])
    assert a["crush_red"] > 0.15 and a["crush_white"] > 0.1
    last = tl.frame_state(tl.frame_count() - 1)
    assert ps.first_contact() < last["clock"] < st["clock"]       # the last frame is the hit just begun: it loops into frame 0


def test_the_model_says_what_the_narration_says():
    assert 1000 < g.TOOTH_LBF < 1300 and round(g.TOOTH_LBF, -2) == 1200      # "more than half a ton of force" (the 1,200 LB card)
    assert 1.5 < g.MODEL_TONS < 1.7                                          # "a ton and a half of car"
    full = ps.tooth_depth(ps.mechanism(0.0, g.ROD_TIP_IN)["alpha"])
    part = ps.tooth_depth(ps.mechanism(0.0, tl.TIP_EDGE)["alpha"])
    assert full > 0.009 and 0.003 < part < 0.008                             # all the way in, or part way in
    assert ps.mechanism(0.0, g.ROD_TIP_OUT)["alpha"] == pytest.approx(g.PAWL_UP)   # out of Park the spring holds it up
    m = ps.mechanism(tl.beta_load() - 0.07, tl.TIP_EDGE)
    assert m["alpha"] > math.radians(7.0)                                     # part way in, the gear shoves it up and out
    assert ps.at(9.5)["s2"] > 5.0                                              # the struck car shoved on down the hill


def test_the_cone_never_enters_the_pawl():
    for tip in (g.ROD_TIP_IN, 0.0, 0.02, 0.03, tl.TIP_EDGE, 0.035, g.ROD_TIP_OUT):
        c = ps.cone_ceiling(tip)
        a = -math.radians(2.0)
        while a < min(c, g.PAWL_UP):                                          # every angle up to its limit is clear on the way up
            assert ps.cone_clear(a, tip), (tip, math.degrees(a))
            a += math.radians(0.1)


def test_every_mechanism_frame_is_clear():
    """Every mechanism frame and its shutter's ends: the tooth clear of the gear, the cone clear of the pawl (no margin). The gear's
    floor alone let a tooth held part way in swing into a passing notch's flank as the gear spun (F2, frames 697 and 720)."""
    segs = tl.segments()
    bad = []
    for f in range(tl.frame_count()):
        st = tl.frame_state(f, segs)
        if st["set"] != "mech":
            continue
        for m in [st["mech"]] + st["mech_sh"]:
            if ps.clash(m["alpha"], m["beta"], 0.0) or not ps.cone_clear(m["alpha"], m["tip"], 0.0):
                bad.append(f)
    assert not bad, sorted(set(bad))[:10]


def test_the_order_is_drawn_without_numbers():
    assert A.text_on_screen()["status"] == "PASS"
    steps = [e for s in tl.SHOTS for e in s.get("fx", []) if e[0] == "step"]
    assert [e[3] for e in steps] == ["brake_lever", "shifter"]                # the hand brake first, then the lever


def test_assembler_cards_are_the_timeline_cards():
    assert A.CARDS == [c[0] for c in tl.CARDS]
    assert tl.REVEAL in {s["label"] for s in tl.SHOTS}


def test_word_events_cover_every_word_and_fit_the_frame():
    audio = _audio()
    film_ass = (tl.AUDIO_DIR / "film.ass").read_text(encoding="utf8")
    ass = A.captions_ass(audio, film_ass)
    ev = [ln for ln in ass.splitlines() if ln.startswith("Dialogue:")]
    words = [w for k in range(1, len(audio["beats"]) + 1) for w in tl.words(k)]
    assert len(ev) >= len(words)                                  # one event a word (split where it crosses into a low shot)
    assert A.base.widest_popped_px(ass) <= 900                    # 70 px margins on a 1080 px frame, less the outline


def test_sound_follows_the_picture():
    from benchmarks.guardrail_end.terminal_sfx import SR
    from benchmarks.parking_pawl import pawl_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    hit = [e for e in events if e["sound"].startswith("the hit")]
    assert len(hit) == 2 and hit[0]["film_s"] == 0.0 and hit[1]["segment"] == tl.SHOTS[-1]["label"]   # one sound across the seam
    assert any("torque lock" in e["sound"] for e in events if e["segment"] == "D2-clunk")
    assert sum("lands in a notch" in e["sound"] for e in events if e["segment"] == "F2-spin") >= 5     # the tooth ratcheting


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.parking_pawl import pawl_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
