"""Shipping player robot, rendered from the user-authored SVG paper-doll rig.

This is the ONLY definition of ``player_robot_v3``. It preserves the runtime
filenames, animation row vocabulary, timings, actor id and attack hitbox
metadata of the procedural config it replaced.

⛔ There used to be a ``configs/player_robot_v3.yaml`` beside it, kept on the
assumption that "module targets win discovery conflicts". They do not win
reliably: that YAML declared ``target: robot`` while claiming
``output_name: player_robot_v3``, so a SINGLE-target publish rendered this SVG
rig (3072x2468) and a FULL publish rendered the robot rig over the top of it
(2815x2312, byte-identical to ``player_robot_v2``). The game drew the wrong body
and each targeted fix was undone by the next full run. The YAML is deleted; do
not reintroduce a config under a name a module target already claims.
"""

from __future__ import annotations

import copy
import math
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ambition_sprite2d_renderer.core.draw import blending_draw

from ...authoring import rigdoc, swing_effects
from ...authoring.rig import rotate_point
from ...authoring.rigdoc import RigDocument
from ...authoring.sheet_build import build_sheet, rendering_canonical_only, write_canonical
from ...authoring.portrait import (
    FaceGuide,
    PortraitClip,
    render_framed_portrait,
    write_portrait_sheet,
)
from ...core import slash_envelope
from .robot_side import RigCanvas, SideRobotGenerator, fx_piece
from .player_robot_v3_back import BACK_FRAMES, BACK_ROWS, back_frame
from .player_robot_v3_front import FRONT_FRAMES, front_frame
from .player_robot_v3_crawl import PURE_SIDE_ROWS
from .player_robot_v3_gameplay import hurtbox_parts_for_rows
from .player_robot_v3_double_jump import JETS as DOUBLE_JUMP_JETS
from .player_robot_v3_actions import ACTIONS
from .player_robot_v3_motion import EFFECT_ALIASES, MIRRORED, ROBOT_ROWS
from .player_robot_v3_gait import cycle_travel
from .player_robot_v3_strikes import STRIKE_SMEAR, STRIKES

TARGET_NAME = "player_robot_v3"
NEUTRAL_AIR_CONTACT = (2, 3, 4, 5, 6, 7)
FRAME_SIZE = (224, 224)
PUBLISH_PADDING = (16, 16, 16, 16)
PART_TEXEL_SCALE = 2
RIG_PATH = (
    Path(__file__).resolve().parent
    / "rigged/player_robot_v3/player_robot_v3.rig.json"
)

#: The rig of the robot seen from BEHIND (`player_robot_v3_back`): a second SVG
#: view at the same scale, in the same frame. The rows of `BACK_ROWS` and the
#: frames of `BACK_FRAMES` are drawn from it.
BACK_RIG_PATH = RIG_PATH.with_name("player_robot_v3_back.rig.json")
#: The rig of the robot seen from the FRONT (`player_robot_v3_front`). The
#: frames of `FRONT_FRAMES` are drawn from it.
FRONT_RIG_PATH = RIG_PATH.with_name("player_robot_v3_front.rig.json")
#: The rig of the robot seen from the PURE SIDE, with its torso and pelvis from
#: the side (`player_robot_v3_wall_climb`, `player_robot_v3_crawl`). The rows of `PURE_SIDE_ROWS` are
#: drawn from it.
PURE_SIDE_RIG_PATH = RIG_PATH.with_name("player_robot_v3_side_pure.rig.json")

ANIMATION_ORDER = [name for name, _frames, _duration in ROBOT_ROWS]

# The robot is NOT left-right symmetric: it has ONE ear piece, the cup the
# antenna rises from. A facing flip therefore moved it to the other side of the
# head, which anyone watching a turn could see. Every row is published a second
# time drawn from the robot's OTHER side — no ear cup, only the antenna's top
# showing from behind the shell — then mirrored, and
# the game draws that row instead of flipping (`SheetRow::mirror_of`).
MIRROR_OF: Dict[str, str] = {MIRRORED.format(name): name for name in ANIMATION_ORDER}
ROWS: List[Tuple[str, int, int]] = list(ROBOT_ROWS) + [
    (MIRRORED.format(name), frames, duration) for name, frames, duration in ROBOT_ROWS
]


def _row(animation: str) -> Tuple[str, bool]:
    """The authored row a sheet row draws, and whether it is the mirror image."""
    original = MIRROR_OF.get(animation)
    return (original, True) if original is not None else (animation, False)


def _other_side(params: dict) -> dict:
    """Parameters for the head seen from its other side: the robot's one ear
    piece (cup + antenna) is on the far ear, so the cup vanishes and only the
    antenna's top shows behind the shell. A look-back head (the back air)
    already shows the far side, so its mirror shows the near side again."""
    near = float(params.get("near_ear_vis", 1.0))
    far = float(params.get("far_ear_vis", 0.0))
    return {**params, "near_ear_vis": far, "far_ear_vis": near}


#: The robot family's teleport (its portal pieces), drawn at this rig's scale.
_TELEPORT = SideRobotGenerator()

ACTOR_METADATA = {
    "actor": {"character_id": "player", "display_name": "Player Robot"},
    "visual": {"default_pose": "idle"},
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Medium",
        "traits": ["robot", "player"],
        "locomotion_hint": "Walk",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": {
                "height_px": 42.0,
                "distance_px": 82.0,
                "source": "explicit.profile.robot",
            },
            "climb": None,
            "fly": None,
            "swim": None,
            "crawl": None,
            "use_lifts": True,
            "door_access": ["public"],
        },
        "interactions": {
            "talk": True,
            "trade": None,
            "carry": None,
            "open_doors": ["public"],
        },
    },
    "brain": {"default_preset": "player"},
    "actions": {"default_preset": "player_default"},
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "action.melee.primary": {
            "animation": "slash",
            "events": [
                {"t": 0.35, "event": "hitbox_active_start", "source": "explicit.profile.robot"},
                {"t": 0.55, "event": "hitbox_active_end", "source": "explicit.profile.robot"},
            ],
        },
        "action.ranged.primary": {
            "animation": "shoot",
            "events": [
                {"t": 0.5, "event": "projectile_release", "source": "explicit.profile.robot"}
            ],
        },
    },
    "sockets": {
        "head": {"source": "explicit.profile.robot", "point": {"x": 112.0, "y": 64.0}},
        "chest": {"source": "explicit.profile.robot", "point": {"x": 112.0, "y": 94.0}},
        "hand_l": {"source": "explicit.profile.robot", "point": {"x": 96.0, "y": 104.0}},
        "hand_r": {"source": "explicit.profile.robot", "point": {"x": 128.0, "y": 104.0}},
        "muzzle": {"source": "explicit.profile.robot", "point": {"x": 138.0, "y": 98.0}},
        "projectile_origin": {"source": "explicit.profile.robot", "point": {"x": 138.0, "y": 98.0}},
    },
    "tags": ["robot", "player", "svg_rig"],
}


#: What the robot wears while its products are rendered: a function from a rig
#: document to the dressed one, or `None` (see `wearing`).
_DRESS: Optional[Callable[[RigDocument], RigDocument]] = None


@contextmanager
def wearing(dress: Callable[[RigDocument], RigDocument]) -> Iterator[None]:
    """Render with each view's rig dressed by ``dress`` (a costume: more parts
    and other paint on the same bones and clips). A look of the robot renders
    its products in this, so every row, view and effect is the robot's own
    (``player_robot_v3_costumes``)."""
    global _DRESS
    before, _DRESS = _DRESS, dress
    try:
        yield
    finally:
        _DRESS = before


@lru_cache(maxsize=None)
def _load_rig(path: Path, dress: Optional[Callable[[RigDocument], RigDocument]]) -> RigDocument:
    if not path.exists():
        raise FileNotFoundError(
            f"missing rig {path}; rebuild it with "
            "`uv run python scripts/build_player_robot_v3_svg.py build`"
        )
    doc = RigDocument.load(path)
    return doc if dress is None else dress(doc)


def load_doc() -> RigDocument:
    return _load_rig(RIG_PATH, _DRESS)


def load_back_doc() -> RigDocument:
    return _load_rig(BACK_RIG_PATH, _DRESS)


