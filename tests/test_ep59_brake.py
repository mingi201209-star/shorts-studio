"""EP.59 vented brake disc: the geometry keeps every separate part apart (no part passes through another), the air runs inside the
channels, the left and right curved discs are mirror images, and the timeline keeps the channel's rules."""
from __future__ import annotations

import math

import numpy as np
import pytest

from benchmarks.brake_vanes import vane_geom as G


def _poly_r_range(poly):
    rs = [p[0] for p in poly]
    return min(rs), max(rs)


def _poly_z_range(poly):
    zs = [p[1] for p in poly]
    return min(zs), max(zs)


def test_vanes_do_not_touch_each_other_and_leave_open_channels():
    for d in (G.FRONT, G.CURVED_L, G.CURVED_R):
        for r in np.linspace(d.vane_r0, d.r_out, 25):
            assert G.channel_half_width(d, r) > 0.004, (d.name, r)


def test_curved_discs_are_mirror_images():
    a, b = G.vane_outline(G.CURVED_L, 3), G.vane_outline(G.CURVED_R, -3)
    m = a * np.array([1.0, -1.0])                                 # mirror across the x axis
    assert np.allclose(np.sort(m, axis=0), np.sort(b, axis=0), atol=1e-9)
    assert G.CURVED_L.sweep == -G.CURVED_R.sweep > 0


def test_air_stays_inside_its_channel_and_clear_of_the_plates():
    for d in (G.FRONT, G.CURVED_L, G.CURVED_R):
        for i in (0, 7, d.vanes - 1):
            p = G.air_path(d, i)
            r = np.hypot(p[:, 0], p[:, 1])
            z = p[:, 2]
            # never inside the inboard plate (r_in..r_out, 0..t_in) nor the outboard plate (hat_r_in..r_out, z_vent1..thick)
            in_plate = (r >= d.r_in) & (r <= d.r_out) & (z >= -0.0015) & (z <= d.t_in + 0.0015)
            out_plate = (r >= d.hat_r_in - 0.0015) & (r <= d.r_out) & (z >= d.z_vent1 - 0.0015) & (z <= d.thick + 0.0015)
            assert not in_plate.any() and not out_plate.any(), d.name
            # in the channel, the path is at least 3 mm from both vanes' centre lines minus their half width
            for k in np.nonzero((r > d.vane_r0) & (r < d.r_out))[0]:
                phi = math.atan2(p[k, 1], p[k, 0])
                for j in (i, i + 1):
                    dphi = (phi - float(G.vane_centre(d, j, r[k])) + math.pi) % (2 * math.pi) - math.pi
                    slope = r[k] * d.sweep / (d.r_out - d.vane_r0)
                    across = abs(r[k] * dphi) / math.sqrt(1 + slope * slope)
                    w = d.vane_w0 + (d.vane_w1 - d.vane_w0) * (r[k] - d.vane_r0) / (d.r_out - d.vane_r0)
                    assert across - w / 2 > 0.003, (d.name, i, j, r[k])


def test_pads_never_touch_the_disc_and_the_piston_never_bottoms():
    d = G.FRONT
    for sq in np.linspace(0, 1, 11):
        st = G.caliper_state(d, sq)
        pz = G.pad_z(d, G.GAP_REL)
        assert pz["in_fm"][1] + st["pad_in"] < -5e-5
        assert pz["out_fm"][0] + st["pad_out"] > d.thick + 5e-5
        # piston (moves with the inboard pad) inside the housing's bore (moves with the body): its back stays off the bore's floor
        piston_back = G.piston_front(d) - G.PISTON_L + st["piston"]
        bore_floor = G.HOUSING_BACK + 0.006 + st["body"]
        assert piston_back - bore_floor > 0.004
    assert G.PISTON_R + G.BORE_CLEAR > G.PISTON_R
    # the boot sits clear of the piston and of the brake-off inboard pad
    bp = G.boot_profile(d)
    assert min(p[0] for p in bp) > G.PISTON_R + 1e-4
    assert max(p[1] for p in bp) < G.pad_z(d, G.GAP_REL)["in_bp"][0] - 5e-4


