"""Vector backend for simple legacy Kit painters.

A recipe that uses at/oval/poly/line/stroke/rrect/piece/solid can paint
editable SVG instead of Pillow pixels. Geometry remains in its original
local design coordinates. Solid supports opaque, unstroked silhouette
primitives and flat base colors. No raster tracing or new runtime format.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


Point = tuple[float, float]


def _n(x):
    return f'{x:.6g}'


def _xy(p):
    return f'{_n(p[0])} {_n(p[1])}'


def _color(kind, rgba):
    if rgba is None:
        return f'{kind}="none"'
    color = '#'+''.join(f'{c:02x}' for c in rgba[:3])
    opacity = '' if rgba[3] == 255 else f' {kind}-opacity="{_n(rgba[3]/255)}"'
    return f'{kind}="{color}"{opacity}'


def _path(d, fill, stroke=None, width=0., *, cap='butt'):
    return (f'<path d="{d}" {_color("fill",fill)} {_color("stroke",stroke)} '
            f'stroke-width="{_n(width)}" stroke-linejoin="round" stroke-linecap="{cap}"/>')


@dataclass(frozen=True)
class _Shape:
    points: tuple[Point, ...] = ()
    ellipse: tuple[float,float,float,float] | None = None

    def path(self, *, reverse=False, offset=(0.,0.)):
        dx,dy=offset
        if self.ellipse is not None:
            x,y,rx,ry=self.ellipse; x+=dx; y+=dy
            sweep=0 if reverse else 1
            return (f'M{_xy((x-rx,y))} A{_xy((rx,ry))} 0 1 {sweep} {_xy((x+rx,y))} '
                    f'A{_xy((rx,ry))} 0 1 {sweep} {_xy((x-rx,y))} Z')
        pts=self.points
        # Normalize winding for use as a hole in a nonzero clip.
        area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))
        if (area<0) != reverse:
            pts=pts[::-1]
        return 'M'+' L'.join(_xy((x+dx,y+dy)) for x,y in pts)+' Z'


@dataclass(frozen=True)
class _Mark:
    xml: str
    silhouette: _Shape | None = None


class VectorKit:
    """Render a small, explicitly supported subset of the legacy painter API.

    A separate instance per view namespaces private clip IDs. No global
    monkeypatching or calls to the raster Kit are necessary.
    """
    def __init__(self, prefix, ink=(34,22,48,255)):
        self.prefix=prefix
        self.ink=ink
        self._serial=0

    home = (0., 0.)

    @staticmethod
    def at(x,y):
        return x,y

    @staticmethod
    def line(d, pts, fill, width):
        d.append(_Mark(_path('M'+' L'.join(map(_xy,pts)),None,fill,width)))

    @staticmethod
    def stroke(d, pts, fill, width):
        d.append(_Mark(_path('M'+' L'.join(map(_xy,pts)),None,fill,width,cap='round')))

    @staticmethod
    def poly(d, pts, fill, outline=None, width=1.):
        shape=_Shape(points=tuple(pts))
        d.append(_Mark(_path(shape.path(),fill,outline,width if outline else 0.),
                       shape if outline is None and fill is not None and fill[3]==255 else None))

    @staticmethod
    def oval(d, c, rx, ry, fill, outline=None, width=1.):
        shape=_Shape(ellipse=(*c,rx,ry))
        xml=_path(shape.path(),fill)
        if outline is not None:
            # Pillow places ellipse outlines inside the box, not astride it.
            w=min(width,rx,ry)
            inset=_Shape(ellipse=(*c,rx-w/2,ry-w/2))
            xml+=_path(inset.path(),None,outline,w)
        d.append(_Mark(xml,shape if outline is None and fill is not None and fill[3]==255 else None))

    @staticmethod
    def rrect(d,x0,y0,x1,y1,radius,fill,outline=None,width=1.):
        w=width if outline else 0.
        r=max(0.,min(radius,(x1-x0)/2.,(y1-y0)/2.))
        pts=[]
        for cx,cy,start in ((x1-r,y0+r,-90.),(x1-r,y1-r,0.),
                            (x0+r,y1-r,90.),(x0+r,y0+r,180.)):
            for i in range(9):
                a=math.radians(start+90.*i/8.)
                pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
        shape=_Shape(points=tuple(pts)) if outline is None and fill is not None and fill[3]==255 else None
        d.append(_Mark(f'<rect x="{_n(x0+w/2)}" y="{_n(y0+w/2)}" width="{_n(x1-x0-w)}" '
                       f'height="{_n(y1-y0-w)}" rx="{_n(radius)}" {_color("fill",fill)} '
                       f'{_color("stroke",outline)} stroke-width="{_n(w)}"/>',shape))

    @staticmethod
    def _paint(fn):
        marks=[]
        if fn is not None:
            fn(marks)
        return marks

    def piece(self,key,paint):
        return ''.join(m.xml for m in self._paint(paint))

    def aligned(self, key, paint):
        """An untrimmed recipe whose design origin is the attachment point."""
        return self.piece(key, paint)

    def solid(self,key,shape,fill,detail=None,*,outline=1.3,rim=.36,shade=.34,
              shade_colour=None,light=(3.,-4.),dark=(-4.,5.5)):
        if callable(fill) or fill[3]!=255:
            raise ValueError('vector solid requires an opaque flat fill')
        marks=self._paint(shape)
        if not marks or any(m.silhouette is None for m in marks):
            raise ValueError('vector solid requires opaque unstroked polygons/ovals')
        shapes=[m.silhouette for m in marks]
        self._serial+=1
        prefix=f'{self.prefix}-{self._serial}'
        clip=f'{prefix}-body'
        paths=[s.path() for s in shapes]
        defs=[f'<clipPath id="{clip}">'+''.join(f'<path d="{p}"/>' for p in paths)+'</clipPath>']
        # Paint every outer stroke before any interior fill: seams between
        # the overlapping skull, hair, jaw, and nose primitives disappear.
        ink=''.join(_path(p,self.ink,self.ink,2*outline,cap='round') for p in paths) if outline>0 else ''
        base=''.join(_path(p,fill) for p in paths)
        # Legacy lighting is silhouette minus a shifted copy of the union.
        # Intersect complements of the shifted primitives (nonzero winding,
        # supported by both CairoSVG and resvg); then clip to the original
        # silhouette. This preserves the broad, flat legacy lighting planes.
        extents=[]
        for s in shapes:
            if s.ellipse is None:
                extents.extend(s.points)
            else:
                x,y,rx,ry=s.ellipse
                extents.extend(((x-rx,y-ry),(x+rx,y+ry)))
        pad=max(abs(a) for a in (*light,*dark,outline))+2
        left=min(x for x,y in extents)-pad; right=max(x for x,y in extents)+pad
        top=min(y for x,y in extents)-pad; bottom=max(y for x,y in extents)+pad
        bounds=f'M{_xy((left,top))} H{_n(right)} V{_n(bottom)} H{_n(left)} Z'
        def edge(name,offset,color,strength):
            if strength<=0:
                return ''
            groups=[]
            for i,s in enumerate(shapes):
                cid=f'{prefix}-{name}-{i}'
                hole=s.path(reverse=True,offset=(-offset[0],-offset[1]))
                defs.append(f'<clipPath id="{cid}"><path d="{bounds} {hole}"/></clipPath>')
                groups.append(f'<g clip-path="url(#{cid})">')
            col=(*color[:3],round(strength*255))
            return ''.join(groups)+_path(bounds,col)+'</g>'*len(groups)
        shade_colour=shade_colour or tuple(round(a*.25+b*.75) for a,b in zip(fill,(40,20,70,255)))
        lighting=edge('rim',light,(255,255,255,255),rim)+edge('shade',dark,shade_colour,shade)
        details=self.piece(key,detail)
        return '<defs>'+''.join(defs)+f'</defs>{ink}{base}<g clip-path="url(#{clip})">{lighting}{details}</g>'
