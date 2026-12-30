"""EP.82. The film's Poly Haven assets: the files EP.74's highway and EP.79's garage floor pinned by SHA-256, fetched only when missing
(assets/polyhaven is not in git). Nothing new is downloaded for this film.

All are CC0 (https://polyhaven.com/license: "Our assets are all licensed as CC0"). No bpy here: CI and the tests import this alone.

  python -m benchmarks.lift_axle.lift_axle_assets"""

from __future__ import annotations

from benchmarks.synchronizer import sync_assets as GARAGE
from benchmarks.tanker_baffles import tanker_assets as ROAD

PH, LICENSE, SKY = ROAD.PH, ROAD.LICENSE, ROAD.SKY
# file under assets/polyhaven: SHA-256 (the sky, the road, its verge and the truck's metals; the garage's floor and wall)
PINS = {**ROAD.PINS, **{k: v for k, v in GARAGE.PINS.items() if "concrete_floor_worn_001" in k or "painted_plaster_wall" in k}}


def fetch() -> None:
    for rel, sha in PINS.items():
        ROAD._get(ROAD.url(rel), PH / rel, sha)


if __name__ == "__main__":
    fetch()
    print(f"{len(PINS)} assets in place under {PH}")
