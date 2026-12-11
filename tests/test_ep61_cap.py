"""EP.61 why you never open a hot radiator cap: the timeline's places match the model's, the cut keeps the channel's rules (pace, line
alignment, a seamless loop, a Short of 45-60 s, a card and the voice from frame 0), every line's action is on screen, and the
word-by-word captions follow the spoken words without overlapping or overflowing."""
from __future__ import annotations

import json

import pytest

from benchmarks.radiator_cap import assemble_cap_film as A
from benchmarks.radiator_cap import cap_geom as g
from benchmarks.radiator_cap import cap_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def _all_words() -> list[dict]:
    return [w for k in range(1, len(_audio()["beats"]) + 1) for w in tl.words(k)]


def test_timeline_places_are_the_models():
    assert tl.STUDIO == g.STUDIO and tl.CAPCUT == g.CAPCUT
    assert tl.NECK == pytest.approx((g.NECK_C[0], g.NECK_C[1], g.SEAT_Z), abs=1e-9)
    assert tl.JACKET == pytest.approx((g.LINER_RO, g.JACKET_RO, *g.JACKET_Z), abs=1e-9)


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


def test_every_lines_action_is_on_screen():
    va = tl.visible_action()
    assert va["status"] == "PASS", va


def test_opening_is_the_eruption_at_its_peak():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["erupt"] is not None
    assert st["erupt"] > 0.5                                     # frame 1 is mid-eruption, not before it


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
