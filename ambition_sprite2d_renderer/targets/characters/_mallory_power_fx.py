"""Authored, layered energy motion for Mallory's two chaos forms.

The geometry uses body-height units. The phase bank is a sprite authoring
product, not a simulation clock. A runtime effect can use the same curves
without putting its state in character animation or collision geometry.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

import numpy as np

from ...chargen.drawkit import Part
from ...chargen.motion import Clip
from ...chargen.svgout import El


@dataclass(frozen=True)
class FieldLook:
    key: str
    feature: str
    shadow: str
    halo: str
    flame: str
    bright: str
    core: str
    radius: float
    turbulence: float
    base_strength: float
    gold: bool = False


MALICE = FieldLook('malice', 'malice:chaos_aura', '#211121', '#94102f',
                   '#f12e4b', '#ff8694', '#fff2dc', .31, 1., .85)
HEART = FieldLook('heart', 'heart_of_gold:aura', '#491e35', '#c43c37',
                  '#ff9a30', '#ffdf75', '#fffbe0', .345, .46, .89, True)
PHASES = 8
TAU = math.tau


def pulse(t: float) -> float:
    """One fast attack and a longer decay, with a small second beat."""
    p = t % 1.
    # The pulse reaches its peak at the start of the outgoing wave.
    return max(.0, math.exp(-((p-.125)/.09)**2), .32*math.exp(-((p-.32)/.085)**2))


def _line(ctx, dst, pts, color, width, alpha):
    if len(pts) > 2 and alpha > .001:
        dst.append(El(ctx.cv.smooth_d(pts, closed=False), stroke=color,
                      width=ctx.cv.w(width), opacity=alpha))


def _filament(ctx, dst, pts, look, width=1., alpha=1.):
    """Diffuse envelope, saturated edge and narrow hot core."""
    for col, w, a in ((look.halo, 4.8, .12), (look.flame, 2.35, .30),
                      (look.bright, .93, .85), (look.core, .30, .88)):
        _line(ctx, dst, pts, col, w*width, a*alpha)


def _taper(ctx, dst, pts, widths, color, alpha):
    """A tapered ribbon. Each width is a half-width in cm."""
    q = np.asarray(pts, float)
    tang = np.gradient(q, axis=0)
    n = np.stack((-tang[:,1], tang[:,0]), axis=1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
    edge = n * np.asarray(widths)[:,None]
    poly = np.concatenate((q+edge, (q-edge)[::-1]), axis=0)
    dst.append(El(ctx.cv.smooth_d([tuple(p) for p in poly], closed=True),
                  fill=color, opacity=alpha))


def _wisps(ctx, look, phase, rear):
    """Rising waves outside the silhouette, with asymmetric tapered tips."""
    H = ctx.fig.H
    for side in (-1, 1):
        for j in range(4):
            # Offset emission per side. The y motion repeats by fading the
            # ends of each wisp before it wraps back to its origin.
            age = (phase + .237*j + (.123 if side < 0 else 0.)) % 1.
            fade = math.sin(math.pi*age)**.65
            root = -.045*H - .69*H*age
            length = H*(.19+.08*math.sin(2.17*j+1)**2)
            us = np.linspace(0., 1., 30)
            pts = []
            for u in us:
                wave = math.sin(TAU*(u*(1.10+.25*j)-phase*(1.+.17*j)) + side*1.5+j*1.9)
                bend = math.sin(TAU*(u*.62-phase*.8)+j*2.4)
                x = side*H*(.135+(look.radius-.165)*j/3+.032*age+.018*u)
                x += H*(.022*bend+.026*look.turbulence*wave)*math.sin(math.pi*u)
                pts.append((x, root-length*u))
            # The wide dark/colored body makes this an energy wave, not just
            # a collection of thin neon outlines. Its bright center moves.
            w = H*(.032+.012*(j%2))*np.sin(math.pi*us)**.9
            _taper(ctx, rear, pts, w*1.9, look.halo, .21*fade)
            _taper(ctx, rear, pts, w, look.flame, (.42 if not look.gold else .34)*fade)
            _taper(ctx, rear, pts, w*.66, look.shadow, (.41 if not look.gold else .12)*fade)
            _taper(ctx, rear, pts, w*.34, look.flame, .80*fade)
            _taper(ctx, rear, pts, w*.14, look.bright, .90*fade)
            _line(ctx, rear, pts, look.core, .48, .86*fade)


def _arc_length(pts):
    q = np.asarray(pts, float)
    d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(q, axis=0),axis=1))]
    return q, d / d[-1]


def _packets(ctx, look, phase, trajectory, rear):
    """Bright packets travel along the actual Lorenz trace by arc length."""
    f=ctx.fig; H=f.H; T=f.T
    x, _, z = np.asarray(trajectory).T
    trace = np.column_stack((x/19*H*(.285 if look.gold else .28),
        (f.y_sh+.11*T+(23-z)/25*H*.27) if look.gold else
        (f.y_sh+.27*T+(24-z)/23*H*.22)))
    q, d = _arc_length(trace)
    for j in range(5 if look.gold else 4):
        head=(phase + j/(5 if look.gold else 4) + .04*math.sin(j*3.1)) % 1.
        # The finite trajectory does not close: fade each packet at its ends
        # instead of drawing an artificial connecting chord.
        start=max(0.,head-.065); end=min(1.,head+.006)
        if end-start<.003:continue
        u=np.linspace(start,end,35)
        xy=np.column_stack([np.interp(u,d,q[:,k]) for k in (0,1)])
        strength=min(1.,head/.055,(1-head)/.025)
        if strength<=0:continue
        widths=(.15+1.05*np.linspace(0.,1.,len(u))**1.8)*(1.12 if look.gold else 1.)
        _taper(ctx,rear,xy,widths*2.2,look.flame,.23*strength)
        _taper(ctx,rear,xy,widths,look.bright,.82*strength)
        _line(ctx,rear,[tuple(p) for p in xy[-18:]],look.core,.65,.95*strength)


def _wave(ctx, look, phase, rear, front):
    """A moving, depth-split belt of energy. No foreground line over the face."""
    f=ctx.fig;H=f.H
    if look.gold:
        age=(phase-.125)%1.
        radius=H*(.105+(look.radius-.105)*age)
        strength=math.sin(math.pi*age)**.7
        cy=f.y_chest-.025*H+.15*H*age
        tilt=.22
    else:
        age=(phase+.23)%1.
        radius=H*(.17+(look.radius-.17)*age)
        strength=math.sin(math.pi*age)**.75
        cy=-H*(.12+.49*age)
        tilt=.23*math.cos(TAU*phase)
    # The phase splits at 0/pi. Keep the front and back arcs separate.
    for a,b,dst in ((0.,math.pi,front),(math.pi,TAU,rear)):
        pts=[]
        for t in np.linspace(a,b,61):
            jitter=(.018 if look.gold else .062)*math.sin(5*t-TAU*phase)
            x=radius*(1+jitter)*math.cos(t)
            y=cy+radius*(.19*math.sin(t)+tilt*math.cos(t))
            pts.append((x,y))
        _filament(ctx,dst,pts,look,width=1.6 if look.gold else 1.35,alpha=.98*strength)


def _sparks(ctx,look,phase,rear,front):
    H=ctx.fig.H
    for j in range(22 if look.gold else 17):
        age=(phase+(j*.61803398875)%1.)%1.
        fade=math.sin(math.pi*age)**1.3
        side=-1 if j%2 else 1
        x=side*H*(.15+.13*(.5+.5*math.sin(j*2.63)))
        x+=H*.018*math.sin(TAU*age+j)
        y=-H*(.055+.80*age)
        r=.28+.65*(j%4==0)
        dst=front if j%5==0 and y>-H*.63 else rear
        if look.gold:
            p=ctx.new()
            p.flat([[(x,y-r*2.5),(x+r,y),(x,y+r*2.5),(x-r,y)]],look.bright,opacity=fade*.96)
            p.flat([[(x-r*2,y),(x,y-r*.50),(x+r*2,y),(x,y+r*.50)]],look.core,opacity=fade*.85)
            dst.extend(p.els)
        else:
            # Red-rimmed dark motes and jagged upward sparks, not Void dust.
            p=ctx.new()
            if j%4==0:
                p.flat([[(x-r*1.7,y),(x,y-r*2.4),(x+r*1.7,y),(x,y+r*2.4)]],look.flame,opacity=fade*.9)
                p.flat([[(x-r,y),(x,y-r*1.3),(x+r,y),(x,y+r*1.3)]],look.shadow,opacity=fade)
            else:
                _line(ctx,p.els,[(x-.3,y+2*r),(x+r*.65,y),(x+r*.1,y-3*r)],look.bright,.58,fade*.88)
            dst.extend(p.els)



def _release_art(ctx, look):
    """Art for the destination form's transform row. No screen-wide flash."""
    H=ctx.fig.H;cy=ctx.fig.y_chest
    p=ctx.new()
    # Local radiance and rays. The star stays attached to the chest.
    for j in range(5,0,-1):
        r=H*(.055+.024*j)
        pts=[(r*math.cos(t),cy+r*1.45*math.sin(t)) for t in np.linspace(0,TAU,65,endpoint=False)]
        p.flat([pts],look.halo if j>2 else look.flame,smooth=True,opacity=.09 if j>2 else .19)
    for j in range(12):
        a=TAU*j/12+.09
        radius=H*(.27 if j%3==0 else .18)
        pts=[(math.cos(a)*radius,cy+math.sin(a)*radius),
             (math.cos(a+.10)*H*.038,cy+math.sin(a+.10)*H*.038),
             (math.cos(a-.10)*H*.038,cy+math.sin(a-.10)*H*.038)]
        p.flat([pts],look.bright,opacity=.83)
    pts=[(H*.069*math.cos(t),cy+H*.095*math.sin(t)) for t in np.linspace(0,TAU,45,endpoint=False)]
    p.flat([pts],look.core,smooth=True,opacity=.88)
    yield Part(f'{look.key}_reveal_light','torso',91.,p.els,'Local transformation light',
               f'{look.key}_reveal_light_vis',0,feature=look.feature,depth_layer='fixed')
    for i in range(5):
        r=H*(.10+.052*i);dst=[]
        pts=[(r*math.cos(t),cy+.07*H*i/4+r*.38*math.sin(t)) for t in np.linspace(0,TAU,89)]
        _filament(ctx,dst,pts,look,width=2.0-.20*i,alpha=1.)
        yield Part(f'{look.key}_release_ring_{i}','torso',90.,dst,'Local release wave',
                   f'{look.key}_release_ring_{i}_vis',0,feature=look.feature,depth_layer='fixed')


