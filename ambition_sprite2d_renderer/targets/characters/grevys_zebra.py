"""Grevy's zebra target."""
from ._zebra_family import ZebraArt

ART = ZebraArt('grevys_zebra')
TARGET_NAME = ART.TARGET_NAME
FRAME_SIZE = ART.FRAME_SIZE
GROUND = ART.GROUND
BODY_BOX = ART.BODY_BOX
ROWS = ART.ROWS
TWEENS = ART.TWEENS
ACTOR_METADATA = ART.ACTOR_METADATA
render_frame = ART.render_frame


def render(out_dir, **opts):
    return ART.render(out_dir, **opts)
