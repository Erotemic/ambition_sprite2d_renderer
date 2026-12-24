"""Fia: standalone, hand-authored vector head study.

No chargen, rig, raster source, or third-party dependency is required to emit
SVG. Coordinates are drawn in a 380 x 320 art space, with a neck attachment at
(185, 284). Each direction has its own contours. Named layers are deliberately
separate so a later compositor can attach the head and ponytail independently.
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, replace
from html import escape
from pathlib import Path

SIZE = 320
ART_WIDTH = 380
NECK = (185, 284)

@dataclass(frozen=True)
class Palette:
    ink: str = '#33231e'
    skin: str = '#e5a579'
    shade: str = '#bc7959'
    deep: str = '#9e5945'
    light: str = '#f0b78b'
    blush: str = '#cf8664'
    mouth: str = '#874839'
    lip: str = '#c4785d'
    hair: str = '#54301f'
    hair_dark: str = '#2e1b18'
    hair_mid: str = '#6b3f2a'
    hair_light: str = '#855139'
    lock: str = '#54301f'
    lock_shade: str = '#6b3f2a'
    cloth: str = '#a63d35'
    cloth_dark: str = '#702820'
    cloth_light: str = '#c75a47'
    stitch: str = '#e5a084'
    sclera: str = '#fff3dd'
    #: Warm enough to stay brown when the game draws the eye a few pixels wide.
    iris: str = '#97581f'
    pupil: str = '#2b1b17'
    freckle: str = '#a26046'
    void: bool = False
    descent: bool = False

NORMAL = Palette()
TOUCHED = replace(NORMAL, lock='#f5eddf', lock_shade='#c6b9a8')
VOID = replace(NORMAL, ink='#f2f2f2', skin='#080808', shade='#171717',
               deep='#292929', light='#1b1b1b', blush='#101010', mouth='#929292',
               lip='#444444', hair='#090909', hair_dark='#030303',
               hair_mid='#252525', hair_light='#eeeeee', lock='#f7f7f7',
               lock_shade='#bcbcbc', cloth='#e8e8e8', cloth_dark='#464646',
               cloth_light='#ffffff', stitch='#b8b8b8', sclera='#ffffff',
               iris='#ffffff', pupil='#ffffff', freckle='none', void=True)
DESCENT = replace(VOID, descent=True)
LOOKS = {'normal': NORMAL, 'touched': TOUCHED, 'void': VOID, 'descent': DESCENT}

class Drawing:
    """Minimal SVG vocabulary. Explicit cubic paths are the art source."""
    def __init__(self, prefix: str = 'fia') -> None:
        self.prefix = prefix
        self.items: list[str] = []
        self.defs: list[str] = []

    def layer(self, name: str) -> None:
        self.items.append(f'<g data-part="{escape(name)}">')

    def end(self) -> None:
        self.items.append('</g>')

    def path(self, d: str, fill: str = 'none', stroke: str = 'none',
             width: float = 1.5, extra: str = '') -> None:
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" '
                          f'stroke-width="{width}" stroke-linecap="round" '
                          f'stroke-linejoin="round" {extra}/>')

    def ellipse(self, x: float, y: float, rx: float, ry: float, fill: str,
                stroke: str = 'none', width: float = 1) -> None:
        self.items.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def clip(self, name: str, d: str) -> str:
        key = f'{self.prefix}-{name}'
        self.defs.append(f'<clipPath id="{key}"><path d="{d}"/></clipPath>')
        return key

    def begin_clip(self, key: str) -> None:
        self.items.append(f'<g clip-path="url(#{key})">')

    def group(self, transform: str, extra: str = '') -> None:
        self.items.append(f'<g transform="{transform}" {extra}>')

    def fragment(self) -> str:
        return '<defs>' + ''.join(self.defs) + '</defs>\n' + '\n'.join(self.items)


def hair_ink(p: Palette) -> str:
    return '#f2f2f2' if p.void else p.ink


def shape(d: Drawing, path: str, fill: str, ink: str, width: float = 2.3) -> None:
    d.path(path, fill, ink, width)


def strand(d: Drawing, path: str, p: Palette, fill: str | None = None) -> None:
    shape(d, path, fill or p.hair, hair_ink(p), 1.55)


def stitch(d: Drawing, path: str, p: Palette) -> None:
    d.path(path, stroke=p.stitch, width=1.1, extra='stroke-dasharray="3.3 4"')


@dataclass(frozen=True)
class EyeShape:
    left: tuple[float, float]
    right: tuple[float, float]
    upper: str
    lower: str
    lashes: str
    crease: str
    iris_x: float
    iris_width: float
    iris_height: float
    width_scale: float = 1


#: Her eyes, against the shapes below. Large enough to read at the size of the
#: game; much larger, and they stare.
EYE_SIZE = .85
#: Open eyes under a bold lash line with a wing at the outer corner, which is
#: higher than the inner one. The lid rests on the iris: white above an iris is
#: a stare.
EYE_SHAPES = {
    'front': EyeShape(
        (-17.5, -2.5), (15.5, 3),
        'C-13 -9.5 -4 -11.8 4 -10.2 Q12.5 -8',
        'C11 8.6 -9 10.2',
        'C16 -9 7 -14.8 -3 -14.5 C-13 -14 -18 -10.8 -23.5 -8.2 Q-20 -5.2',
        'M-13 -17.5 Q-2 -20.6 9 -16.2', 0, 8.4, 9.6),
    'near': EyeShape(
        (-17.5, -2.5), (15.5, 3),
        'C-13 -9.5 -3 -11.8 5 -10.2 Q12.5 -8',
        'C11 8.6 -9 10.2',
        'C16 -9 7 -14.8 -3 -14.5 C-13 -14 -18 -10.8 -23.5 -8.2 Q-20 -5.2',
        'M-13 -17.5 Q-2 -20.6 9 -16.2', 1.5, 8.4, 9.6, width_scale=.88),
    'far': EyeShape(
        (-9.5, 2.5), (10, -2),
        'C-8.5 -5.8 -4 -11 2 -10.6 Q8.6 -9.6',
        'C8 7 -5 9.4',
        'L13.6 -7.8 C10.6 -13 5 -14.6 -1 -13.6 Q-9.6 -10.6',
        'M-5 -16.5 Q2 -18.8 8 -15.6', .9, 6.0, 9.2),
    'side': EyeShape(
        (-13, -1.2), (9.5, 2.5),
        'C-9 -7.2 -1 -11.4 5 -10.6 Q9.2 -6.6',
        'C7 7.4 -5 8.6',
        'C11.6 -3.4 11 -7 14 -9.6 C8 -14.6 1 -14.6 -5 -12 Q-13 -8.8',
        'M-8 -15.4 Q0 -18.8 7 -16.2', 3.6, 5.0, 9.2),
}


def eye(d: Drawing, p: Palette, name: str, x: float, y: float, kind: str,
        *, mirror: int = 1, nose: int = 1) -> None:
    drawing = EYE_SHAPES[kind]
    left = ' '.join(map(str, drawing.left))
    right = ' '.join(map(str, drawing.right))
    upper = f'M{left} {drawing.upper} {right}'
    lower = f'{drawing.lower} {left}'
    outline = f'{upper} {lower} Z'
    closed = f'M{left} Q0 9 {right}'
    gaze_range = mirror * (drawing.right[0] - drawing.left[0]) / 8
    transform = f'translate({x} {y}) scale({mirror * drawing.width_scale * EYE_SIZE:.4f} {EYE_SIZE})'
    if p.void:
        # A narrower, harder slant: the light is all the expression she has.
        transform += f' translate(0 -1) rotate({-7 if kind == "far" else 7}) scale(1.04 .88)'
    d.group(transform,
            f'data-eye-gaze-x="{gaze_range}" data-eye-nose="{nose}" data-eye-closed="{closed}"')
    if p.void:
        d.path(outline, '#ffffff')
        for width, opacity in ((6.0, .065), (3.5, .15), (1.6, .32)):
            d.path(outline, 'none', '#ffffff', width, extra=f'opacity="{opacity}"')
        d.path(outline, '#ffffff')
        d.end()
        return
    d.path(outline, '#fbf4e8')
    key = d.clip(name, outline)
    d.begin_clip(key)
    ix, rx, ry = drawing.iris_x, drawing.iris_width, drawing.iris_height
    d.ellipse(ix, -1.0, rx, ry, p.iris, p.pupil, 1.3)
    d.ellipse(ix, 4.2, rx * .74, ry * .46, '#d8914a')
    d.ellipse(ix, -1.4, rx * .47, ry * .56, p.pupil)
    # The shadow that the upper lid casts on the eyeball.
    d.path('M-26 -20 L26 -20 L26 -2 Q0 -10.5 -26 -1.5 Z', '#5a2c14', extra='opacity="0.22"')
    d.ellipse(ix - rx * .36 * mirror, -5.0, rx * .33, ry * .27, '#fffaf0')
    d.ellipse(ix + rx * .38 * mirror, 4.2, rx * .15, ry * .12, '#fbe3c0')
    d.end()
    d.path(f'M{right} {lower}', stroke=p.deep, width=1.0)
    d.path(f'{upper} {drawing.lashes} {left} Z', p.ink, p.ink, width=0.9)
    d.path(drawing.crease, stroke=p.shade, width=1.0)
    d.end()


def freckles(d: Drawing, p: Palette, pts: tuple[tuple[float,float], ...]) -> None:
    if not p.void:
        for i, (x, y) in enumerate(pts):
            r = (0.5, 0.75, 0.6, 0.7)[i % 4]
            d.ellipse(x,y,r,r*0.78,p.freckle)


def ear(d: Drawing, p: Palette, outer: str, inner: str, fold: str) -> None:
    shape(d, outer, p.skin, p.ink, 2.05)
    d.path(inner, p.shade)
    d.path(fold, stroke=p.deep, width=1.6)


@dataclass(frozen=True)
class Lock:
    """One lock of the ponytail, in head space. Angles are in degrees.

    ``rise`` is its heading at the tie (90 up, 0 straight back, -90 down) and
    ``fall`` its heading where the last quarter starts; ``flick`` turns that
    last quarter. ``side`` spreads it to her left (+) or right (-). ``cut``
    marks a lock that the full Void cuts with white."""
    rise: float
    fall: float
    length: float
    width: float
    side: float = 0.
    flick: float = 0.
    back: bool = False
    cut: bool = False


#: Her ponytail: one thick mass at the tie, parted only near its ends. The
#: lengths and widths are unequal on purpose; equal locks read as spikes.
MANE = (
    Lock( -6,-112,140,42, 22, 45,back=True),
    Lock( -2,-104,152,44,-18, 50,back=True),
    Lock( 12, -96,176,50, 22, 55),
    Lock( 22, -86,196,54,-18, 60,cut=True),
    Lock( 34, -72,176,50,  4, 55),
    Lock( 48, -56,204,54, 14, 45),
    Lock( 60, -44,188,50,-24, 40,cut=True),
    Lock( 78, -28,176,48, 24, 20),
    Lock( 88, -16,160,46, -8, 10),
    Lock(102,  26,104,32,-30,-20),
    Lock(100, -40, 96,32, 34,  0),
)
#: The long hair that streams behind the mane in Descent.
STREAMERS = (
    Lock(  2, -34,215,40, 12,-62),
    Lock( 20,  -2,240,38,-10,-70),
    Lock(-20, -66,205,36, -6, 80),
)
#: Per view: the tie, the camera's turn about the mane, and its side spread.
#: The turn keeps off the exact front and rear, where the mane would point at
#: the camera and lose its sweep.
MANE_VIEW = {
    'front': ((186,84),20,1.05),
    'front_3q': ((158,88),50,1.),
    'side': ((150,90),88,1.),
    'back_3q': ((204,84),114,1.),
    'back': ((186,84),130,1.),
}


#: The loose locks that frame her face, under the wrap and over the ear's edge.
SIDE_LOCKS = {
    'front_3q': (((174,140),(162,166),(168,190),(186,208),19), ((250,136),(264,160),(264,182),(252,206),13)),
    'front': (((138,142),(122,170),(128,196),(144,216),17), ((232,142),(248,170),(242,196),(226,216),17)),
    'side': (((182,140),(168,166),(174,190),(194,208),19),),
}


def cubic(a, b, c, e, t: float) -> tuple[float,float]:
    s=1-t
    return tuple(s*s*s*a[k]+3*s*s*t*b[k]+3*s*t*t*c[k]+t*t*t*e[k] for k in (0,1))


def tapered(a, b, c, e, width: float, *, start: float = 0., end: float = 1., low: float = -1., high: float = 1., samples: int = 14) -> str:
    """The outline of a lock along a cubic: full near its root third, drawn out
    to a point at its tip. ``low`` and ``high`` (-1 to 1 across the lock) and
    ``start`` and ``end`` along it cut a highlight out of the same shape."""
    left, right = [], []
    for i in range(samples+1):
        u=i/samples; t=start+(end-start)*u; s=1-t
        x,y=cubic(a,b,c,e,t)
        dx=3*s*s*(b[0]-a[0])+6*s*t*(c[0]-b[0])+3*t*t*(e[0]-c[0])
        dy=3*s*s*(b[1]-a[1])+6*s*t*(c[1]-b[1])+3*t*t*(e[1]-c[1])
        n=math.hypot(dx,dy) or 1.
        half=width/2*min(1.,.10+2.6*t)*(1-t**2.2)
        lo,hi=low,high
        if (start,end)!=(0.,1.):
            # A highlight closes to a point at both of its ends.
            mid,open_=(low+high)/2,math.sin(math.pi*u)
            lo,hi=mid+(low-mid)*open_,mid+(high-mid)*open_
        left.append((x-dy/n*half*lo,y+dx/n*half*lo)); right.append((x-dy/n*half*hi,y+dx/n*half*hi))
    pts=left+right[::-1]
    return 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)+' Z'


def smooth(points, closed: bool = True, steps: int = 8) -> list[tuple[float,float]]:
    """Points along a Catmull-Rom curve; it has a corner at a marked point."""
    n=len(points); out=[]
    for i in range(n if closed else n-1):
        p0,p1,p2,p3=(points[(i+k)%n if closed else max(0,min(n-1,i+k))] for k in (-1,0,1,2))
        if len(p1)>2: p0=p1
        if len(p2)>2: p3=p2
        for j in range(steps):
            t=j/steps; t2,t3=t*t,t*t*t
            out.append(tuple(.5*(2*p1[k]+(p2[k]-p0[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t2
                                 +(3*p1[k]-p0[k]-3*p2[k]+p3[k])*t3) for k in (0,1)))
    if not closed: out.append(points[-1][:2])
    return out


def polyline(points, closed: bool = True) -> str:
    return 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in points)+(' Z' if closed else '')


def even(points, n: int = 24) -> list[tuple[float,float]]:
    """``n`` + 1 points at equal distances along a polyline."""
    run=[0.]
    for a,b in zip(points,points[1:]): run.append(run[-1]+math.dist(a,b))
    out=[]; i=0
    for k in range(n+1):
        goal=run[-1]*k/n
        while i<len(run)-2 and run[i+1]<goal: i+=1
        t=(goal-run[i])/((run[i+1]-run[i]) or 1.)
        a,b=points[i],points[i+1]
        out.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    return out


class Clump:
    """One lock of hair between two edges that run from its root to its tip.
    ``at(t, f)`` is a point ``t`` of the way along and ``f`` of the way from the
    upper edge to the lower, so light, shade and strands all follow the way the
    hair runs."""
    def __init__(self, upper, lower, *, back: bool = False, cut: bool = False) -> None:
        self.back,self.cut=back,cut
        self.upper,self.lower=even(upper),even(lower)
        tip=(*self.upper[-1],'c')
        self.outline=polyline(smooth([*self.upper[:-1:3],tip,*self.lower[:-1:3][::-1]],steps=4))

    @classmethod
    def drawn(cls, points) -> 'Clump':
        """A lock from a drawn outline: along its upper edge to the tip (marked
        "t"), and back along the lower edge; "c" marks any other corner."""
        tip=next(i for i,q in enumerate(points) if q[-1]=='t')
        lock=cls(smooth(points[:tip+1],closed=False),smooth(points[tip:],closed=False)[::-1])
        lock.outline=polyline(smooth(points))
        return lock

    def at(self, t: float, f: float) -> tuple[float,float]:
        i=min(23,int(t*24)); u=t*24-i
        a,b=(tuple(e[i][k]+(e[i+1][k]-e[i][k])*u for k in (0,1)) for e in (self.upper,self.lower))
        return a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f

    def band(self, t0: float, t1: float, f: float, width: float, n: int = 14) -> str:
        """A streak along the hair, drawn out to a point at both ends."""
        ts=[t0+(t1-t0)*i/n for i in range(n+1)]
        half=[width/2*math.sin(math.pi*i/n)**.7 if 0<i<n else 0. for i in range(n+1)]
        return polyline([self.at(t,f-h) for t,h in zip(ts,half)]+[self.at(t,f+h) for t,h in zip(ts,half)][::-1])

    def under(self, f: float, n: int = 16) -> str:
        """The underside: from ``f`` across to the lower edge, thinning to the tip."""
        ts=[i/n for i in range(n+1)]
        return polyline([self.at(t,f+(1-f)*.25*(1-math.sin(math.pi*min(1.,t*1.2+.1)))) for t in ts]+[self.at(t,1.) for t in ts][::-1])


def draw_clump(d: Drawing, p: Palette, clump: Clump) -> None:
    back=clump.back
    shape(d,clump.outline,p.hair_dark if back else p.hair,'#777777' if p.void else p.hair_dark,2.1)
    if p.descent:
        # The light has taken the hair; the black is left between its strands.
        if not back:
            d.path(clump.outline,p.hair_light,p.hair,2.1)
            d.path(clump.under(.60),p.hair)
            d.path(clump.band(.12,.88,.30,.10),p.hair)
        else:
            d.path(clump.band(.10,.94,.30,.34),p.hair_light)
        return
    if p.void:
        # Black hair with two white cuts in it, and faint lines along the rest.
        if not back:
            cut=clump.cut
            d.path(clump.band(.14 if cut else .30,.90,.24,.30 if cut else .05),p.hair_light if cut else '#8c8c8c')
        return
    if back:
        d.path(clump.band(.25,.85,.35,.22),p.hair)
        return
    d.path(clump.under(.71),p.hair_dark)
    # A broad soft plane of light, and a brighter streak in it.
    d.path(clump.band(.10,.92,.27,.36),p.hair_mid)
    d.path(clump.band(.24,.62,.20,.13),p.hair_light)
    for f,t0,t1 in ((.46,.05,.80),(.13,.45,.93)):
        d.path(polyline([clump.at(t0+(t1-t0)*i/12,f) for i in range(13)],False),stroke=p.hair_dark,width=1.1)


def spine(lock: Lock, view: str, scale: float = 1., n: int = 24) -> tuple[list[tuple[float,float]],float]:
    """The middle of a lock as this view sees it, and how near it is."""
    (x,y),yaw,spread=MANE_VIEW[view]
    sa,ca=math.sin(math.radians(yaw)),math.cos(math.radians(yaw))
    az=math.radians(lock.side*spread); step=lock.length*scale/n
    pts=[(x,y)]; back=side=up=near=0.
    for i in range(n):
        t=(i+.5)/n; k=min(1.,t/.75)
        heading=lock.rise+(lock.fall-lock.rise)*.5*(k+k*k*(3-2*k))+lock.flick*max(0.,t-.75)*4
        el=math.radians(heading)
        back+=math.cos(el)*math.cos(az)*step
        side+=(math.cos(el)+.35)*math.sin(az)*step
        up+=math.sin(el)*step
        pts.append((x-back*sa+side*ca,y-up)); near-=(back*ca+side*sa)/n
    return pts,near


def grown(lock: Lock, view: str, scale: float = 1.) -> tuple[float,Clump] | None:
    """The lock with its width, or None where it points at the camera."""
    pts,near=spine(lock,view,scale); n=len(pts)-1
    xs,ys=zip(*pts)
    if max(max(xs)-min(xs),max(ys)-min(ys))<.42*lock.length*scale:
        return None
    edges=([],[])
    for i,(x,y) in enumerate(pts):
        t=i/n; (x0,y0),(x1,y1)=pts[max(0,i-1)],pts[min(n,i+1)]
        dx,dy=x1-x0,y1-y0; m=math.hypot(dx,dy) or 1.
        r=max(0.,(t-.42)/.58)
        # Gathered at the tie, full near its middle, drawn out to a point.
        full=.42+.58*math.sin(math.pi/2*t/.42) if t<.42 else max(0.,1-r)**.82*(1+.35*r*(1-r))
        half=lock.width*scale*.5*full
        for edge,sign in zip(edges,(1.1,-.9)):
            edge.append((x+dy/m*half*sign,y-dx/m*half*sign))
    upper,lower=edges if edges[0][8][1]<=edges[1][8][1] else edges[::-1]
    return near,Clump(upper,lower,back=lock.back,cut=lock.cut)


def mane(d: Drawing, p: Palette, view: str) -> None:
    """The one tied mass of hair, on the ponytail bone in every form."""
    def seen(locks, scale=1.):
        found=[g for g in (grown(lock,view,scale) for lock in locks) if g]
        return [clump for _,clump in sorted(found,key=lambda g: (not g[1].back,g[0]))]
    clumps=seen(STREAMERS)+seen(MANE,1.18) if p.descent else seen(MANE)
    d.layer('ponytail')
    for clump in clumps:
        # Ink runs around the whole mass; inside it, a soft line parts the locks.
        d.path(clump.outline,p.hair,hair_ink(p),5.4)
    for clump in clumps:
        draw_clump(d,p,clump)
    d.end()


#: Her fringe, per view, back to front: locks rooted under the front of the wrap
#: and swept across her brow. Each is a curve from root to tip and a width. They
#: end above the eyes.
FRINGE = {
    'front': (((204,102),(178,107),(147,128),(131,160),31), ((230,113),(239,121),(243,136),(238,156),18),
              ((219,107),(216,121),(208,137),(191,150),21)),
    'front_3q': (((222,100),(198,106),(167,126),(149,155),31), ((254,118),(259,127),(261,140),(257,154),11),
                 ((243,108),(239,121),(227,137),(206,149),21)),
    'side': (((222,100),(199,105),(169,124),(152,153),31), ((245,110),(242,121),(231,136),(210,147),20)),
}
#: The one lock of the fringe that the void turns white, over the others.
FORELOCK = {
    'front': ((210,103),(198,116),(174,133),(151,155),27),
    'front_3q': ((233,103),(220,116),(196,133),(170,154),27),
    'side': ((236,103),(223,115),(200,131),(174,152),27),
}


def swept(a, b, c, e, width: float) -> Clump:
    """A lock along a cubic curve, full near its middle."""
    upper, lower = [], []
    for i in range(25):
        t=i/24; s=1-t
        x,y=cubic(a,b,c,e,t)
        dx=3*s*s*(b[0]-a[0])+6*s*t*(c[0]-b[0])+3*t*t*(e[0]-c[0])
        dy=3*s*s*(b[1]-a[1])+6*s*t*(c[1]-b[1])+3*t*t*(e[1]-c[1])
        m=math.hypot(dx,dy) or 1.
        half=width/2*min(1.,.55+1.2*t)*(1-t**2.4)
        upper.append((x+dy/m*half,y-dx/m*half)); lower.append((x-dy/m*half,y+dx/m*half))
    if upper[12][1]>lower[12][1]: upper,lower=lower,upper
    return Clump(upper,lower)


def fringe(d: Drawing, p: Palette, view: str) -> None:
    for lock in FRINGE[view]:
        draw_clump(d,p,swept(*lock))


def forelock(d: Drawing, p: Palette, view: str) -> None:
    lock=swept(*FORELOCK[view])
    d.layer('signature-lock')
    if p.lock==p.hair:
        draw_clump(d,p,lock)
    else:
        shape(d,lock.outline,p.lock,p.hair if p.void else hair_ink(p),2.0)
        d.path(lock.under(.64),p.lock_shade)
        for f,t0,t1 in ((.30,.10,.80),(.52,.25,.93)):
            d.path(polyline([lock.at(t0+(t1-t0)*i/12,f) for i in range(13)],False),stroke=p.lock_shade,width=1.2)
    d.end()


def side_locks(d: Drawing, p: Palette, view: str) -> None:
    for *spine,width in SIDE_LOCKS[view]:
        strand(d,tapered(*spine,width),p,p.hair)
        if not p.void:
            d.path(tapered(*spine,width,start=.12,end=.85,low=-.2,high=.6),p.hair_mid)


def tie_3q(d: Drawing, p: Palette) -> None:
    d.layer('headband-tails')
    shape(d, 'M128 151 C119 158 107 186 95 211 L118 222 C128 199 136 177 136 159 Z', p.cloth_dark, hair_ink(p), 2)
    shape(d, 'M129 152 C124 167 120 190 117 219 L137 228 C145 202 140 173 138 158 Z', p.cloth, hair_ink(p), 2.1)
    d.path('M131 168 Q133 195 128 215', stroke=p.cloth_light, width=1.5)
    d.path('M119 168 Q113 192 106 209', stroke=p.cloth_light, width=1.3)
    shape(d, 'M122 145 Q133 142 140 151 L137 162 Q127 165 120 157 Z',p.cloth,hair_ink(p),1.7)
    d.path('M127 148 Q130 153 128 159 M134 149 L135 157',stroke=p.cloth_dark,width=1.2)
    d.end()


def face_3q(d: Drawing, p: Palette) -> None:
    d.layer('neck')
    shape(d, 'M151 204 C164 207 194 223 212 234 C208 255 212 273 220 284 L150 284 C164 267 163 240 151 204 Z',p.skin,p.ink,2.5)
    d.path('M153 207 Q174 225 211 235 Q209 246 211 252 C191 248 174 238 160 226 Z',p.deep)
    d.path('M179 252 Q181 267 174 281',stroke=p.shade,width=1.5)
    d.end()
    d.layer('face')
    face = ('M134 149 C138 117 163 100 199 100 C229 100 250 117 255 144 '
            'C256 151 254.5 155 253.6 160 Q253 165 255.6 171 '
            'C258.4 179 257.6 189 253.4 198 C250 207 245.5 218 240 228 '
            'Q235.5 237.5 226 238 Q219 238 210 235 '
            'C191 229 172 220 158 210 Q146 203 140 187 C132 176 130 164 134 149 Z')
    shape(d,face,p.skin,p.ink,2.8)
    clip = d.clip('face',face); d.begin_clip(clip)
    # One connected shadow follows the temple, ear and underside of the jaw.
    d.path('M134 128 C152 129 164 146 159 170 C155 188 164 206 180 218 C197 229 217 236 239 237 '
           'L242 246 L148 244 L125 199 Z',p.shade)
    d.path('M175 195 C184 190 200 186 218 191 Q202 198 184 201 Z',p.light, extra='opacity="0.38"')
    # The far cheek remains in the silhouette, rather than the nose or lips.
    d.path('M255 158 C252 171 250 179 252 187 Q255 198 249 213 C246 225 240 232 234 237 Q248 232 254 216 L263 176 Z',p.shade,extra='opacity="0.32"')
    d.end()
    ear(d,p,'M154 176 C144 164 130 171 131 186 C132 199 141 210 152 203 Q158 199 157 191 Z',
        'M149 179 C141 173 135 179 137 187 Q139 196 146 198 Q143 192 149 188 Z',
        'M139 181 Q146 178 150 186 Q145 188 145 192')
    d.end()
    d.layer('eyes')
    d.begin_clip(clip)
    eye(d,p,'eye-near',200,173.5,'near')
    eye(d,p,'eye-far',238.6,173.5,'far',nose=-1)
    d.layer("brows")
    # Tapered brow silhouettes, with the far brow foreshortened by the turn.
    brow = p.hair_dark if not p.void else p.deep
    d.path('M177 154.5 C184 146.8 194 144.8 204 147.4 Q212.5 150 218 155.6 L215.6 160 '
           'C206 153.8 193 151 177 154.5 Z',brow)
    d.path('M229.6 155.6 C234 148.2 243 143.6 252.6 146.6 L253.6 150 Q242 149.4 232 159.6 Z',brow)
    d.end(); d.end(); d.end()
    d.layer('nose-mouth')
    d.begin_clip(clip)
    # The nose is on the line from the gap of the brows to the middle of the
    # mouth and the chin, and its tip is a little past that line. The bridge
    # stands in front of the inner corner of the far eye.
    line = p.deep if not p.void else '#555555'
    d.path('M229.6 158 Q227.6 166 229.4 173 Q231.6 181 235.6 186 L228 190 Q222 176 225 160 Z',p.skin)
    d.path('M229.2 168 Q229.2 172 230.4 175.4 Q232.2 180.6 234.8 184.4 Q231 180.4 229.6 175.6 Q228.6 172 229.2 168 Z',
           line,line,width=.7)
    d.path('M223.6 191 Q229.4 193.8 235.8 190.4 Q234.4 195.6 229.4 195.8 Q224.8 195.2 223.6 191 Z',
           p.shade,extra='opacity="0.85"')
    d.path('M234.8 184.4 Q237.4 187 236.4 189.4 Q234.6 191.8 230.6 191.2',stroke=line,width=1.7)
    d.layer('mouth')
    # At rest the mouth wraps across the facial midline; the short far
    # half turns away and ends well inside the cheek silhouette.
    d.path('M212.5 211 Q220 211.5 225.5 210 Q229.5 209 231.5 210 Q235 209.3 240.5 209.5 '
           'Q236.5 214.5 228.5 215 Q220.5 215 212.5 211 Z',p.lip,extra='opacity="0.72"')
    d.path('M212.5 211 Q220 213.2 226.5 212.8 Q234 212.8 240.5 209.5',stroke=p.mouth,width=1.4)
    d.path('M221.5 214.7 Q229.5 215.9 236.5 213.4 Q233 217.2 226.5 217 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((180,187),(186,190),(192,185),(196,192),(203,187),(206,191),
                  (211,185),(216,189),(221,184),(225,187),(231,184),(249,184)))
    d.end(); d.end()


def cap_3q(d: Drawing, p: Palette) -> None:
    ink = hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M129 188 C111 174 107 148 113 124 C121 92 149 73 186 74 C226 73 257 99 264 131 Q270 153 259 176 Q261 146 250 126 C236 122 216 124 202 128 C184 132 168 142 160 156 Q153 172 158 193 Q147 190 144 179 C135 171 130 176 129 188 Z',p.hair,ink,2.8)
    d.path('M115 137 C118 105 141 85 172 80 Q141 94 136 129 L127 163 Q117 154 115 137 Z',p.hair_dark)
    d.path('M142 105 C158 83 193 77 221 90 C186 83 159 96 142 105 Z',p.hair_light)
    side_locks(d,p,'front_3q')
    fringe(d,p,'front_3q')
    d.end()
    forelock(d,p,'front_3q')
    d.layer('headband')
    # Forehead end is high, rear end descends behind the ear.
    shape(d,'M120 151 C132 118 157 96 189 88 C218 81 247 92 258 112 L261 125 C241 106 220 103 196 108 C168 114 145 131 132 161 Q124 159 120 151 Z',p.cloth,ink,2.45)
    d.path('M123 152 C137 124 161 106 190 99 C220 91 244 104 259 118 L261 125 C241 106 220 103 196 108 C168 114 145 131 132 161 Z',p.cloth_dark)
    d.path('M129 144 C149 111 180 94 210 94 Q237 96 251 110',stroke=p.cloth_light,width=2.3)
    stitch(d,'M128 148 C147 116 179 98 208 98 Q238 98 254 115',p)
    stitch(d,'M132 155 C151 125 178 110 201 105 Q236 101 257 120',p)
    d.end()


def draw_three_quarter(d: Drawing, p: Palette) -> None:
    mane(d,p,'front_3q'); tie_3q(d,p); face_3q(d,p); cap_3q(d,p)


def svg_document(fragment: str, width: int = ART_WIDTH, height: int = SIZE, scale: int = 1) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width*scale}" '
            f'height="{height*scale}" viewBox="0 0 {width} {height}">\n{fragment}\n</svg>\n')


def tie_front(d: Drawing, p: Palette) -> None:
    d.layer('headband-tails')
    ink=hair_ink(p)
    shape(d,'M137 151 Q134 180 119 210 L139 218 Q149 188 147 158 Z',p.cloth_dark,ink,2)
    shape(d,'M143 153 Q137 187 138 224 L156 226 Q157 192 152 160 Z',p.cloth,ink,2)
    d.path('M146 170 Q146 198 146 217',stroke=p.cloth_light,width=1.6)
    d.end()


def face_front(d: Drawing, p: Palette) -> None:
    d.layer('neck')
    shape(d,'M158 213 Q185 226 212 213 C207 242 207 264 220 284 L150 284 C169 264 166 239 158 213 Z',p.skin,p.ink,2.5)
    d.path('M159 216 Q185 228 211 216 L207 249 Q184 254 165 241 Z',p.shade)
    d.path('M173 254 Q177 269 171 279 M201 254 Q198 269 203 279',stroke=p.shade,width=1.3)
    d.end()
    d.layer('face')
    ear(d,p,'M137 173 C124 166 118 176 123 190 Q128 205 140 202 Z',
        'M132 178 Q123 176 128 187 Q133 198 137 194 Z','M128 182 Q135 180 135 190')
    ear(d,p,'M233 173 C246 166 252 176 247 190 Q242 205 230 202 Z',
        'M238 178 Q247 176 242 187 Q237 198 233 194 Z','M242 182 Q235 180 235 190')
    face=('M134 146 C134 113 156 96 185 96 C216 96 239 116 239 146 '
          'C241 163 241 180 236 195 C231.5 209 221 219 207 230 '
          'Q197 239 191 240.4 Q185 241.4 179 240.4 Q173 239 163 230 '
          'C149 219 138.5 209 134 195 '
          'C129 180 131 162 134 146 Z')
    shape(d,face,p.skin,p.ink,2.8)
    d.begin_clip(d.clip('face',face))
    d.path('M129 129 Q148 141 145 172 C141 193 150 212 166 225 Q179 235 195 240 L185 250 L128 239 Z',p.shade)
    d.path('M239 149 Q227 171 233 190 Q225 216 208 232 Q220 217 222 202 Q229 174 225 155 Z',p.shade,extra='opacity="0.55"')
    # The brow and the bridge of the nose turn from the light on one side.
    d.path('M176 160 Q181 166 180.4 176 Q179.6 185 178.6 191 Q183 193 185 190 Q186.6 178 186 168 Q185 160 181 156 Z',p.shade,extra='opacity="0.34"')
    # The hair throws a soft shadow on her forehead.
    d.path('M128 128 L244 128 Q240 146 226 144 Q206 140 190 149 Q166 150 150 163 Q140 160 130 170 Z',p.shade,extra='opacity="0.42"')
    d.path('M149 193 Q165 185 176 192 Q168 200 153 200 Z',p.light,extra='opacity="0.35"')
    d.path('M194 191 Q206 186 221 194 Q216 201 201 199 Z',p.light,extra='opacity="0.35"')
    d.end(); d.end()
    d.layer('eyes')
    eye(d,p,'eye-left',160,174,'front')
    eye(d,p,'eye-right',209,174,'front',mirror=-1)
    d.layer('brows')
    b=p.hair_dark if not p.void else p.deep
    d.path('M137.5 155.5 C145 147.4 155 145.2 165 148 Q173.4 150.8 178.6 156.4 L175.8 161 '
           'C166 154.6 153 151.6 137.5 155.5 Z',b)
    d.path('M231.5 153 C224 144.4 214 142 204 145 Q195.6 148 190.4 154.4 L193.2 159 '
           'C203 152 216 148.8 231.5 153 Z',b)
    d.end(); d.end()
    d.layer('nose-mouth')
    # A small nose: the shadow below its tip, and one short line for its side.
    d.path('M179.5 191.6 Q185.5 194.2 191.5 191.2 Q189.6 196.6 185 196.6 Q181 196.4 179.5 191.6 Z',
           p.shade,extra='opacity="0.80"')
    d.path('M190.2 184.6 Q193.2 188.6 191 191.6 Q189.2 193.2 186.6 192.4',
           stroke=p.deep if not p.void else '#555555',width=1.7)
    d.layer('mouth')
    d.path('M169.5 213 Q179 212.5 182 211.4 Q185 211 187 212 Q191 210.8 202.5 209.6 '
           'Q195 215.8 186 217 Q177 216.6 169.5 213 Z',p.lip,extra='opacity="0.72"')
    d.path('M169.5 213 Q179 214.2 184.5 214.1 Q193 214.4 202.5 209.6',stroke=p.mouth,width=1.4)
    d.path('M180 216 Q186 217.3 193 215.6 Q190 219.2 183 218.1 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((151,188),(156,187),(162,192),(167,188),(172,185),(175,190),(179,187),
                  (184,185),(198,189),(205,187),(209,192),(214,187),(219,190)))
    d.end()


def cap_front(d: Drawing, p: Palette) -> None:
    ink=hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M127 189 C111 164 111 136 122 111 C133 87 159 75 185 75 C215 75 243 90 254 117 C265 143 255 168 241 190 Q246 166 238 138 C224 128 200 126 184 128 C164 130 148 142 141 158 Q135 168 137 186 Q130 193 127 189 Z',p.hair,ink,2.8)
    d.path('M125 118 Q139 90 163 83 C143 100 133 121 135 154 L128 180 Q116 149 125 118 Z',p.hair_dark)
    strand(d,'M211 88 C244 94 253 113 253 140 Q245 160 241 190 C239 167 228 158 231 140 C229 118 220 102 211 88 Z',p,p.hair_dark)
    d.path('M166 96 Q195 83 213 93 Q185 90 166 103 Z',p.hair_light)
    side_locks(d,p,'front')
    fringe(d,p,'front')
    d.end()
    forelock(d,p,'front')
    d.layer('headband')
    shape(d,'M119 139 C131 113 155 98 184 95 C214 93 241 108 253 131 L255 144 C239 126 214 113 184 114 C156 114 134 130 124 150 Z',p.cloth,ink,2.4)
    d.path('M122 141 Q151 105 184 105 Q226 104 254 137 L255 144 C239 126 214 113 184 114 C156 114 134 130 124 150 Z',p.cloth_dark)
    d.path('M125 138 Q151 103 184 101 Q225 100 247 128',stroke=p.cloth_light,width=2.1)
    stitch(d,'M124 142 Q151 109 184 107 Q226 106 250 134',p)
    stitch(d,'M127 147 Q152 116 184 111 Q225 110 251 140',p)
    d.end()


def draw_front(d: Drawing,p: Palette) -> None:
    mane(d,p,'front'); tie_front(d,p); face_front(d,p); cap_front(d,p)


def face_side(d: Drawing,p: Palette) -> None:
    d.layer('neck')
    shape(d,'M151 205 Q180 216 208 232 C205 254 210 271 220 284 L150 284 C162 262 165 243 151 205 Z',p.skin,p.ink,2.5)
    d.path('M153 207 Q179 218 208 231 L208 249 Q184 244 160 230 Z',p.deep)
    d.path('M176 250 Q179 269 173 281',stroke=p.shade,width=1.4)
    d.end()
    d.layer('face')
    # A genuine profile, not the three-quarter face with one eye removed.
    # The brow projects slightly, the nose turns up from a root behind it, and
    # the lips stay small between the nose and a firm chin.
    face=('M132 140 C135 113 167 94 195 99 C228 99 248 118 251 140 '
          'C252 148 252.6 154 251 160 Q249.4 165.5 250.6 170 '
          'C251.8 176 254.6 181 259.4 184.4 Q263 187.2 261 190.6 '
          'Q258.6 193.6 253.6 195.2 C252.4 199 253 202.4 254.6 205.6 '
          'Q255.8 208.4 253.4 210.6 Q254.4 214 252.2 216.6 '
          'C250.2 220 251.4 223 251.6 226 C251.8 232.8 248.4 237.4 242 238.6 '
          'C230 240 214 236.4 200 230.6 C179 223 160 214 150 204 '
          'Q137 188 133 168 Q130 153 132 140 Z')
    shape(d,face,p.skin,p.ink,2.8)
    clip=d.clip('face',face); d.begin_clip(clip)
    # The temple and jaw form a single soft-edged cel plane; leave the
    # cheekbone and the forward surface of the chin in the light.
    d.path('M132 133 Q156 140 170 164 C176 181 168 194 178 208 C190 220 215 234 242 239 L242 251 L130 240 Z',p.shade)
    d.path('M181 190 C193 183 207 181 219 185 Q230 189 236 192 C220 192 208 200 196 201 Q188 199 181 190 Z',p.light,extra='opacity="0.35"')
    d.end()
    ear(d,p,'M163 173 C154 164 142 171 143 186 C144 198 152 205 159 202 Q169 198 169 187 Z',
        'M158 177 C150 173 147 179 149 186 Q151 195 158 197 Q155 191 161 185 Z',
        'M151 181 Q158 178 162 185 Q156 188 157 192')
    d.end()
    d.layer('eyes')
    d.begin_clip(clip)
    eye(d,p,'eye',230,173,'side')
    d.layer('brows')
    d.path('M212 153.6 C220.6 145.4 232 144.6 241 148.4 Q246.4 151 248.8 155.4 L245.6 159.4 '
           'C236 153 226 150.6 212 153.6 Z',p.hair_dark if not p.void else p.deep)
    d.end(); d.end(); d.end()
    d.layer('nose-mouth')
    d.begin_clip(clip)
    d.path('M249 188.6 Q247.6 192.2 251 193.6',
           stroke=p.deep if not p.void else '#555555',width=1.5)
    d.layer('mouth')
    d.path('M236 212.4 Q242 211.6 247 210.7 Q251 209.8 254.6 210.4 L254.6 211.6 '
           'Q252 214.8 246 215.2 Q240 215 236 212.4 Z',p.lip,extra='opacity="0.7"')
    d.path('M236 212.4 Q245 214 254.8 211',stroke=p.mouth,width=1.4)
    d.path('M241 215.3 Q248 216.5 253.5 214.7 Q249.7 218.1 245 217.2 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((208,187),(213,190),(219,188),(224,191),(229,186),(236,189),(242,187)))
    d.end(); d.end()


def cap_side(d: Drawing,p: Palette) -> None:
    ink=hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M133 201 C116 184 111 155 118 128 C124 97 153 75 188 75 C222 73 249 93 257 120 Q265 146 249 173 Q252 147 247 126 C234 121 214 123 202 127 C186 131 174 142 168 156 Q164 170 166 190 Q155 189 152 178 C143 169 136 176 137 193 Z',p.hair,ink,2.8)
    d.path('M120 131 Q136 86 175 79 Q139 99 141 130 L135 183 Q115 160 120 131 Z',p.hair_dark)
    side_locks(d,p,'side')
    fringe(d,p,'side')
    d.end()
    forelock(d,p,'side')
    d.layer('headband')
    shape(d,'M124 151 C136 117 163 96 193 88 C222 81 243 92 253 111 L256 124 C237 107 218 104 198 108 Q153 118 135 161 Z',p.cloth,ink,2.45)
    d.path('M126 154 Q153 110 194 100 Q232 92 254 118 L256 124 C237 107 218 104 198 108 Q153 118 135 161 Z',p.cloth_dark)
    d.path('M132 144 Q155 108 193 94 Q226 91 247 109',stroke=p.cloth_light,width=2.2)
    stitch(d,'M130 149 Q156 111 193 98 Q226 94 250 114',p)
    stitch(d,'M135 155 Q158 119 198 105 Q231 99 254 120',p)
    d.end()


def draw_side(d: Drawing,p: Palette) -> None:
    mane(d,p,'side'); tie_3q(d,p); face_side(d,p); cap_side(d,p)


def rear_neck(d: Drawing,p: Palette,three_quarter: bool) -> None:
    d.layer('neck')
    if three_quarter:
        shape(d,'M157 209 Q187 225 216 210 Q210 245 214 263 L220 284 L150 284 Q169 263 157 209 Z',p.skin,p.ink,2.5)
        d.path('M157 215 Q185 230 216 215 Q209 239 214 252 Q187 249 165 239 Z',p.shade)
    else:
        shape(d,'M158 209 Q185 224 212 209 Q205 257 220 284 L150 284 Q175 257 158 209 Z',p.skin,p.ink,2.5)
        d.path('M160 212 Q185 224 211 212 L207 242 Q185 253 165 242 Z',p.shade)
    d.end()


def rear_tie(d: Drawing,p: Palette,three_quarter: bool) -> None:
    d.layer('headband-tails')
    ink=hair_ink(p)
    if three_quarter:
        # The knot moves with the anatomical rear, not the center of the image.
        d.group('translate(-27 -3)')
    shape(d,'M181 160 Q168 184 147 208 L157 213 L163 224 Q184 199 190 170 Z',p.cloth_dark,ink,2)
    shape(d,'M188 160 Q200 186 222 205 L213 212 L209 225 Q187 202 180 170 Z',p.cloth,ink,2)
    d.path('M181 174 Q172 194 159 208 M192 175 Q200 194 210 206',stroke=p.cloth_light,width=1.5)
    shape(d,'M175 155 Q185 149 195 156 L195 168 Q184 175 175 165 Z',p.cloth,ink,2)
    d.path('M181 155 Q185 161 181 168 M190 155 Q187 161 191 168',stroke=p.cloth_dark,width=1.6)
    if three_quarter: d.end()
    d.end()


def draw_back(d: Drawing,p: Palette, *, three_quarter: bool=False) -> None:
    ink=hair_ink(p)
    rear_neck(d,p,three_quarter)
    d.layer('face')
    if three_quarter:
        shape(d,'M128 137 Q134 99 184 97 C230 97 251 119 247 165 Q250 193 230 217 Q210 239 182 238 Q156 232 141 211 Q122 184 128 137 Z',p.skin,p.ink,2.6)
        ear(d,p,'M230 173 C243 165 252 175 247 190 Q242 204 233 202 L226 190 Z','M238 178 Q248 178 242 189 L236 195 Q239 186 233 185 Z','M241 182 Q235 182 235 190')
    else:
        shape(d,'M132 141 Q134 101 185 96 Q236 101 238 141 Q246 194 225 218 Q207 238 185 240 Q163 238 145 218 Q124 194 132 141 Z',p.skin,p.ink,2.6)
        ear(d,p,'M138 175 Q123 167 123 184 Q125 202 140 203 Z','M131 177 Q126 181 132 194 L137 195 Z','M129 181 Q136 181 135 191')
        ear(d,p,'M232 175 Q247 167 247 184 Q245 202 230 203 Z','M239 177 Q244 181 238 194 L233 195 Z','M241 181 Q234 181 235 191')
    d.end()
    d.layer('hair-crown')
    if three_quarter:
        shape(d,'M126 183 C111 153 119 112 140 92 C162 69 201 69 225 88 C251 109 260 145 245 174 Q237 167 230 176 Q226 194 213 203 L213 192 Q195 215 180 218 L184 205 Q163 218 147 216 Q149 202 137 195 Z',p.hair,ink,2.7)
        strand(d,'M162 83 C132 103 122 134 137 165 Q153 187 147 216 Q171 201 169 174 Q144 130 162 83 Z',p,p.hair_dark)
        strand(d,'M186 78 C155 109 156 139 172 163 Q192 184 180 218 C205 207 214 180 195 153 Q174 123 186 78 Z',p,p.hair_mid)
        strand(d,'M207 84 C202 119 207 150 229 168 Q229 187 213 203 Q235 194 241 174 Q258 130 207 84 Z',p)
    else:
        shape(d,'M129 183 C107 148 117 108 142 89 Q185 60 228 89 C253 108 263 148 241 183 Q232 183 229 198 L212 214 L214 204 Q201 219 185 220 Q170 221 156 204 L158 214 L141 198 Q136 183 129 183 Z',p.hair,ink,2.7)
        strand(d,'M164 84 Q125 115 138 157 Q153 191 158 214 Q175 192 160 158 Q146 115 164 84 Z',p,p.hair_dark)
        strand(d,'M186 76 Q164 113 179 153 Q194 187 185 220 Q207 198 201 158 Q184 119 186 76 Z',p,p.hair_mid)
        strand(d,'M207 83 Q241 109 236 148 Q222 188 212 214 Q204 191 216 158 Q233 116 207 83 Z',p)
    d.end()
    d.layer('headband')
    if three_quarter:
        shape(d,'M121 133 Q151 154 181 151 Q218 148 249 119 L252 132 Q225 161 184 169 Q150 175 125 149 Z',p.cloth,ink,2.4)
        d.path('M123 140 Q151 166 184 159 Q224 155 250 126 L252 132 Q225 161 184 169 Q150 175 125 149 Z',p.cloth_dark)
        stitch(d,'M124 138 Q152 159 184 155 Q222 151 249 124',p)
        stitch(d,'M128 146 Q154 170 185 164 Q225 159 250 130',p)
    else:
        shape(d,'M121 129 Q152 151 185 153 Q218 151 249 129 L248 145 Q217 170 185 172 Q153 170 122 145 Z',p.cloth,ink,2.4)
        d.path('M122 139 Q155 161 185 163 Q217 161 248 139 L248 145 Q217 170 185 172 Q153 170 122 145 Z',p.cloth_dark)
        stitch(d,'M123 134 Q154 156 185 158 Q216 156 247 134',p)
        stitch(d,'M124 142 Q154 165 185 167 Q216 165 246 142',p)
    d.end()
    rear_tie(d,p,three_quarter)
    # Ponytail is in front of the crown when viewed from behind, and ends
    # above the lower tie. It is an independently paintable piece.
    mane(d,p,'back_3q' if three_quarter else 'back')


VIEWS = ('front','front_3q','side','back_3q','back','back_3q_left','side_left','front_3q_left')
LABELS = ('Front','Three-quarter R','Right','Rear three-quarter R','Back','Rear three-quarter L','Left','Three-quarter L')


def draw_head(look: str='normal', view: str='front_3q', *, prefix: str='fia', mirrored_figure: bool=False) -> str:
    """Return a standalone SVG fragment. Left directions mirror symmetric
    contours; the signature lock falls over the middle of her brow, so it is
    seen from either side.
    """
    if view not in VIEWS:
        raise ValueError(f'Unknown view: {view}')
    p=LOOKS[look]
    d=Drawing(prefix)
    opposite=view.endswith('_left') or mirrored_figure
    base=view.removesuffix('_left')
    if opposite and not mirrored_figure:
        d.group('translate(370 0) scale(-1 1)')
    if base=='front':
        draw_front(d,p)
    elif base=='front_3q':
        draw_three_quarter(d,p)
    elif base=='side':
        draw_side(d,p)
    else:
        draw_back(d,p,three_quarter=base=='back_3q')
    if opposite and not mirrored_figure: d.end()
    return (f'<g data-neck-x="{NECK[0]}" data-neck-y="{NECK[1]}">'
            + d.fragment() + '</g>')


def sheet(views: tuple[str, ...] = VIEWS, columns: int = 4) -> str:
    """Review plates with uniform scale and no art outside its panel."""
    from math import ceil
    cell_w, cell_h = 330, 294
    scale = 0.82
    rows_per_look = ceil(len(views) / columns)
    width = columns * cell_w + 40
    height = 78 + len(LOOKS) * rows_per_look * (cell_h+28) + 20
    out=[f'<rect width="{width}" height="{height}" fill="#e1e3e6"/>',
         '<text x="22" y="34" font-family="sans-serif" font-size="26" font-weight="700" fill="#302d31">FIA / independent head study</text>',
         '<text x="22" y="58" font-family="sans-serif" font-size="14" fill="#55525b">Hand-authored SVG curves · normal / touched / void · no chargen</text>']
    for r,look in enumerate(LOOKS):
        for i,view in enumerate(views):
            col=i%columns; row=r*rows_per_look+i//columns
            x=20+col*cell_w; y=78+row*(cell_h+28)
            out.append(f'<rect x="{x+2}" y="{y}" width="{cell_w-8}" height="{cell_h-5}" rx="7" fill="#d4d7db"/>')
            out.append(f'<g transform="translate({x+8} {y+12}) scale({scale})">{draw_head(look,view,prefix=f"{look}-{i}")}</g>')
            label=LABELS[VIEWS.index(view)]
            out.append(f'<text x="{x+8}" y="{y+cell_h+13}" font-family="sans-serif" font-size="13" font-weight="600" fill="#302d31">{look.title()} · {escape(label)}</text>')
    return svg_document('\n'.join(out),width,height)


def portrait_sheet() -> str:
    """Large, uncluttered comparison of the three looks in the hero view."""
    w,h=1200,520
    out=[f'<rect width="{w}" height="{h}" fill="#d4d7db"/>',
         '<text x="24" y="35" font-size="24" font-family="sans-serif" font-weight="700" fill="#302d31">FIA / facial artwork study</text>',
         '<text x="24" y="57" font-size="14" font-family="sans-serif" fill="#55525b">Same authored contours, three appearances</text>']
    for i,look in enumerate(LOOKS):
        x=24+i*395
        out.append(f'<g transform="translate({x} 75) scale(1.36)">{draw_head(look,"front_3q",prefix=f"portrait-{look}")}</g>')
        out.append(f'<text x="{x+190}" y="497" font-family="sans-serif" font-size="16" font-weight="600" fill="#302d31" text-anchor="middle">{look.title()}</text>')
    return svg_document('\n'.join(out),w,h)


def write_outputs(outdir: Path, write_png: bool=False) -> tuple[Path,Path|None]:
    outdir.mkdir(parents=True,exist_ok=True)
    path=outdir/'fia_head_from_scratch.svg'
    path.write_text(sheet(),encoding='utf-8')
    principal=outdir/'principal_views.svg'
    principal.write_text(sheet(VIEWS[:5],columns=5),encoding='utf-8')
    portrait=outdir/'portraits.svg'
    portrait.write_text(portrait_sheet(),encoding='utf-8')
    # Individual art is intentionally transparent, with a common neck pivot.
    for look in LOOKS:
        for view in VIEWS:
            # Expanded viewBox so the opposite-facing ponytail is never clipped.
            fragment=draw_head(look,view,prefix=f'{look}-{view}')
            (outdir/f'{look}-{view}.svg').write_text(svg_document(fragment,ART_WIDTH,SIZE),encoding='utf-8')
    png=None
    if write_png:
        import cairosvg
        png=path.with_suffix('.png')
        for svg in (path, principal, portrait):
            cairosvg.svg2png(url=str(svg),write_to=str(svg.with_suffix('.png')))
    return path,png


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outdir',type=Path,default=Path('build/fia_head_study'))
    parser.add_argument('--png',action='store_true',help='Also rasterize the sheet (optional CairoSVG)')
    args=parser.parse_args()
    for path in write_outputs(args.outdir,args.png):
        if path: print(path)


if __name__=='__main__':
    main()
