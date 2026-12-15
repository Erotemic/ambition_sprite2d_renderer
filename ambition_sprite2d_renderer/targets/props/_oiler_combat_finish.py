"""Material and force for the two Oiler combat sheets.

The logical frame, row clock and event anchors do not change. The geometric
construction stays legible on top of the physical impulse. Use the shared
steam and brass materials; do not add a persistent magic aura to Oiler.
"""
from __future__ import annotations

import math

from PIL import Image

from ...authoring.fx_motion import Billow, Effect, cloud_burst, sparks, fade, polar
from . import _oiler_fx_parts as fx
from ._strike_fx_common import swing_point

HOT = (255, 250, 220)
AMBER = (255, 183, 66)
COPPER = (147, 68, 22)
COOL = (159, 197, 206)
OIL = (29, 36, 35)
OIL_MID = (58, 63, 49)
OIL_EDGE = (161, 115, 48)


def luminous(c, points, widths, alpha, *, warm=AMBER, core=HOT):
    """A tapered stroke with a darker material edge and a bright center."""
    if len(points) < 2 or alpha <= .003:
        return
    c.ribbon(points, [w * 1.8 for w in widths], COPPER, alpha * .34)
    c.ribbon(points, [w * 1.23 for w in widths], COPPER, alpha * .8)
    c.ribbon(points, widths, warm, alpha, core=core, core_ratio=.38)


def radial_release(c, o, p, radius, *, seed=21, aspect=1., energy=1., angle=0., spread=math.tau):
    """Compression, an expanding front, then ballistic metal sparks."""
    a = fade(p, .04, .42) * energy
    tail = fade(p, .36, .95)
    c.glow(o, radius * .85, AMBER, .44 * a, aspect=aspect)
    for j in range(9):
        theta = angle - spread/2 + spread * (j+.5)/9
        r = radius * (.38+.37*fx.ease_out(p)) * (.75+.25*math.sin(j*2.4)**2)
        pts = [polar(o, theta, r*t, aspect) for t in (.08,.4,.77,1.)]
        luminous(c,pts,[.25,2.3*a,1.1*a,.03],a)
    c.pressure_wave(o, radius*(.22+.78*fx.ease_out(p)), 1.5+2.4*(1-p), COOL,
                    .72*tail*energy, aspect=aspect, phase=p*6)
    if a > .01:
        c.glint(o, radius*.32*(1-.6*p), HOT, a, angle=.14, aspect=aspect, arms=4)
    sparks(c,o,p,seed=seed,count=13,speed=radius*1.7,angle=angle,spread=spread,
           gravity=24.,colors=(fx.BRASS_HI,AMBER,HOT),alpha=tail*energy,length=radius*.26,size=1.5)


def oil_nozzle(c, o, a):
    x,y=o
    fx.disc(c,(x-3,y),9,fx.BRASS,a,rim=fx.INK,grow=1.5)
    c.ellipse((x+2,y),4.5,7.3,fx.STEEL_DARK,a)
    c.ellipse((x+3,y),3,5.8,OIL,a)
    c.arc((x-3,y),7,-2.5,1.7,1.9,fx.BRASS_HI,a,core=HOT)


