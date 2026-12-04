"""Nonessential farm/warehouse signs for the severing test fixtures.

Lettering is painted once into the board. Every supported cut is supplied
by clipping the same original image, not by swapping in pre-cut sprites.
"""
from functools import partial
import math

from ._district_props import Piece, targets
from ._town_kit import scale
from ._severable_art import ArtLayer, draw_layers, layer_anchors
from .castle_godwin import lettering

WOOD=(139,95,55)
INK=(65,47,34)
LIGHT=(187,138,83)


def wood_face(c,outline,color,tag,vertical=False):
    m=c.mask(lambda p:p.poly(outline)); c.put(m,INK)
    # Inset the worn plank face while preserving its irregular perimeter.
    cx=sum(x for x,y in outline)/len(outline);cy=sum(y for x,y in outline)/len(outline)
    inner=[]
    for x,y in outline:
        dx,dy=cx-x,cy-y; d=math.hypot(dx,dy) or 1.
        inner.append((x+dx/d*.9,y+dy/d*.9))
    f=c.mask(lambda p:p.poly(inner))*m
    c.put(f,color)
    rng=c.rand('wood grain',tag)
    xmin,xmax=min(x for x,y in outline),max(x for x,y in outline)
    ymin,ymax=min(y for x,y in outline),max(y for x,y in outline)
    for i in range(12 if not vertical else 5):
        a=rng.uniform(0,math.tau)
        if vertical:
            x=rng.uniform(xmin+1,xmax-1); pts=[(x+.5*math.sin(y/6+a),y) for y in range(int(ymin),int(ymax)+1,3)]
        else:
            y=rng.uniform(ymin+1,ymax-1); pts=[(x,y+.6*math.sin(x/9+a)) for x in range(int(xmin),int(xmax)+1,3)]
        c.put(f*c.mask(lambda p:p.line(pts,.45)),scale(color,.62 if i%3 else 1.30),.55)
    c.put(f*c.mask(lambda p:p.line(inner[:2],.9)),LIGHT,.70)


def post(c,x,y0,ground):
    wood_face(c,[(x-4,y0+1),(x+3,y0),(x+4,ground),(x-4,ground)],WOOD,('post',x),True)
    c.put(c.mask(lambda p:p.line([(x-2,y0+4),(x-2,ground-2)],.8)),LIGHT,.65)


def board(c,outline,centers,text,cx,top,h,seam):
    wood_face(c,outline,(163,119,74),'board')
    m=c.mask(lambda p:p.poly(outline))
    # Seam, weathered paint, dark end splits, iron nailheads.
    c.put(m*c.mask(lambda p:p.line([(outline[0][0]+1,seam),(max(x for x,y in outline)-1,seam)],.65)),INK,.77)
    lettering(c,text,cx,top,h,(76,49,35),light=(225,186,123))
    for x in centers:
        for y in (top-2,top+h+3):
            c.put(m*c.mask(lambda p:p.ellipse(x,y,1.1)),(58,55,49))
            c.put(m*c.mask(lambda p:p.ellipse(x-.35,y-.4,.42)),(183,171,143))
    for x,y,side in ((outline[0][0]+2,top+h+4,1),(max(x for x,y in outline)-5,top+2,-1)):
        c.put(m*c.mask(lambda p:p.line([(x,y),(x+side*4,y+.4),(x+side*7,y-.2)],.5)),INK,.8)


def sign_parts(_c,*,double=False):
    if double:
        centers=(16.,78.); ground=70.; top=15.; h=10.; cx=47.; text='STORES'; seam=29.
        outline=[(3,7),(90,8),(92,21),(90,37),(3,36),(1,24)]
    else:
        centers=(39.,); ground=76.; top=15.; h=11.; cx=36.; text='HAY'; seam=31.
        outline=[(6,8),(64,8),(83,24),(65,39),(6,38),(3,23)]
    layers=[]
    for i,x in enumerate(centers):
        layers.append(ArtLayer(f'post_{i}',partial(post,x=x,y0=10.,ground=ground),
                               (('root',(x,ground)),(f'joint:post_{i}',(x,31.)))))
    layers.append(ArtLayer('board',partial(board,outline=outline,centers=centers,text=text,cx=cx,top=top,h=h,seam=seam),
                           tuple((f'joint:post_{i}',(x,31.)) for i,x in enumerate(centers))))
    return tuple(layers)


def draw_sign(c, _kit, part=None, *, double=False):
    draw_layers(c, partial(sign_parts, double=double), part)


PIECES = {
    'severable_hay_sign': Piece((0, 0, 86, 76), partial(draw_sign, double=False), px=2,
                               traits=('scenery', 'sign'), sever_parts=2,
                               sever_anchors=layer_anchors(partial(sign_parts, double=False))),
    'severable_stores_sign': Piece((0, 0, 94, 70), partial(draw_sign, double=True), px=2,
                                  traits=('scenery', 'sign'), sever_parts=3,
                                  sever_anchors=layer_anchors(partial(sign_parts, double=True))),
}
TARGETS = targets(PIECES, {})
