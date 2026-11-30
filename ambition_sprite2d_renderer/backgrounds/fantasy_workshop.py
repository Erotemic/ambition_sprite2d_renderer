"""The timber barn interior shared by the workshop and guild rooms.

All coordinates are fractions of the parallax panel. Hardware belongs to
one layer, including its fasteners and supports. It has no gameplay meaning.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ..core.draw import blending_draw
from .artkit import Art, Pen, mix, scale
from .parts import vignette


WOOD = (132, 101, 75)
BEAM = (91, 65, 49)
END = (60, 44, 34)
STEEL = (109, 121, 125)
BRASS = (155, 132, 82)
LIGHT = (232, 221, 184)


def _canvas(art: Art):
    image = Image.new('RGBA', (art.n, art.n))
    return image, Pen(blending_draw(image), art.n)


def _composite(art: Art, layer: np.ndarray, image: Image.Image) -> np.ndarray:
    rgba = np.asarray(image, dtype=np.float32)
    art.put(layer, rgba[:, :, 3] / 255.0, rgba[:, :, :3])
    return layer


def _board(p, rng, x, y, w, h, c, *, vertical=True, grain=4):
    """Draw one board with recessed edges, grain and an occasional knot."""
    p.rect(x, y, x+w, y+h, scale(c, .70))
    b = min(w, h)*.10
    p.rect(x+b, y+b*.6, x+w-b, y+h-b*.6, c)
    p.line([(x+b, y+h-b),(x+b,y+b),(x+w-b,y+b)], max(.0006,b*.34),scale(c,1.17))
    p.line([(x+w-b,y+b),(x+w-b,y+h-b),(x+b,y+h-b)], max(.0006,b*.38),scale(c,.80))
    def at(a, t):
        return (x+w*a,y+h*t) if vertical else (x+w*t,y+h*a)
    for _ in range(grain):
        a = rng.uniform(.20,.80)
        t0 = rng.uniform(.08,.68)
        t1 = min(.95,t0+rng.uniform(.14,.42))
        drift = rng.uniform(.018,.05)
        phase = rng.uniform(0,math.tau)
        pts = [at(a+drift*math.sin(t*13+phase), t)
               for t in (t0+(t1-t0)*i/7 for i in range(8))]
        p.line(pts,.00075,scale(c,rng.uniform(.84,.94)))
    if rng.random() < .38:
        a,t=rng.uniform(.35,.65),rng.uniform(.20,.78)
        cx,cy=at(a,t)
        rx,ry=(w*.12,w*.25) if vertical else (h*.25,h*.12)
        p.ellipse(cx,cy,rx,ry,scale(c,.79))
        p.ellipse(cx-rx*.12,cy+ry*.10,rx*.56,ry*.62,scale(c,.94))
        p.ellipse(cx,cy,rx*.23,ry*.42,scale(c,.72))


def _timber(p, rng, a, b, width, colour=BEAM, *, pegs=True):
    """Draw a beam in its local coordinates with a lit edge and end pegs."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    nx,ny=-dy/length,dx/length
    def q(t,s):
        return (a[0]+dx*t+nx*width*s,a[1]+dy*t+ny*width*s)
    def band(s0,s1,c):
        p.poly([q(0,s0),q(1,s0),q(1,s1),q(0,s1)],c)
    band(-.5,.5,scale(colour,.69))
    band(-.42,.30,colour)
    band(-.44,-.30,scale(colour,1.18))
    band(.30,.45,scale(colour,.79))
    for _ in range(4):
        t0=rng.uniform(.05,.55);t1=min(.95,t0+rng.uniform(.18,.44))
        s=rng.uniform(-.25,.22)
        p.line([q(t0,s),q((t0+t1)*.5,s+rng.uniform(-.04,.04)),q(t1,s)],.00085,scale(colour,.85))
    if pegs:
        for t in (min(.19,width*.70/length),max(.81,1-width*.70/length)):
            x,y=q(t,0)
            p.ellipse(x,y,width*.085,width*.085,END)
            p.ellipse(x-width*.015,y-width*.02,width*.045,width*.045,scale(colour,1.30))


