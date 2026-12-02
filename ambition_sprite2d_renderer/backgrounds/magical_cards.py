"""Independent scenery for Mary-O's Starlight Kingdom and Starless Hollow.

Retain the established STARLIGHT, STARDUNE and STARLESS palettes. These
cards contain no interactive stars, castles, doors, gates or moon discs.
Freestanding shapes avoid the wrap shoulders; terrain and trim share the
same depth with their supporting objects.
"""
from __future__ import annotations

import math
import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .forest_grove import _profile
from .outdoors import STARLIGHT, STARDUNE, STARLESS
from .parts import cloud_mask


def _finish(a, c, tag):
    layer = c.layer()
    a.grain(layer, tag, 1.0)
    return layer


def _star(c, x, y, r, fill, edge=None, turn=0):
    points = [(x+r*(1 if i%2==0 else .45)*math.cos(turn-math.pi/2+i*math.pi/5),
               y+r*(1 if i%2==0 else .45)*math.sin(turn-math.pi/2+i*math.pi/5))
              for i in range(10)]
    c.poly(points, edge or fill)
    if edge is not None:
        c.poly([(x+(u-x)*.82,y+(v-y)*.82) for u,v in points],fill)
        c.poly([(x,y),points[0],points[9]],mix(fill,(255,255,255),.28))


def _sky(a, palette, dawn=False):
    p=palette
    layer=a.opaque(a.ramp([(0,p['top']),(.27,p['high']),(.44,p['mid']),
                          (.58,p['glow']),(.78,p['far']),(1,p['hill'])]))
    envelope=4*a.u*(1-a.u)
    for tag,y,h,cells in [('high vapor',.33,.065,4.),('low cloud',.46,.075,3.)]:
        mask=cloud_mask(a,tag,y,h,cells=cells,cover=.42,soft=.06,stretch=3.4)
        a.tint(layer,mask*envelope,p['cloud_shade'],.54)
        a.tint(layer,mask*envelope*np.exp(-((a.v-y+.018)/.045)**2),p['cloud'],.72)
    img,pen=a.drawing(); rng=a.rand('little stars')
    for _ in range(48 if not dawn else 17):
        x=rng.uniform(.035,.965);y=rng.uniform(.08,.45 if not dawn else .32)
        r=rng.uniform(.0008,.0037);pen.ellipse(x,y,r)
        if r>.003:
            pen.line([(x-r*2,y),(x+r*2,y)],r*.6)
            pen.line([(x,y-r*2),(x,y+r*2)],r*.6)
    a.tint(layer,a.mask_of(img)*envelope,p['star'],.62)
    a.grain(layer,'open sky',1.35)
    return layer


def starlight_open_sky(a):
    return _sky(a, STARLIGHT)


def stardune_morning_sky(a):
    return _sky(a, STARDUNE, dawn=True)


def _terrain(c, base, amp, phase, colors):
    xs=np.linspace(0,1,321); line=_profile(xs,base,amp,phase)
    for drop,col in zip((0,.015,.057,.125),colors):
        c.poly([(float(x),float(y+drop)) for x,y in zip(xs,line)]+[(1,1),(0,1)],col)
    return lambda x: float(_profile(x,base,amp,phase))


def _hill(c,x,foot,w,h,col,light):
    top=[(x+w*math.cos(math.pi*i/40),foot-h*math.sin(math.pi*i/40)**.66) for i in range(41)]
    c.poly(top+[(x-w,foot+.022),(x+w,foot+.022)],col)
    c.line(top[3:38],light,.003)
    for t in (.20,.46,.73):
        xx=x+w*(t*1.3-.64); yy=foot-h*(.36+.23*math.sin(t*math.pi))
        c.oval(xx,yy,w*.030,h*.027,mix(col,light,.42))
        c.oval(xx+w*.048,yy+h*.09,w*.023,h*.019,mix(col,light,.30))
    # Small bands follow the shoulder rather than making a fake 3D side face.
    c.line([(x-w*.72,foot-h*.22),(x-w*.32,foot-h*.30),(x+w*.15,foot-h*.27)],mix(col,light,.42),.002)


