"""EP.81. The edit's layer: the ten cards (one or two rows, the hook's with its line under it), and the captions with the check of what is
burned. Nothing is drawn over the parts: the arrows, the dials and the bars live in the scene."""

from __future__ import annotations

import functools
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from benchmarks.elk_test.elk_overlay import ORANGE, WHITE
from benchmarks.fuel_breakaway.fuel_overlay import finish, flash, transition
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions
from benchmarks.jake_brake import jake_brake_timeline as tl

DASHES = "\u2014\u2013\u2012\u2015"
MAX_ROWS = 2
CARD_SIZE = 200  # px, a card's type at its largest
CARD_MAX_W = 960  # px, a card's widest row
CARD_Y = 270  # px down the picture, a card's middle: above the parts, under the phone's own top bar
SUB_SIZE, SUB_Y = 46, 366  # the small line under the hook's card
TWO_ROWS = {"COMPRESSION-RELEASE ENGINE BRAKE": ("COMPRESSION-RELEASE", "ENGINE BRAKE")}  # (one row of it would be 46 px high)
ROW_GAP = 22  # px between a card's two rows
POP_IN_S = 0.18

__all__ = ["adjacent_picture", "caption_check", "caption_lines", "captions_ass", "card_rows", "frame", "widest_popped_px"]


def adjacent_picture(recs, st):
    """The neighbouring frame a whip needs: this film cuts straight, so there is none."""
    return None


# ---------------------------------------------------------------- the cards


@functools.lru_cache(maxsize=None)
def _font(size: int):
    return ImageFont.truetype(str(captions.FONT_FILE), size)


def _fit(text: str, most: int) -> int:
    """The largest size up to `most` at which the row is no wider than a card may be."""
    return min(most, int(most * CARD_MAX_W / _font(most).getlength(text)))


@functools.lru_cache(maxsize=None)
def card_rows(text: str, sub: str | None = None) -> tuple:
    """The rows of a card: (words, size, the row's middle in px down the picture). Only a card of the timeline, and the line under it."""
    if (text, sub) not in {(c["text"], c["sub"]) for c in tl.cards()}:
        raise ValueError(f"{text!r} with {sub!r} is not a card of this film")
    words = TWO_ROWS.get(text, (text,))
    sizes = [_fit(w, CARD_SIZE if len(words) == 1 else 118) for w in words]
    high = [0.73 * s for s in sizes]  # (capitals stand 0.73 of the size high in this face)
    top = CARD_Y - (sum(high) + ROW_GAP * (len(words) - 1)) / 2
    rows = []
    for w, s, h in zip(words, sizes, high):
        rows.append((w, s, round(top + h / 2, 1)))
        top += h + ROW_GAP
    return tuple(rows) + (((sub, SUB_SIZE, float(SUB_Y)),) if sub else ())


