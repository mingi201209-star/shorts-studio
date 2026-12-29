"""EP.81. The film's Poly Haven assets, each pinned by SHA-256 and fetched only when missing (assets/polyhaven is not in git).

All are CC0 (https://polyhaven.com/license: "Our assets are all licensed as CC0"). No bpy here: CI and the tests import this alone. The files are
ones EP.74 and EP.79 pinned: the sky, the garage's floor, wall and metals, and the highway with its verge; nothing new is downloaded for this film.

  python -m benchmarks.jake_brake.jake_brake_assets"""

from __future__ import annotations

import hashlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PH = Path(__file__).resolve().parents[2] / "assets/polyhaven"
LICENSE = "CC0 1.0 (https://polyhaven.com/license)"
BASE = "https://dl.polyhaven.org/file/ph-assets"
AGENT = "Mozilla/5.0 (compatible; asset-fetch/1.0)"  # a generic client name
SKY = "kloofendal_48d_partly_cloudy_puresky"
# file under assets/polyhaven: SHA-256
PINS = {
    "kloofendal_48d_partly_cloudy_puresky_4k.exr": "c63773fc7392f0fcac48edc48e1fd72afd79b1e1033c9618c7b0dc3f19313a16",
    "tex/concrete_floor_worn_001_diff_2k.jpg": "e29b45cdcd6d02fae3c087c456196ffa750779a9b62e7071aa3831dc322a0cc4",
    "tex/concrete_floor_worn_001_nor_gl_2k.jpg": "3b782137e34d63fd59b2e92b4e27b2ee4d082caf9dd23f00dc7ab4da5513daef",
    "tex/concrete_floor_worn_001_rough_2k.jpg": "b904992f0d75da2c41edf832bbb838622cca076f48f7913065a152c3b640690e",
    "tex/painted_plaster_wall_diff_2k.jpg": "6fd812ed8dd5be1873c29aeef38ce9bf1fb30a22c6d4b3a12db725e98c26a1be",
    "tex/blue_metal_plate_nor_gl_2k.jpg": "4cd3069a918cf891295b369b26f47c0a0631c634d0fd1006b6b7412a8f2b3550",
    "tex/blue_metal_plate_rough_2k.jpg": "dd1726d8217fe4f6c3947cb20700d51774a0773e9abaeb4120769c8f6fce1d69",
    "tex/rusty_metal_04_diff_2k.jpg": "dc17baa7c113af0a8db59a7166dbebd1d8bc842e69b1f07b89d9e90531ebbd22",
    "tex/rusty_metal_04_rough_2k.jpg": "b59cb33b478c70404b14294e39979c7a12db25e8f7fac3688cf665fcb0fdd19d",
    "tex/rust_coarse_01_diff_2k.jpg": "5b8801674fa53ff1b6f7853300f50aa7a1b31e69278554803bd957fe9fa7e392",
    "tex/rust_coarse_01_nor_gl_2k.jpg": "495d3c87da059827ffaf49dae59f967cb3e0b187f4426ab0a47088c3fa83e50b",
    "tex/rust_coarse_01_rough_2k.jpg": "652eaa2e668c4d24b038716e01c460e6614429634f67ddbcd7f9593296a24885",
    "tex/asphalt_02_diff_2k.jpg": "28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c",
    "tex/asphalt_02_nor_gl_2k.jpg": "ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21",
    "tex/asphalt_02_rough_2k.jpg": "b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c",
    "tex/worn_asphalt_diff_2k.jpg": "8313d3f8d25515d6ef0be59d461cdeb0feb484694eae385711ecf688c0afa4de",
    "tex/gravel_floor_02_diff_2k.jpg": "27c8953655dd2f289106106bb2c2c4845f77152bf1621b3d7091bd43b5083ffc",
    "tex/withered_grass_diff_2k.jpg": "0cf0fca68cbf4277199a2b9b7b3a8013357e4087247b1367f86d4a53b4fafa7e",
    "tex/withered_grass_nor_gl_2k.jpg": "5fd42baf06224086cb9afcb2f7a3b9f26feddd719bf1f9aed65ec49c586e7ff9",
    "tex/sparse_grass_diff_2k.jpg": "3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac",
    "tex/sparse_grass_nor_gl_2k.jpg": "5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b",
    "tex/metal_plate_diff_2k.jpg": "864c9a653acd1f5034c9bbe7f955b18cc9687a81bbdfa805e7a2319939676910",
    "tex/metal_plate_nor_gl_2k.jpg": "146f8c00874a584bcc4a184643e72f160da2a7568d469198e02b26c9ff93cf43",
    "tex/metal_plate_rough_2k.jpg": "3cdc139df4ec5b304dd986278c1fb026c67c42e6623f0ee5caa7f373d51c7bef",
    "tex/rusty_metal_02_diff_2k.jpg": "4c887dd400ed8a5964377c65e20654262307d6888443eae85feb80cc6e72287a",
    "tex/rusty_metal_02_nor_gl_2k.jpg": "a7aa9c3e4b6859c723c8e9dc5b96d7ed6eed863271358a91641c727555da75ce",
    "tex/rusty_metal_02_rough_2k.jpg": "1d0748dfe7754d8b18c1dea5a2dff2da30848787d35abeb916c34b804decca3a",
    "tex/rubber_tiles_diff_2k.jpg": "a14ed9c9b8235a71ce2d7d0d5d0d949a07b8e895d2b78cb3589a6c755bd95215",
    "tex/rubber_tiles_nor_gl_2k.jpg": "27b1e34b797cf4f8ccbfa8fba1736b0ec6d9e0e14522c095b68fe16d483f2aa5",
    "tex/rubber_tiles_rough_2k.jpg": "5679ff2440d15093bd60df56460199f3b31cdee14bb7bf1983be3af8b8fa60c2",
}


def url(rel: str) -> str:
    if rel.endswith(".exr"):
        return f"{BASE}/HDRIs/exr/4k/{rel}"
    name = Path(rel).name
    tex = next(name[: -len(k)] for k in ("_diff_2k.jpg", "_nor_gl_2k.jpg", "_rough_2k.jpg") if name.endswith(k))
    return f"{BASE}/Textures/jpg/2k/{tex}/{name}"


def _get(address: str, dst: Path, sha: str) -> Path:
    if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == sha:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(address, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != sha:
        raise SystemExit(f"{dst.name} does not match its pinned hash")
    dst.write_bytes(data)
    return dst


def fetch() -> None:
    with ThreadPoolExecutor(4) as pool:
        for job in [pool.submit(_get, url(rel), PH / rel, sha) for rel, sha in PINS.items()]:
            job.result()


if __name__ == "__main__":
    fetch()
    print(f"{len(PINS)} assets in place under {PH}")
