"""Long-form graphics layer (PIL): the words and numbers long-form explainers put on the picture (labels on parts, live readouts,
chapter titles, counts, a credit on real footage), drawn over the composed frames in one consistent look: the channel's caption font
(Inter Display Black), white on a dark translucent panel, one orange accent, short fades. Shorts keep their "captions only" rule; the
long-form narration's captions go in the .srt, never on the picture.

Every element is a dict; times are seconds into the shot ("t0", "t1"; t1 None = the shot's end); positions are fractions of the frame.
  {"type": "label", "text": "Heat shield", "at": (x, y), "box": (x, y)}       a callout with a leader line to the point `at`
  {"type": "hud", "mph": (a, b), "alt_ft": (a, b)}                           speed and altitude readouts, easing from a to b
  {"type": "count", "value": 103, "caption": "..."}                          a big number counting up, with a caption
  {"type": "compare", "left": ("ARTEMIS I", "103"), "right": ("ARTEMIS II", "9"), "caption": "..."}
  {"type": "stat", "big": "x2", "small": "..."}                              one big figure with a line under it
  {"type": "credit", "text": "Footage: NASA"}                                 small, bottom right
  {"type": "chapter", "n": 3, "title": "Hitting the air"}                   a chapter card (drawn by the assembler at chapter starts)"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parents[2] / "assets/fonts/InterDisplay-Black.otf"
ACCENT = (255, 122, 26)
WHITE = (255, 255, 255)
PANEL = (8, 10, 14)


@lru_cache(maxsize=32)
def font(size: int):
    return ImageFont.truetype(str(FONT), size)


def _alpha(t: float, t0: float, t1: float, fade: float = 0.3) -> float:
    if t < t0 or t > t1:
        return 0.0
    return max(0.0, min(1.0, (t - t0) / fade, (t1 - t) / fade))


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def _panel(layer: Image.Image, box, a: float, radius: int = 14, opacity: int = 150):
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=(*PANEL, int(opacity * a)))


def _text(layer, xy, s, size, a, fill=WHITE, anchor="la", spacing=0):
    d = ImageDraw.Draw(layer)
    if spacing:
        x, y = xy
        f = font(size)
        total = sum(f.getlength(ch) for ch in s) + spacing * (len(s) - 1)
        if anchor.startswith("m"):
            x -= total / 2
        for ch in s:
            d.text((x, y), ch, font=f, fill=(*fill, int(255 * a)), anchor="l" + anchor[1])
            x += f.getlength(ch) + spacing
        return
    d.text(xy, s, font=font(size), fill=(*fill, int(255 * a)), anchor=anchor)


def _fmt(v: float) -> str:
    return f"{int(round(v)):,}"


def draw(img: Image.Image, elements: list[dict], t: float, shot_len: float) -> Image.Image:
    """The frame with the shot's elements drawn for time t into the shot."""
    if not elements:
        return img
    W, H = img.size
    s = H / 1080.0
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for e in elements:
        t0 = e.get("t0", 0.25)
        t1 = e.get("t1") if e.get("t1") is not None else shot_len - 0.15
        a = _alpha(t, t0, t1)
        if a <= 0:
            continue
        kind = e["type"]
        if kind == "label":
            ax, ay = e["at"][0] * W, e["at"][1] * H
            bx, by = e["box"][0] * W, e["box"][1] * H
            size = int(34 * s)
            tw = font(size).getlength(e["text"])
            pad = 16 * s
            left = bx if bx >= ax else bx - tw - 2 * pad
            box = (left, by - size / 2 - pad * 0.8, left + tw + 2 * pad, by + size / 2 + pad * 0.8)
            grow = _ease((t - t0) / 0.45)
            d = ImageDraw.Draw(layer)
            ex = ax + (((box[0] if bx >= ax else box[2]) - ax) * grow)
            ey = ay + ((by - ay) * grow)
            d.line([(ax, ay), (ex, ey)], fill=(*WHITE, int(230 * a)), width=max(2, int(3 * s)))
            r = 7 * s
            d.ellipse((ax - r, ay - r, ax + r, ay + r), fill=(*ACCENT, int(255 * a)))
            if grow > 0.95:
                _panel(layer, box, a)
                d.rectangle((box[0], box[1], box[0] + 5 * s, box[3]), fill=(*ACCENT, int(255 * a)))
                _text(layer, (box[0] + pad + 4 * s, by), e["text"], size, a, anchor="lm")
        elif kind == "hud":
            u = _ease((t - t0) / max(0.1, t1 - t0))
            rows = []
            if "mph" in e:
                rows.append(("SPEED", _fmt(e["mph"][0] + (e["mph"][1] - e["mph"][0]) * u) + " mph"))
            if "alt_ft" in e:
                rows.append(("ALTITUDE", _fmt(e["alt_ft"][0] + (e["alt_ft"][1] - e["alt_ft"][0]) * u) + " ft"))
            x, y = 70 * s, H - 70 * s - len(rows) * 62 * s
            _panel(layer, (x - 22 * s, y - 20 * s, x + 470 * s, y + len(rows) * 62 * s + 6 * s), a, opacity=135)
            for k, (lab, val) in enumerate(rows):
                _text(layer, (x, y + k * 62 * s), lab, int(22 * s), a, fill=ACCENT, spacing=int(3 * s))
                _text(layer, (x, y + k * 62 * s + 24 * s), val, int(34 * s), a)
        elif kind == "count":
            u = _ease((t - t0) / 1.6)
            v = int(round(e.get("from", 0) + (e["value"] - e.get("from", 0)) * u))
            cx, cy = e.get("pos", (0.5, 0.42))
            _text(layer, (cx * W, cy * H), str(v), int(190 * s), a, anchor="mm")
            if e.get("caption"):
                _text(layer, (cx * W, cy * H + 130 * s), e["caption"].upper(), int(30 * s), a, fill=ACCENT, anchor="mm", spacing=int(3 * s))
        elif kind == "compare":
            for side, (name, val) in (("l", e["left"]), ("r", e["right"])):
                cx = W * (0.27 if side == "l" else 0.73)
                _text(layer, (cx, H * 0.2), name, int(36 * s), a, fill=ACCENT, anchor="mm", spacing=int(4 * s))
                _text(layer, (cx, H * 0.2 + 120 * s), val, int(150 * s), a, anchor="mm")
            if e.get("caption"):
                _text(layer, (W / 2, H * 0.9), e["caption"].upper(), int(28 * s), a, anchor="mm", spacing=int(3 * s))
        elif kind == "stat":
            cx, cy = e.get("pos", (0.5, 0.4))
            _text(layer, (cx * W, cy * H), e["big"], int(170 * s), a, anchor="mm")
            _text(layer, (cx * W, cy * H + 120 * s), e["small"].upper(), int(30 * s), a, fill=ACCENT, anchor="mm", spacing=int(3 * s))
        elif kind == "title":                                        # the film's title card: wrapped to two lines if needed
            shade = Image.new("RGBA", img.size, (0, 0, 0, int(120 * a)))
            layer = Image.alpha_composite(shade, layer)
            size = int(92 * s)
            words, lines, cur = e["title"].upper().split(), [], ""
            for w in words:
                trial = (cur + " " + w).strip()
                if font(size).getlength(trial) > W * 0.8 and cur:
                    lines.append(cur)
                    cur = w
                else:
                    cur = trial
            lines.append(cur)
            y = H * 0.5 - (len(lines) - 1) * size * 0.6
            for k, ln in enumerate(lines):
                _text(layer, (W / 2, y + k * size * 1.1), ln, size, a, anchor="mm")
            if e.get("small"):
                _text(layer, (W / 2, y + len(lines) * size * 1.1 + 10 * s), e["small"].upper(), int(28 * s), a, fill=ACCENT, anchor="mm", spacing=int(5 * s))
        elif kind == "credit":
            size = int(22 * s)
            tw = font(size).getlength(e["text"])
            x1, y1 = W - 40 * s, H - 36 * s
            _panel(layer, (x1 - tw - 28 * s, y1 - size - 14 * s, x1, y1), a, radius=8, opacity=120)
            _text(layer, (x1 - 14 * s, y1 - 7 * s), e["text"], size, a * 0.9, anchor="rs")
        elif kind == "chapter":
            u = _ease((t - t0) / 0.6)
            shade = Image.new("RGBA", img.size, (0, 0, 0, int(110 * a)))
            layer = Image.alpha_composite(shade, layer)
            _text(layer, (W / 2, H * 0.43), f"PART {e['n']}", int(30 * s), a, fill=ACCENT, anchor="mm", spacing=int(8 * s))
            d = ImageDraw.Draw(layer)
            half = 90 * s * u
            d.line([(W / 2 - half, H * 0.47), (W / 2 + half, H * 0.47)], fill=(*ACCENT, int(255 * a)), width=max(2, int(3 * s)))
            _text(layer, (W / 2, H * 0.55), e["title"], int(84 * s), a, anchor="mm")
    shadow = layer.split()[3].filter(ImageFilter.GaussianBlur(6 * s))
    base = img.convert("RGBA")
    base = Image.alpha_composite(base, Image.merge("RGBA", (Image.new("L", img.size, 0),) * 3 + (shadow.point(lambda v: int(v * 0.35)),)))
    return Image.alpha_composite(base, layer).convert("RGB")
