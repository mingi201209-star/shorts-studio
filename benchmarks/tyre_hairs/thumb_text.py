"""EP.57 thumbnail with words: a full-resolution frame of the hairs on the tread against the low sun (render_hair_film.py, shot
A0-hook) with "WHY THE / RUBBER HAIRS?" over the sky, in the channel's caption font.

  python -m benchmarks.tyre_hairs.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.15 * H), "WHY THE", int(150 * k), (255, 255, 255))
    _text(im, (W / 2, 0.25 * H), "RUBBER HAIRS?", int(132 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
