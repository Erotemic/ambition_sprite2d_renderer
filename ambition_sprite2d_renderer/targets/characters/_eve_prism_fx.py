"""Eve's local combat accents. All art follows the ordinary character rig.

These are motion and activation cues, not evidence of an accepted hit. Use
accepted-contact feedback for detached impact sparks. No collision, camouflage
state or ability admission depends on the opacity of these parts.
"""
from __future__ import annotations

import math
import numpy as np

from ...chargen.draw import grip_point
from ...chargen.drawkit import Part, SIDES
from ...chargen.svgout import El

IVORY = '#fff7dd'
GOLD = '#f8cf83'
ROSE = '#efb3db'
VIOLET = '#aa91f3'
BLUE = '#9ad9fb'
MINT = '#b9f2df'
SPECTRUM = (VIOLET, BLUE, MINT, GOLD, ROSE)


def axis(a, b):
    d = np.asarray(b, float) - np.asarray(a, float)
    length = np.linalg.norm(d)
    return d / length if length > .1 else np.array([1., 0.])


class Prism:
    """Draw an authored optical accent in the local frame of a rig part."""
    def __init__(self, ctx, center, direction, radius):
        self.ctx = ctx
        self.c = np.asarray(center, float)
        self.u = np.asarray(direction, float)
        self.v = np.array([-self.u[1], self.u[0]])
        self.r = radius
        self.els = []

    def p(self, x, y):
        return tuple(self.c + self.r * (x*self.u + y*self.v))

    def fill(self, coords, color, opacity=1., smooth=False):
        pts = [self.p(*p) for p in coords]
        d = self.ctx.cv.smooth_d(pts) if smooth else self.ctx.cv.poly_d(pts)
        self.els.append(El(d, fill=color, opacity=opacity))

    def stroke(self, coords, color, width, opacity=1., smooth=False):
        pts = [self.p(*p) for p in coords]
        d = (self.ctx.cv.smooth_d if smooth else self.ctx.cv.poly_d)(pts, closed=False)
        self.els.append(El(d, stroke=color, width=self.ctx.cv.w(self.r*width), opacity=opacity))

    def diamond(self, center, length, width, angle, color, opacity=1.):
        u = np.array([math.cos(angle), math.sin(angle)])
        v = np.array([-u[1], u[0]])
        c = np.asarray(center)
        self.fill([c-length*u,c+width*v,c+length*u,c-width*v],color,opacity)

    def ribbon(self, coords, width, opacity=1.):
        """A narrow spectral band with a tapered, pale center."""
        q=np.asarray(coords,float)
        d=np.gradient(q,axis=0)
        n=np.stack((-d[:,1],d[:,0]),axis=1)
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-6)
        w=np.asarray(width)[:,None]*n
        def strip(lo,hi,col,op):
            self.fill(np.r_[q+hi*w,(q+lo*w)[::-1]],col,op*opacity,True)
        strip(-1.8,1.8,VIOLET,.24)
        strip(-1.,-.40,ROSE,.80)
        strip(-.40,.20,IVORY,.98)
        strip(.20,1.,BLUE,.86)
        self.stroke(q,IVORY,.032,.96*opacity,True)

    def facet_fan(self, reach=1., phase=0.):
        """Broken curved fan made of translucent triangular panels."""
        angles=np.linspace(-1.04,1.04,9)
        def p(a,r):return (.20+r*math.cos(a),1.22*r*math.sin(a))
        radii=(.57*reach,1.22*reach,1.52*reach)
        for j,(a,b) in enumerate(zip(angles,angles[1:])):
            r0,r1,r2=radii
            A,B,C,D=p(a,r0),p(a,r1),p(b,r1),p(b,r0)
            E=p((a+b)/2,r2*(.94+.06*math.sin(j*2.4+phase)))
            col=SPECTRUM[j%len(SPECTRUM)]
            self.fill([A,B,C],col,.47)
            self.fill([A,C,D],BLUE,.24)
            self.fill([B,E,C],SPECTRUM[(j+1)%5],.35)
            self.stroke([A,B,C,D],col,.038,.82)
            if j%2==0:self.stroke([B,E,C],IVORY,.030,.93)
        for j,r in enumerate(radii[1:]):
            ts=np.linspace(-1.08,1.08,29)
            self.ribbon([p(a,r) for a in ts],(.038+.037*np.sin(np.linspace(0,math.pi,29)))*(1.15 if j==0 else .65),.95 if j==0 else .62)


