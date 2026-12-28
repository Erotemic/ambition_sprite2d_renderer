"""Gather and release pressure at Fia's posed hand or foot.

The independent strike sheet depicts the outgoing pressure front. This layer
connects it to the striking grip/boot and follows the *actual* joint motion.
No gameplay hit confirmation or collision geometry is inferred from the art.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import math
from PIL import Image
from ...authoring import rigdoc
from ...authoring.fx_motion import Effect
from ...authoring.rig import smoothstep
from ...chargen.combat_turn import view_at, facing_at
from ..props._void_combat_art import WHITE, BLACK, blade, facet
from ..props.fia_strike_fx import RED, HOT_RED, pressure_ring


@dataclass(frozen=True)
class Contact:
    count: int
    start: int
    last: int
    peaks: tuple[int, ...]
    joints: tuple[str, ...]
    directions: tuple[tuple[float, float], ...]
    strength: float = 1.
    kind: str = "punch"
    charge: float = 1.

# Pose-key landmarks, independent of the hitbox-derived strike artwork.
# `directions` are fallbacks only if the sampled limb is stationary; the
# moving wake always uses the solved preceding joint positions.
CONTACTS = {
    # count, release, last, contact landmarks, solved anchors, release axes,
    # move weight, emitter geometry, gathering weight. No look/skin inputs.
    'jab': Contact(8,2,4,(2,),('near_grip',),((1.,0.),),.72,'punch',.65),
    'fia_set_pin': Contact(8,2,4,(2,3),('near_grip',),((1.,.15),),.85,'punch',.85),
    'dash_attack': Contact(10,2,5,(2,3),('near_grip','far_grip'),((1.,0.),(1.,0.)),.90,'punch',.72),
    'smash_forward': Contact(15,7,10,(7,8),('near_grip',),((1.,0.),),1.40,'punch',1.55),
    'special': Contact(20,7,10,(7,8),('near_grip',),((1.,0.),),1.50,'punch',1.72),
    'air_forward': Contact(10,3,5,(3,4),('near_grip',),((1.,.12),),1.00,'punch',1.0),
    'attack_down': Contact(12,3,6,(3,5),('near_grip',),((1.,.55),),.85,'sweep',.82),
    'fia_collar': Contact(16,3,7,(3,5),('near_grip',),((1.,.45),),1.12,'punch',1.12),
    'smash_down': Contact(20,6,9,(6,7),('near_grip','far_grip'),((0.,1.),(0.,1.)),1.32,'palm',1.35),
    'fia_rising_palm': Contact(12,3,7,(3,4),('near_grip',),((0.,-1.),),1.,'palm'),
    'air_up': Contact(13,3,8,(3,5),('near_grip',),((0.,-1.),),1.,'palm'),
    'air_back': Contact(15,5,10,(5,7),('near_leg_foot',),((-1.,0.),),1.,'boot'),
    'air_down': Contact(17,5,10,(5,7),('near_leg_foot',),((0.,1.),),1.,'boot'),
    'fia_body_drop': Contact(20,4,10,(4,5),('near_leg_foot',),((0.,1.),),1.15,'boot',1.3),
    'fia_lift': Contact(16,3,6,(3,),('near_leg_foot','far_leg_foot'),((-.185,1.),(-.185,1.)),.86,'boot',1.1),
    'fia_dragon_dash': Contact(17,4,10,(4,6,8),('far_grip',),((1.,0.),),1.2,'punch',1.5),
    'air_neutral': Contact(16,2,11,(2,5),('near_leg_foot','far_leg_foot'),((1.,0.),(-1.,0.)),.85,'boot',.80),
}


def phase_state(animation,index,count):
    """Report the very same phase/weight used by the painter (no skin input)."""
    cfg=CONTACTS.get(animation.removesuffix('~mirrored'))
    if cfg is None:return {'phase':'none','amount':0.}
    f=index*(cfg.count-1)/max(1,count-1)
    if f<cfg.start:
        if cfg.kind == 'sweep':
            return {'phase':'none','amount':0.}
        # Reach full compression on the last anticipation pose. A pinned
        # smash charge holds a visible loaded field at its authored frame.
        p=max(0.,min(1.,f/max(1.,cfg.start-1.)))
        amount=cfg.charge*(.12+.88*smoothstep(p))
        return {'phase':'compress' if p>=.78 else 'gather','amount':amount,'progress':p,'frame':f}
    if f>=cfg.last+1:return {'phase':'none','amount':0.}
    a=(.38+.62*max(math.exp(-((f-peak)/.72)**2) for peak in cfg.peaks))
    a*=1-smoothstep(max(0.,min(1.,f-cfg.last)))
    return {'phase':'release' if f<=max(cfg.peaks)+.5 else 'decay','amount':a*cfg.strength,'frame':f}


def release_surge(animation, index, count):
    """Time the body field to the release of an authored heavy strike."""
    contact = CONTACTS.get(animation)
    if contact is None or contact.strength < 1.25 or contact.charge < 1.25:
        return 0.
    frame = index * (contact.count - 1) / max(1, count - 1)
    age = frame - contact.start
    return smoothstep((age + .5) / .75) * (1. - smoothstep((age - .55) / 3.4))


@lru_cache(maxsize=512)
def pose_anchors(sheet, animation, index, count):
    """Use exactly the rig, facing and planting of the native rendered row."""
    if hasattr(sheet,'joint_points'):return sheet.joint_points(animation,index,count)
    row=sheet.publication.mirror_of.get(animation,animation)
    mirror=animation!=row
    docs,other=(sheet.mirrored_docs,sheet.docs) if mirror else (sheet.docs,sheet.mirrored_docs or sheet.docs)
    default=sheet.views[row];base=docs[default]
    t=base.frame_time(row,index,count)
    facing=facing_at(base.clips[row],t)
    flip=mirror
    if facing is not None:
        key,fl=facing;doc=(other if fl else docs)[key];flip=mirror ^ fl
    else:
        key=view_at(base.clips[row],t,default,[k for k,d in docs.items() if row in d.clips]);doc=docs[key]
    t,lift=doc.frame_sample(row,index,count);channels=doc.sample(row,t)
    overrides=doc.lowered(row,t,lift,sampled_channels=channels) if lift else None
    solved,_=doc.solve(row,t,channel_overrides=overrides,sampled_channels=channels)
    scale=doc.frame.get('render_scale',1);w=sheet.frame_size()[0]
    out={}
    for name in ('near_arm_hand','far_arm_hand','near_grip','far_grip','near_leg_foot','far_leg_foot','head','pelvis','torso'):
        if name in solved:
            x,y=solved[name].origin;x*=scale;y*=scale
            out[name]=(w-1-x if flip else x,y)
    return out


def _unit(dx,dy,fallback):
    length=math.hypot(dx,dy)
    return (dx/length,dy/length) if length>1.e-6 else fallback


def _gather(fx,cfg,state,axis,half,joint_index,*,red=False):
    """Contract fragments onto the limb, not a body-local projectile origin.

    Long punches form a dense asymmetric shell, open palms form an oblate
    field, and boots gather a cuff perpendicular to the discharge direction.
    A black/white double rim preserves the limb on colored and Void skins.
    """
    p=state['progress']; a=min(1.,state['amount']); weight=cfg.charge
    angle=math.atan2(axis[1],axis[0]);dx,dy=axis
    def P(u,v):return (half+dx*u-dy*v,half+dy*u+dx*v)
    radius=(8.5+4.7*min(weight,1.7))*(1.-.17*p)
    axial=radius*(.56 if cfg.kind in ('palm','boot') else .90)
    # Broken, contracting rim rather than an opaque orb over the hand.
    center=P(1.5,0.)
    if red:
        fx.glow(center, radius * 1.6, RED, .35 * a)
        pressure_ring(fx, center, radius, 2.9 * p + joint_index,
                      a * .83, aspect=.76)
        return
    fx.glow(center,radius*2.1,WHITE,.55*a)
    spin=.20+1.9*p+joint_index*.5
    for j in range(3):
        start=spin+math.tau*j/3
        pts=[P(1.5+axial*math.cos(t),radius*math.sin(t))
             for t in (start+k*1.62/24 for k in range(25))]
        fx.ribbon(pts,[.35+2.8*math.sin(math.pi*k/24)*(.4+.6*p) for k in range(25)],BLACK,.90*a)
        fx.ribbon(pts,[.18+1.1*math.sin(math.pi*k/24) for k in range(25)],WHITE,a)
    # Incoming fragments travel from the outside toward the grip/ankle.
    # Their endpoints get nearer on each sampled anticipation frame.
    number=5 if weight>=1.25 else 3
    for j in range(number):
        theta=math.tau*j/number+.52*math.sin(j*2.7)+spin*.56
        u,v=math.cos(theta),math.sin(theta)
        dist=radius+(5.+(19.+6.*min(weight,1.6))*(1.-p))*(.83+.17*math.sin(j*3.1+.3))
        tip=P(u*dist*.86,v*dist);tail=P(u*(dist+8*(1.-p)+3)*.86,v*(dist+8*(1.-p)+3))
        mid=P(u*(dist+3)*.86-v*2,v*(dist+3)+u*2)
        blade(fx,[tail,mid,tip],[.08,1.6+1.25*p,.08],a*.85)
        facet(fx,tip,angle+theta,4.4+4.5*p,1.1+1.4*p,a,hollow=True)
    if p>.70:
        # The compressed core flashes at the open edge, keeping the hand
        # or boot visible. A strong charge forms an extra narrow shear.
        q=smoothstep((p-.70)/.30)
        front=P(axial*.80,0.)
        fx.glint(front,5.5+5.*weight,WHITE,.64*a*q,angle=angle,aspect=.55,arms=4)
        if weight>1.2:
            pts=[P(axial+2.5, radius*math.sin(t)) for t in (-1.25+k*2.5/24 for k in range(25))]
            fx.ribbon(pts,[.2+1.2*math.sin(math.pi*k/24) for k in range(25)],WHITE,.75*a*q)


def _sweep_arc(frame, sheet, animation, index, count, cfg, amount, red):
    joint = cfg.joints[0]
    # Start at the end of the wind-up. Follow the hand up to this frame.
    span = (count - 1) / (cfg.count - 1)
    tail = max((cfg.start - 1) * span, index - 2.2 * span)
    points = [pose_anchors(sheet, animation, tail + (index - tail) * n / 12, count)[joint]
              for n in range(13)]
    scale = frame.width / 384.
    if math.dist(points[0], points[-1]) < 2.5 * scale:
        return
    xs, ys = zip(*points)
    left = max(4, math.floor(min(xs) - 8 * scale))
    top = max(4, math.floor(min(ys) - 8 * scale))
    right = min(frame.width - 4, math.ceil(max(xs) + 8 * scale))
    bottom = min(frame.height - 4, math.ceil(max(ys) + 8 * scale))
    if left >= right or top >= bottom:
        return
    path = [(x - left, y - top) for x, y in points]
    widths = [scale * (.45 + 5.5 * math.sin(math.pi * n / 12)**.8) for n in range(13)]
    fx = Effect((right - left, bottom - top), scale=2)
    fx.ribbon(path, widths, RED if red else BLACK, amount,
              core=HOT_RED if red else WHITE, core_ratio=.42)
    rigdoc.composite_layer(frame, fx.finish(), (left, top), name='fia_sweep_arc')


def compose(frame,sheet,animation,index,count):
    base=sheet.publication.mirror_of.get(animation,animation)
    cfg=CONTACTS.get(base)
    if cfg is None:return frame
    state=phase_state(base,index,count)
    if state['phase']=='none':return frame
    red=sheet.target=='fia'
    if cfg.kind == 'sweep':
        _sweep_arc(frame, sheet, animation, index, count, cfg, state['amount'], red)
        return frame
    f=state['frame'];gather=state['phase'] in ('gather','compress')
    now=pose_anchors(sheet,animation,index,count)
    past=pose_anchors(sheet,animation,max(0,index-1),count) if not gather else now
    earlier=pose_anchors(sheet,animation,max(0,index-2),count) if not gather else now
    scale=frame.width/384.;w,h=frame.size
    # During buildup use the intended discharge axis, not the direction
    # of the *loading* limb. During release use the actual drive vector
    # only if it still points along the intended attack, never recovery.
    for j,(joint,fallback) in enumerate(zip(cfg.joints,cfg.directions)):
        if joint not in now or joint not in past:continue
        ax,ay=now[joint];bx,by=past[joint];cx,cy=earlier.get(joint,(bx,by))
        if animation!=base:fallback=(-fallback[0],fallback[1])
        fallback=_unit(*fallback,(1.,0.))
        vx,vy=ax-bx,ay-by;travel=math.hypot(vx,vy)/scale
        if travel<2.:vx,vy=ax-cx,ay-cy
        if gather or math.hypot(vx,vy)<2*scale or f>max(cfg.peaks)+.5 or vx*fallback[0]+vy*fallback[1]<=0.:
            vx,vy=fallback
        dx,dy=_unit(vx,vy,fallback)
        if 'foot' in joint:ay+=3.5*scale
        half=54.;size=108;fx=Effect((size,size),scale=2)
        def P(along,across):return (half+dx*along-dy*across,half+dy*along+dx*across)
        if gather:
            _gather(fx,cfg,state,(dx,dy),half,j,red=red)
        elif red:
            amount=min(1.,state['amount'])
            center=P(2.4,0.)
            radius=10.5*(1.+.16*(cfg.strength-1.))
            fx.glow(center,radius*1.7,RED,.45*amount)
            pressure_ring(fx,center,radius,2.1+.38*f,amount,aspect=.72)
            if f<=cfg.start+1:
                fx.glint(P(4.5,0.),7.*cfg.strength,HOT_RED,.65*amount,angle=math.atan2(dy,dx),aspect=.55)
        else:
            a=min(1.,state['amount']);radius=(9.5 if 'grip' in joint else 10.5)*(1.+.14*(cfg.strength-1.))
            fx.glow((half,half),radius*1.8,WHITE,.58*a)
            pts=[P(4+4*math.cos(t),radius*math.sin(t)) for t in (-1.48+k*2.96/24 for k in range(25))]
            fx.ribbon(pts,[.5+2.*math.sin(math.pi*k/24) for k in range(25)],BLACK,.9*a)
            fx.ribbon(pts,[.3+1.15*math.sin(math.pi*k/24) for k in range(25)],WHITE,a)
            if travel>2. and f<=max(cfg.peaks)+.5 and (ax-bx)*fallback[0]+(ay-by)*fallback[1]>0.:
                length=min(30.,travel*.92)
                for off in (-4.8,4.8):
                    blade(fx,[P(-length,off*.6),P(-length*.48,off),P(-1.,off*.8)],[.08,2.25,.08],.9*a)
            for k,side in enumerate((-1,1)):
                facet(fx,P(10.+3*k,side*(radius+3)),math.atan2(dy,dx)+side*.32,7.,1.5,.84*a,hollow=True)
            if cfg.strength>1.25 and f<=cfg.start+1:
                fx.glint(P(5.,0.),15.*cfg.strength,WHITE,.8*a,angle=math.atan2(dy,dx),aspect=.48,arms=4)
        tile=fx.finish();wh=max(1,round(size*scale));tile=tile.resize((wh,wh),Image.Resampling.LANCZOS)
        x,y=round(ax-wh/2),round(ay-wh/2)
        x0,y0=max(4,x),max(4,y);x1,y1=min(w-4,x+wh),min(h-4,y+wh)
        if x0>=x1 or y0>=y1:continue
        layer=tile.crop((x0-x,y0-y,x1-x,y1-y))
        rigdoc.composite_layer(frame,layer,(x0,y0),name='fia_contact_'+joint)
    return frame
