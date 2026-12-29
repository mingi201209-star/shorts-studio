"""Shared detail materials for EP.81+ (Blender 5.0.1, Cycles): castings, turned, tempered and sawn steel, aged brass and bronze, braided
hoses, and what a garage is made of.

Every number comes from a row of params.py; every builder takes a new material's name (or a material to rebuild), the row's own fields as
keywords (cast_iron("Housing", rust=0.3)), and `unit`: how many metres of object space one millimetre of the part takes (params.UNIT for a
part drawn SCALE times as large, params.MM for a prop at its real size). No scan and no file is read: a render box needs nothing for them.

What is done differently from the films' own materials, and why (docs/detail-assets.md, section 1):
- marks follow the way a face was made. A turned face has rings round its own axis (a coordinate that runs along the profile, so the same
  recipe holds on a face, a bore, a cone), a sawn one has one set of strokes.
- scratches are straight: long thin cells, not the contour lines of a noise (those close on themselves and look like curly hair).
- outer edges are rubbed bright and inner corners are dirty, each by its own few short rays (Ambient Occlusion, into the metal and out of it).
- relief is in the part's own millimetres, so it keeps its depth whatever the scale.

Wear: benchmarks/realism/look.wear_material puts its own scratches and grime on every metal and paint it finds, whatever the material is
called (its classify() knows "section face" and "cutaway", not "Sawn ..."). These have theirs already, so each is marked
mt["realism_wear"] = "detail", which that function takes for "done": a renderer can hand every part to realism.upgrade() as before.
obj() marks its objects against the second bevel in the same way."""

from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np

from benchmarks.detail import geom as G
from benchmarks.detail import params as P
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

_n, _l, M = WS._n, WS._l, WW._math
AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
RAYS = 4  # of each short-range look at an edge or a corner: the denoiser takes the rest (docs/detail-assets.md has the cost)