def load_pure_side_doc() -> RigDocument:
    return _load_rig(PURE_SIDE_RIG_PATH, _DRESS)


def load_front_doc() -> RigDocument:
    return _load_rig(FRONT_RIG_PATH, _DRESS)


# ── Effects ──────────────────────────────────────────────────────────────────
# Every effect is a set of PIECES: a raster painted once at the rig's supersample
# (``fx_piece``), placed turned and faded by its draw (``RigCanvas.put``) on a
# supersampled effect canvas that is reduced as the body is
# (``rigdoc.downsampled_canvas``). The part flipbook then stores each raster once
# and draws it where the frame puts it. An effect painted straight into the frame
# is a new raster in every frame it changes.
#
# Coordinates below are logical frame pixels; ``_FxLayer`` scales them to the
# supersampled canvas and ``K`` scales sizes a painter draws with.

#: The effect canvases' supersample (the body's is the rig document's own).
K = 4.0
_RASTERS: Dict[tuple, Tuple[Image.Image, Tuple[float, float]]] = {}


def _point_along(origin, angle_deg: float, distance: float):
    a = math.radians(angle_deg)
    return (origin[0] + math.cos(a) * distance, origin[1] + math.sin(a) * distance)


class _FxLayer:
    """One supersampled effect canvas (behind or in front of the body)."""

    def __init__(self, size: Tuple[int, int], scale: int = 1) -> None:
        self.size = size
        # Reduced to the body's own density, so its pieces keep their names
        # (`visor_fill` and the rest are tracks): one enlarged later would be a
        # single anonymous overlay.
        self.out = (int(size[0] * scale), int(size[1] * scale))
        self._rig: Optional[RigCanvas] = None

    @property
    def rig(self) -> RigCanvas:
        """The supersampled canvas, made when the first piece is placed."""
        if self._rig is None:
            self._rig = RigCanvas(Image.new("RGBA", (int(self.size[0] * K), int(self.size[1] * K)), (0, 0, 0, 0)))
        return self._rig

    def put(self, part, at, degrees: float, name: str, opacity: float = 1.0, scale_y: float = 1.0) -> None:
        """``part`` with its pivot at ``at`` (frame pixels)."""
        self.rig.put(part, (at[0] * K, at[1] * K), degrees, name, opacity, scale_y)

    def reduced(self) -> Optional[Image.Image]:
        return None if self._rig is None else rigdoc.downsampled_canvas(self._rig.canvas, self.out)


def _raster(key: tuple, make) -> Tuple[Image.Image, Tuple[float, float]]:
    """A piece ``make()`` builds as ``(image, pivot)`` (a blurred glow, a cut
    quarter), cached under ``key``."""
    cached = _RASTERS.get(key)
    if cached is None:
        cached = _RASTERS[key] = make()
    return cached


# -- boot thrusters --------------------------------------------------------------

#: The plume's flicker: a few drawn phases, chosen per frame and boot. Each is
#: one raster; the flicker is which one a frame draws.
_PLUME_PHASES = (0.0, 1.7, 3.4, 5.1)


def _plume_shape(size: float, phase: float):
    """Outer, middle and core polygons, the nozzle lip and the motes of a boot
    plume pointing along +x from the nozzle at the origin (frame pixels)."""
    pulse = 0.94 + 0.08 * math.sin(phase)
    tip_wander = math.sin(phase * 1.73 + 0.6)
    length = 34.0 * size * pulse
    width = 13.5 * size * (0.98 + 0.07 * math.cos(phase * 1.31))

    def plume(length_scale: float, width_scale: float, wander: float):
        n, w = length * length_scale, width * width_scale
        # Broad nozzle shoulders taper through a narrow waist to an off-centre
        # tip: a mirrored triangle reads as a UI marker, not exhaust.
        return [
            (0.0, -w * 0.42), (0.0, w * 0.42), (n * 0.14, w * 0.82), (n * 0.38, w * 0.56),
            (n * 0.68, w * 0.34), (n, w * 0.13 * wander), (n * 0.66, -w * 0.29),
            (n * 0.36, -w * 0.50), (n * 0.13, -w * 0.74),
        ]

    motes = []
    for index in range(2 if size >= 0.8 else 1):
        mote_phase = phase + index * 2.1
        distance = length * (0.78 + 0.13 * index + 0.035 * math.sin(mote_phase))
        motes.append(((distance, width * 0.18 * math.sin(mote_phase * 1.9)), max(0.7, size * (1.15 - index * 0.25))))
    lip = ((0.8, -width * 0.31), (0.8, width * 0.31))
    return plume(1.0, 1.0, tip_wander), plume(0.72, 0.68, -tip_wander), plume(0.42, 0.38, tip_wander * 0.35), lip, motes, length, width


def _plume_glow(size: float, intensity: float):
    """The plume's soft cyan bloom: blurred, so its flicker is not worth a
    raster; one per plume size."""

    def make():
        outer, _middle, _core, _lip, _motes, length, width = _plume_shape(size, _PLUME_PHASES[0])
        blur = (2.0 + 2.5 * size) * K
        margin = int(math.ceil(3 * blur + 4.0 * size * K)) + 2
        w = int(math.ceil(length * 1.1 * K)) + 2 * margin
        h = int(math.ceil(width * 1.7 * K)) + 2 * margin
        ox, oy = float(margin), h / 2.0
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = blending_draw(image)
        d.polygon([(ox + x * K, oy + y * K) for x, y in outer], fill=(20, 231, 255, int((42 + 42 * intensity) * intensity)))
        r = 4.0 * size * K
        d.ellipse((ox - r, oy - r, ox + r, oy + r), fill=(154, 250, 255, int(75 + 65 * intensity)))
        return image.filter(ImageFilter.GaussianBlur(radius=blur)), (ox, oy)

    return _raster(("v3_plume_glow", size, intensity), make)


def _plume(size: float, intensity: float, phase: float):
    outer, middle, core, lip, motes, length, width = _plume_shape(size, phase)

    def paint(d, ox, oy) -> None:
        def at(points):
            return [(ox + x * K, oy + y * K) for x, y in points]

        d.polygon(at(outer), fill=(18, 208, 255, int(115 + 90 * intensity)))
        d.polygon(at(middle), fill=(76, 236, 255, int(160 + 72 * intensity)))
        d.polygon(at(core), fill=(250, 255, 244, int(205 + 45 * intensity)))
        d.line(at(lip), fill=(232, 255, 255, 235), width=int(max(1, round(2 * size)) * K))
        for (mx, my), radius in motes:
            cx, cy, r = ox + mx * K, oy + my * K, radius * K
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(92, 239, 255, int(95 + 70 * intensity)))

    half = width * 0.9 * K
    return fx_piece(("v3_plume", size, intensity, phase), (-2 * K, -half, length * 1.05 * K, half), paint)


def _place_thrusters(front: _FxLayer, world, frame_idx: int, slow_fall: bool, burn: float = 1.0) -> None:
    """Both boot jets. Slow fall (``float_glide``) burns smaller, softer and
    angled back; full flight long and bright. ``burn`` scales a short burst
    (the second jump), 1 being the flight."""
    size, intensity, angle = (0.56, 0.68, 102.0) if slow_fall else (1.0, 1.0, 90.0)
    size, intensity = round(size * (0.45 + 0.55 * burn), 3), round(intensity * (0.5 + 0.5 * burn), 3)
    for side_idx, side in enumerate(("far", "near")):
        foot = world[f"{side}_leg_foot"]
        # The nozzle sits under the middle of the sole, not the ankle.
        origin = (foot.origin[0] * 0.48 + foot.tip[0] * 0.52, foot.origin[1] * 0.48 + foot.tip[1] * 0.52 + 2.0)
        phase = _PLUME_PHASES[(frame_idx + 2 * side_idx) % len(_PLUME_PHASES)]
        wander = math.sin(phase * 1.73 + 0.6)
        front.put(_plume_glow(size, intensity), origin, angle, f"{side}_jet_glow")
        front.put(_plume(size, intensity, phase), origin, angle + 1.8 * wander, f"{side}_jet")


# -- the line blade of the un-keyed attacks ----------------------------------------


