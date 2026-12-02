"""Composable scenery for Brothlehem, the Noodly Temple and Mount Fizzuvius.

Keep the kitchen palette and pasta forms of the original temple. The valley
has no baked landmark, the colander is an optional sky, and the soda volcano
is an optional far card. Springs, sugar crust and their bubbles stay on the
same depth plane. No scenery represents a collision surface or interactable.
"""
from __future__ import annotations

import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .forest_grove import _profile
from .noodly import NOODLY, _strand
from .parts import cloud_mask

P = NOODLY
WHEAT = (215, 169, 93)
CREAM = (247, 216, 145)
GOLD = (180, 120, 56)
INK = (103, 53, 33)
SAUCE = (155, 54, 38)
BASIL = (83, 122, 62)
SUGAR = (183, 112, 86)
CANDY = (207, 138, 116)
SODA = (142, 68, 47)
FOAM = (255, 224, 177)


def _finish(art, canvas, tag):
    layer = canvas.layer()
    art.grain(layer, tag, 1.25)
    return layer


def _ground(c, base, amp, phase, colors):
    def surface(x):
        return _profile(np.clip((x-.035)/.93, 0., 1.), base, amp, phase)
    xs = np.linspace(0, 1, 301)
    for drop, color in zip((0., .016, .064, .13), colors):
        c.poly(list(zip(xs, surface(xs)+drop))+[(1,1),(0,1)], color)
    return surface


def _warm_air(art, dark=False):
    if dark:
        stops = [(0,P['top']),(.29,(121,56,38)),(.48,(186,100,54)),
                 (.61,(239,178,106)),(1,(106,47,32))]
    else:
        stops = [(0,(120,68,50)),(.27,(182,111,75)),(.47,(231,167,101)),
                 (.59,(255,220,155)),(.79,(200,121,68)),(1,P['mid'])]
    layer = art.opaque(art.ramp(stops))
    edge = smoothstep(.01,.12,art.u)*smoothstep(.99,.88,art.u)
    for tag,y,h in [('high steam',.33,.08),('low steam',.51,.095)]:
        cloud = cloud_mask(art,tag,y,h,cells=3.5,cover=.47,soft=.16,stretch=3.8)
        art.tint(layer,cloud*edge,P['steam'],.37)
    art.grain(layer,'warm atmosphere',1.15)
    return layer


def noodly_valley_sky(art):
    """Wheat-colored air, without the colander or volcano."""
    return _warm_air(art)


def _meatball(c,rng,x,y,r,color):
    # Irregular round crust, with a small shaded side and browned crumbs.
    points=[]
    for i in range(48):
        t=math.tau*i/48
        d=r*(1+.035*math.sin(7*t)+.024*math.cos(11*t))
        points.append((x+d*math.cos(t),y+d*.88*math.sin(t)))
    c.poly(points,mix(color,INK,.32))
    c.poly([(x+(u-x)*.96,y+(v-y)*.94-.002) for u,v in points],color)
    c.line(points[25:43],mix(color,CREAM,.25),.0028)
    for _ in range(max(10,int(r*260))):
        t=rng.uniform(0,math.tau);d=r*math.sqrt(rng.uniform(.03,.74))
        xx=x+d*math.cos(t); yy=y+d*.80*math.sin(t)
        q=r*rng.uniform(.025,.064)
        c.oval(xx,yy,q,q*.68,mix(color,rng.choice([INK,CREAM]),rng.uniform(.20,.37)))


def _pasta_column(c,x,foot,w,h,color,near=False):
    """Ridged open tube: the mouth, cylindrical sides and longitudinal ribs."""
    top=foot-h; dark=mix(color,INK,.52); light=mix(color,CREAM,.52)
    c.rect(x-w,top,x+w,foot,dark)
    c.rect(x-w*.93,top,x+w*.85,foot-.002,color)
    for k in range(-3,4):
        xx=x+k*w*.245
        c.rect(xx-w*.07,top+.002,xx+w*.018,foot-.003,mix(color,INK,.24))
        c.rect(xx+w*.018,top+.002,xx+w*.07,foot-.003,light)
    c.oval(x,top,w,w*.34,dark)
    c.oval(x,top-.001,w*.91,w*.30,light)
    c.oval(x,top-.001,w*.65,w*.18,dark)
    c.oval(x,top+.001,w*.47,w*.095,mix(color,INK,.70))
    if near:
        for y in (foot-.021,top+h*.40):
            c.rect(x-w*1.04,y,x+w*1.04,y+.009,dark)
            c.rect(x-w*1.01,y+.001,x+w*1.01,y+.004,light)


