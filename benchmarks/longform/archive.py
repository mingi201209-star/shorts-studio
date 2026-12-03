"""Long-form archive layer: real footage and photos (NASA's public-domain media) cut into a film beside the rendered shots.

An asset is pinned by URL and SHA-256 and fetched on demand (never committed); a clip is a window of an asset (a start time and a
speed for video, a slow push-in for a photo) and a crop that keeps slates, burned-in timestamps and logos out of the picture.
frames() writes the clip's frames at the film's size and rate, named by film frame like the renderers' frames.
NASA media guidelines: NASA content is generally not copyrighted; credit "NASA"; NASA's insignia must not imply endorsement (the crops
avoid them where they are not part of the hardware in the picture)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

W, H, FPS = 1920, 1080, 24


def fetch(asset: dict, cache: Path) -> Path:
    """The asset's file in the cache, downloaded if missing; refused unless its SHA-256 matches the pin."""
    cache.mkdir(parents=True, exist_ok=True)
    p = cache / asset["file"]
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != asset["sha256"]:
        tmp = p.with_suffix(p.suffix + ".part")
        with urllib.request.urlopen(asset["url"], timeout=600) as r, open(tmp, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        tmp.rename(p)
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != asset["sha256"]:
        raise SystemExit(f"{asset['file']}: sha256 {got} does not match the pin")
    return p


def _crop_px(size: tuple[int, int], crop: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """crop = (x0, y0, x1, y1) as fractions; widened or narrowed about its centre to exactly 16:9."""
    w, h = size
    x0, y0, x1, y1 = crop[0] * w, crop[1] * h, crop[2] * w, crop[3] * h
    cw, ch = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if cw / ch > 16 / 9:
        cw = ch * 16 / 9
    else:
        ch = cw * 9 / 16
    x0 = min(max(0.0, cx - cw / 2), w - cw)
    y0 = min(max(0.0, cy - ch / 2), h - ch)
    return int(round(x0)), int(round(y0)), int(round(cw)) // 2 * 2, int(round(ch)) // 2 * 2


def _probe_size(path: Path) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    return int(s["width"]), int(s["height"])


def _blend_repeats(paths: list[Path], thr: float = 0.03) -> int:
    """A frame the source repeats (a duplicated frame in NASA's file shows as a hitch at 24 fps) becomes the mix of its neighbours.
    thr: mean gray change (0..255) on a 240x135 copy, the same scale the smoothness gate measures at."""
    import numpy as np
    from PIL import Image
    small = [np.asarray(Image.open(p).convert("L").resize((240, 135)), dtype=np.float32) for p in paths]
    fixed = 0
    for k in range(1, len(paths) - 1):
        if np.abs(small[k] - small[k - 1]).mean() < thr and np.abs(small[k + 1] - small[k]).mean() >= thr:
            a = np.asarray(Image.open(paths[k - 1]).convert("RGB"), dtype=np.float32)
            b = np.asarray(Image.open(paths[k + 1]).convert("RGB"), dtype=np.float32)
            Image.fromarray(((a + b) / 2).round().astype(np.uint8)).save(paths[k], quality=94)
            small[k] = (small[k - 1] + small[k + 1]) / 2
            fixed += 1
    return fixed


def frames(clip: dict, asset_path: Path, out: Path, first_frame: int, n: int, grade: str = "eq=contrast=1.06:saturation=1.08") -> list[Path]:
    """Writes n frames (frame_{first_frame + k:05d}.jpg, k = 0..n-1) of the clip at 1920x1080, 24 fps."""
    out.mkdir(parents=True, exist_ok=True)
    if clip["kind"] == "video":
        x, y, cw, ch = _crop_px(_probe_size(asset_path), clip.get("crop", (0, 0, 1, 1)))
        speed = clip.get("speed", 1.0)
        z0, z1 = clip.get("zoom", (1.0, 1.0))
        vf = [f"setpts=PTS/{speed}", f"fps={FPS}", f"crop={cw}:{ch}:{x}:{y}", f"scale={W}:{H}:flags=lanczos"]
        if (z0, z1) != (1.0, 1.0):                                   # a slow push-in on the footage
            vf.append(f"zoompan=z='{z0}+({z1}-{z0})*on/{max(1, n - 1)}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS}")
        vf.append(grade)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{clip['start']}", "-i", str(asset_path), "-vf", ",".join(vf), "-frames:v", str(n),
                        "-start_number", str(first_frame), "-q:v", "2", str(out / "frame_%05d.jpg")], check=True)
        got = [out / f"frame_{first_frame + k:05d}.jpg" for k in range(n)]
        missing = [p for p in got if not p.exists()]
        if missing:
            raise SystemExit(f"clip {clip['asset']}@{clip['start']}: {len(missing)} of {n} frames missing (the source is too short)")
        _blend_repeats(got)
        return got
    from PIL import Image
    im = Image.open(asset_path).convert("RGB")
    x, y, cw, ch = _crop_px(im.size, clip.get("crop", (0, 0, 1, 1)))
    z0, z1 = clip.get("zoom", (1.0, 1.08))
    fx, fy = clip.get("focus", (0.5, 0.5))                           # where the push-in heads, in the crop's fractions
    paths = []
    for k in range(n):
        u = k / max(1, n - 1)
        u = 0.7 * u + 0.3 * (0.5 - 0.5 * __import__("math").cos(__import__("math").pi * u))   # eases, but never comes to rest (no held frames)
        z = z0 + (z1 - z0) * u
        w2, h2 = cw / z, ch / z
        cx = x + cw / 2 + (fx - 0.5) * (cw - w2)
        cy = y + ch / 2 + (fy - 0.5) * (ch - h2)
        box = (cx - w2 / 2, cy - h2 / 2, cx + w2 / 2, cy + h2 / 2)
        fr = im.resize((W, H), Image.LANCZOS, box=box)
        p = out / f"frame_{first_frame + k:05d}.jpg"
        fr.save(p, quality=94)
        paths.append(p)
    return paths


def audio(clip: dict, asset_path: Path, seconds: float, sr: int = 48_000):
    """The clip's own sound (mono, float), or silence for a photo."""
    import numpy as np
    n = int(round(seconds * sr))
    if clip["kind"] != "video":
        return np.zeros(n)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{clip['start']}", "-i", str(asset_path), "-t", f"{seconds * clip.get('speed', 1.0)}",
                          "-af", f"atempo={min(2.0, max(0.5, clip.get('speed', 1.0)))}", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    out = np.zeros(n)
    out[:min(n, len(a))] = a[:n]
    return out
