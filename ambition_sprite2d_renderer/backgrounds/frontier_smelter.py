"""Clinker Flats: the works on a terrace above the workers' cottages.

All equipment in the painting is distant scenery, not an interactive machine.
Keep fixtures, pipe runs and their supporting buildings on the same plane.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ..core.draw import blending_draw
from .artkit import Art, Pen, mix, scale
from .parts import HORIZON, cloud_mask, fog, haze, solid


class _Brush:
    """A small coloured-material painter on the existing Art canvas."""

    def __init__(self, art: Art):
        self.art = art
        self.image = Image.new('RGBA', (art.n, art.n))
        self.pen = blending_draw(self.image)

    def poly(self, points, color):
        self.pen.polygon([(x*self.art.n, y*self.art.n) for x,y in points], fill=color)

    def rect(self, x0, y0, x1, y1, color):
        self.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)], color)

    def line(self, points, width, color):
        self.pen.line([(x*self.art.n,y*self.art.n) for x,y in points],
                      width=max(1,round(width*self.art.n)),fill=color,joint='curve')

    def oval(self,x,y,rx,ry,color):
        n=self.art.n
        self.pen.ellipse(((x-rx)*n,(y-ry)*n,(x+rx)*n,(y+ry)*n),fill=color)

    def put(self, layer):
        pixels = np.asarray(self.image,dtype=np.float32)
        self.art.put(layer,pixels[:,:,3]/255.,pixels[:,:,:3])


# Dull iron, oxide, brick and sunlit corrugated metal. Colours are already
# atmospheric: background structures must not look like collision props.
IRON = (105, 91, 88)
EDGE = (159, 136, 116)
DARK = (69, 61, 64)
BRICK = (138, 95, 77)
ROOF = (117, 109, 106)
WALL = (155, 132, 108)
GLASS = (92, 92, 93)


def _pipe(b, pts, diameter, color=IRON):
    """A pipe with a dark edge, one illuminated side and flange unions."""
    b.line(pts,diameter+.003,DARK)
    b.line(pts,diameter,color)
    b.line([(x-.0015,y-.0015) for x,y in pts],diameter*.28,mix(color,EDGE,.55))
    # Flange planes normal to the local run, not decorative unattached dots.
    for i,j in zip(pts[:-1],pts[1:]):
        dx,dy=j[0]-i[0],j[1]-i[1]
        length=math.hypot(dx,dy)
        if length < .025:
            continue
        nx,ny=-dy/length,dx/length
        x,y=i[0]+dx*.55,i[1]+dy*.55
        r=diameter*.73
        b.line([(x+nx*r,y+ny*r),(x-nx*r,y-ny*r)],.003,DARK)
        b.line([(x+nx*r*.9-.001,y+ny*r*.9-.001),(x-nx*r*.9-.001,y-ny*r*.9-.001)],.0015,EDGE)


def _lattice(b, x0, x1, top, foot, panels, width=.005):
    """Two rails, horizontal ties and alternating diagonal tension braces."""
    for x in (x0,x1):
        b.line([(x,top),(x,foot)],width,DARK)
        b.line([(x-.001,top),(x-.001,foot)],width*.28,EDGE)
        b.rect(x-.006,foot-.003,x+.006,foot+.004,IRON)
    for i in range(panels):
        a=top+(foot-top)*i/panels
        c=top+(foot-top)*(i+1)/panels
        b.line([(x0,a),(x1,a)],width*.60,IRON)
        b.line([(x0 if i%2==0 else x1,a),(x1 if i%2==0 else x0,c)],width*.62,IRON)
        for x in (x0,x1):
            b.oval(x,a,.0017,.0017,EDGE)


def _stack(b, x, foot, height, width, rng):
    """Tapered brick chimney, masonry joints, rim and dark open mouth."""
    top=foot-height
    wb=width*.68; wt=width*.43
    b.poly([(x-wb,foot),(x-wt,top),(x+wt,top),(x+wb,foot)],BRICK)
    b.poly([(x+.001,top),(x+wt,top),(x+wb,foot),(x+.003,foot)],scale(BRICK,.76))
    b.poly([(x-wt,top),(x-wt*.56,top),(x-wb*.56,foot),(x-wb,foot)],mix(BRICK,EDGE,.30))
    y=top+.008
    row=0
    while y<foot-.002:
        f=(y-top)/height; w=wt+(wb-wt)*f
        b.line([(x-w+.001,y),(x+w-.001,y)],.0009,scale(BRICK,.76))
        if row%3==0:
            seam=x+rng.uniform(-.55,.55)*w
            b.line([(seam,y),(seam,y+.006)],.0008,scale(BRICK,.79))
        y+=.008;row+=1
    for f in (.035,.08,.53):
        y=top+height*f; w=wt+(wb-wt)*f
        b.rect(x-w-.002,y-.001,x+w+.002,y+.003,IRON)
        b.line([(x-w-.002,y-.001),(x+w+.002,y-.001)],.001,EDGE)
    b.rect(x-wt-.003,top-.004,x+wt+.003,top+.003,DARK)
    b.oval(x,top-.004,wt+.003,.003,EDGE)
    b.oval(x,top-.004,wt*.78,.0018,DARK)
    return x,top-.004


def _shed(b,x,foot,w,h,monitor=True,hot=False):
    """A corrugated smelter house, roof monitor, braced facade and bays."""
    top=foot-h; depth=w*.11
    b.poly([(x+w,top),(x+w+depth,top-.016),(x+w+depth,foot-.013),(x+w,foot)],scale(WALL,.69))
    b.rect(x,top,x+w,foot,WALL)
    for i in range(1, int(w/.009)+1):
        xx=x+i*.009
        if xx<x+w-.002:
            b.line([(xx,top+.002),(xx,foot-.002)],.0012,scale(WALL,.83))
            b.line([(xx+.0013,top+.002),(xx+.0013,foot-.002)],.0009,mix(WALL,EDGE,.62))
    # Continuous slope and ridge line; the clerestory sits on the roof.
    ridge=top-h*.27
    b.poly([(x-.007,top+.004),(x+w*.16,ridge),(x+w*.82,ridge),(x+w+depth+.006,top-.012),(x+w+.006,top+.004)],ROOF)
    b.poly([(x+w*.16,ridge),(x+w*.82,ridge),(x+w+depth+.006,top-.012),(x+w*.79,top-.003)],scale(ROOF,.82))
    for i in range(1, max(2,int(w/.018))):
        q=i/max(2,int(w/.018))
        xx=x+w*(.16+.66*q)
        b.line([(xx,ridge+.002),(x-.002+(w+.004)*q,top+.002)],.0013,scale(ROOF,.82))
    b.line([(x-.007,top+.004),(x+w+.006,top+.004)],.004,IRON)
    b.line([(x-.007,top+.002),(x+w+.006,top+.002)],.0016,EDGE)
    if monitor:
        a=x+w*.27; c=x+w*.73; t=ridge-h*.19
        b.rect(a,t,c,ridge+.002,IRON)
        for i in range(5):
            u=a+(c-a)*(i+.12)/5; v=a+(c-a)*(i+.88)/5
            b.rect(u,t+.004,v,ridge-.003,GLASS)
            b.line([(u,t+.004),(v,t+.004)],.0012,EDGE)
        b.poly([(a-.005,t),(a+.009,t-.010),(c-.008,t-.010),(c+.005,t)],ROOF)
        b.line([(a-.005,t),(c+.005,t)],.0025,EDGE)
    for q in (.025,.33,.66,.975):
        u=x+w*q
        b.rect(u-.002,top+.005,u+.002,foot,IRON)
    for q in (.17,.50,.83):
        u=x+w*q; half=w*.095; y=top+h*.27; bottom=foot-h*.09
        b.rect(u-half-.003,y-.004,u+half+.003,bottom+.004,IRON)
        b.rect(u-half,y,u+half,bottom,DARK)
        if hot and q==.50:
            # The opening shows an actual refractory firebox recessed in
            # the dark bay. Its arch, grate and bed of coals are distinct.
            hearth=bottom-.005;spring=hearth-h*.22
            radius=half*.87;rise=h*.18
            arch=[(u+radius*math.cos(i*math.pi/12),spring-rise*math.sin(i*math.pi/12)) for i in range(13)]
            b.poly(arch+[(u-radius,hearth),(u+radius,hearth)],(150,101,75))
            inner=[(u+radius*.76*math.cos(i*math.pi/12),spring-rise*.71*math.sin(i*math.pi/12)) for i in range(13)]
            b.poly(inner+[(u-radius*.76,hearth),(u+radius*.76,hearth)],(92,55,44))
            for i in range(1,8):
                t=i*math.pi/8
                b.line([(u+radius*.76*math.cos(t),spring-rise*.71*math.sin(t)),
                        (u+radius*math.cos(t),spring-rise*math.sin(t))],.0012,(111,70,57))
            b.rect(u-radius*.70,hearth-h*.12,u+radius*.70,hearth,(173,85,44))
            for q,f in ((-.56,.06),(-.24,.12),(.10,.08),(.39,.16),(.62,.09)):
                x0=u+radius*q;rh=h*f;rw=radius*.24
                b.poly([(x0-rw,hearth),(x0-rw*.6,hearth-rh*.50),
                        (x0,hearth-rh),(x0+rw*.6,hearth-rh*.66),(x0+rw,hearth)],(232,150,66))
                b.line([(x0-rw*.55,hearth-rh*.50),(x0,hearth-rh)],.0015,(250,200,102))
            b.rect(u-radius,hearth,u+radius,hearth+.004,IRON)
            b.line([(u-radius,hearth),(u+radius,hearth)],.0015,EDGE)
            # The bay's upper vent and sill stay cold and shaded.
            b.rect(u-half+.003,y+.004,u+half-.003,y+h*.13,GLASS)
            for f in (-.4,0,.4):
                b.line([(u+half*f,y+.004),(u+half*f,y+h*.13)],.0013,IRON)
        else:
            # The upper half of a shutter is a multi-pane window.
            b.rect(u-half+.002,y+.002,u+half-.002,y+h*.22,GLASS)
            b.line([(u,y),(u,y+h*.22)],.0018,EDGE)
            b.line([(u-half,y+h*.12),(u+half,y+h*.12)],.0018,EDGE)
            b.rect(u-half+.002,y+h*.24,u+half-.002,bottom-.002,scale(ROOF,.80))
        b.line([(u-half-.003,y-.004),(u+half+.003,y-.004)],.0017,EDGE)
    b.rect(x-.003,foot-.008,x+w+.005,foot+.003,scale(WALL,.76))


def _vessel(b,x,foot,h,w):
    """Cylindrical gas cleaner with a conical hopper on a steel cradle."""
    bottom=foot-h*.31; top=foot-h
    _lattice(b,x-w*.39,x+w*.39,bottom+.011,foot,2,.004)
    b.poly([(x-w/2,bottom-.005),(x+w/2,bottom-.005),(x+w*.13,bottom+h*.20),(x-w*.13,bottom+h*.20)],IRON)
    b.rect(x-w/2,top,x+w/2,bottom,IRON)
    b.rect(x-w*.38,top,x-w*.10,bottom,mix(IRON,EDGE,.38))
    b.rect(x+w*.23,top,x+w/2,bottom,scale(IRON,.77))
    b.oval(x,top,w*.50,.008,EDGE)
    b.oval(x,top-.001,w*.38,.005,ROOF)
    for y in (top+.025,bottom-.016):
        b.rect(x-w*.52,y-.002,x+w*.52,y+.002,DARK)
        b.line([(x-w*.52,y-.002),(x+w*.52,y-.002)],.0015,EDGE)
        for f in (-.35,-.15,.15,.35):
            b.oval(x+w*f,y,.0012,.0012,EDGE)
    b.rect(x-w*.09,top-.014,x+w*.09,top-.003,DARK)
    b.rect(x-w*.11,top-.015,x+w*.11,top-.010,EDGE)
    return x,top-.012


def _gantry(b, x0, x1, foot, top):
    """Bridge crane with a trussed span, wheeled trolley and suspended pot."""
    for x in (x0,x1-.018):
        _lattice(b,x,x+.018,top+.012,foot,4,.004)
    a=x0-.005;c=x1+.005
    b.rect(a,top-.008,c,top-.003,DARK)
    b.rect(a,top+.010,c,top+.015,DARK)
    for k in range(8):
        x=a+(c-a)*k/8;xx=a+(c-a)*(k+1)/8
        b.line([(x,top+.010),(xx,top-.003)] if k%2==0 else [(x,top-.003),(xx,top+.010)],.003,IRON)
    b.line([(a,top-.008),(c,top-.008)],.0016,EDGE)
    b.line([(a,top+.010),(c,top+.010)],.0016,EDGE)
    x=x0+(x1-x0)*.58; y=top+.021; py=foot-.034
    b.rect(x-.013,y-.006,x+.013,y+.007,IRON)
    for dx in (-.008,.008):
        b.oval(x+dx,y-.006,.0036,.0036,DARK)
        b.line([(x+dx,y+.006),(x+dx,py-.021),(x,py-.007)],.0018,DARK)
    b.line([(x,py-.007),(x-.018,py+.010),(x+.018,py+.010),(x,py-.007)],.002,IRON)
    b.poly([(x-.021,py+.005),(x+.021,py+.005),(x+.016,py+.028),(x-.014,py+.028)],DARK)
    b.poly([(x-.016,py+.009),(x+.004,py+.009),(x+.001,py+.025),(x-.011,py+.025)],IRON)
    b.oval(x,py+.005,.022,.004,EDGE)
    b.oval(x,py+.005,.017,.0023,(133,85,58))


def _slag_heap(b,rng,x,w,foot,h):
    """Irregular cinder slopes and angular slag chunks, rather than cones."""
    profile=[(x,foot),(x+w*.13,foot-h*.36),(x+w*.29,foot-h*.67),
             (x+w*.43,foot-h*.95),(x+w*.54,foot-h),(x+w*.67,foot-h*.69),
             (x+w*.80,foot-h*.40),(x+w,foot)]
    b.poly(profile+[(x+w,foot+.012),(x,foot+.012)],(99,80,77))
    for i in range(1,len(profile)-1):
        a,y=profile[i];c,v=profile[i+1];toe=(a+c)/2+rng.uniform(-.01,.01)
        b.poly([(a,y),(c,v),(toe,foot+.004),(a-w*.055,foot+.004)],mix((90,76,76),(146,115,97),rng.uniform(.10,.68)))
    for i in range(72):
        u=rng.uniform(x+w*.10,x+w*.90)
        top=float(np.interp(u,[p[0] for p in profile],[p[1] for p in profile]))
        if top>foot-.008:continue
        v=rng.uniform(top+.006,foot-.002);r=rng.uniform(.002,.008)
        if v-r*.55<top:continue
        col=mix((90,76,76),(155,123,105),rng.uniform(.04,.74))
        b.poly([(u-r,v),(u-r*.25,v-r*.65),(u+r*.68,v-r*.3),(u+r,v+r*.26),(u-r*.4,v+r*.5)],col)
        b.line([(u-r,v),(u-r*.25,v-r*.65),(u+r*.68,v-r*.3)],.0009,mix(col,EDGE,.32))


def _smoke(art,layer,mouths,palette):
    """Advect all plumes to the right, with their roots at the actual stacks."""
    noise=art.noise('smoke eddies',cells=11,octaves=3,stretch=2.1)
    # Draw the wisps before the plant, so smoke never covers its stack rim.
    for i,(x,y) in enumerate(mouths):
        mask=np.zeros((art.n,art.n),dtype=np.float32)
        for j in range(12):
            t=j/11
            u=x+.145*t+.008*math.sin(t*8+i)*t
            v=y-.008-.090*t+.009*t*math.sin(t*6+i)
            dx=(art.u-u)/(.011+.043*t);dy=(art.v-v)/(.007+.021*t)
            puff=np.maximum(0.,1.-(dx*dx+dy*dy))**1.65
            mask=np.maximum(mask,puff*(.83-.37*t))
        art.put(layer,mask*(.65+.60*noise),palette['smoke'],.72)


def _sky(art,p):
    layer=art.opaque(art.ramp([(0.,p['top']),(.30,p['high']),(.50,p['mid']),
                                (HORIZON,p['low']),(1.,p['haze'])]))
    art.light(layer,art.spot(.19,.19,.36,2.0),(255,221,173),.30)
    banks=cloud_mask(art,'soot banks',.29,.19,cells=3.2,cover=.58,soft=.35,stretch=4.8)
    art.tint(layer,banks,p['smoke'],.49)
    b=_Brush(art)
    # Eroded mesa silhouettes far behind the works, with shallow bedding.
    rng=art.rand('desert horizon')
    for x,w,top in ((-.07,.38,.496),(.27,.17,.55),(.45,.25,.525),(.73,.33,.505)):
        foot=.676
        profile=[(x,foot),(x+w*.12,top+.067),(x+w*.20,top+.012),
                 (x+w*.28,top),(x+w*.57,top+.002),(x+w*.68,top+.013),
                 (x+w*.74,top+.056),(x+w,foot)]
        col=mix(p['mesa'],p['haze'],.69)
        b.poly(profile,col)
        b.poly([profile[4],profile[5],profile[6],profile[7],(x+w*.54,foot)],scale(col,.91))
        for f in (.40,.68,.83):
            y=top+(foot-top)*f; a=x+w*.14*(1-f);c=x+w*(.73+.20*f)
            b.line([(a,y),(c,y+rng.uniform(-.003,.003))],.003,mix(col,p['low'],.27))
    b.put(layer)
    art.tint(layer,fog(art,'horizon dust',.63,.10),p['haze'],.24)
    art.grain(layer,'grain')
    return layer


def _works(art,p):
    foot=.655
    land,_=art.ridge('works terrace',foot,.004,cells=2.,octaves=2)
    layer=solid(art,land,(145,113,97),(96,84,82),.66,.92,'cinders',.08)
    b=_Brush(art);rng=art.rand('plant details')
    # Keep stacks and processing equipment within their own terrace plane.
    mouths=[_stack(b,.265,foot-.001,.282,.023,rng),
            _stack(b,.355,foot-.001,.333,.025,rng),
            _stack(b,.595,foot-.001,.301,.026,rng),
            _stack(b,.681,foot-.001,.265,.020,rng)]
    # Smoke starts behind the actual brickwork. No separate sky-layer plumes.
    _smoke(art,layer,mouths,p)
    # Long duct and a row of vertical supports behind the sheds.
    for x in (.38,.46,.54,.68):
        _lattice(b,x,x+.010,.514,foot,3,.003)
    _pipe(b,[(.315,.535),(.315,.516),(.324,.507),(.627,.507),(.638,.518),(.638,.567)],.013)
    v1=_vessel(b,.432,foot,.166,.052)
    v2=_vessel(b,.492,foot,.144,.047)
    _pipe(b,[v1,(v1[0],.462),(.451,.451),(.492,.451),(.500,.459),(v2[0]+.008,v2[1]),v2],.009)
    _shed(b,.190,foot,.181,.120,hot=True)
    _shed(b,.533,foot,.152,.139,hot=True)
    # A raised tipple and a trough ending directly above the western slag face.
    _slag_heap(b,rng,.025,.211,foot,.077)
    _lattice(b,.105,.137,.555,foot,3,.004)
    b.poly([(.068,.557),(.119,.540),(.159,.556),(.159,.585),(.068,.585)],IRON)
    b.poly([(.065,.558),(.118,.536),(.164,.554),(.118,.546)],ROOF)
    b.rect(.080,.567,.147,.581,DARK)
    b.rect(.084,.569,.141,.572,EDGE)
    # An open trough slopes from the tipple toward the exposed east face.
    b.poly([(.129,.581),(.150,.581),(.174,.609),(.153,.609)],DARK)
    b.line([(.150,.581),(.174,.609)],.005,EDGE)
    b.line([(.139,.582),(.163,.608)],.006,(176,103,54))
    pour=[(.163,.608),(.171,.617),(.185,.628),(.201,.638),(.218,.648),(.231,.654)]
    b.line(pour,.011,(145,81,47))
    b.line(pour,.0055,(228,147,63))
    b.line(pour,.0025,(250,189,92))
    b.oval(.231,.654,.014,.003,(172,94,48))
    _slag_heap(b,rng,.867,.195,foot,.086)
    _gantry(b,.725,.870,foot,.463)
    # A narrow receiving pit and skip beside the crane.
    b.poly([(.713,.638),(.751,.638),(.746,foot),(.719,foot)],DARK)
    b.line([(.711,.638),(.753,.638)],.003,EDGE)
    b.put(layer)
    # Track terrace edge and timber retaining ties remain on this plane.
    b=_Brush(art)
    b.line([(-.02,.667),(1.02,.667)],.006,IRON)
    b.line([(-.02,.664),(1.02,.664)],.0018,EDGE)
    for i in range(26):
        x=i*.041
        b.poly([(x,.668),(x+.008,.668),(x+.012,.680),(x+.003,.680)],scale(IRON,.80))
    b.line([(-.02,.683),(1.02,.683)],.004,scale(IRON,.78))
    b.put(layer)
    haze(art,layer,p['haze'],.12,None)
    art.tint(layer,art.band(.72,.13,1.5),p['haze'],.22)
    art.grain(layer,'plant grain',1.05)
    return layer


def _cottage(b,x,foot,w,h,body,style,porch=False):
    """Tin-clad workers' housing with a sloped roof, stovepipe and porch."""
    top=foot-h;depth=w*.16; roof=scale(body,.76); edge=mix(body,(206,174,137),.38)
    b.poly([(x+w,top),(x+w+depth,top-.010),(x+w+depth,foot-.008),(x+w,foot)],scale(body,.72))
    b.rect(x,top,x+w,foot,body)
    # Planks and fasteners; interrupted at structural posts and openings.
    for i in range(1,int(w/.009)+1):
        u=x+i*.009
        if u<x+w:
            b.line([(u,top),(u,foot)],.0011,scale(body,.80))
    # Roofs vary between lean-tos and gabled cottages. The upper wall
    # meets the eaves everywhere, including the sloped ends.
    if style=='gable':
        ridge=top-h*.33
        b.poly([(x,top+.002),(x+w*.50,ridge),(x+w,top+.002)],body)
        b.poly([(x+w*.50,ridge),(x+w*.50+depth,ridge-.012),
                (x+w+depth+.006,top-.012),(x+w+.006,top+.003)],roof)
        b.poly([(x-.005,top+.003),(x+w*.50,ridge),(x+w*.50+depth,ridge-.012),
                (x+depth-.005,top-.012)],mix(roof,edge,.26))
        b.line([(x-.005,top+.003),(x+w*.50,ridge),(x+w+.006,top+.003)],.003,edge)
        for q in (.15,.35,.65,.85):
            u=x+w*q;v=top-h*.33*(1-abs(q*2-1))
            b.line([(u,v),(u+depth,v-.012)],.0014,scale(roof,.82))
        b.rect(x+w*.46,top-.009,x+w*.54,top-.003,scale(body,.76))
    else:
        left=top-.019 if style=='lean_left' else top-.006
        right=top-.006 if style=='lean_left' else top-.022
        b.poly([(x,top+.003),(x,left),(x+w,right),(x+w,top+.003)],body)
        b.poly([(x-.005,left),(x+w+.005,right),(x+w+depth+.005,right-.012),(x+depth-.005,left-.012)],roof)
        b.line([(x-.005,left),(x+w+.005,right)],.0035,edge)
        for i in range(1,8):
            q=i/8;u=x+w*q;y=left+(right-left)*q
            b.line([(u,y),(u+depth,y-.012)],.0015,scale(roof,.79))
    # Rusted panels and patched metal are subtle, not a uniform stripe.
    for q in (.12,.57,.86):
        u=x+w*q
        b.rect(u,top+h*.17,u+w*.045,top+h*.28,mix(body,(126,78,55),.28))
    for u in (x+.003,x+w-.003):
        b.rect(u-.002,top,u+.002,foot,edge)
    # Sooty stovepipe with flashing and cap.
    u=x+w*.75; yy=top-.036
    b.rect(u-.003,yy,u+.003,top-.011,DARK)
    b.rect(u-.005,yy-.003,u+.005,yy,IRON)
    b.line([(u-.004,yy-.003),(u+.004,yy-.003)],.0014,edge)
    # Glazing and door reveal. All windows have physical frames.
    u=x+w*.29; y=top+h*.25; ww=w*.20;wh=h*.27
    b.rect(u-ww/2-.003,y-.003,u+ww/2+.003,y+wh+.003,scale(body,.70))
    b.rect(u-ww/2,y,u+ww/2,y+wh,(101,110,112))
    b.poly([(u-ww/2,y),(u+ww/2,y),(u-ww/2,y+wh*.65)],(150,149,134))
    b.line([(u,y),(u,y+wh)],.0017,edge)
    b.line([(u-ww/2,y+wh*.5),(u+ww/2,y+wh*.5)],.0017,edge)
    b.rect(u-ww/2-.004,y+wh,u+ww/2+.004,y+wh+.003,edge)
    door=x+w*.72;dw=w*.19
    b.rect(door-dw/2-.002,foot-h*.60,door+dw/2+.002,foot,scale(body,.63))
    b.rect(door-dw/2,foot-h*.57,door+dw/2,foot,scale(body,.84))
    b.oval(door+dw*.29,foot-h*.27,.0014,.0014,edge)
    b.rect(x-.003,foot-.004,x+w+.004,foot+.006,scale(body,.69))
    if porch:
        a=x+w*.47;c=x+w+.007;y=foot-h*.68
        b.poly([(a,y),(c,y),(c+.005,y+.012),(a-.004,y+.012)],roof)
        b.line([(a-.004,y+.012),(c+.005,y+.012)],.002,edge)
        for u in (a,c):
            b.rect(u-.0015,y+.012,u+.0015,foot,scale(body,.64))
        b.rect(a-.005,foot-.003,c+.008,foot+.006,scale(body,.66))


