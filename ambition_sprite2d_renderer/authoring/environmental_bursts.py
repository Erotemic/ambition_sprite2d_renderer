"""Reusable glass, frost, molten rock, and silk effects.

All positions use logical frame pixels. Each painter takes a fixed origin and
normalized age. Particle identities and geometry stay fixed across samples.
"""
from __future__ import annotations

from functools import lru_cache
import math
import random

from .fx_motion import Effect, Point, RGB, fade, particles, polar
from .material_bursts import LiquidMaterial, LiquidSurface, mix
from .rig import smoothstep


def _clip(poly: list[Point], normal: Point, limit: float) -> list[Point]:
    """Keep the half-plane with dot(point, normal) <= limit."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da = a[0]*normal[0] + a[1]*normal[1] - limit
        db = b[0]*normal[0] + b[1]*normal[1] - limit
        if da <= 0:
            out.append(a)
        if (da <= 0) != (db <= 0):
            t = da / (da-db)
            out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
    return out


@lru_cache(maxsize=16)
def glass_cells(seed: int = 172) -> tuple[tuple[Point, ...], ...]:
    """Partition a small irregular pane into convex fracture fragments."""
    rng = random.Random(seed)
    boundary = [polar((0., 0.), math.tau*(i+rng.uniform(-.18,.18))/15, 20., .89)
                for i in range(15)]
    sites = [(rng.uniform(-2, 2), rng.uniform(-2, 2))]
    for n, r in ((4, 8.), (9, 17.)):
        for i in range(n):
            sites.append(polar((0., 0.), math.tau*(i+rng.uniform(.10,.85))/n,
                               r+rng.uniform(-2.,2.), .89))
    cells = []
    for i, a in enumerate(sites):
        poly = boundary.copy()
        for j, b in enumerate(sites):
            if i == j:
                continue
            normal = (b[0]-a[0], b[1]-a[1])
            limit = (b[0]*b[0]+b[1]*b[1]-a[0]*a[0]-a[1]*a[1])*.5
            poly = _clip(poly, normal, limit)
        if len(poly) < 3:
            continue
        # A long secondary crack cuts through larger pieces. Both sides
        # share the same diagonal, with no missing material between them.
        if len(poly) >= 5 and i % 3 != 1:
            k = 2 if i % 2 == 0 else len(poly)-3
            cells.append(tuple(poly[:k+1]))
            cells.append(tuple(poly[k:]+poly[:1]))
        else:
            cells.append(tuple(poly))
    return tuple(cells)


def _glass_shard(c: Effect, poly: tuple[Point, ...], center: Point,
                 turn: float, tilt: float, roll: float, opacity: float,
                 tint: RGB) -> None:
    """Project a rigid planar shard and shade its transparent face and bevels."""
    co, si = math.cos(turn), math.sin(turn)
    ct, st = math.cos(tilt), math.sin(tilt)
    cr, sr = math.cos(roll), math.sin(roll)
    facing = abs(ct*cr)
    def project(p: Point, thickness: float = 0.) -> Point:
        x,y = p
        # Tilt the local plane about x and y, then rotate in screen space.
        yy = y*ct-thickness*st
        z = y*st+thickness*ct
        xx = x*cr+z*sr
        return (center[0]+co*xx-si*yy, center[1]+si*xx+co*yy)
    front = [project(v) for v in poly]
    back = [project(v, .65) for v in poly]
    # The thin edge has a real thickness, including when the plane turns
    # edge-on. It is not an opaque outline around a filled blue triangle.
    for i in range(len(front)):
        j=(i+1)%len(front)
        c.poly([front[i], front[j], back[j], back[i]], (108,177,195), opacity*.66)
    c.poly(front, tint, opacity*(.14+.23*facing))
    # Clip a broad reflected light strip to the same fracture polygon.
    stripe = _clip(list(poly), (1.,-.63), 1.0)
    stripe = _clip(stripe, (-1.,.63), 1.8)
    c.poly([project(v) for v in stripe], (238,251,255), opacity*(.16+.48*facing))
    for i,(a,b) in enumerate(zip(front,front[1:]+front[:1])):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        if length < .22:
            continue
        brightness=.5+.5*math.cos(math.atan2(dy,dx)+.9)
        col=mix((87,146,173),(246,255,255),.32+.68*brightness)
        c.line([a,b], col, .57+.35*brightness, opacity*(.73+.25*brightness))


def paint_glass_shatter(c: Effect, p: float, origin: Point, *, seed: int = 172,
                        tint: RGB = (143,205,221)) -> None:
    """Fracture pieces separate rapidly, turn, and fall at different speeds."""
    rng = random.Random(seed+1)
    t=.025+.96*p
    for i, poly in enumerate(glass_cells(seed)):
        cx=sum(x for x,_ in poly)/len(poly)
        cy=sum(y for _,y in poly)/len(poly)
        ang=math.atan2(cy,cx)+rng.uniform(-.79,.79)
        speed=rng.uniform(23,147)*(1-.35*max(0.,math.sin(ang)))
        reach=(1-math.exp(-4.9*t))*speed/4.9
        center=(origin[0]+cx+reach*math.cos(ang),
                origin[1]+cy+reach*math.sin(ang)-7*(1-math.exp(-6*t))+20*t*t)
        spin=rng.uniform(-6.8,6.8)
        turn=spin*t
        tilt=rng.uniform(-6.5,6.5)*t
        roll=rng.uniform(-5.,5.)*t
        local=tuple((x-cx,y-cy) for x,y in poly)
        alpha=fade(p,.54+rng.uniform(0,.14),.92+rng.uniform(0,.08))
        _glass_shard(c, local, center, turn, tilt, roll, alpha, tint)
    # Fine slivers leave the impact point, rather than sparkling in place.
    for part in particles(seed+2,17):
        max_reach=rng.uniform(8,47)
        age=t-part.delay*.3
        if age <= 0:
            continue
        r=(1-math.exp(-5.8*age))*max_reach
        x,y=polar(origin,part.angle,r,.83)
        y+=18*age*age-5
        a=part.angle+part.spin*age
        size=part.size*(1.6+.8*part.tone)
        shape=((-size,-.35),(size,0.),(-.45,.8))
        _glass_shard(c,shape,(x,y),a,age*4,age*3,fade(p,.43,.86),tint)
    if p<.16:
        c.glint(origin, 13*(1-p/.16), (206,250,255), fade(p,.025,.16), angle=.24,aspect=.48)


ICE_DARK=(48,103,153)
ICE_MID=(101,188,219)
ICE_LIGHT=(198,241,255)
ICE_WHITE=(247,254,255)


def _ice_blade(c: Effect, root: Point, angle: float, length: float,
               width: float, alpha: float, *, side: float = .0) -> None:
    """A growing faceted crystal with a long prismatic body and pointed cap."""
    if length < .6 or alpha<=.003:
        return
    co,si=math.cos(angle),math.sin(angle)
    def at(u,v):
        return (root[0]+co*u*length-si*v*width,root[1]+si*u*length+co*v*width)
    left=[at(0,-.31),at(.14,-.50),at(.79,-.46),at(1.,0.)]
    right=[at(1.,0.),at(.73,.48),at(.12,.49),at(0,.29)]
    spine=[at(0,.07),at(.16,.13+side),at(.79,.09+side),at(1.,0.)]
    c.poly(left+right,ICE_DARK,alpha)
    c.poly(left+spine[::-1],ICE_LIGHT,alpha)
    c.poly(spine+right,ICE_MID,alpha)
    c.poly([left[1],left[2],spine[2],spine[1]],mix(ICE_LIGHT,ICE_MID,.22),alpha)
    c.poly([spine[2],left[2],left[3]],ICE_WHITE,alpha)
    c.line([left[0],left[1],left[2],left[3]],ICE_WHITE,.65,alpha)
    c.line(spine,ICE_WHITE,.53,alpha*.90)
    c.line(right,ICE_DARK,.64,alpha)


def _dendrite(c: Effect, root: Point, angle: float, reach: float,
               growth: float, alpha: float, *, branch_count: int = 3) -> None:
    """A hexagonal frost arm. Side branches grow after their parent reaches them."""
    length=reach*growth
    if length<.5:
        return
    tip=polar(root,angle,length)
    c.ribbon([root,polar(root,angle,length*.50),tip], [1.15, .90, .10],ICE_MID,alpha,
             core=ICE_WHITE,core_ratio=.43)
    for j in range(branch_count):
        u=.31+j*.19
        local=smoothstep((growth-u)/.25)
        if local<=0:
            continue
        base=polar(root,angle,reach*u)
        for side in (-1.,1.):
            a=angle+side*math.pi/3
            r=reach*(.25-j*.035)*local
            end=polar(base,a,r)
            c.ribbon([base,polar(base,a,r*.64),end],[.75,.66,.05],ICE_MID,alpha,
                     core=ICE_WHITE,core_ratio=.51)
            if local>.6 and r>4.:
                fork=polar(base,a,r*.58)
                c.line([fork,polar(fork,angle,r*.32)],ICE_LIGHT,.63,alpha)


def paint_frost_formation(c: Effect, p: float, origin: Point, *, seed: int = 203) -> None:
    """A contact point nucleates spreading rime and a cluster of ice prisms."""
    rng=random.Random(seed)
    opacity=fade(p,.79,1.)
    spread=smoothstep((p+.025)/.39)
    # The ice is on the surface; the shallow web of frost is actual material,
    # not a grounding shadow. Each branch has a delayed growth front.
    for side in (-1.,1.):
        for j in range(5):
            x=origin[0]+side*(3+j*9)
            y=origin[1]-1.2-rng.uniform(0,3.4)
            g=smoothstep((p+.035-j*.044)/.26)
            a=-math.pi/2+side*(.40+.13*j)
            _dendrite(c,(x,y),a,13-j*.8,g,opacity*.86,branch_count=2)
            if g>0.:
                prev=(origin[0]+side*max(0,3+(j-1)*9),origin[1]-2)
                tip=(prev[0]+(x-prev[0])*g,prev[1]+(y-prev[1])*g)
                c.ribbon([prev,tip],[1.8*g,.8*g],ICE_MID,opacity*.72,core=ICE_LIGHT)
    # Sixfold frost dendrites above the ground, then solid growth in the
    # foreground. Each snowflake retains the same sixty-degree angles.
    for x,y,r,delay,turn in ((-36,-13,15,.12,.18),(37,-20,17,.16,.37),
                              (-17,-42,14,.22,.07),(20,-48,13,.25,.23)):
        g=smoothstep((p-delay)/.32)
        if g<=0:
            continue
        base=(origin[0]+x,origin[1]+y)
        # Grow from a crystal tip, not from an arbitrary floating center.
        c.line([(origin[0]+x*.48,origin[1]-8),base],ICE_MID,.65,opacity*g*.48)
        for k in range(6):
            _dendrite(c,base,turn+k*math.pi/3,r,g,opacity*.87,branch_count=2)
    blades=[(-24,-2,-2.39,32,9,.08),(-16,-4,-2.03,48,12,.03),
            (-5,-5,-1.76,60,14,.0),(6,-4,-1.37,56,13,.045),
            (17,-3,-1.04,44,11,.10),(26,-2,-.66,30,9,.15),
            (-12,0,-2.56,23,8,.18),(12,1,-.65,24,8,.19),
            (1,1,-1.53,32,11,.23)]
    for i,(x,y,a,l,w,delay) in enumerate(blades):
        g=smoothstep((p+.032-delay)/.37)
        _ice_blade(c,(origin[0]+x,origin[1]+y),a,l*g,w*max(.05,g**.62),opacity,side=.025*(i%3-1))
    # A few detached ice grains move out from the growing front.
    for i,part in enumerate(particles(seed+1,15,-math.pi/2,2.6)):
        age=p-.10-part.delay
        if age<0:
            continue
        r=15+30*(1-math.exp(-5*age))*part.speed
        pt=polar((origin[0],origin[1]-15),part.angle,r,.78)
        q=fade(age,.20,.50)*opacity
        if q>.003:
            _ice_blade(c,pt,part.angle+part.spin*age,2.8*part.size,1.6*part.size,q)
    if p<.32:
        c.glint(origin,5+7*spread,ICE_LIGHT,.68*fade(p,.08,.32),aspect=.40)


MOLTEN=LiquidMaterial((116,20,19),(231,57,16),(255,174,32),(255,247,153))
HOT_LAVA=LiquidMaterial((171,34,10),(250,97,17),(255,216,62),(255,252,199))
COOL_LAVA=LiquidMaterial((40,22,31),(109,37,27),(221,79,15),(255,187,67))


def _jet_surface(surface: LiquidSurface, origin: Point, t: float, strength: float,
                 *, offset: float, height: float, width: float, phase: float):
    """A connected jet with rolling folds and a rounded, ragged lip."""
    if strength<.025:
        return
    ox,oy=origin
    path=[]; radii=[]
    for j in range(33):
        u=j/32
        drift=offset*u*u+math.sin(6*u-11*t+phase)*5.0*u*u
        x=ox+drift*strength
        y=oy-height*strength*u+2.0*u*u*math.sin(14*u-9*t+phase)
        path.append((x,y))
        # The jet widens rapidly and then tapers into a rounded crown.
        envelope=.38+.88*math.sin(math.pi*u*.83)
        radii.append(width*strength*envelope*(1+.19*u*math.sin(15*u-13*t+phase)))
    left=[]; right=[]
    for j,((x,y),r) in enumerate(zip(path,radii)):
        u=j/32
        left.append((x-r*(1+.13*u*math.cos(13*u-10*t)),y))
        right.append((x+r*(1+.11*u*math.sin(17*u-11*t)),y))
    x,y=path[-1]; r=radii[-1]
    # A rolling, scalloped crown joins both edges; its highest part travels
    # sideways across the flow instead of producing isolated vertical fingers.
    crest=[(x+r*math.cos(a),y+r*(.59+.14*math.sin(6*a-9*t))*math.sin(a))
           for a in (math.pi+math.pi*j/32 for j in range(33))]
    surface.poly(left+crest+right[::-1])
    surface.fold([(x-r*.45,y) for (x,y),r in zip(path[2:29],radii[2:29])],2.3,.78)
    surface.fold([(x+r*.26,y) for (x,y),r in zip(path[8:31],radii[8:31])],1.45,.58)
    # Short liquid lips peel away from the moving column, not fixed jets.
    for side in (-1,1):
        u=.50+.11*math.sin(9*t+side*1.6)
        j=int(32*u)
        x,y=path[j]; r=radii[j]
        spread=(7+4*math.sin(t*8+side))*strength
        pts=[(x+side*r*.6,y+2), (x+side*(r+spread*.70),y-5*strength),
             (x+side*(r+spread),y-3*strength)]
        surface.ribbon(pts,[3.3*strength,2.0*strength,.4*strength])


def paint_molten_eruption(c: Effect, p: float, origin: Point, *, seed: int = 327) -> None:
    """A finite lava fountain: hot jet, darkening clots, and hot surface spill."""
    t=.055+1.90*p
    strength=smoothstep(t/.29)*fade(t,.84,1.31)
    alpha=fade(p,.82,1.)
    # A broad continuous body rises from the fixed vent. Its crown and
    # side lips deform while the surrounding spray follows independent paths.
    body=LiquidSurface(c)
    _jet_surface(body,origin,t,strength,offset=5*math.sin(6*t),height=57.,width=12.2,phase=.7)
    # Molten rock pools and flows along the actual contact surface.
    pool=LiquidSurface(c)
    width=(8+27*smoothstep(t/.83))*fade(p,.83,1.)
    ox,oy=origin
    if width>.2:
        outline=[]
        for j in range(64):
            a=math.tau*j/64
            r=1+.10*math.sin(5*a+t*4)+.06*math.cos(9*a-t*3)
            outline.append((ox+width*math.cos(a)*r,oy+3.0*math.sin(a)*r))
        pool.poly(outline)
        pool.fold([(ox+u*width,oy-.8+math.sin(u*11+t*3)*.7) for u in (-.80,-.5,-.1,.25,.62,.82)],1.35,.82)
    pool.finish(COOL_LAVA,alpha)
    body.finish(MOLTEN,alpha)
    # A narrower incandescent stream inside the larger rising liquid body.
    core=LiquidSurface(c)
    _jet_surface(core,origin,t,strength*.86,offset=2*math.sin(6*t),height=57,width=4.0,phase=.7)
    core.finish(HOT_LAVA,alpha*.88)
    # Fixed emission times and ballistic paths. A descending parcel cools
    # to a darker crust while its leading face stays incandescent.
    rng=random.Random(seed)
    hot=LiquidSurface(c); warm=LiquidSurface(c); cool=LiquidSurface(c)
    crust=[]
    for i in range(48):
        birth=rng.uniform(-.045,1.04)
        vx=rng.uniform(-56,56)
        vy=rng.uniform(91,164)
        radius=rng.uniform(1.2,3.9)
        phase=rng.random()*math.tau
        age=t-birth
        if age<0:
            continue
        x=ox+vx*(1-math.exp(-1.65*age))/1.65+1.5*math.sin(age*7+phase)*min(age*3,1.)
        y=oy-vy*age+108*age*age
        velocity=(vx*math.exp(-1.65*age),-vy+216*age)
        if y>oy+2 or age>1.35:
            continue
        r=radius*fade(y-oy,-1.,3.) if velocity[1]>0 else radius
        r*=fade(age,.96,1.35)
        if r<.20:
            continue
        speed=math.hypot(*velocity)
        surface=hot if age<.29 else warm if age<.58 else cool
        surface.drop((x,y),r*(1+.72*min(1,speed/170)),r,math.atan2(velocity[1],velocity[0]),taper=.29)
        if r>2.3:
            surface.fold([(x-r*.37,y-r*.21),(x+r*.17,y-r*.46)],.65,.73)
        if age>.58 and r>1.8:
            # Dark crust islands grow on the cooler droplets. Leave the
            # exposed orange material between them as the hot seam.
            harden=smoothstep((age-.58)/.27)
            a=math.atan2(velocity[1],velocity[0])
            rr=r*(.44+.24*harden)
            for side in (-1,1):
                center=polar((x,y),a,side*r*.45)
                pts=[polar(center,a+math.tau*j/6,rr*(1+.13*math.sin(j*2.7+phase)),.75) for j in range(6)]
                crust.append((pts,harden*alpha))
    cool.finish(COOL_LAVA,alpha)
    for pts,opacity in crust:
        c.poly(pts,(58,36,38),opacity*.90)
        c.line(pts[1:4],(142,69,38),.48,opacity*.75)
    warm.finish(MOLTEN,alpha)
    hot.finish(HOT_LAVA,alpha)
    # The incandescent spray is fine and brief; most of the material is
    # visible liquid, not light rays or a generic explosion cloud.
    for i,part in enumerate(particles(seed+1,20,-math.pi/2,2.5)):
        age=t-.12-part.delay*4
        if age<0:
            continue
        x=ox+math.cos(part.angle)*55*part.speed*(1-math.exp(-3*age))
        y=oy+math.sin(part.angle)*90*part.speed*(1-math.exp(-3*age))+36*age*age
        if y>oy:
            continue
        q=fade(age,.28,.76)*alpha
        c.ellipse((x,y),.62*part.size,.92*part.size,(255,201,80),q)


SILK_SHADE=(104,125,147)
SILK_LIGHT=(219,237,245)
SILK_WHITE=(251,254,247)


def _silk(c: Effect, a: Point, b: Point, sag: float, alpha: float,
          *, width: float=1., broken: float=0.) -> None:
    """A taut thread, or two loose ends that recoil from a break."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    if length<.4 or alpha<=.003:
        return
    nx,ny=-dy/length,dx/length
    def at(u):
        bend=sag*math.sin(math.pi*u)
        return (a[0]+dx*u+nx*bend,a[1]+dy*u+ny*bend)
    if broken>0:
        # Each end moves toward its own knot and curls as tension is lost.
        span=.48*(1-.57*broken)
        for side in (0,1):
            pts=[]; widths=[]
            for j in range(17):
                u=j/16
                v=u*span if side==0 else 1-u*span
                x,y=at(v)
                curl=broken*length*.15*u*u*math.sin(u*7+side*2)
                pts.append((x+nx*curl,y+ny*curl+broken*length*.12*u*u))
                widths.append(width*(1-.85*u))
            c.ribbon(pts,widths,SILK_SHADE,alpha*.78,core=SILK_LIGHT,core_ratio=.65)
    else:
        pts=[at(j/20) for j in range(21)]
        c.line(pts,SILK_SHADE,width+0.54,alpha*.90)
        c.line(pts,SILK_LIGHT,width,alpha)
        if width>=1.12:
            c.line(pts,SILK_WHITE,.43,alpha*.90)


