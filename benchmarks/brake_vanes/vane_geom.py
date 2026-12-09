"""EP.59 geometry (pure numbers, no Blender): a vented front brake disc (two cast-iron friction rings held apart by vanes, the hat that
bolts to the hub), its curved-vane version (a left and a right, mirror images), a solid rear disc, the single-piston floating caliper
(housing, piston, bridge, fingers, slide pins), its bracket, the two pads, the hub with five studs, the knuckle's bearing housing, the
dust shield, and the air's paths through the vanes.

Disc frame: z along the axle, + outboard (toward the wheel), z = 0 on the inboard friction face; x, y in the disc's plane; angles phi
about z (the disc turns +phi when the car drives forward on the LEFT side, seen from outside anticlockwise). Sizes in metres.

Every gap between two separate parts is a number here (tests/test_ep59_brake.py checks them all, analytically); the renderer's BVH
check confirms it every frame. Parts that are one piece (a casting, a bolted assembly that never moves inside itself) may overlap."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Disc:
    name: str
    r_out: float            # outer edge
    r_in: float             # the friction ring's inner edge (the inboard plate's inner edge)
    t_in: float             # inboard plate (the whole ring of a solid disc)
    t_vent: float           # the air gap between the plates (0: a solid disc)
    t_out: float            # outboard plate
    vanes: int
    sweep: float            # how far a vane's tip trails its root, rad (0: straight; > 0 trails a +phi turn; < 0 its mirror image)
    hat_r_out: float
    hat_r_in: float
    hat_top: float          # the mounting face (the wheel's side)
    hat_t: float
    bore: float
    vane_r0: float = 0.0
    vane_w0: float = 0.0
    vane_w1: float = 0.0

    @property
    def thick(self) -> float:
        return self.t_in + self.t_vent + self.t_out

    @property
    def z_vent0(self) -> float:
        return self.t_in

    @property
    def z_vent1(self) -> float:
        return self.t_in + self.t_vent

    @property
    def solid(self) -> bool:
        return self.t_vent == 0.0


FRONT = Disc("front", r_out=0.148, r_in=0.098, t_in=0.0085, t_vent=0.011, t_out=0.0085, vanes=36, sweep=0.0, hat_r_out=0.084,
             hat_r_in=0.0785, hat_top=0.050, hat_t=0.0068, bore=0.0335, vane_r0=0.1005, vane_w0=0.0042, vane_w1=0.0062)
CURVED_L = Disc("curved_l", r_out=0.148, r_in=0.098, t_in=0.0085, t_vent=0.011, t_out=0.0085, vanes=37, sweep=0.38, hat_r_out=0.084,
                hat_r_in=0.0785, hat_top=0.050, hat_t=0.0068, bore=0.0335, vane_r0=0.1005, vane_w0=0.0040, vane_w1=0.0052)
CURVED_R = Disc("curved_r", r_out=0.148, r_in=0.098, t_in=0.0085, t_vent=0.011, t_out=0.0085, vanes=37, sweep=-0.38, hat_r_out=0.084,
                hat_r_in=0.0785, hat_top=0.050, hat_t=0.0068, bore=0.0335, vane_r0=0.1005, vane_w0=0.0040, vane_w1=0.0052)
SOLID = Disc("solid", r_out=0.139, r_in=0.090, t_in=0.010, t_vent=0.0, t_out=0.0, vanes=0, sweep=0.0, hat_r_out=0.080, hat_r_in=0.0745,
             hat_top=0.042, hat_t=0.0065, bore=0.0335)

PCD = 0.05715                   # 5 x 114.3 mm
STUDS = 5
BOLT_HOLE = 0.0075
STUD_R = 0.0060
EMBED = 0.0002                  # a vane runs this far into each plate (one casting: no seam to see)
CHAMFER = 0.0006


# ---------------------------------------------------------------- the disc's sections (r, z polygons, lathed about z)

def inboard_plate(d: Disc) -> list[tuple[float, float]]:
    c = CHAMFER
    t = d.t_in
    return [(d.r_in + c, 0.0), (d.r_out - c, 0.0), (d.r_out, c), (d.r_out, t - (c if d.solid else 0.0004)),
            (d.r_out - (c if d.solid else 0.0004), t), (d.r_in + c, t), (d.r_in, t - c), (d.r_in, c)]


def outboard_casting(d: Disc) -> list[tuple[float, float]]:
    """The outboard plate and the hat, one casting: the vent's ceiling, the outer edge, the friction face, the heat-dam groove at the
    hat's foot, the hat wall, the mounting face round the centre bore, the hat's inside, back down to the vent's ceiling."""
    c = CHAMFER
    T = d.thick
    z1 = d.z_vent1 if not d.solid else d.t_in
    g0, g1 = d.hat_r_out + 0.0008, d.hat_r_out + 0.0042       # the groove (stops heat creeping into the hub)
    pts = []
    if not d.solid:
        pts += [(d.r_out, z1 + 0.0004), (d.r_out, T - c), (d.r_out - c, T)]
    pts += [(g1, T), (g1 - 0.0004, T - 0.0012), (g0 + 0.0004, T - 0.0012), (g0, T),
            (d.hat_r_out, T + 0.0025), (d.hat_r_out, d.hat_top - 0.002), (d.hat_r_out - 0.002, d.hat_top),
            (d.bore + 0.0012, d.hat_top), (d.bore, d.hat_top - 0.0012), (d.bore, d.hat_top - d.hat_t),
            (d.hat_r_in + 0.003, d.hat_top - d.hat_t), (d.hat_r_in, d.hat_top - d.hat_t - 0.003)]
    if d.solid:
        pts += [(d.hat_r_in, z1)]                                 # a solid disc: the hat stands on the ring's outboard face
    else:
        pts += [(d.hat_r_in, z1), (d.r_out - 0.0004, z1)]
    return pts


