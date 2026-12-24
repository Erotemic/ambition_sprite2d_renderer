"""Carbonated liquid effects, with one shared material and ballistic spray.

These are time-sampled flipbooks: the liquid surface deforms, breaks apart,
and changes topology. They are not rigid parts or a gameplay fluid solver.
All emission identities and paths are deterministic. The emitter is a point,
not a baked bottle, vent, ground plane, or shadow. Coordinates are y-down.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from functools import lru_cache

from .fx_motion import Billow, Effect, Point, RGB, fade, polar
from .rig import clamp, smoothstep


@dataclass(frozen=True)
class SodaMaterial:
    """Fizzuvius sea-green soda and its cream-green carbonation."""

    deep: RGB = (30, 88, 87)
    body: RGB = (75, 165, 153)
    rim: RGB = (137, 220, 188)
    light: RGB = (216, 250, 211)
    foam: RGB = (246, 255, 225)


FIZZUVIUS = SodaMaterial()


@dataclass(frozen=True)
class Droplet:
    angle: float
    speed: float
    radius: float
    born: float
    tone: float


@lru_cache(maxsize=32)
def _spray(seed: int, count: int, *, upward: bool) -> tuple[Droplet, ...]:
    rng = random.Random(seed)
    result = []
    for i in range(count):
        if upward:
            # Overlapping generations emerge from one nozzle. Faster central
            # parcels rise farther; wider parcels form the falling spray.
            a = rng.uniform(-.76, .76)
            angle = -math.pi/2+a
            speed = rng.uniform(165., 225.) * (1-.26*abs(a))
            born = i/count*.91 + rng.uniform(0., .028)
        else:
            angle = math.tau*(i+rng.uniform(.12,.88))/count
            speed = rng.uniform(88., 195.) * (1-.34*max(0., math.sin(angle)))
            born = rng.uniform(-.025, .11)
        result.append(Droplet(angle, speed, rng.uniform(.85, 3.3), born, rng.random()))
    return tuple(result)


def _ballistic(origin: Point, angle: float, speed: float, age: float, *, drag: float, gravity: float) -> tuple[Point, Point]:
    """Position and velocity with drag in launch motion and downward gravity."""
    k = math.exp(-drag*age)
    distance = speed*(1-k)/drag
    x, y = polar(origin, angle, distance)
    return (x, y + .5*gravity*age**2), (speed*k*math.cos(angle), speed*k*math.sin(angle)+gravity*age)


def _liquid_ribbon(c: Effect, points: list[Point], widths: list[float], m: SodaMaterial, opacity: float) -> None:
    """Translucent curved liquid sheet with a dark edge and wet highlight.

    The inner band is the same stream at a smaller width; the off-center
    specular streak follows that stream rather than sitting on the canvas.
    """
    if opacity < .006 or len(points) < 2:
        return
    c.ribbon(points, widths, m.deep, opacity*.84)
    c.ribbon(points, [w*.87 for w in widths], m.body, opacity*.97)
    c.ribbon(points, [w*.47 for w in widths], m.rim, opacity*.90)
    highlight = []
    for i, ((x,y), w) in enumerate(zip(points, widths)):
        a = points[max(0,i-1)]
        b = points[min(len(points)-1,i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        norm = math.hypot(dx,dy) or 1.
        # Consistent side of the local stream, not an independent flash.
        highlight.append((x-dy/norm*w*.25, y+dx/norm*w*.25))
    c.ribbon(highlight, [w*.16 for w in widths], m.light, opacity*.78)


def _drop(c: Effect, center: Point, velocity: Point, radius: float, m: SodaMaterial, opacity: float) -> None:
    """A wet, deforming droplet: round at the apex, elongated in fast flight."""
    if opacity < .008 or radius < .25:
        return
    x,y = center
    vx,vy = velocity
    speed = math.hypot(vx,vy)
    ux,uy = (vx/speed,vy/speed) if speed > .01 else (0.,1.)
    nx,ny = -uy,ux
    stretch = 1.+.88*clamp(speed/130.)
    length = radius*stretch
    half = radius/math.sqrt(stretch)
    # A smooth pointed trailing end merges into a broad rounded leading bulb.
    profile = ((-1.45,0.),(-.82,-.58),(-.20,-.96),(.42,-1.),(.93,-.62),(1.08,0.),(.93,.62),(.42,1.),(-.20,.96),(-.82,.58))
    points = [(x+u*length*ux+v*half*nx,y+u*length*uy+v*half*ny) for u,v in profile]
    c.poly(points,m.deep,opacity*.94)
    c.poly([(x+(px-x)*.82,y+(py-y)*.82) for px,py in points],m.body,opacity*.98)
    c.ellipse((x+.18*ux*length,y+.18*uy*length),half*.60,half*.60,m.rim,opacity*.86)
    c.ellipse((x-.28*half,y-.39*half),max(.26,half*.28),max(.20,half*.23),m.foam,opacity*.94)


def _bubble(c: Effect, center: Point, r: float, m: SodaMaterial, opacity: float) -> None:
    """An air bubble, with a translucent interior and a curved bright rim."""
    if r < .30 or opacity < .008:
        return
    c.ellipse(center,r,r,m.rim,opacity*.19)
    c.arc(center,r,-.45,math.tau-.22,max(.43,r*.25),m.deep,opacity*.78)
    c.arc(center,r*.92,math.pi*.91,1.78,max(.48,r*.29),m.foam,opacity*.96)
    c.arc(center,r*.95,.05,1.25,max(.38,r*.17),m.light,opacity*.68)
    if r>1.6:
        c.ellipse((center[0]-r*.27,center[1]-r*.41),r*.19,r*.13,m.foam,opacity*.93)


def _froth(c: Effect, lobes: list[Billow], m: SodaMaterial, time: float, opacity: float) -> None:
    """Connected froth shaded as bubbly liquid, not an emissive smoke cloud."""
    c.cloud(lobes,(m.deep,m.body,m.light,m.foam,m.foam),phase=time*5.5,
            detail=.72,opacity=opacity,threshold=.14,softness=.07,texture=0.)
    # Small trapped cells make the foam read as carbonation even at rest.
    for i,b in enumerate(lobes):
        r = min(b.rx,b.ry)
        if r<1.1:
            continue
        a = i*2.39996+time*1.7
        pt = polar(b.center,a,r*.34)
        _bubble(c,pt,min(2.1,.31*r),m,opacity*.64)


def _burst_path(origin: Point, d: Droplet, age: float) -> tuple[Point, Point]:
    return _ballistic(origin,d.angle,d.speed,age,drag=3.65,gravity=33.)


def paint_soda_burst(c: Effect, p: float, origin: Point, *, material: SodaMaterial=FIZZUVIUS, seed: int=919) -> None:
    """A fast pressure release: liquid sheets peel off, foam breaks up, fizz rises."""
    if p >= 1.:
        return
    m = material
    time = .13+1.155*p
    spray = _spray(seed,48,upward=False)
    # Ten substantial liquid fingers initially join the wet core. Their
    # roots lift off as the splash fragments; the same path determines tips
    # and detached drops. No fireball or energy-shockwave geometry.
    for i,d in enumerate(_spray(seed+1,10,upward=False)):
        age = max(0.,time-d.born)
        if age <= 0.:
            continue
        opacity = fade(p,.20,.72)
        start = age*smoothstep((p-.14)/.38)*.82
        pts = []; widths = []
        for j in range(19):
            u = j/18
            a = start+(age-start)*u
            pt,_ = _burst_path(origin,d,a)
            # Pressure breaks the sheet into asymmetrically curved tongues.
            offset = 3.4*math.sin(math.pi*u)*math.sin(i*1.7+a*7.)*smoothstep(age/.20)
            pts.append((pt[0]-math.sin(d.angle)*offset,pt[1]+math.cos(d.angle)*offset))
            widths.append((5.5+3*d.tone)*(.18+.82*math.sin(math.pi*u)**.75)*(1-.75*smoothstep(p/.70))+.1)
        _liquid_ribbon(c,pts,widths,m,opacity)
        tip,vel = _burst_path(origin,d,age)
        _drop(c,tip,vel,(2.1+d.tone)*fade(p,.36,.90),m,fade(p,.52,.98))
    # Initially a connected crown of foam, then separated froth clusters.
    q = 1-math.exp(-5*time)
    lobes = [Billow(origin,8.2*(1-.8*q)+2,7.4*(1-.8*q)+2)]
    for i,d in enumerate(_spray(seed+2,13,upward=False)):
        age = max(0.,time-d.born)*.73
        pt,_ = _burst_path(origin,d,age)
        r = (4.3+3.6*d.tone)*(1-.48*smoothstep(p))
        lobes.append(Billow(pt,r,r*(.75+.25*d.tone),.72+.28*d.tone))
    _froth(c,lobes,m,time,fade(p,.14,.75))
    # Large wet drops and small fizz beads share the liquid trajectory, but
    # free air bubbles drift up after release instead of falling with liquid.
    for i,d in enumerate(spray):
        age = time-d.born
        if age <= 0.:
            continue
        pt,vel = _burst_path(origin,d,age)
        opacity = smoothstep(age/.065)*fade(p,.48+.18*d.tone,.93+.07*d.tone)
        if i%3 == 0:
            pt = (pt[0]+1.4*math.sin(age*9+i),pt[1]-15*age**1.2)
            _bubble(c,pt,d.radius*.87, m,opacity)
        else:
            _drop(c,pt,vel,d.radius*(1-.38*smoothstep(p)),m,opacity)


# A complete eruption lasts 2.4s. The inlet opens early, remains on for about
# one second, then shuts; already emitted liquid continues on its trajectory.
GEYSER_SECONDS = 2.4
GEYSER_CUTOFF = .95


def _jet_point(origin: Point, side: float, born: float, age: float) -> tuple[Point, Point]:
    # The five coherent streamlines differ in direction, speed and nozzle
    # turbulence. Horizontal drift is small near the vent, wider at the crest.
    angle = -math.pi/2+side*(.24+.10*math.sin(11*born+side*3))
    speed = 241.-22*abs(side)+9*math.sin(14*born+side*4)
    pt,vel = _ballistic(origin,angle,speed,age,drag=.62,gravity=235.)
    return (pt[0]+side*2.4+2.6*math.sin(11*born+age*8+side)*smoothstep(age/.18),pt[1]),vel


def _geyser_spray_path(origin: Point, d: Droplet, age: float) -> tuple[Point, Point]:
    pt,vel = _ballistic(origin,d.angle,d.speed,age,drag=.72,gravity=235.)
    # A pressurized vent has a narrow horizontal velocity distribution.
    # Use the same transform on positions and velocities, including rebounds.
    return (origin[0]+.65*(pt[0]-origin[0]),pt[1]), (.65*vel[0],vel[1])


def paint_soda_geyser(c: Effect, p: float, origin: Point, *, material: SodaMaterial=FIZZUVIUS, seed: int=1221) -> None:
    """Finite geyser: an upward liquid jet, a foamy crest, then falling spray.

    The origin is the vent on the surface. All liquid leaves from this point
    (within a small nozzle radius). This row does not require a runtime loop
    or an external stop event; all parcels expire before the clear frame.
    """
    if p >= 1.:
        return
    m = material
    time = .065+(GEYSER_SECONDS-.065)*p
    ox,oy = origin
    # Draw the falling parcels behind the denser core. The emission schedule
    # is fixed, so particles do not blink or respawn from arbitrary positions.
    for i,d in enumerate(_spray(seed,86,upward=True)):
        age = time-d.born
        if age <= 0.:
            continue
        pt,vel = _geyser_spray_path(origin,d,age)
        if pt[1] >= oy-1.:
            continue
        opacity = smoothstep(age/.065)*smoothstep((oy-pt[1])/7)*fade(age,.87,1.55)*fade(p,.78,.97)
        if i%4 == 0:
            # Bubbles released from the jet float upward briefly, and pop.
            pt = (pt[0]+1.1*math.sin(age*8+i),pt[1]-min(9.,5*age))
            _bubble(c,pt,d.radius*.88,m,opacity*.82)
        else:
            _drop(c,pt,vel,d.radius,m,opacity*.88)
    # The crown sheds a second population from the top of the jet. These
    # parcels turn the high-pressure head into visible outward-and-downward
    # spray. Their birth positions use the same rising jet geometry.
    for i,d in enumerate(_spray(seed+3,36,upward=False)):
        born=.35+1.08*i/35
        age=time-born
        if age<=0.:
            continue
        head_age=min(born,.79)
        head,_=_jet_point(origin,0.,born-head_age,head_age)
        side=-1. if i%2 else 1.
        # A modest lateral launch and upward pop; gravity brings the detached
        # drops back down after the liquid supply has stopped.
        nozzle=(head[0]+side*(3+3*d.tone),head[1]+2.5)
        speed=32.+33*d.tone
        angle=-math.pi/2+side*(.55+1.1*d.tone)
        pt,vel=_ballistic(nozzle,angle,speed,age,drag=1.25,gravity=195.)
        if pt[1]>=oy-1.:
            continue
        a=smoothstep(age/.09)*smoothstep((oy-pt[1])/8)*fade(age,.63,1.06)*fade(p,.85,.99)
        if i%5==0:
            _bubble(c,(pt[0],pt[1]-3*age),d.radius*.74,m,a*.76)
        else:
            _drop(c,pt,vel,d.radius*.75,m,a)
    # A coherent liquid core, bounded by its emitted parcels. Its material
    # travels upwards; the noise is sampled at emission time, not randomly
    # rebuilt from frame to frame. The cutoff travels up the column naturally.
    start = max(0.,time-GEYSER_CUTOFF)
    end = min(time,.79)
    strength = fade(time,1.32,1.76)
    crest = []
    if end-start>.003:
        centerline=[]; widths=[]; lobes=[]
        for j in range(29):
            u=j/28
            age=start+(end-start)*u
            born=time-age
            pt,_=_jet_point(origin,0.,born,age)
            # The nozzle is narrow; the stream aerates and widens near its
            # apex. Coherent waves move up the sides of the liquid body.
            r=(7.1+5.3*smoothstep(age/.69))*(.90+.13*math.sin(15*born)+.09*math.sin(31*born+.7))
            if start>0.:
                r*=.36+.64*smoothstep((age-start)/.12)
            r*=1-.20*smoothstep((age-.70)/.09)
            centerline.append(pt); widths.append(r)
            lobes.append(Billow(pt,r,r*.72,.88))
        c.cloud(lobes,(m.deep,m.body,m.rim,m.rim,m.light),phase=time*9.,detail=.80,
                opacity=strength*.99,threshold=.18,softness=.07,ground=oy+1,texture=0.)
        # Wet specular folds inside the main column. These share its
        # centerline and stay within the silhouette, rather than tracing
        # separate tubes all the way from the nozzle to the crown.
        for side in (-.63,-.23,.27,.67):
            pts=[]; ws=[]
            for j,(pt,r) in enumerate(zip(centerline,widths)):
                u=j/28; age=start+(end-start)*u; born=time-age
                x=pt[0]+r*(side+.12*math.sin(23*born+side*5))
                pts.append((x,pt[1]))
                ws.append((.5+1.4*math.sin(math.pi*u)**.7)*(.78+.22*math.sin(17*born+side*4)))
            c.ribbon(pts,ws,m.deep if side>.4 else m.body,strength*.52)
            c.ribbon([(x-.45,y) for x,y in pts],[w*.36 for w in ws],m.light,strength*.83)
        # A foamy umbrella crest and outward-turning liquid skirts. The
        # cap follows the rising head; its width blooms as the jet decelerates.
        tip=centerline[-1]
        bloom=smoothstep(end/.66)
        coherence=fade(time,1.23,1.64)
        for side in (-1.,1.):
            if bloom>.18:
                pts=[]; ws=[]
                for j in range(21):
                    u=j/20
                    dist=(5+12*bloom)*u
                    x=tip[0]+side*(3.5+dist+2.1*math.sin(time*9+u*5+side)*u)
                    y=tip[1]+(2.5-9*bloom)*math.sin(math.pi*u)+20*bloom*u*u
                    pts.append((x,y)); ws.append((3.8+1.4*bloom)*(.20+.80*math.sin(math.pi*u)**.62))
                _liquid_ribbon(c,pts,ws,m,strength*.87*bloom*coherence)
        for k in range(11):
            u=(k-5)/5
            x=tip[0]+u*(4.6+11.8*bloom)+1.3*math.sin(time*13+k*1.8)
            y=tip[1]+3.3*abs(u)*bloom+1.9*math.cos(time*14+k*2.3)
            r=(3.2+2.5*math.sin(k*2+time*9)**2)*(.58+.42*bloom)
            crest.append(Billow((x,y),r*(.62+.38*coherence),r*.85*(.62+.38*coherence),.88))
        # Trapped air pockets advect with the stream at different speeds.
        for j in range(27):
            age=((time*(1.03+.045*(j%3))+j/27)%1.)*.79
            if not start+.035<age<end-.025:
                continue
            pt,_=_jet_point(origin,0.,time-age,age)
            x=pt[0]+(3.0+3.4*smoothstep(age/.65))*math.sin(j*2.39996+age*7)
            _bubble(c,(x,pt[1]),.75+.52*(j%4),m,strength*.85)
    _froth(c,crest,m,time,strength*.98*fade(time,1.28,1.70))
    # Actual liquid splash at the vent, not a cast shadow. It swells at
    # opening, gets replenished by the jet, then drains away after shutdown.
    flow = smoothstep(time/.14)*fade(time,GEYSER_CUTOFF,1.82)
    if flow>.005:
        base=[]
        for i in range(9):
            u=(i-4)/4
            x=ox+u*(7+12*flow)+1.4*math.sin(time*13+i)
            y=oy-(1.9+2.8*(1-abs(u)))*flow
            r=(2.5+1.5*(1-abs(u)))*(.7+.3*flow)
            base.append(Billow((x,y),r,r*.61,.82))
        _froth(c,base,m,time,flow)
    # Small rebounds are generated only when downward parcels return to the
    # vent plane. Fade naturally before the clip ends.
    for i,d in enumerate(_spray(seed,86,upward=True)[::3]):
        age=time-d.born
        if age<.35:
            continue
        pt,vel=_geyser_spray_path(origin,d,age)
        if vel[1]<=0 or not oy<=pt[1]<oy+13:
            continue
        a=1-(pt[1]-oy)/13
        for side in (-1,1):
            pos=(pt[0]+side*(1-a)*5,oy-3.5*math.sin(math.pi*a)-1)
            _drop(c,pos,(side*28.,-20.),1.1,m,a*.72*fade(p,.74,.94))
