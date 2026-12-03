"""A spiny, bipedal interpretation of the chupacabra legend.

Shared spatial IK, gait, muscle contours, yaw camera and part publication
provide the mechanics. Only this creature's anatomy and pose profile are
painted here. The short muzzle, beady black eyes, paired fangs,
crown-to-back spines and whip tail distinguish it from a hairless canine.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import (frame_phase, lerp_tuple, smooth_track, smoothstep,
                              yaw_camera, direction_degrees, rotate_point, add, sub, tube_outline)
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._primate_family import paint_primate_segment, curve, line
from ._art_cast_kit import enemy_metadata

TARGET_NAME = 'chupacabra'
FRAME_SIZE = (276, 250)
CX, GROUND = 138., 227.
# Standing anatomy, excluding reaching claws and decorative spines.
BODY_BOX = (100, 75, 176, 228)
SIDE_YAW = 72.
TURN_YAWS = tuple(-72.+18.*i for i in range(9))
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 400, 125, 475
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
ATTACK_DT = 25
BASE_ROWS = [('idle',16,80), ('walk',16,65), ('run',16,45),
             ('turnaround',9,65), ('notice',10,45),
             ('windup',WINDUP_MS//ATTACK_DT,ATTACK_DT),
             ('attack_side',MOVE_MS//ATTACK_DT,ATTACK_DT),
             ('hit',8,50), ('death',18,60), ('death_idle',1,150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms} for r,n,ms in BASE_ROWS}, None, alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
TWEENS = FACING.tween_rows([r for r,_,_ in BASE_ROWS if r != 'turnaround'])
LOOPS = {'idle','walk','run','death_idle'}

INK = '#292c2c'
SKIN = '#64756a'; LIGHT = '#9daa83'; DARK = '#43554f'; FAR = '#485a53'
BELLY = '#a1aa8c'; BELLY_DARK = '#778579'; SCALE = '#85947c'
SPINE = '#864a42'; SPINE_LIGHT = '#cf8060'; SPINE_DARK = '#513b3b'
EYE_SOCKET = '#35453e'; EYE = '#15181b'; EYE_REFLECT = '#394441'; EYE_LIGHT = '#fff5df'
MOUTH = '#39282e'; GUM = '#925c60'; TOOTH = '#e1dfc8'; CLAW = '#d0cdb4'
ARM_LENGTHS = (32., 34.)
LEG_LENGTHS = (33., 37.)
TARSUS_LENGTH = 20.
TAIL_LENGTHS = (10.5,) * 10
CROWN_SPINES = 4
WALK = Gait(stride=32.,stance=.68,lift=11.,swing='cosine')
RUN = Gait(stride=48.,stance=.55,lift=18.,swing='cosine')

TRAITS = ['enemy','fantasy','monster','cryptid','reptilian','biped']
ACTOR_METADATA = enemy_metadata(TARGET_NAME,'Chupacabra','Biped','Standard','Light','Walk',TRAITS,
    'A lean, hunched, gray-green cryptid with small, glossy black eyes, two pale fangs, elongated clawed limbs, a whip tail and rust-colored spines from its crown down its back.')
ACTOR_METADATA['tags'] = TRAITS
ACTOR_METADATA['brain'] = {'default_preset':'melee_brute_striker'}
ACTOR_METADATA['actions'] = {'default_preset':'chupacabra_bite'}
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.run': {'animation':'run','events':[]},
    'locomotion.turnaround': {'animation':'turnaround','events':[]},
    'action.melee.primary': {'animation':'attack_side','events':[
        {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'chupacabra.bite'},
        {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'chupacabra.bite'}]},
})
ACTOR_METADATA['gameplay_description'] = 'Crouches, gapes, lunges forward and snaps its jaws. The game owns damage and the actual forward movement.'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.
    fast: bool = False
    alert: float = 0.
    load: float = 0.
    strike: float = 0.
    gape: float = 0.
    blink: float = 0.
    hurt: float = 0.
    dead: float = 0.
    opacity: float = 1.


def attack_pose(ms):
    if ms < WINDUP_MS:
        t = ms/WINDUP_MS
        launch = smoothstep(max(0.,(t-.70)/.30))
        load = smooth_track(t,[(0.,0.),(.42,1.),(.70,1.),(1.,0.)])
        gape = smooth_track(t,[(0.,0.),(.35,.45),(.75,1.),(1.,1.)])
        return Pose(load=load,strike=launch,gape=gape)
    elif ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        return Pose(strike=1.,gape=1.-smoothstep(min(1.,u/.65)))
    else:
        u=smoothstep(min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS))
        return Pose(strike=1.-u)


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS)
    if row=='idle': return Pose(cycle=t,blink={10:.55,11:1.,12:.55}.get(i,0.))
    elif row in ('walk','run'): return Pose(cycle=t,stride=1.,fast=row=='run')
    elif row=='turnaround': return Pose()
    elif row=='notice':
        a=smooth_track(t,[(0.,0.),(.4,1.),(1.,.75)])
        return Pose(alert=a,gape=.24*a)
    elif row in ('windup','attack_side'): return attack_pose(i*ATTACK_DT)
    elif row=='hit':
        a=math.sin(math.pi*t)
        return Pose(hurt=a,gape=.45*a,blink=.6*a)
    elif row=='death':
        return Pose(dead=smoothstep(min(1.,t/.78)),gape=.22,blink=smoothstep(t),
                    opacity=1.-max(0.,t-.78)/.22)
    elif row=='death_idle': return Pose(dead=1.,blink=1.,opacity=0.)
    else: raise ValueError(row)


def anchors(p):
    wave=math.sin(math.tau*p.cycle)
    bob=1.6*wave*(1-p.stride)-(3.8 if p.fast else 2.3)*abs(wave)*p.stride
    hip=(0.,GROUND-72+bob+9*p.load+9*p.strike+5*p.hurt+48*p.dead,
         -5.-8*p.load+7*p.strike-8*p.hurt-9*p.dead)
    shoulder=(0.,hip[1]-45+8*p.load+21*p.strike-7*p.alert+25*p.dead,
              hip[2]+19+4*p.stride-8*p.load+27*p.strike+17*p.dead)
    head=(0.,shoulder[1]-15+7*p.load+8*p.strike-7*p.alert+12*p.dead,
          shoulder[2]+16+10*p.strike+12*p.dead)
    return hip,shoulder,head


def foot_goal(p,side):
    gait=RUN if p.fast else WALK
    step,lift=gait.foot_offset(p.cycle,0. if side>0 else .5)
    # The ball of the foot is the surface contact; the heel remains raised.
    ball=(side*14.,GROUND-3.-lift*p.stride,2.+step*p.stride)
    ball=lerp_tuple(ball,(side*17.,GROUND-3.,13. if side>0 else -12.),p.strike)
    ball=lerp_tuple(ball,(side*23.,GROUND-3.,-19. if side>0 else -1.),p.dead)
    angle=math.radians(53.-13*p.stride*(lift/gait.lift)-17*p.dead)
    heel=(ball[0],ball[1]-TARSUS_LENGTH*math.sin(angle),ball[2]-TARSUS_LENGTH*math.cos(angle))
    return heel,ball


def limb_geometry(p,side,fore):
    hip,sh,_=anchors(p)
    if fore:
        root=(side*15.,sh[1]+4.,sh[2]-1.)
        rest=(side*18.,sh[1]+49.,sh[2]+9.)
        step,lift=(RUN if p.fast else WALK).foot_offset(p.cycle,.5 if side>0 else 0.)
        walk=(side*19.,sh[1]+43.-lift*.6,sh[2]+step*.65+4.)
        goal=lerp_tuple(rest,walk,p.stride)
        goal=lerp_tuple(goal,(side*27.,sh[1]+26.,sh[2]+24.),p.alert)
        goal=lerp_tuple(goal,(side*24.,sh[1]+29.,sh[2]-19.),p.load)
        goal=lerp_tuple(goal,(side*20.,sh[1]+15.,sh[2]+43.),p.strike)
        goal=lerp_tuple(goal,(side*26.,sh[1]+17.,sh[2]+5.),p.hurt)
        goal=lerp_tuple(goal,(side*21.,GROUND-7.,sh[2]+24.),p.dead)
        mid,tip=two_bone_ik_spatial(root,goal,*ARM_LENGTHS,(side*.7,.8,-.65),fold_margin=.35,extension_margin=.35)
        return root,mid,tip,goal
    else:
        root=(side*12.,hip[1]+1.,hip[2])
        heel,ball=foot_goal(p,side)
        mid,tip=two_bone_ik_spatial(root,heel,*LEG_LENGTHS,(side*.3,-.1,1.),fold_margin=.35,extension_margin=.35)
        return root,mid,tip,ball


def draw_digits(c,name,at,yaw,side,fore,angle,far,spread):
    # Three long tapered digits and one inner dewclaw on each hand. The
    # artwork is specific to this creature; the parent follows the IK wrist.
    color,light=(FAR,SKIN) if far else (SKIN,LIGHT)
    if fore:
        with c.part(name,at=at,degrees=angle,parent=name.rsplit('_',1)[0]+'_lower',key=('hand',far,round(spread*5)/5,side)):
            if not c.cached:
                spread=round(spread*5)/5
                curve(c,[(-4,-5),(4,-4),(8,0),(7,6),(2,9),(-4,7),(-6,1)],color,INK,1.3)
                for j in (-1,0,1):
                    x=j*4.5; reach=13.-abs(j)*2
                    end=x+j*(1.8+2.5*spread)
                    curve(c,[(x-2,3),(x-2,8),(end-1.5,reach),(end+.7,reach+1),(end+2,reach-2),(x+2,5)],color,INK,.9)
                    c.poly([(end-1.5,reach-1),(end+1.5,reach-1),(end+1.6,reach+3),(end-.2,reach+6),(end-.9,reach+1)],CLAW,INK,.7)
                s=side
                curve(c,[(s*4,-1),(s*8,1),(s*11,5),(s*9,8),(s*6,4)],color,INK,.9)
                c.poly([(s*10,5),(s*12,5),(s*11,10),(s*8,8)],CLAW,INK,.7)
                line(c,[(-3,-2),(0,0),(3,2)],light,1.)
    else:
        # Feet are projected from their forward/lateral landmarks. The toes
        # sit on the floor rather than rotating into it with the heel.
        sn=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
        def P(x,y,z):return (x*co+z*sn,y+.06*(z*co-x*sn))
        with c.part(name,at=at,parent=name.rsplit('_',1)[0]+'_tarsus',key=('foot',yaw,far)):
            if not c.cached:
                curve(c,[P(x,y,z) for x,y,z in [(-6,-4,-4),(6,-4,-4),(8,0,3),(6,2,9),(-6,2,9),(-8,0,3)]],color,INK,1.2)
                for j in (-1,0,1):
                    x=j*5.; l=17.-abs(j)*2.5
                    curve(c,[P(a,b,d) for a,b,d in [(x-2,-1,3),(x-2,0,l-3),(x,1,l),(x+2,0,l-3),(x+2,-1,4)]],color,INK,.9)
                    c.poly([P(a,b,d) for a,b,d in [(x-1.8,-.8,l-2),(x+1.5,-.8,l-2),(x+1.3,1,l+3),(x,2,l+5),(x-1.1,1,l+2)]],CLAW,INK,.7)
                    line(c,[P(x,-1,6),P(x,-.7,l-3)],light,.8)


def draw_limb(c,p,side,fore,yaw,P,far):
    name=('left' if side<0 else 'right')+('_arm' if fore else '_leg')
    a,b,d,e=limb_geometry(p,side,fore)
    A,B,D=map(P,(a,b,d))
    color,light,shade=(FAR,SKIN,DARK) if far else (SKIN,LIGHT,DARK)
    radii=(9.9,5.9,3.5) if fore else (16.2,8.1,4.)
    paint_primate_segment(c,name+'_upper',A,B,*radii[:2],color,light,shade,parent='torso',upper=True,fore=fore)
    paint_primate_segment(c,name+'_lower',B,D,*radii[1:],color,light,shade,parent=name+'_upper',upper=False,fore=fore)
    if fore:
        draw_digits(c,name+'_digits',D,yaw,side,True,direction_degrees(B,D)-90.,far,max(p.alert,p.strike))
    else:
        E=P(e)
        paint_primate_segment(c,name+'_tarsus',D,E,4.,4.6,color,light,shade,parent=name+'_lower',upper=False,fore=False)
        draw_digits(c,name+'_digits',E,yaw,side,False,0.,far,0.)


def tail_geometry(p):
    """A constant-length flexible axial chain in lateral/down/forward space.

    The root follows the pelvis. A traveling bend with progressively larger
    excursions toward the tip provides secondary motion without a new rig.
    """
    hip, _, _ = anchors(p)
    points = [(hip[0], hip[1]+2., hip[2]-12.)]
    rest = (25.,34.,28.,15.,1.,-12.,-25.,-37.,-44.,-36.)
    for j, (length, base) in enumerate(zip(TAIL_LENGTHS, rest, strict=True)):
        u = j/(len(TAIL_LENGTHS)-1)
        wave = math.tau*p.cycle - 2.8*u
        elev = base + (4.+14.*p.stride)*u*math.sin(wave)
        elev += (18.*p.load-26.*p.strike+12.*p.hurt-12.*p.alert)*(.2+.8*u)
        azimuth = (12.+68.*u**1.35) + (5.+20.*p.stride)*u*math.sin(wave+.9)
        azimuth += (14.*p.load-18.*p.strike)*u
        # A dying animal relaxes its tail along the floor, without shrinking.
        elev = elev*(1-p.dead) + (-4.-9.*u)*p.dead
        azimuth = azimuth*(1-p.dead) + (15.+15.*u)*p.dead
        a, b = math.radians(elev), math.radians(azimuth)
        x,y,z = points[-1]
        horiz = length*math.cos(a)
        points.append((x+horiz*math.sin(b), y+length*math.sin(a), z-horiz*math.cos(b)))
    return points


def draw_tail(c,p,yaw,P):
    pts = [P(q) for q in tail_geometry(p)]
    root = pts[0]
    rel = [sub(q,root) for q in pts]
    # A smooth continuous contour, reusing the renderer's tube geometry
    # instead of a row of visible segment joints.
    mid = catmull_rom_path(rel,closed=False,steps=5)
    widths = [.24+4.6*(1-i/(len(mid)-1))**1.55 for i in range(len(mid))]
    sign = 1 if yaw>=0 else -1
    with c.part('tail',at=root,parent='torso',key=('tail',sign,tuple(rel))):
        if not c.cached:
            c.poly(tube_outline(mid,widths),SKIN,INK,.9)
            c.poly(tube_outline(mid,widths,-sign,-sign*.27),LIGHT,None)
            c.poly(tube_outline(mid,widths,sign*.32,sign),DARK,None)


def draw_spine(c,name,A,V,width,parent):
    """The same tapered, shaded thorn raster for the back and crown."""
    length=math.dist(A,V)
    L=max(4.,round(length/2)*2.)
    angle=direction_degrees(A,V)-90.
    w=round(width,3)
    with c.part(name,at=A,degrees=angle,scale_y=max(.1,length/L),parent=parent,key=('spine',L,w)):
        if not c.cached:
            curve(c,[(-w,-3),(w,-3),(w*.72,L*.43),(0,L),(-w*.42,L*.59),(-w*.84,L*.16)],SPINE,INK,1.3)
            curve(c,[(-w*.65,0),(0,L*.13),(0,L*.88),(-w*.35,L*.58)],SPINE_LIGHT,None)
            line(c,[(w*.42,0),(w*.27,L*.46),(0,L*.86)],SPINE_DARK,.9)


def draw_spines(c,p,yaw,P):
    hip,sh,_=anchors(p)
    # Erect spines follow the dorsal surface of the bent spine.
    for j in reversed(range(7)):
        u=j/6
        x,y,z=lerp_tuple(sh,hip,u)
        base=(x,y-4,z-(17.-4*u))
        size=(23.,27.,25.,21.,17.,12.,8.)[j]
        erect=.8+.23*max(p.alert,p.load)+.13*p.strike
        sweep=math.sin(math.tau*p.cycle-j*.55)*.6
        tip=(0.,base[1]-size*erect*(.67+.1*u),base[2]-size*(.74+.08*u)+sweep)
        width=(6.6-2.7*u)*(.38+.62*abs(math.sin(math.radians(yaw))))
        draw_spine(c,f'spine_{j}',P(base),P(tip),width,'torso')


def crown_geometry(p,yaw):
    """Four spines on the sagittal crest, in the pitching skull's frame."""
    at,pitch=head_landmarks(p,yaw)
    sn=math.sin(math.radians(yaw))
    erect=.87+.18*max(p.alert,p.load)+.10*p.strike
    # From the nape up across the skull, with the longest spine on the crown.
    specs=((-19.,-8.,-13.,-9.,4.4),(-16.,-19.,-15.,-14.,4.8),
           (-8.,-25.,-10.,-20.,5.2),(4.,-25.,-5.,-17.,4.7))
    def H(z,y):return add(at,rotate_point((z*sn,y),pitch))
    return [(H(z,y),H(z+dz*erect,y+dy*erect),w*(.46+.54*abs(sn)))
            for z,y,dz,dy,w in specs]


