"""Custom sprite-sheet generators for AI-culture enemy archetypes.

This module intentionally avoids the repo's human / toon rigs. Each target is a
standalone custom creature or animated prop-creature rendered directly with PIL.

Targets provided:
- puppy_slug_variant2   : psychedelic dog-face slug homage to DeepDream era (puppy_slug variant).

The tack-on registry discovers this module automatically because it exposes a
TARGETS dict. Each entry renders a separate spritesheet.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Sequence, Tuple

from PIL import Image, ImageDraw

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ambition_sprite2d_renderer.core.draw import blending_draw

RGBA = Tuple[int, int, int, int]
Point = Tuple[float, float]

TARGET_ROWS: Dict[str, List[Tuple[str, int, int]]] = {
    "puppy_slug_variant2": [
        ("idle", 6, 125),
        ("crawl", 8, 92),
        ("gaze", 6, 98),
        ("lunge", 6, 82),
        ("howl", 6, 102),
        ("hurt", 4, 90),
        ("death", 8, 112),
    ],
}

FRAME_SIZE = (320, 320)
WORK_FRAME_SIZE = (640, 640)  # logical canvas is 160×160 at SUPER=4.
SUPER = 4
OUTLINE = (28, 22, 28, 255)
WHITE = (250, 250, 250, 255)
BLACK = (28, 24, 28, 255)
CYAN = (106, 222, 242, 255)
MAGENTA = (244, 114, 214, 255)
GREEN = (140, 236, 136, 255)


def _s(v: float) -> int:
    return int(round(v * SUPER))


def _pt(p: Point) -> Tuple[int, int]:
    return (_s(p[0]), _s(p[1]))


def _box(cx: float, cy: float, rx: float, ry: float) -> Tuple[int, int, int, int]:
    return (_s(cx - rx), _s(cy - ry), _s(cx + rx), _s(cy + ry))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def _poly(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[Point],
    fill: RGBA,
    outline: RGBA = OUTLINE,
    width: float = 1.0,
) -> None:
    ipts = [_pt(p) for p in pts]
    draw.polygon(ipts, fill=fill)
    if outline is not None and width > 0 and len(ipts) >= 2:
        draw.line(
            ipts + [ipts[0]], fill=outline, width=max(1, _s(width)), joint="curve"
        )


def _line(
    draw: ImageDraw.ImageDraw, pts: Sequence[Point], fill: RGBA, width: float = 1.0
) -> None:
    if len(pts) >= 2:
        draw.line(
            [_pt(p) for p in pts], fill=fill, width=max(1, _s(width)), joint="curve"
        )


def _ellipse(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    fill: RGBA,
    outline: RGBA = OUTLINE,
    width: float = 1.0,
) -> None:
    draw.ellipse(
        _box(cx, cy, rx, ry),
        fill=fill,
        outline=outline,
        width=max(1, _s(width)) if outline is not None else 0,
    )


def _circle(
    draw: ImageDraw.ImageDraw,
    p: Point,
    r: float,
    fill: RGBA,
    outline: RGBA = OUTLINE,
    width: float = 1.0,
) -> None:
    _ellipse(draw, p[0], p[1], r, r, fill, outline, width)


def _bezier(a: Point, b: Point, c: Point, d: Point, steps: int = 18) -> List[Point]:
    pts: List[Point] = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        pts.append(
            (
                u * u * u * a[0]
                + 3 * u * u * t * b[0]
                + 3 * u * t * t * c[0]
                + t * t * t * d[0],
                u * u * u * a[1]
                + 3 * u * u * t * b[1]
                + 3 * u * t * t * c[1]
                + t * t * t * d[1],
            )
        )
    return pts


def _ribbon(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[Point],
    width: float,
    fill: RGBA,
    outline: RGBA = OUTLINE,
    highlight: RGBA | None = None,
) -> None:
    _line(draw, pts, outline, width + 1.8)
    _line(draw, pts, fill, width)
    if highlight is not None:
        hi = [(x - width * 0.08, y - width * 0.10) for x, y in pts]
        _line(draw, hi, highlight, max(0.8, width * 0.2))


def _star(
    draw: ImageDraw.ImageDraw,
    center: Point,
    r1: float,
    r2: float,
    points: int,
    fill: RGBA,
    outline: RGBA = OUTLINE,
) -> None:
    pts: List[Point] = []
    for i in range(points * 2):
        ang = math.radians(-90 + i * 180.0 / points)
        rr = r1 if i % 2 == 0 else r2
        pts.append((center[0] + math.cos(ang) * rr, center[1] + math.sin(ang) * rr))
    _poly(draw, pts, fill, outline, 0.8)


def _downsample(img: Image.Image) -> Image.Image:
    return rigdoc.downsampled_canvas(img, FRAME_SIZE, Image.Resampling.LANCZOS)


# ---------------------------------------------------------------------------
# Pieces
#
# Every enemy here is drawn as a rig: each rigid thing (a body, a card, a
# face, a hand, a drone) is painted ONCE by its painter on a scratch canvas
# with its anchor at ``HOME``, cut to what it covers, and placed (and turned)
# through ``shape_rig``. A part flipbook stores each once. A thing that
# changes shape with the pose (a grin opening, a bending arm) is one piece per
# pose value. The old renderers turned a whole body layer each frame, so each
# frame was one picture; a ``_Frame`` turns the body's pieces instead.

#: Where a piece's anchor is painted (logical pixels) on the scratch canvas,
#: which is twice the work frame.
HOME = (float(WORK_FRAME_SIZE[0]) / SUPER, float(WORK_FRAME_SIZE[1]) / SUPER)
_PIECES: Dict[tuple, object] = {}


def _piece(key: tuple, paint: Callable):
    """``(raster, anchor)``: what ``paint(draw)`` paints with its anchor at
    ``HOME``, cut to its box; ``None`` when it paints nothing. ``key`` must
    name everything ``paint`` reads."""
    if key not in _PIECES:
        canvas = Image.new("RGBA", (WORK_FRAME_SIZE[0] * 2, WORK_FRAME_SIZE[1] * 2), (0, 0, 0, 0))
        paint(blending_draw(canvas))
        box = canvas.getchannel("A").getbbox()
        _PIECES[key] = None if box is None else (canvas.crop(box), (HOME[0] * SUPER - box[0], HOME[1] * SUPER - box[1]))
    return _PIECES[key]


class _Frame:
    """A rigid frame pieces ride: turned ``degrees`` (clockwise, as
    ``shape_rig``) about ``pivot`` (logical pixels). ``Image.rotate(a)``
    turns by ``-a`` here."""

    def __init__(self, pivot: Point = (0.0, 0.0), degrees: float = 0.0) -> None:
        self.pivot = pivot
        self.degrees = degrees

    def put(self, img: Image.Image, key: tuple, paint: Callable, at: Point, name: str, degrees: float = 0.0) -> None:
        """Place the piece ``key`` with its anchor at ``at`` (logical pixels
        of this frame, before its turn), turned ``degrees`` more."""
        part = _piece(key, paint)
        if part is not None:
            self.place(img, part, at, name, degrees)

    def place(self, img: Image.Image, part, at: Point, name: str, degrees: float = 0.0, opacity: float = 1.0) -> None:
        """Place the raster ``part`` = (image, anchor) as ``put`` places a
        piece, its alpha scaled by ``opacity``."""
        px, py = self.pivot
        dx, dy = at[0] - px, at[1] - py
        c, s = math.cos(math.radians(self.degrees)), math.sin(math.radians(self.degrees))
        x, y = px + dx * c - dy * s, py + dx * s + dy * c
        rigdoc.blit_rotated(img, part[0], part[1], (x * SUPER, y * SUPER), self.degrees + degrees, round(opacity, 3), part_name=name)


#: The frame itself: no turn.
WORLD = _Frame()


def _stroke_piece(img: Image.Image, frame: _Frame, a: Point, b: Point, paint_line: Callable, key: tuple, name: str) -> None:
    """A straight thing from ``a`` to ``b`` as one piece per quarter-pixel
    length, turned to it: ``paint_line(draw, start, end)`` paints it along +x."""
    length = round(math.hypot(b[0] - a[0], b[1] - a[1]) * 4) / 4
    hx, hy = HOME
    frame.put(
        img,
        key + (length,),
        lambda d: paint_line(d, (hx, hy), (hx + length, hy)),
        a,
        name,
        math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
    )


def _new_frame() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", WORK_FRAME_SIZE, (0, 0, 0, 0))
    return img, blending_draw(img)


def _emotion_eye(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    rx: float,
    ry: float,
    iris: RGBA,
    pupil_shift: float = 0.0,
    blink: float = 0.0,
    outline: RGBA = OUTLINE,
) -> None:
    ry2 = max(0.6, ry * (1.0 - blink))
    _ellipse(draw, x, y, rx, ry2, WHITE, outline, 0.8)
    if blink < 0.92:
        _circle(
            draw, (x + pupil_shift, y + 0.2), min(rx, ry2) * 0.55, iris, outline, 0.7
        )
        _circle(
            draw, (x + pupil_shift * 1.18, y + 0.3), min(rx, ry2) * 0.24, BLACK, None, 0
        )
        _circle(
            draw,
            (x + pupil_shift * 0.8 - 0.7, y - 0.7),
            max(0.5, min(rx, ry2) * 0.12),
            (255, 255, 255, 180),
            None,
            0,
        )


def _noise_squiggles(
    draw: ImageDraw.ImageDraw, pts: Sequence[Point], color: RGBA, width: float = 0.8
) -> None:
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        _line(draw, [a, b], color, width)


# ---------------------------------------------------------------------------
# DeepDream puppy slug: the long, golden lineage.
#
# The old ten overlapping rings have become a single deforming skin surface.
# The surface's normalized material coordinates carry every rosette and
# subsidiary face through compression and extension. The main dog's skull,
# ears, eyes and lower jaw are rigid local parts.

GOLD = (194, 166, 86, 255)
GOLD_LIGHT = (239, 214, 143, 255)
GOLD_DARK = (121, 92, 69, 255)
OLIVE = (105, 119, 83, 255)
OLIVE_LIGHT = (169, 181, 114, 255)
PLUM = (119, 80, 111, 255)
ROSE = (194, 120, 136, 255)
TEAL = (91, 150, 139, 255)
CREAM = (244, 224, 174, 255)
TONGUE = (215, 127, 135, 255)
DREAM_IRISES = ((185, 113, 64, 255), (97, 161, 146, 255), (150, 106, 169, 255))
GROUND = 108.0  # logical coordinates, before the existing 2x publication
# Preserve the old measured collision box in the uncropped 320px frame.
# The prior sheet had bbox (11, 26, 203, 57) and crop origin (37, 134).
BODY_BOX = (48, 160, 251, 217)
HINGE = (-2.4, 2.65)
TRACK_PARENTS = {
    'head': 'mantle', 'far_ear': 'head', 'near_ear': 'head',
    'jaw': 'head', 'tongue': 'jaw', 'eyes': 'head',
    'gaze': 'head', 'howl': 'head', 'lunge': 'head',
}
TWEEN_ROWS = ['idle', 'crawl']


def _mix_color(a: RGBA, b: RGBA, t: float) -> RGBA:
    t = max(0., min(1., t))
    return tuple(round(_lerp(x, y, t)) for x, y in zip(a, b))


def _pulse(t, a, b, c):
    if t <= a or t >= c:
        return 0.
    return _ease((t-a)/(b-a)) if t < b else _ease((c-t)/(c-b))


def _pose_puppy_slug_v2(anim: str, frame_idx: int, nframes: int) -> Dict[str, float]:
    t = frame_idx / max(1, nframes-1)
    phase = frame_idx / max(1, nframes)
    cyc = math.tau * phase
    s, c = math.sin(cyc), math.cos(cyc)
    p = dict(phase=phase, wave=.7, stretch=0., x=0., tall=1., lift=0.,
             tilt=0., ear=0., eyes=0., look=0., mouth=0., dead=0., impact=0.)
    if anim == 'idle':
        p.update(wave=.45, tall=1.+.035*s, lift=.45*s, tilt=1.6*s,
                 ear=3*c, mouth=.16*max(0.,s), eyes=.93 if frame_idx==4 else 0.)
    elif anim == 'crawl':
        p.update(wave=2.0, stretch=.75*s, x=1.2*c, tall=1.-.07*s,
                 lift=.6*c, tilt=3*c, ear=8*c, look=.18*c,
                 mouth=.10*max(0.,s))
    elif anim == 'gaze':
        u=math.sin(math.pi*t)
        p.update(wave=.4, tall=1.+.07*u, lift=-1.6*u, tilt=-6*u,
                 ear=-8*u, look=-.65*u, eyes=-.16*u)
    elif anim == 'lunge':
        # Contract before the existing active interval (.35-.55), then recover.
        wind=_pulse(t,0.,.20,.39)
        strike=_pulse(t,.22,.45,.82)
        p.update(wave=1.2, stretch=-.7*wind+1.05*strike, x=-2.7*wind+5.0*strike,
                 tall=1.+.12*wind-.1*strike, lift=-.8*wind+1.8*strike,
                 tilt=-7*wind+5*strike, ear=-17*strike, mouth=.72*wind+.26*strike,
                 look=.5*strike, impact=strike)
    elif anim == 'howl':
        u=math.sin(math.pi*t)**2
        p.update(tall=1.+.12*u, lift=-2.8*u, tilt=-19*u, ear=-9*u,
                 mouth=.9*u, eyes=.45*u, impact=u)
    elif anim == 'hurt':
        u=math.sin(math.pi*t)
        p.update(wave=.35, stretch=-.56*u, tall=1.+.12*u, x=-2.*u,
                 lift=-1.4*u, tilt=-10*u, ear=-19*u, eyes=.95*u, mouth=.25*u)
    elif anim == 'death':
        d=_ease(t)
        p.update(wave=.5*(1.-d), stretch=.5*d, tall=1.-.58*d, lift=2*d,
                 tilt=19*d, ear=21*d, eyes=min(1.,2*d), mouth=.22*(1.-d)*d,
                 dead=d)
    return p


def _skin_span(p, u):
    """Back and ventral edge, in mantle-local coordinates.

    A pair of tapered ends, an asymmetric shoulder, and four low dorsal
    swellings describe a continuous slug rather than interpenetrating beads.
    A traveling muscle wave deforms the same material coordinates each frame.
    """
    u=max(0.,min(1.,u))
    x=_lerp(-54.+3.*p['stretch'], 41.+5.*p['stretch']+.65*p['x'], u)
    envelope=max(0.,math.sin(math.pi*u))**.48
    belly=13.-3.9*(1.-envelope)
    belly+=.43*envelope*math.sin(math.tau*(3.1*u-p['phase']))*(1.-p['dead'])
    height=(19.5+5.0*u)*envelope
    height+=sum(2.5*math.exp(-((u-site)/.053)**2) for site in (.23,.44,.65,.82))
    height+=p['wave']*envelope*math.sin(math.tau*(2.1*u-p['phase']))
    return x, belly-height*p['tall'], belly


def _skin_point(p, u, v):
    x, top, bottom = _skin_span(p,u)
    return (x, _lerp(top,bottom,v))


def _body_anchor(p):
    return (78.+.35*p['x'], GROUND-13.)


def _head_anchor(p):
    x,y=_skin_point(p,.90,.31)
    a,b=_body_anchor(p)
    # The skull settles at the same support plane as the ventral foot.
    # The rotated nose and chin set the limiting height during collapse.
    return (a+x+2.0,min(b+y+p['lift']-1.5, GROUND-8.2-5.0*p['dead']))


def _local(points, origin=HOME):
    return [(origin[0]+x,origin[1]+y) for x,y in points]


def _skin_band(p,v0,v1,start=0.,end=1.,n=84):
    us=[_lerp(start,end,i/n) for i in range(n+1)]
    return _local([_skin_point(p,u,v0) for u in us]+[_skin_point(p,u,v1) for u in reversed(us)])


def _eye_mark(d, at, rx, ry, iris, closed=0., look=0.):
    x,y=at
    if closed>=.88:
        _line(d, _bezier((x-rx,y),(x-rx*.4,y+ry*.55),(x+rx*.5,y+ry*.5),(x+rx,y),9), OUTLINE,.66)
        return
    ry=max(.38,ry*(1.-max(0.,closed)*.92))
    _ellipse(d,x,y,rx,ry,CREAM,OUTLINE,.64)
    ix=x+rx*.18*look
    _ellipse(d,ix,y+.08,rx*.68,ry*.88,iris,OUTLINE,.42)
    _ellipse(d,ix,y+.08,rx*.38,ry*.58,BLACK,None,0)
    _ellipse(d,ix-rx*.21,y-ry*.28,max(.23,rx*.16),max(.19,ry*.16),WHITE,None,0)


def _rosette(d,p,u,v,rx,ry,index):
    """A dream eye with an irregular nested eyelid and fine radial marks."""
    x,y=_local([_skin_point(p,u,v)])[0]
    ry*=p['tall']
    rx*=1.+p['stretch']*.045
    life=1.-p['dead']
    if life<.18 or ry<.55:
        return
    col=DREAM_IRISES[index%3]
    # Surface folds: the eye is inset into skin, not an eye decal with a black
    # outline floating above the animal. Concentric lobes carry related hues.
    for factor,color in ((1.82,OLIVE),(1.56,ROSE),(1.34,GOLD_LIGHT),(1.13,PLUM)):
        pts=[]
        for k in range(40):
            a=math.tau*k/40
            r=factor*(1.+.085*math.sin(a*5+index)+.045*math.sin(a*9-index))
            pts.append((x+rx*r*math.cos(a),y+ry*r*math.sin(a)))
        _poly(d,pts,_mix_color(GOLD_DARK,color,life),None,0)
    for j in range(12):
        a=math.tau*j/12+index*.23
        _ellipse(d,x+rx*1.48*math.cos(a),y+ry*1.48*math.sin(a),.31,.25,
                 _mix_color(GOLD_DARK,CREAM,life),None,0)
    blink=max(p['dead']*1.8, .96 if (int(p['phase']*8)+index*3)%13==9 else 0.)
    _eye_mark(d,(x,y),rx,ry,col,blink,p['look']*(-1 if index%2 else 1))


def _embedded_face(d,p,u,index):
    """Small puppy faces emerge from folds in the mantle, not medallions."""
    x,y=_local([_skin_point(p,u,.30)])[0]
    sy=p['tall']; life=1.-p['dead']
    if life<.12:
        return
    # Keep the ears and muzzle of each face in the same skin frame. Alter
    # the foreshortening a little from one face to the next.
    turn=(-.30,.12,.44,-.18)[index%4]
    scale=(.82,1.02,1.08,.94)[index%4]
    def pt(a,b): return x+a*scale,y+b*sy*scale
    def oval(a,b,rx,ry,col,edge=None,width=0.):
        X,Y=pt(a,b); _ellipse(d,X,Y,rx*scale,ry*sy*scale,_mix_color(GOLD,col,life),edge,width)
    def path(pts,col,edge=None,width=0.):
        q=[pts[0]]
        for k in range(1,len(pts),3):
            q.extend(_bezier(q[-1],*pts[k:k+3],steps=9)[1:])
        _poly(d,[pt(*a) for a in q],_mix_color(GOLD,col,life),edge,width)
    fur=(OLIVE_LIGHT,GOLD_LIGHT,ROSE,TEAL)[index%4]
    # Cheeks feather out into the patterned flank. Small drooping ears have
    # their own folds, but their roots are obscured by the crown.
    path([(-7,2),(-8,-2),(-5,-4.7),(0,-4.8),(5,-4.7),(8,-2),(7,2),
          (5,5.9),(-3,6.3),(-7,2)],fur)
    for sign in (-1,1):
        def P(a,b): return sign*a,b
        path([P(3.8,-3.2),P(6,-4.8),P(7.6,-3.6),P(7.5,-1.5),P(7.2,1.5),P(6.1,3.5),P(4.4,2.8),
              P(3,1),P(3,-1),P(3.8,-3.2)],_mix_color(fur,GOLD_DARK,.62))
        oval(sign*5.8,-.75,.65,1.65,_mix_color(fur,ROSE,.7))
    oval(turn*2.2,1.7,4.6,2.95,CREAM)
    blink=max(0.,p['dead']*1.7,.96 if (int(p['phase']*8)+index*2)%13==11 else 0.)
    for j in (-1,1):
        eye=pt(j*2.55+turn*.7,-.95)
        er=1.46*(1.+j*turn*.30)
        _ellipse(d,*eye,(er+.37)*scale,1.91*sy*scale,_mix_color(fur,GOLD_DARK,.43),None,0)
        _eye_mark(d,eye,er*scale,1.47*sy*scale,DREAM_IRISES[(index+j)%3],blink,p['look']*.6+turn)
    nose=turn*2.6
    oval(nose+.45,1.1,1.65,1.03,BLACK)
    oval(nose+.05,.75,.52,.25,(164,149,132,255))
    # Short curved lip line, varying with the face's angle.
    _line(d,[pt(nose+.45,2.0),pt(nose+.45,2.85),pt(nose-.5,3.22),pt(nose-2.05,2.6)],GOLD_DARK,.57)
    _line(d,[pt(nose+.45,2.85),pt(nose+1.55,3.05),pt(nose+2.7,2.35)],GOLD_DARK,.52)


def _paint_mantle(d,p):
    dead=p['dead']; life=1.-dead
    shape=_skin_band(p,0.,1.)
    _poly(d,shape,_mix_color(GOLD_DARK,GOLD,1.-.32*dead),None,0)
    # Bands bend with the body; the base is a subdued gold/olive field, not
    # hard, black transverse divisions between artificial segments.
    _poly(d,_skin_band(p,.06,.76,.018,.984),_mix_color(OLIVE,GOLD_LIGHT,.67-.25*dead),None,0)
    _poly(d,_skin_band(p,.13,.43,.042,.958),_mix_color(OLIVE_LIGHT,GOLD_LIGHT,.52),None,0)
    _poly(d,_skin_band(p,.64,.92,.018,.986),_mix_color(GOLD_DARK,OLIVE,.55),None,0)
    _poly(d,_skin_band(p,.81,1.,.016,.984),_mix_color(GOLD_DARK,CREAM,.86-.30*dead),None,0)
    # The neck emerges from the shoulder with a gradual change from
    # mottled mantle to the ochre fur on the dog's cheek.
    for k in range(8):
        u=.79+k*.019
        _poly(d,_skin_band(p,.06,.82,u,min(.998,u+.024),n=8),
              _mix_color(OLIVE_LIGHT,GOLD,.42+k*.07),None,0)
    # Branching, closely spaced contour traces evoke the original neural
    # feedback pictures. All their coordinates are material-space.
    for j in range(5):
        pts=[]
        for k in range(75):
            u=.045+.91*k/74
            v=.14+j*.137+.046*math.sin(27*u+j*.9)+.018*math.sin(59*u-j)
            pts.append(_skin_point(p,u,v))
        col=_mix_color(GOLD_DARK,(ROSE,TEAL,GOLD_LIGHT,OLIVE,CREAM)[j],.75*life)
        _line(d,_local(pts),col,.56 if j%2 else .72)
    for j,u in enumerate((.125,.30,.52,.73,.87)):
        _rosette(d,p,u,.61,2.6 if j in (1,2,3) else 1.9,2.25 if j in (1,2,3) else 1.55,j)
    for j,u in enumerate((.23,.44,.65,.82)):
        _embedded_face(d,p,u,j)
    # Fine scales and tiny secondary pupils; deterministic, no frame RNG.
    for j in range(2):
        for i in range(32):
            u=.07+i*.027+(j*.008)
            v=.73+j*.063+.026*math.sin(21*u+2*j)
            x,y=_local([_skin_point(p,u,v)])[0]
            if i%7==2 and life>.45:
                _ellipse(d,x,y,.72,.54,CREAM,PLUM,.28)
                _ellipse(d,x,y,.32,.28,OLIVE,None,0)
            else:
                _ellipse(d,x,y,.48,.26,_mix_color(OLIVE,GOLD_LIGHT,.24+.42*((i*7+j)%5)/4),None,0)
    # Pale, rippling crawling foot with one stable outside silhouette.
    for k in range(14):
        u=.045+.91*k/13
        a=_skin_point(p,u,.91); b=_skin_point(p,min(1.,u+.016),.99)
        _line(d,_local([a,b]),GOLD_DARK,.44)
    _line(d,_local([_skin_point(p,u/84,0.) for u in range(85)]),OUTLINE,.95)
    _line(d,_local([_skin_point(p,u/84,1.) for u in range(85)]),OUTLINE,.85)


def _path(segments, origin=HOME):
    pts=[segments[0]]
    for i in range(1,len(segments),3):
        pts.extend(_bezier(pts[-1],*segments[i:i+3],steps=14)[1:])
    return _local(pts,origin)


def _paint_ear(d, near):
    # Slightly folded ears rather than triangle stickers. The attachment is
    # behind the skull; a broad root stays buried during tilt.
    col=GOLD_DARK if not near else (151,103,65,255)
    points=[(-2,2),(-6,0),(-8,-5),(-7,-8),(-6,-10),(-2,-9.4),(2,-5),
            (5,-1),(3,3),(-2,2)]
    _poly(d,_path(points),col,OUTLINE,.9)
    _poly(d,_path([(-2,-.2),(-5,-2),(-6,-6),(-5.6,-7),(-3,-7),(.2,-4),(1.5,-2),
                       (2.2,0),(.3,1),(-2,-.2)]),_mix_color(col,ROSE,.63),None,0)
    _line(d,_local([(-5,-5.8),(-3,-4),(0,-1)]),GOLD_LIGHT,.5)


def _paint_head(d):
    # One continuous skull/muzzle silhouette. The jaw is behind this part.
    pts=[(-10,0),(-11,-6),(-7,-11),(0,-11),
         (5,-11),(7,-8),(8,-5),
         (10,-4),(16,-3),(17,0),
         (19,4),(14,6.7),(9,6.3),
         (4,6),(1,8),(-3,8),
         (-8,8),(-11,5),(-10,0)]
    # The crown and muzzle carry an outside contour. The buried neck
    # edge is left open, so the skull blends into the golden mantle.
    _poly(d,_path(pts),GOLD,None,0)
    exterior=_path(pts)
    _line(d,exterior[:14*5+1],OUTLINE,1.05)
    _line(d,exterior[14*5:14*6+1],GOLD_DARK,.65)
    _poly(d,_path([(-9,-3),(-8,-8),(-3,-10),(1,-9.7),(5,-9),(6,-7),(6,-5),
                   (2,-7),(-4,-6),(-9,-3)]),GOLD_LIGHT,None,0)
    _poly(d,_path([(-8,0),(-6,-5),(-2,-6),(2,-4),(4,-1),(4,2),(2,4),
                   (-3,6),(-6,6),(-8,0)]),_mix_color(GOLD,OLIVE,.28),None,0)
    # Pale cheek and broad snout without an internal oval outline.
    _poly(d,_path([(1,2),(4,-.9),(7,-.6),(10,-.4),(13,-.2),(16,-1),(16.7,.7),
                   (17.5,3.8),(13,5.6),(9,5.4),(5,5.4),(3,7),(0,6.3),
                   (-1,5),(0,3),(1,2)]),CREAM,None,0)
    _poly(d,_path([(12,-2.8),(15,-3.1),(17.6,-1.9),(17.6,.1),
                   (17.6,2.1),(15.4,3.1),(13.9,1.9),(12.5,1.1),(11.7,-.9),(12,-2.8)]),BLACK,OUTLINE,.62)
    _ellipse(d,HOME[0]+14.1,HOME[1]-1.5,1.15,.5,(144,126,118,255),None,0)
    _line(d,_local([(14.9,2.2),(14.4,4.1),(10.7,5.4),(7.5,5.45)]),GOLD_DARK,.85)
    for x,y in [(9,2.9),(11.3,3.5),(7.8,3.9)]:
        _ellipse(d,HOME[0]+x,HOME[1]+y,.36,.31,GOLD_DARK,None,0)


def _paint_eyes(d, blink, look):
    x,y=HOME
    # Near eye reads as canine rather than a pair of tiny identical balls.
    # The smaller eye sits around the turn of the skull.
    _eye_mark(d,(x+6.1,y-5.1),1.7,2.05,DREAM_IRISES[1],blink,look)
    _eye_mark(d,(x-.1,y-3.7),3.22,3.35,DREAM_IRISES[0],blink,look)
    _line(d,_local([(-3.8,-8.),(-1.9,-8.9),(.6,-8.8),(2.7,-7.5)]),GOLD_DARK,.9)


def _paint_jaw(d):
    # Art in the physical jaw-hinge frame. Fixed silhouette and tongue, no
    # spanning mouth polygon; the skull simply occludes it as it closes.
    _poly(d,_path([(-2,-.8),(1,-2.2),(6,-1.6),(12,-1.),
                   (15,-1.2),(17,-.4),(16.4,1.3),
                   (14.9,4.1),(9.1,5.0),(5.0,4.2),
                   (1.8,4),(-2,2),(-2,-.8)]),GOLD_DARK,OUTLINE,.85)
    _poly(d,_path([(0,1.7),(4,1.7),(9,1.8),(15,.8),(13.7,3.1),(8.1,4.1),(4,3.4),
                   (2.2,3.4),(1,2.9),(0,1.7)]),CREAM,None,0)


def _paint_tongue(d):
    _poly(d,_path([(2.,.35),(4.4,-.6),(10.1,-.7),(13.9,-.85),
                   (15.1,-.8),(15.2,.15),(13.8,.65),(10.8,1.3),(5.7,1.2),(2.,.35)]),TONGUE,None,0)
    _line(d,_local([(7.,.1),(11.,-.15),(13.,-.3)]),(159,82,98,255),.44)


def _render_puppy_slug_v2(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p=_pose_puppy_slug_v2(anim,frame_idx,nframes)
    img,_=_new_frame()
    anchor=_body_anchor(p)
    # One deforming local skin variant per pose; all rigid head parts are reused.
    WORLD.put(img,('ps2_mantle',tuple(p.items())),lambda d:_paint_mantle(d,p),anchor,'mantle')
    head=_head_anchor(p)
    f=_Frame(head,p['tilt'])
    def at(a): return head[0]+a[0],head[1]+a[1]
    f.put(img,('ps2_ear',False),lambda d:_paint_ear(d,False),at((4.4,-8.1)),'far_ear',21.-p['ear']*.55)
    jaw_angle=29.*p['mouth']
    f.put(img,('ps2_jaw',),_paint_jaw,at(HINGE),'jaw',jaw_angle)
    # The tongue is in the same hinge frame as the jaw. It does not extend.
    f.put(img,('ps2_tongue',),_paint_tongue,at(HINGE),'tongue',jaw_angle)
    f.put(img,('ps2_head',),_paint_head,head,'head')
    blink,look=round(p['eyes'],2),round(p['look'],2)
    f.put(img,('ps2_eyes',blink,look),lambda d:_paint_eyes(d,blink,look),head,'eyes')
    f.put(img,('ps2_ear',True),lambda d:_paint_ear(d,True),at((-7.2,-5.8)),'near_ear',-23.+p['ear'])
    # The existing expressive effects are restrained, attached to the head,
    # and never extend beyond the original work canvas.
    if anim=='gaze' and .02<frame_idx/max(1,nframes-1)<.98:
        intensity=math.sin(math.pi*frame_idx/max(1,nframes-1))
        def gaze(d):
            for i,(x,y) in enumerate(((10.,-11.),(17.,-6.),(18.,-14.))):
                _star(d,(HOME[0]+x,HOME[1]+y),1.3+1.4*intensity,.6,4,
                      (255,239,170,round(160*intensity)),None)
        f.put(img,('ps2_gaze',round(intensity,3)),gaze,head,'gaze')
    if anim=='howl' and p['impact']>.04:
        power=p['impact']
        def howl(d):
            x,y=HOME
            for j in range(3):
                a=3.+j*3.
                _line(d,_bezier((x+a,y-a*.9),(x+a+3.,y-a*.45),(x+a+4.,y+a*.45),(x+a,y+a*.9),12),
                      (203,151,196,round((180-j*32)*power)),.85)
        f.put(img,('ps2_howl',round(power,3)),howl,at((17.,4.)),'howl')
    if anim=='lunge' and p['impact']>.25:
        power=p['impact']
        def slash(d):
            x,y=HOME
            for j in range(2):
                _line(d,_bezier((x,y-3.+j*3.),(x+4.,y-4.+j*4.),(x+6.,y-2.+j*5.),(x+9.,y+j*4.),9),
                      (254,224,158,round(150*power)),.75)
        f.put(img,('ps2_lunge',round(power,3)),slash,at((17.,1.)),'lunge')
    return _downsample(img)


# ---------------------------------------------------------------------------
# Grid-cut pieces

#: Grid-cut pieces (``_grid_piece``).
_GRID = 8
_GRID_PIECES: Dict[tuple, object] = {}


def _grid_piece(key: tuple, paint: Callable, keep: Tuple[float, float, float, float] | None = None):
    """``_piece`` cut on a grid of ``_GRID`` canvas pixels, so a mirrored or
    turned copy reduces to the exact transform of the reduced piece. ``keep``
    = (x0, y0, x1, y1), logical offsets from ``HOME``, keeps only that region
    of what ``paint`` paints (a half or a quarter of a symmetric thing)."""
    if key not in _GRID_PIECES:
        size = (WORK_FRAME_SIZE[0] * 2, WORK_FRAME_SIZE[1] * 2)
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        paint(blending_draw(canvas))
        if keep is not None:
            mask = Image.new("L", size, 0)
            x0, y0, x1, y1 = (_s(HOME[0] + keep[0]), _s(HOME[1] + keep[1]), _s(HOME[0] + keep[2]), _s(HOME[1] + keep[3]))
            ImageDraw.Draw(mask).rectangle((max(0, x0), max(0, y0), min(size[0], x1) - 1, min(size[1], y1) - 1), fill=255)  # raw-draw-ok: an L crop mask (which region of a piece to keep), not content
            canvas = Image.composite(canvas, Image.new("RGBA", size, (0, 0, 0, 0)), mask)
        box = canvas.getchannel("A").getbbox()
        if box is None:
            _GRID_PIECES[key] = None
        else:
            x0, y0 = box[0] - box[0] % _GRID, box[1] - box[1] % _GRID
            x1, y1 = box[2] + (-box[2]) % _GRID, box[3] + (-box[3]) % _GRID
            _GRID_PIECES[key] = (canvas.crop((x0, y0, x1, y1)), (HOME[0] * SUPER - x0, HOME[1] * SUPER - y0))
    return _GRID_PIECES[key]


# ---------------------------------------------------------------------------
# Discovery integration


def _render_target(
    target: str,
    frame_fn: Callable[[str, int, int], Image.Image],
    out_dir: str | Path,
    *,
    label_width: int = 124,
) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame_transform: dict = {}
    outputs = build_sheet(parts=True, track_parents=TRACK_PARENTS, tween_rows=TWEEN_ROWS,
        frame_transform_out=frame_transform,
        target=target,
        rows=TARGET_ROWS[target],
        render_fn=frame_fn,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        label_width=label_width,
        auto_crop=True,
        crop_margin=2,
        body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
    )
    parts = publish_rig_flipbook(target, TARGET_ROWS[target], frame_fn, outputs, frame_transform, out_dir,
                                 track_parents=TRACK_PARENTS, tween_rows=TWEEN_ROWS)
    return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview",
                                  "canonical", "canonical_transparent")
            if outputs.get(k) is not None] + list(parts.values())


def _entry(
    target: str,
    frame_fn: Callable[[str, int, int], Image.Image],
    label_width: int = 124,
) -> Dict[str, object]:
    return {
        "render": lambda out_dir, **opts: _render_target(
            target, frame_fn, out_dir, label_width=label_width
        ),
        "sheet_files": [
            f"{target}_spritesheet.png",
            f"{target}_spritesheet.yaml",
            f"{target}_spritesheet.ron",
        ],
    }


TARGETS = {
    "puppy_slug_variant2": _entry("puppy_slug_variant2", _render_puppy_slug_v2, 142),
}

__all__ = ["TARGETS"]

# ---- Local actor-contract metadata -------------------------------------------------
# Keep per-target actor metadata with the multi-renderer so the contract stays
# tied to the drawn entity instead of a central registry table.
LOCAL_ACTOR_METADATA_BY_TARGET = {
    "puppy_slug_variant2": {
        "actor": {
            "character_id": "npc_puppy_slug_variant2",
            "display_name": "Puppy Slug Variant 2",
        },
        "body": {
            "body_plan": "Crawler",
            "body_kind": "LowProfile",
            "mass_class": "Light",
            "traits": ["ai_era", "enemy", "crawler", "no_hands"],
            "locomotion_hint": "Slither",
        },
        "capabilities": {
            "traversal": {
                "walk": True,
                "jump": None,
                "climb": None,
                "fly": None,
                "swim": None,
                "crawl": True,
                "use_lifts": None,
                "door_access": [],
            },
            "interactions": {
                "talk": None,
                "trade": None,
                "carry": None,
                "open_doors": [],
            },
        },
        "brain": {"default_preset": "wanderer_puppy_slug"},
        "actions": {"default_preset": "zombie_bite"},
        "visual": {"default_pose": "idle"},
        "tags": ["ai_era", "enemy", "crawler", "no_hands"],
        "sockets": {
            "mouth": {
                "source": "explicit.profile.ai_era",
                "point": {"x": 104.0, "y": 74.0},
            },
            "center": {
                "source": "explicit.profile.ai_era",
                "point": {"x": 80.0, "y": 80.0},
            },
        },
        "animation_bindings": {
            "default": {"animation": "idle", "events": []},
            "locomotion.crawl": {"animation": "crawl", "events": []},
            "action.melee.primary": {
                "animation": "lunge",
                "events": [
                    {
                        "t": 0.35,
                        "event": "hitbox_active_start",
                        "source": "explicit.profile.ai_era",
                    },
                    {
                        "t": 0.55,
                        "event": "hitbox_active_end",
                        "source": "explicit.profile.ai_era",
                    },
                ],
            },
        },
    },
}

for _target_name, _actor_metadata in LOCAL_ACTOR_METADATA_BY_TARGET.items():
    if _target_name in TARGETS:
        TARGETS[_target_name].setdefault("actor_metadata", _actor_metadata)
