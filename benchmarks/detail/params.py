"""Shared detail assets for EP.81+ (2026-12-29): the numbers and the pure checks, with no Blender import so that the tests can run them.

geom.py builds the parts from these numbers, look.py the materials, props.py the garage. The level C reviews of EP.77-EP.79 kept saying
"close, not there" of the same things: castings too smooth, sawn faces without a saw's mark or with scratches like curly hair, a violet
temper band like tape, bolts that are plain prisms, plain boxes and drums in the garage (docs/detail-assets.md, section 1).

Lengths are a PART's own millimetres everywhere in this package (a field that is one ends in _mm). A renderer draws its parts SCALE times
as large (EP.76's convention), so a material has to know how many metres of object space one part millimetre takes: UNIT, look.py's
`unit`. A prop drawn at its real size has unit = MM.

The sizes are the usual metric ones, rounded. Illustrative, not one maker's part."""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, fields

import numpy as np

SCALE = 2.5
MM = 0.001
UNIT = MM * SCALE  # metres of object space a part millimetre takes
LIFT = 0.02  # mm: seated faces stand this far apart (touching, never crossing), as turbo_geom.LIFT


# ---------------------------------------------------------------- what the lens can resolve


def px_per_mm(frame_mm: float, width_px: int = 1080) -> float:
    """Pixels a part millimetre takes when the picture is frame_mm of the part wide."""
    return width_px / frame_mm


def resolved(mm: float, frame_mm: float, width_px: int = 1080, least: float = 2.0) -> bool:
    """Whether a mark this wide is seen at all. Below about two pixels a groove is not detail: the denoiser wipes it (drawn() fades it out)."""
    return mm * px_per_mm(frame_mm, width_px) >= least


CLOSE_UP_MM = 90.0  # the part's width in a usual close-up (EP.79: a ring 90 mm across fills the picture)

# what a material reads from the scene while it renders (Blender's own names): the film gate's width, then what divides it
LENS = ("camera.data.sensor_width", "camera.data.lens", "render.resolution_x", "render.resolution_percentage")
DRAWN = (1.0, 2.6)  # pixels: a mark (a ring, a stroke, a dimple) narrower than the first is not drawn, one wider than the second is all there
DRAWN_HAIR = (0.7, 2.0)  # the same for a scratch, which stands alone


def pixel_mm(far_mm: float, lens_mm: float, width_px: int = 1080, gate_mm: float = 36.0) -> float:
    """How many millimetres one pixel covers at a distance (both in the part's own millimetres). look._Mat.pixel is this in nodes."""
    return far_mm * gate_mm / (lens_mm * width_px)


def drawn(mm: float, pixel: float, span=DRAWN) -> float:
    """0..1: how much of a mark this wide is still drawn when a pixel covers so many millimetres. look._Mat.drawn is this in nodes."""
    return 1.0 - smoothstep(1.0 / span[1], 1.0 / span[0], pixel / mm)


# ---------------------------------------------------------------- what the denoiser is told

# The denoiser is guided by each surface's own colour and normal. Under this roughness Cycles takes a metal for a mirror and hands on what is
# seen in it instead (measured in 5.0.1: 0.273 the mirrored, 0.274 its own; the square root of 0.075). A turned face whose marks carry its
# roughness back and forth over that edge comes out as broken dashes, like hair, at 14 samples and still at 64. So a material keeps to one side.
MIRROR = 0.274
MATT, POLISHED = 0.285, 0.262  # the least of a face with marks on it; the most of a mirror (a ball, a roller)


# ---------------------------------------------------------------- temper colours

# (how hot 0..1, the oxide film's colour on bright steel, linear RGB). Muted, as the channel's metals are.
TEMPER = (
    (0.00, (0.460, 0.460, 0.455)),  # bare steel
    (0.15, (0.590, 0.525, 0.385)),  # faint straw
    (0.29, (0.555, 0.405, 0.190)),  # straw
    (0.43, (0.335, 0.170, 0.085)),  # bronze
    (0.55, (0.185, 0.085, 0.100)),  # bronze going violet
    (0.65, (0.115, 0.075, 0.170)),  # violet
    (0.77, (0.062, 0.095, 0.210)),  # blue
    (0.89, (0.195, 0.265, 0.325)),  # pale blue
    (1.00, (0.400, 0.410, 0.410)),  # pale grey: the film is too thick to colour
)
TEMPER_NAMES = ("bare", "faint straw", "straw", "bronze", "red violet", "violet", "blue", "pale blue", "pale grey")
# degrees C at which the usual shop charts put them (the Navy's table for carbon steel up to purple, West Yorkshire Steel's from violet on).
# The alloy and the time in the heat move them; a film says "blue", not a temperature.
TEMPER_C = ((20.0, 0.0), (220.0, 0.15), (243.0, 0.29), (254.0, 0.43), (266.0, 0.55), (280.0, 0.65), (295.0, 0.77), (315.0, 0.89), (340.0, 1.0))


