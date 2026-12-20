"""Sectioned headlamp harness, a stamped return tab and a replaceable ATO-style link.
Coordinates supplied in mm. Only the shader bands represent conventional current.
"""

import math
import random
from collections import defaultdict

import bmesh
import bpy
from mathutils import Vector

from . import fuse_geom as G

# linear reflectances, metal fraction, roughness
FINISHES = {
    "lacquer": ((0.26, 0.008, 0.004), 0.48, 0.24),
    "enamel": ((0.028, 0.055, 0.084), 0.64, 0.37),
    "nylon": ((0.012, 0.019, 0.027), 0, 0.42),
    "blue": ((0.007, 0.152, 0.51), 0.08, 0.24),
    "seal": ((0.013, 0.016, 0.019), 0, 0.62),
    "steel": ((0.35, 0.42, 0.52), 0.91, 0.26),
    "tin": ((0.67, 0.705, 0.74), 0.94, 0.23),
    "brass": ((0.66, 0.32, 0.058), 0.88, 0.3),
    "lead": ((0.39, 0.008, 0.003), 0.06, 0.38),
    "sleeve": ((0.39, 0.008, 0.003), 0.06, 0.38),
    "copper": ((0.51, 0.173, 0.042), 0.88, 0.27),
    "lug": ((0.36, 0.42, 0.46), 0.87, 0.31),
    "hot": ((0.48, 0.515, 0.55), 0.84, 0.31),
    "projector": ((0.054, 0.094, 0.136), 0.56, 0.16),
    "dust": ((0.64, 0.047, 0.004), 0.01, 0.68),
    "scar": ((0.072, 0.018, 0.006), 0.07, 0.61),
    "arc": ((1, 0.26, 0.013), 0.02, 0.26),
    "white": ((1, 0.88, 0.45), 0.01, 0.24),
}


