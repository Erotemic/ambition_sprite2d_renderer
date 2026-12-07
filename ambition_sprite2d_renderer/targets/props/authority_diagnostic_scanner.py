"""Gate Authority handheld diagnostic scanner.

A compact rugged field instrument with a ring-emitter head, short aerial and
a small display. It is authored as a separate held prop so characters can
equip it independently of the Gate Authority uniform.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet
from . import _held_prop_common as hp
from ambition_sprite2d_renderer.core.draw import blending_draw

TARGET_NAME = "authority_diagnostic_scanner"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
)

FRAME_SIZE = (64, 64)
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 200)]

BODY = (83, 97, 122, 255)
BODY_DARK = (43, 51, 68, 255)
BODY_LIGHT = (127, 141, 170, 255)
GOLD = (214, 179, 99, 255)
GLOW = (240, 189, 98, 255)
SCREEN = (31, 36, 49, 255)

SCALE = 1.12
ANGLE = math.radians(-32.0)
UX, UY = math.cos(ANGLE), math.sin(ANGLE)
NX, NY = -UY, UX
CX, CY = 28.0, 36.0


def _pt(s: float, w: float) -> tuple[float, float]:
    return (CX + SCALE * (UX * s + NX * w), CY + SCALE * (UY * s + NY * w))


def _circle(x: float, y: float, r: float, n: int = 20):
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in (i * math.tau / n for i in range(n))]


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    del frame_idx, nframes
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    canvas = hp.new_super(FRAME_SIZE)
    d = blending_draw(canvas)
    p = hp.px
    def poly(points, fill, outline=None, width=1):
        d.polygon([(p(x), p(y)) for x, y in points], fill=fill, outline=outline)
    # Grip and body
    poly([_pt(-8.0, 2.4), _pt(3.0, 2.8), _pt(3.0, -2.8), _pt(-8.0, -2.4)], BODY_DARK)
    poly([_pt(2.5, 4.3), _pt(15.6, 4.7), _pt(18.1, 2.1), _pt(18.1, -2.1), _pt(15.6, -4.7), _pt(2.5, -4.3)], BODY, outline=BODY_DARK)
    poly([_pt(5.3, 2.8), _pt(11.3, 3.0), _pt(11.3, -3.0), _pt(5.3, -2.8)], BODY_LIGHT)
    poly([_pt(6.0, 2.0), _pt(10.4, 2.1), _pt(10.4, -2.1), _pt(6.0, -2.0)], SCREEN)
    for off in (-1.1, 0.0, 1.1):
        d.line([(p(_pt(6.6, off)[0]), p(_pt(6.6, off)[1])), (p(_pt(9.5, off)[0]), p(_pt(9.5, off)[1]))], fill=GLOW, width=max(1, int(p(0.8))))
    # Emitter ring
    head = _pt(18.9, 0.0)
    poly(_circle(head[0], head[1], SCALE * 4.4), GOLD, outline=BODY_DARK)
    poly(_circle(head[0], head[1], SCALE * 2.6), BODY_DARK)
    d.line([(p(_pt(15.5, 0.0)[0]), p(_pt(15.5, 0.0)[1])), (p(_pt(22.2, 0.0)[0]), p(_pt(22.2, 0.0)[1]))], fill=GOLD, width=max(1, int(p(1.1))))
    # Antenna
    ant = [_pt(12.8, 3.7), _pt(14.3, 8.2), _pt(16.0, 9.0)]
    d.line([(p(x), p(y)) for x, y in ant], fill=BODY_DARK, width=max(1, int(p(1.2))))
    d.line([(p(x), p(y)) for x, y in ant], fill=BODY_LIGHT, width=max(1, int(p(0.55))))
    # Accent studs and cable tail
    for s in (1.0, 3.0, 13.2):
        c = _pt(s, -3.5 if s < 10 else 4.0)
        poly(_circle(c[0], c[1], SCALE * 0.7, 12), GOLD)
    cable = [_pt(-3.9, -1.4), _pt(-8.1, -5.4), _pt(-10.6, -8.2)]
    d.line([(p(x), p(y)) for x, y in cable], fill=GOLD, width=max(1, int(p(0.8))))
    d.line([(p(x), p(y)) for x, y in cable], fill=BODY_DARK, width=max(1, int(p(0.35))))
    return hp.finalize(canvas, FRAME_SIZE)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del anim, frame_idx, nframes
    grip = _pt(-2.0, 0.0)
    tip = _pt(23.3, 0.0)
    butt = _pt(-10.7, -8.1)
    return hp.anchor_meta({"grip": grip, "tip": tip, "butt": butt})


ACTOR_METADATA = {
    "actor": {"character_id": "prop_authority_diagnostic_scanner", "display_name": "Authority Diagnostic Scanner"},
    "body": {
        "body_plan": "Prop",
        "body_kind": "Pickup",
        "mass_class": "Light",
        "locomotion_hint": "Pickup",
        "traits": ["prop", "authority", "scanner", "diagnostic", "pickup"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "sockets": {
        "grip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": _pt(-2.0, 0.0)[0], "y": _pt(-2.0, 0.0)[1]}},
        "tip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": _pt(23.3, 0.0)[0], "y": _pt(23.3, 0.0)[1]}},
        "butt": {"source": f"{TARGET_NAME}.geometry", "point": {"x": _pt(-10.7, -8.1)[0], "y": _pt(-10.7, -8.1)[1]}},
    },
    "tags": ["prop", "authority", "scanner", "pickup"],
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=opts.get("frame_size") or FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        auto_crop=True,
        crop_margin=3,
        actor_metadata=ACTOR_METADATA,
    )
    return [
        outputs["canonical"],
        outputs["canonical_transparent"],
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        outputs["preview"],
    ]


__all__ = ["ACTOR_METADATA", "FRAME_SIZE", "ROWS", "TARGET_NAME", "render"]
