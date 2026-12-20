"""Realism upgrades for EP.70+ (owner, 2026-12-19): the numbers and the pure maths, with no Blender import so the tests can run them.

benchmarks/realism/look.py applies them in Blender. Four upgrades, each sized for a free GitHub Actions CPU runner at 16 samples with
OpenImageDenoise:

1. surface and geometry detail: a sub-millimetre bevel on convex sharp edges only (a bevel there only takes material away, so it
   can never make two parts touch that did not), and procedural wear on every Principled material: roughness variation, fine
   bump, oil/grime blotches and, on metal and paint, fine scratches. All in object coordinates, so the wear rides with the part.
2. light: the pinned Poly Haven workshop HDRI (autoshop_01, CC0; EP.59's) lights the set; what the camera sees of it is dimmed
   separately, so the parts stand out from the background; a rim light behind the subject, kept opposite the camera every frame.
3. camera: depth of field set from the hero part's depth (auto_fstop), motion blur on whatever moved since the last frame, and a
   slow organic drift (organic_offset: a few tenths of a degree, the same at a time t in every shard and every re-render).
4. compositor: AgX look, bloom on the speculars only (a high threshold), a gentle vignette from the image's own coordinates.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

COC_MM = 0.03                       # circle of confusion for the 36 mm-wide sensor the renderers use (lf02_moon.common.apply_cam)
FSTOP_RANGE = (1.8, 22.0)


@dataclass(frozen=True)
class Realism:
    """One episode's settings. Every field at its default is the tested look; off() turns everything off (a renderer's 'before')."""
    # 1. surface and geometry
    bevel_mm: float = 0.6                    # bevel width in world millimetres (convex sharp edges only)
    bevel_angle_deg: float = 35.0            # an edge sharper than this (between its faces' normals) is bevelled
    bevel_segments: int = 2
    bevel_max_polys: int = 250_000           # a mesh bigger than this is left alone (cost)
    wear: float = 1.0                        # 0 turns the material wear off; 1 the tested strength
    wear_bump: bool = False                  # the fine bump: ~10 % render time (Cycles evaluates its noise 3x), barely visible at
                                             # 540x960 on EP.69's sets (mean 0.15-0.5 of 255 levels); for extreme macros only
    # 2. light
    world_light: float = 1.0                 # the HDRI's strength in what it lights
    world_seen: float = 0.6                  # ... and in what the camera sees of it directly (the background behind the parts)
    rim_w: float = 60.0                      # rim light power (W) at 1 m from the subject; scaled by distance squared
    rim_colour: tuple = (0.82, 0.89, 1.0)
    rim_elevation_deg: float = 28.0
    rim_side_deg: float = 32.0               # how far round from straight behind (to the picture's left: a rim on one edge)
    # 3. camera
    dof: bool = True
    dof_depth_k: float = 1.6                 # in focus: this many times the hero part's own depth
    motion_blur: bool = True
    shutter: float = 0.5                     # in frames (180 degrees)
    sharp_names: tuple = ("stud", "bolt", "nut", "screw", "rivet", "lug", "pin")   # never blurred (owner, 2026-12-19): small
                                             # fasteners on a spinning part stay readable; a renderer adds more with no_blur
    organic_deg: float = 0.18                # camera drift: peak rotation (degrees)
    organic_pos: float = 0.004               # ... and peak translation, as a share of the distance to the target
    organic_hz: float = 0.35                 # its main frequency
    # 4. compositor
    look: str = "AgX - Medium High Contrast"
    exposure: float = 0.0
    bloom: tuple = (1.6, 0.18, 0.45)         # threshold, strength, size: only the speculars bloom
    vignette: float = 0.22                   # darkening in the corners (0..1)
    vignette_start: float = 0.55             # radius (in the image's half-diagonals) where it begins
    tags: dict = field(default_factory=dict)

    tier: str = "FAST"
    samples: int = 0                        # zero keeps the renderer's choice
    still_samples: int = 0
    noise_threshold: float = 0.0
    fine_detail: float = 2.0
    key_w: float = 0.0
    key_size_min_m: float = 0.20

    def off(self) -> "Realism":
        return replace(self, tier="OFF", samples=0, still_samples=0, noise_threshold=0.0, key_w=0.0,
                       bevel_mm=0.0, wear=0.0, world_seen=self.world_light, rim_w=0.0, dof=False, motion_blur=False,
                       organic_deg=0.0, organic_pos=0.0, bloom=(1.0, 0.0, 0.5), vignette=0.0)


FAST = Realism()
FAST_SHARP = FAST.sharp_names

# Keep the machined edge's physical width. More segments smooth its highlight.
QUALITY = replace(FAST, tier="QUALITY", samples=64, still_samples=32, noise_threshold=0.005,
                  bevel_segments=4, bevel_max_polys=600_000, wear_bump=True, fine_detail=4.0,
                  world_light=0.90, world_seen=0.40, rim_w=75.0, key_w=95.0,
                  dof_depth_k=1.85, shutter=0.375, organic_deg=0.10, organic_pos=0.002,
                  exposure=-0.15, bloom=(2.0, 0.12, 0.40), vignette=0.16,
                  sharp_names=FAST_SHARP + ("marker", "index"))


def sample_budget(R: Realism, requested: int, size: tuple[int, int]) -> int:
    """Respect larger requests. Keep the requested preview dimensions."""
    return max(requested, R.samples if size[0] >= 1080 and size[1] >= 1920 else R.still_samples)


def quality_report(R: Realism, samples: int, size: tuple[int, int], noise: float) -> dict:
    """Audit the active sample settings against fixed floors, even after CLI overrides."""
    full = size[0] >= 1080 and size[1] >= 1920
    checks = {
        "tier": R.tier == "QUALITY",
        "sampling": samples >= sample_budget(QUALITY, 0, size) and 0 < noise <= 0.005001,
        "edges": R.bevel_mm > 0 and R.bevel_segments >= QUALITY.bevel_segments,
        "wear": R.wear > 0 and R.wear_bump and R.fine_detail >= QUALITY.fine_detail,
        "lighting": 0 < R.world_seen < R.world_light and R.key_w > 0 and R.rim_w > FAST.rim_w,
        "camera": R.dof and R.dof_depth_k >= FAST.dof_depth_k and R.motion_blur and 0 < R.shutter < FAST.shutter,
        "grade": R.look.startswith("AgX") and R.bloom[1] > 0 and R.vignette > 0,
    }
    return {"tier": R.tier, "quality": all(checks.values()), "below_quality": [k for k, ok in checks.items() if not ok],
            "samples": samples, "size": list(size), "delivery_size": full and size[0]*16 == size[1]*9,
            "noise_threshold": noise, "bevel_segments": R.bevel_segments, "wear_bump": R.wear_bump,
            "fine_detail": R.fine_detail, "world_light": R.world_light, "world_seen": R.world_seen,
            "rim_w": R.rim_w, "key_w": R.key_w, "dof_depth_k": R.dof_depth_k, "shutter": R.shutter,
            "exposure": R.exposure, "bloom": R.bloom, "vignette": R.vignette}



# ---------------------------------------------------------------- 1. materials: which wear a material gets

def classify(metallic: float, roughness: float, base_rgb, transmission: float = 0.0, emission: float = 0.0, alpha: float = 1.0,
             name: str = "") -> str | None:
    """'metal', 'rubber', 'paint' (painted, plastic, any other opaque dielectric) or None (glass, lamps, cut-outs, graphics,
    backdrops: left alone)."""
    low = name.lower()
    if any(k in low for k in ("backdrop", "graphic", "arrow", "glow", "spark", "fx", "glass", "decal", "text", "shadow", "section face",
                                "cut face", "cutaway")):
        return None
    if transmission > 0.5 or emission > 0.0 or alpha < 0.99:
        return None
    if metallic >= 0.5:
        return "metal"
    lum = 0.2126 * base_rgb[0] + 0.7152 * base_rgb[1] + 0.0722 * base_rgb[2]
    if any(k in low for k in ("rubber", "tyre", "tire", "hose", "boot", "seal", "grommet")) or (lum < 0.05 and roughness >= 0.55):
        return "rubber"
    return "paint"


@dataclass(frozen=True)
class Wear:
    """A kind's wear, as relative amounts (scaled by Realism.wear)."""
    rough_var: float          # roughness varies by +- this share of its own value
    detail_per_m: float       # the fine noise's frequency (per metre of the object's own coordinates)
    bump: float               # the fine bump's strength
    grime: float              # how much the large blotches darken the colour
    grime_per_m: float
    grime_rough: float        # ... and change the roughness there (oil: glossier, < 0; dust: rougher, > 0)
    scratches: float          # the scratches' strength (0: none)
    scratch_per_m: float


