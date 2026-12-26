"""The Footnote's dagger: the mark of a second footnote, thrown point first.

It is the drawing that his foot holds (``the_footnote.dagger``). A glint runs
along the blade, and two short streaks follow the pommel.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import List

from ...authoring.sheet_build import build_sheet
from ..characters._precious_metals import scene
from ..characters.the_footnote import dagger

TARGET_NAME = 'footnote_dagger'
FRAME_SIZE = (96, 40)
CX, GROUND = 48., 20.
FRAMES = 6
ROWS = [('travel', FRAMES, 40)]


def render_frame(row, i, n):
    del row
    c = scene(sys.modules[__name__])
    k = i/n
    with c.part('streaks', at=(CX, GROUND), key=('streaks', i)):
        for y, phase in ((-5.5, 0.), (5.5, .5)):
            u = (k+phase) % 1.
            c.line([(-24-10*u, y), (-32-12*u, y)], '#f4ead2', 2.2*(1-.6*u))
    dagger(c, (CX+2, GROUND), 0.)
    with c.part('glint', at=(CX+2, GROUND), key=('glint', i)):
        x = -2+30*k
        c.poly([(x, -1.8), (x+4, -1.8), (x+2.4, 1.2), (x-1.6, 1.2)], '#ffffff', None)
    return c.finish()


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    meta = {
        'actor': {'character_id': TARGET_NAME, 'display_name': 'Footnote Dagger'},
        'visual_description': {'intent': 'A steel typographic dagger with a gold guard, thrown point first.'},
        'tags': ['projectile', 'dagger', 'business'],
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
                          frame_size=FRAME_SIZE, auto_crop=False, actor_metadata=meta)
    keys = ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


TARGETS = {TARGET_NAME: {'render': render}}