def material(name):
    colour, metal, rough = FINISHES[name]
    # Cable jackets and the socket are moulded elastomers. Use the
    # rubber wear preset, with micro-bump but no pale paint scratches.
    label = "rubber " + name if name in ("lead", "nylon") else name
    m = bpy.data.materials.new("EP72 " + label)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if name in ("lacquer", "blue", "projector"):
        p.inputs["Coat Weight"].default_value = 0.6
        p.inputs["Coat Roughness"].default_value = 0.15
    p.inputs["Emission Color"].default_value = (
        *{
            "arc": (1, 0.18, 0.008),
            "white": (1, 0.78, 0.22),
            "hot": (1, 0.092, 0.002),
            "projector": (0.78, 0.86, 1),
        }.get(name, colour),
        1,
    )
    p.inputs["Emission Strength"].default_value = {"arc": 7, "white": 10}.get(name, 0)
    if name == "hot":
        # Feed wear_material upstream. It links its own output into Base Color,
        # so animating the BSDF default would have no effect after the upgrade.
        tint = nt.nodes.new("ShaderNodeMixRGB")
        tint.name = "bridge tint"
        tint.inputs[1].default_value = (*colour, 1)
        tint.inputs[2].default_value = (0.21, 0.021, 0.001, 1)
        nt.links.new(tint.outputs[0], p.inputs["Base Color"])
    if name == "sleeve":
        # Reveal the intact dielectric layer right under the conductor.
        coord = nt.nodes.new("ShaderNodeTexCoord")
        xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(coord.outputs["Object"], xyz.inputs[0])
        mask = nt.nodes.new("ShaderNodeMath")
        mask.operation = "LESS_THAN"
        mask.inputs[1].default_value = -0.00075
        nt.links.new(xyz.outputs["Z"], mask.inputs[0])
        trace = nt.nodes.new("ShaderNodeMath")
        trace.name = "barrier"
        trace.operation = "MULTIPLY"
        nt.links.new(mask.outputs[0], trace.inputs[0])
        nt.links.new(trace.outputs[0], p.inputs["Emission Strength"])
        p.inputs["Emission Color"].default_value = (1, 0.25, 0.008, 1)
    if name in ("copper", "lug"):
        # Cool packets travel on the metal itself. Clip the right half after
        # shunting into the return tab. The mask is separate from the heat ramp.
        def node(kind, label):
            n = nt.nodes.new("ShaderNode" + kind)
            n.name = label
            return n

        def op(kind, a, b, label):
            n = node("Math", label)
            n.operation = kind
            for i, v in enumerate((a, b)):
                if isinstance(v, (float, int)):
                    n.inputs[i].default_value = v
                else:
                    nt.links.new(v, n.inputs[i])
            return n.outputs[0]

        xyz = node("SeparateXYZ", "local")
        nt.links.new(node("TexCoord", "along").outputs["Object"], xyz.inputs[0])
        axis = xyz.outputs["X" if name == "copper" else "Z"]
        phase = op(
            "ADD", op("MULTIPLY", axis, 1800 if name == "copper" else -1800, "pitch"), 0, "phase"
        )
        band = op("GREATER_THAN", op("SINE", phase, 0, "wave"), 0.56, "band")
        intensity = op("MULTIPLY", band, 0, "gain")
        if name == "copper":
            intensity = op("MULTIPLY", intensity, op("LESS_THAN", axis, 1, "diversion"), "path")
        rgb = node("MixRGB", "thermal")
        # Kill the white specular wash on the moving cyan stripes.
        # The initial bypass pulse has less power. Give it full chroma on
        # reflective steel while its brightness still follows the surge.
        pigment = intensity if name == "copper" else op("MULTIPLY", intensity, 2, "tint")
        mask = op("MINIMUM", pigment, 1, "stripe")
        ink = node("MixRGB", "contrast")
        ink.inputs[1].default_value = (*colour, 1)
        ink.inputs[2].default_value = (0.002, 0.017, 0.028, 1)
        nt.links.new(mask, ink.inputs[0])
        nt.links.new(ink.outputs[0], p.inputs["Base Color"])
        rgb.blend_type = "MIX"
        # Keep the blue trace on top of the hot copper. The heat does not
        # recolour it, and the gaps between packets stay incandescent.
        nt.links.new(mask, rgb.inputs[0])
        rgb.inputs[1].default_value = (1, 0.062, 0.001, 1)
        rgb.inputs[2].default_value = (0.001, 0.34, 1, 1)
        nt.links.new(rgb.outputs[0], p.inputs["Emission Color"])
        # Compress luminous flux without hiding the wider surge packets.
        # The mask above continues to follow the actual current.
        luminous = op("MINIMUM", intensity, 1.08 if name == "copper" else 0.91, "ceiling")
        thermal = op("ADD", luminous, 0, "heat")
        nt.links.new(op("MINIMUM", thermal, 1.33, "headroom"), p.inputs["Emission Strength"])
    return m