def _slash_angle(animation: str, arc: float, hand_angle: float) -> float:
    arc = max(0.0, min(1.0, arc))
    if animation in {"attack_up", "air_up"}:
        return 12.0 - 118.0 * arc
    if animation in {"attack_down", "air_down"}:
        return -18.0 + 106.0 * arc
    if animation == "air_back":
        return 145.0 + 92.0 * arc
    if animation == "air_neutral":
        return hand_angle - 120.0 + 300.0 * arc
    if animation in {"air_forward", "attack_side", "slash", "ledge_getup_attack"}:
        return -62.0 + 94.0 * arc
    return hand_angle


def _stroke(length: float, width: float, color, key: str):
    """A straight stroke from the pivot along +x (frame pixels), one raster."""
    w = width * K

    def paint(d, ox, oy) -> None:
        d.line([(ox, oy), (ox + length * K, oy)], fill=color, width=max(1, int(round(w))))

    return fx_piece(("v3_stroke", key, round(length, 2), width, color), (-w, -w, length * K + w, w), paint)


def _blade(length: float):
    def paint(d, ox, oy) -> None:
        tip = (ox + length * K, oy)
        d.line([(ox, oy), tip], fill=(24, 27, 34, 255), width=int(5 * K))
        d.line([(ox, oy), tip], fill=(190, 128, 255, 255), width=int(3 * K))
        d.line([(ox, oy), (ox + length * 0.84 * K, oy)], fill=(245, 255, 255, 235), width=int(K))

    return fx_piece(("v3_line_blade", length), (-3 * K, -3 * K, (length + 3) * K, 3 * K), paint)


def _place_blade(front: _FxLayer, animation: str, base, hand_angle: float, slash: float, arc: float) -> None:
    """The energy blade and its trailing fan: five strokes at the angles the
    blade passed, faded by age. Two blade lengths (charging, full)."""
    if slash <= 0.02:
        return
    angle = _slash_angle(animation, arc, hand_angle)
    length = 22.0 + 8.0 * (0.5 if min(1.0, slash) < 0.7 else 1.0)
    for k in range(5, 0, -1):
        past = _slash_angle(animation, max(0.0, arc - k * 0.055), hand_angle)
        stroke = _stroke(length * (0.92 + 0.016 * k), max(1, 6 - k), (115, 235, 255, 22 + 18 * (6 - k)), f"fan{k}")
        front.put(stroke, base, past, f"blade_fan{k}")
    front.put(_blade(length), base, angle, "line_blade")


# -- the rest ------------------------------------------------------------------------


def _disc(radius: float, fill, outline, outline_w: float, key: str):
    """A filled and/or outlined circle about the pivot (frame pixels)."""
    r, w = radius * K, outline_w * K

    def paint(d, ox, oy) -> None:
        d.ellipse((ox - r, oy - r, ox + r, oy + r), fill=fill, outline=outline, width=int(round(w)))

    return fx_piece(("v3_disc", key, radius, fill, outline, outline_w), (-r - 1, -r - 1, r + 1, r + 1), paint)