def _local(ctx,c,d,r,kind):
    a=Prism(ctx,c,d,r)
    if kind=='flash':
        # Motion apex: short pointed streaks, with no target/contact cue.
        for j,ang in enumerate((-.76,-.34,.05,.46,.86)):
            u=np.array([math.cos(ang),math.sin(ang)])
            start=.24*u;end=(1.08+.17*math.sin(j*2.7))*u
            a.fill([start, .62*u+np.array([-u[1],u[0]])*.10,end,.62*u-np.array([-u[1],u[0]])*.10],SPECTRUM[j],.90)
            a.stroke([start,end],IVORY,.043,.9)
        a.diamond((.26,0.),.26,.11,0.,GOLD,.85)
    elif kind=='fan':
        a.facet_fan()
    elif kind=='wake':
        # Swept curved ribbon. A short tail remains local to the limb.
        t=np.linspace(0,1,30)
        a.ribbon(list(zip(-1.5+2.08*t,.52*np.sin(math.pi*t)-.22)),.10*np.sin(math.pi*t)**.75,.94)
        a.ribbon(list(zip(-1.25+1.87*t,-.50*np.sin(math.pi*t)+.22)),.06*np.sin(math.pi*t)**.85,.74)
        for j in range(3):a.diamond((-.50-.28*j,(-1)**j*.32),.13,.035,.15,SPECTRUM[j],.62)
    elif kind=='charge':
        for j in range(4):
            t=math.tau*j/4+.25
            x=.47+.43*math.cos(t);y=.46*math.sin(t)
            a.diamond((x,y),.15,.066,t,SPECTRUM[j],.92)
            a.diamond((x,y),.08,.028,t,IVORY,.95)
        a.stroke([(.10,-.44),(.64,-.55),(.96,-.18)],ROSE,.045,.72)
        a.stroke([(.12,.36),(.53,.57),(.94,.27)],BLUE,.04,.79)
    return a.els


def _travel(ctx, direction, phase):
    """Body-local movement ribbons. True world trails are a runtime effect."""
    H=ctx.fig.H
    # The attack and movement clips draw from the side. For a frontal
    # projection, reduce the lateral extent to preserve a clear silhouette.
    f=max(.20,abs(ctx.view.s))
    if direction=='side':
        center=ctx.p((0.,ctx.fig.y_belt,0.))
        p=Prism(ctx,center,np.array([1.,0.]),H*.17)
        for j in range(4):
            t=np.linspace(0,1,35)
            x=f*(-.30-2.12*t-.25*phase)
            y=(j-1.5)*.33+(.24+.04*j)*np.sin(1.35*math.pi*t+phase*.8)+.13*j*t
            p.ribbon(list(zip(x,y)),(.14+.035*(j%2))*np.sin(math.pi*t)**.70,.96-.10*j)
            # The faceted end reads as a short optical trace, not a duplicate body.
            k=10+j*3
            p.fill([(x[k],y[k]-.13),(x[k+5],y[k]+.18),(x[k+11],y[k]-.08)],SPECTRUM[j],.32)
            p.stroke([(x[k],y[k]-.13),(x[k+5],y[k]+.18),(x[k+11],y[k]-.08)],SPECTRUM[(j+1)%5],.028,.70)
        return p.els
    center=ctx.p((0.,ctx.fig.y_belt+.30*ctx.fig.T,0.))
    p=Prism(ctx,center,np.array([0.,-1.]),H*.18)
    for j in range(3):
        t=np.linspace(0,1,37)
        x=.72-2.48*t-.24*phase
        y=(j-1)*(.87+.57*t)+.40*np.sin(1.45*math.pi*t+.55*j+phase*.6)
        p.ribbon(list(zip(x,y)),(.19-.025*j)*np.sin(math.pi*t)**.68,.96-.10*j)
    for j in range(4):p.diamond((-1.05-.16*j,(-1)**j*(.48+.07*j)),.16,.04,0.,SPECTRUM[j],.65)
    return p.els


def _toggle(ctx,phase,front):
    """A short optical activation band, distinct from a permanent aura."""
    H=ctx.fig.H
    y=ctx.fig.y_sh + H*(.52-.27*phase)
    p=Prism(ctx,(0.,y),np.array([1.,0.]),H*.18)
    # Two arcs of a single depth-split wave. Fine facets stay near the band.
    # The runtime material remains the authority for conceal/reveal opacity.
    rx=1.05+.19*phase
    for j in (int(front),):
        t=np.linspace(-math.pi*.07,math.pi*1.07,49)
        sign=-1. if j==0 else 1.
        pts=list(zip(rx*np.cos(t),sign*.36*np.sin(t)))
        p.ribbon(pts,(.075+.033*np.sin(np.linspace(0,math.pi,len(t))))*(1.2 if j else 1.),.9 if j else .54)
    for j in range(5):
        a=(j+.5)*math.pi/5
        sign=1. if front else -1.
        x=rx*math.cos(a);yy=sign*.39*math.sin(a)
        p.diamond((x,yy),.14,.065,a,SPECTRUM[j%5],.86)
        da=.17
        p.fill([(rx*math.cos(a-da),sign*.36*math.sin(a-da)),
                (x,yy+sign*.20),(rx*math.cos(a+da),sign*.36*math.sin(a+da))],SPECTRUM[j%5],.30)
    return p.els


