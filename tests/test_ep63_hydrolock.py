"""EP.63 why a quarter cup of water can kill an engine: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a
Short of 45-60 s, a card and the voice from frame 0), every frame's state can be built, every line's action is on screen, the opening
is the car ploughing into the flood with the water thrown round it, the sizes the film shows hold (the chamber's 9.9:1, the water
that fills it, the bent rod), the word-by-word captions follow the spoken words without overlapping or overflowing, and the sound's
mix keeps the voice over the effects."""
from __future__ import annotations

import json
import math
import shutil

import numpy as np
import pytest

from benchmarks.hydrolock import assemble_hydro_film as A
from benchmarks.hydrolock import hydro_geom as g
from benchmarks.hydrolock import hydro_sim as hs
from benchmarks.hydrolock import hydro_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def _all_words() -> list[dict]:
    return [w for k in range(1, len(_audio()["beats"]) + 1) for w in tl.words(k)]


def test_cut_keeps_the_channel_rules():
    p = tl.pace()
    assert p["status"] == "PASS", p
    assert 45.0 <= p["seconds"] <= 60.0                          # a chain Short: 45-55 s, never over 60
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


def test_opening_is_the_car_ploughing_into_the_flood():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["set"] == "road" and st["run"] == "fast"
    c = hs.car("fast", st["clock"])
    assert 0.4 < st["clock"] < 0.7 and c["u"] > 8.0                # in the water, still fast: the splash at its height
    assert len(hs.spray(st["clock"], st["shutter"])["c"]) > 20000


def test_the_timelines_constants_are_the_models():
    assert tl.STUDIO == g.STUDIO and tl.STRAW_AT == g.STRAW["at"]
    assert tl.EDGE_Y == pytest.approx(g.EDGE_Y, abs=0.01)
    assert tl.LOCK == pytest.approx(hs.lock_cycle(), abs=2e-4)


def test_the_engine_is_the_one_the_narration_describes():
    assert 9.5 <= g.COMPRESSION <= 10.5                            # "a space ten times smaller"
    assert g.WATER_ML * 1e-6 > g.V_TOP                              # the water is more than the space at the top: it locks
    assert g.WATER_ML <= 59.2                                       # "less than a quarter cup" (59.15 mL)
    e = hs.engine(1.0, 1.0, locked=True)
    assert e["piston_dz"] == pytest.approx(g.STOP_DZ) and e["delta"] > 0.004 and e["bow"] > 0.008
    assert hs.engine(hs.lock_cycle() - 0.01, 1.0, locked=True)["delta"] == 0.0


def test_the_car_dies_in_the_water_and_stops_knee_deep():
    assert hs.car("fast", 0.0)["u"] == pytest.approx(hs.V0)
    assert hs.stop_time() < 6.0
    assert 0.30 <= hs.car("fast", hs.stop_time())["depth"] <= 0.50     # "only knee-deep"


def _slot(c):
    I = g.INTAKE
    return np.array([I["x"], c["y"] + I["y"], c["z"] + I["z"]])


def test_the_water_reaches_the_intake_at_speed_not_at_a_walk():
    for t in (0.35, hs.T_LOCK):                                     # the sheet the bumper throws buries the slot before it dies
        c = hs.car("fast", t)
        sp = hs.spray(t, 0.002)
        pts = np.concatenate([sp["pc"], sp["c"]])
        assert int(np.sum(np.linalg.norm(pts - (_slot(c) + [0.0, 0.05, 0.0]), axis=1) < 0.15)) > 1000
    for t in np.linspace(-1.6, 5.95, 31):                           # wading (G1-G3), its bow wave stays under the slot
        c = hs.car("wade", t)
        I = g.INTAKE
        z = hs.surface("wade", t, np.array([I["x"] - 0.07, I["x"], I["x"] + 0.07]), np.full(3, c["y"] + I["y"]))
        assert _slot(c)[2] - I["h"] / 2 - z.max() > 0.03


def test_assembler_cards_are_the_timeline_cards():
    assert A.CARDS == [c[0] for c in tl.CARDS]
    assert tl.REVEAL in {s["label"] for s in tl.SHOTS}


def test_caption_chunks_start_on_their_first_word():
    words, j = _all_words(), 0
    for c in _audio()["cues"]:
        n = len(c["text"].split())
        assert c["start"] == pytest.approx(words[j]["start"], abs=0.011), c["text"]
        j += n
    assert j == len(words)


def test_word_events_cover_every_word_without_overlap_and_fit_the_frame():
    audio = _audio()
    ev = A.word_events(audio)
    assert len(ev) == len(_all_words())
    for (s0, e0, _), (s1, e1, _) in zip(ev, ev[1:]):
        assert e0 > s0 and e1 > s1
        assert s1 >= e0 - 1e-9                                   # one word lit at a time
    film_ass = (tl.AUDIO_DIR / "film.ass").read_text(encoding="utf8")
    assert A.widest_popped_px(A.captions_ass(audio, film_ass)) <= 900   # 70 px margins on a 1080 px frame, less the outline


def test_sound_follows_the_picture():
    from benchmarks.guardrail_end.terminal_sfx import SR
    from benchmarks.hydrolock import hydro_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    clank = [e for e in events if e["sound"].startswith("the piston stops dead")]
    assert [e["segment"] for e in clank] == [tl.REVEAL]           # heard where the rod is seen to bend
    assert math.isclose(clank[0]["film_s"], sting[0]["film_s"], abs_tol=0.35)
    hits = {e["segment"] for e in events if e["sound"] == "the bumper slams into the water"}
    assert hits and hits <= {"B3-reaches", "F3-bow", "H2-loop"}


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.hydrolock import hydro_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
