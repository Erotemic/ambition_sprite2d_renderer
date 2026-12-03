"""Industrial tycoon with a fur coat, cigar and articulated coin throw.

The coin is held only until release; the engine owns the projectile. The
sack and hat change attachment when dropped. The existing enemy timings
and actor identity remain unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math
from pathlib import Path
import sys

from PIL import ImageColor

from ... import handgen as HG
from ...authoring import rigdoc
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track, two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from ._rat_parts import limb_segment

TARGET_NAME = 'robber_baron'
FRAME_SIZE = (128, 128)
GROUND = 122.
BODY_BOX = (42, 55, 81, 123)
ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 100)]
TWEENS = ['idle', 'walk', 'windup', 'attack_side', 'hit', 'death']
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Robber Baron', 'Biped', 'Standard', 'Medium', 'Walk',
    ['history', 'industrial', 'tycoon', 'coin'],
    'A tycoon of the Industrial Age in the History dimension: a top hat, a fur coat, mutton chops, a cigar and a sack of money. He keeps his distance and throws coins.',
)
ACTOR_METADATA['tags'] = ['enemy', 'history']
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation':'turnaround','events':[]}

INK = '#30252a'
COAT = '#80523b'
COAT_L = '#a87552'
COAT_D = '#50342d'
COAT_F = '#634035'
FUR = '#c5a37e'
FUR_L = '#e1c29a'
FUR_D = '#987453'
VEST = '#d7a744'
VEST_L = '#edca71'
VEST_D = '#a57631'
PANTS = '#45434f'
PANTS_L = '#686372'
PANTS_D = '#32303c'
SHOE = '#2d272c'
SKIN = '#e9b38e'
SKIN_L = '#f6d1ae'
SKIN_D = '#bd7d6b'
HAIR = '#e5dfd3'
HAIR_D = '#aaa3a1'
HAT = '#312b35'
HAT_L = '#56505c'
GOLD = '#e1b74e'
GOLD_L = '#ffdf86'


def shape(c, points, fill, edge=INK, w=1.05):
    c.poly(catmull_rom_path(points, steps=9), fill, edge, w)


def line(c, points, color=INK, w=.8):
    c.line(catmull_rom_path(points, closed=False, steps=8), color, w)


def fur(c, points, width, near=True):
    """Continuous fur trim with short, irregular lobes along its outer edge."""
    path = catmull_rom_path(points, closed=False, steps=7)
    left, right = [], []
    for j, (x,y) in enumerate(path):
        a = path[max(0,j-1)]; b = path[min(len(path)-1,j+1)]
        dx,dy = sub(b,a); mag = max(.001, math.hypot(dx,dy))
        r = width*(.93+.12*math.sin(j*2.4)+.05*math.sin(j*.9))
        nx,ny = -dy/mag,dx/mag
        left.append((x+nx*r,y+ny*r)); right.append((x-nx*r,y-ny*r))
    c.poly(left+right[::-1], FUR if near else FUR_D, INK, .85)
    if near:
        line(c, [(x*.55+xx*.45,y*.55+yy*.45) for (x,y),(xx,yy) in zip(left,right)], FUR_L, .75)
        for j in range(3,len(path)-2,5):
            x,y=path[j]; xx,yy=right[j]
            c.line([(x,y),((x+xx)/2,(y+yy)/2)],FUR_D,.55)


@dataclass(frozen=True)
class Pose:
    root: tuple[float,float]
    pitch: float
    collapse: float
    stride: float
    gesture: str
    throw: float
    coin: bool
    hat_drop: float
    sack_drop: float
    expression: str
    fade: float
    t: float


def pose(anim,i,n):
    t=phase(i,n,anim in K.LOOPS); w=math.tau*t
    x,y=59.,103.
    pitch,collapse,stride=-5.,0.,0.
    gesture,throw,coin='pat',0.,False
    hat_drop,sack_drop,expression,fade=0.,0.,'smug',1.
    if anim=='idle':
        y+=.7*math.sin(w); pitch+=1.2*math.sin(w)
    elif anim=='walk':
        y-=1.1*abs(math.sin(w)); stride=math.sin(w); pitch=-6.+2*math.sin(w); gesture='swing'
    elif anim=='notice':
        k=math.sin(math.pi*t); y-=2*k; pitch=-4-8*k; gesture='hug'; expression='startled'
    elif anim=='windup':
        pitch=-12.; y+=1.; stride=.55; gesture='windup'; coin=True; expression='angry'
    elif anim=='attack_side':
        throw=min(1.,t*1.6); pitch=-12+24*math.sin(math.pi*.5*throw); y+=2*throw; x+=4*throw
        stride=.55+.25*throw; gesture='throw'; coin=throw<.5; expression='angry'
        recovery=track(t,[(0,0),(.68,0),(1,1)])
        pitch=pitch*(1-recovery)-5*recovery; x-=4*recovery; y-=2*recovery; stride*=1-recovery
    elif anim=='hit':
        k=math.sin(math.pi*t); x-=4*k; y+=2*k; pitch=-8-12*k; gesture='flail'; expression='hurt'; hat_drop=.2+.8*t
    elif anim=='death':
        collapse=track(t,[(0,0),(.22,.18),(.82,1),(1,1)])
        pitch=-8-74*collapse; x+=13*collapse; y+=9*collapse
        gesture='limp'; expression='hurt'; hat_drop=max(.01,min(1.,t*1.65)); sack_drop=hat_drop
        fade=1-max(0.,t-.7)/.3
    return Pose((x,y),pitch,collapse,stride,gesture,throw,coin,hat_drop,sack_drop,expression,max(0.,fade),t)


def torso(c,at,angle,view):
    front=view=='front'; q=view=='quarter'
    w=16 if front else 16 if q else 14
    f=0 if front else 5 if q else 7
    with c.part('torso',at=at,degrees=angle,key=('torso',view)):
        # Round vest under the open coat. A curved hem and the centre seam
        # describe the belly without outlining an additional oval on top.
        bulge = 0 if front else 6
        shape(c,[(-w,-20),(-10,-27),(0,-29),(10,-25),(w,-20),(w+bulge,-13),(w+bulge+2,-5),(w+bulge-2,1),(7,5),(-7,4),(-w,0),(-w-2,-10)],VEST)
        shape(c,[(-w+1,-19),(-8,-25),(-4,-18),(-6,-9),(-2,1),(-w+1,0),(-w-1,-9)],VEST_D,None)
        shape(c,[(f-3,-19),(f+5,-17),(w+bulge-1,-10),(w+bulge-2,-2),(f+2,1),(f-2,-7)],VEST_L,None)
        shape(c,[(-7,-28),(6,-29),(f+7,-21),(f,-13),(-5,-21)],'#f0e5ce',INK,.8)
        c.poly([(f-5,-25),(f,-23),(f+5,-25),(f+4,-20),(f,-22),(f-5,-20)],'#46303a',INK,.7)
        c.disk((f,-23),1.2,'#593b46',INK,.5)
        line(c,[(f,-15),(f+1,-8),(f,1)],VEST_D,.75)
        for y in (-13,-7,-1):c.disk((f+1.8,y),1.05,GOLD_L,VEST_D,.65)
        # Watch chain lies along the curved waistcoat rather than the hem.
        chain=[(-3,-6),(-1,-2),(3,-.7),(7,-1.7),(9,-5)] if not front else [(-10,-5),(-7,-1),(-3,.4),(2,-1),(3,-6)]
        line(c,chain,VEST_D,1.6);line(c,chain,GOLD_L,.8)
        c.disk(chain[0],1.1,GOLD,INK,.55)
        # Open coat fronts; the rear skirt is articulated separately.
        if front:
            sides=(-1,1)
            for s in sides:
                shape(c,[(s*4,-29),(s*12,-27),(s*17,-19),(s*16,-8),(s*15,3),(s*10,5),(s*9,-9),(s*7,-20)],COAT)
                fur(c,[(s*4,-28),(s*7,-21),(s*9,-12),(s*10,2)],2.45)
        else:
            shape(c,[(-6,-29),(-13,-27),(-w-2,-18),(-w-2,-3),(-w+1,5),(-5,5),(-4,-10),(1,-22)],COAT)
            shape(c,[(-12,-25),(-w,-18),(-w+1,-9),(-9,-3),(-8,-14),(-6,-22)],COAT_L,None)
            fur(c,[(-6,-28),(-1,-24),(-3,-16),(-5,-6),(-5,4)],2.55)
            if q:
                shape(c,[(9,-26),(15,-22),(17,-13),(17,1),(13,4),(12,-8)],COAT_F)
                fur(c,[(10,-25),(13,-17),(14,-6),(13,3)],1.65,False)
        line(c,[(-w+3,-15),(-w+3,-9),(-w+6,-6)],COAT_D,.8)


def skirt(c,at,angle,view,sway,near):
    side=1 if near else -1
    front=view=='front'
    name='coat_near' if near else 'coat_far'
    with c.part(name,at=at,degrees=angle+sway,parent='torso',key=('skirt',view,near)):
        if front:
            pts=[(side*5,-4),(side*15,-5),(side*17,5),(side*18,12),(side*10,14),(side*6,9)]
        else:
            pts=[(-13,-9),(-3,-7),(0,5),(-2,13),(-13,14),(-18,10),(-15,2)]
            if not near:pts=[(x+4,y-1) for x,y in pts]
        shape(c,pts,COAT if near else COAT_D)
        line(c,[pts[0],pts[1],pts[2],pts[3]],COAT_L if near else COAT_F,.9)
        fur(c,[pts[3],pts[4],pts[5]],1.7,near)


def shoe(c,name,at,angle,view,near):
    with c.part(name,at=at,degrees=angle,parent=name.replace('_shoe','_shin'),key=('shoe',view,near)):
        if view=='front':
            pts=[(-4,-3),(4,-3),(5,2),(4,4),(-4,4),(-5,2)]
        else:
            pts=[(-3,-3),(2,-3),(5,-1),(8,0),(9,2),(7,4),(-3,4),(-4,1)]
        shape(c,pts,SHOE,INK,.9)
        line(c,[pts[-2],(0,3),pts[-3]],'#80737a',.6)
        line(c,[(-1,-1),(3,0),(5,0)],'#a19991',.75)


LEG_LENGTHS = (8.8, 8.8)
LEG_MARGIN = .15


def leg_joints(root, goal, view, near):
    # Positive bend puts a downward chain's knee forward (+x). Both
    # legs face the same direction in profile; only frontal knees splay.
    bend = (1 if near else -1) if view == 'front' else 1
    return two_bone_ik_points(root, goal, *LEG_LENGTHS,
                              bend=bend, extension_margin=LEG_MARGIN)


def leg(c,p,name,root,goal,view,near,angle=0.):
    knee,ankle=leg_joints(root,goal,view,near)
    col,hi=(PANTS,PANTS_L) if near else (PANTS_D,PANTS)
    limb_segment(c,name+'_thigh',root,knee,5.2,3.65,col,hi,INK,parent='torso')
    limb_segment(c,name+'_shin',knee,ankle,3.7,2.7,col,hi,INK,parent=name+'_thigh')
    shoe(c,name+'_shoe',ankle,angle,view,near)


@lru_cache(maxsize=16)
def hand_geometry(near, mode):
    spec=HG.SPECS['stubby']
    if not near:spec=spec.mirrored()
    hand_pose=HG.pinch(spec)[0] if mode=='pinch' else HG.POSES[mode]
    def color(value):return ImageColor.getrgb(value)+(255,)
    style=HG.HandStyle(flesh=color(SKIN if near else SKIN_D),shade=color(SKIN_D),
        highlight=color(SKIN_L if near else SKIN),seam=color(SKIN_D),ink=color(INK),
        ink_width=.75,nail=None,palm_lines=False)
    return HG.HandGeometry(spec,hand_pose),style


def arm(c,name,root,goal,view,near,mode,angle,held=None):
    bend=(1 if near else -1) if view=='front' else (-1 if near else 1)
    elbow,wrist=two_bone_ik_points(root,goal,12.,13.,bend=bend,extension_margin=.2)
    col,hi=(COAT,COAT_L) if near else (COAT_D,COAT_F)
    limb_segment(c,name+'_upper',root,elbow,5.8,4.4,col,hi,INK,parent='torso')
    a=limb_segment(c,name+'_lower',elbow,wrist,4.5,3.1,col,hi,INK,parent=name+'_upper')
    with c.part(name+'_cuff',at=wrist,degrees=a,parent=name+'_lower',key=('cuff',near)):
        fur(c,[(-3.4,-2),(0,-1),(3.4,-2)],1.8,near)
    geo,style=hand_geometry(near,mode)
    roll=155. if near else 30.
    hand_scale=.165
    frame=c.bind(name+'_hand',wrist,degrees=angle,parent=name+'_lower')
    camera=HG.Camera(wrist,angle,roll,scale=hand_scale)
    marks=geo.landmarks(camera)
    if held is not None:
        if mode=='pinch':
            a,b=marks['index_tip'],marks['thumb_tip']; contact=((a[0]+b[0])/2,(a[1]+b[1])/2)
        else:contact=marks['grip']
        held(contact,angle)
    with c.part(frame.name,key=('hand',near,mode)):
        if not c.cached:
            art=HG.paint_hand(geo,HG.Camera(c.center,0,roll,scale=hand_scale),c.local_size,style,c.s,wrist='none')
            c.local.image.alpha_composite(art.image)
    return wrist


def sack(c,at,angle,parent):
    c.bind('money_sack',at,degrees=angle,parent=parent)
    with c.part('money_sack',key='money_sack'):
        shape(c,[(-3,0),(3,0),(6,5),(9,10),(8,16),(4,19),(-5,19),(-9,15),(-9,10),(-6,5)],'#b99765')
        shape(c,[(2,2),(5,5),(8,10),(7,16),(3,18),(3,11),(0,6)],'#8d704b',None)
        shape(c,[(-3,1),(-5,-4),(-1,-2),(2,-4),(5,-3),(3,1),(0,3)],'#c4a777')
        line(c,[(-3,2),(0,3),(3,2)],'#7e4436',1.4)
        line(c,[(-6,6),(-4,4),(-2,3)],'#e1c498',.8)
        # Dollar emblem is part-local, so it rotates with the sack.
        line(c,[(2.5,8),(0,7.4),(-2.5,9),(-1,11),(2,12),(2.4,14),(0,15),(-2.5,14)],'#584332',1.25)
        c.line([(0,6.5),(0,16)],'#584332',.8)


def coin(c,at,angle):
    with c.part('held_coin',at=at,degrees=angle,parent='near_hand',key='held_coin'):
        c.oval((0,0),2.8,3.4,GOLD,INK,.8)
        c.oval((0,0),1.6,2.3,GOLD_L,'#9b6e2e',.55)
        c.line([(0,-1.3),(0,1.3)],'#ad8137',.65)


def hat(c,at,angle,view,parent):
    w=10.5 if view=='front' else 9.2
    c.bind('top_hat',at,degrees=angle,parent=parent)
    with c.part('top_hat',key=('top_hat',view)):
        shape(c,[(-w,-1),(-w-3,-3),(-w-3,0),(-w,2),(w,2),(w+3,0),(w+3,-3),(w,-1)],HAT,INK,.9)
        shape(c,[(-w*.72,-2),(-w*.77,-8),(-w*.90,-15),(-w*.95,-17),(0,-18),(w*.92,-17),(w*.84,-13),(w*.70,-2)],HAT)
        shape(c,[(-w*.60,-15),(-w*.25,-16),(-w*.10,-8),(-w*.15,-3),(-w*.55,-4)],HAT_L,None)
        shape(c,[(-w*.73,-7),(0,-6),(w*.74,-7),(w*.70,-3),(0,-2),(-w*.72,-3)],'#a87b37',INK,.55)
        line(c,[(-w*.68,-6),(0,-5),(w*.65,-6)],GOLD_L,.65)
        line(c,[(-w-1,0),(0,1),(w+1,0)],HAT_L,.7)


def head(c,at,angle,view,expr,cigar):
    front=view=='front'; quarter=view=='quarter'; shift=0 if front else 3 if quarter else 5
    with c.part('head',at=at,degrees=angle,parent='torso',key=('head',view,expr,cigar)):
        # Full cheek and double chin, with a separate projecting nose.
        if front:
            pts=[(-10,-8),(-7,-13),(0,-15),(7,-13),(10,-8),(10,3),(8,9),(3,12),(-3,12),(-8,9),(-10,3)]
        else:
            pts=[(-10,-7),(-8,-13),(0,-15),(7,-11),(9,-5),(9,2),(12,6),(10,10),(3,12),(-5,10),(-10,6),(-11,0)]
        shape(c,pts,SKIN)
        shape(c,[(-9,-5),(-6,-11),(-3,-9),(-6,0),(-3,7),(-6,8),(-9,4)],SKIN_D,None)
        shape(c,[(shift-3,7),(shift+4,7),(shift+5,10),(shift,11),(shift-5,10)],SKIN_L,None)
        # White temple hair and split mutton chops frame rather than cover the eye.
        for s in (-1,1) if front else (-1,):
            shape(c,[(s*9,-10),(s*6,-11),(s*5,-6),(s*8,-3),(s*7,1),(s*10,2),(s*9,5),(s*6,10),(s*10,9),(s*12,4),(s*11,-2)],HAIR)
            line(c,[(s*9,-5),(s*10,1),(s*8,7)],HAIR_D,.8)
            c.oval((s*10,-1),2.4,3.5,SKIN,INK,.65)
            line(c,[(s*10,-3),(s*11,-1),(s*10,1)],SKIN_D,.65)
        eyes=[(-4.5,-5),(4.5,-5)] if front else [(shift,-5)] if not quarter else [(-3.8,-5),(4.2,-5.5)]
        for j,(x,y) in enumerate(eyes):
            rx=2.65 if not (quarter and j==1) else 1.9
            if expr=='hurt':
                line(c,[(x-rx,y),(x,y+1),(x+rx,y-.4)],INK,1.)
            else:
                ry=2.6 if expr=='startled' else 1.55
                c.oval((x,y),rx,ry,'#fff4dc',INK,.7)
                c.oval((x+.6,y+.2),.9,ry*.73,'#453027',None)
                if expr=='smug':line(c,[(x-rx,y-.8),(x,y-.6),(x+rx,y-.9)],SKIN_D,.7)
            rise=-3.2 if expr=='startled' else -2.1
            tip=1.4 if expr=='angry' else -.2
            line(c,[(x-rx-.4,y+rise),(x,y+rise-.6),(x+rx+.4,y+rise+tip)],HAIR,1.8)
        # Red bulbous nose sits in front of the moustache.
        nx=0 if front else shift+2.3 if quarter else shift+4.7
        c.oval((nx,-.6),3.3 if front else 3.8,2.85,'#d88b78',INK,.85)
        c.oval((nx-.6,-1.55),1.5,.8,'#f0b19a',None)
        if expr in ('hurt','startled'):
            c.oval((shift,6.2),2.2,2.1,'#603735',INK,.7)
        elif expr=='angry':
            shape(c,[(shift-3,5),(shift+3,4.6),(shift+4,7),(shift-2,7.8)],'#f4e9d1',INK,.65)
        else:line(c,[(shift-2,6),(shift+2,7),(shift+4,5.7)],'#77473e',.8)
        if front:
            for s in (-1,1):
                shape(c,[(0,2),(s*3,1.4),(s*6,3),(s*8,2.5),(s*9,1),(s*9,4.5),(s*6,6),(s*3,5.2),(0,4)],HAIR,INK,.65)
        else:
            shape(c,[(shift-4,2),(shift,1.3),(shift+4,2.4),(shift+8,1.2),(shift+8,3.9),(shift+5,5.7),(shift+1,5),(shift-4,4.5)],HAIR,INK,.7)
            line(c,[(shift-2,3.4),(shift+2,3.6),(shift+5,3.3)],HAIR_D,.7)
        if cigar:
            start=(shift+2,6.7); end=(shift+9,6 if not front else 8)
            c.line([start,end],'#4e3128',3.25);c.line([start,end],'#986344',2.1)
            c.line([(end[0]-2,end[1]-.8),(end[0]-2,end[1]+.8)],GOLD,.95)
            c.disk(end,1.1,'#dd7044',INK,.5)


def leg_targets(p, anim, view, near):
    """Return the hip, desired ankle contact and shoe pitch."""
    s = 1 if near else -1
    w = 12 if view == 'front' else 9 if view == 'quarter' else 7.5
    def B(point): return add(p.root, rot(point, p.pitch))
    hip = B((s*w*.55, -1.5))
    if p.collapse:
        goal, angle = B((s*4+6*p.collapse,16-7*p.collapse)), p.pitch
    elif view == 'front':
        goal, angle = (p.root[0]+s*8,GROUND-4), 0.
    else:
        rest = p.root[0]+s*w*.55+1
        if anim == 'walk':
            x,lift,angle = sample_step(p.t+(0 if near else .5),rest,6.5,3.,stance=.66,pitch_per_lift=-1.5)
            goal = (x,GROUND-4-lift)
        else:
            goal, angle = (rest+s*5*p.stride,GROUND-4), 0.
    return hip, goal, angle


def fit_stance(p, anim, view):
    """Keep authored ankle contacts reachable by lowering the pelvis only
    when the stride or a raised-body pose would overextend a leg."""
    if p.collapse:
        return p
    reach = sum(LEG_LENGTHS)-LEG_MARGIN
    clearance = 0.
    for near in (False, True):
        hip, goal, _ = leg_targets(p, anim, view, near)
        dx, dy = sub(goal, hip)
        clearance = max(clearance, dy-math.sqrt(max(0., reach**2-dx**2)))
    return replace(p, root=add(p.root, (0,clearance)))


def _render_frame(anim,i,n):
    view='side'
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        p=pose('idle',0,6)
    else:p=pose(anim,i,n)
    p=fit_stance(p,anim,view)
    c=PartScene(sys.modules[__name__],subpixel=True)
    def B(point):return add(p.root,rot(point,p.pitch))
    w=12 if view=='front' else 9 if view=='quarter' else 7.5
    wave=math.sin(math.tau*p.t)
    def draw_leg(near):
        name='near' if near else 'far'
        hip,goal,a=leg_targets(p,anim,view,near)
        leg(c,p,name,hip,goal,view,near,a)
    def wrist_goal(near):
        if not near:
            return {'hug':(8,-14),'flail':(-17,-30),'limp':(-15,1)}.get(p.gesture,(-23,-5+1.1*wave))
        if p.gesture=='windup':return (-11,-33+wave)
        if p.gesture=='throw':
            a=math.radians(-145+155*p.throw)
            x,y=(2+21*math.cos(a),-23+21*math.sin(a))
            recovery=track(p.t,[(0,0),(.68,0),(1,1)])
            return (x*(1-recovery)+13*recovery,y*(1-recovery)-7*recovery)
        if p.gesture=='hug':return (13,-14)
        if p.gesture=='flail':return (17,-34)
        if p.gesture=='limp':return (17,0)
        if p.gesture=='swing':return (12+6*wave,-4)
        return (13,-7+1.2*math.sin(2*math.pi*p.t))
    def draw_arm(near):
        name='near' if near else 'far';s=1 if near else -1
        root=B((s*w*.79 if view=='front' else (-4 if near else -10),-22)); goal=B(wrist_goal(near))
        a=p.pitch+(-115 if p.gesture=='windup' and near else -125+145*p.throw if p.gesture=='throw' and near else 12 if near else 65)
        if p.gesture=='throw' and near:
            recovery=track(p.t,[(0,0),(.68,0),(1,1)]);a=a*(1-recovery)+(p.pitch+12)*recovery
        held=None
        if not near and not p.sack_drop:
            def held(contact,ang):sack(c,add(contact,(-2,-4)),p.pitch+10*wave,'far_hand')
        if near and p.coin:
            def held(contact,ang):coin(c,add(contact,rot((1.4,-1.2),ang)),ang)
        mode='pinch' if near and p.coin else 'open' if near and (p.gesture=='flail' or (p.gesture=='throw' and p.t<.9)) else 'grasp' if not near else 'relaxed'
        arm(c,name,root,goal,view,near,mode,a,held)
    # Coat skirts and far limbs are behind the round vest. Near sleeve
    # overlaps the shoulder, not the face or the watch chain.
    skirt(c,p.root,p.pitch,view,3*wave,False)
    draw_leg(False);draw_arm(False)
    skirt(c,p.root,p.pitch,view,-2*wave,True)
    draw_leg(True)
    torso(c,p.root,p.pitch,view)
    ha=B((0 if view=='front' else 2,-33));angle=p.pitch*.5 if not p.collapse else p.pitch
    head(c,ha,angle,view,p.expression,p.expression in ('smug','angry'))
    if not p.hat_drop:hat(c,add(ha,rot((0,-12),angle)),angle,view,'head')
    draw_arm(True)
    if p.collapse:
        # Ground the articulated body before adding the independently falling props.
        c.align_ground(GROUND+1,weight=min(1.,p.collapse*2))
    if p.hat_drop:
        d=p.hat_drop
        if anim=='hit':
            hat(c,(ha[0]+8+9*d,ha[1]-15-8*math.sin(math.pi*d)),angle-40*d,view,None)
        else:
            hat(c,(84+9*d,72+40*d*d),-35+90*d,view,None)
    if p.sack_drop:
        d=p.sack_drop;sack(c,(78+8*d,94+9*d),-65*d,None)
    if anim in ('hit','death'):
        # Deterministic banknotes drift along continuous paths, not a fresh
        # random cloud each frame. No baked muzzle/attack or notice marker.
        for j in range(3):
            t=p.t; x=44+j*11+(9+j*3)*t; y=88-j*8-16*math.sin(math.pi*t)+18*t
            with c.part('note_'+str(j),at=(x,y),degrees=(j-1)*28+70*t,key=('note',j)):
                c.poly([(-3,-1.8),(3,-1.8),(3,1.8),(-3,1.8)],'#a9b393','#4a654d',.65)
                c.oval((0,0),1.15,.8,'#e1e2bd',None)
    im=c.finish()
    if anim=='turnaround' and i<2:im=reflect(sys.modules[__name__],im)
    return rigdoc.faded_canvas(im,p.fade) if p.fade<1 else im


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        sits_on_ground=True,parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
