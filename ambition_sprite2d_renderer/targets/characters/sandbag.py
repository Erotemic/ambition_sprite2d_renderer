#!/usr/bin/env python3
"""Sandbag target for the Ambition 2D sprite renderer.

Sandbag now participates in the shared adapter/YAML pipeline while keeping the
old sparse tack-on renderer for compatibility.  The sparse target still emits
idle/hit/death and two alternate brutality deaths, but the adapter can render the standard character
rows and a handful of extended review rows so new dummy/variant characters can
share the same sheet generation code as robot, goblin, and boss.

Invoked through the parent CLI:

    python -m ambition_sprite2d_renderer render sandbag
    python -m ambition_sprite2d_renderer render-publish sandbag

The old ``render``/``install`` commands remain as a stable compatibility shim.
"""

from __future__ import annotations

INSPECTION = {"concept": "training_dummy", "identity_kind": "unnamed_archetype", "visual_family": "training_equipment"}

import math
import random
from dataclasses import asdict, dataclass
from functools import lru_cache

from ...profiling import profile
from ...authoring import rigdoc, shape_rig
from ...authoring.rig import smoothstep, lerp
from ...authoring.actor_contract import write_actor_contract_for_tackon
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.animation_vocab import (
    DEFAULT_ADVANCED_TIMINGS,
    FULL_PLAYER_ANIMATION_ORDER,
    ordered_subset,
)
from ambition_sprite2d_renderer.core.draw import blending_draw, hex_rgba
from ...core.curves import bezier_segments
from ...authoring.generator import CharacterGenerator
from ...authoring.portrait import (
    PortraitClip,
    render_canonical_portrait,
    write_portrait_sheet,
)
from ...registry import CharacterJob
from pathlib import Path
from typing import Dict, List, Tuple

ACTOR_METADATA = {
    "actor": {"character_id": "sandbag", "display_name": "Sandbag"},
    "body": {
        "body_plan": "TrainingDummy",
        "body_kind": "Standard",
        "mass_class": "Static",
        "traits": ["training", "dummy"],
    },
    "capabilities": {
        "traversal": {
            "walk": False,
            "jump": None,
            "climb": None,
            "fly": None,
            "swim": None,
            "crawl": None,
            "use_lifts": None,
            "door_access": [],
        },
        "interactions": {"talk": None, "trade": None, "carry": None, "open_doors": []},
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "sandbag_punch"},
    "visual": {"default_pose": "idle"},
    "tags": ["training", "dummy"],
    "sockets": {
        "center": {"source": "explicit.profile.dummy", "point": {"x": 64.0, "y": 64.0}},
        "top": {"source": "explicit.profile.dummy", "point": {"x": 64.0, "y": 18.0}},
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "damage.hit": {"animation": "hit", "events": []},
    },
}


try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
except ImportError as ex:  # pragma: no cover
    raise SystemExit(
        "This generator needs Pillow. Install with: python -m pip install pillow"
    ) from ex

RGBA = Tuple[int, int, int, int]

FRAME_W = 128
FRAME_H = 128
LABEL_W = 100
SCALE = 4
SHRED_FRAMES, SHRED_FRAME_MS = 30, 40


@dataclass(frozen=True)
class SandbagSpec:
    target: str = "sandbag"
    seed: int = 0
    archetype: str = "training_dummy"
    variant: str = "classic"
    palette_name: str = "pale_cloth"

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


ADAPTER_ANIMATIONS: Dict[str, Dict[str, int]] = {
    "idle": {"frames": 6, "duration_ms": 120},
    "walk": {"frames": 8, "duration_ms": 105},
    "run": {"frames": 8, "duration_ms": 82},
    "jump": {"frames": 6, "duration_ms": 95},
    "fall": {"frames": 6, "duration_ms": 95},
    "slash": {"frames": 6, "duration_ms": 82},
    "hit": {"frames": 4, "duration_ms": 75},
    "death": {"frames": 7, "duration_ms": 112},
    "death_brutality": {"frames": 14, "duration_ms": 56},
    "death_brutality_shred": {"frames": SHRED_FRAMES, "duration_ms": SHRED_FRAME_MS},
    "blink_out": {"frames": 6, "duration_ms": 62},
    "blink_in": {"frames": 6, "duration_ms": 62},
    "dash": {"frames": 6, "duration_ms": 70},
    "crouch": {"frames": 5, "duration_ms": 95},
    "wall_slide": {"frames": 6, "duration_ms": 96},
    "wall_jump": {"frames": 6, "duration_ms": 86},
    "ledge_grab": {"frames": 6, "duration_ms": 105},
    "climb": {"frames": 8, "duration_ms": 100},
    "swim": {"frames": 8, "duration_ms": 105},
    "interact": {"frames": 6, "duration_ms": 90},
    "talk": {"frames": 8, "duration_ms": 110},
    "block": {"frames": 6, "duration_ms": 85},
    **DEFAULT_ADVANCED_TIMINGS,
}

# Native rows for the sparse tack-on output. Do not pad with walk/run/etc. —
# CharacterSheetSpec maps missing rows to idle on demand at runtime.
SANDBAG_ROWS: List[Tuple[str, int, int]] = [
    ("idle", 6, 120),
    ("hit", 4, 75),
    ("death", 7, 112),
    ("death_brutality", 14, 56),
    ("death_brutality_shred", SHRED_FRAMES, SHRED_FRAME_MS),
]


def _s(v: float) -> int:
    return int(round(v * SCALE))


def _box(x1: float, y1: float, x2: float, y2: float) -> Tuple[int, int, int, int]:
    return (_s(x1), _s(y1), _s(x2), _s(y2))


def _font(size: int = 12):
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _draw_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    *,
    scale_y: float = 1.0,
    expression: str = "normal",
) -> None:
    """Short embroidered eyes, still the entire face of the training bag."""
    dark = hex_rgba("302b27")
    thread = hex_rgba("6e5d49")
    if expression == "x":
        for dx in (-3.5, 3.5):
            draw.line(_box(cx - dx, cy - 3.5, cx + dx, cy + 3.5),
                      fill=dark, width=_s(1.8))
    elif expression == "sleepy":
        draw.line(_box(cx - 3.7, cy, cx + 3.7, cy + 0.8),
                  fill=dark, width=_s(1.8))
    elif expression == "squint":
        draw.arc(_box(cx - 3.8, cy - 3.8, cx + 3.8, cy + 4.0),
                 18, 162, fill=dark, width=_s(1.8))
    else:
        draw.ellipse(_box(cx - 3.6, cy - 7.9 * scale_y,
                          cx + 3.6, cy + 7.9 * scale_y), fill=dark)
        # A narrow thread sheen rather than a large white pupil.
        draw.arc(_box(cx - 2.3, cy - 6.5 * scale_y,
                      cx + 2.1, cy + 3.4 * scale_y),
                 130, 265, fill=thread, width=_s(0.8))
        draw.ellipse(_box(cx - 1.7, cy - 5.4 * scale_y,
                          cx - 0.4, cy - 3.6 * scale_y),
                     fill=hex_rgba("d7c9a8"))


def _tone(tint: float):
    def tone(rgb: Tuple[int, int, int], alpha: int = 255) -> RGBA:
        return tuple(max(0, min(255, int(v * tint))) for v in rgb) + (alpha,)

    return tone