def starlight_rolling_hills(a):
    c=SceneryCanvas(a);rng=a.rand('pastel rolling hills');p=STARLIGHT
    c.rect(0,.65,1,1,p['far'])
    for x,w,h in [(.13,.11,.16),(.28,.17,.22),(.51,.09,.11),(.66,.13,.19),(.86,.12,.15)]:
        color=rng.choice([(156,196,182),(178,181,207),(141,191,187),(169,203,191)])
        _hill(c,x,.65,w,h,color,mix(color,p['glow'],.43))
    _terrain(c,.655,.018,1.8,[(145,199,183),(137,190,176),(125,177,173),(117,168,166)])
    return _finish(a,c,'pastel hills')


def _lancet(c,x,y,bottom,w,color):
    # Rounded shoulders meeting at a point, rather than a rectangular pane.
    c.poly([(x-w,y+w*.95),(x-w*.80,y+w*.48),(x,y),(x+w*.80,y+w*.48),
            (x+w,y+w*.95),(x+w,bottom),(x-w,bottom)],color)


def _house(c,rng,x,base,w,h,variant,depth):
    p=STARLIGHT; ink=mix((103,87,150),p['far'],depth); cream=mix(p['glow'],p['mid'],depth)
    walls=mix(rng.choice([(219,179,224),(243,201,203),(180,214,206)]),p['far'],depth)
    roof=mix(rng.choice([(166,112,179),(116,143,193),(196,122,164)]),p['far'],depth)
    top=base-h; left=x-w/2;right=x+w/2
    c.rect(left,top,right,base,walls);c.rect(left,base-.009,right,base,ink)
    if variant==0:
        points=[(left-.008,top),(x-w*.26,top-h*.22),(x,top-h*.48),(right+.008,top)]
    elif variant==1:
        points=[(left-.007,top),(left,top-h*.16),(x-w*.25,top-h*.39),(x+w*.25,top-h*.39),(right,top-h*.16),(right+.007,top)]
    else:
        points=[(left-.007,top),(left,top-h*.13),(x,top-h*.54),(right,top-h*.13),(right+.007,top)]
    c.poly(points,roof);c.line(points[:-1],mix(roof,cream,.38),.002)
    c.rect(left-.004,top,right+.004,top+.005,ink)
    for k in range(1,4):
        yy=top+h*k/4;c.line([(left+.004,yy),(right-.004,yy)],mix(walls,ink,.16),.001)
    for xx in (x-w*.24,x+w*.24):
        _lancet(c,xx,top+h*.20,top+h*.51,w*.115,ink)
        _lancet(c,xx,top+h*.24,top+h*.47,w*.073,cream)
        c.line([(xx,top+h*.28),(xx,top+h*.47)],walls,.0015)
    _lancet(c,x,base-h*.34,base-.008,w*.16,ink)
    c.line([(x,base-h*.25),(x,base-.01)],mix(roof,cream,.38),.0014)
    if variant==2:
        _star(c,x,top-h*.27,w*.105,cream,ink)


def starlight_rooftop_quarters(a):
    c=SceneryCanvas(a);rng=a.rand('distant star town')
    surface=_terrain(c,.665,.012,1.2,[(166,195,191),(153,186,182),(143,173,178),(130,159,171)])
    for x,w,h in [(.075,.07,.12),(.16,.08,.16),(.26,.08,.105),(.41,.10,.19),(.51,.08,.13),(.68,.11,.14),(.79,.075,.20),(.9,.07,.10)]:
        _house(c,rng,x,surface(x)+.004,w,h,rng.randrange(3),.29)
    return _finish(a,c,'starlight masonry')