def draw_crown(c,p,yaw):
    for j,(a,b,w) in enumerate(crown_geometry(p,yaw)):
        draw_spine(c,f'crown_spine_{j}',a,b,w,'head')


def draw_torso(c,p,yaw,P):
    hip,sh,_=anchors(p); A,B=P(hip),P(sh)
    L=45.; angle=direction_degrees(B,A)-90.
    sn=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    w=math.hypot(21*co,16*sn); chest=math.hypot(24*co,19*sn)
    shift=sn*5.
    with c.part('torso',at=A,degrees=angle,scale_y=math.dist(A,B)/L,key=('torso',yaw)):
        if not c.cached:
            curve(c,[(-w,4),(-w-1,-9),(-w*.7,-24),(-chest,-36),(-chest*.91,-43),(-chest*.43,-50),(chest*.4,-50),(chest,-43),(chest*.93,-29),(w*.53,-15),(w*.92,-4),(w*.68,9),(0,12)],SKIN,INK,1.9)
            curve(c,[(-chest*.78,-37),(-chest*.61,-45),(-chest*.28,-47),(chest*.21,-46),(chest*.54,-42),(chest*.19,-38),(-chest*.24,-35),(-chest*.6,-26)],LIGHT,None)
            curve(c,[(chest*.83,-34),(w*.63,-15),(w*.79,-3),(w*.42,7),(-w*.33,8),(-w*.16,2),(w*.18,-9),(w*.33,-25)],DARK,None)
            # Narrow ventral scales and rib grooves read as anatomy, not armor.
            bw=chest*(.56-.12*abs(sn))
            curve(c,[(shift-bw,-40),(shift-bw*.68,-46),(shift+bw*.65,-45),(shift+bw,-35),(shift+bw*.63,-21),(shift+bw*.35,-5),(shift,-1),(shift-bw*.62,-11),(shift-bw*.78,-24)],BELLY,None)
            for k in range(5):
                y=-34+6.2*k; r=bw*(.92-.12*k)
                line(c,[(shift-r,y-2),(shift,y+1.2),(shift+r,y-2)],BELLY_DARK,1.05)
            for k,(x,y) in enumerate([(-.78,-41),(-.66,-27),(-.82,-13),(-.59,0),(.8,-40),(.72,-23),(.62,-10)]):
                x*=chest
                line(c,[(x-2,y),(x,y+1.7),(x+2,y)],DARK,.9)
                line(c,[(x-1.5,y-1),(x+.8,y-1.3)],LIGHT,.65)


