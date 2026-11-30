#!/usr/bin/env python3
"""Draw Will Force's five-view head and lab-coat details as a chargen overlay.

The existing body, hands, garment parts, joints and expression channels stay
in use. Paths are in the units of the chargen SVG, relative to a bone joint.
Run this script after a change to the drawing or the character recipe.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import math
from pathlib import Path
from xml.etree import ElementTree as ET

from ambition_sprite2d_renderer.chargen import face
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx, surface_line, half_of, all_of, shaded_region
from ambition_sprite2d_renderer.chargen.garment import outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, loft_region, ring_runs, wrap180, lerp
from ambition_sprite2d_renderer.chargen.overlay import parse_d, to_d
from ambition_sprite2d_renderer.chargen.wear import lobe_parts, opening_edge, skirt_loft
from ambition_sprite2d_renderer.chargen.rig import CELL_W, GROUND, UNIT, draw_views
from ambition_sprite2d_renderer.chargen.svgout import Canvas, shade, light
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load

DATA = SPECS.parent
RECIPE = SPECS / 'eureka_will_force.chargen.yaml'
OUTPUT = DATA / 'overlays' / 'will_force.overlay.svg'
INK = '#291c19'
COAT = '#b36a3c'
SKIN_SH = '#8d492f'
SKIN_LT = '#d18a50'
DEEP = '#6e3a2c'
MUZZLE = '#94634e'
MUZZLE_SH = '#754737'
MUZZLE_LT = '#b68164'
HAIR = '#35241e'
HAIR_DARK = '#211918'
HAIR_LT = '#67412c'
HAIR_GOLD = '#8f6040'
CREAM = '#f7e8d1'
LAB_COAT = '#7a1f2e'
LAB_COAT_DK = '#4f1824'
LAB_COAT_LT = '#bd6c77'
TIE = '#b83c50'
TIE_DK = '#7a263b'


def path(d, fill='none', stroke='none', width=1.4, transform=''):
    a = {'d': d, 'fill': fill, 'stroke': stroke}
    if stroke != 'none':
        a.update({'stroke-width': str(width), 'stroke-linejoin': 'round', 'stroke-linecap': 'round'})
    if transform:
        a['transform'] = transform
    return ET.Element('path', a)


def shape(d, fill, width=2.7):
    return path(d, fill, INK, width)


def line(d, color=INK, width=1.3):
    return path(d, 'none', color, width)


def ellipse(x, y, rx, ry, color, stroke='none', width=1.0):
    # Four cubic curves keep the paths compatible with the overlay reader.
    k = .5522847498
    return path(f'M{x-rx:g},{y:g} C{x-rx:g},{y-k*ry:g} {x-k*rx:g},{y-ry:g} {x:g},{y-ry:g} '
                f'C{x+k*rx:g},{y-ry:g} {x+rx:g},{y-k*ry:g} {x+rx:g},{y:g} '
                f'C{x+rx:g},{y+k*ry:g} {x+k*rx:g},{y+ry:g} {x:g},{y+ry:g} '
                f'C{x-k*rx:g},{y+ry:g} {x-rx:g},{y+k*ry:g} {x-rx:g},{y:g} Z', color, stroke, width)


def moustache(key):
    """The anchor's heavy chevron moustache, below the nostrils."""
    d, strokes = {
        'front': ('M0,31 C-6,26 -13,25 -20,28 Q-28,30 -30,36 Q-23,39 -16,36 Q-7,36 0,34 Q7,36 16,36 Q23,39 30,36 Q28,30 20,28 C13,25 6,26 0,31 Z', ['M-25,34 Q-16,29 -5,32','M5,32 Q17,29 25,34']),
        'front_3q': ('M31,30 Q23,25 15,28 Q8,31 8,36 Q17,40 25,36 L33,34 Q42,38 51,34 Q50,28 43,27 Q36,26 31,30 Z',['M12,34 Q21,29 29,31','M35,31 Q43,28 48,32']),
        'side': ('M58,29 Q48,25 37,27 Q29,29 24,35 Q30,38 39,35 Q49,37 59,33 Q61,31 58,29 Z',['M29,34 Q40,28 48,31','M49,30 L56,31']),
    }[key]
    return [shape(d, HAIR_DARK, 1.7), *(line(d, HAIR_LT, 1.45) for d in strokes)]


def front_head():
    return [
        shape('M-15,-49 Q-36,-49 -38,-29 Q-40,-14 -32,1 Q-27,10 -27,21 Q-35,29 -33,38 Q-31,48 -18,50 L17,50 Q31,47 34,38 Q36,30 27,21 Q26,11 33,0 Q40,-14 38,-30 Q35,-50 15,-49 Z', COAT),
        path('M-32,-39 Q-40,-23 -34,-8 Q-29,5 -26,20 L-17,24 Q-17,11 -23,1 Q-26,-10 -23,-24 L-17,-40 Z', SKIN_SH),
        path('M20,-42 Q34,-34 35,-20 Q37,-7 29,3 L24,18 L15,18 Q21,5 20,-6 Q17,-20 12,-32 Z', SKIN_LT),
        path('M-12,-33 Q-7,-41 5,-36 L12,-29 L6,-23 L10,-14 L5,-6 L4,14 L-3,10 L-5,-5 L-11,-15 L-7,-23 Z', CREAM),
        path('M-9,-33 L-4,-36 L0,-28 L-3,-18 L-2,5 L-5,-4 L-9,-16 Z', '#e0c5a4'),
        path('M-31,28 Q-27,19 -16,18 Q-7,18 0,22 Q8,18 18,18 Q29,19 33,29 L31,39 Q27,47 16,49 L-17,49 Q-30,46 -32,38 Z', MUZZLE),
        path('M-31,38 Q-22,45 -12,44 L13,44 Q24,44 31,38 Q28,48 17,49 L-16,49 Q-28,47 -31,38 Z', MUZZLE_SH),
        path('M-26,25 Q-17,19 -9,22 L0,24 L10,22 Q18,19 26,25 L20,26 Q10,24 5,27 L-6,27 Q-15,24 -23,27 Z', MUZZLE_LT),
        path('M-25,26 Q-23,22 -18,23 Q-13,23 -13,27 Q-14,31 -19,30 Q-23,30 -25,26 Z', DEEP, INK, 1.5),
        path('M25,26 Q23,22 18,23 Q13,23 13,27 Q14,31 19,30 Q23,30 25,26 Z', DEEP, INK, 1.5),
        line('M-25,2 Q-21,9 -20,16 M25,2 Q21,9 20,16', DEEP, 1.2),
        line('M-14,46 Q0,48 14,46', MUZZLE_LT, 1.3), *moustache('front'),
    ]