def noodly_meatball_hills(art):
    c=SceneryCanvas(art);rng=art.rand('meatball hills')
    c.rect(0,.66,1,1,(165,98,62))
    for x,r,foot in [(.13,.088,.65),(.25,.10,.66),(.42,.075,.64),
                     (.58,.12,.67),(.75,.075,.65),(.87,.091,.66)]:
        _meatball(c,rng,x,foot-r*.4,r,rng.choice([(177,105,61),(184,116,70),(162,90,53)]))
    ground=_ground(c,.66,.024,1.2,[(177,109,67),(160,91,54),(147,75,46),(138,66,42)])
    # Loose noodles follow the contours in short clusters, not a flat stripe.
    for x in (.10,.30,.51,.72,.87):
        y=ground(x)+.025
        for k in range(5):
            pts=[(x-.045+t*.09,y+k*.006+.004*math.sin(t*math.tau*1.5+k)) for t in np.linspace(0,1,31)]
            c.line(pts,(211,157,89),.0035)
    return _finish(art,c,'meatball hills')


def _house(c,rng,x,foot,w,h,style):
    l=x-w/2;r=x+w/2;t=foot-h
    wall=rng.choice([(210,162,105),(222,185,128),(193,141,91)])
    roof=rng.choice([(151,69,45),(179,88,49),(132,82,49)])
    c.rect(l,t,r,foot,INK);c.rect(l+.003,t,r-.003,foot-.003,wall)
    if style==0:
        pts=[(l-.007,t+.002),(x,t-h*.40),(r+.007,t+.002)]
    elif style==1:
        pts=[(l-.007,t+.002),(l+w*.17,t-h*.31),(r-w*.17,t-h*.31),(r+.007,t+.002)]
    else:
        pts=[(l-.006,t),(l-.006,t-h*.20),(r+.006,t-h*.20),(r+.006,t)]
    c.poly(pts,roof);c.line(pts,mix(roof,INK,.30),.003)
    if style != 2:
        peak=min(y for _,y in pts)
        for j in range(1,4):
            q=j/4; yy=t-(t-peak)*q
            ll=l+(x-l)*q*(.9 if style==0 else .33)
            rr=r-(r-x)*q*(.9 if style==0 else .33)
            c.line([(ll,yy),(rr,yy)],mix(roof,CREAM,.22),.002)
    c.rect(l+.003,t+h*.54,r-.003,t+h*.57,mix(wall,INK,.34))
    for k in range(3):
        yy=t+(k+1)*h*.19
        c.line([(l+.004,yy),(r-.004,yy)],mix(wall,INK,.22),.0018)
    for xx in (x-w*.25,x+w*.25):
        c.rect(xx-.007,t+h*.22,xx+.007,t+h*.46,INK)
        c.rect(xx-.005,t+h*.24,xx+.005,t+h*.43,(242,196,119))
        c.line([(xx,t+h*.24),(xx,t+h*.43)],INK,.0015)
    c.rect(x-w*.11,foot-h*.31,x+w*.11,foot,INK)
    c.rect(x-w*.083,foot-h*.28,x+w*.083,foot,(131,80,48))
    if style==2:
        c.rect(x-.008,t-h*.32,x+.009,t-h*.20,INK)
        c.rect(x-.012,t-h*.33,x+.013,t-h*.30,roof)


def noodly_brothlehem_roofs(art):
    c=SceneryCanvas(art);rng=art.rand('brothlehem')
    c.rect(0,.68,1,1,(151,95,58))
    for x,w,h in [(.10,.080,.12),(.19,.070,.18),(.29,.115,.13),(.43,.087,.19),
                  (.57,.10,.12),(.69,.085,.16),(.80,.10,.13),(.91,.074,.17)]:
        foot=.700+rng.uniform(-.008,.009)
        _house(c,rng,x,foot,w,h,rng.randrange(3))
    # Street-level base ties the different roof heights together.
    _ground(c,.687,.012,.8,[(161,108,65),(146,90,51),(133,81,44)])
    return _finish(art,c,'brothlehem roofs')


