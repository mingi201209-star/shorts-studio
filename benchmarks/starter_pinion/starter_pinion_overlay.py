"""EP.83. The edit's layer: the twelve cards with their second lines, the cuts (EP.74's whip), and the check of the burned captions.
Nothing is drawn over the parts: the arrows, the dimension line and the dials live in the scene, and no dial carries a figure."""

from __future__ import annotations

import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from benchmarks.elk_test import elk_overlay
from benchmarks.fuel_breakaway.fuel_overlay import finish, flash, transition
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.ignition import ignition_overlay
from benchmarks.tanker_baffles.tanker_overlay import adjacent_picture, whip

from . import starter_pinion_timeline as tl

DASHES = "\u2014\u2013\u2012\u2015"  # none of them in a caption (the cards keep the ones the brief gives: 3.3–6 : 1, IDLE 700–1,200 RPM)
MAX_ROWS = 2
CARD_Y, CARD_SIZE, CARD_W = 232, 176, 940  # a card's middle (px down the picture), its size and its widest: over every dial and part (starter_pinion_timeline.CARD_BOX)
SUB_Y, SUB_SIZE, SUB_W = 372, 46, 900  # its second line
SUB_AFTER = 0.10  # s after the card

__all__ = ["adjacent_picture", "caption_check", "caption_lines", "card", "card_box", "frame", "whip"]


def _fit(text, size, width):
    """The largest size up to `size` at which the text is no wider than `width`."""
    w = ImageFont.truetype(str(captions.FONT_FILE), size).getlength(text)
    return size if w <= width else int(size * width / w)


def card_box(text) -> tuple:
    """(left, top, right, bottom) in px of a card and its second line, standing."""
    size = _fit(text, CARD_SIZE, CARD_W)
    w, low = ImageFont.truetype(str(captions.FONT_FILE), size).getlength(text), CARD_Y + 0.62 * size
    if sub := tl.SUBLINES.get(text):
        k = _fit(sub, SUB_SIZE, SUB_W)
        w, low = max(w, ImageFont.truetype(str(captions.FONT_FILE), k).getlength(sub)), SUB_Y + 0.72 * k
    return (540 - w / 2, CARD_Y - 0.55 * size, 540 + w / 2, low)


def _subline(im: Image.Image, text: str, age_s: float) -> Image.Image:
    """The card's second line: small, plain, a soft shadow under it, up a tenth of a second after the card."""
    k = min(1.0, max(0.0, (age_s - SUB_AFTER) / 0.14))
    if k <= 0:
        return im
    font = ImageFont.truetype(str(captions.FONT_FILE), _fit(text, SUB_SIZE, SUB_W))
    x, y = (im.size[0] - font.getlength(text)) / 2, SUB_Y - font.size / 2 + 10 * (1 - k)
    shade = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).text((x + 3, y + 4), text, font=font, fill=(0, 0, 0, round(235 * k)), stroke_width=5, stroke_fill=(0, 0, 0, round(200 * k)))
    out = Image.alpha_composite(im.convert("RGBA"), shade.filter(ImageFilter.GaussianBlur(5)))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), text, font=font, fill=(255, 236, 205, round(255 * k)), stroke_width=1, stroke_fill=(30, 20, 10, round(160 * k)))
    return Image.alpha_composite(out, layer).convert("RGB")


def card(im: Image.Image, text: str, age_s: float) -> Image.Image:
    """The shared number card at this film's own height and size, and its second line where the brief gives one."""
    kept = elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W
    try:
        elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W = CARD_Y, CARD_SIZE, CARD_W
        im = ignition_overlay.card(im, text, age_s)
    finally:
        elk_overlay.CARD_Y, elk_overlay.CARD_SIZE, ignition_overlay.CARD_MAX_W = kept
    sub = tl.SUBLINES.get(text)
    return _subline(im, sub, age_s) if sub else im


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict, adjacent=None) -> Image.Image:
    """Every layer of the edit on one frame (prev and pts unused: no rewind, no drawn mark)."""
    fx = st["fx"]
    move = fx.get("trans")
    im = whip(im, adjacent, move) if move and move["kind"] == "whip" else transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.30)
        im = card(im, st["card"], age)
    return finish(flash(im, fx), st["frame"])


def caption_lines(ass_text: str) -> list[list[str]]:
    """The rows of every burned caption, tags removed."""
    return [[re.sub(r"\{[^}]*\}", "", row) for row in ln.split(",", 9)[9].split(r"\N")] for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]


def caption_check(audio: dict, ass_text: str) -> dict:
    """The burned captions, measured as they are drawn: no dash, no row wider than 900 px with its word popped (the font's own pixels), at
    most two rows, no empty row or broken word, every narrated word there in its order, and none of the hidden names before the last line."""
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
    last = audio["beats"][-1]["start"]
    begins = [sum(60**k * float(v) for k, v in enumerate(reversed(ln.split(",", 3)[1].split(":")))) for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]
    early = " ".join([c["text"].replace(r"\N", " ") for c in audio["cues"] if c["start"] < last - 1e-6] + [" ".join(c) for c, t in zip(rows, begins) if t < last - 0.02]).lower()
    problems += [f"a caption says {w!r} before the last line" for w in (*tl.HIDDEN, *tl.NEVER) if re.search(rf"\b{w}\b", early)]
    return dict(status="FAIL" if problems else "PASS", problems=problems, widest_px=round(widest), captions=len(rows))