def solid_ring(d: Disc) -> list[tuple[float, float]]:
    """A solid disc's ring (inboard face, edge, outboard face) from the hat wall out."""
    c = CHAMFER
    return [(d.hat_r_in, 0.0), (d.r_out - c, 0.0), (d.r_out, c), (d.r_out, d.t_in - c), (d.r_out - c, d.t_in), (d.hat_r_in, d.t_in)]


def vane_angle(d: Disc, i: int) -> float:
    return 2 * math.pi * i / max(1, d.vanes)


def vane_centre(d: Disc, i: int, r):
    """A vane's centre line: phi at radius r (a spiral for a curved vane, its tip trailing by d.sweep)."""
    s = (np.asarray(r, float) - d.vane_r0) / (d.r_out - d.vane_r0)
    return vane_angle(d, i) - d.sweep * s


def vane_outline(d: Disc, i: int, n: int = 14) -> np.ndarray:
    """The vane seen from above (x, y), counter-clockwise: a rounded nose at vane_r0, widening to vane_w1, cut flush with the edge."""
    rs = np.linspace(d.vane_r0, d.r_out, n)
    phi = vane_centre(d, i, rs)
    c = np.stack([rs * np.cos(phi), rs * np.sin(phi)], 1)
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.stack([-t[:, 1], t[:, 0]], 1)
    w = np.linspace(d.vane_w0, d.vane_w1, n)[:, None] / 2
    left, right = c + w * nrm, c - w * nrm
    for side in (left, right):                                   # the tip flush with the outer edge
        side[-1] *= d.r_out / np.linalg.norm(side[-1])
    nose = []
    for k in range(1, 8):                                         # a half-round nose
        a = math.pi * k / 8
        v = -t[0] * math.sin(a) + nrm[0] * math.cos(a)
        nose.append(c[0] + (d.vane_w0 / 2) * v)
    return np.concatenate([right, left[::-1], np.array(nose)], 0)


def vane_z(d: Disc) -> tuple[float, float]:
    return d.z_vent0 - EMBED, d.z_vent1 + EMBED


def channel_mid(d: Disc, i: int, r):
    """The middle of the air channel between vanes i and i+1."""
    return vane_centre(d, i, r) + math.pi / d.vanes


def channel_half_width(d: Disc, r: float) -> float:
    """Half the free width between two vanes at radius r (across the channel, metres)."""
    w = d.vane_w0 + (d.vane_w1 - d.vane_w0) * (r - d.vane_r0) / (d.r_out - d.vane_r0)
    s = (r - d.vane_r0) / (d.r_out - d.vane_r0)
    slope = r * d.sweep / (d.r_out - d.vane_r0)                  # r dphi/dr: the vane's lean
    across = r * (2 * math.pi / d.vanes) / math.sqrt(1.0 + slope * slope)
    return 0.5 * (across - w) if s >= 0 else 0.5 * across