def _wheat(c,rng,x,y,h):
    lean=rng.uniform(-.009,.009); xx=x+lean
    c.line([(x,y),(x+lean*.4,y-h*.54),(xx,y-h)],(169,120,55),.0017)
    c.line([(x+lean*.4,y-h*.5),(x-.012,y-h*.65)],(203,155,65),.0015)
    for k in range(4):
        yy=y-h*(.75+.06*k);sx=x+lean*(.75+.06*k)
        c.oval(sx-.0032,yy,.0034,.0065,(225,176,76))
        c.oval(sx+.0032,yy-.002,.0034,.0065,(240,193,88))
    c.line([(xx,y-h*.96),(xx,y-h*1.045)],CREAM,.0012)


def noodly_durum_paddies(art):
    c=SceneryCanvas(art);rng=art.rand('durum terraces')
    c.rect(0,.715,1,1,(141,88,49))
    for x,y,w in [(.17,.612,.24),(.40,.563,.21),(.65,.625,.25),(.86,.588,.15)]:
        l=x-w/2;r=x+w/2
        c.poly([(l,y),(r,y),(r,y+.105),(l+.025,y+.105),(l,y+.052)],(157,111,60))
        c.rect(l+.005,y+.004,r-.005,y+.027,(193,151,88))
        c.rect(l+.012,y+.008,r-.012,y+.024,(183,151,88))
        c.rect(l+.014,y+.009,r-.014,y+.020,(211,179,115))
        for t in (.25,.59,.79):
            xx=l+w*t
            c.line([(xx-.012,y+.014),(xx+.014,y+.014)],(252,224,167),.0017)
        for k in range(16):
            xx=l+.014+k*(w-.028)/15
            _wheat(c,rng,xx,y-.002,rng.uniform(.058,.108))
        for row in range(3):
            yy=y+.031+row*.024
            c.line([(l+.011,yy),(r-.005,yy)],(124,83,46),.0018)
            for xx in np.arange(l+.024+(row%2)*.015,r-.01,.032):
                c.line([(xx,yy),(xx,yy+.022)],(125,81,46),.0015)
    return _finish(art,c,'durum paddies')


def noodly_drying_racks(art):
    c=SceneryCanvas(art);rng=art.rand('drying racks')
    ground=_ground(c,.70,.012,1.0,[(154,99,57),(139,81,45),(119,66,39)])
    mask,pen=art.drawing()
    for x,w,h in [(.16,.18,.245),(.38,.16,.18),(.65,.22,.29),(.88,.12,.19)]:
        l=x-w/2;r=x+w/2;foot=ground(x)+.015;top=foot-h
        for xx in (l,r):
            c.rect(xx-.005,top-.012,xx+.006,foot,INK)
            c.rect(xx-.003,top-.012,xx+.002,foot,(171,119,67))
        c.rect(l-.010,top-.010,r+.010,top+.006,(119,74,41))
        c.rect(l-.010,top-.010,r+.010,top-.006,(201,151,91))
        c.line([(l,foot-.049),(l+.028,foot-.08)],INK,.004)
        c.line([(r,foot-.049),(r-.028,foot-.08)],INK,.004)
        for xx in np.linspace(l+.012,r-.012,max(7,int(w*90))):
            _strand(pen,rng,float(xx),top+.001,rng.uniform(h*.33,h*.68),.0044,.0023)
    layer=c.layer();noodles=art.mask_of(mask);art.put(layer,noodles,(225,184,109))
    art.light(layer,art.rim(noodles,-.0015,0.,.3)*noodles,CREAM,.35)
    art.grain(layer,'drying racks',1.1);return layer


