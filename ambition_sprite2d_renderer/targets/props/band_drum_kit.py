"""The drum kit of the bossofthegame's band (``docs/planning/game/final-boss.md``).

A prop of the stage, not of a body: an agent plays it in its ``band_drums``
row, sat on the kit's throne with a stick in each fist
(``targets/characters/_band_instruments.py``). Seen from the front three
quarters, as the band's rows are: a bass drum with a dark head, a snare, two
rack toms, a floor tom, a hi-hat, a crash and a ride on their stands, and the
throne behind. No writing on the bass drum head: the game may draw a prop
mirrored.

Animations: ``idle`` (one frame) and ``played`` (the cymbals shake, the
heads flash on the beat). No drop shadows: the game draws them.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

from ...authoring.draw_recorder import rasterize_svg
from ...chargen.drawkit import Ctx
from ...chargen.geometry import VIEW_BY_KEY
from ...chargen.svgout import Canvas, Paint
from ..characters import _art_cast_kit as K
from ..characters._band_instruments import WALNUT, Strap, draw_bass, draw_guitar, draw_triangle
from .art_props import _publisher

FRAME = (288, 208)
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 1000), ("played", 4, 85)]

SHELL = (196, 40, 60, 255)
SHELL_DARK = (128, 22, 40, 255)
CHROME = (205, 210, 220, 255)
CHROME_DARK = (120, 126, 140, 255)
HEAD = (238, 232, 218, 255)
HEAD_DARK = (36, 30, 44, 255)
BRASS = (226, 182, 82, 255)
BRASS_DARK = (168, 124, 40, 255)
SEAT = (40, 34, 48, 255)
FLASH = (255, 236, 170, 255)


def _tube(f: K.Frame, points, width=3.8) -> None:
    f.limb(points, width, HEAD_DARK)
    f.limb(points, width-1.1, CHROME_DARK, body=False)
    f.ink([(x-.65,y-.35) for x,y in points], .85, CHROME)


def _stand(f: K.Frame, x: float, top: float, foot: float, spread=12.0) -> None:
    _tube(f, [(x, top), (x, foot-10)])
    for dx in (-spread, 0.0, spread):
        _tube(f, [(x, foot-17), (x+dx, foot-2)], 3.3)
        f.limb([(x+dx-2,foot-2),(x+dx+2,foot-2)], 3.0, HEAD_DARK)
    for y in (top+12, (top+foot)*.5, foot-17):
        f.poly([(x-3,y-2),(x+3,y-2),(x+3,y+2),(x-3,y+2)], CHROME_DARK)
        f.ink([(x-2,y-1),(x+1,y-1)], 1.0, CHROME)
        f.dot(x+3,y,1.6,CHROME_DARK)


def _cymbal(f: K.Frame, x: float, y: float, r: float, tilt: float, shake: float) -> None:
    a = math.radians(tilt + shake)
    ca, sa = math.cos(a), math.sin(a)
    def at(px, py):
        return (x+px*ca-py*sa, y+px*sa+py*ca)
    def ring(radius, aspect=.22, dy=0.0):
        return [at(radius*math.cos(math.tau*j/48), radius*aspect*math.sin(math.tau*j/48)+dy) for j in range(48)]
    f.poly(ring(r,dy=1.5), BRASS_DARK)
    f.poly(ring(r), BRASS)
    f.poly(ring(r*.88), (236,195,99,255), body=False)
    for k in (.86,.68,.49):
        pts=ring(r*k)
        f.ink(pts+pts[:1],.65,BRASS_DARK)
    f.poly(ring(r*.21,aspect=.37,dy=-1.0), (247,210,124,255), body=False)
    f.ink([at(-r*.88,0),at(-r*.58,-r*.11),at(-r*.25,-r*.15)], .9, (255,231,158,255))
    f.ellipse(x,y-1.4,2.6,1.8,HEAD_DARK)
    f.ellipse(x,y-2.4,1.45,1.1,CHROME,body=False)


def _drum(f: K.Frame, cx: float, top: float, rx: float, depth: float, flash: float) -> None:
    # The head may be angled toward the player, independent of the camera.
    ry = rx * 0.25
    bottom = top+depth
    f.ellipse(cx,bottom,rx,ry,SHELL_DARK)
    f.poly([(cx-rx,top),(cx+rx,top),(cx+rx,bottom),(cx-rx,bottom)],SHELL)
    f.poly([(cx-rx,top),(cx-rx*.67,top),(cx-rx*.67,bottom),(cx-rx,bottom)],(152,30,52,255),body=False)
    f.poly([(cx-rx*.60,top),(cx-rx*.29,top),(cx-rx*.29,bottom),(cx-rx*.60,bottom)],(224,66,83,255),body=False)
    f.poly([(cx+rx*.50,top),(cx+rx,top),(cx+rx,bottom),(cx+rx*.50,bottom)],SHELL_DARK,body=False)
    for offset in (-.82,-.45,0,.45,.82):
        x=cx+rx*offset
        dy=ry*math.sqrt(1-offset*offset)
        y0,y1=top+dy+1,bottom+dy-1
        f.limb([(x,y0),(x,y1)],1.7,CHROME_DARK,body=False)
        f.limb([(x,y0+3),(x,y0+7)],3.3,CHROME,body=False)
        f.limb([(x,y1-7),(x,y1-3)],3.3,CHROME,body=False)
    def arc(y):
        return [(cx+rx*math.cos(math.pi*j/24),y+ry*math.sin(math.pi*j/24)) for j in range(25)]
    f.ink(arc(bottom),3.2,CHROME_DARK)
    f.ink(arc(bottom-1),1.5,CHROME)
    f.ellipse(cx,top,rx+.5,ry+1.0,CHROME_DARK)
    f.ellipse(cx,top-.6,rx-.4,ry-.15,CHROME,body=False)
    f.ellipse(cx,top-.3,rx-2.4,max(1.0,ry-1.6),HEAD,body=False)
    f.ink([(cx-rx*.73,top),(cx-rx*.32,top-ry*.55),(cx+rx*.35,top-ry*.55)],.75,(255,249,236,255))
    if flash:
        f.ellipse(cx,top,rx-3.1,max(1.0,ry-2.2),K.shade(FLASH,1.0),body=False)


def _bass(f: K.Frame, cx: float, cy: float, r: float, foot: float) -> None:
    rx, depth = r*.91, 24.0
    # Rear hoop and curved red shell, with the front head nearer the viewer.
    f.ellipse(cx+depth,cy,rx,r,SHELL_DARK)
    f.poly([(cx,cy-r),(cx+depth,cy-r),(cx+depth,cy+r),(cx,cy+r)],SHELL)
    f.poly([(cx,cy-r),(cx+depth,cy-r),(cx+depth,cy-r*.74),(cx,cy-r*.74)],(224,63,80,255),body=False)
    f.poly([(cx,cy+r*.50),(cx+depth,cy+r*.50),(cx+depth,cy+r),(cx,cy+r)],SHELL_DARK,body=False)
    f.ink([(cx+depth+rx*math.cos(a),cy+r*math.sin(a)) for a in [math.radians(j) for j in range(-90,91,6)]],3.2,CHROME_DARK)
    for angle in (-70,-34,0,34,70):
        a=math.radians(angle)
        x,y=cx+rx*math.cos(a),cy+r*math.sin(a)
        _tube(f,[(x,y),(x+depth-4,y)],2.5)
        f.limb([(x+depth-9,y),(x+depth-4,y)],3.5,CHROME,body=False)
    f.ellipse(cx,cy,rx+1,r+1,HEAD_DARK)
    f.ellipse(cx,cy,rx,r,CHROME_DARK,body=False)
    f.ellipse(cx,cy-.4,rx-1.5,r-1.5,CHROME,body=False)
    f.ellipse(cx,cy,rx-4.2,r-4.2,HEAD_DARK,body=False)
    f.ellipse(cx,cy,rx-7,r-7,(49,43,59,255),body=False)
    f.ellipse(cx,cy,rx-9,r-9,(40,35,49,255),body=False)
    f.ink([(cx+(rx-5.7)*math.cos(a),cy+(r-5.7)*math.sin(a)) for a in [math.radians(j) for j in range(207,323,5)]],1.2,(88,83,101,255))
    f.ellipse(cx+12,cy+17,8.4,8.4,CHROME_DARK,body=False)
    f.ellipse(cx+12,cy+17,6.8,6.8,(15,13,23,255),body=False)
    for j in range(10):
        a=math.tau*j/10
        x,y=cx+(rx-2)*math.cos(a),cy+(r-2)*math.sin(a)
        f.ellipse(x,y,1.8,1.8,CHROME_DARK,body=False)
        f.dot(x-.5,y-.6,.6,CHROME)
    for dx in (-30,30):
        x=cx+dx
        _tube(f,[(x,cy+25),(cx+dx*1.28,foot-2)],3.5)
        f.limb([(cx+dx*1.28-2,foot-2),(cx+dx*1.28+2,foot-2)],3,HEAD_DARK)


def _draw(i: int, n: int, played: bool):
    f = K.Frame(FRAME)
    foot = FRAME[1]-5.0
    beat = played and i%2==0
    shake = (5.0 if i%2==0 else -4.0) if played else 0.0
    # Throne and pedal assembly, behind the kit.
    _stand(f,150.0,foot-63.0,foot,spread=13.0)
    f.ellipse(150.0,foot-63.0,21,7,HEAD_DARK)
    f.ellipse(150.0,foot-66.0,21,5.5,SEAT)
    f.ink([(133,foot-66),(141,foot-69),(155,foot-69)],1.2,(94,84,104,255))
    # Keep the posts and cymbal centers on the same physical supports.
    for x,y,r,tilt,s in ((46,54,34,-12,shake),(240,66,37,9,-shake)):
        _stand(f,x,y,foot)
        _cymbal(f,x,y,r,tilt,s)
    _stand(f,70,94,foot,spread=10)
    _cymbal(f,70,101,20,0,0)
    _cymbal(f,70,96 if not beat else 99,20,0,0)
    # Floor tom legs and braces attach to the shell.
    for dx in (-17,17):
        _tube(f,[(214+dx,foot-57),(214+dx,foot-23),(214+dx*1.25,foot-2)],3.2)
        f.limb([(214+dx*1.25-2,foot-2),(214+dx*1.25+2,foot-2)],3,HEAD_DARK)
    _drum(f,214,foot-82,25,40,0.0)
    _bass(f,138,foot-46,43,foot)
    # Rack toms have a shared metal post fixed to the top of the kick.
    _tube(f,[(144,foot-87),(144,foot-110),(112,foot-108)],4.4)
    _tube(f,[(144,foot-110),(160,foot-106)],4.4)
    f.ellipse(144,foot-109,4.3,3.4,CHROME_DARK)
    _drum(f,112,foot-118,18,22,0.85 if played and not beat else 0.0)
    _drum(f,160,foot-116,20,24,0.8 if beat else 0.0)
    # Snare basket and tripod are visible in front of the kick.
    _stand(f,92,foot-62,foot,spread=11)
    _tube(f,[(76,foot-62),(83,foot-56),(101,foot-56),(108,foot-62)],2.8)
    _drum(f,92,foot-76,22,14,1.0 if beat else 0.0)
    return f.finish(width=1.25)


TARGETS: Dict[str, dict] = {
    "band_drum_kit": _publisher("band_drum_kit", "Drum Kit", ROWS, FRAME, lambda anim, i, n: _draw(i, n, anim == "played"),
                                {"foot": (144.0, float(FRAME[1])),
                                 "contact:approach": (150 / 288, 1.0), "contact:seat": (150 / 288, 135 / 208),
                                 "contact:play": (104 / 288, 103 / 208)}, "Scenery", ["prop", "scenery", "stage", "band", "boss_stage"]),
}

GUITAR_FRAME = (212, 76)
BASS_FRAME = (260, 84)
TRIANGLE_FRAME = (86, 92)


def _paint_to_image(paint, size):
    width, height = size
    paths = "".join(f'<path d="{e.d}" fill="{e.fill}" stroke="{e.stroke}" stroke-width="{e.width}" '
                    f'stroke-linejoin="round" stroke-linecap="{e.cap}" opacity="{e.opacity}" />' for e in paint.els)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{paths}</svg>'
    return rasterize_svg(svg, size)


def _loose_guitar():
    canvas = Canvas(2, (48, 38))
    ctx = Ctx(fig=None, view=VIEW_BY_KEY["front"], cv=canvas)
    paint = Paint(canvas)
    strap = Strap((0, 0, 0), (1, 0, 0), (0, 1, 0), (0.55, -0.35, 1))
    draw_guitar(ctx, paint, strap, 1.0)
    return _paint_to_image(paint, GUITAR_FRAME)


def _loose_bass():
    canvas = Canvas(2, (56, 42))
    ctx = Ctx(fig=None, view=VIEW_BY_KEY["front"], cv=canvas)
    paint = Paint(canvas)
    strap = Strap((0, 0, 0), (1, 0, 0), (0, 1, 0), (0.55, -0.35, 1))
    draw_bass(ctx, paint, strap, 1.0, WALNUT)
    return _paint_to_image(paint, BASS_FRAME)


def _loose_triangle():
    paint = Paint(Canvas(3.4, (43, 5)))
    draw_triangle(paint, 0, 0, 1.0)
    paint.line([(11, 4), (11, 21)], "#5d6270", 1.8, fixed=True)
    paint.line([(11, 4), (11, 21)], "#d4d7de", 0.9, fixed=True)
    return _paint_to_image(paint, TRIANGLE_FRAME)


TARGETS.update({
    "band_guitar": _publisher("band_guitar", "Electric Guitar", [("idle", 1, 1000)], GUITAR_FRAME,
                              lambda *_: _loose_guitar(), {}, "Pickup", ["instrument"]),
    "band_bass": _publisher("band_bass", "Bass Guitar", [("idle", 1, 1000)], BASS_FRAME,
                            lambda *_: _loose_bass(), {}, "Pickup", ["instrument"]),
    "band_triangle": _publisher("band_triangle", "Triangle", [("idle", 1, 1000)], TRIANGLE_FRAME,
                                lambda *_: _loose_triangle(), {}, "Pickup", ["instrument"]),
})
