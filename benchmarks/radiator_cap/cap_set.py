"""EP.61 scene (Blender, Cycles CPU): why you never open a hot radiator cap.

- The car: the pinned CC0 sedan in deep cherry red. Its hood is cut out of the body along the panel lines (cap_geom.HOOD_*) and hung
  on a hinge at its back edge: under the skin an inner panel with lightening holes and a black insulation pad, a prop rod from the
  radiator support. The cut edges of the fenders and the front fold down into flanges, so the opening has real sheet-metal edges.
- The engine bay (cap_geom): the radiator (aluminium core with its fins, black nylon end tanks, the filler neck and the pressure cap
  on the right tank), the fan shroud and fan, the radiator support with the hood latch, the backs of the headlamps, a transverse
  four-cylinder engine (cast block and head, valve cover, a black plastic engine cover, the intake, the heat shield over the exhaust),
  the upper and lower hoses with their clamps, the overflow hose to the coolant reservoir (translucent, green coolant inside), the
  battery, the air box, the strut towers, the inner fender aprons with their ledges, the firewall and the cowl, the splash shield.
- The geyser (rebuilt every frame by the renderer from cap_sim): the cap blown off the neck and tumbling, the coolant's jet and its
  droplets, the steam as rising puffs of smoke-like volume (each its own sphere: it rises, swells and thins out).
- The pour: a plain jug (no label, no text) tipped over the open neck, a stream of green antifreeze into it.
- The studio (far off, a backdrop card that faces the camera): the engine cut through one cylinder's axis (the block, the liner, the
  water jacket round it, the gasket, the head with its jacket and combustion chamber, the piston), the coolant drawn in the jacket as
  a glowing fill (water blue, antifreeze green, hot orange), its bubbles, the ice that grows in it and the crack it splits the block
  with; and the radiator cap and its neck cut in half (the shell, the spring, the pressure valve and its rubber seal, the vacuum
  valve, the seat, the overflow port).
- Winter: the same car, hood shut, snow on its top surfaces and on the ground, Poly Haven's birchwood (HDRI, CC0) round it.

Parts ("part" on each mesh; render_cap_film.clip_check): car, hood, radiator, cap, hose, engine, shroud, support, reservoir,
battery, airbox, apron, firewall, splash, lampback, prop, jug, ground, snow, sec_block, sec_head, sec_piston, sec_neck, sec_cap,
sec_spring, sec_valve, sec_seal; "fluid" and "graphic" are drawings (coolant, droplets, steam, streaks, backdrop). No text anywhere."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.radiator_cap import cap_geom as g
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base

TEX = dict(FS.TEX)
TEX.update({"snow_02_diff": "d185c2853c7e674161789db4eed1c5708d85e4f6e3dcb5698209568adf02aa98",
            "snow_02_nor_gl": "288539ee33387e91035be4dc8d10da574bf6a95c8374d33b6b1dc465c6949e8f",
            "snow_02_rough": "9cfa994318ef190d4540875a166c7c745184c1a166e82271bca7c0a628f8820f"})
WINTER_HDRI = ("birchwood_4k.exr", "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/birchwood_4k.exr",
               "6a9a739c705aa9ffb61ebf2b03425934bac18371259c62569a8cb907475192f3")
SUN_FROM = Vector((-0.479, 0.878, 0.0))            # the low sun ahead of the car, to its left: behind the opening's camera, so the steam's
                                                   # near side is sunlit (white), and every bay view looks at the HDRI's hedges and houses,
                                                   # away from its parking sign and the parked car's plate (the renderer checks)
STUDIO = Vector(g.STUDIO)
CAPCUT = Vector(g.CAPCUT)
CHERRY = (0.30, 0.008, 0.012)                       # the car's paint
N_PUFFS = 46                                        # steam puffs (spheres of volume), reused every frame
CAP_SEG = 72


def fetch() -> None:
    FS.fetch()
    R._get(WINTER_HDRI[1], R.PH / WINTER_HDRI[0], WINTER_HDRI[2])
    for k, sha in TEX.items():
        t, s = (k[:-7], "nor_gl") if k.endswith("nor_gl") else k.rsplit("_", 1)
        R._get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{t}/{t}_{s}_2k.jpg", R.PH / "tex" / f"{t}_{s}_2k.jpg", sha)


tag, adopt, rb, cyl = FS.tag, FS.adopt, FS.rb, FS.cyl


PROPS = ("operation", "data_type", "blend_type", "clamp_factor", "use_clamp", "noise_dimensions", "noise_type", "feature",
         "distance", "voronoi_dimensions", "wave_type", "bands_direction", "interpolation_type", "falloff_type")


def _n(mt, kind, **kw):
    """A shader node: its properties (PROPS: operation, data_type...) set first, since they decide its sockets, then its inputs."""
    n = mt.node_tree.nodes.new(kind)
    for k in [k for k in kw if k in PROPS]:
        setattr(n, k, kw.pop(k))
    for k, v in kw.items():
        n.inputs[k].default_value = v
    return n


def _l(mt, a, b):
    R._link(mt, a, b)


# ---------------------------------------------------------------- materials

def _fins(mt, pitch=0.0016):
    """A radiator core's face: vertical fin edges every pitch (m) and the flat tubes across them every 11 mm (bump and darkening)."""
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, co, sep.inputs[0])
    fin = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    fin.inputs[1].default_value = 1.0 / pitch
    _l(mt, sep.outputs["X"], fin.inputs[0])
    sx = _n(mt, "ShaderNodeMath", operation="PINGPONG")
    sx.inputs[1].default_value = 0.5
    _l(mt, fin.outputs[0], sx.inputs[0])
    tub = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    tub.inputs[1].default_value = 1.0 / 0.011
    _l(mt, sep.outputs["Z"], tub.inputs[0])
    tz = _n(mt, "ShaderNodeMath", operation="PINGPONG")
    tz.inputs[1].default_value = 0.5
    _l(mt, tub.outputs[0], tz.inputs[0])
    tube_band = _n(mt, "ShaderNodeMapRange")
    tube_band.inputs["From Min"].default_value, tube_band.inputs["From Max"].default_value = 0.30, 0.36
    _l(mt, tz.outputs[0], tube_band.inputs["Value"])
    h = _n(mt, "ShaderNodeMath", operation="MAXIMUM")
    _l(mt, sx.outputs[0], h.inputs[0])
    _l(mt, tube_band.outputs["Result"], h.inputs[1])
    bp = _n(mt, "ShaderNodeBump", Strength=0.9, Distance=0.0008)
    _l(mt, h.outputs[0], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    dark = _n(mt, "ShaderNodeMix", data_type="RGBA")
    dark.inputs["A"].default_value = (0.02, 0.02, 0.022, 1)
    dark.inputs["B"].default_value = (*b.inputs["Base Color"].default_value[:3], 1)
    _l(mt, h.outputs[0], dark.inputs["Factor"])
    _l(mt, dark.outputs["Result"], b.inputs["Base Color"])
    return mt


def _snowy(mt, name="Snow"):
    """Snow on the upward faces of the car's paint: a Value node (0 none, 1 full) the renderer sets; a noisy edge, sparkle-free."""
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    paint = out.inputs["Surface"].links[0].from_socket
    snow = _n(mt, "ShaderNodeBsdfPrincipled")
    snow.inputs["Base Color"].default_value = (0.86, 0.89, 0.93, 1)
    snow.inputs["Roughness"].default_value = 0.72
    snow.inputs["Subsurface Weight"].default_value = 0.25
    snow.inputs["Subsurface Radius"].default_value = (0.25, 0.3, 0.4)
    geo = _n(mt, "ShaderNodeNewGeometry")
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, geo.outputs["Normal"], sep.inputs[0])
    nz = _n(mt, "ShaderNodeTexNoise", Scale=9.0, Detail=6.0, Roughness=0.65)
    _l(mt, geo.outputs["Position"], nz.inputs["Vector"])
    edge = _n(mt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    _l(mt, nz.outputs["Fac"], edge.inputs[0])
    edge.inputs[1].default_value = 0.35
    _l(mt, sep.outputs["Z"], edge.inputs[2])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.86, 0.95
    _l(mt, edge.outputs[0], mr.inputs["Value"])
    amt = _n(mt, "ShaderNodeValue")
    amt.name = amt.label = name
    amt.outputs[0].default_value = 0.0
    f = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    _l(mt, mr.outputs["Result"], f.inputs[0])
    _l(mt, amt.outputs[0], f.inputs[1])
    mix = _n(mt, "ShaderNodeMixShader")
    _l(mt, f.outputs[0], mix.inputs["Fac"])
    _l(mt, paint, mix.inputs[1])
    _l(mt, snow.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], out.inputs["Surface"])
    return amt


def _liquid(name, colour, emit=0.0, ior=1.36, rough=0.02, absorb=None):
    mt = R.pbr(name, colour, rough, 0.0, Transmission_Weight=1.0, IOR=ior)
    if emit:
        b = R.bsdf(mt)
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = emit
    return mt