def _paint_sack(draw, cx: float, cy: float, sx: float, sy: float, tint: float) -> None:
    """A tall canvas training bag, with a sewn-on reinforced boot.

    All panels, seams and repairs are painted in the same squash/stretch
    space. The perimeter is one continuous outline: the crown and boot
    follow the outer cloth rather than floating in front of it.
    """
    tone = _tone(tint)
    ink = tone((75, 65, 53))
    cloth = tone((234, 225, 200))
    light = tone((247, 239, 218))
    shade = tone((205, 190, 157))
    seam = tone((157, 140, 110))
    binding = tone((100, 130, 124))
    binding_dark = tone((62, 91, 87))
    binding_light = tone((143, 166, 151))

    def pixel(p):
        return (_s(cx + p[0] * sx), _s(cy + p[1] * sy))

    def path(start, *segments):
        return bezier_segments(start, segments, samples=12)

    def fill(points, color):
        draw.polygon([pixel(p) for p in points], fill=color)

    def line(points, color, width=1.0):
        draw.line([pixel(p) for p in points], fill=color, width=_s(width), joint="curve")

    # Retain the original narrow upright proportions (44 by 76 logical
    # units, plus its outline). The mild asymmetry comes from fabric tension.
    top = path((-18.5, -27), ((-19, -35), (-9, -39.5), (1, -39.5)),
               ((12, -39.5), (19, -35), (19.5, -27)))
    right = path(top[-1], ((22, -13), (21.5, 11), (20.5, 25)))
    base = path(right[-1], ((20, 35), (11, 39), (1, 39)),
                ((-11, 39), (-19.5, 35), (-20.5, 25)))
    left = path(base[-1], ((-23, 11), (-22, -15), top[0]))
    contour = top + right[1:] + base[1:] + left[1:]
    fill(contour, cloth)

    crown_seam = path(top[0], ((-8, -23.5), (8, -22), top[-1]))
    fill(top + crown_seam[::-1], light)
    line(crown_seam, seam, 1.15)
    # Broad side plane and sparse tension folds (no detached shading arcs).
    side_inner = path(right[-1], ((11, 18), (16, -9), (12, -24.8)),
                      ((15, -25.7), (17, -26.5), top[-1]))
    fill(right + side_inner, shade)
    line(path((12, -23), ((14, -8), (13.5, 10), (14.5, 23))), seam, 0.85)
    fill(path((-16, -20), ((-19, -5), (-17, 13), (-14, 20)),
              ((-10, 7), (-10, -9), (-13, -20)),
              ((-14, -22), (-15, -22), (-16, -20))), light)
    line(path((-17, 18), ((-14, 20), (-12, 21), (-10, 21))), seam, 0.9)
    line(path((10, 19), ((12, 21), (16, 21), (17.5, 19))), seam, 0.9)

    # A contrasting canvas boot around the bottom, not a detached disc.
    boot_seam = path(base[-1], ((-9, 27.5), (9, 27.5), base[0]))
    fill(base + boot_seam, binding)
    boot_side = path((12, 26.9), ((11.5, 32), (10.7, 36), (8, 38.4)),
                     ((16, 37.2), (20, 32), base[0]),
                     ((18, 25.7), (15, 26.5), (12, 26.9)))
    fill(boot_side, binding_dark)
    line(boot_seam, ink, 1.25)
    for x in (-15, -10, -5, 0, 5, 10, 15):
        y = 28.8 - 0.0068 * x * x
        line(((x - 1.2, y + 2), (x + 1.2, y + 2)), binding_light, 0.85)

    # A single fabric repair and the staggered saddle stitch identify the bag
    # without cluttering the blank face or changing its iconic silhouette.
    patch = [(-15.5, 9), (-8.2, 7.8), (-7.0, 16), (-14.4, 17.5)]
    fill(patch, tone((184, 157, 116)))
    line(patch + patch[:1], seam, 0.8)
    for x, y in ((-15.0, 10.5), (-14.5, 15.5), (-8.2, 10), (-7.7, 14.9)):
        line(((x - 1.1, y + 0.3), (x + 1.1, y - 0.3)), ink, 0.8)
    for y in (-16, -10, -4, 2, 8, 14):
        x = 13.2 + 0.0019 * y * y
        line(((x - 1.25, y - 0.5), (x + 1.25, y + 0.5)), seam, 0.85)
    for x in (-13, -8, -3, 2, 7, 12):
        y = -25.9 - 0.006 * x * x
        line(((x - 0.9, y - 1), (x + 0.7, y + 0.5)), seam, 0.75)
    line(contour, ink, 1.5)


def _paint_strap(draw, strap_x: float, strap_y: float, tint: float) -> None:
    """Short folded carry webbing, attached at its upper sewn end."""
    tone = _tone(tint)
    ink = tone((52, 69, 65))
    dark = tone((70, 100, 93))
    light = tone((135, 159, 142))
    stitch = tone((203, 209, 175))
    # The tapered tab is much shorter than the old pale vertical cap flap.
    # Its pivot sits inside the stitched attachment, not on a free edge.
    draw.rounded_rectangle(_box(strap_x - 3.8, strap_y - 2.2,
                                strap_x + 4.8, strap_y + 21),
                           radius=_s(3), fill=dark, outline=ink, width=_s(1.2))
    draw.rounded_rectangle(_box(strap_x - 2.3, strap_y + 1,
                                strap_x + 2.7, strap_y + 16.7),
                           radius=_s(1.5), fill=light)
    draw.rounded_rectangle(_box(strap_x - 0.8, strap_y + 4.5,
                                strap_x + 1.2, strap_y + 14.0),
                           radius=_s(0.8), fill=dark)
    for y in (strap_y + 1.5, strap_y + 18):
        draw.line(_box(strap_x - 2.1, y, strap_x + 2.9, y),
                  fill=stitch, width=_s(0.7))


#: Half the side of a body piece's canvas, design units.
_PIECE_HALF = 56.0


def _place_sandbag_body(canvas: Image.Image, cx: float, cy: float, sx: float, sy: float, eyes: str, tint: float, strap_swing: float, angle: float) -> None:
    """The body as pieces (the sack per squash and tint, the strap per tint,
    each eye per expression) placed through a rig turned ``angle`` degrees
    (counter-clockwise, as ``Image.rotate``) about the sack's base: the
    turned body is its pieces turned, not a picture rotated."""
    from .robot_side import RigCanvas

    # The revised single-outline contour is a little wider than the old
    # nested rectangles. Match the legacy idle body box and feet anchor.
    sx, sy, tint = round(sx * 0.96, 3), round(sy, 3), round(tint, 3)
    rig = RigCanvas(canvas, (_s(cx), _s(cy + 18)), -angle if angle else 0.0)
    half = _PIECE_HALF
    size = (_s(2 * half), _s(2 * half))
    pivot = (_s(half), _s(half))
    sack = shape_rig.piece(("sandbag_sack", sx, sy, tint, SCALE), size, pivot, lambda d: _paint_sack(d, half, half, sx, sy, tint))
    rig.put(sack, (_s(cx), _s(cy)), 0.0, "sack")
    strap = shape_rig.piece(("sandbag_strap", tint, SCALE), (_s(24), _s(40)), (_s(8), _s(4)), lambda d: _paint_strap(d, 8.0, 4.0, tint))
    rig.put(strap, (_s(cx + 14.0 * sx), _s(cy - 32.0 * sy)), -2.0 + 2.5 * strap_swing, "strap")
    eye_y = cy - 8.0 * sy + (1 if eyes == "sleepy" else 0)
    eye_sy = sy if eyes == "normal" else 1.0
    eye = shape_rig.piece(
        ("sandbag_eye", eyes, eye_sy, SCALE),
        (_s(24), _s(40)),
        (_s(12), _s(20)),
        lambda d: _draw_eye(d, 12.0, 20.0, scale_y=eye_sy, expression=eyes),
    )
    rig.put(eye, (_s(cx - 9.0 * sx), _s(eye_y + 0.4 * sy)), -3.0, "eye_back")
    rig.put(eye, (_s(cx + 9.0 * sx), _s(eye_y - 0.4 * sy)), 3.0, "eye_front")



# One authored tear through the canvas. The same two cloth rasters are reused
# from the initial rupture to the empty, flattened sack. Sand is deliberately
# absent: the engine emits particles at the kill, not on each sprite frame.
_RIP_EDGE = ((-2, -43), (0, -34), (-1, -31), (4, -23), (1, -21),
             (2, -13), (-3, -7), (1, -5), (0, 2), (-3, 7),
             (3, 12), (0, 17), (2, 19), (-1, 27), (2, 32), (2, 43))


def _ruptured_panel(side: int):
    """Cut the existing artwork along one complementary, ragged seam.

    Eyes, patch, strap, crown and boot remain on their original cloth.
    Only the lining and exposed cut edge are new artwork.
    """
    half = _PIECE_HALF
    size = (_s(2 * half), _s(2 * half))
    pivot = (_s(half + 2), _s(half + 35))

    def paint(draw):
        source = Image.new('RGBA', size)
        d = blending_draw(source)
        _paint_sack(d, half, half, .96, 1., 1.)
        for sign in (-1, 1):
            _draw_eye(d, half + sign * 9 * .96, half - 8 - sign * .4,
                      expression='x')
        if side > 0:
            _paint_strap(d, half + 14 * .96, half - 32, 1.)
        edge = [(_s(half + x), _s(half + y)) for x, y in _RIP_EDGE]
        outer = 0 if side < 0 else size[0] - 1
        mask = Image.new('L', size)
        ImageDraw.Draw(mask).polygon(edge + [(outer, edge[-1][1]),
                                              (outer, edge[0][1])], fill=255)
        alpha = ImageChops.multiply(source.getchannel('A'), mask)
        # A narrow turned-back lining, clipped to the original fabric. No
        # stroke extends into the surrounding air or pretends to be sand.
        dd = blending_draw(source)
        inner = [(x + side * _s(2.8), y) for x, y in edge]
        dd.polygon(edge + inner[::-1], fill=hex_rgba('938069'))
        dd.line(edge, fill=hex_rgba('4b4036'), width=_s(1.5), joint='curve')
        dd.line(inner, fill=hex_rgba('d8c6a4'), width=_s(.65), joint='curve')
        source.putalpha(alpha)
        draw._img.alpha_composite(source)

    return shape_rig.piece(('sandbag_ruptured_panel', side, SCALE), size, pivot, paint)


def _ruptured_lining():
    """The uncut rear of the bag remains connected to the reinforced base."""
    half = _PIECE_HALF
    size = (_s(2 * half), _s(2 * half))
    pivot = (_s(half), _s(half + 39))

    def paint(draw):
        source = Image.new('RGBA', size)
        _paint_sack(blending_draw(source), half, half, .96, 1., .82)
        alpha = source.getchannel('A')
        liner = Image.new('RGBA', size, hex_rgba('705f4c'))
        d = blending_draw(liner)
        # The inner fabric turns into the same stitched teal bottom. Retain
        # the original painted bottom on the rear panel.
        d.polygon([(_s(half - 17), _s(half - 28)),
                   (_s(half - 7), _s(half - 32)),
                   (_s(half - 5), _s(half + 28)),
                   (_s(half - 12), _s(half + 30))],
                  fill=hex_rgba('99866b'))
        cut = _s(half + 26)
        liner.alpha_composite(source.crop((0, cut, size[0], size[1])), (0, cut))
        liner.putalpha(alpha)
        draw._img.alpha_composite(liner)

    return shape_rig.piece(('sandbag_ruptured_lining', SCALE), size, pivot, paint)


