"""EP.59 thumbnail with words: a full-resolution frame of the glowing disc in the car's corner (render_vane_film.py) with
"WHY IS YOUR / DISC HOLLOW?" at the top, in the channel's caption font.

  python -m benchmarks.brake_vanes.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.13 * H), "WHY IS YOUR", int(128 * k), (255, 255, 255))
    _text(im, (W / 2, 0.22 * H), "DISC HOLLOW?", int(136 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