def oil_stream(c, p, *, extent=1., alpha=1.):
    """A continuous horizontal oil jet. Its emitter is x22; target is x104."""
    phase=math.tau*p
    o=(22.,64.)
    end=22+82*extent
    n=max(8,round(64*extent)); points=[]; widths=[]
    for i in range(n+1):
        u=i/n; x=fx.lerp(25.,end,u)
        y=64+(2.4*math.sin(phase-12*u)+1.2*math.sin(2*phase-25*u))*u
        w=fx.lerp(4.8,12.,u)*(1+.14*math.sin(phase-17*u))
        w*=1-.18*max(0,(u-.86)/.14)
        points.append((x,y));widths.append(w)
    # Body is opaque liquid, with broad shaded surface bands, not magic light.
    c.ribbon(points,[w+1.5 for w in widths],fx.INK,alpha)
    c.ribbon(points,widths,OIL,alpha)
    c.ribbon([(x,y-w*.12) for (x,y),w in zip(points,widths)], [w*.72 for w in widths],OIL_MID,alpha)
    c.ribbon([(x,y-w*.56) for (x,y),w in zip(points,widths)], [w*.21 for w in widths],OIL_EDGE,alpha*.9)
    c.ribbon([(x,y-w*.63) for (x,y),w in zip(points,widths)], [w*.065 for w in widths],fx.OIL_SHEEN,alpha*.9)
    # Individual streaks advance along the liquid. Both phase and lifetime wrap.
    for j in range(8):
        u=(p+j/8)%1
        x=fx.lerp(30.,end,u); w=(6+9*u)*extent
        if x<30 or x>end-2: continue
        y=64+math.sin(phase-12*u)*2.2+math.sin(j*2.4)*w*.5
        l=min(12.,x-24.,end-x+3)
        if l>1:
            c.ribbon([(x-l,y+1),(x-l*.45,y),(x,y-.7)],[.05,.7, .13],fx.OIL_SHEEN,alpha*.64*math.sin(math.pi*u)**.5)
    for j in range(12):
        u=(p*1.+j/12)%1
        x=22+extent*(12+79*u)
        side=1 if j%2 else -1
        y=64+side*(4+u*23)*extent+math.sin(j*4.1+phase)*2
        a=alpha*math.sin(math.pi*u)**.65
        fx.droplet(c,(x,y),(x-6*extent,y-side*3),1.1+1.45*u,a)
    oil_nozzle(c,o,alpha)


def geyser_stream(c,p):
    # A body-upright downwards exhaust. Mirror only after this rotation.
    # The stream is centered below the feet by the authored Vfx event.
    layer=Effect(c.size,scale=c.scale)
    oil_stream(layer,p)
    c.image.alpha_composite(layer.image.transpose(Image.Transpose.ROTATE_270))


def geyser_emerge(c,p):
    # At the feet: oil spreads along the surface before the upward impulse.
    q=fx.ease_out(fx.between(0.,.68,p)); a=fade(p,.63,1.)
    o=(64.,64.);r=12+31*q
    fx.oil_lobe(c,o,r,3+4*q,a,sheen=1.)
    for j in range(9):
        t=(j-4)/4; x=64+t*r*.85; h=(1-abs(t)*.62)*(5+21*q)
        pts=[(64+t*r*.45,64),(x-t*4,64-h*.65),(x+t*7,64-h)]
        c.ribbon(pts,[2.8,3.5*(1-.6*p),.09],fx.INK,a)
        c.ribbon(pts,[1.7,2.3*(1-.6*p),.04],OIL_EDGE,a,core=fx.OIL_SHEEN,core_ratio=.28)
        fx.droplet(c,pts[-1],pts[1],1.3+(j%3)*.3,a*.9)
    c.arc(o,9+28*q,math.pi,math.pi,1.9,fx.OIL_SHEEN,fade(p,.1,.56),aspect=.23,core=HOT)


def geyser_impact(c,p):
    o=(92.,64.); a=fade(p,.42,.96); q=fx.ease_out(p)
    # The liquid folds backward from contact and divides into thick droplets.
    for j in range(8):
        ang=math.pi+(j-3.5)*.43
        r=fx.lerp(10,39,q)*(1-.05*(j%3))
        pts=[polar(o,ang,t*r) for t in (.08,.38,.76,1.)]
        w=(8.5-abs(j-3.5))*(1-.48*p)
        c.ribbon(pts,[w*.58,w,w*.43,.07],fx.INK,a)
        c.ribbon(pts,[w*.4,w*.75,w*.31,.03],OIL_MID,a,core=OIL_EDGE,core_ratio=.26)
    fx.oil_lobe(c,(o[0]-3,o[1]),11+7*q,7+5*q,a,sheen=.9)
    for j,part in enumerate(fx.particles(91,16,math.pi,2.8)):
        t=max(0,p-part.delay)
        if not t:continue
        x,y=polar(o,part.angle,7+57*part.speed*t)
        y+=32*t*t
        fx.droplet(c,(x,y),polar((x,y),part.angle+math.pi,8*part.speed),1.4+part.size,a)
    c.arc(o,10+23*q,math.pi/2,math.pi,2.,fx.OIL_SHEEN,fade(p,.1,.56),aspect=.7,core=HOT)


