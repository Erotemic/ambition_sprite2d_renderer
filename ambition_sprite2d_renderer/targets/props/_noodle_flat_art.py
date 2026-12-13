"""Noodle scenery drawn as orthographic elevations in logical sprite pixels.

All constructions live in XY. There is no projection helper, depth coordinate,
receding face, or ground shadow. Material highlights belong to the object.
Keep an independently placeable card's full logical frame; depth and occlusion
are the scene author's responsibility.
"""
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache, partial
from math import ceil as math_ceil, cos, floor as math_floor, hypot, pi, sin
from random import Random
from typing import Callable

from PIL import Image, ImageChops, ImageColor

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt
from ._scenery_surface_art import curve

INK = '#66513b'
PASTA = ('#b28a4d', '#d9b66f', '#efd38d', '#fff0ba')
CHEESE = ('#a68450', '#d6bc80', '#f0dba5', '#fff0c9')
RICOTTA = ('#a79b75', '#c9c3a4', '#e8e4cc', '#fff3d7')
HERB = ('#4c613b', '#69804a', '#8b9d5b', '#b2bf79')
STONE = ('#405957', '#6c8980', '#a0b2a0', '#d1d5b9')
TEAL = ('#355d60', '#578787', '#8ab4a7', '#cae4c6')
GOLD = ('#8c683d', '#c29450', '#e7bb71', '#ffdfa0')
FAR = ('#49635e', '#69857b', '#91a18b', '#b5c0a5')
NEAR = ('#85704a', '#ac935d', '#d8b978', '#f2dba2')


def rect(c, x0, y0, x1, y1, color, edge=None, width=1):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,edge,width)