def smoothstep(a: float, b: float, v):
    u = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def temper_colour(t, stops=TEMPER):
    """Steel's temper colour at heat t (0..1): straw, bronze, violet, blue, pale grey, in the order it takes them on. A number gives one
    (r, g, b), an array an array of them."""
    x = np.array([s[0] for s in stops])
    c = np.array([s[1] for s in stops])
    v = np.clip(np.asarray(t, float), 0.0, 1.0)
    out = np.stack([np.interp(v, x, c[:, k]) for k in range(3)], -1)
    return tuple(float(q) for q in out) if out.ndim == 1 else out


def temper_at(celsius: float) -> float:
    """The heat t of temper_colour that a temperature gives."""
    return float(np.interp(celsius, *zip(*TEMPER_C)))


def broken_heat(t, big, fine, wander: float = 0.17, grain: float = 0.05):
    """The heat a point shows, from the smooth field t and two noises (0..1, 0.5 in the middle): big patches carry every colour's edge back
    and forth by `wander`, fine ones fray it by `grain`. Three even ramps on a smooth field drew EP.79's violet as a strip of tape
    (sync_set.temper). Cold steel stays bare: nothing moves at t = 0. look.tempered_steel builds the same sum in nodes."""
    t = np.asarray(t, float)
    free = smoothstep(0.0, HEAT_HOLD, t)
    return np.clip(t + free * (2.0 * wander * (np.asarray(big, float) - 0.5) + 2.0 * grain * (np.asarray(fine, float) - 0.5)), 0.0, 1.0)


HEAT_HOLD = 0.12  # below this heat the noises fade out


def profile_place(x, r, along, outward):
    """How far along a turned part's outline a point lies (mm, up to a constant for each straight piece): the way the tool went. x along the
    axis and r from it; along and outward: the face's normal in the same two directions. Along the axis on a cylinder, across on a face,
    down the slant on a cone, always a millimetre for a millimetre: the rings are as far apart on all three. look._Mat.turning is this in
    nodes. (EP.76's machined() stretched one noise along the object's x: rings on nothing, smears on every face.)"""
    return np.asarray(x) * outward - np.asarray(r) * along


# ---------------------------------------------------------------- materials: one row of numbers each


@dataclass(frozen=True)
class Cast:
    """A sand casting. Relief from three sizes (the pour's waves, the sand's grain, gas pits), rubbed bright on its outer edges, dirt inside."""

    tone: tuple = (0.150, 0.142, 0.135)
    rough: float = 0.55
    metallic: float = 0.85
    wave_mm: float = 13.0
    wave_deep_mm: float = 0.18
    grain_mm: float = 2.8  # the sand's lumps; finer sizes ride on them, down to a third of a millimetre
    grain_deep_mm: float = 0.13  # (0.19 looked like crumpled foil in EP.79's sun)
    pit_mm: float = 3.6  # how far apart the pits' cells are
    pit_share: float = 0.32  # the share of cells that have one
    pit_deep_mm: float = 0.16
    edge_mm: float = 1.2  # how far in from an edge hands and tools have rubbed it
    edge: float = 0.70
    edge_tone: tuple = (0.330, 0.320, 0.305)
    edge_rough: float = 0.34
    dirt_mm: float = 5.0  # how far out of a corner the dirt reaches
    dirt: float = 0.80
    dirt_tone: tuple = (0.026, 0.021, 0.017)
    rust: float = 0.14
    rust_tone: tuple = (0.150, 0.062, 0.028)
    scuff: float = 0.30


@dataclass(frozen=True)
class Turned:
    """A face from the lathe: rings round the part's own axis (feed marks), hair-fine grinding along them, a highlight drawn out across them."""

    tone: tuple = (0.560, 0.560, 0.565)
    rough: float = 0.30
    metallic: float = 1.0
    feed_mm: float = 0.55  # from one tool mark to the next
    feed_deep_mm: float = 0.010
    ring: float = 0.28  # how much lighter and darker the two sides of a tool mark are
    band_mm: float = 5.5  # the slow change from ring to ring, as the tool wears
    band: float = 0.19
    hair_mm: float = 0.24
    hair: float = 0.07
    aniso: float = 0.72
    smear_mm: float = 20.0  # a hand's oil
    smear: float = 0.09
    edge_mm: float = 0.5
    edge: float = 0.45
    dirt_mm: float = 3.0
    dirt: float = 0.45
    dirt_tone: tuple = (0.060, 0.052, 0.044)
    scuff: float = 0.20


@dataclass(frozen=True)
class Plated:
    """A pressed, rolled or forged part under zinc or black oxide: a bolt, a washer, a clamp, a spring. No tool has gone round it, so no rings:
    dull and bright in small clouds, faintly dimpled, rubbed through on its edges, oil in its corners."""

    tone: tuple = (0.300, 0.300, 0.295)
    rough: float = 0.20  # on a mirror's side of params.MIRROR, all of it: at 0.31 a bolt looks like white plastic
    metallic: float = 1.0
    cloud_mm: float = 3.2
    cloud: float = 0.24  # how far the clouds' sheen and tone go apart
    dimple_mm: float = 1.3
    dimple_deep_mm: float = 0.014
    film_mm: float = 7.5
    film: float = 0.42  # old oil dried on it, in patches
    film_tone: tuple = (0.150, 0.132, 0.106)
    edge_mm: float = 0.6
    edge: float = 0.60
    dirt_mm: float = 2.6
    dirt: float = 0.92
    dirt_tone: tuple = (0.045, 0.037, 0.030)
    scuff: float = 0.35


