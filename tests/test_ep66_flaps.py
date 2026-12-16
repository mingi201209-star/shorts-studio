"""EP.66 why trucks have mud flaps: the cut keeps the channel's rules (pace, line alignment, a seamless loop, a Short of 45-60 s, a
card and the voice from frame 0), every frame's state can be built, every line's action is on screen, the opening is the stone just
off the cracked glass, the model says what the narration says (the tread flings the stone up, not back, and the car drives into it;
a hanging flap catches it, its bottom within 8 in; at speed the air blows a plain flap back like a sail and the stone goes under; the
anti-sail bracket and the louvres stop it), the torn flap flips, slaps down and skids without passing through the trailer, the
assembler's cards are the timeline's, the word-by-word captions follow the spoken words, and the sound's mix keeps the voice over
the effects with the windshield hit as one sound across the loop's seam."""
from __future__ import annotations

import json
import math
import shutil

import numpy as np
import pytest

from benchmarks.mud_flaps import assemble_flap_film as A
from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_sim as fs
from benchmarks.mud_flaps import flap_timeline as tl


def _audio() -> dict:
    return json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())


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


def test_every_frame_can_be_built():
    ef = tl.every_frame()
    assert ef["status"] == "PASS", ef


def test_every_lines_action_is_on_screen():
    va = tl.visible_action()
    assert va["status"] == "PASS", va


def test_opening_is_the_stone_just_off_the_cracked_glass():
    st = tl.frame_state(0)
    assert st["segment"] == tl.SHOTS[0]["label"] and st["glass"] == "pov"
    assert 0.0 < st["tau"] - fg.TAU_HIT < 0.008                  # 1-8 ms of the clock after it meets the glass
    assert fs.hero(st["tau"])["phase"] == "bounced" and fs.crack_growth(st["tau"]) > 0.99
    n = tl.frame_count()
    j2 = [tl.frame_state(f)["tau"] for f in range(n - 12, n)]
    assert tl.frame_state(n - 1)["segment"] == tl.SHOTS[-1]["label"]
    assert j2[0] < fg.TAU_HIT < j2[-1] < st["tau"]               # the run back into the glass meets it, then runs on into frame 0
    assert all(b > a for a, b in zip(j2, j2[1:]))


def test_the_stone_lies_clear_of_the_front_tyre_before_the_pickup():
    # B1 starts once the front axle's tyre (a rigid mesh standing 26 mm into the road) has rolled off the lying stone: in every road
    # frame before the pickup the tyre's underside over the stone's nearest end is at least 5 mm above its top
    lying = fs._lying()
    top = lying[2, 3] + fs.STONE_SEMI[2]
    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        if st["set"] != "road" or st.get("scen") != "hero" or not tl.SHOTS[[x["label"] for x in tl.SHOTS].index(st["segment"])].get(
                "hero", True) or fs.hero(st["tau"])["phase"] != "road":
            continue
        dy = abs(lying[1, 3] - fg.V * st["tau"] - fg.AXLE_FRONT) - fs.STONE_SEMI[0]
        under = fg.R_LOADED - math.sqrt(max(fg.R_TIRE ** 2 - dy ** 2, 0.0)) if dy < fg.R_TIRE else 1.0
        assert under - top >= 0.005, (f, st["segment"], round(under - top, 4))


def test_part_regions_follow_their_parts():
    # the shots that close in on a region of a mesh (the tread on the road, the tread round the stone, the gap under the parked flap)
    # outline it in every frame; the groove's region rides with the stone
    regions = {x["label"] for x in tl.SHOTS if (x.get("part") or {}).get("region")}
    assert {"B1-pickup", "B2-groove", "B4-peel", "E2-8in"} <= regions
    seen = set()
    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        if st["segment"] not in regions:
            continue
        seen.add(st["segment"])
        pts = np.array(tl.part_region(st))
        assert len(pts) >= 8 and np.all(np.isfinite(pts)), (st["segment"], f)
        if st["segment"] == "B2-groove":
            stone = fs.hero(st["tau"])["M"][:3, 3]
            assert pts[:, 1].min() - 0.01 <= stone[1] <= pts[:, 1].max() + 0.01, f
            assert pts[:, 2].min() - 0.01 <= stone[2] <= pts[:, 2].max() + 0.01, f
    assert seen == regions


