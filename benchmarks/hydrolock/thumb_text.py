"""EP.63 thumbnail: a frame of the hook (shot A1: the car ploughing into the flood, the thrown water round its nose) rendered without
the edit layer, with "KILLED BY / 1/4 CUP" over the sky in the channel's caption font (one hero object and four words, one of them a
number: the playbook's thumbnail rule; line 1 says it: "Less than a quarter cup of water just killed this engine"). Writes the photo
without words too.

  python -m benchmarks.hydrolock.thumb_text FRAME.png OUT_DIR [left,top,right,bottom]

The optional crop (shares of the frame, kept at 9:16 by its width) brings the car and its splash closer; none by default."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(frame: Path, out_dir: Path, crop: tuple[float, float, float, float] | None = None) -> tuple[Path, Path]:
    im = Image.open(frame).convert("RGB")
    W, H = im.size
    if crop is not None:
        x0, y0, x1 = crop[0] * W, crop[1] * H, crop[2] * W
        h = (x1 - x0) * H / W                                       # 9:16 kept: the crop's height follows its width
        im = im.crop((round(x0), round(y0), round(x1), round(y0 + h))).resize((W, H), Image.LANCZOS)
    out_dir.mkdir(parents=True, exist_ok=True)
    p_photo, p_words = out_dir / "EP63-thumb-photo-1080x1920.png", out_dir / "EP63-thumb-1080x1920.png"
    im.save(p_photo)
    words = im.convert("RGBA")
    k = W / 1080
    _text(words, (W / 2, 0.11 * H), "KILLED BY", int(124 * k), (255, 255, 255))
    _text(words, (W / 2, 0.20 * H), "1/4 CUP", int(176 * k), YELLOW)
    words.convert("RGB").save(p_words)
    return p_photo, p_words


if __name__ == "__main__":
    box = tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
    print(*compose(Path(sys.argv[1]), Path(sys.argv[2]), box))
