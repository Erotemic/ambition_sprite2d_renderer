"""Portal sword: a blade that cuts the two ends of a portal.

A held item. The game pins it at the ``grip`` and turns it with the swing; see
``_held_prop_common`` for the shared authoring contract. It is drawn with its
point to the RIGHT (+X), as the inventory icon draws it: plain steel, a brass
guard, and the portal gun's two colours. The near half of the edge is lit
blue and the far half orange, and the two meet at a notch in the blade.

Animations:

- ``idle``: one frame.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...authoring.svg_parts import _svg_to_png_bytes
from . import _held_prop_common as hp

TARGET_NAME = "portal_sword"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
)

FRAME_SIZE = (208, 60)
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 200)]

CY = 30.0
BUTT_X, GRIP_X, GUARD_X, TIP_X = 8.0, 32.0, 54.0, 200.0

INK = "#15171b"
BLUE, BLUE_HI = "#27a7ff", "#bfe6ff"
ORANGE, ORANGE_HI = "#ff8a1f", "#ffe0b8"


def _svg() -> str:
    w, h = FRAME_SIZE
    s = hp.SUPER
    blade = "M56 19 L112 17 L118 23 L124 17 L174 18.5 Q190 21 200 30 Q190 39 174 41.5 L124 43 L118 37 L112 43 L56 41 Z"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w * s}" height="{h * s}" viewBox="0 0 {w} {h}">
<defs><clipPath id="blade"><path d="{blade}"/></clipPath></defs>
<g stroke-linejoin="round" stroke-linecap="round">
  <!-- the blade: each half's edges in its portal's colour, steel between -->
  <g clip-path="url(#blade)">
    <rect x="50" y="10" width="68" height="40" fill="{BLUE}"/>
    <rect x="118" y="10" width="86" height="40" fill="{ORANGE}"/>
    <path d="M56 22.5 L111 21 L118 27 L118 33 L111 39 L56 37.5 Z" fill="#c9d3dc"/>
    <path d="M118 27 L125 21 L173 22.5 Q186 25 194 30 Q186 35 173 37.5 L125 39 L118 33 Z" fill="#c9d3dc"/>
    <path d="M56 30 L194 30 Q186 35 173 37.5 L125 39 L118 33 L111 39 L56 37.5 Z" fill="#93a1ae"/>
    <path d="M58 24.6 L110 23.2 M126 23.2 L172 24.6" stroke="#ffffff" stroke-width="2" fill="none"/>
    <path d="M56 19.8 L112 17.9" stroke="{BLUE_HI}" stroke-width="1.6"/>
    <path d="M124 17.9 L174 19.4 Q188 21.8 197 29" stroke="{ORANGE_HI}" stroke-width="1.6" fill="none"/>
  </g>
  <path d="{blade}" fill="none" stroke="{INK}" stroke-width="2.4"/>
  <!-- the handle, wrapped, and its pommel -->
  <rect x="14" y="24.5" width="38" height="11" rx="3" fill="#3a2a22" stroke="{INK}" stroke-width="2"/>
  <path d="M21 25.5 L18 34.5 M29 25.5 L26 34.5 M37 25.5 L34 34.5 M45 25.5 L42 34.5" stroke="#7b5b45" stroke-width="2.2"/>
  <circle cx="13" cy="30" r="6.2" fill="#dbad58" stroke="{INK}" stroke-width="2"/>
  <circle cx="12" cy="28.6" r="2" fill="#fff0bc"/>
  <!-- the guard: one horn for each end -->
  <path d="M50 8 Q57 5 60 11 L60 49 Q57 55 50 52 L51 30 Z" fill="#dbad58" stroke="{INK}" stroke-width="2.2"/>
  <path d="M53.5 12 L54 27" stroke="#fff0bc" stroke-width="2"/>
  <circle cx="55.4" cy="11.6" r="3" fill="{BLUE}" stroke="{INK}" stroke-width="1.2"/>
  <circle cx="55.4" cy="48.4" r="3" fill="{ORANGE}" stroke="{INK}" stroke-width="1.2"/>
</g></svg>"""


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    del frame_idx, nframes
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    canvas = Image.open(io.BytesIO(_svg_to_png_bytes(_svg(), 96.0))).convert("RGBA")
    return hp.finalize(canvas, FRAME_SIZE)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del anim, frame_idx, nframes
    return hp.anchor_meta({"grip": (GRIP_X, CY), "tip": (TIP_X, CY), "butt": (BUTT_X, CY)})


ACTOR_METADATA = {
    "actor": {"character_id": "prop_portal_sword", "display_name": "Portal Sword"},
    "body": {
        "body_plan": "Prop",
        "body_kind": "Weapon",
        "mass_class": "Light",
        "locomotion_hint": "Held",
        "traits": ["prop", "portal_sword", "weapon", "portal"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "sockets": {
        "grip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": GRIP_X, "y": CY}},
        "tip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": TIP_X, "y": CY}},
        "butt": {"source": f"{TARGET_NAME}.geometry", "point": {"x": BUTT_X, "y": CY}},
    },
    "tags": ["prop", "portal_sword", "weapon"],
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
