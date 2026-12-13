"""Frontal devotional carving of the existing FSM, not an actor recolor.

Reuse the boss's idle pose, noodle centerlines and anatomical dimensions.
Paint a shallow, layered relief heightfield and shade it as a single piece
of matte stone. All geometry lives in the card plane; the heightfield only
controls the local chisel/bevel shading, not scene geometry or collision.
"""
from math import cos, sin, radians
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..characters import flying_spaghetti_monster_boss as boss


def _geometry():
    """Ordered primitives in the existing boss geometry coordinate frame.

    Select a subset of the forty bell strands to retain legible grooves at
    icon scale. Eye, meatball, stalk and skirt dimensions follow the clean
    idle pose; no sauce, cartoon outlines, glints or attack effects.
    """
    p = boss._pose('idle', 0, 6)
    root, _, _, P = boss._body_transform(p)
    shapes = []
    def noodle(pts, width, height):
        shapes.append(('strand', pts, width, height))
    chains = {}
    for i, tn in enumerate(boss.TENTACLES):
        theta = radians(tn.rim)
        base = P(cos(theta)*boss.BELL_RX*.84, sin(theta)*boss.BELL_SKIRT*.9)
        heading, seg, turns = boss._tentacle_joints(tn, i, p, i == boss.LASH)
        chains[i] = boss._smooth(boss._chain(base, heading, seg, turns))
    for i, tn in enumerate(boss.TENTACLES):
        if not tn.front and i != boss.LASH:
            noodle(chains[i], 9.6, 1.55)
    for i in range(0, 22, 2):
        noodle(boss._swirl((root[0], root[1]-6), i, 0), 9, 1.65)
    eyes = []
    # The same two stalks as the boss, simplified to the clean idle pose.
    for (ax,ay),(bx,by),(cx,cy),side in (
        ((-24,-48),(-62,-96),(-50,-138),-1),
        ((22,-48),(62,-92),(54,-136),1),
    ):
        sway = sin(side)*5
        a = P(ax,ay); d = P(cx+sway,cy)
        b = P(bx+sway*.5,(ay+by)*.5)
        c = P(bx*.7+cx*.3-side*18,by-8)
        pts = []
        for k in range(25):
            t=k/24; u=1-t
            pts.append(tuple(u**3*a[j]+3*u*u*t*b[j]+3*u*t*t*c[j]+t**3*d[j] for j in (0,1)))
        noodle(pts,10,2.1); eyes.append(d)
    for i in range(22,40):
        noodle(boss._swirl((root[0],root[1]-4),i,0),9.2,2.05)
    shapes.extend(('ball',P(x,y),r,4.7) for x,y,r in ((-42,-30,40),(42,-28,42)))
    for a,b,d in (((-96,2),(-40,22),(14,4)),((-16,10),(40,26),(96,0))):
        a,b,d=P(*a),P(*b),P(*d)
        noodle([tuple((1-t)**2*a[j]+2*(1-t)*t*b[j]+t*t*d[j] for j in (0,1)) for t in (k/20 for k in range(21))],9.4,2.5)
    for i,tn in enumerate(boss.TENTACLES):
        if tn.front or i==boss.LASH:
            noodle(chains[i],9.8,2.15)
    shapes.extend(('eye',pt,20,3.5) for pt in eyes)
    return shapes


