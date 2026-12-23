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
