"""Still-only blocking study for G2, B4 and C2. Run with an output PNG path.

Orthographic, software shaded, no captions. The same poses drive the sheet and A.
Upper yellow and lower teal are matched views of the left and right outputs.
"""

from __future__ import annotations

import math
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from benchmarks.open_diff import diff_geom as geom
from benchmarks.say_show import claim, say_show
from benchmarks.say_show_overlay import LEFT, RIGHT, growing_trail

FPS = 24
WORDS = SimpleNamespace(word_at=lambda *_: 0.3, word_end=lambda *_: 0.95)
PAIR = ("right", "left")
STUDIES = {
    "G2": ("speeds", "rate_change", PAIR),
    "B4": ("scrub", "slip", ("left",)),
    "C2": ("turn", "contrast", PAIR),
}
FACE = math.cos(math.radians(26))
TILT = math.sin(math.radians(26))
R = 395


def pose(shot, t, sign):
    # Both start at the carrier rate. Ramp the differential bias over 0.4 s.
    u = min(0.4, max(0.0, t - 0.3))
    integral = 0.5 * u * u / 0.4 + max(0.0, t - 0.7)
    if shot == "B4":
        return math.degrees(600 / R) * min(0.3, t) + 45 * max(0.0, t - 0.3)
    return 180 * (t + sign * 0.50 * integral)


def show_state(shot, f):
    t = f / FPS
    row = {"frame": f, "t": t, "segment": shot, "objects": {}, "trails": {}, "state": {}}
    for sign, name in ((-1, "left"), (1, "right")):
        if shot == "B4" and sign == 1:
            continue
        x, y = (650, 870) if shot == "B4" else (540, 960 + sign * 456)
        theta = pose(shot, t, sign)
        angle = math.radians(theta)
        # One painted index on the front face.
        radius = 0.80 * R
        marker = x + FACE * radius * math.sin(angle), y - radius * math.cos(angle)
        obj = {
            "centre": (x, y),
            "marker": marker,
            "face": FACE,
            "inside": 1.0,
            "visible": None,
            "size": (2 * R * FACE, 2 * R),
            "theta": theta,
            "drawn_rate": (pose(shot, t + 0.5 / FPS, sign) - pose(shot, t - 0.5 / FPS, sign)) * FPS,
            "true_rate": 180 * (1 + sign * 0.5 * min(1, max(0, (t - 0.3) / 0.4))),
        }
        row["objects"][name] = obj
        if shot == "B4":
            speed = 600.0
            obj["true_rate"] = math.degrees(speed / R) if t < 0.3 else 45.0
            row["state"]["slip"] = 1 - math.radians(obj["drawn_rate"]) * R / speed
            row["trails"]["skid"] = {"px": min(612, speed * max(0, t - 0.3))}
    return row


def predict(shot):
    word, kind, subjects = STUDIES[shot]
    return say_show(
        [claim(1, word, kind, subjects)],
        [show_state(shot, f) for f in range(32)],
        WORDS,
        [word],
        [],
        FPS,
    )


def _wheel():
    return geom.lathe(
        [
            (0.0, 0.024),
            (0.011, 0.024),
            (0.012, 0.026),
            (0.029, 0.026),
            (0.030, 0.021),
            (0.032, 0.020),
            (0.033, 0.023),
            (0.043, 0.024),
            (0.046, 0.027),
            (0.046, 0.040),
            (0.043, 0.043),
            (0.0, 0.043),
        ],
        128,
    )


