"""EP.75: the cue sheet sits on the picture. No Blender."""

import functools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.kingpin_coupling import kingpin_sfx as sfx  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402


@functools.lru_cache(maxsize=None)
def sound():
    return sfx.render(int(tl.film_seconds() * sfx.SR))


def test_the_two_loud_moments():
    _, events = sound()
    clank = [e for e in events if e["sound"].startswith("CLANK")]
    assert len(clank) == 1 and clank[0]["segment"] == "D4-clank" and 0 <= clank[0]["film_s"] - tl.word_at(4, "clank") < 1.01 / tl.FPS
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL and abs(sting[0]["film_s"] - tl.word_at(6, "that's")) < 1e-3


def test_every_event_is_heard():
    _, events = sound()
    kinds = " ".join(e["sound"] for e in events)
    for w in ("struck steel", "rule's tick", "drops into the mug", "load lands", "grease pressed", "soft clang", "it pulls", "it steers", "it holds", "clean click", "plunger clicks home", "handle slides", "a tug", "skates", "hollow snap", "lands on its legs", "slack comes out", "torch clicks", "it pushes"):
        assert w in kinds, w
    assert set(sfx.CUES) == {s["label"] for s in tl.segments()} and sfx.BEATS == 96
    assert len({e["segment"] for e in events}) >= 24


def test_stems_are_sound():
    stems, _ = sound()
    assert all(np.isfinite(v).all() and np.abs(v).max() < 1.0 for v in stems.values())
