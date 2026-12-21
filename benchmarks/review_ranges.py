"""Which frames a partial review renders: shots and frame ranges of a film, checked and merged (no Blender, no numpy).

EP.72 rendered all 1,237 frames again for each of its seven silent reviews, though the last three changed one to three shots. A
reel shows only the changed shots; it never replaces the full silent review, which alone can be approved.

A film gives its shots ({label: (first, last)}), its frame count and `partner(frame)`: the frame across a cut that the edit layer
reads to draw this one (a whip pan), or None. Partners outside the reel are rendered too, listed apart and never shown."""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable

RES_SCALE, SAMPLES = 0.5, 32        # the silent review's own; a partial review never looks better or worse than the full one
MARGIN, MARGIN_MAX = 12, 24         # frames either side of a named shot
MAX_FRAMES = 480                    # more than this: use the full silent review
REEL_KEYS = {"shots", "ranges", "margin", "res_scale", "samples"}
STILLS_KEYS = {"stills", "res_scale", "samples"}

Range = tuple[int, int]             # first and last frame, both included


def _whole(v) -> bool:
    return type(v) is int           # (True is an int to isinstance)


def _settings(request, allowed: set) -> None:
    if not isinstance(request, dict):
        raise ValueError("A review request is a JSON object")
    if unknown := set(request) - allowed:
        raise ValueError(f"Unknown request keys {sorted(unknown)}")
    if type(request.get("res_scale", RES_SCALE)) is not float or request.get("res_scale", RES_SCALE) != RES_SCALE:
        raise ValueError(f"res_scale must be {RES_SCALE}")
    if not _whole(request.get("samples", SAMPLES)) or request.get("samples", SAMPLES) != SAMPLES:
        raise ValueError(f"samples must be {SAMPLES}")


def runs(frames: Iterable[int]) -> list[Range]:
    """The frames as ranges of consecutive ones."""
    out: list[Range] = []
    for f in sorted(set(frames)):
        if out and f == out[-1][1] + 1:
            out[-1] = (out[-1][0], f)
        else:
            out.append((f, f))
    return out


def frames_of(ranges: Iterable[Range]) -> list[int]:
    return [f for a, b in ranges for f in range(a, b + 1)]


def text(r: Range) -> str:
    return f"{r[0]}-{r[1]}"


def _range(row, n: int) -> Range:
    spec = row.get("frames") if isinstance(row, dict) and set(row) == {"frames"} else None
    m = re.fullmatch(r"([0-9]+)-([0-9]+)", spec) if isinstance(spec, str) else None
    if m is None:
        raise ValueError(f'A range is {{"frames": "a-b"}}, not {row!r}')
    a, b = int(m[1]), int(m[2])
    if not a <= b:
        raise ValueError(f"Range {spec} runs backwards")
    if b >= n:
        raise ValueError(f"Range {spec} is outside the film (0-{n - 1})")
    return a, b


def reel(request: dict, shots: dict[str, Range], n: int, partner: Callable[[int], int | None]) -> dict:
    """The reel a request asks for: {"ranges": what it shows, in film order, "context_frames": rendered but not shown}.
    Raises ValueError on anything it does not understand."""
    _settings(request, REEL_KEYS)
    labels, rows, margin = request.get("shots", []), request.get("ranges", []), request.get("margin", MARGIN)
    if not isinstance(labels, list) or not isinstance(rows, list) or not (labels or rows):
        raise ValueError("Name at least one shot or range")
    if not _whole(margin) or not 0 <= margin <= MARGIN_MAX:
        raise ValueError(f"margin must be 0 to {MARGIN_MAX}")
    if unknown := [s for s in labels if not isinstance(s, str) or s not in shots]:
        raise ValueError(f"Unknown shots {unknown}")
    if len(set(labels)) != len(labels):
        raise ValueError("A shot is named twice")
    exact = sorted(_range(r, n) for r in rows)
    if any(p[1] >= q[0] for p, q in zip(exact, exact[1:])):
        raise ValueError("Ranges overlap")
    wide = [(max(0, shots[s][0] - margin), min(n - 1, shots[s][1] + margin)) for s in labels]
    shown = runs(frames_of(wide + exact))
    frames = set(frames_of(shown))
    if len(frames) > MAX_FRAMES:
        raise ValueError(f"{len(frames)} frames in a reel (at most {MAX_FRAMES}): use the full silent review")
    context = sorted({p for f in frames if (p := partner(f)) is not None} - frames)
    return {"ranges": shown, "context_frames": context}


def stills(request: dict, n: int) -> list[int]:
    """The frames a stills request names, in film order."""
    _settings(request, STILLS_KEYS)
    frames = request.get("stills")
    if not isinstance(frames, list) or not frames:
        raise ValueError("Name at least one still")
    if bad := [f for f in frames if not _whole(f) or not 0 <= f < n]:
        raise ValueError(f"Stills outside the film (0-{n - 1}): {bad[:5]}")
    if len(set(frames)) != len(frames):
        raise ValueError("A still is named twice")
    if len(frames) > MAX_FRAMES:
        raise ValueError(f"{len(frames)} stills (at most {MAX_FRAMES}): use the full silent review")
    return sorted(frames)


def boundary_frames(shots: dict[str, Range], n: int, opening: int = 24, ending: int = 9, around: int = 2) -> list[int]:
    """Where a cut or the loop can break: the first second (hook_gate.opening_hook reads all of it), the last frames (the loop gate
    reads nine) and the frames either side of each cut."""
    firsts = [a for a, _b in shots.values() if a > 0]
    near = {f for a in firsts for f in range(a - around, a + around)}
    return sorted(f for f in near | set(range(opening)) | set(range(n - ending, n)) if 0 <= f < n)


def missing_for_opening(frames: Iterable[int], fps: int) -> list[int]:
    """hook_gate.opening_hook passes on no frames at all: it may be asked only when the whole first second is there."""
    return sorted(set(range(fps)) - set(frames))


def missing_for_loop(frames: Iterable[int], n: int) -> list[int]:
    """The loop gate compares the seam with the steps between frames 0-8 and N-9 to N-1."""
    return sorted((set(range(9)) | set(range(n - 9, n))) - set(frames))


def not_evaluated(reason: str) -> dict:
    return {"status": "NOT_EVALUATED", "problems": [], "reason": reason}