def _wall(art):
    layer=art.opaque(art.ramp([(0,scale(END,.83)),(.35,scale(WOOD,.72)),(.68,WOOD),(1,scale(WOOD,.60))]))
    image,p=_canvas(art)
    rng=art.rand('wall boards')
    x=0.0
    while x<1:
        w=min(1-x,rng.uniform(.027,.048))
        c=scale(WOOD,rng.uniform(.79,1.08))
        _board(p,rng,x,0,w,1,c,grain=8)
        for y in (.32,.67,.94):
            for xx in (x+w*.18,x+w*.82):
                p.ellipse(xx,y,.0014,.0014,scale(c,.56))
        x+=w
    _composite(art,layer,image)
    art.shade(layer,smooth_top(art),.35)
    art.shade(layer,art.band(.99,.42,1.5),.24)
    art.light(layer,art.spot(.63,.49,.48,1.8,1.1),LIGHT,.20)
    art.grain(layer,'timber grain',.7)
    return layer


def smooth_top(art):
    return np.clip((.51-art.v)/.51,0,1)**1.3


def _window(p,rng,x,y,w,h):
    p.rect(x-.009,y-.009,x+w+.012,y+h+.013,END)
    # Recessed panes with a distant field behind the glass.
    p.rect(x,y,x+w,y+h,(154,178,174))
    p.poly([(x,y+h*.60),(x+w*.22,y+h*.48),(x+w*.49,y+h*.64),(x+w*.76,y+h*.45),(x+w,y+h*.57),(x+w,y+h),(x,y+h)],(132,154,123))
    p.poly([(x,y+h*.78),(x+w*.25,y+h*.61),(x+w*.58,y+h*.76),(x+w,y+h*.68),(x+w,y+h),(x,y+h)],(109,134,101))
    # Glass highlights stay inside each pane.
    for a in range(3):
        for b in range(2):
            x0=x+w*a/3;y0=y+h*b/2
            p.poly([(x0+w*.026,y0+h*.05),(x0+w*.11,y0+h*.05),(x0+w*.025,y0+h*.22)],(189,200,181))
    c=(116,88,65)
    for a in range(4):
        xx=x+w*a/3
        _timber(p,rng,(xx,y-.008),(xx,y+h+.008),.009 if a in (1,2) else .015,c,pegs=False)
    for b in range(3):
        yy=y+h*b/2
        _timber(p,rng,(x-.008,yy),(x+w+.008,yy),.010 if b==1 else .016,c,pegs=False)
    _timber(p,rng,(x-.021,y+h+.015),(x+w+.021,y+h+.015),.018,scale(c,1.10),pegs=False)
    # A small centre latch.
    p.rect(x+w*.495,y+h*.47,x+w*.516,y+h*.51,END)
    p.ellipse(x+w*.507,y+h*.485,.004,.004,BRASS)


def _box(p,rng,x,y,w,h,c):
    # A lid, recessed front face, side face and paper stock label.
    p.poly([(x,y),(x+w*.13,y-h*.14),(x+w*1.05,y-h*.14),(x+w,y)],scale(c,1.16))
    p.poly([(x+w,y),(x+w*1.05,y-h*.14),(x+w*1.05,y+h*.87),(x+w,y+h)],scale(c,.75))
    _board(p,rng,x,y,w,h,c,vertical=False,grain=2)
    p.rect(x+w*.35,y+h*.29,x+w*.68,y+h*.57,scale(c,1.34))
    p.line([(x+w*.41,y+h*.40),(x+w*.61,y+h*.40)],.0012,scale(c,.76))
    p.line([(x+w*.41,y+h*.48),(x+w*.56,y+h*.48)],.001,scale(c,.76))


