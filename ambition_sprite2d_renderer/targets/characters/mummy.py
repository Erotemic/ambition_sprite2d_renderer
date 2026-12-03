"""Nile tomb mummy: a linen-wrapped humanoid, not a painted silhouette.

Fixed-length object-space limb IK, a planted shamble, articulated bandage
ends and a complete grab timeline. The turn presents the same anatomical
sides and trailing cloth sockets from either direction. Only changing face
and cloth art is sampled; the limbs are reusable local rasters.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (add, sub, vec, rotate_point as rot, lerp,
    lerp_tuple as mix, frame_phase as phase, smoothstep as smooth, smooth_track as track)
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._linen_parts import LINEN, FAR_LINEN, wrapped_profile, wrapped_segment, strip_chain, ribbon
from . import _history_ancient_kit as H

TARGET_NAME = 'mummy'
FRAME_SIZE = (264, 234)
CX, GROUND = 132., 216.
BODY_BOX = (110, 32, 155, 217)
SIDE_YAW = 16.
TURN_YAWS = (164., 146., 128., 110., 90., 70., 52., 34., 16.)
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 700, 150, 800
MOVE_MS = WINDUP_MS+ACTIVE_MS+RECOVERY_MS
BASE_ROWS = [('idle',8,110),('walk',16,75),('turnaround',9,55),('notice',7,80),
             ('windup',14,50),('attack_side',33,50),('hit',7,65),('death',18,80),('death_idle',1,200)]
MIRROR_OF = {name+'~mirrored':name for name,_,_ in BASE_ROWS}
ROWS = BASE_ROWS+[(name+'~mirrored',n,ms) for name,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','death_idle'}
LEGS = (39.,39.)
ARMS = (27.,26.)
WALK = Gait(31.,.70,8.,'smoothstep_sine')
DRAG = Gait(31.,.70,2.,'smoothstep_sine')
HEAD_RIBBON = (12.,12.,11.,10.)
WRIST_RIBBON = (9.,8.,7.)
INK = LINEN.ink
SLIT = '#312c29'
EYE = '#a3f5bd'
EYE_CORE = '#e2ffe8'
GOLD = '#cda354'
GOLD_L = '#f1d58b'
GOLD_D = '#8d602c'
LAPIS = '#3c6384'
TEAL = '#589d96'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    walk: float = 0.
    notice: float = 0.
    load: float = 0.
    grab: float = 0.
    hurt: float = 0.
    collapse: float = 0.
    unwrap: float = 0.
    fade: float = 1.
    elapsed: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        u=ms/WINDUP_MS
        g=smooth((u-.83)/.17)
        return Pose(load=track(u,[(0,0),(.49,1),(1,1)])*(1-g),grab=g,elapsed=ms/MOVE_MS)
    if ms < WINDUP_MS+ACTIVE_MS:
        return Pose(grab=1.,elapsed=ms/MOVE_MS)
    u=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(grab=1.-smooth(u),elapsed=ms/MOVE_MS)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row=='idle': return Pose(cycle=t)
    if row=='walk': return Pose(cycle=t,walk=1.)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(notice=track(t,[(0,0),(.32,1),(.7,.9),(1,0)]),elapsed=t)
    if row in ('windup','attack_side'): return attack_pose(i*50)
    if row=='hit': return Pose(hurt=math.sin(math.pi*t),elapsed=t)
    if row=='death': return Pose(collapse=track(t,[(0,0),(.12,0),(.70,1),(1,1)]),
                                unwrap=smooth((t-.20)/.57),fade=1.-smooth((t-.79)/.21),elapsed=t)
    if row=='death_idle': return Pose(collapse=1.,unwrap=1.,fade=0.,elapsed=1.)
    raise ValueError(row)


def view_projection(yaw):
    # A mostly orthographic character view, with just enough depth elevation
    # to read which foot and shoulder are farther away.
    a=math.radians(yaw);co,si=math.cos(a),math.sin(a)
    return lambda x,z,y:(CX+x*co-z*si,y+.13*(x*si+z*co))


def body_geometry(p):
    cyc=math.tau*p.cycle
    lean=5+3*p.walk+1.5*math.sin(cyc)-20*p.load+22*p.grab-23*p.hurt+65*p.collapse
    hip=(3*p.grab-6*p.hurt+12*p.collapse,0.,GROUND-82+1.1*math.sin(cyc)*(1-p.walk)-.7*p.walk*abs(math.sin(2*cyc))+5*p.grab+50*p.collapse)
    def B(x,z,y):
        xx,yy=rot((x,y),lean)
        return hip[0]+xx,hip[1]+z,hip[2]+yy
    return hip,lean,B


def leg_geometry(side,p):
    _,_,B=body_geometry(p)
    hip=B(0,side*9.,1.)
    gait=WALK if side==1 else DRAG
    dx,lift=gait.foot_offset(p.cycle,0. if side==1 else .5)
    x=-2+side*8+p.walk*dx+(7 if side==1 else -5)*p.grab+(-14 if side==1 else 3)*p.collapse
    goal=(x,side*(10+5*p.collapse),GROUND-8-p.walk*lift-1.5*p.collapse)
    knee,ankle=two_bone_ik_spatial(hip,goal,*LEGS,(1.,side*.08,0.),extension_margin=.18)
    return (hip,knee,ankle),p.walk*lift


def arm_geometry(side,p):
    _,_,B=body_geometry(p)
    shoulder=B(0.,side*17.,-49.)
    cyc=math.tau*p.cycle
    rest=(48.+(1 if side==1 else -2)+1.4*p.walk*math.sin(cyc),side*4.,(7 if side==1 else -6)+2*math.sin(cyc+side)*p.walk)
    raised=(6. if side==1 else -12.,side*5.,-46.)
    grab=(49.,side*4.,10. if side==1 else 6.)
    offset=mix(rest,(37.,side*5.,-7.),p.notice)
    offset=mix(offset,raised,p.load);offset=mix(offset,grab,p.grab)
    offset=mix(offset,(-17. if side==1 else 23.,side*14.,-22.),p.hurt)
    offset=mix(offset,(4.,side*7.,23.),p.collapse)
    goal=tuple(a+b for a,b in zip(shoulder,offset))
    elbow,wrist=two_bone_ik_spatial(shoulder,goal,*ARMS,(-.42,side*.48,1.),extension_margin=.20)
    return shoulder,elbow,wrist


def projected_profile(yaw, rows):
    """Elliptical transverse width; rows carry sagittal and coronal radii."""
    a=math.radians(yaw);co,si=math.cos(a),math.sin(a)
    return [(y,centre*co-math.hypot(rx*co,rz*si),centre*co+math.hypot(rx*co,rz*si))
            for y,centre,rx,rz in rows]


def torso(c,hip,lean,yaw):
    P=view_projection(yaw);co=math.cos(math.radians(yaw))
    with c.part('torso',at=P(*hip),degrees=lean*co,key=('torso',yaw)):
        if not c.cached:
            profile=projected_profile(yaw,[(-63,0,5.5,7),(-59,0,7.5,10),(-55,0,12.,20.),
                (-50,0,13.,23.),(-43,0,12.5,21.),(-33,0,11.,17.),(-22,-.5,9.3,13.),
                (-13,-1,9.8,14.),(-5,-1,12.,17.),(3,-1,10.5,16.),(9,-1,5.,10.)])
            seams=[(-57,2),(-50,-4),(-43,5),(-36,-5),(-28,4),(-21,-4),(-13,5),(-5,-3),(2,3)]
            wrapped_profile(c,profile,seams,stains=(3,6))
            # Distinct overlapping diagonal at the waist; not a belt or skin gap.
            w=math.hypot(11*co,15*math.sin(math.radians(yaw)))
            c.spline_polygon([(-w,-19),(-w+1,-24),(0,-18),(w-1,-13),(w,-8),(0,-14)],LINEN.base,None,0,steps=6)
            c.line([(-w,-19),(0,-13),(w,-8)],LINEN.fold,.95)
            c.line([(-w+1,-23),(0,-17),(w-1,-12)],LINEN.light,1.)


def collar(c,hip,lean,yaw):
    P=view_projection(yaw);a=math.radians(yaw);co,si=math.cos(a),math.sin(a)
    with c.part('collar',at=P(*hip),degrees=lean*co,key=('collar',yaw)):
        if not c.cached:
            w=math.hypot(12*co,21*si);center=4.6*co
            outer=[(-w+1,-52),(-w*.84,-47),(-w*.42,-40),(center,-37),(w*.53,-41),(w*.93,-48),(w,-53)]
            inner=[(w*.42,-56),(center+2,-51),(center-3,-51),(-w*.43,-55)]
            c.spline_polygon(outer+inner,GOLD,INK,1.25,steps=7)
            for k in range(2):
                q=[(lerp(x,center,.14+k*.24),lerp(y,-54,.17+k*.30)) for x,y in outer[1:-1]]
                c.spline_line(q,LAPIS if k==0 else TEAL,2.6,steps=7)
                c.spline_line([(x,y-1.2) for x,y in q],GOLD_L,.75,steps=7)
            for j in range(1,7):
                u=j/7; x=lerp(-w*.64,w*.75,u);y=-42+3.8*math.sin(math.pi*u)
                c.line([(x,y),(x*.9+center*.1,y-3)],GOLD_D,.8)
            c.oval((center,-39.8),2.6,2.2,TEAL,GOLD_D,1.)


def head_art(c,yaw,expression):
    co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));front=abs(si)
    sign=1 if co>=0 else -1
    profile=projected_profile(yaw,[(-23,-1,4,5),(-22,-1,8,9),(-20,-1,11,13),(-16,-1,14,16),(-9,0,15,17),
        (-3,1,15,16),(2,2.5,15,16),(7,1,14.,15),(13,-.5,12,13),(19,0,8,10),(21,0,4.5,6.5)])
    wrapped_profile(c,profile,[(-18,-3),(-12,3),(-6,-3),(1,4),(7,-4),(13,3),(18,-2)],stains=(1,5))
    def Q(x,y):return sign*x,y
    # The opening follows the face plane. In profile it wraps around the
    # brow and nose; when facing forward it spans both eye sockets.
    shift=7.6*abs(co);half=5.6+7.6*front
    pts=[(shift-half,-8.0),(shift-1,-9.2),(shift+half*.75,-8.1),(shift+half,-5.8),
         (shift+half*.79,-1.8),(shift,-2.1),(shift-half*.86,-3.)]
    c.spline_polygon([Q(*p) for p in pts],SLIT,INK,.9,steps=8)
    # Overlapping eyebrow band casts a narrow shadow above the green eyes.
    c.spline_line([Q(shift-half,-8.9),Q(shift,-10.3),Q(shift+half*.83,-9.0)],LINEN.light,1.45,steps=7)
    eyes=[(shift+half*.25,-5.4,2.6,2.05)]
    if front>.44:
        eyes=[(shift-half*.45,-5.4,2.6*min(1.,(front-.27)/.5),2.05),
              (shift+half*.40,-5.4,2.75,2.05)]
    if expression!='dark':
        for x,y,rx,ry in eyes:
            if expression=='alert':rx*=1.15;ry*=1.12
            if expression=='hurt':ry*=.5
            c.oval(Q(x,y),rx+.85,ry+.7,'#487e67',None)
            c.oval(Q(x,y),rx,ry,EYE,None)
            c.oval(Q(x+.25,y-.22),rx*.50,ry*.65,EYE_CORE,None)
    # A loose diagonal cloth crossing the wrapped nose, with the mouth
    # underneath. The small gap opens only when it groans or attacks.
    w=math.hypot(12*co,14*si);off=3.5*abs(co)
    c.spline_polygon([Q(-w+1,0),Q(-w+2,-3),Q(off,0),Q(w-1,2),Q(w,6),Q(off,4),Q(-w+1,2)],LINEN.base,None,0,steps=7)
    c.spline_line([Q(-w+2,-2.1),Q(off,1),Q(w-1,3)],LINEN.light,1.05,steps=6)
    c.spline_line([Q(-w+2,2),Q(off,5),Q(w-1,6.3)],LINEN.fold,1.,steps=6)
    if expression in ('alert','hurt'):
        c.oval(Q(off+2,10.),3.2,2.4,SLIT,LINEN.fold,.85)
        c.spline_line([Q(off-2,12),Q(off+2,13),Q(off+6,11.8)],LINEN.light,1.1,steps=6)


def foot(c,name,ankle,yaw,far,lift,dead):
    palette=FAR_LINEN if far else LINEN
    a=math.radians(yaw);co,si=math.cos(a),math.sin(a);sign=1 if co>=0 else -1
    rear=math.hypot(6*co,6.4*si);toe=math.hypot(12*co,8*si);advance=5.5*abs(co)
    def Q(pts):return [(sign*x,y) for x,y in pts]
    # The sole rests at +7 beneath the solved ankle. Dragged toes get only a
    # small pitch in swing; the support foot remains on the ground plane.
    with c.part(name,at=ankle,degrees=-min(12,lift*1.5)*sign+dead*12*sign,key=('foot',yaw,far)):
        if not c.cached:
            c.spline_polygon(Q([(-rear,-5),(-rear-1,0),(-rear,5),(-rear+2,7),
                (advance+toe-2,7),(advance+toe,4),(advance+toe-2,0),(advance+4,-2),(3,-6)]),palette.base,INK,1.35,steps=8)
            c.spline_polygon(Q([(-rear,2),(-rear+3,1),(0,4),(advance+toe-1,5),(advance+toe-3,6),(-rear+1,6)]),palette.shade,None,0,steps=6)
            for u in (.24,.52,.79):
                x=lerp(-rear+3,advance+toe-3,u)
                c.line(Q([(x-1,-2 if u<.6 else 1),(x+1.8,5.7)]),palette.fold,.9)
                c.line(Q([(x+.4,-1 if u<.6 else 1.5),(x+2.8,4.5)]),palette.light,.75)


def hand(c,name,wrist,angle,side,yaw,far,curl):
    """Wrapped fingers, with a distinct thumb on the anatomical hand."""
    palette=FAR_LINEN if far else LINEN
    # Shape points along local +x, following the solved forearm. This is the
    # gloved/linen surface, not an exposed skeleton hand painted on the wrist.
    thumb=side*(1 if math.cos(math.radians(yaw))>=0 else -1)
    with c.part(name,at=wrist,degrees=angle,key=('hand',thumb,far,curl)):
        if not c.cached:
            c.spline_polygon([(-3,-3),(-1,-4.6),(6,-4.5),(9,-2.8),(9,2.8),(5,5),(-2,4)],palette.base,INK,1.2,steps=7)
            c.line([(-1,-3),(1,0),(0,3.6)],palette.fold,.95)
            # Four slim fingers stagger across the palm. Curl is authored
            # at a few material poses to keep the hand atlas small.
            for j,L in enumerate((8.,10.,10.6,7.4)):
                y=-3.4+j*2.15; tipx=6+L*(1-.31*curl); tipy=y+2+4.1*curl
                pts=[(5.8,y),(7+L*.46,y+.6),(tipx,tipy)]
                c.spline_line(pts,INK,3.25,steps=6)
                c.spline_line(pts,palette.base,2.05,steps=6)
                c.line([(pts[1][0]-.4,pts[1][1]-.6),(pts[1][0]+.55,pts[1][1]+.7)],palette.fold,.75)
            pts=[(1.2,thumb*2.8),(4.3,thumb*6.4),(7.3,thumb*(5.2+curl))]
            c.spline_line(pts,INK,3.6,steps=6);c.spline_line(pts,palette.base,2.3,steps=6)
            c.line([(2,-2),(5,-2)],palette.light,.85)


def attached_ribbon(root,p,yaw,lengths,seed,depth=-.22):
    """Constant-length spatial links, projected from the same side at every yaw.

    The rearward ribbon shortens in front view instead of flipping from
    one shoulder to the other at the midpoint of the turn.
    """
    frontal=abs(math.sin(math.radians(yaw)))
    cyc=math.tau*p.cycle+5*p.elapsed+seed
    P=view_projection(yaw);zero=P(0,0,0)
    points=[root]
    planar=math.sqrt(1-depth*depth)
    for i,length in enumerate(lengths):
        bend=25+9*i+12*frontal+14*p.walk-15*p.grab+14*math.sin(cyc-.74*i)*(.45+.55*p.walk)+35*p.collapse
        x,y=vec(length*planar,180-bend)
        points.append(add(points[-1],sub(P(x,length*depth,y),zero)))
    return points


def draw_leg(c,side,p,yaw,far):
    P=view_projection(yaw);(a,b,d),lift=leg_geometry(side,p)
    a,b,d=map(lambda q:P(*q),(a,b,d));palette=FAR_LINEN if far else LINEN
    name=f'leg_{side:+d}'
    wrapped_segment(c,name+'_lower',b,d,5.8,4.5,palette,length=39,bands=5,variant=side+1)
    foot(c,name+'_foot',d,yaw,far,lift,p.collapse)
    wrapped_segment(c,name+'_upper',a,b,7.9,5.9,palette,length=39,bands=5,variant=side+2)


def draw_arm(c,side,p,yaw,far):
    P=view_projection(yaw);a,b,d=map(lambda q:P(*q),arm_geometry(side,p))
    palette=FAR_LINEN if far else LINEN;name=f'arm_{side:+d}'
    if side==-1:
        points=attached_ribbon(d,p,yaw,WRIST_RIBBON,2.2)
        ribbon(c,'wrist_ribbon',points,4.7,palette)
    wrapped_segment(c,name+'_lower',b,d,5.1,3.7,palette,length=26,bands=4,variant=side+1)
    wrapped_segment(c,name+'_upper',a,b,7.,5.2,palette,length=27,bands=4,variant=side+2)
    angle=math.degrees(math.atan2(d[1]-b[1],d[0]-b[0]))
    hand(c,name+'_hand',d,angle,side,yaw,far,round(max(.20,p.grab,p.hurt*.8,p.collapse*.9)*4)/4)


def loose_linen(c,p,yaw,hip):
    """Detached, falling strips that gather into a heap as the mummy unwinds."""
    if p.unwrap<=0 and p.hurt<=0:return
    co=math.cos(math.radians(yaw));direction=1 if co>=0 else -1
    P=view_projection(yaw)
    center=P(*hip)[0]
    for k in range(8 if p.unwrap else 3):
        u=smooth((p.unwrap-.06*k)/max(.2,1-.06*k)) if p.unwrap else p.hurt
        if u<=0:continue
        if p.unwrap:
            source=(center+direction*(5-4*k),GROUND-98+8*k)
            land=(center+direction*(-23+6*k),GROUND-8-(k%3)*4.)
            pos=mix(source,land,u)
            pos=(pos[0]+direction*9*math.sin(math.pi*u)*math.cos(k*1.8),pos[1])
            angle=lerp(115+16*(k%3),8+14*(k%3),u)
        else:
            pos=(center-direction*(13+7*k+17*u),GROUND-126+7*k+14*u)
            angle=165-10*k
        if direction<0:angle=180-angle
        lengths=(9.+k%3,9.,8.)
        pts=strip_chain(pos,lengths,[angle+(-1)**(k+j)*(20-11*u) for j in range(3)])
        ribbon(c,f'loose_{k}',pts,4.5+(k%3)*.6,LINEN if k%3 else FAR_LINEN)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    if p.fade<=0:return c.finish()
    P=view_projection(yaw);co=math.cos(math.radians(yaw));far=-1 if co>=0 else 1;near=-far
    hip,lean,B=body_geometry(p)
    draw_leg(c,far,p,yaw,True);draw_arm(c,far,p,yaw,True)
    # Both legs attach beneath the pelvis, so the trunk covers their roots.
    draw_leg(c,near,p,yaw,False)
    torso(c,hip,lean,yaw);collar(c,hip,lean,yaw)
    h=P(*B(1.,0.,-77.)); tilt=lean*co+(-7*p.load+6*p.grab-8*p.hurt)*co
    # The knot is attached to the back of the head at all yaw angles.
    knot=P(*B(-11.5,-4.,-75.5))
    ribbon(c,'head_ribbon',attached_ribbon(knot,p,yaw,HEAD_RIBBON,0.),6.1,LINEN)
    expression='dark' if p.collapse>.45 else 'hurt' if p.hurt>.55 else 'alert' if max(p.notice,p.load,p.grab)>.55 else 'rest'
    with c.part('head',at=h,degrees=tilt,key=('head',yaw,expression)):
        if not c.cached:head_art(c,yaw,expression)
    draw_arm(c,near,p,yaw,False)
    if p.notice>.55:
        with c.part('alarm',at=add(h,(16*co,-29)),key='alarm'):
            if not c.cached:
                c.line([(0,-7),(0,-1)],'#c75139',2.4);c.disk((0,3),1.4,'#c75139',None)
    if p.unwrap>0:
        # Collapse first, then let the cloth pull away to a separate heap.
        # Change the alpha of each body raster only during the unwrapping;
        # detached strips remain solid until the final whole-frame fade.
        u=smooth((p.unwrap-.56)/.44)
        if u>=1:c.ops.clear()
        elif u>0:
            c.ops=[replace(d,image=rigdoc.faded_canvas(d.image,1-u),raster_key=None) for d in c.ops]
        c.align_ground(GROUND+1,weight=p.collapse)
    loose_linen(c,p,yaw,hip)
    if p.collapse:c.align_ground(GROUND+1,weight=smooth(p.collapse))
    frame=c.finish()
    return rigdoc.faded_canvas(frame,p.fade) if p.fade<1. else frame


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA = H.enemy_metadata(TARGET_NAME,'Mummy','nile','Biped','Standard','Medium','Walk',['undead','linen','tomb'],
    'A wrapped tomb guardian with a funerary collar, green eyes, a dragging foot and unraveling linen. It raises both arms and brings them down in a grab.')
ACTOR_METADATA['actions']={'default_preset':'mummy_grab'}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'mummy.grab'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'mummy.grab'}]}
TRACK_PARENTS={'head':'torso','collar':'torso'}
for side in (-1,1):
    for limb,end in [('arm','hand'),('leg','foot')]:
        name=f'{limb}_{side:+d}'
        TRACK_PARENTS[name+'_upper']='torso'
        TRACK_PARENTS[name+'_lower']=name+'_upper'
        TRACK_PARENTS[name+'_'+end]=name+'_lower'
for name,count,root in [('head_ribbon',len(HEAD_RIBBON),'head'),('wrist_ribbon',len(WRIST_RIBBON),'arm_-1_hand')]:
    for i in range(count):TRACK_PARENTS[f'{name}_{i}']=f'{name}_{i-1}' if i else root
for k in range(8):
    for i in (1,2):TRACK_PARENTS[f'loose_{k}_{i}']=f'loose_{k}_{i-1}'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','walk','windup','attack_side','hit','death')]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