def quarter_head():
    return [
        shape('M-18,-49 Q-39,-49 -42,-28 Q-43,-12 -35,0 Q-27,9 -23,20 Q-18,36 -4,43 Q11,51 32,48 L47,45 Q59,41 60,33 Q61,23 50,16 Q39,2 32,-15 Q25,-36 12,-45 Q-1,-51 -18,-49 Z', COAT),
        path('M-33,-37 Q-42,-23 -37,-10 Q-31,3 -22,13 Q-20,28 -9,37 Q2,45 15,45 Q2,36 -3,21 Q-17,11 -23,-4 Q-27,-16 -19,-35 Z', SKIN_SH),
        path('M11,-43 Q26,-32 29,-17 Q35,0 47,14 L52,21 L41,19 Q30,6 24,-7 Q18,-23 11,-30 Z', SKIN_LT),
        path('M9,-39 Q16,-42 22,-34 L21,-25 L28,-18 L25,-12 L19,-18 L16,-27 L9,-30 Z', CREAM),
        path('M15,22 Q24,17 39,17 Q47,17 51,20 Q61,24 59,33 Q58,42 47,45 L32,48 Q20,48 13,41 Q8,32 15,22 Z', MUZZLE),
        path('M12,34 Q23,42 34,42 Q49,42 58,34 Q57,43 46,45 L32,48 Q19,48 13,41 Z', MUZZLE_SH),
        path('M16,24 Q29,17 42,20 L50,24 Q40,21 34,26 L23,28 Z', MUZZLE_LT),
        path('M43,24 Q48,21 53,25 Q57,29 52,31 Q48,32 43,27 Z', DEEP, INK, 1.5),
        path('M22,24 Q25,21 30,22 Q34,24 30,27 Q26,29 22,24 Z', DEEP, INK, 1.2),
        line('M-22,-1 Q-12,3 -8,14 Q-5,27 9,33', DEEP, 1.65),
        line('M-20,3 Q-16,9 -15,15', SKIN_LT, 1.35),
        line('M24,44 Q35,46 45,42', MUZZLE_LT, 1.3), *moustache('front_3q'),
    ]


def profile_head(rear=False):
    out = [
        shape('M-20,-49 Q-40,-47 -44,-26 Q-45,-10 -35,1 Q-27,11 -23,21 Q-15,37 1,42 Q21,49 40,46 L53,44 Q65,40 65,30 Q65,22 57,15 L41,-4 Q31,-17 23,-33 Q9,-51 -20,-49 Z', COAT),
        path('M-33,-39 Q-43,-25 -39,-12 Q-34,0 -22,10 Q-16,25 -8,31 Q3,41 19,43 Q8,33 4,25 Q-2,13 -12,6 Q-24,-4 -25,-17 Z', SKIN_SH),
        path('M7,-43 Q19,-38 26,-23 Q36,-5 56,13 L59,23 L49,19 Q30,4 21,-12 Q15,-29 7,-35 Z', SKIN_LT),
        path('M30,21 Q41,15 55,16 Q63,20 65,29 Q66,39 54,43 L40,46 Q27,45 24,37 Q23,27 30,21 Z', MUZZLE),
        path('M24,35 Q35,42 47,39 Q60,39 64,32 Q65,40 54,43 L40,46 Q29,45 24,37 Z', MUZZLE_SH),
        path('M30,23 Q43,17 55,20 L58,25 Q47,22 36,27 Z', MUZZLE_LT),
    ]
    if not rear:
        out += [path('M48,23 Q53,19 58,24 Q62,29 57,31 Q52,31 48,27 Z', DEEP, INK, 1.6),
                line('M-18,-2 Q-8,3 -3,14 Q4,31 22,35', DEEP, 1.65),
                line('M-14,4 Q-10,10 -8,15', SKIN_LT, 1.35),
                line('M33,43 Q43,44 52,40', MUZZLE_LT, 1.35), *moustache('side')]
    return out


def back_head():
    return [shape('M-17,-48 Q-32,-44 -33,-24 Q-33,-6 -25,10 L-20,32 '
                  'Q0,39 20,32 L25,10 Q33,-6 33,-24 Q32,-44 17,-48 Z', COAT),
            path('M-29,-29 Q-33,-12 -24,6 L-18,30 L-8,33 Q-16,3 -15,-18 Z', SKIN_SH),
            path('M21,-34 Q31,-17 25,3 L18,26 L9,27 Q17,1 14,-20 Z', SKIN_LT)]


