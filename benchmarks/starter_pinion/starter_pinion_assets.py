"""EP.83. The film's Poly Haven assets, each pinned by SHA-256 and fetched only when missing (assets/polyhaven is not in git).

All are CC0 (https://polyhaven.com/license: "Our assets are all licensed as CC0"). No bpy here: CI and the tests import this alone. The sky
and the metal scans are the files EP.79 pinned (the car's and the driveway's older materials read them); the driveway's asphalt is the one
EP.74 pinned, its lawn too.

  python -m benchmarks.starter_pinion.starter_pinion_assets"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

PH = Path(__file__).resolve().parents[2] / "assets/polyhaven"
LICENSE = "CC0 1.0 (https://polyhaven.com/license)"
BASE = "https://dl.polyhaven.org/file/ph-assets"
SKY = "kloofendal_48d_partly_cloudy_puresky"
AGENT = "asset-fetch/1.0"  # (nothing about who asks)
# file under assets/polyhaven: SHA-256
PINS = {
    "kloofendal_48d_partly_cloudy_puresky_4k.exr": "c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16",
    "tex/asphalt_02_diff_2k.jpg": "28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c",
    "tex/asphalt_02_nor_gl_2k.jpg": "ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21",
    "tex/asphalt_02_rough_2k.jpg": "b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c",
    "tex/withered_grass_diff_2k.jpg": "0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e",
    "tex/withered_grass_nor_gl_2k.jpg": "5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9",
    "tex/painted_plaster_wall_diff_2k.jpg": "6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be",
    "tex/blue_metal_plate_nor_gl_2k.jpg": "4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550",
    "tex/blue_metal_plate_rough_2k.jpg": "dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69",
}


def url(rel: str) -> str:
    if rel.endswith(".exr"):
        return f"{BASE}/HDRIs/exr/4k/{rel}"
    name = Path(rel).name
    tex = next(name[: -len(k)] for k in ("_diff_2k.jpg", "_nor_gl_2k.jpg", "_rough_2k.jpg") if name.endswith(k))
    return f"{BASE}/Textures/jpg/2k/{tex}/{name}"


def _get(url: str, dst: Path, sha: str) -> Path:
    """As doorhandle/door_real._get, which needs Blender to import."""
    if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == sha:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=300) as r:
        dst.write_bytes(r.read())
    if hashlib.sha256(dst.read_bytes()).hexdigest() != sha:
        dst.unlink()
        raise SystemExit(f"{dst.name} does not match its pinned hash")
    return dst


def fetch() -> None:
    for rel, sha in PINS.items():
        _get(url(rel), PH / rel, sha)


if __name__ == "__main__":
    fetch()
    print(f"{len(PINS)} assets in place under {PH}")
