"""Geppetto's three site instances, with a shared projected construction rig.

Requires the articulated Subclause renderer: reuse its head surface, work
boots, IK plane adapter, limb parts and publication vocabulary. Role-specific
objects have fixed physical grips and never swap hands at a yaw boundary.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import unfinished_subclause as S
from . import _picture_palace_kit as M
from ...authoring.rig import add, rotate_point as rot, frame_phase as phase, smooth_track as track
from ...authoring.part_scene import PartScene
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...chargen.geometry import Loft, RingKey, View, hull, wrap180, add3, sub3, scale3, norm3, cross3
from ...core.measure import body_metrics_for_box

FRAME_SIZE = S.FRAME_SIZE
CX, GROUND = S.CX, S.GROUND
BODY_BOX = S.BODY_BOX
SIDE_YAW = S.SIDE_YAW
TURN_YAWS = S.TURN_YAWS
BASE_ROWS = S.BASE_ROWS
MIRROR_OF = S.MIRROR_OF
ROWS = S.ROWS
LOOPS = S.LOOPS
INK = S.INK
PLUM, PLUM_DARK, PLUM_LIGHT = '#694568', '#453047', '#9b7093'
MAGENTA, MAGENTA_DARK = '#b94979', '#813653'
GOLD, GOLD_LIGHT, GOLD_DARK = '#d9a34e', '#ffdb89', '#9b6637'
BLUE, BLUE_DARK, BLUE_LIGHT = '#6e9cb8', '#41647f', '#c9e4e8'
CREAM, CREAM_SHADE, CREAM_LIGHT = S.CREAM, S.CREAM_SHADE, S.CREAM_LIGHT
STEEL, STEEL_HI = S.STEEL, S.STEEL_HI
COAT = Loft([RingKey(-30,7,6,6),RingKey(-25,14.5,9,8.5),
             RingKey(-15,14,9,8.5),RingKey(-5,15.5,10,10),
             RingKey(5,17,10,10)],shape_preserving=True)

@dataclass(frozen=True)
class Role:
    name: str
    hat: str
    hat_shade: str
    hat_light: str
    description: str

ROLES = {
    'planner': Role('Planner',PLUM,PLUM_DARK,PLUM_LIGHT,'Studies and revises a folded blueprint.'),
    'builder': Role('Builder',S.HAT,S.HAT_DARK,S.HAT_HI,'Fits a steel bracket with a small hammer.'),
    'tester': Role('Tester',CREAM,CREAM_SHADE,CREAM_LIGHT,'Checks local world properties with a wired diagnostic probe.'),
}


def _gear_margin(a0,y0,da,dy):
    def margin(a,y):
        u=wrap180(a-a0)/da; v=(y-y0)/dy
        theta=math.atan2(v,u)
        return .76+.24*abs(math.cos(4*theta))**4-math.hypot(u,v)
    return margin


def _eyes(c,view,openness):
    if openness<=.02:return
    for a in (-28.,28.):
        h=3.1*openness
        S._mark(c,view,S.HEAD,a,.3,12.8,h+.55,GOLD_DARK)
        S._mark(c,view,S.HEAD,a,.3,10.2,h,GOLD)
        if h>.8:S._mark(c,view,S.HEAD,a-1.,-.2,5,h*.65,GOLD_LIGHT)


def _ear(c,view,side):
    def ring(x,r):
        return [view.project((side*x,1.4+r*math.sin(i*math.tau/36),-2.5+r*math.cos(i*math.tau/36))) for i in range(36)]
    c.poly(hull(ring(11.2,4.7)+ring(14,4.7)),PLUM_DARK,INK,1.)
    if view.depth((side,0,0))>0:
        c.poly(ring(14,4.7),GOLD,INK,.9)
        c.poly(ring(14.1,3.3),PLUM,None)
        c.poly(ring(14.2,2.1),PLUM_DARK,None)
        c.poly(ring(14.3,1.05),GOLD_LIGHT,None)


def _helmet(c,view,role):
    r=ROLES[role]
    # Work helmet with Geppetto's broad brim, magenta band and gear badge.
    def brim(y):
        return [view.project((15.8*math.sin(a),y,(17.8 if math.cos(a)>0 else 15.2)*math.cos(a)))
                for a in (i*math.tau/48 for i in range(48))]
    c.poly(hull(brim(-7.6)+brim(-5.6)),PLUM_DARK,INK,1.)
    c.poly(brim(-7.6),r.hat,INK,.8)
    S._patch(c,view,S.HELMET,S.HELMET.top,S.HELMET.bottom,r.hat,edge=INK,w=1.1)
    S._patch(c,view,S.HELMET,-17.4,-8,r.hat_light,lambda a,y:13.-abs(wrap180(a)))
    S._patch(c,view,S.HELMET,-10.6,-7,MAGENTA_DARK)
    S._patch(c,view,S.HELMET,-10.2,-8,MAGENTA)
    S._patch(c,view,S.HELMET,-15,-7,GOLD,_gear_margin(0,-11.5,19,3.5))
    S._mark(c,view,S.HELMET,0,-11.5,6.5,1.25,PLUM_DARK)


def _coat(c,view,role):
    S._patch(c,view,S.TORSO,S.TORSO.top,S.TORSO.bottom,PLUM_DARK,edge=INK,w=1.1)
    # Split, long cream coat rather than Clause's poncho. Work aprons and
    # utility pockets vary by assignment but share the same physical body.
    def hem(a):return 3.2-3.2*math.cos(math.radians(a))
    def coat(a,y):return min(hem(a)-y,abs(wrap180(a))-14.-max(0.,y+11.)*.9)
    S._patch(c,view,COAT,COAT.top,COAT.bottom,CREAM,coat,INK,1.)
    S._patch(c,view,COAT,-25,5,CREAM_SHADE,lambda a,y:min(coat(a,y),abs(wrap180(a))-99.))
    for side in (-1,1):
        S._patch(c,view,COAT,-26,3,MAGENTA_DARK,lambda a,y:min(coat(a,y),2.2-abs(wrap180(a-side*(16.+max(0.,y+11.)*.9)))))
        S._patch(c,view,COAT,-9,3,MAGENTA,lambda a,y:min(coat(a,y),2.2-abs(y-hem(a)+1.6)))
    S._patch(c,view,COAT,-29,-23,MAGENTA,lambda a,y:72.-abs(wrap180(a)))
    S._patch(c,view,COAT,-27,-20,MAGENTA_DARK,lambda a,y:min(9.-abs(wrap180(a-22.)),y+27.,-20.-y))
    if role=='builder':
        # Short leather work apron and reflective horizontal strip.
        def apron(a,y):return min(48.-abs(wrap180(a)),y+17.,2.-y)
        S._patch(c,view,COAT,-17,2,'#9b7153',apron,INK,.8)
        S._patch(c,view,COAT,-9,-6,GOLD,lambda a,y:min(apron(a,y),1.2-abs(y+7.5)))
    else:
        for a in (-47,47):
            S._patch(c,view,COAT,-12,-4,CREAM_SHADE,lambda b,y:min(13.-abs(wrap180(b-a)),y+12.,-4.-y),INK,.6)
            S._patch(c,view,COAT,-12,-10,CREAM_LIGHT,lambda b,y:12.-abs(wrap180(b-a)))
    S._patch(c,view,COAT,-24,-16,GOLD,_gear_margin(-36,-20,13,3.6))
    S._mark(c,view,COAT,-36,-20,4.5,1.15,PLUM_DARK)


def _mix(a,b,t):return add3(scale3(a,1-t),scale3(b,t))

@dataclass(frozen=True)
class Pose:
    work: float=0.
    gesture: float=0.
    weight: float=0.
    lean: float=0.
    tilt: float=0.
    head_yaw: float=0.
    head_pitch: float=0.
    eye: float=1.
    sit: float=0.


def pose(role,row,i,n):
    t=phase(i,n,row in LOOPS)
    def k(*keys):return track(t,keys)
    if row=='idle':
        blink=k((0,1),(.82,1),(.87,.08),(.93,1),(1,1))
        if role=='planner':
            w=k((0,0),(.16,1),(.68,1),(.92,0),(1,0))
            g=k((0,0),(.28,0),(.43,1),(.63,0),(1,0))
            return Pose(w,g,1.8*w,1.8*w,5*w,-9*g,18*w,blink)
        if role=='builder':
            # Two distinct lift / strike / recover cycles, with a held workpiece.
            w=k((0,0),(.14,1),(.24,1),(.32,0),(.46,0),(.61,1),(.71,1),(.79,0),(1,0))
            return Pose(w,0,-1.5*w,1.3*(1-w),-5*w,5*w,10*(1-w),blink)
        w=k((0,0),(.2,0),(.38,1),(.72,1),(.92,0),(1,0))
        return Pose(w,0,1.8*w,2*w,4*w,-8*w,12*(1-w),blink)
    if row=='talk':
        g=k((0,0),(.18,1),(.42,.4),(.64,.9),(.9,0),(1,0))
        nod=k((0,0),(.28,1),(.48,0),(1,0))
        return Pose(.2,g,-1.4*g,-g,-4*g,5*g,7*nod,1-.15*nod)
    if row=='hit':
        g=k((0,0),(.25,1),(1,0))
        return Pose(.35*g,g,-1.8*g,-3*g,-13*g,9*g,-7*g,1-.85*g)
    if row=='death':
        s=k((0,0),(.42,.55),(.8,1),(1,1))
        return Pose(0,0,2.5*s,-3*s,20*s,0,13*s,max(0.,1-1.6*t),s)
    return Pose()


def _prism(c,view,points,fill,edge=INK,w=.8):
    c.poly(hull(view.project(p) for p in points),fill,edge,w)


def _plan(c,view,u,v):
    # Both grips are on the bottom corners of a rigid folded blueprint.
    normal=norm3(cross3(u,v))
    def p(x,y,z=0):return view.project(add3(add3(scale3(u,x),scale3(v,y)),scale3(normal,z)))
    def rect(x0,y0,x1,y1,fill,edge=None,z=0):
        c.poly([p(x0,y0,z),p(x1,y0,z),p(x1,y1,z),p(x0,y1,z)],fill,edge,.8)
    c.poly(hull(p(x,y,z) for x in (-13,13) for y in (0,19) for z in (-.8,.8)),BLUE_DARK,INK,.9)
    rect(-13,0,13,19,BLUE,INK)
    rect(-11,2,11,17,BLUE_DARK,None)
    # Blueprint ink on translucent drafting film remains visible from either
    # side, while the two rolled margins are actual projected paper edges.
    for a,b in [((-8,4),(-8,15)),((-8,15),(8,15)),((8,15),(8,4)),((8,4),(-8,4)),
                ((-1,4),(-1,10)),((-1,10),(8,10)),((-8,7),(-4,7)),((3,10),(3,15))]:
        c.line([p(*a),p(*b)],BLUE_LIGHT,.8)
    c.line([p(0,1),p(0,18)],'#a1c3d2',.65)
    for x in (-13,13):
        c.line([p(x,0),p(x,19)],INK,2.8)
        c.line([p(x,0),p(x,19)],BLUE_LIGHT,1.6)


def _bracket(c,view):
    # A small steel angle joint; palm supports its underside, not its top.
    def box(x0,y0,z0,x1,y1,z1,color):
        _prism(c,view,[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)],color)
    box(-6,-3,-4,6,0,4,STEEL)
    box(-6,-10,-4,-3,-3,4,STEEL_HI)
    for z in (-2.5,2.5):
        p=view.project((3,-3.2,z));c.disk(p,1.15,PLUM_DARK,INK,.45)
    c.line([view.project((-3,-3,4.1)),view.project((6,-3,4.1))],STEEL_HI,.9)


def _hammer(c,view,axis):
    # Handle and cross-peen head share one local coordinate frame.
    cross=norm3(cross3(axis,(0.,0.,1.)))
    depth=norm3(cross3(axis,cross))
    def p(s,x=0,z=0):return add3(add3(scale3(axis,s),scale3(cross,x)),scale3(depth,z))
    c.line([view.project(p(-5)),view.project(p(12))],INK,3.8)
    c.line([view.project(p(-5)),view.project(p(12))],GOLD_DARK,2.5)
    c.line([view.project(p(-5)),view.project(p(3))],PLUM_DARK,3.)
    _prism(c,view,[p(s,x,z) for s in (10,15) for x in (-6,6) for z in (-2.6,2.6)],STEEL)
    _prism(c,view,[p(s,x,z) for s in (9.5,15.5) for x in (-6,-3.5) for z in (-3.1,3.1)],STEEL_HI)
    c.line([view.project(p(10.1,-3,2.7)),view.project(p(10.1,5.6,2.7))],STEEL_HI,.9)


def _meter(c,view,work):
    # Outward-facing crew readout on a rigid diagnostic instrument.
    def p(x,y,z):return view.project((x,y,z))
    _prism(c,view,[(x,y,z) for x in (-7,7) for y in (-12,2) for z in (-4,4)],PLUM_DARK)
    c.poly([p(-7,-12,4),p(7,-12,4),p(7,2,4),p(-7,2,4)],PLUM,INK,.8)
    c.poly([p(-5,-10,4.1),p(5,-10,4.1),p(5,-3,4.1),p(-5,-3,4.1)],'#243b43',INK,.7)
    c.line([p(-4,-6,4.2),p(-2,-6,4.2),p(0,-8+2*work,4.2),p(2,-5,4.2),p(4,-5,4.2)],'#9ed3b7',.85)
    c.disk(p(4,-.5,4.2),1.15,GOLD_LIGHT if work>.45 else GOLD_DARK,INK,.45)
    c.line([p(-4,-12,0),p(-4,-17,0)],INK,2.2)
    c.disk(p(-4,-17,0),1.4,GOLD,INK,.6)


def _probe(c,view,axis):
    def p(s):return view.project(scale3(axis,s))
    c.line([p(-5),p(8)],INK,4.4)
    c.line([p(-5),p(5)],PLUM,3.2)
    c.line([p(5),p(11)],STEEL_HI,1.7)
    c.disk(p(11),1.6,GOLD_LIGHT,INK,.6)


def _frame(role):
    name='unfinished_geppetto_'+role
    module=SimpleNamespace(TARGET_NAME=name,FRAME_SIZE=FRAME_SIZE,GROUND=GROUND)
    def render_frame(row,i,n):
        left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
        yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (-SIDE_YAW if left else SIDE_YAW)
        view=View(name,yaw,name,pitch=0.)
        q=pose(role,row,i,n); tilt=q.tilt*view.s
        shift=(q.weight,0.,q.lean)
        root=add((CX,119.+15*q.sit),view.project(shift))
        def P(p):return add(root,rot(view.project(p),tilt))
        def L(p):return add(root,view.project(p))
        c=PartScene(module,subpixel=True); yk=round(yaw,3)
        sides=sorted((-1,1),key=lambda s:view.depth((s,0,0)))
        for side in sides:
            label='left' if side>0 else 'right'; hip=(side*6.5,0,0)
            goal=sub3((side*8,GROUND-4.5-root[1],2.5-side*2),shift)
            knee,ankle=S._chain(hip,goal,(13.7,13.7),(side*.15,0,1))
            a,b,d=map(L,(hip,knee,ankle))
            S._segment(c,label+'_thigh',a,b,3.7,PLUM_DARK)
            S._joint(c,label+'_knee',b,3.2)
            S._segment(c,label+'_shin',b,d,3.3,PLUM_DARK)
            with c.part(label+'_boot',at=d,key=('boot',yk)):S._boot(c,view)
        arms={}
        def solve(side,target):
            shoulder=(side*12.8,-25.5,0.)
            elbow,hand=S._chain(shoulder,target,(13.5,14.),(side*.95,1.,-.55))
            arms[side]=(shoulder,elbow,hand)
            return hand
        if role=='planner':
            # The bottom edge rotates and both hands are constrained to its ends.
            u=norm3((1.,.10*q.gesture,.20+.18*q.gesture))
            v=norm3(sub3((0.,-1.,-.40-.25*q.work),scale3(u,sum(a*b for a,b in zip(u,(0.,-1.,-.40-.25*q.work))))))
            center=(0.,-10.-3*q.work,15.+q.gesture)
            left_hand=solve(1,add3(center,scale3(u,12)))
            right=solve(-1,sub3(center,scale3(u,12)))
            center=_mix(left_hand,right,.5);u=norm3(sub3(left_hand,right))
            v=norm3(sub3(v,scale3(u,sum(a*b for a,b in zip(u,v)))))
            grips={1:u,-1:u}
        elif role=='builder':
            left_hand=solve(1,(8.,-10.-q.gesture*2,16.))
            # Strike position is defined by the workpiece, not a screen point.
            axis=norm3((.88,.32,.14))
            strike=sub3(add3(left_hand,(-2.,-11.,0.)),scale3(axis,12.5))
            raised=(-9.,-21.,25.)
            right=solve(-1,_mix(strike,raised,max(q.work,.7*q.gesture)))
            axis=norm3(_mix(axis,(.2,-.79,.58),max(q.work,.7*q.gesture)))
            grips={1:(1,0,0),-1:axis}
        else:
            left_hand=solve(1,(7.,-13.-3*q.gesture,17.))
            right=solve(-1,(-10.-3*q.work,-13.+7*q.work-8*q.gesture,16.+3*q.work))
            axis=norm3(_mix((.32,-.55,.7),(.04,.85,.52),q.work))
            grips={1:(0,1,0),-1:axis}
        def draw_arm(side):
            label='left' if side>0 else 'right';a,b,d=map(P,arms[side])
            S._joint(c,label+'_shoulder',a,3.7)
            S._segment(c,label+'_upper_arm',a,b,3.2,PLUM)
            S._joint(c,label+'_elbow',b,2.8)
            S._segment(c,label+'_forearm',b,d,2.7,PLUM_DARK)
        draw_arm(sides[0])
        with c.part('torso',at=root,degrees=tilt,key=('torso',yk)):_coat(c,view,role)
        with c.part('neck',at=P((0,-32,0)),degrees=tilt,key=('neck',)):
            c.oval((0,0),5.5,4.8,PLUM_DARK,INK,1.)
            c.line([(-3,-1),(3,-1)],PLUM_LIGHT,1.)
        hv=View(name+'_head',yaw+round(q.head_yaw/3)*3,name,pitch=round(q.head_pitch/3)*3)
        hk=(hv.yaw,hv.pitch);ha=P((0,-43.5,0));hd=tilt+q.head_pitch*.25*view.s
        hs=sorted((-1,1),key=lambda s:hv.depth((s,0,0)))
        def ear(side):
            label='left' if side>0 else 'right'
            with c.part('ear_'+label,at=ha,degrees=hd,key=('ear',side,hk)):_ear(c,hv,side)
        ear(hs[0])
        with c.part('head',at=ha,degrees=hd,key=('head',hk)):S._head(c,hv)
        with c.part('eyes',at=ha,degrees=hd,key=('eyes',hk,round(q.eye,3))):_eyes(c,hv,q.eye)
        ear(hs[1])
        with c.part('helmet',at=ha,degrees=hd,key=('helmet',hk)):_helmet(c,hv,role)
        draw_arm(sides[1])
        if role=='planner':
            with c.part('blueprint',at=P(center),degrees=tilt,key=('blueprint',yk,u,v)):_plan(c,view,u,v)
        elif role=='builder':
            with c.part('bracket',at=P(left_hand),degrees=tilt,key=('bracket',yk)):_bracket(c,view)
            with c.part('hammer',at=P(right),degrees=tilt,key=('hammer',yk,axis)):_hammer(c,view,axis)
        else:
            # A separate flexible cable part, with both ends fixed to the
            # actual tool sockets. It is not a floating screen-space arc.
            a=add3(left_hand,(0.,2.,-1.)); b=add3(right,scale3(axis,-5.))
            mid=add3(_mix(a,b,.5),(0.,9.,-1.))
            points=[view.project(sub3(p,a)) for p in (a,_mix(a,mid,.55),mid,_mix(mid,b,.55),b)]
            with c.part('cable',at=P(a),degrees=tilt,key=('cable',tuple(points))):c.line(points,INK,1.4)
            with c.part('meter',at=P(left_hand),degrees=tilt,key=('meter',yk,round(q.work,3))):_meter(c,view,q.work)
            with c.part('probe',at=P(right),degrees=tilt,key=('probe',yk,axis)):_probe(c,view,axis)
        for side in sides:
            label='left' if side>0 else 'right';gx,gy=view.project(grips[side]);wrist=tilt+math.degrees(math.atan2(gy,gx))
            with c.part(label+'_hand',at=P(arms[side][-1]),degrees=wrist,key=('grip',)):
                c.oval((0,0),3.3,3.5,PLUM,INK,.9)
                c.oval((-1.4,-1.9),1.9,1.6,PLUM_LIGHT,INK,.6)
                for x in (-.8,.8):c.line([(x,-1.2),(x+.2,1.7)],PLUM_DARK,.65)
        return c.finish(ground_lock=True)
    return render_frame


def _target(role):
    name='unfinished_geppetto_'+role
    metadata=M.machine_metadata('npc_'+name,'Geppetto ('+ROLES[role].name+')','Biped','Small',
        ['agent','geppetto','hard_hat',role], 'A small construction-site instance of Geppetto. '+ROLES[role].description,walks=False)
    metadata['tags']=['townsfolk','unfinished','peaceful','agent']
    metadata['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
    frame=_frame(role);parents=dict(S.TRACK_PARENTS);parents.pop('fins',None)
    for side in ('left','right'):parents[side+'_shoulder']='torso'
    parents.update({'blueprint':'left_hand'} if role=='planner' else {'bracket':'left_hand','hammer':'right_hand'} if role=='builder' else {'meter':'left_hand','probe':'right_hand','cable':'meter'})
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    def render(out_dir:str|Path,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        outputs=build_sheet(target=name,rows=ROWS,render_fn=frame,out_dir=out_dir,frame_size=FRAME_SIZE,
            auto_crop=False,actor_metadata=metadata,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
            pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
            parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=tweens)
        parts=publish_rig_flipbook(name,ROWS,frame,outputs,transform,out_dir,track_parents=parents,tween_rows=tweens)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':metadata}

TARGETS={'unfinished_geppetto_'+role:_target(role) for role in ROLES}
