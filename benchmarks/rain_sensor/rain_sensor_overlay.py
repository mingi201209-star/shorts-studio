"""EP.84. The edit's layer: the ten cards (the first flashes up once more) with their second lines, the finish, and the check of the burned captions.

Nothing is drawn over the parts: the light, its angles, the chart and the ten beads live in the scene. A card is a dark plate in the picture's top band
with its words on it, and nothing leads from it to anything below."""

from __future__ import annotations

import functools
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from benchmarks.fuel_breakaway.fuel_overlay import finish, flash
from benchmarks.hydrolock import assemble_hydro_film as base
from benchmarks.identity import captions

from . import rain_sensor_timeline as tl

DASHES = "\u2014\u2013\u2012\u2015"  # none of them in a caption (the cards keep the ones the brief gives: GLASS–AIR → GLASS–WATER)
MAX_ROWS = 2
BAND = (77, 422)  # px down the picture: where a card may stand (rain_sensor_timeline.CARD_BOX), and its middle
WIDE, PAD, CAP = 950, (34, 26), 86  # the plate's greatest width, the air round its words, the least height of its capitals (8 % of the picture's width)
SIZE, SUB_SIZE, SUB_LEAST = 168, 46, 32  # the words' size at most; the second line's, and its least
ROWS = {  # where a long card breaks (the rest stand in one row)
    "DRY GLASS = MIRROR": ("DRY GLASS", "= MIRROR"), "\u224890% SUNLIGHT": ("\u224890%", "SUNLIGHT"), "TOTAL INTERNAL REFLECTION": ("TOTAL", "INTERNAL", "REFLECTION"), "OPTICAL RAIN SENSOR": ("OPTICAL", "RAIN SENSOR"),
    "1 BUBBLE \u2248 1 RAINDROP": ("1 BUBBLE \u2248", "1 RAINDROP"), "DRY-DAY WIPERS": ("DRY-DAY", "WIPERS"),
}
GAP, CLOSE = 0.34, {"TOTAL INTERNAL REFLECTION": (0.26, 20)}  # between rows, in capitals' heights; three rows stand closer, on a plate with less air above and below
PLATE, KEYLINE, WORDS, AGAIN, SECOND = (9, 11, 15, round(0.78 * 255)), (214, 222, 232, 150), (255, 255, 255), (255, 186, 72), (255, 228, 190)  # (the flash of 45 degrees is in the light's own amber)
POP_S, SUB_AFTER = 0.16, 0.08  # seconds: a card's way in, and its second line's after it

__all__ = ["caption_check", "caption_lines", "card", "card_box", "card_check", "frame"]


def _font(size):
    return ImageFont.truetype(str(captions.FONT_FILE), int(size))


def _cap(size) -> float:
    """The height of a capital at a size."""
    box = _font(size).getbbox("H")
    return box[3] - box[1]


@functools.lru_cache(maxsize=None)
def layout(text, sub="") -> dict:
    """Sizes and places of a card's words, in px of the 1080 x 1920 picture: as big as the band and the plate's width let them be."""
    rows = ROWS.get(text, (text,))
    between, air = CLOSE.get(text, (GAP, PAD[1]))
    size = SIZE
    while True:
        cap, gap = _cap(size), between * _cap(size)
        wide = max(_font(size).getlength(r) for r in rows)
        high = len(rows) * cap + (len(rows) - 1) * gap
        k = SUB_SIZE if sub else 0
        if sub:
            k = min(SUB_SIZE, int(SUB_SIZE * (WIDE - 2 * PAD[0]) / _font(SUB_SIZE).getlength(sub)))
            high += 30 + _cap(k)
            wide = max(wide, _font(k).getlength(sub))
        if wide <= WIDE - 2 * PAD[0] and high <= BAND[1] - BAND[0] - 2 * air:
            break
        size -= 2
    top = (BAND[0] + BAND[1]) / 2 - high / 2
    at = [top + i * (cap + gap) for i in range(len(rows))]
    return dict(rows=rows, size=size, cap=cap, tops=at, sub=sub, sub_size=k, sub_top=top + high - _cap(k) if sub else None, plate=(540 - wide / 2 - PAD[0], top - air, 540 + wide / 2 + PAD[0], top + high + air))


def card_box(text) -> tuple:
    """(left, top, right, bottom) in px of a card's plate."""
    return layout(text, tl.SUBLINES.get(text, ""))["plate"]


def _words(draw, x_mid, top, text, size, fill):
    font = _font(size)
    draw.text((x_mid - font.getlength(text) / 2, top - font.getbbox("H")[1]), text, font=font, fill=fill)


