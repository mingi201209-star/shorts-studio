"""EP.69 geometry (pure numbers, no Blender): the brake pad's wear and its squealer tab, on EP.59's front corner (vane_geom: the vented
disc, the floating caliper, the bracket, the two pads on their backing plates).

What EP.69 adds to EP.59's numbers:
- the pads wear: the friction block's thickness t runs from vane_geom.PAD_T (10.5 mm, new) down to 0 (gone). The block's disc face
  stays GAP from the disc; its back stays glued to the backing plate, so the plate (and the piston behind the inboard one, the caliper's
  body behind the outboard one: a floating caliper) moves toward the disc by the wear, PAD_T - t;
- the squealer tab: a strip of spring steel on the inboard backing plate's front face, at the pad's leading end (between the friction
  block's end and the plate's end), its outer end bent up toward the disc as a finger TAB_H high (2.5 mm: Firestone's "about 2 mm",
  Haynes's "3mm or 1/8 inch"). It touches the disc only when the block is worn to TAB_H; past that the finger is ground off with
  the block (its height follows t), so nothing ever passes through the disc;
- a new pad on the bench is half an inch of friction material (BENCH_NEW_T, Haynes: "A new brake pad will be around 12mm thick or
  1/2 inch").

Disc frame as vane_geom: z along the axle, + outboard, z = 0 on the inboard friction face; the caliper at phi = PHI_C (the car's rear).
Every gap between two separate parts is a number here (tests/test_ep69_squeal.py); the renderer's BVH check confirms it every frame."""
from __future__ import annotations

import math

from benchmarks.brake_vanes import vane_geom as G

D = G.FRONT
PAD_T = G.PAD_T                 # the corner's new friction block (10.5 mm)
BENCH_NEW_T = 0.0127            # the bench's new pad: half an inch of friction material
TAB_AT = 0.0025                 # the block's thickness when the tab first touches (about a tenth of an inch)
TAB_H = TAB_AT                  # the finger's height over the backing plate's front face
TAB_T = 0.0007                  # spring steel
TAB_A = G.PHI_C - 0.281         # the tab's centre angle: the leading end (the disc turns +phi: this end meets it first)
TAB_HALF = 0.0145               # half its width in angle (about 3.7 mm each side at its finger)
TAB_R0, TAB_R1 = 0.1150, 0.1445  # the strip along the plate's face, from inside the pad's middle out to the finger at its outer end
PROUD = 0.00002                 # the strip sits 20 um proud of the plate (one part with it: the pad)


def wear_of(t: float) -> float:
    return PAD_T - max(0.0, min(PAD_T, t))


def tab_height(t: float) -> float:
    """The finger's height: TAB_H while the block is thicker, ground off with the block below that."""
    return min(TAB_H, max(0.0, t))


def gap_of(squeeze: float) -> float:
    """The friction block's face to the disc (vane_geom.caliper_state's gap: brake off GAP_REL, on GAP_APP, never touching)."""
    return G.GAP_REL + (G.GAP_APP - G.GAP_REL) * max(0.0, min(1.0, squeeze))


def state(t: float, squeeze: float) -> dict:
    """The corner's moving parts for a block thickness t and a squeeze in [0, 1]: offsets along z from the brake-off, new-pad position
    (as vane_geom.caliper_state, plus the wear), the block's scale about its back, the tab's height, and the gaps that matter."""
    g = gap_of(squeeze)
    d = (G.GAP_REL - g) + wear_of(t)
    tt = max(0.0, min(PAD_T, t))
    h = tab_height(tt)
    return {"gap": g, "pad_in": d, "piston": d, "body": -d, "pad_out": -d, "block": tt / PAD_T, "t": tt, "tab_h": h,
            "tab_gap": g + tt - h, "plate_gap": g + tt}


def block_back_z(side: str) -> float:
    """The friction block's back (the face glued to the plate), in its pad's own frame (the new pad at rest)."""
    pz = G.pad_z(D, G.GAP_REL)
    return pz["in_fm"][0] if side == "in" else pz["out_fm"][1]


def plate_front_z() -> float:
    """The inboard backing plate's front face (toward the disc), in the inboard pad's frame."""
    return G.pad_z(D, G.GAP_REL)["in_bp"][1]


def tab_profile() -> list[tuple[float, float]]:
    """The tab in the inboard pad's frame (r, z), lathed over TAB_A +- TAB_HALF: the strip on the plate, then the finger at its outer
    end rising TAB_H toward the disc (+z), with a bend radius drawn as a chamfer."""
    z0 = plate_front_z() - PROUD
    z1 = z0 + TAB_T
    zt = plate_front_z() + TAB_H
    r0, r1 = TAB_R0, TAB_R1
    return [(r0, z0), (r1, z0), (r1, zt - 0.0002), (r1 - 0.0002, zt), (r1 - TAB_T, zt), (r1 - TAB_T, z1 + 0.0004),
            (r1 - TAB_T - 0.0004, z1), (r0 + 0.0004, z1), (r0, z1 - 0.0003)]


def tab_tip_disc(t: float, squeeze: float) -> tuple[float, float, float]:
    """The finger's tip in the disc frame (x, y, z) for the corner's state."""
    st = state(t, squeeze)
    z = plate_front_z() + st["pad_in"] + st["tab_h"]
    r = TAB_R1 - TAB_T / 2
    return r * math.cos(TAB_A), r * math.sin(TAB_A), z


def tab_clear_of_block() -> float:
    """The angle between the tab's edge and the friction block's end (rad, > 0: apart)."""
    return (G.PHI_C - G.PAD_A) - (TAB_A + TAB_HALF)


def tab_inside_plate() -> float:
    """The angle between the tab's other edge and the backing plate's end (rad, > 0: the tab sits on the plate)."""
    return (TAB_A - TAB_HALF) - (G.PHI_C - G.BP_A)


# ---------------------------------------------------------------- the wheel (put back on in line 3)

WHEEL = {"tyre_r": 0.318, "tyre_in": 0.205, "barrel_r": 0.193, "barrel_t": 0.006, "z0": -0.035, "z1": 0.150, "face_z0": 0.0501,
         "face_z1": 0.0625, "spoke_z0": 0.064, "spoke_z1": 0.081, "bore": 0.0352, "hole": 0.0074, "pad_r": 0.078}


def caliper_max_z() -> float:
    """The caliper's most outboard point (its fingers, new pads, brake off): the wheel's spokes stay outboard of it."""
    return G.finger_z(D)[1]


def caliper_max_r() -> float:
    """The caliper's outermost radius (its ears and the bridge): the wheel's barrel stays outside it."""
    return max(G.BRIDGE_R1, G.PIN_RC + 0.012)


# the tab section is turned about the axle so the plane through the tab faces the camera upright: the radius through the tab points up
# (world +z), the disc's turn at the tab runs along world +x (the camera looks along it, from the cut-away half)
TABCUT_ROT = -math.pi / 2 - TAB_A
