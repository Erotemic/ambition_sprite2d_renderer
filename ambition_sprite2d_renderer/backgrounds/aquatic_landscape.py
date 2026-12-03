"""Shared underwater and shore scenery geometry.

Light, substrate, and plant materials are independent of the silhouettes.
The water-column paint is opaque; objects use solid silhouettes. These
surfaces do not define the water level, currents, or collision geometry.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import RGB, mix, scale, smoothstep


@dataclass(frozen=True)
class WaterLight:
    stops: tuple[tuple[float, RGB], ...]
    light: RGB
    shaft_strength: float
    caustic_strength: float
    particles: int
    reach: float = .80


@dataclass(frozen=True)
class Substrate:
    body: RGB
    light: RGB
    shadow: RGB
    bed: RGB
    sediment: RGB
    water: RGB
    water_light: RGB


@dataclass(frozen=True)
class PlantStyle:
    blade: RGB
    light: RGB
    stem: RGB
    float: RGB


@dataclass(frozen=True)
class CoralStyle:
    body: RGB
    light: RGB
    shadow: RGB
    polyp: RGB


def water_column(art, style: WaterLight):
    """Paint water behind all actors. The light fades at both tile edges."""
    layer = art.opaque(art.ramp(style.stops))
    u, v = art.u, art.v
    envelope = np.sin(math.pi*u)**2
    if style.shaft_strength:
        shafts = np.zeros_like(u)
        for x, w, lean, power in ((.13,.052,.18,.80),(.24,.018,.12,.42),
                                  (.39,.075,-.09,1.),(.61,.033,.13,.57),
                                  (.77,.06,-.16,.85),(.90,.024,.10,.4)):
            centre = x+lean*(v-.14)
            shafts += power*np.exp(-((u-centre)/(w*(.58+v)))**2)
        art.light(layer, shafts*envelope*smoothstep(style.reach,.13,v),
                  style.light, style.shaft_strength)
    if style.caustic_strength:
        n = art.noise('surface refraction',cells=22,octaves=2,stretch=1.7)
        caustics = np.exp(-((n-.51)/.032)**2)
        art.light(layer, caustics*envelope*smoothstep(.44,.18,v),
                  style.light, style.caustic_strength)
    c = SceneryCanvas(art)
    rng = art.rand('suspended sediment')
    for _ in range(style.particles):
        x,y = rng.uniform(.045,.955),rng.uniform(.20,.83)
        r = rng.uniform(.00045,.0014)
        base = tuple(int(np.interp(y,[s[0] for s in style.stops],
                                   [s[1][i] for s in style.stops])) for i in range(3))
        c.oval(x,y,r,r*rng.uniform(.55,.85),mix(base,style.light,rng.uniform(.07,.23)))
    return art.over(layer,c.layer())


def _floor(c, edge, color):
    c.poly([*edge,(1.,1.),(0.,1.)],color)


def _sample(edge,x):
    return float(np.interp(x,[p[0] for p in edge],[p[1] for p in edge]))


def bank_profile(base, relief, phase=0.):
    """A continuous periodic bank with matching heights and slopes."""
    xs = np.linspace(0.,1.,181)
    ys = base+relief*(.59*np.cos(math.tau*xs+phase)+.28*np.cos(2*math.tau*xs-phase)
                      +.13*np.cos(4*math.tau*xs+phase))
    # Make the tile boundary flat over a few pixels for mirrored panels.
    weight = np.minimum(1.,np.minimum(xs,1-xs)/.065)
    ys = ys[0]+(ys-ys[0])*weight*weight
    return list(zip(xs,ys))


def sediment_bank(c, rng, edge, style: Substrate, *, strata=4, ripples=45):
    _floor(c,edge,style.body)
    for i in range(1,strata+1):
        f=i/(strata+1)
        band=[(x,y+(1-y)*f*.70) for x,y in edge]
        _floor(c,band,mix(style.body,style.bed,f))
        if i<strata:
            c.line(band,mix(style.body,style.light,.22*(1-f)),.0016)
    for _ in range(ripples):
        x=rng.uniform(.045,.955)
        y=rng.uniform(_sample(edge,x)+.006,.84)
        w=rng.uniform(.009,.034)
        c.line([(x-w/2,y),(x-w*.12,y-.0016),(x+w*.18,y-.0017),(x+w/2,y+.0004)],
               mix(style.bed,style.sediment,rng.uniform(.20,.43)),.0012)


def reef_rock(c,rng,x,y,w,h,style: Substrate,*,beds=4):
    """A connected rounded reef shelf, with interrupted erosion bands.

    Return the top profile so plants and colonies can attach to the rock.
    """
    phase=rng.uniform(-math.pi,math.pi)
    profile=[]
    for i in range(21):
        t=i/20
        dome=math.sin(math.pi*t)**.40*(.89+.051*math.sin(t*16+phase)
                                      +.035*math.sin(t*39-phase))
        profile.append((x+(t-.5)*w,y-h*dome))
    def contour(f):
        return [(u,v+(y-v)*f) for u,v in profile]
    c.poly(profile,style.shadow)
    for i in range(beds):
        a,b=i/beds,(i+1)/beds
        col=mix(style.body,style.light,.62*(1-a)**2)
        c.poly(contour(a)+contour(b)[::-1],col)
        if i:
            for j in range(2,17,5):
                z=rng.randint(2,4)
                c.line(contour(a)[j:j+z],mix(col,style.shadow,.34),.0015)
    for j in (4,9,15):
        f=rng.uniform(.34,.76)
        a,b,d=profile[j],contour(f)[j+1],contour(.95)[max(1,j-1)]
        c.poly([a,profile[j+1],contour(f)[j+2],b],mix(style.body,style.light,.30))
        c.line([a,b,d],mix(style.body,style.shadow,.54),.0013)
    for j in range(3,18,3):
        if rng.random()<.76:
            u,v=contour(.18)[j]
            r=w*rng.uniform(.018,.039)
            c.oval(u,v,r,r*.42,mix(style.body,style.sediment,.47))
    return profile


def reef_shelves(art,style: Substrate,*,edge,rocks):
    c=SceneryCanvas(art);rng=art.rand('submerged ledges')
    sediment_bank(c,rng,edge,style,strata=4,ripples=36)
    for x,y,w,h in rocks:
        reef_rock(c,rng,x,y,w,h,style)
    return c.layer()


def blade(c,root,tip,bend,width,style: PlantStyle,*,rib=True):
    """A curved leaf, with a folded midrib and a tapered tip."""
    dx,dy=tip[0]-root[0],tip[1]-root[1]
    length=max(math.hypot(dx,dy),1e-8);nx,ny=-dy/length,dx/length
    mid=[];left=[];right=[]
    for t in np.linspace(0.,1.,19):
        k=bend*math.sin(math.pi*t)
        x,y=root[0]+dx*t+nx*k,root[1]+dy*t+ny*k
        w=width*math.sin(math.pi*t)**.63*(.94+.06*math.cos(t*math.tau*3))
        mid.append((x,y));left.append((x+nx*w,y+ny*w));right.append((x-nx*w,y-ny*w))
    c.poly(left+right[::-1],style.blade)
    c.poly(left+mid[::-1],mix(style.blade,style.light,.54))
    if rib and width>.003:
        c.line(mid,mix(style.blade,style.light,.48),.00085)


def ribbon_kelp(c,rng,x,y,height,lean,style: PlantStyle,*,leaves=9):
    """A flexible stipe with paired long blades and attached gas floats."""
    phase=rng.uniform(-1.4,1.4)
    def at(t):
        return (x+lean*t*t+height*.045*math.sin(phase+math.tau*t)*t,y-height*t)
    c.line([at(i/36) for i in range(37)],style.stem,max(.0013,height*.012))
    for i in range(1,leaves+1):
        t=i/(leaves+1);u,v=at(t);side=-1 if i%2 else 1
        extent=height*rng.uniform(.25,.40)*(1-.42*t)
        root=(u,v);tip=(u+side*extent*.86+lean*.20,v-extent*rng.uniform(.10,.54))
        c.oval(u,v,.0028,.0038,style.float)
        blade(c,root,tip,side*extent*rng.uniform(.13,.28),extent*rng.uniform(.105,.16),style)
    u,v=at(1.)
    blade(c,at(.86),(u+lean*.12,v-height*.045),height*.016,height*.021,style)


def grass_tuft(c,rng,x,y,height,style: PlantStyle,*,leaves=9,spread=.50,strap=.035):
    """A rooted cluster of strap leaves, with variable lean and height."""
    for _ in range(leaves):
        u=x+rng.uniform(-.009,.009);h=height*rng.uniform(.42,1.)
        tip=(u+rng.uniform(-spread,spread)*h,y-h)
        blade(c,(u,y),tip,rng.uniform(-.26,.26)*h,h*rng.uniform(.70,1.2)*strap,style)


def pondweed(c,rng,x,y,height,style: PlantStyle,*,leaves=7):
    """A submerged stem with paired elliptical, lanceolate leaves."""
    lean=rng.uniform(-.13,.16)*height
    def at(t):
        return x+lean*t*t+height*.035*math.sin(t*math.tau),y-height*t
    c.line([at(i/22) for i in range(23)],style.stem,max(.0014,height*.010))
    for i in range(1,leaves+1):
        t=i/(leaves+1);u,v=at(t)
        for side in (-1,1):
            size=height*rng.uniform(.105,.18)*(1-.32*t)
            blade(c,(u,v),(u+side*size*.83,v-size*rng.uniform(.29,.57)),side*size*.07,size*.29,style)
    u,v=at(1.);blade(c,at(.89),(u,v-height*.06),height*.016,height*.025,style)


def plate_coral(c,rng,x,y,h,style: CoralStyle,*,plates=4):
    """Overlapping scalloped shelves from a branching limestone base."""
    # Several thick plates extend sideways from a common branching base.
    # The lower shelves obscure the stems, rather than balancing on stalks.
    offsets=[(-.30,.24,.53),(.29,.40,.46),(-.14,.62,.43),(.19,.79,.31),(-.04,.96,.27)]
    count=min(plates,len(offsets))
    c.poly([(x-h*.19,y),(x-h*.13,y-h*.55),(x-h*.04,y-h*.87),
            (x+h*.10,y-h*.85),(x+h*.13,y-h*.45),(x+h*.21,y)],style.shadow)
    for i,(dx,dy,span) in enumerate(offsets[:count]):
        u=x+h*dx*rng.uniform(.75,1.18);v=y-h*dy
        rx=h*span*rng.uniform(.86,1.14);ry=rx*rng.uniform(.20,.29)
        slant=rng.uniform(-.14,.14)
        c.poly([(x-h*.12,y-h*max(0.,dy-.24)),(u-rx*.30,v+ry*.5),
                (u+rx*.32,v+ry*.5),(x+h*.13,y-h*max(0.,dy-.24))],style.shadow)
        top=[];lower=[]
        for j in range(45):
            a=math.tau*j/44
            wiggle=1+.11*math.cos(5*a+i)+.062*math.sin(9*a-i)
            xx=rx*math.cos(a)*wiggle
            p=(u+xx,v+ry*math.sin(a)*wiggle+xx*slant)
            top.append(p);lower.append((p[0],p[1]+h*.056))
        c.poly(lower,style.shadow);c.poly(top,mix(style.body,style.light,.10*i))
        c.line(top,style.light,max(.0011,h*.021))
        for _ in range(37):
            a=rng.uniform(0,math.tau);r=math.sqrt(rng.random())*.79
            xx=rx*r*math.cos(a)
            c.oval(u+xx,v+ry*r*math.sin(a)+xx*slant,.00115,.0008,style.polyp)


def massive_coral(c,rng,x,y,w,h,style: CoralStyle):
    """Rounded mound coral with curved, maze-like surface grooves."""
    # Join the lobes at their bases, then cover the join with smaller lobes.
    c.oval(x,y-h*.34,w*.50,h*.38,style.shadow)
    for i in (0,4,1,3,2):
        u=x+(i-2)*w*.145;rx=w*rng.uniform(.21,.26);ry=h*rng.uniform(.32,.50)
        v=y-ry*.72-rng.uniform(0,h*.11)
        c.oval(u,v,rx,ry,style.shadow)
        c.oval(u-rx*.065,v-ry*.11,rx*.91,ry*.91,style.body)
        # Curved broken tracks are drawn only inside the lobe.
        for j in range(6):
            r=rx*(.18+.108*j)
            start=rng.uniform(-math.pi,0);end=start+math.tau*rng.uniform(.48,.82)
            pts=[]
            for a in np.linspace(start,end,24):
                bend=1+.12*math.sin(3*a+j)+.07*math.sin(7*a-j)
                pts.append((u-rx*.065+r*math.cos(a)*bend,
                            v-ry*.11+ry/rx*r*math.sin(a)*bend))
            c.line(pts,mix(style.body,style.shadow,.59),.0016)
            c.line([(a-.001,b-.0007) for a,b in pts],mix(style.body,style.light,.50),.00075)


def meadow(art,style: Substrate,plant: PlantStyle,*,clusters,form='grass',base=.65):
    """Plants, their root banks and scattered sediment share a depth plane."""
    c=SceneryCanvas(art);rng=art.rand('meadow');edge=bank_profile(base,.018,.45)
    sediment_bank(c,rng,edge,style,strata=3,ripples=42)
    for centre,spread,count,height in clusters:
        for i in range(count):
            x=centre+spread*(i/max(1,count-1)-.5)+rng.uniform(-.004,.004)
            y=_sample(edge,x)+.005;h=height*rng.uniform(.58,1.12)
            if form=='ribbon':
                ribbon_kelp(c,rng,x,y,h,rng.uniform(-.050,.050),plant)
            elif form=='pondweed':
                pondweed(c,rng,x,y,h,plant)
            elif form=='grass':
                grass_tuft(c,rng,x,y,h,plant,leaves=8)
            else:
                raise ValueError(f'Unknown submerged plant form: {form}')
    for x in (.11,.32,.57,.83):
        y=_sample(edge,x)+.009
        reef_rock(c,rng,x,y,rng.uniform(.055,.087),rng.uniform(.022,.043),style,beds=3)
    return c.layer()


def coral_bank(art,style: Substrate,palettes: tuple[CoralStyle,...],*,rocks,colonies):
    c=SceneryCanvas(art);rng=art.rand('plate reef');edge=bank_profile(.69,.017,1.2)
    sediment_bank(c,rng,edge,style,strata=3,ripples=32)
    profiles=[reef_rock(c,rng,*rock,style) for rock in rocks]
    for i,(x,h,kind) in enumerate(colonies):
        y=min([_sample(edge,x)]+[_sample(p,x) for p in profiles if p[0][0]<=x<=p[-1][0]])+.004
        palette=palettes[i%len(palettes)]
        if kind=='plate':
            plate_coral(c,rng,x,y,h,palette,plates=rng.randint(3,5))
        elif kind=='massive':
            massive_coral(c,rng,x,y,h*1.15,h,palette)
        else:
            raise ValueError(f'Unknown coral form: {kind}')
    return c.layer()


def estuary_flats(art,style: Substrate,*,base=.55,channels=4):
    """Low salt-marsh banks with shallow channels, above the waterline."""
    c=SceneryCanvas(art);rng=art.rand('tidal channels')
    edge=bank_profile(base,.025,2.4)
    _floor(c,edge,style.body)
    for i in range(channels):
        f=(i+1)/(channels+1)
        top=bank_profile(base+.32*f,.018+.015*f,2.4+i*.9)
        lower=[(x,y+.025+.011*f) for x,y in top]
        c.poly(top+lower[::-1],style.water)
        c.line(top,style.sediment,.003)
        for _ in range(13):
            x=rng.uniform(.055,.945);y=_sample(top,x)+.009
            w=rng.uniform(.014,.046)
            c.line([(x-w/2,y),(x+w/2,y-.001)],mix(style.water,style.water_light,.55),.0014)
    return c.layer()


def salt_reeds(c,rng,x,y,h,style: PlantStyle,*,stems=7):
    """Narrow shore reeds with seed heads. Not a submerged plant."""
    for i in range(stems):
        u=x+rng.uniform(-.017,.017);height=h*rng.uniform(.56,1.05)
        tip=(u+rng.uniform(-.22,.22)*height,y-height)
        c.line([(u,y),((u+tip[0])*.5,y-height*.52),tip],style.stem,max(.0014,height*.015))
        c.oval(tip[0],tip[1]+.003,.0038,height*.055,style.float)
        for side in (-1,1):
            t=rng.uniform(.24,.53)
            start=(u+(tip[0]-u)*t,y-height*t)
            blade(c,start,(start[0]+side*height*rng.uniform(.14,.31),start[1]-height*rng.uniform(.24,.40)),side*height*.075,height*.024,style)


def reed_bank(art,style: Substrate,plant: PlantStyle,*,clusters):
    c=SceneryCanvas(art);rng=art.rand('reed shore')
    edge=bank_profile(.655,.026,1.0)
    _floor(c,edge,style.body)
    c.line(edge,style.light,.006)
    water=bank_profile(.675,.016,2.1);_floor(c,water,style.water)
    c.line(water,style.sediment,.004)
    for centre,spread,n,height in clusters:
        for i in range(n):
            x=centre+spread*(i/max(1,n-1)-.5)
            y=_sample(edge,x)+.015
            salt_reeds(c,rng,x,y,height*rng.uniform(.70,1.10),plant)
    for _ in range(30):
        x=rng.uniform(.06,.94);y=rng.uniform(.71,.90);w=rng.uniform(.015,.042)
        c.line([(x-w/2,y),(x+w/2,y-.001)],mix(style.water,style.water_light,.45),.0015)
    return c.layer()


def tidepools(art,style: Substrate,*,pools):
    """Irregular pools enclosed by attached intertidal rock shelves."""
    c=SceneryCanvas(art);rng=art.rand('intertidal bank')
    edge=bank_profile(.61,.025,1.8)
    sediment_bank(c,rng,edge,style,strata=4,ripples=28)
    for x,y,rx,ry in pools:
        outline=[]
        phase=rng.uniform(-math.pi,math.pi)
        for i in range(42):
            a=math.tau*i/41;r=1+.12*math.sin(5*a+phase)+.06*math.cos(9*a-phase)
            outline.append((x+rx*math.cos(a)*r,y+ry*math.sin(a)*r))
        c.poly(outline,style.shadow)
        c.poly([(x+(u-x)*.89,y+(v-y)*.83-.001) for u,v in outline],style.water)
        c.line(outline,style.light,.0025)
        c.line([(x+(u-x)*.88,y+(v-y)*.82) for u,v in outline[:22]],style.water_light,.0018)
        for i in range(7):
            u=x+rng.uniform(-.50,.50)*rx;v=y+rng.uniform(-.38,.38)*ry
            w=rx*rng.uniform(.10,.27)
            c.line([(u-w,v),(u+w,v-.0014)],mix(style.water,style.water_light,.52),.0014)
    for x,y,w,h in ((.12,.643,.13,.08),(.39,.645,.13,.07),(.68,.638,.15,.10),(.90,.65,.09,.07)):
        reef_rock(c,rng,x,y,w,h,style,beds=3)
    return c.layer()


def littoral_sky(art, stops, cloud, water_light, *, horizon=.53, waves=180):
    """An above-water sky and sea horizon without a fixed sun or landmark."""
    layer=art.opaque(art.ramp(stops))
    env=np.sin(math.pi*art.u)**2
    n=art.noise('coastal cloud',cells=6.,octaves=3,stretch=4.5)
    mask=env*smoothstep(.38,.77,n)*np.exp(-((art.v-.38)/.104)**2)*smoothstep(horizon,.44,art.v)
    art.tint(layer,mask,cloud,.60)
    c=SceneryCanvas(art);rng=art.rand('tidal ripples')
    for _ in range(waves):
        y=rng.uniform(horizon+.008,.85);t=(y-horizon)/(1-horizon)
        w=rng.uniform(.008,.025)*(.55+t);x=rng.uniform(.045+w,.955-w)
        base=tuple(int(np.interp(y,[s[0] for s in stops],[s[1][i] for s in stops])) for i in range(3))
        c.line([(x-w,y+.0007),(x,y),(x+w,y+.001)],mix(base,water_light,rng.uniform(.20,.52)),.0013)
    return art.over(layer,c.layer())
