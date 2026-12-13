"""Publish the wyvern from the shared dragon anatomy."""
from ._dragon_variants import WyvernArt

_art = WyvernArt()
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
BODY_BOX = _art.BODY_BOX
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame


def render(out_dir, **opts):
    return _art.render(out_dir, attack_hitboxes={
        'attack_side': _art.bite_hitbox('attack_side', _art.BITE_CONTACT),
        'dive': _art.bite_hitbox('dive', _art.DIVE_CONTACT),
    }, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
