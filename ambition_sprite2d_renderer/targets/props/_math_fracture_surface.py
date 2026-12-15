"""Deterministic frontal rock textures and fractured elevation contours."""
from math import hypot, sin
from random import Random

from PIL import ImageColor
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import clipped, contour_mask


def mix(a, b, t):
    a, b = ImageColor.getrgb(a) if isinstance(a, str) else a, ImageColor.getrgb(b) if isinstance(b, str) else b
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def chipped_contour(points, seed, amplitude=6, preserve=(), inward=False):
    """Subdivide the large edges. Keep exact endpoints and selected edges.

    The main angles stay visible. The shorter facets break up the edge.
    """
    rng = Random(seed)
    result = []
    # Positive area in image coordinates means the interior is on the right.
    clockwise = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1])) > 0
    for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        result.append(a)
        dx,dy = b[0]-a[0],b[1]-a[1]
        length = hypot(dx,dy)
        if i in preserve or length < 15:
            continue
        nx,ny = -dy/length,dx/length
        if not clockwise:
            nx,ny = -nx,-ny
        # Use a few large fracture offsets, with smaller angular chips on
        # the connecting segments. The amplitude tapers at vertices.
        n = max(2, min(26, int(length/18)))
        for j in range(1,n):
            t=(j+rng.uniform(-.28,.28))/n
            amp=min(amplitude,length*.12)*min(1,4*t,4*(1-t))
            offset=amp*rng.uniform(.10,.95) if inward else amp*rng.uniform(-.82,1)
            x,y=a[0]+dx*t+nx*offset,a[1]+dy*t+ny*offset
            result.append((x,y))
            if j%3==1 and j<n-1:
                t2=t+rng.uniform(.16,.32)/n
                chip=offset+amp*rng.uniform(.35,.70)
                result.append((a[0]+dx*t2+nx*chip,a[1]+dy*t2+ny*chip))
    return result


def fracture_face(c, outline, colors, seed, *, step=38, origin=(0,0), edge=True):
    """Paint connected fine rock facets, local fault lines and mineral grains.

    The art is one opaque XY elevation. The texture grid is fixed to origin
    so adjacent terrain cards can use a common field.
    """
    dark, base, mid, light = colors[:4]
    low=min(x for x,y in outline); high=max(x for x,y in outline)
    top=min(y for x,y in outline); bottom=max(y for x,y in outline)
    ox,oy=origin
    c.poly(outline,base,None)
    layer=Canvas(c.size,super_scale=c.s)
    def vertex(i,j):
        r=Random(seed+1777*i+3089*j)
        return (i*step-ox+r.uniform(-.33,.33)*step,j*step-oy+r.uniform(-.36,.36)*step)
    i0,i1=int((low+ox)//step)-2,int((high+ox)//step)+2
    j0,j1=int((top+oy)//step)-2,int((bottom+oy)//step)+2
    for i in range(i0,i1):
        for j in range(j0,j1):
            a,b,d,e=vertex(i,j),vertex(i+1,j),vertex(i,j+1),vertex(i+1,j+1)
            r=Random(seed+911*i+2333*j+191)
            shade=mix(base,mid,r.uniform(.06,.63))
            if r.random()<.25: shade=mix(shade,dark,.30)
            shade2=mix(shade, light, r.uniform(.03,.18))
            if (i+j)%2:
                layer.poly([a,b,d],shade,None);layer.poly([b,e,d],shade2,None)
                diag=(b,d)
            else:
                layer.poly([a,b,e],shade,None);layer.poly([a,e,d],shade2,None)
                diag=(a,e)
            if r.random()<.45:
                u,v=diag; q=(u[0]+.58*(v[0]-u[0])+r.uniform(-4,4),u[1]+.58*(v[1]-u[1])+r.uniform(-4,4))
                layer.line([u,q,v],mix(dark,base,.48),r.uniform(.65,1.3))
                if r.random()<.5: layer.line([u,(q[0]+1,q[1]-1)],mix(mid,light,.24),.6)
    # Thin, oblique, interrupted mineral veins. Long bands use natural
    # displacements rather than straight stripes across the whole card.
    for j in range(int((top+oy-(high+ox)*.18)//49)-2,int((bottom+oy-(low+ox)*.18)//49)+3):
        def vein(x):
            xx=x+ox
            return j*49-oy+.18*xx+7*sin(xx/42+.69*j)+3*sin(xx/13+1.7*j)
        rng=Random(seed+3931*j)
        xs=list(range(int(low)-4,int(high)+12,9))
        pts=[(x,vein(x)) for x in xs]
        thickness=rng.uniform(3.2,8.6)
        layer.poly(pts+[(x,y+thickness*(.75+.25*sin(x/17+j))) for x,y in reversed(pts)],
                   mix(dark,base,.70),None)
        for k in range(0,len(pts)-1,4):
            if rng.random()>.30:
                run=pts[k:min(k+rng.randrange(2,5),len(pts))]
                if len(run)>1:
                    layer.line(run,mix(mid,light,.17),rng.uniform(.7,1.4))
    # Coarse mineral chips add a second scale without covering the main
    # geometric facets in pixel noise.
    rng=Random(seed+39)
    for _ in range(max(8,int((high-low)*(bottom-top)/260))):
        x=rng.uniform(low,high);y=rng.uniform(top,bottom)
        w=rng.uniform(1.2,4.5);h=rng.uniform(.8,2.5)
        layer.poly([(x-w,y),(x,y-h),(x+w,y+h*.15),(x+.3*w,y+h)],
                   mix(mid,light,rng.uniform(.10,.55)) if rng.random()<.65 else mix(dark,base,.45),None)
    clipped(c,layer,contour_mask(c,outline))
    if edge:
        c.line(outline+[outline[0]],mix(dark,base,.15),1.2)


def exposed_cap(c, layer, a, b, colors, seed, max_thickness=6):
    """Paint a weathered band inside an exact top edge, not a raised ledge."""
    dark,base,mid,light=colors[:4]
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dy)
    if length<1: return
    nx,ny=-dy/length,dx/length
    rng=Random(seed)
    n=max(2,int(length/7))
    upper=[(a[0]+dx*i/n,a[1]+dy*i/n) for i in range(n+1)]
    lower=[]
    for x,y in upper:
        t=rng.uniform(.40,1)*max_thickness
        lower.append((x+nx*t,y+ny*t))
    layer.poly(upper+lower[::-1],mix(mid,light,.38),None)
    for i in range(n):
        if rng.random()<.36:
            layer.poly([upper[i],upper[i+1],lower[i+1],lower[i]],mix(base,mid,.4),None)
        elif rng.random()<.5:
            layer.line([upper[i],upper[i+1]],mix(mid,light,.65),.75)
    layer.line(lower,mix(dark,base,.56),.8)
