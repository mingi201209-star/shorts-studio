"""EP.72 workshop lighting and linear surface parameters in SI units."""

LOOK = {
    "key_w": 28.0,
    "key_size_min_m": 0.12,
    "rim_w": 62.0,
    "rim_colour": (0.92, 0.95, 1.0),
    "world_light": 1.35,
    "world_seen": 0.50,
    "exposure": -0.60,
}

# Linear reflectance, metallic fraction and roughness. The projector
# retains its partial mirror finish and the two plasma materials are unchanged.
FINISHES = {
    "lacquer": ((0.20, 0.012, 0.008), 0, 0.45),
    "enamel": ((0.022, 0.026, 0.030), 0, 0.44),
    "backplate": ((0.045, 0.047, 0.049), 0, 0.58),
    "nylon": ((0.012, 0.013, 0.014), 0, 0.52),
    "blue": ((0.010, 0.075, 0.235), 0, 0.36),
    "seal": ((0.011, 0.011, 0.012), 0, 0.68),
    "steel": ((0.42, 0.42, 0.41), 1, 0.42),
    "lug": ((0.40, 0.40, 0.385), 1, 0.40),
    "tin": ((0.56, 0.555, 0.53), 1, 0.34),
    "zinc": ((0.44, 0.435, 0.41), 1, 0.38),
    "recess": ((0.010, 0.010, 0.011), 0, 0.70),
    "brass": ((0.50, 0.30, 0.095), 1, 0.38),
    "copper": ((0.56, 0.22, 0.095), 1, 0.34),
    "sleeve": ((0.27, 0.018, 0.012), 0, 0.48),
    "lead": ((0.27, 0.018, 0.012), 0, 0.48),
    "hot": ((0.50, 0.495, 0.47), 1, 0.40),
    "projector": ((0.10, 0.11, 0.12), 0.56, 0.10),
    "dust": ((0.15, 0.014, 0.009), 0, 0.82),
    "scar": ((0.020, 0.017, 0.015), 0, 0.75),
    "arc": ((1, 0.26, 0.013), 0.02, 0.26),
    "white": ((1, 0.88, 0.45), 0.01, 0.24),
}
IOR = {"blue": 1.58, "nylon": 1.53, "seal": 1.52}
COAT = {"lacquer": (1.0, 0.06), "projector": (1.0, 0.03)}
OFFSET = (17.37, 5.81, 11.43)


def _detail(meso, grain, rough, tone, bump):
    """Cycles per metre, amplitude pair, colour range and bump strength/distance."""
    return {"meso": meso, "grain": grain, "rough": rough, "tone": tone, "bump": bump}


DETAIL = {
    "sleeve": _detail(900, (250, 5000, 5000), (0.05, 0.04), (0.92, 1.04), (0.35, 0.000015)),
    "lead": _detail(900, (5000, 250, 5000), (0.05, 0.04), (0.92, 1.04), (0.35, 0.000015)),
    "copper": _detail(700, (300, 6000, 6000), (0.08, 0.04), None, (0.60, 0.00008)),
    "steel": _detail(600, (120, 7000, 7000), (0.10, 0.06), (0.82, 1.05), (0.30, 0.000006)),
    "lug": _detail(800, (150, 7000, 7000), (0.09, 0.06), (0.84, 1.05), (0.30, 0.000006)),
    "tin": _detail(700, (7000, 7000, 150), (0.08, 0.05), (0.86, 1.04), (0.28, 0.000006)),
    "zinc": _detail(1400, None, (0.10, 0), (0.82, 1.06), (0.35, 0.00003)),
    "brass": _detail(900, (7000, 7000, 250), (0.10, 0.05), (0.72, 1.04), (0.28, 0.000006)),
    "hot": _detail(1200, (300, 7000, 7000), (0.08, 0.05), (0.88, 1.04), (0.28, 0.000006)),
    "blue": _detail(1200, (5000, 5000, 5000), (0.04, 0.03), (0.94, 1.03), (0.35, 0.00001)),
    "nylon": _detail(1500, (900, 5000, 5000), (0.06, 0.04), (0.85, 1.10), (0.35, 0.000012)),
    "seal": _detail(1500, (4500, 4500, 4500), (0.05, 0.04), (0.88, 1.06), (0.40, 0.000015)),
    "backplate": _detail(250, (3000, 3000, 3000), (0.08, 0.03), (0.78, 1.08), (0.30, 0.00002)),
    "enamel": _detail(600, None, (0.06, 0), (0.90, 1.05), (0.25, 0.00003)),
    "lacquer": _detail(450, None, (0.04, 0), (0.96, 1.02), (0.35, 0.00006)),
}

# The backgrounds in C3, H2/H3 and the seal in the lamp loop were
# expensive in the first timed review. Keep the primary grain frequency
# and meso field, omitting only the second octave on those surfaces.
SINGLE_OCTAVE = frozenset(("backplate", "nylon", "seal"))