# ---------------------------------------------------------------- the air's path through a channel

AIR_IN_R = 0.088                # cool air comes up from the inboard side between the hub and the plate's inner edge
AIR_Z0 = -0.045
AIR_OUT = 0.042                 # how far past the edge the hot air is drawn


def air_path(d: Disc, i: int, n: int = 60) -> np.ndarray:
    """Points (x, y, z) in the disc frame along channel i, from the inboard side (near the hub) up into the throat under the outboard
    plate, out along the middle of the channel, and AIR_OUT past the edge (leaving along the channel's own direction). The last
    column is the path parameter s in [0, 1] (0 cool, entering; 1 hot, leaving)."""
    zm = 0.5 * (d.z_vent0 + d.z_vent1)
    a_in = channel_mid(d, i, d.vane_r0)
    # the inlet: straight up (z) at AIR_IN_R, then a quarter turn out into the channel's mouth
    k = 14
    up = [(AIR_IN_R, a_in, AIR_Z0 + (zm - 0.006 - AIR_Z0) * j / k) for j in range(k)]
    turn = []
    for j in range(k):
        u = j / k
        r = AIR_IN_R + (d.vane_r0 - AIR_IN_R) * math.sin(u * math.pi / 2)
        z = zm - 0.006 * math.cos(u * math.pi / 2)
        turn.append((r, a_in, z))
    rs = np.linspace(d.vane_r0, d.r_out, n)
    chan = [(float(r), float(channel_mid(d, i, r)), zm) for r in rs]
    # past the edge: along the channel's last direction
    p1 = np.array([d.r_out * math.cos(chan[-1][1]), d.r_out * math.sin(chan[-1][1])])
    p0 = np.array([rs[-2] * math.cos(chan[-2][1]), rs[-2] * math.sin(chan[-2][1])])
    tdir = (p1 - p0) / np.linalg.norm(p1 - p0)
    out = []
    for j in range(1, 16):
        q = p1 + tdir * AIR_OUT * j / 15
        out.append((float(np.hypot(*q)), float(math.atan2(q[1], q[0])), zm))
    pts = up + turn + chan + out
    xyz = np.array([(r * math.cos(a), r * math.sin(a), z) for r, a, z in pts])
    seg = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    return np.concatenate([xyz, (s / s[-1])[:, None]], 1)


# ---------------------------------------------------------------- caliper, pads, bracket (the caliper at phi = PHI_C)

PHI_C = math.pi                 # the caliper at the back of the disc (the car's rear)
PAD_A = 0.26                    # the friction block's half angle
PAD_R0, PAD_R1 = 0.1015, 0.1455
PAD_T = 0.0105                  # friction material
PAD_SLOT = 0.008                # half the centre groove's angle (rad x r: ~1 mm)
BP_A, BP_R0, BP_R1, BP_T = 0.30, 0.0995, 0.1480, 0.0055
GAP_REL = 0.0018                # pad to disc, brake off (drawn wider than real so the squeeze reads in a close-up)
GAP_APP = 0.00006               # pad to disc, brake on: never touching (no two parts in the same place)
PUSH_GAP = 0.00006              # piston to pad, fingers to pad
PISTON_R = 0.027
PISTON_RC = 0.1235              # the piston's axis: this far from the disc's axis
PISTON_L = 0.036
BORE_CLEAR = 0.0004
HOUSING_R = 0.0375
HOUSING_BACK = -0.066
BRIDGE_A = 0.22
BRIDGE_R0, BRIDGE_R1 = 0.1525, 0.1765
FINGER_A0, FINGER_A1 = 0.04, 0.20
FINGER_R0 = 0.1125
FINGER_T = 0.011
PIN_A = 0.345                   # the slide pins (and the bracket's arms) this far either side of the caliper
PIN_R, PIN_RC = 0.0055, 0.172
PIN_CLEAR = 0.0003
ARM_A0, ARM_A1 = 0.322, 0.368
ARM_R0, ARM_R1 = 0.1525, 0.1700
EAR_Z = (HOUSING_BACK + 0.014, HOUSING_BACK + 0.026)
BORE_Z0 = HOUSING_BACK + 0.030  # the bracket's pin bores start here (outboard of the caliper's ears)


