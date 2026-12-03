"""Reusable abstract forms, all in normalized backdrop panel coordinates.

A mathematical drawing is a decoration, not a statement about the room's
collision geometry. Palettes and placements are kept in the source bindings.
Only the deliberately projected Mobius band uses a spatial surface; the
architectural fragments and folded sheets are drawn in elevation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import Art, RGB, mix, smoothstep
from .outdoors import _lancet

Point = tuple[float, float]


@dataclass(frozen=True)
class Material:
    body: RGB
    light: RGB
    shade: RGB
    joint: RGB
    accent: RGB


def finish(art: Art, c: SceneryCanvas, tag: str):
    layer = c.layer()
    art.grain(layer, tag, .7)
    return layer


def transform(points, x: float, y: float, size: float, angle: float):
    """Rotate a complete local drawing, including its openings and joints."""
    a = math.radians(angle)
    co, si = math.cos(a), math.sin(a)
    return [(x+size*(u*co-v*si), y+size*(u*si+v*co)) for u, v in points]


def geodesic(left: float, right: float, boundary: float, samples: int = 64):
    """Upper half-plane hyperbolic geodesic with two ideal endpoints.

    Panel y points down: the ideal boundary is a horizontal line below the
    drawing. Semicircles are orthogonal to that boundary. This is a geometric
    picture of the model, not a metric used by the game.
    """
    center = (left+right)/2
    r = (right-left)/2
    return [(center-r*math.cos(math.pi*i/samples),
             boundary-r*math.sin(math.pi*i/samples)) for i in range(samples+1)]


def geodesic_sky(art: Art, stops, line_color: RGB, *, boundary=.78,
                 levels=4, extent=(.08,.92)):
    layer = art.opaque(art.ramp(stops))
    img, pen = art.drawing()
    lo, hi = extent
    # A dyadic family of nested ideal arcs, not an arbitrary curved grid.
    for depth in range(levels):
        n = 2**depth
        for i in range(n):
            a = lo+(hi-lo)*i/n
            b = lo+(hi-lo)*(i+1)/n
            pen.line(geodesic(a,b,boundary), .0022 if depth==0 else .0016,
                     205 if depth<2 else 150)
    for x in np.linspace(lo,hi,2**(levels-1)+1):
        pen.ellipse(float(x),boundary,.003)
    # Keep the pattern away from the repeat boundary and the lowest horizon.
    fade = smoothstep(0,.055,art.u)*smoothstep(1,.945,art.u)
    art.tint(layer,art.mask_of(img)*fade,line_color,.88)
    art.grain(layer,'geodesic paper',.85)
    return layer


def fold_sky(art: Art, stops, colors: tuple[RGB,...], *, folds=5, amplitude=.055):
    """Smooth broad bands; no sun, portal, or fixed central landmark."""
    layer = art.opaque(art.ramp(stops))
    # The modulated bands die away near both horizontal shoulders.
    fade = smoothstep(0,.07,art.u)*smoothstep(1,.93,art.u)
    for i in range(folds):
        y = .26 + .45*i/max(1,folds-1)
        curve = y+amplitude*np.sin(math.tau*art.u + i*1.6)
        curve += amplitude*.45*np.sin(math.tau*2*art.u-i*.9)
        d = (art.v-curve)/(.040+.012*(i%2))
        mask = np.exp(-d*d)*fade
        art.tint(layer,mask,colors[i%len(colors)],.42)
        # The narrow light edge follows the same band geometry.
        rim = np.exp(-((d+.78)/.28)**2)*fade
        art.tint(layer,rim,colors[(i+1)%len(colors)],.22)
    art.grain(layer,'fold field',.85)
    return layer


def triangulated_ridge(c: SceneryCanvas, rng, p: Material, *, columns=12,
                       baseline=.64, relief=.18, rows=3):
    """A connected triangulated surface with matching end shoulders."""
    xs = np.linspace(.035,.965,columns+1)
    top = [baseline-relief*math.sin(math.pi*i/columns)**.65 *
           rng.uniform(.20,1.) for i in range(columns+1)]
    top[0]=top[-1]=baseline
    c.rect(0,baseline,1,1,p.body)
    c.poly(list(zip(xs,top))+[(.965,1),(.035,1)],p.body)
    grid = [[(float(x),float(t+(1-t)*j/rows)) for x,t in zip(xs,top)]
            for j in range(rows+1)]
    for j in range(rows):
        for i in range(columns):
            a,b = grid[j][i:i+2]
            d,e = grid[j+1][i:i+2]
            tris = ((a,b,e),(a,e,d)) if (i+j)%2 else ((a,b,d),(b,e,d))
            for k, tri in enumerate(tris):
                target = rng.choice((p.light,p.shade,p.accent))
                color = mix(p.body,target,rng.uniform(.16,.56)/(1+.28*j))
                c.poly(tri,color)
                if j==0:
                    c.line(tri[:2],mix(color,p.light,.25),.0015)
    c.line(list(zip(xs,top)),mix(p.body,p.light,.42),.0022)


def gasket_triangles(vertices: tuple[Point,Point,Point], depth: int):
    """Return the disjoint retained triangles of a Sierpinski gasket."""
    if depth==0:
        return [vertices]
    a,b,c = vertices
    def mid(p,q):
        return ((p[0]+q[0])/2,(p[1]+q[1])/2)
    ab,bc,ca = mid(a,b),mid(b,c),mid(c,a)
    return [child for tri in ((a,ab,ca),(ab,b,bc),(ca,bc,c))
            for child in gasket_triangles(tri,depth-1)]


def gasket(c: SceneryCanvas, x, y, size, angle, p: Material, *, depth=3):
    """Open triangular lattice. Missing triangles are truly transparent."""
    local=((-0.5,.288675),(0.,-.57735),(.5,.288675))
    for i,tri in enumerate(gasket_triangles(local,depth)):
        pts=transform(tri,x,y,size,angle)
        color=mix(p.body,(p.light,p.shade,p.accent)[i%3],.22+(i%4)*.06)
        c.poly(pts,color)
        if size/(2**depth)>.027:
            c.line(pts[:2],mix(color,p.light,.40),.0014)


def broken_slab(c: SceneryCanvas, rng, x, y, size, angle, p: Material,
                *, depth=.35, joints=6):
    """Suspended fractured section of masonry, not a traversable ledge."""
    T=lambda pts: transform(pts,x,y,size,angle)
    bottom=[(-.5+i/8,depth*rng.uniform(.50,.98)) for i in range(9)]
    outline=[(-.5,0),(.5,0),*reversed(bottom)]
    c.poly(T(outline),p.body)
    c.poly(T([(-.5,0),(.5,0),(.5,.047),(-.5,.047)]),p.light)
    for i in range(1,joints):
        u=-.5+i/joints
        v=min(bottom[round(i*8/joints)][1]*.65,depth*.35)
        c.line(T([(u,.047),(u+.018,v*.65),(u-.026,v)]),p.joint,.0017)
    # Faceted faults are attached to the exposed lower edge.
    for i in range(0,8,2):
        a,b=bottom[i],bottom[i+1]
        c.poly(T([a,b,((a[0]+b[0])/2,depth*.25)]),mix(p.body,p.shade,.60))
    c.line(T(outline+[outline[0]]),mix(p.body,p.light,.33),.0018)


def arcade_fragment(c: SceneryCanvas, rng, x, y, size, angle, p: Material,
                    *, bays=3, broken=()):
    """Suspended arcade in local coordinates.

    Reuse the existing pointed arch profile. Paint corresponding wedge
    polygons between outer and inner profiles, so the opening is untouched
    even if another object is present behind it in the same card.
    """
    T=lambda pts: transform(pts,x,y,size,angle)
    span=1/bays
    c.poly(T([(-.5,-.205),(.5,-.205),(.5,-.10),(-.5,-.10)]),p.body)
    c.poly(T([(-.5,-.205),(.5,-.205),(.5,-.178),(-.5,-.178)]),mix(p.body,p.light,.56))
    c.line(T([(-.5,-.205),(.5,-.205)]),p.light,.0028)
    for v in (-.174,-.132):
        c.line(T([(-.5,v),(.5,v)]),p.joint,.0014)
    for i in range(1,bays*2):
        u=-.5+i/(bays*2)
        c.line(T([(u,-.174),(u,-.132)]),p.joint,.0014)
    for i in range(bays):
        cx=-.5+span*(i+.5)
        if i in broken:
            c.poly(T([(cx-span*.43,-.10),(cx+span*.43,-.10),
                      (cx+span*.35,-.025),(cx+span*.15,.025),
                      (cx-span*.12,-.015),(cx-span*.39,.07)]),p.body)
            continue
        inner=_lancet(cx,-.075,.24,span*.32)
        outer=_lancet(cx,-.145,.24,span*.48)
        for j in range(len(inner)-1):
            if j==0 or j==len(inner)-2:
                tone=mix(p.body,p.shade,.48)
            else:
                tone=mix(p.body,p.light,.13+.10*(j%3))
            c.poly(T([outer[j],outer[j+1],inner[j+1],inner[j]]),tone)
        c.line(T(outer[1:-1]),mix(p.body,p.light,.65),.0018)
        for j in range(2,len(inner)-2,3):
            c.line(T([outer[j],inner[j]]),p.joint,.0014)
        for s in (-1,1):
            u=cx+s*span*.40
            c.line(T([(u,.07),(u+s*.007,.19),(u,.24)]),p.joint,.0016)
            for v in (.11,.17,.23):
                c.line(T([(u-span*.05,v),(u+span*.05,v)]),p.joint,.0014)
    # Incomplete footing; break lengths vary without changing the arch form.
    for i in range(bays+1):
        if i>0 and i-1 in broken:
            continue
        u=-.5+i*span
        a,b=max(-.5,u-span*.08),min(.5,u+span*.08)
        c.poly(T([(a,.19),(b,.19),(b,.24),(u,.30+rng.uniform(-.03,.03)),(a,.25)]),p.shade)


def folded_sheet(c: SceneryCanvas, points: list[Point], width: float,
                 p: Material, *, phase=0):
    """A pleated ribbon elevation with a common crease for adjacent facets."""
    a=[(x,y-width*(.35 if (i+phase)%2 else .56)) for i,(x,y) in enumerate(points)]
    b=[(x,y+width*(.56 if (i+phase)%2 else .35)) for i,(x,y) in enumerate(points)]
    for i in range(len(points)-1):
        light=(i+phase)%2==0
        c.poly([a[i],a[i+1],points[i+1],points[i]],mix(p.body,p.light if light else p.shade,.48))
        c.poly([points[i],points[i+1],b[i+1],b[i]],mix(p.body,p.shade if light else p.light,.38))
        c.line([a[i],points[i],b[i]],p.joint,.0015)
    c.line(a,p.light,.002);c.line(b,p.shade,.002)
    c.line(points,mix(p.body,p.light,.3),.0017)


def mobius_point(theta: float, s: float, radius: float):
    """Spatial point on a one-half-twist Mobius band; s is signed width."""
    radial=radius+s*math.cos(theta/2)
    return np.array((radial*math.cos(theta),radial*math.sin(theta),s*math.sin(theta/2)))


def mobius_band(c: SceneryCanvas, x, y, radius, half_width, p: Material,
                *, tilt=56., turn=0., azimuth=0., segments=128):
    """Orthographic projection of the actual parametric strip.

    Segment depth ordering is an illustration approximation, not a general
    surface renderer. Both sides have the same material (the strip has no
    globally distinct front/back). A single boundary follows the half twist.
    """
    t=math.radians(tilt);r=math.radians(turn)
    rotation=np.array(((1.,0.,0.),(0.,math.cos(t),-math.sin(t)),(0.,math.sin(t),math.cos(t))))
    spin=np.array(((math.cos(r),-math.sin(r),0.),(math.sin(r),math.cos(r),0.),(0.,0.,1.)))
    az=math.radians(azimuth)
    around=np.array(((math.cos(az),-math.sin(az),0.),(math.sin(az),math.cos(az),0.),(0.,0.,1.)))
    matrix=spin@rotation@around
    samples=[(matrix@mobius_point(math.tau*i/segments,-half_width,radius),
              matrix@mobius_point(math.tau*i/segments,half_width,radius)) for i in range(segments+1)]
    facets=[]
    for i in range(segments):
        a,b=samples[i];d,e=samples[i+1]
        normal=np.cross(b-a,d-a);norm=np.linalg.norm(normal)
        value=abs(float(normal@np.array((-.31,-.43,.847)))/max(norm,1e-12))
        color=mix(p.body,p.light,.52*value) if value>.45 else mix(p.body,p.shade,.68*(1-value))
        facets.append((float((a[2]+b[2]+d[2]+e[2])/4),[a,b,e,d],color,i))
    def project(q):return (x+float(q[0]),y+float(q[1]))
    for _,face,color,i in sorted(facets,key=lambda f:f[0]):
        pts=[project(q) for q in face]
        c.poly(pts,color)
        # Both rails are parts of the same boundary; they join with reversed
        # endpoints after one revolution. Draw a narrow inlaid edge on the
        # surface, then depth-sort it along with its parent facet.
        for k in (0,1):
            other=1-k
            a,b=face[k],face[3-k]
            aa=a*.88+face[other]*.12
            bb=b*.88+face[3-other]*.12
            c.poly([project(a),project(b),project(bb),project(aa)],mix(color,p.light,.56))
        if i%16==0:
            a,b=face[:2]
            c.line([project(a*.84+b*.16),project(a*.16+b*.84)],mix(color,p.shade,.24),.0013)


def braided_ribbons(c: SceneryCanvas, materials: tuple[Material,...], *,
                    y=.51, amplitude=.095, width=.045, cycles=1.15):
    """Three flowing bands with an alternating local over/under order.

    All crossings are in one depth card. Local overlap patches deliberately
    repaint the upper strand, rather than darken or sever the lower one.
    """
    n=180;count=len(materials)
    ts=np.linspace(0.,1.,n+1)
    xs=.055+.89*ts
    paths=[[(float(x),float(y+amplitude*math.sin(math.tau*(cycles*t+i/count))))
            for t,x in zip(ts,xs)] for i in range(count)]
    widths=width*np.sin(math.pi*ts)**.4
    def strip(i,start,end):
        points=paths[i];p=materials[i]
        a=[(points[j][0],points[j][1]-widths[j]/2) for j in range(start,end+1)]
        b=[(points[j][0],points[j][1]+widths[j]/2) for j in range(start,end+1)]
        c.poly(a+list(reversed(b)),p.body)
        c.poly(a+list(reversed(points[start:end+1])),mix(p.body,p.light,.38))
        c.line(a,p.light,.0021);c.line(b,p.shade,.0021)
    for i in range(count):strip(i,0,n)
    crossings=[]
    for a in range(count):
        for b in range(a+1,count):
            for j in range(1,n):
                old=paths[a][j-1][1]-paths[b][j-1][1]
                new=paths[a][j][1]-paths[b][j][1]
                if old*new<0:crossings.append((j,a,b))
    for k,(j,a,b) in enumerate(sorted(crossings)):
        # Alternating crossing convention; the redraw spans the full overlap.
        over=a if k%2==0 else b
        half=max(4,round(width*n/(.89*1.25)))
        strip(over,max(0,j-half),min(n,j+half))