# All times are sampled at 56 ms. The first frame is already ripped; the
# strong impulse and sand burst belong to the engine's kill presentation.
# Each row: (opening angle, length, thickness, asymmetry, rear height).
# As the sand leaves, the fabric loses its thickness and falls flat; it does
# not shrink into two separate rigid objects.
_RUPTURE_POSES = (
    (8., .98, .99, 4., .93),
    (25., .88, .89, 5., .69),
    (41., .76, .70, 7., .43),
    (57., .68, .50, 9., .25),
    (70., .63, .34, 9., .16),
    (81., .59, .23, 6., .11),
    (88., .58, .19, 3., .085),
    (92., .58, .18, 1., .075),
    (88., .58, .21, 2., .09),
    (90., .58, .19, 2., .08),
    (90., .58, .18, 2., .075),
    (90., .58, .18, 2., .075),
    (90., .58, .18, 2., .075),
    (90., .58, .18, 2., .075),
)


def _place_ruptured_sack(canvas: Image.Image, frame_index: int) -> None:
    opening, length, thickness, lean, rear_height = _RUPTURE_POSES[
        min(frame_index, len(_RUPTURE_POSES) - 1)]
    # The rear canvas remains under the two front flaps, so the tear opens
    # a dark cavity instead of dividing the dummy into two free fragments.
    shape_rig.place(canvas, _ruptured_lining(), (_s(65.), _s(111.)), 0.,
                    'ruptured_lining', scale_x=.93 + (1.-rear_height)*.53,
                    scale_y=rear_height, resample_local=True)
    for side in (-1, 1):
        part = _ruptured_panel(side)
        image, pivot = part
        angle = side * opening + lean
        theta = math.radians(angle)
        # The corners of the local alpha extent give a conservative floor
        # bound after rotation. The rear panel supplies the connected base.
        x0, y0, x1, y1 = image.getchannel('A').getbbox()
        coords = [(x - pivot[0], y - pivot[1]) for x in (x0, x1)
                  for y in (y0, y1)]
        max_y = max(x * thickness * math.sin(theta) + y * length * math.cos(theta)
                    for x, y in coords) / SCALE
        shape_rig.place(canvas, part, (_s(65. + side * 1.5), _s(111.5-max_y)), angle,
                        'ruptured_left' if side < 0 else 'ruptured_right',
                        scale_x=thickness, scale_y=length, resample_local=True)


# Shared tear junctions in the original cloth's coordinates. Each boundary
# is authored once, then walked in opposite directions by its neighbors.
# Five bands of three irregular strips cover the actual painted sack, not
# an unrelated collection of generic debris polygons.
_SHRED_JUNCTIONS = (
    ((-28, -44), (-12, -44), (7, -44), (28, -44)),
    ((-28, -25), (-7, -28), (12, -22), (28, -27)),
    ((-28, -9), (-12, -13), (5, -6), (28, -11)),
    ((-28, 9), (-4, 5), (11, 13), (28, 7)),
    ((-28, 26), (-10, 30), (6, 22), (28, 27)),
    ((-28, 44), (-5, 44), (10, 44), (28, 44)),
)


