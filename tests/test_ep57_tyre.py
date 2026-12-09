"""EP.57: the parts never pass through each other (owner, 2026-12-09), checked on the numbers the renderer builds from."""
import math

import numpy as np

from benchmarks.tyre_hairs import hair_geom as G


def _surface_r(theta, x):
    return G.crown_r(x) - G.tread_depth(theta, x)


def test_tread_is_real_size():
    assert abs(G.R - 0.3172) < 0.0005                       # 225/45 R17: 634 mm across
    d = G.tread_depth(0.0, np.linspace(-G.CROWN_HALF, G.CROWN_HALF, 2000))
    assert 0.0075 <= d.max() <= G.DEPTH + 1e-9               # the grooves are full depth
    assert (d < 1e-4).mean() > 0.45                          # and most of the crown is block top (rubber on the road)


def test_hairs_stand_clear_of_the_tread():
    for h in G.hair_paths():
        for k, p in enumerate(h["pts"][2:], 2):              # past the root
            th = math.atan2(p[0], p[2]) % (2 * math.pi)
            r = math.hypot(p[0], p[2])
            if abs(p[1]) <= G.CROWN_HALF:
                assert r > _surface_r(th, p[1]) + G.HAIR_R0 * 0.9, (h["theta"], h["x"], k)


def test_mould_closes_just_clear_of_the_rubber():
    th, xs, face = G.segment_face(3, 1536, 200)
    _th, _xs, tr = G._crown_grid(1536, 200)
    rows = np.rint(th / (2 * math.pi / 1536)).astype(int)
    clear = face - tr[rows]
    assert clear.min() >= G.GAP - 1e-12                                 # shut, the steel is clear of the rubber everywhere
    assert (clear < G.GAP + 1e-4).mean() > 0.8                          # and hugs it over the block tops and groove floors


def test_segment_slides_open_without_touching_the_rubber():
    n, nc, k = 1536, 200, 3
    h = 2 * math.pi / n
    th, xs, face = G.segment_face(k, n, nc)
    _th, _xs, tr = G._crown_grid(n, nc)
    mid = (k + 0.5) * 2 * math.pi / G.SEGMENTS
    T = np.broadcast_to(th[:, None], face.shape)
    for d in np.linspace(0.0, 0.0105, 85):
        px, pz = face * np.sin(T) + d * math.sin(mid), face * np.cos(T) + d * math.cos(mid)
        r = np.hypot(px, pz)
        cell = np.floor((np.arctan2(px, pz) % (2 * math.pi)) / h).astype(int)
        cols = np.arange(nc)[None, :]
        top = np.maximum(tr[cell % n, cols], tr[(cell + 1) % n, cols])  # the highest corner of the tyre facet under each point
        top[:, 1:] = np.maximum(top[:, 1:], top[:, :-1])
        assert (r - top).min() > 0.0001, d


def test_rubber_never_enters_the_steel():
    xs = np.linspace(*G.SEC_X, 3000)
    for level in np.linspace(-0.012, 0.004, 40):
        assert (G.mould_face(xs) - G.rubber_top(xs, level) >= G.GAP - 1e-12).all()
    assert G.air_pockets(-0.012) and not G.air_pockets(0.004)


def test_spring_vent_clears_its_neighbours():
    V = G.Valve
    for closed in (0.0, 0.5, 1.0):
        c = V.coil(closed)
        rad = np.hypot(c[:, 0], c[:, 1])
        assert (rad - V.WIRE_R > V.STEM_R + 0.00005).all()            # round the stem, not through it
        above = c[:, 2] > V.HEAD_T                                     # inside the bore above the seat
        assert (rad[above] + V.WIRE_R < V.BORE_R - 0.00005).all()
        through = (c[:, 2] > 0) & (c[:, 2] <= V.HEAD_T)                # passing the seat
        assert (rad[through] + V.WIRE_R < V.SEAT_R).all()
        assert c[0, 2] - V.WIRE_R >= V.head_bottom(closed) + V.HEAD_T  # sits on the head
        assert c[-1, 2] + V.WIRE_R <= V.SHOULDER_Z                      # and under the shoulder
    assert V.HEAD_R > V.SEAT_R and V.HEAD_R < V.COUNTER_R


def test_road_contact_flattens_instead_of_passing_through():
    v = np.array([[0.0, 0.0, -G.R], [0.0, 0.0, G.R], [0.2, 0.0, -0.25]])
    out = G.roll_clamp(v, 0.3, -G.R + 0.012)
    assert (out[:, 2] >= -G.R + 0.012 - 1e-12).all()


def test_segments_stop_short_of_the_side_plates():
    V, _Q, _ = G.segment_mesh(0, 20, 40)
    assert np.abs(V[:, 1]).max() < G.CROWN_HALF + G.GAP          # the side plates' flat faces sit at CROWN_HALF + GAP


def test_trimmer_cuts_a_hair_before_the_blade_reaches_it():
    paths = G.hair_paths()
    k0 = G.trim_scale(paths, 0.0)                                    # before it turns, only a hair already under the blade is cut
    for h, s in zip(paths, k0):
        th = h["theta"] % (2 * math.pi)
        assert (s == 0.0) == (th > 2 * math.pi + G.TRIM_CUT or th <= G.TRIM_PAST)
    k = G.trim_scale(paths, 1.0)
    for h, s in zip(paths, k):
        phi = h["theta"] % (2 * math.pi) + 1.0
        if phi > 2 * math.pi - 0.0126:                              # past the blade's leading edge (x = -4 mm at the top)
            assert s == 0.0
    assert G.trim_scale(paths, 2 * math.pi + 0.1).max() == 0.0     # one full turn shaves them all


def test_timeline_rules():
    from benchmarks import hook_gate
    from benchmarks.tyre_hairs import hair_timeline as tl
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert hook_gate.first_second(tl.cards(), tl.first_word_s())["status"] == "PASS"
    assert sum(s["reveal"] for s in segs) == 1
