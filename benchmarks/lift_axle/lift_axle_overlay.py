"""EP.82. The edit's layer: the few cards, each with its small source or unit line under it, and the cuts (EP.74's whip), and the check of the
burned captions. Nothing is drawn over the parts: the arrows and the gap's line live in the scene."""

from __future__ import annotations

import re

from PIL import Image, ImageFont

from benchmarks.elk_test import elk_overlay
from benchmarks.fuel_breakaway.fuel_overlay import finish, flash, transition
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.ignition import ignition_overlay
from benchmarks.tanker_baffles.tanker_overlay import adjacent_picture, whip

from .lift_axle_timeline import SUBLINES

DASHES = "\u2014\u2013\u2012\u2015"
MAX_ROWS = 2
CARD_Y = 330  # a card's middle, px down the picture: in the sky or the dark wall over the subject
CARD_PX, CARD_MAX = 150, 900  # a card's letters, and the widest a card may be (px)
SUB_PX, SUB_MAX, SUB_GAP = 56, 860, 22  # the small line under it: its letters, its widest, and the room between the two

__all__ = ["adjacent_picture", "caption_check", "caption_lines", "card_boxes", "frame", "whip"]


def _size(text: str, px: int, widest: int) -> int:
    """The letters' size at which a line is at most `widest` pixels across (as ignition_overlay.card cuts it)."""
    w = ImageFont.truetype(str(captions.FONT_FILE), px).getlength(text)
    return px if w <= widest else int(px * widest / w)


def _line(im: Image.Image, text: str, age_s: float, y: float, px: int, widest: int) -> Image.Image:
    """The shared number card at this film's height and size."""
    kept = elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W
    try:
        elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W = y, px, widest
        return ignition_overlay.card(im, text, age_s)
    finally:
        elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W = kept


def card_boxes(text: str) -> dict:
    """Where a card and its small line stand: {"card"/"sub": (letters px, middle y, width px)}."""
    px = _size(text, CARD_PX, CARD_MAX)
    length = lambda t, s: ImageFont.truetype(str(captions.FONT_FILE), s).getlength(t)  # noqa: E731
    out = {"card": (px, CARD_Y, length(text, px))}
    if text in SUBLINES:
        s = _size(SUBLINES[text], SUB_PX, SUB_MAX)
        out["sub"] = (s, CARD_Y + px / 2 + SUB_GAP + s / 2, length(SUBLINES[text], s))
    return out


def card(im: Image.Image, text: str, age_s: float) -> Image.Image:
    at = card_boxes(text)
    im = _line(im, text, age_s, CARD_Y, CARD_PX, CARD_MAX)
    return _line(im, SUBLINES[text], age_s, at["sub"][1], SUB_PX, SUB_MAX) if "sub" in at else im


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict, adjacent=None) -> Image.Image:
    """Every layer of the edit on one frame (prev and pts unused: no rewind, no drawn mark)."""
    fx = st["fx"]
    move = fx.get("trans")
    im = whip(im, adjacent, move) if move and move["kind"] == "whip" else transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    return finish(flash(im, fx), st["frame"])


def caption_lines(ass_text: str) -> list[list[str]]:
    """The rows of every burned caption, tags removed."""
    return [[re.sub(r"\{[^}]*\}", "", row) for row in ln.split(",", 9)[9].split(r"\N")] for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]


def caption_check(audio: dict, ass_text: str) -> dict:
    """The burned captions, measured as they are drawn: no dash, no row wider than 900 px with its word popped (the font's own pixels),
    at most two rows, no empty row or broken word, and every narrated word there in its order."""
    problems = []
    rows = caption_lines(ass_text)
    if any(c in ass_text for c in DASHES):
        problems.append("a dash in a caption")
    if any(not row.strip() or row != row.strip() or "  " in row or "~" in row or "\\" in row for c in rows for row in c):
        problems.append("an empty or broken caption row")
    if any(len(c) > MAX_ROWS for c in rows):
        problems.append(f"a caption of more than {MAX_ROWS} rows")
    widest = base.widest_popped_px(ass_text)
    if widest > captions.MAX_LINE_PX:
        problems.append(f"a caption row is {widest:.0f} px wide (at most {captions.MAX_LINE_PX})")
    said = " ".join(b["narration_en"] for b in audio["beats"]).split()
    shown = " ".join(c["text"].replace(r"\N", " ") for c in audio["cues"]).split()
    if said != shown:
        problems.append("the captions do not carry the narration word for word")
    return dict(status="FAIL" if problems else "PASS", problems=problems, widest_px=round(widest), captions=len(rows))