def _write(size, rows, k, fill, shift=(0, 0)) -> Image.Image:
    """A clear layer with a card's rows on it, k of their full size. The one place this film's edit writes words."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(layer)
    middle = rows[0][2]
    for words, px, y in rows:
        pen.text((size[0] / 2 + shift[0], middle + (y - middle) * k + shift[1]), words, font=_font(max(8, round(px * k))), fill=fill, anchor="mm")
    return layer


def card(im: Image.Image, text: str, sub: str | None, age_s: float) -> Image.Image:
    """A card popping in (its first 0.18 s grow from 70 %): white, an orange glow round it, a soft dark shadow under it."""
    p = min(1.0, max(0.0, age_s) / POP_IN_S)
    k = 0.7 + 0.3 * (1 - (1 - p) ** 3)
    rows = card_rows(text, sub)
    out = im.convert("RGBA")
    out = Image.alpha_composite(out, _write(im.size, rows, k, (0, 0, 0, 190), (5, 8)).filter(ImageFilter.GaussianBlur(10)))
    out = Image.alpha_composite(out, _write(im.size, rows[:1] if sub else rows, k, ORANGE + (200,)).filter(ImageFilter.GaussianBlur(16)))
    return Image.alpha_composite(out, _write(im.size, rows, k, WHITE + (255,))).convert("RGB")


def frame(im: Image.Image, prev: list, st: dict, pts: dict, adjacent=None) -> Image.Image:
    """Every layer of the edit on one frame (prev, pts and adjacent unused: no rewind, no drawn mark, no whip)."""
    fx = st["fx"]
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], POP_IN_S)
        im = card(im, st["card"], st["card_sub"], age)
    return finish(flash(im, fx), st["frame"])


# ---------------------------------------------------------------- the captions

FS = re.compile(r"\{\\fs(\d+)\}")


def _row_px(row: str) -> float:
    """How wide a caption row is drawn, its spoken word at full pop, in its own size."""
    m = FS.match(row)
    size = int(m.group(1)) if m else base.CAPTION_SIZE
    font = _font(size)
    popped = re.findall(r"\\fscx\d+\\fscy\d+\\t\([^)]*\)\}([^{]*)\{", row)
    plain = _plain(row)
    return font.getlength(plain) + captions.SPACING * max(0, len(plain) - 1) + ((base.POP - 1.0) * font.getlength(popped[0]) if popped else 0.0)


def _plain(row: str) -> str:
    return re.sub(r"\{[^}]*\}", "", row)


def _texts(ass_text: str) -> list[str]:
    return [ln.split(",", 9)[9] for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]


def widest_popped_px(ass_text: str) -> float:
    return max(_row_px(row) for txt in _texts(ass_text) for row in txt.split(r"\N"))


def _fitted(row: str) -> str:
    """A row too wide at the channel's size, set as much smaller as it takes (one word of this script is wider than the picture's margins)."""
    px = _row_px(row)
    if px <= captions.MAX_LINE_PX:
        return row
    size = int(base.CAPTION_SIZE * captions.MAX_LINE_PX / px)
    return rf"{{\fs{size}}}{row}{{\fs{base.CAPTION_SIZE}}}"


def _two_rows(wrap):
    """The channel's wrap, held to two rows: where it would break a caption into three, the caption keeps the rows it was written in and
    the wide one is set a little smaller ("and they overheat")."""
    def kept(text: str) -> str:
        rows = wrap(text)
        return rows if rows.count(r"\N") < MAX_ROWS else text
    return kept


def captions_ass(audio: dict, film_ass: str) -> str:
    """The channel's captions word by word (EP.63's builder on this film's timeline), a row that would pass the margins set smaller. A
    row keeps one size from the caption's first word to its last: the smallest its words call for."""
    kept = base.tl, base._wrap
    base.tl, base._wrap = tl, _two_rows(base._wrap)
    try:
        text = base.captions_ass(audio, film_ass)
    finally:
        base.tl, base._wrap = kept
    size = {}
    for row in (r for txt in _texts(text) for r in txt.split(r"\N")):
        m = FS.match(_fitted(row))
        if m:
            size[_plain(row)] = min(int(m.group(1)), size.get(_plain(row), base.CAPTION_SIZE))
    out = []
    for ln in text.splitlines():
        if ln.startswith("Dialogue:"):
            *head, txt = ln.split(",", 9)
            rows = [rf"{{\fs{size[_plain(r)]}}}{r}{{\fs{base.CAPTION_SIZE}}}" if _plain(r) in size else r for r in txt.split(r"\N")]
            ln = ",".join([*head, r"\N".join(rows)])
        out.append(ln)
    return "\n".join(out) + "\n"


def caption_lines(ass_text: str) -> list[list[str]]:
    """The rows of every burned caption, tags removed."""
    return [[_plain(row) for row in txt.split(r"\N")] for txt in _texts(ass_text)]


def _burned(ass_text: str) -> list[tuple[float, str]]:
    """[(second, words)] of every event of the burned file, in the order it is shown."""
    out = []
    for ln in ass_text.splitlines():
        if ln.startswith("Dialogue:"):
            head = ln.split(",", 9)
            h, m, s = head[1].strip().split(":")
            out.append((3600 * int(h) + 60 * int(m) + float(s), " ".join(_plain(row) for row in head[9].split(r"\N"))))
    return sorted(out, key=lambda e: e[0])


def caption_check(audio: dict, ass_text: str) -> dict:
    """The burned captions, measured as they are drawn: no dash, no row wider than 900 px with its word popped (the font's own pixels),
    at most two rows, no empty row or broken word, nothing of the secret before the last line, and every narrated word there in its order."""
    problems = []
    rows = caption_lines(ass_text)
    if any(c in ass_text for c in DASHES):
        problems.append("a dash in a caption")
    if any(not row.strip() or row != row.strip() or "  " in row or "~" in row or "\\" in row or row[-1] in "-" or row[0] in "-" for c in rows for row in c):
        problems.append("an empty or broken caption row")
    if any(len(c) > MAX_ROWS for c in rows):
        problems.append(f"a caption of more than {MAX_ROWS} rows")
    widest = widest_popped_px(ass_text)
    if widest > captions.MAX_LINE_PX:
        problems.append(f"a caption row is {widest:.0f} px wide (at most {captions.MAX_LINE_PX})")
    said = " ".join(b["narration_en"] for b in audio["beats"]).split()
    events = _burned(ass_text)
    captions_ = [text for i, (_, text) in enumerate(events) if i == 0 or text != events[i - 1][1]]  # (a caption is one event for each of its words)
    if said != " ".join(captions_).split():
        problems.append("the captions do not carry the narration word for word")
    last = tl.line_starts()[-1]
    early = sorted({text for at, text in events if at < last - 0.02 and any(w in text.lower() for w in tl.SECRET)})
    if early:
        problems.append(f"the name is captioned before the last line: {early}")
    return dict(status="FAIL" if problems else "PASS", problems=problems, widest_px=round(widest), captions=len(rows))
