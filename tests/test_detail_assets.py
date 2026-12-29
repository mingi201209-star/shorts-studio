"""benchmarks/detail (shared detail parts and materials, EP.81+): the numbers, the meshes and the graphics card's rule, without Blender.
look.py's and props.py's pictures are benchmarks/detail/demo_still.py's (docs/detail-assets.md)."""
from __future__ import annotations

import ast
import dataclasses
import functools
import importlib
import itertools
import math
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import numpy as np
import pytest

from benchmarks.detail import demo_still as DS
from benchmarks.detail import geom as G
from benchmarks.detail import gpu_guard as GG
from benchmarks.detail import params as P
from benchmarks.detail import props as D

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks" / "detail"


def box(lo=(0.0, 0.0, 0.0), hi=(1.0, 2.0, 3.0)):
    (a, b, c), (d, e, f) = lo, hi
    V = np.array([(a, b, c), (d, b, c), (d, e, c), (a, e, c), (a, b, f), (d, b, f), (d, e, f), (a, e, f)], float)
    return V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def both(a, b):
    return np.concatenate([a[0], b[0]]), a[1] + [tuple(i + len(a[0]) for i in f) for f in b[1]]


# ---------------------------------------------------------------- params: colours


def test_temper_colours_come_in_the_order_steel_takes_them_on():
    heat = [t for t, _ in P.TEMPER]
    assert heat == sorted(heat) and heat[0] == 0.0 and heat[-1] == 1.0 and len(P.TEMPER) == len(P.TEMPER_NAMES)
    at = {n: np.array(P.temper_colour(t)) for n, (t, _) in zip(P.TEMPER_NAMES, P.TEMPER)}
    spread = lambda c: float(c.max() - c.min())  # noqa: E731
    r, g, b = at["straw"]
    assert r > g > b and spread(at["straw"]) > 0.2, "straw is yellow"
    r, g, b = at["bronze"]
    assert r > 1.5 * g > 1.5 * b and r < at["straw"][0], "bronze is browner and darker than straw"
    r, g, b = at["violet"]
    assert b > r > g, "violet has more red than green, and blue most"
    r, g, b = at["blue"]
    assert b > 1.8 * g > 1.8 * r, "blue"
    assert spread(at["bare"]) < 0.02 and spread(at["pale grey"]) < 0.02, "grey at both ends"
    # straw before violet before blue: the hue goes one way only
    warm = [at[n][0] - at[n][2] for n in ("straw", "bronze", "red violet", "violet", "blue")]
    assert warm == sorted(warm, reverse=True)


def test_temper_colour_takes_a_number_or_an_array():
    one = P.temper_colour(0.35)
    assert isinstance(one, tuple) and len(one) == 3
    many = P.temper_colour(np.array([[0.35, 2.0], [-1.0, 0.0]]))
    assert many.shape == (2, 2, 3) and np.allclose(many[0, 0], one) and np.allclose(many[0, 1], P.TEMPER[-1][1]) and np.allclose(many[1, 0], P.TEMPER[0][1])


def test_temperatures_give_the_shop_charts_colours():
    assert [round(P.temper_at(c), 2) for c in (20, 243, 295, 900)] == [0.0, 0.29, 0.77, 1.0]
    assert [t for _, t in P.TEMPER_C] == [t for t, _ in P.TEMPER], "one temperature for every colour"


def _edge_of(level, wander, grain):
    """Where a heat that rises evenly along x passes `level`, on 60 lines beside each other, with smooth and fine noise."""
    rng = np.random.default_rng(3)
    x = np.linspace(0.0, 1.0, 400)
    fine = rng.random((60, 400))
    coarse = np.interp(x, np.linspace(0, 1, 9), rng.random(9)) * 0.3 + rng.random((60, 1)) * 0.7
    t = P.broken_heat(np.broadcast_to(x, (60, 400)), coarse, fine, wander, grain)
    return np.array([x[np.argmax(row >= level)] for row in t])


def test_the_colours_edges_wander_instead_of_a_tape():
    """EP.79 2nd and 4th review: the violet band looks like tape. An even field with even ramps gives a ruled edge."""
    assert np.ptp(_edge_of(0.6, 0.0, 0.0)) < 1e-9
    now = _edge_of(0.6, P.TEMPERED_STEEL.wander, P.TEMPERED_STEEL.grain)
    violet = 0.77 - 0.55
    assert np.ptp(now) > 0.6 * violet, "its edge goes back and forth by more than half the band's own width"
    assert np.ptp(_edge_of(0.6, 0.05, 0.0)) < np.ptp(_edge_of(0.6, 0.17, 0.0))


def test_cold_steel_stays_bare():
    rng = np.random.default_rng(1)
    assert np.all(P.broken_heat(np.zeros(50), rng.random(50), rng.random(50)) == 0.0)
    hot = P.broken_heat(rng.random(500), rng.random(500), rng.random(500), 0.4, 0.4)
    assert hot.min() >= 0.0 and hot.max() <= 1.0


# ---------------------------------------------------------------- params: materials


@pytest.mark.parametrize("name", sorted(P.PRESETS))
def test_every_material_row_is_sane(name):
    assert P.preset_problems(name, P.PRESETS[name]) == []


def test_a_bad_material_row_is_found():
    bad = dataclasses.replace(P.CAST_IRON, tone=(1.4, 0.2, 0.2), rough=0.02, grain_mm=0.01, edge=3.0, pit_deep_mm=5.0)
    assert {q.split(":")[0] for q in P.preset_problems("x", bad)} == {"x.tone", "x.rough", "x.grain_mm", "x.edge", "x.pit_deep_mm"}


def test_a_sawn_face_is_matt_with_one_faint_set_of_marks():
    """EP.79 1st review: a sawn face had smears down it and no saw's mark; and its scratches looked like curly hair."""
    s = P.SAWN_STEEL
    assert 0.36 <= s.rough <= 0.50 and 0.3 <= s.pitch_mm <= 0.8 and 0 < s.mark <= 0.12 and s.deep_mm < P.TURNED_STEEL.feed_deep_mm
    assert not {"scuff", "hair", "grain_mm"} & {f.name for f in dataclasses.fields(s)}, "no scratches, no speckle"
    assert s.oil_mm > 20 * s.pitch_mm, "its oil is a wide stain, not a pattern"


def test_the_marks_are_wide_enough_for_a_close_up():
    for name, p in P.PRESETS.items():
        for f in dataclasses.fields(p):
            if f.name in ("feed_mm", "pitch_mm", "grain_mm"):
                assert P.resolved(getattr(p, f.name), P.CLOSE_UP_MM), f"{name}.{f.name}"
    assert not P.resolved(0.02, P.CLOSE_UP_MM)
    assert P.px_per_mm(90.0) == pytest.approx(12.0)


def test_a_mark_fades_before_it_is_too_fine_for_the_picture():
    """What is finer than a pixel is no detail, only more noise for the denoiser to guess at."""
    assert P.pixel_mm(90.0 / 36.0 * 100.0, 100.0) == pytest.approx(1.0 / P.px_per_mm(90.0)), "a picture 90 mm wide"
    none, whole = P.DRAWN
    assert P.drawn(0.46, 0.46 / whole) == 1.0 and P.drawn(0.46, 0.46 / none) == 0.0 and 1.0 <= none < whole <= 4.0
    steps = np.array([P.drawn(0.46, px) for px in np.linspace(0.02, 0.6, 120)])
    assert steps[0] == 1.0 and steps[-1] == 0.0 and (np.diff(steps) <= 0).all() and -np.diff(steps).min() < 0.06, "it goes little by little, never at once"
    assert P.drawn(0.14, 0.14, P.DRAWN_HAIR) > P.drawn(0.14, 0.14), "a scratch stands alone: it may be finer than a ring"


def test_no_metal_row_stands_on_a_mirrors_edge():
    """Under a roughness of 0.274 Cycles hands the denoiser what is seen in a metal, not the metal."""
    assert P.MIRROR**4 == pytest.approx(0.075**2, rel=0.01) and P.POLISHED < P.MIRROR < P.MATT
    for name, p in P.PRESETS.items():
        assert not p.metallic >= 0.5 or p.rough >= P.MATT or p.rough <= P.POLISHED - 0.05, f"{name}: well to one side"
        assert not hasattr(p, "feed_mm") and not hasattr(p, "pitch_mm") or p.rough >= P.MATT, f"{name}: what has lines on it shows itself, not its mirror image"


def test_brass_and_bronze_and_steel_are_told_apart():
    r, g, b = P.AGED_BRASS.tone
    assert r > g > 2 * b
    r2, g2, b2 = P.AGED_BRONZE.tone
    assert r2 / g2 > r / g, "bronze is the redder one"
    assert max(P.CAST_IRON.tone) < 0.4 * min(P.TURNED_STEEL.tone), "a casting is much darker than a turned face"
    assert P.CAST_IRON.rough > P.SAWN_STEEL.rough > P.TURNED_STEEL.rough