@dataclass(frozen=True)
class Tempered(Turned):
    """Turned steel that has been hot: temper colours whose edges wander."""

    tone: tuple = (0.460, 0.460, 0.455)
    rough: float = 0.30
    feed_deep_mm: float = 0.006
    ring: float = 0.18
    wander: float = 0.17
    grain: float = 0.05
    big_mm: float = 15.0
    fine_mm: float = 2.6
    scale: float = 0.22  # how much of the film has been rubbed or scaled off again, in spots


@dataclass(frozen=True)
class Yellow:
    """Brass or bronze after years in oil: a brown film, darker spots, tanned corners, edges rubbed bare."""

    tone: tuple = (0.610, 0.425, 0.180)
    rough: float = 0.30
    metallic: float = 1.0
    film_tone: tuple = (0.150, 0.082, 0.034)
    film: float = 0.90
    film_mm: float = 15.0
    tide: float = 0.55  # how much darker a stain's own edge is, where the oil dried last
    spot_tone: tuple = (0.080, 0.043, 0.021)
    spot: float = 0.75
    spot_mm: float = 2.8
    green_tone: tuple = (0.085, 0.130, 0.090)
    green: float = 0.10  # verdigris, only in the corners
    dirt_mm: float = 5.5
    dirt: float = 1.0
    dirt_tone: tuple = (0.040, 0.024, 0.013)
    edge_mm: float = 0.7
    edge: float = 0.70
    feed_mm: float = 0.50
    feed_deep_mm: float = 0.008
    aniso: float = 0.35
    scuff: float = 0.32


@dataclass(frozen=True)
class Sawn:
    """A clean cut: one way of faint saw marks, matt, a wide soft stain of oil, and nothing else. No scratches, no speckle."""

    tone: tuple = (0.520, 0.518, 0.510)
    rough: float = 0.43
    metallic: float = 1.0
    pitch_mm: float = 0.55  # from one stroke of the blade to the next
    deep_mm: float = 0.0034
    mark: float = 0.070  # how much darker a stroke's shaded side is
    band_mm: float = 6.0
    band: float = 0.065
    aniso: float = 0.55  # the sheen drawn out across the strokes: seen from where no single one can be
    bow_mm: float = 260.0  # the marks' radius: a blade's strokes are nearly straight, never ruled
    oil_mm: float = 30.0
    oil: float = 0.16


@dataclass(frozen=True)
class Braid:
    """A braided sleeve: strands both ways round the hose, over and under each other, each of a few wires."""

    tone: tuple = (0.500, 0.500, 0.505)
    gap_tone: tuple = (0.030, 0.029, 0.028)
    rough: float = 0.33
    metallic: float = 1.0
    strands: int = 14  # each way round
    wires: int = 5
    lay_deg: float = 52.0  # how steeply they run, from the hose's own line
    deep_mm: float = 0.22
    aniso: float = 0.70  # each wire shines across itself, so the two ways round the hose take turns
    dirt: float = 0.45
    tracer: tuple | None = None  # one strand in a colour of its own


@dataclass(frozen=True)
class Paint:
    """Paint on something that lives in a garage: chipped on its edges to primer and steel, scratched, dusty on top, rust in the chips."""

    tone: tuple = (0.118, 0.032, 0.026)
    rough: float = 0.42
    metallic: float = 0.0
    chip_mm: float = 13.0
    chip: float = 0.55
    under: tuple = (0.150, 0.145, 0.138)
    rust_tone: tuple = (0.135, 0.052, 0.022)
    rust: float = 0.55
    edge_mm: float = 7.5  # (less than the thinnest plate it is on: a thinner one is edge all over, and chips everywhere)
    dust_tone: tuple = (0.200, 0.190, 0.165)
    dust: float = 0.35
    dirt_mm: float = 45.0
    dirt: float = 0.75
    scuff: float = 0.45
    streak: float = 0.35  # oil and rust that has run down


@dataclass(frozen=True)
class Wood:
    """Boards: the year's lines and the fibres along them, knots, oil soaked in, saw cuts, edges worn pale."""

    tone: tuple = (0.150, 0.094, 0.052)
    dark: tuple = (0.072, 0.042, 0.023)
    rough: float = 0.66
    metallic: float = 0.0
    board_mm: float = 96.0
    rings: float = 9.0  # how many of the year's lines a slow noise is cut into
    fibre_mm: float = 1.7
    deep_mm: float = 0.22
    knot_mm: float = 210.0
    knots: float = 0.35
    edge_mm: float = 4.0
    dirt_mm: float = 40.0
    dirt: float = 0.75
    oil_mm: float = 130.0
    oil: float = 0.72
    scuff: float = 0.55


@dataclass(frozen=True)
class Board:
    """Corrugated cardboard."""

    tone: tuple = (0.262, 0.178, 0.104)
    rough: float = 0.86
    metallic: float = 0.0
    pale: tuple = (0.400, 0.305, 0.205)
    flute_mm: float = 6.6
    flute: float = 0.035
    flute_deep_mm: float = 0.07
    stain_mm: float = 150.0
    stain: float = 0.55
    edge_mm: float = 4.5
    dirt_mm: float = 45.0
    dirt: float = 0.65
    scuff: float = 0.35
    tape_tone: tuple = (0.360, 0.245, 0.120)