def _water_tank(b,x,foot,h):
    w=.069;bottom=foot-h*.58;top=foot-h*.92
    _lattice(b,x-w*.35,x+w*.35,bottom,foot,4,.005)
    # Splayed feet and braced side supports.
    for s in (-1,1):
        b.line([(x+s*w*.34,bottom),(x+s*w*.54,foot)],.005,IRON)
    b.rect(x-w/2,top,x+w/2,bottom,(137,129,112))
    for i in range(9):
        u=x-w/2+i*w/9
        color=mix((124,117,101),(182,162,134),.37+.24*math.sin(i*1.2))
        b.rect(u,top,u+w/9-.001,bottom,color)
    for y in (top+.006,bottom-.007):
        b.rect(x-w/2-.003,y-.002,x+w/2+.003,y+.003,DARK)
        b.line([(x-w/2-.003,y-.002),(x+w/2+.003,y-.002)],.0014,EDGE)
    b.poly([(x-w*.56,top),(x,top-.024),(x+w*.56,top)],ROOF)
    b.line([(x-w*.56,top),(x+w*.56,top)],.003,IRON)
    _pipe(b,[(x+.015,bottom),(x+.015,bottom+.012),(x+.052,bottom+.012),(x+.052,foot-.016),(x+.065,foot-.016)],.0045)