def test_the_rings_are_as_far_apart_on_a_face_a_bore_and_a_cone():
    """EP.79's 1st review: smears that run straight down a face, no tool marks. A place along the profile gives rings on all of them."""
    for a, b in (((0, 10), (0, 40)), ((5, 20), (35, 20)), ((0, 10), (20, 30)), ((0, 30), (20, 10)), ((3, 12), (9, 40))):
        (x0, r0), (x1, r1) = a, b
        long = math.hypot(x1 - x0, r1 - r0)
        for side in (1, -1):  # (looking out of the metal on either side of the line: a shaft and its bore)
            along, outward = side * (r0 - r1) / long, side * (x1 - x0) / long
            t = np.linspace(0, 1, 9)
            s = P.profile_place(x0 + t * (x1 - x0), r0 + t * (r1 - r0), along, outward)
            assert np.allclose(np.abs(np.diff(s)), long / 8), "a millimetre along the outline is a millimetre between rings"


# ---------------------------------------------------------------- params: sizes


def test_the_usual_sizes():
    assert {d: (s.flats, s.cap, s.key) for d, s in P.SIZES.items() if d in (6, 8, 10)} == {6: (10.0, 10.0, 5.0), 8: (13.0, 13.0, 6.0), 10: (16.0, 16.0, 8.0)}
    for d, s in P.SIZES.items():
        assert s.d == d and 0.6 < s.head / d < 0.75 and 0.8 < s.nut / d < 1.0
        assert s.key * 2 / math.sqrt(3) < s.cap - 1.0 and s.sunk < 0.7 * d, "the socket leaves a wall and a floor"
        assert d < s.washer[0] < s.flats < s.washer[1] + 1.5 and d < s.spring[0] < s.spring[1] < s.washer[1]
        assert s.flange > s.flats * 1.3


def test_a_size_between_the_rows_is_its_nearest_row_scaled():
    assert P.size(8) is P.SIZES[8]
    s = P.size(2.5)
    assert s.d == pytest.approx(2.5) and s.flats == pytest.approx(4.0) and s.washer[1] == pytest.approx(5.0)
    with pytest.raises(ValueError):
        P.size(0)


def test_snap_rings_fit_their_shafts():
    for shaft in (8, 10, 17, 25, 33.0, 50, 60):
        t, groove, lug, wide, hole = P.snap_ring_size(shaft)
        assert 0.9 * shaft < groove < shaft < groove + 2 * wide and hole < 0.6 * lug and t < wide
    assert P.snap_ring_size(25) == P.SNAP_RINGS[25]


# ---------------------------------------------------------------- params: is it a solid?


def test_the_checker_passes_a_box():
    r = P.mesh_report(*box())
    assert P.solid_problems(*box()) == [] and r["volumes"] == [pytest.approx(6.0)] and r["area"] == pytest.approx(22.0)


def test_the_checker_finds_what_is_wrong():
    V, F = box()
    assert P.solid_problems(V, F[1:]) == ["4 open edges"]
    assert any("disagree" in q for q in P.solid_problems(V, [F[0][::-1], *F[1:]]))
    assert P.solid_problems(V, [f[::-1] for f in F]) == ["1 of 1 bodies are inside out"]
    assert any("more than two" in q for q in P.solid_problems(V, F + [(0, 1, 6)]))
    assert P.solid_problems(np.vstack([V, [(9, 9, 9)]]), F) == ["1 points no face uses"]
    W = V.copy()
    W[0, 0] = np.nan
    assert "a point is not a number" in P.solid_problems(W, F)
    assert "1 faces with a wrong or repeated point" in P.solid_problems(V, F + [(0, 1, 99)])
    assert "1 faces with a wrong or repeated point" in P.solid_problems(V, F + [(0, 1, 1)])
    assert P.solid_problems(V, []) != []
    flat = V.copy()
    flat[[4, 5, 6, 7], 2] = 0.0
    assert any("without an area" in q for q in P.solid_problems(flat, F))
    assert P.solid_problems(V, F, budget=5) == ["6 faces, the budget is 5"]


def test_the_checker_counts_bodies():
    two = both(box(), box((5, 5, 5), (6, 6, 6)))
    assert P.solid_problems(*two, bodies=2) == [] and P.solid_problems(*two, bodies=1) == ["2 bodies, not 1"]
    one_wrong = (two[0], two[1][:6] + [f[::-1] for f in two[1][6:]])
    assert P.solid_problems(*one_wrong) == ["1 of 2 bodies are inside out"]


def test_crossings_are_found():
    a = box((0, 0, 0), (1, 1, 1))
    assert P.self_crossings(*a) == []
    assert P.self_crossings(*both(a, box((0.5, 0.5, 0.5), (1.5, 1.5, 1.5)))) != []
    assert P.self_crossings(*both(a, box((0.3, 0.3, -1), (0.6, 0.6, 2)))) != [], "right through it"
    assert P.self_crossings(*both(a, box((0, 0, 1 + P.LIFT), (1, 1, 2)))) == [], "seated on it"
    assert P.self_crossings(*both(a, box((3, 3, 3), (4, 4, 4)))) == []


# ---------------------------------------------------------------- geom: every part is a solid


@functools.lru_cache(maxsize=None)
def part(name, detail=1.0, **kw):
    return G.PARTS[name](detail=detail, **kw)


OPTIONS = {
    "hex_bolt": [dict(thread="rings"), dict(thread="none"), dict(flange=True), dict(length=0), dict(d=6, length=60), dict(d=2.4, length=4), dict(d=10, length=12, grip=5.0)],
    "socket_cap_screw": [dict(thread="none"), dict(knurl=0), dict(length=0), dict(d=6, length=30)],
    "hex_nut": [dict(thread="none"), dict(d=12)],
    "washer": [dict(kind="spring"), dict(kind="spring", rise=0.1), dict(d_in=20.0, d_out=34.0, t=2.5)],
    "snap_ring": [dict(d_shaft=12), dict(d_shaft=40), dict(d_shaft=25, t=2.0)],
    "coil_spring": [dict(ends="closed"), dict(ends="open"), dict(hand=-1), dict(d_wire=4.0, d_outer=40.0, turns=6, free_length=90.0)],
    "ball_bearing": [dict(balls=9, shield=True), dict(d_bore=30.0, d_outer=72.0, width=19.0)],
    "roller_bearing": [dict(kind="tapered"), dict(d_bore=30.0, d_outer=62.0, width=17.0, rollers=16, kind="tapered"), dict(rollers=14)],
    "braided_hose": [dict(fittings=False), dict(path=((0, 0, 0), (60, 0, 0)), d=8.0)],
    "hose_clamp": [dict(d_hose=40.0, w=12.0), dict(tail_deg=40.0)],
}
CASES = [(name, tuple(sorted(kw.items()))) for name in G.PARTS for kw in [{}, *OPTIONS[name]]]


@pytest.mark.parametrize("name,kw", CASES, ids=[f"{n}-{'-'.join(f'{a}={b}' for a, b in k)[:40] or 'default'}" for n, k in CASES])
def test_every_part_is_a_clean_solid_within_its_budget(name, kw):
    for detail in (1.0, 0.25):
        V, F = part(name, detail, **dict(kw))
        assert P.solid_problems(V, F, budget=P.POLY_BUDGET[name]) == [], f"detail {detail}"
    # nothing passes through anything else (at half the faces: the same shapes, a quarter of the time)
    assert P.self_crossings(*part(name, 0.5, **dict(kw))) == []


@pytest.mark.parametrize("name", sorted(G.PARTS))
def test_detail_changes_the_number_of_faces_not_the_size(name):
    fine, coarse = part(name), part(name, 0.25)
    assert len(coarse[1]) < 0.75 * len(fine[1])
    size = lambda m: m[0].max(0) - m[0].min(0)  # noqa: E731
    assert np.allclose(size(fine), size(coarse), rtol=0.06), (size(fine), size(coarse))


@pytest.mark.parametrize("name", sorted(set(G.PARTS) - {"braided_hose"}))
def test_the_axis_turns_the_same_part(name):
    z = part(name)[0]
    for axis, back in (("x", lambda V: V[:, 0]), ("y", lambda V: V[:, 1])):
        V, F = part(name, axis=axis)
        assert np.allclose([back(V).min(), back(V).max()], [z[:, 2].min(), z[:, 2].max()]), "its own axis points along the one asked for"
        assert P.mesh_report(V, F)["volumes"] == pytest.approx(P.mesh_report(*part(name))["volumes"])


# ---------------------------------------------------------------- geom: bolts, screws, nuts, washers


