"""EP.75: the owner's hook rules on the measured cut. No Blender."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_say_show as say  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402


def test_opening():
    for name in ("opening_hook", "first_second"):
        r = getattr(tl, name)()
        assert r["status"] == "PASS", r["problems"]


def test_script():
    lines = say.LINES
    n = sum(any(c.isalnum() for c in w) for line in lines for w in line.split())
    assert len(lines) == 6 and 158 <= n <= 175
    assert not any(re.match(r"^\w+,", line) for line in lines), "no comma right after a line's first word"
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    early = " ".join(lines[:5]).lower()
    assert "kingpin" not in early and "jaw" not in lines[0].lower(), "the hook names no answer"
    assert 0.90 <= tl.pace()["payoff_at"] <= 0.95 and tl.pace()["cuts_per_min"] >= 18
    assert not re.search(r"\b(always|never|every truck|percent)\b", " ".join(lines).lower())