@dataclass(frozen=True)
class Rubber:
    """A tyre that has lain about: grey rather than black, dust on it and in its grooves, its tread scuffed."""

    tone: tuple = (0.021, 0.021, 0.022)
    rough: float = 0.74
    metallic: float = 0.0
    bloom: tuple = (0.046, 0.041, 0.035)  # the brown that old rubber turns
    bloom_mm: float = 90.0
    dust_tone: tuple = (0.150, 0.140, 0.120)
    dust: float = 0.60
    dirt_mm: float = 14.0  # how far out of a groove the dust reaches
    dirt: float = 0.55
    grain_mm: float = 2.4
    grain_deep_mm: float = 0.10
    scuff: float = 0.30


@dataclass(frozen=True)
class Plaster:
    """A garage's wall: a dark paint to chest height, a pale one over it, dirt from the floor up and runs from the roof down."""

    tone: tuple = (0.300, 0.292, 0.262)  # above
    low_tone: tuple = (0.052, 0.066, 0.062)  # below
    rough: float = 0.84
    metallic: float = 0.0
    band_mm: float = 990.0  # where they meet
    wave_mm: float = 230.0  # the trowel's
    wave_deep_mm: float = 1.6
    grain_mm: float = 5.0
    grain_deep_mm: float = 0.35
    runs: float = 0.50
    dirt: float = 0.85
    dirt_tone: tuple = (0.040, 0.035, 0.029)
    crack: float = 0.55


CAST_IRON = Cast()
TURNED_STEEL = Turned()
PLATED_STEEL = Plated()
TEMPERED_STEEL = Tempered()
AGED_BRASS = Yellow()
AGED_BRONZE = Yellow(tone=(0.430, 0.275, 0.145), film_tone=(0.125, 0.068, 0.038), film=0.84, spot_tone=(0.055, 0.031, 0.020), green=0.05, rough=0.34)
SAWN_STEEL = Sawn()
BRAIDED_HOSE = Braid()
BRAIDED_NYLON = Braid(tone=(0.034, 0.034, 0.037), gap_tone=(0.010, 0.010, 0.010), rough=0.62, metallic=0.0, strands=18, wires=4, deep_mm=0.16, aniso=0.20, dirt=0.25, tracer=(0.165, 0.034, 0.024))
TOOL_CHEST_PAINT = Paint()
OIL_CAN_TIN = Paint(tone=(0.050, 0.085, 0.110), rough=0.36, chip_mm=8.0, chip=0.50, under=(0.300, 0.295, 0.280), edge_mm=8.0, dirt_mm=22.0, rust=0.65, streak=0.70)
RACK_PAINT = Paint(tone=(0.040, 0.052, 0.058), rough=0.50, chip_mm=14.0, chip=0.72, under=(0.110, 0.070, 0.048), rust=0.85, edge_mm=20.0, dust=0.45, streak=0.30)
BENCH_WOOD = Wood()
CRATE_WOOD = Wood(tone=(0.300, 0.205, 0.112), dark=(0.165, 0.099, 0.049), rough=0.80, deep_mm=0.34, knots=0.60, knot_mm=150.0, oil=0.22, dirt=0.60, scuff=0.30)
CARDBOARD = Board()
OLD_RUBBER = Rubber()
GARAGE_WALL = Plaster()

PRESETS = {
    "cast_iron": CAST_IRON, "turned_steel": TURNED_STEEL, "plated_steel": PLATED_STEEL, "tempered_steel": TEMPERED_STEEL, "aged_brass": AGED_BRASS, "aged_bronze": AGED_BRONZE,
    "sawn_steel": SAWN_STEEL, "braided_hose": BRAIDED_HOSE, "braided_nylon": BRAIDED_NYLON, "tool_chest_paint": TOOL_CHEST_PAINT, "oil_can_tin": OIL_CAN_TIN,
    "tyre_rack": RACK_PAINT, "bench_wood": BENCH_WOOD, "crate": CRATE_WOOD, "cardboard": CARDBOARD,
    "old_rubber": OLD_RUBBER, "garage_wall": GARAGE_WALL,
}
SMALLEST_MM = 0.20  # a mark on a metal is never drawn finer than this (it would be under two pixels in a close-up)
WEAR_MARK = "detail"  # what look.py writes in mt["realism_wear"]: realism/look.wear_material leaves such a material alone


def preset_problems(name: str, p) -> list[str]:
    """What is wrong with a row of numbers: a colour or a share outside 0..1, a mirror or a chalk, a mark too fine to be seen."""
    out = []
    for f in fields(p):
        v = getattr(p, f.name)
        if v is None:
            continue
        if isinstance(v, tuple):
            if len(v) != 3 or not all(0.0 <= c <= 1.0 for c in v):
                out.append(f"{name}.{f.name}: not a colour: {v}")
        elif f.name.endswith("_mm") and not f.name.endswith("deep_mm"):
            if v < SMALLEST_MM:
                out.append(f"{name}.{f.name}: {v} mm is finer than a close-up can show")
        elif f.name.endswith("deep_mm"):
            if not 0.0 < v <= 2.0:
                out.append(f"{name}.{f.name}: {v} mm deep")
        elif isinstance(v, float) and f.name not in ("lay_deg", "rings") and not 0.0 <= v <= 1.0:
            out.append(f"{name}.{f.name}: {v} is not a share")
    if not 0.12 <= p.rough <= 0.92:
        out.append(f"{name}.rough: {p.rough}: a mirror or a chalk")
    return out