def _part(im, obj, gear, col):
    # Project actual bevel tooth geometry or a turned tyre profile. Depth sort the quads.
    vertices, faces = geom.gear(geom.SHAFT) if gear else _wheel()
    a = math.radians(obj["theta"])
    ca, sa = math.cos(a), math.sin(a)
    xyz = np.array(vertices)
    xyz[:, 2] -= 0.034 if gear else 0.024
    xyz = (
        xyz
        @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
        @ np.array([[FACE, 0, -TILT], [0, 1, 0], [TILT, 0, FACE]])
    )
    xyz *= R / 0.046
    xyz[:, :2] += obj["centre"]
    quads = xyz[faces]
    normals = np.cross(quads[:, 1] - quads[:, 0], quads[:, 3] - quads[:, 0])
    normals /= np.maximum(1e-10, np.linalg.norm(normals, axis=1)[:, None])
    light = normals @ np.array([-0.45, -0.75, -0.48])
    gloss = abs(normals @ np.array([-0.23, -0.38, -0.895])) ** 18
    d = ImageDraw.Draw(im)
    for i in np.argsort(-quads[:, :, 2].mean(axis=1)):
        rubber = not gear and i % 12 >= 5
        base = np.array([35, 39, 45] if rubber else [128, 147, 162])
        shade = base * (0.53 + 0.60 * abs(light[i])) + (18 if rubber else 95) * gloss[i]
        colour = tuple(np.clip(shade, 0, 255).astype(int).tolist())
        d.polygon(list(map(tuple, quads[i, :, :2])), fill=colour)
    x, y = obj["centre"]

    def point(b, r):
        return x + FACE * r * math.sin(a + b), y - r * math.cos(a + b)

    def disk(p, r, c):
        u, v = p
        d.ellipse((u - FACE * r, v - r, u + FACE * r, v + r), fill=c)

    if not gear:
        for i in range(6):
            b = i * math.tau / 6
            d.polygon(
                [
                    point(b + k, r)
                    for k, r in ((-0.28, 110), (-0.39, 225), (0.39, 225), (0.28, 110))
                ],
                fill="#1b242c",
            )
            disk(point(b, 65), 16, "#383f47")
            disk(point(b, 65), 11, "#bcc8cc")
        for i in range(72):
            b = i * math.tau / 72
            d.line([point(b, 357), point(b + 0.025, 391)], fill="#101416", width=6)
    disk((x, y), R * 0.255 if gear else 40, "#121c24")
    disk((x, y), R * 0.215 if gear else 31, "#50606c")
    p = obj["marker"]
    disk(p, 36, "#12181e")
    disk(p, 28, col)


def still(shot, f):
    row = show_state(shot, f)
    im = Image.new("RGB", (1080, 1920), "#18252e")
    d = ImageDraw.Draw(im)
    if shot == "B4":
        d.rectangle((0, 1170, 1080, 1920), fill="#626665")
        length = row["trails"]["skid"]["px"]
        rng = np.random.default_rng(42)
        for _ in range(14000):
            x, y = rng.integers([0, 1170], [1080, 1920])
            x = (x - 600 * row["t"]) % 1080  # the road passes the tyre at the skid's own speed
            d.point((x, y), fill="#9a998f")
        for h in range(-32, 33, 8):
            growing_trail(
                im,
                [(650, 1265 + h), (38, 1265 + h)],
                length / 612,
                on="left",
                since=0.3,
                colour="#24282a",
            )
        mist = Image.new("RGBA", im.size)
        haze = ImageDraw.Draw(mist)
        for _ in range(int(length / 6)):
            u = rng.random()
            x = 650 - u * length
            y = 1265 - u * length * rng.uniform(0.18, 0.50)
            r = 20 + 60 * u
            haze.ellipse((x - r, y - r, x + r, y + r), fill=(217, 226, 228, round(75 * (1 - u))))
        mist = mist.filter(ImageFilter.GaussianBlur(25))
        im.paste(mist, mask=mist)
        for _ in range(int(length / 3)):
            x = 650 - rng.random() * length
            y = 1265 - abs(rng.normal()) * min(130, (650 - x) * 0.35)
            d.ellipse((x, y, x + 6, y + 5), fill="#202325")
    for name, obj in row["objects"].items():
        _part(im, obj, shot == "G2", LEFT if name == "left" else RIGHT)
    return im.resize((270, 480), Image.Resampling.LANCZOS)


def sheet():
    im = Image.new("RGB", (1092, 1448), "#090e11")
    for j, shot in enumerate(STUDIES):
        result = predict(shot)
        if result["problems"]:
            raise ValueError(result)
        for i, f in enumerate((7, 13, 20, 29)):
            im.paste(still(shot, f), (i * 274, j * 484))
    return im


if __name__ == "__main__":
    sheet().save(sys.argv[1])
