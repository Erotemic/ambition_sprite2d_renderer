"""Attack-directed deformation of Mallory's persistent chaos field.

A small bank of body-relative shapes replaces the ordinary aura briefly,
not an additional permanently luminous ornament. Each shape has separate
rear/foreground parts. The animation clock is the authored move clock;
world-space advection and continuous runtime simulation remain separate.
"""
from __future__ import annotations

import math
import numpy as np

from ...chargen.drawkit import Part
from . import _mallory_power_fx as fx

# Directions correspond to the existing attacks and volumes, not damage
# generated from the field. 'low' is forward/down; 'fall' is vertical down.
DIRECTION = {
    'jab':'forward', 'attack_side':'forward', 'attack_up':'rise',
    'attack_down':'low', 'dash_attack':'forward',
    'smash_forward':'forward', 'smash_up':'rise', 'smash_down':'split',
    'air_neutral':'split', 'air_forward':'forward', 'air_back':'back',
    'air_up':'rise', 'air_down':'fall',
    'special_neutral':'forward', 'special_side':'forward',
    'special_up':'rise', 'special_down':'split', 'pummel':'low',
    'throw_forward':'forward', 'throw_back':'back', 'throw_up':'rise',
    'throw_down':'low',
}
STAGES=('gather','release','wake')
AXES={'forward':(1.,-.08), 'back':(-1.,-.08), 'rise':(.10,-1.),
      'low':(.84,.54), 'fall':(.05,1.)}


def _art(ctx,look,trajectory,direction,stage):
    f=ctx.fig; H=f.H
    center=np.array([0.,f.y_belt-.18*f.T])
    rear=[]; front=[]
    strength={'gather':.74,'release':1.,'wake':.60}[stage]
    # Draw the actual Lorenz trace, but shear and contract it along the
    # attack axis. The ordinary full-size trace is faded during this beat.
    x,_,z=np.asarray(trajectory).T
    base=np.column_stack((x/19*H*.26,(24-z)/23*H*.20))
    base[:,1]+=f.y_sh+.23*f.T-center[1]
    if direction=='split':
        stretch={'gather':(.56,.72),'release':(1.17,.48),'wake':(1.04,.76)}[stage]
        q=base*np.asarray(stretch)
        q[:,1]+=H*({'gather':.035,'release':.15,'wake':.08}[stage])
    else:
        u=np.asarray(AXES[direction],float);u/=np.linalg.norm(u)
        v=np.array([-u[1],u[0]])
        longitudinal,transverse=base@u,base@v
        along,across,shift={'gather':(.70,.58,.065),'release':(1.16,.65,.125),'wake':(.94,.81,.055)}[stage]
        q=(longitudinal*along+H*shift)[:,None]*u+(transverse*across)[:,None]*v
    q+=center
    fx._filament(ctx,rear,[tuple(p) for p in q],look,width=1.12 if stage=='release' else .86,alpha=strength*.74)
    # Six streamlines from different parts of the envelope converge on a
    # body-local release region. They are not hitboxes or a second projectile.
    # Keep most of their volume behind the figure; only low arcs cross in front.
    axes=(AXES['forward'],AXES['back']) if direction=='split' else (AXES[direction],)
    for axis in axes:
        u=np.asarray(axis,float);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
        # Direction endpoints are a stylized field region. The distal charge
        # and contact core remain attached to the real IK limb in limb_fx.
        aim={'gather':.29,'release':.43,'wake':.39}[stage]
        if direction=='split':aim*=.90
        origin=center.copy()
        if direction in ('forward','back'):origin[1]-=.095*H
        if direction=='low':origin[1]+=.035*H
        t=np.linspace(0,1,49)
        for j in range(6):
            side=(-1,1)[j%2];rank=j//2
            # The front/rear sweep follows the body boundary then narrows.
            r=.14+.046*rank
            along=-.21+.035*rank+(aim+.21-.035*rank)*t
            if stage=='gather':
                across=side*(r*(1-t)**.72+.065*np.sin(np.pi*t))
            elif stage=='release':
                across=side*(r*(1-t)**.66+.12*np.sin(np.pi*t)**.83)
            else:
                across=side*(r*(1-t)+.075*np.sin(np.pi*t))
            wave=(.008 if look.gold else .021)*np.sin((3.0+rank*.5)*math.pi*t+j*1.8)*np.sin(np.pi*t)
            across+=wave
            xy=origin+H*(along[:,None]*u+across[:,None]*v)
            # A pressure ribbon has a hot taper rather than a constant line.
            widths=H*(.006 if stage=='gather' else .012 if stage=='release' else .0045)*(np.sin(np.pi*t)**.67)*(1-.16*rank)
            if not look.gold:widths*=1+.22*np.sin(7*np.pi*t+j)
            dst=front if j==1 and direction in ('forward','back','low','split') else rear
            opacity=strength*(.95-.12*rank)*(.85 if direction=='split' else 1.)
            fx._taper(ctx,dst,xy,widths*2.6,look.halo,.25*opacity)
            fx._taper(ctx,dst,xy,widths,look.flame,.88*opacity)
            if not look.gold:fx._taper(ctx,dst,xy,widths*.63,look.shadow,.57*opacity)
            fx._taper(ctx,dst,xy,widths*.38,look.bright,.96*opacity)
            fx._taper(ctx,dst,xy,widths*.11,look.core,.96*opacity)
        if stage=='release':
            # Short asymmetric shards follow the expanding pressure front.
            for j in range(8):
                r=(j-3.5)*.027
                a=.23+.12*(.5+.5*math.sin(j*2.7))
                p0=origin+H*(a*u+r*v)
                p1=p0+H*((.04+.021*(j%3))*u+(.012*math.sin(j*3))*v)
                mid=(p0+p1)*.5
                fx._taper(ctx,rear,[p0,mid,p1],[0.,H*.0035,0.],look.bright,.77)
    return rear,front