def test_caliper_and_bracket_clear_the_disc_edge_and_each_other():
    d = G.FRONT
    assert G.BRIDGE_R0 - d.r_out > 0.003
    assert G.ARM_R0 - d.r_out > 0.003
    assert G.BRIDGE_R0 - G.BP_R1 > 0.003
    # pads end before the bracket arms (angle x radius)
    assert (G.ARM_A0 - G.BP_A) * G.BP_R1 > 0.003
    # the bridge and the fingers end before the arms
    assert (G.ARM_A0 - G.BRIDGE_A) * G.BRIDGE_R0 > 0.01
    # the caliper's ears sit inboard of the bracket's pin bores, even brake off
    assert G.BORE_Z0 - G.EAR_Z[1] > 0.003
    # the pin's end stays inside the bore's sleeve, clear of the bore's wall
    assert G.pin_z()[1] < G.BORE_Z0 + 0.034 and G.PIN_CLEAR >= 2e-4
    # the housing (a cylinder about the piston's axis) clears the arms' angle at every radius it reaches
    for r in np.linspace(G.PISTON_RC - G.HOUSING_R + 1e-4, G.PISTON_RC + G.HOUSING_R - 1e-4, 50):
        c = (r * r + G.PISTON_RC ** 2 - G.HOUSING_R ** 2) / (2 * r * G.PISTON_RC)
        half = math.acos(max(-1.0, min(1.0, c)))
        assert (G.ARM_A0 - half) * r > 0.003 or r < G.ARM_R0 - 0.003
    # fingers clear the hat, the hub and its studs
    assert G.FINGER_R0 - d.hat_r_out > 0.02
    assert G.FINGER_R0 - (G.PCD + G.STUD_R) > 0.04


def test_hub_fits_inside_the_hat_and_studs_through_their_holes():
    d = G.FRONT
    z0, z1 = G.hub_flange_z(d)
    assert d.hat_top - d.hat_t - z1 >= 5e-5
    assert d.hat_r_in - G.HUB_FLANGE_R > 0.005
    assert d.bore - G.PILOT_R1 >= 4e-4
    assert G.BOLT_HOLE - G.STUD_R >= 1e-3
    assert G.BEARING_R0 - G.HUB_BODY_R > 0.002


def test_shield_clears_the_disc_the_caliper_and_the_air():
    d = G.FRONT
    zr = _poly_z_range(G.shield_profile())
    assert 0.0 - zr[1] > 0.01                                       # 1 cm behind the inboard face
    assert G.SHIELD_LIP - d.r_out > 0.001 and zr[1] < 0.0
    # the caliper's housing and the bracket's arms are inside the shield's notch
    assert G.SHIELD_NOTCH > G.ARM_A1 + 0.05
    assert G.SHIELD_R0 > G.AIR_IN_R + 0.004 > G.BEARING_R1          # the cool air comes up between the bearing and the shield


def test_solid_disc_has_no_vent():
    assert G.SOLID.solid and G.SOLID.vanes == 0 and G.SOLID.thick == pytest.approx(0.010)


def test_slide_pins_pass_through_holes_in_the_bracket_arms():
    for sgn in (-1, 1):
        x, y, r, z0, z1 = G.arm_pin_hole(G.FRONT, sgn)
        a = G.PHI_C + sgn * G.PIN_A
        assert abs(math.hypot(x, y) - G.PIN_RC) < 1e-12 and abs(math.atan2(y, x) - math.atan2(math.sin(a), math.cos(a))) < 1e-12
        assert r - G.PIN_R >= G.PIN_CLEAR - 1e-12                       # the pin clears the hole's wall
        p0, p1 = G.pin_z()
        prof = G.arm_profile(G.FRONT)
        assert z0 < min(z for _, z in prof) and z1 > max(z for _, z in prof)   # the hole goes right through the arm
        assert p1 > min(z for _, z in prof)                                  # (the pin does reach into the arm's thickness)