@functools.lru_cache(maxsize=32)
def _drawn(text, sub, again) -> tuple:
    """(the plate with its words, the second line alone): two layers of the whole picture's size."""
    L = layout(text, sub)
    big, small = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)), Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    shade = Image.new("L", big.size, 0)
    ImageDraw.Draw(shade).rounded_rectangle([L["plate"][0], L["plate"][1] + 8, L["plate"][2], L["plate"][3] + 8], 26, fill=120)
    big.putalpha(shade.filter(ImageFilter.GaussianBlur(14)))
    plate = Image.new("RGBA", big.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    d.rounded_rectangle(L["plate"], 26, fill=PLATE, outline=KEYLINE, width=1)
    inside = Image.new("L", big.size, 0)
    ImageDraw.Draw(inside).rounded_rectangle(L["plate"], 26, fill=255)
    big.putalpha(ImageChops.subtract(big.getchannel("A"), inside))  # (the shadow lies round the plate, not under it: the plate stays at its 78 percent)
    big = Image.alpha_composite(big, plate)
    d = ImageDraw.Draw(big)
    for row, top in zip(L["rows"], L["tops"]):
        _words(d, 540, top, row, L["size"], AGAIN if again else WORDS)
    if sub:
        _words(ImageDraw.Draw(small), 540, L["sub_top"], sub, L["sub_size"], SECOND)
    return big, small


def _faded(layer, k):
    if k >= 1.0:
        return layer
    out = layer.copy()
    out.putalpha(layer.getchannel("A").point(lambda v: round(v * k)))
    return out


def card(im: Image.Image, text: str, age_s: float, sub: str = "", again: bool = False) -> Image.Image:
    """A card at its age: it grows the last twentieth of its size and comes up in POP_S; its second line follows."""
    k = max(0.0, min(1.0, age_s / POP_S))
    k = 1 - (1 - k) ** 3
    if k <= 0:
        return im
    big, small = _drawn(text, sub, again)
    if k < 1.0:
        L = card_box(text) if sub or not again else layout(text, sub)["plate"]
        s, c = 0.92 + 0.08 * k, ((L[0] + L[2]) / 2, (L[1] + L[3]) / 2)
        big = big.transform(big.size, Image.AFFINE, (1 / s, 0, c[0] * (1 - 1 / s), 0, 1 / s, c[1] * (1 - 1 / s)), Image.BICUBIC)
    out = Image.alpha_composite(im.convert("RGBA"), _faded(big, k))
    if sub:
        out = Image.alpha_composite(out, _faded(small, max(0.0, min(1.0, (age_s - SUB_AFTER) / 0.14))))
    return out.convert("RGB")


def frame(im: Image.Image, st: dict) -> Image.Image:
    """Every layer of the edit on one frame, 1080 x 1920."""
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.40)
        im = card(im, st["card"], age, st["card_sub"], again=bool(tl.SUBLINES.get(st["card"])) and not st["card_sub"])
    return finish(flash(im, st["fx"]), st["frame"])


def card_check() -> dict:
    """Every card as it is drawn: its plate in the top band and no wider than its bound, its capitals and its second line big enough, every sign there is
    one of the font's own."""
    problems, rows = [], {}
    gone = bytes(_font(64).getmask("\uffff"))
    for c in tl.cards():
        L = layout(c["text"], c["sub"])
        x0, y0, x1, y1 = L["plate"]
        rows[c["text"] + ("" if c["sub"] or not tl.SUBLINES.get(c["text"]) else " (again)")] = dict(size=L["size"], cap=round(L["cap"]), sub=L["sub_size"], plate=[round(v) for v in L["plate"]])
        if y0 < BAND[0] - 0.5 or y1 > BAND[1] + 0.5 or x1 - x0 > WIDE + 0.5:
            problems.append(f"{c['text']!r} leaves its band: {[round(v) for v in L['plate']]}")
        if L["cap"] < CAP:
            problems.append(f"{c['text']!r} has capitals of {L['cap']:.0f} px (at least {CAP})")
        if c["sub"] and L["sub_size"] < SUB_LEAST:
            problems.append(f"{c['sub']!r} is {L['sub_size']} px high (at least {SUB_LEAST})")
        if " ".join(L["rows"]) != c["text"]:
            problems.append(f"{c['text']!r} is drawn as {L['rows']}")
        problems += [f"{c['text']!r}: the font has no {ch!r}" for ch in set(c["text"] + c["sub"]) - {" "} if bytes(_font(64).getmask(ch)) == gone]
    return dict(status="FAIL" if problems else "PASS", problems=problems, cards=rows)


def caption_lines(ass_text: str) -> list[list[str]]:
    """The rows of every burned caption, tags removed."""
    return [[re.sub(r"\{[^}]*\}", "", row) for row in ln.split(",", 9)[9].split(r"\N")] for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]


def caption_check(audio: dict, ass_text: str) -> dict:
    """The burned captions, measured as they are drawn: no dash, no row wider than 900 px with its word popped (the font's own pixels), at
    most two rows, no empty row or broken word, every narrated word there in its order, and neither of the names before its line."""
    problems = []
    rows = caption_lines(ass_text)
    if any(c in ass_text for c in DASHES):
        problems.append("a dash in a caption")
    if any(not row.strip() or row != row.strip() or "  " in row or "~" in row or "\\" in row or row.strip(".,!?\u2026 -") == "" for c in rows for row in c):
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
    named = audio["beats"][tl.NAMED_IN - 1]["start"]
    begins = [sum(60**k * float(v) for k, v in enumerate(reversed(ln.split(",", 3)[1].split(":")))) for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]
    early = " ".join([c["text"].replace(r"\N", " ") for c in audio["cues"] if c["start"] < named - 1e-6] + [" ".join(c) for c, t in zip(rows, begins) if t < named - 0.02]).lower()
    problems += [f"a caption says {w!r} before the names' line" for w in tl.HIDDEN if re.search(rf"\b{w}\b", early)]
    return dict(status="FAIL" if problems else "PASS", problems=problems, widest_px=round(widest), captions=len(rows))