# Hair has a swept pompadour above the brow, not a round cap. The upper
# mane and lower mane keep their original head and torso bindings.
HAIR_TOP = {
    'front': 'M-35,-22 Q-44,-39 -34,-55 Q-30,-66 -17,-66 Q-3,-81 18,-78 Q35,-78 41,-65 Q47,-51 34,-35 L29,-25 Q28,-40 17,-46 Q7,-52 -3,-45 Q-17,-41 -27,-35 Z',
    'front_3q': 'M-38,-21 Q-50,-36 -41,-56 Q-33,-67 -19,-66 Q-4,-83 18,-79 Q36,-77 40,-63 Q46,-48 31,-40 Q24,-36 16,-37 Q10,-47 -3,-44 Q-20,-40 -31,-29 Z',
    'side': 'M-40,-19 Q-54,-34 -45,-53 Q-36,-70 -20,-66 Q-4,-83 17,-78 Q34,-77 42,-64 Q49,-52 35,-42 Q26,-35 16,-36 Q11,-45 -3,-43 Q-22,-45 -34,-29 Z',
    'back_3q': 'M-37,-13 Q-48,-28 -43,-49 Q-35,-68 -19,-67 Q-4,-80 16,-76 Q36,-72 35,-54 Q31,-42 15,-29 Q3,-25 -6,-22 Q-20,-19 -37,-13 Z',
    'back': 'M-36,-18 Q-43,-34 -33,-53 Q-21,-70 -3,-69 Q13,-79 29,-67 Q43,-51 36,-18 Q25,-7 14,-12 Q4,-20 -3,-16 Q-16,-6 -36,-18 Z',
}


def mane_top(key):
    if key in ('front', 'back'):
        d = 'M-15,-46 Q-21,-19 -14,2 Q-21,20 -14,38 L-6,42 L0,36 L10,43 Q17,28 15,11 Q20,-11 11,-45 Z'
        flow = ['M-10,-35 Q-15,-10 -8,3 Q-14,20 -8,34','M1,-34 Q6,-12 2,5 Q6,20 3,36','M10,-33 Q15,-15 10,4 Q14,20 9,33']
    else:
        d = 'M-34,-41 Q-54,-29 -50,-12 Q-54,3 -47,16 L-50,34 Q-45,31 -42,30 L-37,40 L-30,35 L-23,40 Q-17,25 -24,9 Q-21,-5 -30,-20 Q-30,-31 -22,-40 Z'
        flow = ['M-39,-34 Q-49,-16 -42,0 Q-47,18 -40,32','M-32,-35 Q-40,-16 -32,1 Q-38,17 -30,34','M-27,-22 Q-31,-11 -27,2 Q-23,19 -26,27']
    return [shape(d, HAIR), *(line(s, HAIR_LT, 2.1) for s in flow)]


def mane_low(key):
    if key in ('front', 'back'):
        d = 'M-14,19 Q-10,36 -16,50 L-13,59 L-6,56 L0,63 L6,55 L12,60 Q19,39 12,20 Z'
        grain = 'M-8,25 Q-4,41 -9,53 M0,24 Q5,39 0,55 M8,25 Q13,40 8,51'
    else:
        d = 'M-47,17 Q-48,34 -45,46 L-50,56 L-41,54 L-37,61 L-31,57 L-24,60 Q-16,43 -24,19 Z'
        grain = 'M-42,25 Q-45,42 -40,52 M-35,23 Q-38,40 -32,55 M-28,24 Q-25,39 -28,50'
    return [shape(d, HAIR), line(grain, HAIR_LT, 1.9)]


def forelock(key):
    out = [shape(HAIR_TOP[key], HAIR)]
    if key == 'front':
        out += [path('M-34,-50 Q-24,-68 -13,-62 Q0,-79 20,-73 Q35,-73 38,-60 Q21,-69 8,-60 Q-8,-50 -26,-49 Z', HAIR_LT),
                path('M-36,-37 Q-31,-48 -16,-51 Q-6,-53 4,-60 Q-1,-46 -15,-44 Q-30,-43 -35,-30 Z',HAIR_DARK),
                line('M-29,-54 Q-13,-63 0,-64 Q19,-75 32,-65',HAIR_GOLD,1.9),
                line('M-21,-48 Q-8,-51 6,-58 Q25,-66 33,-55',HAIR_GOLD,1.5)]
    elif key == 'back':
        out += [path('M-31,-49 Q-20,-66 -5,-63 Q12,-73 29,-56 L25,-42 Q11,-53 -2,-48 Q-17,-42 -29,-32 Z', HAIR_LT),
                line('M-25,-50 Q-15,-61 -3,-57 Q13,-64 25,-53', HAIR_GOLD,1.8),
                line('M-23,-37 Q-10,-45 -4,-40 Q8,-48 22,-37',HAIR_LT,2.0)]
    else:
        out += [path('M-40,-47 Q-28,-67 -15,-63 Q0,-80 17,-75 Q33,-73 38,-60 Q22,-69 7,-62 Q-10,-54 -31,-49 Z', HAIR_LT),
                path('M-39,-36 Q-32,-46 -18,-48 Q-4,-51 5,-60 Q-4,-45 -19,-40 Q-33,-36 -37,-27 Z',HAIR_DARK),
                line('M-33,-50 Q-20,-64 -9,-63 Q5,-76 26,-67',HAIR_GOLD,1.8),
                line('M-25,-44 Q-9,-48 5,-58 Q23,-65 32,-55',HAIR_GOLD,1.5)]
    return out