WEAR = {
    "metal": Wear(rough_var=0.30, detail_per_m=900.0, bump=0.04, grime=0.22, grime_per_m=9.0, grime_rough=-0.10,
                  scratches=0.45, scratch_per_m=60.0),
    "paint": Wear(rough_var=0.18, detail_per_m=700.0, bump=0.02, grime=0.12, grime_per_m=6.0, grime_rough=0.08,
                  scratches=0.25, scratch_per_m=45.0),
    "rubber": Wear(rough_var=0.12, detail_per_m=1400.0, bump=0.08, grime=0.0, grime_per_m=7.0, grime_rough=0.12,
                   scratches=0.0, scratch_per_m=0.0),
}
DUST_RGB = (0.20, 0.19, 0.17)   # rubber picks up light dust instead of dark oil


# ---------------------------------------------------------------- 1. bevel: which edges

def bevel_edge(face_angle_rad: float, convex: bool, angle_limit_deg: float) -> bool:
    """A convex edge sharper than the limit. Concave edges are never bevelled: a bevel there would fill the inner corner, where
    another part may sit."""
    return convex and face_angle_rad >= math.radians(angle_limit_deg)


def bevel_width_local(width_mm: float, world_scale: float, local_size: float) -> float:
    """The modifier's width (object units) for a world width; no more than 2 % of the object's own smallest size, so a thin part
    is not rounded away."""
    w = width_mm / 1000.0 / max(world_scale, 1e-9)
    return min(w, 0.02 * local_size) if local_size > 0 else w


