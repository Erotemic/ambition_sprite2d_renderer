"""Clack, an original Magic Dimension grotesque.

A whole body made of two organic jaws on chicken legs. The upper jaw,
including the eyes and teeth, pitches about a transverse rear hinge;
the lower jaw supports the two articulated legs. Yaw is projected from
one anatomy, so front, three-quarter and profile agree. Speech is a
separate loop rather than a permanently moving idle.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'clack'
FRAME_SIZE = (172, 154)
CX, GROUND = 86., 139.
BODY_BOX = (50, 59, 122, 140)
SIDE_YAW = 52.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle', 16, 90), ('walk', 16, 65), ('talk', 20, 75),
             ('front_idle', 16, 90), ('front_talk', 20, 75),
             ('profile_idle', 16, 90), ('turnaround', 9, 65),
             ('notice', 12, 65), ('hit', 10, 55), ('death', 16, 65),
             ('death_idle', 4, 150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                     for r,n,ms in BASE_ROWS}, None, alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','death_idle'}
# Jaw rasters change with gape, so do not tween speech as rigid art.
TWEENS = FACING.tween_rows(['walk'])
GAIT = Gait(stride=25., stance=.66, lift=9., swing='cosine')

INK = '#42232d'
SKIN = '#d65b70'
LIGHT = '#f58c95'
SHADE = '#9d3d54'
CHIN = '#c14c64'
CHIN_LIGHT = '#e87885'
LIP = '#ad3e56'
GUM = '#eb8a8b'
MOUTH = '#451c2a'
TONGUE = '#df6677'
TOOTH = '#fff0c9'
TOOTH_SHADE = '#d4b88b'
LEG = '#c68d37'
LEG_LIGHT = '#efba57'
LEG_SHADE = '#92602c'
EYE = '#fff6d9'
PUPIL = '#39292a'
HINGE_Z = -23.

ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Clack'},
    'body': {'body_plan':'Biped','body_kind':'Standard','mass_class':'Light',
             'traits':['grotesque','magical','civilian','jaw_body'], 'locomotion_hint':'Walk'},
    'capabilities': {'traversal': {'walk':True, 'door_access':['public']},
                     'interactions': {'talk':True, 'open_doors':['public']}},
    'brain': {'default_preset':'patrol_peaceful'},
    'actions': {'default_preset':'peaceful'},
    'visual': {'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
                'face_guide':{'center':{'x':CX,'y':76.},'size':{'w':91.,'h':65.},
                              'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque','civilian'],
    'authoring_description': 'A pair of enormous fleshy pink lips, rounded ivory teeth, protruding eyes and sturdy scaly chicken legs. The whole mouth opens when Clack talks.',
    'animation_bindings': {key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.
    gape: float = 27.
    blink: float = 0.
    bob: float = 0.
    lean: float = 0.
    hurt: float = 0.
    dead: float = 0.


def pose(row, i, n):
    t = frame_phase(i,n,row in LOOPS)
    if row in ('idle','front_idle','profile_idle'):
        return Pose(cycle=t, gape=27.+2.5*math.sin(math.tau*t),
                    blink={11:.6,12:1.,13:.6}.get(i,0.), bob=.7*math.sin(math.tau*t))
    if row in ('talk','front_talk'):
        # A nonuniform sequence of syllables, with brief full closures.
        jaw = smooth_track(t, [(0,27),(.08,46),(.15,11),(.23,60),(.34,30),
                              (.43,48),(.51,9),(.61,65),(.72,38),(.81,15),(.9,48),(1,27)])
        return Pose(cycle=t, gape=jaw, bob=-.9*(jaw-27)/38,
                    blink={10:.7,11:1.,12:.6}.get(i,0.))
    if row == 'walk':
        return Pose(cycle=t,stride=1.,gape=27.+3.*(1-math.cos(2*math.tau*t)),
                    bob=-1.8*abs(math.sin(math.tau*t)),lean=1.5)
    if row == 'turnaround': return Pose()
    if row == 'notice':
        k=math.sin(math.pi*t)
        return Pose(gape=27+34*k,bob=-2.5*k,lean=-3*k)
    if row == 'hit':
        k=math.sin(math.pi*t)
        return Pose(gape=27+20*k,blink=k,lean=-6*k,bob=4*k,hurt=k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(gape=27-16*k,blink=k,bob=23*k,lean=-4*k,dead=k)
    raise ValueError(row)


def hull(points):
    """Silhouette of the projected organic jaw rings."""
    pts=sorted(set(points))
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def half(seq):
        out=[]
        for p in seq:
            while len(out)>=2 and cross(out[-2],out[-1],p)<=0: out.pop()
            out.append(p)
        return out
    return half(pts)[:-1]+half(reversed(pts))[:-1]


def ring(rx, rz, y, z=3., n=48):
    return [(rx*math.sin(a),y,z+rz*math.cos(a))
            for a in (math.tau*i/n for i in range(n))]


# The jaws are thick lips, not two hemispheres of a head. A shallow
# flesh shell follows each mouth rim; the lip rolls are the outer silhouette.
LIP_RING = ring(35., 31., 0.)
UPPER_RINGS = [LIP_RING, ring(36.,31.,-4), ring(33.,29.,-9,2.),
               ring(27.,24.,-12,1.),ring(15.,15.,-13,0.)]
LOWER_RINGS = [LIP_RING,ring(36.,31.,4),ring(33.,29.,8,2.),
               ring(26.,22.,12,1.),ring(14.,13.,14,0.)]


def pitch(pt, degrees):
    x,y,z=pt
    a=math.radians(degrees); s,c=math.sin(a),math.cos(a)
    z-=HINGE_Z
    return (x,y*c-z*s,HINGE_Z+z*c+y*s)


def jaw_center(p): return GROUND-45.+p.bob


def jaw_projection(yaw, gape=0.):
    P, depth = yaw_camera(yaw,0.,depth_to_y=.20)
    origin=P((0.,0.,HINGE_Z))
    def project(pt):
        x,y=P(pitch(pt,gape));return x-origin[0],y-origin[1]
    def dep(pt): return depth(pitch(pt,gape))
    return project,dep


def shape(c,points,fill,edge=INK,w=1.5):
    c.spline_polygon(points,fill,edge,w,steps=5)


def rim(c, P, dep, upper):
    """Fleshy lip roll on the visible edge, with a soft reflected highlight."""
    sign=-1. if upper else 1.
    outer=ring(35.,31.,sign*2.4)
    highlight=ring(34.2,30.4,sign*4.3)
    # Paint each continuous visible arc as a single stroke. No seam at
    # individual ring samples, and no floating highlight on the far palate.
    def arcs(points):
        runs=[]; run=[]
        # Start at a hidden sample so a visible arc crossing angle zero
        # does not acquire a seam in the middle of the smile.
        cut=next((i for i,q in enumerate(points) if dep(q)<dep((0.,q[1],3.))-2.),0)
        ordered=points[cut:]+points[:cut]
        for q in ordered+ordered[:1]:
            if dep(q)>=dep((0.,q[1],3.))-2.:
                run.append(P(q))
            elif run:
                runs.append(run);run=[]
        if run:runs.append(run)
        return [r for r in runs if len(r)>1]
    for arc in arcs(outer):
        c.line(arc,INK,9.1)
        c.line(arc,LIP,7.7)
        c.line(arc,SKIN if upper else CHIN_LIGHT,5.6)
    for arc in arcs(highlight):
        c.line(arc,LIGHT,1.8)


def teeth(c, P, depth, upper, yaw, gape=27., *, far=False):
    # Rounded, irregular individual ivory teeth, attached to the same
    # pitched jaw as their roots. The near arc is painted back-to-front.
    sign=1. if upper else -1.
    angles=(-108,-84,-60,-36,-12,12,36,60,84,108)
    for j,theta in sorted(enumerate(angles),key=lambda v:depth((31*math.sin(math.radians(v[1])),0,3+27*math.cos(math.radians(v[1]))))):
        a=math.radians(theta)
        x,z=31*math.sin(a),3+27*math.cos(a)
        is_far=depth((x,0,z))-depth((0,0,3)) < -3.
        if is_far!=far:continue
        if far and (abs(yaw)<30. or z<13.):continue
        width=(4.7 if upper else 4.3)*(1.+.07*math.sin(j*2.3))
        length=(7.3,8.5,9.7,9.0,10.5,10.1,9.3,9.8,8.1,7.0)[j] if upper else (6.2,7.2,8.1,8.8,9.0,8.5,8.7,8.0,7.1,6.0)[j]
        tx,tz=math.cos(a),-math.sin(a)
        def q(u,v):return P((x+u*tx,sign*v,z+u*tz))
        pts=[q(-width,-1.8),q(width,-1.8),q(width*.93,length*.57),
             q(width*.62,length*.95),q(-width*.45,length),q(-width*.92,length*.69)]
        shape(c,pts,TOOTH_SHADE if far else TOOTH,INK,.85)
        c.spline_line([q(-width*.72,1.3),q(-width*.65,length*.65),q(-width*.27,length*.83)],TOOTH_SHADE,1.1,steps=4)


def draw_lower(c, hinge, yaw):
    P,dep=jaw_projection(yaw)
    with c.part('lower_jaw',at=hinge,key=('lower_v2',yaw)):
        if not c.cached:
            c.poly(hull([P(q) for r in LOWER_RINGS for q in r]),CHIN,INK,1.8)
            c.poly(hull([P(q) for r in LOWER_RINGS[3:] for q in r]),SHADE,None)
            # Mouth floor, with a raised, rounded tongue rather than a flat
            # tongue decal. Its rear is tucked into the cavity.
            c.poly([P(q) for q in LIP_RING],LIP,INK,1.)
            c.poly([P(q) for q in ring(29.,25.,.4)],MOUTH,None)
            teeth(c,P,dep,False,yaw,far=True)
            tongue=[ring(21.,17.,-1.,10.),ring(19.,15.,-5.,12.),ring(14.,11.,-9.,14.),ring(8.,6.,-10.,15.)]
            c.poly(hull([P(q) for r in tongue for q in r]),TONGUE,INK,.9)
            c.poly([P(q) for q in ring(12.,9.,-9.1,14.)],'#f18a94',None)
            c.spline_line([P((0,-9,8)),P((0,-10,15)),P((0,-7,24))],LIP,1.,steps=4)
            teeth(c,P,dep,False,yaw)
            rim(c,P,dep,False)
            for x in (-19,-10,9,18):
                if dep((x,8,23))>dep((0,0,0)):
                    c.spline_line([P((x,7,27)),P((x+1,9,25)),P((x+1.2,10,22))],SHADE,.8,steps=3)


def draw_cavity(c,hinge,yaw,gape):
    low,dep=jaw_projection(yaw)
    up,_=jaw_projection(yaw,gape)
    with c.part('mouth_interior',at=hinge,parent='lower_jaw',key=('cavity_v2',yaw,gape)):
        if not c.cached:
            # The back wall is attached to the rear and sides of the
            # jaws. The forward opening is genuinely open in profile.
            rear=[q for q in LIP_RING if q[2]<=5.]
            c.poly(hull([low(q) for q in rear]+[up(q) for q in rear]),MOUTH,INK,1.2)
            throat=ring(24.,12.,0.,-7.)
            c.poly(hull([low(q) for q in throat]+[up(q) for q in throat]),'#632c3b',None)
            throat=ring(15.,9.,0.,-13.)
            c.poly(hull([low(q) for q in throat]+[up(q) for q in throat]),'#321924',None)


def draw_upper_shell(c,hinge,yaw,gape):
    """Far shell and palate are behind the lower tongue in the open mouth."""
    P,dep=jaw_projection(yaw,gape)
    with c.part('upper_shell',at=hinge,parent='lower_jaw',key=('shell_v2',yaw,gape)):
        if not c.cached:
            c.poly(hull([P(q) for r in UPPER_RINGS for q in r]),SKIN,INK,1.8)
            c.poly(hull([P(q) for r in UPPER_RINGS[3:] for q in r]),LIGHT,None)
            c.poly([P(q) for q in LIP_RING],MOUTH,None)
            c.poly([P(q) for q in ring(26.,22.,0.,2.)],'#572634',None)
            for z in (1.,9.,16.):
                c.spline_line([P((-11,0,z-2)),P((0,0,z)),P((11,0,z-2))],'#6f3443',.85,steps=5)
            if gape>38. and abs(yaw)<75.:teeth(c,P,dep,True,yaw,gape,far=True)


def draw_upper(c,hinge,yaw,gape,blink):
    P,dep=jaw_projection(yaw,gape)
    with c.part('upper_jaw',at=hinge,parent='lower_jaw',key=('upper_v2',yaw,gape,blink)):
        if not c.cached:
            teeth(c,P,dep,True,yaw,gape)
            rim(c,P,dep,True)
            # Symmetric corner sockets, with short flexible eye stalks.
            # They lean along the lip as Clack turns his gaze. The root
            # stays on its anatomical side through the turnaround.
            sweep=max(-1.,min(1.,math.sin(math.radians(yaw))/math.sin(math.radians(SIDE_YAW))))
            eyes={}
            for side in (-1,1):
                z=11.+side*15.*sweep
                x=side*35.*math.sqrt(max(0.,1.-((z-3.)/31.)**2))
                eyes[side]=(x,-5.,z)
            for side in sorted(eyes,key=lambda s:dep(eyes[s])):
                pt=eyes[side]
                visible=1. if side*yaw<=0 else 1.-smoothstep(max(0.,min(1.,(abs(yaw)-52.)/35.)))
                if visible<.06:continue
                ex,ey=P(pt)
                ey-=5.0
                rx=7.8*(.7+.3*visible);ry=8.4*(.78+.22*visible)
                c.oval((ex,ey+4.5),rx*.72,ry*.70,SKIN,INK,1.1)
                c.oval((ex,ey+3.0),rx*.63,ry*.67,LIGHT,None)
                if blink>.95:
                    c.spline_line([(ex-rx,ey),(ex,ey+1.5),(ex+rx,ey-.2)],INK,1.4,steps=5)
                else:
                    h=ry*(1-.87*blink)
                    c.oval((ex,ey),rx,h,EYE,INK,1.2)
                    c.oval((ex-.5,ey+h*.25),rx*.81,h*.64,'#e4d2aa',None)
                    c.oval((ex-.4,ey-h*.14),rx*.82,h*.70,EYE,None)
                    px=ex+math.sin(math.radians(yaw))*rx*.28
                    c.oval((px,ey-.3),3.3,max(.6,h*.52),PUPIL,None)
                    c.disk((px-1.1,ey-h*.25),1.05,'#ffffff',None)
            # Short creases following the lip rather than a nose or brow.
            for x in (-18,-9,9,18):
                if dep((x,-5,28))>dep((0,0,0)):
                    c.spline_line([P((x,-5,28)),P((x+.5,-7,26)),P((x+1,-8,24))],SHADE,.8,steps=3)


def draw_hinge(c,hinge,yaw,gape):
    P,dep=jaw_projection(yaw)
    with c.part('hinge_skin',at=hinge,parent='lower_jaw',key=('hinge_v2',yaw,gape)):
        if not c.cached:
            for side in (-1,1):
                pt=(side*20,0,-20)
                if dep(pt)<dep((0,0,-16))-1:continue
                x,y=P(pt)
                # A continuous cheek crease, small enough to read as lip
                # tissue instead of a mechanical circular hinge cap.
                shape(c,[(x-3,y-5),(x+1,y-4),(x+4,y),(x+2,y+4),(x-2,y+4),(x-4,y)],LIP,INK,.8)
                c.spline_line([(x-2,y-3),(x-.6,y),(x-1,y+2.5)],LIGHT,.9,steps=4)


def segment(c,name,a,b,r0,r1,parent,far):
    dx,dy=b[0]-a[0],b[1]-a[1]
    L=math.hypot(dx,dy); angle=math.degrees(math.atan2(dy,dx))
    L=max(.2,L)
    fill=LEG_SHADE if far else LEG
    with c.part(name,at=a,degrees=angle,parent=parent,key=('leg',name,round(L,2),r0,r1,far)):
        if not c.cached:
            shape(c,[(-r0*.6,-r0),(L*.42,-(r0+r1)*.5),(L,-r1),(L+r1*.65,0),
                     (L,r1),(L*.42,(r0+r1)*.5),(-r0*.6,r0),(-r0,0)],fill,INK,1.1)
            c.line([(0,-r0*.52),(L*.75,-r1*.58)],LEG if far else LEG_LIGHT,1.1)
            for u in (.3,.55,.8):
                r=r0+(r1-r0)*u
                c.line([(L*u-.7,-r*.72),(L*u+.5,0),(L*u-.7,r*.72)],LEG_SHADE if not far else '#76502c',.8)


def draw_leg(c,p,yaw,side,far):
    P,depth=yaw_camera(yaw,CX,depth_to_y=0.)
    name='left_leg' if side<0 else 'right_leg'
    y=jaw_center(p)
    hip=(side*13.,y+11.,-3.+p.lean)
    step,lift=GAIT.foot_offset(p.cycle,0. if side<0 else .5)
    foot=(side*(18.+7*p.dead),GROUND-3.-lift*p.stride,step*p.stride+4.)
    if p.dead:
        # Fold the feet under the settling chin without stretching bones.
        hip=(hip[0],min(hip[1],GROUND-9.),hip[2])
        foot=(foot[0],foot[1],foot[2]+side*8*p.dead)
    knee,ankle=two_bone_ik_spatial(hip,foot,18.5,17.5,(side*.30,.05,-1.),fold_margin=.5,extension_margin=.3)
    a,b,d=map(P,(hip,knee,ankle))
    segment(c,name+'_upper',a,b,5.2,3.4,'lower_jaw',far)
    segment(c,name+'_lower',b,d,3.4,2.7,name+'_upper',far)
    # A three-toed bird foot with a rear spur. Foot contact stays level
    # throughout stance; only the swing raises the entire foot.
    with c.part(name+'_foot',at=d,parent=name+'_lower',key=('foot',yaw,side,far)):
        if not c.cached:
            foot_projection,_=yaw_camera(yaw,0.,depth_to_y=.17)
            def Q(x,y,z):return foot_projection((x,y,z))
            fill=LEG_SHADE if far else LEG
            for x,z in [(-9,11),(0,16),(9,11),(side*4,-8)]:
                tip=Q(x,2.5,z);root=Q(0,0,0);mid=Q(x*.55,1.7,z*.6)
                c.spline_line([root,mid,tip],INK,5.7,steps=4)
                c.spline_line([root,mid,tip],fill,4.1,steps=4)
                c.line([mid,tip],LEG_LIGHT if not far else LEG,1.3)
                c.line([Q(x*.63-1.1,1.8,z*.68),Q(x*.63+1.1,1.8,z*.68)],LEG_SHADE,.8)
                end=Q(x*1.13,2.1,z*1.19)
                c.line([tip,end],INK,1.7)
            c.oval((0,0),4.1,3.0,fill,INK,1.)


def view_frame(p,yaw):
    P,depth=yaw_camera(yaw,CX,depth_to_y=.20)
    c=PartScene(sys.modules[__name__],subpixel=True)
    hinge=P((0.,jaw_center(p),HINGE_Z+p.lean))
    far,near=sorted((-1,1),key=lambda s:depth((s*15,0,-3)))
    draw_leg(c,p,yaw,far,abs(yaw)>15.)
    draw_leg(c,p,yaw,near,False)
    # The far palate is behind the tongue; the near upper lip and eyes
    # are in front. Both upper parts share the same rear pivot.
    gape=round(p.gape,1); blink=round(p.blink,2)
    draw_cavity(c,hinge,yaw,gape)
    draw_upper_shell(c,hinge,yaw,gape)
    draw_lower(c,hinge,yaw)
    draw_upper(c,hinge,yaw,gape,blink)
    draw_hinge(c,hinge,yaw,gape)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        0. if row.startswith('front_') else (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'mouth_interior':'lower_jaw','upper_shell':'lower_jaw','upper_jaw':'lower_jaw','hinge_skin':'lower_jaw'}
for side in ('left','right'):
    name=side+'_leg'
    TRACK_PARENTS.update({name+'_upper':'lower_jaw',name+'_lower':name+'_upper',name+'_foot':name+'_lower'})


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance
                       for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