def ears(key):
    """Each ear rises through the hair and has a folded, narrow inner cup."""
    if key in ('front', 'back'):
        specs = [(-19,-49,-25,-85,-8), (19,-49,26,-84,8)]
    elif key == 'side':
        specs = [(2,-49,7,-86,7)]
    else:
        specs = [(13,-49,24,-81,6),(-10,-49,-15,-86,-8)]
    out = []
    for x,y,tip,top,bend in specs:
        d = f'M{x-6},{y} Q{x-12},{y-9} {tip-5},{top+8} Q{tip-2},{top-3} {tip+2},{top} Q{tip+10},{top+12} {x+7},{y-9} Q{x+4},{y+3} {x-6},{y} Z'
        out.append(shape(d, COAT))
        if key not in ('back','back_3q'):
            out.append(path(f'M{x-3},{y-5} Q{tip-4},{top+18} {tip+1},{top+9} Q{tip+6},{top+22} {x+3},{y-8} Q{x+1},{y-3} {x-3},{y-5} Z', '#b97865'))
            out.append(line(f'M{x-1},{y-7} Q{tip-3},{top+23} {tip+1},{top+13}', DEEP, 1.3))
        else:
            out.append(line(f'M{x-2},{y-5} Q{tip-2},{top+18} {tip+1},{top+8}', SKIN_LT, 1.5))
    return out


EYES = {
    'front': [(-19,-15,11.8,6.7,-1),(19,-15,11.8,6.7,1)],
    'front_3q': [(-7,-16,13.1,7.2,-1),(25,-18,5.4,5.0,1)],
    'side': [(16,-17,12.3,7.0,-1)],
    'back_3q': [], 'back': [],
}


def eyes(key, e, blink=False):
    out = []
    for x,y,rx,ry,side in EYES[key]:
        h = max(.7, ry*(1-.62*e.lid-.58*e.squint))
        outer = f'M{x-rx:g},{y:g} Q{x-rx*.45:g},{y-h*1.9:g} {x+rx:g},{y-.6:g} Q{x+rx*.35:g},{y+h*1.4:g} {x-rx:g},{y:g} Z'
        if blink:
            out += [ellipse(x,y,rx+2.0,ry*1.6,COAT),
                    line(f'M{x-rx:g},{y:g} Q{x:g},{y+3:g} {x+rx:g},{y-.6:g}', INK, 1.9)]
        else:
            out += [path(outer, '#fff2db', INK, 1.6)]
            # Keep the iris within the small visible opening of a squint.
            px = x + max(-rx*.22,min(rx*.22,e.gaze[0]*rx*.24 + (1.1 if key!='front' else 0)))
            py = y - .5 - e.gaze[1]*h*.23
            if h > 1.7:
                out += [ellipse(px,py,min(rx*.43,h*.94),h*.88,'#875333'),
                        ellipse(px+.15,py,min(rx*.24,h*.58)*e.pupil,h*.72,'#211a18'),
                        ellipse(px-0.8,py-0.8,min(1.05,h*.30),min(1.05,h*.30),'#fffbf0')]
            else:
                out += [line(f'M{x-rx*.4:g},{y:g} L{x+rx*.4:g},{y:g}', HAIR_DARK, 1.1)]
            out += [line(f'M{x-rx:g},{y:g} Q{x-rx*.45:g},{y-h*1.9:g} {x+rx:g},{y-.6:g}', INK, 2.1),
                    line(f'M{x-rx*.76:g},{y+h*.67+2.1:g} Q{x:g},{y+h*.93+2.9:g} {x+rx*.68:g},{y+h*.42+2.1:g}',SKIN_SH,1.25)]
    return out


def brows(key,e):
    out=[]
    for x,y,rx,ry,side in EYES[key]:
        yy = y-12 - 3.8*e.brow_raise
        a = yy - e.brow_outer*2.5 if side == -1 else yy - e.brow_inner*2.5
        b = yy - e.brow_inner*2.5 if side == -1 else yy - e.brow_outer*2.5
        out += [path(f'M{x-rx-1:g},{a+1:g} Q{x:g},{yy-4:g} {x+rx+1:g},{b:g} '
                     f'L{x+rx:g},{b+4.8:g} Q{x:g},{yy-1:g} {x-rx:g},{a+5.4:g} Z', HAIR_DARK),
                line(f'M{x-rx*.7:g},{a+1:g} Q{x:g},{yy-2:g} {x+rx*.7:g},{b+.9:g}', HAIR_LT, 1.0)]
    if not out and key=='back_3q':
        out=[line('M22,-25 Q25,-28 29,-25', HAIR, 1.4)]
    return out


