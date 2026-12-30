"""EP.82. Frame zero, clean and with the thumbnail's question. (The part's own name is the film's payoff, so it is not on the thumbnail.)"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text

WORDS = (("WHY IS IT", 0.10, (255, 255, 255)), ("IN THE AIR?", 0.185, YELLOW))  # (text, where its middle stands down the picture, colour)


def compose(
    frame: Path, out_dir: Path, crop: tuple[float, float, float] | None = None
) -> tuple[Path, Path]:
    im = Image.open(frame).convert("RGB")
    im = im.resize((1080, 1920), Image.LANCZOS)
    W, H = im.size
    if crop is not None:
        x0, y0, x1 = crop[0] * W, crop[1] * H, crop[2] * W
        h = (x1 - x0) * H / W
        if y0 + h > H + 0.5:
            raise SystemExit(
                f"the crop runs {y0 + h - H:.0f} px past the frame's foot: keep top + (right - left) <= 1"
            )
        im = im.crop((round(x0), round(y0), round(x1), round(y0 + h))).resize((W, H), Image.LANCZOS)
    out_dir.mkdir(parents=True, exist_ok=True)
    p_photo, p_words = (
        out_dir / "EP82-thumb-photo-1080x1920.png",
        out_dir / "EP82-thumb-1080x1920.png",
    )
    im.save(p_photo)
    words = im.convert("RGBA")
    for text, at, colour in WORDS:
        _text(words, (W / 2, at * H), text, int(132 * W / 1080), colour)
    words.convert("RGB").save(p_words)
    return p_photo, p_words


if __name__ == "__main__":
    box = tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
    print(*compose(Path(sys.argv[1]), Path(sys.argv[2]), box))