def paint_web_burst(c: Effect, p: float, origin: Point, *, seed: int = 411) -> None:
    """A radial sheet of silk opens, tensions, and breaks at separate knots."""
    rng=random.Random(seed)
    n=10
    angles=[math.tau*(i+rng.uniform(-.27,.27))/n for i in range(n)]
    lengths=[rng.uniform(32.,53.) for _ in angles]
    grow=smoothstep((p+.052)/.29)
    opacity=fade(p,.74,1.)
    # One shared set of knot positions drives both the radial threads and
    # the crosslinks. Rings are not separate decorative circles.
    rings=[]
    for j,fraction in enumerate((.18,.37,.58,.78,1.0)):
        knots=[]
        for i,(a,r) in enumerate(zip(angles,lengths)):
            scale=grow*(1+.032*math.sin(p*15+i))
            f=fraction*(1+.073*math.sin(2.4*i+j*1.7))
            pt=polar(origin,a+.022*math.sin(j*1.4+i),r*f*scale,.90)
            # Relax downward after the web breaks; inner knots remain nearer
            # the source than the free outside edge.
            knots.append((pt[0],pt[1]+8*f*smoothstep((p-.58)/.39)))
        rings.append(knots)
    for i in range(n):
        for j in range(len(rings)):
            a=origin if j==0 else rings[j-1][i]
            b=rings[j][i]
            release=.58+.18*rng.random()-.026*j
            broken=smoothstep((p-release)/.23)
            _silk(c,a,b,.6*math.sin(i+j),opacity,width=1.20-.09*j,broken=broken)
    for j,ring in enumerate(rings):
        for i,a in enumerate(ring):
            b=ring[(i+1)%n]
            # Outer links tighten later and tear sooner than inner links.
            local=smoothstep((p+.045-.019*j)/.14)
            release=.48+.24*rng.random()-.035*j
            broken=smoothstep((p-release)/.23)
            sag=-(1.2+.43*j)*(1+.25*math.sin(i*2.3+j))*grow
            _silk(c,a,b,sag,opacity*local,width=.77+.08*(j%2),broken=broken)
            if broken<.18:
                c.ellipse(a,.72,.72,SILK_WHITE,opacity*local*.82)
    # Loose leading threads extend beyond the outer knots but remain tied to
    # the opening web, then curl back. No rigid shockwave ring is added.
    for i in (0,2,5,7):
        a=rings[-1][i]
        b=polar(origin,angles[i]+.06,lengths[i]*grow+4.0,.9)
        _silk(c,a,b,1.9*grow,opacity*.90,width=1.02,broken=smoothstep((p-.43)/.32))
