"""Authored landscape details shared by the Fantasy parallax scenes.

All geometry is panel-relative, with stable tagged seeds. These are painted
background objects, not collision or room geometry. Keep contrast and detail
size lower than in the playable scenery.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ..core.draw import blending_draw
from .artkit import Art, mix, scale
from .parts import solid, haze


class LandscapeBrush:
    """Paint opaque, overlapping material facets at Art's working resolution.

    Composite once into the floating-point Art layer so hundreds of leaves or
    small rock planes don't each require a full-panel float allocation.
    """
    def __init__(self, art: Art):
        self.art = art
        self.image = Image.new("RGBA", (art.n, art.n))
        self.pen = blending_draw(self.image)

    def polygon(self, points, colour):
        self.pen.polygon([(x * self.art.n, y * self.art.n) for x, y in points], fill=colour)

    def line(self, points, width, colour):
        self.pen.line([(x * self.art.n, y * self.art.n) for x, y in points],
                      fill=colour, width=max(1, round(width * self.art.n)), joint="curve")

    def ellipse(self, x, y, rx, ry, colour):
        self.pen.ellipse(((x-rx)*self.art.n, (y-ry)*self.art.n,
                          (x+rx)*self.art.n, (y+ry)*self.art.n), fill=colour)

    def composite(self, layer, clip=None, opacity=1.0):
        pixels = np.asarray(self.image, dtype=np.float32)
        mask = pixels[:, :, 3] / 255.0
        if clip is not None:
            mask *= clip
        self.art.put(layer, mask, pixels[:, :, :3], opacity)


def _limb(brush, nodes, colour, lit, dark):
    """A continuous tapered branch; nodes are (u, v, radius)."""
    left, right = [], []
    for i, (x, y, r) in enumerate(nodes):
        a, b = nodes[max(0, i-1)], nodes[min(len(nodes)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = max(math.hypot(dx,dy), 1e-8)
        nx, ny = dy/d, -dx/d
        if nx > 0:
            nx, ny = -nx, -ny
        left.append((x+nx*r, y+ny*r))
        right.append((x-nx*r, y-ny*r))
    brush.polygon(left+right[::-1], colour)
    # Split the wood into softly coloured lengthwise planes, not an outline.
    mid = [(a[0]+(b[0]-a[0])*.38, a[1]+(b[1]-a[1])*.38) for a,b in zip(left,right)]
    brush.polygon(left+mid[::-1], lit)
    mid = [(a[0]+(b[0]-a[0])*.73, a[1]+(b[1]-a[1])*.73) for a,b in zip(left,right)]
    brush.polygon(mid+right[::-1], dark)


def _leaf_mass(brush, rng, x, y, rx, ry, colour, light, shade, detail=1):
    """Irregular, interlocking foliage lobes, with small leaf groups on top."""
    phase = rng.uniform(0, math.tau)
    outline = []
    for i in range(44):
        a = i * math.tau / 44
        r = 1 + .085*math.sin(a*7+phase) + .065*math.cos(a*11-phase) + rng.uniform(-.055,.055)
        outline.append((x+rx*r*math.cos(a), y+ry*r*math.sin(a)))
    brush.polygon(outline, shade)
    # Draw the interior lobes as overlapping flattened clusters, leaving a
    # dark margin beneath the crown and an irregular silhouette at the top.
    lobes = []
    for _ in range(16):
        a = rng.uniform(0,math.tau)
        r = math.sqrt(rng.random())*.72
        cx,cy = x+rx*r*math.cos(a), y+ry*r*math.sin(a)
        w,h = rx*rng.uniform(.17,.34),ry*rng.uniform(.23,.40)
        lobes.append((cx,cy,w,h))
    for cx,cy,w,h in sorted(lobes,key=lambda l: -l[1]):
        t = max(0,min(1,.38+(y-cy)/max(ry,.001)*.35+rng.uniform(-.13,.18)))
        c = mix(colour,light,t)
        # Lobed facets, rather than a field of identical circles.
        poly = [(cx+w*math.cos(a*math.tau/13)*(1+rng.uniform(-.15,.12)),
                 cy+h*math.sin(a*math.tau/13)*(1+rng.uniform(-.15,.12))) for a in range(13)]
        brush.polygon(poly,c)
        for _ in range(2*detail):
            tx,ty = cx+rng.uniform(-.5,.5)*w,cy-h*rng.uniform(.12,.65)
            brush.line([(tx-w*.13,ty+h*.07),(tx,ty),(tx+w*.14,ty+h*.02)],max(.00045,h*.11),mix(c,light,.42))


def oak(brush, rng, x, foot, height, width, bark, leaves, detail=1, *, crown_spread=1.):
    """A broadleaf tree with buttress roots and adjustable crown coverage."""
    lean = rng.uniform(-.20,.20)*height
    top = foot-height
    w = width
    bend = rng.uniform(-.08,.08)*height
    centre = [(x,foot,w*1.1),(x+bend*.17,foot-height*.14,w*.69),
              (x+bend*.70+lean*.30,foot-height*.40,w*.60),
              (x+bend*.40+lean*.64,foot-height*.68,w*.34),
              (x+lean,top+height*.05,w*.09)]
    lit, dark = mix(bark,(182,165,124),.23),scale(bark,.76)
    _limb(brush,centre,bark,lit,dark)
    for side in (-1,1):
        root = [(x+side*w*.25,foot-height*.17),(x+side*w*.88,foot-height*.055),
                (x+side*w*2.5,foot+.006),(x+side*w*.24,foot+.007)]
        brush.polygon(root,bark if side<0 else dark)
    def trunk_at(y):
        for (x0,y0,r0),(x1,y1,r1) in zip(centre,centre[1:]):
            if y1<=y<=y0:
                t=(y-y0)/(y1-y0)
                return x0+(x1-x0)*t,r0+(r1-r0)*t
        return centre[-1][0],centre[-1][2]
    clusters = []
    for side in (-1,1):
        # The lower limbs and crown forks have different origins and reach
        # on either side. A real branch attaches to the curved trunk.
        for j in range(2):
            fraction = rng.uniform(.27,.48) if j==0 else rng.uniform(.55,.72)
            y=foot-height*fraction
            bx,br=trunk_at(y)
            reach=height*rng.uniform(.13,.23)*(1-.18*j)
            lift=height*rng.uniform(.10,.22)
            ex,ey=bx+side*reach,y-lift
            b=[(bx,y,br*.70),
               (bx+side*reach*.38,y-lift*.24,br*.43),
               (bx+side*reach*.73,y-lift*.54,br*.20),
               (ex,ey,br*.075)]
            _limb(brush,b,bark,lit,dark)
            tx,ty=ex+side*height*rng.uniform(.015,.055),ey-height*rng.uniform(.04,.09)
            _limb(brush,[(b[2][0],b[2][1],br*.18),(tx,ty,br*.035)],bark,lit,dark)
            clusters.append((ex,ey-height*.018,height*rng.uniform(.075,.13),height*rng.uniform(.045,.075)))
            clusters.append((tx,ty,height*.068,height*.05))
    clusters.append((x+lean,top+height*.05,height*.16,height*.095))
    if detail:
        # Uneven lengthwise bark ridges and a branch knot, each located
        # relative to the local trunk width rather than a global rectangle.
        for j in range(13):
            y=foot-height*rng.uniform(.035,.66)
            end=max(top+height*.11,y-height*rng.uniform(.065,.25))
            t=rng.uniform(-.72,.72)
            pts=[]
            for k in range(7):
                yy=y+(end-y)*k/6;xx,rr=trunk_at(yy)
                pts.append((xx+rr*(t+rng.uniform(-.10,.10)),yy))
            brush.line(pts,max(.0005,w*rng.uniform(.035,.085)),mix(bark,dark,rng.uniform(.30,.80)))
        y=foot-height*rng.uniform(.15,.32);cx,rr=trunk_at(y)
        cx+=rr*.12
        brush.ellipse(cx,y,rr*.29,rr*.70,dark)
        brush.ellipse(cx-rr*.03,y-rr*.045,rr*.18,rr*.46,bark)
        brush.line([(cx-rr*.24,y+rr*.47),(cx-rr*.31,y),(cx-rr*.17,y-rr*.53)],rr*.09,lit)
    for cx,cy,rx,ry in sorted(clusters,key=lambda l:-l[1]):
        _leaf_mass(brush,rng,cx,cy,rx*crown_spread,ry*crown_spread,leaves,mix(leaves,(186,194,130),.27),scale(leaves,.81),detail)


def fir(brush, rng, x, foot, height, colour, detail=True, *, snow=None, snow_cover=.72):
    """A conifer with drooping, staggered boughs, no repeated triangle stack.

    Optional snow follows the upper surfaces of the same boughs; the
    default uncoated geometry and random sequence are unchanged.
    """
    top=foot-height
    lean=rng.uniform(-.05,.05)*height
    brush.line([(x,foot),(x+lean,top)],height*.025,scale(colour,.79))
    for side in (-1,1):
        for j in range(5,-1,-1):
            t=(j+1)/7
            cx=x+lean*(1-t)
            y=top+height*t
            reach=height*(.075+.20*t)*rng.uniform(.80,1.15)
            ex=cx+side*reach
            ey=y+height*rng.uniform(.045,.085)
            points=[(cx,y-height*.10),(cx+side*reach*.49,y-height*.018),(ex,ey),
                    (cx+side*reach*.70,ey-height*.019),(cx+side*reach*.51,ey+height*.028),
                    (cx,y+height*.061)]
            c=mix(colour,scale(colour,1.15),rng.uniform(.05,.8)) if side<0 else scale(colour,rng.uniform(.82,.98))
            brush.polygon(points,c)
            if detail and j%2==0:
                brush.line([(cx,y-height*.075),(cx+side*reach*.53,y+height*.005),(ex,ey)],height*.008,mix(c,colour,.35))
            if snow is not None and snow_cover > 0:
                # Snow clings to each bough's upper surface. The lower lip
                # follows the actual needles with a variable rounded sag,
                # rather than drawing a separate chevron across the tree.
                cover=min(1.,snow_cover)
                def between(a,b,t):
                    return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                tip=between(points[1],points[2],.82+.10*((j+(side>0))%2))
                lower=between(points[0],points[5],.43+.22*cover)
                inner=between(points[1],points[4],.42+.24*cover)
                bend=between(tip,points[4],.32+.20*cover)
                snow_col=mix(snow,colour,.09 if side<0 else .23)
                brush.polygon([points[0],points[1],tip,bend,
                    between(bend,inner,.53),inner,
                    between(inner,lower,.57),lower],snow_col)
                if detail and j%2==0:
                    brush.line([between(points[0],points[1],.27),points[1],
                                between(points[1],tip,.65)],height*.006,mix(snow_col,snow,.45))
    brush.polygon([(x+lean,top),(x+lean-height*.058,top+height*.22),(x+lean+height*.053,top+height*.22)],colour)
    if snow is not None and snow_cover > 0:
        t=min(1.,snow_cover)
        brush.polygon([(x+lean,top),(x+lean-height*.052,top+height*.199),
                       (x+lean-height*.022,top+height*(.12+.075*t)),
                       (x+lean+height*.011,top+height*(.13+.065*t)),
                       (x+lean+height*.045,top+height*.188)],mix(snow,colour,.13))


def woodland_bank(art: Art, *, near: bool, air, light):
    """Two differently spaced stands of trees, undergrowth and woodland floor."""
    rng=art.rand("woodland stand")
    ground,line=art.ridge("woodland floor",.72 if near else .68,.017 if near else .014,cells=4.0,octaves=3)
    leaf=(70,99,63) if near else (117,148,108)
    bark=(89,80,65) if near else (135,143,115)
    layer=solid(art,ground,mix(leaf,bark,.25),scale(leaf,.84),.63,.85,"floor",.065)
    brush=LandscapeBrush(art)
    # Background thickets. Their smaller lobes and paler colours create gaps
    # between silhouettes instead of an opaque green curtain.
    for i in range(22 if near else 32):
        x=(i+rng.uniform(-.35,.35))/(22 if near else 32)
        y=float(line[min(art.n-1,max(0,int(x*art.n)))])
        h=rng.uniform(.025,.065) if near else rng.uniform(.022,.045)
        _leaf_mass(brush,rng,x,y-h*.25,h*1.3,h*.62,mix(leaf,air,.25),mix(leaf,light,.20),mix(leaf,bark,.25),0)
    if near:
        trees=[(-.015,.77,.034),(.185,.65,.027),(.43,.85,.034),(.77,.73,.029),(1.015,.82,.038)]
    else:
        trees=[((i+rng.uniform(.12,.88))/12,rng.uniform(.39,.76),rng.uniform(.008,.015)) for i in range(12)]
    for x,h,w in trees:
        foot=float(line[min(art.n-1,max(0,int(x*art.n)))])+rng.uniform(.002,.015)
        bc=mix(bark,air,rng.uniform(.03,.17));lc=mix(leaf,air,rng.uniform(.04,.19))
        oak(brush,rng,x,foot,h,w,bc,lc,detail=int(near))
    # Ferns and saplings frame the bottom. Do not fill the centre with
    # contrasting details: actors and platforms belong in front of this.
    for _ in range(44 if near else 24):
        x=rng.random(); y=float(line[min(art.n-1,int(x*art.n))])+rng.uniform(.0,.05)
        h=rng.uniform(.012,.035)
        c=mix(leaf,light,rng.uniform(.10,.28))
        for side in (-1,1):
            for j in range(3):
                ex=x+side*h*(.35+j*.30);ey=y-h*(1-.18*j)
                brush.line([(x,y),(x+side*h*.25,y-h*.48),(ex,ey)],h*.075,c)
                brush.polygon([(ex,ey),(ex-side*h*.21,ey+h*.025),(ex-side*h*.10,ey+h*.22)],c)
    brush.composite(layer)
    haze(art,layer,air,.09 if near else .23)
    art.tint(layer,art.band(.72 if near else .68,.15,1.4),air,.30 if near else .35)
    return layer


def country_bank(art: Art, p):
    """Hobford's oak, hedgebank and split-rail fence, behind the play."""
    rng=art.rand("country oak and bank")
    ground,line=art.ridge("bank",.70,.014,cells=4.0,octaves=3)
    layer=solid(art,ground,(88,116,68),(51,77,49),.66,.88,"bank grass",.07)
    brush=LandscapeBrush(art)
    def foot(x):return float(line[min(art.n-1,max(0,int(x*art.n)))])
    for i in range(14):
        x=.33+i*.038;y=foot(x)
        c=(119,115,84)
        brush.polygon([(x-.0035,y),(x+.004,y),(x+.003,y-.061),(x-.003,y-.066)],c)
        brush.line([(x-.002,y-.060),(x-.002,y)],.0015,(155,146,105))
    for i in range(13):
        x=.33+i*.038; xx=x+.038
        for h in (.026,.049):
            y=foot(x)-h;yy=foot(xx)-h
            brush.line([(x,y),(xx,yy)],.0045,(119,111,81))
            brush.line([(x,y-.002),(xx,yy-.002)],.0012,(153,145,106))
    for i in range(13):
        x=.81+i*.019;y=foot(x)-.012
        _leaf_mass(brush,rng,x,y,.022,.021,(67,98,55),(103,134,72),(57,84,49),0)
    oak(brush,rng,.20,foot(.20)+.008,.43,.031,(103,84,63),(73,116,60))
    for _ in range(80):
        x=rng.random(); y=foot(x)+rng.uniform(.003,.028); h=rng.uniform(.006,.018)
        c=mix((66,102,54),(132,155,84),rng.uniform(.1,.7))
        brush.line([(x,y),(x-h*.18,y-h*.65),(x-h*.5,y-h)],.0015,c)
        brush.line([(x,y),(x+h*.22,y-h*.62)],.0012,c)
    brush.composite(layer)
    haze(art,layer,p["low"],.07)
    art.tint(layer,art.band(.75,.13,1.5),p["low"],.17)
    return layer


