"""EP.64 why a trailer sways until it flips the car: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a
Short of 45-60 s, a card and the voice from frame 0), every frame's state can be built, every line's action is on screen, the opening
is the rollover itself, the model says what the narration says (the swings grow with the box behind the axle and die with it in
front; the pads damp them faster; the car's brakes make the next swing bigger and the trailer's alone make it smaller), the semi
stays clear of the rig, holding the lane leaves the swings as they were, the word-by-word captions follow the spoken words, and the
sound's mix keeps the voice over the effects."""
from __future__ import annotations

import json
import math
import shutil

import numpy as np
import pytest

from benchmarks.trailer_sway import assemble_sway_film as A
from benchmarks.trailer_sway import sway_geom as g
from benchmarks.trailer_sway import sway_sim as ss
from benchmarks.trailer_sway import sway_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def test_cut_keeps_the_channel_rules():
    p = tl.pace()
    assert p["status"] == "PASS", p
    assert 45.0 <= p["seconds"] <= 60.0                          # the owner asked for a longer one: still never over 60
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


def test_opening_is_the_rollover():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["set"] == "road" and st["run"] == "flip" and st["crash"]
    r = ss.at("flip", st["clock"])
    assert math.degrees(r["trailer_roll"]) > 70 and math.degrees(r["car_roll"]) > 40      # the trailer over, the car going


def test_the_model_says_what_the_narration_says():
    back, front = g.trailer_mass_props(g.BOX_BACK), g.trailer_mass_props(g.BOX_FRONT)
    assert abs(back["tongue_lb"]) < 15                             # "almost nothing presses down on the ball"
    assert front["tongue_lb"] == pytest.approx(0.1 * back["m"] / g.LB, rel=0.05)   # "about a tenth of the trailer's weight"
    assert ss.linear_sway(g.BOX_BACK, g.CRUISE)["per_swing"] > 1.0   # "every swing comes back bigger"
    assert ss.linear_sway(g.BOX_FRONT, g.CRUISE)["per_swing"] < 0.8  # "every swing dies out"
    pk = [abs(h) for _, h in ss.swing_peaks("flip", 0.3, ss.T_BRAKE)]
    assert len(pk) >= 4 and all(b > a for a, b in zip(pk, pk[1:]))
    assert ss.growth_per_swing("pads") < ss.growth_per_swing("semi") - 0.1
    se, cb, tb = ss.swing_peaks("semi"), ss.swing_peaks("carbrake"), ss.swing_peaks("trailerbrake")
    assert abs(cb[2][1]) > abs(se[2][1]) + 1.0                     # the car's brakes: the next swing bigger
    assert abs(tb[2][1]) < abs(se[2][1]) - 0.5                     # the trailer's alone: smaller


def test_the_semi_stays_clear_of_the_rig():
    gap = tl.semi_gap()
    assert gap["metres"] >= 0.25, gap
    lane = (g.LEFT_LANE_X - 3.66 / 2, g.LEFT_LANE_X + 3.66 / 2)    # wheel_world.X_LL (that module needs Blender)
    lo, hi = g.SEMI_LANE_X - g.SEMI_HALF_W, g.SEMI_LANE_X + g.SEMI_HALF_W
    assert lane[0] < lo and hi < lane[1]                          # inside its lane: the clip check leaves the semi off the grass


def test_holding_the_lane_leaves_the_swings_alone(monkeypatch):
    orig = ss.run_inputs

    def held(flag):
        def run_inputs(run):
            U, t_end = orig(run)
            U.hold_lane = flag
            return U, min(t_end, 6.0)
        return run_inputs
    monkeypatch.setattr(ss, "run_inputs", held(False))
    free = ss.table_uncached("semi")
    monkeypatch.setattr(ss, "run_inputs", held(True))
    kept = ss.table_uncached("semi")
    assert np.allclose(free["hitch"], kept["hitch"], atol=1e-12)
    car_free = free["Y"] + ss.CAR_C * np.sin(free["p1"])
    car_kept = kept["Y"] + ss.CAR_C * np.sin(kept["p1"])
    assert np.abs(car_free).max() > 3.0 and np.abs(car_kept).max() < 0.7    # the drift across the lane is what goes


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
    from benchmarks.trailer_sway import sway_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    first = min(e["film_s"] for e in events if e["segment"] == "A1-flip" and "slam" in e["sound"])
    assert first < 0.1                                            # the trailer lands on its side with frame 0


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.trailer_sway import sway_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
