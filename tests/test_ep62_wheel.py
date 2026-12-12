"""EP.62 why truck wheels wear little orange arrows: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a Short
of 45-60 s, a card and the voice from frame 0), every frame's state can be built, every line's action is on screen, the opening is
the pair in the air, the word-by-word captions follow the spoken words without overlapping or overflowing, and the sound's mix
keeps the voice over the effects."""
from __future__ import annotations

import json
import shutil

import pytest

from benchmarks.wheel_off import assemble_wheel_film as A
from benchmarks.wheel_off import wheel_sim as ws
from benchmarks.wheel_off import wheel_timeline as tl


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


def test_opening_is_the_pair_in_the_air():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["set"] == "road"
    assert st["tau"] > 0.3                                        # frame 1 is the pair in flight, not before it
    assert ws.wheel_state(0, st["tau"])["c"][2] > tl.R_LOADED + 0.25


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
    from benchmarks.wheel_off import wheel_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    snaps = [e for e in events if e["sound"].startswith("stud") and e["segment"] == "D4-snap"]
    assert len(snaps) == len(ws.SNAP)                            # every stud heard snapping where it is seen snapping


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.wheel_off import wheel_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
