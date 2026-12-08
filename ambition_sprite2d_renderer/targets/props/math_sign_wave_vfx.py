"""Literal sign-wave gags for the Math dimension.

A mechanical greeting glove and a flexible sine-wave signboard. Both are
continuous loops; their supports stay fixed at the published base anchor.
All the paint, trim and fasteners on the flexible board share one deformation.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ._character_vfx_common import (
    Canvas, make_spec, publish_canonical, publish_catalog, sheet_files,
)

TARGET_NAME = "math_sign_wave_vfx"
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "math_sign_wave", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)
BASE = (72.0, 116.0)
ROWS = [
    ("math_hand_wave_sign", 24, 55),
    ("math_sine_wave_sign", 24, 55),
]

# Painted enamel, iron and brass, using the Math Town terrace palette.
INK = (30, 39, 52, 255)
IRON = (57, 69, 82, 255)
IRON_LIGHT = (121, 140, 153, 255)
BRASS_DARK = (115, 77, 43, 255)
BRASS = (200, 150, 70, 255)
BRASS_LIGHT = (248, 218, 151, 255)
CREAM = (248, 240, 219, 255)
ENAMEL = (43, 92, 104, 255)
ENAMEL_LIGHT = (66, 121, 129, 255)
BLUE = (50, 86, 139, 255)
BLUE_LIGHT = (83, 128, 181, 255)
GLOVE = (248, 245, 232, 255)
GLOVE_SHADE = (186, 199, 204, 255)
GLOVE_LIGHT = (255, 253, 244, 255)


def _chamfer(x0, y0, x1, y1, r):
    return [(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),
            (x1-r,y1),(x0+r,y1),(x0,y1-r),(x0,y0+r)]


def _rivet(c, x, y, r=2.0):
    c.ellipse((x,y), r, fill=BRASS_DARK, outline=INK, width=.8)
    c.ellipse((x-.25,y-.3), r*.67, fill=BRASS)
    c.ellipse((x-.55,y-.65), r*.27, fill=BRASS_LIGHT)


def _post(c: Canvas, top=55.):
    """Rigid metal post and bolted footing, behind either sign face."""
    x,y=BASE
    c.polygon(_chamfer(x-5.5,top,x+5.5,y-3,1.5),IRON,INK,1.6)
    c.rect((x-3.1,top+2,x-.6,y-6),fill=IRON_LIGHT)
    c.rect((x+2.2,top+2,x+4.6,y-6),fill=INK)
    c.polygon(_chamfer(x-7.5,99,x+7.5,106,1.5),BRASS_DARK,INK,1.3)
    c.line([(x-5.7,100.5),(x+5.7,100.5)],BRASS_LIGHT,1.2)
    c.polygon(_chamfer(x-12,y-6,x+12,y,2.3),IRON,INK,1.5)
    c.line([(x-9,y-4.5),(x+9,y-4.5)],IRON_LIGHT,1.2)
    for dx in (-7,7):
        _rivet(c,x+dx,y-2.9,1.35)


def _board(c, box, face, light):
    """A thin beveled enamel plaque with a real border and corner fasteners."""
    x0,y0,x1,y1=box
    c.polygon(_chamfer(x0+1,y0+2,x1+2,y1+3,4),INK)
    c.polygon(_chamfer(x0,y0,x1,y1,4),BRASS,INK,1.7)
    c.polygon(_chamfer(x0+3.5,y0+3.5,x1-3.5,y1-3.5,2.6),face,BRASS_DARK,.9)
    c.line([(x0+5,y0+1.5),(x1-5,y0+1.5)],BRASS_LIGHT,1.4)
    c.line([(x0+6,y1-1.6),(x1-6,y1-1.6)],BRASS_DARK,1.4)
    c.line([(x0+6,y0+5.1),(x1-6,y0+5.1)],light,1.1)
    for x in (x0+7,x1-7):
        for y in (y0+7,y1-7):
            _rivet(c,x,y,1.65)


# Simple sign-painter strokes, reused on both plaques. No detached text layer
# or font dependency: the letters move with the painted surface.
_GLYPHS = {
    'H': [[(0,0),(0,1)],[(1,0),(1,1)],[(0,.49),(1,.49)]],
    'E': [[(1,0),(0,0),(0,1),(1,1)],[(0,.49),(.84,.49)]],
    'L': [[(0,0),(0,1),(1,1)]],
    'O': [[(.22,0),(.78,0),(1,.2),(1,.8),(.78,1),(.22,1),
           (0,.8),(0,.2),(.22,0)]],
    'S': [[(1,.08),(.77,0),(.22,0),(0,.19),(0,.38),(.22,.5),
           (.78,.5),(1,.64),(1,.83),(.78,1),(.2,1),(0,.92)]],
    'I': [[(.1,0),(.9,0)],[(.5,0),(.5,1)],[(.1,1),(.9,1)]],
    'N': [[(0,1),(0,0),(1,1),(1,0)]],
    'W': [[(0,0),(.19,1),(.5,.48),(.81,1),(1,0)]],
    'A': [[(0,1),(.5,0),(1,1)],[(.22,.63),(.78,.63)]],
    'V': [[(0,0),(.5,1),(1,0)]],
    ' ': [],
}


def _lettering(c, text, cx, cy, w, h, gap, stroke):
    left=cx-(len(text)*w+(len(text)-1)*gap)/2
    for i,ch in enumerate(text):
        for path in _GLYPHS[ch]:
            pts=[(left+i*(w+gap)+x*w,cy-h/2+y*h) for x,y in path]
            c.line([(x+.35,y+.75) for x,y in pts],INK,stroke+.3)
            c.line(pts,CREAM,stroke)
            for point in (pts[0],pts[-1]):
                c.ellipse(point,stroke/2,fill=CREAM)


def _rotate(origin, angle):
    ct,st=math.cos(angle),math.sin(angle)
    return lambda x,y: (origin[0]+ct*x-st*y,origin[1]+st*x+ct*y)


def _curve(start, segments, steps=8):
    """Sample connected cubic Beziers in hand-local coordinates."""
    pts=[start]
    for a,b,end in segments:
        x0,y0=pts[-1]
        for i in range(1,steps+1):
            t=i/steps; q=1-t
            pts.append((q**3*x0+3*q*q*t*a[0]+3*q*t*t*b[0]+t**3*end[0],
                        q**3*y0+3*q*q*t*a[1]+3*q*t*t*b[1]+t**3*end[1]))
    return pts


# One continuous outline with a distinct thumb, four fingers, and a palm.
# It is transformed as a whole around the cuff (rather than rotating ellipses
# with unrotated axes), so the finger silhouette holds together in every pose.
_HAND = _curve((-5.5,0), [
    ((-6,-4),(-7,-5),(-10,-7)),
    ((-13,-9),(-16,-13),(-14.5,-16)),
    ((-13,-19),(-10,-17),(-7.5,-13)),
    ((-7,-18),(-8.8,-25),(-6.8,-27.5)),
    ((-4.4,-30),(-1.7,-28),(-1.7,-24.5)),
    ((-1.5,-21),(-1.2,-18),(-1.0,-16.0)),
    ((-.8,-21),(-.8,-29),(1.5,-31)),
    ((4.1,-33),(6.5,-30.8),(6.1,-27.3)),
    ((5.7,-23),(5.4,-19),(5.4,-16)),
    ((6.7,-20),(7.0,-26),(9.7,-27)),
    ((12.4,-28),(14.1,-25.3),(12.9,-22.5)),
    ((11.7,-19),(11,-15.8),(10.8,-14)),
    ((12.3,-16),(13.5,-20.4),(16,-19.8)),
    ((19,-19),(18.3,-15.4),(16.9,-12.7)),
    ((14.7,-8.4),(12.5,-3.2),(8,-1.5)),
    ((6.4,-.5),(5.5,0),(5.5,0)),
    ((2,1),(-2,1),(-5.5,0)),
])


def _glove(c, wrist, theta):
    tr=_rotate(wrist,theta)
    c.polygon([tr(x,y) for x,y in _HAND],GLOVE,INK,1.65)
    # Lower palm shadow and a soft heel, with no internal outlines between fingers.
    shadow=_curve((-5,-1.0),[
        ((-6,-4),(-9,-7),(-10,-9)),
        ((-5,-6),(-1,-6),(3,-7)),
        ((8,-7),(12,-10),(15,-12)),
        ((13,-7),(10,-3),(7,-1.5)),
        ((3,.2),(-1,.3),(-5,-1.0)),
    ])
    c.polygon([tr(x,y) for x,y in shadow],GLOVE_SHADE)
    c.line([tr(-4,-23),tr(-3.6,-19)],GLOVE_LIGHT,1.4)
    c.line([tr(2.2,-27),tr(2.1,-21)],GLOVE_LIGHT,1.4)
    c.line([tr(8.8,-23),tr(7.8,-19)],GLOVE_LIGHT,1.2)
    c.line([tr(-6.8,-12),tr(-2.7,-9),tr(-1,-5.6)],IRON_LIGHT,1.15)
    c.line([tr(2.6,-13.5),tr(6.3,-12.7),tr(9,-10.8)],IRON_LIGHT,.95)
    cuff=[(-6.4,-3.7),(6.7,-3.7),(6.3,2.8),(-6.1,2.8)]
    c.polygon([tr(x,y) for x,y in cuff],BRASS,INK,1.4)
    c.line([tr(-5,-2),tr(5,-2)],BRASS_LIGHT,1.35)


PIVOT=(102.,48.)


def _hand_pose(p):
    """A periodic hinged forearm with a smaller delayed wrist rotation."""
    phase=math.tau*(p%1.)
    angle=.59*math.sin(phase)
    wrist=_rotate(PIVOT,angle)(0.,-8.5)
    return wrist, angle+.10*math.sin(phase-.65)


def _math_hand_wave_sign(c: Canvas, p: float):
    _post(c,top=66.)
    # Static mechanical bracket behind the plaque. Only the forearm and glove move.
    c.line([(94,68),(102,48)],INK,8.5)
    c.line([(94,68),(102,48)],IRON,5.6)
    c.line([(92.9,65),(100.5,49)],IRON_LIGHT,1.1)
    wrist,theta=_hand_pose(p)
    c.line([PIVOT,wrist],INK,7.5)
    c.line([PIVOT,wrist],IRON_LIGHT,4.5)
    _rivet(c,*PIVOT,4.)
    _glove(c,wrist,theta)
    _board(c,(23,58,111,94),ENAMEL,ENAMEL_LIGHT)
    _lettering(c,"HELLO",67,76,9.,14.,4.,2.8)


SINE_WIDTH=96.
SINE_AMPLITUDE=10.5


def _sine_displacement(x, p):
    """Traveling sinusoid with the center fixed at the mounting point.

    Subtract its value at x=BASE[0] so the center bolt never translates.
    The subtraction is uniform in x: it does not change the wave's shape.
    """
    phase=math.tau*(p%1.)
    return SINE_AMPLITUDE*(np.sin(math.tau*(x-BASE[0])/SINE_WIDTH-phase)+math.sin(phase))


def _warp_board(c, board, p):
    """Shift every column of the supersampled plaque by its wave displacement.

    The complete painted layer (including lettering, bevels and rivets) uses
    exactly the same material coordinate map. Nearest at the supersample
    level is subpixel at final size; no external textures or assets needed.
    """
    src=np.asarray(board.image)
    height,width=src.shape[:2]
    x=np.arange(width)/c.super
    shift=np.rint(_sine_displacement(x,p)*c.super).astype(np.intp)
    sy=np.arange(height)[:,None]-shift[None,:]
    valid=(sy>=0)&(sy<height)
    result=src[np.clip(sy,0,height-1),np.arange(width)[None,:]].copy()
    result[~valid]=0
    c.image.alpha_composite(Image.fromarray(result))


def _math_sine_wave_sign(c: Canvas, p: float):
    _post(c)
    # This is a physical, flexible sign. The mounting bolt and post do not
    # wobble, and the lettering is painted on the moving panel.
    board=Canvas(c.frame_size,c.super)
    _board(board,(24,36,120,82),BLUE,BLUE_LIGHT)
    _lettering(board,"SINE WAVE",72,48,5.6,8.4,2.1,1.55)
    # One clean period of the printed curve, on a restrained centerline.
    board.line([(35,66),(109,66)],IRON_LIGHT,.9)
    pts=[(36+72*i/64,66-7.4*math.sin(math.tau*i/64)) for i in range(65)]
    board.line(pts,INK,4.6)
    board.line(pts,BRASS_LIGHT,2.8)
    for pt in (pts[0],pts[-1]):
        board.ellipse(pt,1.4,fill=BRASS_LIGHT)
    _rivet(board,72,77.0,2.15)
    _warp_board(c,board,p)


DRAWERS = {
    "math_hand_wave_sign": _math_hand_wave_sign,
    "math_sine_wave_sign": _math_sine_wave_sign,
}
SPECS = {
    "math_hand_wave_sign": make_spec(
        "prop",
        "A literal signboard mounted on a post, with a cartoon glove-hand that waves hello.",
        loop=True,
        placement="source",
        extra_anchor="base",
        attachment="follow_source",
        relationship="sustain",
        size=128,
    ),
    "math_sine_wave_sign": make_spec(
        "prop",
        "A mounted sign panel whose board undulates in a sinusoidal wave while the post remains fixed.",
        loop=True,
        placement="source",
        extra_anchor="base",
        attachment="follow_source",
        relationship="sustain",
        size=128,
    ),
}
ORIGINS = {name: BASE for name, _, _ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Math Sign Wave VFX",
        character_context_id="math_dimension",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        whole_frames=True,
    )


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(
        target_name=TARGET_NAME,
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
    )