def mouth(key,e):
    if key not in ('front','front_3q','side'):
        return []
    x,y,rx = {'front':(0,40.0,18.0),'front_3q':(34,39.0,15.7),'side':(47,37.0,13.1)}[key]
    rx *= 1 + .26*e.wide - .38*e.round
    yl = y - 2.2*(e.smile+.31) - 1.6*e.skew
    yr = y - 2.2*(e.smile+.31) + 1.6*e.skew
    height = max(0., e.open*6.6)
    if height < 1.1:
        return [line(f'M{x-rx:g},{yl:g} Q{x:g},{y+1.3:g} {x+rx:g},{yr:g}', HAIR_DARK, 2.0),
                line(f'M{x-rx*.55:g},{y+3.7:g} Q{x:g},{y+4.9:g} {x+rx*.55:g},{y+3.7:g}', MUZZLE_LT, 1.1)]
    a = [path(f'M{x-rx:g},{yl:g} Q{x:g},{y-1:g} {x+rx:g},{yr:g} Q{x+rx*.75:g},{y+height:g} '
              f'{x:g},{y+height:g} Q{x-rx*.75:g},{y+height:g} {x-rx:g},{yl:g} Z', '#391f20', INK, 1.3)]
    if e.teeth > .22:
        a.append(path(f'M{x-rx*.77:g},{yl+.9:g} Q{x:g},{y-.3:g} {x+rx*.77:g},{yr+.9:g} '
                      f'Q{x:g},{y+min(2.4,height*.45):g} {x-rx*.77:g},{yl+.9:g} Z', '#f5e7cb'))
    if height > 4.0:
        a.append(ellipse(x,y+height*.67,rx*.42,height*.18,'#ae6458'))
    return a


def head_art(key):
    if key=='front': art=front_head()
    elif key=='front_3q': art=quarter_head()
    elif key=='side': art=profile_head()
    elif key=='back_3q':
        art=[shape('M-17,-47 Q-34,-45 -37,-26 Q-40,-9 -30,5 Q-23,17 -18,29 Q-8,37 8,36 L29,39 Q43,39 48,32 Q51,24 45,16 L30,-5 Q24,-20 14,-35 Q4,-49 -17,-47 Z',COAT),
             path('M-29,-35 Q-36,-21 -31,-4 Q-23,9 -18,22 L-7,33 L3,33 Q-8,15 -12,-6 Q-18,-20 -12,-35 Z',SKIN_SH),
             path('M0,-42 Q13,-38 20,-25 Q24,-11 27,0 Q29,15 26,33 L17,35 Q19,11 12,-6 Q6,-19 0,-29 Z',SKIN_LT),
             path('M28,20 Q39,17 46,23 Q51,32 44,36 Q35,39 29,36 Z',MUZZLE),
             line('M24,6 Q29,17 28,29',SKIN_SH,1.4),
             shape('M-32,-35 Q-41,-18 -36,-3 L-36,17 L-30,28 L-24,22 L-19,30 Q-10,10 -17,-5 Q-11,-23 -19,-36 Z',HAIR,1.8),
             line('M-29,-27 Q-35,-15 -29,0 Q-33,13 -26,23',HAIR_LT,2.)]
    else:
        art=back_head()+[shape('M-12,-39 Q-21,-18 -14,0 Q-19,16 -11,30 L-8,36 L0,30 L8,37 Q17,16 13,0 Q22,-19 11,-39 Z',HAIR,1.7),
                        line('M-8,-27 Q-13,-9 -6,4 Q-10,19 -6,29',HAIR_LT,2.),
                        line('M6,-28 Q13,-11 6,4 Q11,19 6,29',HAIR_LT,2.)]
    return art+forelock(key)