def head_landmarks(p,yaw):
    _,sh,h=anchors(p)
    P,_=yaw_camera(yaw,CX,depth_to_y=.06)
    head=P(h)
    # The head pitches toward its target rather than scaling the whole actor.
    pitch=math.sin(math.radians(yaw))*(5+14*p.strike-13*p.alert-9*p.hurt+34*p.dead)
    return head,pitch


def draw_head(c,p,yaw):
    at,pitch=head_landmarks(p,yaw)
    sn=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    f=1 if yaw>=0 else -1; q=abs(sn)
    w=math.hypot(23*co,20*sn); muzzle=10*q; mx=13*q; gape=round(p.gape*8)/8; blink=round(p.blink*8)/8
    def X(x,y):return (f*x,y)
    def shape(pts,col,edge=INK,width=1.3):curve(c,[X(x,y) for x,y in pts],col,edge,width)
    def stroke(pts,col,width=1.):line(c,[X(x,y) for x,y in pts],col,width)
    def oval(x,y,rx,ry,col,edge=None,width=1.,angle=0.):c.oval(X(x,y),rx,ry,col,edge,width,angle*f)
    # The jaw opens about a hinge in the profile, but drops straight down
    # when viewed from the front. The mouth cavity bridges the two parts.
    jaw_x=-w*.49*q
    jaw_angle=f*34*gape*q
    jaw_origin=(f*jaw_x,8.+10*gape*(1-q))
    ja=add(at,rotate_point(jaw_origin,pitch))
    jaw_profile=[(-3,-4),(w*.52,-3),(w*.95+muzzle,-1),(w*.98+muzzle,3),(w*.72+muzzle,9),(w*.38,13),(0,10),(-5,5)]
    jaw_front=[(-w*.56,-4),(-w*.25,-5),(w*.25,-5),(w*.56,-4),(w*.53,5),(w*.23,10),(-w*.23,10),(-w*.53,5)]
    jaw_outline=[lerp_tuple(a,b,q) for a,b in zip(jaw_front,jaw_profile)]
    # Place a dark, soft-edged interior behind the exposed teeth and jaw.
    # Its lower rim is transformed by the very same jaw placement.
    rim=[(f*x,y) for x,y in jaw_outline[:4]]
    lower=[add(jaw_origin,rotate_point(pt,jaw_angle)) for pt in rim]
    upper=[(f*(-w*.49),7),(f*(w*.69+muzzle),6.5)]
    with c.part('mouth',at=at,degrees=pitch,parent='head',key=('mouth',yaw,gape)):
        if not c.cached:
            if q>.15:
                c.poly([upper[0],upper[1]]+lower[::-1],MOUTH,None)
            else:
                c.poly([(-w*.56,6),(w*.56,6),(w*.56,11+10*gape),(-w*.56,11+10*gape)],MOUTH,None)
    with c.part('jaw',at=ja,degrees=pitch+jaw_angle,parent='head',key=('jaw',yaw)):
        if not c.cached:
            shape(jaw_outline,DARK,INK,1.45)
            belly_front=[(-w*.39,1),(w*.38,1),(w*.43,4),(w*.18,8),(-w*.21,8)]
            belly_side=[(0,1),(w*.4,3),(w*.95+muzzle,2),(w*.72+muzzle,8),(w*.30,10)]
            shape([lerp_tuple(a,b,q) for a,b in zip(belly_front,belly_side)],BELLY,None)
            stroke([lerp_tuple(a,b,q) for a,b in zip([(-w*.50,-2),(0,-2),(w*.5,-2)],[(w*.40,0),(w*.73+muzzle,-.8),(w*.96+muzzle,1)])],GUM,1.25)
    with c.part('head',at=at,degrees=pitch,parent='torso',key=('head',yaw,blink)):
        if not c.cached:
            # The skull has a rounded forehead, inward sloping cheek and a
            # projecting, blunt snout. Neither a dog muzzle nor a dragon horn.
            profile=[(-w,-4),(-w*.90,-16),(-w*.48,-25),(w*.21,-26),(w*.78,-19),(w*.95,-10),(w+muzzle*.58,-4),(w*.85+muzzle,4),(w*.59+muzzle,9),(w*.20,11),(-w*.29,15),(-w*.82,10)]
            front=[(-w,-4),(-w*.89,-17),(-w*.55,-25),(0,-28),(w*.55,-25),(w*.89,-17),(w,-4),(w*.80,4),(w*.48,9),(0,11),(-w*.48,9),(-w*.80,4)]
            shape([lerp_tuple(a,b,q) for a,b in zip(front,profile)],SKIN,INK,1.8)
            shape([(-w*.8,-12),(-w*.45,-23),(w*.13,-23),(w*.65,-16),(w*.4,-13),(-w*.06,-13),(-w*.44,-7)],LIGHT,None)
            shape([(-w*.78,0),(-w*.55,6),(-w*.18,10),(w*.20,8),(w*.25,4),(-w*.1,1)],DARK,None)
            shape([(mx-11,2),(mx-6,-4),(mx+7,-4),(w*.68+muzzle,1),(w*.52+muzzle,6),(mx,6)],BELLY,None)
            # Beady, slightly raised black eyes. Keep the highlights small
            # and the socket rim narrow so the eyes do not dominate the skull.
            front=abs(co)
            near_x=9*q-11.5*front
            far_x=9*q+11.5*front
            eyes=[(near_x,-10+1.5*q,5.1,5.5)]
            visible=smoothstep(max(0.,min(1.,(front-.30)/.52)))
            if visible>.06:
                eyes.insert(0,(far_x,-10-1.5*q,5.0*visible,5.4*(.64+.36*visible)))
            for x,y,rx,ry in eyes:
                ratio=min(1.,rx/5.)
                oval(x,y,rx+1.05*ratio,ry+1.15*ratio,EYE_SOCKET,INK,.65)
                if blink>=.99:
                    stroke([(x-rx,y),(x,y+.8*ratio),(x+rx,y-.25)],INK,1.0*ratio)
                else:
                    h=ry*(1-.88*blink)
                    oval(x,y+.35*blink,rx,h,EYE,INK,.55)
                    oval(x+rx*.22,y+h*.32,rx*.36,h*.30,EYE_REFLECT)
                    oval(x-rx*.25,y-h*.29,rx*.23,h*.24,EYE_LIGHT)
            for x in ((mx-4,mx+3) if q<.67 else (w*.65+muzzle,)):
                oval(x,2.,1.7,1.0,INK,None,angle=-17)
            # Mouth interior begins at the upper rim; two upper fangs are
            # painted on the skull and remain fixed when the jaw rotates.
            mouth_center=mx*.72+q*3
            shape([(-w*.53,7),(mouth_center-5,7),(w*.70+muzzle,5.5),(w*.77+muzzle,8),(mouth_center+2,11),(mouth_center-7,12),(-w*.4,11)],MOUTH,None)
            fangs=[mouth_center-5.5,mouth_center+5.5*(1-.35*q)]
            for j,x in enumerate(fangs):
                c.poly([X(x-1.8,8.),X(x+1.8,7.8),X(x+1.,12.),X(x-.6,16.-j*1.5),X(x-1.5,11.)],TOOTH,INK,.65)
            for x,y in [(-w*.61,-11),(-w*.69,-2),(-w*.43,3),(w*.53,-14)]:
                stroke([(x-2,y),(x,y+1),(x+2,y)],SCALE,.85)


