"""EP.72 surface detail in object space. All distances are in metres."""

import math

from benchmarks.realism import look as RL

from . import fuse_finish as F


class Surface(RL._NT):
    """Keep the new nodes separate from the renderer's animated controls."""

    def n(self, kind, **inputs):
        node = super().n(kind, **inputs)
        node.name = "ep72 " + node.name
        return node

    def __init__(self, mt):
        super().__init__(mt)
        self.co = self.n("ShaderNodeTexCoord").outputs["Object"]

    def axes(self):
        xyz = self.n("ShaderNodeSeparateXYZ")
        self.link(self.co, xyz.inputs[0])
        return xyz.outputs

    def noise(self, frequency, detail):
        mp = self.n("ShaderNodeMapping")
        mp.vector_type = "POINT"
        mp.inputs["Location"].default_value = F.OFFSET
        mp.inputs["Scale"].default_value = frequency
        self.link(self.co, mp.inputs["Vector"])
        field = self.n("ShaderNodeTexNoise", Scale=1.0, Detail=detail)
        self.link(mp.outputs["Vector"], field.inputs["Vector"])
        return self.smooth(field.outputs["Fac"], 0.30, 0.70)

    def scale(self, rgb, factor):
        mul = self.n("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        self.link(rgb, mul.inputs[0])
        self.link(factor, mul.inputs["Scale"])
        return mul.outputs["Vector"]

    def filter_rgb(self, source, label):
        mul = self.n("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        mul.name = "ep72 " + label
        self.link(source, mul.inputs[0])
        mul.inputs[1].default_value = (1, 1, 1)
        return mul.outputs["Vector"]

    def remap(self, x, lo, hi):
        return self.math("MULTIPLY_ADD", x, hi - lo, lo)

    def mix(self, fac, a, b):
        mix = self.n("ShaderNodeMixRGB")
        self.link(fac, mix.inputs[0])
        for socket, source in ((mix.inputs[1], a), (mix.inputs[2], b)):
            if isinstance(source, tuple):
                socket.default_value = (*source, 1)
            else:
                self.link(source, socket)
        return mix.outputs[0]


def strands(t):
    # Object coordinates follow the harness. The lamp feed's axis is
    # offset from its origin, whereas the cutaway is centred on local X.
    x, y, z = t.axes()
    attr = t.n("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = "ep72_axis_z"
    angle = t.math("ARCTAN2", t.math("SUBTRACT", z, attr.outputs["Fac"]), y)
    twist = t.math("MULTIPLY_ADD", x, math.tau / 0.030, angle)
    h = t.math("ABSOLUTE", t.math("SINE", t.math("MULTIPLY", 6, twist)))
    groove = t.smooth(h, 0, 0.35)
    groove.node.name = "ep72 groove"
    return h, groove


def surface(name, mt, d):
    t, bsdf = Surface(mt), RL._principled(mt)
    meso = t.noise((d["meso"],) * 3, 2)
    meso.node.name = "ep72 meso"
    grain_detail = 0 if name in F.SINGLE_OCTAVE else 1
    grain = t.noise(d["grain"], grain_detail) if d["grain"] else None
    if grain is not None:
        grain.node.name = "ep72 grain"
    height = grain if grain is not None else meso
    colour = t.source(bsdf.inputs["Base Color"])
    rough = bsdf.inputs["Roughness"].default_value
    for signal, amplitude in zip((meso, grain), d["rough"]):
        if signal is not None:
            rough = t.math("ADD", rough, t.remap(signal, -amplitude, amplitude))
    if d["tone"]:
        colour = t.scale(colour, t.remap(meso, *d["tone"]))
    if name == "copper":
        h, groove = strands(t)
        height = t.math("MULTIPLY_ADD", grain, 0.08, h)
        colour = t.mix(t.math("MULTIPLY", meso, 0.30), colour, (0.20, 0.075, 0.028))
        colour = t.scale(colour, t.remap(groove, 0.45, 1.0))
    elif name == "steel":
        # Same rolled steel, with a darker finish on the washer face.
        washer = t.n("ShaderNodeAttribute")
        washer.attribute_type = "OBJECT"
        washer.attribute_name = "ep72_washer"
        colour = t.scale(colour, t.remap(washer.outputs["Fac"], 1, 0.62))
    elif name == "hot":
        colour = t.filter_rgb(colour, "reflection")
    elif name == "lug":
        polished = t.smooth(t.axes()["Z"], -0.0034, -0.0024)
        rough = t.math("MULTIPLY_ADD", polished, -0.14, rough)
        colour = t.scale(colour, t.remap(polished, 1, 1.08))
    elif name == "lacquer":
        depth = t.math("MULTIPLY", t.axes()["Z"], -1)
        dust = t.math("MULTIPLY", t.smooth(depth, 0.060, 0.150), meso)
        colour = t.mix(t.math("MULTIPLY", dust, 0.22), colour, (0.20, 0.17, 0.13))
    t.link(colour, bsdf.inputs["Base Color"])
    rough = t.math("MINIMUM", t.math("MAXIMUM", rough, 0.04), 0.95)
    t.link(rough, bsdf.inputs["Roughness"])
    strength, distance = d["bump"]
    bump = t.n("ShaderNodeBump", Strength=strength, Distance=distance)
    t.link(height, bump.inputs["Height"])
    t.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if name == "lacquer":
        t.link(bump.outputs["Normal"], bsdf.inputs["Coat Normal"])


def dress(parts):
    for key, ob in parts.items.items():
        if key.startswith("washer"):
            ob["ep72_washer"] = 1.0
    done = {}
    for name, mt in parts.mats.items():
        if mt.get("realism_wear"):
            continue
        if name in ("projector", "recess", "dust", "scar"):
            # Intentionally smooth. Suppress automatic scratches and
            # report no surface wear on these four materials.
            mt["realism_wear"] = "ep72_plain"
            done[mt.name] = None
        if name in F.DETAIL:
            surface(name, mt, F.DETAIL[name])
            mt["realism_wear"] = "ep72"
            done[mt.name] = "ep72"
    emission_tint(parts)
    return done


def emission_tint(parts):
    """Modulate the colour after the existing circuit controls, in linear light."""
    for name in ("projector", "hot", "copper", "lug"):
        mt = parts.mats[name]
        nodes = mt.node_tree.nodes
        if nodes.get("ep72 radiance"):
            continue
        t = Surface(mt)
        socket = RL._principled(mt).inputs["Emission Color"]
        source = t.source(socket)
        if name == "projector":
            x, _, z = t.axes()
            dz = t.math("SUBTRACT", z, 0.033)
            radius = t.math("SQRT", t.math("MULTIPLY_ADD", x, x, t.math("MULTIPLY", dz, dz)))
            result = t.scale(source, t.remap(t.smooth(radius, 0, 0.024), 1.0, 0.22))
        elif name == "hot":
            x = t.math("ABSOLUTE", t.axes()["X"])
            cool = t.smooth(x, 0.0006, 0.0045)

            # Convert the existing warm colour into a hotter centre
            # and cooler shoulders without changing its socket default.
            def gain(rgb, current=tuple(socket.default_value)):
                return tuple(v / base for v, base in zip(rgb, current))

            tint = t.mix(cool, gain((1, 0.16, 0.012)), gain((0.30, 0.015, 0.001)))
            mul = t.n("ShaderNodeVectorMath")
            mul.operation = "MULTIPLY"
            t.link(source, mul.inputs[0])
            t.link(tint, mul.inputs[1])
            meso = nodes["ep72 meso"].outputs["Result"]
            grain = nodes["ep72 grain"].outputs["Result"]
            texture = t.math("ADD", t.math("MULTIPLY", meso, 0.55), t.math("MULTIPLY", grain, 0.45))
            shade = t.remap(t.smooth(texture, 0.30, 0.70), 0.65, 1.0)
            result = t.scale(t.filter_rgb(mul.outputs["Vector"], "incandescence"), shade)
        else:
            wave = nodes["wave"].outputs[0]
            profile = t.smooth(wave, nodes["band"].inputs[1].default_value, 1.0)
            profile.node.name = "ep72 profile"
            soft = t.remap(profile, 0.12, 1.0)
            if name == "copper":
                groove = nodes["ep72 groove"].outputs["Result"]
                glow = t.remap(groove, 0.28, 1.0)
                stripe = nodes["stripe"].outputs[0]
                envelope = t.math("MULTIPLY_ADD", stripe, t.math("SUBTRACT", soft, 1), 1)
                factor = t.math("MULTIPLY", envelope, glow)
            else:
                meso = nodes["ep72 meso"].outputs["Result"]
                factor = t.math("MULTIPLY", soft, t.remap(meso, 0.85, 1.0))
            result = t.scale(source, factor)
        result.node.name = "ep72 radiance"
        t.link(result, socket)


def sync_colours(parts):
    """Copy the current pose's thresholds after every placement, including subframes."""
    for name in ("copper", "lug"):
        nodes = parts.mats[name].node_tree.nodes
        edge = nodes["band"].inputs[1].default_value
        nodes["ep72 profile"].inputs["From Min"].default_value = edge
    nodes = parts.mats["hot"].node_tree.nodes
    reflection, emission = F.link_colours(nodes["bridge tint"].inputs[0].default_value)
    nodes["ep72 reflection"].inputs[1].default_value = reflection
    nodes["ep72 incandescence"].inputs[1].default_value = emission
