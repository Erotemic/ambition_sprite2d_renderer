"""Detached bureaucratic/relativity VFX authored for the Patent Clerk.

Brass instruments, stamped ink, and optical geometry. The same Lorentz boost
drives the reference lattice and simultaneity slice, while local clocks and
mechanical apparatus convey the Clerk's thought experiments. All drawing is
authored in the shared supersampled Canvas.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.rig import smoothstep
from ._character_vfx_common import (
    Canvas,
    fade,
    make_spec,
    mix,
    publish_canonical,
    publish_catalog,
    sheet_files,
)

TARGET_NAME = "patent_clerk_vfx"
FX = {"cue_family": "patent_clerk", "residency": "OwnedByCharacter", "fade": "OverItsLife"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)
CENTER = (72.0, 72.0)
TAU = math.tau
Point = tuple[float, float]
RGBA = tuple[int, int, int, int]

ROWS = [
    ("stamp_mass", 8, 48),
    ("stamp_energy", 8, 48),
    ("stamp_moving", 8, 48),
    ("stamp_at_rest", 8, 48),
    ("reference_frame_grid", 12, 70),
    ("relative_velocity_arrows", 10, 56),
    ("clock_sync", 10, 62),
    ("clock_desync", 10, 62),
    ("proper_time_tick", 12, 66),
    ("mass_energy_exchange", 11, 58),
    ("light_cone", 9, 52),
    ("simultaneity_slice", 12, 62),
    ("elevator_frame", 10, 60),
    ("known_result_stamp", 9, 54),
]

# The Clerk's apparatus is brass, enamel, dark ink, and optical blue glass.
# Gold indicates an instrument/reference, blue light, and vermilion matter.
OUTLINE = (36, 30, 39, 255)
INK = (52, 52, 70, 255)
PAPER = (255, 242, 209, 255)
PAPER_WARM = (204, 178, 132, 255)
MASS = (214, 80, 66, 255)
ENERGY = (59, 193, 234, 255)
BLUE = (70, 128, 205, 255)
WHITE = (234, 252, 255, 255)
BRASS = (222, 169, 71, 255)
GOLD = (255, 231, 150, 255)
DARK_BLUE = (29, 51, 82, 255)
RED = (173, 44, 50, 255)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b-a)*t


def _unit(t: float) -> float:
    return max(0., min(1., t))


def _step(p: float, start: float, end: float) -> float:
    return smoothstep(_unit((p-start)/(end-start)))


def _oneshot_alpha(p: float) -> float:
    return _step(p, -.10, .12)*(1.-_step(p, .77, 1.))


def _add(a: Point, b: Point) -> Point:
    return a[0]+b[0], a[1]+b[1]


def _polar(center: Point, radius: float, a: float) -> Point:
    return center[0]+radius*math.cos(a), center[1]+radius*math.sin(a)


def _between(a: Point, b: Point, t: float) -> Point:
    return _lerp(a[0],b[0],t), _lerp(a[1],b[1],t)


def _tone(color: RGBA, light: float) -> RGBA:
    return mix(color, WHITE if light >= 0 else OUTLINE, abs(light))


def _poly(c: Canvas, points: list[Point], color: RGBA, q: float, edge: float = 1.3) -> None:
    c.polygon(points, fade(color,q), fade(OUTLINE,.94*q) if edge else None, edge)


def _beam(c: Canvas, a: Point, b: Point, color: RGBA, width: float, q: float) -> None:
    if q < .008 or math.dist(a,b) < .02:
        return
    c.line([a,b], fade(color,.10*q), width+7)
    c.line([a,b], fade(_tone(color,-.35),.85*q), width+2)
    c.line([a,b], fade(color,q), width)
    c.line([a,b], fade(_tone(color,.88),.96*q), max(.75,width*.32))


def _ribbon(c: Canvas, points: list[Point], color: RGBA, width: float, q: float) -> None:
    """A swept strip with a tapered cross section and a bright optical edge."""
    if q < .008 or width < .05:
        return
    edges: list[list[Point]] = [[],[],[]]
    for i,(x,y) in enumerate(points):
        a,b=points[max(i-1,0)],points[min(i+1,len(points)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        mag=max(.001,math.hypot(dx,dy))
        half=width*.5*(.10+.90*math.sin(math.pi*i/(len(points)-1))**.6)
        nx,ny=-dy/mag*half,dx/mag*half
        for edge,s in zip(edges,(-1.,-.48,1.)):
            edge.append((x+nx*s,y+ny*s))
    c.polygon(edges[0]+edges[2][::-1],fade(_tone(color,-.25),.85*q),fade(_tone(color,-.5),.8*q),.7)
    c.polygon(edges[0]+edges[1][::-1],fade(_tone(color,.78),.95*q))
    c.line(edges[0],fade(WHITE,.78*q),.8)


def _flash(c: Canvas, center: Point, r: float, color: RGBA, q: float) -> None:
    if q < .008:
        return
    c.star(center,r,fade(color,.24*q),points=4,inner=.18)
    c.star(center,r*.73,fade(color,.94*q),points=4,inner=.22)
    c.star(center,r*.38,fade(WHITE,q),points=4,inner=.3)


def _lens(c: Canvas, center: Point, r: float, color: RGBA, q: float) -> None:
    if r < .05 or q < .008:
        return
    c.ellipse(center,r+3,fill=fade(color,.15*q))
    c.ellipse(center,r,fill=fade(_tone(color,-.40),q),outline=fade(OUTLINE,q),width=1.2)
    c.ellipse(_add(center,(-r*.09,-r*.13)),r*.79,fill=fade(color,q))
    c.ellipse(_add(center,(-r*.26,-r*.31)),r*.32,fill=fade(_tone(color,.86),q))
    c.arc(center,r*.79,r*.79,35,145,fade(_tone(color,.56),.9*q),1.)


def _rail(c: Canvas, a: Point, b: Point, color: RGBA, q: float, width: float = 4.) -> None:
    """Machined brass/enamel strut: dark outline, broad body, inset edge."""
    c.line([a,b],fade(OUTLINE,q),width+2.6)
    c.line([a,b],fade(_tone(color,-.20),q),width)
    c.line([_add(a,(-.65,-.65)),_add(b,(-.65,-.65))],fade(_tone(color,.63),q),max(.75,width*.27))


def _chamfer(center: Point, w: float, h: float, corner: float) -> list[Point]:
    x,y=center; a,b=w*.5,h*.5
    return [(x-a+corner,y-b),(x+a-corner,y-b),(x+a,y-b+corner),(x+a,y+b-corner),
            (x+a-corner,y+b),(x-a+corner,y+b),(x-a,y+b-corner),(x-a,y-b+corner)]


def _sign(c: Canvas, text: str, color: RGBA, center: Point, q: float, width: float = 106., height: float = 27.) -> None:
    """A heavy printed classification imprint, not a floating UI panel."""
    _poly(c,_chamfer(center,width,height,4),_tone(color,-.28),q,1.4)
    _poly(c,_chamfer(center,width-5,height-5,2.5),PAPER,.98*q,.8)
    c.polygon(_chamfer(center,width-10,height-10,2),outline=fade(color,.85*q),width=1.)
    scale=min(3.0,(width-16)/(4*len(text)-1))
    c.pixel_text(center,text,fade(_tone(color,-.30),q),scale=scale)


def _stamp_head(c: Canvas, y: float, color: RGBA, q: float, compression: float) -> None:
    """Side-on rubber stamp head, with turned wood handle and metal collar."""
    x=72.; h=8.-compression
    # The foot's lower edge is the contact surface.
    _poly(c,_chamfer((x,y-h*.5),94,h,2.),_tone(color,-.38),q)
    _poly(c,_chamfer((x,y-h-4),86,9,2.5),BRASS,q)
    c.line([(34,y-h-7),(110,y-h-7)],fade(GOLD,q),1.6)
    neck=y-h-9
    _poly(c,[(63,neck),(65,neck-12),(58,neck-17),(60,neck-23),
             (84,neck-23),(86,neck-17),(79,neck-12),(81,neck)],(115,61,41,255),q)
    c.ellipse((72,neck-23),15,5,fill=fade((171,98,57,255),q),outline=fade(OUTLINE,q),width=1.2)
    c.line([(64,neck-19),(68,neck-13),(67,neck-3)],fade((234,160,93,255),.92*q),2.3)


def _stamp_contact(p: float) -> float:
    # Arrive on the third frame, compress at contact, then lift clear.
    return 47+22*_step(p,.0,2/7)-27*_step(p,3/7,.80)


def _classification_stamp(c: Canvas, p: float, text: str, color: RGBA) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    hit=_step(p,.21,2/7)
    after=_step(p,2/7,.87)
    # The ink is deposited only after the face reaches the target.
    if hit > .008:
        y=78+5*math.sin(math.pi*after)
        for side in (-1,1):
            for i in range(5):
                a=math.pi*(.06+.13*i)
                dx=side*(31+21*after+5*math.cos(a))
                dy=(9+19*after)*math.sin(a)*(1 if i%2 else -1)
                start=(72+dx-side*(7+4*after),y+dy*.6)
                end=(72+dx,y+dy)
                _beam(c,start,end,color,1.4+1*(i%2),q*hit*(1-after)**1.2)
        _sign(c,text,color,(72,y),q*hit,width=110,height=28)
        for side in (-1,1):
            _flash(c,(72+side*(48+8*after),y-9),12+5*after,color,q*hit*(1-after))
    # Lift away quickly, leaving just the ink mark on the target.
    head_q=q*(1-_step(p,.46,.77))
    if head_q > .008:
        _stamp_head(c,_stamp_contact(p),color,head_q,2*math.sin(math.pi*_step(p,.18,.48)))
        if p < .29:
            for x in (29,115):
                _beam(c,(x,_stamp_contact(p)-19),(x,_stamp_contact(p)-7),GOLD,1.7,head_q*.65)


def _stamp_mass(c: Canvas,p: float) -> None:
    _classification_stamp(c,p,"MASS",MASS)


def _stamp_energy(c: Canvas,p: float) -> None:
    _classification_stamp(c,p,"ENERGY",ENERGY)


def _stamp_moving(c: Canvas,p: float) -> None:
    _classification_stamp(c,p,"MOVING",BLUE)


def _stamp_at_rest(c: Canvas,p: float) -> None:
    _classification_stamp(c,p,"AT REST",BRASS)


# Spacetime coordinates are (x, ct) with positive time upward. Boosting a
# primed event to the lab uses the inverse Lorentz transform. Both axes and
# the grid derive from the same transform; no independent decorative skew.
def _beta(p: float) -> float:
    return .60*math.sin(TAU*(p%1.))


def _boost(x: float, t: float, beta: float) -> Point:
    gamma=1/math.sqrt(1-beta*beta)
    return gamma*(x+beta*t),gamma*(t+beta*x)


def _screen(x: float,t: float) -> Point:
    return 72+x,72-t


def _boost_screen(x: float,t: float,beta: float) -> Point:
    return _screen(*_boost(x,t,beta))


def _arrow(c: Canvas,a: Point,b: Point,color: RGBA,q: float,width: float=8.) -> None:
    length=math.dist(a,b)
    if q < .008 or length < 1.:
        return
    ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
    nx,ny=-uy,ux
    def at(s,t):
        return a[0]+ux*s+nx*t,a[1]+uy*s+ny*t
    head=min(width*1.6,length*.48)
    tip=length-head
    pts=[at(0,-width*.25),at(tip,-width*.42),at(tip,-width*.8),b,
         at(tip,width*.8),at(tip,width*.42),at(0,width*.25)]
    _poly(c,pts,color,q)
    c.polygon([at(0,-width*.23),at(tip,-width*.39),at(tip,-width*.73),b,at(tip,-.4),at(0,-.4)],fade(_tone(color,.66),.95*q))
    c.line([at(1,0),at(tip+head*.73,0)],fade(WHITE,.84*q),.9)


def _reference_frame_grid(c: Canvas,p: float) -> None:
    phase=p%1.; beta=_beta(phase)
    # Fixed laboratory coordinate axes. The boosted grid is a transparent
    # glass-like lattice, not a filled rectangular UI surface.
    for k in (-40,-20,20,40):
        c.line([_screen(k,-48),_screen(k,48)],fade(BLUE,.20),.9)
        c.line([_screen(-48,k),_screen(48,k)],fade(BLUE,.20),.9)
    _rail(c,(15,72),(129,72),BRASS,.70,2.5)
    _rail(c,(72,129),(72,15),BRASS,.70,2.5)
    corners=[_boost_screen(x,t,beta) for x,t in [(-30,-30),(30,-30),(30,30),(-30,30)]]
    c.polygon(corners,fade(DARK_BLUE,.22))
    for k in (-30,-15,15,30):
        for ends in [((k,-30),(k,30)),((-30,k),(30,k))]:
            a,b=(_boost_screen(x,t,beta) for x,t in ends)
            _beam(c,a,b,BLUE,1.8,.68)
    for k in (-15,15):
        for l in (-15,15):
            _lens(c,_boost_screen(k,l,beta),2.4,ENERGY,.95)
    for point in corners:
        _lens(c,point,3.6,BRASS,.95)
    _arrow(c,_boost_screen(-30,0,beta),_boost_screen(30,0,beta),ENERGY,.98,4.5)
    _arrow(c,_boost_screen(0,-30,beta),_boost_screen(0,30,beta),ENERGY,.98,4.5)
    # A light pulse walks along a null ray (not a massive particle).
    u=phase
    a=_boost_screen(0,0,beta); b=_boost_screen(23,23,beta)
    _beam(c,a,b,WHITE,1.4,.60)
    _lens(c,_between(a,b,u),3.8,ENERGY,math.sin(math.pi*u)**.4)
    _lens(c,CENTER,4.7,BRASS,1.)


def _velocity_lengths(p: float) -> tuple[float,float]:
    a=_step(p,.05,.86)
    return 23+34*a,57-34*a


def _relative_velocity_arrows(c: Canvas,p: float) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    lengths=_velocity_lengths(p)
    # Same origin, opposite directions, changing magnitudes. Motion streaks
    # are detached from the arrowhead so the arrow keeps its precise length.
    _rail(c,(72,33),(72,111),BRASS,.83*q,3.)
    for direction,y,color,length in ((1,51,ENERGY,lengths[0]),(-1,93,MASS,lengths[1])):
        start=(72.,y); end=(72+direction*length,y)
        for k in range(3):
            y2=y+(k-1)*14
            d=3+((p*2+k/3)%1)*9
            _ribbon(c,[(72-direction*d+direction*length*.62*j/16,y2) for j in range(17)],color,3.0,q*.35)
        _arrow(c,start,end,color,q,11.)
        _lens(c,start,4.,BRASS,q)
        # Scale ticks stay on the baseline rather than in a boxed panel.
        for i in range(1,5):
            x=72+direction*i*12
            c.line([(x,y+12),(x,y+16+(i%2)*2)],fade(_tone(color,.55),.72*q),1.1)
    _flash(c,CENTER,8.,GOLD,q)


def _clock(c: Canvas, center: Point,r: float,angle: float,color: RGBA,q: float,*,
           second: float|None=None) -> None:
    """Pocket chronometer with machined rim, dial, applied hour indices and
    one indication. A second hand is optional and explicitly parameterized.
    """
    if q < .008:
        return
    x,y=center
    # Crown is attached to the actual body, not a floating decoration.
    _poly(c,_chamfer((x,y-r-3),r*.40,6,1.5),BRASS,q)
    c.ellipse(center,r,fill=fade(_tone(BRASS,-.48),q),outline=fade(OUTLINE,q),width=1.8)
    c.ellipse(center,r-1.6,fill=fade(BRASS,q))
    c.arc(center,r-2,r-2,190,306,fade(GOLD,q),2.3)
    c.arc(center,r-2,r-2,15,136,fade(_tone(BRASS,-.4),q),2.2)
    c.ellipse(center,r-4.2,fill=fade(INK,q),outline=fade(GOLD,.8*q),width=.9)
    c.ellipse(center,r-5.6,fill=fade(PAPER,q))
    c.arc(center,r-6.8,r-6.8,195,300,fade(WHITE,.94*q),1.0)
    for i in range(12):
        a=TAU*i/12-math.pi/2
        c.line([_polar(center,r*(.61 if i%3==0 else .70),a),_polar(center,r*.78,a)],fade(INK,.94*q),1.8 if i%3==0 else 1.)
    # A diamond-shaped counterweighted pointer; dark silhouette on paper.
    tip=_polar(center,r*.66,angle)
    back=_polar(center,r*.20,angle+math.pi)
    left=_polar(center,r*.11,angle+math.pi/2)
    right=_polar(center,r*.11,angle-math.pi/2)
    _poly(c,[tip,left,back,right],_tone(color,-.45),q,.9)
    c.line([center,tip],fade(color,q),1.2)
    if second is not None:
        c.line([_polar(center,r*.12,second+math.pi),_polar(center,r*.71,second)],fade(RED,q),1.1)
    _lens(c,center,r*.09,BRASS,q)


def _sync_gap(p: float) -> float:
    return 1.30*(1.-_step(p,.06,.65))


def _desync_gap(p: float) -> float:
    return 1.30*_step(p,.04,.70)


def _clock_pair(c: Canvas,p: float,sync: bool) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    gap=_sync_gap(p) if sync else _desync_gap(p)
    separation=26+4*_step(p,.1,.73)*(1 if not sync else -1)
    a,b=(72-separation,72.),(72+separation,72.)
    # Travelling synchronization signal; divergence produces two separating
    # curved wavefronts instead of just an X icon between the watches.
    if sync:
        for i in range(3):
            u=(p*1.75+i/3)%1.
            curve=[(a[0]+(b[0]-a[0])*j/24,72-29*math.sin(math.pi*j/24)*(1 if i%2==0 else -1)) for j in range(25)]
            _ribbon(c,curve,ENERGY,3.8,q*.38)
            _lens(c,curve[min(24,int(u*24))],2.9,ENERGY,q*math.sin(math.pi*u)**.5)
        _flash(c,CENTER,11+8*_step(p,.56,.75),GOLD,q*_step(p,.48,.68))
    else:
        for sign in (-1,1):
            r=24+14*_step(p,.10,.83)
            pts=[(72+sign*r*math.cos(-1.0+2*j/24),72+r*math.sin(-1+2*j/24)) for j in range(25)]
            _ribbon(c,pts,MASS if sign<0 else ENERGY,5.,q*.62)
        _flash(c,CENTER,11.,MASS,q*_step(p,.20,.45)*(1-_step(p,.62,.90)))
    base=-math.pi/2+1.0*p
    _clock(c,a,22,base-gap,BRASS,q)
    _clock(c,b,22,base+gap,BRASS if sync else BLUE,q)
    # An exact agreement marker persists through the synchronization hold.
    if sync:
        _lens(c,(72,108),4.,BRASS,q*_step(p,.53,.65))


def _clock_sync(c: Canvas,p: float) -> None:
    _clock_pair(c,p,True)


def _clock_desync(c: Canvas,p: float) -> None:
    _clock_pair(c,p,False)


def _proper_time_tick(c: Canvas,p: float) -> None:
    phase=p%1.
    # Two indications complete integer turns per loop, one at half the other
    # rate. This represents comparative elapsed proper time, not a change
    # in the local rate of a physical clock as seen in its own frame.
    for r,col,turns in ((43,ENERGY,1),(53,BLUE,2)):
        c.ellipse(CENTER,r,outline=fade(_tone(col,-.4),.80),width=3.)
        for i in range(16):
            a=TAU*i/16-math.pi/2
            _beam(c,_polar(CENTER,r-2,a),_polar(CENTER,r+2.4,a),col,1.,.65)
        a=TAU*turns*phase-math.pi/2
        pts=[_polar(CENTER,r,a-.95+.95*j/24) for j in range(25)]
        _ribbon(c,pts,col,8.,.95)
        _lens(c,_polar(CENTER,r,a),3.7,col,.96)
    _clock(c,CENTER,30,TAU*phase-math.pi/2,BRASS,1.,second=2*TAU*phase-math.pi/2)


def _exchange_amount(p: float) -> float:
    return _step(p,.07,.77)


def _matter_cube(c: Canvas,center: Point,r: float,q: float) -> None:
    if r < .3 or q < .008:
        return
    x,y=center
    # A faceted massive block (orthographic projection), no fake drop shadow.
    top=[(x,y-r),(x+r*.92,y-r*.48),(x,y),(x-r*.92,y-r*.48)]
    front=[top[3],top[2],(x,y+r),(x-r*.92,y+r*.48)]
    side=[top[2],top[1],(x+r*.92,y+r*.48),(x,y+r)]
    for points,col in [(front,MASS),(side,_tone(MASS,-.42)),(top,_tone(MASS,.42))]:
        _poly(c,points,col,q,1.1)
    c.line([top[3],top[0],top[1]],fade(_tone(MASS,.85),q),1.4)
    if r>8:
        c.line([(x-r*.67,y-r*.32),(x-r*.19,y-r*.06)],fade(_tone(MASS,.55),.9*q),1.8)


def _mass_energy_exchange(c: Canvas,p: float) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    amount=_exchange_amount(p)
    # Visual volume of the solid decreases with its remaining mass; energy
    # grows as a packet of light, not as an independently created object.
    r=25*(1-amount)**(1/3)
    origin=(38.,72.); receiver=(103.,72.)
    if r>.3:
        _matter_cube(c,origin,r,q)
    flow=math.sin(math.pi*amount)**.6
    if flow>.008:
        for i in range(4):
            phase=TAU*(p+i/4)
            pts=[(38+65*j/32,72+math.sin(math.pi*j/32)*(10+3*i)*math.sin(phase+5*j/32)) for j in range(33)]
            _ribbon(c,pts,ENERGY if i%2 else GOLD,3+3*flow,q*flow)
    radius=23*math.sqrt(amount)
    if radius>.3:
        for i in range(5):
            a=TAU*i/5+p*2.4
            pts=[_polar(receiver,radius*(.28+.86*j/24),a+1.7*j/24) for j in range(25)]
            _ribbon(c,pts,ENERGY,8*math.sqrt(amount),q*.9)
        _lens(c,receiver,max(.8,radius*.62),ENERGY,q)
        _flash(c,receiver,radius*1.1,GOLD,q*.94)
    # A small stamped equation identifies the thought experiment. It is
    # secondary to the transfer animation, not the primary visual.
    if .1 < amount < 1.:
        c.pixel_text((72,113),"E=MC2",fade(GOLD,q*.94),scale=2.2,shadow=fade(OUTLINE,q*.75))


def _light_cone(c: Canvas,p: float) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    # Exact null boundaries x = +/-ct in equal units. The interior shows
    # successive wavefronts in a spacetime diagram, not a spatial spotlight.
    reach=10+46*_step(p,.03,.72)
    for direction,color in ((1,ENERGY),(-1,BLUE)):
        end1=_screen(-reach,direction*reach); end2=_screen(reach,direction*reach)
        c.polygon([CENTER,end1,end2],fade(color,q*(.27 if direction>0 else .15)))
        for j in range(1,5):
            t=reach*j/5
            a,b=_screen(-t,direction*t),_screen(t,direction*t)
            _beam(c,a,b,color,1.2,q*(.6 if direction>0 else .36))
        for side in (-1,1):
            end=_screen(side*reach,direction*reach)
            _beam(c,CENTER,end,color,4.0 if direction>0 else 2.5,q*(1 if direction>0 else .7))
            for i in range(2):
                u=(p*1.5+i*.45)%1.
                _lens(c,_between(CENTER,end,u),2.7,color,q*math.sin(math.pi*u)**.6)
    # Lab axes are intentionally restrained and do not obscure the cone.
    c.line([(10,72),(134,72)],fade(GOLD,.63*q),1.3)
    c.line([(72,10),(72,134)],fade(GOLD,.42*q),1.)
    _flash(c,CENTER,15.,GOLD,q)


def _simultaneity_angle(p: float) -> float:
    return -math.atan(_beta(p))


def _simultaneity_event(x: float,p: float) -> Point:
    # t' = 0 implies ct = beta*x. Intersection with the stationary
    # laboratory worldline x=constant; beta always subluminal.
    return _screen(x,_beta(p)*x)


def _simultaneity_slice(c: Canvas,p: float) -> None:
    phase=p%1.
    # Stationary laboratory worldlines. Selected events move along them as
    # simultaneity changes. Old (laboratory t=0) events remain fixed and dim.
    for x in (-48,-24,0,24,48):
        a,b=_screen(x,-50),_screen(x,50)
        _beam(c,a,b,BLUE,1.9,.66)
        for t in (-36,-18,18,36):
            c.line([_screen(x-2.7,t),_screen(x+2.7,t)],fade(BLUE,.70),1.1)
        _lens(c,_screen(x,0),2.5,BLUE,.60)
    _beam(c,_screen(-57,0),_screen(57,0),BLUE,1.3,.55)
    a,b=_simultaneity_event(-55,phase),_simultaneity_event(55,phase)
    # The highlighted slice is spacelike, bounded strictly between the two
    # null directions. Wide beveled brass edges make its slope readable.
    _beam(c,a,b,BRASS,5.5,1.)
    for x in (-48,-24,0,24,48):
        pos=_simultaneity_event(x,phase)
        _lens(c,pos,4.5,GOLD,1.)
    # A scanning optical glint distinguishes forward and backward sweeps
    # without inventing a different simultaneity plane.
    _flash(c,_between(a,b,phase),7.,WHITE,math.sin(math.pi*phase)**.45)


def _elevator_offset(p: float) -> float:
    return -19*_unit(p)**2


def _elevator_frame(c: Canvas,p: float) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    dy=_elevator_offset(p)
    top,bottom=38+dy,121+dy
    # Open cage side elevation: real rigid struts, floor and roof, with a
    # freely floating test mass. In an inertial view the cabin accelerates
    # upward while the mass remains at its initial position.
    for x in (38,106):
        for j in range(3):
            y=top+7+j*23
            _ribbon(c,[(x-13,y+35*k/18) for k in range(19)],ENERGY,3.,q*.55*_step(p,.03,.60))
    c.rect((42,top+5,102,bottom-6),fill=fade(DARK_BLUE,.18*q))
    for x in (39,105):
        _rail(c,(x,top+4),(x,bottom-4),BRASS,q,5.5)
        for y in (top+11,bottom-12):
            _lens(c,(x,y),2.8,BRASS,q)
    _poly(c,_chamfer((72,top),82,10,3),_tone(BRASS,-.18),q)
    _poly(c,_chamfer((72,bottom),82,12,3),_tone(BRASS,-.18),q)
    c.line([(35,bottom-3),(109,bottom-3)],fade(GOLD,.97*q),1.6)
    c.line([(35,top-2),(109,top-2)],fade(GOLD,.97*q),1.6)
    # Rulers attached to the accelerating frame expose relative displacement.
    for y in range(1,7):
        yy=top+8+10*y
        c.line([(45,yy),(49+(y%2)*2,yy)],fade(GOLD,.9*q),1.1)
    _lens(c,(72,72),9.0,ENERGY,q)
    _flash(c,(72,72),11.,WHITE,.50*q)
    for x in (22,122):
        _arrow(c,(x,top+30),(x,top+8),ENERGY,q*.85,6.)


def _known_result_stamp(c: Canvas,p: float) -> None:
    q=_oneshot_alpha(p)
    if q < .008:
        return
    # A real paper dossier unfolds (rather than a translucent rectangle).
    open_amount=_step(p,-.04,.27)
    y0=72-44*open_amount; y1=72+44*open_amount
    pts=[(39,y0),(91,y0),(106,y0+15*open_amount),(106,y1),(39,y1)]
    _poly(c,pts,PAPER,q,1.6)
    _poly(c,[(91,y0),(106,y0+15*open_amount),(91,y0+15*open_amount)],PAPER_WARM,q,.8)
    if open_amount>.65:
        for j,length in enumerate((43,48,33,48,38)):
            y=y0+20+j*8
            c.line([(46,y),(46+length,y)],fade(INK,.43*q),1.35)
    hit=_step(p,.33,.50)
    if hit>.008:
        # Two-line seal over the writing. Big enough to read at game scale.
        _sign(c,"KNOWN",RED,(72,62),q*hit,width=78,height=23)
        _sign(c,"RESULT",RED,(72,86),q*hit,width=78,height=23)
        local=_step(p,.45,.69)
        a,b,d=(96,100),(103,107),(120,86)
        if local>.008:
            points=[a,_between(a,b,min(1.,local/.32))] if local<.32 else [a,b,_between(b,d,(local-.32)/.68)]
            c.line(points,fade(OUTLINE,q*hit),7.5)
            c.line(points,fade(RED,q*hit),5.)
            c.line(points,fade(_tone(RED,.45),q*hit),1.8)
        after=_step(p,.42,.90)
        _flash(c,(31,67),15.,MASS,q*hit*(1-after))
        _flash(c,(113,65),15.,MASS,q*hit*(1-after))


DRAWERS = {
    "stamp_mass": _stamp_mass,
    "stamp_energy": _stamp_energy,
    "stamp_moving": _stamp_moving,
    "stamp_at_rest": _stamp_at_rest,
    "reference_frame_grid": _reference_frame_grid,
    "relative_velocity_arrows": _relative_velocity_arrows,
    "clock_sync": _clock_sync,
    "clock_desync": _clock_desync,
    "proper_time_tick": _proper_time_tick,
    "mass_energy_exchange": _mass_energy_exchange,
    "light_cone": _light_cone,
    "simultaneity_slice": _simultaneity_slice,
    "elevator_frame": _elevator_frame,
    "known_result_stamp": _known_result_stamp,
}

SPECS = {
    "stamp_mass": make_spec("classification_stamp", "Bureaucratic MASS classification imprint with a physical ink-slam read.", placement="target", relationship="impact", extra_anchor="target", rotate_safe=False, size=112),
    "stamp_energy": make_spec("classification_stamp", "Bureaucratic ENERGY classification imprint in the Clerk's cool energy color.", placement="target", relationship="impact", extra_anchor="target", rotate_safe=False, size=112),
    "stamp_moving": make_spec("classification_stamp", "MOVING classification imprint; deliberately administrative rather than magical.", placement="target", relationship="impact", extra_anchor="target", rotate_safe=False, size=112),
    "stamp_at_rest": make_spec("classification_stamp", "AT REST classification imprint with clock-gold ink.", placement="target", relationship="impact", extra_anchor="target", rotate_safe=False, size=112),
    "reference_frame_grid": make_spec("reference_frame", "A Lorentz-boosted lattice and its axes move together against fixed laboratory axes.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", rotate_safe=False, size=122),
    "relative_velocity_arrows": make_spec("reference_frame", "Complementary velocity arrows change length to express frame-dependent motion.", placement="world", orientation="positive_x_is_reference_forward", mirror_x=True, relationship="active", size=118),
    "clock_sync": make_spec("time", "Two brass chronometers converge to a synchronized indication as optical signals pass between them.", placement="world", relationship="active", size=118),
    "clock_desync": make_spec("time", "Two clocks diverge from a previously shared indication.", placement="target", relationship="active", extra_anchor="target", size=118),
    "proper_time_tick": make_spec("time", "A brass reference clock and optical indicators show periodic comparative rates.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", rotate_safe=False, size=116),
    "mass_energy_exchange": make_spec("mass_energy", "Dense matter contracts while an energy packet expands, linked by a traveling optical conversion stream.", placement="world", orientation="positive_x_is_conversion_direction", mirror_x=True, relationship="release", size=126),
    "light_cone": make_spec("spacetime_diagram", "Future and past light cones expand along exact null directions.", placement="target", relationship="active", extra_anchor="target", rotate_safe=False, size=132),
    "simultaneity_slice": make_spec("spacetime_diagram", "The spacelike t-prime=0 slice selects intersections with fixed laboratory worldlines.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", rotate_safe=False, size=128),
    "elevator_frame": make_spec("thought_experiment", "An open brass elevator cabin accelerates upward past a fixed free test mass.", placement="world", relationship="active", rotate_safe=False, size=126),
    "known_result_stamp": make_spec("bureaucratic_resolution", "Document-like known result receives a decisive authored check mark.", placement="target", relationship="aftermath", extra_anchor="target", rotate_safe=False, size=116),
}

ORIGINS = {name: CENTER for name, _, _ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Patent Clerk Detached VFX",
        character_context_id="special_patent_clerk",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        crop_margin=FRAME_SIZE[0] // 2,  # Keep the logical square; runtime honors atlas trim.
    )


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(
        target_name=TARGET_NAME,
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        crop_margin=FRAME_SIZE[0] // 2,
    )