# ---------------------------------------------------------------- sizes


@dataclass(frozen=True)
class Size:
    """One thread size (mm): its bolt, its cap screw, its nut and its washers."""

    d: float
    pitch: float
    flats: float  # hexagon head and nut, across flats
    head: float  # hexagon head's height
    flange: float  # flange bolt's flange, across
    cap: float  # socket cap screw's head, across; it is d high
    key: float  # its socket, across flats
    sunk: float  # ... and how deep
    nut: float  # nut's height
    washer: tuple  # flat: inside, outside, thickness
    spring: tuple  # split spring washer: inside, outside, thickness


# coarse threads; ISO 4014, 4762, 4032 and 7089, DIN 6921 and 127, rounded: illustrative, not one maker's part
SIZES = {
    5: Size(5, 0.80, 8.0, 3.5, 11.8, 8.5, 4.0, 2.5, 4.7, (5.3, 10.0, 1.0), (5.1, 9.2, 1.2)),
    6: Size(6, 1.00, 10.0, 4.0, 14.2, 10.0, 5.0, 3.0, 5.2, (6.4, 12.0, 1.6), (6.1, 11.8, 1.6)),
    8: Size(8, 1.25, 13.0, 5.3, 18.0, 13.0, 6.0, 4.0, 6.8, (8.4, 16.0, 1.6), (8.1, 14.8, 2.0)),
    10: Size(10, 1.50, 16.0, 6.4, 22.3, 16.0, 8.0, 5.0, 8.4, (10.5, 20.0, 2.0), (10.2, 18.1, 2.2)),
    12: Size(12, 1.75, 18.0, 7.5, 26.6, 18.0, 10.0, 6.0, 10.8, (13.0, 24.0, 2.5), (12.2, 21.1, 2.5)),
}


def size(d: float) -> Size:
    """A thread size's row. A size without one (a film's 2.4 mm screw) is its nearest row, scaled."""
    if d <= 0:
        raise ValueError(f"a thread {d} mm across")
    near = SIZES[min(SIZES, key=lambda k: abs(math.log(k / d)))]
    if near.d == d:
        return near
    k = d / near.d
    return Size(*(tuple(k * q for q in v) if isinstance(v, tuple) else k * v for v in (getattr(near, f.name) for f in fields(near))))


# external snap rings by shaft: (ring's thickness, groove's diameter, lug's height, ring's greatest width, plier hole). After DIN 471, rounded.
SNAP_RINGS = {10: (1.0, 9.6, 3.3, 1.8, 1.5), 15: (1.0, 14.3, 3.6, 2.2, 1.7), 20: (1.2, 19.0, 4.0, 2.6, 2.0), 25: (1.2, 23.9, 4.4, 3.0, 2.0),
              30: (1.5, 28.6, 5.0, 3.5, 2.0), 40: (1.75, 37.5, 6.0, 4.4, 2.5), 50: (2.0, 47.0, 6.9, 5.1, 2.5)}


def snap_ring_size(d_shaft: float) -> tuple:
    """(thickness, groove, lug, width, hole) for a shaft, between the table's rows; beyond them the end row, scaled."""
    rows = sorted(SNAP_RINGS)
    lo, hi = rows[0], rows[-1]
    if d_shaft < lo or d_shaft > hi:
        end = lo if d_shaft < lo else hi
        return tuple(v * d_shaft / end for v in SNAP_RINGS[end])
    return tuple(float(np.interp(d_shaft, rows, [SNAP_RINGS[k][i] for k in rows])) for i in range(5))


BALL_SHARE = 0.59  # a ball's diameter as a share of the ring's section, (outside - bore) / 2: a common deep groove bearing's
ROLLER_SHARE = 0.48  # a roller's
SPRING_INDEX = (3.0, 14.0)  # coil diameter over wire: outside this no one could wind it, or it would fall over

# the most faces a part may have at detail = 1.0 (a renderer's own meshes run to 20,000; a film has a few hundred of these)
POLY_BUDGET = {
    "hex_bolt": 3600, "socket_cap_screw": 4200, "hex_nut": 2600, "washer": 700, "snap_ring": 900, "coil_spring": 4200, "ball_bearing": 9000,
    "roller_bearing": 7000, "braided_hose": 6500, "hose_clamp": 3200, "garage": 90000,
}


# ---------------------------------------------------------------- is a mesh a solid?


def _flat(F):
    """Faces of any size as one long row: (points, the next point round the same face, the face each belongs to)."""
    n = np.fromiter((len(f) for f in F), np.int64, len(F))
    at = np.fromiter(itertools.chain.from_iterable(F), np.int64, int(n.sum()))
    first = np.concatenate([[0], np.cumsum(n)[:-1]])
    follow = np.arange(len(at)) + 1
    follow[first + n - 1] = first
    return at, at[follow], np.repeat(np.arange(len(F)), n), first