def _ragged_edge(a, b, seed):
    """A narrow, irregular zigzag between two shared tear junctions."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    normal = (-dy / length, dx / length)
    points = [a]
    # Mix broad ripped corners with shorter frayed notches. In particular,
    # avoid making every piece look like it was cut with pinking shears.
    times = ((.23, .52, .81), (.18, .41, .57, .83), (.30, .72),
             (.16, .32, .67, .88))[seed % 4]
    for j, t in enumerate(times):
        offset = (-1 if (seed + j) % 2 else 1) * (.65 + .67 * ((seed + j*3) % 5))
        points.append((lerp(a[0], b[0], t) + offset * normal[0],
                       lerp(a[1], b[1], t) + offset * normal[1]))
    return points + [b]


def _shred_polygons():
    nodes = _SHRED_JUNCTIONS
    horizontal = {(r, c): _ragged_edge(nodes[r][c], nodes[r][c+1], r*7+c)
                  for r in range(6) for c in range(3)}
    vertical = {(r, c): _ragged_edge(nodes[r][c], nodes[r+1][c], r*11+c*3)
                for r in range(5) for c in range(4)}
    return tuple(horizontal[r, c] + vertical[r, c+1][1:]
                 + horizontal[r+1, c][-2::-1] + vertical[r, c][-2:0:-1]
                 for r in range(5) for c in range(3))


@dataclass(frozen=True)
class _ClothShred:
    name: str
    part: tuple
    origin: Tuple[float, float]
    # Unit-space half extents about the cropped raster's pivot.
    half_width: float
    half_height: float


@lru_cache(maxsize=1)
def _shredded_sack_parts():
    """Partition the original canvas and preserve its actual painted details.

    A single label mask assigns each source texel to exactly one fragment.
    Interior tear edges acquire a thin exposed lining, not a new silhouette.
    Each resulting raster is cached and only its placement changes in flight.
    """
    half = _PIECE_HALF
    size = (_s(2*half), _s(2*half))
    source = Image.new('RGBA', size)
    d = blending_draw(source)
    _paint_sack(d, half, half, .96, 1., 1.)
    for sign in (-1, 1):
        _draw_eye(d, half + sign * 9 * .96, half - 8 - sign * .4,
                  expression='x')
    labels = Image.new('L', size)
    ld = ImageDraw.Draw(labels)
    polygons = _shred_polygons()
    for i, polygon in enumerate(polygons, 1):
        ld.polygon([(_s(half+x), _s(half+y)) for x, y in polygon], fill=i)
    alpha = source.getchannel('A')
    pieces = []
    for i in range(1, len(polygons)+1):
        mask = labels.point(lambda v: 255 if v == i else 0)
        coverage = ImageChops.multiply(mask, alpha)
        box = coverage.getbbox()
        if box is None:
            raise ValueError(f'empty sandbag cloth fragment {i}')
        # Leave a narrow, irregular interior edge with a visible fabric
        # backing. This is clipped to the original fragment, never a stroke
        # into the surrounding air. The outer bag contour retains its ink.
        inner = mask.filter(ImageFilter.MinFilter(2*_s(.55)+1))
        fold = mask.filter(ImageFilter.MinFilter(2*_s(1.15)+1))
        edge = ImageChops.multiply(ImageChops.subtract(mask, inner), alpha)
        hem = ImageChops.multiply(ImageChops.subtract(inner, fold), alpha)
        image = source.copy()
        image.paste(hex_rgba('bba98a'), mask=hem)
        image.paste(hex_rgba('584b3b'), mask=edge)
        image.putalpha(coverage)
        image = image.crop(box)
        pivot = (image.width/2, image.height/2)
        # shape_rig owns the raster/pivot contract, including part recording.
        part = shape_rig.piece(('sandbag_shred', i, SCALE), image.size, pivot,
                               lambda draw, im=image: draw._img.alpha_composite(im))
        x, y = (box[0]+pivot[0])/SCALE-half, (box[1]+pivot[1])/SCALE-half
        pieces.append(_ClothShred(f'cloth_shred_{i:02d}', part, (65+x, 71+y),
                                  pivot[0]/SCALE, pivot[1]/SCALE))
    # The sewn carrying webbing is torn free as its own piece; reuse the
    # normal strap raster instead of slicing it along the cloth's seams.
    strap = shape_rig.piece(('sandbag_strap', 1., SCALE), (_s(24), _s(40)),
                            (_s(8), _s(4)), lambda d: _paint_strap(d, 8., 4., 1.))
    image, pivot = strap
    box = image.getchannel('A').getbbox()
    cropped = image.crop(box)
    center = (cropped.width/2, cropped.height/2)
    # Match the original sewn attachment, then move about the loose center.
    origin = (65+14*.96+(box[0]+center[0]-pivot[0])/SCALE,
              71-32+(box[1]+center[1]-pivot[1])/SCALE)
    part = shape_rig.piece(('sandbag_shred_strap', SCALE), cropped.size, center,
                           lambda draw: draw._img.alpha_composite(cropped))
    pieces.append(_ClothShred('cloth_shred_strap', part, origin,
                              center[0]/SCALE, center[1]/SCALE))
    return tuple(pieces)


# Fabric breakup is unchanged by the granular fill below. The engine may
# add a larger airborne burst, impact flash, or sound independently.
# The first frame is already fully torn; the 40 ms samples show separation
# immediately, then each piece flutters, falls and crumples on the floor.
_SHRED_GRAVITY = 390.
_SHRED_FLOOR = 109.5


def _shred_pose(shred, index, seconds):
    x0, y0 = shred.origin
    dx = x0-65.
    dy = y0-71.
    # The three columns separate with different directions and speeds. Center
    # pieces scatter to alternating sides rather than forming a central pile.
    side = (-1. if dx < 0 else 1.) if abs(dx) > 5 else (-1. if (index//3)%2 else 1.)
    travel = side * (4. + (index*7 % 14) if abs(dx) <= 5
                     else 14. + (index*13 % 23) + .18*abs(dx))
    gap_x = side * (3.5 + .16*abs(dx))
    gap_y = dy * .18
    vx = 1.-math.exp(-seconds/.095)
    x = x0 + gap_x + travel*vx
    vy = -49. + 1.23*dy - (index*13 % 27)
    start_y = y0 + gap_y
    # Estimate the touchdown of the loose center and damp the tumbling
    # towards an independently chosen crumpled orientation near contact.
    h = min(shred.half_width, shred.half_height)*.38
    touchdown = (-vy+math.sqrt(vy*vy+2*_SHRED_GRAVITY*max(0., _SHRED_FLOOR-h-start_y)))/_SHRED_GRAVITY
    t = min(seconds, touchdown+.10)
    settle = smoothstep((t-max(0., touchdown-.13))/.23)
    spin = side * (240. + index*79 % 250)
    flying_angle = side*(9. + index*3 % 12) + spin*t
    # Cloth should lie along its long edge, not remain a rigid polygon.
    # Choose the nearest equivalent resting turn to avoid a late full spin.
    tall = shred.half_height > shred.half_width
    rest = (90. if tall else 0.) + (index*7 % 19-9)
    rest += 180.*round((side*(9.+index*3%12)+spin*touchdown-rest)/180.)
    angle = lerp(flying_angle, rest, settle)
    flutter = .60 + .40*abs(math.cos(t*(14.+index%4)+index*.19))
    sx = lerp(flutter, .32 if tall else .9, settle)
    sy = lerp(.92+.08*math.cos(t*18.+index*.47), .9 if tall else .34, settle)
    theta = math.radians(angle)
    # Rotated local extent, with a conservative raster/floor margin. Clamp
    # horizontal scatter to the cell as well, without clipping any fragments.
    ex = abs(math.cos(theta))*shred.half_width*sx + abs(math.sin(theta))*shred.half_height*sy
    ey = abs(math.sin(theta))*shred.half_width*sx + abs(math.cos(theta))*shred.half_height*sy
    x = max(ex+6., min(FRAME_W-ex-6., x))
    air_y = start_y + vy*seconds + .5*_SHRED_GRAVITY*seconds**2
    y = min(air_y, _SHRED_FLOOR-ey)
    y = max(ey+6., y)
    return x, y, angle, sx, sy


# The fill is painted in two material layers around the existing cloth rig.
# Do not publish one draw per grain: the existing _effect painter records a
# single local raster per layer. This is sand belonging to the torn actor,
# not the generic engine explosion. The simple rupture remains unchanged.
_SAND_FILL_PALETTE = ('b78b4c', 'c89c59', 'd5ad68', 'e4bd7e', 'efd29a')


@dataclass(frozen=True)
class _SandParcel:
    x: float
    y: float
    travel: float
    velocity_y: float
    radius: float
    floor: float
    shade: int
    front: bool
    phase: float


@lru_cache(maxsize=1)
def _sand_parcels():
    """Seeded parcels distributed throughout the bag's original fill volume.

    Large parcels represent clusters of grains, not individual stones. They
    break down in flight; the smaller grains provide a readable spray.
    """
    rng = random.Random(72913)
    parcels = []
    for i in range(272):
        y = rng.uniform(38., 104.)
        x = 65. + rng.uniform(-1., 1.) * (15.5 + 2.0*math.sin((y-38.)/66.*math.pi))
        side = -1. if (x < 63. or (x < 67. and i % 2)) else 1.
        target = 65. + side*rng.uniform(max(8., abs(x-65.)+5.), 52.)
        # Drag asymptotically limits lateral travel; no wrapping or reflection
        # at the texture border. Variation makes the blast nonuniform.
        travel = target-x
        vy = rng.uniform(-130., -26.) + (y-70.)*.70
        r = rng.uniform(1.6, 3.6) if i < 88 else rng.uniform(.46, 1.30)
        # Rest in shallow overlapping mounds, rather than one straight line.
        pile = 5.1*math.exp(-((target-65.)/29.)**2)
        floor = max(y, 109.0 - rng.uniform(0., pile + 1.6))
        parcels.append(_SandParcel(x, y, travel, vy, r, floor,
                                  rng.randrange(len(_SAND_FILL_PALETTE)),
                                  i % 5 == 0, rng.uniform(0., math.tau)))
    return tuple(parcels)


def _sand_pose(parcel, seconds):
    """Drag-limited radial expansion, gravity and a stable settled position."""
    # Impact frame already opens the cloth, so expose the sand immediately.
    t = seconds + .019
    gravity = 500.
    touchdown = (-parcel.velocity_y + math.sqrt(parcel.velocity_y**2 +
                  2.*gravity*max(0., parcel.floor-parcel.y)))/gravity
    flight = min(t, touchdown)
    rest = smoothstep((t-touchdown)/.10)
    expand = 1.-math.exp(-flight/.115)
    x = parcel.x + parcel.travel*expand
    # A small amount of rolling after impact, consistent with the impulse.
    x += parcel.travel*.055*rest
    y = min(parcel.floor, parcel.y + parcel.velocity_y*flight + .5*gravity*flight**2)
    # Coarse lumps crumble; neither the grain color nor trajectory flickers.
    crumble = smoothstep((t-.045)/.32)
    radius = parcel.radius*(1.-.36*crumble)
    stretch = 1.+.52*math.exp(-t/.13)*(1.-rest)
    angle = math.atan2(parcel.velocity_y+gravity*flight,
                       parcel.travel/.115*math.exp(-flight/.115))
    return x, y, radius, stretch, angle, rest


def _paint_sand_fill(image, seconds, front):
    draw = blending_draw(image)
    # Paint coherent coarse clusters before the finer grains. Each parcel's
    # little surface highlights are local to the parcel, not random per frame.
    for parcel in _sand_parcels():
        if parcel.front != front:
            continue
        x, y, r, stretch, angle, rest = _sand_pose(parcel, seconds)
        # The final grains flatten into a shallow heap instead of disappearing.
        ry = r*(1.-.49*rest)
        rx = r*stretch
        color = hex_rgba(_SAND_FILL_PALETTE[parcel.shade])
        if parcel.radius >= 1.6:
            points = []
            for k in range(9):
                a = k*math.tau/9
                jag = 1.+.13*math.sin(parcel.phase+k*2.7)
                u, v = rx*math.cos(a)*jag, ry*math.sin(a)*jag
                # On the floor, flatten vertically in world space.
                if rest > .99:
                    px, py = x+u, y+v
                else:
                    theta = angle*(1.-rest)
                    co, si = math.cos(theta), math.sin(theta)
                    px, py = x+co*u-si*v, y+si*u+co*v
                points.append((_s(px), _s(py)))
            draw.polygon(points, fill=color)
            for k in range(3):
                a = parcel.phase+k*2.39
                gx = x+.48*r*math.cos(a)
                gy = y+.40*ry*math.sin(a)
                rr = max(.25, .21*r)
                col = hex_rgba(_SAND_FILL_PALETTE[min(4, parcel.shade+1)] if k != 2 else _SAND_FILL_PALETTE[max(0, parcel.shade-1)])
                draw.ellipse(_box(gx-rr, gy-rr, gx+rr, gy+rr), fill=col)
        else:
            draw.ellipse(_box(x-rx, y-ry, x+rx, y+ry), fill=color)


def _place_sand_fill(canvas, frame_index, front):
    seconds = min(frame_index, SHRED_FRAMES-2)*SHRED_FRAME_MS/1000.
    track = 'sand_fill_front' if front else 'sand_fill_back'
    _effect(canvas, track, (seconds,),
            lambda image: _paint_sand_fill(image, seconds, front), track=track)


def _place_shredded_sack(canvas: Image.Image, frame_index: int) -> None:
    seconds = min(frame_index, SHRED_FRAMES-2)*SHRED_FRAME_MS/1000.
    _place_sand_fill(canvas, frame_index, False)
    for i, shred in enumerate(_shredded_sack_parts()):
        x, y, angle, sx, sy = _shred_pose(shred, i, seconds)
        shape_rig.place(canvas, shred.part, (_s(x), _s(y)), angle, shred.name,
                        scale_x=sx, scale_y=sy, resample_local=True)
    _place_sand_fill(canvas, frame_index, True)


def _effect(canvas: Image.Image, name: str, key: tuple, paint, track: str = "") -> None:
    """A frame's effect as one piece (painted once per ``key``) instead of
    one draw per stroke."""
    part = shape_rig.piece(("sandbag_fx", name) + tuple(round(k, 3) for k in key), canvas.size, (0.0, 0.0), lambda d: paint(d._img))
    if part[0].getbbox() is not None:
        rigdoc.blit_rotated(canvas, part[0], part[1], (0.0, 0.0), 0.0, part_name=track or f"fx_{name}")


def _impact_marks(canvas: Image.Image, frame_index: int) -> None:
    draw = blending_draw(canvas)
    alpha = max(50, 215 - frame_index * 45)
    yellow = hex_rgba("ffe56f", alpha)
    orange = hex_rgba("ff8740", alpha)
    cx, cy = 29 + frame_index * 2, 58 - frame_index * 2
    rays = [(-13, 0), (13, 0), (0, -12), (0, 12), (-9, -8), (9, 8), (-9, 8), (9, -8)]
    for dx, dy in rays:
        draw.line(
            (_s(cx), _s(cy), _s(cx + dx), _s(cy + dy)),
            fill=yellow if abs(dx) + abs(dy) > 14 else orange,
            width=_s(2.0),
        )
    for k in range(3):
        draw.line(
            (_s(36 + k * 11), _s(47 + k * 12), _s(55 + k * 9), _s(47 + k * 12)),
            fill=hex_rgba("9ba0ba", max(0, alpha - 75)),
            width=_s(1.0),
        )


def _dust(
    canvas: Image.Image, frame_index: int, base_x: float = 68.0, base_y: float = 112.0
) -> None:
    draw = blending_draw(canvas)
    for i in range(5):
        x = base_x - 20 + i * 10 + frame_index * (1.4 - i * 0.25)
        y = base_y + (i % 2) * 3 - frame_index * 0.45
        r = 1.8 + (i % 3)
        alpha = max(0, 92 - frame_index * 14)
        draw.ellipse(_box(x - r, y - r, x + r, y + r), fill=hex_rgba("9f937f", alpha))


class SandbagGenerator(CharacterGenerator):
    """The training-dummy target. Unlike the procedural characters it has no
    seed-varied spec — every field is fixed — so it renders straight from the
    module-level frame painter below."""
    #: Every frame is painted through rigdoc's seams: the sheet publishes its
    #: part flipbook (``authoring.sheet.publish_generator_flipbook``).
    publishes_part_flipbook = True

    target = "sandbag"

    def animations(self) -> Dict[str, Dict[str, int]]:
        rows = ordered_subset(ADAPTER_ANIMATIONS, FULL_PLAYER_ANIMATION_ORDER)
        for name in ("death_brutality", "death_brutality_shred"):
            rows[name] = dict(ADAPTER_ANIMATIONS[name])
        return rows

    def build_spec(self, job: CharacterJob) -> SandbagSpec:
        return SandbagSpec(
            seed=job.seed,
            archetype=job.archetype,
            variant=str(job.variant or "classic"),
        )

    def spec_dict(self, spec: SandbagSpec) -> Dict[str, object]:
        return spec.to_dict()

    @profile
    def render_frame(
        self,
        spec: SandbagSpec,
        animation: str,
        frame_index: int,
        size: Tuple[int, int],
        job: CharacterJob,
    ) -> Image.Image:
        anim = self.animations()[animation]
        # Reduced from the supersampled canvas straight to ``size`` when it
        # divides the canvas (a turned piece is reduced by whole factors).
        whole = (FRAME_W * SCALE) % size[0] == 0 and (FRAME_H * SCALE) % size[1] == 0
        frame = render_sandbag_frame(
            animation, frame_index % anim["frames"], anim["frames"], size=tuple(size) if whole else (FRAME_W, FRAME_H)
        )
        if frame.size != size:
            frame = rigdoc.downsampled_canvas(frame, size, Image.Resampling.LANCZOS)
        return frame


def render_sandbag_frame(animation: str, frame_index: int, frame_count: int, size: Tuple[int, int] = (FRAME_W, FRAME_H)) -> Image.Image:
    canvas = Image.new("RGBA", (FRAME_W * SCALE, FRAME_H * SCALE), (0, 0, 0, 0))
    if animation == "death_brutality":
        _place_ruptured_sack(canvas, frame_index)
        return rigdoc.downsampled_canvas(canvas, size, Image.Resampling.LANCZOS)
    if animation == "death_brutality_shred":
        _place_shredded_sack(canvas, frame_index)
        return rigdoc.downsampled_canvas(canvas, size, Image.Resampling.LANCZOS)
    draw = blending_draw(canvas)

    phase = math.sin((frame_index / max(1, frame_count)) * math.tau)
    cx = 65.0
    cy = 71.0
    sx = 1.0
    sy = 1.0
    angle = 0.0
    eyes = "normal"
    tint = 1.0
    strap_swing = phase * 0.8
    shadow_w = 45.0
    shadow_a = 70

    if animation == "idle":
        cy += phase * 1.5
        sx = 1.0 - phase * 0.018
        sy = 1.0 + phase * 0.028
        angle = phase * 1.4
        shadow_w = 45 + phase * 2.0
    elif animation == "walk":
        cy += abs(phase) * 1.0
        cx += phase * 2.5
        angle = phase * 3.0
        strap_swing = -phase * 2.2
        shadow_w = 45 + abs(phase) * 4.0
    elif animation == "run":
        cy += abs(phase) * 1.7
        cx += phase * 4.2
        sx = 1.0 + abs(phase) * 0.025
        sy = 1.0 - abs(phase) * 0.018
        angle = -7.0 + phase * 4.0
        strap_swing = -phase * 3.5
        shadow_w = 49 + abs(phase) * 5.0
    elif animation == "jump":
        arc = math.sin((frame_index / max(1, frame_count - 1)) * math.pi)
        cy -= 20.0 * arc
        cx += 4.0 * frame_index / max(1, frame_count - 1)
        sx = 0.96 + 0.05 * arc
        sy = 1.08 - 0.04 * arc
        angle = -8.0 + 10.0 * frame_index / max(1, frame_count - 1)
        eyes = "squint"
        shadow_w = 36 + 7 * (1.0 - arc)
        shadow_a = 48
    elif animation == "fall":
        t = frame_index / max(1, frame_count - 1)
        cy -= 12.0 - 17.0 * t
        sx = 1.04
        sy = 0.94
        angle = 8.0 + 5.0 * t
        eyes = "squint"
        strap_swing = 4.0
        shadow_w = 40 + 8.0 * t
    elif animation == "slash":
        t = frame_index / max(1, frame_count - 1)
        wind = 1.0 - min(1.0, t / 0.35)
        strike = max(0.0, min(1.0, (t - 0.20) / 0.42))
        cx += -5.0 * wind + 9.0 * strike
        angle = -12.0 * wind + 18.0 * strike
        sx = 1.0 + 0.06 * strike
        sy = 1.0 - 0.04 * strike
        eyes = "squint"
        strap_swing = 6.0 * strike
    elif animation == "blink_out":
        t = frame_index / max(1, frame_count - 1)
        sx = max(0.36, 1.0 - 0.58 * t)
        sy = 1.0 + 0.15 * math.sin(t * math.pi)
        cx -= 4.0 + 15.0 * t
        cy -= 3.0 + 14.0 * t
        angle = -12.0 - 26.0 * t
        tint = max(0.35, 1.0 - 0.45 * t)
        eyes = "squint"
        shadow_w = max(22.0, 44.0 - 20.0 * t)
        shadow_a = max(20, int(70 * (1.0 - 0.7 * t)))
    elif animation == "blink_in":
        t = frame_index / max(1, frame_count - 1)
        inv = 1.0 - t
        sx = max(0.42, 1.0 - 0.54 * inv)
        sy = 1.0 + 0.12 * math.sin(t * math.pi)
        cx += 12.0 * inv
        cy -= 11.0 * inv
        angle = 22.0 * inv
        tint = 0.55 + 0.45 * t
        eyes = "squint"
        shadow_w = 28.0 + 18.0 * t
        shadow_a = 45 + int(30 * t)
    elif animation == "dash":
        t = frame_index / max(1, frame_count - 1)
        cx += 7.0 + 9.0 * t
        sx = 1.16
        sy = 0.82
        angle = -15.0 + phase * 2.0
        eyes = "squint"
        strap_swing = 7.0
        shadow_w = 58
    elif animation == "crouch":
        t = math.sin((frame_index / max(1, frame_count - 1)) * math.pi)
        cy += 9.0 * t
        sx = 1.08
        sy = 0.78
        angle = -3.0 * t
        eyes = "squint"
        shadow_w = 52
    elif animation == "wall_slide":
        cy += frame_index * 2.0
        cx -= 13.0
        sx = 0.92
        sy = 1.04
        angle = -10.0
        strap_swing = 5.0
        eyes = "squint"
    elif animation == "wall_jump":
        t = frame_index / max(1, frame_count - 1)
        cx += 16.0 * t - 11.0
        cy -= math.sin(t * math.pi) * 22.0
        sx = 1.05
        sy = 0.92
        angle = -18.0 + 35.0 * t
        eyes = "squint"
        shadow_w = 37
    elif animation == "ledge_grab":
        t = frame_index / max(1, frame_count - 1)
        cx -= 8.0
        cy -= 10.0 - 7.0 * t
        sx = 0.94 + 0.06 * t
        sy = 1.06 - 0.04 * t
        angle = -6.0 + 5.0 * t
        strap_swing = -5.0
        eyes = "squint" if frame_index < frame_count - 2 else "normal"
    elif animation == "climb":
        cy += phase * 2.0
        cx += math.sin((frame_index / max(1, frame_count)) * math.tau * 2.0) * 2.5
        sx = 0.96
        sy = 1.04
        angle = phase * 6.0
        strap_swing = -phase * 4.0
    elif animation == "swim":
        t = frame_index / max(1, frame_count - 1)
        cx += phase * 2.0
        cy -= 8.0 + math.sin(t * math.tau * 2.0) * 2.0
        sx = 1.12
        sy = 0.78
        angle = 11.0 + phase * 5.0
        strap_swing = phase * 5.0
        eyes = "squint"
        shadow_a = 30
    elif animation == "interact":
        t = frame_index / max(1, frame_count - 1)
        cx += 2.0 * math.sin(t * math.pi)
        cy -= 3.0 * math.sin(t * math.pi)
        sx = 1.0 + 0.03 * math.sin(t * math.pi)
        sy = 1.0 - 0.02 * math.sin(t * math.pi)
        angle = -2.0 + 4.0 * math.sin(t * math.pi)
        eyes = "normal"
        strap_swing = -3.0 * math.sin(t * math.pi)
    elif animation == "talk":
        cy += math.sin(frame_index * math.tau / max(1, frame_count)) * 0.7
        sx = 1.0 + 0.015 * phase
        sy = 1.0 - 0.02 * phase
        angle = phase * 1.8
        eyes = "sleepy" if frame_index in {2, 6} else "normal"
        strap_swing = phase * 1.5
    elif animation == "block":
        t = min(1.0, frame_index / max(1, frame_count - 1) * 1.5)
        cx -= 4.0 * t
        sx = 0.94
        sy = 1.08
        angle = -9.0
        eyes = "squint"
        strap_swing = -4.0
        shadow_w = 48
    elif animation == "land":
        t = frame_index / max(1, frame_count - 1)
        squash = 1.0 - min(1.0, t * 1.7)
        cy += 10.0 * squash
        sx = 1.14 - 0.06 * t
        sy = 0.78 + 0.22 * t
        angle = -4.0 * squash
        eyes = "squint"
        shadow_w = 58
    elif animation == "roll":
        t = frame_index / max(1, frame_count - 1)
        cx += -12.0 + 24.0 * t
        cy += 7.0 + math.sin(t * math.tau) * 1.5
        sx = 1.05
        sy = 0.70
        angle = 360.0 * t
        eyes = "squint"
        strap_swing = 6.0 * math.sin(t * math.tau)
        shadow_w = 56
    elif animation == "slide":
        t = frame_index / max(1, frame_count - 1)
        cx += 11.0 * t
        cy += 9.0
        sx = 1.18
        sy = 0.66
        angle = -17.0
        eyes = "squint"
        strap_swing = 7.0
        shadow_w = 60
    elif animation == "crouch_walk":
        cy += 8.0 + abs(phase) * 0.8
        cx += phase * 1.8
        sx = 1.10
        sy = 0.74
        angle = phase * 2.0 - 3.0
        eyes = "squint"
        strap_swing = -phase * 2.0
        shadow_w = 54
    elif animation == "pickup":
        t = frame_index / max(1, frame_count - 1)
        bend = math.sin(t * math.pi)
        cy += 7.0 * bend
        sx = 1.0 + 0.05 * bend
        sy = 1.0 - 0.08 * bend
        angle = -12.0 * bend
        eyes = "squint"
        strap_swing = -5.0 * bend
    elif animation == "throw":
        t = frame_index / max(1, frame_count - 1)
        release = min(1.0, max(0.0, (t - 0.22) / 0.55))
        cx += -4.0 + 14.0 * release
        sx = 0.94 + 0.13 * release
        sy = 1.06 - 0.08 * release
        angle = -22.0 + 42.0 * release
        eyes = "squint"
        strap_swing = 7.0 * release
    elif animation == "aim":
        sx = 0.98
        sy = 1.03
        angle = -5.0 + phase * 0.8
        eyes = "squint"
        strap_swing = 1.0
    elif animation == "shoot":
        t = frame_index / max(1, frame_count - 1)
        recoil = 1.0 - min(1.0, t * 2.0)
        cx -= 4.0 * recoil
        sx = 0.94 + 0.04 * recoil
        sy = 1.04 - 0.02 * recoil
        angle = -9.0 - 9.0 * recoil
        eyes = "squint"
        strap_swing = -3.0
    elif animation == "charge":
        t = frame_index / max(1, frame_count - 1)
        pulse = 0.5 + 0.5 * math.sin(t * math.tau * 3.0)
        cy -= pulse * 2.5
        sx = 1.0 + 0.04 * pulse
        sy = 1.0 - 0.03 * pulse
        angle = phase * 3.0
        eyes = "squint"
        strap_swing = phase * 5.0
    elif animation == "cast":
        t = frame_index / max(1, frame_count - 1)
        cast = min(1.0, t * 1.4)
        cy -= math.sin(t * math.pi) * 3.0
        sx = 0.96 + 0.08 * cast
        sy = 1.05 - 0.04 * cast
        angle = -8.0 + 18.0 * cast
        eyes = "squint"
        strap_swing = -6.0 + 9.0 * cast
    elif animation == "celebrate":
        hop = abs(phase)
        cy -= 9.0 * hop
        sx = 1.0 - 0.04 * hop
        sy = 1.0 + 0.05 * hop
        angle = phase * 8.0
        eyes = "sleepy" if frame_index % 4 == 0 else "normal"
        strap_swing = phase * 8.0
    elif animation == "sit":
        t = min(1.0, frame_index / max(1, frame_count - 1) * 1.6)
        cy += 15.0 * t
        sx = 1.12
        sy = 0.67 + 0.10 * (1.0 - t)
        angle = -4.0 * t
        eyes = "sleepy" if t > 0.7 else "normal"
        shadow_w = 57
    elif animation == "sleep":
        cy += 15.0
        sx = 1.13
        sy = 0.64 + 0.03 * phase
        angle = -7.0
        eyes = "sleepy"
        strap_swing = 1.0 * phase
        shadow_w = 58
    elif animation == "hover":
        cy -= 10.0 + phase * 2.0
        sx = 0.98
        sy = 1.04
        angle = phase * 4.0
        eyes = "normal"
        shadow_w = 36
        shadow_a = 38
    elif animation == "stomp":
        t = frame_index / max(1, frame_count - 1)
        wind = 1.0 - min(1.0, t * 1.8)
        impact = max(0.0, min(1.0, (t - 0.43) / 0.18))
        cy -= 18.0 * wind
        cy += 11.0 * impact
        sx = 1.05 + 0.10 * impact
        sy = 1.04 - 0.22 * impact
        angle = -12.0 * wind + 10.0 * impact
        eyes = "squint"
        shadow_w = 48 + 16 * impact
    elif animation == "hit":
        poses = [
            (-5, -1, 1.06, 0.91, -10, "squint", 1.04, -3),
            (8, 3, 0.91, 1.10, 9, "squint", 0.97, 4),
            (1, 0, 1.04, 0.96, -5, "normal", 1.01, -1),
            (0, 0, 1.00, 1.00, 0, "normal", 1.00, 0),
        ][frame_index % 4]
        dx, dy, sx, sy, angle, eyes, tint, strap_swing = poses
        cx += dx
        cy += dy
        shadow_w = 49 + abs(dx) * 1.1
        shadow_a = 88
    elif animation == "death":
        poses = [
            (0, 0, 1.00, 1.00, 0, "sleepy", 1.00, 0),
            # The horizontal displacement and rotation are unchanged. Match
            # the standing floor as the body tips, rather than moving its
            # pivot down until the corpse is clipped by the frame.
            (7, 1, 1.03, 0.95, 15, "sleepy", 0.99, 2),
            (16, 1, 1.03, 0.92, 34, "sleepy", 0.97, 3),
            (23, 1, 1.03, 0.84, 57, "sleepy", 0.95, 3),
            (24, 0, 1.08, 0.72, 77, "x", 0.93, 4),
            (22, -3, 1.13, 0.61, 88, "x", 0.91, 5),
            (22, -4, 1.15, 0.56, 91, "x", 0.89, 5),
        ]
        dx, dy, sx, sy, angle, eyes, tint, strap_swing = poses[
            min(frame_index, len(poses) - 1)
        ]
        cx += dx
        cy += dy
        shadow_w = 53 + frame_index * 5.0
        shadow_a = 90
        _effect(canvas, "dust", (frame_index, 69 + dx * 0.3, 112.0), lambda c: _dust(c, frame_index, base_x=69 + dx * 0.3))
    else:
        raise KeyError(f"unknown sandbag animation: {animation!r}")

    # Ground shadow removed; in-game compositing handles ground contact.
    _place_sandbag_body(canvas, cx, cy, sx, sy, eyes, tint, strap_swing, angle)

    if animation == "hit":
        _effect(canvas, "impact", (frame_index,), lambda c: _impact_marks(c, frame_index))
        _effect(canvas, "dust", (frame_index, 72, 113), lambda c: _dust(c, frame_index, base_x=72, base_y=113))
    if animation == "death" and frame_index >= 3:
        _effect(canvas, "dust", (frame_index, 76, 114), lambda c: _dust(c, frame_index, base_x=76, base_y=114), track="settle_dust")
    if animation == "slash":
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        alpha = int(160 * math.sin((t - 0.20) / 0.54 * math.pi)) if 0.20 <= t <= 0.74 else 0
        # An arc of alpha 0 would erase what it crosses (``blending_draw``).
        if alpha > 0:
            d.arc(
                _box(66, 34, 126, 95),
                start=-70,
                end=35,
                fill=hex_rgba("ffdf70", alpha),
                width=_s(3.2),
            )
    if animation == "dash":
        d = blending_draw(canvas)
        for i in range(4):
            y = 44 + i * 12 + math.sin(frame_index + i) * 2.0
            d.line(
                _box(18, y, 48 - i * 4, y - 2), fill=hex_rgba("dfe7ff", 78), width=_s(1.2)
            )
    if animation in {"blink_out", "blink_in"}:
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        alpha = int(120 * (1.0 - abs(t - 0.5)))
        d.ellipse(_box(43, 32, 62, 94), outline=hex_rgba("c5b8ff", alpha), width=_s(1.5))
    if animation == "interact":
        d = blending_draw(canvas)
        alpha = int(140 * math.sin((frame_index / max(1, frame_count - 1)) * math.pi))
        if alpha > 0:  # alpha 0 would erase
            d.line(_box(92, 50, 105, 42), fill=hex_rgba("fff4a3", alpha), width=_s(1.8))
            d.line(_box(94, 61, 110, 61), fill=hex_rgba("fff4a3", alpha), width=_s(1.8))
    if animation == "talk":
        d = blending_draw(canvas)
        if frame_index % 2 == 0:
            d.arc(
                _box(58, 70, 72, 78), 10, 170, fill=hex_rgba("14131d", 180), width=_s(1.5)
            )
    if animation == "block":
        d = blending_draw(canvas)
        d.rounded_rectangle(
            _box(28, 38, 39, 91),
            radius=_s(5),
            fill=hex_rgba("c9ccd9", 178),
            outline=hex_rgba("4b4d60", 220),
            width=_s(1.3),
        )
    if animation in {"land", "stomp"}:
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        impact = 1.0 - min(1.0, abs(t - 0.52) / 0.52)
        if impact > 0.02:
            d.arc(
                _box(24, 105 - 3 * impact, 105, 119 + 3 * impact),
                start=190,
                end=350,
                fill=hex_rgba("c5b8ff", int(120 * impact)),
                width=_s(1.5),
            )
    if animation in {"slide", "roll"}:
        d = blending_draw(canvas)
        for i in range(3):
            d.line(
                _box(39 - i * 10, 101 + i * 4, 19 - i * 9, 105 + i * 4),
                fill=hex_rgba("a99b83", 82 - i * 15),
                width=_s(1.2),
            )
    if animation in {"aim", "shoot"}:
        d = blending_draw(canvas)
        d.ellipse(_box(103, 53, 117, 67), outline=hex_rgba("ffe56f", 145), width=_s(1.2))
    if animation == "shoot":
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        flash = 1.0 - min(1.0, t * 2.2)
        if flash > 0.03:
            d.polygon(
                [(_s(91), _s(61)), (_s(118), _s(51)), (_s(113), _s(69))],
                fill=hex_rgba("ffe56f", int(190 * flash)),
            )
    if animation in {"charge", "cast"}:
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        r = 9 + 17 * min(1.0, t * 1.2)
        d.ellipse(
            _box(84 - r, 55 - r, 84 + r, 55 + r),
            outline=hex_rgba("c5b8ff", 115),
            width=_s(1.4),
        )
    if animation == "throw":
        d = blending_draw(canvas)
        t = frame_index / max(1, frame_count - 1)
        if t > 0.2:
            u = min(1.0, (t - 0.2) / 0.8)
            x = 83 + 38 * u
            y = 47 - 16 * math.sin(u * math.pi) + 16 * u
            d.ellipse(
                _box(x - 4, y - 4, x + 4, y + 4),
                fill=hex_rgba("ffe56f", 210),
                outline=hex_rgba("4b4d60", 230),
                width=_s(1.0),
            )
    if animation == "sleep":
        # The snore letters as one effect piece (text is not a shape the
        # part recorder can cut).
        def snore(c: Image.Image) -> None:
            d = blending_draw(c)
            for i in range(3):
                u = ((frame_index + i * 2) % max(1, frame_count)) / max(1, frame_count - 1)
                d.text(
                    (_s(78 + i * 8), _s(42 - u * 22)),
                    "Z",
                    fill=hex_rgba("4b4d60", int(155 * (1.0 - u * 0.4))),
                )

        _effect(canvas, "snore", (frame_index, frame_count), snore)
    if animation == "celebrate":
        d = blending_draw(canvas)
        for i, (x, y) in enumerate([(38, 38), (54, 27), (78, 30), (94, 42), (48, 55)]):
            yy = y + ((frame_index + i) % max(1, frame_count)) * 2
            d.rectangle(
                _box(x - 2, yy - 2, x + 2, yy + 2),
                fill=hex_rgba("ffe56f" if i % 2 else "c5b8ff", 165),
            )
    if animation == "hover":
        d = blending_draw(canvas)
        flame = 0.6 + 0.4 * math.sin(frame_index * 1.8)
        d.polygon(
            [
                (_s(56), _s(104)),
                (_s(48), _s(119 + 7 * flame)),
                (_s(65), _s(119 + 7 * flame)),
            ],
            fill=hex_rgba("c5b8ff", int(135 * flame)),
        )

    return rigdoc.downsampled_canvas(canvas, size, Image.Resampling.LANCZOS)


def _measure_body_extent(frame: Image.Image) -> Dict[str, object] | None:
    bbox = frame.getchannel("A").getbbox()
    if bbox is None:
        return None
    x1, y1, x2, y2 = bbox
    feet_y = y2 - 1
    feet_x = (x1 + x2 - 1) / 2.0
    return {
        "frame_width": frame.width,
        "frame_height": frame.height,
        "body_pixel_bbox": {
            "x": int(x1),
            "y": int(y1),
            "w": int(x2 - x1),
            "h": int(y2 - y1),
        },
        "feet_pixel": {"x": round(feet_x, 3), "y": round(float(feet_y), 3)},
        "feet_anchor_norm": {
            "x": round(feet_x / frame.width - 0.5, 6),
            "y": round(0.5 - feet_y / frame.height, 6),
        },
    }


def _yaml_scalar(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if text.replace("_", "").replace("-", "").replace(".", "").isalnum():
        return text
    return repr(text)


def _write_manifest(path: Path, manifest: Dict[str, object]) -> None:
    # Small hand-rolled YAML writer to avoid requiring PyYAML for this one-off script.
    lines: List[str] = []

    def emit(key: str, value: object, indent: int = 0) -> None:
        pad = " " * indent
        if isinstance(value, dict):
            lines.append(f"{pad}{key}:")
            for k, v in value.items():
                emit(str(k), v, indent + 2)
        elif isinstance(value, list):
            lines.append(f"{pad}{key}:")
            for item in value:
                if isinstance(item, dict):
                    lines.append(f"{pad}-")
                    for k, v in item.items():
                        emit(str(k), v, indent + 2)
                else:
                    lines.append(f"{pad}- {_yaml_scalar(item)}")
        else:
            lines.append(f"{pad}{key}: {_yaml_scalar(value)}")

    for key, value in manifest.items():
        emit(key, value, 0)
    path.write_text("\n".join(lines) + "\n", encoding="utf8")


def _rows_for_sparse() -> List[Tuple[str, str, int, int]]:
    return [
        (name, name, frames, duration_ms) for name, frames, duration_ms in SANDBAG_ROWS
    ]


def _publishes_part_first() -> bool:
    """Whether this render publishes the sheet from its parts (no page): the
    full-resolution render, no reference asked for, and no baked page read by
    the game (`sprites.yaml` `baked_pages`)."""
    import os

    from ...authoring.sheet_build import PAINT_REFERENCE_ENV, baked_pages_reason, rendering_canonical_only, rendering_quality_tier

    if rendering_canonical_only() or rendering_quality_tier() or os.environ.get(PAINT_REFERENCE_ENV):
        return False
    return baked_pages_reason(TARGET_NAME) is None


def _record_parts(rows: List[Tuple[str, str, int, int]]):
    """The part flipbook of the sparse rows, recorded and not painted, with its
    origin at the frame corner (rebased onto the feet once they are measured).
    A painter the recording refuses is painted for its draws instead."""
    import os

    from ...authoring.part_flipbook import build_rig_flipbook, resolve_tween_rows

    flip_rows = [(source, frames, ms) for _row, source, frames, ms in rows]
    size = (FRAME_W, FRAME_H)
    tweened = resolve_tween_rows(TARGET_NAME, [source for source, _frames, _ms in flip_rows])
    try:
        flipbook = build_rig_flipbook(TARGET_NAME, flip_rows, render_sandbag_frame, None, (0.0, 0.0), size, tweened, paint=False)
    except Exception as refused:  # noqa: BLE001 - the painted build re-raises a real defect
        print(f"[sheet:{TARGET_NAME}] recorded only, refused ({type(refused).__name__}: {str(refused)[:160]}): painting its frames", flush=True)
        flipbook = build_rig_flipbook(TARGET_NAME, flip_rows, render_sandbag_frame, None, (0.0, 0.0), size, tweened, paint=True)
    if os.environ.get("AMBITION_PART_FIRST_AUDIT"):
        from ...authoring.sheet_build import _audit_part_first

        _audit_part_first(TARGET_NAME, flip_rows, flipbook, render_sandbag_frame, None)
    return flipbook


def build_sheet(
    rows: List[Tuple[str, str, int, int]], *, sheet_background: RGBA = (0, 0, 0, 0), parts: bool = False
):
    """The sparse sheet and its manifest; with ``parts``, ``(None, manifest,
    flipbook)``: the frames are recorded as parts and no page is painted
    (`SheetRecord::drawn_from_parts`), or ``None`` for the flipbook when the
    parts would cost more than the frames (the caller paints the sheet)."""
    if parts:
        return _build_from_parts(rows)
    sheet, manifest = _build_painted(rows, sheet_background)
    return sheet, manifest, None


def _frame_records(row_idx: int, frame_count: int, duration_ms: int) -> List[Dict[str, int]]:
    y = row_idx * FRAME_H
    return [
        {"index": i, "x": LABEL_W + i * FRAME_W, "y": y, "w": FRAME_W, "h": FRAME_H, "duration_ms": duration_ms}
        for i in range(frame_count)
    ]


def _base_manifest(rows: List[Tuple[str, str, int, int]]) -> Dict[str, object]:
    return {
        "target": "sandbag",
        "frame_width": FRAME_W,
        "frame_height": FRAME_H,
        "label_width": LABEL_W,
        "border": 0,
        "animation_order": [row_name for row_name, _, _, _ in rows],
        "notes": "Sparse sheet: only rows listed in animation_order are emitted. Runtime should resolve missing animations to idle.",
        "style_notes": "Upright warm canvas training bag with embroidered eyes, sewn carry webbing, a reinforced green-grey base, and an asymmetric fabric repair.",
        "animations": {},
    }


def _build_from_parts(rows: List[Tuple[str, str, int, int]]):
    from ...authoring.sheet_build import _part_realization, _rebased_flipbook

    manifest = _base_manifest(rows)
    for row_idx, (row_name, source_name, frame_count, duration_ms) in enumerate(rows):
        manifest["animations"][row_name] = {
            "source_animation": source_name,
            "frames": _frame_records(row_idx, frame_count, duration_ms),
            "duration_ms": duration_ms,
        }
    # The body box is measured off the first idle frame, as the painted sheet's is.
    first = next((src for name, src, _n, _ms in rows if name == "idle"), None)
    metrics = None if first is None else _measure_body_extent(render_sandbag_frame(first, 0, dict((n, c) for n, _s, c, _m in rows)["idle"]))
    if metrics is None:
        print(f"[sheet:{TARGET_NAME}] parts-first refused (no feet): painting the sheet", flush=True)
        return None, manifest, None
    manifest["body_metrics"] = metrics
    feet = metrics["feet_pixel"]
    flipbook = _rebased_flipbook(_record_parts(rows), (FRAME_W, FRAME_H), (0, 0), (float(feet["x"]), float(feet["y"])))
    rendered_rows = [(name, n, ms, [None] * n) for name, _src, n, ms in rows]
    realize, reason = _part_realization(flipbook, rendered_rows, FRAME_W, FRAME_H)
    if realize != "parts":
        print(f"[sheet:{TARGET_NAME}] parts-first refused ({reason}): painting the sheet", flush=True)
        return None, manifest, None
    # Drawn from its parts: the page it names is not written.
    manifest["drawn_from_parts"] = True
    return None, manifest, flipbook


def _build_painted(rows: List[Tuple[str, str, int, int]], sheet_background: RGBA) -> Tuple[Image.Image, Dict[str, object]]:
    max_frames = max(frames for _, _, frames, _ in rows)
    sheet = Image.new(
        "RGBA", (LABEL_W + max_frames * FRAME_W, len(rows) * FRAME_H), sheet_background
    )
    draw = blending_draw(sheet)
    font = _font(12)
    small = _font(10)
    manifest = _base_manifest(rows)
    first_frame: Image.Image | None = None
    for row_idx, (row_name, source_name, frame_count, duration_ms) in enumerate(rows):
        y = row_idx * FRAME_H
        draw.rectangle((0, y, LABEL_W, y + FRAME_H), fill=(24, 24, 38, 188))
        draw.text((8, y + 9), row_name, fill=(238, 239, 255, 255), font=font)
        label = f"{frame_count}f/{duration_ms}ms"
        if row_name != source_name:
            label += f" -> {source_name}"
        draw.text((8, y + 28), label, fill=(186, 189, 214, 255), font=small)
        frame_records = []
        for frame_index in range(frame_count):
            frame = render_sandbag_frame(source_name, frame_index % frame_count, frame_count)
            x = LABEL_W + frame_index * FRAME_W
            sheet.alpha_composite(frame, (x, y))
            if first_frame is None and row_name == "idle" and frame_index == 0:
                first_frame = frame
            frame_records.append(
                {
                    "index": frame_index,
                    "x": x,
                    "y": y,
                    "w": FRAME_W,
                    "h": FRAME_H,
                    "duration_ms": duration_ms,
                }
            )
        manifest["animations"][row_name] = {
            "source_animation": source_name,
            "frames": frame_records,
            "duration_ms": duration_ms,
        }
    metrics = _measure_body_extent(first_frame) if first_frame is not None else None
    if metrics is not None:
        manifest["body_metrics"] = metrics
    return sheet, manifest


def write_outputs(out_dir: Path) -> Tuple[Path, ...]:
    rows = _rows_for_sparse()
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = "sandbag_spritesheet"
    png_path = out_dir / f"{stem}.png"
    yaml_path = out_dir / f"{stem}.yaml"
    ron_path = out_dir / f"{stem}.ron"
    sheet, manifest, flipbook = build_sheet(rows, parts=_publishes_part_first())
    if flipbook is None and sheet is None:
        sheet, manifest, flipbook = build_sheet(rows)
    if sheet is not None:
        sheet.save(png_path)
    _write_manifest(yaml_path, manifest)
    # The runtime SheetRegistry parses RON, not YAML, at startup
    # (`presentation::character_sprites::registry`). The sandbag
    # manifest already has the `animations: {...}` shape that
    # `_adapter_manifest_to_ron` consumes — same path the adapter
    # `draw-all` pipeline uses for the row-ordered RON.
    from ...authoring.sheet import (
        _adapter_manifest_to_ron,
    )  # local import: tooling-only dependency

    manifest_for_ron = dict(manifest)
    manifest_for_ron["image"] = png_path.name
    ron_path.write_text(_adapter_manifest_to_ron(manifest_for_ron), encoding="utf8")
    actor_path = write_actor_contract_for_tackon(
        target=TARGET_NAME,
        image_out=png_path,
        sheet_ron_out=ron_path,
        manifest=manifest_for_ron,
        actor_metadata={
            "actor": {"character_id": "sandbag", "display_name": "Sandbag"},
            "brain": {"default_preset": "stand_still"},
            "actions": {"default_preset": "sandbag_punch"},
            "body": {
                "body_plan": "TrainingDummy",
                "body_kind": "Standard",
                "traits": ["training"],
            },
            "tags": ["training"],
        },
    )
    if flipbook is not None:
        from ...authoring.part_flipbook import write_part_first

        parts = write_part_first({"flipbook": flipbook}, out_dir)
        return (yaml_path, ron_path, actor_path, *parts.values())
    # The part flipbook of the frames just published: each frame is drawn
    # at its sheet cell unchanged, so no frame transform applies.
    parts = publish_rig_flipbook(TARGET_NAME, SANDBAG_ROWS, render_sandbag_frame, {"yaml": yaml_path}, {}, out_dir)
    return (png_path, yaml_path, ron_path, actor_path, *parts.values())


TARGET_NAME = "sandbag"
SHEET_FILES = (
    "sandbag_spritesheet.png",
    "sandbag_spritesheet.yaml",
    "sandbag_spritesheet.ron",
    "sandbag_actor.ron",
)


def render_canonical(out_dir: Path) -> Path:
    from ...authoring.sheet_build import write_canonical

    return write_canonical(TARGET_NAME, SANDBAG_ROWS, render_sandbag_frame, out_dir)


def render(out_dir: Path) -> List[Path]:
    """Publish ordinary and alternate death clips into ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    return list(write_outputs(out_dir))


def render_portraits(out_dir: Path, **opts) -> List[Path]:
    """Publish a fresh default portrait from the procedural frame painter.

    The compatibility ``render`` entry point assembles its sheet without the
    shared ``sheet_build`` canonical seam, so Sandbag opts into portraits
    explicitly.  This invokes the authored Python drawing routine directly at
    its native supersampled resolution; it never samples an installed gameplay
    sheet.
    """

    del opts
    source = render_sandbag_frame("idle", 1, 6)
    portrait = render_canonical_portrait(source, actor_metadata=ACTOR_METADATA)
    return write_portrait_sheet(
        TARGET_NAME,
        {"default": PortraitClip.still(portrait)},
        out_dir,
    )
