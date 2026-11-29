"""Named appearance preset from the shared Faerie rig."""
from . import faerie as family

STYLE = family.NEUTRAL
TARGET_NAME = STYLE.target
FRAME_SIZE = family.FRAME_SIZE
BODY_BOX = family.BODY_BOX
ROWS = family.ROWS
ACTOR_METADATA = family.actor_metadata(STYLE)


def _render_frame(anim, i, n):
    return family._render_frame(anim, i, n, STYLE)


def render(out_dir, **opts):
    return family.render_variant(STYLE, out_dir, **opts)
