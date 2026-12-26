"""EP.76. The film's Poly Haven assets, each pinned by SHA-256 and fetched only when missing (assets/polyhaven is not in git).

All are CC0 (https://polyhaven.com/license: "Our assets are all licensed as CC0"). No bpy here: CI and the tests import this alone. The files and their
hashes are the ones EP.74 pinned: one sky, asphalt, brushed plate and three rust scans.

  python -m benchmarks.turbocharger.turbo_assets"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

PH = Path(__file__).resolve().parents[2] / "assets/polyhaven"
LICENSE = "CC0 1.0 (https://polyhaven.com/license)"
BASE = "https://dl.polyhaven.org/file/ph-assets"
SKY = "kloofendal_48d_partly_cloudy_puresky"
# file under assets/polyhaven: SHA-256
PINS = {
    "kloofendal_48d_partly_cloudy_puresky_4k.exr": "c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16",
    "tex/asphalt_02_diff_2k.jpg": "28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c",
    "tex/asphalt_02_nor_gl_2k.jpg": "ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21",
    "tex/asphalt_02_rough_2k.jpg": "b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c",
    "tex/blue_metal_plate_nor_gl_2k.jpg": "4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550",
    "tex/blue_metal_plate_rough_2k.jpg": "dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69",
    "tex/rusty_metal_02_diff_2k.jpg": "4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a",
    "tex/rusty_metal_02_nor_gl_2k.jpg": "a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce",
    "tex/rusty_metal_02_rough_2k.jpg": "1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a",
    "tex/rusty_metal_04_diff_2k.jpg": "dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22",
    "tex/rusty_metal_04_rough_2k.jpg": "b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d",
    "tex/rust_coarse_01_diff_2k.jpg": "5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392",
    "tex/rust_coarse_01_nor_gl_2k.jpg": "495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b",
    "tex/rust_coarse_01_rough_2k.jpg": "652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885",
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
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-studio-render/1.0"})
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
