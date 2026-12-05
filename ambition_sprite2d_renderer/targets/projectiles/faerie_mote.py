"""A luminous faerie seed in a living husk, with streaming pollen behind it."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from ...authoring.common_draw import ContourPen
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.draw import resize_transparent_sprite

TARGET_NAME = 'faerie_mote'
FRAME_SIZE = (64, 36)
ROWS = [('travel', 8, 55)]
ACTOR_METADATA = {
    'actor': {'character_id': 'prop_faerie_mote', 'display_name': 'Faerie Mote'},
    'visual_description': {'intent': 'A luminous seed enclosed by green sepals, with a flowing pollen wake.'},
    'tags': ['projectile', 'fantasy', 'fey'],
}
SS = 4


def _render_frame(anim, i, n):
    if anim != 'travel':
        raise ValueError(anim)
    phase = frame_phase(i, n, True)
    t = math.tau * phase
    im = Image.new('RGBA', tuple(v*SS for v in FRAME_SIZE))
    p = ContourPen(im, SS)
    # Long, narrow ribbons begin at the living seed and stream backwards.
    # Each section of a ribbon has its own phase delay, like a flowing wake.
    for j, (reach, height, thickness) in enumerate(((31, 6, 1.8), (36, -7, 2.2), (27, 3, .85))):
        path = [(38-reach*u, 18 + height*u + 3*u*math.sin(t-math.tau*u+j*2.1))
                for u in (0., .25, .5, .75, 1.)]
        p.tube(path, [thickness, thickness*.85, thickness*.4, 0.],
               (100, 203, 128, 155 if j < 2 else 95))
        p.tube(path, [thickness*.48, thickness*.32, .22, 0.],
               (211, 254, 165, 195 if j < 2 else 120))
    # Pollen advects away from the seed. Fade it at the boundaries of each
    # periodic path so no fleck pops between frames.
    for j in range(7):
        u = (phase+j/7) % 1
        x = 37-32*u
        y = 18 + (4+4*u)*math.sin(math.tau*u + j*2.4)
        r = .7+(.65 if j%3==0 else .18)*(1-u)
        alpha = round(225*math.sin(math.pi*u)**.65)
        p.disk((x,y),r,(238,250,158,alpha))
    # Stable outer shell. A pointed botanical seed with luminous interior,
    # rather than a glowing disc floating inside a separate leaf icon.
    ink = '#325346'
    p.shape([(29,18),(34,10),(42,7.6),(50,10),(57,18),(50,26),(42,28.4),(34,26)], '#53836b', ink, 1.2)
    p.shape([(33,18),(38,11),(46,10),(53,14),(55.4,18),(52,23),(45,26),(37,23)], '#a5d66e', '#416b4f', .8)
    p.shape([(36,18),(40,12.7),(47,12.6),(52,16),(53,18),(49,23),(41,23.4)], '#f4e995', None)
    p.shape([(40,18),(44,14),(48,15),(50.5,18),(47,21),(43,22)], '#fff8c8', None)
    p.disk((46.5,16.5),2.3,'#fffde3')
    # Overlapping sepals hug the seed; raised central veins give them form.
    for sign in (-1,1):
        def at(x,y): return (x,18+sign*y)
        leaf = p.transformed(lambda xy: at(*xy))
        leaf.shape([(29,0),(31,7),(38,12),(45,11),(41,8),(36,4),(33,1)], '#618a62' if sign < 0 else '#3b725f', ink, .9)
        leaf.shape([(31,2),(34,7),(41,10),(37,7),(34,3)], '#c9d990' if sign < 0 else '#8fba7e', None)
        leaf.curve([(31,1.6),(35,6),(41,9.5)], '#dde8ae' if sign < 0 else '#b0d396', .65)
    return resize_transparent_sprite(im, FRAME_SIZE, resample=Image.Resampling.BOX)


def render(out_dir, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame,
                          out_dir=out_dir, frame_size=FRAME_SIZE,
                          auto_crop=False, trim=False, actor_metadata=ACTOR_METADATA)
    return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent') if outputs.get(k)]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