def pressure_vent(c,p):
    a=fade(p,.54,.98); head=.12+.88*fx.ease_out(fx.between(0.,.45,p))
    tail=.9*fx.between(.22,.92,p)
    start,end=(27.,64.),(111.,64.)
    b=fx.jet_billows(start,end,head,tail,r0=4.,r1=16.,count=13,wobble=4,phase=p*7)
    fx.steam(c,b,phase=p*6,opacity=a,palette=fx.STEAM,detail=2.)
    oil_nozzle(c,(22.,64.),fade(p,.43,.9))
    for j in range(3):
        x=fx.lerp(33,108,head); x0=fx.lerp(28,100,tail)
        if x>x0:
            c.ribbon([(x0,64+(j-1)*2),(fx.lerp(x0,x,.55),64+(j-1)*5),(x,64+(j-1)*10)], [.12,1.8,.05],HOT,fade(p,.12,.5))


def cog_motion(c,p,original):
    # The seeker leaves short world-locked marks. Keep them small and radial.
    o=(64.,64.); a=fade(p,.18,.8); r=21*(1-.32*p)
    for j in range(3):
        angle=-math.tau*p+j*math.tau/3
        pts=[polar(o,angle+t,r+7+t*2) for t in (-1.7,-1.2,-.7,0.)]
        luminous(c,pts,[.05,1.5,2.4,.18],a)
    original(c,p)
    c.glint((55,54),6, HOT,fade(p,.05,.36),angle=.25,arms=4)


def steam_eruption(c,p,original):
    # Original hit centre, offset right of the event origin.
    o=(87.,64.)
    a=fade(p,.13,.64)
    cloud_burst(c,o,p,38,palette=fx.HOT_STEAM,seed=413,rise=9,opacity=.87*fade(p,.48,1.),count=19,core_life=.44)
    original(c,p)
    radial_release(c,o,p,30,energy=.92,seed=73)
    for side in (-1,1):
        pts=[(o[0]-19,64+side*7),(o[0]-12-7*p,64+side*(13+10*p)),(o[0]+8,64+side*(24+9*p))]
        luminous(c,pts,[.15,2.5,0.03],a*.75)


def rule_finish(c,p,original):
    original(c,p)
    x=fx.lerp(74.,122.,fx.ease_out(fx.between(0.,.3,p)))
    a=fade(p,.2,.65)
    c.glow((x-8,64),16,AMBER,a*.4,aspect=.65)
    luminous(c,[(max(6,x-52),64-10),(x-23,64-12),(x-2,64-2)], [.05,1.7,.12],a)
    c.glint((min(119,x-2),64),9,HOT,a,aspect=.8,angle=.2)
    sparks(c,(min(115,x-5),64),p,seed=61,count=7,speed=48,angle=math.pi,spread=2.2,gravity=13,alpha=a,length=9)


def circle_rotation(c,p):
    o=(64.,64.); r=38.; q=fx.ease_out(p); a=fade(p,.76,1.)
    theta=fx.lerp(-math.pi*.85,math.pi*.35,q)
    c.glow(o,45,AMBER,.12*a)
    c.arc(o,r,0,math.tau,1.3,fx.BRASS_DARK,a)
    c.line([(14,64),(114,64)],COOL,.8,.42*a);c.line([(64,14),(64,114)],COOL,.8,.42*a)
    for j in range(16):
        t=j*math.tau/16
        c.line([polar(o,t,r-2),polar(o,t,r+4 if j%4==0 else r+2)],fx.BRASS_HI,1.05,a*.85)
    # The material stroke ends exactly at the moving unit vector.
    for k in range(3):
        pts=[polar(o,theta-1.4+(1.4*i/36),r+k*2) for i in range(37)]
        luminous(c,pts,[.07+2.2*(i/36)**1.6 for i in range(37)],a*(1-.24*k))
    end=polar(o,theta,r)
    c.line([o,end],fx.BRASS_HI,2.1,a);c.line([end,(end[0],64)],COOL,.9,a*.62)
    c.glint(end,7.8,HOT,a,angle=theta)


