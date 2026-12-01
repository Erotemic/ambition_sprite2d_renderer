"""Serious Bismuth: a business-attired variant of the crystal creature."""
from pathlib import Path
from .bismuth_elemental import SERIOUS, metadata, publish

TARGET_NAME = SERIOUS.target
ACTOR_METADATA = metadata(SERIOUS)


def render(out_dir: str|Path,**opts):
    return publish(SERIOUS, out_dir, actor_metadata=ACTOR_METADATA, **opts)
