"""Squelch: a crouching, moth-eared grotesque after a detail attributed to Bosch.

The reference crop supplies the face, fur, pale arms and speckled, fringed
head lobes. Its lower body is not visible. Here the lobes are pliable
head appendages, not flight wings; the invented hindquarters are primate-like.
Use the existing primate painters, spatial IK and surface gait. All parts
are local rasters with explicit attachment tracks, including the two lobes.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.common_draw import cartoon
from ...authoring import rigdoc
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import (add, sub, rotate_point, lerp_tuple, frame_phase,
                              smooth_track, smoothstep, yaw_camera)
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._primate_family import (RHESUS, AnatomyBrush, curve, line,
                              paint_primate_segment, tint)
from . import _primate_anatomy as anatomy
from . import _art_cast_kit as art
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'squelch'
FRAME_SIZE = (250, 230)
CX, GROUND = 125., 210.
BODY_BOX = (80, 88, 170, 214)
SIDE_YAW = 70.
TURN_YAWS = (-70., -52.5, -35., -17.5, 0., 17.5, 35., 52.5, 70.)
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 350, 125, 450
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
BASE_ROWS = [('idle',16,80),('walk',16,55),('turnaround',9,65),
             ('notice',10,45),('windup',14,25),('attack_side',37,25),
             ('hit',8,45),('transform',20,70),
             ('death',18,55),('death_idle',4,160)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms} for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
TWEENS = FACING.tween_rows([r for r,_,_ in BASE_ROWS if r != 'turnaround'])
LOOPS = {'idle','walk','death_idle'}

INK = '#392d27'
FUR = '#96684b'; FUR_DARK = '#67432f'; FUR_LIGHT = '#bb9069'
SKIN = '#c8a48b'; SKIN_DARK = '#96715d'; SKIN_LIGHT = '#e8cbb1'
FACE = '#aa8763'; FACE_DARK = '#765137'; FACE_LIGHT = '#d5b88c'
EAR = '#d5cfb7'; EAR_SHADE = '#9e9985'; EAR_LIGHT = '#f0e6ce'
SPOT = '#675c4b'; MOUTH = '#34241f'; LIP = '#dbbd9b'
EYE = '#211c1c'
#: The ambassador's sash: paper, a red edge, and a box of crayons.
SASH = '#f6efdc'; SASH_TRIM = '#c8453f'
CRAYON = ('#3c5fb4','#2f8a4e','#8a3c9c','#c2571f')
TOOTH = '#e7d4b2'; TOOTH_LIGHT = '#fff0d5'; TOOTH_SHADE = '#bfa588'
# Only a palette and digit proportions; no parallel anatomy generator.
PROFILE = replace(RHESUS, fur=SKIN, dark=SKIN_DARK, light=SKIN_LIGHT,
                  flank=FUR, flank_light=FUR_LIGHT, face=FACE,
                  face_dark=FACE_DARK, face_light=FACE_LIGHT, palm=SKIN)
ARM_LENGTHS = (33.,32.)
LEG_LENGTHS = (27.,25.)
GAIT = Gait(stride=21.,stance=.68,lift=8.,swing='cosine')

ACTOR_METADATA = art.enemy_metadata(TARGET_NAME, 'Squelch', 'Biped', 'Standard', 'Light', 'Walk',
    ['enemy','art','grotesque','chimera'],
    'A squat, whiskered grotesque inspired by a Bosch detail: huge black eyes, a gaping round mouth, '
    'four uneven teeth, pale long arms, brown fur, and two speckled ivory moth-like lobes over the head.')
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation':'turnaround','events':[]},
    'action.melee.primary': {'animation':'attack_side','events':[
        {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'squelch.swipe'},
        {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'squelch.swipe'}]},
})
ACTOR_METADATA['gameplay_description'] = 'A proposed crouching Art-dimension creature that startles, pulls back and swipes with its long arms. Combat integration is separate.'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.
    alert: float = 0.
    load: float = 0.
    strike: float = 0.
    hurt: float = 0.
    dead: float = 0.
    opacity: float = 1.
    blink: float = 0.
    follow: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        t=ms/WINDUP_MS
        strike=smoothstep(max(0.,(t-.73)/.27))
        return Pose(load=smooth_track(t,[(0,0),(.46,1),(.73,1),(1,0)]),strike=strike,
                    follow=-math.sin(math.pi*t)*.35)
    if ms < WINDUP_MS+ACTIVE_MS:
        return Pose(strike=1.)
    t=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(strike=1.-smoothstep(t),
                follow=math.sin(math.tau*t)*math.sin(math.pi*t))


def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'notice',10,8)
    t=frame_phase(i,n,row in LOOPS)
    if row=='idle':
        return Pose(cycle=t,blink={9:.5,10:1.,11:.5}.get(i,0.))
    if row=='walk':return Pose(cycle=t,stride=1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=smooth_track(t,[(0,0),(.38,1),(1,.68)]),
                                 follow=math.sin(math.tau*t)*math.sin(math.pi*t)*.55)
    if row=='windup':return attack_pose(i*25)
    if row=='attack_side':return attack_pose(i*25)
    if row=='hit':return Pose(hurt=math.sin(math.pi*t))
    if row=='death':return Pose(dead=smoothstep(min(1.,t/.8)),opacity=1.-max(0.,t-.77)/.23)
    if row=='death_idle':return Pose(dead=1.,opacity=0.)
    raise ValueError(row)


def anchors(p):
    wave=math.sin(math.tau*p.cycle)
    bob=1.25*wave*(1-p.stride)-2.3*abs(wave)*p.stride
    y=GROUND-39+bob+5*p.load-3*p.alert+3*p.hurt+19*p.dead
    z=9*p.strike-7*p.load-7*p.hurt-8*p.dead
    hip=(0.,y,z)
    shoulder=(0.,y-34+7*p.load-6*p.alert+24*p.dead,z+13+10*p.strike+12*p.dead)
    head=(0.,shoulder[1]-19+4*p.load+8*p.dead,shoulder[2]+10+3*p.strike+7*p.dead)
    return hip,shoulder,head


def limb_geometry(p,side,fore):
    hip,sh,_=anchors(p)
    root=(side*(16 if fore else 14), (sh if fore else hip)[1]+(3. if fore else 0.),
          (sh if fore else hip)[2]-(2. if fore else 0.))
    step,lift=GAIT.foot_offset(p.cycle,0. if side>0 else .5)
    if fore:
        # Rest with the fingers loosely curled in front of the chest.
        rest=(side*14.,sh[1]+(26. if side<0 else 34.),sh[2]+25.)
        walk=(side*24.,sh[1]+43.-1.1*lift,sh[2]-step*.9+8.)
        goal=lerp_tuple(rest,walk,p.stride)
        # Raise both hands defensively; one leads the swipe.
        goal=lerp_tuple(goal,(side*25.,sh[1]+15.,sh[2]+27.),p.alert)
        goal=lerp_tuple(goal,(side*27.,sh[1]+22.,sh[2]-8.),p.load)
        goal=lerp_tuple(goal,(side*(13 if side>0 else 23),sh[1]+(10 if side>0 else 23),sh[2]+(57 if side>0 else 41)),p.strike)
        goal=lerp_tuple(goal,(side*28.,sh[1]+9.,sh[2]+12.),p.hurt)
        goal=lerp_tuple(goal,(side*25.,GROUND-5,sh[2]+32),p.dead)
        pole=(side*.76, .9, -.35)
        lengths=ARM_LENGTHS
    else:
        goal=(side*18.,GROUND-4-lift*p.stride,4.+step*p.stride)
        goal=lerp_tuple(goal,(side*21.,GROUND-4,12 if side>0 else -13),p.strike)
        goal=lerp_tuple(goal,(side*29.,GROUND-4,hip[2]-14),p.dead)
        pole=(side*.62,-.06,1.)
        lengths=LEG_LENGTHS
    mid,tip=two_bone_ik_spatial(root,goal,*lengths,pole,fold_margin=.3,extension_margin=.3)
    return root,mid,tip,goal


def camera(yaw):return yaw_camera(yaw,CX,depth_to_y=.075)


def draw_limb(c,p,side,fore,yaw,P,far):
    name=('left' if side<0 else 'right')+('_arm' if fore else '_leg')
    a,b,d,_=limb_geometry(p,side,fore)
    pa,pb,pd=map(P,(a,b,d))
    radii=(10.9,6.8,4.4) if fore else (14.2,8.5,4.5)
    if fore:
        color,light,shade=(SKIN,SKIN_LIGHT,SKIN_DARK) if not far else (SKIN_DARK,SKIN,FACE_DARK)
    else:
        color,light,shade=(FUR,FUR_LIGHT,FUR_DARK) if not far else (FUR_DARK,FUR,INK)
    paint_primate_segment(c,name+'_upper',pa,pb,*radii[:2],color,light,shade,parent='torso',upper=True,fore=fore)
    paint_primate_segment(c,name+'_lower',pb,pd,*radii[1:],color,light,shade,parent=name+'_upper',upper=False,fore=fore)
    co=math.sin(math.radians(yaw))
    if fore:
        # Point the palm towards the reach (or loosely follow the forearm).
        # The same anatomical digits are retained in both facings.
        angle=math.degrees(math.atan2(pd[1]-pb[1],pd[0]-pb[0]))
        grab=round(max(0.,.24+.50*p.load-.24*p.strike-.20*p.alert+.35*p.dead)*5)/5
        scale=(2.12,1.95)
    else:
        angle=0.
        toe_dir=co+side*.32*math.cos(math.radians(yaw))
        grab=0.;scale=(2.0*(.45+.55*min(1.,abs(toe_dir))),1.75)
    # For the foot keep the toes down when facing left; for a hand the
    # local rotation is allowed to follow the wrist in the scene.
    flip_x=not fore and toe_dir<0
    with c.part(name+'_digits',at=pd,degrees=angle,parent=name+'_lower',key=('digits',fore,far,grab,scale,side,flip_x)):
        if not c.cached:
            brush=AnatomyBrush(c,PROFILE,scale,far=far)
            if fore:anatomy.paint_primate_hand(brush,(0.,0.),0.,grab,not far)
            else:
                # Reflect local toe coordinates without a negative brush
                # width (the shared painter also scales line widths).
                if flip_x:
                    pt=brush.pt
                    brush.pt=lambda point:pt((-point[0],point[1]))
                anatomy.paint_primate_foot(brush,(0.,0.),0.,not far)


def draw_torso(c,p,yaw,P):
    hip,sh,_=anchors(p)
    a,b=P(hip),P(sh)
    length=math.dist(a,b)
    angle=math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))
    # Local vertical spine: body is broad at the folded haunches, and
    # narrows under its massive, rounded shoulder girdle.
    width=math.hypot(28*math.cos(math.radians(yaw)),25*math.sin(math.radians(yaw)))
    L=36.
    with c.part('torso',at=a,degrees=angle,scale_y=max(.35,length/L),key=('torso',yaw)):
        if not c.cached:
            w=width
            curve(c,[(-w,0),(-w-2,-12),(-w+1,-25),(-w*.70,-35),(-w*.36,-41),(w*.30,-41),
                     (w*.76,-36),(w+1,-23),(w,-8),(w*.8,7),(w*.21,13),(-w*.44,11)],FUR,INK,1.65)
            curve(c,[(-w*.83,-19),(-w*.69,-32),(-w*.36,-36),(w*.15,-36),(w*.50,-30),(w*.24,-24),
                     (-w*.09,-24),(-w*.35,-18),(-w*.60,-8)],FUR_LIGHT)
            curve(c,[(w*.87,-24),(w*.81,-12),(w*.8,2),(w*.34,9),(-w*.29,7),(-w*.1,2),
                     (w*.38,-2),(w*.53,-13)],FUR_DARK)
            # Long chest fur follows the curved chest rather than a set
            # of disconnected dark patches.
            curve(c,[(-w*.62,-25),(-w*.34,-32),(w*.02,-34),(w*.40,-27),
                     (w*.46,-12),(w*.27,-7),(w*.12,-2),(0,-8),(-w*.13,-4),
                     (-w*.28,-11),(-w*.43,-8),(-w*.60,-15)],tint(FUR,FUR_LIGHT,.52))
            for x,y,dx in [(-15,-23,1.),(-9,-16,1.5),(5,-21,-1.),(13,-12,-1.3),(-6,-5,1.)]:
                curve(c,[(x-1.5,y-3),(x+dx,y),(x-.5,y+4),(x-1.0,y)],
                      tint(FUR,FUR_DARK,.44))
            # The chin and upper shoulder meet in a soft, warm ruff.
            curve(c,[(-w*.57,-36),(-w*.18,-41),(w*.22,-41),(w*.63,-36),
                     (w*.44,-29),(w*.12,-31),(-w*.07,-27),(-w*.28,-30),(-w*.42,-29)],
                  tint(FUR,FUR_LIGHT,.32))


def ear_geometry(p,side):
    """A fixed-length, independently pivoting broad lobe, in head space."""
    # One falls beside its cheek while the other extends over the crown.
    droop=side<0
    start=(side*13.,-21.,-8. if droop else -5.)
    rest=61. if droop else -40.
    # At alert both lift; during the swipe they trail back. The slight
    # idle ripple is rotation of an attached part, not a sliding texture.
    angle=rest-25*p.alert-10*p.load+28*p.strike+11*p.hurt+46*p.dead
    phase=math.tau*p.cycle+(0. if droop else 1.6)
    angle+=(3+4*p.stride)*math.sin(phase-.3*p.stride)
    angle+=(11. if droop else 8.)*p.follow
    theta=math.radians(angle)
    # Planar direction in lateral/up, swept back into the third dimension.
    dz=(-.69 if droop else .48)-.17*p.strike
    k=math.sqrt(1-dz*dz)
    length=67.
    end=(start[0]+side*length*k*math.cos(theta),start[1]+length*k*math.sin(theta),start[2]+length*dz)
    return start,end


SPOTS = [(-.28,.25,.95),(.29,.34,1.15),(-.50,.43,1.0),(.05,.45,1.4),
         (.49,.51,.95),(-.25,.61,1.35),(.22,.65,1.1),(-.51,.74,1.1),
         (.06,.78,1.25),(.51,.77,.8),(-.19,.91,.85)]


def draw_ear(c,p,side,yaw,hpos,head_pitch):
    localP,_=yaw_camera(yaw,0.,depth_to_y=.075)
    a,b=ear_geometry(p,side)
    pa,pb=localP(a),localP(b)
    delta=sub(pb,pa)
    length=max(5.,math.hypot(*delta))
    angle=math.degrees(math.atan2(-delta[0],delta[1]))
    # The lobe has a broad surface (not a rod), with its width in the
    # other direction of its local plane. Limit collapse at a side view
    # to its actual thick, rolled edge.
    w=round(17.5*(.72+.28*abs(math.cos(math.radians(yaw))))*2)/2
    root=add(hpos,rotate_point(pa,head_pitch))
    L=61.
    # A gentle distal curl. A small finite local shape family keeps
    # spots and fringe on the membrane as it flexes.
    curl=round(((-.8 if side<0 else .5)+2.4*p.follow+1.8*p.strike+1.4*p.dead)*2)/2
    def flex(point):
        x,y=point
        return x+curl*(max(0.,y)/L)**2,y
    with c.part('ear_left' if side<0 else 'ear_right',at=root,degrees=angle+head_pitch,
                scale_y=length/L,parent='head',key=('ear',side,w,curl)):
        if not c.cached:
            # Pale linen-like membrane with a round distal edge, a dark
            # gray underside, subtle veins, and a fine moth fringe.
            outline=[(-4,-3),(-w*.62,9),(-w*.90,23),(-w,40),(-w*.72,55),(-w*.20,61),
                     (w*.42,59),(w*.90,48),(w,33),(w*.73,18),(w*.34,5),(3,-3)]
            curve(c,[flex(q) for q in outline],EAR,INK,1.05)
            curve(c,[flex(q) for q in [(-3,0),(-w*.54,10),(-w*.86,29),(-w*.76,46),(-w*.35,55),(-w*.24,35),
                     (-w*.19,19),(-1,8)]],tint(EAR,EAR_SHADE,.87))
            curve(c,[flex(q) for q in [(1,4),(w*.42,13),(w*.74,28),(w*.75,43),(w*.40,53),(w*.25,32),(w*.08,15)]],EAR_LIGHT)
            line(c,[flex(q) for q in [(0,4),(-w*.1,19),(w*.02,36),(w*.13,55)]],'#b9b19b',.85)
            for x,y,r in SPOTS:
                c.oval(flex((x*w,y*L)),r*(.87+w/40),r*.95,SPOT,None)
            # Small attached pale scales around the rim, not isolated dots.
            for x,y in [(-.64,.17),(-.82,.31),(-.96,.44),(-.97,.57),(-.83,.72),(-.61,.87),(-.29,.97),(.10,.995),(.46,.96),(.72,.85),(.94,.70),(.99,.54),(.88,.39),(.70,.27)]:
                c.oval(flex((x*w,y*L)),1.5,1.9,EAR_LIGHT,None,angle=x*30)
            line(c,[flex(q) for q in [(-w*.36,5),(-w*.18,10),(w*.15,11),(w*.31,5)]],EAR_SHADE,1.2)


def head_transform(p,yaw):
    P,_=camera(yaw)
    _,_,h=anchors(p)
    pitch=math.sin(math.radians(yaw))*(7*p.load-11*p.alert+13*p.strike-18*p.hurt+48*p.dead)
    pitch+=(-8*math.cos(math.radians(yaw))+3*math.sin(math.radians(yaw)))*(1-p.dead)
    pitch+=2*math.sin(math.tau*p.cycle)*(1-p.stride)
    return P(h),pitch


def mouth_teeth(mx, my, mw, mh, sign):
    """The four uneven fangs visible in the painting, in muzzle coordinates.

    The upper left is a long inward-pointing fang; its partner is shorter.
    The lower left is nearer the center of the jaw, while the lower right
    projects from the high side of the lower rim. Keep the upper roots on
    the stationary upper lip and the lower roots attached to the moving jaw.
    The local head art reflects at a negative yaw; compensate so the
    asymmetric dental pattern does not exchange sides during a turn.
    """
    top, bottom = my-mh, my+mh
    def fang(x, y, width, length, lean, upper):
        d = 1. if upper else -1.
        return tuple((mx + sign * (x + dx), y + dy * d) for dx, dy in (
            (-width*.52, -.55), (width*.52, -.40),
            (width*.32+lean*.35, length*.54), (lean, length),
            (lean*.48-width*.27, length*.57)))
    return (
        fang(-.63*mw, top+2.9, 2.9, 4.9, 1.5, True),
        fang(.43*mw, top+1.8, 2.4, 3.5, -.25, True),
        fang(-.22*mw, bottom-.85, 2.8, 5.1, -1.1, False),
        fang(.69*mw, bottom-.25*mh, 2.5, 3.8, -1.7, False),
    )


def draw_head(c,p,yaw):
    pos,pitch=head_transform(p,yaw)
    # The ears are behind the face, with both anchored to the head track.
    _,depth=yaw_camera(yaw,0.)
    for side in sorted((-1,1),key=lambda s:depth(ear_geometry(p,s)[0])):
        draw_ear(c,p,side,yaw,pos,pitch)
    yawr=math.radians(yaw); co=math.cos(yawr); si=math.sin(yawr)
    sign=1 if si>=0 else -1
    profile=abs(si); frontal=abs(co)
    # Quantize deforming expression shapes; head movement and ear
    # articulation are continuous transforms of the local rasters.
    gape=round(min(1.,.56+.33*p.alert+.28*p.strike-.23*p.load+.08*p.hurt-.45*p.dead)*8)/8
    blink=round(max(p.blink,smoothstep(p.hurt),smoothstep(min(1.,p.dead/.7)))*4)/4
    with c.part('head',at=pos,degrees=pitch,parent='torso',key=('head',yaw,gape,blink)):
        if not c.cached:
            def Q(x,y):return (sign*x,y)
            def shape(points,fill,edge=None,w=1.2):curve(c,[Q(*v) for v in points],fill,edge,w)
            def stroke(points,fill,w=1.):line(c,[Q(*v) for v in points],fill,w)
            def oval(x,y,rx,ry,fill,edge=None,w=1.,angle=0.):c.oval(Q(x,y),rx,ry,fill,edge,w,angle*sign)
            # The head is round with a short projecting muzzle rather than
            # an actual rat's pointed snout. The dark fur ruff flows into
            # the shoulder, and the little white fringe covers the brow.
            w=math.hypot(27*frontal,24*profile)
            dx=15*profile
            shape([(-w,-5),(-w*.9,-18),(-w*.43,-27),(w*.31,-26),(w*.80,-20),
                   (w,-7),(w*.97,8),(w*.67,20),(w*.1,26),(-w*.46,24),(-w*.87,13)],FUR,INK,1.6)
            shape([(-w*.80,-7),(-w*.55,-20),(-w*.04,-23),(w*.56,-18),(w*.78,-7),
                   (w*.72,9),(w*.33,17),(-w*.24,15),(-w*.66,8)],FACE)
            shape([(-w*.62,-10),(-w*.38,-18),(-w*.06,-19),(w*.12,-15),(w*.04,-6),
                   (-w*.28,-2),(-w*.53,-4)],FACE_LIGHT)
            # Eyes: frontal dark beads, one large close eye and one small
            # far eye in three-quarter, no white human sclera.
            near_x=7*profile-11.5*frontal
            far_x=7*profile+11.5*frontal
            eyes=[(near_x,-7+profile*1.8,7.8)]
            visible=smoothstep(max(0.,min(1.,(frontal-.33)/.51)))
            if visible>.08:
                eyes.append((far_x,-7-profile*1.8,7.6*visible))
            for x,y,r in eyes:
                ratio=min(1.,r/7.6)
                oval(x,y,r+1.8*ratio,r+1.4*ratio,FACE_DARK)
                oval(x,y+.4,r+1.1*ratio,r,FACE_LIGHT)
                if blink>=.99:stroke([(x-r,y),(x,y+1.7*ratio),(x+r,y-.4)],INK,1.5*ratio)
                else:
                    h=r*(1-.86*blink)
                    oval(x,y+.8*blink,r*.87,h,EYE,INK,.65)
                    oval(x+r*.22,y+h*.33,r*.40,h*.43,'#524039')
                    oval(x-r*.26,y-h*.34,r*.24,h*.30,'#fff4df')
                    oval(x+r*.27,y+h*.34,r*.09,h*.10,'#d0bba1')
            # A rounded, open dark muzzle with a subtle pale lower rim.
            mx=dx+1.5; mh=8.5+6.5*gape; mw=8.4+1.0*gape
            # Keep the nose and upper lip stationary; only the jaw drops.
            my=.85+mh
            # Soft cheeks gather around an organic gape. It is not a
            # separate circular muzzle or a mechanical gas-mask filter.
            shape([(mx-mw-7,my-5),(mx-mw-2,my-mh+1),(mx-2,my-mh-3),(mx+mw*.7,my-mh+1),
                   (mx+mw+2,my-4),(mx+mw+3,my+4),(mx+mw*.6,my+mh+2),
                   (mx-mw*.4,my+mh+4),(mx-mw-3,my+7)],tint(FACE,FACE_LIGHT,.20))
            shape([(mx-mw*.74,my-mh+2),(mx-2,my-mh),(mx+mw*.7,my-mh+3),
                   (mx+mw,my-1),(mx+mw*.78,my+mh*.72),(mx+2,my+mh),
                   (mx-mw*.64,my+mh*.64),(mx-mw,my+1)],MOUTH,INK,.85)
            shape([(mx-mw*.70,my+4),(mx-2,my+mh-2),(mx+mw*.62,my+mh*.65),
                   (mx+mw*.52,my+mh*.88),(mx+1,my+mh+1.5),(mx-mw*.65,my+mh*.74)],LIP)
            if gape>.45:
                shape([(mx-4,my+mh-5),(mx-1,my+mh-6),(mx+3,my+mh-5),(mx+4,my+mh-3),
                       (mx+1,my+mh-2)],'#906353')
            # Four separate ivory fangs, not a continuous white smile.
            # These remain part of the head raster so they move with the
            # same jaw shape through idle, notice, attack and collapse.
            for points in mouth_teeth(mx,my,mw,mh,sign):
                c.poly([Q(*v) for v in points],TOOTH,TOOTH_SHADE,.48)
                a, _, _, tip, _ = points
                c.line([Q(*a),Q(*tip)],TOOTH_LIGHT,.65)
            # A small highlight at the near cheek joins the upper muzzle
            # to the skin plane, softening the border of the dark gape.
            shape([(mx-mw-4,my-8),(mx-mw-2,my-9),(mx-mw*.8,my-6),
                   (mx-mw-2,my-3),(mx-mw-5,my-4)],tint(FACE,FACE_LIGHT,.28))
            # Short dark nose at the upper lip, with whiskers rooted in
            # the cheek pads. Retain the short rounded muzzle.
            oval(mx-1.4,my-mh-1.5,3.7,2.5,'#463029',INK,.8)
            oval(mx-2.4,my-mh-2.4,1.4,.65,'#9c7b64')
            for side in (-1,1):
                if side<0 and profile>.9:continue
                x=mx+side*mw*.87
                for j in range(3):
                    yy=9.5+j*2.7
                    oval(x,yy,.7,.7,FACE_DARK)
                    stroke([(x,yy),(x+side*(8+2*j),yy-4+j*2),(x+side*(16+2*j),yy-6+j*4)],'#ded1b3',.75)
            # Continuous pale brow band connects the two spotted lobes.
            shape([(-w*.91,-12),(-w*.84,-21),(-w*.47,-28),(-w*.04,-30),(w*.53,-27),
                   (w*.91,-20),(w*.58,-16),(w*.27,-19),(-w*.13,-21),(-w*.60,-17)],EAR,INK,1.1)
            stroke([(-w*.82,-20),(-w*.39,-26),(w*.04,-28),(w*.55,-25),(w*.78,-21)],EAR_LIGHT,1.7)
            for j in range(11):
                x=-w*.68+j*w*.135
                yy=-19-3*math.cos((x/w)*math.pi)
                oval(x,yy,1.1,1.7,EAR_LIGHT,None)


def draw_sash(c,p,yaw,P):
    """The ambassador's sash: paper, from one shoulder to the other hip, its
    title in crayon and a rosette where it is pinned."""
    from ..props.math_town_interiors import LETTERS

    hip,sh,_=anchors(p)
    a,b=P(hip),P(sh)
    length=math.dist(a,b)
    angle=math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))
    width=math.hypot(28*math.cos(math.radians(yaw)),25*math.sin(math.radians(yaw)))
    s=1 if yaw>=0 else -1
    with c.part('sash',at=a,degrees=angle,scale_y=max(.35,length/36.),parent='torso',key=('sash',yaw)):
        if c.cached:return
        w=width
        top,bottom=(-s*w*.66,-37.),(s*w*.93,-1.)
        d=sub(bottom,top); span=math.hypot(*d); ux,uy=d[0]/span,d[1]/span
        nx,ny=-uy,ux
        def at(u,v,bow=3.):
            sag=bow*math.sin(math.pi*u)*(1 if ny>0 else -1)
            return (top[0]+d[0]*u+nx*(v+sag),top[1]+d[1]*u+ny*(v+sag))
        H=6.
        edge=[at(i/12,-H) for i in range(13)]; foot=[at(i/12,H) for i in range(13)]
        c.poly(edge+foot[::-1],SASH,INK,1.5)
        c.line([at(i/12,-H+1.1) for i in range(13)],SASH_TRIM,1.)
        c.line([at(i/12,H-1.1) for i in range(13)],SASH_TRIM,1.)
        # The title reads left to right whichever way they face.
        word='AMBASSADOR'; step=.92/len(word)
        for n,ch in enumerate(word):
            u0=.05+n*step
            def ink(px,py):
                q=(px/6.)*step*1.02
                return at(u0+q,(py/6.-.5)*5.6) if s>0 else at(1-u0-q,-(py/6.-.5)*5.6)
            for path in LETTERS.get(ch,()):
                c.line([ink(*q) for q in path],CRAYON[n%len(CRAYON)],1.15)
        # The rosette on the hip, its two tails, and a button for a jewel.
        rx,ry=at(.97,0.,0.)
        for t in (-1,1):
            c.poly([(rx-2.2+t*2,ry+2),(rx+2.2+t*2,ry+2),(rx+3.2+t*4,ry+14),(rx+t*4,ry+11.5),(rx-2.6+t*4,ry+14)],SASH_TRIM,INK,1.)
        for k in range(8):
            q=math.tau*k/8
            c.disk((rx+4.6*math.cos(q),ry+4.6*math.sin(q)),2.7,SASH_TRIM,INK,.8)
        c.disk((rx,ry),4.7,SASH,INK,.8);c.disk((rx,ry),2.,'#e0b13e',INK,.6)


def view_frame(p,yaw,ambassador=False):
    P,depth=camera(yaw)
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.contour = cartoon('#40342d')
    hip,sh,_=anchors(p)
    sides=sorted((-1,1),key=lambda side:depth((side*18,sh[1],sh[2])))
    far,near=sides
    shade_far=abs(yaw)>20
    # Both arms belong in front of the chest at a frontal yaw. In profile
    # the far elbow may lie behind the trunk instead.
    far_elbow=limb_geometry(p,far,True)[1]
    # Compare against the forward half of the shoulder volume rather than
    # its centerline: both shoulder caps are visible in a straight-on view.
    far_in_front=depth(far_elbow)>depth(sh)-18.*math.cos(math.radians(yaw))
    draw_limb(c,p,far,False,yaw,P,shade_far)
    if not far_in_front:draw_limb(c,p,far,True,yaw,P,shade_far)
    draw_torso(c,p,yaw,P)
    draw_limb(c,p,near,False,yaw,P,False)
    if ambassador:draw_sash(c,p,yaw,P)
    if far_in_front:draw_limb(c,p,far,True,yaw,P,shade_far)
    draw_limb(c,p,near,True,yaw,P,False)
    # The chin overlaps the shoulder; the arm no longer covers the face.
    draw_head(c,p,yaw)
    if p.dead:c.align_ground(GROUND+1,weight=smoothstep(p.dead))
    im=c.finish()
    return rigdoc.faded_canvas(im,max(0.,p.opacity)) if p.opacity<.999 else im


def _render_frame(row,i,n,ambassador=False):
    left=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else -SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw,ambassador)


TRACK_PARENTS={'sash':'torso','head':'torso','ear_left':'head','ear_right':'head'}
for side in ('left','right'):
    for limb in ('arm','leg'):
        name=side+'_'+limb
        TRACK_PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_digits':name+'_lower'})


def render_look(target,frame,metadata,out_dir):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=target,rows=ROWS,render_fn=frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(target,ROWS,frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


def render(out_dir,**opts):
    return render_look(TARGET_NAME,_render_frame,ACTOR_METADATA,out_dir)


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
