"""Word-timed evidence at delivery resolution. A predicts, B measures the rendered pose."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from benchmarks.realism.params import LEGACY_DIRS, episode_dir

GATE = "say_show"
ROTATION = {"spin", "contrast", "together", "rate_change", "stuck", "truth"}
KINDS = ROTATION | {"orbit", "event", "trail_compare", "slip", "mark", "visible", "exempt"}
ACTION = re.compile(
    r"(?:spin|spinning|spun|turn|travel|travell?ing|scrub|scrubbing|split|splitting|lock|mesh|carry|carrie[sd]|"
    r"sweep|swept|drive|driving|speed|slow|orbit|slip|slipping|put|putting)(?:s|es|ed|ing)?"
)


def claim(
    line: int,
    word: str,
    kind: str,
    subjects: tuple[str, ...],
    *,
    k: int = 1,
    card: str | None = None,
    **params,
) -> dict:
    return dict(
        line=line, word=word.lower(), kind=kind, subjects=tuple(subjects), k=k, card=card, **params
    )


def window(c: dict, word_at, word_end) -> tuple[float, float]:
    args = c["line"], c["word"], c["k"]
    return word_at(*args) - 0.10, word_end(*args) + 0.25


def project(cam: dict, p) -> tuple[float, float]:
    """Horizontal 36 mm fit, Z up, origin at image top left."""
    eye = np.asarray(cam["loc"])
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    right = np.cross(f, [0, 0, 1])
    right = right / np.linalg.norm(right) if np.linalg.norm(right) else np.array([1.0, 0.0, 0.0])
    v = np.subtract(p, eye)
    depth = v @ f
    if depth <= 0:
        raise ValueError("point behind camera")
    x, y = v @ right, v @ np.cross(right, f)
    a = math.radians(cam.get("roll", 0))
    scale = 1080 * cam["lens"] / (36 * depth)
    return (
        540 + scale * (x * math.cos(a) + y * math.sin(a)),
        960 - scale * (y * math.cos(a) - x * math.sin(a)),
    )


def coverage(claims, lines: list[str], cards: list[dict]) -> list[str]:
    errors = []
    if not lines or not claims:
        errors.append("missing script or claims")
    if sum(c["kind"] == "exempt" for c in claims) > 2:
        errors.append("at most two exemptions")
    for c in claims:
        kind, names = c["kind"], c["subjects"]
        if kind == "exempt":
            if not c.get("why", "").strip():
                errors.append("exempt needs a reason")
        elif kind not in KINDS or not names or len(set(names)) != len(names):
            errors.append(f"{kind}: invalid kind or subjects")
        elif kind in {"contrast", "together", "trail_compare", "rate_change"} and len(names) != 2:
            errors.append(f"{kind}: need two subjects")
        if not 1 <= c["line"] <= len(lines) or c["k"] < 1:
            errors.append("invalid line or occurrence")
    for line, text in enumerate(lines, 1):
        counts = Counter()
        for sentence in re.findall(r"[^.!?]+", text.lower().replace("’", "'")):
            tokens = re.findall(r"[\w']+", sentence)
            if not tokens:
                continue
            covered = False
            for token in tokens:
                counts[token] += 1
                hits = [
                    c
                    for c in claims
                    if (c["line"], c["word"], c["k"]) == (line, token, counts[token])
                ]
                covered |= bool(hits)
                if ACTION.fullmatch(token) and (
                    not hits or any(c["kind"] == "visible" for c in hits)
                ):
                    errors.append(f"line {line}: action {token} #{counts[token]} needs motion")
            if not covered:
                errors.append(f"line {line}: uncovered sentence {sentence.strip()}")
    for card in cards:
        text = card["text"]
        kinds = {c["kind"] for c in claims if c["card"] == text and c["kind"] != "exempt"}
        tokens = set(re.findall("[a-z]+", text.lower()))
        required = set(card.get("kinds", ())) | (tokens & {"spin", "orbit"})
        if (
            not kinds
            or required - kinds
            or (any(ACTION.fullmatch(t) for t in tokens) and kinds == {"visible"})
        ):
            errors.append(f"card {text}: missing {sorted(required - kinds) or 'claim'}")
    return errors


def _offset(o, key):
    return np.subtract(o[key], o["centre"])


def measure(rows: list[dict], subject: str, fps: int) -> dict:
    """Summarise one consecutive run. Remove centre translation from marker travel."""
    objs = [r.get("objects", {}).get(subject, {}) for r in rows]
    if not objs or not all(objs):
        return {"missing": True}
    vis = [o.get("visible") for o in objs]
    m = {
        "size": [min(o.get("size", (0, 0))[i] for o in objs) for i in range(2)],
        "inside": min(o.get("inside", 0) for o in objs),
        "visible": None if None in vis else min(vis),
        "face": min(o.get("face", 0) for o in objs),
    }
    if len(objs) > 1 and all("marker" in o and "centre" in o for o in objs):
        offsets = [_offset(o, "marker") for o in objs]
        m["marker_px_s"] = float(np.linalg.norm(np.diff(offsets, axis=0), axis=1).min() * fps)
    if all("drawn_rate" in o and "true_rate" in o for o in objs):
        m.update(drawn_rate=objs[-1]["drawn_rate"], true_rate=objs[-1]["true_rate"])
    return m


def _orbit(rows, objs, axis):
    if axis:
        axes = [r["objects"][axis]["centre"] for r in rows]
    else:
        axes = [o["axis"] for o in objs]
    v = np.array([o["centre"] for o in objs]) - axes
    if np.any(np.linalg.norm(v, axis=1) == 0):
        return 0.0, 0.0
    angles = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    return float(np.degrees(abs(angles[-1] - angles[0]))), float(
        np.linalg.norm(np.diff(v, axis=0), axis=1).sum()
    )


def _check(c, rows, fps, t, level):
    """Test all predicates on the same run. The two subjects are ordered (fast/slow, long/short)."""
    kind, names = c["kind"], c["subjects"]
    need = []
    data = {n: measure(rows, n, fps) for n in names}
    measured = {"objects": data, "frames": len(rows)}
    rates = []
    for n, m in data.items():
        if m.get("missing"):
            need.append(f"{n}: missing")
            continue
        if min(m["size"]) < 108 or m["inside"] < 0.70:
            need.append(f"{n}: 108px both dimensions, 70% inside")
        if (m["visible"] is None and level == "B") or (
            m["visible"] is not None and m["visible"] < 0.50
        ):
            need.append(f"{n}: raycast visibility >=50%")
        objs = [r["objects"][n] for r in rows]
        if kind in ROTATION:
            drawn = [o["drawn_rate"] for o in objs]
            rates.append(list(map(abs, drawn)))
            for o, d in zip(objs, drawn):
                true = o["true_rate"]
                if c.get("frame") == "carrier":
                    true -= o.get("carrier_rate", 0)
                if not abs(d - true) <= 0.1 * abs(true) + 1e-9:
                    need.append(f"{n}: truth (signed error >10%)")
                    break
            if kind in {"spin", "together", "stuck", "contrast"} and m["face"] < 0.35:
                need.append(f"{n}: face >=0.35")
            if kind in {"spin", "together", "stuck"} and m.get("marker_px_s", 0) + 1e-9 < 120:
                need.append(f"{n}: marker >=120px/s")
        if kind == "orbit":
            m["degrees"], m["px"] = _orbit(rows, objs, c.get("axis"))
            if m["degrees"] + 1e-9 < 30 or m["px"] < 120:
                need.append(f"{n}: orbit >=30 degrees and 120px")
        if kind == "mark":
            marks = [
                [
                    a
                    for a in r.get("marks", ())
                    if a["on"] == n
                    and a.get("size", 0) > 0
                    and a["kind"] == c.get("mark", a["kind"])
                ]
                for r in rows
            ]
            starts = [a["since"] for group in marks for a in group]
            m["since"] = min(starts, default=None)
            if not all(marks) or not any(
                -0.100001 <= s - t <= 0.200001
                and s <= rows[0]["t"] + 1e-6
                and all(any(abs(a["since"] - s) < 0.001 for a in group) for group in marks)
                for s in set(starts)
            ):
                need.append(f"{n}: simultaneous mark onset -0.10..+0.20s, held 0.40s")
    if kind in {"together", "contrast", "rate_change"} and len(rates) == 2:
        a, b = rates
        if kind == "together" and any(
            min(x, y) == 0 or max(x, y) > 1.10 * min(x, y) for x, y in zip(a, b)
        ):
            need.append("together ratio <=1.10")
        if kind == "contrast" and any(
            x <= 5 or x < 1.40 * y or (c.get("stopped") and y > 5) for x, y in zip(a, b)
        ):
            need.append("contrast >=1.40, stopped <=5 deg/s")
        if kind == "rate_change":
            measured["initial"] = [a[0], b[0]]
            if min(a[0], b[0]) <= 0 or a[-1] < a[0] * 1.25 or b[-1] > b[0] * 0.80:
                need.append("rate_change +25% and -20%")
    if kind == "event":
        vals = [r["state"][c.get("key", "gap_m")] for r in rows]
        measured["transition"] = [vals[0], vals[-1]]
        if vals[0] == vals[1] or any(
            v == vals[0] or ("to" in c and v != c["to"]) for v in vals[1:]
        ):
            need.append("event transition in window, then six frames")
    if kind == "trail_compare":
        a, b = [[r["trails"][n]["px"] for r in rows] for n in names]
        measured["lengths"] = [[v[0], v[-1]] for v in (a, b)]
        # A camera push also lengthens a painted line in pixels.
        growth = [a, b]
        for n in names:
            if any("m" in r["trails"][n] for r in rows):
                growth.append([r["trails"][n]["m"] for r in rows])
        if any(min(np.diff(v)) <= 0 for v in growth) or b[-1] < 160 or a[-1] < 1.25 * b[-1]:
            need.append("both trails growing, ratio >=1.25, shorter >=160px")
    if kind == "slip":
        measured["slip"] = min(r["state"]["slip"] for r in rows)
        measured["skid_px"] = min(r.get("trails", {}).get("skid", {}).get("px", 0) for r in rows)
        if measured["slip"] < 0.15 or measured["skid_px"] < 160:
            need.append("slip >=0.15 and skid >=160px")
    if kind == "stuck":
        measured["body_px_s"] = max(abs(r["state"]["body_px_s"]) for r in rows)
        if measured["body_px_s"] > 4:
            need.append("body <=4px/s")
    return measured, need


def _runs(rows, n, cumulative):
    for i in range(len(rows) - n + 1):
        for j in range(len(rows) if cumulative else i + n, i + n - 1, -1):
            if rows[j - 1]["frame"] - rows[i]["frame"] == j - i - 1:
                yield rows[i:j]


def _judge(c, rows, words, fps, level):
    out = {k: c[k] for k in ("line", "word", "kind", "card")}
    out.update(t=None, segment=None, measured={}, need=[], status="FAIL")
    lo, hi = window(c, words.word_at, words.word_end)
    t = out["t"] = lo + 0.10
    if c["kind"] == "exempt":
        return dict(out, status="PASS", measured={"why": c.get("why")})
    near = [r for r in rows if lo - 1e-9 <= r["t"] <= hi + 1e-9]
    anchor = next((r for r in near if r["t"] <= t + 1e-9 < r["t"] + 1 / fps), None)
    if anchor is None:
        return dict(out, need=["missing frame at word"])
    seg = out["segment"] = anchor["segment"]
    candidates = [r for r in near if r["segment"] == seg]
    kind = c["kind"]
    n = max(6, math.ceil(0.4 * fps)) if kind == "mark" else 7 if kind == "event" else 6
    out["need"] = [f"need {n} consecutive frames"]
    for run in _runs(candidates, n, kind in {"orbit", "trail_compare", "rate_change"}):
        m, errors = _check(c, run, fps, t, level)
        if not out["measured"] or len(errors) < len(out["need"]):
            out.update(measured=m, need=errors)
        if not errors:
            out["status"] = "PASS"
            break
    return out


def say_show(claims, rows, words, lines, cards, fps=24, *, level="A") -> dict:
    if level not in ("A", "B"):
        raise ValueError(level)
    rows = sorted(rows, key=lambda r: r["frame"])
    uncovered = coverage(claims, lines, cards)
    problems = uncovered.copy()
    if len({r["frame"] for r in rows}) != len(rows):
        problems.append("duplicate frames")
    results = []
    for c in claims:
        try:
            result = _judge(c, rows, words, fps, level)
        except (KeyError, ValueError, IndexError, TypeError) as e:
            result = dict(
                c,
                status="FAIL",
                t=None,
                segment=None,
                measured={},
                need=[f"missing or invalid evidence: {e}"],
            )
        results.append(result)
        if (
            c["card"]
            and result["t"] is not None
            and not any(
                x["text"] == c["card"]
                and x.get("t0", -math.inf) <= result["t"] < x.get("t1", math.inf)
                for x in cards
            )
        ):
            result["status"] = "FAIL"
            result["need"].append("card absent at word")
        if result["status"] == "FAIL":
            problems.append(
                f"{result['segment']} {c['word']} {c['kind']}: {', '.join(result['need'])}"
            )
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "claims": results,
        "uncovered": uncovered,
        "level": level,
        "visibility": "UNMEASURED" if level == "A" else "RAYCAST",
    }


def say_show_rule(renderer_path: str, result: dict | None) -> dict:
    d = episode_dir(renderer_path)
    if d in LEGACY_DIRS | {"hood_latch", "open_diff"}:
        note = (
            "EP.71 published record, prediction only" if d == "open_diff" else "made before EP.72"
        )
        return {"status": "SKIP", "note": note, "problems": []}
    if result and result.get("status") in {"PASS", "FAIL"} and result.get("level") != "A":
        return result
    return {"status": "FAIL", "problems": [f"{d}: missing measured say_show (info['show'])"]}