def pad_z(d: Disc, gap: float) -> dict:
    """z ranges of the two pads' friction blocks and backing plates for a pad-to-disc gap."""
    T = d.thick
    return {"in_fm": (-gap - PAD_T, -gap), "in_bp": (-gap - PAD_T - BP_T, -gap - PAD_T),
            "out_fm": (T + gap, T + gap + PAD_T), "out_bp": (T + gap + PAD_T, T + gap + PAD_T + BP_T)}


def caliper_state(d: Disc, squeeze: float) -> dict:
    """The floating caliper for squeeze in [0, 1]: the piston pushes the inboard pad out to the disc, the body slides the other way and
    its fingers pull the outboard pad in. Offsets along z from the brake-off position."""
    g = GAP_REL + (GAP_APP - GAP_REL) * max(0.0, min(1.0, squeeze))
    dlt = GAP_REL - g
    return {"gap": g, "pad_in": dlt, "piston": dlt, "body": -dlt, "pad_out": -dlt}


def housing_front(d: Disc) -> float:
    """The housing's front face (brake off): 4 mm behind the inboard pad's backing plate."""
    return pad_z(d, GAP_REL)["in_bp"][0] - 0.004


def piston_front(d: Disc) -> float:
    return pad_z(d, GAP_REL)["in_bp"][0] - PUSH_GAP


def finger_z(d: Disc) -> tuple[float, float]:
    z = pad_z(d, GAP_REL)["out_bp"][1] + PUSH_GAP
    return z, z + FINGER_T


def housing_profile(d: Disc) -> list[tuple[float, float]]:
    """The piston housing about the piston's own axis (rho, z): a cup with the bore inside."""
    zf, zb = housing_front(d), HOUSING_BACK
    rb = PISTON_R + BORE_CLEAR
    return [(rb, zf), (HOUSING_R - 0.003, zf), (HOUSING_R, zf - 0.003), (HOUSING_R, zb + 0.006), (HOUSING_R - 0.006, zb),
            (0.0006, zb), (0.0006, zb + 0.006), (rb, zb + 0.006)]


def piston_profile(d: Disc) -> list[tuple[float, float]]:
    """The piston (rho, z) about its axis, brake off: a cup, open toward the pad."""
    zf = piston_front(d)
    zb = zf - PISTON_L
    return [(0.0006, zb), (PISTON_R - 0.0006, zb), (PISTON_R, zb + 0.0006), (PISTON_R, zf - 0.0006), (PISTON_R - 0.0006, zf),
            (PISTON_R - 0.0045, zf), (PISTON_R - 0.0045, zf - 0.018), (0.0006, zf - 0.018)]


def boot_profile(d: Disc) -> list[tuple[float, float]]:
    """The piston's rubber dust boot, on the housing's front face, clear of the piston and of the pad."""
    zf = housing_front(d)
    r0 = PISTON_R + 0.0003
    return [(r0, zf + 0.0002), (r0 + 0.0035, zf + 0.0002), (r0 + 0.0045, zf + 0.0012), (r0 + 0.0040, zf + 0.0024),
            (r0 + 0.0020, zf + 0.0029), (r0 + 0.0006, zf + 0.0024)]


def bridge_profile(d: Disc) -> list[tuple[float, float]]:
    """The bridge over the disc's edge (r, z), lathed about the disc's axis over +-BRIDGE_A."""
    z0, z1 = HOUSING_BACK + 0.012, finger_z(d)[1]
    c = 0.003
    return [(BRIDGE_R0, z0 + c), (BRIDGE_R0 + c, z0), (BRIDGE_R1 - c, z0), (BRIDGE_R1, z0 + c), (BRIDGE_R1, z1 - c),
            (BRIDGE_R1 - c, z1), (BRIDGE_R0 + c, z1), (BRIDGE_R0, z1 - c)]


def finger_profile(d: Disc) -> list[tuple[float, float]]:
    z0, z1 = finger_z(d)
    c = 0.0015
    return [(FINGER_R0, z0 + c), (FINGER_R0 + c, z0), (BRIDGE_R1, z0), (BRIDGE_R1, z1), (FINGER_R0 + c, z1), (FINGER_R0, z1 - c)]


def ear_profile(d: Disc) -> list[tuple[float, float]]:
    z0, z1 = EAR_Z
    return [(BRIDGE_R0 - 0.003, z0), (PIN_RC + 0.012, z0), (PIN_RC + 0.012, z1), (BRIDGE_R0 - 0.003, z1)]