def circle_burst(c,p,original):
    o=(64.,64.);q=fx.ease_out(p);a=fade(p,.08,.63)
    c.glow(o,52,AMBER,.38*a)
    for j in range(4):
        theta=j*math.tau/4+q*1.4
        pts=[polar(o,theta+1.2*i/28,fx.lerp(33,48,q)) for i in range(29)]
        luminous(c,pts,[.05+4.4*math.sin(math.pi*i/28)**.65 for i in range(29)],a)
    original(c,p)
    radial_release(c,(26.,64.),p,23,aspect=.85,energy=.85,angle=0.,spread=math.pi,seed=92)


def governor_finish(c,p,original):
    theta=fx.lerp(.25,1.15,fx.ease_out(fx.between(0.,.8,p)))
    rx=math.sin(theta)*44; cy=30+math.cos(theta)*44
    speed=fx.between(.07,.6,p);a=fade(p,.78,1.)*speed
    phi=math.tau*(1.4*p+2.2*p*p)
    for j in range(2):
        pts=[polar((64,cy),phi+j*math.pi-2.1+2.1*i/35,rx,aspect=.28) for i in range(36)]
        luminous(c,pts,[.06+3.2*(i/35)**1.4 for i in range(36)],a*.9)
    original(c,p)
    sparks(c,(64,cy),p,seed=57,count=8,speed=50,gravity=26,colors=(AMBER,HOT,fx.BRASS),alpha=a,length=9)


def piston_finish(c,p,original):
    original(c,p)
    x=fx.lerp(34.,122.,fx.ease_out(fx.between(0.,.28,p)))
    o=(min(104.,x-4),64.)
    radial_release(c,o,p,20,seed=65,aspect=.78,angle=math.pi,spread=3.,energy=.83)
    a=fade(p,.19,.75)
    for side in (-1,1):
        pts=[(max(5.,x-58),64+side*8),(max(9.,x-27),64+side*(16+8*p)),(min(123.,x),64+side*6)]
        luminous(c,pts,[.05,2.7,.1],a)


def knuckle_finish(c,p,original):
    original(c,p)
    radial_release(c,(72,64),p,39,aspect=.83,energy=.88,angle=0.,spread=math.tau,seed=16)


def spiral_finish(c,p,original,curve):
    head=.1+.83*fx.between(0.,.33,p)**.8
    unwind=fx.ease_out(fx.between(.38,1.,p));a=fade(p,.55,1.)
    d=fx.Diagram(c,1.75)
    pts=[d.at(curve(head*i/80,-.7*unwind,unwind)) for i in range(81)]
    widths=[.2+4.2*(i/80)**.9 for i in range(81)]
    luminous(c,pts,widths,a*.88)
    original(c,p)
    if p>.30:
        radial_release(c,(64,64),(p-.30)/.70,34,energy=.86,seed=81)


def solid_finish(c,p,original,project,edges):
    # Use the same icosahedron and separation law as the original wireframe.
    d=fx.Diagram(c,1.5);grow=.82+.18*fx.ease_out(fx.between(0.,.15,p))
    v=project(.35+.9*p,.42+.25*p,22*grow)
    burst=fx.between(.36,1.,p);fly=16*fx.ease_out(burst);a=fade(p,.50,1.)
    c.glow((64,64),43,AMBER,.24*fade(p,.28,.85))
    edge_set={tuple(sorted(e)) for e in edges}; faces=[]
    for i in range(len(v)):
        for j in range(i+1,len(v)):
            if (i,j) not in edge_set:continue
            for k in range(j+1,len(v)):
                if (i,k) in edge_set and (j,k) in edge_set:faces.append((i,j,k))
    for face in sorted(faces,key=lambda f:sum(v[i][2] for i in f)):
        xyz=[v[i] for i in face];mx=sum(q[0] for q in xyz)/3;my=sum(q[1] for q in xyz)/3
        front=sum(q[2] for q in xyz)>0; mag=math.hypot(mx,my) or 1
        dx,dy=mx/mag*fly,my/mag*fly; shrink=1-.68*burst
        pts=[d.at((mx+(x-mx)*shrink+dx,my+(y-my)*shrink+dy)) for x,y,z in xyz]
        tone=fx.BRASS if front else COOL
        c.poly(pts,tone,a*(.16+.19*front)*(1-.52*burst))
        c.line(pts+[pts[0]],tone,.75,a*.56)
    original(c,p)
    if p>.34:radial_release(c,(64,64),(p-.34)/.66,48,energy=.8,seed=27)


