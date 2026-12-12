"""EP.62 thumbnail with words: a full-resolution frame of the dual pair leaving the trailer, the outer wheel at the top of its hop
(render_wheel_film.py, shot A1), with "HELD ON BY / 10 NUTS" over the sky, in the channel's caption font (one hero object and four
words, the playbook's thumbnail rule; line 1 says it: "All that held them on? Ten nuts.").

  python -m benchmarks.wheel_off.thumb_text PHOTO.png OUT.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(photo: Path, out: Path) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    _text(im, (W / 2, 0.11 * H), "HELD ON BY", int(124 * k), (255, 255, 255))
    _text(im, (W / 2, 0.20 * H), "10 NUTS", int(176 * k), YELLOW)
    im.convert("RGB").save(out)


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