def _shelves(p,rng):
    # Uprights and the boards that carry the stock.
    for x in (.055,.345):
        _timber(p,rng,(x,.385),(x,.655),.014)
    for row,y in enumerate((.455,.540,.625)):
        _timber(p,rng,(.046,y+.008),(.354,y+.008),.016)
        for x in (.070,.330):
            _timber(p,rng,(x,y+.013),(x+(1 if x<.1 else -1)*.025,y+.047),.009,pegs=False)
        x=.073
        for i in range(5):
            w=rng.uniform(.035,.052);h=rng.uniform(.028,.052)
            if row==0 and i==3:
                # Recessed analog meter, with its dial protected by a bezel.
                p.rect(x,y-h,x+w,y,scale(STEEL,.68))
                p.rect(x+.002,y-h+.002,x+w-.002,y-.003,scale(STEEL,.95))
                cx,cy=x+w*.50,y-h*.62
                r=min(w,h)*.28
                p.ellipse(cx,cy,r*1.10,r*1.10,END)
                p.ellipse(cx,cy,r,r,(172,167,138))
                for j in range(5):
                    a=math.radians(205+j*32)
                    p.line([(cx+r*.70*math.cos(a),cy+r*.70*math.sin(a)),(cx+r*.87*math.cos(a),cy+r*.87*math.sin(a))],.00085,END)
                p.line([(cx,cy),(cx+r*.55,cy-r*.49)],.0014,END)
                for f in (.27,.73):
                    p.ellipse(x+w*f,y-h*.17,.0027,.0027,scale(BRASS,.86))
            elif row==1 and i==2:
                # Metal parts tin with a rounded lid and a pull handle.
                p.rect(x,y-h,x+w,y,scale(STEEL,.70))
                p.rect(x+.003,y-h+.004,x+w-.003,y-.004,scale(STEEL,.93))
                p.ellipse(x+w/2,y-h,w/2,.004,scale(STEEL,1.18))
                p.line([(x+w*.36,y-h*.60),(x+w*.36,y-h*.72),(x+w*.64,y-h*.72),(x+w*.64,y-h*.60)],.003,END)
            elif row==1 and i==4:
                # A squat spool of copper wire with both flanges visible.
                c=(144,101,66)
                p.rect(x+w*.14,y-h*.69,x+w*.86,y-h*.10,c)
                for j in range(8):
                    yy=y-h*.13-j*h*.074
                    p.line([(x+w*.15,yy),(x+w*.85,yy-h*.020)],.001,scale(c,1.16 if j%2 else .78))
                p.ellipse(x+w*.50,y-h*.10,w*.48,h*.10,scale(WOOD,.77))
                p.ellipse(x+w*.50,y-h*.70,w*.48,h*.13,scale(WOOD,1.05))
                p.ellipse(x+w*.50,y-h*.70,w*.13,h*.05,END)
            elif row==2 and i==3:
                # Two low glass jars with dark screw-top lids and contents.
                for j in range(2):
                    xx=x+j*w*.51;ww=w*.43;hh=h*(.78+.22*j)
                    p.rect(xx,y-hh,xx+ww,y,scale(STEEL,.72))
                    p.rect(xx+.002,y-hh+.003,xx+ww-.002,y-.003,(139,149,132))
                    p.rect(xx+.003,y-hh*.43,xx+ww-.003,y-.003,(126,112,82))
                    p.line([(xx+.004,y-hh*.84),(xx+.004,y-hh*.14)],.0015,(183,188,157))
                    p.ellipse(xx+ww*.50,y-hh+.001,ww*.53,.003,scale(STEEL,1.14))
            else:
                _box(p,rng,x,y-h,w,h,scale(WOOD,rng.uniform(.95,1.27)))
            x+=w+.005


def _architecture(art):
    layer=art.blank()
    image,p=_canvas(art);rng=art.rand('framing and shelves')
    # Join the rafters, king posts and struts to the same tie beams.
    for x in (.018,.338,.658,.978):
        _timber(p,rng,(x,.355),(x,.700),.025)
    for x in (.178,.498,.818):
        for side in (-1,1):
            _timber(p,rng,(x+side*.16,.357),(x,.232),.023)
            _timber(p,rng,(x,.354),(x+side*.080,.294),.013)
        _timber(p,rng,(x,.236),(x,.356),.018)
        _timber(p,rng,(x-.163,.358),(x+.163,.358),.023)
    _window(p,rng,.505,.399,.154,.151)
    _shelves(p,rng)
    _toolboard(p,art.rand('tool board'))
    _composite(art,layer,image)
    # Low-strength light near the opening, not a bright rectangle.
    art.light(layer,art.spot(.58,.47,.28,1.7),LIGHT,.15)
    return layer