def noodly_colander_ceiling(art):
    """The temple's perforated roof without the legacy baked-in hills."""
    layer=_warm_air(art,dark=True);u,v,w,h=.5,.185,.46,.30
    bowl,pen=art.drawing();pen.ellipse(u,v,w,h);pen.rect(0,0,1,v)
    steel=art.mask_of(bowl)
    art.tint(layer,steel,mix(P['steel'],P['top'],.38),.94)
    art.light(layer,steel*np.clip((art.v-v)/h,0,1)**2,P['low'],.39)
    holes,hp=art.drawing();rays,rp=art.drawing();rng=art.rand('colander holes')
    for ring in range(1,8):
        t=ring/8;count=6+ring*5
        for k in range(count):
            theta=math.pi*(k+.5*(ring%2))/count
            x=u+w*t*math.cos(theta);y=v+h*t*math.sin(theta)
            if y<v+.012:
                continue
            r=.0052*(1-.45*t)
            hp.ellipse(x,y,r,r*(1-.45*t))
            if rng.random()<.22:
                reach=rng.uniform(.13,.26);lean=(x-u)*.45
                rp.poly([(x-r,y),(x+r,y),(x+lean+r*5,y+reach),(x+lean-r*5,y+reach)],115)
    art.put(layer,art.mask_of(holes),P['glow'])
    edge=smoothstep(.015,.13,art.u)*smoothstep(.985,.87,art.u)
    art.light(layer,art.mask_of(rays,blur=4.)*smoothstep(.88,.35,art.v)*edge,P['glow'],.25)
    art.grain(layer,'colander',1.1);return layer


def noodly_rigatoni_spires(art):
    c=SceneryCanvas(art);rng=art.rand('pasta spires')
    ground=_ground(c,.67,.022,2.1,[(167,97,53),(148,82,42),(131,65,37)])
    for x,w,h in [(.09,.025,.23),(.16,.023,.34),(.26,.032,.28),(.43,.025,.18),
                  (.62,.038,.31),(.75,.025,.36),(.85,.032,.24),(.92,.018,.18)]:
        _pasta_column(c,x,ground(x)+.010,w,h,rng.choice([(197,145,80),(215,165,91),(183,125,66)]))
    return _finish(art,c,'rigatoni spires')


def _arch(c,x0,x1,y,rise,width,color):
    pts=[(x0+(x1-x0)*t,y-rise*math.sin(math.pi*t)**.8) for t in np.linspace(0,1,81)]
    c.line(pts,mix(color,INK,.58),width+.006)
    c.line(pts,color,width)
    c.line([(x,yy-width*.21) for x,yy in pts],mix(color,CREAM,.65),width*.16)
    # Subtle extrusion ridges follow the curve, not vertical stripes across air.
    for i in range(5,77,7):
        x,yy=pts[i];dx=pts[i+1][0]-pts[i-1][0];dy=pts[i+1][1]-pts[i-1][1];q=math.hypot(dx,dy)
        nx,ny=-dy/q*width*.43,dx/q*width*.43
        c.line([(x-nx,yy-ny),(x+nx,yy+ny)],mix(color,INK,.24),.002)


def noodly_macaroni_arcades(art):
    c=SceneryCanvas(art);rng=art.rand('macaroni arcade')
    for l,r,foot,h in [(.07,.25,.70,.30),(.25,.49,.70,.30),(.62,.88,.70,.32)]:
        y=foot-h*.54;rise=h*.52
        _arch(c,l,r,y,rise,.043,(220,163,87))
        for x in (l,r):
            _pasta_column(c,x,foot,.026,h*.68,(207,150,77),True)
        c.rect(l-.033,foot-.012,l+.033,foot,(139,82,43))
        c.rect(r-.033,foot-.012,r+.033,foot,(139,82,43))
    c.rect(0,.71,1,1,(132,73,40));c.rect(0,.71,1,.725,(176,108,55))
    return _finish(art,c,'macaroni arcade')


def noodly_spaghetti_curtains(art):
    c=SceneryCanvas(art);rng=art.rand('spaghetti curtains')
    mask,pen=art.drawing();short,sp=art.drawing()
    # Lasagna lintels with a scalloped bottom edge. The central doorway is open.
    for l,r,drop in [(.05,.32,.23),(.58,.95,.22)]:
        top=[(x,drop+.012*math.cos((x-l)/(r-l)*math.tau*7)) for x in np.linspace(l,r,121)]
        c.poly([(l,0),*top,(r,0)],(167,106,49));c.line(top,(234,190,110),.006)
        c.line([(x,y-.014) for x,y in top],(211,155,73),.003)
        for x in np.linspace(l+.015,r-.015,27):
            _strand(sp,rng,float(x),drop-.003,rng.uniform(.08,.19),.0035,.004)
        for x in np.linspace(l+.022,r-.022,15):
            _strand(pen,rng,float(x),drop-.002,rng.uniform(.13,.34),.0054,.0065)
    layer=c.layer();art.put(layer,art.mask_of(short),(170,122,63));m=art.mask_of(mask)
    art.put(layer,m,(235,192,114));art.light(layer,art.rim(m,-.0014,0,.3)*m,CREAM,.33)
    art.grain(layer,'spaghetti curtain',1.2);return layer