def _star_tree(c,rng,x,foot,h,w):
    bark=(114,93,139); shadow=(103,125,155); mid=(129,184,175);lit=(175,222,199)
    top=foot-h; lean=rng.uniform(-.035,.035)
    c.poly([(x-w*.12,foot),(x-w*.08,foot-h*.44),(x+lean-w*.05,top+h*.11),
            (x+lean+w*.08,top+h*.11),(x+w*.10,foot-h*.32),(x+w*.20,foot)],bark)
    for sign in (-1,1):
        c.line([(x,foot-h*.42),(x+sign*w*.20,foot-h*.59),(x+sign*w*.46,foot-h*.73)],bark,.009)
    # Layered round, slightly scalloped crowns; a stylized platformer tree.
    for dx,dy,rx,ry in [(-.36,.29,.56,.37),(.42,.24,.49,.39),(0,0,.65,.46),(-.48,.03,.42,.34),(.48,-.05,.39,.34)]:
        cx=x+lean+w*dx;cy=top+h*.22+w*dy
        c.oval(cx,cy,w*rx,w*ry,shadow)
        c.oval(cx-.003,cy-.005,w*rx*.91,w*ry*.91,mid)
        c.oval(cx-.009,cy-.011,w*rx*.52,w*ry*.56,mix(mid,lit,.58))
    for dx,dy,r in [(-.51,.12,.14),(.28,-.21,.15),(.56,.23,.115),(-.08,.43,.11)]:
        _star(c,x+lean+w*dx,top+h*.22+w*dy,w*r,(250,226,167),(183,157,155),rng.uniform(-.2,.2))


def starlight_star_orchard(a):
    c=SceneryCanvas(a);rng=a.rand('orchard');surface=_terrain(c,.645,.013,.4,[(101,164,156),(123,185,167),(109,157,155),(89,134,145)])
    for x,h,w in [(.13,.21,.058),(.24,.14,.04),(.44,.24,.065),(.70,.19,.055),(.85,.24,.064)]:
        _star_tree(c,rng,x,surface(x)+.006,h,w)
    for i in range(44):
        x=rng.uniform(.025,.975);y=surface(x)+rng.uniform(.008,.045);h=rng.uniform(.009,.026)
        c.line([(x,y),(x+.003,y-h)],(100,143,142),.0016)
        _star(c,x+.003,y-h,rng.uniform(.003,.006),rng.choice([(232,193,215),(244,226,181),(182,204,230)]))
    return _finish(a,c,'star fruit garden')


def starlight_moon_arcades(a):
    c=SceneryCanvas(a);p=STARLIGHT; stone=(179,163,200); shade=(133,133,176); cream=(229,211,213)
    # A continuous band on the same card as the piers. Cut openings are real
    # transparency so town and hills can scroll independently behind them.
    c.rect(0,.398,1,.478,stone);c.rail(.398,.012,cream,p['glow'],shade)
    n=5;pitch=1/n
    for i in range(n+1):
        x=i*pitch
        c.rect(x-.021,.46,x+.021,.697,stone)
        c.rect(x-.021,.46,x-.014,.697,cream)
        c.rect(x+.013,.46,x+.021,.697,shade)
        for y in (.46,.655,.684):
            c.rect(x-.028,y,x+.028,y+.014,shade);c.rect(x-.028,y,x+.028,y+.004,cream)
    for i in range(n):
        x=(i+.5)*pitch;r=pitch/2-.019;cy=.542
        # Polygon extends into the continuous upper band and then follows
        # the semicircular arch from one pier to the other.
        arc=[(x+r*math.cos(math.pi*k/32),cy-r*math.sin(math.pi*k/32)) for k in range(33)]
        c.poly([(x+r,.45),(x-r,.45),*reversed(arc)],stone)
        c.line(arc,shade,.010);c.line([(x+(u-x)*1.07,cy+(v-cy)*1.07) for u,v in arc],cream,.005)
        for k in range(1,9):
            theta=math.pi*k/9;u=x+r*math.cos(theta);v=cy-r*math.sin(theta)
            c.line([(u,v),(x+(u-x)*1.12,cy+(v-cy)*1.12)],shade,.0012)
        _star(c,x,.422,.012,p['star'],shade)
    c.rect(0,.697,1,1,shade);c.rail(.697,.009,stone,cream,shade)
    return _finish(a,c,'moon arcade')