class Parts:
    def __init__(self):
        self.mats = {k: material(k) for k in FINISHES}
        self.groups = defaultdict(list)
        self.sets = defaultdict(list)
        self.items = {}
        self.seats = []
        self.jackets = {}

    def mesh(self, name, verts, faces, finish, group, parent=None, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v * G.MM for v in pt) for pt in verts], [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        if smooth:
            for p in me.polygons:
                p.use_smooth = abs(p.normal[smooth - 1]) < 0.96
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(self.mats[finish])
        ob["part"] = name
        self.groups[group].append(ob)
        self.sets[self.stage].append(ob)
        self.items[name] = ob
        if parent:
            self.seats.append((name, parent))
        elif group != "arc" and name not in G.ANCHORS and name not in ("feed", "conductor"):
            raise ValueError(f"{name} needs an explicit seat")
        return ob

    def stamp(self, name, profile, y0, y1, *args):
        n = len(profile)
        verts = [(x, y, z) for y in (y0, y1) for x, z in profile]
        faces = [list(range(n)), list(range(n, 2 * n))]
        faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
        return self.mesh(name, verts, faces, *args)

    def panel(self, name, x0, x1, z0, z1, y0, y1, r, *args):
        profile = []
        for x, z, start in (
            (x1 - r, z1 - r, 0),
            (x0 + r, z1 - r, 90),
            (x0 + r, z0 + r, 180),
            (x1 - r, z0 + r, 270),
        ):
            for i in range(7):
                a = math.radians(start + i * 15)
                profile.append((x + r * math.cos(a), z + r * math.sin(a)))
        return self.stamp(name, profile, y0, y1, *args)

    def turn(self, name, profile, centre, *args, axis=1, n=64, section=False):
        """Revolve an axial section. Collapse the pole and cap the section edges."""
        verts, faces, rings = [], [], []
        for u, r in profile:
            ring = []
            for i in range(n + 1 if section else n):
                a = (
                    math.radians(180 + section / 2 + (360 - section) * i / n)
                    if section
                    else math.tau * i / n
                )
                point = (u, r * math.cos(a), r * math.sin(a))
                if axis:
                    point = (point[2], point[0], point[1])
                if r or not ring:
                    verts.append(tuple(x + y for x, y in zip(centre, point)))
                ring.append(len(verts) - 1)
            rings.append(ring)
        for j, b in enumerate(rings):
            a = rings[j - 1]
            for i in range(n):
                k = (i + 1) % len(a)
                face = list(dict.fromkeys((a[i], a[k], b[k], b[i])))
                if len(face) >= 3:
                    faces.append(face)
        if section:
            faces.extend([[r[i] for r in rings] for i in (0, -1)])
        return self.mesh(name, verts, faces, *args, smooth=axis + 1 if n > 12 else False)

    def bolt(self, x, y, z, r, parent, index):
        w = "washer" + index
        self.turn(
            w,
            [(0, 0), (-0.35 * r, 0), (-0.35 * r, 1.29 * r), (0, 1.29 * r)],
            (x, y, z),
            "steel",
            "hardware",
            parent,
        )
        b = "bolt " + index
        self.turn(
            b,
            [(0, 0), (-0.71 * r, 0), (-0.71 * r, 0.89 * r), (-0.55 * r, r), (0, r)],
            (x, y - 0.35 * r, z),
            "tin",
            "hardware",
            w,
            n=6,
        )
        self.turn(
            "index " + index,
            [(0, 0), (-0.03 * r, 0), (-0.03 * r, 0.43 * r), (0, 0.43 * r)],
            (x, y - 1.06 * r, z),
            "nylon",
            "hardware",
            b,
            n=6,
        )

    def sparks(self, z, scale):
        rng = random.Random(72)
        for i in range(24):
            a = math.tau * (i + rng.random() * 0.62) / 24
            length = rng.uniform(12, 34) * scale
            depth = rng.uniform(0.22, 0.43)
            w = rng.uniform(0.2, 0.69) * scale
            end = Vector((math.cos(a), -depth, math.sin(a))) * length
            side = Vector((-math.sin(a), 0, math.cos(a))) * w
            mid = end * rng.uniform(0.4, 0.83)
            pts = [end * 0.07, mid + side, mid - side, mid + Vector((0, -w, 0)), end]
            o = self.mesh(
                self.stage + " plasma " + str(i),
                pts,
                [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 1, 2), (4, 2, 3), (4, 3, 1)],
                "white" if i % 3 == 0 else "arc",
                "arc",
            )
            o.location = (0, -2.6 * G.MM, z * G.MM)
            o["index"] = i

    def lamp(self):
        self.stage = "lamp"
        self.panel("apron", -118, 118, -155, 122, 7, 12, 12, "lacquer", "body")
        self.panel("intake", -92, 92, -144, -60, 4, 7, 11, "seal", "body", "apron")
        for j in range(7):
            z = -70 - j * 10
            self.panel(f"louvre{j}", -88, 88, z, z + 3, 0, 4, 1.2, "enamel", "body", "intake")
            self.panel(
                f"trim{j}", -85, 85, z + 1.7, z + 2.4, -0.5, 0, 0.3, "steel", "body", f"louvre{j}"
            )
        c = (0, 0, G.LAMP_Z)
        profile = [(7, 0), (-6.6, 0)]
        # Prism facets cut into the projector face catch the broad key.
        for i in range(1, 13):
            h = -6.6 + 3.6 * (i / 12) ** 2
            profile.extend([(h, 2 * i - 0.23), (h + 0.19, 2 * i)])
        self.turn("optic", profile + [(7, G.BEAM)], c, "projector", "lamp", "apron", n=96)
        for i, (a, b, h, finish) in enumerate(
            [
                (24, 25.3, -4, "tin"),
                (25.3, 27, -2, "nylon"),
                (27, 30, -1, "steel"),
                (30, 33, -2, "seal"),
            ]
        ):
            self.turn(
                "bezel" + str(i),
                [(7, a), (h, a), (h - 0.55, b - 0.55), (h, b), (7, b)],
                c,
                finish,
                "bezel",
                "apron",
                n=96,
            )
        for i in (-1, 1):
            self.bolt(i * 41, 7, 30, 3.3, "apron", str(i))
        self.stamp(
            "ear",
            [(-14, -50), (-14, -27), (-4, G.ARC_Z), (4, G.ARC_Z), (14, -27), (14, -50)],
            -2,
            7,
            "steel",
            "lug",
            "apron",
        )
        self.bolt(0, -2, -34, 5, "ear", "return")
        self.turn(
            "feed",
            [(-90, 0), (-90, G.R), (90, G.R), (90, 0)],
            (0, 0, G.ARC_Z + G.R),
            "copper",
            "feed",
            axis=0,
        )
        for s in (-1, 1):
            self.turn(
                "boot" + str(s),
                [(s * 8, G.R), (s * 8, G.J), (s * 90, G.J), (s * 90, G.R)],
                (0, 0, G.ARC_Z + G.R),
                "sleeve",
                "boots",
                "feed",
                axis=0,
            )
            for i in range(6):
                u = s * (28 + 4 * i)
                self.turn(
                    "rib" + str((s, i)),
                    [
                        (u, G.J),
                        (u, 3.2),
                        (u + s * 0.6, 3.6),
                        (u + s * 2.5, 3.6),
                        (u + s * 3, 3.2),
                        (u + s * 3, G.J),
                    ],
                    (0, 0, G.ARC_Z + G.R),
                    "seal",
                    "boots",
                    "boot" + str(s),
                    axis=0,
                )
        self.turn(
            "boot centre",
            [(-8, G.R), (-8, G.J), (8, G.J), (8, G.R)],
            (0, 0, G.ARC_Z + G.R),
            "sleeve",
            "boots",
            "feed",
            axis=0,
        )
        self.sparks(G.ARC_Z, 1.0)

    def sleeve(self, name, side, aperture, steps):
        # The inner and outer surfaces share a single closed rim. Keep
        # the end wall triangulated when the cut stops being planar.
        angles = [
            math.radians(180 + aperture / 2 + (360 - aperture) * i / steps)
            for i in range(steps + 1)
        ]
        profile = [(u, True) for u in G.RINGS] + [(u, False) for u in reversed(G.RINGS)]
        spec = [(side, a, u, outer) for u, outer in profile for a in angles]
        self.jackets[name] = spec
        verts = [G.jacket_point(*q, 0.0, 1.0) for q in spec]
        faces = []
        width = steps + 1
        n = len(profile)
        for j in range(n):
            for i in range(steps):
                a = j * width + i
                b = (j + 1) % n * width + i
                faces.append((a, a + 1, b + 1, b))
        for k in (0, steps):
            for j in range(len(G.RINGS) - 1):
                a = j * width + k
                b = (n - 1 - j) * width + k
                faces.append((a, a + width, b - width, b))
        sleeve = self.mesh(name, verts, faces, "sleeve", "jacket", "conductor", smooth=1)
        # The two radial saw cuts are planes. Their normals must not
        # interpolate into the bore or the changing outside wall.
        for face in sleeve.data.polygons:
            if all(v % width == face.vertices[0] % width for v in face.vertices):
                face.use_smooth = False

    def loom(self):
        self.stage = "loom"
        self.panel("rail", -40, 40, -44, 45, 8, 10, 2, "enamel", "base")
        self.stamp(
            "tab",
            [
                (-G.EDGE, -8),
                (-G.EDGE, -4.4),
                (-0.9, -G.J),
                (0.9, -G.J),
                (G.EDGE, -4.4),
                (G.EDGE, -8),
            ],
            -2.4,
            2.4,
            "lug",
            "edge",
            "flange",
        )
        self.panel("flange", -9, 9, -19, -8, -2.4, 8, 0.8, "steel", "base", "rail")
        self.bolt(0, -2.4, -12, 2.1, "flange", "ground")
        self.turn(
            "conductor",
            [(-G.SPAN, 0), (-G.SPAN, G.R), (G.SPAN, G.R), (G.SPAN, 0)],
            (0, 0, 0),
            "copper",
            "wire",
            axis=0,
            n=96,
        )
        for s in (-1, 1):
            # Swap the section plane on a cut. The narrow inspection slot
            # retains most of the jacket when abrasion is the subject.
            for prefix, aperture, steps in (("cut", 120, 64), ("cover", 45, 84)):
                self.sleeve(prefix + str(s), s, aperture, steps)
            self.turn(
                "tail" + str(s),
                [
                    (s * G.SPAN, 0),
                    (s * G.SPAN, G.J),
                    (s * (G.SPAN + 2), G.J),
                    (s * 29, G.J),
                    (s * 29, 0),
                ],
                (0, 0, 0),
                "sleeve",
                "tails",
                "conductor",
                axis=0,
            )
        # Scrape trails and red swarf left on the front of the stamped tab.
        rng = random.Random(204)
        for i in range(20):
            x = (
                (-0.84 + 0.34 * (i % 6))
                + rng.uniform(-0.082, 0.082)
                + 0.16 * math.sin(4 * (i // 6))
            )
            z = -2.72 - (i // 6) * 0.39 + rng.uniform(-0.103, 0.103)
            w = 0.16 if i % 3 == 0 else rng.uniform(0.037, 0.096)
            h = 0.032 if i % 3 == 0 else rng.uniform(0.041, 0.085)
            poly = [(-w, -h), (w * 0.85, -h * 0.45), (w, h), (-w * 0.73, h * 0.22)]
            chip = self.stamp(
                "scuff" + str(i),
                poly,
                -0.065,
                0,
                "scar" if i % 3 == 0 else "dust",
                "residue",
                "tab",
            )
            chip.location = (x * G.MM, -2.4 * G.MM, z * G.MM)
            chip.rotation_euler.y = rng.uniform(-0.37, 0.12)
            chip["formed"] = 0.025 + 0.024 * i
        self.sparks(-G.J, 0.16)

    def holder(self):
        # Section through the front of the socket. The floor stops the
        # blades, brass jaws clamp each face, red cables leave the crimps.
        self.panel("socket", -13, 13, -16, -13, -2.5, 4.5, 0.67, "nylon", "holder")
        self.panel("backstop", -13, 13, -13, -3.8, 2.5, 4.5, 0.45, "enamel", "holder", "socket")
        self.panel("divider", -3.6, 3.6, -13, -5.1, -2.5, 2.5, 0.45, "nylon", "holder", "socket")
        for side in (-1, 1):
            k = str(side)
            x = side * G.BLADE_CENTRE
            a, b = sorted([10.13 * side, 13 * side])
            self.panel("wall" + k, a, b, -13, -5.1, -2.5, 2.5, 0.41, "nylon", "holder", "socket")
            for i, (y0, y1) in enumerate(((-1.12, -0.33), (0.33, 1.12))):
                jaw = "clip" + k + "_" + str(i)
                self.panel(
                    jaw, x - 1.95, x + 1.95, -13, -7.5, y0, y1, 0.37, "brass", "holder", "socket"
                )
                self.seats.append(("blade" + k, jaw))
            for j in range(2):
                h = -12.42 + 2.18 * j
                self.panel(
                    "crimp" + k + str(j),
                    x - 1.56,
                    x + 1.56,
                    h,
                    h + 0.72,
                    -1.44,
                    -1.12,
                    0.24,
                    "tin",
                    "holder",
                    "clip" + k + "_0",
                )
            self.seats.append(("blade" + k, "socket"))
            # Red insulated feed with a visible brass pin and strain relief.
            # Turn on the Y axis, then rotate onto Z in the cutaway.
            for name, lo, hi, r, finish, parent in [
                ("pin" + k, -17.3, -16, 1.41, "brass", "socket"),
                ("grommet" + k, -19, -17.3, 2.8, "seal", "pin" + k),
                ("lead" + k, -65, -19, G.J, "lead", "grommet" + k),
            ]:
                ob = self.turn(
                    name,
                    [
                        (lo, 0),
                        (lo, r - 0.12),
                        (lo + 0.19, r),
                        (hi - 0.19, r),
                        (hi, r - 0.12),
                        (hi, 0),
                    ],
                    (x, 0, 0),
                    finish,
                    "holder",
                    parent,
                )
                ob.rotation_euler.x = math.pi / 2
            # Tinned shunt runs from the clip down the exposed socket face.
            self.panel(
                "strap" + k,
                x - 1.1,
                x + 1.1,
                -15.8,
                -13.14,
                -2.72,
                -2.5,
                0.16,
                "brass",
                "holder",
                "socket",
            )
            self.panel(
                "land" + k,
                x - 1.12,
                x + 1.12,
                -12.76,
                -12.48,
                -1.57,
                -1.12,
                0.07,
                "brass",
                "holder",
                "clip" + k + "_0",
            )
        self.seats.append(("shell", "backstop"))

    def fuse(self):
        self.stage = "fuse"
        self.holder()
        self.panel("shell", -10, 10, -5.1, 7.4, 0.33, 2.5, 1.15, "blue", "fuse", "divider")
        self.panel("grip", -10.6, 10.6, 7.4, 8.95, -2.45, 2.5, 0.36, "blue", "fuse", "shell")
        # Molded channels and paired inspection bosses in the grip.
        for j in (-1, 1):
            x = j * 7.2
            self.panel(
                f"test port{j}",
                x - 1.22,
                x + 1.22,
                7.66,
                8.63,
                -2.52,
                -2.45,
                0.29,
                "seal",
                "fuse",
                "grip",
            )
            self.panel(
                f"probe pad{j}",
                x - 0.89,
                x + 0.89,
                7.86,
                8.43,
                -2.60,
                -2.52,
                0.14,
                "tin",
                "fuse",
                f"test port{j}",
            )
            self.panel(
                f"shoulder{j}",
                x - 0.82,
                x + 0.82,
                5.88,
                7.25,
                -1.46,
                -0.33,
                0.21,
                "blue",
                "fuse",
                "blade" + str(j),
            )
        self.panel("window", -4.6, 4.6, -4.8, 6.85, 0.29, 0.33, 0.51, "nylon", "fuse", "shell")
        for s in (-1, 1):
            a = G.NECK
            # Stamped parallel contacts with a lead-in chamfer, shoulders and two exposed test pads.
            blade = [
                (a, -12.2),
                (a + 0.58, -13),
                (9.11, -13),
                (9.7, -12.2),
                (9.7, -4.9),
                (9.25, -4.45),
                (9.25, 4.6),
                (8.1, 5.75),
                (8.1, 7.2),
                (6.35, 7.2),
                (6.35, 5.75),
                (a, 4.25),
            ]
            self.stamp(
                "blade" + str(s),
                [(s * x, z) for x, z in blade],
                -0.33,
                0.33,
                "tin",
                "fuse",
                "shell",
            )
            lo, hi = sorted((s * 8.35, s * 9.82))
            self.panel(
                "cheek" + str(s),
                lo,
                hi,
                -4.7,
                7.36,
                -2.42,
                -0.33,
                0.42,
                "blue",
                "fuse",
                "blade" + str(s),
            )
            for j in range(5):
                z = -2.8 + 1.69 * j
                self.panel(
                    "grip rib" + str((s, j)),
                    lo + 0.19,
                    hi - 0.19,
                    z,
                    z + 0.7,
                    -2.67,
                    -2.42,
                    0.2,
                    "blue",
                    "fuse",
                    "cheek" + str(s),
                )
            # A flat serpentine stamping. Only the inner tips retreat during rupture.
            profile = [
                (a, 2.4),
                (3.16, 2.4),
                (2.79, 2.27),
                (1.52, 0.53),
                (1.19, 0.31),
                (0, 0.165),
                (0, -0.165),
                (1.47, -0.37),
                (1.92, -0.24),
                (3.29, 1.47),
                (a, 1.47),
            ]
            o = self.stamp(
                "link" + str(s),
                [(s * x, z) for x, z in profile],
                -0.25,
                0.25,
                "hot",
                "link",
                "blade" + str(s),
            )
            o["tip_sign"] = s

    def build(self):
        self.lamp()
        self.loom()
        self.fuse()
        return self


def emission(parts, key):
    return parts.mats[key].node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]


def pose(parts, st):
    for stage, objects in parts.sets.items():
        for o in objects:
            hide = stage != st["set"] or (o["part"].find("plasma") >= 0 and st["sparks"] < 0.025)
            if stage == "loom" and "formed" in o:
                hide |= st["wear"] < o["formed"]
            if stage == "lamp" and o.name == "boot centre":
                hide |= not st["segment"].startswith("B")
            if stage == "loom" and o.name.startswith(("cut", "cover")):
                hide |= o.name.startswith("cover") != (st["part"]["name"] == "jacket")
            if o.hide_render != hide:
                o.hide_render = hide
    if st["set"] == "lamp":
        # The replay shows the intact feed first. Rest its jacket on the lip.
        for ob in parts.groups["feed"] + parts.groups["boots"]:
            ob.location.z = (G.J - G.R) * G.MM if st["segment"].startswith("B") else 0.0
    emission(parts, "projector").default_value = 4.6 * st["lamp"]
    parts.mats["sleeve"].node_tree.nodes["barrier"].inputs[1].default_value = (
        G.BARRIER_GAIN * st["barrier"]
    )
    glow = st["link_light"]
    emission(parts, "hot").default_value = G.HOT_GAIN * glow
    # Suppress reflected white from the softbox as the bridge incandesces.
    parts.mats["hot"].node_tree.nodes["bridge tint"].inputs[0].default_value = glow
    for m in ("copper", "lug"):
        nodes = parts.mats[m].node_tree.nodes
        copper = m == "copper"
        nodes["gain"].inputs[1].default_value = st["flow"] if copper else st["bypass"] * st["flow"]
        # Both paths share a phase at the point of contact. Show more
        # charge per pulse during the surge, even on a dim phone screen.
        nodes["phase"].inputs[1].default_value = -12 * st["t"] - (0 if copper else 1.8 * G.J)
        nodes["band"].inputs[1].default_value = 0.56 - 0.62 * max(0, st["flow"] - 1)
        nodes["heat"].inputs[1].default_value = G.CORE_GAIN * st["heat"] if copper else 0
        if st["heat"] > 0 and copper:
            nodes["band"].inputs[1].default_value = 0.27
            nodes["contrast"].inputs[1].default_value = (0.19, 0.028, 0.002, 1)
        elif copper:
            nodes["contrast"].inputs[1].default_value = (*FINISHES["copper"][0], 1)
        if copper:
            nodes["diversion"].inputs[1].default_value = 0.0007 if st["bypass"] > 0.15 else 1
    for o in parts.groups["arc"]:
        k = st["sparks"] * (1 + 0.09 * math.sin(st["phase"] * math.tau * 0.65 + o["index"]))
        o.scale = (k, k, k)
    if st["set"] == "loom":
        for name in ("wire", "tails", "jacket"):
            for o in parts.groups[name]:
                o.location = (st["offset"] * G.MM, 0, (st["clearance"] - G.J + G.R) * G.MM)
        for s in (-1, 1):
            prefix = "cover" if st["part"]["name"] == "jacket" else "cut"
            ob = parts.items[prefix + str(s)]
            import numpy as np

            verts = np.array(
                [
                    G.jacket_point(*q, st["wear"], st["clearance"], st["released"])
                    for q in parts.jackets[ob.name]
                ],
                dtype=np.float32,
            )
            ob.data.vertices.foreach_set("co", (verts * G.MM).ravel())
            ob.data.update()
            # The tail's first outer ring follows the same wall thickness.
            # Its second ring restores the round profile beyond the tab.
            tail = parts.items["tail" + str(s)]
            for i in range(64):
                q = G.jacket_point(s, math.tau * i / 64, 1.0, True, 0.0, st["clearance"])
                tail.data.vertices[i + 1].co = Vector(q) * G.MM
            tail.data.update()
    if st["set"] == "fuse":
        for o in parts.groups["link"]:
            # Heat draws the centre into a narrow sagging bridge. It stays
            # electrically continuous until the two tips separate.
            for i in (5, 6, 16, 17):
                tip = o.data.vertices[i].co
                tip.x = o["tip_sign"] * st["gap"] * 0.5 * G.MM
                soft = st["neck"] * (1 - st["gap"] / 1.8)
                tip.z = ((1 if i % 11 == 5 else -1) * (0.165 - 0.116 * soft) - 0.75 * soft) * G.MM
            o.data.update()
