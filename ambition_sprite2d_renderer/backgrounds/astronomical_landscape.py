"""Shared static astronomical and orbital scenery in normalized panel space.

Planetary bodies are optional landmarks, not geography or simulation. Ring
occlusion and the day/night terminator are computed together on one layer.
Station structures use orthographic silhouettes; openings are real alpha.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import Art, RGB, mix, scale, smoothstep


@dataclass(frozen=True)
class SpaceStyle:
    top: RGB
    bottom: RGB
    star: RGB
    nebula: RGB
    dust: RGB


@dataclass(frozen=True)
class PlanetStyle:
    body: RGB
    light: RGB
    night: RGB
    belt: RGB
    ring: RGB
    air: RGB


@dataclass(frozen=True)
class SurfaceStyle:
    body: RGB
    light: RGB
    shadow: RGB
    dust: RGB
    accent: RGB


@dataclass(frozen=True)
class StationStyle:
    shell: RGB
    highlight: RGB
    shadow: RGB
    joint: RGB
    solar: RGB
    cell: RGB
    lamp: RGB
    warning: RGB


def starfield(art: Art, p: SpaceStyle, *, count=620, nebula=0., tag='stars'):
    """A repeat-safe star field; keep all resolved stars off the tile edges."""
    layer = art.opaque(art.ramp([(0., p.top), (.64, p.bottom), (1., p.top)]))
    if nebula:
        u, v = art.u, art.v
        envelope = np.sin(math.pi*u)**2
        path = .43 + .11*np.sin(math.tau*(u-.17))
        cloud = art.noise((tag, 'cloud'), cells=4., octaves=5, stretch=1.7)
        filament = art.noise((tag, 'dust'), cells=12., octaves=4, stretch=2.5)
        band = np.exp(-((v-path)/.19)**2)
        art.tint(layer, envelope*band*smoothstep(.16,.75,cloud), p.nebula, nebula*.98)
        art.tint(layer, envelope*band*smoothstep(.50,.85,filament)*cloud, p.dust, nebula*.83)
        art.shade(layer, envelope*band*smoothstep(.62,.86,cloud)*smoothstep(.6,.84,1-filament), .32)
    c = SceneryCanvas(art)
    rng = art.rand((tag, 'points'))
    for i in range(count):
        x, y = rng.uniform(.018,.982), rng.uniform(.016,.984)
        radius = rng.uniform(.00055,.0012) if i%13 else rng.uniform(.0013,.0021)
        color = mix(p.bottom, p.star, rng.uniform(.35,.9) if i%13 else .94)
        c.oval(x,y,radius,radius,color)
        if i%97 == 0:
            faint = mix(p.bottom,color,.52)
            c.line([(x-radius*2.2,y),(x+radius*2.2,y)], faint,.00065)
            c.line([(x,y-radius*2.2),(x,y+radius*2.2)], faint,.00065)
            c.oval(x,y,radius*.76,radius*.76,color)
    return art.over(layer,c.layer())


def planet_body(art: Art, p: PlanetStyle, *, center=(.53,.43), radius=.12,
                gas=True, rings=False, tilt=-.18, opening=.32, sun=(-.65,-.45,.58)):
    """Lit sphere and projected ring plane, with opaque silhouettes.

    The rear annulus is behind the globe; the nearer half is in front.
    Materials, tilt, phase and the apparent ring opening are independent.
    The body is not tied to any specific planet or dimension.
    """
    if radius <= 0 or not 0 < opening <= 1:
        raise ValueError('positive radius and ring opening in (0, 1] required')
    cx,cy=center
    # Limit the expensive spherical material calculations to the bounding box.
    extent=radius*(2.36 if rings else 1.01)
    x0=max(0,int((cx-extent)*(art.n-1)));x1=min(art.n,int((cx+extent)*(art.n-1))+2)
    y0=max(0,int((cy-extent)*(art.n-1)));y1=min(art.n,int((cy+extent)*(art.n-1))+2)
    out=art.blank()
    if x0>=x1 or y0>=y1:
        return out
    u=(art.u[y0:y1,x0:x1]-cx)/radius
    v=(art.v[y0:y1,x0:x1]-cy)/radius
    r2=u*u+v*v
    z=np.sqrt(np.maximum(0.,1.-r2))
    sx,sy,sz=np.asarray(sun,dtype=np.float32)/np.linalg.norm(sun)
    illum=np.clip(u*sx+v*sy+z*sz,0.,1.)
    lit=.13+.87*illum**.72
    qx=u*math.cos(tilt)+v*math.sin(tilt)
    qy=-u*math.sin(tilt)+v*math.cos(tilt)
    view=out[y0:y1,x0:x1]
    if rings:
        rr=np.sqrt(qx*qx+(qy/opening)**2)
        ring=((rr>=1.30)&(rr<=2.24)&~((rr>1.84)&(rr<1.95)))
        bands=.80+.12*np.sin(rr*49.)+.07*np.sin(rr*113.)
        ringpaint=np.asarray(p.ring,dtype=np.float32)*bands[...,None]
        ringpaint*=np.clip(.89-.13*qx, .54,1.)[...,None]
        rear=ring&(qy<0)
        view[rear,:3]=ringpaint[rear];view[rear,3]=1.
    if gas:
        lat=qy+.10*z+.019*np.sin(qx*8+qy*10)+.013*np.sin(qx*17-qy*13)
        pattern=np.clip(.50+.25*np.sin(lat*19)+.15*np.sin(lat*43+.6*np.sin(qx*9))+.10*np.sin(lat*89),0,1)
        body=np.asarray(p.body,dtype=np.float32)+(np.asarray(p.belt,dtype=np.float32)-p.body)*pattern[...,None]
        # A quiet, elongated storm detail, following the banded surface.
        storm=((qx+.28)/.22)**2+((qy-.16)/.075)**2
        k=np.exp(-storm*1.6)*(1-.3*np.cos(storm*8))*.46
        body=body*(1-k[...,None])+np.asarray(p.light)*k[...,None]
    else:
        # Irregular albedo and circular impact basins on a spherical disc.
        lon=np.arctan2(u,np.maximum(z,.001))
        tex=.53+.21*np.sin(lon*5+v*8)+.09*np.sin(lon*12-v*14)+.035*np.sin(lon*36+v*29)
        body=np.asarray(p.body)+(np.asarray(p.light)-p.body)*np.clip(tex,0,1)[...,None]
        rng=art.rand(('craters',center,radius))
        for _ in range(35):
            x,y=rng.uniform(-.84,.84),rng.uniform(-.84,.84)
            if x*x+y*y>.76:continue
            rad=rng.uniform(.046,.21);squash=max(.38,math.sqrt(1-x*x-y*y))
            d=np.sqrt(((u-x)/squash)**2+(v-y)**2)/rad
            bowl=np.exp(-(d/.72)**4)*.30
            rim=np.exp(-((d-.93)/.115)**2)*(.17+.13*np.clip((y-v)/rad,-1,1))
            body*=1+(rim-bowl)[...,None]
    color=np.asarray(p.night)+(body-np.asarray(p.night))*lit[...,None]
    edge=np.clip((np.sqrt(r2)-.96)/.04,0,1)*illum*.35
    color=color*(1-edge[...,None])+np.asarray(p.air)*edge[...,None]
    disc=r2<=1.
    view[disc,:3]=np.clip(color[disc],0,255);view[disc,3]=1.
    if rings:
        front=ring&(qy>=0)
        view[front,:3]=ringpaint[front];view[front,3]=1.
    return out


def planet_horizon(art: Art, p: PlanetStyle, space: SpaceStyle, *, curvature=.12):
    """Broad atmospheric limb with ocean, continents and cloud belts.

    Smoothly taper the surface detail at the ends, keeping a continuous
    horizon for the existing mirrored-panel renderer. This is illustrative,
    not a georeferenced planetary map.
    """
    layer=starfield(art,space,count=480,tag='limb')
    u,v=art.u,art.v
    t=u-.5
    horizon=.485+curvature*(2*t)**2
    depth=v-horizon
    envelope=np.sin(math.pi*u)**2
    land=smoothstep(.47,.59,art.noise('continents',cells=4.2,octaves=5,stretch=1.6))*envelope
    dry=smoothstep(.62,.82,art.noise('desert',cells=5,octaves=3))*land
    base=np.asarray(p.body,dtype=np.float32)
    surface=base+(np.asarray(p.belt,dtype=np.float32)-base)*land[...,None]
    surface=surface*(1-.28*dry[...,None])+np.asarray(p.light)*.28*dry[...,None]
    clouds=smoothstep(.54,.73,art.noise('cloud belts',cells=9,octaves=5,stretch=3.7))*envelope
    clouds*=.70+.30*np.cos(depth*42+np.sin(u*9))
    surface=surface*(1-.75*clouds[...,None])+np.asarray(p.air)*.75*clouds[...,None]
    dark=.68+.29*np.clip(depth/.29,0,1)
    surface*=dark[...,None]
    art.put(layer,(depth>=0).astype(np.float32),surface)
    art.tint(layer,np.exp(-((depth+.003)/.009)**2),p.air,.92)
    art.tint(layer,np.exp(-((depth+.009)/.034)**2)*(depth<0),p.air,.28)
    return layer


def _crest(x, base, amp, phase, *, icy=False):
    """Broken ridge profile with level shoulders at both panel ends."""
    x=np.asarray(x)
    knots=np.array([0,.045,.11,.17,.23,.29,.34,.40,.47,.53,.58,.63,.70,.76,.82,.88,.95,1.])
    # The rock country has varied erosion and angular peaks; ice has wider
    # ridges with steep block faces and offset crest plates.
    if icy:
        shape=np.array([0,0,.18,.51,.60,.25,.42,.93,.98,.32,.28,.57,.62,.20,.39,.24,0,0])
    else:
        shape=np.array([0,0,.34,.28,.72,.42,.16,.57,.48,.77,.98,.61,.30,.53,.24,.34,0,0])
    interior=np.sin(math.pi*knots)**2
    shape=np.maximum(0,shape+.12*np.sin(knots*math.tau*3+phase)*interior)
    return base-amp*np.interp(x,knots,shape)


def _under(c, profile, color):
    c.poly([*profile,(1.,1.),(0.,1.)],color)


def crater(c: SceneryCanvas, x, y, rx, ry, p: SurfaceStyle, *, ejecta=True, phase=0.):
    """Irregular raised rim, illuminated far wall and recessed near floor."""
    def loop(k, dx=0.,dy=0.):
        return [(x+dx+rx*k*math.cos(a)*(1+.055*math.sin(5*a+phase)+.027*math.sin(9*a)),
                 y+dy+ry*k*math.sin(a)*(1+.060*math.sin(4*a+phase)))
                for a in np.linspace(0.,math.tau,45)]
    if ejecta:
        c.poly(loop(1.22),mix(p.body,p.dust,.42))
        for k in range(7):
            a=k*math.tau/7+phase
            u=x+rx*math.cos(a);v=y+ry*math.sin(a)
            c.poly([(u,v),(x+rx*1.39*math.cos(a+.04),y+ry*1.46*math.sin(a+.04)),
                    (x+rx*1.12*math.cos(a+.18),y+ry*1.15*math.sin(a+.18))],mix(p.body,p.dust,.45))
    c.poly(loop(1.),p.light)
    c.poly(loop(.86,dy=-.08*ry),p.shadow)
    c.poly(loop(.69,dx=.07*rx,dy=.20*ry),mix(p.shadow,p.body,.53))
    c.line([(x-rx*.76,y+ry*.16),(x-rx*.45,y+ry*.45),(x+rx*.25,y+ry*.50),(x+rx*.67,y+ry*.25)],mix(p.body,p.dust,.65),.0016)


def airless_landscape(art: Art, p: SurfaceStyle, *, near=False, icy=False, craters=8):
    """Barren horizons and impact-strewn or fractured surface shelves."""
    c=SceneryCanvas(art);rng=art.rand('surface');xs=np.linspace(0.,1.,481)
    if not near:
        for k,base in enumerate((.58,.645,.745)):
            # The distant silhouettes use different horizontal phase offsets.
            phase=k*1.35+.4
            ys=_crest(xs,base,.16-k*.032,phase,icy=icy)
            color=mix(p.body,p.shadow,.07+k*.23)
            _under(c,list(zip(xs,ys)),color)
            for x in np.linspace(.075,.91,15):
                x+=rng.uniform(-.015,.015);w=rng.uniform(.017,.044)
                y=float(_crest(x,base,.16-k*.032,phase,icy=icy))
                end=float(_crest(x+w,base,.16-k*.032,phase,icy=icy))
                foot=max(y,end)+rng.uniform(.048,.109)
                c.poly([(x,y+.003),(x+w*.30,y+.026),(x+w,foot),(x+w*.52,foot+.011)],mix(color,p.shadow,.45))
                c.line([(x+.003,y+.006),(x+w*.29,y+.033)],mix(color,p.light,.30),.0028)
                if icy:
                    c.line([(x+w*.35,y+.034),(x+w*.40,foot-.012),(x+w*.54,foot)],mix(color,p.accent,.32),.002)
            c.line(list(zip(xs,ys+.002)),mix(p.light,color,.65),.0022)
        return c.layer()
    ys=_crest(xs,.635,.076,2.3,icy=icy)
    _under(c,list(zip(xs,ys)),p.body)
    _under(c,list(zip(xs,ys+.095)),mix(p.body,p.shadow,.25))
    c.line(list(zip(xs,ys+.002)),mix(p.light,p.body,.40),.0027)
    if icy:
        for i,x in enumerate(np.linspace(.115,.86,7)):
            y=float(_crest(x,.635,.076,2.3,icy=True))+.004
            sign=-1 if i%3==0 else 1
            points=[(x,y),(x+sign*.017,y+.028),(x-sign*.005,y+.055),(x+sign*.031,y+.105),(x+sign*.012,y+.169),(x+sign*.044,y+.256)]
            c.line(points,p.shadow,.006)
            c.line([(a+.005,b) for a,b in points],p.accent,.0027)
            for j in (1,3):
                a,b=points[j];c.line([(a,b),(a-sign*.025,b+.030),(a-sign*.043,b+.051)],p.shadow,.003)
    else:
        # Scatter large basins and smaller overlapping impacts, varying depth
        # and spacing instead of arranging equal holes along a row.
        sites=[]
        for i,x in enumerate(np.linspace(.12,.88,craters)):
            x+=rng.uniform(-.025,.025)
            rx=rng.uniform(.021,.060);ry=rx*rng.uniform(.27,.43)
            y=float(_crest(x,.635,.076,2.3))+rng.uniform(.023,.058)+(i%3)*.008
            sites.append((x,y,rx,ry,rng.uniform(0,6)))
        for x,y,rx,ry,phase in sorted(sites,key=lambda q:q[1]):
            crater(c,x,y,rx,ry,p,phase=phase)
        for x,y,rx,ry,phase in sites[::2]:
            crater(c,x+rx*.86,y+ry*1.08,rx*.27,ry*.34,p,ejecta=False,phase=phase)
    for _ in range(110):
        x=rng.uniform(.065,.935);y=float(_crest(x,.635,.076,2.3,icy=icy))+rng.uniform(.009,.25)
        w=rng.uniform(.002,.010);h=w*rng.uniform(.40,1.)
        c.poly([(x-w,y),(x-w*.45,y-h),(x+w*.45,y-h*.72),(x+w,y)],mix(p.light,p.dust,.65))
        c.poly([(x+w*.45,y-h*.72),(x+w,y),(x-w*.1,y)],p.shadow)
    return c.layer()


def beam(c, a, b, w, p: StationStyle):
    c.line([a,b],p.shadow,w*1.25)
    c.line([a,b],p.shell,w)
    c.line([(a[0],a[1]-.0018),(b[0],b[1]-.0018)],p.highlight,w*.23)


def truss(c, left, right, y, depth, p: StationStyle, *, bays=8):
    """Level double-chord truss. Open web, not a solid silhouette."""
    for yy in (y-depth/2,y+depth/2):beam(c,(left,yy),(right,yy),.010,p)
    for i in range(bays):
        a=left+(right-left)*i/bays;b=left+(right-left)*(i+1)/bays
        beam(c,(a,y-depth/2),(b,y+depth/2),.006,p)
        beam(c,(a,y+depth/2),(a,y-depth/2),.006,p)
        c.rect(a-.004,y-depth/2-.004,a+.004,y-depth/2+.004,p.joint)


def solar_panel(c,x,y,w,h,p: StationStyle, *, rows=7, columns=5):
    """Face-on segmented solar wing with bus bars and perimeter rails."""
    c.rect(x,y,x+w,y+h,p.shadow)
    c.rect(x+.004,y+.004,x+w-.004,y+h-.004,p.solar)
    gap=.002
    for i in range(columns):
        for j in range(rows):
            a=x+.006+i*(w-.012)/columns;b=y+.006+j*(h-.012)/rows
            ww=(w-.012)/columns;hh=(h-.012)/rows
            c.rect(a+gap,b+gap,a+ww-gap,b+hh-gap,mix(p.solar,p.cell,.43+.13*((i+j)%3)))
            c.line([(a+gap,b+gap),(a+ww-gap,b+gap)],mix(p.cell,p.highlight,.29),.0012)
    c.rect(x+w*.49,y,x+w*.51,y+h,p.highlight)
    c.line([(x,y),(x+w,y)],p.highlight,.0024)


def pressure_module(c,x,y,w,h,p: StationStyle, *, windows=4):
    """Orthographic pressure vessel, end caps, flange ribs and access panels."""
    r=h*.43
    c.oval(x+r,y+h/2,r,h/2,p.shadow);c.oval(x+w-r,y+h/2,r,h/2,p.shadow)
    c.rect(x+r,y,x+w-r,y+h,p.shadow)
    c.oval(x+r,y+h/2,r*.91,h*.465,p.shell);c.oval(x+w-r,y+h/2,r*.91,h*.465,p.shell)
    c.rect(x+r,y+h*.035,x+w-r,y+h*.965,p.shell)
    c.rect(x+r,y+h*.10,x+w-r,y+h*.23,p.highlight)
    c.rect(x+r,y+h*.76,x+w-r,y+h*.94,mix(p.shell,p.shadow,.48))
    for a in (x+r*.75,x+w-r*.75):
        c.rect(a-.003,y+h*.05,a+.003,y+h*.95,p.joint)
        c.line([(a-.004,y+h*.08),(a-.004,y+h*.88)],p.highlight,.002)
    for i in range(windows):
        a=x+r+(w-2*r)*(i+.5)/max(windows,1)
        ww=min(.016,(w-2*r)/max(windows,1)*.60)
        c.rect(a-ww/2,y+h*.37,a+ww/2,y+h*.62,p.shadow)
        c.rect(a-ww*.35,y+h*.41,a+ww*.35,y+h*.58,p.lamp)
        c.line([(a-ww*.35,y+h*.42),(a+ww*.35,y+h*.42)],p.highlight,.0012)
    c.rect(x+.006,y+h*.44,x+.018,y+h*.57,p.warning)


def solar_trusses(art: Art, p: StationStyle, *, groups=3, distant=False):
    c=SceneryCanvas(art)
    y=.49 if distant else .53
    left,right=(-.04,1.04)
    depth=.025 if distant else .040
    # Keep the continuous beam at its boundary color; braces inside tile only.
    for yy in (y-depth/2,y+depth/2):c.rail(yy,.006,p.shell,p.highlight,p.shadow)
    for i in range(groups):
        x=.09+(.82/groups)*(i+.5)
        w=min(.19,.62/groups)*( .84 if distant else 1.)
        h=.091 if distant else .125
        beam(c,(x,y-h-.024),(x,y+h+.024),.008,p)
        solar_panel(c,x-w/2,y-h-.022,w,h,p,rows=5,columns=5)
        solar_panel(c,x-w/2,y+.022,w,h,p,rows=5,columns=5)
        c.rect(x-.012,y-.017,x+.012,y+.017,p.joint)
        c.oval(x,y,.004,.004,p.lamp)
    return c.layer()


def station_spar(art: Art, p: StationStyle, *, groups=4):
    """Distant modules with varied lengths, attached panels and spars."""
    c=SceneryCanvas(art);y=.46
    c.rail(y,.008,p.shadow,p.shell,p.joint)
    for i in range(groups):
        x=.06+(.88/groups)*i;w=.88/groups*(.73 if i%2 else .85)
        h=.055 if i%3 else .047
        pressure_module(c,x,y-h*.78,w,h,p,windows=3 if i%2 else 4)
        beam(c,(x+w/2,y+.011),(x+w/2,y+.053),.006,p)
        if i%3!=1:
            solar_panel(c,x+w*.26,y+.023,w*.48,.046,p,rows=3,columns=5)
        else:
            for k in range(4):c.rect(x+w*.22+k*w*.15,y+.024,x+w*.30+k*w*.15,y+.047,p.joint)
    return c.layer()


def pressure_deck(art: Art, p: StationStyle, *, groups=3, grounded=False):
    c=SceneryCanvas(art);y=.56
    if grounded:
        _under(c,[(0,.654),(1,.654)],mix(p.shadow,p.shell,.15))
        c.rail(.654,.007,p.joint,p.shell,p.shadow)
    else:
        c.rail(y+.060,.010,p.joint,p.shell,p.shadow)
    for i in range(groups):
        x=.04+(.92/groups)*i;w=.92/groups*(.84 if i%2 else .89)
        h=.086 if i%2==0 else .108
        pressure_module(c,x,y-h,w,h,p,windows=5 if i%2 else 3)
        for dx in (.14,.86):
            xx=x+w*dx
            beam(c,(xx,y-.005),(xx,y+.048),.009,p)
            foot=.654 if grounded else y+.060
            beam(c,(xx,y+.048),(xx+w*.04,foot),.008,p)
            c.rect(xx+w*.04-.011,foot-.004,xx+w*.04+.014,foot+.003,p.joint)
        c.rect(x+w*.40,y+.006,x+w*.60,y+.038,p.shadow)
        c.rect(x+w*.43,y+.012,x+w*.57,y+.022,p.warning)
        # Pressure collar / docking connector stays attached to its vessel.
        if i<groups-1:
            end=x+w
            c.rect(end-.003,y-.059,end+.027,y-.031,p.joint)
            c.rect(end+.004,y-.054,end+.021,y-.036,p.shell)
    return c.layer()


def service_trusses(art: Art, p: StationStyle, *, bays=7):
    c=SceneryCanvas(art)
    # Continuous boundary rails; the cross braces don't cross the panel edge.
    for y in (.355,.645):
        for dy in (-.025,.025):c.rail(y+dy,.009,p.shell,p.highlight,p.shadow)
        truss(c,.045,.955,y,.050,p,bays=bays)
    for x in (.16,.50,.84):
        beam(c,(x,.385),(x,.620),.013,p)
        beam(c,(x+.026,.385),(x+.026,.620),.008,p)
        for k in range(4):
            y=.385+k*.059
            beam(c,(x,y),(x+.026,y+.059),.004,p)
        c.rect(x-.009,.375,x+.036,.391,p.joint)
        c.oval(x+.013,.381,.004,.004,p.lamp)
    return c.layer()


def observation_ports(art: Art, p: StationStyle, *, bays=4):
    """Transparent open windows surrounded by steel cladding and ribs."""
    c=SceneryCanvas(art)
    c.rect(0,0,1,1,p.shadow)
    for y in (.13,.23,.70,.82,.92):c.rail(y,.012,p.shell,p.highlight,p.shadow)
    for y in (.31,.681):c.rail(y,.008,p.joint,p.shell,p.shadow)
    for i in range(bays):
        x=i/bays;w=1/bays
        a,b=x+.027,x+w-.027;top,bot=.345,.655;cut=.030
        rim=[(a,top+cut),(a+cut,top),(b-cut,top),(b,top+cut),(b,bot-cut),(b-cut,bot),(a+cut,bot),(a,bot-cut)]
        c.poly(rim,p.shell)
        inner=[(a+.009,top+cut+.006),(a+cut+.006,top+.009),(b-cut-.006,top+.009),(b-.009,top+cut+.006),(b-.009,bot-cut-.006),(b-cut-.006,bot-.009),(a+cut+.006,bot-.009),(a+.009,bot-cut-.006)]
        c.poly(inner,(0,0,0,0))
        c.line(rim[:4],p.highlight,.003)
        c.line(rim[4:]+[rim[0]],p.joint,.003)
        for yy in (.307,.691):
            c.rect(x+w*.42,yy,x+w*.58,yy+.006,p.lamp)
        if i:
            c.rect(x-.012,.341,x+.012,.655,p.joint)
            c.rect(x-.005,.356,x+.005,.639,p.shell)
            for yy in (.371,.624):c.oval(x,yy,.004,.004,p.highlight)
    return c.layer()