def stardune_rolling_sands(a):
    c=SceneryCanvas(a);p=STARDUNE
    # Smooth dune crests, flatter seams; each band is part of the same sand.
    xs=np.linspace(0,1,321)
    # Broad, asymmetrical dunes with gentle windward and steeper lee slopes.
    for base,amp,phase,colors in ((.55,.100,.4,[(237,185,152),(250,211,173),(243,194,153),(223,169,135)]),
                                  (.635,.073,2.5,[(226,164,130),(243,193,150),(225,164,130),(215,147,120)])):
        wave=np.sin(math.tau*1.5*xs+phase+.65*np.sin(math.tau*1.5*xs+phase))
        line=base+amp*np.sin(math.pi*xs)**2*wave
        for drop,col in zip((0,.008,.035,.11),colors):
            c.poly(list(zip(xs,line+drop))+[(1,1),(0,1)],col)
    xs=np.linspace(0,1,200)
    for base,amp,phase in ((.635,.027,4.),(.68,.019,1.3),(.72,.022,2.3)):
        c.line([(float(x),float(_profile(x,base,amp,phase))) for x in xs],(237,187,146),.0024)
    return _finish(a,c,'dune grains')


def _palm(c,rng,x,foot,h,lean):
    top=(x+lean,foot-h);pts=[]
    for i in range(15):
        t=i/14;pts.append((x+lean*t*t,foot-h*t))
    c.line(pts,(144,107,125),.014);c.line([(u-.003,v) for u,v in pts],(206,154,138),.004)
    for i in range(1,10):
        t=i/11;u=x+lean*t*t;v=foot-h*t;c.line([(u-.006,v+.002),(u+.006,v-.002)],(139,103,116),.0016)
    tx,ty=top
    for i in range(8):
        ang=-math.pi+.14+i*(math.pi-.28)/7;length=rng.uniform(.062,.097)*(h/.19)**.5
        dx=math.cos(ang)*length;dy=math.sin(ang)*length
        stem=[];left=[];right=[]
        for j in range(19):
            t=j/18;u=tx+dx*t;v=ty+dy*t+length*.56*t*t
            width=.012*math.sin(math.pi*t)**.8
            stem.append((u,v));left.append((u-width*math.sin(ang),v+width*math.cos(ang)));right.append((u+width*math.sin(ang),v-width*math.cos(ang)))
        c.poly(left+right[::-1],(90,146,148));c.poly(stem+right[::-1],(130,185,161));c.line(stem,(178,204,164),.0014)
    for u in (-.008,.004,.011):c.oval(tx+u,ty+.01,.006,.008,(198,146,119))


def stardune_oasis_groves(a):
    c=SceneryCanvas(a);rng=a.rand('oases');surface=_terrain(c,.621,.019,2.5,[(211,157,128),(237,189,145),(217,166,130),(198,145,125)])
    # Small pools with shore and reeds on the same card.
    for x,w in ((.215,.076),(.715,.084)):
        y=surface(x)+.015;c.oval(x,y,w,.025,(226,184,147));c.oval(x,y,w*.88,.018,(117,179,179))
        for j in range(4):
            yy=y-.009+j*.004;c.line([(x-w*.55,yy),(x+w*.38,yy)],(179,214,196),.0015)
        for sign in (-1,1):
            for j in range(5):
                u=x+sign*w*(.74+j*.028);v=y+.012
                c.line([(u,v),(u+sign*.006,v-rng.uniform(.012,.027))],(118,151,140),.0022)
    for x,h,l in ((.12,.18,.003),(.325,.24,.014),(.59,.19,.017),(.83,.25,-.019),(.88,.14,.0)):
        _palm(c,rng,x,surface(x)+.009,h,l)
    return _finish(a,c,'oasis')