def _row(art,p):
    rng=art.rand('workers row')
    land,_=art.ridge('row embankment',.741,.004,cells=2.6,octaves=3)
    layer=solid(art,land,(127,101,83),(74,64,62),.75,.96,'dusty row',.11)
    b=_Brush(art)
    # Open gaps show the workings beyond, and the cottages have varied tin.
    for i,(x,w,h) in enumerate(((-.052,.12,.103),(.10,.106,.096),(.229,.096,.106),
                                (.36,.12,.090),(.57,.098,.101),(.77,.105,.10),(.901,.12,.11))):
        c=[(155,120,94),(138,126,106),(151,137,116),(136,112,100)][i%4]
        _cottage(b,x,.736+rng.uniform(-.006,.006),w,h,c,
                 ("lean_left","gable","lean_right","gable")[i%4],porch=i in (1,4))
    _water_tank(b,.695,.742,.209)
    # Fence and wash line occupy the same ground plane as the cottages.
    for a,c in ((.025,.095),(.487,.563),(.884,.899)):
        for i in range(3):
            x=a+(c-a)*i/2
            b.rect(x-.0025,.710,x+.0025,.742,scale(IRON,.88))
        for y in (.719,.732):b.line([(a,y),(c,y)],.0026,IRON)
    a,c=.477,.57
    for x in (a,c):
        b.line([(x,.683),(x,.742)],.0035,IRON)
    wire=[(a+(c-a)*i/12,.686+.008*math.sin(math.pi*i/12)) for i in range(13)]
    b.line(wire,.0011,DARK)
    for f,col in ((.23,(179,166,136)),(.51,(145,151,144)),(.76,(175,139,119))):
        x=a+(c-a)*f;y=.686+.008*math.sin(math.pi*f)
        b.poly([(x-.009,y),(x+.009,y+.001),(x+.008,y+.019),(x-.010,y+.017)],col)
        b.line([(x-.009,y+.002),(x+.009,y+.003)],.001,scale(col,.85))
    b.put(layer)
    haze(art,layer,p['haze'],.09,None)
    art.grain(layer,'tin grain',1.2)
    return layer


