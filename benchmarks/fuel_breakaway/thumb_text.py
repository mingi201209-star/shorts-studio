"""EP.60 thumbnail with words: a full-resolution frame of the hose snapping as the car pulls away (render_fuel_film.py) with
"BUILT TO / BREAK?" at the top, in the channel's caption font.

  python -m benchmarks.fuel_breakaway.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.13 * H), "BUILT TO", int(136 * k), (255, 255, 255))
    _text(im, (W / 2, 0.22 * H), "BREAK?", int(150 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