def standing_finish(c,p,original):
    d=fx.Diagram(c,2.7);a=fade(p,.54,1.);q=fx.ease_out(p)
    # Two pressure fronts move outward at the same ground elevation.
    for side in (-1,1):
        x=side*(30+34*q); o=d.at((x,0)); r=min((12+11*q)*d.k,max(2.,min(o[0],128-o[0])-4))
        pts=[(o[0]+side*r*math.cos(t),o[1]-r*.72*math.sin(t)) for t in [math.pi*i/32 for i in range(33)]]
        luminous(c,pts,[.03+2.6*math.sin(math.pi*i/32)**.7 for i in range(33)],a*.95)
        fx.steam(c,[Billow((o[0]-side*j*4,o[1]-3-j*.5),4+j,3+j*.5,.8) for j in range(5)],phase=p*5,opacity=a*.8,palette=fx.DUST,ground=o[1]+.5)
        sparks(c,d.at((side*30,0)),p,seed=82+int(side>0),count=9,speed=48,angle=-math.pi/2+side*.6,spread=1.7,gravity=100,alpha=a,length=8)
    original(c,p)


def rising_finish(c,p,original):
    # Preserve the original vector scale (2.1), but make the impulse visible.
    d=fx.Diagram(c,2.1);base=d.at((0,0));a=fade(p,.38,.95)
    top=fx.lerp(10,54,fx.ease_out(fx.between(0.,.4,p)))
    bottom=54*fx.between(.45,.95,p)**1.4
    if top>bottom:
        for j in range(3):
            pts=[d.at(((-1+j)*4*(1-u),-fx.lerp(bottom,top,u))) for u in (0.,.3,.65,1.)]
            luminous(c,pts,[.1,2.4,1.1,.03],a*.82)
        for j in range(2):
            y=fx.lerp(bottom,top,(p+j*.35)%1)
            c.arc(d.at((0,-y)),14+6*p,0,math.tau,1.7,fx.BRASS_HI,a*.74,aspect=.27,core=HOT)
    original(c,p)
    sparks(c,base,p,seed=43,count=12,speed=70,angle=-math.pi/2,spread=1.2,gravity=45,alpha=a,length=11)


def impulse_finish(c,p,original):
    d=fx.Diagram(c,1.9);x=fx.lerp(14.,44.,fx.ease_out(fx.between(0.,.3,p)))
    start=44*fx.between(.3,.9,p)**1.5;a=fade(p,.32,.95)
    if x>start:
        for side in (-1,1):
            pts=[d.at((start,side*1)),d.at((fx.lerp(start,x,.55),side*5)),d.at((x,0))]
            luminous(c,pts,[.08,3.5,.07],a)
    original(c,p)
    radial_release(c,(min(109.,d.at((x,0))[0]),64.),p,14,aspect=.7,angle=math.pi,spread=2.7,energy=.76,seed=34)


def caster_strike(c,path,pal,p):
    x,y=swing_point(path,.82);o=(min(164,max(28,x)),min(68,max(28,y)))
    a=fade(p,.09,.54)
    c.arc(o,9+7*p,-math.pi*.6,math.pi*1.15,1.4,fx.BRASS_HI,a,aspect=.77,core=HOT)
    # Fine tick marks and sparks identify the end of his construction.
    for j in range(4):
        t=.27+j*.14; x,y=swing_point(path,t)
        c.line([(x,y-3),(x,y+3)],fx.CREAM,.9,a*(.5+j*.11))
    radial_release(c,o,p,20,aspect=.64,energy=.8,seed=101)


def brawler_strike(c,path,pal,p):
    x,y=swing_point(path,.77);o=(min(159,max(29,x)),min(66,max(29,y)))
    a=fade(p,.24,.91)
    cloud_burst(c,o,p,19,palette=fx.HOT_STEAM,seed=32,rise=3,aspect=.72,opacity=.64*a,count=7,core_life=.36)
    radial_release(c,o,p,28,aspect=.77,energy=.96,seed=52)
    # The piston compression is a pair of fronts, not a magic rune.
    for j in range(2):
        c.arc((o[0]-4-j*8,o[1]),8+12*p,math.pi*.5,math.pi,1.5,fx.STEEL,fade(p,.1,.65)*.75,aspect=1.3,core=HOT)