def _dash_lines():
    """The speed lines behind a dash, at full strength."""

    def paint(d, ox, oy) -> None:
        for i in range(5):
            y = oy + i * 8 * K
            d.line([(ox + i * 3 * K, y), (ox + (35 + i * 2) * K, y - 2 * K)], fill=(35, 228, 255, 150 - i * 18), width=int(max(1, 4 - i // 2) * K))

    return fx_piece(("v3_dash_lines",), (-2 * K, -5 * K, 46 * K, 35 * K), paint)


# -- the dash's smear --------------------------------------------------------------

#: The smear's purples: the ghosts, the streaks and their hot cores, and the
#: wash over the white shell.
SMEAR_GHOST = (168, 96, 255)
SMEAR_STREAK = (186, 122, 255)
SMEAR_CORE = (238, 214, 255)
SMEAR_WASH = (200, 166, 255)
#: Each ghost of the body behind it: how far back (frame pixels at scale 1),
#: how opaque, and how far it is blurred along the dash.
SMEAR_GHOSTS = ((7.0, 0.62, 5), (15.0, 0.42, 7), (25.0, 0.25, 9), (37.0, 0.12, 11))


def _rgba(color, alpha: "np.ndarray") -> Image.Image:
    h, w = alpha.shape
    out = np.zeros((h, w, 4), dtype=np.float32)
    out[..., 0], out[..., 1], out[..., 2] = color
    out[..., 3] = np.clip(alpha, 0.0, 1.0) * 255.0
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def _shifted_back(alpha: "np.ndarray", dx: int) -> "np.ndarray":
    """``alpha`` moved ``dx`` pixels toward the back (screen-left: every side
    row is drawn facing right, and the other facing mirrors the frame)."""
    if dx <= 0:
        return alpha
    out = np.zeros_like(alpha)
    out[:, :-dx] = alpha[:, dx:]
    return out


def _blurred_along(alpha: "np.ndarray", width: int) -> "np.ndarray":
    """``alpha`` blurred along the dash only (a box ``width`` wide)."""
    if width <= 1:
        return alpha
    padded = np.pad(alpha, ((0, 0), (width, width)))
    total = np.cumsum(padded, axis=1)
    half = width // 2
    w = alpha.shape[1]
    lo = total[:, width - half - 1:width - half - 1 + w]
    hi = total[:, width + (width - half - 1):width + (width - half - 1) + w]
    return (hi - lo) / float(width)


def _smear_layers(body: Image.Image, strength: float, frame_idx: int):
    """The dash's smear of ``body`` at ``strength`` (0..1): a layer behind it
    (ghosts of the body trailing it, blurred along the dash, and streaks off
    its back edge at the heights it has parts) and a wash of purple over its
    white shell. The concept sheet's dash frame: the robot gone purple and
    pulled out behind itself, the visor still lit."""
    scale = max(1.0, body.width / FRAME_SIZE[0])
    alpha = np.asarray(body.getchannel("A"), dtype=np.float32) / 255.0
    behind = np.zeros_like(alpha)
    for back, opacity, blur in SMEAR_GHOSTS:
        ghost = _blurred_along(_shifted_back(alpha, int(round(back * scale * (0.6 + 0.4 * strength)))), int(blur * scale))
        behind = np.maximum(behind, ghost * opacity * strength)
    layer = _rgba(SMEAR_GHOST, behind)

    rows = np.nonzero(alpha.max(axis=1) > 0.5)[0]
    if rows.size:
        # A plain draw on a layer of their own, laid over the ghosts: the
        # recorder sees one overlay, not every stroke.
        streaks = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(streaks)  # raw-draw-ok: Paint the streaks as one layer for part capture.
        top, bottom = int(rows.min()), int(rows.max())
        # The streaks: from the back edge of the body at evenly spread heights,
        # longer at the middle of the body; which heights shift a little from
        # frame to frame so the streaks shimmer.
        count = 8
        for i in range(count):
            u = (i + 0.5 + 0.18 * math.sin(frame_idx * 1.7 + i * 2.3)) / count
            y = int(round(top + u * (bottom - top)))
            band = alpha[max(0, y - 1):y + 2]
            cols = np.nonzero(band.max(axis=0) > 0.5)[0]
            if not cols.size:
                continue
            x0 = float(cols.min()) - 1.0 * scale
            length = (34.0 + 36.0 * math.sin(math.pi * u) + 10.0 * math.sin(frame_idx * 2.1 + i)) * scale * strength
            width = max(1.0, (3.2 if i % 2 else 2.2) * scale)
            steps = 6
            for k in range(steps):
                a = x0 - length * k / steps
                b = x0 - length * (k + 1) / steps
                fade = 1.0 - k / steps
                draw.line([(a, y), (b, y)], fill=SMEAR_STREAK + (int(235 * fade * strength),), width=int(round(width)))
                if k < 3:
                    draw.line([(a, y), (b, y)], fill=SMEAR_CORE + (int(170 * fade * strength),), width=max(1, int(round(width * 0.45))))
        layer.alpha_composite(streaks)

    rgb = np.asarray(body.convert("RGB"), dtype=np.float32) / 255.0
    white = np.clip((rgb.min(axis=2) - 0.62) / 0.3, 0.0, 1.0)
    wash = _rgba(SMEAR_WASH, alpha * white * 0.7 * strength)
    return layer, wash


def _hit_sparks():
    def paint(d, ox, oy) -> None:
        for angle in (-65, -20, 25, 70):
            a = _point_along((ox, oy), angle, 7 * K)
            b = _point_along((ox, oy), angle, 14 * K)
            d.line([a, b], fill=(255, 238, 120, 230), width=int(2 * K))

    return fx_piece(("v3_hit_sparks",), (-16 * K, -16 * K, 16 * K, 16 * K), paint)


# -- the eye laser's visor glow --------------------------------------------------

#: The face of `eye_laser` (the open face). The glow takes the shape of its
#: visor, so the glow covers all of the visor and no eye shows.
EYE_LASER_FACE = "face_open"
#: How bright the bloom and the hot band are on each frame of the loop: they
#: pulse. The red fill of the visor does not pulse. The game draws the beam.
EYE_LASER_PULSE = (1.0, 0.8, 0.95, 0.74, 1.0, 0.86)
#: The bezel: this many frame pixels of the visor's black edge stay black
#: around the red fill, so the visor keeps its shape in the white head.
_VISOR_BEZEL = 1.0
#: The bloom: how far (frame pixels) the red light spreads past the visor.
_VISOR_BLOOM = 1.8


def _visor_mask(doc: RigDocument) -> Tuple["np.ndarray", Tuple[float, float]]:
    """The visor of the eye laser's face as an alpha mask (0..1) at the effect
    scale ``K``, and the neck (the head's pivot) in it."""
    part = next(p for p in doc.parts if p["name"] == EYE_LASER_FACE)
    image, pivot = doc.sprite_image(part, K)
    # The eyes are in the visor, so the alpha of the face is the visor.
    return np.asarray(image.getchannel("A"), dtype=np.float32) / 255.0, pivot


def _visor_pieces(doc: RigDocument):
    """The three pieces of the burning visor, each ``(image, pivot)`` in the
    frame of the head (the pivot is the neck), at the effect scale ``K``:

    - ``bloom``: soft red light on the white shell a little past the visor's
      edge (not on the bezel, which stays black);
    - ``fill``: the visor filled red, darker at its top and bottom, inside a
      thin black bezel;
    - ``band``: a white-hot band across the middle of the visor, hottest at
      the front, where the game starts the beam.
    """

    def make():
        mask, (px, py) = _visor_mask(doc)
        blur = _VISOR_BLOOM * K
        pad = int(math.ceil(3 * blur)) + 2
        full = np.pad(mask, pad)
        pivot = (px + pad, py + pad)
        hard = Image.fromarray((full > 0.5).astype(np.uint8) * 255, "L")
        # The red fill stops inside the bezel.
        bezel = 2 * int(round(_VISOR_BEZEL * K)) + 1
        inner = np.asarray(hard.filter(ImageFilter.MinFilter(bezel)).filter(
            ImageFilter.GaussianBlur(0.6 * K)), dtype=np.float32) / 255.0
        ys, xs = np.nonzero(full > 0.5)
        top, bottom = float(ys.min()), float(ys.max())
        back, ahead = float(xs.min()), float(xs.max())
        yy, xx = np.mgrid[0:full.shape[0], 0:full.shape[1]].astype(np.float32)
        # 0 on the middle line of the visor, 1 at its top and bottom edge.
        off = np.clip(np.abs(yy - (top + bottom) / 2.0) / ((bottom - top) / 2.0), 0.0, 1.0)
        # 0 at the back of the visor, 1 at its front.
        along = np.clip((xx - back) / max(1.0, ahead - back), 0.0, 1.0)

        def rgba(r, g, b, alpha) -> Image.Image:
            out = np.stack([r, g, b, np.clip(alpha, 0.0, 1.0) * 255.0], axis=-1)
            return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

        ones = np.ones_like(full)
        glow = np.asarray(hard.filter(ImageFilter.MaxFilter(bezel)).filter(
            ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
        # The light is only outside the visor: on the bezel it made the
        # visor's edge a red blur.
        outside = 1.0 - np.asarray(hard, dtype=np.float32) / 255.0
        bloom = rgba(255 * ones, 60 * ones, 48 * ones, 0.7 * glow * outside)
        # Red that is brighter near the middle line and toward the front.
        heat = (1.0 - off ** 2) * (0.75 + 0.25 * along)
        fill = rgba(205 + 50 * heat, 24 + 86 * heat ** 2, 30 + 46 * heat ** 2, inner)
        # The band: a soft stripe on the middle line, wider and hotter at
        # the front.
        stripe = np.exp(-(off / (0.34 + 0.12 * along)) ** 2) * (0.55 + 0.45 * along)
        band = rgba(255 * ones, 214 + 30 * stripe, 190 + 50 * stripe, inner * stripe)
        return {name: (piece, pivot) for name, piece in
                (("bloom", bloom), ("fill", fill), ("band", band))}

    return _raster(("v3_visor_glow", doc.name, EYE_LASER_FACE), make)


def _place_visor_glow(front: _FxLayer, world, params, frame_idx: int, doc: RigDocument) -> None:
    """The whole visor burns red: a bloom, the red fill and a pulsing hot band,
    on the visor in the frame of the head bone (they follow the head)."""
    head = world["head"]
    pieces = _visor_pieces(doc)
    pulse = EYE_LASER_PULSE[frame_idx % len(EYE_LASER_PULSE)]
    squash = params.get("bone.head.scale_y", 1.0)
    front.put(pieces["bloom"], head.origin, head.angle, "visor_bloom", pulse, squash)
    front.put(pieces["fill"], head.origin, head.angle, "visor_fill", scale_y=squash)
    front.put(pieces["band"], head.origin, head.angle, "visor_band", 0.55 + 0.45 * pulse, squash)


def _eye_point(doc: RigDocument, world, params):
    """The lit visor's front midpoint, carried by the head pose."""
    fill, pivot = _visor_pieces(doc)["fill"]
    alpha = np.asarray(fill.getchannel("A"))
    ys, _xs = np.nonzero(alpha > 127)
    y = int(round((int(ys.min()) + int(ys.max())) / 2.0))
    x = int(np.nonzero(alpha[y] > 127)[0].max())
    local_x = (x - pivot[0]) / K
    local_y = (y - pivot[1]) / K * params.get("bone.head.scale_y", 1.0)
    if params.get("bone.head.flip_x", 0.0) >= 0.5:
        local_x = -local_x
    head = world["head"]
    angle = math.radians(head.angle)
    c, sn = math.cos(angle), math.sin(angle)
    return (head.origin[0] + c * local_x - sn * local_y,
            head.origin[1] + sn * local_x + c * local_y)


def _compose(
    animation: str, clip: str, t: float, solved, frame_idx: int, nframes: int,
    doc: Optional[RigDocument] = None, *, scale: int = 1, supersample: Optional[int] = None,
) -> Image.Image:
    """Draw the body and its effects."""
    doc = load_doc() if doc is None else doc
    world, params = solved
    # A keyed strike is drawn entirely by the rig (its blade is a part), so it
    # borrows no other row's effects: `smash_charge` used to inherit the
    # `charge` orb and every attack the line-blade.
    effect = animation if animation in STRIKES or animation in ACTIONS else EFFECT_ALIASES.get(animation, animation)
    size = (int(doc.frame["width"]), int(doc.frame["height"]))
    back, front = _FxLayer(size, scale), _FxLayer(size, scale)

    if effect == "slide":
        # Behind the seat and the boots, along the floor it slides on.
        back.put(_dash_lines(), (world["pelvis"].origin[0] - 62.0, 121.0), 0.0, "dash_lines", 0.7)

    if effect in {"hover", "float_glide"}:
        _place_thrusters(front, world, frame_idx, slow_fall=effect == "float_glide")

    if effect == "double_jump" and DOUBLE_JUMP_JETS[frame_idx % len(DOUBLE_JUMP_JETS)] > 0.0:
        _place_thrusters(front, world, frame_idx, slow_fall=False, burn=DOUBLE_JUMP_JETS[frame_idx % len(DOUBLE_JUMP_JETS)])

    if effect == "swim":
        # Bubbles go up from in front of the visor, as it breathes out (the
        # head's origin is its neck: the visor's front is well ahead of it).
        hx, hy = world["head"].origin
        for i in range(5):
            x = hx + 40.0 + i * 2.0 + math.sin((t + i * 0.3) * math.tau) * 2.0
            y = hy - 16.0 - ((i * 11 + frame_idx * 4) % 44)
            front.put(_disc(1 + (i % 2), None, (60, 226, 255, 150), 1, "bubble"), (x, y), 0.0, f"bubble{i}")

    # A block has no effect of its own in the sheet: the bubble of the guard is
    # the `bubble_shield` picture, and the game draws it on the body.

    hand = world["near_arm_hand"]
    base = hand.tip
    # A keyed strike carries the blade as a rig part on the hand; drawing this
    # line as well would be a second blade.
    if animation not in STRIKES and animation not in ACTIONS and effect in {
        "slash", "attack_side", "attack_up", "attack_down", "air_neutral",
        "air_forward", "air_back", "air_down", "air_up", "ledge_getup_attack",
    }:
        slash = max(0.35, float(params.get("slash", 0.0)))
        _place_blade(front, effect, base, hand.angle, slash, float(params.get("slash_arc", t)))

    if animation == "air_neutral" and frame_idx in NEUTRAL_AIR_CONTACT[1:]:
        blade = next(part for part in doc.parts if part["name"] == "blade")
        previous, _ = doc.solve(clip, doc.frame_time(clip, frame_idx - 1, nframes))
        axes = [tuple((x*K, y*K) for x, y in _sword_axis(bones, blade)) for bones in (previous, world)]
        empty = Image.new("RGBA", (int(size[0]*K), int(size[1]*K)))
        trail = swing_effects.draw_trail([empty, empty], axes=axes, window=1, inner=.32,
                                         alpha=235, blur=.35*K, core_alpha=200, edge_width=1.1*K,
                                         taper=.65, body_rgb=(226, 247, 255), core_rgb=(255, 255, 255),
                                         raster_input=True)[1]
        back.put((trail, (0, 0)), (0, 0), 0.0, "aerial_blade_trail")

    # The robot's fireball is the game's: the game draws its charge at the
    # hand in `aim` and the shot it births at the hand in `shoot`, so neither
    # row paints an orb. `charge` (the platform fighter's held charge) keeps
    # its orb.
    if effect in {"charge", "final_smash"}:
        pulse = 0.55 + 0.45 * math.sin((t + 0.1) * math.pi)
        held = (base[0] + 9.0, base[1] - 1.0)
        front.put(_disc(float(round(6 + 4 * pulse)), (25, 233, 255, 150), (193, 128, 255, 235), 2, "orb"), held, 0.0, "orb")

    # The eye laser: the game draws the beam from the front of the visor, and
    # the row makes all of the visor burn red.
    if effect in {"eye_laser", "eye_laser_crouch"}:
        _place_visor_glow(front, world, params, frame_idx, doc)

    if effect in {"hit", "shield_hit"} and frame_idx < 3:
        # Where the blow landed: in front of the guard, or on the chest.
        x, y = world["torso"].origin
        at = (x + 36.0, y - 14.0) if effect == "shield_hit" else (x + 15.0, y - 6.0)
        front.put(_hit_sparks(), at, 0.0, "hit_sparks", (1.0, 0.8, 0.45)[frame_idx])

    if effect in {"blink_out", "blink_in"}:
        # The row is a plain pose inside its portal rings and slivers. The
        # game takes the body apart: its pass over the composited body cuts
        # the picture into vertical slivers (``BodyWarp``, by the row's name).
        # Taken apart here, part by part, the teleport was a fade: the parts
        # are few and they overlap.
        root_x = (float(doc.frame.get("center_x", size[0] / 2.0)) + float(params.get("root_x", 0.0))) * K
        ground_y = (float(doc.frame.get("ground_y", size[1] - 2.0)) + float(params.get("root_y", 0.0))) * K
        if effect == "blink_out":
            _TELEPORT._place_blink_out_fx(back.rig, root_x, ground_y, K, frame_idx, nframes)
        else:
            _TELEPORT._place_blink_in_fx(back.rig, root_x, ground_y, K, frame_idx, nframes)

    body = doc.render_at(clip, t, solved=solved, scale=scale, supersample=supersample)
    if effect == "death":
        # The whole body fades as one picture: its parts do not show through
        # each other.
        body = rigdoc.faded_canvas(body, max(0.45, 1.0 - t * 0.48))

    # The dash's smear is made from the body it trails (`player_robot_v3_dash`).
    smear = float(params.get("dash_fx", 0.0)) if effect in {"dash", "dash_startup", *STRIKE_SMEAR} else 0.0
    behind, wash = None, None
    if smear > 0.01:
        source = body
        if not rigdoc.PAINTING:
            source = doc.render_at(clip, t, solved=solved, scale=scale,
                                   supersample=supersample, raster_input=True)
        behind, wash = _smear_layers(source, smear, frame_idx)

    # Through rigdoc's seams, so the part flipbook knows what the frame is made
    # of (`part_flipbook.build_rig_flipbook`).
    result = Image.new("RGBA", body.size, (0, 0, 0, 0))
    for layer in (back.reduced(), behind, body, wash, front.reduced()):
        if layer is None:
            continue
        if layer is behind or layer is wash:
            rigdoc.composite_layer(result, layer, name="dash_smear" if layer is behind else "dash_wash")
        elif layer.size == body.size:
            rigdoc.composite_canvas(result, layer)
        else:
            rigdoc.composite_scaled_layer(result, layer, scale)
    return result


def _render_back(row: str, frame_idx: int, frame_count: int, **render_options) -> Image.Image:
    """A frame of a back-view row: the back rig's body, with no effects."""
    doc = load_back_doc()
    t = doc.frame_time(row, frame_idx, frame_count)
    frame = doc.render_at(row, t, **render_options)
    result = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    rigdoc.composite_canvas(result, frame)
    return result


def _other_view(row: str, frame_idx: int, mirrored: bool) -> Optional[Tuple[RigDocument, str, int, int]]:
    """``(rig, clip, frame, frame count)`` of another view, for a frame of a
    side row drawn from the front (`FRONT_FRAMES`) or from behind
    (`BACK_FRAMES`); `None` for any other frame.

    From the front or behind the robot is one picture for each facing, so the
    frame is not mirrored. The front plays the other facing's frames in the
    other order; the back has a clip of its own for it."""
    if frame_idx in FRONT_FRAMES.get(row, ()):
        return load_front_doc(), row, front_frame(row, frame_idx, mirrored), len(FRONT_FRAMES[row])
    if frame_idx in BACK_FRAMES.get(row, ()):
        clip = MIRRORED.format(row) if mirrored else row
        return load_back_doc(), clip, back_frame(row, frame_idx), len(BACK_FRAMES[row])
    return None


def render_frame(animation: str, frame_idx: int, frame_count: int, **render_options) -> Image.Image:
    row, mirrored = _row(animation)
    view = _other_view(row, frame_idx, mirrored)
    if view is not None:
        # From the front the robot is one picture for each facing: the ear cup
        # stays at the left of the frame (from behind, at the right). It is
        # not mirrored.
        doc, clip, index, count = view
        frame = doc.render_at(clip, doc.frame_time(clip, index, count), **render_options)
        result = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        rigdoc.composite_canvas(result, frame)
        return result
    if row in BACK_ROWS:
        # From behind, the robot is the same picture for each facing: the ear
        # cup stays on its right ear, at the right of the frame. The row of the
        # other facing is thus this picture, and it is not mirrored.
        return _render_back(row, frame_idx, frame_count, **render_options)
    if row in PURE_SIDE_ROWS:
        # The pure side view, seen from the robot's other side as every side
        # row is: the picture mirrored, with the head's other ear.
        doc = load_pure_side_doc()
        t = doc.frame_time(row, frame_idx, frame_count)
        world, params = doc.solve(row, t)
        frame = _compose(row, row, t, (world, _other_side(params) if mirrored else params), frame_idx, frame_count, doc=doc, **render_options)
        return rigdoc.mirrored_canvas(frame) if mirrored else frame
    doc = load_doc()
    # A strike authors its own other-side clip (the blade stays in the hand that
    # holds it, which from this side is the far one); every other row is the
    # same pose seen from the other side.
    clip = MIRRORED.format(row) if mirrored and MIRRORED.format(row) in doc.clips else row
    t = doc.frame_time(clip, frame_idx, frame_count)
    world, params = doc.solve(clip, t)
    frame = _compose(row, clip, t, (world, _other_side(params) if mirrored else params), frame_idx, frame_count, **render_options)
    # Mirrored about the logical frame's centre, so the published frame is
    # exactly what a flip of the whole frame would place — the runtime keeps
    # the same feet anchor, negated.
    return rigdoc.mirrored_canvas(frame) if mirrored else frame


def published_frame(animation: str, frame_idx: int, frame_count: int) -> Image.Image:
    """A sheet frame as published: ``render_frame`` inside ``PUBLISH_PADDING``
    (``build_sheet``'s padding, through rigdoc's seam)."""
    pad_left, pad_top, pad_right, pad_bottom = PUBLISH_PADDING
    frame = render_frame(animation, frame_idx, frame_count)
    padded = Image.new("RGBA", (frame.width + pad_left + pad_right, frame.height + pad_top + pad_bottom), (0, 0, 0, 0))
    rigdoc.composite_canvas(padded, frame, (pad_left, pad_top))
    return padded


def frame_meta(animation: str, frame_idx: int, frame_count: int) -> dict:
    row, mirrored = _row(animation)
    view = _other_view(row, frame_idx, mirrored)
    if view is not None:
        doc, clip, index, count = view
        return _frame_meta(clip, index, count, doc)
    if row in BACK_ROWS:
        return _frame_meta(row, frame_idx, frame_count, load_back_doc())
    side_doc = load_pure_side_doc() if row in PURE_SIDE_ROWS else None
    clip = row
    if mirrored and MIRRORED.format(row) in load_doc().clips:
        clip = MIRRORED.format(row)
    meta = _frame_meta(clip, frame_idx, frame_count, side_doc)
    if mirrored:
        width = float(load_doc().frame["width"])
        meta["anchors"] = {k: [round(width - x, 3), y] for k, (x, y) in meta["anchors"].items()}
    return meta


def _frame_meta(animation: str, frame_idx: int, frame_count: int, doc: Optional[RigDocument] = None) -> dict:
    doc = load_doc() if doc is None else doc
    world, params = doc.solve(animation, doc.frame_time(animation, frame_idx, frame_count))
    head = world["head"].origin
    near_hand = world["near_arm_hand"].tip
    far_hand = world["far_arm_hand"].tip
    eye = _eye_point(doc, world, params) if any(p["name"] == EYE_LASER_FACE for p in doc.parts) else None
    return {
        "anchors": {
            **({"eye": [round(v, 3) for v in eye]} if eye is not None else {}),
            "head": [round(head[0], 3), round(head[1] - 14.0, 3)],
            "chest": [round(world["torso"].origin[0], 3), round(world["torso"].origin[1], 3)],
            "hand_l": [round(near_hand[0], 3), round(near_hand[1], 3)],
            "hand_r": [round(far_hand[0], 3), round(far_hand[1], 3)],
            "muzzle": [round(near_hand[0], 3), round(near_hand[1], 3)],
            "projectile_origin": [round(near_hand[0], 3), round(near_hand[1], 3)],
        }
    }



# ── The protagonist's slash geometry ─────────────────────────────────────────
# This swing belongs to player robot v3, not the shared robot family. The visual
# effect and hit polygon share `core/slash_envelope.py`; art samples the envelope
# densely while collision uses a coarse convex hull. `SwingDescriptor.reach` is
# the single size control, scaled from the character's collision height.
SWING = slash_envelope.PLAYER_ROBOT_SWING
#  The swing's axis must pass through the ATTACKER, and the attacker is the
# body's CENTRE — not the anchor the rest of this file measures from. `118` is
# this authoring frame's ground line (see `_translated_legacy_hitboxes`), and
# the collision body is 48 world units tall at 0.50625 world units per frame
# pixel, so its centre sits half that above the feet.
BODY_CENTER_Y = 118.0 - (48.0 / 0.50625) / 2


def _slash_poly(ox, oy, dx, dy, swing: slash_envelope.SwingDescriptor):
    """The swept region as a COARSE convex polygon, in frame pixels.

    `(ox, oy)` is where the swing starts and `(dx, dy)` its cardinal direction;
    everything about its SIZE comes from the descriptor, which the effect reads
    too.
    """
    plen = math.hypot(dx, dy) or 1.0
    ux, uy = dx / plen, dy / plen
    px, py = -uy, ux
    return [
        (
            ox + ux * swing.reach * t + px * h * swing.half,
            oy + uy * swing.reach * t + py * h * swing.half,
        )
        for t, h in swing.hull()
    ]


# The thrust: long, thin, parallel-sided. Four vertices is the whole shape.
POKE_REACH = 128 * 1.30
POKE_HALF = 128 * 0.11
# The down tilt's poke, in the 128 px frame (ground 118, centre 64): the line
# of the drawn blade at its active frames, from the column of the body down to
# the floor ahead, and past the tip as far as the slash of the poke is drawn.
# `player_robot_v3_strikes.POKE_DOWN_DEG` poses the blade on it. The robot is
# crouched, so the line starts at the height of a crouched body, not at the
# standing centre.
DOWN_POKE_ORIGIN = (64.0, 88.0)
DOWN_POKE_DEG = 13.0
DOWN_POKE_REACH = 122.0
DOWN_POKE_HALF = 11.0


def _poke_poly(ox, oy, dx, dy, reach, half):
    plen = math.hypot(dx, dy) or 1.0
    ux, uy = dx / plen, dy / plen
    px, py = -uy, ux

    def at(t, h):
        return (ox + ux * reach * t + px * h, oy + uy * reach * t + py * h)

    return [at(0.0, half), at(0.86, half), at(1.0, 0.0), at(0.86, -half), at(0.0, -half)]


# The low sweep of the down smash: a flat dome on the floor, the robot in its
# middle. Each side reaches three quarters of a forward swing.
SWEEP_HALF_WIDTH = SWING.reach * 0.78
SWEEP_HEIGHT = SWING.half * 0.82
#: How far under the floor line the dome starts: a body on the floor is in it.
SWEEP_UNDER = 8.0


def _sweep_poly(cx, ground_y, half_width, height):
    """A dome on the floor about `cx`, as a convex polygon in frame pixels."""
    steps = 8
    return [
        (
            cx + half_width * math.cos(math.pi * i / steps),
            ground_y + SWEEP_UNDER - (height + SWEEP_UNDER) * math.sin(math.pi * i / steps),
        )
        for i in range(steps + 1)
    ]


def _player_attack_hitboxes(size: Tuple[int, int]) -> Dict[str, dict]:
    """Return player-v3 attack geometry.

    Slashes use the shared swing envelope except down-tilt, which remains a
    directional thrust. `air_neutral` keeps the family's directionless ring.
    """
    w, h = size
    cx = w // 2
    body_cy = BODY_CENTER_Y - SWING.rise
    family = SideRobotGenerator().attack_hitboxes(size)

    def shaped(poly, active=(0, 1, 2)):
        """One authored shape, and a bbox DERIVED from it.

        The bbox used to be hand-written beside the poly and the two disagreed
        badly — the hull reached 1.8x further than the rectangle next to it, and
        which one hurt you depended on which system did the asking.
        """
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
        x1, y1 = int(math.ceil(max(xs))), int(math.ceil(max(ys)))
        return {
            "active_frames": list(active),
            "bbox": (x0, y0, x1 - x0, y1 - y0),
            "poly": poly,
        }

    # Start cardinal swings on the body centerline: runtime derives the effect
    # quad from attacker-to-volume centroid, so cross-axis offsets tilt the art.
    return {
        "attack_side": shaped(
            _slash_poly(cx - w * 0.06, body_cy, 1.0, 0.0, SWING)
        ),
        # The neutral attack — the one every player presses first. It had NO
        # sheet volume, so the runtime fell back to the moveset's 36x28 wu box:
        # a tenth of the forward tilt's area, and the crescent fitted to it
        # shrank with it. The same swing, a shade shorter than the tilt.
        "jab": shaped(
            _slash_poly(cx - w * 0.06, body_cy, 1.0, 0.0, SWING.scaled(reach=0.92))
        ),
        "attack_up": shaped(
            _slash_poly(cx, body_cy, 0.0, -1.0, SWING.scaled(reach=0.88, half=0.92))
        ),
        # This thrust is narrow and centered on the attacker-to-volume axis so
        # runtime quad fitting preserves its reach without tilting the art.
        "attack_down": shaped(_poke_poly(
            DOWN_POKE_ORIGIN[0], DOWN_POKE_ORIGIN[1],
            math.cos(math.radians(DOWN_POKE_DEG)), math.sin(math.radians(DOWN_POKE_DEG)),
            DOWN_POKE_REACH, DOWN_POKE_HALF,
        )),
        # Stance I's classic sweeping pogo (also Scout's Smash down-air): a
        # wide arc under the body. Its lateral reach is the design, not a
        # blade-tracking error; do not narrow it to the blade.
        "air_down": shaped(
            _slash_poly(cx, body_cy, 0.0, 1.0, SWING.scaled(reach=0.84, half=0.88)),
            active=(3, 4, 5, 6),
        ),
        "air_forward": shaped(
            _slash_poly(cx - w * 0.02, body_cy, 1.0, 0.0, SWING.scaled(reach=0.94)),
            active=(4, 5, 6),
        ),
        "air_back": shaped(
            _slash_poly(cx + w * 0.02, body_cy, -1.0, 0.0,
                        SWING.scaled(reach=0.86, half=0.94)),
            active=(4, 5, 6),
        ),
        "air_up": shaped(
            _slash_poly(cx, body_cy, 0.0, -1.0, SWING.scaled(reach=0.88, half=0.92)),
            active=(2, 3),
        ),
        # The smash attacks (Jon, 2026-10-12: "the smash attacks visual area
        # (and maybe hitbox) is far smaller than the tilts. It should probably
        # be at least the same size, maybe even slightly bigger"). They had no
        # sheet volume, as the jab had none: the runtime used the moveset's
        # boxes (56x40, 48x60 and 80x28 world units; a tilt is 99x98), and the
        # slash art is fitted to the volume. Each is its tilt's swing, larger.
        "smash_forward": shaped(
            _slash_poly(cx - w * 0.06, body_cy, 1.0, 0.0,
                        SWING.scaled(reach=1.15, half=1.12))
        ),
        "smash_up": shaped(
            _slash_poly(cx, body_cy, 0.0, -1.0, SWING.scaled(reach=1.02, half=1.06))
        ),
        # The low sweep is on the two sides of the robot at one time.
        "smash_down": shaped(_sweep_poly(cx, 118.0, SWEEP_HALF_WIDTH, SWEEP_HEIGHT)),
        # Unbound by any move, and a ring rather than a swing. Left as the
        # family authored it.
        "air_neutral": family["air_neutral"],
    }


def _translated_legacy_hitboxes() -> Dict[str, dict]:
    """Keep combat geometry at its authored 128px size.

    The SVG rig uses a larger logical canvas so a rotating roll and long boot
    flames cannot clip. Scaling the hitbox authoring with that canvas would
    incorrectly enlarge every attack, so translate the 128px geometry into the
    new root/ground coordinate system without changing its dimensions.
    """
    hitboxes: Dict[str, dict] = _player_attack_hitboxes((128, 128))
    dx = load_doc().frame["center_x"] - 64.0
    dy = load_doc().frame["ground_y"] - 118.0
    for spec in hitboxes.values():
        bbox = spec.get("bbox")
        if bbox is not None:
            x, y, w, h = bbox
            spec["bbox"] = (int(round(x + dx)), int(round(y + dy)), w, h)
        poly = spec.get("poly")
        if poly is not None:
            spec["poly"] = [
                (round(float(x) + dx, 4), round(float(y) + dy, 4))
                for x, y in poly
            ]
    return hitboxes


def _sword_axis(world, blade):
    hand = world[blade["bone"]]
    dx, dy = rotate_point((39.0, 0.0), hand.angle - blade["rest_angle"])
    return hand.origin, (hand.origin[0] + dx, hand.origin[1] + dy)


def sword_hitboxes(doc: RigDocument) -> Dict[str, dict]:
    """The neutral aerial's volume, sampled from the hand that draws the sword:
    the blade goes round the body, so no one crescent is its swing. Each other
    aerial is one cut and strikes in its slash (`_player_attack_hitboxes`)."""
    row = "air_neutral"
    blade = next(part for part in doc.parts if part["name"] == "blade")
    frames = next(count for name, count, _ in ROBOT_ROWS if name == row)
    axes = [_sword_axis(doc.solve(row, doc.frame_time(row, i, frames))[0], blade) for i in range(frames)]
    return {row: swing_effects.strike_track_hitbox(axes, {
        "effect": "trail",
        "trail": {"window": 1, "inner": .32, "blade_width": 13.0},
        "hitbox": {"active": list(NEUTRAL_AIR_CONTACT), "inflate": 5.0},
    })}


# --- Authored gameplay collision box -----------------------------------------
#
# The sheet builder's default body box is the idle frame's ALPHA bbox, and for
# v3 that measured x 79..149, y 57..157 — which is wrong in two ways a player
# feels:
#
#   * the TOP sat at y=57, on a 7..14 px antenna spike. The head proper starts
#     at y≈67, so ~10 px of the collider was empty air above their head;
#   * the WIDTH came from the arms at full span (x 79..148 across y 87..97).
#     The torso and legs are 47..56 px wide, so they collided with walls on
#     outstretched arms.
#
# Stated here instead of measured, the same way Mary-O's forms author theirs.
#  the BASE and the feet anchor are deliberately unchanged (bottom edge 158,
# `feet_pixel` 114.0/157.0): this is a collider change, not a change to where they
# stand, and moving both at once would make the standing shift look like a
# physics regression.
BODY_BOX_TOP_PX = 67       # head crest, antenna excluded
BODY_BOX_BOTTOM_PX = 158   # unchanged — the shoe line the old box already used
BODY_BOX_WIDTH_PX = 57     # torso/legs, not the arm span (was 71)
BODY_BOX_CENTER_X = 114.5  # unchanged centroid of the old box


def body_metrics(fw: int, fh: int):
    """Author the gameplay body in the published padded-frame coordinates."""
    pad_left, pad_top, _pad_right, _pad_bottom = PUBLISH_PADDING
    x = int(round(BODY_BOX_CENTER_X - BODY_BOX_WIDTH_PX / 2.0)) + pad_left
    box = {
        "x": x,
        "y": BODY_BOX_TOP_PX + pad_top,
        "w": BODY_BOX_WIDTH_PX,
        "h": BODY_BOX_BOTTOM_PX - BODY_BOX_TOP_PX,
    }
    # Preserve the authored logical-frame feet point, translated by the same
    # publish padding as the rendered robot. The normalized anchor must then be
    # recomputed against the padded frame dimensions supplied by build_sheet.
    feet_x, feet_y = 114.0 + pad_left, 157.0 + pad_top
    return {
        "body_pixel_bbox": box,
        "feet_pixel": {"x": feet_x, "y": feet_y},
        "feet_anchor_norm": {
            "x": round(feet_x / fw - 0.5, 6),
            "y": round(0.5 - feet_y / fh, 6),
        },
    }


#: Locomotion loops, published as tweened clips (both sides); every other clip
#: steps (see `docs/systems/rigged-sprites.md`).
TWEENED_ROWS = tuple(
    name
    for row in ("walk", "run", "crouch_walk", "climb", "wall_climb", "walk_away", "swim")
    for name in (row, MIRRORED.format(row))
)


def pose_tracks() -> Tuple[str, ...]:
    """The parts that glide from pose to pose also when their picture changes.

    From behind, an upright pose of a part is stored as another picture than a
    leaned one. Such a part held still until the next pose while the rest of
    the body moved, so a bow or a hat slid off the head as Scout climbed."""
    return tuple(part["name"] for part in load_back_doc().data["parts"])


def render(out_dir: str | Path, **opts):
    return _render_with_products(out_dir, **opts)[0]


def build_part_flipbook():
    """The part flipbook of every row (``part_flipbook.build_rig_flipbook``)."""
    from ...authoring.part_flipbook import build_rig_flipbook

    size = (FRAME_SIZE[0] + PUBLISH_PADDING[0] + PUBLISH_PADDING[2], FRAME_SIZE[1] + PUBLISH_PADDING[1] + PUBLISH_PADDING[3])
    feet = body_metrics(*size)["feet_pixel"]
    flipbook = build_rig_flipbook(TARGET_NAME, ROWS, published_frame, None, (feet["x"], feet["y"]), size, TWEENED_ROWS)
    flipbook.landmarks.update(pose_landmarks(flipbook))
    flipbook.gait_cycle_px.update(cycle_travel())
    return flipbook


def remembered_frame_meta():
    """``frame_meta`` remembered for one render, by its whole argument tuple:
    with the loaded rig documents, the row, frame and frame count decide
    the document, view, clip, phase and side a frame is solved from. The
    sheet's metadata and the eye landmarks then solve each frame once. Each
    call returns its own copy."""
    known: Dict[tuple, dict] = {}

    def remembered(animation: str, frame_idx: int, frame_count: int) -> dict:
        key = (animation, frame_idx, frame_count)
        if key not in known:
            known[key] = frame_meta(*key)
        return copy.deepcopy(known[key])

    return remembered


def eye_landmarks(flipbook, meta=frame_meta) -> Dict[str, list]:
    """Each row's eye per frame, from its feet in the published (padded) frame."""
    density = flipbook.texel_scale
    landmarks = {}
    for row, count, _duration in ROWS:
        frames = []
        for index in range(count):
            eye = meta(row, index, count)["anchors"].get("eye")
            frames.append({"eye": ((eye[0] + PUBLISH_PADDING[0]) * density - flipbook.feet[0],
                                   (eye[1] + PUBLISH_PADDING[1]) * density - flipbook.feet[1])} if eye else {})
        if any(frames):
            landmarks[row] = frames
    return landmarks


def pose_landmarks(flipbook, meta=frame_meta) -> Dict[str, list]:
    from ...authoring.part_flipbook import fixed_pose_landmark

    row = "chair_sit_idle"
    rig = load_doc()
    world, _ = rig.solve(row, 0.0)
    point = world["pelvis"].to_world((0.0, 7.0))
    transform = {"dx": PUBLISH_PADDING[0], "dy": PUBLISH_PADDING[1]}
    marks = eye_landmarks(flipbook, meta)
    seat = fixed_pose_landmark(flipbook, row, "seat", point, transform).get(row)
    if seat is not None:
        marks[row] = [dict(eye, **contact) for eye, contact in zip(marks.get(row, [{}] * len(seat)), seat)]
    return marks


def _render_with_products(out_dir: str | Path, **opts):
    """``(outputs, {"parts": flipbook})``: the published files, and the part
    flipbook they include, for a test to recompose."""
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hitboxes = {**_translated_legacy_hitboxes(), **sword_hitboxes(load_doc())}
    meta = remembered_frame_meta()
    outputs = build_sheet(
        parts=True,
        part_texel_scale=PART_TEXEL_SCALE,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=render_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        frame_meta_fn=meta,
        auto_crop=False,
        frame_padding=PUBLISH_PADDING,
        actor_metadata=ACTOR_METADATA,
        sheet_tuning={"collision_scale": 1.65},
        body_metrics_fn=body_metrics,
        animation_key_map={name: name for name in ANIMATION_ORDER},
        mirror_of=MIRROR_OF,
        attack_hitboxes=hitboxes,
        # ⛔ still not the MEASURED road. `block`'s alpha union is 128 px wide
        # and `dash`'s 143 against a 57 px torso, so a body that followed the
        # art inflates every time they flourish — which is what `pose_bodies`
        # stays `"authored"` to refuse.
        #
        # What changed is that refusing the measurement used to mean refusing
        # per-pose geometry altogether: every row fell through to the one static
        # rectangle, so a crouched robot's body was its standing body and the
        # only pose the sheet could describe was standing. These rects are
        # solved from the rig's own skeleton with margins calibrated so `idle`
        # reproduces `body_metrics` to the pixel — the same authored box,
        # extended to the poses it was never asked about. Arms and antenna are
        # excluded, which is what keeps `block` at 58 rather than 128.
        hurtbox_parts=hurtbox_parts_for_rows(ROBOT_ROWS),
        pose_bodies="authored",
        tween_rows=TWEENED_ROWS,
        pose_tracks=pose_tracks(),
    )
    keys = (
        "spritesheet", "yaml", "ron", "actor", "canonical",
        "canonical_transparent", "preview",
    )
    paths = [Path(outputs[key]) for key in keys if outputs.get(key)]
    # A canonical-only render (a portrait) publishes no sheet, so no flipbook.
    if rendering_canonical_only():
        return paths, {"outputs": outputs}
    from ...authoring.part_flipbook import write_part_first

    if outputs.get("flipbook") is not None:
        outputs["flipbook"].gait_cycle_px.update(cycle_travel())
    parts = write_part_first(outputs, out_dir, lambda flipbook: pose_landmarks(flipbook, meta))
    flipbook = outputs.get("flipbook")
    if parts is None:
        flipbook = build_part_flipbook()
        parts = flipbook.write(out_dir)
    return paths + [write_scout_body_rig(out_dir)] + list(parts.values()), {"parts": flipbook, "outputs": outputs}


def write_scout_body_rig(out_dir: Path) -> Path:
    """The visual body rig (``_player_robot_v3_body_rig``) of the side rows,
    relative to the sheet's feet pixel."""
    from ._player_robot_v3_body_rig import write_body_rig

    excluded = set(BACK_ROWS) | set(PURE_SIDE_ROWS) | {
        row for row, _count, _ms in ROBOT_ROWS if FRONT_FRAMES.get(row) or BACK_FRAMES.get(row)
    }
    pad_left, pad_top, pad_right, pad_bottom = PUBLISH_PADDING
    feet = body_metrics(FRAME_SIZE[0] + pad_left + pad_right, FRAME_SIZE[1] + pad_top + pad_bottom)["feet_pixel"]
    return write_body_rig(TARGET_NAME, ROBOT_ROWS, MIRRORED, load_doc(), excluded,
                          (feet["x"] - pad_left, feet["y"] - pad_top), out_dir)


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        render_frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
        frame_padding=PUBLISH_PADDING,
    )


__all__ = [
    "ACTOR_METADATA", "ANIMATION_ORDER", "FRAME_SIZE", "ROWS", "TARGET_NAME",
    "build_part_flipbook", "frame_meta", "load_back_doc", "load_doc", "load_pure_side_doc", "published_frame", "render",
    "render_canonical", "render_frame",
    "render_portraits",
]


# The robot's portrait viewport in his 224x224 rig canvas. Measured off the idle
# pose; his `head` bone sits at (113, 110), which is the neck, and `frame_meta`
# already carries the same knowledge as its own `head[1] - 14.0` offset.
#
# The view is wider than his face on purpose: the headphone and antenna sit off
# to one side and are half of how he reads. Cropping to the visor alone gave a
# symmetrical white oval that could have been any robot.
_PORTRAIT_FACE = FaceGuide(
    center_x=114.0,
    center_y=84.0,
    width=56.0,
    height=48.0,
    source_width=224.0,
    source_height=224.0,
)
_PORTRAIT_VIEW_WIDTH = 82.0
_PORTRAIT_CENTER_Y = 86.0
_PORTRAIT_RENDER_SCALE = 3


def render_portraits(out_dir: str | Path, **opts):
    """Publish the protagonist's close-ups natively from his paper-doll rig.

    He is the character this whole engine is about and he had no portrait hook,
    so the grid drew him from the canonical fallback -- one frozen frame.
    """
    del opts
    doc = load_doc()

    def frame(animation: str, index: int, count: int) -> Image.Image:
        source = doc.render_at(
            animation,
            doc.frame_time(animation, index, count),
            supersample=4,
            scale=_PORTRAIT_RENDER_SCALE,
        )
        return render_framed_portrait(
            source,
            _PORTRAIT_FACE,
            view_width=_PORTRAIT_VIEW_WIDTH,
            center_y=_PORTRAIT_CENTER_Y,
        )

    def loop(animation: str, count: int, duration_ms: int) -> PortraitClip:
        return PortraitClip.loop(
            tuple(frame(animation, index, count) for index in range(count)),
            duration_ms,
        )

    clips = {
        "default": loop("idle", 8, 148),
        "portrait": PortraitClip.still(frame("idle", 2, 8)),
    }
    return write_portrait_sheet(
        TARGET_NAME, clips, Path(out_dir), still_clip="portrait"
    )
