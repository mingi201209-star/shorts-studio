"""EP.69 thumbnail: frame 0 of the hook (shot A1: the red car's front brake, its pads worn to the steel, sparks pouring out of the
caliper) rendered without the edit layer, with "WHY IT / SQUEALS" over the top of the picture in the channel's caption font (one hero
picture, two lines: the playbook's thumbnail rule). Writes the photo without words too.

  python -m benchmarks.brake_squeal.thumb_text FRAME.png OUT_DIR [left,top,right]

The optional crop (shares of the frame, kept at 9:16 by its width) brings the brake closer; none by default. Keep
top + (right - left) at 1.0 or less, or the crop runs past the frame's foot."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

from benchmarks.pedal.thumb_text import YELLOW, _text


def compose(frame: Path, out_dir: Path, crop: tuple[float, float, float] | None = None) -> tuple[Path, Path]:
    im = Image.open(frame).convert("RGB")
    W, H = im.size
    if crop is not None:
        x0, y0, x1 = crop[0] * W, crop[1] * H, crop[2] * W
        h = (x1 - x0) * H / W
        if y0 + h > H + 0.5:
            raise SystemExit(f"the crop runs {y0 + h - H:.0f} px past the frame's foot: keep top + (right - left) <= 1")
        im = im.crop((round(x0), round(y0), round(x1), round(y0 + h))).resize((W, H), Image.LANCZOS)
    out_dir.mkdir(parents=True, exist_ok=True)
    p_photo, p_words = out_dir / "EP69-thumb-photo-1080x1920.png", out_dir / "EP69-thumb-1080x1920.png"
    im.save(p_photo)
    words = im.convert("RGBA")
    k = W / 1080
    _text(words, (W / 2, 0.11 * H), "WHY IT", int(176 * k), (255, 255, 255))
    _text(words, (W / 2, 0.20 * H), "SQUEALS", int(176 * k), YELLOW)
    words.convert("RGB").save(p_words)
    return p_photo, p_words


if __name__ == "__main__":
    box = tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
    print(*compose(Path(sys.argv[1]), Path(sys.argv[2]), box))
