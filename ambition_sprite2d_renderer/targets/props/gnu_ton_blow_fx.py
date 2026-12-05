"""The effects of the giant gnu's blows through a portal (GNU-ton's fight).

A blow of the giant goes into a portal's line by its body and comes out of a
line by the player. These effects are the weight of it, drawn in the giant's
own ink and colours:

* ``gnu_blow_glint`` — a star of light where the limb will come out: the blow
  is cocked and goes NOW (it plays as the giant draws back the last of the way).
* ``gnu_blow_streak`` — the lines of speed of a limb that comes out of a line,
  drawn along +X (the way it comes); the game turns it to the line's normal.
* ``gnu_hammer_quake`` — a fist into the floor: the floor cracks, a ring of
  dust goes out flat along it each way, and stones jump.
* ``gnu_blow_impact`` — a blow that lands on a body: a burst, and its shards.

None of them is a portal: the game draws each portal (its portal
presentation). None has a shadow. Each frame is square: the game draws an
effect into a square (`draw_effect_clip`), turned by the pose it is given.

The sheet is OWNED by the giant (``owners``): it is decoded when the giant's
sheet is, as a fighter's effects are decoded with the fighter.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ...authoring.fx_motion import Effect, Billow, fade, particles, polar, sparks
from ...authoring.array_curves import smoothstep_between as array_smooth
from ._character_vfx_common import Canvas, make_spec, publish_canonical, publish_catalog, sheet_files

TARGET_NAME = "gnu_ton_blow_fx"
FX = {"cue_family": "gnu_ton", "residency": "OwnedByCharacter", "fade": "InItsFrames", "owners": ["npc_giant_gnu"]}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (256, 256)

ROWS = [
    ("gnu_blow_glint", 7, 40),
    ("gnu_blow_streak", 7, 33),
    ("gnu_hammer_quake", 10, 45),
    ("gnu_blow_impact", 8, 35),
    # Round 3: two blows that meet (Newton's third law), the scholar's power
    # on the giant's shoulders, the launch into space, and a puff of a push in
    # space.
    ("gnu_blow_clash", 9, 35),
    ("gnu_power_up", 12, 60),
    ("gnu_liftoff", 12, 50),
    ("gnu_thrust_puff", 7, 40),
    # The end of the fight: the golden apple falls on the beaten scholar's
    # head, and he wakes.
    ("gnu_apple_bonk", 14, 55),
]

# Logical coordinates match the encounter's floor offset (120 / 512 of
# the quad below its center). Keep that offset even as the dust expands.
CENTER = (128., 128.)
QUAKE_FLOOR = 188.
LIFTOFF_FLOOR = 208.
GOLD_RGB = (255, 178, 48)
HOT = (255, 240, 184)
WHITE_RGB = (255, 255, 246)
AMBER = (191, 72, 24)
DUST_PALETTE = ((73, 57, 45), (126, 100, 71), (188, 155, 106), (244, 219, 167))
ROCK_PALETTE = ((53, 40, 31), (109, 79, 52), (169, 133, 86), (237, 204, 146))
VAPOR = ((49, 65, 82), (99, 126, 142), (179, 204, 213), (243, 252, 249))
FIRE = ((131, 39, 21), (226, 89, 22), GOLD_RGB, HOT, WHITE_RGB)


def _ease(t):
    return 1 - (1 - t)**2.3


def _pulse(t, start, peak, end):
    """Finite-lived envelope, with independent ignition and cooling."""
    return float(array_smooth(start, peak, t) * (1-array_smooth(peak, end, t)))


def _ribbon(c, pts, widths, alpha, *, color=GOLD_RGB, core=HOT):
    """A warm outer sheath and a slender white-hot compression edge."""
    c.ribbon(pts, widths, AMBER if color == GOLD_RGB else color, alpha*.70)
    c.ribbon(pts, [w*.75 for w in widths], color, alpha, core=core, core_ratio=.36)


def _flash(c, origin, p, radius, *, stretch=1., seed=21):
    """Pressure-driven ignition, with staggered expanding flame tongues.

    Use independently advected curved tongues, not a rotating star polygon.
    The broad hot mass falls away before the ejecta do.
    """
    heat = fade(p, .10, .52)
    if heat <= 0:
        return
    q = _ease(p)
    c.glow(origin, radius*.92, GOLD_RGB, .48*heat, aspect=stretch)
    # The incandescent, irregular flash is one density field. Its broad
    # interior cools quickly; fine speed streaks peel off its surface.
    lobes = [Billow(origin, radius*.30, radius*.30*stretch, 1.)]
    for i, part in enumerate(particles(seed, 9)):
        a = part.angle
        reach = radius*(.62+.38*q)*(.65+.45*part.speed)
        bend = .28*math.sin(i*2.8)
        mid = polar(origin,a+bend*.30,reach*.30,stretch)
        lobes.append(Billow(mid,radius*.18*part.size,radius*.16*stretch*part.size,.83))
        # The whole path curves; no straight-sided triangular spokes.
        points=[]; widths=[]
        for k in range(17):
            u=k/16
            points.append(polar(origin,a+bend*math.sin(math.pi*u*.85),reach*(.20+.80*u),stretch))
            widths.append(max(.04,radius*.091*part.size*(1-.82*p)*math.sin(math.pi*u)**.88))
        _ribbon(c,points,widths,heat*.92)
    c.cloud(lobes,FIRE,phase=3.7*p,detail=1.4,opacity=heat,heat=.46,
            threshold=.18,softness=.12)
    c.glow(origin,radius*.28,WHITE_RGB,.82*heat,aspect=stretch)


def _stone(c, x, y, radius, spin, alpha, tone):
    """A rotating angular chip, with a lit fracture face and dark rind."""
    angles = (0., .89, 2.03, 3.25, 4.57, 5.45)
    points = [polar((x,y),spin+a,radius*(.77+.23*math.sin(a*2.8+tone*5))) for a in angles]
    c.poly(points, ROCK_PALETTE[0], alpha)
    mid = (x-.16*radius, y-.19*radius)
    for i,a in enumerate(angles):
        k = .5+.5*math.cos(spin+a+2.35)
        col = ROCK_PALETTE[1+min(2,int(k*3))]
        c.poly([mid,points[i],points[(i+1)%len(points)]],col,alpha)
    c.line([points[2],mid,points[5]],ROCK_PALETTE[0],max(.45,radius*.10),alpha*.62)


def _ground_chips(c, p, ground, *, seed, count, speed, scale=1.):
    """Fragments leave the contact in a fan, fall and disappear at the floor.

    Their fixed trajectories and individual spin prevent frame-to-frame
    teleporting. Smaller chips travel farther than larger ones.
    """
    for i, part in enumerate(particles(seed,count,-math.pi/2,math.pi*.94)):
        age = p-part.delay
        if age < 0:
            continue
        vx = math.cos(part.angle)*speed*part.speed/(.70+.30*part.size)
        vy = math.sin(part.angle)*speed*.67*part.speed
        x = 128 + vx*age*(1-.26*age)
        y = ground-3 + vy*age + speed*.60*age*age
        r = (2.0+3.8*part.size)*scale*(1-.16*age)
        if y+r>=ground or x-r<7 or x+r>249 or y-r<7:
            continue
        opacity = fade(p,.54,1.)*float(array_smooth(0,.08,age))
        _stone(c,x,y,r,part.spin*age+i*.9,opacity,part.tone)


def _dust_roll(c, p, ground):
    """Two low, independently curling wall jets, plus a thin central skirt.

    The wave front rolls over itself as the base remains on the floor. The
    hammer version deliberately stays below the fist, per the conductor's
    documented visibility constraint. Liftoff has a separate tall exhaust.
    """
    q = _ease(p)
    opacity = fade(p,.39,1.)*.96
    lobes=[]
    for sign in (-1,1):
        for j in range(7):
            # The envelope widens and separates from the center rather than
            # simply scaling a single dust blob.
            u=j/6
            reach=(11+86*q)*(.37+.63*u)
            radius=(11+11*q)*(1.10-.38*u)
            h=(5+11*q)*(1-.36*u)
            y=ground-3-h-4*math.sin(u*math.pi+p*4+sign*.4)
            lobes.append(Billow((128+sign*reach,y),radius*1.43,h*1.05,
                                 (.99-.16*u)*(.92-.28*p)))
        # A raised curling lip near the leading edge, not a tall central spire.
        lip=18+70*q
        lobes.extend([Billow((128+sign*lip,ground-10-12*q),16+10*q,12+6*q,.91),
                      Billow((128+sign*(lip-10),ground-15-17*q),12+5*q,10+4*q,.80)])
    lobes.append(Billow((128,ground-6),23+15*q,10+3*q,fade(p,.12,.58)))
    c.cloud(lobes,DUST_PALETTE,phase=4*p,detail=1.55+1.05*q,opacity=opacity,
            ground=ground,threshold=.17,softness=.23)
    # Thin moving air/dust at the advancing edge. Deliberately earth colored,
    # rather than a glowing magical ring under an ordinary hammer impact.
    for sign in (-1,1):
        edge=128+sign*(23+85*q)
        pts=[(128+sign*(9+40*q),ground-1.4),(edge-sign*23,ground-4),
             (edge-sign*7,ground-3.2),(edge,ground-.6)]
        c.ribbon(pts,[.04,3.4*(1-p),2.4*(1-p),.04],DUST_PALETTE[-1],opacity*.72)


def _fracture(c,p,ground):
    """Grow a stable crack along the floor; its individual edges stay fixed."""
    reach=min(1.,.20+3.3*p)*102
    alpha=fade(p,.48,.98)
    for sign in (-1,1):
        # Sample a persistent polyline, revealing an increasing prefix.
        pts=[]
        for i in range(10):
            distance=min(reach,i*11.2)
            pts.append((128+sign*distance,ground+1.3+2.3*math.sin(distance*.29)+distance*.032))
            if distance>=reach: break
        c.line(pts,ROCK_PALETTE[0],3.1,alpha)
        c.line([(x,y-1.3) for x,y in pts],ROCK_PALETTE[-1],1.15,alpha*.85)
        for i in (3,6,8):
            if reach>i*11.2:
                x=128+sign*i*11.2
                y=ground+1.3+2.3*math.sin(i*11.2*.29)+i*11.2*.032
                c.line([(x,y),(x+sign*5,y+5),(x+sign*12,y+7)],ROCK_PALETTE[0],1.5,alpha*.85)


def _glint(c,p):
    # Converging streaks tell the player WHERE before the central flash says NOW.
    approach=fade(p,.46,.80)
    for i,part in enumerate(particles(36,7)):
        a=part.angle
        r=54*(1-_ease(min(1.,p/.68)))+4
        start=polar(CENTER,a,r+16*approach)
        end=polar(CENTER,a,r)
        _ribbon(c,[start,polar(CENTER,a,r+7*approach),end],
                [.05,2.8*part.size, .65],approach*.90)
    burst=_pulse(p,.10,.57,1.)
    c.glow(CENTER,65,GOLD_RGB,.45*burst,aspect=.76)
    c.glint(CENTER,76*burst,GOLD_RGB,burst,angle=.12,aspect=.62)
    # The narrow horizontal corona opens with the flash, not a fixed halo.
    for sign in (-1,1):
        c.arc(CENTER,14+23*burst,sign*.30,sign*1.15,3.4*burst,GOLD_RGB,burst*.88,
              aspect=.70,core=WHITE_RGB,ripple=.8)


def _streak(c,p):
    # A limb emerges along +X. The leading bowed front moves forward; the
    # compressed fibres lag behind it and split into thinner streams.
    q=_ease(p)
    strength=fade(p,.25,1.)
    front=141+87*q
    back=128+54*max(0.,(p-.20)/.80)**1.4
    for i in range(11):
        u=(i-5)/5
        y=128+u*(29+17*q)
        x=front-18*u*u
        length=(x-back)*(.78+.16*math.cos(i*2.3))
        if length<=1: continue
        pts=[(x-length,y+u*6),(x-length*.64,y+u*2),(x-length*.23,y),(x,y-u*3)]
        width=(3.5+5*(1-abs(u)))*strength*(.83+.17*math.cos(i*1.8))
        _ribbon(c,pts,[.05,width*.42,width,.08],strength*(.77+.23*(1-abs(u))))
    pts=[(front-18*(u/10)**2,128+u*(3.2+1.0*q)) for u in range(-10,11)]
    widths=[.08+5.4*strength*math.sin(math.pi*i/20)**.85 for i in range(21)]
    _ribbon(c,pts,widths,strength)
    c.glow((front-12,128),25,GOLD_RGB,.32*strength,aspect=1.5)


def _impact(c,p,clash=False):
    q=_ease(p)
    hot=fade(p,.09,.56)
    # Hard collision flash first, then fragmented ejecta, not a persistent ring.
    if clash:
        # Equal opposed impulses compress horizontally and escape vertically.
        for sign in (-1,1):
            for j in range(4):
                y=128+(j-1.5)*18
                extent=(69+36*q)*(1-.08*j)
                pts=[]; widths=[]
                for k in range(15):
                    u=k/14
                    pts.append((128+sign*(3+extent*(1-u)**1.14),
                                128+(y-128)*(1-u)**.73+4*math.sin(u*math.pi+sign*j)))
                    widths.append(.06+9*hot*math.sin(math.pi*u)**.7)
                _ribbon(c,pts,widths,hot)
        # Unlike the ordinary hit, the central flash is compressed into a
        # vertical seam. Broad wings are the two equal incoming impulses.
        c.glow(CENTER,59,GOLD_RGB,.62*hot,aspect=1.45)
        c.cloud([Billow((128,128+dy),14,18,.96) for dy in (-17,0,17)],
                FIRE,phase=p*3,detail=1.25,opacity=hot,heat=.48)
        c.glint(CENTER,79*hot,GOLD_RGB,hot,angle=math.pi/2,aspect=.34)
        for sign in (-1,1):
            # A vertical pressure sheet breaks into distinct curved shards.
            pts=[(128+18*math.sin(t*math.pi),128+sign*t*(24+76*q)) for t in (0,.18,.42,.73,1.)]
            _ribbon(c,pts,[14*hot,17*hot,10*hot,3*hot,.06],hot)
            sparks(c,CENTER,p,seed=82,count=12,speed=136,angle=sign*math.pi/2,
                   spread=1.08,gravity=0.,colors=(GOLD_RGB,HOT,AMBER),alpha=fade(p,.42,1.),length=27,size=2.8)
    else:
        _flash(c,CENTER,p,94,stretch=.84,seed=71)
        sparks(c,CENTER,p,seed=71,count=23,speed=155,gravity=23,
               colors=(GOLD_RGB,HOT,AMBER),alpha=fade(p,.38,1.),length=27,size=2.6)
    # A rapidly detaching pressure edge; discontinuous sectors give the
    # compressed air a directional, less emblematic silhouette.
    strength=fade(p,.16,.73)
    for j in range(4 if clash else 5):
        a=j*math.tau/(4 if clash else 5)+.2
        c.arc(CENTER,16+89*q,a+.1,.63+.18*math.sin(j*2),
              (6.8 if clash else 5.8)*(1-.82*p),GOLD_RGB,strength*.78,
              aspect=.88 if clash else 1.,core=HOT,ripple=1.0)


def _quake(c,p):
    ground=QUAKE_FLOOR
    _fracture(c,p,ground)
    _dust_roll(c,p,ground)
    _ground_chips(c,p,ground,seed=113,count=24,speed=154)
    # Initial contact is a compressed broad horizontal flare, not a fireball.
    heat=fade(p,.055,.35)
    c.glow((128,ground-5),64,GOLD_RGB,.48*heat,aspect=.25)
    for sign in (-1,1):
        reach=22+77*_ease(p)
        _ribbon(c,[(128,ground-3),(128+sign*reach*.28,ground-11),
                   (128+sign*reach*.67,ground-5),(128+sign*reach,ground-2)],
                [8*heat,10*heat,4*heat,.04],heat)
    c.glint((128,ground-5),37*heat,GOLD_RGB,heat,aspect=.32)


def _power(c,p):
    """Gold energy curtains wrapping the scholar, open in the center.

    Separate near/far ribbons rise and curl with varying pitch. The open
    core leaves the character visible. Particles travel up continuously.
    """
    alpha=fade(p,.69,1.)*float(array_smooth(0,.16,p))
    # Broad, rippling sheets on each flank, with a narrow luminous edge.
    for sign in (-1,1):
        for j in range(3):
            phase=math.tau*p*1.7+j*1.83+sign*.85
            pts=[]; widths=[]
            for k in range(29):
                u=k/28
                y=226-196*u
                r=(60-18*u)+11*math.sin(u*7+phase)+5*math.sin(u*12-phase*.8)+j*6
                x=128+sign*r
                envelope=math.sin(math.pi*u)**.66
                pts.append((x,y))
                widths.append((.10+17*envelope*(.50+.50*math.sin(u*9-phase)**2))*(1-.22*j))
            _ribbon(c,pts,widths,alpha*(.82-.18*j))
        c.glow((128+sign*57,142),39,GOLD_RGB,.16*alpha,aspect=2.2)
    # Elliptic winding fronts weave between the curtains. Only partial arcs
    # remain visible, so the body is not buried under stacked circles.
    for j in range(2):
        u=(p*1.5+j/2)%1
        y=221-181*u
        strength=math.sin(math.pi*u)**.72*alpha
        c.arc((128,y),62-14*u,-.25+math.tau*u,2.75,4.8*strength,GOLD_RGB,
              strength,aspect=.29,core=HOT,ripple=1.5)
    for i,part in enumerate(particles(98,32)):
        u=(p*1.65+i/32)%1
        y=230-202*u
        x=128+math.sin(part.angle+u*3.5)*(46+22*part.speed-14*u)
        strength=math.sin(math.pi*u)**.6*alpha
        _ribbon(c,[(x-2,y+10+11*part.speed),(x,y+6),(x+1.4,y)],
                [.04,1.8*part.size,2.9*part.size],strength)


def _liftoff(c,p):
    ground=LIFTOFF_FLOOR
    q=_ease(p)
    alpha=fade(p,.48,1.)
    # A widening ground outwash with a separate taller plume. The exhaust
    # column is broad and connected at ignition, then rolls out to the sides.
    _dust_roll(c,p,ground)
    lobes=[]
    # The head of the plume moves up and billows outward; the lower neck
    # dissipates. A sinuous centerline and staggered curls avoid twin pillars.
    for i in range(9):
        u=i/8
        y=ground-12-(35+123*q)*u-8*q*p
        width=(19+24*q)*(1+.20*u)+13*math.sin(math.pi*u)
        x=128+(5+10*q)*math.sin(u*6+p*3)*u
        neck=1.-float(array_smooth(.34,.80,p))*(1-float(array_smooth(.08,.70,u)))*.86
        weight=(.95-.13*u)*neck*(.83+.17*u)
        lobes.append(Billow((x,y),width,19+11*q,weight))
        for sign in (-1,1):
            angle=u*6+sign*1.2+p*4
            r=width*(.45+.32*u)
            # Offset the curls vertically as they roll away from the core.
            lobes.append(Billow((x+sign*r,y+8*math.sin(angle)),
                                 width*.55,12+8*q,weight*(.74+.17*math.cos(angle))))
    c.cloud(lobes,DUST_PALETTE,phase=4.8*p,detail=3.1,opacity=.94*alpha,
            threshold=.16,softness=.22,ground=ground)
    # Hot core lasts only while the launch impulse is delivered. Receding
    # tongues move down and out into the surrounding billows.
    hot=fade(p,.13,.51)
    if hot>0:
        fire=[]
        for i in range(7):
            u=i/6
            fire.append(Billow((128+4*math.sin(u*7+p*5),ground-7-(18+91*q)*u),
                               (19+12*q)*(1-.64*u),15+7*q,.98-.20*u))
        c.cloud(fire,FIRE,phase=7*p,detail=2.8,opacity=hot,heat=.20,ground=ground,
                threshold=.15,softness=.12)
        c.glow((128,ground-18),56,GOLD_RGB,.36*hot,aspect=.73)
    _ground_chips(c,p,ground,seed=175,count=18,speed=160,scale=.86)
    # Expanding compressed-air front along the floor, short-lived and thin.
    c.pressure_wave((128,ground-2),17+90*q,4.8*(1-.74*p),HOT,
                    fade(p,.14,.74)*.86,aspect=.24,phase=1.5*p)


def _thrust(c,p):
    """Zero-gravity recoil puff: advect backward, expand, and cool.

    A conical wake broadens with distance from the force source. No gravity
    is applied and no fixed ring is drawn over the source.
    """
    q=_ease(p)
    alpha=fade(p,.38,1.)
    lobes=[]
    for i in range(7):
        u=i/6
        x=128-(5+48*u)*(1+.25*q)-10*q
        width=(10+15*u)*(1+.30*q)
        height=(7+19*u)*(1+.42*q)
        for sign in (-1,1):
            y=128+sign*height*.36+4*math.sin(u*5+p*3)
            lobes.append(Billow((x,y),width,height,.96-.25*u-.12*p))
    c.cloud(lobes,VAPOR,phase=p*4.3,detail=2.8,opacity=alpha,
            threshold=.18,softness=.24)
    # Fine compression filaments start at the source and advect into the
    # vapor; their tapered ends break up well before the cloud vanishes.
    for j in range(6):
        u=(j-2.5)/2.5
        x=128-11-61*q
        y=128+u*(10+20*q)
        c.ribbon([(128-8-23*q,128+u*6),(x+8,y*.45+128*.55),(x-12,y)],
                 [.1,2.7*(1-p),.05],VAPOR[-1],fade(p,.12,.74)*.67)
    c.glow((121-21*q,128),21,VAPOR[-1],fade(p,.09,.45)*.24,aspect=.61)


def _apple(c, p):
    """The story beat keeps its 42% contact time and physical rebound.

    Draw a solid lobed gold apple using surface normals; the stem and leaf
    rotate with the body rather than orbit independently.
    """
    hit=.42
    if p<hit:
        u=p/hit
        x,y=128.,30+83*u*u
        spin=.35*u
    else:
        u=(p-hit)/(1-hit)
        x,y=128+75*u,113-130*u+165*u*u
        spin=.35+math.radians(300)*u
        _flash(c,(128,128),min(1.,u*2.8),49,stretch=.65,seed=29)
        # Dazed glints orbit a head at the original authored position.
        for j in range(3):
            a=math.tau*(j/3+1.6*u)
            pos=(128+35*math.cos(a),98+10*math.sin(a))
            c.glint(pos,8+2*math.sin(a),GOLD_RGB,fade(u,.64,.99),aspect=.74)
    opacity=fade(p,.89,1.)
    if opacity<=0:return
    # Local coordinates rotate with the apple. Analytic silhouette and
    # normal-based metallic shading, not a flat disc with a highlight dot.
    yy,xx=np.mgrid[:512,:512].astype(np.float32)
    dx=(xx+.5)/2-x;dy=(yy+.5)/2-y
    ca,sa=math.cos(spin),math.sin(spin)
    lx=ca*dx+sa*dy;ly=-sa*dx+ca*dy
    rx=17.7;ry=15.4
    # Slightly wider shoulders and a shallow notch in the top.
    w=rx*(1-.16*ly/ry)
    rr=(lx/np.maximum(8,w))**2+(ly/ry)**2
    notch=np.exp(-(lx/5.8)**2)*np.exp(-((ly+ry)/4.2)**2)
    rr+=.15*notch
    a=1-array_smooth(.94,1.03,rr)
    z=np.sqrt(np.clip(1-rr,0,1))
    nx=dx/rx;ny=dy/ry
    light=np.clip(-.46*nx-.56*ny+.69*z,0,1)
    spec=np.clip(-.30*nx-.48*ny+.82*z,0,1)**19
    colors=np.array([110,62,13])+light[...,None]*np.array([139,141,51])+spec[...,None]*np.array([65,64,104])
    c.field(colors,a*opacity)
    def at(a,b):return x+ca*a-sa*b,y+sa*a+ca*b
    c.ribbon([at(0,-12),at(1,-18),at(5,-23)],[2.8,2.4,.9],(94,58,22),opacity)
    leaf=[at(3,-18),at(9,-24),at(18,-24),at(15,-18),at(8,-16)]
    c.poly(leaf,(65,121,44),opacity)
    c.line([at(4,-18),at(13,-21),at(18,-24)],(181,205,85),1.0,opacity)


DRAW_MOTION = {
    "gnu_blow_glint": _glint,
    "gnu_blow_streak": _streak,
    "gnu_hammer_quake": _quake,
    "gnu_blow_impact": _impact,
    "gnu_blow_clash": lambda c,p: _impact(c,p,clash=True),
    "gnu_power_up": _power,
    "gnu_liftoff": _liftoff,
    "gnu_thrust_puff": _thrust,
    "gnu_apple_bonk": _apple,
}


def render_row(anim: str, p: float) -> Image.Image:
    c=Effect(FRAME_SIZE,scale=2)
    if p>=1.:
        return c.finish()
    DRAW_MOTION[anim](c,p)
    # Geometry and density fields fit their logical frame without a border mask.
    return c.finish()


def _drawer(anim: str):
    def draw(canvas: Canvas, p: float) -> None:
        canvas.image.alpha_composite(render_row(anim, p).resize(canvas.image.size, Image.LANCZOS))

    return draw


DRAWERS = {name: _drawer(name) for name, _, _ in ROWS}

SPECS = {
    "gnu_blow_glint": make_spec("telegraph", "Converging light streaks and a flash where the giant's limb will emerge.",
                                placement="world", orientation="radial", size=180),
    "gnu_blow_streak": make_spec("motion_smear", "Lines of speed of the giant's limb as it comes out of a portal's line, along +X.",
                                 placement="world", orientation="directional", rotate_safe=True, size=240),
    "gnu_hammer_quake": make_spec("surface_impact", "The giant's fist into the floor: cracks, a flat ring of dust, stones.",
                                  placement="surface", orientation="gravity_relative", rotate_safe=False, size=320),
    "gnu_blow_impact": make_spec("hit_impact", "A blow of the giant that lands on a body: a burst and its shards.",
                                 placement="world", orientation="radial", size=260),
    "gnu_blow_clash": make_spec("hit_impact", "Two blows that meet, along +X: wedges driven at the middle, a ring, sparks square to them.",
                                placement="world", orientation="directional", rotate_safe=True, size=300),
    "gnu_power_up": make_spec("aura", "Rising gold energy curtains and winding pressure fronts, leaving the body visible.",
                              placement="world", orientation="gravity_relative", rotate_safe=False, size=420),
    "gnu_liftoff": make_spec("surface_impact", "A launch from the floor: hot rising exhaust, rolling dust outwash, and a pressure front.",
                             placement="surface", orientation="gravity_relative", rotate_safe=False, size=440),
    "gnu_thrust_puff": make_spec("motion_smear", "A push in space along +X: a puff of vapour left behind.",
                                 placement="world", orientation="directional", rotate_safe=True, size=160),
    "gnu_apple_bonk": make_spec("story_beat", "A golden apple falls on a head at the middle, a star, and it bounces off.",
                                placement="world", orientation="gravity_relative", rotate_safe=False, size=480),
}

ORIGINS = {name: (FRAME_SIZE[0] * 0.5, FRAME_SIZE[1] * 0.5) for name, _, _ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Giant GNU blow VFX",
        character_context_id="npc_giant_gnu",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        supersample=1,
        whole_frames=True,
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
        supersample=1,
    )