def coat_upper(fig, view, joints):
    """Draw the open lab coat and its facings on one projected garment loft."""
    ctx = make_ctx(fig, view, Canvas(UNIT, (0., 0.)))
    shell = outer_shell(ctx)
    pt = ctx.new()
    T, k = fig.T, fig.k
    top, bottom = shell.top, min(shell.bottom, fig.y_belt + .085*T)
    edge = opening_edge(fig, shell, 14., 32.)
    def covered(a,y):
        return (abs(wrap180(a))-edge(y))*.2
    # Draw the silhouette ink without the lower ring. The skirt panels under
    # this part share its material and overlap the lower edge when at rest.
    bottom_ring = [p for r in ring_runs(view, shell, bottom, covered) for p in r.pts]
    def on_hem(p):
        return any(math.dist(p,q)<1e-4 for q in bottom_ring)
    for poly in loft_region(view,shell,top,bottom,covered):
        # Draw contiguous runs in one path to keep the SVG small.
        edges=list(zip(poly,poly[1:]+poly[:1]))
        breaks=[i for i,(p,q) in enumerate(edges) if on_hem(p) and on_hem(q)]
        if breaks:
            j=breaks[0]+1
            edges=edges[j:]+edges[:j]
        run=[]
        for p,q in edges:
            if on_hem(p) and on_hem(q):
                if len(run)>1:pt.line(run,width=1.2,fixed=True,smooth=False)
                run=[]
            else:
                if not run:run=[p]
                run.append(q)
        if len(run)>1:pt.line(run,width=1.2,fixed=True,smooth=False)
    shaded_region(ctx,pt,shell,top,bottom,LAB_COAT,covered,ink=False,lit=True,shade_frac=.20)
    # Larger notched lapels give the coat a tailored collar. Every boundary
    # follows the garment rather than a view-specific screen-space triangle.
    start = fig.y_nb + .35*k
    end = fig.y_under + .085*T
    knots = [(start,1.1*k),(fig.y_sh-.012*T,4.9*k),
             (fig.y_sh+.082*T,2.6*k),(fig.y_sh+.118*T,5.0*k),
             (fig.y_sh+.21*T,4.0*k),(end,0.)]
    def w(y):
        for (a,x),(b,z) in zip(knots,knots[1:]):
            if y<=b:
                return lerp(x,z,max(0.,min(1.,(y-a)/(b-a))))
        return 0.
    def facing(a,y):
        u=abs(wrap180(a))
        return min(u-edge(y),edge(y,w(y))-u)*.2
    pt.flat(loft_region(view,shell,start,end,facing),light(LAB_COAT,.19))
    def draw_line(coords,color,width,thresh=.12):
        for run in surface_line(ctx,shell,coords,out=.13,thresh=thresh):
            pt.line(run,color,width,smooth=False)
    ys=sorted({a for a,_ in knots}|{lerp(start,end,i/32) for i in range(33)})
    for sign in (-1,1):
        draw_line([(sign*edge(y,w(y)),y) for y in ys],LAB_COAT_DK,.65)
        draw_line([(sign*edge(y,max(0.,w(y)-.55*k)),y) for y in ys[1:-2]],LAB_COAT_LT,.30)
        yy=[lerp(end,bottom-.4*k,i/18) for i in range(19)]
        draw_line([(sign*edge(y,.7*k),y) for y in yy],LAB_COAT_LT,.32)
        # Opening buttons and buttonholes on opposite anatomical sides.
        for frac in (.22,.56,.85):
            y=lerp(end,bottom-2*k,frac)
            ang=sign*edge(y,1.65*k)
            if view.facing(ang)>.36:
                if sign*view.lateral<0:
                    q=view.project(shell.point(ang,y,.21))
                    pt.dot(q,.76*k,LAB_COAT_DK)
                    pt.dot(q,.49*k,'#d6d8cf')
                    pt.dot((q[0]-.13*k,q[1]+.09*k),.12*k,'#68343a')
                else:
                    draw_line([(ang-2.,y),(ang+2.,y)],LAB_COAT_DK,.46,.35)
        # Long shaping seam and short cloth folds, not extra body geometry.
        y0,y1=fig.y_under+.01*T,fig.y_belt-.025*T
        yy=[lerp(y0,y1,i/18) for i in range(19)]
        draw_line([(sign*lerp(79.,70.,i/18),y) for i,y in enumerate(yy)],LAB_COAT_DK,.45)
        for y,a in ((fig.y_waist-.08*T,62.),(fig.y_waist+.07*T,68.)):
            draw_line([(sign*a,y),(sign*(a-5),y+.9*k),(sign*(a-10),y+1.35*k)],shade(LAB_COAT,.23),.5)
    # Back yoke, central seam and a short vent in the lower panels.
    rear=[(a,fig.y_sh+(.15+.065*math.sin(math.radians(a-90)))*T) for a in range(90,271,4)]
    draw_line(rear,LAB_COAT_DK,.57)
    draw_line([(a,y+.55*k) for a,y in rear],LAB_COAT_LT,.32)
    draw_line([(180.,lerp(fig.y_sh+.22*T,bottom-.4*k,i/20)) for i in range(21)],LAB_COAT_DK,.43)
    ax,ay=(UNIT*v for v in joints['waist'])
    return [path(to_d(parse_d(el.d),lambda q:(q[0]-ax,q[1]-ay)),el.fill,el.stroke,el.width) for el in pt.els]


def projected_coat(fig, view, joints):
    """Place the pocket, badge and pen shapes on the actual garment surface."""
    ctx=make_ctx(fig,view,Canvas(UNIT,(0.,0.)))
    shell=outer_shell(ctx)
    wx,wy=joints['waist']
    def point(a,y):
        x,z=view.project(shell.point(a,y,.16))
        return (UNIT*(x-wx),UNIT*(z-wy))
    def polygon(coords,fill,stroke='none',width=1.):
        pts=[point(a,y) for a,y in coords]
        return path('M'+' L'.join(f'{x:.3f},{y:.3f}' for x,y in pts)+' Z',fill,stroke,width)
    def seam(coords,col,width):
        pts=[point(a,y) for a,y in coords]
        return line('M'+' L'.join(f'{x:.3f},{y:.3f}' for x,y in pts),col,width)
    out=[]
    # Badge and pen pocket are on opposite anatomical sides. Mirrored
    # cells preserve that identity when the engine flips the artwork.
    for side in (-1,1):
        a=side*40*view.lateral
        if min(view.facing(a-10),view.facing(a+10))<.21:
            continue
        y=fig.y_under-fig.T*.025
        lo,hi=sorted((a-11,a+11))
        # Chest pocket follows the plane of the coat, not the screen.
        if side==1:
            y1=y+fig.T*.13
            out += [polygon([(lo,y),(hi,y),(hi-2,y1),(a,y1+.65),(lo+2,y1)], '#922c3d', LAB_COAT_DK,1.5),
                    seam([(lo+1,y+1.0),(hi-1,y+1.0)], LAB_COAT_LT,1.1)]
            for i,col in enumerate(('#eee6cb','#ad3b4c')):
                aa=a-5+i*8
                out += [polygon([(aa-1.8,y+.7),(aa-1.8,y-5.4-i*.7),(aa+1.8,y-5.4-i*.7),(aa+1.8,y+.7)],col,LAB_COAT_DK,.8),
                        seam([(aa+1.7,y-4.6-i*.7),(aa+1.7,y-.9)],'#ddd7ca',.85)]
        else:
            # Broad badge, not text pretending to be readable at game scale.
            cy=y+1.2
            out += [polygon([(lo,cy-3.6),(hi,cy-3.6),(hi,cy+3.6),(lo,cy+3.6)], '#214b6a', '#b3d2e0',1.25)]
            x0,y0=point(a,cy)
            x1,_=point(a+9,cy)
            sx=max(.55,min(1.1,abs(x1-x0)/5.5))
            for tilt in (-56,56,0):
                p=ellipse(0,0,6.1,2.05,'none','#f0e3c6',.85)
                p.set('transform',f'translate({x0:.3f} {y0:.3f}) scale({sx:.3f} 1) rotate({tilt})')
                out.append(p)
            out.append(ellipse(x0,y0,1.2,1.2,'#f0e3c6'))
    return out