def arm_profile(d: Disc) -> list[tuple[float, float]]:
    """The bracket's arm over the disc's edge (r, z), lathed over ARM_A0..ARM_A1 either side; it holds the pads' ends."""
    z0, z1 = BORE_Z0, d.thick + 0.022
    c = 0.002
    return [(ARM_R0, z0 + c), (ARM_R0 + c, z0), (ARM_R1, z0), (ARM_R1, z1 - c), (ARM_R1 - c, z1), (ARM_R0, z1)]


def pin_bore_profile() -> list[tuple[float, float]]:
    """The bracket's pin bore (rho, z about the pin's axis): a sleeve round the slide pin."""
    z0, z1 = BORE_Z0, BORE_Z0 + 0.034
    r0 = PIN_R + PIN_CLEAR
    return [(r0, z0), (0.0105, z0), (0.0115, z0 + 0.001), (0.0115, z1), (r0, z1)]


def arm_pin_hole(d: Disc, sgn: int) -> tuple[float, float, float, float, float]:
    """The hole drilled through the bracket's arm where the slide pin passes (x, y, r, z0, z1): the arm reaches out to ARM_R1, past
    the pin's inner side (PIN_RC - PIN_R), so the pin needs a way through it."""
    a = PHI_C + sgn * PIN_A
    z0 = arm_profile(d)[1][1]
    z1 = arm_profile(d)[4][1]
    return PIN_RC * math.cos(a), PIN_RC * math.sin(a), PIN_R + PIN_CLEAR, z0 - 0.002, z1 + 0.002


def pin_z() -> tuple[float, float]:
    """The slide pin (fixed in the caliper's ear) reaches into the bracket's bore."""
    return EAR_Z[1] - 0.004, BORE_Z0 + 0.026


# ---------------------------------------------------------------- hub, knuckle, dust shield

def hub_flange_z(d: Disc) -> tuple[float, float]:
    z1 = d.hat_top - d.hat_t - PUSH_GAP
    return z1 - 0.010, z1


HUB_FLANGE_R = 0.071
PILOT_R0, PILOT_R1 = 0.0255, 0.0330
HUB_BODY_R = 0.042
BEARING_R0, BEARING_R1 = 0.046, 0.070
BEARING_Z = (-0.072, -0.029)
SHIELD_R0, SHIELD_LIP = 0.095, 0.1502
SHIELD_Z = (-0.0262, -0.0250)
SHIELD_LIP_Z = -0.013
SHIELD_NOTCH = 0.50             # no shield within this angle of the caliper (the housing and bracket pass there)


def shield_profile() -> list[tuple[float, float]]:
    z0, z1 = SHIELD_Z
    return [(SHIELD_R0, z0), (SHIELD_LIP, z0), (SHIELD_LIP, SHIELD_LIP_Z), (SHIELD_LIP - 0.0012, SHIELD_LIP_Z),
            (SHIELD_LIP - 0.0012, z1), (SHIELD_R0, z1)]


# ---------------------------------------------------------------- heat

def heat_glow(heat: float) -> tuple[float, float]:
    """(glow colour position in [0, 1], emission strength) of the friction faces for heat in [0, 1]: nothing below ~0.15, a dull
    cherry red, then orange as it climbs (iron starts to glow at about 500 C). The strength stays under ~1 (the tone curve takes an
    orange brighter than that toward peach, so it reads as paint); the hot iron under it darkens and the lights come down as it heats
    (light_dim), so the glow is still the brightest thing in the picture."""
    h = max(0.0, min(1.0, heat))
    k = max(0.0, (h - 0.15) / 0.85)
    return k, 0.9 * k ** 0.75


def light_dim(heat: float) -> float:
    """The scale on the lamps and the sky as the disc heats: the shot exposes for the glow, as a camera does at a hot brake."""
    return 1.0 - 0.7 * heat_glow(heat)[0]


# ---------------------------------------------------------------- gaps (for the tests)

def ring_gap_r(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Radial gap between two annuli [r0, r1] (negative: they overlap)."""
    return max(a[0] - b[1], b[0] - a[1])


def z_gap(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(a[0] - b[1], b[0] - a[1])


def point_in_polygon(p, poly) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xc > x:
                inside = not inside
    return inside