def arc(cx,cy,rx,ry,a=pi,b=2*pi,n=72):
    return [(cx+rx*cos(a+(b-a)*i/n),cy+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def line2(c, pts, width, pal=PASTA):
    """Soft rounded strand with shading in its own frontal silhouette.

    The core stays on the centerline. No offset cast shadow, side plane or
    hard dark stroke that would make a cooked noodle look like a wooden rod.
    """
    c.line(pts,pal[1],width+.35)
    c.line(pts,pal[2],max(.55,width*.78))
    if width>=2.4:
        c.line(pts,pal[3],max(.46,width*.23))


def clip(c, layer, shape):
    # Composite at the source supersampling resolution, before filtering.
    mask=Canvas(c.size,super_scale=c.s)
    mask.poly(shape,'#ffffff',None)
    layer.image.putalpha(ImageChops.multiply(layer.image.getchannel('A'),mask.image.getchannel('A')))
    c.image.alpha_composite(layer.image)


def emblem(c,x,y,r=9,pal=GOLD):
    c.disk((x,y),r,pal[1],pal[0],1.2)
    c.disk((x,y),r-2,pal[2],pal[3],.8)
    for j in (-1,0,1):
        pts=[(x+i*r/10,y+j*r*.24+sin(i*.58)*r*.09) for i in range(-6,7)]
        c.line(pts,pal[0],max(.7,r*.105))


def lasagna_profile(size, kind='cliff'):
    """Closed side elevation. Every tread is horizontal; no drawn top plane."""
    w,h=size; l,r=9,w-9; b=h-7
    if kind=='stairs':
        y=(h-18, h*.68, h*.43, 12)
        # Three treads over a common grounded foundation.
        a=l+(r-l)/3; d=l+2*(r-l)/3
        crown=[(l,y[1]),(a,y[1]),(a,y[2]),(d,y[2]),(d,y[3]),(r,y[3])]
        return crown+[(r,b),(l,b)], crown
    if kind in ('broken_bank','overhanging_bank'):
        # These are decorative geology, not walk-edge replacements. The broad
        # uneven crown is an elevation contour, not a visible top surface.
        if kind=='broken_bank':
            crown=[(l,h*.31),(w*.10,h*.30),(w*.14,h*.20),(w*.24,h*.22),
                   (w*.29,h*.12),(w*.39,h*.12),(w*.42,h*.18),(w*.55,h*.19),
                   (w*.58,h*.08),(w*.71,h*.08),(w*.75,h*.15),(w*.84,h*.15),
                   (w*.88,h*.25),(r,h*.25)]
            sides=[(r,h*.40),(r-20,h*.43),(r-13,h*.51),(r-39,h*.57),
                   (r-35,h*.67),(r-21,h*.71),(r-45,h*.82),(r-28,b),
                   (l+28,b),(l+19,h*.87),(l+42,h*.80),(l+16,h*.69),
                   (l+23,h*.60),(l+7,h*.53),(l+19,h*.46),(l,h*.40)]
        else:
            crown=[(l,h*.16),(w*.13,h*.13),(w*.21,h*.13),(w*.25,h*.09),
                   (w*.36,h*.10),(w*.42,h*.15),(w*.53,h*.14),(w*.60,h*.08),
                   (w*.68,h*.09),(w*.77,h*.16),(w*.86,h*.16),(r,h*.20)]
            sides=[(r,h*.28),(r-10,h*.35),(r-61,h*.39),(r-67,h*.46),
                   (r-95,h*.50),(r-92,h*.61),(r-65,h*.64),(r-79,h*.73),
                   (r-106,h*.78),(r-102,b),(l+84,b),(l+69,h*.83),
                   (l+92,h*.72),(l+60,h*.68),(l+72,h*.57),(l+37,h*.53),
                   (l+40,h*.44),(l+12,h*.40),(l,h*.30)]
        return crown+sides,crown
    top=10 if kind=='cliff' else (13 if kind=='ledge' else 12)
    if kind in ('cliff','ledge','bank'):
        crown=[(l,top),(r,top)]
        # Eroded sides; preserve the exact walk edge and do not shift strata
        # diagonally with elevation. These notches are silhouette, not facets.
        right=[(r,top+8),(r-2,b*.19),(r-19,b*.24),(r-14,b*.30),(r-8,b*.33),(r-24,b*.42),(r-22,b*.46),(r-5,b*.51),(r-8,b*.58),(r-25,b*.64),(r-19,b*.72),(r-11,b*.75),(r-18,b*.85),(r-9,b*.91),(r-16,b)]
        left=[(l+9,b),(l+18,b*.91),(l+14,b*.85),(l+26,b*.76),(l+17,b*.70),(l+6,b*.66),(l+17,b*.58),(l+8,b*.52),(l+23,b*.44),(l+16,b*.40),(l+5,b*.36),(l+13,b*.26),(l+3,b*.20),(l,top+7),(l,top)]
        if kind=='ledge':
            right=[(r,b-9),(r-5,b)]; left=[(l+5,b),(l,b-8)]
        return crown+right+left,crown
    crown=[(l,top),(r,top)]
    return crown+[(r,b),(l,b)],crown


# Lasagna is identifiable by the order and thickness of its ingredients,
# even when the cross-section is reduced to a distant scenery card.
LASAGNA_RAGU = ('#943f2c', '#ae4a30', '#bd5b38', '#d0784b')
LASAGNA_CURDS = ('#c59d62', '#e7cfa0', '#f4e4c1', '#fff1ce')
LASAGNA_PASTA = ('#b9854a', '#dfb875', '#f3dca6', '#ffebc1')
LASAGNA_CRUST = ('#99542b', '#c17b36', '#e3ac58', '#f8d586')


def _lasagna_band(canvas, xs, boundary, start, stop, color):
    upper = [(x, boundary(x, start)) for x in xs]
    lower = [(x, boundary(x, stop)) for x in xs]
    canvas.poly(upper + lower[::-1], color, None)
    return upper, lower


def _lasagna_crumb(c, rng, x, y, rx, ry, color):
    # Small rounded, irregular ingredient islands, not dots on a rock face.
    pts = []
    for i in range(10):
        t = i * 2*pi/10
        r = rng.uniform(.77, 1.13)
        pts.append((x + rx*r*cos(t), y + ry*r*sin(t)))
    c.poly(pts, color, None)


def _lasagna_bump(x, center, half_width):
    """Compact raised-cosine patch: no abrupt boundary or perspective taper."""
    d = abs(x-center)/half_width
    return .5+.5*cos(pi*d) if d < 1 else 0.0


def _lasagna_course_edges(w, h, seed):
    """Shared cut-sheet centerlines, ordered from base to crown.

    A local buckle compresses one filling course and expands its neighbor.
    Both courses use the *same* sheet edge, so there are no disconnected
    strips, accidental overlaps, or independently wandering boundaries.
    """
    rng = Random(seed+201)
    count = max(3, round((h-13)/35))
    height = h-13
    weights = [rng.uniform(.86,1.16) for _ in range(count)]
    nominal = height/count
    y = h-7
    edges = []
    for k in range(count+1):
        phase = rng.uniform(0,2*pi)
        center = rng.uniform(w*.18,w*.82)
        span = rng.uniform(w*.10,w*.21)
        buckle = rng.choice((-1,1))*nominal*rng.uniform(.15,.24)
        if k in (0,count):
            buckle *= .45
        def edge(x, y=y, phase=phase, center=center, span=span, buckle=buckle):
            return (y + nominal*.046*sin(x*.045+phase)
                    + nominal*.022*sin(x*.117-phase)
                    + buckle*_lasagna_bump(x,center,span))
        edges.append(edge)
        if k<count:
            y -= height*weights[k]/sum(weights)
    return tuple(edges)


def _lasagna_filling_split(w, seed, k):
    """Ragu-to-ricotta interface with occasional local filling interruptions."""
    rng = Random(seed+503+37*k)
    phase = rng.uniform(0,2*pi)
    center = rng.uniform(w*.15,w*.85)
    span = rng.uniform(13,max(16,w*.15))
    depth = rng.uniform(.28,.44)
    def split(x):
        # Cheese pockets can nearly pinch out the ragù locally; elsewhere
        # keep ample red filling so the material survives distant views.
        return max(.24,min(.83,.68+.075*sin(x*.051+phase)
                            -.025*sin(x*.17-phase)-depth*_lasagna_bump(x,center,span)))
    return split


def _lasagna_ruffled_sheet(c, xs, edge, nominal, rng):
    """A broad pale folded pasta ribbon, seen squarely at its cut edge."""
    phase = rng.uniform(0,2*pi)
    period = rng.uniform(.53,.78)
    width = max(3.7,nominal*.19)
    def fold(x):
        return x*period+phase+1.15*sin(x*.092+phase)+.38*sin(x*.29-phase)
    def center(x):
        amplitude=.76+.38*sin(x*.067+phase)
        return edge(x)+amplitude*sin(fold(x))+.46*sin(x*.21-phase)
    def half_width(x):
        return width*(.5+.105*sin(fold(x)+.7)+.055*sin(x*.19+phase))
    upper = [(x,center(x)-half_width(x)) for x in xs]
    lower = [(x,center(x)+half_width(x)) for x in xs]
    c.poly(upper+lower[::-1],'#e9c784',None)
    # A brighter central ribbon, with rounded folds rather than a double
    # straight outline. All marks stay within the frontal cut surface.
    c.poly([(x,y+.6) for x,y in upper]+[(x,y-.75) for x,y in lower[::-1]],'#fae6b0',None)
    c.line([(x,y+.30) for x,y in upper],'#fff0c5',.8)
    c.line([(x,y-.28) for x,y in lower],'#cda56b',.72)
    x = rng.uniform(2,7)
    while x<xs[-1]-2:
        y=center(x); hw=half_width(x)
        c.line([(x-.75,y-hw*.55),(x+.4,y),(x-.15,y+hw*.58)],'#d9b77d',.75)
        c.line([(x+1.0,y-hw*.48),(x+1.65,y+.1)],'#fff3cb',.7)
        x += rng.uniform(5.5,14.0)


def _lasagna_crown(c, crown, rng):
    """Melted, toasted cheese as a thick frontal crown, never a top plane."""
    w,h=c.size
    # Merge continuous sloped crown segments to avoid decorative seams at
    # every vertex. Vertical stair risers separate independent treads.
    runs = [[]]
    for (x0,y0),(x1,y1) in zip(crown,crown[1:]):
        if x0==x1:
            if runs[-1]: runs.append([])
            continue
        n=max(2,round((x1-x0)/1.25))
        samples=[(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n) for i in range(n+1)]
        runs[-1].extend(samples[1:] if runs[-1] else samples)
    for upper in runs:
        if not upper: continue
        x0=upper[0][0];x1=upper[-1][0]
        thickness=min(20,max(12,h*.086))
        phase=rng.uniform(0,2*pi)
        def thick(x):
            return thickness*(1+.14*sin(x*.14+phase)+.10*sin(x*.31-phase)+.05*sin(x*.66))
        lower=[(x,y+thick(x)) for x,y in upper]
        shape=upper+lower[::-1]
        c.poly(shape,'#d49a47',None)
        c.poly([(x,y+.8) for x,y in upper]+[(x,y-thick(x)*.29) for x,y in lower[::-1]],'#f2c878',None)
        # Pooled ivory mozzarella with broad, irregular amber blisters.
        topping=Canvas(c.size,super_scale=c.s)
        ux=[x for x,_ in upper]
        def edge(x):
            i=min(len(upper)-2,max(0,bisect_right(ux,x)-1))
            a,y=upper[i];b,z=upper[i+1]
            return y+(z-y)*(x-a)/(b-a)
        for j in range(max(2,round((x1-x0)/10))):
            x=rng.uniform(x0,x1); y=edge(x)+thick(x)*rng.uniform(.27,.72)
            rx=rng.uniform(3.8,11.5);ry=rng.uniform(2.0,4.7)
            _lasagna_crumb(topping,rng,x,y,rx,ry,rng.choice(('#ffe3a3','#f9d78a','#f6ce7b','#ffedbd')))
        for j in range(max(2,round((x1-x0)/6.4))):
            x=rng.uniform(x0,x1);y=edge(x)+thick(x)*rng.uniform(.16,.83)
            rx=rng.uniform(1.8,5.4);ry=rng.uniform(1.0,3.4)
            _lasagna_crumb(topping,rng,x,y,rx,ry,rng.choice(('#b66c2e','#c17b32','#d29140','#a65b29')))
            if j%3==0:
                _lasagna_crumb(topping,rng,x+.12*rx,y+.08*ry,rx*.55,ry*.59,'#925021')
            if j%4==0:
                topping.line([(x-rx*.42,y-ry*.65),(x+.2*rx,y-ry*.74)],'#fce1a2',.9)
        clip(c,topping,shape)
        c.line([(x,y-.65) for x,y in lower],'#ab6530',1.55)
        c.line([(x,y+1.2) for x,y in upper],'#f7d487',1.35)


def lasagna(c,kind='cliff',seed=31):
    """Baked lasagna cross-section, with irregular but coherent ingredients.

    All material marks are in the elevation plane. Preserve the silhouette,
    the horizontal walk edges, and the legacy target frames exactly.
    """
    w,h=c.size; shape,crown=lasagna_profile(c.size,kind)
    rng=Random(seed)
    c.poly(shape,'#ead2a1',None)
    d=Canvas(c.size,super_scale=c.s)
    xs=list(range(0,w+2))
    edges=_lasagna_course_edges(w,h,seed)
    nominal=(h-13)/(len(edges)-1)
    for k,(bottom,top) in enumerate(zip(edges,edges[1:])):
        def boundary(x,t):return bottom(x)+(top(x)-bottom(x))*t
        split=_lasagna_filling_split(w,seed,k)
        # Fill the entire interval, including an overlap under the shared
        # pasta ribbon, then replace the upper part with creamy ricotta.
        lo=[(x,boundary(x,-.03)) for x in xs]
        hi=[(x,boundary(x,1.03)) for x in xs]
        seam=[(x,boundary(x,split(x))) for x in xs]
        d.poly(hi+lo[::-1],LASAGNA_CURDS[2 if k%3 else 1],None)
        band=seam+lo[::-1]
        d.poly(band,LASAGNA_RAGU[k%3],None)
        fill=Canvas(c.size,super_scale=c.s)
        # Broad cooked-ragu islands make the filling less uniformly stippled.
        for j in range(max(6,w//13)):
            x=rng.uniform(0,w);yy=boundary(x,rng.uniform(.15,.85)*split(x))
            _lasagna_crumb(fill,rng,x,yy,rng.uniform(4,11),rng.uniform(1.4,3.7)*(nominal/32)**.45,
                           rng.choice(('#a24b2e','#b85b37','#c36b40','#91412c')))
        for j in range(max(10,round(w/3.4))):
            x=rng.uniform(1,w-1);yy=boundary(x,rng.uniform(.12,.96)*split(x))
            rx=rng.uniform(1.1,4.0);ry=rng.uniform(.75,2.5)*(nominal/32)**.5
            _lasagna_crumb(fill,rng,x,yy,rx,ry,rng.choice(('#863e29','#a45432','#c7754a','#d48a58')))
            if j%3==0:
                _lasagna_crumb(fill,rng,x,yy,rx*.76,ry*.82,'#825034')
                _lasagna_crumb(fill,rng,x-rx*.12,yy-ry*.2,rx*.42,ry*.48,'#b87b4a')
        for j in range(max(3,w//22)):
            x=rng.uniform(3,w-3);yy=boundary(x,.53*split(x))
            fill.line([(x-1.3,yy+.35),(x+.8,yy-.5)],rng.choice(('#71613c','#817747','#99623c')),.8)
        clip(d,fill,band)
        cheese=Canvas(c.size,super_scale=c.s)
        # Broader, softer curd pockets follow the actual variable-width
        # filling band; localized interruptions do not alter the silhouette.
        for j in range(max(7,w//9)):
            x=rng.uniform(1,w-1);t=split(x)+(1-split(x))*rng.uniform(.12,.94);yy=boundary(x,t)
            rx=rng.uniform(3,8.6);ry=rng.uniform(1.0,3.6)*(nominal/32)**.50
            _lasagna_crumb(cheese,rng,x,yy,rx,ry,rng.choice(('#dbbd86','#f9e8bf','#fff0cc','#ecd8a7')))
            if j%3==0:
                _lasagna_crumb(cheese,rng,x-rx*.18,yy-.3,rx*.54,ry*.63,'#fff2d4')
        clip(d,cheese,hi+seam[::-1])
        # Soft cheese pockets bridge into the red filling, bounded by the
        # actual course. No exposed sauce drips or detached blobs.
        pockets=Canvas(c.size,super_scale=c.s)
        for j in range(max(3,w//35)):
            x=rng.uniform(5,w-5);span=rng.uniform(3.5,9.0)
            xx=[x-span+2*span*i/16 for i in range(17)]
            upper=[(v,boundary(v,split(v))-.7) for v in xx]
            lower=[(v,boundary(v,split(v))+nominal*.13*sin(pi*i/16)**1.3) for i,v in enumerate(xx)]
            pockets.poly(upper+lower[::-1],rng.choice(('#f0dcb0','#f7e6bb','#e7ca94')),None)
        clip(d,pockets,band)
    for edge in edges:
        _lasagna_ruffled_sheet(d,xs,edge,nominal,rng)
    clip(c,d,shape)
    cap=Canvas(c.size,super_scale=c.s)
    _lasagna_crown(cap,crown,rng)
    clip(c,cap,shape)
    c.line(shape,'#956039',.85,True)


def cracker(c):
    w,h=c.size; l,r=8,w-8; bottom=h-7
    for i in range(3):
        y=bottom-(i+1)*14
        pts=[(l,y+1),(r,y+1),(r-1,y+14),(l+2,y+14)]
        c.poly(pts,PASTA[2],PASTA[0],1.1)
        c.line([(l+2,y+2),(r-2,y+2)],CHEESE[3],1)
        for x in range(l+8,r-3,13):
            c.disk((x,y+7+(i%2)),1.15,PASTA[0],None)


def column_at(c,x,top,bottom,width,spiral=False,pal=STONE):
    """Symmetric frontal shaft and stacked rectangular mouldings."""
    w=width; l=x-w*.26;r=x+w*.26
    shaft_top=top+23;shaft_bottom=bottom-23
    rect(c,l,shaft_top,r,shaft_bottom,pal[1],pal[0],1)
    # Flat vertical fluting. Highlights have no convergence or visible top.
    for j in range(5):
        a=l+(j+.5)*(r-l)/5
        c.line([(a,shaft_top+3),(a,shaft_bottom-3)],pal[2] if j in (1,2,3) else pal[0],max(.7,w*.036))
    if spiral:
        for y in range(round(shaft_top+8),round(shaft_bottom-4),16):
            pts=curve([(l+1,y),(x,y-3),(r-1,y-7)])
            line2(c,pts,3.2,GOLD)
    else:
        for i,y in enumerate(range(round(shaft_top+20),round(shaft_bottom),24)):
            c.line([(l+1,y),(r-1,y)],pal[0],.8)
    for y in (shaft_top+3,shaft_bottom-4):
        rect(c,x-w*.32,y-3,x+w*.32,y+3,GOLD[1],GOLD[0])
        c.line([(x-w*.30,y-2),(x+w*.30,y-2)],GOLD[3],.8)
    # Every moulding is a horizontal face in the elevation plane.
    for y0,y1,hw,color in ((top,top+7,.45,pal[2]),(top+7,top+14,.38,GOLD[1]),(top+14,shaft_top,.33,pal[1]),
                            (shaft_bottom,bottom-15,.33,pal[1]),(bottom-15,bottom-8,.38,GOLD[1]),(bottom-8,bottom,.45,pal[2])):
        rect(c,x-w*hw,y0,x+w*hw,y1,color,pal[0],1)
        c.line([(x-w*hw+1,y0+1),(x+w*hw-1,y0+1)],pal[3],.8)


def column(c,spiral=False):
    w,h=c.size;column_at(c,w/2,9,h-7,w-10,spiral)


def arch_ring(c,cx,cy,rx,ry,width,pal=PASTA,segmented=False):
    outer=arc(cx,cy,rx,ry); inner=arc(cx,cy,rx-width,ry-width)
    c.poly(outer+inner[::-1],pal[2],pal[0],1.15)
    # Decorative concentric linework is all on the front face.
    c.line(arc(cx,cy,rx-2,ry-2),pal[3],1.35)
    c.line(arc(cx,cy,rx-width+2,ry-width+2),pal[1],1.5)
    if segmented:
        for k in range(1,13):
            t=pi+k*pi/13
            a=(cx+rx*cos(t),cy+ry*sin(t));b=(cx+(rx-width)*cos(t),cy+(ry-width)*sin(t))
            c.line([a,b],pal[0],1.3)
    else:
        for k in range(1,5):
            off=width*k/5
            points=[]
            for j in range(105):
                t=pi+pi*j/104
                delta=.45*sin(t*13+k)+.35*sin(t*24-k)
                points.append((cx+(rx-off+delta)*cos(t),cy+(ry-off+delta)*sin(t)))
            c.line(points,pal[1],.9)
            # Rounded, softly lit strands separated by narrow seams.
            core=[(cx+(rx-off+width/10)*cos(pi+pi*j/104),cy+(ry-off+width/10)*sin(pi+pi*j/104)) for j in range(105)]
            c.line(core,pal[3],.85)
            for j in range(5+k%2,99,25+k):
                c.line(core[j:j+5],pal[3],1.2)
        rng=Random(451)
        for _ in range(max(9,int(rx*.18))):
            t=rng.uniform(pi+.035,2*pi-.035);off=rng.uniform(4,width-4)
            a=cx+(rx-off)*cos(t);b=cy+(ry-off)*sin(t)
            c.disk((a,b),rng.uniform(.45,.8),pal[1],None)


def organic_arch_ring(c,cx,cy,rx,ry,width):
    """A frontal pasta bundle: separate curving ribbons with local crossings.

    Vary the edge and strand paths in XY, not the apparent depth of the ring.
    Preserve the overall arch opening and its foot registration.
    """
    rng=Random(837)
    n=180
    ts=[pi+pi*j/n for j in range(n+1)]
    def point(t,offset):
        return (cx+(rx-offset)*cos(t),cy+(ry-offset)*sin(t))
    def ripple(t):
        envelope=sin(t-pi)**2
        return envelope*(1.65*sin(t*9+.9)+.85*sin(t*23))
    outer=[point(t,1+ripple(t)) for t in ts]
    inner=[point(t,width-1+ripple(t)*.55) for t in ts]
    shape=outer+inner[::-1]
    c.poly(shape,'#c5a166',None)
    d=Canvas(c.size,super_scale=c.s)
    colors=(('#a98b51','#c7a76a','#efd096','#fae9bd'),
            ('#aa905d','#d5b87c','#ebd39a','#f9ebbf'),
            ('#9a8150','#bda16a','#dfc389','#f5e0ae'))
    def lane(i,t):
        u=(i+.5)/9
        delta=sin(t-pi)*(1.9*sin(t*(3+i%3)+i*.84)+.75*sin(t*13+i*1.4))
        return point(t,1.5+u*(width-3)+delta+ripple(t)*.40)
    for i in range(9):
        path=[lane(i,t) for t in ts]
        line2(d,path,width/9*rng.uniform(.90,1.32),colors[i%3])
    # Short interlaced ribbons cross their neighboring strands locally. Their
    # endpoints stay within the bundle, rather than hanging unsupported.
    for j in range(11):
        i=rng.randrange(1,7); start=rng.uniform(pi+.10,2*pi-.48)
        length=rng.uniform(.19,.35)
        path=[]
        for k in range(33):
            u=k/32;t=start+length*u
            x,y=lane(i,t);a,b=lane(i+1,t); f=sin(pi*u)**2
            path.append((x+(a-x)*f,y+(b-y)*f))
        line2(d,path,width/9*.78,colors[(i+1)%3])
    # Local flour and toasted specks, sparse enough not to resemble lumber.
    for j in range(round(rx*.32)):
        t=rng.uniform(pi+.04,2*pi-.04); off=rng.uniform(3,width-3)
        d.disk(point(t,off),rng.uniform(.4,.85),rng.choice(('#bca16b','#f7e6b6')),None)
    clip(c,d,shape)


def archway(c,kind='natural'):
    w,h=c.size; x=w/2; b=h-7; top=14; rx=w/2-13
    if kind=='natural':
        y=b-3; ry=y-top
        organic_arch_ring(c,x,y,rx,ry,31 if w>230 else 26)
        # The feet are flat front profiles. No ellipse or side reveal.
        for s in (-1,1):
            xx=x+s*(rx-15)
            c.poly([(xx-17,b),(xx-15,b-14),(xx+13,b-14),(xx+18,b)],PASTA[2],PASTA[0],1)
    else:
        y=round(h*.57);ry=y-top
        pal=STONE if kind=='gateway' else PASTA
        thick=28 if kind=='gateway' else 25
        for s in (-1,1):
            xx=x+s*(rx-thick/2)
            column_at(c,xx,y-7,b,thick+12,pal=STONE)
        arch_ring(c,x,y,rx,ry,thick,pal,segmented=(kind=='gateway'))
        for off in (2,thick-2):
            c.line(arc(x,y,rx-off,ry-off),GOLD[2],2.2)
        emblem(c,x,top+thick*.54,9)


def lantern(c):
    w,h=c.size; x=w/2;y=h-21
    # Flat sconce elevation, symmetric bracket and a rectangular glass case.
    rect(c,x-9,18,x+9,31,STONE[1],STONE[0])
    c.line([(x,31),(x,44)],GOLD[0],3)
    c.poly([(x-12,y-27),(x,y-34),(x+12,y-27)],GOLD[2],GOLD[0],1)
    rect(c,x-11,y-27,x+11,y+9,GOLD[1],GOLD[0],1)
    rect(c,x-7,y-23,x+7,y+5,'#ffdc89',GOLD[0],.8)
    rect(c,x-4,y-20,x+4,y+2,'#fff1ae')
    c.line([(x,y-23),(x,y+5)],GOLD[1],.8)
    rect(c,x-13,y+9,x+13,y+14,GOLD[2],GOLD[0])


def woven_fascia(c, l, r, y, height):
    """Interlace frontal fettuccine ribbons and narrow spaghetti ties."""
    rng=Random(287)
    count=max(5,round(height/4.3))
    gap=height/count
    pal=('#a88b52','#cdb47b','#efd99e','#fff0c2')
    # The horizontal lip is the walk edge. All ribbons stay in XY.
    rect(c,l,y+1,r,y+height-1,'#a98a52',None)
    def strand(x,j):
        return y+(j+.5)*gap+.38*sin(x*.16+j*1.1)
    def ribbon(j, start, end):
        pts=[(x,strand(x,j)) for x in range(round(start),round(end)+1)]
        color=pal if j%3 else ('#b2985d','#d2bd83','#ead49a','#f7e8ba')
        line2(c,pts,gap*.91,color)
    for j in range(count):
        ribbon(j,l+1,r-1)
    # Each tie changes sides at the next row. Paint the upper strand again
    # at alternate crossings. No dark rectangular timber bands.
    for i,x in enumerate(range(round(l+8),round(r-4),12)):
        dx=rng.uniform(-.7,.7)
        def tie(yy):
            return x+dx+1.7*sin((yy-y)*pi/gap+i*pi)+.07*(yy-y)
        pts=[(tie(yy),yy) for yy in range(round(y+1),round(y+height))]
        line2(c,pts,2.7,('#927646','#b09960','#dac086','#f4e1ad'))
        for j in range(count):
            if (j+i)%2==0:
                yy=strand(x,j); tx=tie(yy)
                ribbon(j,max(l+1,tx-3),min(r-1,tx+3))
    # Rounded twisted pasta binding at each end, and the straight lip.
    for x in (l+2,r-2):
        for off in (-1.1,1.1):
            line2(c,[(x+off,y+1),(x+off,y+height-1)],2.5,pal)
    line2(c,[(l,y+1.6),(r,y+1.6)],3.1,pal)
    line2(c,[(l,y+height-1.8),(r,y+height-1.8)],2.9,pal)


def pasta_rail(c,l,r,y,*,rear=True):
    """Two cooked strands twist around one another between tied supports."""
    rail=y-(25 if rear else 10)
    pal=PASTA if rear else ('#a58750','#bc9e63','#e2c88c','#f4dfac')
    posts=list(range(round(l),round(r)+1,34))
    if posts[-1]!=round(r):posts.append(round(r))
    for x in posts:
        for dx in (-.95,.95):
            line2(c,curve([(x+dx,y),(x+dx-.6,rail+5),(x+dx,rail)]),1.9,pal)
        # A small pasta knot, not a square wooden post cap.
        line2(c,curve([(x-2.3,rail+3),(x-3,rail-.7),(x,rail-2.2),(x+3,rail-.7),(x+2.3,rail+3)]),1.35,pal)
    for off in ((0,10) if rear else (0,)):
        def center(x):return rail+off+.7*sin(x*.14)
        for phase in (0,pi):
            line2(c,[(x,center(x)+.85*sin(x*.34+phase)) for x in range(round(l),round(r)+1)],1.8,pal)
        # The crossing changes which strand is above. Keep the weave small.
        for i,x in enumerate(range(round(l+4),round(r-3),9)):
            phase=0 if i%2 else pi
            line2(c,[(xx,center(xx)+.85*sin(xx*.34+phase)) for xx in range(x-2,x+3)],1.7,pal)


def bridge_piece(c,role):
    w,h=c.size;l=24;r=w-24; y=111
    if role=='deck':
        woven_fascia(c,l,r,y,24)
    else:
        pasta_rail(c,l,r,y,rear=role=='rear')


def bridge_full(c,deck_only=False):
    w,h=c.size;l=12;r=w-12;y=h-50 if deck_only else h-57
    if not deck_only:
        pasta_rail(c,l,r,y,rear=True)
    woven_fascia(c,l,r,y,42 if deck_only else 32)
    if not deck_only:
        for x in (l+7,r-7):
            rect(c,x-6,16,x+6,h-7,STONE[1],STONE[0],1)
            rect(c,x-9,16,x+9,23,GOLD[2],GOLD[0])
            for yy in range(30,h-14,19):c.line([(x-5,yy),(x+5,yy)],STONE[0],.8)
            rect(c,x-10,h-13,x+10,h-7,STONE[2],STONE[0])


def basin(c,x,y,width,height,pal=STONE):
    # Front of a bowl/trough, not a top-view ellipse. Waterline is straight.
    hw=width/2
    pts=[(x-hw,y),(x+hw,y),(x+hw*.90,y+height*.45),(x+hw*.65,y+height),(x-hw*.65,y+height),(x-hw*.90,y+height*.45)]
    c.poly(pts,pal[1],pal[0],1.25)
    for j in (1,2):
        c.line([(x-hw*(1-j*.12),y+height*j/3),(x+hw*(1-j*.12),y+height*j/3)],pal[2],1)
    rect(c,x-hw,y-4,x+hw,y+4,pal[2],pal[0],1)
    c.line([(x-hw+2,y-4),(x+hw-2,y-4)],'#beebcc',2)


def fizz_stream(c,x,y0,y1,width,seed=0):
    rng=Random(seed)
    for j in range(7):
        a=x-width/2+width*j/6
        c.line([(a+sin(y*.1+j)*1.8,y) for y in range(round(y0),round(y1)+1,2)],(113,202,184,70+j*9),2.3)
    for i in range(max(5,int((y1-y0)/2))):
        yy=rng.uniform(y0,y1);xx=x+rng.uniform(-width*.46,width*.46);r=rng.uniform(.7,2.5)
        c.disk((xx,yy),r,(176,235,207,30),(216,252,226,195),.7)


def soda(c,kind='terraces',active=True):
    w,h=c.size;x=w/2;b=h-7
    if kind=='terraces':
        # Each bowl has a separate frontal silhouette, linked by visible falls.
        # Narrow frontal risers connect the tiers.
        for top,bot,ww in ((46,77,w*.19),(96,b-29,w*.26)):
            rect(c,x-ww/2,top,x+ww/2,bot,STONE[1],STONE[0],1)
        for i,(y,ww) in enumerate(((27,w*.43),(77,w*.61),(b-29,w*.84))):
            basin(c,x,y,ww,24 if i<2 else 28)
            if i<2: fizz_stream(c,x,y+4,(77,b-29)[i],ww*.33,50+i)
    elif kind=='cascade':
        rect(c,x-w*.11,38,x+w*.11,b-23,STONE[1],STONE[0],1)
        basin(c,x,20,w*.72,25)
        fizz_stream(c,x,26,b-26,w*.40,17)
        basin(c,x,b-26,w*.83,26)
    else:
        # Low cistern supports the bowl at the original spring height.
        rect(c,x-w*.29,b-63,x+w*.29,b-4,STONE[1],STONE[0],1)
        rect(c,x-w*.32,b-12,x+w*.32,b,STONE[2],STONE[0],1)
        for yy in (b-46,b-29,b-15):c.line([(x-w*.27,yy),(x+w*.27,yy)],STONE[0],.9)
        basin(c,x,b-77,w*.86,29)
        if active:
            for s in (-1,1):
                pts=curve([(x,b-81),(x+s*10,40),(x+s*36,59),(x+s*41,b-79)])
                c.line(pts,(137,224,198,150),3.5)
                c.line(pts,(222,253,220,210),.9)
            rng=Random(7)
            for _ in range(20):
                xx=x+rng.uniform(-40,40);yy=rng.uniform(24,b-82);r=rng.uniform(1.5,4)
                c.disk((xx,yy),r,(149,212,196,45),(205,242,217,180),.85)
        # Both states retain identical pedestal pixels.
        basin(c,x,b-77,w*.86,29)


def tapered_noodle(c, points, root, tip, pal=PASTA):
    """Paint a taper along a flat path, with rounded ends and soft color."""
    path=curve(points)
    def outline(factor):
        left=[];right=[]
        for i,(x,y) in enumerate(path):
            u=i/(len(path)-1); radius=(root+(tip-root)*u)*factor/2
            ax,ay=path[max(0,i-1)]; bx,by=path[min(len(path)-1,i+1)]
            dx,dy=bx-ax,by-ay; length=max(1e-6,hypot(dx,dy))
            nx,ny=-dy/length,dx/length
            left.append((x+nx*radius,y+ny*radius));right.append((x-nx*radius,y-ny*radius))
        return left+right[::-1]
    for factor,color in ((1,pal[1]),(.78,pal[2]),(.28,pal[3])):
        c.poly(outline(factor),color,None)
        c.disk(path[-1],max(.35,tip*factor/2),color,None)


def willow(c,variant='standard'):
    """A frontal tree made of forked, hanging pasta bundles.

    Each tree has its own grounded silhouette. Place separate trees at
    separate depths rather than requiring separated pieces to align.
    """
    w,h=c.size; x=w/2;b=h-7
    seeds={'standard':73,'slender':119,'broad':234}
    rng=Random(seeds[variant])
    spread={'standard':1.,'slender':.69,'broad':1.12}[variant]
    lean={'standard':-7.,'slender':13.,'broad':-12.}[variant]
    def at(dx,y):return (x+dx*spread+lean*(1-y/b),y)
    shadow=('#a89963','#bba96e','#d8c38a','#e9d7a3')
    warm=('#b79a5d','#ceb079','#e7cc90','#f9e6b6')
    # Four main limbs. Each group has attached drooping branches, with gaps
    # between them. Differing paths make the crown asymmetric and organic.
    limbs=[[(0,b-48),(-15,118),(-40,69),(-77,53),(-90,72)],
           [(0,b-75),(-13,94),(-31,47),(-52,29),(-68,43)],
           [(-3,b-81),(9,95),(30,40),(59,22),(81,46)],
           [(5,b-47),(29,119),(60,85),(88,74),(92,95)]]
    if variant=='broad':
        limbs[1]=[(0,b-75),(-19,96),(-39,53),(-65,39),(-85,58)]
        limbs[3]=[(5,b-47),(27,126),(52,94),(76,85),(88,112)]
    elif variant=='slender':
        limbs[0]=[(0,b-48),(-10,128),(-31,87),(-65,63),(-80,84)]
        limbs[2]=[(-3,b-81),(8,88),(25,32),(52,17),(69,37)]
    # First paint the rear branches and the drooping clusters attached to
    # their paths. No floating crown or uniform row of vertical stalks.
    for i,limb in enumerate(limbs):
        pts=[at(*p) for p in limb]; path=curve(pts)
        tapered_noodle(c,pts,8.5 if i%2==0 else 7,2.2,shadow if i%2==0 else warm)
        n=14 if variant!='slender' else 10
        for j in range(n):
            u=.35+.61*j/(n-1)+rng.uniform(-.014,.014); a=path[min(len(path)-1,round(u*(len(path)-1)))]
            xx,yy=a; sign=-1 if i<2 else 1
            length=min(b-23-yy,rng.uniform(42,125)*(1-.16*abs(xx-x)/100))
            sway=rng.uniform(-18,18); end=max(17,min(w-17,xx+sway+sign*7))
            side=max(16,min(w-16,xx+sign*rng.uniform(4,15)))
            points=[a,(side,yy+length*.22),((side+end)/2+sway*.15,yy+length*.60),(end,yy+length)]
            tapered_noodle(c,points,rng.uniform(1.9,3.5),rng.uniform(.9,1.6),shadow if j%3==0 else warm)
    # Several thick cooked strands twist into the trunk and fork. This is a
    # flat profile with a grounded root flare, not a timber cylinder.
    for j in range(6):
        dx=(j-2.5)*3.4
        pts=[(x+dx*1.65,b-2),at(dx,181),at(dx*.75-3,140),at(dx*.62+1,119),at(dx*.4+5,105)]
        tapered_noodle(c,pts,5.8,2.6,shadow if j%3==0 else warm)
    for i,limb in enumerate(limbs):
        for off in (-1.6,1.6):
            pts=[at(px+off,py+off*.6) for px,py in limb]
            tapered_noodle(c,pts,3.8,1.1,warm)
    for side in (-1,1):
        for i in range(3):
            end=x+side*(19+i*10)
            tapered_noodle(c,[(x+side*(6+i),b-21-i*4),(x+side*(13+i*5),b-7),(end,b-2-i*.6)],4.3-i*.5,1.2,warm)


def hanging_bough(c):
    """A broad flat cooked-noodle canopy lobe with an attached top edge."""
    w,h=c.size;rng=Random(54)
    for cluster,(cx,top) in enumerate(((w*.22,15),(w*.50,22),(w*.78,13))):
        for j in range(9):
            x=cx+(j-4)*4.2; length=rng.uniform(h*.34,h*.76)
            end=max(14,min(w-14,x+rng.uniform(-24,24)))
            tapered_noodle(c,[(x,top),(x+(end-x)*.2,top+length*.23),(end+5*sin(j),top+length*.7),(end,top+length)],rng.uniform(2.0,4.8),rng.uniform(1.1,2.1),NEAR if j%3==0 else PASTA)


def cavern_overhang(c):
    """A broad, quiet irregular cave silhouette, open below the contour."""
    w,h=c.size;rng=Random(905)
    knots=[(8,8),(w-8,8),(w-8,14),(w*.94,h*.19),(w*.88,h*.69),(w*.73,h*.48),(w*.64,h*.57),(w*.52,h*.27),(w*.39,h*.37),(w*.30,h*.64),(w*.16,h*.49),(w*.06,h*.21),(8,14)]
    # Do not smooth the rectangular top corners. The exposed contour alone
    # has scallops and shallow broken strata.
    edge=curve(knots[2:]); shape=knots[:2]+edge
    c.poly(shape,'#304945',None)
    layer=Canvas(c.size,super_scale=c.s)
    for j in range(5):
        y=16+j*h*.12
        pts=[(x,y+7*sin(x*.026+j*.66)+3*sin(x*.072+j)) for x in range(8,w-7,3)]
        layer.line(pts,'#405c51',2.3)
        for _ in range(5):
            a=rng.randrange(15,w-58);b=min(w-8,a+rng.randrange(14,48))
            layer.line([(x,y-1+7*sin(x*.026+j*.66)+3*sin(x*.072+j)) for x in range(a,b,3)],'#617768',.8)
    clip(c,layer,shape)


def cavern(c,kind='rear'):
    w,h=c.size; rng=Random(31 if kind=='rear' else 57)
    pal=FAR if kind=='rear' else STONE
    if kind=='rear':
        # A continuous silhouette with an open central hall below the crown.
        pts=[(7,7),(w-7,7),(w-7,h-7)]+curve([(w*.80,h-7),(w*.76,h*.56),(w*.68,h*.39),(w*.57,h*.29),(w*.43,h*.31),(w*.32,h*.38),(w*.24,h*.54),(w*.20,h-7)])+[(7,h-7)]
    else:
        pts=[(7,7),(w-7,7)]+curve([(w-7,h*.40),(w*.86,h*.32),(w*.75,h*.24),(w*.62,h*.25),(w*.5,h*.19),(w*.37,h*.25),(w*.24,h*.24),(w*.12,h*.36),(7,h*.48)])
    c.poly(pts,pal[0],None)
    d=Canvas(c.size,super_scale=c.s)
    for k in range(8):
        y=10+k*h/7+rng.uniform(-9,9)
        d.line([(x,y+7*sin(x*.025+k*.8)+3*sin(x*.083)) for x in range(5,w-4,4)],pal[1],2.7)
        # Short discontinuous accents leave large quiet areas.
        for j in range(4):
            start=rng.randrange(12,w-65); end=min(w-8,start+rng.randrange(20,60))
            d.line([(x,y-1+7*sin(x*.025+k*.8)+3*sin(x*.083)) for x in range(start,end,3)],pal[2],.7)
    for _ in range(w*h//650):
        x=rng.uniform(8,w-8);y=rng.uniform(8,h-8)
        d.disk((x,y),rng.uniform(.5,1.7),pal[1],None)
    clip(c,d,pts)
    c.line(pts,pal[0],1.2,True)


def curtain(c,role='near'):
    w,h=c.size; rng=Random(671 if role=='near' else 6711)
    pal=NEAR if role=='near' else FAR
    for side in (-1,1):
        n=10 if role=='near' else 17
        for j in range(n):
            u=j/max(1,n-1)
            x=w/2+side*(w*.19+u*w*.265)+rng.uniform(-6,6)
            x=max(15,min(w-15,x));y=12+rng.uniform(0,9)
            length=rng.uniform(h*.16,h*(.64 if role=='near' else .82))*(.55+u*.45)
            bend=rng.uniform(-45,45)
            end=max(13,min(w-13,x+bend))
            mid=max(13,min(w-13,x-bend*.25))
            pts=curve([(x,y),(mid,y+length*.28),(end-bend*.28,y+length*.65),(end,y+length)])
            line2(c,pts,rng.uniform(1.25,3.5) if role=='near' else rng.uniform(.85,2.5),pal if j%4 else CHEESE)


def hanging_tangle(c):
    """An irregular asymmetric group of loose cooked noodles, flat in XY."""
    w,h=c.size; rng=Random(884)
    for j in range(18):
        x=rng.uniform(w*.12,w*.63); y=rng.uniform(13,24)
        length=rng.uniform(h*.21,h*.86); end=rng.uniform(w*.12,w*.82)
        a=rng.uniform(w*.11,w*.84); b=rng.uniform(w*.12,w*.78)
        pts=curve([(x,y),(a,y+length*.24),(b,y+length*.55),(end,y+length)])
        line2(c,pts,rng.uniform(1.8,4.5),NEAR if j%4 else PASTA)
    for j in range(4):
        x=25+j*11
        pts=curve([(x,16),(x+24,47),(x+68,58),(x+81,41),(x+61,26)])
        line2(c,pts,2.0+j*.18,PASTA)


def root_fringe(c):
    """Small separated clusters of dangling pasta rooted at a common edge."""
    w,h=c.size; rng=Random(900)
    for center in (w*.18,w*.42,w*.72,w*.84):
        for k in range(rng.randrange(3,6)):
            x=center+rng.uniform(-12,12); length=rng.uniform(h*.23,h*.66)
            dx=rng.uniform(-12,12)
            end=max(10,min(w-10,x+dx))
            pts=curve([(x,12),(x+dx*.25,12+length*.25),(end-dx*.15,12+length*.70),(end,12+length)])
            line2(c,pts,rng.uniform(1.35,3.0),NEAR if k%3 else PASTA)
        x=center-5
        pts=curve([(x,14),(x-5,28),(x+8,35),(x+15,26),(x+10,16)])
        line2(c,pts,1.9,PASTA)


def recess(c):
    """Distant shadowed opening as a flat silhouette, not a painted tunnel."""
    w,h=c.size; x=w/2; b=h-8
    edge=[(w*.07,b),(w*.09,h*.53),(w*.16,h*.31),(w*.27,h*.16),(w*.43,h*.09),(w*.55,h*.07),(w*.74,h*.18),(w*.88,h*.43),(w*.93,b)]
    contour=curve(edge)
    c.poly(contour+[(w*.93,b),(w*.07,b)],'#223d3e',None)
    c.line(contour,'#47645a',2)
    # Vertical fractures remain wholly in the frontal surface.
    for j in range(4):
        t=w*(.15+.23*j); y=h*.60+(j%2)*h*.09
        c.line([(t,y),(t+5,y+10),(t+1,y+19)],'#36564e',1.4)


def buttress(c):
    """Asymmetric cavern edge card with eroded layers and open right side."""
    w,h=c.size; rng=Random(112)
    side=[(10,10),(w*.78,10),(w*.69,h*.16),(w*.59,h*.24),(w*.66,h*.35),(w*.49,h*.49),(w*.55,h*.58),(w*.36,h*.72),(w*.44,h*.83),(w*.32,h-8),(10,h-8)]
    c.poly(side,'#304a43',None)
    d=Canvas(c.size,super_scale=c.s)
    for k in range(12):
        y=12+k*(h-24)/12; phase=rng.uniform(0,6)
        pts=[(x,y+4*sin(x*.04+phase)+2*sin(x*.13+k)) for x in range(8,w-7,3)]
        d.line(pts,'#405d50',3.2)
        d.line([(x,yy-1) for x,yy in pts],'#587264',.9)
    clip(c,d,side)


def water_bank(c,front=False):
    w,h=c.size; y=18; bottom=h-7; rng=Random(7)
    pts=[(x,y+2.5*sin(x*.05)+1.5*sin(x*.19)) for x in range(7,w-6,3)]
    if pts[-1][0]!=w-7:pts.append((w-7,y))
    shape=pts+[(w-7,bottom),(7,bottom)]
    c.poly(shape,'#477f7d' if front else '#527f78',None)
    d=Canvas(c.size,super_scale=c.s)
    d.line(pts,'#a4d3b8',2.0)
    for _ in range(54):
        x=rng.uniform(10,w-15); yy=rng.uniform(y+3,bottom-4);l=rng.uniform(4,28)
        d.line([(x,yy),(min(w-8,x+l),yy)],rng.choice(('#61958b','#6b9f91','#78aa97')),rng.uniform(.5,1.1))
    for _ in range(20):
        x=rng.uniform(10,w-10); yy=y+rng.uniform(-1,4);r=rng.uniform(.75,2.4)
        d.disk((x,yy),r,'#b6ddbb',None)
    clip(c,d,shape)


# Sugar crystals have cut-out silhouettes and a single frontal field of
# material color. No central prism ridge, offset top polygon or side plane.
SUGAR_FLAT=('#9f8e77','#d8c6a6','#f2e0bd','#fff6df')
MINT_FLAT=('#528e86','#8bc5b5','#c1edda','#eaffed')
AMBER_FLAT=('#a77743','#dba66a','#f4d391','#fff0c2')
ROSE_FLAT=('#986b82','#d09eaf','#edc1cc','#ffe4e6')


def sugar_shard(c,x,y,r,h,tilt,pal,seed):
    rng=Random(seed)
    def at(u,v):
        return (x+u*r+tilt*(1-v),y-h*(1-v))
    # Flat broken facets are represented by perimeter notches only.
    shape=[at(-.92,1),at(-1,.72),at(-.88,.31),at(-.65,.16),
           at(.02,0),at(.79,.19),at(.91,.48),at(.82,.58),at(.97,.65),at(.94,1)]
    c.poly(shape,pal[1],None)
    d=Canvas(c.size,super_scale=c.s)
    # Quiet, diffuse material field. There are no color bands or separate
    # lit side faces. The stippled sugar grain remains legible at small scale.
    light=ImageColor.getrgb(pal[2]); base=ImageColor.getrgb(pal[1])
    def material(t):return tuple(round(a+(b-a)*t) for a,b in zip(light,base))
    xmin=max(0,math_floor(min(xx for xx,yy in shape))-2)
    xmax=min(c.size[0]-1,math_ceil(max(xx for xx,yy in shape))+2)
    for row in range(max(0,math_floor(y-h)-1),min(c.size[1],math_ceil(y)+2)):
        v=max(0,min(1,(row-(y-h))/h))
        d.line([(xmin,row),(xmax,row)],material(.13+.32*v+.06*sin(v*6)),1.35)
    for j in range(max(10,round(r*h/15))):
        u=rng.uniform(-.93,.93);v=rng.uniform(.05,.99);cx,cy=at(u,v)
        rad=rng.uniform(.23,.85)
        shade=rng.choice((material(.66),material(.48),pal[3],pal[3],pal[3]))
        if j%8==0:
            d.poly([(cx-rad,cy),(cx,cy-rad*1.3),(cx+rad,cy),(cx,cy+rad)],shade,None)
        else:
            d.disk((cx,cy),rad,shade,None)
    # Isolated chips and fracture lines, never a tip-to-base interior edge.
    for j in range(4):
        u=rng.uniform(-.61,.44);v=rng.uniform(.21,.91)
        xx,yy=at(u,v);length=rng.uniform(1.8,4.7)
        d.line([(xx-length,yy+1),(xx,yy-.7),(xx+length*.6,yy+.2)],pal[3],.65)
    clip(c,d,shape)
    c.line(shape,pal[0],.65,True)
    c.line([at(-.73,.29),at(-.55,.17),at(.02,.032),at(.63,.19)],pal[3],1.05)
    c.line([at(.77,.69),at(.76,.88)],pal[2],.75)


def flat_sugar_cluster(c,pal=SUGAR_FLAT,large=True,hanging=False):
    w,h=c.size; b=h-10
    # Distinctly sized, leaning, individually readable sugar formations.
    layout=[(-.23,.65,.085,-.11),(.25,.72,.095,.09),(.015,.91,.115,.03),
            (-.34,.38,.070,-.085),(.36,.43,.073,.055),(-.105,.40,.072,-.045),(.145,.48,.075,.055)]
    d=Canvas(c.size,super_scale=c.s) if hanging else c
    for i,(dx,hh,rr,lean) in enumerate(layout):
        height=(h-20)*hh*(1 if large else .91)
        yy=b-(3 if i<3 else 0)
        sugar_shard(d,w*(.5+dx),yy,w*rr,height,w*lean,pal,71+i)
    rng=Random(32)
    for i in range(23):
        x=rng.uniform(w*.12,w*.89); y=b-rng.uniform(.5,7);r=rng.uniform(1.2,3.4)
        d.poly([(x-r,y),(x-r*.65,y-r*.7),(x+r*.15,y-r),(x+r,y-r*.2),(x+r*.55,y+1),(x-r*.5,y+1)],rng.choice(pal[1:]),pal[0],.55)
    if hanging:
        c.image.alpha_composite(d.image.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def flat_sugar_geode(c):
    """An exposed flat cut section, not a perspective tunnel."""
    w,h=c.size;cx=w*.5;cy=h*.54
    rng=Random(73)
    def ring(rx,ry,phase):
        return [(cx+(rx+3*sin(i*.83+phase))*cos(2*pi*i/72),cy+(ry+2*sin(i*.66+phase))*sin(2*pi*i/72)) for i in range(72)]
    outer=ring(w*.44,h*.395,1.4);mid=ring(w*.36,h*.32,1.2);inner=ring(w*.29,h*.255,1.)
    c.poly(outer,'#7e9584','#4a6761',1.2)
    c.poly(mid,'#d9c4a2','#a89979',1.2)
    c.poly(inner,'#426a68','#c8ead4',1.5)
    # Bright crystals grow from the visible cut perimeter, with a dark open
    # central silhouette. All shards use the same head-on drawing helper.
    d=Canvas(c.size,super_scale=c.s)
    for i,dx in enumerate((-.21,-.12,-.02,.10,.21)):
        height=h*rng.uniform(.17,.36)
        sugar_shard(d,cx+w*dx,cy+h*.24,w*rng.uniform(.034,.059),height,w*dx*.25,MINT_FLAT,91+i)
    clip(c,d,inner)
    # Crystalline grains in the pale rind, clipped away from the inner field.
    d=Canvas(c.size,super_scale=c.s)
    for i in range(100):
        t=rng.uniform(0,2*pi); u=rng.uniform(.34,.41)
        x=cx+w*u*cos(t); y=cy+h*(u-.035)*sin(t)
        d.disk((x,y),rng.uniform(.4,1.5),rng.choice(('#d7c8a7','#f1e2c2','#aebd9d')),None)
    clip(c,d,outer)


def flat_bubble(c,x,y,r,pal=(195,235,218)):
    c.disk((x,y),r,(*pal,25),(*pal,185),max(.55,r*.13))
    c.line(arc(x,y,r*.73,r*.73,pi*1.06,pi*1.58,12),(244,255,229,225),max(.45,r*.12))
    if r>=3:c.disk((x-r*.18,y-r*.42),max(.4,r*.1),(255,255,243,235),None)


def foam_crest(c):
    """A sparse, independently placeable lip registered to the front water card."""
    w,h=c.size;rng=Random(441)
    def waterline(x):return 18+2.5*sin(x*.05)+1.5*sin(x*.19)
    for left,right in ((16,83),(110,151),(216,299),(342,389),(446,535),(567,w-17)):
        path=[(x,waterline(x)+rng.uniform(-.45,.65)) for x in range(left,right,2)]
        c.line(path,(174,216,195,180),1.5)
        # Tight uneven foam cells hug the lip rather than floating in rows.
        for j in range(max(3,(right-left)//6)):
            x=rng.uniform(left+2,right-2); y=waterline(x)+rng.uniform(-1.8,4.5)
            r=rng.uniform(.95,3.5)
            c.disk((x,y),r,rng.choice(('#b4d9c0','#d5ead1','#a1c8b2')),None)
            c.disk((x-r*.24,y-r*.30),r*.35,'#eff6dd',None)
        for j in range(max(1,(right-left)//26)):
            x=rng.uniform(left+5,right-5);r=rng.uniform(1.2,3.4)
            flat_bubble(c,x,waterline(x)-r-rng.uniform(1,5),r)


def foam_patch(c):
    w,h=c.size;rng=Random(17);b=h-12
    for group,(center,span) in enumerate(((w*.20,w*.25),(w*.51,w*.36),(w*.80,w*.26))):
        for i in range(19):
            x=center+rng.uniform(-span/2,span/2);u=(x-center)/(span/2)
            y=b-rng.uniform(1,11)*(1-u*u);r=rng.uniform(1.1,4.3)
            r=min(r,h-7-y,x-5,w-5-x)
            if r<=.3:continue
            c.disk((x,y),r,rng.choice(('#bad7bf','#d9ecd3','#a1c8b1')),None)
            c.disk((x-r*.23,y-r*.23),r*.31,'#f4f9e1',None)
        for i in range(4):
            x=center+rng.uniform(-span*.29,span*.29);r=rng.uniform(1.1,3.8)
            flat_bubble(c,x,b-rng.uniform(14,34),r)


def soda_bubble_cluster(c):
    w,h=c.size;rng=Random(819)
    # Several separated plumes, with larger bubbles near the bottom.
    for center,height in ((w*.28,h*.62),(w*.62,h*.88),(w*.77,h*.42)):
        for j in range(12):
            f=rng.uniform(.03,1);y=h-10-height*f
            x=center+sin(f*6+center)*w*.055+rng.uniform(-w*.055,w*.055)
            flat_bubble(c,x,y,rng.uniform(1.2,4.8)*(1-f*.35))
    # A few opaque pinpricks guarantee the ordinary sheet contract while the
    # rest of the plume has translucent interiors and rims.
    for x,y in ((w*.62,h*.48),(w*.28,h*.72),(w*.77,h*.81)):
        c.disk((x,y),.75,'#e7f3d7',None)


@lru_cache(maxsize=128)
def _frame(size,draw):
    c=Canvas(size,super_scale=3)
    draw(c)
    im=c.finish()
    bounds=im.getbbox()
    if not bounds or min(bounds[:2])<=0 or bounds[2]>=size[0] or bounds[3]>=size[1]:
        raise ValueError(f'Flat elevation clipped: {draw} {bounds} in {size}')
    return im


@dataclass(frozen=True)
class FlatPropArt(PropArt):
    painter: Callable | None = None

    def preview_frame(self, density):
        """Repaint in logical units. Do not change the publication frame size."""
        if type(density) is not int or density not in (1,2,3):
            raise ValueError('Flat preview density must be 1, 2 or 3')
        if density==1:
            return self.assemble()
        c=Canvas(self.size,super_scale=2*density)
        self.painter(c)
        im=c.image.resize(tuple(n*density for n in self.size),Image.Resampling.LANCZOS)
        bounds=im.getbbox()
        if not bounds or min(bounds[:2])<=0 or bounds[2]>=im.width or bounds[3]>=im.height:
            raise ValueError('Dense flat elevation clipped')
        return im


def flat_art(size,draw,material='food'):
    return FlatPropArt(size,lambda:(_frame(size,draw),),material,painter=draw)


# Existing IDs and frame sizes stay stable. This table specifies only replacements.
REVISIONS={
 'noodle_terrain_sugar_crystal_cluster':flat_sugar_cluster,
 'noodle_terrain_mint_sugar_cluster':partial(flat_sugar_cluster,pal=MINT_FLAT),
 'noodle_terrain_amber_sugar_cluster':partial(flat_sugar_cluster,pal=AMBER_FLAT,large=False),
 'noodle_terrain_rose_sugar_cluster':partial(flat_sugar_cluster,pal=ROSE_FLAT,large=False),
 'noodle_terrain_hanging_sugar_crystals':partial(flat_sugar_cluster,pal=MINT_FLAT,hanging=True),
 'noodle_terrain_sugar_geode':flat_sugar_geode,
 'noodle_terrain_soda_foam_bank':foam_patch,
 'noodle_terrain_white_lasagna_cliff':partial(lasagna,kind='cliff'),
 'noodle_terrain_white_lasagna_ledge':partial(lasagna,kind='ledge'),
 'noodle_terrain_cracker_ledge':cracker,
 'noodle_terrain_natural_macaroni_arch':archway,
 'noodle_terrain_grand_gateway':partial(archway,kind='gateway'),
 'noodle_terrain_spiral_column':partial(column,spiral=True),
 'noodle_terrain_soda_spring_terraces':soda,
 'noodle_terrain_soda_cascade':partial(soda,kind='cascade'),
 'noodle_terrain_soda_vent_quiet':partial(soda,kind='vent',active=False),
 'noodle_terrain_soda_vent_fizzing':partial(soda,kind='vent',active=True),
 'noodle_temple_lasagna_platform':partial(lasagna,kind='platform'),
 'noodle_temple_lasagna_staircase':partial(lasagna,kind='stairs'),
 'noodle_temple_macaroni_archway':partial(archway,kind='temple'),
 'noodle_temple_column':column,
 'noodle_temple_wall_lantern':lantern,
 'noodle_temple_spaghetti_bridge':bridge_full,
 'noodle_temple_spaghetti_bridge_deck':partial(bridge_full,deck_only=True),
 'noodle_layer_bridge_rear':partial(bridge_piece,role='rear'),
 'noodle_layer_bridge_middle':partial(bridge_piece,role='deck'),
 'noodle_layer_bridge_front':partial(bridge_piece,role='front'),
 'noodle_flora_spaghetti_willow':willow,
}


def revise(art):
    """Replace a source module's affected entries without changing its registry."""
    for name, spec in tuple(art.items()):
        if name in REVISIONS:
            art[name]=flat_art(spec.size,REVISIONS[name],spec.material)