def triangles(F) -> tuple[np.ndarray, np.ndarray]:
    """Fans: (m, 3) points and the face each triangle came from."""
    T, own = [], []
    for k, f in enumerate(F):
        T += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
        own += [k] * (len(f) - 2)
    return np.array(T, np.int64).reshape(-1, 3), np.array(own, np.int64)


def shells(V, F) -> np.ndarray:
    """Which closed body each face belongs to (faces that share a point): 0, 1, 2 ..."""
    a, b, _, first = _flat(F)
    up = np.arange(len(V))
    while True:  # (every point hangs on the lowest one it is joined to)
        lo, hi = np.minimum(up[a], up[b]), np.maximum(up[a], up[b])
        if (lo == hi).all():
            return np.unique(up[a[first]], return_inverse=True)[1]
        np.minimum.at(up, hi, lo)
        while (up[up] != up).any():
            up = up[up]


def _facing(V, F):
    """Of every face, twice its area as an arrow, and six times the volume between it and the origin (positive: it looks away from there)."""
    a, b, face, first = _flat(F)
    base = V[a[first]]
    p, q = V[a] - base[face], V[b] - base[face]
    cross = np.stack([p[:, i] * q[:, j] - p[:, j] * q[:, i] for i, j in ((1, 2), (2, 0), (0, 1))])
    twice = np.stack([np.bincount(face, w, len(F)) for w in cross], 1)
    return twice, np.einsum("ij,ij->i", base, twice)


def volumes(V, F) -> tuple[np.ndarray, np.ndarray]:
    """(the volume of each closed body, negative when it is inside out; which body each face belongs to)"""
    of = shells(V, F)
    return np.bincount(of, _facing(np.asarray(V, float), F)[1] / 6), of


def mesh_report(V, F, tiny: float = 1e-7) -> dict:
    """Everything that can be wrong with a mesh, counted. open: edges with one face; crowded: with more than two; turned: two faces that run
    along their edge the same way (one of them is inside out); volume: of each closed body, positive when its faces look outward."""
    V = np.asarray(V, float)
    bad = [k for k, f in enumerate(F) if len(f) < 3 or min(f) < 0 or max(f) >= len(V) or len(set(f)) != len(f)]
    out = dict(points=len(V), faces=len(F), finite=bool(np.isfinite(V).all()), bad_faces=len(bad), open=0, crowded=0, turned=0, flat=0, loose=0, volumes=[], area=0.0)
    if bad or not out["finite"] or not len(F):
        return out
    a, b, _, _ = _flat(F)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    count = np.unique(lo * len(V) + hi, return_counts=True)[1]
    out["open"], out["crowded"] = int((count == 1).sum()), int((count > 2).sum())
    out["turned"] = int((np.unique(a * len(V) + b, return_counts=True)[1] > 1).sum())
    out["loose"] = int(len(V) - len(np.unique(a)))
    area = np.linalg.norm(_facing(V, F)[0], axis=1) / 2
    out["flat"], out["area"] = int((area < tiny).sum()), float(area.sum())
    out["volumes"] = [float(v) for v in volumes(V, F)[0]]
    return out


def solid_problems(V, F, budget: int | None = None, bodies: int | None = None) -> list[str]:
    """Why a mesh is not a clean solid (empty: it is). Every part of geom.py is one or more closed bodies: two faces on every edge, faces
    outward, no face without an area, no point left over."""
    r = mesh_report(V, F)
    out = [] if r["finite"] else ["a point is not a number"]
    for key, what in (("bad_faces", "faces with a wrong or repeated point"), ("open", "open edges"), ("crowded", "edges with more than two faces"),
                      ("turned", "edges whose faces disagree about outside"), ("flat", "faces without an area"), ("loose", "points no face uses")):
        if r[key]:
            out.append(f"{r[key]} {what}")
    inside_out = sum(v <= 0 for v in r["volumes"])
    if inside_out:
        out.append(f"{inside_out} of {len(r['volumes'])} bodies are inside out")
    if not r["faces"]:
        out.append("no faces")
    if budget is not None and r["faces"] > budget:
        out.append(f"{r['faces']} faces, the budget is {budget}")
    if bodies is not None and not out and len(r["volumes"]) != bodies:
        out.append(f"{len(r['volumes'])} bodies, not {bodies}")
    return out


