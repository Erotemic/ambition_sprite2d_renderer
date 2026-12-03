"""Horse target; anatomy and gait are shared by the equine family."""
from ._equine_family import EquineArt, LAND_POSTURE

_art = EquineArt('horse', posture=LAND_POSTURE)
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
BODY_BOX = _art.BODY_BOX
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame


def render(out_dir, **opts):
    return _art.render(out_dir, **opts)
