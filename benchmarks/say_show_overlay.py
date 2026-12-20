"""Wordless overlays. Draw in place on a delivery-sized image and return this frame's marks."""

from __future__ import annotations

import itertools
import math

from PIL import Image, ImageDraw

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy
from benchmarks.wheel_off.wheel_overlay import small_circle

LEFT, RIGHT, SPIDER = "#ffd631", "#28d9d3", "#ff922e"


def _path(im, points, progress, on, since, kind, colour, width):
    pts = [_xy(p) for p in points]
    if progress <= 0 or len(pts) < 2 or not all(_in(p, im.size) for p in pts):
        return []
    lengths = [math.dist(a, b) for a, b in itertools.pairwise(pts)]
    size = left = min(progress, 1) * sum(lengths)
    if size < 1:
        return []
    path = pts[:1]
    for a, b, d in zip(pts, pts[1:], lengths):
        if not d:
            continue
        u = min(1, left / d)
        path.append(tuple(x + (y - x) * u for x, y in zip(a, b)))
        left -= d
        if left <= 0:
            break
    draw = ImageDraw.Draw(im)
    draw.line(path, fill="#181918", width=width + 4, joint="curve")
    draw.line(path, fill=colour, width=width, joint="curve")
    if kind == "arrow":
        x, y = path[-1]
        a = math.atan2(y - path[-2][1], x - path[-2][0])
        r = min(size, 3 * width)
        draw.polygon(
            [(x, y)] + [(x - r * math.cos(a + k), y - r * math.sin(a + k)) for k in (-0.55, 0.55)],
            fill=colour,
        )
    return [{"kind": kind, "on": on, "since": since, "size": size}]


def torque_arrow(im, points, progress, *, on, since, colour=LEFT):
    return _path(im, points, progress, on, since, "arrow", colour, 12)


def orbit_path(im, points, progress, *, on, since, colour=SPIDER):
    return _path(im, points, progress, on, since, "orbit", colour, 6)


def growing_trail(im, points, progress, *, on, since, colour=RIGHT):
    return _path(im, points, progress, on, since, "trail", colour, 10)


def contact_ring(im, point, progress, *, on, since, radius=90):
    p = _xy(point)
    if progress <= 0 or radius <= 0 or not _in(p, im.size):
        return []
    small_circle(ImageDraw.Draw(im), p, radius, progress, 1)
    return [{"kind": "ring", "on": on, "since": since, "size": 2 * radius}]


def dim_except(im, points, progress, *, on, since, radius=140):
    pts = [p for p in map(_xy, points) if _in(p, im.size)]
    alpha = round(140 * min(1, progress))
    if not pts or alpha <= 0 or radius <= 0:
        return []
    mask = Image.new("L", im.size, alpha)
    d = ImageDraw.Draw(mask)
    for x, y in pts:
        d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=0)
    im.paste("black", (0, 0, *im.size), mask)
    return [{"kind": "dim", "on": on, "since": since, "size": 2 * radius}]
