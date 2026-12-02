"""Articulated woolly_mammoth target."""
from ._proboscidean_family import ProboscideanArt, MAMMOTH

_art = ProboscideanArt(MAMMOTH)
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame
_render_frame = render_frame


def render(out_dir, **opts):
    return _art.render(out_dir, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