def stardune_lantern_road(a):
    c=SceneryCanvas(a);rng=a.rand('road stones');surface=_terrain(c,.641,.012,3.8,[(211,163,141),(235,194,155),(222,172,139),(198,148,124)])
    for x in np.linspace(.035,.965,23):
        y=surface(x)+.009;w=rng.uniform(.009,.025);c.oval(x,y,w,.006,(175,133,134));c.line([(x-w*.6,y-.003),(x+w*.3,y-.004)],(238,206,169),.0016)
    for x,h in ((.13,.16),(.37,.12),(.63,.18),(.86,.14)):
        foot=surface(x);top=foot-h
        c.rect(x-.008,top,x+.008,foot,(109,126,151));c.rect(x-.007,top,x-.004,foot,(184,177,177))
        for y in (foot-.019,top+.01):c.rect(x-.013,y,x+.013,y+.008,(145,132,156))
        c.oval(x,top,.023,.023,(175,133,155));c.oval(x,top,.017,.017,(236,196,160));_star(c,x,top,.013,(255,238,186),(212,158,138))
    return _finish(a,c,'dune road lamps')


def starless_quiet_wall(a):
    p=STARLESS;layer=a.opaque(a.ramp([(0,p['black']),(.30,p['wall']),(.50,p['air']),(.76,p['wall']),(1,p['black'])]))
    env=4*a.u*(1-a.u);noise=a.noise('purple rock',cells=6.,octaves=4,stretch=3.2)
    a.tint(layer,smoothstep(.41,.78,noise)*env,p['rock'],.44)
    # Restrained pink luminescence in horizontal rock seams; no repeating moon.
    a.tint(layer,np.exp(-((a.v-.47)/.085)**2)*env,p['rift'],.26)
    a.grain(layer,'hollow stone',1.35);return layer


def _rib(c,x,y,w,h,side):
    p=STARLESS
    points=[(x-w*.60,y),(x+w*.60,y),(x+w*.54,y+side*h*.14),(x+w*.29,y+side*h*.42),
            (x+w*.12,y+side*h*.73),(x,y+side*h),(x-w*.13,y+side*h*.71),(x-w*.39,y+side*h*.39)]
    c.poly(points,p['rock']);c.poly([points[0],points[7],points[6],points[5],(x-w*.11,y+side*h*.48),(x-w*.28,y)],p['rock_light'])
    c.line([points[1],points[2],points[3],points[4],points[5]],(44,27,76),.003)
    # Bands and fractures stay on the narrowing rock body.
    for t in (.16,.35,.54):
        half=w*.30*(1-t);v=y+side*h*t
        c.line([(x-half,v),(x-half*.35,v+side*.008),(x+half*.48,v-side*.004)],(72,47,115),.002)
    c.line([(x-w*.13,y),(x-w*.085,y+side*h*.24),(x-w*.04,y+side*h*.46)],(95,67,135),.002)


def starless_cavern_ribs(a):
    c=SceneryCanvas(a);p=STARLESS
    c.rect(0,0,1,.295,p['rock']);c.rail(.289,.009,(40,25,69),(69,43,105),p['rock'])
    for x,w,h in ((.13,.13,.15),(.31,.095,.23),(.48,.06,.12),(.70,.14,.21),(.86,.12,.13)):
        _rib(c,x,.295,w,h,1)
    surface=_terrain(c,.685,.025,2.6,[(43,29,76),(60,38,94),(35,22,60),p['rock']])
    for x,w,h in ((.17,.14,.17),(.41,.09,.11),(.61,.15,.19),(.85,.11,.15)):
        _rib(c,x,surface(x)+.018,w,h,-1)
    return _finish(a,c,'hollow ribs')


def starless_star_nests(a):
    c=SceneryCanvas(a);p=STARLESS;rng=a.rand('sleeping star deposits')
    surface=_terrain(c,.645,.018,2.9,[(48,33,80),(68,45,102),(39,27,68),p['rock']])
    # Mineral-like star-shaped growths without faces, distinct from NPC stars.
    for x,w,h in ((.17,.12,.15),(.39,.1,.08),(.66,.15,.17),(.88,.085,.10)):
        foot=surface(x);_rib(c,x,foot,w,h,-1)
        for j in range(8):
            t=rng.uniform(.10,.66);u=x+rng.uniform(-w*.25,w*.25)*(1-t);v=foot-h*t;r=rng.uniform(.007,.014)
            col=rng.choice([(187,164,143),(208,184,150),(140,183,193),(181,130,177)])
            _star(c,u,v,r,col,(106,82,128),rng.uniform(-.5,.5))
    return _finish(a,c,'hollow star deposits')
