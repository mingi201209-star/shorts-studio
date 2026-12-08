"""EP.56 thumbnail with words: a full-resolution frame of the dots close against the sky (render_frit_film.py, shot A1-dots) with
"WHY THESE / BLACK DOTS?" over the sky, in the channel's caption font.

  python -m benchmarks.frit.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.15 * H), "WHY THESE", int(150 * k), (255, 255, 255))
    _text(im, (W / 2, 0.25 * H), "BLACK DOTS?", int(150 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
