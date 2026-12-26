"""The HELP WANTED sign of Surprise Supplies: a board on the pavement.

It is a character and not a prop, so a room can put it out when the vacancy
opens and take it in when the vacancy is filled (``present_when``), and a
person can read it. The paper on it moves in the draught.
"""
from __future__ import annotations

import math
from pathlib import Path

from ...authoring.common_draw import Canvas
from ...core.measure import body_metrics_for_box
from ..props._business_kit import GLYPHS

TARGET_NAME = 'help_wanted_sign'
FRAME_SIZE = (112, 132)
ROWS = [('idle', 16, 110)]
INK, WOOD, WOOD_L, PAPER, RED = '#261e2e', '#6e422c', '#a06a46', '#f6ecdc', '#b2343e'


def words(d, text, cx, top, h, col, shift):
    unit = h/6
    x = cx-(len(text)*unit*5.4-unit*1.4)/2
    for ch in text:
        for path in GLYPHS.get(ch, ()):
            d.line([(x+a*unit+shift(top+b*unit), top+b*unit) for a, b in path], col, unit*1.25)
        x += unit*5.4


def render_frame(row, i, n):
    d = Canvas(FRAME_SIZE, 3, oval_samples=24)
    t = i/n
    flap = lambda y: max(0., (y-78)/26)**2*4.2*math.sin(math.tau*t)
    # The back legs, then the board.
    for x in (26, 86):
        d.line([(x, 40), (x+(9 if x > 50 else -9), 127)], INK, 8.4); d.line([(x, 40), (x+(9 if x > 50 else -9), 127)], WOOD, 5.)
    d.poly([(16, 12), (96, 12), (99, 118), (13, 118)], WOOD, INK, 2.4)
    d.poly([(16, 12), (96, 12), (96.4, 18), (15.8, 18)], WOOD_L, None)
    left, right = [(23+flap(y)*.4, y) for y in range(24, 107, 6)], [(89+flap(y), y) for y in range(24, 107, 6)]
    d.poly(left+right[::-1], PAPER, INK, 1.8)
    d.poly([(23, 24), (89, 24), (89, 31), (23, 31)], RED, None)
    words(d, 'HELP', 56, 40, 17, RED, flap); words(d, 'WANTED', 56, 69, 10.6, INK, flap)
    d.line([(34+flap(95)*.5, 95), (78+flap(95), 95)], INK, 1.6)
    for x, y in ((28, 27.4), (84, 27.4)):
        d.oval((x, y), 2.4, 2.4, '#d6a748', INK, .9)
    return d.finish()


ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Help Wanted'},
    'body': {'body_plan': 'Prop', 'body_kind': 'Standard', 'mass_class': 'Medium', 'locomotion_hint': 'Static', 'traits': ['sign', 'business']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': ['sign', 'business'],
    'authoring_description': 'A wooden pavement board with a paper that says HELP WANTED.',
    'gameplay_description': 'It stands at the door of Surprise Supplies while the vacancy is open. A person can read it.',
    'animation_bindings': {'default': {'animation': 'idle', 'events': []}},
}


def render(out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False,
                      actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box((14, 10, 98, 128), w, h),
                      animation_key_map={'idle': 'idle'}, sits_on_ground=True)
    return [out[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