@pytest.mark.parametrize("d", [6, 8, 10])
def test_a_bolt_stands_on_its_heads_underside(d):
    V, _ = G.hex_bolt(d, 30.0)
    S = P.size(d)
    assert V[:, 2].max() == pytest.approx(S.head) and V[:, 2].min() == pytest.approx(-30.0)
    head = V[V[:, 2] > 0.5 * S.head]
    across = max(np.ptp(head @ (math.cos(a), math.sin(a), 0.0)) for a in np.arange(6) * math.pi / 6 + math.pi / 6)
    corners = np.hypot(head[:, 0], head[:, 1]).max() * 2
    assert corners == pytest.approx(S.flats * 2 / math.sqrt(3), rel=0.02) and across <= corners + 1e-6
    shank = V[(V[:, 2] < -20.0) & (V[:, 2] > -28.0)]
    assert np.hypot(shank[:, 0], shank[:, 1]).max() == pytest.approx(d / 2)
    assert np.hypot(shank[:, 0], shank[:, 1]).min() == pytest.approx(d / 2 - G.THREAD_DEPTH * S.pitch, abs=0.02)


def test_a_bolts_head_has_the_chamfer_a_hexagon_prism_lacks():
    """The curved line on every flat: the head's top edge is a circle, not a hexagon (turbo_geom.hexagon is a bare prism)."""
    from benchmarks.turbocharger.turbo_geom import hexagon

    ours, plain = G.hex_bolt(8, 0), hexagon(6.5, 5.3)
    top = ours[0][np.isclose(ours[0][:, 2], 5.3)]
    r = np.hypot(top[:, 0], top[:, 1])
    rim = top[r > r.max() - 0.3]
    assert len(rim) >= 30 and np.ptp(np.hypot(rim[:, 0], rim[:, 1])) < 1e-9 and r.max() < 6.5
    assert len(plain[0]) <= 14 and len(ours[1]) > 20 * len(plain[1]), "(a prism has its corners and nothing else)"
    side = ours[0][(ours[0][:, 2] > 3.0) & (ours[0][:, 2] < 5.29) & (np.hypot(ours[0][:, 0], ours[0][:, 1]) > 6.4)]
    assert np.ptp(side[:, 2]) > 0.15, "the cone cuts the corners lower than the middles of the flats"


def test_the_threads_differ():
    helix, rings, none = (part("hex_bolt", thread=t) for t in ("helix", "rings", "none"))
    r = lambda V: np.hypot(V[:, 0], V[:, 1])  # noqa: E731
    in_thread = lambda m: m[0][(m[0][:, 2] < -14.0) & (m[0][:, 2] > -23.0)]  # noqa: E731
    assert len(none[1]) < 0.3 * len(rings[1])
    assert len(in_thread(none)) == 0 or np.ptp(r(in_thread(none))) < 1e-6
    flat = lambda V: len(np.unique(np.round(V[:, 2], 4)))  # noqa: E731
    assert np.ptp(r(in_thread(helix))) > 0.5 and np.ptp(r(in_thread(rings))) > 0.5
    assert flat(in_thread(helix)) > 4 * flat(in_thread(rings)), "a helix climbs, a ring does not"
    for wrong in (lambda: G.hex_bolt(thread="square"), lambda: G.socket_cap_screw(thread="square"), lambda: G.hex_nut(thread="helix")):
        with pytest.raises(ValueError):
            wrong()


def test_a_bolts_sizes_can_be_given():
    a, b = G.hex_bolt(8, 25)[0], G.hex_bolt(8, 40)[0]
    assert b[:, 2].min() - a[:, 2].min() == pytest.approx(-15.0)
    wide = G.hex_bolt(8, 0, flats=17.0, head=9.0)[0]
    assert wide[:, 2].max() == pytest.approx(9.0) and np.ptp(wide[:, 0]) == pytest.approx(17.0 * 2 / math.sqrt(3), rel=0.02)
    flat = G.hex_bolt(8, 0, dish=0.0)[0]
    assert len(flat) < len(G.hex_bolt(8, 0)[0])
    flange = G.hex_bolt(8, 0, flange=True)[0]
    assert 2 * np.hypot(flange[:, 0], flange[:, 1]).max() == pytest.approx(P.size(8).flange)


def test_a_cap_screws_socket_is_a_hole():
    S = P.size(8)
    V, F = part("socket_cap_screw")
    assert V[:, 2].max() == pytest.approx(S.d) and np.hypot(*V[V[:, 2] > 0][:, :2].T).max() == pytest.approx(S.cap / 2)
    floor = V[(np.hypot(V[:, 0], V[:, 1]) < 0.6 * S.key) & (V[:, 2] > 0) & (V[:, 2] < S.d - 1.0)]
    assert len(floor) and floor[:, 2].max() == pytest.approx(S.d - S.sunk) and floor[:, 2].min() > 1.0, "its floor lies deep, and above the head's underside"
    smooth, ridged = part("socket_cap_screw", knurl=0), part("socket_cap_screw")
    at = lambda m: m[0][(m[0][:, 2] > 0.5) & (m[0][:, 2] < 7.5) & (np.hypot(m[0][:, 0], m[0][:, 1]) > 0.45 * S.cap)]  # noqa: E731
    assert np.ptp(np.hypot(*at(ridged)[:, :2].T)) > 0.1 and np.ptp(np.hypot(*at(smooth)[:, :2].T)) < 1e-6


def test_a_nut_goes_on_its_bolt_and_a_washer_under_it():
    nut = part("hex_nut")[0]
    S = P.size(8)
    assert (nut[:, 2].min(), nut[:, 2].max()) == (pytest.approx(0.0), pytest.approx(S.nut))
    assert np.hypot(nut[:, 0], nut[:, 1]).min() == pytest.approx(S.d / 2 - G.THREAD_DEPTH * S.pitch)
    flat = part("washer")[0]
    r = np.hypot(flat[:, 0], flat[:, 1])
    assert (2 * r.min(), 2 * r.max(), np.ptp(flat[:, 2])) == tuple(map(pytest.approx, S.washer)) and flat[:, 2].min() == pytest.approx(0.0)
    with pytest.raises(ValueError):
        G.washer(10.0, 8.0)
    with pytest.raises(ValueError):
        G.washer(kind="star")


def test_a_spring_washer_is_split_and_its_ends_stand_apart():
    t = P.size(8).spring[2]
    loose, tight = G.washer(kind="spring")[0], G.washer(kind="spring", rise=0.05 * t)[0]
    assert np.ptp(loose[:, 2]) == pytest.approx(1.5 * t) and np.ptp(tight[:, 2]) == pytest.approx(1.05 * t)
    assert _holes(*G.washer(kind="spring", rise=0.0)) == 0, "nothing goes across the split"


def _holes(V, F):
    """Through holes of one closed body, from Euler's number."""
    edges = len({tuple(sorted(e)) for f in F for e in zip(f, f[1:] + f[:1])})
    return (2 - (len(V) - edges + len(F))) // 2


def test_a_snap_ring_is_open_and_has_two_plier_holes():
    V, F = part("snap_ring")
    assert _holes(V, F) == 2 and _holes(*part("washer")) == 1 and _holes(*part("hex_bolt")) == 0
    thick, groove, lug, wide, hole = P.snap_ring_size(25)
    r, a = np.hypot(V[:, 0], V[:, 1]), np.degrees(np.arctan2(V[:, 1], V[:, 0]))
    assert np.abs(a).min() == pytest.approx(8.0, abs=0.5), "its opening, at angle 0"
    assert 2 * r.min() == pytest.approx(groove, rel=0.01) and r.max() == pytest.approx(groove / 2 + lug, rel=0.02) and np.ptp(V[:, 2]) == pytest.approx(thick)
    back, side = r[np.abs(a) > 175].max(), r[(np.abs(a) > 55) & (np.abs(a) < 65)].max()
    assert back > side + 0.2, "widest opposite its opening"


# ---------------------------------------------------------------- geom: springs


def test_a_spring_stands_flat_and_as_long_as_asked():
    V, _ = part("coil_spring")
    assert (V[:, 2].min(), V[:, 2].max()) == (pytest.approx(0.0), pytest.approx(38.0))
    assert np.isclose(V[:, 2], 0.0).sum() > 30 and np.isclose(V[:, 2], 38.0).sum() > 30, "both ends are ground"
    r = np.hypot(V[:, 0], V[:, 1])
    assert 2 * r.max() == pytest.approx(18.0, rel=0.01) and 2 * r.min() == pytest.approx(14.0, rel=0.02)
    assert np.isclose(part("coil_spring", ends="closed")[0][:, 2], 0.0).sum() < 10


def test_a_pressed_spring_keeps_its_points():
    long, short = G.coil_spring(2.0, 18.0, 7.0, 38.0), G.coil_spring(2.0, 18.0, 7.0, 24.0)
    assert long[1] == short[1] and len(long[0]) == len(short[0]), "a film can move from one to the other"
    assert P.self_crossings(*G.coil_spring(2.0, 18.0, 7.0, 24.0, detail=0.5)) == []
    left = G.coil_spring(hand=-1)[0]
    assert np.allclose(np.sort(left[:, 2]), np.sort(long[0][:, 2]))