# ---------------------------------------------------------------- 2. light

def rim_pose(cam_loc, target, up=(0.0, 0.0, 1.0), elevation_deg: float = 28.0, side_deg: float = 32.0, distance: float = 1.0):
    """Where the rim lamp stands: behind the target as seen from the camera, turned side_deg round (about up) and raised
    elevation_deg. Returns (location, direction it points: at the target)."""
    v = _sub(target, cam_loc)
    n = _norm(v)
    if n < 1e-9:
        return tuple(target), (0.0, 0.0, -1.0)
    back = _scale(v, 1.0 / n)                                    # from the camera through the target, on away from it
    b = _rot_about(back, _unit(up), math.radians(side_deg))
    h = _unit(_sub(b, _scale(up, _dot(b, up))))                  # its horizontal part
    if _norm(_sub(b, _scale(up, _dot(b, up)))) < 1e-6:           # looking straight down or up: any horizontal
        h = _unit(_cross(up, (1.0, 0.0, 0.0))) if abs(up[0]) < 0.9 else _unit(_cross(up, (0.0, 1.0, 0.0)))
    e = math.radians(elevation_deg)
    d = _unit(_add(_scale(h, math.cos(e)), _scale(_unit(up), math.sin(e))))
    loc = _add(target, _scale(d, distance))
    return loc, _scale(d, -1.0)


def rim_energy(watts_at_1m: float, distance: float) -> float:
    return watts_at_1m * distance * distance


# ---------------------------------------------------------------- 3. camera

def auto_fstop(lens_mm: float, distance_m: float, depth_m: float, k: float = 1.6, coc_mm: float = COC_MM) -> float:
    """The f-number whose depth of field is k times the hero part's depth at this distance (thin lens, distance well inside the
    hyperfocal: DoF = 2 N c u^2 / f^2). Clamped to FSTOP_RANGE: a macro still keeps the part sharp, a wide shot is not blurred."""
    u = max(distance_m, 1e-3) * 1000.0
    want = max(depth_m, 1e-4) * 1000.0 * k
    n = want * lens_mm ** 2 / (2.0 * coc_mm * u * u)
    return round(min(FSTOP_RANGE[1], max(FSTOP_RANGE[0], n)), 2)


def focus_depth(depth_along_view: float, size: float) -> float:
    """The depth to keep sharp: the hero's depth along the view, but at least half its largest size (a flat part facing the
    camera has no depth: EP.69's tab came out at f/1.8 with everything off its plane blurred)."""
    return max(depth_along_view, 0.5 * size)


def depth_of_field_m(fstop: float, lens_mm: float, distance_m: float, coc_mm: float = COC_MM) -> float:
    u = distance_m * 1000.0
    return 2.0 * fstop * coc_mm * u * u / lens_mm ** 2 / 1000.0


# three incommensurate partials per axis: a slow wander, never a shake
_PARTIALS = ((1.0, 1.0), (0.37, 1.71), (0.21, 2.93))


def organic_offset(t: float, seed: int = 0, deg: float = 0.18, pos: float = 0.004, hz: float = 0.35) -> dict:
    """The camera's drift at time t (seconds): pitch, yaw, roll in degrees and a translation (dx, dy, dz) as a share of the
    distance to the target, in the camera's own axes. A pure function of (t, seed): every shard renders the same path."""
    out = {}
    for i, key in enumerate(("pitch", "yaw", "roll", "dx", "dy", "dz")):
        s = 0.0
        for j, (amp, mul) in enumerate(_PARTIALS):
            ph = _phase(seed, i, j)
            s += amp * math.sin(2 * math.pi * hz * mul * (1.0 + 0.13 * i) * t + ph)
        s /= sum(a for a, _ in _PARTIALS)                         # |s| <= 1
        peak = deg * (0.45 if key == "roll" else 1.0) if i < 3 else pos * (0.5 if key == "dz" else 1.0)
        out[key] = s * peak
    return out