def _section_fill(name):
    """The coolant in the cut jacket, drawn the way a cutaway drawing paints it: an opaque, lit liquid face in its temperature's
    colour (no transmission, so the cut shows the coolant and not a mirror of the walls), with a soft inner glow that is strongest
    where the face looks at the camera and falls off at grazing angles (so the half ring reads round), a thin clear coat for the wet
    sheen, and a slow churn in the glow so it reads as moving liquid. Its colour and glow come from the RGB/Value nodes "Tint" and
    "Glow", which the renderer sets."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = nt.nodes.new("ShaderNodeRGB")
    col.name = col.label = "Tint"
    col.outputs[0].default_value = (0.12, 0.42, 1.0, 1)
    stren = nt.nodes.new("ShaderNodeValue")
    stren.name = stren.label = "Glow"
    stren.outputs[0].default_value = 1.2
    surf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # the lit colour: the tint, a little darker (the glow adds the rest)
    dk = nt.nodes.new("ShaderNodeMix")
    dk.data_type = "RGBA"
    dk.blend_type = "MULTIPLY"
    dk.inputs["Factor"].default_value = 1.0
    dk.inputs[7].default_value = (0.38, 0.38, 0.38, 1)
    nt.links.new(col.outputs[0], dk.inputs[6])
    nt.links.new(dk.outputs[2], surf.inputs["Base Color"])
    surf.inputs["Roughness"].default_value = 0.35
    surf.inputs["Coat Weight"].default_value = 0.6
    surf.inputs["Coat Roughness"].default_value = 0.08
    surf.inputs["Specular IOR Level"].default_value = 0.3
    surf.inputs["Subsurface Weight"].default_value = 0.25
    surf.inputs["Subsurface Radius"].default_value = (0.004, 0.004, 0.004)
    nt.links.new(col.outputs[0], surf.inputs["Emission Color"])
    # the glow: Glow x 0.5, x a churn (0.75..1.15), x how squarely the face looks at the camera (0.35 at grazing .. 1 face on)
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 0.5
    nt.links.new(stren.outputs[0], k.inputs[0])
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 45.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(co.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.75, 1.15
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    fr = nt.nodes.new("ShaderNodeMapRange")
    fr.inputs["To Min"].default_value, fr.inputs["To Max"].default_value = 1.0, 0.35
    nt.links.new(lw.outputs["Facing"], fr.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(k.outputs[0], m1.inputs[0])
    nt.links.new(mr.outputs["Result"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(fr.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs[0], surf.inputs["Emission Strength"])
    nt.links.new(surf.outputs[0], out.inputs["Surface"])
    return mt


def _froth():
    """The jet's unbroken core: coolant torn into foam by its own steam as it flashes (it leaves the neck boiling): milky green-white,
    matte (foam scatters light, it does not mirror it), ragged (holes where the noise is low), streaked along the flow (the noise
    stretched up the jet), its silhouette dissolving (alpha falls off where the surface turns away from the camera, so the column has
    no hard glassy edge), churning with the renderer's Time."""
    mt = bpy.data.materials.new("Coolant froth")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.90, 0.97, 0.86, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Subsurface Weight"].default_value = 0.35
    b.inputs["Subsurface Radius"].default_value = (0.02, 0.03, 0.015)
    b.inputs["Specular IOR Level"].default_value = 0.08
    b.inputs["IOR"].default_value = 1.34
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (110.0, 110.0, 30.0)           # finer round the jet than along it: torn foam, a little streaked
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.7
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    tm = nt.nodes.new("ShaderNodeValue")
    tm.name = tm.label = "Time"
    tw = nt.nodes.new("ShaderNodeMath")
    tw.operation = "MULTIPLY"
    tw.inputs[1].default_value = 7.0
    nt.links.new(tm.outputs[0], tw.inputs[0])
    nt.links.new(tw.outputs[0], nz.inputs["W"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.40, 0.66
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    # the soft edge: face on 1, grazing 0
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    ed = nt.nodes.new("ShaderNodeMapRange")
    ed.interpolation_type = "SMOOTHSTEP"
    ed.inputs["From Min"].default_value, ed.inputs["From Max"].default_value = 0.92, 0.45
    nt.links.new(lw.outputs["Facing"], ed.inputs["Value"])
    al = nt.nodes.new("ShaderNodeMath")
    al.operation = "MULTIPLY"
    nt.links.new(mr.outputs["Result"], al.inputs[0])
    nt.links.new(ed.outputs["Result"], al.inputs[1])
    nt.links.new(al.outputs[0], b.inputs["Alpha"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.9
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def _steam():
    """Steam: a volume whose density falls off from each puff's centre (object space) and breaks up with a noise; how thick a puff is
    comes from its object colour (red channel), set per frame."""
    mt = bpy.data.materials.new("Steam")
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.96, 0.97, 0.98, 1)
    vol.inputs["Anisotropy"].default_value = 0.15     # a little forward: sunlit from the camera's side, the steam stays white
    vol.inputs["Absorption Color"].default_value = (0.92, 0.92, 0.94, 1)
    co = nt.nodes.new("ShaderNodeTexCoord")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(co.outputs["Object"], ln.inputs[0])
    fall = nt.nodes.new("ShaderNodeMapRange")
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = 1.0, 0.25
    fall.interpolation_type = "SMOOTHSTEP"
    nt.links.new(ln.outputs["Value"], fall.inputs["Value"])
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    nt.links.new(co.outputs["Object"], off.inputs[0])
    rnd = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(info.outputs["Random"], rnd.inputs["X"])
    nt.links.new(info.outputs["Random"], rnd.inputs["Y"])
    nt.links.new(rnd.outputs[0], off.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(off.outputs[0], nz.inputs["Vector"])
    tm = nt.nodes.new("ShaderNodeValue")
    tm.name = tm.label = "Time"
    tm.outputs[0].default_value = 0.0
    w = nt.nodes.new("ShaderNodeMath")
    w.operation = "MULTIPLY_ADD"                               # W = random * 9 + time * 0.8: each puff its own, boiling as it goes
    nt.links.new(info.outputs["Random"], w.inputs[0])
    w.inputs[1].default_value = 9.0
    tw = nt.nodes.new("ShaderNodeMath")
    tw.operation = "MULTIPLY"
    nt.links.new(tm.outputs[0], tw.inputs[0])
    tw.inputs[1].default_value = 0.8
    nt.links.new(tw.outputs[0], w.inputs[2])
    nt.links.new(w.outputs[0], nz.inputs["W"])
    sh = nt.nodes.new("ShaderNodeMapRange")
    sh.inputs["From Min"].default_value, sh.inputs["From Max"].default_value = 0.38, 0.72
    nt.links.new(nz.outputs["Fac"], sh.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(fall.outputs["Result"], m1.inputs[0])
    nt.links.new(sh.outputs["Result"], m1.inputs[1])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(info.outputs["Color"], sep.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(sep.outputs[0], m2.inputs[1])
    gain = nt.nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    gain.name = gain.label = "Density"
    nt.links.new(m2.outputs[0], gain.inputs[0])
    gain.inputs[1].default_value = 26.0                        # per metre, at a puff's core (its colour's red channel = 1)
    nt.links.new(gain.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    return mt


def materials() -> dict:
    M = {}
    M["bay_paint"] = R.pbr("Bay paint", (0.20, 0.006, 0.009), 0.36, 0.0, coat_weight=0.5, coat_roughness=0.2)
    R.micro(M["bay_paint"], scale=900.0, bump=0.03, rough_var=0.25, smudge=0.55)
    M["black"] = R.pbr("Black plastic", (0.017, 0.017, 0.018), 0.55, 0.0)
    R.micro(M["black"], scale=2600.0, bump=0.25, rough_var=0.15, smudge=0.35)
    M["cover"] = R.pbr("Engine cover", (0.022, 0.022, 0.024), 0.42, 0.0, coat_weight=0.2, coat_roughness=0.3)
    R.micro(M["cover"], scale=3800.0, bump=0.35, rough_var=0.1, smudge=0.25)
    M["nylon"] = R.pbr("Radiator tank nylon", (0.021, 0.021, 0.022), 0.36, 0.0)
    R.micro(M["nylon"], scale=2000.0, bump=0.06, rough_var=0.2, smudge=0.4)
    M["fins"] = _fins(R.pbr("Radiator core", (0.36, 0.36, 0.37), 0.42, 1.0))
    M["alu"] = R.pbr("Cast aluminium", (0.42, 0.42, 0.43), 0.5, 1.0)
    R.micro(M["alu"], scale=1800.0, bump=0.3, rough_var=0.3, smudge=0.6)
    M["block"] = VS.cast_iron("Engine block", (0.16, 0.16, 0.165), rust=0.05)
    M["zinc"] = R.pbr("Zinc plated steel", (0.62, 0.62, 0.64), 0.27, 1.0)
    R.micro(M["zinc"], scale=1600.0, bump=0.02, rough_var=0.3, smudge=0.3)
    M["steel_black"] = VS.painted_casting("Black painted steel", (0.02, 0.02, 0.022), 0.45, 0.3)
    M["rubber"] = R.pbr("Hose rubber", (0.014, 0.014, 0.015), 0.58, 0.0, sheen_weight=0.2)
    R.micro(M["rubber"], scale=1500.0, bump=0.05, rough_var=0.15, smudge=0.35)
    M["res"] = R.pbr("Reservoir plastic", (0.82, 0.80, 0.74), 0.35, 0.0, Transmission_Weight=0.55, Subsurface_Weight=0.25)
    R.micro(M["res"], scale=1200.0, bump=0.04, rough_var=0.2, smudge=0.5)
    M["coolant"] = _liquid("Coolant", (0.18, 0.85, 0.22))
    M["spray"] = R.pbr("Coolant spray", (0.52, 0.92, 0.42), 0.02, 0.0, Transmission_Weight=0.90, IOR=1.34)   # green antifreeze drops
    M["froth"] = _froth()
    M["red"] = R.pbr("Red terminal cover", (0.42, 0.012, 0.012), 0.4, 0.0)
    M["yellow"] = R.pbr("Yellow plastic", (0.75, 0.48, 0.02), 0.4, 0.0)
    M["insulation"] = R.pbr("Hood insulation", (0.028, 0.028, 0.03), 0.95, 0.0)
    R.micro(M["insulation"], scale=1200.0, bump=0.6, rough_var=0.05, smudge=0.2)
    M["shield"] = R.pbr("Heat shield", (0.66, 0.66, 0.68), 0.33, 1.0)
    R.micro(M["shield"], scale=160.0, bump=0.5, rough_var=0.35, smudge=0.4)
    M["jug"] = R.pbr("Jug plastic", (0.88, 0.88, 0.84), 0.5, 0.0, Subsurface_Weight=0.6, Subsurface_Radius=(0.015, 0.015, 0.012),
                     Specular_IOR_Level=0.35)
    M["jug_band"] = R.pbr("Jug band", (0.05, 0.25, 0.08), 0.45, 0.0)
    M["concrete"] = R.textured("Driveway concrete", "concrete_floor_02", 2.5, (0.9, 0.9, 0.88), 1.0, 0.5)
    M["snow"] = R.textured("Snow", "snow_02", 2.0, (1.0, 1.0, 1.0), 1.0, 0.8)
    M["steam"] = _steam()
    M["streak"] = VS.emitter("Air streak", (0.3, 0.85, 1.0), 9.0, attr="air_col")
    # the studio
    M["cut"] = R.pbr("Section face", (0.34, 0.345, 0.36), 0.36, 0.85)
    R.micro(M["cut"], scale=2400.0, bump=0.04, rough_var=0.25, smudge=0.15)
    M["cut_iron"] = R.pbr("Section face iron", (0.085, 0.082, 0.08), 0.5, 0.55)
    R.micro(M["cut_iron"], scale=3000.0, bump=0.05, rough_var=0.25, smudge=0.1)
    M["liner"] = VS.cast_iron("Liner iron", (0.12, 0.12, 0.125), rust=0.0)
    M["piston"] = R.pbr("Piston", (0.5, 0.5, 0.51), 0.33, 1.0)
    R.micro(M["piston"], scale=2000.0, bump=0.02, rough_var=0.25, smudge=0.45)
    M["gasket"] = R.pbr("Head gasket", (0.25, 0.25, 0.26), 0.35, 1.0)
    M["steel"] = R.pbr("Forged steel", (0.30, 0.30, 0.31), 0.32, 1.0)
    R.micro(M["steel"], scale=2200.0, bump=0.05, rough_var=0.3, smudge=0.4)
    M["cam"] = R.pbr("Ground steel", (0.55, 0.55, 0.56), 0.17, 1.0)
    R.micro(M["cam"], scale=3000.0, bump=0.01, rough_var=0.2, smudge=0.3)
    M["spring"] = R.pbr("Spring steel", (0.24, 0.24, 0.26), 0.3, 1.0)
    M["ceramic"] = R.pbr("Plug ceramic", (0.86, 0.85, 0.80), 0.22, 0.0, coat_weight=0.4, coat_roughness=0.1)
    M["fill"] = _section_fill("Section coolant")
    M["fill_head"] = _section_fill("Section coolant (head)")
    M["ice"] = R.pbr("Ice", (0.80, 0.90, 1.0), 0.18, 0.0, Transmission_Weight=0.35, Emission_Color=(0.55, 0.75, 1.0, 1),
                     Emission_Strength=0.45)
    R.micro(M["ice"], scale=260.0, bump=0.5, rough_var=0.4, smudge=0.2)
    # the bubbles: white pearls on the cut face (a cutaway's convention), opaque, with a wet highlight and a little light of their own
    # so they stay white over the glowing coolant
    M["bubble"] = R.pbr("Bubble", (0.93, 0.97, 1.0), 0.18, 0.0, Coat_Weight=1.0, Coat_Roughness=0.04, Emission_Color=(0.9, 0.96, 1.0, 1),
                        Emission_Strength=0.55)
    M["crack"] = R.pbr("Crack", (0.004, 0.004, 0.004), 0.9, 0.0)
    M["flame"] = VS.emitter("Combustion", (1.0, 0.55, 0.18), 0.0)
    M["heat"] = VS.emitter("Hot wall", (1.0, 0.35, 0.08), 0.0)
    M["sec_tank"] = R.pbr("Section tank nylon", (0.03, 0.03, 0.032), 0.4, 0.0)
    M["arrow"] = VS.emitter("Pressure arrow", (1.0, 0.55, 0.15), 7.0)
    M["backdrop"] = R.pbr("Studio backdrop", (0.018, 0.019, 0.021), 0.9, 0.0)
    return M


# ---------------------------------------------------------------- the car and its hood

def _headlamp(mt):
    """The CC0 car's flat white headlamps as a faceted chrome reflector under a clear lens (a clear coat over a bumpy mirror)."""
    b = R.bsdf(mt)
    b.inputs["Base Color"].default_value = (0.78, 0.79, 0.82, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.1
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.0
    b.inputs["Emission Strength"].default_value = 0.0
    co = R._obj_coords(mt)
    vo = _n(mt, "ShaderNodeTexVoronoi", Scale=55.0)
    _l(mt, co, vo.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.45, Distance=0.002)
    _l(mt, vo.outputs["Distance"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])


def car_load(source) -> dict:
    C = FS.car_load(source)
    for o in C["root"].children_recursive:
        if o.type == "MESH":
            o["part"] = "car"
    paint = bpy.data.materials.get("blue")
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (*CHERRY, 1)
    ps.inputs["Metallic"].default_value = 0.35
    ps.inputs["Roughness"].default_value = 0.3
    ps.inputs["Coat Weight"].default_value = 1.0
    ps.inputs["Coat Roughness"].default_value = 0.03
    lamp = bpy.data.materials.get("lamp")
    if lamp is not None and lamp.use_nodes:
        _headlamp(lamp)
    black = bpy.data.materials.get("black")
    for o in C["root"].children_recursive:
        if o.type == "MESH" and (o.name.startswith("Grille bar") or o.name.startswith("Blank registration panel")):
            o.data.materials[0] = black                       # (black grille bars; the blank white plates go: a bare plate recess)
    C["snow"] = [_snowy(paint)]
    for nm in ("black", "lamp", "white", "chrome", "steel"):
        m = bpy.data.materials.get(nm)
        if m is not None and m.use_nodes:
            C["snow"].append(_snowy(m, f"Snow ({nm})"))
    return C


def _bisect_cut(ob, planes, inside) -> list:
    """Split ob's mesh along the planes (world), take out the faces inside() and return them as world-space (verts, faces, mats)."""
    mw = ob.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(mw)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-6)
    sel = [f for f in bm.faces if inside(f)]
    V, F, FM, vmap = [], [], [], {}
    for f in sel:
        idx = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = len(V)
                V.append(tuple(v.co))
            idx.append(vmap[v.index])
        F.append(tuple(idx))
        FM.append(f.material_index)
    # the body's new edge along the cut: fold a flange down from it (the sheet's thickness and its return)
    bmesh.ops.delete(bm, geom=sel, context="FACES")
    rim = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs(v.co.x) <= g.HOOD_X + 1e-4 and g.HOOD_Y0 - 1e-4 <= v.co.y <=
                                                                    g.HOOD_Y1 + 1e-4 and v.co.z > 0.66 for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=rim)
    nv = [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]
    for v in nv:
        v.co.z -= 0.028
    bm.transform(mw.inverted())
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return V, F, FM


def hood(C, M) -> dict:
    """Cut the hood out of the body and hang it on its hinge; dress its underside."""
    ob = bpy.data.objects["Coachwork lower body"]
    X0, Y0, Y1 = g.HOOD_X, g.HOOD_Y0, g.HOOD_Y1

    def inside(f):
        c = f.calc_center_median()
        return abs(c.x) < X0 and Y0 < c.y < Y1 and c.z > 0.66 and f.normal.z > 0.25
    V, F, FM = _bisect_cut(ob, [((X0, 0, 0), (1, 0, 0)), ((-X0, 0, 0), (1, 0, 0)), ((0, Y0, 0), (0, 1, 0)), ((0, Y1, 0), (0, 1, 0))],
                           inside)
    if len(F) < 8:
        raise ValueError(f"the hood cut found only {len(F)} faces")
    skin = VS.mesh_obj("Hood skin", V, F, list(ob.data.materials), FM, smooth=True, part="hood")
    # the skin's edge folds under (a hemmed edge, 12 mm)
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    rim = [e for e in bm.edges if len(e.link_faces) == 1]
    ext = bmesh.ops.extrude_edge_only(bm, edges=rim)
    for v in [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]:
        v.co.z -= 0.012
    bm.to_mesh(skin.data)
    bm.free()
    skin.data.update()
    hinge = VS.empty("Hood hinge")
    hinge.location = g.HOOD_HINGE
    bpy.context.view_layer.update()
    parts = [skin]
    # the inner panel: a stamped sheet 28 mm under the skin with four lightening holes, the insulation pad on the skin between them
    x0, x1, y0, y1 = -0.655, 0.655, 0.955, 1.775
    holes = [(-0.47, -0.17, 1.03, 1.26), (0.17, 0.47, 1.03, 1.26), (-0.47, -0.17, 1.42, 1.66), (0.17, 0.47, 1.42, 1.66)]
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    ys = sorted({y0, y1} | {h[2] for h in holes} | {h[3] for h in holes})
    VV, FF = [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            b = len(VV)
            for (px, py) in ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])):
                VV.append((px, py, g.hood_skin_z(py) - 0.030))
            FF.append((b, b + 1, b + 2, b + 3))
    inner = VS.mesh_obj("Hood inner panel", VV, FF, [M["bay_paint"]], smooth=False, part="hood")
    bm = bmesh.new()
    bm.from_mesh(inner.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(inner.data)
    bm.free()
    sol = inner.modifiers.new("Sheet", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0015, 0.0
    bev = inner.modifiers.new("Edges", "BEVEL")
    bev.width, bev.segments = 0.004, 2
    parts.append(inner)
    pad = rb("Hood insulation pad", (-0.50, 1.00, 0.0), (0.50, 1.70, 0.012), M["insulation"], "hood", r=0.004)
    # follow the skin's slope: the pad's corners sit 14 mm under it (a mesh deform by moving its vertices)
    for v in pad.data.vertices:
        v.co.z = g.hood_skin_z(v.co.y) - 0.026 + (0.012 if v.co.z > 0.006 else 0.0)
    parts.append(pad)
    adopt(parts, hinge)
    return {"hinge": hinge, "objs": parts, "skin": skin}


def hood_open(H, angle: float) -> None:
    H["hinge"].rotation_euler = (angle, 0.0, 0.0)


# ---------------------------------------------------------------- the engine bay

def _hose(name, pts, r, M, part="hose", clamps=(), n=6):
    sm = FS.catmull(pts, n)
    o = FS.sweep(name, sm, r, [M["rubber"]], part, sides=24)
    out = [o]
    for k, at in enumerate(clamps):
        i = int(round(at * (len(sm) - 1)))
        d = sm[min(i + 1, len(sm) - 1)] - sm[max(i - 1, 0)]
        d /= np.linalg.norm(d) + 1e-12
        c = sm[i]
        out.append(cyl(f"{name} clamp {k}", r + 0.0018, Vector(c - d * 0.006), Vector(c + d * 0.006), M["zinc"], part, verts=32,
                       bevel=0.3))
    return out


def radiator(M) -> dict:
    cx0, cx1, cz0, cz1, t = g.CORE["x0"], g.CORE["x1"], g.CORE["z0"], g.CORE["z1"], g.CORE["t"]
    y = g.RAD_Y
    core = rb("Radiator core", (cx0, y - t / 2, cz0), (cx1, y + t / 2, cz1), M["fins"], "radiator", r=0.001)
    chan = [rb("Radiator core top channel", (cx0, y - t / 2 - 0.001, cz1), (cx1, y + t / 2 + 0.001, cz1 + 0.008), M["zinc"], "radiator",
               r=0.0015),
            rb("Radiator core bottom channel", (cx0, y - t / 2 - 0.001, cz0 - 0.008), (cx1, y + t / 2 + 0.001, cz0), M["zinc"],
               "radiator", r=0.0015)]
    T = g.TANK
    tanks = []
    for sgn, nm in ((-1, "left"), (1, "right")):
        xa, xb = (cx1, cx1 + T["w"]) if sgn > 0 else (cx0 - T["w"], cx0)
        tanks.append(rb(f"Radiator {nm} tank", (xa, T["y0"], T["z0"]), (xb, T["y1"], T["z1"]), M["nylon"], "radiator", r=0.008))
        # moulded ribs across the tank's back face
        for k in range(5):
            zz = T["z0"] + 0.05 + k * 0.065
            tanks.append(rb(f"Radiator {nm} tank rib {k}", (xa + 0.006, T["y0"] - 0.006, zz), (xb - 0.006, T["y0"] + 0.002, zz + 0.006),
                            M["nylon"], "radiator", r=0.0015))
    # the filler neck on the right tank (full turn of its profile), the overflow nipple, the cap
    nx, ny = g.NECK_C
    neck = VS.lathe("Filler neck", [(r, z + g.SEAT_Z) for r, z in g.NECK_PROFILE], [M["nylon"]], n=64, part="radiator", centre=(nx, ny))
    nip = cyl("Overflow nipple", 0.0035, (nx + g.NECK_RO - 0.002, ny, g.OVERFLOW[2]), g.OVERFLOW, M["nylon"], "radiator", verts=24)
    return {"objs": [core] + chan + tanks + [neck, nip], "core": core, "neck": neck}


def cap_mesh(M, name="Radiator cap", part="cap"):
    """The pressure cap (full turn): its shell with two ears to turn it by, the spring and valve hidden inside it."""
    o = VS.lathe(name, g.CAP_SHELL, [M["zinc"]], n=CAP_SEG, part=part)
    ears = []
    for k in (0, 1):
        a = math.pi * k
        e = rb(f"{name} ear {k}", (-0.004, -0.0035, 0.0), (0.004, 0.0035, 0.0058), M["zinc"], part, r=0.0012)
        e.matrix_world = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0.0218, 0.0, 0.0)) @ e.matrix_world
        ears.append(e)
    adopt(ears, o)
    return o, ears


def bay(M) -> dict:
    B = {}
    rad = radiator(M)
    B["radiator"] = rad["objs"]
    B["neck"] = rad["neck"]
    cap, ears = cap_mesh(M)
    B["cap"], B["cap_ears"] = cap, ears
    S = g.SHROUD
    shroud = rb("Fan shroud", (-S["x"], S["y0"], S["z0"]), (S["x"], S["y1"], S["z1"]), M["black"], "shroud", r=0.01)
    fan_hub = cyl("Fan motor", 0.045, (0.0, S["y0"] - 0.05, S["fan_c"][1]), (0.0, S["y0"] - 0.002, S["fan_c"][1]), M["steel_black"], "shroud")
    B["shroud"] = [shroud, fan_hub]
    # the radiator support: its top bar with a lip, the latch, the posts
    SU = g.SUPPORT
    sup = [rb("Radiator support bar", (-SU["x"], SU["y0"], SU["z0"]), (SU["x"], SU["y1"], SU["z1"]), M["steel_black"], "support", r=0.004),
           rb("Hood latch", (-g.LATCH["x"], g.LATCH["y0"], SU["z1"] + 0.0005), (g.LATCH["x"], g.LATCH["y1"], g.LATCH["z1"]), M["steel_black"],
              "support", r=0.004),
           rb("Hood latch striker plate", (-0.012, g.LATCH["y0"] - 0.006, g.LATCH["z1"] - 0.006), (0.012, g.LATCH["y0"] - 0.0005,
              g.LATCH["z1"] + 0.004), M["zinc"], "support", r=0.001)]
    for sgn in (-1, 1):
        sup.append(rb(f"Radiator support post {sgn:+d}", (sgn * 0.42 - 0.02, SU["y0"], 0.28), (sgn * 0.42 + 0.02, SU["y1"], SU["z0"] - 0.0005),
                      M["steel_black"], "support", r=0.003))
    B["support"] = sup
    # the headlamps' backs and their bulb caps
    HB = g.HEADLAMP_BACK
    lb = []
    for sgn in (-1, 1):
        xa, xb = sorted((sgn * HB["x0"], sgn * HB["x1"]))
        lb.append(rb(f"Headlamp back {sgn:+d}", (xa, HB["y0"], HB["z0"]), (xb, HB["y1"], HB["z1"]), M["black"], "lampback", r=0.012))
        lb.append(cyl(f"Headlamp bulb cap {sgn:+d}", 0.032, (sgn * 0.52, HB["y0"] - 0.028, 0.622), (sgn * 0.52, HB["y0"] - 0.0005, 0.622),
                      M["black"], "lampback", bevel=0.3))
    B["lampback"] = lb
    # the engine: block and head (cast), the valve cover, the plastic cover with ribs, the intake, the heat shield, the thermostat
    # housing and the water pump pulley, the oil filler cap (yellow) and the dipstick's loop
    E, VC, EC = g.ENGINE, g.VALVE_COVER, g.ENGINE_COVER
    eng = [rb("Engine block", (E["x0"], E["y0"], E["z0"]), (E["x1"], E["y1"], E["z1"]), M["block"], "engine", r=0.012),
           rb("Valve cover", (VC["x0"], VC["y0"], VC["z0"]), (VC["x1"], VC["y1"], VC["z1"]), M["alu"], "engine", r=0.014),
           rb("Engine cover", (EC["x0"], EC["y0"], EC["z0"]), (EC["x1"], EC["y1"], EC["z1"]), M["cover"], "engine", r=0.03)]
    for k in range(4):
        x = EC["x0"] + 0.07 + k * 0.1
        eng.append(rb(f"Engine cover rib {k}", (x, EC["y0"] + 0.05, EC["z1"] - 0.0005), (x + 0.045, EC["y1"] - 0.05, EC["z1"] + 0.007),
                      M["cover"], "engine", r=0.003))
    IN = g.INTAKE
    eng.append(rb("Intake manifold", (IN["x0"], IN["y0"], IN["z0"]), (IN["x1"], IN["y1"], IN["z1"]), M["black"], "engine", r=0.025))
    HS = g.HEAT_SHIELD
    eng.append(rb("Exhaust heat shield", (HS["x0"], HS["y0"], HS["z0"]), (HS["x1"], HS["y1"], HS["z1"]), M["shield"], "engine", r=0.01))
    tx, ty, tz = g.THERMOSTAT
    eng.append(rb("Thermostat housing", (tx - 0.025, ty - 0.03, tz - 0.035), (E["x0"] + 0.002, ty + 0.03, tz + 0.03), M["alu"], "engine",
                  r=0.008))
    eng.append(cyl("Thermostat outlet", g.HOSE_R - 0.003, (tx, ty + 0.002, tz + 0.005), (tx, ty + 0.034, tz + 0.005), M["alu"], "engine"))
    wx, wy, wz = g.WATER_PUMP
    eng.append(cyl("Water pump inlet", g.HOSE_R - 0.003, (E["x1"] - 0.01, wy, wz), (wx + 0.03, wy, wz), M["alu"], "engine"))
    eng.append(cyl("Oil filler cap", 0.024, (0.12, 1.25, VC["z1"] - 0.002), (0.12, 1.25, VC["z1"] + 0.02), M["yellow"], "engine", bevel=0.3))
    eng.append(VS.tube("Dipstick loop", [(-0.31, 1.47, 0.58), (-0.31, 1.47, 0.64), (-0.30, 1.475, 0.672), (-0.285, 1.475, 0.672),
                                         (-0.275, 1.47, 0.64)], 0.004, [M["yellow"]], part="engine", sides=10))
    B["engine"] = eng
    # the hoses
    B["hose"] = (_hose("Upper hose", g.UPPER_HOSE, g.HOSE_R, M, clamps=(0.04, 0.96)) +
                 _hose("Lower hose", g.LOWER_HOSE, g.HOSE_R, M, clamps=(0.04, 0.96)) +
                 _hose("Overflow hose", g.OVERFLOW_HOSE, g.OVERFLOW_R, M, n=8))
    # the radiator's hose spigots on the tanks' back faces (the hoses slip over them)
    for nm, x, z in (("upper", -0.358, 0.600), ("lower", 0.360, 0.330)):
        B["radiator"].append(cyl(f"Radiator {nm} spigot", g.HOSE_R - 0.003, (x, g.TANK["y0"] + 0.002, z), (x, g.TANK["y0"] - 0.022, z),
                                 M["nylon"], "radiator", verts=32))
    # the reservoir (translucent; the coolant inside up to its level), its cap
    RS = g.RESERVOIR
    res = rb("Coolant reservoir", (RS["x0"], RS["y0"], RS["z0"]), (RS["x1"], RS["y1"], RS["z1"]), M["res"], "reservoir", r=0.018)
    liq = rb("Reservoir coolant", (RS["x0"] + 0.004, RS["y0"] + 0.004, RS["z0"] + 0.004), (RS["x1"] - 0.004, RS["y1"] - 0.004, RS["level"]),
             M["coolant"], "fluid", r=0.012)
    rcx, rcy, rcz = g.RES_CAP
    rcap = cyl("Reservoir cap", 0.027, (rcx, rcy, rcz + 0.0005), (rcx, rcy, rcz + 0.024), M["black"], "reservoir", bevel=0.35)
    B["reservoir"] = [res, rcap]
    B["fluid_static"] = [liq]
    # the battery: case, lid, terminals (red cover on +), hold-down bar
    BT = g.BATTERY
    bat = [rb("Battery case", (BT["x0"], BT["y0"], BT["z0"]), (BT["x1"], BT["y1"], BT["z1"] - 0.012), M["black"], "battery", r=0.006),
           rb("Battery lid", (BT["x0"] + 0.002, BT["y0"] + 0.002, BT["z1"] - 0.0115), (BT["x1"] - 0.002, BT["y1"] - 0.002, BT["z1"]),
              M["cover"], "battery", r=0.005),
           rb("Battery + cover", (BT["x0"] + 0.02, BT["y1"] - 0.06, BT["z1"] + 0.0005), (BT["x0"] + 0.07, BT["y1"] - 0.02, BT["z1"] + 0.03),
              M["red"], "battery", r=0.008),
           cyl("Battery - terminal", 0.011, (BT["x1"] - 0.045, BT["y1"] - 0.04, BT["z1"] + 0.0005), (BT["x1"] - 0.045, BT["y1"] - 0.04,
               BT["z1"] + 0.02), M["zinc"], "battery"),
           rb("Battery hold-down", (BT["x0"] - 0.004, 0.5 * (BT["y0"] + BT["y1"]) - 0.012, BT["z1"] + 0.0005), (BT["x1"] + 0.004,
              0.5 * (BT["y0"] + BT["y1"]) + 0.012, BT["z1"] + 0.006), M["steel_black"], "battery", r=0.002)]
    B["battery"] = bat
    AB = g.AIR_BOX
    B["airbox"] = [rb("Air box", (AB["x0"], AB["y0"], AB["z0"]), (AB["x1"], AB["y1"], AB["z1"]), M["black"], "airbox", r=0.02),
                   rb("Air box lid", (AB["x0"] + 0.004, AB["y0"] + 0.004, AB["z1"] - 0.0002), (AB["x1"] - 0.004, AB["y1"] - 0.004,
                      AB["z1"] + 0.012), M["black"], "airbox", r=0.012)]
    B["airbox"] += _hose("Intake duct", [(AB["x0"] + 0.004, 1.265, 0.60), (0.295, 1.24, 0.655), (0.265, 1.15, 0.672), (0.232, 1.075, 0.62),
                                         (0.212, 1.03, 0.56)], 0.032, M, part="airbox")
    # the inner fender aprons with their ledges and the strut towers, the firewall and the cowl, the splash shield
    ap = []
    for sgn in (-1, 1):
        xa, xb = sorted((sgn * g.APRON_X, sgn * (g.APRON_X + 0.004)))
        ap.append(rb(f"Inner fender apron {sgn:+d}", (xa, g.FIREWALL_Y, 0.30), (xb, 1.735, g.LEDGE_Z), M["bay_paint"], "apron", r=0.002))
        lx = sorted((sgn * g.APRON_X, sgn * (g.HOOD_X + 0.035)))
        ap.append(rb(f"Fender ledge {sgn:+d}", (lx[0], g.FIREWALL_Y, g.LEDGE_Z - 0.003), (lx[1], 1.735, g.LEDGE_Z), M["bay_paint"], "apron",
                     r=0.0015))
        for k in range(4):
            yb = 1.0 + k * 0.22
            ap.append(cyl(f"Fender bolt {sgn:+d} {k}", 0.0065, (sgn * (g.APRON_X + 0.045), yb, g.LEDGE_Z + 0.0002),
                          (sgn * (g.APRON_X + 0.045), yb, g.LEDGE_Z + 0.006), M["zinc"], "apron", verts=6, bevel=0.2))
        st = g.STRUT
        ap.append(cyl(f"Strut tower {sgn:+d}", st["r"], (sgn * st["x"], st["y"], st["z0"]), (sgn * st["x"], st["y"], st["z1"]), M["bay_paint"],
                      "apron", verts=48, bevel=0.25))
        ap.append(cyl(f"Strut top nut {sgn:+d}", 0.012, (sgn * st["x"], st["y"], st["z1"] + 0.0003), (sgn * st["x"], st["y"], st["z1"] + 0.012),
                      M["zinc"], "apron", verts=6, bevel=0.2))
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.4
            px_, py_ = sgn * st["x"] + 0.06 * math.cos(a), st["y"] + 0.06 * math.sin(a)
            ap.append(cyl(f"Strut mount nut {sgn:+d} {k}", 0.008, (px_, py_, st["z1"] + 0.0003), (px_, py_, st["z1"] + 0.009), M["zinc"],
                          "apron", verts=6, bevel=0.2))
    B["apron"] = ap
    CW = g.COWL
    fw = [rb("Firewall", (-g.APRON_X, g.FIREWALL_Y - 0.004, 0.30), (g.APRON_X, g.FIREWALL_Y, CW["z0"]), M["bay_paint"], "firewall", r=0.002),
          rb("Cowl cover", (-g.HOOD_X, CW["y0"], CW["z0"]), (g.HOOD_X, CW["y1"], CW["z0"] + 0.018), M["black"], "firewall", r=0.006)]
    for k in range(14):
        x = -0.62 + k * 0.093
        fw.append(rb(f"Cowl louvre {k}", (x, CW["y0"] + 0.012, CW["z0"] + 0.0175), (x + 0.05, CW["y1"] - 0.012, CW["z0"] + 0.021), M["black"],
                     "firewall", r=0.0015))
    B["firewall"] = fw
    B["splash"] = [rb("Splash shield", (-g.APRON_X, g.FIREWALL_Y, g.SPLASH_Z - 0.004), (g.APRON_X, 1.80, g.SPLASH_Z), M["black"], "splash",
                      r=0.002)]
    return B


def prop_rod(M, H) -> list:
    """The hood's prop rod: from its pivot on the support's bar, up into a hole in the open hood's inner panel (placed by the renderer
    when the hood moves; built here for the open hood)."""
    o = FS.empty_mesh("Hood prop rod", M["zinc"], "prop")
    return [o]


def place_prop(o, H, angle) -> None:
    piv = np.array((0.50, g.SUPPORT["y0"] + 0.01, g.SUPPORT["z1"] + 0.004))
    hinge = np.array(g.HOOD_HINGE)
    local = np.array((0.50, 1.70, g.hood_skin_z(1.70) - 0.032)) - hinge
    ca, sa = math.cos(angle), math.sin(angle)
    tip = hinge + np.array((local[0], local[1] * ca - local[2] * sa, local[1] * sa + local[2] * ca))
    mid = 0.5 * (piv + tip) + np.array((0.0, 0.0, 0.0))
    pts = [piv, piv + (tip - piv) * 0.02 + np.array((0, 0, 0.01)), mid, tip - (tip - piv) * 0.02, tip]
    FS.set_tube(o, pts, 0.0042, sides=12)


# ---------------------------------------------------------------- the geyser, the pour and the air (rebuilt by the renderer)

def geyser(M) -> dict:
    G = {"drops": FS.empty_mesh("Coolant droplets", M["spray"], "fluid"),
         "jet": FS.empty_mesh("Coolant jet", M["froth"], "fluid"),
         "pour": FS.empty_mesh("Antifreeze stream", M["coolant"], "fluid"),
         "streaks": FS.empty_mesh("Air streaks", M["streak"], "fluid"),
         "puffs": []}
    for k in range(N_PUFFS):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        me = bpy.data.meshes.new(f"Steam puff {k}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M["steam"])
        o = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(o)
        o["part"] = "fluid"
        o.hide_render = True
        G["puffs"].append(o)
    return G


def jug(M) -> list:
    """A plain one-gallon antifreeze jug (no brand): a rounded body, a shoulder with the spout at the front, and the carry handle
    moulded across the back of the top (a loop the fingers go through); built upright at the origin, the renderer tips it."""
    body = rb("Jug body", (-0.075, -0.055, 0.0), (0.075, 0.055, 0.25), M["jug"], "jug", r=0.025)
    shoulder = rb("Jug shoulder", (-0.066, -0.045, 0.235), (0.012, 0.045, 0.29), M["jug"], "jug", r=0.02)
    neck = cyl("Jug neck", 0.019, (-0.035, 0.0, 0.285), (-0.035, 0.0, 0.322), M["jug"], "jug", bevel=0.3)
    band = rb("Jug label", (-0.0762, -0.0562, 0.06), (0.0762, 0.0562, 0.17), M["jug_band"], "jug", r=0.024)
    handle = VS.tube("Jug handle", [(0.004, 0.0, 0.272), (0.018, 0.0, 0.310), (0.045, 0.0, 0.318), (0.064, 0.0, 0.302),
                                    (0.070, 0.0, 0.246)], 0.012, [M["jug"]], part="jug", sides=14)
    root = VS.empty("Jug")
    adopt([body, shoulder, neck, band, handle], root)
    return [root, body, shoulder, neck, band, handle]


# ---------------------------------------------------------------- the studio: the engine cut through one cylinder

def _half_ring(name, ri, ro, z0, z1, mats, part, n=96, seg_mat=None, cap_mat=0):
    """A half turn (the far half: x >= 0) of a ring's section about the local z axis."""
    prof = [(ri, z0), (ro, z0), (ro, z1), (ri, z1)]
    return VS.lathe(name, prof, mats, seg_mat=seg_mat, n=n, a0=-math.pi / 2, a1=math.pi / 2, cap_mat=cap_mat, part=part)


def _bool_cut(o, bms) -> None:
    """Take bmesh solids (in o's own frame) out of o: exact booleans, baked."""
    cutters = []
    for i, bm in enumerate(bms):
        me = bpy.data.meshes.new(f"{o.name} cut {i}")
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(co)
        co.parent = o.parent
        co.matrix_basis = o.matrix_basis
        cutters.append(co)
        md = o.modifiers.new(f"cut {i}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", co
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = new
    bpy.data.meshes.remove(old)
    for co in cutters:
        bpy.data.objects.remove(co)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(35))


def _cut_x(o, holes) -> None:
    """Round holes along x: holes = [(y, z, r, x0, x1)]."""
    bms = []
    for y, z, r, x0, x1 in holes:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=56, radius1=r, radius2=r, depth=x1 - x0)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0.5 * (x0 + x1), y, z))
        bms.append(bm)
    _bool_cut(o, bms)


def _cut_box(o, lo, hi) -> None:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
    _bool_cut(o, [bm])


def _cut_face(o, mat_index: int = 1) -> None:
    """The faces on the cut plane (x = 0, facing the camera) in the section's material."""
    for p in o.data.polygons:
        if p.center.x < 1e-5 and abs(p.normal.x + 1.0) < 1e-3:
            p.material_index = mat_index


def _xprism(name, outline, x0, x1, mats, part, cut_mat=1):
    """A closed (y, z) outline run along x from x0 (the cut: mats[cut_mat]) to x1."""
    m = len(outline)
    V = [(x0, y, z) for y, z in outline] + [(x1, y, z) for y, z in outline]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]
    FM = [0] * m
    F.append(tuple(range(m))[::-1])
    FM.append(cut_mat)
    F.append(tuple(m + j for j in range(m)))
    FM.append(0)
    return VS.mesh_obj(name, V, F, mats, FM, part=part, sharp=35.0)


def _circle(cy, cz, r, n=48, a0=0.0, a1=2 * math.pi, endpoint=False):
    return [(cy + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(a0, a1, n, endpoint=endpoint)]


def _hull(pts):
    """Convex hull (monotone chain), counter-clockwise."""
    P = sorted(set((round(a, 7), round(b, 7)) for a, b in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(P):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _xcyl(name, y, z, r, x0, x1, mats, part, n=40):
    return _xprism(name, _circle(y, z, r, n), x0, x1, mats, part)


def engine_section(M) -> dict:
    """One cylinder of an engine cut down its axis (the far half, x >= 0): the iron block with its water jacket, the crankcase
    and the oil pan under it, the aluminium head with its own jacket, the chamber, two valves in their ports and guides, two
    camshafts in towers over them, the plug, the head bolts; and the moving parts: piston, pin, rod, crank, valves, cams, springs."""
    X = {}
    W, D, E = g.BLOCK_W, g.BLOCK_D, g.ENG
    zc, zr, vy = E["crank_zc"], E["zr"], E["valve_y"]
    top = []                                                       # the objects parented straight to the section's root
    # the block: the jacket ring, the bore, the crankcase across it (round the crank; open below into the pan) and the main
    # bearing's blind bore in its back wall
    blk = R.rbox("Section block", (0.0, -W, 0.0), (D, W, g.DECK_Z), M["block"], r=0.0)
    blk.data.materials.append(M["cut_iron"])
    VS.cut_holes(blk, [(0.0, 0.0, g.JACKET_RO, g.JACKET_Z[0], g.JACKET_Z[1]), (0.0, 0.0, g.BORE_R, g.BORE_Z0, g.DECK_Z + 0.01),
                       (0.0, 0.0, 0.030, -0.01, zc)])
    _cut_x(blk, [(0.0, zc, E["cavity_r"], -0.01, D - 0.012), (0.0, zc, E["journal_r"] + 0.0012, D - 0.016, D - 0.004)])
    _cut_face(blk)
    blk["part"] = "sec_block"
    liner = _half_ring("Section liner", g.BORE_R, g.LINER_RO, g.JACKET_Z[0], g.JACKET_Z[1], [M["liner"], M["cut_iron"]], "sec_block",
                       cap_mat=1)
    pan = R.rbox("Section oil pan", (0.0, -W + 0.006, -0.044), (D - 0.004, W - 0.006, -0.0004), M["steel_black"], r=0.0)
    pan.data.materials.append(M["cut_iron"])
    _cut_box(pan, (-0.01, -W + 0.0095, -0.0405), (D - 0.0075, W - 0.0095, 0.01))
    _cut_face(pan)
    pan["part"] = "eng_pan"
    gasket = R.rbox("Section gasket", (0.0, -W, g.DECK_Z + 0.0001), (D, W, g.DECK_Z + g.GASKET - 0.0001), M["gasket"], r=0.0)
    gasket.data.materials.append(M["gasket"])
    VS.cut_holes(gasket, [(0.0, 0.0, g.BORE_R + 0.0015, g.DECK_Z - 0.01, g.DECK_Z + 0.01)])
    gasket["part"] = "sec_block"
    # the head: the chamber, its jacket ring (the core put back), the valves' pockets (the ports' throats) and guides, the plug's hole
    head = R.rbox("Section head", (0.0, -W, g.DECK_Z + g.GASKET), (D, W, g.HEAD_Z1), M["alu"], r=0.0)
    head.data.materials.append(M["cut"])
    HJ = g.HEAD_JACKET
    holes = [(0.0, 0.0, HJ["ro"], HJ["z0"], HJ["z1"]), (0.0, 0.0, g.CHAMBER["r"], g.DECK_Z, zr)]
    guides = [(0.0, y, E["guide_r"], zr, g.HEAD_Z1 + 0.01) for y in (-vy, vy)] + [(E["plug_x"], 0.0, E["plug_hole"], zr - 0.001,
                                                                                    g.HEAD_Z1 + 0.01)]
    holes += [(0.0, y, E["pocket_r"], zr - 0.0005, zr + E["pocket_h"]) for y in (-vy, vy)] + guides
    VS.cut_holes(head, holes)
    _cut_face(head)
    head["part"] = "sec_head"
    core = _half_ring("Section head core", 0.0, HJ["ri"], HJ["z0"], HJ["z1"], [M["alu"], M["cut"]], "sec_head", cap_mat=1)
    VS.cut_holes(core, [(x, y, r, HJ["z0"] - 0.01, HJ["z1"] + 0.01) for x, y, r, _, _ in guides])
    _cut_face(core)
    top += [blk, liner, pan, gasket, head, core]
    # the piston (a half: crown, ring lands, a hollow skirt round the pin) with its pin; the flame in the chamber
    pz0, pz1 = g.PISTON_Z
    pr = g.BORE_R - 0.0005
    prof = [(0.0, pz1 - 0.016), (pr - 0.004, pz1 - 0.016), (pr - 0.004, pz0), (pr, pz0), (pr, pz1 - 0.022), (pr - 0.0012, pz1 - 0.021),
            (pr - 0.0012, pz1 - 0.017), (pr, pz1 - 0.016), (pr, pz1 - 0.012), (pr - 0.0012, pz1 - 0.011), (pr - 0.0012, pz1 - 0.007),
            (pr, pz1 - 0.006), (pr, pz1), (0.0, pz1)]
    piston = VS.lathe("Section piston", prof, [M["piston"], M["cut"]], n=96, a0=-math.pi / 2, a1=math.pi / 2, cap_mat=1, part="sec_piston")
    pin = _xcyl("Section piston pin", 0.0, E["pin_z_tdc"], E["pin_r"], 0.0, 0.034, [M["steel"], M["cut"]], "eng_pin")
    pin.parent = piston
    z0 = g.DECK_Z + g.GASKET + 0.0003
    flame = VS.lathe("Section flame", [(0.0, z0 - 0.002), (g.CHAMBER["r"] - 0.0015, z0 - 0.002), (g.CHAMBER["r"] - 0.0015, z0 + 0.010),
                                       (0.0, z0 + 0.0135)], [M["flame"]], n=64, a0=-math.pi / 2, a1=math.pi / 2, part="fluid")
    top += [piston, flame]
    # the rod (its origin at the pin; the big end l below), turned about x each frame
    l = E["rod_l"]
    out = _circle(0.0, 0.0, E["small_r"], 28, math.radians(-50), math.radians(230), True) + \
        _circle(0.0, -l, E["big_r"], 30, math.radians(130), math.radians(410), True)
    rod = _xprism("Section connecting rod", out, 0.0, E["rod_t"], [M["steel"], M["cut"]], "eng_rod")
    _cut_x(rod, [(0.0, 0.0, E["small_bore"], -0.01, 0.02), (0.0, -l, E["big_bore"], -0.01, 0.02)])
    _cut_face(rod)
    top.append(rod)
    # the crank (its origin on its axis): the pin, one web with the counterweight, the main journal into the back wall's bearing
    crank = VS.empty("Section crank")
    cr = E["crank_r"]
    cpin = _xcyl("Section crank pin", 0.0, cr, E["crank_pin_r"], 0.0, E["web_x"][0], [M["steel"], M["cut"]], "eng_crank")
    web = _xprism("Section crank web", _hull(_circle(0.0, -0.004, E["web_r"], 64) + _circle(0.0, cr, 0.0155, 32)), E["web_x"][0],
                  E["web_x"][1], [M["steel"], M["steel"]], "eng_crank")
    journal = _xcyl("Section crank journal", 0.0, 0.0, E["journal_r"], E["web_x"][1], D - 0.006, [M["steel"], M["steel"]], "eng_crank")
    for o in (cpin, web, journal):
        o.parent = crank
    top.append(crank)
    # the valves (and their retainers) on their seats; the springs; the camshafts in two towers; the plug; the head bolts
    valves, springs, cams = [], [], []
    vprof = [(0.0004, 0.0), (E["head_r"], 0.0), (E["head_r"], 0.0012), (0.0125, 0.0024), (0.0062, 0.0045), (0.0042, 0.0072),
             (E["stem_r"], 0.0105), (E["stem_r"], E["ret_z"][0]), (0.0095, E["ret_z"][0]), (0.0095, E["ret_z"][1] - 0.0008),
             (0.0087, E["ret_z"][1]), (0.0004, E["ret_z"][1])]
    nose = [(cam_r * math.sin(a), -cam_r * math.cos(a)) for a in np.linspace(0.0, 2 * math.pi, 180, endpoint=False)
            for cam_r in [g.cam_radius(a)]]
    for k, y in enumerate((-vy, vy)):
        v = VS.lathe(f"Section valve {k}", vprof, [M["steel"], M["cut"]], n=64, a0=-math.pi / 2, a1=math.pi / 2, cap_mat=1,
                     part="eng_valve", centre=(0.0, y))
        valves.append(v)
        springs.append(FS.empty_mesh(f"Section valve spring {k}", M["spring"], "eng_vspring"))
        lobe = _xprism(f"Section cam lobe {k}", nose, 0.0, E["cam_half_w"], [M["cam"], M["cut"]], "eng_cam")
        shaft = _xcyl(f"Section camshaft {k}", 0.0, 0.0, 0.0085, E["cam_half_w"], E["cam_x1"], [M["cam"], M["cam"]], "eng_cam")
        shaft.parent = lobe
        cams.append(lobe)
    top += valves + springs + cams
    tx0, tx1 = E["tower_x"]
    tower = R.rbox("Section cam tower", (tx0, -0.036, g.HEAD_Z1 + 0.0003), (tx1, 0.036, E["cam_z"] + 0.0175), M["alu"], r=0.0015)
    _cut_x(tower, [(y, E["cam_z"], E["tower_bore"], tx0 - 0.01, tx1 + 0.01) for y in (-vy, vy)])
    tower["part"] = "eng_tower"
    top.append(tower)
    pc = (E["plug_x"], 0.0)
    zt = g.HEAD_Z1
    plug = [VS.lathe("Section plug body", [(0.0004, zr + 0.0008), (0.0040, zr + 0.0008), (0.0040, zr + 0.0030), (0.0055, zr + 0.0036),
                                           (0.0055, zt - 0.0002), (0.0004, zt - 0.0002)], [M["zinc"]], n=32, centre=pc, part="eng_plug"),
            VS.lathe("Section plug hex", [(0.0004, zt + 0.0003), (0.0085, zt + 0.0003), (0.0085, zt + 0.0093), (0.0004, zt + 0.0093)],
                     [M["zinc"]], n=6, centre=pc, part="eng_plug", sharp=20.0),
            VS.lathe("Section plug insulator", [(0.0004, zt + 0.0093), (0.0050, zt + 0.0093), (0.0050, zt + 0.0300), (0.0046, zt + 0.0330),
                                                (0.0046, zt + 0.0470), (0.0030, zt + 0.0485), (0.0004, zt + 0.0485)], [M["ceramic"]],
                     n=40, centre=pc, part="eng_plug"),
            VS.lathe("Section plug terminal", [(0.0004, zt + 0.0485), (0.0026, zt + 0.0485), (0.0026, zt + 0.0525), (0.0034, zt + 0.0530),
                                               (0.0034, zt + 0.0555), (0.0004, zt + 0.0555)], [M["zinc"]], n=24, centre=pc, part="eng_plug")]
    bolts = []
    for bx in (0.030, 0.082):
        for by in (-0.088, 0.088):
            bolts.append(VS.lathe("Section head bolt washer", [(0.0004, zt + 0.0003), (0.0105, zt + 0.0003), (0.0105, zt + 0.0013),
                                                               (0.0004, zt + 0.0013)], [M["zinc"]], n=32, centre=(bx, by), part="eng_bolt"))
            bolts.append(VS.lathe("Section head bolt", [(0.0004, zt + 0.0013), (0.0080, zt + 0.0013), (0.0080, zt + 0.0083),
                                                        (0.0004, zt + 0.0083)], [M["steel_black"]], n=6, centre=(bx, by), part="eng_bolt",
                                  sharp=20.0))
    top += plug + bolts
    # the coolant in the jackets (half rings, just inside the walls), the ice, the bubbles, the crack, the hot bore's glow
    fill = _half_ring("Section coolant", g.LINER_RO + 0.0002, g.JACKET_RO - 0.0002, g.JACKET_Z[0] + 0.0002, g.JACKET_Z[1] - 0.0002,
                      [M["fill"]], "fluid")
    fill_h = _half_ring("Section coolant (head)", HJ["ri"] + 0.0002, HJ["ro"] - 0.0002, HJ["z0"] + 0.0002, HJ["z1"] - 0.0002,
                        [M["fill_head"]], "fluid")
    ice = FS.empty_mesh("Section ice", M["ice"], "fluid")
    bubbles = FS.empty_mesh("Section bubbles", M["bubble"], "fluid")
    crack = FS.empty_mesh("Section crack", M["crack"], "fluid")
    glow = _half_ring("Section hot bore", g.BORE_R - 0.0003, g.BORE_R - 0.0001, g.JACKET_Z[0] + 0.01, g.DECK_Z, [M["heat"]], "fluid", n=64)
    top += [fill, fill_h, ice, bubbles, crack, glow]
    root = VS.empty("Engine section")
    root.location = STUDIO
    bpy.context.view_layer.update()
    for o in top:
        o.parent = root
    crank.location = (0.0, 0.0, zc)
    meshes = [o for o in top if o.type == "MESH"] + [pin, cpin, web, journal] + [c.children[0] for c in cams]
    X.update(root=root, block=blk, liner=liner, gasket=gasket, head=head, core=core, piston=piston, pin=pin, flame=flame, fill=fill,
             fill_h=fill_h, ice=ice, bubbles=bubbles, crack=crack, glow=glow, pan=pan, rod=rod, crank=crank, valves=valves,
             springs=springs, cams=cams, tower=tower, plug=plug, bolts=bolts, objs=meshes,
             solid=[blk, liner, pan, gasket, head, core, piston, pin, rod, cpin, web, journal, tower] + valves + cams + plug)
    return X


# ---------------------------------------------------------------- the studio: the cap and its neck cut in half

def cap_section(M) -> dict:
    half = dict(a0=-math.pi / 2, a1=math.pi / 2)
    neck = VS.lathe("Section neck", g.NECK_PROFILE, [M["nylon"], M["cut"]], n=96, cap_mat=1, part="sec_neck", **half)
    seat = VS.lathe("Section seat", g.SEAT_RING, [M["nylon"], M["cut"]], n=96, cap_mat=1, part="sec_neck", **half)
    tank = R.rbox("Section tank top", (0.0, -0.045, -0.046), (0.03, 0.045, -0.040), M["sec_tank"], r=0.0)
    tank["part"] = "sec_neck"
    VS.cut_holes(tank, [(0.0, 0.0, g.NECK_RI, -0.05, -0.03)])
    shell = VS.lathe("Section cap shell", g.CAP_SHELL, [M["zinc"], M["cut"]], n=96, cap_mat=1, part="sec_cap", **half)
    valve = VS.lathe("Section valve", g.VALVE, [M["zinc"], M["cut"]], n=96, cap_mat=1, part="sec_valve", **half)
    vac = VS.lathe("Section vacuum valve", g.VACUUM, [M["zinc"], M["cut"]], n=64, cap_mat=1, part="sec_valve", **half)
    seal = VS.lathe("Section seal", g.SEAL, [M["rubber"], M["rubber"]], n=96, cap_mat=1, part="sec_seal", **half)
    spring = FS.empty_mesh("Section spring", M["zinc"], "sec_spring")
    coolant = FS.empty_mesh("Section neck coolant", M["fill"], "fluid")
    arrows = FS.empty_mesh("Section pressure arrows", M["arrow"], "fluid")
    objs = [neck, seat, tank, shell, valve, vac, seal, spring, coolant, arrows]
    root = VS.empty("Cap section")
    root.location = CAPCUT
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = root
    cap_grp = VS.empty("Cap section cap", parent=root)       # the cap's shell, spring and valve lift together when it pops
    for o in (shell, valve, vac, seal, spring):
        o.parent = cap_grp
    return {"root": root, "cap": cap_grp, "neck": neck, "seat": seat, "tank": tank, "shell": shell, "valve": valve, "vac": vac,
            "seal": seal, "spring": spring, "coolant": coolant, "arrows": arrows, "objs": objs}


def spring_pts(z0: float, z1: float, r: float, coils: float, n_per: int = 28) -> list:
    """A helix (the far half only is seen in the section, but the whole coil is built) from z0 to z1."""
    n = max(8, int(coils * n_per))
    return [(r * math.cos(2 * math.pi * coils * k / n), r * math.sin(2 * math.pi * coils * k / n), z0 + (z1 - z0) * k / n) for k in range(n + 1)]


# ---------------------------------------------------------------- lights, world, everything

def lamps() -> dict:
    L = {}

    def area(name, loc, target, size, colour=(1.0, 0.97, 0.93), size_y=None):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.color, d.energy = size, colour, 0.0
        d.shape = "RECTANGLE"
        d.size_y = size_y if size_y else size * 0.6
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = o
        return o
    s = STUDIO + Vector((0.0, 0.0, 0.18))
    area("sec_key", s + Vector((-0.25, -0.75, 0.55)), s, 0.5)               # from the side and above: the cut face shades across
    area("sec_rim", s + Vector((0.30, 0.65, 0.62)), s, 0.45, (0.85, 0.9, 1.0))     # behind, above: edges and the valvetrain
    area("sec_fill", s + Vector((-0.7, 0.4, -0.1)), s, 0.8)
    q = CAPCUT
    area("cap_key", q + Vector((-0.25, -0.22, 0.2)), q, 0.25)
    area("cap_rim", q + Vector((0.2, 0.2, 0.18)), q, 0.2, (0.85, 0.9, 1.0))
    area("cap_fill", q + Vector((-0.25, 0.25, -0.08)), q, 0.3)
    area("bay_fill", Vector((-0.9, 2.6, 1.9)), Vector((0.1, 1.4, 0.6)), 1.2)       # a bounce card for the bay's shadows
    return L


def world(sc) -> dict:
    rot = R.world(sc, SUN_FROM, 1.0)
    nt = sc.world.node_tree
    env = next(n for n in nt.nodes if n.type == "TEX_ENVIRONMENT")
    _lon, lat = fd._hdri_sun(env.image)
    h = Vector((SUN_FROM.x, SUN_FROM.y, 0.0)).normalized()
    sun_dir = Vector((h.x * math.cos(lat), h.y * math.cos(lat), math.sin(lat)))
    # the winter HDRI: its own environment node, turned so its low sun stands where the bay's sun does; a mix picks one per shot
    wenv = nt.nodes.new("ShaderNodeTexEnvironment")
    wenv.image = bpy.data.images.load(str(R.PH / WINTER_HDRI[0]), check_existing=True)
    wlon, wlat = fd._hdri_sun(wenv.image)
    want = math.atan2(SUN_FROM.y, -SUN_FROM.x)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, wlon - want)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wenv.inputs["Vector"])
    bg = nt.nodes["Background"]
    summer = bg.inputs["Color"].links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.0
    nt.links.new(summer, mix.inputs["A"])
    nt.links.new(wenv.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    wsun = Vector((h.x * math.cos(wlat), h.y * math.cos(wlat), math.sin(wlat)))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.name = "Sun"
    fd._aim_sun(sun, sun_dir, 3.2)
    sun.data.color = (1.0, 0.9, 0.78)
    return {"bg": bg, "sun": sun, "sun_dir": sun_dir, "winter_sun_dir": wsun, "mix": mix, "rot": rot}


LAMPS = {"bay": {"bay_fill": 80.0},
         "winter": {"bay_fill": 30.0},
         "studio": {"sec_key": 16.0, "sec_rim": 30.0, "sec_fill": 2.5, "cap_key": 6.0, "cap_rim": 5.0, "cap_fill": 1.6}}


def set_mode(ctx, mode: str) -> None:
    """A shot's set: "bay" (the summer driveway: the HDRI and the sun), "winter" (the snowy field, its low sun, snow on the car) or
    "studio" (the cutaways: the world turned almost off and the sun out, lit by the area lamps over a dark card)."""
    W, L, Gd = ctx["W"], ctx["L"], ctx["Gd"]
    winter, studio = mode == "winter", mode == "studio"
    W["mix"].inputs["Factor"].default_value = 1.0 if winter else 0.0
    W["bg"].inputs["Strength"].default_value = 0.035 if studio else 1.0
    fd._aim_sun(W["sun"], W["winter_sun_dir"] if winter else W["sun_dir"], 0.0 if studio else (2.4 if winter else 3.2))
    W["sun"].data.color = (1.0, 0.8, 0.62) if winter else (1.0, 0.9, 0.78)
    for nm, lo in L.items():
        lo.data.energy = LAMPS[mode].get(nm, 0.0)
    Gd["drive"].hide_render = mode != "bay"
    Gd["snow"].hide_render = not winter
    for amt in ctx["C"]["snow"]:
        amt.outputs[0].default_value = 1.0 if winter else 0.0
    ctx["card"].hide_render = not studio


def grounds(M) -> dict:
    me = bpy.data.meshes.new("Driveway")
    me.from_pydata([(-12, -12, 0), (12, -12, 0), (12, 14, 0), (-12, 14, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["concrete"])
    drive = bpy.data.objects.new("Driveway", me)
    bpy.context.collection.objects.link(drive)
    drive["part"] = "ground"
    me = bpy.data.meshes.new("Snow ground")
    me.from_pydata([(-14, -14, 0.0005), (14, -14, 0.0005), (14, 16, 0.0005), (-14, 16, 0.0005)], [], [(0, 1, 2, 3)])
    me.materials.append(M["snow"])
    snow = bpy.data.objects.new("Snow ground", me)
    bpy.context.collection.objects.link(snow)
    snow["part"] = "snow"
    return {"drive": drive, "snow": snow}


def build(source, samples: int) -> dict:
    fetch()
    C = car_load(source)                                                   # opens the car's .blend as the scene: first
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.volume_bounces = 3                       # light bounces round inside the steam: it turns white
    sc.cycles.volume_step_rate = 2.0
    sc.cycles.volume_max_steps = 256
    sc.cycles.blur_glossy = 0.5
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0
    sc.render.use_persistent_data = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    M = materials()
    H = hood(C, M)
    B = bay(M)
    B["prop"] = prop_rod(M, H)
    Gy = geyser(M)
    J = jug(M)
    X = engine_section(M)
    K = cap_section(M)
    me = bpy.data.meshes.new("Section backdrop card")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["backdrop"])
    card = bpy.data.objects.new("Section backdrop card", me)
    bpy.context.collection.objects.link(card)
    card["part"] = "graphic"
    Gd = grounds(M)
    L = lamps()
    Wd = world(sc)
    fd.grade(sc, bloom=(1.0, 0.1, 0.45), dispersion=0.002)
    return {"sc": sc, "cam": cam, "M": M, "C": C, "H": H, "B": B, "Gy": Gy, "J": J, "X": X, "K": K, "card": card, "Gd": Gd, "L": L, "W": Wd}