def paint(layer_key: str, art: Art, palette) -> np.ndarray:
    if layer_key=='sky':
        return _sky(art,palette)
    if layer_key=='far_backplate':
        return _works(art,palette)
    if layer_key=='near_background':
        return _row(art,palette)
    layer=art.blank()
    art.put(layer,fog(art,'soot veil',.48,.22,cells=3.0),palette['smoke'],.09)
    art.put(layer,fog(art,'fine ash',.79,.08,cells=3.6),(146,126,112),.13)
    return layer


def foreground(art: Art, pen: Pen) -> None:
    """A close overhead beam and suspended lifting block, outside play."""
    # The trolley is attached to a beam that extends out of the top of the
    # view, not a detached ring in the sky. Keep the main play band clear.
    pen.rect(.10,.23,.33,.257)
    pen.rect(.10,.218,.33,.226)
    for x in (.115,.315):
        pen.line([(x,.22),(x+.015,.19)],.009)
    x=.245
    pen.rect(x-.016,.249,x+.016,.269)
    for dx in (-.011,.011):
        pen.ellipse(x+dx,.245,.005)
        pen.line([(x+dx,.269),(x+dx,.322)],.0025)
    pen.rect(x-.010,.320,x+.010,.335)
    pen.line([(x,.335),(x,.345)],.004)
    pen.arc(x+.004,.348,.009,0,265,.004)