def organic_peak_rate(deg: float = 0.18, hz: float = 0.35) -> float:
    """The drift's highest angular speed (degrees per second): bounds how much it can smear a frame."""
    top = max(1.0 + 0.13 * i for i in range(3))
    return deg * 2 * math.pi * hz * top * sum(a * m for a, m in _PARTIALS) / sum(a for a, _ in _PARTIALS)


def blur_neighbour(f: int, segment_of, first: int = 0, last: int | None = None) -> tuple[int, int]:
    """The frames motion blur reads the motion from: f-1 and f+1, but never across a cut (another segment): there the frame itself."""
    prev = f - 1 if f - 1 >= first and segment_of(f - 1) == segment_of(f) else f
    nxt = f + 1 if (last is None or f + 1 <= last) and segment_of(f + 1) == segment_of(f) else f
    return prev, nxt


def is_sharp_name(name: str, words=FAST_SHARP) -> bool:
    """A fastener by its name's words ("Corner stud 3", "Lug nut", "slide-pin bolt"; plural too; not "plug" or "donut")."""
    toks = [t for t in re.split(r"[^a-z]+", name.lower()) if t]
    return any(t == w or t == w + "s" or t == w + "es" for t in toks for w in words)


# ---------------------------------------------------------------- the rule: every renderer from EP.70 on uses this module

# the episode folders that existed when the rule came in (EP.69 and before, 2026-12-19): their still checks are not held to it
LEGACY_DIRS = frozenset("""abs_brake air_brake airbag attenuator_truck bascule_bridge belt_limiter bird_strike black_box blade_lifter
brake_squeal brake_vanes bridge_ice buffer_stop cable_barrier can_opener car_tower carrier_wire coaster_brakes crumple_zone doorhandle
elevator_safety elk_test esc_stability following frit fuel_breakaway guardrail_end headrest hydrolock hydroplaning identity ignition
launch_deluge lf02_moon longform manhole_blast moose mud_flaps musical_road parking_pawl pedal plane_lightning radiator_cap
reentry_shield road_safety road_zipper rock_net roller_barrier rollover runway_emas safer_barrier sand_barrels security_bollard
ship_dolphin side_pole small_overlap snowmelt_road space_shield speed_bump speed_energy spike_strip submersible_bridge swivel_bridge
tempered_glass tire_blowout trailer_sway truck_net tuned_damper tyre_hairs underride voice wedge_barrier wheel_off wide_turn""".split())


def episode_dir(renderer_path: str) -> str:
    parts = [p for p in re.split(r"[\\/]+", renderer_path) if p]
    return parts[parts.index("benchmarks") + 1] if "benchmarks" in parts[:-1] else (parts[-2] if len(parts) > 1 else "")


def realism_rule(renderer_path: str, realism: dict | None) -> dict:
    """The still check's realism gate: a renderer outside LEGACY_DIRS must have built its scene with look.upgrade()
    (still_check reports it as realism.on)."""
    d = episode_dir(renderer_path)
    if d in LEGACY_DIRS:
        return {"status": "SKIP", "note": "made before EP.70", "problems": []}
    if realism and realism.get("on"):
        return {"status": "PASS", "problems": []}
    return {"status": "FAIL", "problems": [(f"{d}: the scene was built without benchmarks/realism (look.upgrade in build(); "
                                            "docs/realism-upgrades.md)")]}


# ---------------------------------------------------------------- 4. compositor

def vignette_gain(r: float, amount: float, start: float) -> float:
    """The picture's brightness at radius r (0 at the centre, 1 at a corner): 1 inside start, falling smoothly to 1 - amount."""
    if amount <= 0 or r <= start:
        return 1.0
    u = min(1.0, (r - start) / max(1e-6, 1.0 - start))
    return 1.0 - amount * u * u * (3 - 2 * u)


# ---------------------------------------------------------------- small vector helpers (no mathutils here)

def _phase(seed: int, i: int, j: int) -> float:
    x = math.sin((seed + 1) * 12.9898 + i * 78.233 + j * 37.719) * 43758.5453
    return (x - math.floor(x)) * 2 * math.pi


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _scale(a, k):
    return tuple(x * k for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _norm(a)
    return _scale(a, 1.0 / n) if n > 1e-12 else tuple(a)


def _rot_about(v, k, ang):
    """Rodrigues: v turned ang radians about the unit axis k."""
    c, s = math.cos(ang), math.sin(ang)
    return _add(_add(_scale(v, c), _scale(_cross(k, v), s)), _scale(k, _dot(k, v) * (1 - c)))
