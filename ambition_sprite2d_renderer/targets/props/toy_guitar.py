"""Toy guitar: the plastic controller of a rhythm game.

It has five coloured buttons for frets, a strum bar for strings and a whammy
bar, and it is a held item: whoever has it plays a riff with it, and the notes
hit people. The game holds it by the ``grip``, on the buttons, with its neck to
the RIGHT (+X). See ``_held_prop_common`` for the shared contract.

The buttons have the colours of the note track that the riff runs on
(`HighwayLook::classic` of the game), from the headstock.

Animations:

- ``idle``: one frame.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring.draw_recorder import rasterize_svg
from ...authoring.sheet_build import build_sheet
from . import _held_prop_common as hp

TARGET_NAME = "toy_guitar"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
)

FRAME_SIZE = (320, 128)
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 200)]
#: The neck's middle line, the hand on the buttons, the ends of the guitar.
CY = 66.0
GRIP_X, BUTT_X, TIP_X = 238.0, 10.0, 312.0

# The lanes of the note track (`HighwayLook` in `bevy_note_highway`).
BUTTONS = ("#ff2973", "#ff990f", "#99f21f", "#1a6bff", "#a833ff")
INK = "#120d14"

#: The body: a long lower bout, and two horns of different lengths.
BODY = (
    "M 22,66 C 12,48 16,24 38,17 C 56,11 70,22 84,24 C 98,26 108,14 126,8 C 138,4 146,10 139,19 "
    "C 131,29 124,38 128,48 L 131,54 L 131,78 C 124,84 118,92 125,100 C 131,107 128,114 117,112 "
    "C 101,109 92,99 78,102 C 62,106 50,116 34,109 C 14,100 12,82 22,66 Z"
)
GUARD = (
    "M 60,50 C 74,40 92,42 104,40 C 114,38 119,42 121,50 L 131,54 L 131,78 L 120,82 C 110,88 98,84 84,87 "
    "C 68,90 54,86 51,76 C 48,66 52,56 60,50 Z"
)


def _button(x: float, colour: str) -> str:
    return (
        f'<rect x="{x}" y="{CY - 13}" width="13.5" height="25" rx="3.2" fill="{INK}"/>'
        f'<rect x="{x + 1.4}" y="{CY - 12.6}" width="10.7" height="22.6" rx="2.6" fill="{colour}"/>'
        f'<rect x="{x + 1.4}" y="{CY + 3.6}" width="10.7" height="6.4" rx="2.6" fill="#000" opacity="0.24"/>'
        f'<rect x="{x + 2.9}" y="{CY - 10.8}" width="7.7" height="4.6" rx="2.2" fill="#fff" opacity="0.72"/>'
    )


def _svg() -> str:
    w, h = FRAME_SIZE
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>'
        '<radialGradient id="burst" cx="0.52" cy="0.46" r="0.62"><stop offset="0" stop-color="#ff5a4c"/>'
        '<stop offset="0.55" stop-color="#dd2433"/><stop offset="1" stop-color="#7c0d22"/></radialGradient>'
        '<linearGradient id="cream" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffaf0"/>'
        '<stop offset="1" stop-color="#dccfb4"/></linearGradient>'
        '<linearGradient id="neck" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5d5a6c"/>'
        '<stop offset="0.35" stop-color="#312e3b"/><stop offset="1" stop-color="#1a1820"/></linearGradient>'
        '<linearGradient id="steel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>'
        '<stop offset="0.5" stop-color="#c4cad8"/><stop offset="1" stop-color="#747c90"/></linearGradient></defs>',
        # The side of the shell shows under it, so it has a thickness.
        f'<path d="{BODY}" transform="translate(1.5,5)" fill="#4f0716" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>',
        f'<path d="{BODY}" fill="url(#burst)" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
        # The light along the upper edge, and the seam of the two half shells.
        '<path d="M 24,50 C 22,34 32,24 46,22 C 60,21 72,31 88,31 C 102,30 112,20 126,14" fill="none" stroke="#ffb3a4" '
        'stroke-width="3.4" stroke-linecap="round" opacity="0.9"/>',
        '<path d="M 26,84 C 26,98 38,104 50,100" fill="none" stroke="#ff8d80" stroke-width="2.2" stroke-linecap="round" opacity="0.5"/>',
        # The neck goes under the guard. It has no strings.
        f'<path d="M 270,{CY - 9} C 280,{CY - 20} 292,{CY - 22} 306,{CY - 18} C 313,{CY - 15} 311,{CY - 8} 304,{CY - 5} '
        f'C 311,{CY + 1} 308,{CY + 11} 298,{CY + 12} C 288,{CY + 14} 280,{CY + 11} 270,{CY + 9} Z" '
        f'fill="url(#neck)" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
        f'<rect x="112" y="{CY - 11}" width="164" height="22" rx="2.5" fill="url(#neck)" stroke="{INK}" stroke-width="4"/>',
        f'<path d="M 134,{CY - 7.5} L 196,{CY - 7.5}" stroke="#8c89a0" stroke-width="1.8" stroke-linecap="round"/>',
    ]
    out += [f'<path d="M {x},{CY - 8} L {x},{CY + 8}" stroke="#0d0c11" stroke-width="1.6"/>' for x in (146, 160, 174, 187)]
    # Pegs that do nothing, on the headstock.
    out += [f'<circle cx="{x}" cy="{y}" r="3.1" fill="url(#steel)" stroke="{INK}" stroke-width="1.3"/>'
            for x, y in ((284, CY - 11), (294, CY - 13), (303, CY - 12), (286, CY + 5), (297, CY + 5))]
    out += [_button(256.0 - 15.2 * i, colour) for i, colour in enumerate(BUTTONS)]
    out += [
        f'<path d="{GUARD}" fill="url(#cream)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
        '<path d="M 62,54 C 76,45 94,47 106,44.5" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>',
        # The strum bar lies along the neck in its slot, and is flicked up
        # and down.
        f'<rect x="74" y="{CY - 11}" width="44" height="20" rx="5" fill="#26232e" stroke="{INK}" stroke-width="1.6"/>',
        f'<rect x="78" y="{CY - 5.6}" width="36" height="9.4" rx="4" fill="url(#steel)" stroke="{INK}" stroke-width="1.8"/>',
        f'<path d="M 82,{CY - 2.8} L 110,{CY - 2.8}" stroke="#fff" stroke-width="1.7" stroke-linecap="round"/>',
        # The two menu buttons and the badge.
        f'<circle cx="62" cy="{CY - 1}" r="4.1" fill="#26232e" stroke="{INK}" stroke-width="1"/>',
        f'<circle cx="61" cy="{CY - 2.4}" r="1.3" fill="#8f8ba6"/>',
        f'<circle cx="65" cy="{CY + 11.5}" r="4.1" fill="#26232e" stroke="{INK}" stroke-width="1"/>',
        f'<circle cx="64" cy="{CY + 10.1}" r="1.3" fill="#8f8ba6"/>',
        '<path d="M 36,57 l 2.9,6 l 6.6,0.8 l -4.8,4.5 l 1.3,6.5 l -6,-3.2 l -5.8,3.2 l 1.2,-6.5 l -4.8,-4.5 l 6.5,-0.8 Z" '
        f'fill="#ffd84a" stroke="{INK}" stroke-width="1.7" stroke-linejoin="round"/>',
        # The whammy bar bends out past the lower edge.
        '<path d="M 72,82 C 82,92 96,95 112,103" fill="none" stroke="#120d14" stroke-width="7.4" stroke-linecap="round"/>',
        '<path d="M 72,82 C 82,92 96,95 112,103" fill="none" stroke="#c9cfdd" stroke-width="3.8" stroke-linecap="round"/>',
        '<path d="M 104,99.4 L 112,103" stroke="#f3f0ea" stroke-width="5" stroke-linecap="round"/>',
        f'<circle cx="72" cy="82" r="4.6" fill="url(#steel)" stroke="{INK}" stroke-width="1.6"/>',
        "</svg>",
    ]
    return "".join(out)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    del frame_idx, nframes
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    return rasterize_svg(_svg(), FRAME_SIZE)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del anim, frame_idx, nframes
    return hp.anchor_meta({"grip": (GRIP_X, CY), "tip": (TIP_X, CY), "butt": (BUTT_X, CY)})


ACTOR_METADATA = {
    "actor": {"character_id": "prop_toy_guitar", "display_name": "Toy Guitar"},
    "body": {
        "body_plan": "Prop",
        "body_kind": "Weapon",
        "mass_class": "Light",
        "locomotion_hint": "Held",
        "traits": ["prop", "toy_guitar", "instrument", "plastic"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "sockets": {
        name: {"source": f"{TARGET_NAME}.geometry", "point": {"x": x, "y": CY}}
        for name, x in (("grip", GRIP_X), ("tip", TIP_X), ("butt", BUTT_X))
    },
    "tags": ["prop", "toy_guitar", "instrument"],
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
