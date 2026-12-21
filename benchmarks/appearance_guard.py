"""Numbers about how frames look, for a person to read: no verdict, no limit, no exit code.

EP.72's reviews 5 to 7 were sent back for things no gate measures: a steel plate that read as wood, blown highlights, a night too dark
to read. This records, for each picture, what those come down to, in a file of its own (appearance.json):
  bright_share    the share of pixels whose luma is above 150 of 255: how much of the picture is bright, not clipped
  clipped_share   the share at or above 250: highlights with nothing left in them
  luma_mean, luma_p05   the picture's mean luma and its darkest twentieth; `night` keeps the lowest of the frames said to be night
  grain           on the part's box when the record has one, else the whole picture: `strength` (mean step between neighbouring
                  pixels) and `direction` (0: every way alike, 1: all one way, as brushed metal or wood grain)
  one_colour_share   the share of the commonest colour (16 steps a channel): near 1 is a flat, empty picture
What cannot be measured reads ERROR or 미측정 and stops nothing. docs/partial-reviews.md has measured values to compare with."""
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import numpy as np
from PIL import Image

NAME = "appearance.json"
BRIGHT, CLIPPED = 150, 250
UNMEASURED = "미측정"
MIN_BOX_PX = 16


def _crop(luma: np.ndarray, box) -> np.ndarray | None:
    """A record's [x0, x1, y0, y1] box (0..1, y up) out of the picture; None without one big enough to measure."""
    if not box:
        return None
    h, w = luma.shape
    x0, x1, y0, y1 = (min(1.0, max(0.0, float(v))) for v in box)
    part = luma[round((1 - y1) * h):round((1 - y0) * h), round(x0 * w):round(x1 * w)]
    return part if min(part.shape) >= MIN_BOX_PX else None


def grain(luma: np.ndarray) -> dict:
    # each step averaged over a 2x2 block: with one shared corner pixel plain noise reads as a direction
    a, b, c, d = luma[:-1, :-1], luma[:-1, 1:], luma[1:, :-1], luma[1:, 1:]
    gx, gy = (b - a + d - c) / 2, (c - a + d - b) / 2
    xx, yy, xy = (float((u * v).mean()) for u, v in ((gx, gx), (gy, gy), (gx, gy)))
    energy = xx + yy
    direction = float(np.hypot(xx - yy, 2 * xy)) / energy if energy > 0 else 0.0
    return {"strength": round(float(np.hypot(gx, gy).mean()), 3), "direction": round(direction, 3)}


def measure(im: Image.Image, box=None) -> dict:
    rgb = np.asarray(im.convert("RGB"))
    luma = np.asarray(im.convert("L"), dtype=np.float32)
    part = _crop(luma, box)
    q = rgb.astype(np.int32) >> 4
    colours = np.bincount(((q[..., 0] << 8) | (q[..., 1] << 4) | q[..., 2]).ravel())
    return {"bright_share": round(float((luma > BRIGHT).mean()), 4), "clipped_share": round(float((luma >= CLIPPED).mean()), 4),
            "luma_mean": round(float(luma.mean()), 2), "luma_p05": round(float(np.percentile(luma, 5)), 2),
            "grain": {"on": "picture" if part is None else "part", **grain(luma if part is None else part)},
            "one_colour_share": round(float(colours.max()) / luma.size, 4)}


def _row(item: dict) -> dict:
    row = {k: item[k] for k in ("frame", "segment", "night") if k in item}
    try:
        with Image.open(item["path"]) as im:
            return {**row, "status": "MEASURED", **measure(im, item.get("box"))}
    except Exception as e:          # noqa: BLE001 - a picture that cannot be measured is recorded, whatever the reason
        return {**row, "status": "ERROR", "error": f"{type(e).__name__}: {e}"}


def report(items: Iterable[dict]) -> dict:
    """items: {"frame", "path"} and, when known, "segment", "box" (the part's) and "night"."""
    rows = [_row(i) for i in items]
    done = [r for r in rows if r["status"] == "MEASURED"]
    nights = [r["luma_mean"] for r in done if r.get("night")]

    def most(key: str):
        worst = max(done, key=lambda r: r[key], default=None)
        return UNMEASURED if worst is None else {"frame": worst["frame"], "value": worst[key]}

    return {"report_only": True, "status": "ERROR" if len(done) < len(rows) else "MEASURED" if rows else UNMEASURED,
            "frames_measured": len(done), "frames_with_errors": len(rows) - len(done),
            "highest": {k: most(k) for k in ("bright_share", "clipped_share", "one_colour_share")},
            "night_luma_mean_lowest": min(nights) if nights else UNMEASURED, "frames": rows}


def write(items: Iterable[dict], out: Path) -> None:
    """Measure and write out/appearance.json. Never raises: the caller's verdict and exit code must not depend on it."""
    try:
        result = report(items)
    except Exception as e:          # noqa: BLE001 - see above
        result = {"report_only": True, "status": "ERROR", "error": f"{type(e).__name__}: {e}", "frames": []}
    try:
        (out / NAME).write_text(json.dumps(result, indent=1, ensure_ascii=False))
    except Exception as e:          # noqa: BLE001 - see above
        print(f"{NAME} not written: {type(e).__name__}: {e}")