def _pairs(lo, hi, own, most: int = 40_000_000):
    """Triangles whose boxes meet, from different faces (a grid of cells for the small ones, all against all for the few long ones)."""
    n = len(lo)
    reach = hi - lo
    cell = max(float(np.percentile(reach.max(1), 85)), 1e-6) * 1.2
    a, b = np.floor(lo / cell).astype(np.int64), np.floor(hi / cell).astype(np.int64)
    many = np.prod(b - a + 1, 1)
    small = np.flatnonzero(many <= 64)
    out = []
    ids, keys = [], []
    span = (b - a + 1)[small]
    for dx, dy, dz in itertools.product(*(range(int(s)) for s in (span.max(0) if len(small) else (0, 0, 0)))):
        ok = (span[:, 0] > dx) & (span[:, 1] > dy) & (span[:, 2] > dz)
        c = a[small[ok]] + (dx, dy, dz)
        ids.append(small[ok])
        keys.append((c[:, 0] * 73_856_093) ^ (c[:, 1] * 19_349_663) ^ (c[:, 2] * 83_492_791))
    if ids:
        ids, keys = np.concatenate(ids), np.concatenate(keys)
        order = np.argsort(keys, kind="stable")
        ids, keys = ids[order], keys[order]
        start = np.flatnonzero(np.concatenate([[True], keys[1:] != keys[:-1]]))
        length = np.diff(np.concatenate([start, [len(keys)]]))
        if int((length.astype(np.int64) ** 2).sum()) > most:
            raise ValueError("too many triangles for self_crossings: test it at a lower detail")
        for k in range(1, int(length.max())):
            s = start[length > k]
            left = length[length > k] - k
            i = np.repeat(s, left) + (np.arange(int(left.sum())) - np.repeat(np.cumsum(left) - left, left))
            out.append(np.stack([ids[i], ids[i + k]], 1))
    for i in np.flatnonzero(many > 64):
        near = np.flatnonzero(np.all(lo <= hi[i], 1) & np.all(hi >= lo[i], 1))
        out.append(np.stack([np.full(len(near), i), near], 1))
    if not out:
        return np.zeros((0, 2), np.int64)
    P = np.concatenate(out)
    P = P[own[P[:, 0]] != own[P[:, 1]]]
    P = P[np.all(lo[P[:, 0]] <= hi[P[:, 1]], 1) & np.all(hi[P[:, 0]] >= lo[P[:, 1]], 1)]
    P.sort(1)
    return np.unique(P, axis=0)


def self_crossings(V, F, tol: float = 1e-6) -> list[tuple[int, int]]:
    """Pairs of faces that pass through each other (faces that share a point are neighbours and left out). Exact, triangle against triangle:
    an edge of one goes through the inside of the other."""
    V = np.asarray(V, float)
    T, own = triangles(F)
    P = V[T]
    lo, hi = P.min(1), P.max(1)
    pairs = _pairs(lo, hi, own)
    if not len(pairs):
        return []
    shared = (T[pairs[:, 0]][:, :, None] == T[pairs[:, 1]][:, None, :]).any((1, 2))
    pairs = pairs[~shared]
    hit = np.zeros(len(pairs), bool)
    for i, j in ((0, 1), (1, 0)):
        A, B = P[pairs[:, i]], P[pairs[:, j]]
        e1, e2 = B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]
        for k in range(3):
            o, d = A[:, k], A[:, (k + 1) % 3] - A[:, k]
            h = np.cross(d, e2)
            det = np.einsum("ij,ij->i", e1, h)
            size_ = np.linalg.norm(e1, axis=1) * np.linalg.norm(e2, axis=1) * np.linalg.norm(d, axis=1)
            ok = np.abs(det) > 1e-9 * np.maximum(size_, 1e-30)
            inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
            s = o - B[:, 0]
            u = np.einsum("ij,ij->i", s, h) * inv
            q = np.cross(s, e1)
            v = np.einsum("ij,ij->i", d, q) * inv
            t = np.einsum("ij,ij->i", e2, q) * inv
            hit |= ok & (u > -tol) & (v > -tol) & (u + v < 1 + tol) & (t > tol) & (t < 1 - tol)  # (its rim counts, or an edge through a square's own diagonal is missed)
    faces = {tuple(sorted((int(own[a]), int(own[b])))) for a, b in pairs[hit]}
    return sorted((a, b) for a, b in faces if not set(F[a]) & set(F[b]))  # (a point on another face's side is a corner of that face too)


def crossings_between(A, B) -> int:
    """How many pairs of faces of two meshes (V, F) pass through each other. Only the faces near the other mesh are looked at, so two large
    parts that hardly meet are quickly done."""
    (V, F), (W, H) = ((np.asarray(m[0], float), m[1]) for m in (A, B))
    lo, hi = np.maximum(V.min(0), W.min(0)), np.minimum(V.max(0), W.max(0))
    if (lo > hi).any():
        return 0
    part = []
    for P_, G in ((V, F), (W, H)):
        at, _, face, first = _flat(G)
        low, high = np.minimum.reduceat(P_[at], first), np.maximum.reduceat(P_[at], first)
        part.append([G[k] for k in np.flatnonzero(np.all(low <= hi, 1) & np.all(high >= lo, 1))])
    if not all(part):
        return 0
    n = len(part[0])
    return sum((a < n) != (b < n) for a, b in self_crossings(np.concatenate([V, W]), part[0] + [tuple(i + len(V) for i in f) for f in part[1]]))


def _dots(V, T, step: float) -> np.ndarray:
    """Points all over a body's triangles: corners, middles, and every `step` along each side."""
    P_ = V[T]
    out = [V[np.unique(T)], P_.mean(1)]
    for i in range(3):
        a, d = P_[:, i], P_[:, (i + 1) % 3] - P_[:, i]
        n = np.minimum(np.ceil(np.linalg.norm(d, axis=1) / step).astype(int), 200)
        k = np.repeat(np.arange(len(T)), n)
        t = (np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)
        out.append(a[k] + d[k] * t[:, None])
    return np.concatenate(out)