def transform_clip(look, lib, kit):
    """A destination-form reveal. The existing WearRequested owns admission."""
    r,l='right','left'
    def pose(g):
        return kit.pose(rh=kit.hand(r,.32+.10*g,.36-.16*g,.15+.40*g,pole=(.65,.24,-.75)),
                        lh=kit.hand(l,.32+.10*g,.36-.16*g,.15+.40*g,pole=(.65,.24,-.75)),
                        head=(8.-18*g,0),lean=4.-8*g,face='happy' if g>.5 else 'determined',
                        open_right=g,open_left=g,relaxed_right=0.,relaxed_left=0.,
                        geometric_arm_depth=1.)
    rest=lib['idle'].keys[0][1]
    release=.52 if look.gold else .42
    return Clip('transform',24 if look.gold else 20,70,False,
                [(0.,pose(0)),(release-.11,pose(.10)),(release,pose(.78)),
                 (release+.10,pose(1.)),(.82,pose(1.)),(1.,rest)],view='front_3q',category='social')

def settle_clip(lib, kit):
    """The way back to her own form: the reveal's open pose let go, the arms
    coming down and the head lowering to her rest. Played on arrival in the
    base look, so a detransform is a beat as a transform is."""
    r,l='right','left'
    def pose(g):
        return kit.pose(rh=kit.hand(r,.32+.10*g,.36-.16*g,.15+.40*g,pole=(.65,.24,-.75)),
                        lh=kit.hand(l,.32+.10*g,.36-.16*g,.15+.40*g,pole=(.65,.24,-.75)),
                        head=(8.-18*g,0),lean=4.-8*g,face='determined' if g>.4 else 'sad',
                        open_right=g,open_left=g,relaxed_right=1.-g,relaxed_left=1.-g,
                        geometric_arm_depth=1.)
    rest=lib['idle'].keys[0][1]
    return Clip('transform',16,70,False,
                [(0.,pose(1.)),(.22,pose(.85)),(.55,pose(.25)),(.78,pose(.05)),(1.,rest)],
                view='front_3q',category='social')