def _candy_rock(c,rng,x,y,w,h,color):
    pts=[(x-w*.50,y),(x-w*.44,y-h*.49),(x-w*.19,y-h*.92),
         (x+w*.07,y-h),(x+w*.38,y-h*.65),(x+w*.48,y-h*.32),(x+w*.50,y)]
    c.poly(pts,mix(color,INK,.30));c.poly([(x-w*.44,y),(x-w*.39,y-h*.48),(x-w*.15,y-h*.88),(x+w*.06,y-h*.96),(x+w*.09,y)],color)
    c.poly([(x+w*.06,y-h*.96),(x+w*.38,y-h*.65),(x+w*.45,y-h*.28),(x+w*.47,y),(x+w*.09,y)],mix(color,INK,.18))
    c.line(pts[1:4],mix(color,FOAM,.54),.003)
    for t in (.20,.43,.65):
        yy=y-h*t
        c.line([(x-w*.34,yy+.012),(x+w*.08,yy),(x+w*.32,yy+.011)],mix(color,FOAM,.28),.002)
    for _ in range(8):
        xx=x+rng.uniform(-.18,.18)*w;yy=y-rng.uniform(.09,.54)*h
        c.oval(xx,yy,.0018,.0025,mix(color,FOAM,.48))
    for q in (.14,.35):
        xx=x-w*.24+q*w; yy=y-h*(.22+q)
        r=min(w,h)*.085
        c.poly([(xx-r,yy),(xx,yy-r*1.4),(xx+r,yy),(xx,yy+r)],mix(color,FOAM,.40))
        c.poly([(xx,yy-r*1.4),(xx+r,yy),(xx,yy+r)],mix(color,FOAM,.17))


def _smooth_path(points):
    """Rounded Catmull-Rom interpolation through the soda stream waypoints."""
    pp=[points[0],*points,points[-1]]
    result=[]
    for a,b,c,d in zip(pp,pp[1:],pp[2:],pp[3:]):
        for t in np.linspace(0,1,13,endpoint=False):
            result.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+
                (2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+
                (-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in (0,1)))
    return result+[points[-1]]


def fizzuvius_landmark(art):
    """Single soda-volcano silhouette; do not use it in repeating rooms."""
    c=SceneryCanvas(art);rng=art.rand('fizzuvius')
    shape=[(.11,.72),(.19,.63),(.27,.57),(.33,.46),(.39,.40),(.43,.32),(.47,.315),(.50,.35),(.55,.326),(.59,.35),(.64,.46),(.69,.49),(.76,.61),(.89,.72)]
    c.poly(shape,(157,89,65));c.poly([(.11,.72),(.28,.60),(.40,.40),(.47,.326),(.49,.40),(.43,.52),(.37,.72)],(184,112,78))
    c.poly([(.50,.35),(.55,.326),(.59,.35),(.64,.46),(.69,.49),(.76,.61),(.89,.72),(.57,.72),(.59,.56)],(133,72,55))
    c.line(shape[1:-1],(221,161,115),.0034)
    for x,y,w,h in [(.26,.675,.11,.105),(.37,.63,.09,.12),(.64,.65,.11,.13),(.76,.71,.12,.095)]:
        _candy_rock(c,rng,x,y,w,h,(188,118,87))
    # A continuous, amber-brown soda channel and a pale froth rim, not glowing lava.
    stream=_smooth_path([(.53,.354),(.515,.405),(.56,.45),(.52,.50),(.57,.55),(.54,.61),(.61,.69),(.59,.72)])
    c.line(stream,(104,56,45),.026);c.line(stream,(174,93,50),.018)
    c.line([(x-.004,y) for x,y in stream],(235,169,101),.004)
    for k in range(22):
        t=rng.uniform(0,1);x=.52+rng.uniform(-.05,.05)*t;y=.347-t*.105
        r=rng.uniform(.003,.010)*(1+.3*t)
        _bubble(c,x,y,r)
    return _finish(art,c,'soda volcano')