def _nearest(X, tri, reach: float) -> float:
    """The least distance from any of the points X to any of the triangles, as far as it is within reach (else infinite)."""
    best, lo, hi = np.inf, tri.min(1) - reach, tri.max(1) + reach
    for x in np.array_split(X, max(1, len(X) * len(tri) // 2_000_000)):
        i, j = np.nonzero(np.logical_and.reduce([(x[:, None, k] >= lo[None, :, k]) & (x[:, None, k] <= hi[None, :, k]) for k in range(3)]))
        if not len(i):
            continue
        p, a, b, c = x[i], tri[j, 0], tri[j, 1], tri[j, 2]
        dot = lambda u, v: np.einsum("ij,ij->i", u, v)  # noqa: E731
        ab, ac, w = b - a, c - a, p - a
        d00, d01, d11, d20, d21 = dot(ab, ab), dot(ab, ac), dot(ac, ac), dot(w, ab), dot(w, ac)
        det = np.maximum(d00 * d11 - d01 * d01, 1e-30)
        v, u = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
        flat = np.where((v >= 0) & (u >= 0) & (v + u <= 1), np.linalg.norm(w - v[:, None] * ab - u[:, None] * ac, axis=1), np.inf)
        best = min(best, float(flat.min()))
        for q, e in ((a, ab), (a, ac), (b, c - b)):
            r = p - q
            t = np.clip(dot(r, e) / np.maximum(dot(e, e), 1e-30), 0, 1)
            best = min(best, float(np.linalg.norm(r - t[:, None] * e, axis=1).min()))
    return best


class _Bodies:
    """The closed bodies of a mesh, and how far apart two of them are."""

    def __init__(self, V, F, reach: float, step: float):
        V = np.asarray(V, float)
        T, own = triangles(F)
        of = shells(V, F)[own]
        order = np.argsort(of, kind="stable")
        self.T = np.split(T[order], np.flatnonzero(np.diff(of[order])) + 1)
        self.V, self.reach, self.step, self.seen = V, reach, step, {}
        self.lo, self.hi = (np.array([f(V[t], (0, 1)) for t in self.T]) for f in (np.min, np.max))

    def beside(self, i: int) -> np.ndarray:
        """The bodies whose boxes come within reach of body i's."""
        near = np.all(self.lo <= self.hi[i] + self.reach, 1) & np.all(self.hi >= self.lo[i] - self.reach, 1)
        near[i] = False
        return np.flatnonzero(near)

    def dots(self, i: int) -> np.ndarray:
        if i not in self.seen:
            self.seen[i] = _dots(self.V, self.T[i], self.step)
        return self.seen[i]

    def gap(self, i: int, j: int) -> float:
        best, r = np.inf, self.reach
        for a, b in ((i, j), (j, i)):
            x = self.dots(a)
            x = x[np.all((x >= self.lo[b] - r) & (x <= self.hi[b] + r), 1)]
            if len(x):
                tri = self.V[self.T[b]]
                near = tri[np.all((tri.max(1) >= x.min(0) - r) & (tri.min(1) <= x.max(0) + r), 1)]
                if len(near):
                    best = min(best, _nearest(x, near, r))
        return best


def body_gaps(V, F, reach: float = 0.6, step: float = 12.0) -> dict:
    """{(body, body): how far apart} for the closed bodies of a mesh that come within reach of each other."""
    B = _Bodies(V, F, reach, step)
    gaps = {(i, int(j)): B.gap(i, int(j)) for i in range(len(B.T)) for j in B.beside(i) if j > i}
    return {k: d for k, d in gaps.items() if d <= reach}


def floating(V, F, reach: float = 0.6, floor: float | None = 0.0, wall: float | None = None, step: float = 12.0) -> list[tuple]:
    """The middles of the bodies that nothing holds: every body has to touch (within reach) the floor (z = floor), the wall (y = wall), or
    a body that is held. The owner's rule (2026-12-19): no floating parts."""
    B = _Bodies(V, F, reach, step)
    held = np.zeros(len(B.T), bool)
    if floor is not None:
        held |= B.lo[:, 2] <= floor + reach
    if wall is not None:
        held |= B.hi[:, 1] >= wall - reach
    todo = list(np.flatnonzero(held))
    while todo:
        i = todo.pop()
        for j in B.beside(i):
            if not held[j] and B.gap(i, j) <= reach:
                held[j] = True
                todo.append(j)
    return [tuple(np.round((B.lo[k] + B.hi[k]) / 2, 1).tolist()) for k in np.flatnonzero(~held)]


# ---------------------------------------------------------------- the graphics card


def pick_device(cards, prefer=("OPTIX", "CUDA")) -> str | None:
    """Which kind of card to trace on: the first of `prefer` that is there, None without one. cards: kinds, or (name, kind) pairs."""
    kinds = {c if isinstance(c, str) else c[1] for c in cards or ()}
    return next((k for k in prefer if k in kinds), None)


NO_CARD = "--require-gpu: no graphics card found (would fall back to CPU)"  # (EP.79's own words: scripts look for them)


def require_cards(cards) -> list[str]:
    """--require-gpu: the cards, or the end of the run. On a rented machine a silent fall back to the CPU costs ten times the money and gives
    a film of the wrong device. A text: Python prints it and ends with 1."""
    if not cards:
        raise SystemExit(NO_CARD)
    return list(cards)