def view_frame(p,yaw):
    P,depth=yaw_camera(yaw,CX,depth_to_y=.06)
    c=PartScene(sys.modules[__name__],subpixel=True)
    hip,sh,_=anchors(p)
    far,near=sorted((-1,1),key=lambda s:depth((s*15.,sh[1],sh[2])))
    shaded=abs(yaw)>22.
    draw_tail(c,p,yaw,P)
    draw_spines(c,p,yaw,P)
    draw_limb(c,p,far,False,yaw,P,shaded)
    if shaded:draw_limb(c,p,far,True,yaw,P,True)
    draw_torso(c,p,yaw,P)
    draw_limb(c,p,near,False,yaw,P,False)
    if not shaded:draw_limb(c,p,far,True,yaw,P,False)
    draw_limb(c,p,near,True,yaw,P,False)
    draw_crown(c,p,yaw)
    draw_head(c,p,yaw)
    if p.dead:c.align_ground(GROUND+1,weight=smoothstep(p.dead))
    im=c.finish()
    return rigdoc.faded_canvas(im,max(0.,p.opacity)) if p.opacity<.999 else im


def _render_frame(row,i,n):
    alternate=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if alternate else i] if row=='turnaround' else (-SIDE_YAW if alternate else SIDE_YAW)
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'head':'torso','jaw':'head','mouth':'head','tail':'torso',
               **{f'spine_{i}':'torso' for i in range(7)},
               **{f'crown_spine_{i}':'head' for i in range(CROWN_SPINES)}}
for side in ('left','right'):
    for limb in ('arm','leg'):
        name=f'{side}_{limb}'
        TRACK_PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper'})
        if limb=='leg':
            TRACK_PARENTS.update({name+'_tarsus':name+'_lower',name+'_digits':name+'_tarsus'})
        else: TRACK_PARENTS[name+'_digits']=name+'_lower'


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