def fizzuvius_sugar_ridges(art):
    c=SceneryCanvas(art);rng=art.rand('sugar ridges')
    c.rect(0,.69,1,1,(159,92,66))
    for x,w,h in [(.13,.16,.16),(.25,.18,.24),(.42,.13,.13),(.56,.19,.26),(.72,.14,.19),(.88,.17,.22)]:
        _candy_rock(c,rng,x,.70,w,h,rng.choice([(193,122,91),(183,110,89),(204,143,103)]))
    _ground(c,.69,.022,2.7,[(197,133,95),(171,102,72),(150,83,61)])
    return _finish(art,c,'sugar ridges')


def _bubble(c,x,y,r,color=FOAM):
    # Thin, open-looking rim painted over a solid background only if attached.
    # The empty inner area is genuinely transparent when above the pool.
    pts=[(x+r*math.cos(t),y+r*math.sin(t)) for t in np.linspace(0,math.tau,35)]
    c.line(pts,mix(color,SODA,.12),max(.0012,r*.17))
    c.oval(x-r*.32,y-r*.32,r*.18,r*.13,FOAM)


def _pool(c,rng,x,y,w,h):
    c.oval(x,y,w,h,(125,76,53));c.oval(x,y-.004,w*.97,h*.88,(226,168,117))
    c.oval(x,y-.005,w*.88,h*.69,SODA);c.oval(x,y-.009,w*.84,h*.56,(168,90,51))
    for k in range(6):
        yy=y-h*.30+k*h*.10;xx=x+rng.uniform(-.50,.50)*w
        c.line([(xx-w*.11,yy),(xx+w*.11,yy)],rng.choice([(207,136,77),(232,168,108)]),.002)
    for k in range(20):
        xx=x+rng.uniform(-.72,.72)*w;yy=y+rng.uniform(-.37,.32)*h
        r=rng.uniform(.0018,.0053);_bubble(c,xx,yy,r)
    for k in range(9):
        xx=x+rng.uniform(-.50,.50)*w;yy=y-h-rng.uniform(.01,.12)
        r=rng.uniform(.0025,.0085);_bubble(c,xx,yy,r)


def fizzuvius_soda_springs(art):
    c=SceneryCanvas(art);rng=art.rand('soda springs')
    c.rect(0,.71,1,1,(171,103,72))
    for x,y,w,h in [(.15,.636,.10,.036),(.40,.594,.125,.046),(.67,.663,.14,.047),(.89,.605,.068,.031)]:
        # The bank and pool share one card, including reflected foam and bubbles.
        c.poly([(x-w*1.22,y+h*.8),(x-w*1.04,y-h*.4),(x-w*.62,y-h*.87),
                (x+w*.57,y-h*.87),(x+w*1.11,y-h*.3),(x+w*1.16,y+h*.7),
                (x+w*.82,.735),(x-w*.85,.735)],(192,125,85))
        _pool(c,rng,x,y,w,h)
        for dx in (-.86,.83):
            _candy_rock(c,rng,x+w*dx,y+h*.35,w*.30,rng.uniform(.025,.062),(222,158,113))
    return _finish(art,c,'soda springs')


def fizzuvius_soda_channels(art):
    c=SceneryCanvas(art);rng=art.rand('soda channels')
    c.rect(0,.72,1,1,(147,84,61))
    for x,w,h in [(.14,.20,.26),(.40,.25,.32),(.73,.29,.25),(.91,.10,.14)]:
        y=.70;_candy_rock(c,rng,x,y,w,h,(205,132,101))
        # Fractured sugar cliffs, broken by connected amber cola spillways.
        xx=x+w*.09;top=y-h*.57
        path=_smooth_path([(xx-w*.14,top),(xx-w*.04,top+.025),(xx+w*.02,top+.08),(xx-w*.03,y-.012),(xx+w*.08,y+.01)])
        c.line(path,(116,62,43),.025);c.line(path,(158,80,42),.019)
        c.line([(u-.004,v) for u,v in path],(233,168,98),.0034)
        c.oval(path[-1][0],y+.012,w*.22,.014,(126,66,42));c.oval(path[-1][0],y+.009,w*.19,.008,(192,115,62))
        for k in range(5):
            _bubble(c,xx+rng.uniform(-.022,.022),y-rng.uniform(.006,.069),rng.uniform(.002,.005))
    return _finish(art,c,'soda channels')
