"""EP.62 thumbnail: frame 12 of the film (shot A1: the dual pair leaving the trailer, the outer wheel at the top of its hop),
rendered on its own at 1080x1920 with 32 samples (the stills request, run 48922244485), closer in (the middle three quarters,
scaled back to 1080x1920: the wheels were a third of the picture's width), with "HELD ON BY / 10 NUTS" over the trailer's side in
the channel's caption font (one hero object and four words, the playbook's thumbnail rule; line 1 says it: "All that held them
on? Ten nuts."). Writes the photo without words too.

  python -m benchmarks.wheel_off.thumb_text FRAME_00012.png OUT_DIR"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text

CROP = (0.139, 0.156, 0.889, 0.906)          # left, top, right, bottom as shares of the frame (9:16 kept)


def compose(frame: Path, out_dir: Path) -> tuple[Path, Path]:
    im = Image.open(frame).convert("RGB")
    W, H = im.size
    box = (round(CROP[0] * W), round(CROP[1] * H), round(CROP[2] * W), round(CROP[3] * H))
    photo = im.crop(box).resize((W, H), Image.LANCZOS)
    out_dir.mkdir(parents=True, exist_ok=True)
    p_photo, p_words = out_dir / "EP62-thumb-photo-1080x1920.png", out_dir / "EP62-thumb-1080x1920.png"
    photo.save(p_photo)
    words = photo.convert("RGBA")
    k = W / 1080
    _text(words, (W / 2, 0.11 * H), "HELD ON BY", int(124 * k), (255, 255, 255))
    _text(words, (W / 2, 0.20 * H), "10 NUTS", int(176 * k), YELLOW)
    words.convert("RGB").save(p_words)
    return p_photo, p_words


if __name__ == "__main__":
    print(*compose(Path(sys.argv[1]), Path(sys.argv[2])))
