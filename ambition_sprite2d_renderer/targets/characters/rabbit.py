"""Publish the rabbit from the shared lagomorph rig."""
from ._lagomorph import LagomorphArt

_art = LagomorphArt('rabbit')
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
BODY_BOX = _art.BODY_BOX
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame


def published_frame(animation, frame_idx, frame_count):
    """One logical publication frame, for independent actor preview cards."""
    return render_frame(animation, frame_idx, frame_count)


def render(out_dir, **opts):
    return _art.render(out_dir, **opts)
