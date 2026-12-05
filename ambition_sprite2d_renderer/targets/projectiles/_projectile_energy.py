"""Procedural charge-shot materials. Phase is in radians and repeats at tau.

Fields describe the visible surface and its emitted wake. Ribbons describe
streams of plasma, not decorative circles. All coordinates are logical pixels.
"""
from __future__ import annotations

import math

import numpy as np

from ...authoring.array_curves import smoothstep_between as smooth
from ...authoring.fx_motion import Effect, _grid, _palette, polar, sparks, fade

BLUE = (24, 105, 213)
AQUA = (55, 217, 255)
ICE = (206, 254, 255)
WHITE = (255, 255, 255)
BLACK = (5, 5, 7)
GREY = (125, 125, 125)
PLASMA = ((12, 27, 83), (22, 79, 192), (25, 177, 244), (102, 244, 255), (225, 255, 255), WHITE)
CRIMSON = ((65, 9, 32), (139, 13, 38), (226, 28, 45), (255, 101, 35), (255, 213, 103), (255, 252, 219))


def _coordinates(c: Effect, center, radius):
    x, y = _grid(c.size, c.scale)
    u, v = (x-center[0])/radius, (y-center[1])/radius
    return u, v, np.hypot(u, v), np.arctan2(v, u)


def wake(c: Effect, center, radius, phase, *, void=False, crimson=False, intensity=1., tail_length=2.7):
    """Advect a tapering wake in -x. The filaments shear as they move back."""
    u, v, _, _ = _coordinates(c, center, radius)
    length = min(tail_length*radius, center[0]-3.0)/radius
    distance = np.clip((-u+.12)/(length+.12), 0., 1.)
    wave = .17*np.sin(phase - 7*distance) + .06*np.sin(2*phase+13*distance)
    width = .66*(1-distance)**.88 + .04
    q = (v-wave*distance)/width
    envelope = (1-smooth(.72, 1.0, distance))*smooth(-.10,.26,-u)
    # The broad tail has a narrow bright current. It is not a chain of discs.
    folds = .5+.5*np.sin(12*q - 14*distance + 2*phase)
    density = (1-smooth(.35,1.04,np.abs(q)))*envelope
    if void:
        rim = np.exp(-((np.abs(q)-.80)/.13)**2)*envelope
        c.field(BLACK, density*.86*intensity)
        c.field(WHITE, rim*(.28+.70*folds)*intensity)
    else:
        heat = np.clip(.70*(1-np.abs(q))+.29*folds-.36*distance,0,1)
        c.field(_palette(heat, CRIMSON if crimson else PLASMA), density*(.74+.24*folds)*intensity)
    # Long, curved edge filaments. Their ends terminate inside the frame.
    for j in range(3 if radius >= 10 else 2):
        sign = -1 if j%2 else 1
        pts = []
        widths = []
        for k in range(22):
            t=k/21
            d=.44+(length-.44)*t
            dy=sign*(.54+.10*j)*(1-t)**.8+.15*math.sin(phase-8*t+j)*t
            pts.append((center[0]-radius*d, center[1]+radius*dy))
            widths.append(radius*.076*math.sin(math.pi*t)**.7+.02)
        c.ribbon(pts,widths,WHITE if void else ((255,78,36) if crimson else BLUE),.74*intensity,
                 core=None if void else ((255,225,136) if crimson else ICE),core_ratio=.37)