def _toolboard(p,rng):
    x,y,w,h=.689,.400,.226,.218
    p.rect(x-.006,y-.006,x+w+.006,y+h+.006,END)
    _board(p,rng,x,y,w,h,(119,99,77),vertical=False,grain=3)
    for j in range(12):
        for i in range(12):
            p.ellipse(x+.010+i*.0185,y+.012+j*.0175,.0015,.0015,(78,66,53))
    # Hand saw: grip and blade teeth, with its hanging hole at the top.
    sx,sy=.714,.432
    p.poly([(sx,sy),(sx+.017,sy+.004),(sx+.044,sy+.083),(sx+.020,sy+.090)],scale(STEEL,1.18))
    for i in range(10):
        t=i/10
        px=sx+.017+.027*t;py=sy+.004+.079*t
        p.poly([(px,py),(px+.003,py+.004),(px+.003,py-.001)],scale(STEEL,.824))
    p.poly([(sx+.013,sy+.081),(sx+.025,sy+.075),(sx+.042,sy+.098),(sx+.035,sy+.113),(sx+.020,sy+.108)],END)
    p.ellipse(sx+.028,sy+.099,.007,.007,(119,99,77))
    p.ellipse(sx+.004,sy+.009,.003,.003,END)
    # Hammer: steel head seated on a shaped wooden handle.
    cx=.781
    _timber(p,rng,(cx,.449),(cx-.007,.560),.010,scale(WOOD,1.09),pegs=False)
    p.poly([(cx-.020,.433),(cx+.012,.432),(cx+.021,.440),(cx+.021,.454),(cx-.015,.455),(cx-.021,.449)],STEEL)
    p.rect(cx-.023,.435,cx-.017,.454,scale(STEEL,1.22))
    # Open-ended wrench and ring end.
    cx=.829
    p.line([(cx,.452),(cx-.009,.554)],.009,STEEL)
    p.poly([(cx-.012,.433),(cx-.004,.430),(cx-.004,.441),(cx+.004,.441),(cx+.008,.430),(cx+.015,.436),(cx+.010,.452),(cx-.007,.454)],scale(STEEL,1.15))
    p.ellipse(cx-.009,.556,.010,.011,STEEL)
    p.ellipse(cx-.009,.556,.005,.006,(119,99,77))
    # Two screwdrivers and a carpenter's square.
    for i,cx in enumerate((.872,.894)):
        p.line([(cx,.444),(cx,.511)],.004,scale(STEEL,1.1))
        p.ellipse(cx,.525,.006,.018,scale(BRASS,.784+i*.25))
        p.line([(cx-.002,.515),(cx-.002,.536)],.0013,scale(BRASS,1.20))
    p.poly([(.704,.566),(.704,.603),(.760,.603),(.760,.595),(.714,.595),(.714,.566)],scale(STEEL,1.12))
    for i in range(7):
        px=.716+i*.006
        p.line([(px,.595),(px,.599)],.001,END)
    # Cable loop on two hooks at the bottom right.
    for radius in (.018,.015,.012):
        p.ring(.870,.578,radius,.0034,(66,64,57))
    p.line([(.856,.579),(.847,.598),(.851,.606)],.003,(66,64,57))
    for cx in (.860,.881):
        p.ellipse(cx,.561,.003,.003,scale(STEEL,1.1))


def _near(art):
    layer=art.blank();image,p=_canvas(art);rng=art.rand('bench and tools')
    # Low bench face. All hardware stays on this layer so it cannot slide
    # away from its support as the camera moves.
    p.rect(0,.708,1,1,scale(END,1.12))
    for x in (-.01,.24,.49,.74,.99):
        _timber(p,rng,(x,.718),(x,.99),.026,scale(BEAM,.93))
    for x in (.014,.264,.514,.764):
        for y in (.750,.842):
            _board(p,rng,x,y,.217,.073,scale(WOOD,.72),vertical=False,grain=5)
            p.line([(x+.085,y+.034),(x+.085,y+.043),(x+.13,y+.043),(x+.13,y+.034)],.004,END)
            p.line([(x+.085,y+.032),(x+.13,y+.032)],.0017,scale(STEEL,.95))
    _timber(p,rng,(-.01,.708),(1.01,.708),.025,scale(WOOD,.92),pegs=False)
    _composite(art,layer,image)
    art.shade(layer,art.band(.99,.32,1.5),.18)
    return layer


def creator_workshop(layer_key: str, art: Art) -> np.ndarray:
    if layer_key=='sky':
        return _wall(art)
    if layer_key=='far_backplate':
        return _architecture(art)
    if layer_key=='near_background':
        return _near(art)
    layer=art.blank()
    art.put(layer,art.spot(.58,.47,.40,2.1,.9),LIGHT,.09)
    vignette(art,layer,END,.25)
    return layer