def add_energy(ctx, base_parts, look, trajectory):
    """Keep the authored attractor/crown; add animated rear and front art."""
    out=[]
    for part in base_parts:
        out.append(replace(part, els=[replace(e, opacity=e.opacity*look.base_strength)
                          if isinstance(e,El) else e for e in part.els]))
    for i in range(PHASES):
        rear=[];front=[];phase=i/PHASES
        _wisps(ctx,look,phase,rear)
        _packets(ctx,look,phase,trajectory,rear)
        _wave(ctx,look,phase,rear,front)
        _sparks(ctx,look,phase,rear,front)
        channel=f'{look.key}_energy_phase_{i}'
        for layer,art,z in (('rear',rear,.65),('front',front,89.)):
            out.append(Part(f'{channel}_{layer}','torso',z,art,
                            f'{look.key} energy {layer} phase {i}',channel,
                            int(i==0),feature=look.feature,depth_layer='fixed'))
    out.extend(_release_art(ctx,look))
    from . import _mallory_field_response as response
    out.extend(response.parts(ctx,look,trajectory))
    return out


def animate(compiled, doc, look, invocation):
    """Sample one periodic phase bank on each clip's available frame clock.

    The authoring product has no separate elapsed-time channel. Use integral
    cycles on looping clips to avoid a seam, and do not claim independent
    runtime timing. Every clip has a field; invocation ramps its intensity.
    """
    opacity_channels={p.get('opacity_channel') for p in doc.get('parts',[])}
    release=.52 if look.gold else .42
    for name,clip in compiled.items():
        ch=clip['channels']
        seconds=clip['frames']*clip['duration_ms']/1000.
        cycles=max(1,round(seconds/(1.25 if look.gold else .82)))
        # Never use more cycles than the row can show. A single-frame row
        # still has a readable field through the part defaults.
        cycles=min(cycles,max(1,clip['frames']//4))
        n=PHASES*cycles*2
        samples=[]
        for k in range(n+1):
            t=k/n; u=(t*cycles)%1.
            strength=(.48+.52*min(1.,t/.65)) if name==invocation else 1.
            if name=='transform':
                strength=.24+.76*min(1.,max(0.,(t-release+.18)/.28))
            a=u*PHASES; j=int(a)%PHASES; w=a-math.floor(a)
            weights=[0.]*PHASES;weights[j]=strength*(1-w);weights[(j+1)%PHASES]=strength*w
            samples.append((t,u,strength,weights))
        for i in range(PHASES):
            key=f'{look.key}_energy_phase_{i}'
            if key in opacity_channels:
                ch[key]={'keys':[[t,weights[i],'linear'] for t,_,_,weights in samples]}
        # The existing static field and the actual heart are correlated with
        # the outgoing wave. Malice deliberately has a less regular pulse.
        for suffix,low in (('rear_glow',.77),('front_glow',.73),('core_brightness',.58)):
            key=f'{look.key}_{suffix}'
            if key not in opacity_channels:continue
            def amplitude(t,u):
                level=pulse(u) if look.gold else .52+.28*math.sin(TAU*u)+.18*math.sin(3*TAU*u+1.2)
                if name=='transform':
                    level=max(level,math.exp(-((t-release)/.075)**2))
                return level
            ch[key]={'keys':[[t,strength*(low+(1-low)*amplitude(t,u)),'linear']
                             for t,u,strength,_ in samples]}
        if name=='transform':
            ch[f'{look.key}_reveal_light_vis']={'keys':[[0,0,'linear'],[release-.15,.04,'linear'],[release,1.,'linear'],[release+.08,.45,'linear'],[release+.23,0.,'linear'],[1,0.,'linear']]}
            for i in range(5):
                peak=release+.035+.065*i
                ch[f'{look.key}_release_ring_{i}_vis']={'keys':[[0,0,'linear'],[peak-.06,0.,'linear'],[peak,1.-.13*i,'linear'],[peak+.065,0.,'linear'],[1,0.,'linear']]}
    return compiled
