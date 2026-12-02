"""Original oni gatekeeper, now a preset of the brute humanoid family."""
from ._brute_humanoid import BruteArt
from ._brute_presets import ONI

_art = BruteArt(ONI)
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
BODY_BOX = _art.BODY_BOX
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame
render = _art.render

TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
