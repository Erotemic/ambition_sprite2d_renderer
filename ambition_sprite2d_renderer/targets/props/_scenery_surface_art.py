"""Small-prop surface painting on the existing supersampled Canvas.

A shaded contour is also a mask for its grain and painted details. Material
painters supply the geometry; no texture outside the contour is emitted.
"""
from math import pi, sin
from random import Random

import numpy as np
from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas, mix_color
from ...core.draw import rgba
from ...core.curves import bezier_path, catmull_rom_path


def tint(color, toward, amount):
    return mix_color(rgba(color) if isinstance(color, str) else color,
                     rgba(toward) if isinstance(toward, str) else toward,
                     max(0., min(1., amount)))


def curve(points, *, closed=False):
    return catmull_rom_path(points, closed=closed, steps=10)


def cubic(*points):
    return bezier_path(points, samples=20)


def contour_mask(c, points):
    mask = Canvas(c.size, super_scale=c.s)
    mask.poly(points, (255,255,255,255), None)
    return mask.image.getchannel('A')


def clipped(c, layer, mask):
    layer.image.putalpha(ImageChops.multiply(layer.image.getchannel('A'), mask))
    c.image.alpha_composite(layer.image)


def surface(c, points, colors, *, kind='cloth', seed=0):
    """Palette-based directional lighting and restrained local surface grain.

    Coordinates are in the supplied contour's bounds, not the entire frame.
    Palette stops run from shadow to midtone to highlight. Returned mask is
    useful for clipping later strokes, seams and printed marks.
    """
    mask=contour_mask(c,points)
    x0=min(x for x,y in points);x1=max(x for x,y in points)
    y0=min(y for x,y in points);y1=max(y for x,y in points)
    yy,xx=np.indices((c.image.height,c.image.width), dtype=np.float32)
    u=(xx/c.s-x0)/max(.1,x1-x0)
    v=(yy/c.s-y0)/max(.1,y1-y0)
    if kind=='paper':
        # Warm paper transmits more light in the middle of a broad panel.
        illumination=.15+.72*np.exp(-((u-.38)/.38)**2-((v-.43)/.72)**2)
        amplitude=.022
    elif kind=='metal':
        # Narrow bright reflections against broad darker steel planes.
        illumination=.18+.66*np.exp(-((u-.26)/.20)**2)+.21*np.exp(-((u-.85)/.075)**2)
        illumination-=.06*v
        amplitude=.017
    elif kind=='shell':
        illumination=.25+.68*np.exp(-((u-.31)/.48)**2)-.13*v
        amplitude=.018
    else:
        illumination=.19+.73*np.exp(-((u-.34)/.43)**2)-.11*v
        amplitude=.035
    # Fine fixed-seed grain, plus larger-scale paper / fabric variation.
    rng=np.random.default_rng(seed)
    grain=rng.uniform(-1.,1.,illumination.shape)
    low=np.sin(xx/c.s*1.72+yy/c.s*.91)*np.sin(yy/c.s*1.31-xx/c.s*.40)
    illumination=np.clip(illumination+amplitude*(.45*grain+.55*low),0.,1.)
    palette=np.array([rgba(col) if isinstance(col,str) else col for col in colors],dtype=float)
    result=np.empty((*illumination.shape,4),dtype=np.uint8)
    stops=np.linspace(0,1,len(colors))
    for channel in range(3):
        result[...,channel]=np.round(np.interp(illumination,stops,palette[:,channel])).astype(np.uint8)
    result[...,3]=np.asarray(mask)
    c.image.alpha_composite(Image.fromarray(result))
    return mask


def fold(c, start, control1, control2, end, width, shadow, light=None):
    """A curved tapered fabric crease; not an untapered painted stripe."""
    pts=cubic(start,control1,control2,end)
    left=[];right=[]
    for i,(x,y) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
        dx=b[0]-a[0];dy=b[1]-a[1];length=max(.001,(dx*dx+dy*dy)**.5)
        taper=width*sin(pi*i/(len(pts)-1))**.8
        left.append((x-dy/length*taper*.5,y+dx/length*taper*.5))
        right.append((x+dy/length*taper*.5,y-dx/length*taper*.5))
    c.poly(left+right[::-1],shadow,None)
    if light:
        c.line(left[4:-4],light,.72)