def plasma(c: Effect, center, radius, phase, *, crimson=False, alpha=1.):
    """A luminous turbulent volume with moving curved caustics."""
    u,v,r,a = _coordinates(c,center,radius)
    # A low-frequency traveling deformation controls the silhouette. Fine
    # angular shear produces plasma filaments inside it, rather than rings.
    boundary = 1+.055*np.sin(3*a-phase)+.038*np.sin(7*a+2*phase)+.022*np.sin(11*a-phase)
    d = r/boundary
    shear = a+2.6*r+ .23*np.sin(3*a-2*phase+4*r)
    filaments = (.5+.5*np.sin(4*shear-2*phase))**4
    secondary = (.5+.5*np.sin(7*a-6*r+phase+.6*np.sin(3*shear)))**7
    inner = np.exp(-2.25*d*d)
    # An off-axis white-hot region and dimmer lower rim make the body read
    # as volume, with continuous circulation over the surface.
    hot = np.exp(-5*((u-.17-.10*math.cos(phase))**2+(v+.17-.09*math.sin(phase))**2))
    corona = np.exp(-((d-.88)/.105)**2)
    energy = np.clip(.12+.58*inner+.31*hot+.30*filaments*(.35+.65*d)+.12*secondary+.15*corona,0,1)
    palette = CRIMSON if crimson else PLASMA
    c.glow(center,radius*1.65,palette[2],.43*alpha)
    coverage = (1-smooth(.94,1.045,d))*alpha
    c.field(_palette(energy,palette),coverage)
    # Curved surface arcs remain inside the volume and rotate with the flow.
    for j in range(2 if radius<9 else 3):
        theta=phase+j*math.tau/3
        pts=[polar(center,theta+1.12*k/24,radius*(.35+.47*k/24)) for k in range(25)]
        widths=[radius*.055*math.sin(math.pi*k/24)**.8+.02 for k in range(25)]
        c.ribbon(pts,widths,palette[3],.70*alpha,core=palette[-1],core_ratio=.44)


def aperture(c: Effect, center, radius, phase, *, alpha=1.):
    """Opaque black void, bounded by moving white caustics and black folds.

    This is a material change, not the blue plasma palette mapped to grey.
    """
    u,v,r,a = _coordinates(c,center,radius)
    # The aperture contracts and stretches in alternating directions. Its
    # interior remains almost black even on a bright background.
    boundary=1+.085*np.sin(3*a+phase)+.045*np.sin(7*a-2*phase)+.036*np.sin(11*a+phase)
    d=r/boundary
    curl=a-3.4*r+phase+.32*np.sin(3*a+phase+5*r)
    folds=(.5+.5*np.sin(5*curl))**5
    corona=np.exp(-((d-1.05)/.13)**2)
    c.field(GREY,corona*.30*alpha)
    c.field(BLACK,(1-smooth(.99,1.06,d))*alpha)
    # The rim is interrupted by moving black folds. At some angles a white
    # caustic flows inward, then disappears into the black center.
    edge=np.exp(-((d-(.97-.075*folds))/.065)**2)
    inward=folds*np.exp(-((d-.77)/.20)**2)*smooth(.37,.72,d)
    c.field(WHITE,np.clip(edge*(.70+.30*folds)+.65*inward,0,1)*alpha)
    pin = radius*.085
    c.ellipse((center[0],center[1]),pin,pin,WHITE,.87*alpha)


