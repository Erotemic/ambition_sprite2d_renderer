"""Void charge shots share the normal shot contract, not its paint model."""
from pathlib import Path

from .polygon_charge_shot import (
    ROWS, FRAME_W, FRAME_H, metadata, publish_variant, render_variant,
)
from ...authoring.sheet_build import write_canonical

TARGET_NAME = "void_polygon_charge_shot"
ACTOR_METADATA = metadata(TARGET_NAME,void=True)


def render_frame(animation, frame_idx, frame_count):
    return render_variant(animation,frame_idx,frame_count,void=True)


def render(out_dir, **opts):
    return publish_variant(TARGET_NAME,render_frame,ACTOR_METADATA,out_dir)


def render_canonical(out_dir, **opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,Path(out_dir),frame_size=(FRAME_W,FRAME_H),auto_crop=False)


__all__ = ["ACTOR_METADATA","ROWS","TARGET_NAME","render","render_canonical","render_frame"]
