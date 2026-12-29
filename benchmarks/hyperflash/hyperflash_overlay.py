"""EP.80. The edit's layer: the seven cards (the first of them lit up once more as its number is said) and the check of the burned
captions. Nothing is drawn over the parts: the current's arrowheads and the reference lines live in the scene."""

from __future__ import annotations

import re

from PIL import Image

from benchmarks.elk_test import elk_overlay
from benchmarks.fuel_breakaway.fuel_overlay import finish, flash, transition
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.ignition import ignition_overlay
from benchmarks.tanker_baffles.tanker_overlay import adjacent_picture, whip

DASHES = "\u2014\u2013\u2012\u2015"
MAX_ROWS = 2
CARD_Y = 292  # a card's middle, px down the picture: over the flasher's lid and the arrow, which begin at about 430 in the opening

__all__ = ["adjacent_picture", "caption_check", "caption_lines", "frame", "whip"]


def card(im: Image.Image, text: str, age_s: float, y: int = CARD_Y) -> Image.Image:
    """The shared number card at this film's own height."""
    kept = elk_overlay.CARD_Y
    try:
        elk_overlay.CARD_Y = y
        return ignition_overlay.card(im, text, age_s)
    finally:
        elk_overlay.CARD_Y = kept


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict, adjacent=None) -> Image.Image:
    """Every layer of the edit on one frame (prev and pts unused: no rewind, no drawn mark)."""
    fx = st["fx"]
    move = fx.get("trans")
    im = whip(im, adjacent, move) if move and move["kind"] == "whip" else transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    elif st.get("again"):
        shown = max(0.0, min(1.0, st["again"]["age"] / 0.06, st["again"]["left"] / 0.12))
        im = Image.blend(im.convert("RGB"), card(im, st["again"]["text"], 1.0).convert("RGB"), shown)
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
