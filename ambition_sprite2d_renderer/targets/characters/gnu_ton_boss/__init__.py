"""GNU Ton boss character — multi-file tack-on target.

A multi-file character package. Same shape as
[`mockingbird_boss`](../mockingbird_boss/__init__.py): the package
ships its own :mod:`.sprite_generator` and the ``__init__.py``
exposes the discovery API on top of it.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from ....authoring.portrait import (
    PortraitClip,
    render_canonical_portrait,
    write_portrait_sheet,
)
from ....authoring.sheet_build import write_canonical
from . import sprite_generator

TARGET_NAME = sprite_generator.TARGET_NAME
SHEET_FILES = list(sprite_generator.OUTPUT_FILES)
ACTOR_METADATA = sprite_generator.ACTOR_METADATA
# The multipart boss ships a folder, not loose files at the sprite root. Declare
# the destination rather than only spelling it inside `install` below: a subdir
# that exists only as a local in an install hook is invisible to every reader
# and to the install audit, which then reads the whole folder as unclaimed.
INSTALL_SUBDIR = TARGET_NAME
PORTRAIT_INSTALL_SUBDIR = TARGET_NAME
PORTRAIT_FILES = (
    f"{TARGET_NAME}_portraits.png",
    f"{TARGET_NAME}_portraits.ron",
    f"{sprite_generator.GIANT_TARGET_NAME}_portraits.png",
    f"{sprite_generator.GIANT_TARGET_NAME}_portraits.ron",
    "giant_gnu_hands_portraits.png",
    "giant_gnu_hands_portraits.ron",
    f"{sprite_generator.GNU2_TARGET_NAME}_portraits.png",
    f"{sprite_generator.GNU2_TARGET_NAME}_portraits.ron",
)


def render_canonical(out_dir: Path) -> Path:
    return write_canonical(TARGET_NAME, sprite_generator.ANIMATIONS, sprite_generator.draw_frame, out_dir)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return list(
        sprite_generator.render_outputs(
            outdir=Path(out_dir),
            quick=bool(opts.get("quick", False)),
        )
    )


def render_portraits(out_dir: str | Path, **opts) -> List[Path]:
    """Publish defaults for the fused boss and its Hall-visible split actors."""

    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    products = (
        (TARGET_NAME, "full", sprite_generator.ACTOR_METADATA),
        (
            sprite_generator.GIANT_TARGET_NAME,
            "giant_body",
            sprite_generator.GIANT_ACTOR_METADATA,
        ),
        ("giant_gnu_hands", "hands", sprite_generator.GIANT_ACTOR_METADATA),
    )
    from .gnu2_art import render_gnu2

    sources = [(target, sprite_generator.draw_frame("rest", 1, 10, layer=layer), metadata)
               for target, layer, metadata in products]
    sources.append((sprite_generator.GNU2_TARGET_NAME, render_gnu2("rest", 1, 10), sprite_generator.GNU2_ACTOR_METADATA))
    outputs: List[Path] = []
    for target, source, metadata in sources:
        portrait = render_canonical_portrait(source, actor_metadata=metadata)
        outputs.extend(
            write_portrait_sheet(
                target, {"default": PortraitClip.still(portrait)}, out_dir
            )
        )
    return outputs


