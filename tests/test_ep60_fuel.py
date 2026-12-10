"""EP.60 fuel-hose breakaway: the timeline's moments come from the sim, the cut keeps the channel's rules (pace, line alignment,
a seamless loop, a Short under 40 s), and the word-by-word captions follow the spoken words without overlapping or overflowing."""
from __future__ import annotations

import json

import pytest

from benchmarks.fuel_breakaway import assemble_fuel_film as A
from benchmarks.fuel_breakaway import fuel_geom as g
from benchmarks.fuel_breakaway import fuel_sim as sim
from benchmarks.fuel_breakaway import fuel_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def _all_words() -> list[dict]:
    return [w for k in range(1, len(_audio()["beats"]) + 1) for w in tl.words(k)]


def test_timeline_moments_come_from_the_sim():
    ev = sim.events()
    assert ev["main_taut"] == pytest.approx(tl.MAIN_TAUT, abs=1e-4)
    assert ev["main_sep"] == pytest.approx(tl.MAIN_SEP, abs=1e-4)
    assert ev["tug_sep"] == pytest.approx(tl.TUG_SEP, abs=1e-4)
    assert ev["whatif_tilt"] == pytest.approx(tl.WHATIF_TILT, abs=1e-4)
    assert tl.CLICK_AT == sim.CLICK_AT
    assert (tl.UPPER_L, tl.LOWER_L, tl.POPPET_STROKE) == (g.UPPER_L, g.LOWER_L, g.POPPET_STROKE)
    # the main run separates before the car brakes, and the tugs never part the coupling
    assert ev["main_sep"] < ev["main_brake"]
    assert sim.TUGS[-1] + sim.TUG_DUR < sim.PULL_AT < ev["tug_sep"]


def test_tug_shot_ends_before_the_pull_and_the_pull_shot_starts_on_it():
    shots = {s["label"]: s for s in tl.SHOTS}
    b2, b3 = shots["B2-tugs"], shots["B3-pull"]
    assert b2["sim"][-1][1] >= sim.TUGS[-1] + sim.TUG_DUR        # both tugs play out in B2
    assert b2["sim"][-1][1] <= sim.PULL_AT                       # and the hard pull is B3's
    assert b3["sim"][0][1] == b2["sim"][-1][1]
    assert dict((k if isinstance(k, str) else k[2], v) for k, v in b3["sim"])["hard"] == sim.PULL_AT


def test_cut_keeps_the_channel_rules():
    p = tl.pace()
    assert p["status"] == "PASS", p
    assert 30.0 <= p["seconds"] <= 36.0                          # a Short: 30-36 s, never over 40
    assert tl.scene_alignment()["status"] == "PASS"
    ls = tl.loop_seam()
    assert ls["status"] == "PASS", ls
    assert tl.first_word_s() <= 0.15                             # the voice starts at once
    first = tl.cards()[0]
    assert first["t0"] == 0.0 and first["t1"] - first["t0"] >= 1.0   # a card from frame 0 for at least a second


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
