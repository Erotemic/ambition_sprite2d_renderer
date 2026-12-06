"""A single rotelle pasta wheel, for geometry-driven wheel/pulley rotation.

The sprite is not pre-spinning. Rotate it around the exact axle anchor;
its tread is circular. No backing, rope, or mounting hardware is baked in.
"""
from pathlib import Path

from PIL import Image

from ...authoring.sheet_build import build_sheet, write_canonical
from ._character_vfx_common import Canvas
from .noodly_rotelle_mechanics import draw_rotelle

TARGET_NAME = "noodly_rotelle_wheel"
SHEET_FILES = tuple(TARGET_NAME+s for s in (
    "_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
FRAME_SIZE = (128,128)
CENTER = (64.,64.)
RADIUS = 58.
ROWS = [("idle",1,1000)]
ACTOR_METADATA = {
    "actor": {"character_id": "prop_noodly_rotelle_wheel", "display_name": "Rotelle wheel"},
    "body": {"body_plan": "Prop", "body_kind": "Device", "traits": ["prop", "wheel", "pasta"]},
    "sockets": {"axle": {"source": "noodly_rotelle_wheel.geometry",
                         "point": {"x": CENTER[0], "y": CENTER[1]}}},
    "tags": ["prop", "noodly", "wheel", "pulley", "pasta"],
}


def frame(*_):
    c=Canvas(FRAME_SIZE)
    draw_rotelle(c,CENTER,RADIUS)
    return c.image.resize(FRAME_SIZE,Image.Resampling.LANCZOS)


def _meta(*_):
    return {"anchors": {name:{"x":CENTER[0],"y":CENTER[1]}
                         for name in ("origin","center","axle")}}


def render(out_dir: str | Path, **opts):
    del opts
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=frame,
                    out_dir=Path(out_dir),frame_size=FRAME_SIZE,
                    frame_meta_fn=_meta,auto_crop=False,trim=False,
                    actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ("canonical","canonical_transparent","spritesheet",
                              "yaml","ron","actor","preview")]


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(TARGET_NAME,ROWS,frame,Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False)