class _Mat:
    """A material while it is being built: the films' node helpers, with the part's own millimetres already in them."""

    def __init__(self, target, p, unit: float):
        if isinstance(target, str):
            self.mt = R.pbr(target, p.tone, p.rough, p.metallic)
        else:  # (the material keeps its name and its users; everything in it is made anew)
            self.mt = target
            target.use_nodes = True
            nt = target.node_tree
            nt.nodes.clear()
            b, out = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
            b.name = "Principled BSDF"
            nt.links.new(b.outputs[0], out.inputs["Surface"])
            for k, v in (("Base Color", (*p.tone, 1.0)), ("Roughness", p.rough), ("Metallic", p.metallic)):
                b.inputs[k].default_value = v
        self.p, self.unit = p, unit
        self.mm = self.vector("SCALE", WW._co(self.mt), Scale=1.0 / unit)
        self.mt["realism_wear"] = P.WEAR_MARK

    # numbers

    def math(self, op, a, b=None, clamp=False):
        return M(self.mt, op, a, b, clamp)

    def mul(self, *v):
        out = v[0]
        for w in v[1:]:
            out = self.math("MULTIPLY", out, w)
        return out

    def add(self, *v):
        out = v[0]
        for w in v[1:]:
            out = self.math("ADD", out, w)
        return out

    def less(self, a, b):
        return self.math("SUBTRACT", a, b)

    def ramp(self, v, a, b, lo=0.0, hi=1.0):
        return WW._ramp(self.mt, v, a, b, lo, hi)

    def mix(self, k, a, b, blend="MIX"):
        return WW._mix(self.mt, k, a, b, blend)

    def mixf(self, k, a, b):
        return WW._mixf(self.mt, k, a, b)

    # places

    def vector(self, op, a, b=None, **kw):
        n = _n(self.mt, "ShaderNodeVectorMath", operation=op, **kw)
        for i, v in enumerate((a, b)):
            if isinstance(v, tuple):
                n.inputs[i].default_value = v
            elif v is not None:
                _l(self.mt, v, n.inputs[i])
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]

    def join(self, x, y, z):
        n = _n(self.mt, "ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                _l(self.mt, v, n.inputs[i])
        return n.outputs[0]

    def split(self, v):
        return WW._sep(self.mt, v)[:3]

    def turned_to(self, v, kind, a, b):
        n = _n(self.mt, "ShaderNodeVectorTransform", vector_type=kind, convert_from=a, convert_to=b)
        _l(self.mt, v, n.inputs[0])
        return n.outputs[0]

    def facing(self, space="OBJECT"):
        """Which way the face itself looks (not the smoothed normal)."""
        n = _n(self.mt, "ShaderNodeNewGeometry").outputs["True Normal"]
        return n if space == "WORLD" else self.turned_to(n, "NORMAL", "WORLD", "OBJECT")

    # patterns

    def noise(self, mm, detail=3.0, rough=0.55, at=None, dist=0.0):
        """0..1 round 0.5, its lumps about mm apart."""
        return WW._noise(self.mt, self.mm if at is None else at, 1.0 / mm, detail, rough, dist)

    def line(self, s, mm, detail=2.0, rough=0.55):
        """A noise along one coordinate: marks that lie side by side, mm apart."""
        n = _n(self.mt, "ShaderNodeTexNoise", noise_dimensions="1D", Scale=1.0 / mm, Detail=detail, Roughness=rough)
        _l(self.mt, s, n.inputs["W"])
        return n.outputs[0]

    def wide(self, n, k=2.4):
        """A noise spread over the whole of 0..1 (as it comes it keeps to its middle third)."""
        return self.math("ADD", self.mul(self.less(n, 0.5), k), 0.5, clamp=True)

    def scatter(self, at, size=(1.0, 1.0, 1.0), turn=(0.4, 0.7, 0.2), jitter=0.6, seed=0.0):
        """One point somewhere in each cell of a grid laid askew: (how far the cell's own point is, in cells; two numbers of its own, 0..1).
        A Voronoi texture asks 27 cells for the same: this asks one, so a blob has to stay under (1 - jitter) / 2 of a cell."""
        m = _n(self.mt, "ShaderNodeMapping", vector_type="TEXTURE")
        m.inputs["Rotation"].default_value, m.inputs["Scale"].default_value, m.inputs["Location"].default_value = turn, size, (seed, 1.7 * seed, 0.3 * seed)
        _l(self.mt, at, m.inputs["Vector"])
        p = m.outputs["Vector"]
        cell = _n(self.mt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        _l(self.mt, self.vector("FLOOR", p), cell.inputs["Vector"])
        middle = self.vector("ADD", self.vector("SCALE", cell.outputs["Color"], Scale=jitter), (0.5 - 0.5 * jitter,) * 3)
        a, b, _ = self.split(cell.outputs["Color"])
        return self.vector("LENGTH", self.vector("SUBTRACT", self.vector("FRACTION", p), middle)), cell.outputs["Value"], self.math("FRACT", self.mul(self.add(a, b), 7.3))

    # what the lens can still draw

    _pixel = None

    def pixel(self):
        """How many of the part's millimetres one pixel of the picture covers here. Read while rendering from the scene's own camera and
        picture size, so every shot has its own. (For a lens fitted to the picture's width, as the films' are.)"""
        if self._pixel is None:
            own = [_n(self.mt, "ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=k).outputs["Fac"] for k in P.LENS]
            far = _n(self.mt, "ShaderNodeCameraData").outputs["View Distance"]
            self._pixel = self.math("DIVIDE", self.mul(far, own[0], 100.0 / self.unit), self.math("MAXIMUM", self.mul(*own[1:]), 1e-6))
        return self._pixel

    def drawn(self, mm, span=None):
        """0..1: how much of a mark this wide is drawn: all of it from span[1] pixels up, none below span[0] (params.drawn, the same curve).
        What is finer than a pixel is no detail: it is one more noise for the denoiser to guess at, and would shimmer on a part that turns."""
        none, whole = span or P.DRAWN
        return self.ramp(self.mul(self.pixel(), 1.0 / mm), 1.0 / whole, 1.0 / none, 1.0, 0.0)

    # where a thing has been touched, and where not

    def _open(self, mm, inside, alone):
        n = _n(self.mt, "ShaderNodeAmbientOcclusion", samples=RAYS, inside=inside, only_local=alone, Distance=mm * self.unit)
        return n.outputs["AO"]

    def edge(self, mm, ragged=0.35):
        """0..1: an outer edge, or a lip thinner than mm. Short rays into the metal: they come out again near an edge. (Inner corners stay
        0, which the Bevel node cannot tell apart, and it needs no fine mesh, as pointiness does.)"""
        near = self.ramp(self._open(mm, True, True), 0.97, 0.56)
        if not ragged:
            return near
        rag = self.mul(self.less(self.wide(self.noise(2.2 * mm, 3.0, 0.68)), 0.5), 2.0 * ragged)
        return self.mul(self.ramp(self.add(near, self.mul(rag, self.ramp(near, 0.0, 0.35))), 0.35, 0.95), self.ramp(self.noise(15.0 * mm, 1.0), 0.34, 0.60, 0.40, 1.0))  # (some of it more than the rest)

    def corner(self, mm, neighbours, ragged=0.30):
        """0..1: an inner corner, where oil and dust stay. neighbours: other objects make one too. Only for things that stand still
        together: round a part that moves the dirt would come and go."""
        near = self.ramp(self._open(mm, False, not neighbours), 0.96, 0.56)
        return self.math("MULTIPLY", near, self.ramp(self.noise(0.8 * mm, 3.0, 0.6), 0.25, 0.70, 1.0 - 2.0 * ragged, 1.0))

    def scuffs(self, share, long_mm=9.0, wide_mm=0.17):
        """0..1: straight hairline scratches, few, in patches, no two alike: a scatter of points in a space drawn out some fifty to one.
        (A noise's contour line would close on itself: EP.79's curly hair.)"""
        out, rho = None, 0.09
        size = (long_mm / (2 * rho), wide_mm / (2 * rho), wide_mm / (2 * rho))
        for k, turn in enumerate(((0.0, 0.0, 0.55), (0.0, 0.95, 0.0), (0.45, 0.0, 1.45))):  # (each lies in one of the part's own planes)
            d, a, _ = self.scatter(self.mm, size, turn, 0.8, 7.0 * k)
            one = self.mul(self.ramp(d, rho, 0.35 * rho), self.ramp(a, 0.30, 0.95))
            out = one if out is None else self.math("MAXIMUM", out, one)
        return self.mul(out, self.ramp(self.noise(3.2 * long_mm, 1.0), 0.40, 0.62), self.drawn(wide_mm, P.DRAWN_HAIR), share)

    # what a lathe leaves

    def turning(self, axis):
        """(place along the profile, radius, place along the axis, the direction round the axis as a unit arrow in object space).

        The first is the way the tool went: along the axis on a cylinder, in or out on a face, along the slant on a cone. A face's own normal
        says which, so one recipe draws rings on all of them."""
        A = AXES[axis]
        x = self.vector("DOT_PRODUCT", self.mm, A)
        out = self.vector("SUBTRACT", self.mm, self.vector("MULTIPLY", self.mm, A))
        r = self.vector("LENGTH", out)
        n = self.facing()
        along = self.vector("DOT_PRODUCT", n, A)
        side = self.math("SIGN", self.vector("DOT_PRODUCT", n, out))
        outward = self.mul(side, self.math("SQRT", self.math("MAXIMUM", self.less(1.0, self.mul(along, along)), 0.0)))
        s = self.less(self.mul(x, outward), self.mul(r, along))
        return s, r, x, self.vector("NORMALIZE", self.vector("CROSS_PRODUCT", A, out))

    def stretch(self, round_, amount, node=None):
        """The highlight drawn out across the marks (they run along round_, in object space)."""
        b = node or R.bsdf(self.mt)
        b.inputs["Anisotropic"].default_value = amount
        _l(self.mt, self.vector("CROSS_PRODUCT", self.facing("WORLD"), self.turned_to(round_, "VECTOR", "OBJECT", "WORLD")), b.inputs["Tangent"])

    # done

    def relief(self, *heights, worn=None):
        """Heights in millimetres, added up, as a bump of exactly that depth; worn (0..1) flattens it. Blender works a height out three times
        for every look at a point, so no edge, corner or scatter of scratches goes in here: those cost their rays three times over."""
        n = WW._bump(self.mt, self.add(*heights), 1.0, self.unit)
        if worn is not None:
            _l(self.mt, self.less(1.0, worn), n.node.inputs["Strength"])
        return n

    def done(self, colour=None, rough=None, metallic=None, normal=None):
        b = R.bsdf(self.mt)
        if rough is not None:
            rough = _one_side(self.mt, rough, self.p.rough)
        for v, name in ((colour, "Base Color"), (rough, "Roughness"), (metallic, "Metallic"), (normal, "Normal")):
            if v is not None:
                _l(self.mt, v, b.inputs[name])
        return self.mt


STEADY = "Steady roughness"


def _one_side(mt, rough, made_with):
    """A roughness held on one side of a mirror's edge, wherever its marks would take it (params.MIRROR says why)."""
    out = M(mt, "MAXIMUM", rough, P.MATT) if made_with >= P.MIRROR else M(mt, "MINIMUM", M(mt, "MAXIMUM", rough, 0.06), P.POLISHED)
    out.node.name = STEADY
    return out


def steady(mt) -> int:
    """The same for a metal that is there already, of an older film too: its roughness stays on the side it was made with, whatever its
    textures and the wear layer do to it. In a renderer, after realism.upgrade(): `for mt in bpy.data.materials: steady(mt)`. EP.79's sawn
    faces lose the stains the reviews kept naming, and nothing else changes. Returns how many shaders needed it (a second call: none)."""
    count = 0
    for b in [n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"] if mt.node_tree else ():
        rough, metal = b.inputs["Roughness"], b.inputs["Metallic"]
        if not rough.links or not (metal.links or metal.default_value >= 0.5) or rough.links[0].from_socket.node.name.startswith(STEADY):
            continue  # (one number all over, or no metal: Cycles always hands on its own colour)
        _l(mt, _one_side(mt, rough.links[0].from_socket, rough.default_value), rough)
        count += 1
    return count


def _times(c, k):
    return tuple(min(1.0, k * v) for v in c)


# ---------------------------------------------------------------- castings


def cast_iron(name="Detail cast iron", *, unit: float = P.UNIT, neighbours: bool = False, **kw):
    """A sand casting: the pour's waves, the sand's grain, gas pits; outer edges rubbed bright, oil and dust in the corners, a breath of
    rust, a few straight scratches. (EP.79's review: "표면이 조금 매끈함".) Aluminium: tone=(0.40, 0.40, 0.40), rust=0."""
    p = replace(P.CAST_IRON, **kw)
    m = _Mat(name, p, unit)
    big, sand = m.noise(p.wave_mm, 2.0), m.noise(p.grain_mm, 4.0, 0.64)  # (lumps, and three finer sizes on them down to the sand's own)
    d, a, b = m.scatter(m.mm, (p.pit_mm,) * 3, jitter=0.5)
    pit = m.mul(m.ramp(m.math("DIVIDE", d, m.ramp(b, 0.0, 1.0, 0.09, 0.25)), 1.0, 0.30), m.math("LESS_THAN", a, p.pit_share))
    edge, dirt = m.mul(m.edge(p.edge_mm, 0.55), p.edge), m.mul(m.corner(p.dirt_mm, neighbours), p.dirt)
    patch = m.noise(1.6 * p.wave_mm, 4.0, 0.62)
    col = m.mix(m.ramp(patch, 0.32, 0.70), _times(p.tone, 1.18), _times(p.tone, 0.70))
    col = m.mix(m.ramp(sand, 0.34, 0.56, 0.42, 0.0), col, _times(p.tone, 0.35))  # (soot in the grain's low spots)
    rust = m.mul(m.ramp(m.noise(1.2 * p.wave_mm, 5.0, 0.70), 0.52, 0.70), p.rust, 2.6)
    col = m.mix(rust, col, p.rust_tone)
    scuff = m.scuffs(p.scuff)
    col = m.mix(m.math("MAXIMUM", edge, scuff), col, p.edge_tone)
    dark = m.math("MAXIMUM", dirt, m.mul(pit, 0.62))
    col = m.mix(dark, col, p.dirt_tone)
    rough = m.add(p.rough, m.mul(m.less(sand, 0.5), 0.34), m.mul(m.less(patch, 0.5), 0.26), m.mul(rust, 0.20))
    rough = m.mixf(m.math("MAXIMUM", edge, m.mul(scuff, 0.7)), rough, p.edge_rough)
    rough = m.mixf(dirt, rough, 0.58)
    metal = m.mul(m.mixf(edge, m.mul(p.metallic, m.less(1.0, m.mul(dark, 0.8))), 1.0), m.less(1.0, m.mul(rust, 0.7)))
    heights = m.mul(m.wide(big), p.wave_deep_mm), m.mul(m.wide(sand), m.drawn(p.grain_mm), p.grain_deep_mm), m.mul(pit, -p.pit_deep_mm)
    return m.done(col, rough, metal, m.relief(*heights, worn=m.mul(edge, 0.75)))


# ---------------------------------------------------------------- turned steel


def _lathe_marks(m, p, axis):
    """(place along the profile, colour's factor, roughness, height): rings from the feed, slow bands, hairs along the rings."""
    s, r, x, round_ = m.turning(axis)
    seen = m.drawn(p.feed_mm)
    feed = m.mul(m.less(m.line(s, p.feed_mm, 1.0, 0.5), 0.5), seen)
    band = m.line(s, p.band_mm, 3.0)
    hair = m.noise(1.0, 2.0, 0.6, at=m.vector("ADD", m.vector("SCALE", round_, Scale=3.2), m.vector("SCALE", m.join(s, m.mul(s, 0.31), 0.0), Scale=1.0 / p.hair_mm)))
    hair = m.mul(m.less(hair, 0.5), m.drawn(p.hair_mm))
    smear = m.ramp(m.noise(p.smear_mm, 5.0, 0.6), 0.38, 0.72)
    shade = m.add(1.0, m.mul(m.less(band, 0.5), 2.0 * p.band), m.mul(feed, 2.0 * p.ring), m.mul(hair, 2.0 * p.hair), m.mul(smear, -p.smear))
    # The rings are drawn in the colour and the relief, which the denoiser is shown, more than in the roughness, which it has to guess at.
    # (Rings too fine for the picture still spread the light: they turn into roughness.)
    rough = m.add(p.rough, m.mul(feed, 0.08), m.mul(hair, 0.16), m.mul(m.less(band, 0.5), 0.10), m.mul(smear, p.smear), m.mul(m.less(1.0, seen), 4.0 * p.feed_deep_mm))
    height = m.mul(feed, 2.4 * p.feed_deep_mm)
    m.stretch(round_, p.aniso)
    return (s, r, x), shade, rough, height


def _steel(m, p, axis, neighbours, colour=None):
    """Turned steel's own finish over a colour: marks, rubbed edges, oil in the corners, scratches."""
    place, shade, rough, height = _lathe_marks(m, p, axis)
    col = m.mix(1.0, p.tone if colour is None else colour(place), m.join(shade, shade, shade), "MULTIPLY")
    edge, scuff = m.mul(m.edge(p.edge_mm, 0.25), p.edge), m.scuffs(p.scuff, 7.0, 0.14)
    dirt = m.mul(m.corner(p.dirt_mm, neighbours), p.dirt)
    col = m.mix(m.math("MAXIMUM", edge, scuff), col, _times(p.tone, 1.35))
    col = m.mix(dirt, col, p.dirt_tone)
    rough = m.add(rough, m.mul(scuff, 0.16), m.mul(dirt, 0.24), m.mul(edge, -0.05))
    return m.done(col, rough, m.less(p.metallic, m.mul(dirt, 0.6)), m.relief(height))


def turned_steel(name="Detail turned steel", *, axis: str = "x", unit: float = P.UNIT, neighbours: bool = False, **kw):
    """A face from the lathe: rings round `axis` (through the object's own origin), hairs along them, the highlight drawn out across them.
    Something that was pressed or forged and has no axis is plated_steel()."""
    p = replace(P.TURNED_STEEL, **kw)
    return _steel(_Mat(name, p, unit), p, axis, neighbours)


def plated_steel(name="Detail plated steel", *, unit: float = P.UNIT, neighbours: bool = False, **kw):
    """What was pressed, rolled or forged and then plated: bolts, washers, clamps, springs, fittings. It has no axis, so a whole bolt circle can
    be one mesh. Black oxide: tone=(0.050, 0.050, 0.052), film_tone=(0.030, 0.028, 0.026)."""
    p = replace(P.PLATED_STEEL, **kw)
    m = _Mat(name, p, unit)
    cloud = m.wide(m.add(m.mul(m.noise(p.cloud_mm, 4.0, 0.66), 0.62), m.mul(m.noise(3.3 * p.cloud_mm, 2.0), 0.38)), 3.2)
    film = m.mul(m.ramp(m.noise(p.film_mm, 5.0, 0.68), 0.46, 0.62), p.film)
    edge, dirt, scuff = m.mul(m.edge(p.edge_mm, 0.50), p.edge), m.mul(m.corner(p.dirt_mm, neighbours), p.dirt), m.scuffs(p.scuff, 6.0, 0.14)
    col = m.mix(cloud, _times(p.tone, 1.0 + p.cloud), _times(p.tone, 1.0 - p.cloud))
    col = m.mix(film, col, p.film_tone)
    col = m.mix(m.math("MAXIMUM", edge, scuff), col, _times(p.tone, 1.45))
    col = m.mix(dirt, col, p.dirt_tone)
    rough = m.add(p.rough, m.mul(m.less(cloud, 0.5), 0.9 * p.cloud), m.mul(film, 0.20), m.mul(dirt, 0.24), m.mul(edge, -0.08), m.mul(scuff, 0.10))
    metal = m.math("MULTIPLY", p.metallic, m.less(1.0, m.math("MAXIMUM", m.mul(dirt, 0.65), m.mul(film, 0.55))))
    return m.done(col, rough, metal, m.relief(m.mul(m.wide(m.noise(p.dimple_mm, 3.0, 0.6)), m.drawn(p.dimple_mm), p.dimple_deep_mm)))


HEAT = ("radial", "along", "attribute", "object")


def tempered_steel(name="Detail tempered steel", *, axis: str = "x", field: str = "radial", span=(30.0, 18.0), peak: float = 1.0, unit: float = P.UNIT,
                   neighbours: bool = False, **kw):
    """Turned steel that has been hot: straw, bronze, violet, blue, pale grey, their edges carried back and forth by two noises so that no
    colour lies on it like tape (params.broken_heat, the same sum).

    field: where the heat comes from. "radial": cold at radius span[0], hottest at radius span[1] (mm); "along": the same along the axis;
    "attribute": the mesh's own number "heat" (0..1) at its points; "object": the red of the object's colour, as sync_set.temper reads it (a
    film can warm it up). peak: the hottest the part got, 0..1 (params.TEMPER: 0.65 is violet, 0.77 blue)."""
    if field not in HEAT:
        raise ValueError(f"no such heat: {field}")
    p = replace(P.TEMPERED_STEEL, **kw)
    m = _Mat(name, p, unit)

    def colour(place):
        s, r, x = place
        if field in ("radial", "along"):
            cold, hot = span
            t = m.math("DIVIDE", m.less(r if field == "radial" else x, cold), hot - cold, clamp=True)
        elif field == "attribute":
            t = _n(m.mt, "ShaderNodeAttribute", attribute_name="heat").outputs["Fac"]
        else:
            t = m.split(_n(m.mt, "ShaderNodeObjectInfo").outputs["Color"])[0]
        t = m.mul(t, peak)
        big, fine = m.wide(m.noise(p.big_mm, 4.0, 0.6)), m.wide(m.noise(p.fine_mm, 5.0, 0.7))
        free = m.ramp(t, 0.0, P.HEAT_HOLD)
        t = m.math("ADD", t, m.mul(free, m.add(m.mul(m.less(big, 0.5), 2.0 * p.wander), m.mul(m.less(fine, 0.5), 2.0 * p.grain))), clamp=True)
        ramp = _n(m.mt, "ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.interpolation = "LINEAR"
        while len(cr.elements) < len(P.TEMPER):
            cr.elements.new(0.5)
        for e, (at, c) in zip(cr.elements, P.TEMPER):
            e.position, e.color = at, (*c, 1.0)
        _l(m.mt, t, ramp.inputs[0])
        # where the film has been rubbed or scaled off, in spots: bare, dull steel
        off = m.mul(m.ramp(m.noise(1.7 * p.fine_mm, 6.0, 0.72), 0.56, 0.68), p.scale, free, 2.2)
        return m.mix(off, ramp.outputs[0], _times(p.tone, 0.80))

    return _steel(m, p, axis, neighbours, colour)


# ---------------------------------------------------------------- brass and bronze


def _yellow(name, p, axis, unit, neighbours):
    m = _Mat(name, p, unit)
    s, r, x, round_ = m.turning(axis)
    feed = m.mul(m.less(m.line(s, p.feed_mm, 1.0, 0.5), 0.5), m.drawn(p.feed_mm))
    m.stretch(round_, p.aniso)
    cloud = m.add(m.mul(m.noise(p.film_mm, 5.0, 0.62), 0.75), m.mul(m.noise(0.16 * p.film_mm, 4.0, 0.6), 0.25))
    tide = m.mul(m.ramp(m.math("ABSOLUTE", m.less(cloud, 0.545)), 0.022, 0.0), p.tide)  # (a dried stain is darkest along its own edge)
    film = m.math("MAXIMUM", m.mul(m.ramp(cloud, 0.38, 0.60), p.film), tide)
    d, a, b = m.scatter(m.mm, (p.spot_mm,) * 3, jitter=0.5)
    ragged = m.add(d, m.mul(m.less(m.noise(0.4 * p.spot_mm, 2.0), 0.5), 0.35))
    spot = m.mul(m.ramp(m.math("DIVIDE", ragged, m.ramp(b, 0.0, 1.0, 0.10, 0.34)), 1.0, 0.25), m.math("LESS_THAN", a, 0.55), p.spot)
    edge, dirt, scuff = m.mul(m.edge(p.edge_mm), p.edge), m.mul(m.corner(p.dirt_mm, neighbours), p.dirt), m.scuffs(p.scuff, 7.0, 0.15)
    rub = m.math("MAXIMUM", edge, m.mul(scuff, 0.9))
    shade = m.add(1.0, m.mul(feed, 0.16))
    col = m.mix(film, p.tone, p.film_tone)
    col = m.mix(spot, col, p.spot_tone)
    col = m.mix(1.0, col, m.join(shade, shade, shade), "MULTIPLY")
    green = m.mul(m.ramp(m.noise(0.5 * p.film_mm, 5.0, 0.65), 0.50, 0.68), dirt, p.green, 5.0)
    col = m.mix(rub, col, _times(p.tone, 1.12))
    col = m.mix(dirt, col, p.dirt_tone)
    col = m.mix(m.math("MINIMUM", green, 0.8), col, p.green_tone)
    rough = m.add(p.rough, m.mul(film, 0.20), m.mul(spot, 0.22), m.mul(dirt, 0.18), m.mul(rub, -0.06), m.mul(feed, 0.12))
    metal = m.math("MULTIPLY", p.metallic, m.less(1.0, m.math("MAXIMUM", m.mul(dirt, 0.70), m.mul(spot, 0.35))))
    return m.done(col, rough, metal, m.relief(m.mul(feed, 2.4 * p.feed_deep_mm)))


def aged_brass(name="Detail aged brass", *, axis: str = "x", unit: float = P.UNIT, neighbours: bool = False, **kw):
    """Brass after years in oil: a brown film in clouds, darker spots, tanned corners with a trace of verdigris, edges and scratches rubbed
    bare, a soft highlight."""
    return _yellow(name, replace(P.AGED_BRASS, **kw), axis, unit, neighbours)


def aged_bronze(name="Detail aged bronze", *, axis: str = "x", unit: float = P.UNIT, neighbours: bool = False, **kw):
    """Bronze: redder, darker, its film thicker."""
    return _yellow(name, replace(P.AGED_BRONZE, **kw), axis, unit, neighbours)


# ---------------------------------------------------------------- sawn faces


def _saw(m, p, across, colour):
    """A sawn face's (colour, roughness, relief, the strokes' own direction): strokes side by side along `across`, hardly bowed, a wide soft
    stain of oil. Nothing else."""
    A = AXES[across]
    z = m.vector("DOT_PRODUCT", m.mm, A)
    rest = m.vector("LENGTH", m.vector("SUBTRACT", m.vector("SUBTRACT", m.mm, m.vector("MULTIPLY", m.mm, A)), tuple(0.0 if a else 31.0 for a in A)))
    s = m.add(z, m.math("DIVIDE", m.mul(rest, rest), 2.0 * p.bow_mm))  # (a stroke is an arc of a large circle)
    stroke, band = m.mul(m.less(m.wide(m.line(s, p.pitch_mm, 2.0, 0.5)), 0.5), m.drawn(p.pitch_mm)), m.line(s, p.band_mm, 2.0)
    oil = m.mul(m.ramp(m.noise(p.oil_mm, 2.0, 0.45), 0.36, 0.70), p.oil)
    shade = m.add(1.0, m.mul(stroke, 2.0 * p.mark), m.mul(m.less(m.wide(band), 0.5), 2.0 * p.band), m.mul(oil, -1.0))
    col = m.mix(1.0, colour, m.join(shade, shade, shade), "MULTIPLY")
    rough = m.add(p.rough, m.mul(stroke, 0.04), m.mul(oil, -0.35))
    return col, rough, m.relief(m.mul(stroke, p.deep_mm)), m.vector("NORMALIZE", m.vector("CROSS_PRODUCT", m.facing(), A))


def sawn_steel(name="Detail sawn steel", *, across: str = "z", unit: float = P.UNIT, **kw):
    """A clean cut face: one way of faint saw marks (the blade went along `across`; the strokes lie side by side along it), matt, a wide soft
    stain of oil. No scratches, no speckle, no curls. `across` lies in the face. Too far off for a single stroke to be seen, the sheen they
    draw out across themselves still says that a saw went over it."""
    p = replace(P.SAWN_STEEL, **kw)
    m = _Mat(name, p, unit)
    col, rough, normal, stroke = _saw(m, p, across, p.tone)
    m.stretch(stroke, p.aniso)
    return m.done(col, rough, None, normal)


def as_sawn(mt, *, tone=None, across: str = "z", facing: str | None = None, level_mm: float = 0.0, node=None, unit: float = P.UNIT, **kw):
    """Puts a sawn face on a material that is there already: it keeps its skin, and only what the saw has cut gets the marks.

    facing "x", "y" or "z": only faces square to that axis that lie at level_mm along it (the section's plane); None: all of it. tone: the cut
    metal's colour (None: bright steel; a saw bares the metal whatever its skin is). node: which Principled shader, when the material has more
    than one; the marks then lie on the normal it has already. It wants a cut that is in the mesh (a cap, as EP.79's "Gear cut"): marks on a
    quarter that a material only leaves out of the picture (sync_set.sawn) would slide as the lens moves."""
    b = node or R.bsdf(mt)
    was = {k: (b.inputs[k].links[0].from_socket if b.inputs[k].links else None) for k in ("Base Color", "Roughness", "Metallic", "Normal")}
    own = {k: b.inputs[k].default_value for k in ("Base Color", "Roughness", "Metallic")}
    p = replace(P.SAWN_STEEL, **({} if tone is None else {"tone": tone}), **kw)
    m = _Mat.__new__(_Mat)
    m.mt, m.p, m.unit = mt, p, unit
    m.mm = m.vector("SCALE", WW._co(mt), Scale=1.0 / unit)
    mt["realism_wear"] = P.WEAR_MARK
    col, rough, normal, stroke = _saw(m, p, across, p.tone)
    rough = _one_side(mt, rough, p.rough)
    drawn = b.inputs["Anisotropic"].default_value
    skin_tangent = b.inputs["Tangent"].links[0].from_socket if b.inputs["Tangent"].links else None
    if node is not None and was["Normal"] is not None:
        _l(mt, was["Normal"], normal.node.inputs["Normal"])
    if facing is not None:
        A = AXES[facing]
        flat = m.ramp(m.math("ABSOLUTE", m.vector("DOT_PRODUCT", m.facing(), A)), 0.990, 0.999)
        here = m.mul(flat, m.math("LESS_THAN", m.math("ABSOLUTE", m.less(m.vector("DOT_PRODUCT", m.mm, A), level_mm)), 0.10))
        col = m.mix(here, was["Base Color"] or tuple(own["Base Color"])[:3], col)
        skin = was["Roughness"]
        if skin is not None and not skin.node.name.startswith(STEADY):
            skin = _one_side(mt, skin, own["Roughness"])
        rough = m.mixf(here, skin or float(own["Roughness"]), rough)
        rough.node.name = STEADY  # (each of the two on its own side already: steady() must not hold a cut to its skin's)
        metal = m.mixf(here, was["Metallic"] or float(own["Metallic"]), p.metallic)
        skin = was["Normal"] or _n(mt, "ShaderNodeNewGeometry").outputs["Normal"]
        n = _n(mt, "ShaderNodeMix", data_type="VECTOR")
        for sock, v in ((n.inputs[0], here), (n.inputs[4], skin), (n.inputs[5], normal)):
            _l(mt, v, sock)
        normal = m.vector("NORMALIZE", n.outputs[1])
        _l(mt, metal, b.inputs["Metallic"])
        m.stretch(stroke, 0.0, b)  # the cut's own sheen on the cut, the skin's on the skin
        _l(mt, m.mixf(here, drawn, p.aniso), b.inputs["Anisotropic"])
        if skin_tangent is not None:
            both = _n(mt, "ShaderNodeMix", data_type="VECTOR")
            for sock, v in ((both.inputs[0], here), (both.inputs[4], skin_tangent), (both.inputs[5], b.inputs["Tangent"].links[0].from_socket)):
                _l(mt, v, sock)
            _l(mt, both.outputs[1], b.inputs["Tangent"])
    else:
        m.stretch(stroke, p.aniso, b)
        for l in list(b.inputs["Metallic"].links):
            mt.node_tree.links.remove(l)
        b.inputs["Metallic"].default_value = p.metallic
    for v, k in ((col, "Base Color"), (rough, "Roughness"), (normal, "Normal")):
        _l(mt, v, b.inputs[k])
    return mt


# ---------------------------------------------------------------- braided hoses

UV = "detail"  # the name of the UV map the weave reads (geom.braided_hose_uv; obj() puts it on)


def braided_hose_material(name="Detail braided hose", braid: str = "steel", *, unit: float = P.UNIT, neighbours: bool = False, **kw):
    """A braided sleeve: strands of a few wires each way round the hose, over two and under two, dark where they leave a gap. braid: "steel"
    or "nylon" (black cloth with one coloured strand). The weave runs along the hose, so its mesh carries where it is: a UV map called
    "detail" (geom.braided_hose_uv, put on by obj(..., uv=...))."""
    p = replace({"steel": P.BRAIDED_HOSE, "nylon": P.BRAIDED_NYLON}[braid], **kw)
    if p.strands % 2:
        raise ValueError("an even number of strands each way, or the weave does not close round the hose")
    m = _Mat(name, p, unit)
    s, v, _ = m.split(_n(m.mt, "ShaderNodeUVMap", uv_map=UV).outputs["UV"])
    lean, n = m.mul(s, math.tan(math.radians(p.lay_deg))), p.strands
    a, b = m.mul(m.less(v, lean), n), m.mul(m.add(v, lean), n)
    out = []
    for own, other, first in ((a, b, 0.25), (b, a, 0.75)):
        k, f = m.math("FLOOR", own), m.math("FRACT", own)
        up = m.math("COSINE", m.mul(m.less(m.mul(m.add(other, k), 0.25), first), 2 * math.pi))  # 1 in the middle of the two it lies over, -1 under
        off = m.math("ABSOLUTE", m.less(f, 0.5))
        body = m.math("SQRT", m.math("MAXIMUM", m.less(1.0, m.math("POWER", m.mul(off, 1 / 0.47), 2.0)), 0.0))
        wire = m.math("ABSOLUTE", m.math("SINE", m.mul(f, math.pi * p.wires)))
        height = m.mul(m.ramp(body, 0.0, 0.30), m.add(0.42, m.mul(up, 0.33), m.mul(body, 0.13), m.mul(wire, 0.12)))
        number = m.math("FLOORED_MODULO", k, float(n))
        tint = _n(m.mt, "ShaderNodeTexWhiteNoise", noise_dimensions="1D")
        _l(m.mt, m.add(number, 100.0 * first), tint.inputs["W"])
        out.append((height, wire, number, tint.outputs["Value"]))
    (ha, wa, ka, ta), (hb, wb, _, tb) = out
    top = m.math("GREATER_THAN", hb, ha)  # 0: the first way lies over
    height = m.math("MAXIMUM", ha, hb)
    colour = p.tone
    if p.tracer is not None:
        colour = m.mix(m.mul(m.math("LESS_THAN", ka, 0.5), m.less(1.0, top)), p.tone, p.tracer)
    shade = m.mul(m.add(0.86, m.mul(m.mixf(top, ta, tb), 0.22), m.mul(m.mixf(top, wa, wb), 0.12)), m.ramp(height, 0.50, 0.98, 0.42, 1.0))
    # each wire's highlight lies across it: of two strands side by side one shines and one does not, and the weave is seen from far off
    lay, out_ = math.radians(p.lay_deg), _n(m.mt, "ShaderNodeNewGeometry").outputs["Normal"]
    along = _n(m.mt, "ShaderNodeTangent", direction_type="UV_MAP", uv_map=UV).outputs["Tangent"]
    turn = m.mixf(top, math.sin(lay), -math.sin(lay))  # (round the hose the way the UV's second number grows)
    wire = m.vector("ADD", m.vector("SCALE", along, Scale=math.cos(lay)), m.vector("MULTIPLY", m.vector("CROSS_PRODUCT", along, out_), m.join(turn, turn, turn)))
    b = R.bsdf(m.mt)
    b.inputs["Anisotropic"].default_value = p.aniso
    _l(m.mt, m.vector("CROSS_PRODUCT", out_, wire), b.inputs["Tangent"])
    col = m.mix(1.0, colour, m.join(shade, shade, shade), "MULTIPLY")
    gap = m.ramp(height, 0.62, 0.34)
    dirt = m.math("MAXIMUM", m.mul(m.corner(0.5 * n * p.deep_mm, neighbours), p.dirt), m.mul(m.ramp(m.noise(11.0, 5.0, 0.62), 0.45, 0.72), 0.55 * p.dirt))
    col = m.mix(m.math("MAXIMUM", gap, dirt), col, p.gap_tone)
    rough = m.add(p.rough, m.mul(gap, 0.35), m.mul(dirt, 0.25))
    return m.done(col, rough, m.mul(p.metallic, m.less(1.0, m.mul(gap, 0.8))), m.relief(m.mul(height, p.deep_mm)))


# ---------------------------------------------------------------- the garage: props at their real size (unit = MM)


def _painted(name, p, unit, neighbours, ghosts):
    """Old paint: faded in clouds, chipped to primer and rusty steel where things knock (its edges first), straight scratches, dust on what
    looks up, dirt in the corners, oil and rust run down its sides."""
    m = _Mat(name, p, unit)
    face = m.facing("WORLD")
    up = m.split(face)[2]
    fade = m.noise(13.0 * p.chip_mm, 5.0, 0.6)
    col = m.mix(m.ramp(fade, 0.32, 0.72), _times(p.tone, 1.14), _times(p.tone, 0.70))
    residue = None
    for axis, u, v, w, h, turn in ghosts:
        # where a sticker was: the paint under it has not faded, its glue holds the dust round its rim
        flat = [k for k in "xyz" if k != axis]
        a, b = (m.less(m.vector("DOT_PRODUCT", m.mm, AXES[k]), q) for k, q in zip(flat, (u, v)))
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        a, b = m.add(m.mul(a, c), m.mul(b, q)), m.add(m.mul(b, c), m.mul(a, -q))
        rag = m.mul(m.less(m.noise(0.10 * h, 4.0, 0.7), 0.5), 0.10 * h)
        out = m.add(m.math("MAXIMUM", m.less(m.math("ABSOLUTE", a), w / 2), m.less(m.math("ABSOLUTE", b), h / 2)), rag)  # below 0 inside it
        on = m.mul(m.ramp(out, 0.02 * h, -0.02 * h), m.ramp(m.math("ABSOLUTE", m.vector("DOT_PRODUCT", m.facing(), AXES[axis])), 0.80, 0.95))
        left = m.mul(on, m.math("MAXIMUM", m.ramp(out, -0.10 * h, -0.01 * h), m.ramp(m.noise(0.16 * h, 5.0, 0.7), 0.52, 0.60)))
        col = m.mix(m.mul(on, 0.75), col, _times(p.tone, 1.30))
        residue = left if residue is None else m.math("MAXIMUM", residue, left)
    if residue is not None:
        col = m.mix(m.mul(residue, 0.72), col, (0.300, 0.275, 0.225))
    # paint goes where something knocks against it: a ragged noise decides where, an edge makes it far likelier
    knock = m.add(m.mul(m.edge(p.edge_mm, 0.0), 0.54), m.mul(m.wide(m.noise(p.chip_mm, 5.0, 0.68), 2.6), 0.58))
    at = 1.04 - 0.38 * p.chip
    primer, bare = m.ramp(knock, at - 0.050, at - 0.030), m.ramp(knock, at + 0.015, at + 0.040)
    scuff = m.scuffs(p.scuff, 7.0 * p.chip_mm, 0.10 * p.chip_mm)
    col = m.mix(m.mul(scuff, 0.70), col, _times(p.under, 1.25))
    col = m.mix(primer, col, p.under)
    rusty = m.ramp(m.noise(0.55 * p.chip_mm, 5.0, 0.68), 0.62 - 0.30 * p.rust, 0.74 - 0.30 * p.rust)
    steel = m.mix(rusty, (0.34, 0.335, 0.325), p.rust_tone)
    col = m.mix(bare, col, steel)
    wet = m.mul(m.ramp(m.noise(0.9 * p.chip_mm, 5.0, 0.6, at=m.vector("MULTIPLY", m.mm, (1.0, 1.0, 0.055))), 0.54, 0.74), m.ramp(m.math("ABSOLUTE", up), 0.75, 0.35), p.streak)
    col = m.mix(wet, col, (0.034, 0.025, 0.017))
    dirt = m.mul(m.corner(p.dirt_mm, neighbours), p.dirt)
    col = m.mix(dirt, col, (0.024, 0.020, 0.016))
    dust = m.mul(m.ramp(up, 0.45, 0.92), m.ramp(m.noise(4.0 * p.chip_mm, 5.0, 0.6), 0.25, 0.70, 0.45, 1.0), p.dust)
    col = m.mix(dust, col, p.dust_tone)
    rough = m.add(p.rough, m.mul(primer, 0.22), m.mul(dirt, 0.20), m.mul(m.less(fade, 0.5), 0.20), m.mul(wet, -0.12))
    rough = m.mixf(dust, m.mixf(m.mul(bare, m.less(1.0, rusty)), rough, 0.40), 0.88)
    metal = m.mul(bare, m.less(1.0, rusty), m.less(1.0, dust), m.less(1.0, dirt), 0.9)
    peel = m.mul(m.wide(m.noise(0.22 * p.chip_mm, 2.0)), m.drawn(0.22 * p.chip_mm), 0.004 * p.chip_mm)
    return m.done(col, rough, m.add(metal, p.metallic) if p.metallic else metal, m.relief(peel))


def tool_chest_paint(name="Detail tool chest paint", *, unit: float = P.MM, neighbours: bool = False, ghosts=(), **kw):
    """A tool chest's enamel. ghosts: where stickers were, (axis the face looks along, its two other coordinates in mm, width, height,
    degrees turned): cleaner paint in a ragged rim of glue. Never a letter or a number."""
    return _painted(name, replace(P.TOOL_CHEST_PAINT, **kw), unit, neighbours, ghosts)


def oil_can_tin(name="Detail oil can tin", *, unit: float = P.MM, neighbours: bool = False, ghosts=(), **kw):
    """A can or a drum: painted tin, rubbed to the metal on its rims, oil run down its side."""
    return _painted(name, replace(P.OIL_CAN_TIN, **kw), unit, neighbours, ghosts)


def tyre_rack(name="Detail rack paint", *, unit: float = P.MM, neighbours: bool = False, ghosts=(), **kw):
    """A steel rack's thin paint, worn through where tyres are pushed over it, rust from every scratch."""
    return _painted(name, replace(P.RACK_PAINT, **kw), unit, neighbours, ghosts)


def _wooden(name, p, along, unit, neighbours, joints=False):
    m = _Mat(name, p, unit)
    A = AXES[along]
    x = m.vector("DOT_PRODUCT", m.mm, A)
    off = m.vector("SUBTRACT", m.mm, m.vector("MULTIPLY", m.mm, A))  # across the grain
    # every board its own piece of the tree: the pattern jumps from one to the next
    a, b, c = m.split(off)
    wide = {"x": b, "y": a, "z": a}[along]
    board = _n(m.mt, "ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    _l(m.mt, m.math("FLOOR", m.math("DIVIDE", wide, p.board_mm)), board.inputs["W"])
    shift = m.vector("SCALE", board.outputs["Color"], Scale=900.0)
    drawn = lambda k: m.vector("ADD", m.vector("ADD", off, m.vector("MULTIPLY", m.mm, _times(A, 1.0 / k))), shift)  # noqa: E731  (k times as long as wide)
    slow = m.noise(0.42 * p.board_mm, 2.5, 0.5, at=drawn(9.0))
    ring = m.math("FRACT", m.mul(slow, p.rings))  # the year's lines, long ovals along the board: each darkens slowly and ends at once
    fibre = m.noise(p.fibre_mm, 4.0, 0.65, at=drawn(26.0))
    pore = m.mul(m.ramp(m.noise(0.42 * p.fibre_mm, 2.0, 0.5, at=drawn(11.0)), 0.58, 0.68), m.ramp(ring, 0.0, 0.9, 0.25, 1.0))  # short ticks, most in the late wood
    end = m.ramp(m.math("ABSOLUTE", m.vector("DOT_PRODUCT", m.facing(), A)), 0.70, 0.90)  # a board's end: rough, dark, no lines along it
    col = m.mix(m.ramp(ring, 0.30, 0.97, 0.0, 0.85), p.tone, p.dark)
    col = m.mix(m.ramp(fibre, 0.38, 0.66, 0.0, 0.50), col, p.dark)
    col = m.mix(m.mul(pore, 0.70), col, _times(p.dark, 0.45))
    col = m.mix(end, col, tuple(0.45 * a + 0.55 * b for a, b in zip(p.tone, p.dark)))
    tint = m.add(0.80, m.mul(board.outputs["Value"], 0.38))
    col = m.mix(1.0, col, m.join(tint, tint, tint), "MULTIPLY")
    d, k, _ = m.scatter(drawn(2.4), (p.knot_mm,) * 3)
    knot = m.mul(m.ramp(d, 0.13, 0.05), m.math("LESS_THAN", k, p.knots))
    col = m.mix(m.mul(knot, 0.85), col, _times(p.dark, 0.45))
    edge, scuff = m.edge(p.edge_mm), m.scuffs(p.scuff, 8.0 * p.fibre_mm * 4, 0.35 * p.fibre_mm)
    col = m.mix(m.mul(edge, 0.50), col, _times(p.tone, 1.35))
    col = m.mix(m.mul(scuff, 0.80), col, _times(p.dark, 0.40))
    oil = m.mul(m.ramp(m.noise(p.oil_mm, 6.0, 0.62), 0.50, 0.66), p.oil)
    col = m.mix(oil, col, (0.022, 0.016, 0.011))
    dirt = m.mul(m.corner(p.dirt_mm, neighbours), p.dirt)
    col = m.mix(dirt, col, (0.026, 0.020, 0.014))
    rough = m.add(p.rough, m.mul(m.less(fibre, 0.5), 0.20), m.mul(oil, -0.28))
    seen = m.drawn(p.fibre_mm)
    heights = [m.mul(m.wide(fibre), seen, p.deep_mm), m.mul(pore, seen, -0.6 * p.deep_mm)]
    if joints:  # one flat sheet stands for several boards: a dark gap from each to the next
        gap = m.ramp(m.math("ABSOLUTE", m.less(m.math("FRACT", m.math("ADD", m.math("DIVIDE", wide, p.board_mm), 0.5)), 0.5)), 1.1 / p.board_mm, 0.45 / p.board_mm)
        col = m.mix(m.mul(gap, 0.92), col, (0.010, 0.008, 0.006))
        heights.append(m.mul(gap, -1.4))
    return m.done(col, rough, None, m.relief(*heights))


def bench_wood(name="Detail bench wood", *, along: str = "x", unit: float = P.MM, neighbours: bool = False, joints: bool = False, **kw):
    """A workbench's top: old boards, the year's lines along `along`, soaked with oil, cut and dented, pale on its worn edges. joints: draw the
    gaps between the boards too, for a top that is one flat sheet."""
    return _wooden(name, replace(P.BENCH_WOOD, **kw), along, unit, neighbours, joints)


def crate(name="Detail crate wood", *, along: str = "x", unit: float = P.MM, neighbours: bool = False, **kw):
    """Rough pine: pale, knotty, grey with dust."""
    return _wooden(name, replace(P.CRATE_WOOD, **kw), along, unit, neighbours)


def cardboard(name="Detail cardboard", *, unit: float = P.MM, neighbours: bool = False, tape=None, **kw):
    """A carton: the corrugation shows through as faint upright lines, its edges are scuffed pale, it has been damp at the bottom. tape: a
    strip of brown tape, (axis across it, where along that axis in mm, how wide)."""
    p = replace(P.CARDBOARD, **kw)
    m = _Mat(name, p, unit)
    x, y, z = m.split(m.mm)
    nx, ny, nz = (m.math("ABSOLUTE", v) for v in m.split(m.facing()))
    side = m.mixf(m.math("GREATER_THAN", nx, 0.7), x, y)  # the way across the flutes on the face that is seen
    flute = m.mul(m.math("SINE", m.mul(side, 2 * math.pi / p.flute_mm)), m.drawn(p.flute_mm))  # (even lines close together make waves of their own)
    fibre = m.noise(1.1, 5.0, 0.7)
    cloud = m.noise(p.stain_mm, 5.0, 0.6)
    col = m.mix(m.ramp(cloud, 0.34, 0.72), _times(p.tone, 1.10), _times(p.tone, 0.74))
    shade = m.add(1.0, m.mul(flute, p.flute), m.mul(m.less(fibre, 0.5), 0.22))
    col = m.mix(1.0, col, m.join(shade, shade, shade), "MULTIPLY")
    rough = p.rough
    if tape is not None:
        axis, at, w = tape
        t = m.less(m.vector("DOT_PRODUCT", m.mm, AXES[axis]), at)
        on = m.ramp(m.add(m.math("ABSOLUTE", t), m.mul(m.less(m.noise(9.0, 3.0), 0.5), 1.6)), w / 2 + 0.3, w / 2 - 0.3)
        col = m.mix(m.mul(on, 0.80), col, p.tape_tone)
        rough = m.mixf(on, p.rough, 0.34)
    edge = m.edge(p.edge_mm)
    col = m.mix(m.mul(edge, 0.75), col, p.pale)
    col = m.mix(m.mul(m.scuffs(p.scuff, 60.0, 1.0), 0.7), col, p.pale)
    damp = m.mul(m.ramp(m.add(cloud, m.mul(m.ramp(m.split(m.facing("WORLD"))[2], 0.2, 0.8), -0.2)), 0.56, 0.60), p.stain)
    col = m.mix(damp, col, _times(p.tone, 0.42))
    dirt = m.mul(m.corner(p.dirt_mm, neighbours), p.dirt)
    col = m.mix(dirt, col, (0.034, 0.026, 0.018))
    return m.done(col, rough if not isinstance(rough, float) else None, None, m.relief(m.mul(flute, p.flute_deep_mm), m.mul(m.wide(m.noise(34.0, 3.0)), 0.8)))


def old_rubber(name="Detail old rubber", *, unit: float = P.MM, neighbours: bool = False, **kw):
    """A tyre's rubber after years in a corner: greyed, brownish in patches, dust on top and in the grooves."""
    p = replace(P.OLD_RUBBER, **kw)
    m = _Mat(name, p, unit)
    up = m.split(m.facing("WORLD"))[2]
    cloud = m.noise(p.bloom_mm, 4.0, 0.6)
    col = m.mix(m.ramp(cloud, 0.40, 0.70, 0.0, 0.8), p.tone, p.bloom)
    col = m.mix(m.scuffs(p.scuff, 70.0, 1.6), col, _times(p.dust_tone, 0.7))
    dust = m.math("MAXIMUM", m.mul(m.ramp(up, 0.35, 0.95), m.ramp(m.noise(0.35 * p.bloom_mm, 4.0, 0.62), 0.32, 0.68, 0.30, 1.0), p.dust), m.mul(m.corner(p.dirt_mm, neighbours), p.dirt))
    col = m.mix(dust, col, p.dust_tone)
    rough = m.add(p.rough, m.mul(dust, 0.16), m.mul(m.less(cloud, 0.5), 0.12))
    return m.done(col, rough, None, m.relief(m.mul(m.wide(m.noise(p.grain_mm, 3.0)), m.drawn(p.grain_mm), p.grain_deep_mm)))


def garage_wall(name="Detail garage wall", *, unit: float = P.MM, **kw):
    """Plaster in two paints: dark to chest height, pale above, dirt climbing from the floor, runs coming down from the roof, a crack or two."""
    p = replace(P.GARAGE_WALL, **kw)
    m = _Mat(name, p, unit)
    x, y, z = m.split(m.mm)
    wave, grain, cloud = m.noise(p.wave_mm, 3.0), m.noise(p.grain_mm, 2.0, 0.6), m.noise(3.0 * p.wave_mm, 5.0, 0.62)
    paint = [m.mix(m.ramp(cloud, 0.32, 0.70), _times(c, 1.12), _times(c, 0.76)) for c in (p.low_tone, p.tone)]
    line = m.add(z, m.mul(m.less(m.noise(60.0, 3.0), 0.5), 14.0))
    col = m.mix(m.ramp(line, p.band_mm - 4.0, p.band_mm + 4.0), *paint)
    chip = m.ramp(m.add(m.noise(0.5 * p.wave_mm, 6.0, 0.70), m.ramp(z, 700.0, 0.0, 0.0, 0.10)), 0.665, 0.680)
    col = m.mix(m.mul(chip, 0.85), col, (0.230, 0.215, 0.185))  # (the plaster under it, where something has knocked)
    # a crack runs up the wall at a slant and wanders a little; a noise's own contour closed on itself and read as scribbling
    slant = m.add(x, y, m.mul(z, 0.45), m.mul(m.less(m.noise(1.8 * p.wave_mm, 3.0, 0.5), 0.5), 0.36 * p.wave_mm))
    off = m.mul(m.math("ABSOLUTE", m.less(m.math("FRACT", m.math("DIVIDE", slant, 7.6 * p.wave_mm)), 0.5)), 7.6 * p.wave_mm)
    crack = m.mul(m.ramp(off, 2.8, 0.8), m.ramp(m.noise(3.0 * p.wave_mm, 1.0), 0.50, 0.60), p.crack)
    runs = m.mul(m.ramp(m.noise(150.0, 5.0, 0.6, at=m.vector("MULTIPLY", m.mm, (1.0, 1.0, 0.07))), 0.50, 0.76), p.runs)
    foot = m.mul(m.ramp(m.add(z, m.mul(cloud, 420.0)), 620.0, 150.0), p.dirt)
    dark = m.math("MAXIMUM", m.math("MAXIMUM", runs, foot), crack)
    col = m.mix(dark, col, p.dirt_tone)
    return m.done(col, m.add(p.rough, m.mul(m.less(wave, 0.5), 0.14)), None, m.relief(m.mul(wave, p.wave_deep_mm), m.mul(grain, m.drawn(p.grain_mm), p.grain_deep_mm), m.mul(chip, -1.2)))


# ---------------------------------------------------------------- all of them by name, and putting a part in the scene

BUILDERS = {
    "cast_iron": cast_iron, "turned_steel": turned_steel, "plated_steel": plated_steel, "tempered_steel": tempered_steel, "aged_brass": aged_brass, "aged_bronze": aged_bronze,
    "sawn_steel": sawn_steel, "braided_hose": braided_hose_material, "braided_nylon": lambda name="Detail braided nylon", **kw: braided_hose_material(name, "nylon", **kw),
    "tool_chest_paint": tool_chest_paint, "oil_can_tin": oil_can_tin, "tyre_rack": tyre_rack, "bench_wood": bench_wood, "crate": crate, "cardboard": cardboard,
    "old_rubber": old_rubber, "garage_wall": garage_wall,
}


def apply(mt, kind: str, **kw):
    """Makes a material over as one of BUILDERS, in place: every object that has it, and its name, stay as they are."""
    return BUILDERS[kind](mt, **kw)


def obj(name, mesh, mats, *, unit: float = P.UNIT, slots=None, uv=None, sharp: float = 32.0, part: str = "detail"):
    """A mesh of geom.py as an object: its millimetres turned into metres, smooth with its true edges kept, its weave's UV map on it.

    It comes with its own chamfers, so a modifier that does nothing stands where realism/look.bevel_all would put another bevel (that one skips
    an object that has one): 0.6 mm more would round a thread away. mats: one material, or several with slots (one number for each face)."""
    V, F = mesh
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(V, float) * unit).tolist(), [], [tuple(int(i) for i in f) for f in F])
    for mt in mats if isinstance(mats, (list, tuple)) else (mats,):
        me.materials.append(mt)
    if slots is not None:
        me.polygons.foreach_set("material_index", np.asarray(slots, np.int32))
    if uv is not None:
        layer = me.uv_layers.new(name=UV)
        if len(uv) != len(me.loops):
            raise ValueError(f"{name}: {len(uv)} places for {len(me.loops)} corners")
        layer.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    o.rotation_mode = "QUATERNION"
    o["part"], o["detail"] = part, True
    keep = o.modifiers.new("Detail: has its own edges", "BEVEL")
    keep.width, keep.limit_method = 0.0, "NONE"
    keep.show_render = keep.show_viewport = False
    bpy.context.scene.collection.objects.link(o)
    return o


def hose(name, path, d: float, *, braid: str = "steel", unit: float = P.UNIT, fittings=None, detail: float = 1.0, **kw) -> list:
    """A braided hose along a path, woven and with its fittings on: [hose, fittings]. fittings: their material (None: plated steel)."""
    parts = G.braided_hose_parts(path, d, detail=detail)
    sleeve = obj(name, parts["hose"], braided_hose_material(f"{name} braid", braid, unit=unit, **kw), unit=unit, uv=G.braided_hose_uv(path, d, detail=detail))
    ends = fittings or plated_steel(f"{name} fittings", unit=unit)
    return [sleeve, obj(f"{name} fittings", parts["fittings"], ends, unit=unit)]
