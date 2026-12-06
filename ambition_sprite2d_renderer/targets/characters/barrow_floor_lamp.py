"""Ordinary freestanding relative of the Barrow King's lamp sceptre.

Uses the royal shade construction and shared appliance lead art, but has a
weighted floor base and a stationary, unlit household pose.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from ...authoring.part_scene import PartScene
from ._appliance_art import SIDE_ON_RISE, side_on_projection as projection, draw_power_cord
from ._lamp_art import draw_pleated_shade, TableShadePen, AMBER, KING_INK, GOLD, GOLD_DARK, GOLD_HI
from .barrow_table_lamp import weighted_base, chain_art

TARGET_NAME = 'household_floor_lamp_art'
FRAME_SIZE = (188, 260)
GROUND = 232
SIDE_YAW = 18
# Object-space coordinates (x, z, y), y increasing downward.
BASE_SOCKET = (-18, 0, -3)
SHADE_SOCKET = (0, 0, -153)
CHAIN_SOCKET = (9, -3, -153)


def _draw_base(c, P):
    weighted_base(c,P,[(0,21,17,GOLD_DARK,GOLD_HI),(-2.5,21,17,GOLD,GOLD_HI),
                       (-5.5,16,12,GOLD_HI,GOLD_HI),(-7.5,8,6,GOLD,GOLD_HI)],KING_INK)
    c.disk(P(*BASE_SOCKET), 2.3, '#44423c', KING_INK, .8)


def _draw_stem(c, P):
    # A turned round shaft has the same cross section from both sides.
    c.poly([(-4,-7), (4,-7), (3,-152), (-3,-152)], GOLD_DARK, KING_INK, 1.3)
    c.line([(-2,-9), (-1,-150)], GOLD_HI, 1.2)
    c.line([(2,-12), (1.5,-149)], GOLD, .8)
    for y in (-16,-39,-72,-105,-139):
        c.oval((0,y), 5.7, 2.9, GOLD, GOLD_DARK, .9)
        c.line([(-3.6,y-.5),(3.6,y-.5)], GOLD_HI, .8)
    # The socket overlaps the lower rim of the shade; the chain connects
    # to a physical brass fitting rather than floating beside the stem.
    c.poly([(-4,-149),(-4,-158),(4,-158),(4,-149)], GOLD_DARK, KING_INK, .9)
    c.oval((0,-153), 8.5, 2.7, GOLD, GOLD_DARK, .8)
    c.line([(0,-153),P(*CHAIN_SOCKET)], GOLD_DARK, 2.5)
    c.disk(P(*CHAIN_SOCKET), 1.8, GOLD, GOLD_DARK, .65)


def prop_frame(yaw=SIDE_YAW):
    c = PartScene(SimpleNamespace(TARGET_NAME=TARGET_NAME, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND), subpixel=True)
    P = projection(yaw)
    cx = FRAME_SIZE[0] // 2
    a = math.radians(yaw)
    base_depth = SIDE_ON_RISE * math.hypot(21*math.sin(a),17*math.cos(a))
    origin = (cx, GROUND-base_depth)
    body = lambda q: (origin[0]+q[0],origin[1]+q[1])
    draw_power_cord(c,P,body,SimpleNamespace(cord=0),yaw,cx,socket=BASE_SOCKET,ground=GROUND)
    with c.part('base',key=('base',yaw),at=origin):
        if not c.cached:
            _draw_base(c,P)
    with c.part('stem',key=('stem',yaw),at=origin):
        if not c.cached:
            _draw_stem(c,P)
    with c.part('chain',key=('chain',),at=body(P(*CHAIN_SOCKET))):
        if not c.cached:
            chain_art(c)
    with c.part('shade',key=('shade',),at=body(P(*SHADE_SOCKET))):
        if not c.cached:
            draw_pleated_shade(TableShadePen(c,sx=1.,sy=1.),0.,palette=AMBER,ink=KING_INK,fringe=True)
    return c.finish(ground_lock=True)


PROP_SOURCE = SimpleNamespace(SIDE_YAW=SIDE_YAW, FRAME_SIZE=FRAME_SIZE, prop_frame=prop_frame)