def field_patches(art, layer, land, line):
    """Boundaries follow the folded slopes, widening toward the foreground."""
    rng=art.rand("enclosed fields")
    brush=LandscapeBrush(art)
    colours=[(146,174,114),(161,181,116),(176,181,119),(132,163,111),(181,183,128)]
    # Nested irregular terraces. Separate plots within each curved contour.
    for row in range(5):
        d0=.009+row*.021+row*row*.002
        d1=.009+(row+1)*.021+(row+1)**2*.002
        xs=[-.02]
        while xs[-1]<1.02:
            xs.append(xs[-1]+rng.uniform(.09,.20))
        def yy(x,d):
            v=float(line[min(art.n-1,max(0,int(x*art.n)))])
            return v+d+.008*math.sin(x*math.tau*2+d*13)
        for a,b in zip(xs,xs[1:]):
            # Slightly slanted sides on the hill; sample the contour so the
            # field borders follow its changing grade.
            shift=rng.uniform(-.026,.026)
            upper=[(a+(b-a)*t/9,yy(a+(b-a)*t/9,d0)) for t in range(10)]
            lower=[(a+shift+(b-a)*t/9,yy(a+shift+(b-a)*t/9,d1)) for t in range(10)]
            c=rng.choice(colours)
            brush.polygon(upper+lower[::-1],c)
            brush.line(upper,.0018,mix(c,(82,119,83),.65))
            brush.line([upper[0],lower[0]],.0017,mix(c,(83,121,83),.65))
            if row>1:
                for k in range(3):
                    fraction=(k+1)/4
                    pts=[(x,yy(x,d0+(d1-d0)*fraction)) for x,_ in upper]
                    brush.line(pts,.0009,mix(c,(121,146,94),.26))
    brush.composite(layer,land,.76)