def parts(ctx,look,trajectory):
    out=[]
    for direction in (*AXES,'split'):
        for stage in STAGES:
            rear,front=_art(ctx,look,trajectory,direction,stage)
            channel=f'{look.key}_field_{direction}_{stage}_vis'
            for label,art,z in (('rear',rear,.64),('front',front,87.7)):
                if not art:continue
                out.append(Part(channel+'_'+label,'torso',z,art,
                    f'{direction} {stage} field {label}',channel,0,
                    feature=look.feature,depth_layer='fixed'))
    return out


def _sample(keys,t):
    return float(np.interp(t,[k[0] for k in keys],[k[1] for k in keys]))


def _key(points,n):
    d={max(0.,min(1.,a/n)):max(0.,min(1.,b)) for a,b in points}
    return [[t,v,'linear'] for t,v in sorted(d.items())]


def animate(compiled,doc,look,clocks):
    available={p.get('opacity_channel') for p in doc.get('parts',[])}
    for name,clip in compiled.items():
        direction=DIRECTION.get(name)
        hold=name.startswith('smash_charge')
        if hold:
            suffix=name.removeprefix('smash_charge_') if name!='smash_charge' else 'forward'
            direction=DIRECTION.get('smash_'+suffix)
        if direction is None:continue
        heavy=hold or name.startswith(('smash_','special_'))
        power=1. if heavy else .66
        if hold:
            stages={'gather':_key([(0,.74),(2,.96),(4,.78),(6,1),(8,.74)],8)}
        else:
            a,b,n=clocks[name]
            wind=max(0,a-(11 if heavy else 4))
            stages={
                'gather':_key([(0,0),(wind,.14*power),(max(wind,a-3),.90*power),(a-1,.84*power),(a,0),(n,0)],n),
                'release':_key([(0,0),(a-1,0),(a,power),(min(b,a+2),.93*power),(b,.55*power),(b+5,0),(n,0)],n),
                'wake':_key([(0,0),(a,0),(a+2,.35*power),(b,.64*power),(b+5,.42*power),(b+11,0),(n,0)],n),
            }
        ch=clip['channels']
        for stage,keys in stages.items():
            key=f'{look.key}_field_{direction}_{stage}_vis'
            if key in available:ch[key]={'keys':keys}
        # Redistribute brightness instead of adding yet another full aura.
        # Use a common envelope for existing phase bank and static field.
        times={t for keys in stages.values() for t,_,_ in keys}
        for key in [f'{look.key}_rear_glow',f'{look.key}_front_glow',
                    *(f'{look.key}_energy_phase_{i}' for i in range(fx.PHASES))]:
            if key not in available or key not in ch:continue
            old=ch[key].get('keys')
            if not old:continue
            out=[]
            for t in sorted(times|{k[0] for k in old}):
                gather=_sample(stages['gather'],t)
                release=_sample(stages['release'],t) if 'release' in stages else 0.
                wake=_sample(stages['wake'],t) if 'wake' in stages else 0.
                suppress=min(.88,.70*gather+.84*release+.34*wake)
                # Crown/attractor are still faintly readable through a heavy
                # strike, but front wraps clear the actual striking limb.
                out.append([t,_sample(old,t)*(1-suppress),'linear'])
            ch[key]={'keys':out}
    return compiled