def coat_panels(fig, view, joints):
    ctx=make_ctx(fig,view,Canvas(UNIT,(0.,0.)))
    shell=outer_shell(ctx)
    hem=fig.joints['right_knee'][1]-3.5*fig.k
    top=fig.y_belt
    loft=skirt_loft(fig,top,hem,.55*fig.k,1.15,base=shell)
    edge=opening_edge(fig,loft,14.,0.)
    def opening(a,y):
        t=max(0.,min(1.,(y-top)/(hem-top)))
        return (abs(wrap180(a))-edge(y,4.0*fig.k*t))*.2
    def details(pt,side):
        sign=-1 if side=='right' else 1
        a=sign*42.
        y0=top+.32*(hem-top)
        y1=top+.65*(hem-top)
        margin=all_of(opening,half_of(side),lambda angle,y:(17.-abs(wrap180(angle-a)))*.2)
        pt.region(loft_region(view,loft,y0,y1,margin),'#922c3d',outline=.48)
        pt.region(loft_region(view,loft,y0-.6*fig.k,y0+2.4*fig.k,margin),'#a24553',outline=.35)
        for run in surface_line(ctx,loft,[(a-sign*12,y0+.7),(a,y0+.7),(a+sign*12,y0+.7)],out=.17):
            pt.line(run,LAB_COAT_LT,.48)
        for run in surface_line(ctx,loft,[(sign*(edge(top+(hem-top)*i/20,4.0*fig.k*i/20)+3),top+(hem-top)*i/20) for i in range(21)],out=.11):
            pt.line(run,LAB_COAT_DK,.55)
        pt.flat(loft_region(view,loft,hem-1.6*fig.k,hem,all_of(opening,half_of(side))),'#581c2b')
    # In profile, both articulated panels need their full silhouette.
    # A visibility cut at rest leaves a thin strip when a thigh rotates.
    # In frontal views, keep the open front of the coat clear.
    parts=lobe_parts(ctx,'outer','outer:coat',loft,top,hem,LAB_COAT,opening,z=(32.,32.5),solid=view.key == 'side',extra=details)
    ax,ay=(UNIT*v for v in joints['waist'])
    return {p.name:[path(to_d(parse_d(el.d),lambda q:(q[0]-ax,q[1]-ay)),el.fill,el.stroke,el.width) for el in p.els] for p in parts}


def tailored_limb_detail(dv, name, color, kind):
    """Place seam and crease marks inside the existing projected limb."""
    part = next((p for p in dv.parts if p.name == name), None)
    if part is None:
        return []
    side = name.split('_',1)[0]
    joint_pair = {
        'arm_u': ('shoulder','elbow'), 'arm_l': ('elbow','wrist'),
        'leg_u': ('hip','knee'), 'leg_l': ('knee','ankle'),
    }
    segment = name[len(side)+1:].split('__')[0]
    start,end=joint_pair[segment]
    ax,ay=(UNIT*v for v in dv.joints['waist'])
    offset=(dv.cell_x+CELL_W/2+ax, GROUND+ay)
    def point(joint):
        x,y=dv.joints[f'{side}_{joint}']
        return (UNIT*x-ax, UNIT*y-ay)
    a,b=point(start),point(end)
    length=math.dist(a,b)
    if length<1.0:
        return []
    ux,uy=((b[0]-a[0])/length,(b[1]-a[1])/length)
    nx,ny=-uy,ux
    def local(p):
        dx,dy=p[0]-offset[0]-a[0],p[1]-offset[1]-a[1]
        return (dx*ux+dy*uy, dx*nx+dy*ny)
    # The generated garment silhouettes are polygonal. Use their actual
    # cross sections, not the unprojected body radius, for the seam placement.
    outlines=[]
    for el in part.els:
        if el.fill != color:
            continue
        segs=parse_d(el.d)
        if any(c not in ('M','L','Z') for c,_ in segs):
            continue
        pts=[local(pts[0]) for c,pts in segs if pts]
        if len(pts)>3:
            outlines.append(pts)
    if not outlines:
        return []
    poly=max(outlines,key=lambda pts:max(p[0] for p in pts)-min(p[0] for p in pts))
    def P(t,f):
        x=t*length
        ys=[p[1]+(q[1]-p[1])*(x-p[0])/(q[0]-p[0]) for p,q in zip(poly,poly[1:]+poly[:1])
            if min(p[0],q[0])<=x<=max(p[0],q[0]) and abs(q[0]-p[0])>1e-6]
        if len(ys)<2:
            return None
        d=lerp(min(ys),max(ys),f)
        return (a[0]+ux*x+nx*d,a[1]+uy*x+ny*d)
    def run(points,c,w):
        pts=[P(t,f) for t,f in points]
        if any(p is None for p in pts):return []
        return [line('M'+' L'.join(f'{x:.3f},{y:.3f}' for x,y in pts),c,w)]
    if kind=='trouser':
        return (run([(.16,.56),(.39,.55),(.70,.54),(.89,.55)],light(color,.16),1.15)
                +run([(.83,.20),(.88,.39),(.91,.60)],shade(color,.30),1.15))
    if segment=='arm_l':
        return (run([(.20,.76),(.48,.74),(.82,.75)],light(color,.22),1.15)
                +run([(.86,.14),(.87,.50),(.87,.86)],LAB_COAT_LT,.9)
                +run([(.76,.20),(.79,.41),(.82,.54)],LAB_COAT_DK,1.25))
    return (run([(.17,.72),(.35,.73),(.65,.73)],light(color,.20),1.2)
            +run([(.70,.23),(.76,.39),(.82,.53)],LAB_COAT_DK,1.2))


