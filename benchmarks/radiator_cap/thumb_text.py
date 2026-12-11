"""EP.61 thumbnail with words: a full-resolution frame of the geyser over the open hood (render_cap_film.py, shot A1) with
"WHY THE / GEYSER?" at the top (the film's opening card), in the channel's caption font.

  python -m benchmarks.radiator_cap.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.13 * H), "WHY THE", int(136 * k), (255, 255, 255))
    _text(im, (W / 2, 0.22 * H), "GEYSER?", int(150 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