def streams(c: Effect, center, radius, phase, tier, *, void=False, alpha=1.):
    """Each tier adds a new transport structure outside the core.

    Normal streams are confined to three regular tracks. Void streams bend
    inward, with irregular dark lobes and white rims. All streams are periodic.
    """
    if tier < 2:
        return
    count = ({2:2,3:3,4:3,5:4} if void else {2:1,3:2,4:3,5:3})[tier]
    for j in range(count):
        start=phase*( -1 if void else 1)+math.tau*j/count
        span=(1.3+.17*tier) if void else (1.14+.12*tier)
        pts=[]; widths=[]
        for k in range(34):
            t=k/33
            a=start+span*t*(1 if void else -1)
            if void:
                # Flow converges and curls into the aperture.
                reach=radius*(1.55+.055*tier-.61*t+.10*math.sin(6*a+phase))
                w=radius*(.12+.012*tier)*math.sin(math.pi*t)**.75
            else:
                # The normal streams curl from an outer reservoir into the
                # core, with tilted orbital planes. This keeps a moving
                # plasma silhouette rather than a rigid ring around a dot.
                reach=radius*(1.16+.085*tier+.27*math.sin(math.pi*t)-.27*t+.10*math.sin(2*a+phase+j))
                w=radius*(.095+.019*tier)*math.sin(math.pi*t)**.7
            pts.append(polar(center,a,reach, (.83+.12*math.cos(phase+j)) if not void else 1.))
            widths.append(w+.02)
        if void:
            c.ribbon(pts,[w*1.24 for w in widths],WHITE,.90*alpha)
            c.ribbon(pts,[w*.77 for w in widths],BLACK,.98*alpha)
        else:
            c.ribbon(pts,[w*1.14 for w in widths],BLUE,.65*alpha)
            c.ribbon(pts,[w*.84 for w in widths],AQUA,.97*alpha,core=ICE,core_ratio=.42)
    if tier>=4:
        # Short ejecta / ingested fragments follow actual phase trajectories.
        for j in range(5 if tier==4 else 8):
            t=(phase/math.tau+j*.61803398875)%1
            a=j*2.39996+phase*(1 if void else -1)
            reach=radius*(1.95-.91*t if void else 1.15+.80*t)
            reach=min(reach,39.)
            p=polar(center,a,reach)
            tail=polar(center,a-.16 if void else a+.11,reach+radius*(.14 if void else -.18))
            opacity=math.sin(math.pi*t)**.65*alpha
            c.ribbon([tail,p],[.035,max(.38,radius*.066)*(1-.44*t)],WHITE if void else AQUA,opacity,
                     core=None if void else WHITE,core_ratio=.40)
    if tier==5:
        # A single pair of counter-rotating compression fronts. Use curved
        # ribbons with a strong taper, not a complete cage or reticle.
        for j in range(2):
            start=-phase+math.pi*j
            c.arc(center,min(radius*1.93,36.),start,1.18,max(.8,radius*.075),
                  BLACK if void else AQUA,.84*alpha,aspect=.88 if not void else 1.,
                  core=WHITE,ripple=1.0 if void else .35)


def charge(c: Effect, center, radius, tier, phase, *, void=False, alpha=1., trail=True):
    phase %= math.tau
    r=radius*(1+.055*math.sin(phase))
    if trail:
        wake(c,center,r,phase,void=void,intensity=alpha)
    # Streams behind the luminous body are occluded by the opaque surface.
    streams(c,center,r,phase,tier,void=void,alpha=alpha)
    if void:
        aperture(c,center,r,phase,alpha=alpha)
    else:
        plasma(c,center,r,phase,alpha=alpha)


def impact(c: Effect, center, t, heavy, *, void=False):
    """Initial flash -> pressure front and directed ejecta -> dissipation."""
    if t>=1:
        return
    q=1-(1-t)**2.2
    a=fade(t,.16,.96)
    reach=(34. if heavy else 19.)
    if void:
        # A dark cavity opens and collapses. White cracks stretch into it.
        r=(5+reach*.55*q)*(1-.88*smooth(.42,1.,t))
        aperture(c,center,r,t*math.tau*.75,alpha=a)
        n=8 if heavy else 4
        for j in range(n):
            ang=j*math.tau/n+.15*math.sin(j*9)
            r0=r*.65; r1=(7+reach*q)*(1-.15*t)
            pts=[polar(center,ang+.18*math.sin(7*k/14+j),r0+(r1-r0)*k/14) for k in range(15)]
            widths=[(1.1 if heavy else .7)*math.sin(math.pi*k/14)**.8+.02 for k in range(15)]
            c.ribbon(pts,widths,WHITE,a*.82)
        if heavy:
            c.pressure_wave(center,6+32*q,1.5, GREY, .56*a, phase=0.)
            # A brief white rupture front identifies a fully charged hit.
            c.glint(center,23*(1-t)**2,WHITE,fade(t,.02,.35),angle=.38,aspect=.63)
    else:
        r=(5+reach*.40*q)*(1-.70*smooth(.28,1.,t))
        plasma(c,center,r,t*math.tau,alpha=fade(t,.10,.69))
        c.pressure_wave(center,4+reach*q,2.2 if heavy else 1.3,AQUA,a*.88,phase=t*2)
        sparks(c,center,t,seed=42 if heavy else 17,count=16 if heavy else 7,
               speed=47 if heavy else 28,gravity=0,colors=(BLUE,AQUA,ICE),alpha=a,length=10,size=1.4 if heavy else .9)
        if heavy:
            c.glint(center,21*(1-t)**2,ICE,fade(t,.05,.42),angle=.32,aspect=.55)