def paint_fsm_relief(c):
    w,h=c.size; s=c.s
    # Height units are logical pixels. Height values use 1/24 pixel units;
    # this keeps the gradient stable between normal and dense publications.
    H=24
    height=Image.new('L',c.image.size,0)
    mask=Image.new('L',c.image.size,0)
    d=ImageDraw.Draw(height)
    def pix(pts): return [(round(x*s),round(y*s)) for x,y in pts]
    def level(z): return round(z*H)
    def plate(inset,corner,z):
        a=inset;b=w-inset;top=inset;bot=h-inset
        pts=[(a+corner,top),(b-corner,top),(b,top+corner),(b,bot-corner),(b-corner,bot),(a+corner,bot),(a,bot-corner),(a,top+corner)]
        d.polygon(pix(pts),fill=level(z))
        return pts
    border=plate(9,25,1.9)
    ImageDraw.Draw(mask).polygon(pix(border),fill=255)
    # Beveled outer lip, recessed panel, bevel on the inner rim.
    for inset,z in ((10,2.5),(12,3.3),(14,4.0),(16,4.5),(19,4.5),(21,3.4),(23,2.0),(25,1.3)):
        plate(inset,max(8,25-(inset-9)*.58),z)
    ground=1.3
    shapes=_geometry()
    bounds=[]
    for kind,pts,r,z in shapes:
        q=pts if kind=='strand' else [pts]
        radius=r*.5 if kind=='strand' else r
        bounds.extend((x+dx*radius,y+dy*radius) for x,y in q for dx,dy in ((-1,-1),(1,1)))
    x0=min(q[0] for q in bounds);x1=max(q[0] for q in bounds)
    y0=min(q[1] for q in bounds);y1=max(q[1] for q in bounds)
    k=min((w-65)/(x1-x0),(h-60)/(y1-y0))
    def loc(q):return (w/2+(q[0]-(x0+x1)/2)*k,h/2+(q[1]-(y0+y1)/2)*k)
    def line(points,width,z):
        q=pix(points);wid=max(1,round(width*s));rr=wid*.5
        d.line(q,fill=level(z),width=wid,joint='curve')
        for x,y in (q[0],q[-1]):
            d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=level(z))
    def disk(q,rad,z):
        x,y=q;d.ellipse((round((x-rad)*s),round((y-rad)*s),round((x+rad)*s),round((y+rad)*s)),fill=level(z))
    def dome(q,rad,z):
        # Continuous rounded dome, rather than concentric embossed rings.
        # Draw directly into a tight local crop at the current paint density.
        x,y=q; x0=max(0,int((x-rad-1)*s)); y0=max(0,int((y-rad-1)*s))
        x1=min(height.width,int((x+rad+1)*s)+1); y1=min(height.height,int((y+rad+1)*s)+1)
        yy,xx=np.ogrid[y0:y1,x0:x1]
        rr=np.sqrt(((xx/s-x)/rad)**2+((yy/s-y)/rad)**2)
        profile=np.sqrt(np.maximum(0,1-rr*rr))
        surface=np.asarray(height.crop((x0,y0,x1,y1))).copy()
        inside=rr<=1
        surface[inside]=np.rint(H*(ground+z*(.12+.88*profile[inside]))).astype(np.uint8)
        height.paste(Image.fromarray(surface),(x0,y0))
    # Shallow rounded ridges have a narrow foot and wider, nearly flat top.
    # Each successive noodle is incised into the one behind at crossings.
    steps=((1.00,.10),(.86,.43),(.68,.79),(.46,.96),(.24,1.0))
    rng=Random(130)
    for kind,pts,r,z in shapes:
        if kind=='strand':
            path=[loc(q) for q in pts]
            for width,depth in steps:line(path,k*r*width,ground+z*depth)
        else:
            q=loc(pts);rad=k*r
            dome(q,rad,z)
            if kind=='ball':
                # Shallow chisel pits, not separate brown meatball pigments.
                for _ in range(18):
                    theta=rng.random()*6.2831853;rr=rad*.73*rng.random()**.5
                    px=q[0]+rr*cos(theta);py=q[1]+rr*sin(theta)
                    # Cut shallow pits relative to the local dome surface.
                    local=height.getpixel((round(px*s),round(py*s)))/H
                    disk((px,py),rng.uniform(.8,1.5),max(ground+.2,local-rng.uniform(.45,.85)))
            else:
                # Carved iris ring and drilled pupil. No white sclera, black
                # painted iris or specular glint: all surfaces are stone.
                iris=(q[0]+rad*.27,q[1]+rad*.08)
                disk(iris,rad*.49,ground+z*.55)
                disk(iris,rad*.37,ground+z*.78)
                disk(iris,rad*.22,ground+z*.16)
    # Shade the actual height gradients and a short directional occlusion
    # term. The continuous field and figure have identical material color.
    field=np.asarray(height.filter(ImageFilter.GaussianBlur(.48*s)),dtype=np.float32)/H
    gy,gx=np.gradient(field,1/s,1/s)
    norm=np.sqrt(1+gx*gx+gy*gy)
    diffuse=(.72+.48*gx+.50*gy)/norm
    occlusion=np.zeros_like(field)
    for dist,weight in ((1.0,.40),(2.2,.27),(4.0,.12)):
        n=max(1,round(dist*s))
        q=np.pad(field,((n,0),(n,0)),mode='edge')[:field.shape[0],:field.shape[1]]
        occlusion+=weight*np.maximum(0,q-field)
    # A deterministic fine-grained stone texture, constant across the icon.
    noise_rng=np.random.default_rng(184)
    grain=Image.fromarray(noise_rng.integers(0,256,(h,w),dtype=np.uint8)).resize(c.image.size,Image.Resampling.BILINEAR)
    grain=(np.asarray(grain,dtype=np.float32)-127.5)/127.5
    shade=np.clip(.57+.49*diffuse-.25*occlusion+.027*grain,.32,1.20)
    color=np.array((215,188,142),dtype=np.float32)
    rgb=np.clip(shade[...,None]*color,0,255).astype(np.uint8)
    result=Image.fromarray(rgb).convert('RGBA');result.putalpha(mask)
    c.image.alpha_composite(result)