def test_a_spring_that_cannot_be_is_refused():
    for kw in (dict(d_wire=9.0), dict(d_wire=0.5, d_outer=30.0), dict(free_length=10.0), dict(ends="hooked")):
        with pytest.raises(ValueError):
            G.coil_spring(**kw)


# ---------------------------------------------------------------- geom: bearings


def test_a_ball_bearings_pieces():
    p = G.ball_bearing_parts(25.0, 52.0, 15.0, 8)
    count = lambda m: len(P.mesh_report(*m)["volumes"])  # noqa: E731
    assert list(p) == ["inner", "outer", "balls", "cage"] and [count(p[k]) for k in ("inner", "outer", "balls")] == [1, 1, 8]
    assert count(p["cage"]) == 2 + 2 * 8, "two ribbons and a rivet head on both sides between the balls"
    r = lambda m: np.hypot(m[0][:, 0], m[0][:, 1])  # noqa: E731
    assert 2 * r(p["inner"]).min() == pytest.approx(25.0) and 2 * r(p["outer"]).max() == pytest.approx(52.0)
    assert all(abs(m[0][:, 2]).max() <= 7.5 + 1e-9 for m in p.values()), "nothing stands out of its sides"
    assert list(G.ball_bearing_parts(shield=True)) == ["inner", "outer", "balls", "cage", "shield"]