def test_the_model_says_what_the_narration_says():
    vy, vz = fg.release_velocity(fg.PSI_HERO)[1:]
    assert vz > 5 * abs(vy)                                      # "tossed up", not thrown back, in the road's frame
    assert 1.0 < fg.TAU_HIT < 1.5                                # the car meets it a second and a quarter later
    assert fs.flap_stone("catch", 0.1)["hit"] is not None        # a hanging flap catches it
    assert fg.FLAP_BOTTOM / fg.INCH <= fg.ARIZONA_IN <= 8.0      # "within 8 inches of the road"
    assert math.degrees(fs.sail_theta(fg.V)) > 40.0              # at 65 mph the air blows it back like a sail
    assert fs.stone_meets_flap("sail", fs.PSI_SAIL, fg.V) is None   # and the stone goes under it
    assert fs.flap_stone("bracket", 0.1)["hit"] is not None      # the anti-sail bracket holds it down: caught
    assert fs.flap_stone("slots", 0.1)["hit"] is not None        # the louvres let the air through and still catch it


def test_the_torn_flap_flips_slaps_down_and_skids_clear_of_the_trailer():
    Q, C0, th0 = fs._torn_body(-1)
    land = fs.torn_landing(-1)
    assert 0.25 < land < 0.5
    ys = []
    for dt in np.arange(0.0, 0.62, 0.01):
        M = fs.torn_motion(float(dt), -1)
        P = Q @ M[:3, :3].T + M[:3, 3]
        assert P[:, 2].min() >= 0.0035, dt                      # never through the road
        assert P[:, 1].max() < fg.TYRE_BACK - 0.3, dt           # never back into the tyres
        assert not any(fs._in_box(p, b, 0.0) for b in fs.RIG_BOXES for p in P[::2]), dt   # nor through the guard or the hangers
        ys.append(C0[1] + (M[:3, 3] + M[:3, :3] @ C0 - C0)[1])
        if dt > land + fs.SLAP_S + 0.01:
            assert P[:, 2].max() < 0.05, dt                      # lying flat on the road once it has slapped down
    assert all(b < a for a, b in zip(ys[10:], ys[11:]))          # and the trailer pulls away from it
    assert math.degrees(abs(fs.TEAR_PITCH) * land) > 180.0       # it flips end over end on the way down (more than half a turn)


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
    from benchmarks.mud_flaps import flap_sfx as sfx
    _stems, events = sfx.render(int(round(tl.film_seconds() * SR)))
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    hits = [e for e in events if e["sound"].startswith("the hit")]
    assert [e["segment"] for e in hits] == ["A1-hit", "A3-replay", "C4-into", tl.SHOTS[-1]["label"]]
    assert hits[0]["film_s"] == 0.0                               # the last hit's rest runs on from frame 0: one sound across the seam
    lose = [e["sound"] for e in events if e["segment"] == "J1-lose"]
    assert any("tears off" in s for s in lose) and any("slaps down" in s for s in lose) and any("skids" in s for s in lose)
    caught = [e["segment"] for e in events if e["sound"].startswith("the stone hits the")]
    assert caught == ["D3-catch", "G2-bracket", "G4-stop"]        # the flap, the bracketed flap and a louvre: never the sail


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness is measured with ffmpeg")
def test_mix_keeps_the_voice_over_the_effects(tmp_path):
    from benchmarks.mud_flaps import flap_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0, r
    assert abs(r["mix_lufs"] + 15.0) <= 1.5 and r["mix_true_peak_dbfs"] <= -1.0, r
