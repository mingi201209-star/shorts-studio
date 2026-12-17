"""EP.67 why trucks swing wide on a right turn: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a Short of
45-60 s, a card and the voice from frame 0, the voice's sound measured, not only its timing), every frame's state can be built,
every line's action is on screen, the opening is the crash's aftermath, the crash cuts land in the pauses after a word, the model
says what the narration says (the tight turn's trailer cuts about 19 ft inside and over the curb, the jug handle leaves the gap, the
button hook keeps the trailer off the curb, the car is not passed through before the hit), the assembler's cards are the timeline's
and the only scene text is the real signs, the word-by-word captions follow the spoken words, and the sound's mix keeps the voice
over the effects with the replay's hit as one sound across the loop's seam."""
from __future__ import annotations

import json
import shutil

import numpy as np
import pytest

from benchmarks.wide_turn import assemble_turn_film as A
from benchmarks.wide_turn import build_audio as BA
from benchmarks.wide_turn import turn_sim as TS
from benchmarks.wide_turn import turn_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


def _seg(label: str) -> dict:
    return next(s for s in tl.segments() if s["label"] == label)


def test_cut_keeps_the_channel_rules():
    p = tl.pace()
    assert p["status"] == "PASS", p
    assert 45.0 <= tl.film_seconds() <= 60.0                     # the owner's longer Short: still never over 60
    assert tl.scene_alignment()["status"] == "PASS"
    ls = tl.loop_seam()
    assert ls["status"] == "PASS", ls
    assert tl.first_word_s() <= 0.15                             # the voice starts at once
    first = tl.cards()[0]
    assert first["t0"] == 0.0 and first["t1"] - first["t0"] >= 1.0   # a card from frame 0 for at least a second


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the narration's sound is read with ffmpeg")
def test_the_voice_is_heard_at_once_and_each_first_word_when_it_sounds():
    vo = A.voice_onset(_audio())
    assert vo["status"] == "PASS", vo
    from benchmarks.guardrail_end.terminal_sfx import SR, read_wav
    x = read_wav(tl.AUDIO_DIR / "narration.wav")
    hop = int(0.005 * SR)
    for k in range(1, len(_audio()["beats"]) + 1):
        s = tl.line_starts()[k - 1]
        i0 = int(max(0.0, s - 0.05) * SR)
        seg = x[i0:i0 + int(0.6 * SR)]
        m = len(seg) // hop
        lv = 10 * np.log10(np.mean(seg[: m * hop].reshape(m, hop) ** 2, axis=1) + 1e-12)
        heard = i0 / SR + int(np.argmax(lv > -45.0)) * hop / SR
        assert abs(heard - tl.words(k)[0]["start"]) <= 0.03, (k, heard, tl.words(k)[0])


def test_a_first_word_is_timed_from_its_sound():
    ws = [{"text": "This", "start": 0.1, "end": 0.32}, {"text": "car", "start": 0.33, "end": 0.6}]
    assert BA.onset_words(ws, 0.27)[0] == {"text": "This", "start": 0.27, "end": 0.32}
    short = [{"text": "A", "start": 0.1, "end": 0.265}, {"text": "car", "start": 0.279, "end": 0.512}]
    a = BA.onset_words(short, 0.265)[0]                            # a word "over" before its sound: it ends at the next word
    assert a["start"] == 0.265 and a["end"] == 0.279
    assert BA.onset_words(ws, 0.05) == ws and BA.onset_words(ws, None) == ws   # (never earlier than the service's own timing)


def test_every_frame_can_be_built():
    ef = tl.every_frame()
    assert ef["status"] == "PASS", ef


def test_every_lines_action_is_on_screen():
    va = tl.visible_action()
    assert va["status"] == "PASS", va


def test_opening_is_the_crash_aftermath_and_the_loop_runs_back_into_it():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["after"] and st["car"]["after"]
    n = tl.frame_count()
    z = tl.frame_state(n - 1)
    assert z["segment"] == tl.SHOTS[-1]["label"] and z["after"]


def test_the_crash_cuts_land_in_the_pause_after_a_word():
    f3, g1 = _seg("F3-pov"), _seg("G1-hook")
    gap_end = tl.word_end(6, "gap")
    assert gap_end < f3["t1"] == g1["t0"] <= gap_end + 0.06          # the hit on "...across that gap."
    assert tl.words(7)[0]["start"] - f3["t1"] >= 0.3                 # a beat before "So truckers..."
    j1 = _seg("J1-again")
    assert tl.word_end(9, "anyway") < j1["t1"] < tl.word_at(9, "and")  # the replay's hit after "Squeeze in anyway,"


def test_the_model_says_what_the_narration_says():
    tight, jug, hook = TS.report("tight"), TS.report("jug"), TS.report("hook")
    assert 15.0 < tight["offtrack_ft"] < 25.0                      # "they cut inside the corner" (about 19 ft for this rig)
    assert tight["trailer_in"]["min_to_curb_m"] < -0.5             # "it can roll those wheels right over the curb"
    assert jug["trailer_in"]["min_to_curb_m"] > 0.0 and hook["trailer_in"]["min_to_curb_m"] > 0.0   # swung wide: off the curb
    # the button hook "swings wide only as it finishes" and then drives on in its own (eastbound) lanes: the cab's left tyres end up
    # south of the centre line (y = 0), not in the oncoming lanes
    assert TS.path("hook")["wheels"]["steer_out"][-1, 1] < -0.3
    for tau in np.linspace(-6.0, -0.02, 40):                      # the car slips in and is not passed through before the hit
        c = TS.car_clearance(float(tau))
        assert c["car_tyres"] > -0.01 and c["car_guard"] > -0.01, (tau, c)
    assert abs(TS.car_clearance(0.0)["car_tyres"]) < 0.02          # the duals meet the car at the hit


def test_assembler_cards_are_the_timeline_cards_and_no_other_text():
    assert A.CARDS == [c[0] for c in tl.CARDS]
    assert tl.REVEAL in {s["label"] for s in tl.SHOTS}
    assert A.text_on_screen()["status"] == "PASS"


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
    from benchmarks.wide_turn import turn_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    hits = [e for e in events if e["sound"].startswith("the hit:")]
    assert [e["segment"] for e in hits] == ["F3-pov", "J1-again"]
    assert [round(e["film_s"], 3) for e in hits] == [round(_seg("F3-pov")["t1"], 3), round(_seg("J1-again")["t1"], 3)]
    assert any(e["film_s"] == 0.0 and "first frame" in e["sound"] for e in events)   # the replay's hit runs on from frame 0
    assert any(e["segment"] == "C2-curb" and "climbs the curb" in e["sound"] for e in events)
    assert not any(e["segment"] in ("G1-hook", "G2-tight", "G3-finish") and "curb" in e["sound"] for e in events)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.wide_turn import turn_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