def parts(ctx,zmap):
    """Attach effects to the same depth groups as the limbs that emit them."""
    out=[];H=ctx.fig.H;j=ctx.fig.joints
    for depth,side,_ in SIDES:
        arm=f'{depth}_arm_hand';foot=f'{depth}_leg_foot';elbow=f'{depth}_arm_l'
        groups=(('h',arm,ctx.p(grip_point(ctx.fig,side)),axis(ctx.p(j[side+'_wrist']),ctx.p(j[side+'_handtip'])),H*.068),
                ('f',foot,ctx.p(j[side+'_toe']),axis(ctx.p(j[side+'_ankle']),ctx.p(j[side+'_toe'])),H*.067),
                ('e',elbow,ctx.p(j[side+'_elbow']),axis(ctx.p(j[side+'_shoulder']),ctx.p(j[side+'_elbow'])),H*.060))
        for k,bone,c,d,r in groups:
            for kind in ('flash','fan','wake','charge'):
                if k=='e' and kind not in ('flash','wake'):continue
                name=f'eve_prism_{side[0]}{k}_{kind}'
                out.append(Part(name,bone,zmap[bone]+2.1,_local(ctx,c,d,r*(1.72 if kind=='fan' else 1.),kind),
                                'Optical '+kind,name+'_vis',0))
    # These local ribbons stay with the actor. They must not look like a
    # stationary world trail, a new hitbox or a second copy of Eve.
    for direction in ('side','up'):
        for phase in (0,1):
            name=f'eve_prism_travel_{direction}_{phase}'
            out.append(Part(name,'torso',.75,_travel(ctx,direction,phase),
                            'Local movement ribbon',name+'_vis',0,depth_layer='fixed'))
    for phase in range(3):
        name=f'eve_prism_toggle_{phase}'
        for front,z in ((False,.80),(True,87.)):
            out.append(Part(name+('_front' if front else '_rear'),'torso',z,_toggle(ctx,phase,front),
                'Optical toggle band',name+'_vis',0,depth_layer='fixed'))
    return out


# Match the actual attacking body part, not a generic magic effect.
LIMBS={'jab':('rh',),'attack_side':('re',),'attack_up':('rh',),'attack_down':('rf',),
       'dash_attack':('rh',),'smash_forward':('rh','lh'),'smash_up':('rh',),'smash_down':('rh','lh'),
       'air_neutral':('rh','lh'),'air_forward':('rh',),'air_back':('lh',),'air_up':('rh','lh'),'air_down':('rf',),
       'special_neutral':('rh','lh'),'special_side':('rh',),'special_up':('rh',)}


def keys(points,n):
    values={max(0.,min(1.,t/n)):max(0.,min(1.,v)) for t,v in points}
    return [[t,v,'linear'] for t,v in sorted(values.items())]


def animate(compiled,doc,clocks):
    """Drive cues on the existing move clock. Never emit an impact on whiff."""
    available={p.get('opacity_channel') for p in doc['parts']}
    for name,clip in compiled.items():
        def put(suffix,points,n):
            key='eve_prism_'+suffix+'_vis'
            if key in available:clip['channels'][key]={'keys':keys(points,n)}
        if name.startswith('smash_charge'):
            direction=name.removeprefix('smash_charge_') if name!='smash_charge' else 'forward'
            for limb in LIMBS.get('smash_'+direction,()):
                put(limb+'_charge',[(0,.52),(2,.86),(4,.35),(6,.80),(8,.52)],8)
            continue
        if name=='special_down':
            a,_,n=clocks[name]
            for i in range(3):
                peak=a-2+i*3
                put('toggle_'+str(i),[(0,0),(peak-3,0),(peak,1.-.16*i),(peak+4,0),(n,0)],n)
            for limb in ('rh','lh'):
                put(limb+'_charge',[(0,0),(a-5,.3),(a-1,.7),(a+2,0),(n,0)],n)
            continue
        if name not in LIMBS:continue
        a,b,n=clocks[name];heavy=name.startswith('smash_') or name=='special_neutral'
        for limb in LIMBS[name]:
            # No contact point is known here. These short accents show the
            # release and the direction of the move even if it misses.
            put(limb+'_flash',[(0,0),(max(0,a-2),0),(a,1.),(min(b,a+2),.8),(b,.38),(b+3,0),(n,0)],n)
            put(limb+'_wake',[(0,0),(max(0,a-3),0),(a,.76),(b,1.),(b+5,.25),(b+8,0),(n,0)],n)
            if heavy:
                put(limb+'_charge',[(0,0),(max(0,a-7),.18),(a-3,.76),(a,0),(n,0)],n)
                # A broad fan on the leading palm only for the double push.
                if not (name in ('special_neutral','smash_forward') and limb=='lh'):
                    put(limb+'_fan',[(0,0),(a-2,0),(a,1.),(b,.66),(b+5,0),(n,0)],n)
        if name in ('dash_attack','special_side','special_up'):
            direction='up' if name=='special_up' else 'side'
            put('travel_'+direction+'_0',[(0,0),(a-2,0),(a,1.),(b,.55),(b+4,0),(n,0)],n)
            put('travel_'+direction+'_1',[(0,0),(a,0),(a+3,.85),(b+2,.80),(b+9,0),(n,0)],n)
    return compiled