def bow_tie(key):
    # The neutral shirt has the same waist/neck proportions in every view.
    cx,cy,scale={'front':(0,-94,1.22),'front_3q':(16,-94.5,.94)}[key]
    a=[shape('M-3,-3 L-14,-8 Q-17,-1 -14,7 L-3,2 Z',TIE,1.5),
       shape('M3,-3 L14,-8 Q17,-1 14,7 L3,2 Z',TIE_DK,1.5),
       path('M-12,-5 L-5,-2 L-5,1 L-12,3 Z','#d75b69'),
       path('M12,-5 L5,-2 L5,1 L12,3 Z',TIE),
       shape('M-3,-4 L3,-4 L4,4 L-4,4 Z',TIE_DK,1.3)]
    for x,y in [(-11,-3),(-12,3),(-6,0),(11,-3),(12,3),(6,0)]:
        a.append(ellipse(x,y,.9,.9,CREAM))
    for p in a:
        p.set('transform',f'translate({cx} {cy}) scale({scale} 1)')
    return a


def build_overlay(spec):
    # Draw the stock parts only to read their binding names and joint positions.
    # The authored head and expressions replace these names, not their channels.
    views = [*VIEWS,*(replace(v,mirrored=True) for v in VIEWS)]
    fig, drawn = draw_views(replace(spec,overlay=''), views)
    root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','width':'3200mm','height':'600mm',
                           'viewBox':'0 0 3200 600',
                           'data-overlay-ref':f'height:{fig.H:g} head:{fig.hh:g} trunk:{fig.T:.8g} leg:{fig.sole_y-fig.y_hip:g}'})
    root.append(ET.Comment(' Generated by scripts/svg_art/will_force_art.py. Edit that source. '))
    for dv in drawn:
        view,key=dv.view,dv.view.key
        cell=ET.SubElement(root,'g',{'data-view':key,**({'data-figure':'mirrored'} if view.mirrored else {})})
        parts={p.name for p in dv.parts}
        def add(name,art,anchor='neck',scale='head head',mode='replace',allow_empty=False):
            if (not art and not allow_empty) or name not in parts:
                return
            x,y=dv.joints[anchor]
            g=ET.SubElement(cell,'g',{'data-overlay-part':name,'data-overlay-mode':mode,
               'data-overlay-anchor':anchor,'data-overlay-scale':scale,
               'transform':f'translate({dv.cell_x+CELL_W/2+UNIT*x:.3f} {GROUND+UNIT*y:.3f})'})
            g.extend(art)
        add('head',head_art(key))
        add('head_ears',ears(key))
        add('hair_mane',mane_top(key))
        add('hair_mane_low',mane_low(key))
        expressions=dict(face.expression_palette(spec.face.expression_profile))
        # Retain the established channels, but give the host more readable
        # expressions. Keep visemes tied to the chosen emotion.
        expressions['neutral']=replace(expressions['neutral'],lid=.12,brow_raise=.12,smile=.14)
        expressions['smug']=replace(expressions['smug'],lid=.54,brow_outer=.72,skew=.85,smile=.62)
        expressions['happy']=replace(expressions['happy'],open=.42,wide=.24,smile=1.15,teeth=.9,squint=.60)
        expressions['surprised']=replace(expressions['surprised'],brow_raise=1.18,lid=-.55,open=.95)
        if view.mirrored:
            expressions={n:replace(e,gaze=(-e.gaze[0],e.gaze[1])) for n,e in expressions.items()}
        for n,e in expressions.items():
            add(face.eyes_part(n),eyes(key,e))
            add(face.brows_part(n),brows(key,e))
        for n in face.TALKING:
            for vis in face.VISEMES:
                add(face.mouth_part(n,vis),mouth(key,face.with_viseme(expressions[n],vis)))
        add('face_blink',eyes(key,expressions['neutral'],True))
        add('torso__outer',coat_upper(fig,view,dv.joints)+projected_coat(fig,view,dv.joints),'waist','height trunk')
        panels=coat_panels(fig,view,dv.joints)
        for name in sorted(parts):
            if name in panels:
                add(name,panels[name],'waist','height trunk')
            elif name.endswith('__outer_drape') or ('skirt' in name and name.endswith('__outer')):
                add(name,[],'waist','height trunk',allow_empty=True)
        for name in sorted(parts):
            if name.endswith('__outer') and name.split('__')[0].endswith(('arm_l','arm_u')):
                add(name,tailored_limb_detail(dv,name,LAB_COAT,'sleeve'),'waist','height trunk','over')
            elif name.endswith('__legwear') and name.split('__')[0].endswith(('leg_l','leg_u')):
                add(name,tailored_limb_detail(dv,name,spec.outfit.bottom_color,'trouser'),'waist','height leg','over')
        if key in ('front','front_3q'):
            add('torso__bow_tie',bow_tie(key),'waist','height trunk')
    ET.indent(root,space='  ')
    return ET.tostring(root,encoding='unicode')+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=OUTPUT)
    args=p.parse_args()
    spec,_=load(RECIPE)
    args.output.write_text(build_overlay(spec),encoding='utf8')


if __name__=='__main__':
    main()
