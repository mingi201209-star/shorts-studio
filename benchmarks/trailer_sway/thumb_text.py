"""EP.64 thumbnail: a frame of the hook (shot A1: the camper slamming onto its side, the cherry sedan half over with it) rendered
without the edit layer, with "FLIPPED BY / ONE BOX" over the sky in the channel's caption font (one hero object, four words: the
playbook's thumbnail rule; lines 1 and 2 say it: "This trailer just flipped the car towing it. It all started with one heavy box in
the wrong spot."). Writes the photo without words too.

  python -m benchmarks.trailer_sway.thumb_text FRAME.png OUT_DIR [left,top,right,bottom]

The optional crop (shares of the frame, kept at 9:16 by its width) brings the rig closer; none by default."""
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
    p_photo, p_words = out_dir / "EP64-thumb-photo-1080x1920.png", out_dir / "EP64-thumb-1080x1920.png"
    im.save(p_photo)
    words = im.convert("RGBA")
    k = W / 1080
    _text(words, (W / 2, 0.11 * H), "FLIPPED BY", int(124 * k), (255, 255, 255))
    _text(words, (W / 2, 0.20 * H), "ONE BOX", int(176 * k), YELLOW)
    words.convert("RGB").save(p_words)
    return p_photo, p_words


if __name__ == "__main__":
    box = tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
    print(*compose(Path(sys.argv[1]), Path(sys.argv[2]), box))
