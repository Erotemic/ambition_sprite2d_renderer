"""Rock, building, and machinery details for the Frontier settlements.

All coordinates use the square background panel. No object in these
paintings is a playable prop. Keep each building and its attachments on
one parallax plane.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops

from ..core.draw import blending_draw
from .artkit import Art, mix, scale, smoothstep
from .parts import HORIZON, haze, solid


class _Paint:
    """Draw colored material faces and composite them as one layer."""

    def __init__(self, art):
        self.art = art
        self.image = Image.new('RGBA', (art.n, art.n))
        self.pen = blending_draw(self.image)

    def poly(self, points, color):
        self.pen.polygon([(x*self.art.n, y*self.art.n) for x, y in points], fill=color)

    def rect(self, x0, y0, x1, y1, color):
        self.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color)

    def line(self, points, width, color):
        self.pen.line([(x*self.art.n,y*self.art.n) for x,y in points],
                      fill=color,width=max(1,round(width*self.art.n)),joint='curve')

    def oval(self, x,y,rx,ry,color):
        n=self.art.n
        self.pen.ellipse(((x-rx)*n,(y-ry)*n,(x+rx)*n,(y+ry)*n),fill=color)

    def put(self, layer, opacity=1., clip=None):
        p=np.asarray(self.image,dtype=np.float32)
        mask=p[:,:,3]/255.
        if clip is not None:
            mask*=clip
        self.art.put(layer,mask,p[:,:,:3],opacity)


def ringed_planet(art: Art, layer, palette, siding=False):
    """Paint the gas giant with separate rear and front ring segments."""
    cx, cy, radius = (.69, .365, .061) if siding else (.72, .37, .065)
    dx = (art.u - cx) / radius
    dy = (art.v - cy) / radius
    # Ring radius in the tilted plane. Draw the back half first.
    angle = -.13
    rx = dx * math.cos(angle) + dy * math.sin(angle)
    ry = -dx * math.sin(angle) + dy * math.cos(angle)
    rr = np.sqrt(rx * rx + (ry / .29) ** 2)
    ring = smoothstep(1.24, 1.31, rr) * smoothstep(2.27, 2.19, rr)
    ring *= 1.0 - .72 * smoothstep(1.78, 1.82, rr) * smoothstep(1.93, 1.88, rr)
    ring *= .80 + .20 * np.sin(rr * 45.0) ** 2
    ring_color = mix(palette['ring'], palette['high'], .19)
    art.put(layer, ring * (ry < 0), ring_color, .80)
    disc = smoothstep(1.0 + 1.0 / (art.n * radius), 1.0 - 1.0 / (art.n * radius),
                      np.sqrt(dx * dx + dy * dy))
    depth = np.sqrt(np.maximum(0.0, 1.0 - dx * dx - dy * dy))
    illumination = np.clip(.43 - dx * .33 - dy * .26 + depth * .46, .05, .98)
    bands = .52 + .30 * np.sin((dy + .13 * dx + .06 * depth) * 13.5)
    bands += .12 * np.sin((dy + .13 * dx) * 33.0)
    tint = np.clip(.60 * illumination + .40 * bands, 0, 1)
    dark = np.asarray(mix(palette['planet_shade'], palette['high'], .30), dtype=np.float32)
    light = np.asarray(mix(palette['planet'], palette['low'], .06), dtype=np.float32)
    face = dark + (light - dark) * tint[:, :, None]
    art.put(layer, disc, face, .96)
    art.put(layer, ring * (ry >= 0), ring_color, .85)
    p = _Paint(art)
    for x,y,r in ((.24,.32,.010),(.34,.40,.006)):
        c = mix(palette['moon'],palette['high'],.25)
        p.oval(x,y,r,r,scale(c,.91))
        p.oval(x-.0015,y-.001,r*.79,r*.83,c)
    p.put(layer,opacity=.88)


def _rock(brush, rng, x, w, top, foot, base, light, dark):
    """A sandstone mesa with cap rock, joints and sloping debris."""
    p = _Paint(brush.art)
    h=foot-top
    # Each profile has a broken cap, not a rectangular top.
    xs=[x-w*.14,x-w*.035,x+w*.025,x+w*.065,x+w*.14,
        x+w*.28,x+w*.44,x+w*.62,x+w*.79,x+w*.9,x+w*.97,x+w*1.12]
    ys=[foot,top+h*.70,top+h*.31,top+h*.13,top+h*.065,
        top+h*.028,top+h*.047,top+h*.012,top+h*.034,top+h*.095,top+h*.66,foot]
    ys[4:9]=[v+rng.uniform(-.012,.012)*h for v in ys[4:9]]
    outline=list(zip(xs,ys))
    silhouette = outline + [(xs[-1],foot+h*.06),(xs[0],foot+h*.06)]
    p.poly(silhouette,base)
    # A set of erosion ribs extends down from actual cap segments.
    for i in range(3,10):
        u,v=outline[i]
        un,vn=outline[i+1]
        toe=u+(u-x-w*.5)*.19
        toe2=un+(un-x-w*.5)*.20
        bend=top+h*rng.uniform(.48,.65)
        face=mix(base,light,rng.uniform(.10,.30)) if i%2 else mix(base,dark,rng.uniform(.11,.31))
        p.poly([(u,v),(un,vn),(toe2,bend),(toe2+w*.025,foot),(toe-w*.015,foot),(toe,bend)],face)
        p.line([(u,v+h*.08),(toe,bend),(toe-w*.015,foot-h*.10)],max(.0008,w*.007),mix(face,dark,.47))
        # Interrupt bedding at each joint.
        for f,th in ((.19,.043),(.39,.024),(.57,.055),(.78,.026)):
            yy=top+h*f + rng.uniform(-.005,.005)*h
            if yy<=max(v,vn):
                continue
            q=(yy-top)/h
            a=u+(toe-u)*q
            b=un+(toe2-un)*q
            p.poly([(a,yy),(b,yy+h*.012),(b+w*.003,yy+h*th),(a-w*.003,yy+h*(th-.008))],mix(face,light,.30))
            p.line([(a,yy+h*th),(b,yy+h*(th+.012))],.0009,mix(face,dark,.27))
    # Talus cones merge into the base of the cliff.
    for i in range(7):
        a=x+w*.04+w*.90*i/6
        spread=w*rng.uniform(.11,.24)
        peak=foot-h*rng.uniform(.08,.20)
        p.poly([(a-spread,foot+h*.02),(a-spread*.32,peak+h*.045),(a,peak),(a+spread*.32,peak+h*.035),(a+spread*.8,foot+h*.02)],mix(base,light,rng.uniform(.10,.35)))
        p.poly([(a,peak),(a+spread*.32,peak+h*.035),(a+spread*.8,foot+h*.02),(a+.006,foot+h*.02)],mix(base,dark,.22))
    p.line(outline[3:10],max(.001,w*.009),mix(base,light,.57))
    # Clip the ribs and debris to the mesa silhouette.
    mask, pen = brush.art.drawing()
    pen.poly(silhouette)
    p.image.putalpha(ImageChops.multiply(p.image.getchannel('A'), mask))
    brush.image.alpha_composite(p.image)


def mesas(art: Art, layer, palette, siding=False):
    """Distinct distant rock formations under the common planetary sky."""
    p=_Paint(art)
    rng=art.rand('eroded mesas')
    air=palette['mid']
    base=mix(palette['mesa'],air,.47 if not siding else .52)
    light=mix(palette['mesa_light'],air,.34)
    dark=mix(palette['mesa_dark'],air,.49)
    if siding:
        forms=[(-.09,.20,.47,.63),(.20,.115,.486,.63),(.39,.23,.447,.63),(.75,.085,.50,.63),(.86,.20,.485,.63)]
    else:
        forms=[(-.095,.40,.44,.65),(.28,.12,.525,.65),(.43,.16,.555,.65),(.63,.39,.475,.65)]
    for x,w,t,b in forms:
        _rock(p,rng,x,w,t,b,base,light,dark)
    p.put(layer)


def gulch(art: Art, palette):
    """The opposite rim and the dry slope below it."""
    land,line=art.ridge('gulch rim',.607,.014,cells=3.,octaves=3,sharp=.28)
    base=mix(palette['mesa'],palette['haze'],.25)
    dark=mix(palette['mesa_dark'],palette['haze'],.22)
    light=mix(palette['mesa_light'],palette['haze'],.28)
    layer=solid(art,land,light,dark,.60,.86,'dry rock',.05)
    p=_Paint(art)
    rng=art.rand('gulch faces')
    def y(x):
        return float(line[min(len(line)-1,max(0,round(x*(len(line)-1))))])
    x=-.02
    while x<1.02:
        w=rng.uniform(.045,.14)
        a,b=y(x),y(x+w)
        foot=rng.uniform(.76,.82)
        color=mix(base,dark,rng.uniform(.05,.38))
        p.poly([(x,a),(x+w,b),(x+w*.95,foot),(x+w*.12,foot+.012)],color)
        p.poly([(x,a),(x+w*.23,a+.005),(x+w*.31,foot),(x+w*.12,foot+.012)],mix(color,light,.42))
        for f in (.12,.31,.48,.71):
            v0=a+(foot-a)*f
            v1=b+(foot-b)*f
            p.poly([(x,v0),(x+w,v1),(x+w,v1+.007),(x,v0+.009)],mix(color,light,.31))
        p.line([(x+w*.90,b+.01),(x+w*.82,foot-.045),(x+w*.95,foot)],.0015,mix(color,dark,.4))
        x+=w
    p.put(layer,clip=land)
    haze(art,layer,palette['haze'],.18)
    art.tint(layer, art.band(.75,.15,1.4), palette['haze'], .16)
    return layer


def _building(p,rng,x,w,foot,h,kind,color):
    """A rear or side elevation with a visible roof and framed windows."""
    top=foot-h
    depth=w*.23
    dark=scale(color,.71)
    light=mix(color,(226,193,149),.31)
    roof=mix(color,(93,96,105),.56)
    p.poly([(x+w,top),(x+w+depth,top-h*.10),(x+w+depth,foot-h*.04),(x+w,foot)],dark)
    p.rect(x,top,x+w,foot,color)
    # The pitched roof remains visible behind a false front.
    p.poly([(x-.006,top+.002),(x+w*.50,top-h*.32),(x+w+depth+.004,top-h*.105),(x+w+depth+.005,top+.003)],scale(roof,1.14))
    p.poly([(x-.006,top+.002),(x+w*.50,top-h*.32),(x+w+.006,top+.002)],roof)
    for i in range(1,7):
        f=i/7
        p.line([(x+w*.50+depth*f,top-h*.32+h*.20*f),(x+w+depth*f,top-h*.10*f)],.0012,scale(roof,.78))
    if kind!='gable':
        cap=top-h*.18
        p.rect(x-.002,cap,x+w+.002,top+h*.012,color)
        p.rect(x-.004,cap-.004,x+w+.004,cap+.005,light)
        if kind=='step':
            p.rect(x+w*.19,cap-h*.10,x+w*.81,cap,color)
            p.rect(x+w*.17,cap-h*.12,x+w*.83,cap-h*.065,light)
        p.rect(x+.005,top+.003,x+w-.005,top+.012,light)
    else:
        p.line([(x-.006,top),(x+w*.50,top-h*.32),(x+w+.006,top)],.003,light)
    # Board siding ends at the framing instead of crossing roof and windows.
    y=top+.015
    while y<foot:
        p.line([(x+.002,y),(x+w-.002,y)],.0012,scale(color,.87))
        p.line([(x+.002,y+.002),(x+w-.002,y+.002)],.0008,mix(color,light,.55))
        y+=.011
    for xx in (x,x+w):
        p.rect(xx-.002,top,xx+.003,foot,light)
    for k in range(2 if w>.105 else 1):
        cx=x+w*(.28+k*.44 if w>.105 else .48)
        wy=top+h*.33
        ww=min(.018,w*.22); wh=h*.37
        p.rect(cx-ww*.65,wy-.004,cx+ww*.65,wy+wh+.005,dark)
        p.rect(cx-ww*.46,wy,cx+ww*.46,wy+wh,mix((66,79,87),color,.24))
        p.poly([(cx-ww*.46,wy),(cx+ww*.46,wy),(cx-ww*.46,wy+wh*.55)],mix((156,184,187),color,.45))
        p.line([(cx,wy),(cx,wy+wh)],.0016,light)
        p.line([(cx-ww*.46,wy+wh*.52),(cx+ww*.46,wy+wh*.52)],.0016,light)
        p.rect(cx-ww*.7,wy+wh,cx+ww*.7,wy+wh+.004,light)
    if rng.random()<.65:
        cx=x+w*.76; ch=h*.27
        p.rect(cx,top-ch-.006,cx+.008,top-ch+h*.28,dark)
        p.rect(cx-.001,top-ch-.009,cx+.009,top-ch-.004,light)


def _tower(p,x,foot,h,color):
    """A timber tower with a staved tank, hoop bands, braces and outlet."""
    w=h*.34; bottom=foot-h*.48; top=foot-h*.83
    dark=scale(color,.67); light=mix(color,(220,188,142),.4)
    for sign in (-1,1):
        a=x+sign*w*.32; b=x+sign*w*.64
        p.line([(a,bottom),(b,foot)],.006,dark)
        p.line([(a-.001,bottom),(b-.001,foot)],.002,light)
    for f in (.03,.49):
        y=bottom+(foot-bottom)*f
        q=bottom+(foot-bottom)*(f+.43)
        p.line([(x-w*.35,y),(x+w*.53,q)],.003,dark)
        p.line([(x+w*.35,y),(x-w*.53,q)],.003,dark)
        p.line([(x-w*.52,q),(x+w*.52,q)],.004,dark)
    p.line([(x-w*.56,bottom+.003),(x+w*.56,bottom+.003)],.008,dark)
    p.oval(x,bottom,w*.5,w*.10,dark)
    p.rect(x-w*.5,top,x+w*.5,bottom,color)
    for j in range(13):
        f=j/13; xx=x-w*.5+w*f
        c=mix(color,light,.54*math.sin(math.pi*f))
        p.rect(xx,top,xx+w/13-.001,bottom,c)
        p.line([(xx,top),(xx,bottom)],.0009,dark)
    for f in (.09,.45,.90):
        y=top+(bottom-top)*f
        p.line([(x-w*.5,y),(x,y+.003),(x+w*.5,y)],.004,(96,100,102))
        p.line([(x-w*.5,y-.001),(x,y+.002),(x+w*.5,y-.001)],.001,(154,151,137))
    p.poly([(x-w*.57,top),(x,top-h*.16),(x+w*.57,top)],dark)
    p.poly([(x-w*.57,top),(x,top-h*.16),(x+w*.14,top)],light)
    p.line([(x+w*.30,bottom),(x+w*.30,foot-.025),(x+w*.52,foot-.025)],.004,(109,119,118))


def _windmill(p,x,foot,h,color):
    """An actual vane wheel and braced lattice tower."""
    w=h*.20; y=foot-h; dark=scale(color,.72); light=mix(color,(205,203,179),.46)
    for s in (-1,1):
        p.line([(x+s*w*.08,y),(x+s*w*.59,foot)],.004,dark)
    for i in range(5):
        f=i/5; g=(i+1)/5
        a=y+f*h; b=y+g*h
        aw=w*(.08+.51*f); bw=w*(.08+.51*g)
        p.line([(x-aw,a),(x+bw,b)],.0026,color)
        p.line([(x+aw,a),(x-bw,b)],.0026,color)
        p.line([(x-bw,b),(x+bw,b)],.0026,dark)
    p.poly([(x,y-.008),(x+.055,y-.017),(x+.067,y+.007),(x,y+.008)],color)
    r=h*.22; ry=r*.84
    for i in range(12):
        a=math.tau*i/12
        def pos(f,off):
            return (x+math.cos(a+off)*r*f,y+math.sin(a+off)*ry*f)
        p.poly([pos(.34,-.10),pos(1.,-.16),pos(1.,.13),pos(.39,.19)],light if i%3 else color)
        p.line([pos(.18,0),pos(.96,0)],.0019,dark)
    p.oval(x,y,r*.19,ry*.19,dark)
    p.oval(x-.001,y-.001,r*.08,ry*.08,light)


def settlement(art: Art,palette,siding=False):
    """The open rail hamlet or the denser spaceport town."""
    rng=art.rand('settlement construction')
    foot=.703 if siding else .727
    land,line=art.ridge('town soil',foot-.004,.006,cells=3.,octaves=2)
    layer=solid(art,land,(180,138,100),(119,90,69),foot-.02,1.,'dry yard',.055)
    p=_Paint(art)
    # Structures are all grounded on the same near plane.
    if siding:
        houses=[(.015,.105,.090,'gable'),(.19,.105,.074,'gable'),(.56,.12,.093,'step'),(.87,.105,.075,'gable')]
        _windmill(p,.435,foot,.235,(110,113,109))
        _tower(p,.81,foot,.18,(152,124,94))
    else:
        houses=[(-.025,.12,.101,'step'),(.135,.13,.119,'flat'),(.30,.09,.078,'gable'),(.44,.145,.104,'step'),(.64,.10,.090,'flat'),(.79,.135,.118,'gable'),(.96,.10,.083,'flat')]
        _tower(p,.73,foot,.235,(134,107,79))
    for x,w,h,kind in houses:
        color=mix((151,114,83),(182,148,109),rng.uniform(.12,.82))
        _building(p,rng,x,w,foot,h,kind,color)
    # Sparse fences and rooted scrub mark the edges of the yards.
    for x0,x1 in ((.32,.41),(.68,.76)) if siding else ((.39,.44),(.925,.97)):
        for y in (foot-.017,foot-.031):
            p.line([(x0,y),(x1,y+.001)],.003,(134,100,75))
        for x in np.linspace(x0,x1,4):
            p.line([(x,foot+.002),(x,foot-.039)],.0035,(117,89,66))
    for _ in range(55):
        x=rng.random(); y=foot+rng.uniform(.005,.047); h=rng.uniform(.003,.009)
        c=mix((115,99,68),(172,144,87),rng.random())
        for dx in (-.6,-.2,.3,.7):
            p.line([(x,y),(x+dx*h,y-h*rng.uniform(.6,1.))],.001,c)
    # Telegraph lines, ceramic insulators, and crossarms remain attached to poles.
    poles=(.10,.37,.64,.91) if siding else (.035,.29,.55,.82,1.08)
    py=foot-(.212 if siding else .236)
    for x in poles:
        p.line([(x,foot),(x,py-.016)],.0044,(105,82,65))
        p.line([(x-.001,foot),(x-.001,py-.016)],.0012,(174,141,101))
        p.rect(x-.016,py-.002,x+.016,py+.003,(119,91,71))
        for dx in (-.012,.012):
            p.oval(x+dx,py-.003,.0026,.0033,(145,156,153))
    for x,z in zip(poles,poles[1:]):
        for offset in (-.012,.012):
            points=[(x+offset+(z-x)*t,py-.004+.020*4*t*(1-t)) for t in np.linspace(0,1,28)]
            p.line(points,.00095,(100,84,74))
    p.put(layer)
    haze(art,layer,palette['haze'],.15)
    return layer


def _freighter(p,x,foot,w,color):
    """A landed cargo craft with a cabin, thruster pods and landing struts."""
    h=w*.36; y=foot-h*.28
    dark=scale(color,.70); light=mix(color,(218,209,181),.52)
    for f in (.14,.49,.79):
        xx=x+w*f
        p.line([(xx,y),(xx-w*.035,foot)],.005,dark)
        p.rect(xx-w*.065,foot-.003,xx+w*.025,foot+.002,dark)
    shape=[(x,y-h*.40),(x+w*.14,y-h*.83),(x+w*.72,y-h*.86),(x+w*.90,y-h*.60),(x+w,y-h*.23),(x+w*.78,y),(x+w*.13,y)]
    p.poly(shape,color)
    p.poly(shape[:4]+[(x+w*.79,y-h*.48),(x+w*.12,y-h*.45)],light)
    p.poly([(x+w*.11,y-h*.16),(x+w*.78,y-h*.15),(x+w,y-h*.23),(x+w*.78,y),(x+w*.13,y)],dark)
    p.poly([(x+w*.60,y-h*.85),(x+w*.66,y-h*1.12),(x+w*.82,y-h*1.03),(x+w*.90,y-h*.60),(x+w*.75,y-h*.69)],color)
    p.poly([(x+w*.68,y-h*1.07),(x+w*.79,y-h*1.00),(x+w*.85,y-h*.78),(x+w*.72,y-h*.83)],(111,139,151))
    for f in (.20,.36,.51):
        xx=x+w*f
        p.rect(xx,y-h*.53,xx+w*.105,y-h*.16,mix(color,dark,.23))
        p.line([(xx,y-h*.49),(xx+w*.10,y-h*.49)],.0015,light)
    p.poly([(x-w*.028,y-h*.45),(x+w*.08,y-h*.48),(x+w*.12,y-h*.17),(x-w*.028,y-h*.14)],dark)
    p.rect(x-w*.032,y-h*.38,x-w*.019,y-h*.19,(146,131,113))


def _gantry(p,x,foot,h,w,color):
    dark=scale(color,.74); light=mix(color,(206,188,157),.40)
    for xx in (x,x+w):
        p.line([(xx,foot),(xx,foot-h)],.0045,dark)
        p.line([(xx-.001,foot),(xx-.001,foot-h)],.0017,light)
    for i in range(6):
        a=foot-h*i/6; b=foot-h*(i+1)/6
        p.line([(x,a),(x+w,b)],.0022,color)
        p.line([(x+w,a),(x,b)],.0022,color)
        p.line([(x,b),(x+w,b)],.0018,dark)
    p.rect(x-.009,foot-h-.006,x+w+.029,foot-h+.003,color)
    p.line([(x+w,foot-h+.006),(x+w+.026,foot-h+.006),(x+w+.026,foot-h+.028)],.0021,dark)


def _plant(p,x,foot,h,w,color):
    """A cracking tower with a cylindrical body and fitted service decks."""
    light=mix(color,(212,199,173),.47); dark=scale(color,.74)
    top=foot-h
    p.rect(x,top,x+w,foot,dark)
    p.rect(x+w*.14,top,x+w*.56,foot,color)
    p.rect(x+w*.15,top,x+w*.33,foot,light)
    p.oval(x+w*.5,top,w*.5,w*.16,color)
    p.rect(x+w*.4,top-.014,x+w*.65,top-.001,dark)
    for f in (.2,.46,.71,.95):
        y=top+h*f
        p.rect(x-w*.25,y,x+w*1.25,y+.004,dark)
        p.line([(x-w*.25,y-.007),(x+w*1.25,y-.007)],.0015,light)
        for t in (-.2,.5,1.2):
            p.line([(x+w*t,y-.007),(x+w*t,y)],.0014,light)
    p.line([(x+w*1.1,foot),(x+w*1.1,top+h*.2)],.0018,dark)


def port(art: Art,palette):
    """A remote cargo yard and refinery, with connected structures."""
    land,_=art.ridge('saddle industrial floor',.625,.006,cells=2.,octaves=2)
    layer=solid(art,land,mix(palette['mesa'],palette['haze'],.49),mix(palette['mesa_dark'],palette['haze'],.56),.625,.86,'port dust',.04)
    p=_Paint(art)
    foot=.630
    steel=mix((115,120,127),palette['haze'],.36)
    _gantry(p,.036,foot,.139,.049,steel)
    _gantry(p,.297,foot,.102,.041,steel)
    _freighter(p,.135,foot,.184,mix((140,151,159),palette['haze'],.25))
    _freighter(p,.355,foot,.101,mix((139,144,152),palette['haze'],.45))
    # Processing towers and flanged pipes share one industrial plane.
    for x,h,w in ((.58,.16,.024),(.661,.137,.026),(.815,.183,.028),(.936,.116,.028)):
        _plant(p,x,foot,h,w,steel)
    for x,w,h in ((.712,.067,.052),(.855,.068,.070)):
        top=foot-h
        p.oval(x+w*.5,top,w*.5,.012,scale(steel,1.17))
        p.rect(x,top,x+w,foot,steel)
        p.rect(x+w*.08,top,x+w*.28,foot,scale(steel,1.11))
        p.rect(x+w*.72,top,x+w,foot,scale(steel,.82))
        p.line([(x,top+.008),(x+w,top+.008)],.002,scale(steel,.73))
    for y in (foot-.038,foot-.063):
        p.line([(.55,y),(.99,y)],.007,scale(steel,.71))
        p.line([(.55,y-.0015),(.99,y-.0015)],.002,scale(steel,1.21))
        for x in (.56,.62,.70,.79,.88,.96):
            p.line([(x,y-.005),(x,y+.005)],.0026,scale(steel,.85))
    for x,h in ((.638,.207),(.906,.235)):
        p.rect(x-.004,foot-h,x+.004,foot,scale(steel,.85))
        p.rect(x-.006,foot-h-.003,x+.006,foot-h+.003,scale(steel,.68))
        p.poly([(x-.003,foot-h-.003),(x-.006,foot-h-.018),(x+.002,foot-h-.032),(x+.006,foot-h-.014),(x+.003,foot-h-.003)],(237,160,78))
        p.poly([(x-.001,foot-h-.003),(x-.002,foot-h-.014),(x+.002,foot-h-.021),(x+.003,foot-h-.004)],(253,212,137))
    p.put(layer)
    for x,h in ((.638,.207),(.906,.235)):
        art.light(layer,art.spot(x,foot-h-.017,.018,2.),palette['flare'],.21)
        art.put(layer,art.spot(x+.025,foot-h-.045,.047,2.,squash=2.5),mix((130,115,106),palette['haze'],.45),.16)
    haze(art,layer,palette['haze'],.12)
    art.tint(layer, art.band(.66,.14,1.4), palette['haze'], .17)
    return layer