def test_a_ball_lies_in_its_race():
    p = G.ball_bearing_parts(25.0, 52.0, 15.0, 8)
    pitch = (25.0 + 52.0) / 4
    ball = max(np.linalg.norm(p["balls"][0][: len(p["balls"][0]) // 8] - (pitch, 0, 0), axis=1))
    assert 2 * ball == pytest.approx(P.BALL_SHARE * (52.0 - 25.0) / 2)
    race = np.hypot(*p["inner"][0][:, :2].T)[np.abs(p["inner"][0][:, 2]) < 1e-6]
    assert pitch - ball - race.max() == pytest.approx(P.LIFT, abs=0.03), "on it, not in it"


@pytest.mark.parametrize("kind", ["cylindrical", "tapered"])
def test_a_roller_bearings_pieces(kind):
    p = G.roller_bearing_parts(25.0, 52.0, 15.0, 12, kind)
    count = lambda m: len(P.mesh_report(*m)["volumes"])  # noqa: E731
    assert list(p) == ["inner", "outer", "rollers", "cage"] and [count(m) for m in p.values()] == [1, 1, 12, 1]
    assert _holes(*p["cage"]) == 13, "a window for every roller, and the shaft's"


def test_tapered_rollers_lean_and_straight_ones_do_not():
    lean = {}
    for kind in ("cylindrical", "tapered"):
        V = G.roller_bearing_parts(kind=kind)["rollers"][0]
        one = V[: len(V) // 12]
        d = np.linalg.eigh(np.cov(one.T))[1][:, -1]  # its longest way
        lean[kind] = math.degrees(math.atan2(abs(d[0]), abs(d[2])))
    assert lean["cylindrical"] < 0.5 and lean["tapered"] == pytest.approx(G.TAPER, abs=2.5)


def test_a_bearing_that_cannot_be_is_refused():
    for f, kw in ((G.ball_bearing, dict(d_bore=60.0)), (G.ball_bearing, dict(balls=2)), (G.roller_bearing, dict(rollers=3)), (G.roller_bearing, dict(kind="needle"))):
        with pytest.raises(ValueError):
            f(**kw)


# ---------------------------------------------------------------- geom: hoses and clamps


def test_a_hose_follows_its_points():
    path = [(0, 0, 0), (0, 0, 40), (30, 0, 70), (90, 0, 70)]
    V, F = G.braided_hose_parts(path, 10.0)["hose"]
    assert np.linalg.norm(V[:28].mean(0) - path[0]) < 0.1 and np.linalg.norm(V[-28:].mean(0) - path[-1]) < 0.1
    line = G.hose_path(path, 1.0)
    for p in path:
        assert np.linalg.norm(line - p, axis=1).min() < 0.6, "through every point"
    step = np.linalg.norm(np.diff(line, axis=0), axis=1)
    assert np.ptp(step) < 0.05, "in even steps"
    with pytest.raises(ValueError):
        G.hose_path([(0, 0, 0)], 1.0)


def test_a_hoses_weave_closes_round_it():
    """The weave's picture needs a place for every corner of every face; the last column runs to 1, not back to 0."""
    for detail in (1.0, 0.5):
        F = G.braided_hose_parts(detail=detail)["hose"][1]
        uv = np.array(G.braided_hose_uv(detail=detail))
        assert len(uv) == sum(len(f) for f in F)
        sides = uv[: 4 * (len(F) - 2)].reshape(-1, 4, 2)
        assert np.ptp(sides[..., 1], axis=1).max() < 0.2 and sides[..., 1].max() == pytest.approx(1.0) and np.all(np.diff(sides[:, 0, 0]) >= -1e-12)
    line = G.hose_path(G.HOSE, 0.6)
    assert uv[:, 0].max() * math.pi * 12.0 == pytest.approx(np.linalg.norm(np.diff(line, axis=0), axis=1).sum(), rel=0.03), "in lengths of its own girth"


def test_the_fittings_hold_the_hose():
    p = G.braided_hose_parts()
    assert len(P.mesh_report(*p["fittings"])["volumes"]) == 2 and "fittings" not in G.braided_hose_parts(fittings=False)
    assert P.self_crossings(*both(*G.braided_hose_parts(detail=0.5).values())) == []


@pytest.mark.parametrize("d,w", [(20.0, 9.0), (40.0, 12.0)])
def test_a_clamp_sits_on_its_hose(d, w):
    p = G.hose_clamp_parts(d, w)
    V = p["band"][0]
    r = np.hypot(V[:, 0], V[:, 1])
    assert r.min() == pytest.approx(d / 2 + P.LIFT, abs=0.03) and np.ptp(V[:, 2]) == pytest.approx(w)
    assert _holes(V[len(V) - len(G.hose_clamp_parts(d, w)["band"][0]):], p["band"][1]) >= 3, "slots in its tail"
    hose = G._solid([(d / 2, -20.0), (d / 2, 20.0)], 72)
    assert P.self_crossings(*both(hose, G.hose_clamp(d, w, detail=0.5))) == []


# ---------------------------------------------------------------- geom: setting them out


def test_a_circle_of_bolts():
    head = G.hex_bolt(8, 0, axis="x")
    V, F = G.circle(head, 40.0, 6)
    assert P.solid_problems(V, F, bodies=6) == []
    middles = V.reshape(6, -1, 3).mean(1)
    assert np.allclose(np.hypot(middles[:, 1], middles[:, 2]), 40.0, atol=0.02) and middles[0][2] == pytest.approx(40.0, abs=0.02)
    again, other, alike = G.circle(head, 40.0, 6)[0], G.circle(head, 40.0, 6, clock=5)[0], G.circle(head, 40.0, 6, clock=None)[0]
    assert np.allclose(V, again) and not np.allclose(V, other), "the same throw of the dice every time"
    own = alike.reshape(6, -1, 3) - alike.reshape(6, -1, 3).mean(1, keepdims=True)
    assert np.allclose(own, own[0]) and not np.allclose(V.reshape(6, -1, 3)[1] - middles[1], V.reshape(6, -1, 3)[0] - middles[0]), "real heads never stand all the same way"


def test_every_budget_has_its_part():
    assert set(G.PARTS) | {"garage"} == set(P.POLY_BUDGET)


# ---------------------------------------------------------------- props: the garage

ON_THE_WALL = dict(floor=None, wall=0.0)
PROPS = {
    "castor": (lambda: D.Kit().put(D.castor(), 0, 0, 130), {}), "tool_chest": (D.tool_chest, {}), "toolbox": (D.toolbox, {}), "workbench": (D.workbench, {}), "vice": (D.vice, {}),
    "tyre_stack": (lambda: D.tyre_stack(2, detail=0.38), {}), "tyre_rack": (lambda: D.tyre_rack(tyres=1, detail=0.38), {}), "drum": (D.drum, {}), "paint_can": (D.paint_can, {}), "oil_tin": (D.oil_tin, {}),
    "oiler": (D.oiler, {}), "carton": (D.carton, {}), "slat_crate": (D.slat_crate, {}), "pallet": (D.pallet, {}), "shelves": (D.shelves, {}), "tool_board": (D.tool_board, ON_THE_WALL),
    "trolley_jack": (D.trolley_jack, {}), "shutter": (D.shutter, {}), "room": (D.room, dict(wall=4300.0)),
}


@pytest.mark.parametrize("name", sorted(PROPS))
def test_a_prop_is_solid_and_whole_and_stands_on_something(name):
    """No part through another, none in the air (the owner's rule), every one a closed body."""
    make, held = PROPS[name]
    kit = make()
    for key, mesh in kit.meshes().items():
        assert P.solid_problems(*mesh) == [], key
    V, F = kit.whole()
    assert P.self_crossings(V, F) == []
    assert P.floating(V, F, reach=1.5, step=30.0, **held) == [], "a millimetre and a half: a round side's flats lie that far inside its circle"
    if not held:
        assert V[:, 2].min() == pytest.approx(0.0, abs=0.05), "it stands on the floor"


def test_the_checks_see_a_thing_in_the_air():
    table = D.Kit().add("a", D._box(0, 0, 0, 100, 100, 50)).add("b", D._box(20, 20, 50 + P.LIFT, 60, 60, 70))
    assert P.floating(*table.whole()) == [] and list(P.body_gaps(*table.whole())) == [(0, 1)]
    table.add("c", D._box(70, 70, 53, 80, 80, 60))
    assert P.floating(*table.whole()) == [(75.0, 75.0, 56.5)]
    assert P.floating(*table.whole(), reach=3.5) == []
    assert P.floating(*D._box(0, 0, 90, 10, 10, 100), floor=None, wall=10.0) == []
    a, b = D._box(0, 0, 0, 10, 10, 10), D._box(5, 5, 5, 20, 20, 20)
    assert P.crossings_between(a, b) > 0 and P.crossings_between(a, D._box(0, 0, 10.1, 10, 10, 20)) == 0 and P.crossings_between(a, D._box(50, 0, 0, 60, 10, 10)) == 0


def test_no_prop_of_the_garage_stands_in_another():
    props = D.garage_props()
    names = [n for n, _ in props]
    assert len(set(names)) == len(names)
    whole = {n: k.whole() for n, k in props}
    assert [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if P.crossings_between(whole[a], whole[b])] == []


def test_the_garage_takes_the_old_ones_place(without_blender):
    """The same form, metres, the same room, a material for every key, no more faces than its budget (EP.79's has 73,274)."""
    old = without_blender("benchmarks.synchronizer.sync_set")
    was, now = old.garage(), D.garage_detail()
    assert sum(len(F) for _, F in now.values()) <= P.POLY_BUDGET["garage"]
    assert set(was) <= set(now) | {"cardboard"}, "every material of the old one has its place"
    size = lambda g: (np.min([V.min(0) for V, _ in g.values()], 0), np.max([V.max(0) for V, _ in g.values()], 0))  # noqa: E731
    assert np.allclose(size(was), size(now), atol=0.02), "the same walls and roof"
    assert (D.BACK, D.LEFT, D.RIGHT, D.HIGH, D.ROOF) == (old.BACK, old.LEFT, old.RIGHT, old.HIGH, old.ROOF)
    front = min(V[:, 1].min() for k, (V, _) in now.items() if k not in ("wall", "roof"))
    assert front > 4.3 - 1.75, "nothing comes nearer to the set than the old props did"


def test_every_key_of_the_garage_has_a_material(look):
    mats = D.garage_detail_materials()
    assert set(D.garage_kit()) <= set(mats) and all(m["realism_wear"] == P.WEAR_MARK for m in mats.values())
    assert len({m.name for m in mats.values()}) == len(mats), "no two of one name"


# ---------------------------------------------------------------- look: the materials, put together without Blender


class Socket:
    def __init__(self, node, key):
        self.node, self.key, self.default_value, self.links = node, key, 0.0, []

    is_linked = property(lambda self: bool(self.links))
    type = property(lambda self: "RGBA" if self.key == "Base Color" else "VALUE")


class Sockets(dict):
    """Every name and every number is a socket, as long as it is no property of the node."""

    def __init__(self, node):
        super().__init__()
        self.node = node

    def __getitem__(self, key):
        return [self[i] for i in range(key.stop)] if isinstance(key, slice) else super().__getitem__(key)

    def __missing__(self, key):
        self[key] = Socket(self.node, key)
        return self[key]

    def __contains__(self, key):
        return not hasattr(Node, key)


class Node:
    operation = use_clamp = data_type = blend_type = interpolation_type = noise_dimensions = vector_type = convert_from = convert_to = None
    samples = inside = only_local = uv_map = attribute_name = attribute_type = space = direction_type = None

    def __init__(self, kind):
        self.bl_idname = self.name = kind
        self.type = {"ShaderNodeBsdfPrincipled": "BSDF_PRINCIPLED", "ShaderNodeOutputMaterial": "OUTPUT_MATERIAL"}.get(kind, kind)
        self.inputs, self.outputs = Sockets(self), Sockets(self)
        elements = [NS(position=0.0, color=(0, 0, 0, 1)), NS(position=1.0, color=(1, 1, 1, 1))]
        self.color_ramp = NS(interpolation="", elements=type("Elements", (list,), {"new": lambda own, at: own.append(NS(position=at, color=None))})(elements))


class Nodes(list):
    def new(self, kind):
        self.append(Node(kind))
        return self[-1]

    def __getitem__(self, key):
        return next(n for n in self if n.name == key) if isinstance(key, str) else super().__getitem__(key)


class Links:
    def new(self, a, b):
        assert isinstance(a, Socket) and isinstance(b, Socket), (a, b)
        b.links = [NS(from_socket=a, to_socket=b)]

    def remove(self, link):
        link.to_socket.links = []


class Material(dict):
    """A material as bpy.data.materials.new gives it."""

    use_nodes = False
    __bool__ = lambda self: True  # noqa: E731  (an empty dictionary is not)

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.node_tree = NS(nodes=Nodes(), links=Links())
        b = self.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        b.name, b.inputs["Base Color"].default_value = "Principled BSDF", (0.8, 0.8, 0.8, 1.0)
        self.node_tree.nodes.new("ShaderNodeOutputMaterial")

    __hash__ = object.__hash__


@pytest.fixture
def without_blender(monkeypatch):
    """The bpy modules on a machine without Blender; afterwards none of what they were imported into is left for another test."""
    bpy = MagicMock()
    bpy.data.materials.new = Material
    for name, fake in (("bpy", bpy), ("bmesh", MagicMock()), ("mathutils", MagicMock())):
        monkeypatch.setitem(sys.modules, name, fake)
    before = set(sys.modules)
    yield lambda name: importlib.import_module(name)
    for name in set(sys.modules) - before:
        if name.startswith("benchmarks"):
            module, (parent, _, child) = sys.modules.pop(name), name.rpartition(".")
            if getattr(sys.modules.get(parent), child, None) is module:
                delattr(sys.modules[parent], child)


@pytest.fixture
def look(without_blender):
    return without_blender("benchmarks.detail.look")


def upstream(socket):
    """Every node a socket's value comes from."""
    seen, todo = [], [k.from_socket.node for k in socket.links]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.append(n)
            todo += [k.from_socket.node for s in n.inputs.values() for k in s.links]
    return seen


def principled(mt):
    return mt.node_tree.nodes["Principled BSDF"]


def test_every_row_has_its_material(look):
    assert set(look.BUILDERS) == set(P.PRESETS)
    for name in ("cast_iron", "turned_steel", "tempered_steel", "aged_brass", "aged_bronze", "sawn_steel", "as_sawn", "braided_hose_material",
                 "tool_chest_paint", "oil_can_tin", "bench_wood", "crate", "cardboard", "tyre_rack", "apply", "obj"):
        assert callable(getattr(look, name)) and getattr(look, name).__doc__, name


@pytest.mark.parametrize("kind", sorted(P.PRESETS))
def test_a_material_is_put_together(kind, look):
    mt = look.BUILDERS[kind]()
    b = principled(mt)
    assert mt.name.startswith("Detail ") and all(b.inputs[k].links for k in ("Base Color", "Normal"))
    assert b.inputs["Roughness"].links or b.inputs["Roughness"].default_value == P.PRESETS[kind].rough
    kinds = [n.bl_idname for n in mt.node_tree.nodes]
    assert "ShaderNodeTexImage" not in kinds, "no scan: a render box needs no file for it"
    assert kinds.count("ShaderNodeAmbientOcclusion") <= 2 and "ShaderNodeBevel" not in kinds


@pytest.mark.parametrize("kind", sorted(P.PRESETS))
def test_every_number_of_a_row_is_used(kind, look, monkeypatch):
    """A number that no material reads is a promise nobody keeps."""
    read = set()

    class Spy:
        def __init__(self, p):
            self.p = p

        def __getattr__(self, name):
            read.add(name)
            return getattr(self.p, name)

    monkeypatch.setattr(look, "replace", lambda p, **kw: Spy(dataclasses.replace(p, **kw)))
    look.BUILDERS[kind](**({"tape": ("y", 0.0, 50.0)} if kind == "cardboard" else {}))
    assert {f.name for f in dataclasses.fields(P.PRESETS[kind])} <= read


@pytest.mark.parametrize("kind", sorted(P.PRESETS))
def test_no_rays_in_the_relief(kind, look):
    """Blender works a bump's height out three times for every look at a point: an edge's rays in there cost three times as much."""
    for n in look.BUILDERS[kind]().node_tree.nodes:
        if n.bl_idname == "ShaderNodeBump":
            assert "ShaderNodeAmbientOcclusion" not in [m.bl_idname for m in upstream(n.inputs["Height"])]
            assert n.inputs["Distance"].default_value in (P.UNIT, P.MM), "as deep as the row says, in the part's own millimetres"


def test_the_marks_keep_their_size_when_a_part_is_drawn_larger(look):
    scale = lambda mt: next(n.inputs["Scale"].default_value for n in mt.node_tree.nodes if n.operation == "SCALE")  # noqa: E731
    assert scale(look.cast_iron()) == pytest.approx(1 / 0.0025) and scale(look.cast_iron(unit=P.MM)) == pytest.approx(1000.0)
    assert scale(look.tool_chest_paint()) == pytest.approx(1000.0), "a prop is drawn at its real size"


def test_a_row_can_be_changed_by_name(look):
    assert principled(look.cast_iron("Housing", rough=0.7, tone=(0.4, 0.4, 0.4))).inputs["Roughness"].default_value == 0.7
    with pytest.raises(TypeError):
        look.cast_iron(shine=3.0)
    with pytest.raises(ValueError):
        look.tempered_steel(field="sideways")
    with pytest.raises(ValueError):
        look.braided_hose_material(strands=13)


def value(socket, scene):
    """What a chain of plain numbers comes to, worked out as Blender does; scene: what the camera and the picture's size are."""
    n = socket.node
    v = lambda k: value(n.inputs[k].links[0].from_socket, scene) if n.inputs[k].links else n.inputs[k].default_value  # noqa: E731
    if n.bl_idname == "ShaderNodeAttribute":
        assert n.attribute_type == "VIEW_LAYER"
        return scene[n.attribute_name]
    if n.bl_idname == "ShaderNodeCameraData":
        assert socket.key == "View Distance"
        return scene["far"]
    if n.bl_idname == "ShaderNodeMapRange":
        assert n.interpolation_type == "SMOOTHSTEP"
        return v("To Min") + (v("To Max") - v("To Min")) * float(P.smoothstep(v("From Min"), v("From Max"), v("Value")))
    assert n.bl_idname == "ShaderNodeMath"
    return {"MULTIPLY": lambda a, b: a * b, "DIVIDE": lambda a, b: a / b, "MAXIMUM": max, "MINIMUM": min}[n.operation](v(0), v(1))


@pytest.mark.parametrize("unit", (P.UNIT, P.MM))
def test_a_material_knows_how_large_a_pixel_is(unit, look):
    """The nodes and params.pixel_mm / params.drawn are the same sum."""
    m = look._Mat("x", P.TURNED_STEEL, unit)
    for far, lens, wide, share in ((0.5, 96.0, 1080, 100), (0.5, 96.0, 1080, 25), (4.0, 50.0, 1080, 50)):
        scene = {"far": far, **dict(zip(P.LENS, (36.0, lens, wide, share)))}
        px = P.pixel_mm(far / unit, lens, wide * share / 100)
        assert value(m.pixel(), scene) == pytest.approx(px)
        for mm in (0.1, 0.46, 2.8, 30.0):
            assert value(m.drawn(mm), scene) == pytest.approx(P.drawn(mm, px))
            assert value(m.drawn(mm, P.DRAWN_HAIR), scene) == pytest.approx(P.drawn(mm, px, P.DRAWN_HAIR))
    assert value(m.drawn(0.46), {"far": 0.0, **dict.fromkeys(P.LENS, 0.0)}) == 1.0, "no camera: all of it"


@pytest.mark.parametrize("kind", sorted(set(P.PRESETS) - {"braided_hose", "braided_nylon"}))
def test_fine_relief_goes_with_the_distance(kind, look):
    mt = look.BUILDERS[kind]()
    bumps = [n for n in mt.node_tree.nodes if n.bl_idname == "ShaderNodeBump"]
    assert bumps and all("ShaderNodeCameraData" in [m.bl_idname for m in upstream(n.inputs["Height"])] for n in bumps)
    assert [n.bl_idname for n in mt.node_tree.nodes].count("ShaderNodeCameraData") == 1, "asked once"


@pytest.mark.parametrize("kind", sorted(P.PRESETS))
def test_no_material_wanders_over_a_mirrors_edge(kind, look):
    """EP.79's sawn faces did (0.26 to 0.42, times the wear layer), and the denoiser made stains and dashes of it."""
    rough = principled(look.BUILDERS[kind]()).inputs["Roughness"]
    if rough.links:
        n = rough.links[0].from_socket.node
        own = P.PRESETS[kind].rough >= P.MIRROR
        assert n.name == look.STEADY and (n.operation, n.inputs[1].default_value) == (("MAXIMUM", P.MATT) if own else ("MINIMUM", P.POLISHED))


def test_a_polished_part_stays_on_the_mirrors_side(look):
    n = principled(look.plated_steel("Ball", rough=0.13)).inputs["Roughness"].links[0].from_socket.node
    assert n.name == look.STEADY and n.operation == "MINIMUM" and n.inputs[1].default_value == P.POLISHED


def test_an_old_metal_can_be_steadied(look, without_blender):
    """One node for each shader of a film's own materials, after its wear layer."""
    RL = without_blender("benchmarks.realism.look")

    def old(rough, metal, linked=True):
        mt = Material("Sawn iron")
        mt.use_nodes = True
        b = principled(mt)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        if linked:
            mt.node_tree.links.new(mt.node_tree.nodes.new("ShaderNodeTexNoise").outputs[0], b.inputs["Roughness"])
        return mt

    iron = old(0.32, 1.0)
    assert RL.wear_material(iron, "metal", 1.0, True, 4.0) is True
    worn = principled(iron).inputs["Roughness"].links[0].from_socket
    assert look.steady(iron) == 1 and look.steady(iron) == 0, "once is enough"
    n = principled(iron).inputs["Roughness"].links[0].from_socket.node
    assert n.operation == "MAXIMUM" and n.inputs[0].links[0].from_socket is worn and n.inputs[1].default_value == P.MATT
    cone = old(0.20, 1.0)
    assert look.steady(cone) == 1 and principled(cone).inputs["Roughness"].links[0].from_socket.node.operation == "MINIMUM"
    assert look.steady(old(0.32, 0.0)) == 0, "paint is no mirror"
    assert look.steady(old(0.32, 1.0, linked=False)) == 0, "one number all over goes nowhere"
    assert all(look.steady(look.BUILDERS[k]()) == 0 for k in P.PRESETS), "the package's own are steady as they come"
    # a cut in a bright skin: each keeps its own side, and steady() does not polish the cut
    for skin in (look.plated_steel("Bright skin"), old(0.20, 1.0)):
        mt = look.as_sawn(skin, facing="x")
        mix = principled(mt).inputs["Roughness"].links[0].from_socket.node
        assert look.steady(mt) == 0 and principled(mt).inputs["Roughness"].links[0].from_socket.node is mix
        assert {k.from_socket.node.operation for s in mix.inputs.values() for k in s.links if k.from_socket.node.name == look.STEADY} == {"MINIMUM", "MAXIMUM"}
    assert look.steady(look.as_sawn(old(0.32, 1.0))) == 0


def test_the_wear_layer_keeps_its_hands_off(look, without_blender):
    """classify() would call them metal and paint whatever their names, and scratch them over (EP.79: "Sawn hub" got the curly scratches)."""
    from benchmarks.realism import params as RP

    RL = without_blender("benchmarks.realism.look")
    for kind in P.PRESETS:
        mt = look.BUILDERS[kind]()
        assert mt["realism_wear"] == P.WEAR_MARK
        assert RP.classify(P.PRESETS[kind].metallic, P.PRESETS[kind].rough, P.PRESETS[kind].tone, name=mt.name) in ("metal", "paint", "rubber")
        before = len(mt.node_tree.nodes)
        assert RL.wear_material(mt, "metal", 1.0, True, 4.0) is False and len(mt.node_tree.nodes) == before


def test_apply_makes_a_material_over_in_place(look):
    mt = Material("Housing iron")
    assert look.apply(mt, "cast_iron", rust=0.0) is mt and mt.name == "Housing iron" and mt["realism_wear"] == P.WEAR_MARK
    n = len(mt.node_tree.nodes)
    look.apply(mt, "cast_iron")
    assert len(mt.node_tree.nodes) == n, "nothing of the old one is left"
    assert principled(mt).inputs["Base Color"].links


def test_the_temper_ramp_is_the_tables(look):
    ramp = next(n for n in look.tempered_steel().node_tree.nodes if n.bl_idname == "ShaderNodeValToRGB").color_ramp
    assert [(e.position, tuple(e.color[:3])) for e in ramp.elements] == [(t, c) for t, c in P.TEMPER]
    for field in look.HEAT:
        mt = look.tempered_steel(field=field)
        kinds, read = {n.bl_idname for n in mt.node_tree.nodes}, {n.attribute_name for n in mt.node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"}
        assert ("heat" in read) == (field == "attribute") and ("ShaderNodeObjectInfo" in kinds) == (field == "object")


def test_a_sawn_face_has_no_rays_no_scratches_and_one_direction(look):
    kinds = [n.bl_idname for n in look.sawn_steel().node_tree.nodes]
    assert "ShaderNodeAmbientOcclusion" not in kinds and "ShaderNodeTexWhiteNoise" not in kinds, "nothing scattered on it"
    lines = [n for n in look.sawn_steel().node_tree.nodes if n.noise_dimensions == "1D"]
    assert len(lines) == 2 and lines[0].inputs["Scale"].default_value == pytest.approx(1 / P.SAWN_STEEL.pitch_mm)


def test_a_saw_can_cut_a_material_that_is_there(look):
    mt = look.cast_iron("Housing")
    skin = principled(mt).inputs["Base Color"].links[0].from_socket.node
    assert look.as_sawn(mt, facing="y", tone=(0.4, 0.4, 0.4)) is mt
    b = principled(mt)
    for k in ("Base Color", "Roughness", "Metallic", "Normal"):
        assert b.inputs[k].links, k
    assert skin in upstream(b.inputs["Base Color"]), "its skin is still there beside the cut"
    whole = look.as_sawn(look.cast_iron("Slab"))
    assert skin.bl_idname and "ShaderNodeAmbientOcclusion" not in [n.bl_idname for n in upstream(principled(whole).inputs["Base Color"])], "all of it cut: nothing of the skin"
    assert not principled(whole).inputs["Metallic"].links and principled(whole).inputs["Metallic"].default_value == P.SAWN_STEEL.metallic
    plain = Material("Plain")
    plain["realism_wear"] = None
    assert look.as_sawn(plain, facing="x")["realism_wear"] == P.WEAR_MARK
    # a second shader: only that one gets the marks, on the normal it has
    two = look.turned_steel("Wheel")
    skin, flat = principled(two).inputs["Base Color"].links[0].from_socket, Node("ShaderNodeCombineXYZ").outputs[0]
    face = two.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    face.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1.0)
    two.node_tree.links.new(flat, face.inputs["Normal"])
    look.as_sawn(two, node=face)
    assert principled(two).inputs["Base Color"].links[0].from_socket is skin and face.inputs["Base Color"].links
    assert face.inputs["Normal"].links[0].from_socket.node.inputs["Normal"].links[0].from_socket is flat


def test_no_scratch_and_no_crack_follows_a_noises_contour(look):
    """The line where a noise crosses its middle closes on itself: EP.79's curly scratches, and this package's first cracks in the wall (they
    read as scribbling). ABSOLUTE(noise - a number) is how one is made. (A dried stain's rim on brass is a closed line by nature.)"""
    for kind in P.PRESETS:
        for n in look.BUILDERS[kind]().node_tree.nodes:
            if n.operation == "ABSOLUTE" and n.inputs[0].links:
                inner = n.inputs[0].links[0].from_socket.node
                if inner.operation == "SUBTRACT" and inner.inputs[0].links:
                    assert inner.inputs[0].links[0].from_socket.node.bl_idname != "ShaderNodeTexNoise", kind


def test_a_flat_sheet_of_boards_can_have_its_gaps(look):
    plain, gaps = look.bench_wood(), look.bench_wood(joints=True)
    assert len(gaps.node_tree.nodes) > len(plain.node_tree.nodes)
    assert principled(gaps).inputs["Normal"].links and gaps["realism_wear"] == P.WEAR_MARK


# ---------------------------------------------------------------- gpu_guard: the graphics card's rule


class Cards(list):
    """Cycles' preferences on a machine with these devices."""

    compute_device_type = "NONE"
    devices = property(lambda self: self)

    def __init__(self, *kinds, missing=()):
        super().__init__(NS(name=f"{k} device", type=k, use=False) for k in kinds)
        self.missing = missing

    def get_devices_for_type(self, kind):
        if kind in self.missing:
            raise TypeError(f'enum "{kind}" not found')
        return [d for d in self if d.type in (kind, "CPU")]

    def forget(self):
        """What bpy.ops.wm.read_factory_settings() does to them."""
        self.compute_device_type = "NONE"
        for d in self:
            d.use = False


def machine(*kinds, **kw):
    cards = Cards(*kinds, **kw)
    return cards, NS(addons={"cycles": NS(preferences=cards)}), NS(cycles=NS(device="CPU", denoiser="OPENIMAGEDENOISE", adaptive_threshold=0.0051234, adaptive_min_samples=0))


@pytest.mark.parametrize("kinds,want", [(("CPU", "CUDA", "OPTIX"), "OPTIX"), (("CPU", "OPTIX", "OPTIX"), "OPTIX"), (("CPU", "CUDA"), "CUDA")])
def test_the_card_is_taken_optix_first(kinds, want):
    cards, prefs, sc = machine(*kinds)
    assert GG.force_gpu(sc, prefs) == [f"{want} device"] * kinds.count(want)
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and {d.type for d in cards if d.use} == {want}
    assert GG.card_problems(sc, prefs) == []


def test_a_blender_without_optix_takes_cuda():
    cards, prefs, sc = machine("CPU", "CUDA", missing=("OPTIX",))
    assert GG.force_gpu(sc, prefs) == ["CUDA device"]


def test_without_a_card_nothing_is_touched_and_the_run_can_end():
    cards, prefs, sc = machine("CPU")
    assert GG.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"
    assert GG.guard_after_reset(sc, prefs) == []
    for end in (lambda: GG.require_gpu([]), lambda: P.require_cards([]), lambda: GG.guard_after_reset(sc, prefs, require=True)):
        with pytest.raises(SystemExit) as stop:
            end()
        assert "--require-gpu" in str(stop.value.code), "a text: Python prints it and ends with 1"
    assert GG.require_gpu(["RTX"]) == ["RTX"]


def test_which_card():
    assert P.pick_device([("a", "CPU"), ("b", "CUDA"), ("c", "OPTIX")]) == "OPTIX" and P.pick_device(["CPU", "CUDA"]) == "CUDA"
    assert P.pick_device([]) is None and P.pick_device(None) is None and P.pick_device(["OPTIX", "CUDA"], prefer=("CUDA",)) == "CUDA"


def test_a_reset_forgets_the_card_and_the_guard_takes_it_again():
    """EP.74: the film was traced on the CPU of a rented machine."""
    cards, prefs, sc = machine("CPU", "OPTIX")
    GG.force_gpu(sc, prefs)
    cards.forget()
    sc.cycles.device = "CPU"
    assert len(GG.card_problems(sc, prefs)) == 3
    assert GG.guard_after_reset(sc, prefs) == ["OPTIX device"] and GG.card_problems(sc, prefs) == []


def test_a_card_that_does_not_stay_is_an_error():
    cards, prefs, _ = machine("CPU", "OPTIX")
    stubborn = NS(cycles=type("Cycles", (), {"device": property(lambda self: "CPU", lambda self, v: None)})())
    with pytest.raises(RuntimeError, match="not kept"):
        GG.guard_after_reset(stubborn, prefs)


def test_the_report_says_what_it_was_traced_on():
    cards, prefs, sc = machine("CPU", "CUDA")
    r = GG.device_record({"sc": sc, "cards": GG.force_gpu(sc, prefs)})
    assert (r["device"], r["cards"], r["profile"], r["noise_threshold"]) == ("GPU", ["CUDA device"], "quality", 0.00512)
    from benchmarks.synchronizer import render_sync_film as EP79

    assert EP79.device_record({"sc": sc, "cards": ["CUDA device"]}) == r and EP79.require_gpu(["x"]) == GG.require_gpu(["x"]), "the same as EP.79's"


EP79 = (ROOT / "benchmarks" / "synchronizer" / "render_sync_film.py").read_text()
TAKE, LAST = '    ctx["cards"] = force_gpu(ctx["sc"])', '    ctx["cards"] = force_gpu(sc)\n'
ASK = '    if a.require_gpu:\n        require_gpu(ctx["cards"])'


def broken(*swaps):
    out = EP79
    for a, b in swaps:
        assert a in out, a
        out = out.replace(a, b, 1)
    return out


def test_ep79s_renderer_keeps_the_rule():
    assert GG.check_renderer_gpu_order(EP79) == []


@pytest.mark.parametrize("why,source", [
    ("after render_setup nothing takes the card again", broken((LAST, ""))),
    ("only taken again under a condition", broken((LAST, "    if fx:\n        ctx['cards'] = force_gpu(sc)\n"))),
    ("after the CPU is set nothing", broken((LAST, LAST + '    sc.cycles.device = "CPU"\n'))),
    ("main() does not take the card again", broken((TAKE, "    pass"))),
    ("main(), line", broken((TAKE, "    if a.film_light:\n    " + TAKE))),
    ("is thrown away", broken((TAKE, '    force_gpu(ctx["sc"])'))),
    ("there is no --require-gpu", broken(('"--require-gpu"', '"--card"'))),
    ("--require-gpu does nothing", broken((ASK, "    if a.require_gpu:\n        print(ctx['cards'])"))),
    ("require_gpu comes after the first frame", broken((ASK, "    if False:\n        pass"), ("\n    (a.out / f\"sync-film-frames-", "\n" + ASK + "\n    (a.out / f\"sync-film-frames-"))),
    ("asked before the card is taken for the last time", broken((TAKE, ASK + "\n" + TAKE), (ASK + "  #", "    if False:\n        pass  #"))),
    ("there is no main()", EP79.replace("def main():", "def run():")),
])
def test_a_renderer_that_would_lose_the_card_is_found(why, source):
    found = GG.check_renderer_gpu_order(source)
    assert any(why in q for q in found), found


def test_the_shared_guard_keeps_the_rule_too():
    """What an EP.81 renderer looks like with this module (docs/detail-assets.md)."""
    good = """
from benchmarks.detail import gpu_guard as GG
def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    WS.render_setup(sc, 16)
    RL.upgrade(sc, cam, parts)
    return {"sc": sc, "cards": GG.guard_after_reset(sc)}
def draw(ctx, f):
    RL.render_frame(ctx, f)
def main():
    p.add_argument("--require-gpu", action="store_true")
    ctx = build(a)
    ctx["cards"] = GG.force_gpu(ctx["sc"])
    if a.require_gpu:
        GG.require_gpu(ctx["cards"])
    for f in frames:
        draw(ctx, f)
"""
    assert GG.check_renderer_gpu_order(good) == []
    late = good.replace("    for f in frames:\n        draw(ctx, f)\n", "").replace("    ctx = build(a)\n", "    ctx = build(a)\n    draw(ctx, 0)\n")
    assert any("first frame" in q for q in GG.check_renderer_gpu_order(late))


# ---------------------------------------------------------------- the demo's bench


@functools.lru_cache(maxsize=None)
def bench(after) -> dict:
    return {q.name: q for q in DS.pieces(after)}


def test_every_new_part_on_the_demos_bench_is_a_solid():
    for q in bench(True).values():
        assert P.solid_problems(*q.placed()) == [], q.name
        assert q.slots is None or (len(q.slots) == len(q.mesh[1]) and max(q.slots) < len(q.mats)), q.name
        assert q.uv is None or len(q.uv) == sum(map(len, q.mesh[1])), q.name


def test_nothing_on_the_demos_bench_hangs_in_the_air_or_goes_through_its_neighbour():
    placed = {n: q.placed() for n, q in bench(True).items()}
    assert P.floating(*G.join(*placed.values()), reach=0.6) == []
    apart = lambda A, B: np.any(A[0].min(0) > B[0].max(0)) or np.any(B[0].min(0) > A[0].max(0))  # noqa: E731
    pairs = [(a, b) for a, b in itertools.combinations(placed, 2) if not apart(placed[a], placed[b])]
    assert len(pairs) > 20, "a bearing on its shaft, washers under their bolts"
    assert [(a, b) for a, b in pairs if P.crossings_between(placed[a], placed[b])] == []


def test_before_and_after_are_the_same_things_in_the_same_places():
    old, new = bench(False), bench(True)
    assert set(new) - set(old) == {"Bearing cage", "Roller cage", "Clamp screw"} and set(old) <= set(new)
    for n, q in old.items():
        A, B = q.placed()[0], new[n].placed()[0]
        assert np.abs(A.min(0) - B.min(0)).max() < 2.5 and np.abs(A.max(0) - B.max(0)).max() < 2.5, n
    for n in ("Pedestal", "Shaft", "Hot ring", "Bush", "Bar"):  # (there only the material may differ)
        assert np.array_equal(old[n].mesh[0], new[n].mesh[0]) and old[n].mesh[1] == new[n].mesh[1] and old[n].slots == new[n].slots, n


def test_every_view_looks_at_something_that_is_there_and_stays_small():
    for name, v in DS.VIEWS.items():
        assert set(v["hero"]) <= set(bench(False)), name
        w, h = v.get("size", DS.CLOSE_UP)
        assert w <= 540 and h <= 960, name
        assert DS.eye(v)[2] > 10.0, f"{name}: the lens is in the bench"
    assert not list(PACKAGE.glob("render_*.py")), "a file of that name counts as an episode's renderer (tests/test_realism_upgrades.py)"


def test_the_sheets_stay_under_their_limit(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    rng = np.random.default_rng(3)
    for wide, close in DS.SHEETS.values():
        assert {v for v, _ in close} <= set(DS.VIEWS)
        for name in (wide, *(v for v, _ in close)):
            w, h = DS.VIEWS.get(name, {"size": DS.GARAGE}).get("size", DS.CLOSE_UP)
            for which in ("before", "after"):
                Image.fromarray(rng.integers(90, 130, (h, w, 3), np.uint8)).save(tmp_path / f"{which}-{name}.png")
    sizes = DS.sheets(tmp_path, tmp_path / "out")
    assert set(sizes) == {"detail-assets-before-after.jpg", "detail-assets-parts-garage.jpg"}
    for name, size in sizes.items():
        assert size == (tmp_path / "out" / name).stat().st_size <= 400_000
        with Image.open(tmp_path / "out" / name) as im:
            assert im.width == 1080


# ---------------------------------------------------------------- in_film: EP.79's own frames


@pytest.fixture
def in_film(without_blender):
    return without_blender("benchmarks.detail.in_film")


def test_a_films_metals_can_be_answered_from_here(in_film, look):
    from benchmarks.synchronizer import sync_geom

    asked = {m for (_, _, _, mats) in sync_geom.parts().values() for m in mats}
    ours = in_film.metals({"floor": "the film's own"})
    assert ours.pop("floor") == "the film's own" and set(ours) <= asked and len(ours) >= 25, "keys the film's parts really ask for"
    for key, mt in ours.items():
        assert mt["realism_wear"] == P.WEAR_MARK and mt.name.startswith("Detail "), key
        assert look.steady(mt) == 0, f"{key}: on one side of a mirror's edge as it comes"
    assert len({mt.name for mt in ours.values()}) == len(ours)


def test_the_film_gets_its_own_answers_back(in_film, without_blender, monkeypatch):
    S, F = without_blender("benchmarks.synchronizer.sync_set"), without_blender("benchmarks.synchronizer.render_sync_film")
    own, seen = (S.materials, S.build_yard), []

    def stop(source, samples):
        seen.append((S.materials, S.build_yard))
        raise RuntimeError("no Blender here")

    monkeypatch.setattr(F, "build", stop)
    for how in in_film.HOW:
        with pytest.raises(RuntimeError):
            in_film.build(how, 4)
        assert (S.materials, S.build_yard) == own, "whatever happens"
    assert seen[0] == seen[1] == own and seen[2][0] is not own[0] and seen[2][1] is not own[1], "only 'after' is answered from here"


def test_the_films_sheet_stays_under_its_limit(in_film, tmp_path):
    Image = pytest.importorskip("PIL.Image")
    rng = np.random.default_rng(5)
    for f, (top, foot) in in_film.FRAMES.items():
        for how in in_film.HOW:
            Image.fromarray(rng.integers(90, 125, (round(640 * (foot - top)), 360, 3), np.uint8)).save(tmp_path / f"{how}-ep79-{f:04d}.png")
    assert in_film.sheet(tmp_path, tmp_path / "out") == (tmp_path / "out" / in_film.SHEET).stat().st_size <= 400_000


# ---------------------------------------------------------------- the guide

GUIDE = ROOT / "docs" / "detail-assets.md"


def test_the_guide_names_every_module_part_material_and_prop():
    text = GUIDE.read_text()
    for path in PACKAGE.glob("*.py"):
        assert f"`{path.name}`" in text, path.name
    for name in (*G.PARTS, *P.PRESETS, "garage_detail", "guard_after_reset", "check_renderer_gpu_order", "as_sawn", "temper_colour"):
        assert name in text, name
    for name, most in P.POLY_BUDGET.items():
        assert f"{most:,}" in text, f"{name}'s budget"


def test_the_guides_own_renderer_keeps_the_cards_rule():
    blocks = GUIDE.read_text().split("```python\n")[1:]
    code = [b.split("```")[0] for b in blocks]
    assert code
    for c in code:
        compile(c, str(GUIDE), "exec")
    whole = [c for c in code if "def main" in c]
    assert len(whole) == 1 and GG.check_renderer_gpu_order(whole[0]) == []


def test_the_evidence_is_there_and_small():
    found = sorted((ROOT / "docs" / "evidence").glob("detail-assets-*"))
    assert found and all(f.suffix == ".jpg" and f.stat().st_size <= 400_000 for f in found)
    assert all(f.name in GUIDE.read_text() for f in found)


def test_no_model_and_no_letters_in_the_package():
    for path in PACKAGE.glob("*.py"):
        tree = ast.parse(path.read_text())
        assert ast.get_docstring(tree), path.name
        assert not any(isinstance(n, ast.Attribute) and n.attr in ("text_add", "FONT") for n in ast.walk(tree)), "no text object"
