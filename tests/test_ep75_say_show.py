"""EP.75: every sentence has a picture that proves it, and a source. No Blender."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.kingpin_coupling import kingpin_say_show as say  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402
from benchmarks.say_show import say_show  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_prediction_and_a_frozen_film():
    rows = say.rows()
    r = say_show(say.CLAIMS, rows, tl, say.LINES, tl.cards(), tl.FPS)
    assert r["status"] == "PASS", r["problems"]
    assert len(say.CLAIMS) >= 45 and sum(c["kind"] == "exempt" for c in say.CLAIMS) <= 2
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in rows]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 12, "events that never happen are caught"


def test_every_sentence_has_a_source():
    facts = (ROOT / "examples/episodes/ep75-facts/README.md").read_text()
    table = re.findall(r"^\| (\d)([a-z]?) · ([^|]+)\| ([^|]+)\|", facts, re.M)
    words = lambda t: re.findall(r"[a-z0-9']+", t.lower())
    assert [words(" ".join(t for i, _, t, _ in table if int(i) == k)) for k in range(1, 7)] == [words(line) for line in say.LINES]
    tags = set(re.findall(r"^\* \*\*\[([\w./-]+)\]\*\*", facts, re.M))
    assert len(tags) >= 6
    for i, k, text, basis in table:
        assert basis.strip(), f"{i}{k} has no basis"


def test_the_gap_claim_needs_the_plate_down_and_the_jaws_shut():
    """'no gap up top' is not just the jaws in view: the state fact has to hold on every judged frame too."""
    from benchmarks.say_show import _judge, window

    gap = next(c for c in say.CLAIMS if c["word"] == "gap" and c["line"] == 5)
    assert gap["kind"] == "visible" and gap["state_key"] == "top_gap_closed"
    rows = say.rows()
    lo, hi = window(gap, tl.word_at, tl.word_end)
    near = [dict(r, state=dict(r["state"])) for r in rows if lo - 1e-9 <= r["t"] <= hi + 1e-9]
    for r in near:
        r["state"]["top_gap_closed"] = True
    assert _judge(gap, near, tl, tl.FPS, "A")["status"] == "PASS"
    for r in near:
        r["state"]["top_gap_closed"] = False
    res = _judge(gap, near, tl, tl.FPS, "A")
    assert res["status"] == "FAIL" and any("top_gap_closed" in n for n in res["need"])
    # the real film: shut at its word, and open only where the plate rides high (E1-high's 16 cm gap)
    assert all(tl.frame_state(f)["events"]["top_gap_closed"] for f in range(1090, 1146))
    assert not tl.frame_state(845)["events"]["top_gap_closed"]
