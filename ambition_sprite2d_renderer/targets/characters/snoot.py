"""Snoot: a pear-shaped Magic Dimension grotesque with a prehensile nose.

The body, eyes, limbs and nose are authored in lateral/down/forward space.
The nose is a tapered continuous spline, not a rigid face ornament. Its
reach, grasp and release rows are visual affordances for future interactions;
no item ownership or interaction logic is implied by those rows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.common_draw import cartoon
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'snoot'
FRAME_SIZE = (304, 180)
CX, GROUND = 152., 164.
# The flexible nose is intentionally excluded from the standing collision box.
BODY_BOX = (117, 85, 187, 165)
SIDE_YAW = 52.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90), ('walk',16,75), ('talk',20,75),
             ('front_idle',16,90), ('front_talk',20,75), ('profile_idle',16,90),
             ('turnaround',9,65), ('nose_reach',20,60), ('nose_hold',16,85),
             ('nose_release',20,60), ('notice',12,65), ('hit',10,55),
             ('death',16,65), ('death_idle',4,150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                     for r,n,ms in BASE_ROWS}, None, alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','nose_hold','death_idle'}
# The nose changes shape, so its frames are not interpolated as rigid parts.
TWEENS = []
GAIT = Gait(stride=20., stance=.68, lift=6., swing='cosine')

INK = '#49312b'
GOLD = '#e5b16d'
LIGHT = '#f8d293'
CREAM = '#ffe0a7'
SHADE = '#bb865b'
DEEP = '#93727a'
NOSE = '#e7a36b'
NOSE_LIGHT = '#f7c28b'
NOSE_SHADE = '#c2836b'
CREASE = '#a97258'
EAR = '#cf985d'
EYE = '#fff8e9'
EYE_SHADE = '#d8cdd1'
PUPIL = '#302a2d'
MOUTH = '#58332e'
HAIR = '#67462d'

ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Snoot'},
    'body': {'body_plan':'Biped','body_kind':'Standard','mass_class':'Light',
             'traits':['grotesque','magical','civilian','prehensile_nose'], 'locomotion_hint':'Walk'},
    'capabilities': {'traversal': {'walk':True,'door_access':['public']},
                     'interactions': {'talk':True,'open_doors':['public']}},
    'brain': {'default_preset':'patrol_peaceful'},
    'actions': {'default_preset':'peaceful'},
    'visual': {'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
                'face_guide':{'center':{'x':CX+8.,'y':GROUND-76.},'size':{'w':68.,'h':48.},
                              'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque','civilian'],
    'authoring_description':'A golden pear-shaped grotesque with round eyes, wispy hair, tiny hands and feet, and a long curling prehensile nose.',
    'animation_bindings': {key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.
    bob: float = 0.
    sway: float = 0.
    reach: float = 0.
    grip: float = 0.
    mouth: float = .12
    blink: float = 0.
    dead: float = 0.


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS)
    a=math.tau*t
    blink={11:.65,12:1.,13:.65}.get(i,0.)
    if row in ('idle','front_idle','profile_idle'):
        return Pose(t,bob=.45*math.sin(a),sway=.17*math.sin(a),blink=blink)
    if row=='walk':
        return Pose(t,1.,-1.5*abs(math.sin(a)),.75*math.sin(a-.8))
    if row in ('talk','front_talk'):
        m=smooth_track(t,[(0,.12),(.08,.8),(.17,.14),(.26,1.),(.37,.32),(.47,.86),(.57,.08),(.66,.9),(.77,.22),(.9,.65),(1,.12)])
        return Pose(t,bob=-.6*m,sway=.22*math.sin(a),mouth=m,blink=blink)
    if row=='turnaround':return Pose()
    if row=='nose_reach':
        return Pose(t,reach=smoothstep(t),grip=smoothstep(max(0.,(t-.62)/.38)),bob=-.6*smoothstep(t))
    if row=='nose_hold':return Pose(t,reach=1.,grip=1.,bob=-.6,sway=.08*math.sin(a))
    if row=='nose_release':
        return Pose(t,reach=1.-smoothstep(t),grip=1.-smoothstep(min(1.,t/.38)),bob=-.6*(1.-smoothstep(t)))
    if row=='notice':
        k=math.sin(math.pi*t)
        return Pose(t,bob=-2*k,sway=-.8*k,mouth=.12+.45*k)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(t,bob=2*k,sway=1.5*k,mouth=.12+.6*k,blink=k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(t,blink=k,dead=k,mouth=.12+.2*k)
    raise ValueError(row)


def mix(a,b,t):return a+(b-a)*t


def shape(c,points,fill,edge=INK,w=1.5):
    c.spline_polygon(points,fill,edge,w,steps=6)


def local_camera(yaw,p):
    P,depth=yaw_camera(yaw,CX,depth_to_y=.12)
    def Q(q):
        x,y,z=q
        return P((x*(1+.13*p.dead),GROUND+y*(1-.40*p.dead)+p.bob,z))
    return Q,depth


# Pear cross sections: y, lateral radius, forward radius, forward centre.
BODY_RINGS = [(-78.,2.,3.,2.),(-74.,10.,10.,2.),(-67.,14.,13.,1.),
              (-56.,16.,15.,0.),(-47.,19.,18.,-1.),(-37.,25.,21.,-2.),
              (-26.,32.,24.,-3.),(-18.,34.,25.,-3.),(-12.,30.,23.,-2.),
              (-8.,21.,17.,-1.),(-7.,4.,5.,0.)]


def body_edges(Q):
    left=[];right=[]
    for y,rx,rz,z in BODY_RINGS:
        pts=[Q((rx*math.sin(a),y,z+rz*math.cos(a))) for a in (math.tau*i/48 for i in range(48))]
        left.append(min(pts,key=lambda q:q[0]));right.append(max(pts,key=lambda q:q[0]))
    return left,right


def draw_body(c,p,yaw,Q,depth):
    root=Q((0.,-35.,0.))
    with c.part('body',at=root,key=('body',yaw,round(p.dead,3))):
        if c.cached:return
        left,right=body_edges(Q)
        def L(q):return (q[0]-root[0],q[1]-root[1])
        contour=[L(q) for q in left+right[::-1]]
        shape(c,contour,DEEP,INK,1.8)
        # Contour-following colour masses, with a warm belly and a cool
        # lower reflected shadow. No detached circular highlight decal.
        def inset(l,r,u,v,dy):
            return L((mix(l[0],r[0],u),mix(l[1],r[1],v)+dy))
        ls=[];rs=[]
        for i,(l,r) in enumerate(zip(left,right)):
            k=math.sin(math.pi*i/(len(left)-1))
            ls.append(inset(l,r,.07*k,.08*k,-.3))
            rs.append(inset(l,r,1-.08*k,.93, -2.4*k))
        ls[-1]=(ls[-1][0],ls[-1][1]-2.4);rs[-1]=(rs[-1][0],rs[-1][1]-2.4)
        shape(c,ls+rs[::-1],SHADE,None)
        ls=[];rs=[]
        for i,(l,r) in enumerate(zip(left,right)):
            k=math.sin(math.pi*i/(len(left)-1))
            ls.append(inset(l,r,.16*k,.15*k,-.2-2*k))
            rs.append(inset(l,r,1-.10*k,.85,-3.5*k))
        ls[-1]=(ls[-1][0],ls[-1][1]-4.0);rs[-1]=(rs[-1][0],rs[-1][1]-4.0)
        shape(c,ls+rs[::-1],GOLD,None)
        # Soft, irregular warm light on the forward belly.
        shape(c,[L(Q(q)) for q in [(-9,-56,12),(-17,-43,16),(-22,-28,17),(-15,-17,20),
                    (4,-14,23),(17,-24,20),(14,-43,14),(5,-55,13)]],LIGHT,None)
        for x,y,z,r in [(-9,-52,12,1.1),(7,-46,16,.8),(-19,-36,17,1.2),
                         (15,-31,21,1.05),(-6,-25,24,.85),(6,-18,24,.65),
                         (-23,-20,17,.85),(19,-21,20,.75),(-4,-42,18,.65)]:
            if depth((x,y,z))<depth((0,y,0))+2:continue
            q=L(Q((x,y,z)));c.oval(q,r,r*.65,CREASE,None,angle=18)


def draw_ear(c,p,yaw,Q,side,far):
    at=Q((side*13.,-68.,-1.))
    with c.part(('left' if side<0 else 'right')+'_ear',at=at,parent='body',key=('ear',side,yaw,far)):
        if c.cached:return
        c.oval((0,0),4.8,6.1,EAR if not far else SHADE,INK,1.25,angle=-side*18)
        c.oval((0,.5),2.6,3.7,SHADE,CREASE,.8)
        c.spline_line([(-1.3,2),(-1.4,-.9),(.6,-2.1),(1.7,-.4)],LIGHT,.9,steps=4)


def draw_hair(c,p,yaw,Q):
    at=Q((0,-75.,-3.))
    with c.part('hair',at=at,parent='body',key=('hair',yaw,round(p.dead,2),round(p.sway,2))):
        if c.cached:return
        for j,(x,z,dx,dz,h) in enumerate([(-6,-5,-16,-9,14),(-3,-6,-9,-17,21),
                  (0,-7,-1,-19,27),(3,-6,10,-14,23),(6,-5,15,-8,16)]):
            s=p.sway*(j-2)*.9
            pts=[(x,-75,z),(x+dx*.25,-75-h*.48,z+dz*.5),
                 (x+dx*.80+s,-75-h,z+dz),(x+dx*1.15+s,-75-h*.94,z+dz*1.15),
                 (x+dx*1.18+s,-75-h*.78,z+dz*1.12)]
            q=[Q(v) for v in pts];q=[(v[0]-at[0],v[1]-at[1]) for v in q]
            c.spline_line(q,HAIR,1.05,steps=6)
            c.spline_line(q[:2],SHADE,1.8,steps=5)


def draw_eye(c,p,yaw,Q,side,far):
    at=Q((side*12.4,-81.0,6.8))
    with c.part(('left' if side<0 else 'right')+'_eye',at=at,parent='body',key=('eye',side,yaw,round(p.blink,2),round(p.reach,2),far)):
        if c.cached:return
        r=8.2 if not far else 7.6
        c.oval((0,3.0),r+1.1,r+2.3,GOLD,INK,1.1)
        if p.blink>.94:
            c.spline_line([(-r,0),(0,1.3),(r,0)],INK,1.3,steps=6);return
        h=r*(1-.85*p.blink)
        c.oval((0,0),r,h,EYE_SHADE,INK,1.25)
        c.oval((-.65,-h*.15),r*.85,h*.78,EYE,None)
        px=math.sin(math.radians(yaw))*r*.40 + .65*p.reach
        py=-h*.10
        c.oval((px,py),2.65,max(.6,2.8*(1-.75*p.blink)),PUPIL,None)
        c.disk((px-.85,py-.85),.85,'#ffffff',None)


def draw_mouth(c,p,yaw,Q):
    at=Q((0.,-53.5,15.))
    with c.part('mouth',at=at,parent='body',key=('mouth',yaw,round(p.mouth,2))):
        if c.cached:return
        w=7.5*(.65+.35*abs(math.cos(math.radians(yaw))))
        h=.9+3.2*p.mouth
        shape(c,[(-w,-1),(-w*.35,.5),(w*.42,-.1),(w,-2.4),(w*.56,h),(-w*.45,h*.8)],MOUTH,INK,.85)
        if p.mouth>.45:c.oval((.4,h*.52),w*.50,h*.35,'#d58271',None)
        c.spline_line([(-w*.8,h*.5),(0,h+1.3),(w*.8,h*.45)],LIGHT,1.2,steps=5)


# Each knot is (lateral, down, forward, radius). The resting shape has
# a slight anatomical sideways curl, so it reads from the front as well.
REST = [(0,-65,11,10.0),(2,-74,26,10.6),(5,-89,39,10.8),
        (10,-103,53,10.5),(16,-107,67,9.8),(22,-99,79,9.0),
        (25,-85,80,8.0),(24,-72,72,7.1),(25,-61,65,6.2),
        (30,-49,72,5.1),(36,-50,85,4.2),(35,-61,89,3.1),(30,-63,81,1.8)]
REACH = [(0,-65,11,10.0),(2,-73,25,10.6),(4,-80,40,10.8),
         (6,-82,56,10.5),(8,-79,73,9.8),(10,-72,87,9.0),
         (12,-62,99,8.0),(14,-51,108,7.1),(16,-39,111,6.2),
         (18,-29,108,5.1),(19,-29,97,4.2),(20,-38,94,3.1),(19,-43,100,1.8)]
OPEN_TIP = [(18,-33,112,5.1),(19,-26,113,4.2),(20,-20,111,3.1),(19,-16,108,1.8)]


def sample_knots(knots,steps=5):
    out=[]
    for i in range(len(knots)-1):
        a,b,d,e=(knots[max(0,i-1)],knots[i],knots[i+1],knots[min(len(knots)-1,i+2)])
        for j in range(steps):out.append(tuple(catmull_rom(*v,j/steps) for v in zip(a,b,d,e)))
    return out+[knots[-1]]


def path_length(path):return sum(math.dist(a[:3],b[:3]) for a,b in zip(path,path[1:]))
REST_LENGTH=path_length(sample_knots(REST))


def nose_path(p):
    # Opening and closing the tip is separate from extending the whole nose.
    reach=REACH[:-4]+[tuple(mix(a,b,p.grip) for a,b in zip(o,g)) for o,g in zip(OPEN_TIP,REACH[-4:])]
    knots=[]
    for i,(a,b) in enumerate(zip(REST,reach)):
        x,y,z,r=(mix(v,w,p.reach) for v,w in zip(a,b))
        u=i/(len(REST)-1)
        x+=p.sway*2.2*u*u
        y+=p.sway*3.6*math.sin(math.pi*u)*u
        z+=p.sway*2.2*u
        if p.dead:
            # A relaxed droop, with the root still attached to the face.
            y=mix(y,-61+37*math.sin(math.pi*u*.8),p.dead)
            z=mix(z,11+47*math.sin(math.pi*u*.88),p.dead)
            x=mix(x,24*u,p.dead)
        knots.append((x,y,z,r))
    path=sample_knots(knots)
    if not p.dead:
        # Keep the soft appendage approximately inextensible through the
        # transition rather than linearly shrinking it between poses.
        ratio=REST_LENGTH/max(1.,path_length(path));root=path[0]
        path=[tuple(root[j]+(q[j]-root[j])*ratio for j in range(3))+(q[3],) for q in path]
    return path


def draw_nose(c,p,yaw,Q):
    path=nose_path(p);at=Q(path[0][:3])
    with c.part('nose',at=at,parent='body'):
        points=[Q(q[:3]) for q in path]
        points=[(q[0]-at[0],q[1]-at[1]) for q in points]
        radii=[q[3]*(1-.10*p.dead) for q in path]
        normals=[]
        for i in range(len(points)):
            a=points[max(0,i-1)];b=points[min(len(points)-1,i+1)]
            dx,dy=b[0]-a[0],b[1]-a[1];L=max(.001,math.hypot(dx,dy))
            normals.append((-dy/L,dx/L))
        def edge(i,u):
            x,y=points[i];nx,ny=normals[i];r=radii[i]
            return x+nx*r*u,y+ny*r*u
        # Continuous variable-radius stroke. Round joins eliminate seams
        # when the curled tip overlaps its own projected contour.
        for extra,color in [(1.0,INK),(0.,NOSE_SHADE)]:
            for i,(x,y) in enumerate(points):
                r=radii[i]+extra
                if i:
                    prev=points[i-1];pr=radii[i-1]+extra
                    c.line([prev,(x,y)],color,pr+r)
                c.disk((x,y),r,color,None)
        # Follow the surface rather than painting detached oval highlights.
        # The highlight stays on the upper/left-facing side of each bend.
        for i in range(1,len(points)):
            # Smooth light band with a slight longitudinal fade at the tip.
            s=-.22 if yaw>=0 else .22
            a=edge(i-1,s);b=edge(i,s)
            c.line([a,b],NOSE,(radii[i-1]+radii[i])*.76)
            c.disk(b,radii[i]*.76,NOSE,None)
        for i in range(1,len(points)):
            s=-.43 if yaw>=0 else .43
            a=edge(i-1,s);b=edge(i,s)
            c.line([a,b],NOSE_LIGHT,(radii[i-1]+radii[i])*.37)
            c.disk(b,radii[i]*.37,NOSE_LIGHT,None)
        # Small transverse creases are skin folds, not separate rigid rings.
        for i in (5,11,18,24,31,38,45,51,56):
            a=edge(i,-.70);b=edge(i,.10);d=edge(i,.80)
            tx=points[i+1][0]-points[i-1][0];ty=points[i+1][1]-points[i-1][1]
            L=max(.001,math.hypot(tx,ty));bend=radii[i]*.26
            b=(b[0]+tx/L*bend,b[1]+ty/L*bend)
            c.spline_line([a,b,d],CREASE,.65,steps=5)
        # A tiny nostril follows the rounded tip, without a separate snout.
        x,y=points[-1];nx,ny=normals[-1]
        c.oval((x-.35*nx,y-.35*ny),.7,.5,CREASE,None,angle=math.degrees(math.atan2(ny,nx)))


def limb_segment(c,name,a,b,r0,r1,parent,far):
    dx,dy=b[0]-a[0],b[1]-a[1];L=max(.2,math.hypot(dx,dy));angle=math.degrees(math.atan2(dy,dx))
    with c.part(name,at=a,degrees=angle,parent=parent,key=('limb',name,round(L,2),r0,r1,far)):
        if c.cached:return
        shape(c,[(-r0*.7,-r0),(L*.5,-mix(r0,r1,.5)),(L,-r1),(L+r1*.7,0),
                 (L,r1),(L*.5,mix(r0,r1,.5)),(-r0*.7,r0),(-r0,0)],SHADE if far else GOLD,INK,1.2)
        c.spline_line([(0,-r0*.48),(L*.5,-mix(r0,r1,.5)*.52),(L,-r1*.4)],GOLD if far else LIGHT,1.1,steps=4)


def draw_arm(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_arm'
    s=math.sin(math.tau*p.cycle+(0 if side<0 else math.pi))*p.stride
    root=(side*20.,-42.,2.)
    elbow=(side*25.,-31.+2*s,7.-3*s)
    hand=(side*15.,-32.+3*s,20.+2*s)
    a,b,d=map(Q,(root,elbow,hand))
    with c.part(name,at=a,parent='body'):
        pts=[(0,0),((b[0]-a[0])*.8,(b[1]-a[1])*.8),
             (b[0]-a[0],b[1]-a[1]),(d[0]-a[0],d[1]-a[1])]
        fill=SHADE if far else GOLD
        c.spline_line(pts,INK,8.0,steps=7)
        c.disk((0,0),4.,INK,None)
        c.spline_line(pts,fill,5.8,steps=7)
        c.disk((0,0),2.9,fill,None)
        c.spline_line([(x-.6,y-.9) for x,y in pts],GOLD if far else LIGHT,1.6,steps=6)
    with c.part(name+'_hand',at=d,parent=name,key=('hand',yaw,side,far)):
        if c.cached:return
        # Small palm with four rounded digits, oriented toward the belly.
        fill=SHADE if far else GOLD
        direction=1 if (side<0 and yaw>=0) or (side>0 and yaw<0) else -1
        c.oval((0,0),4.8,4.3,fill,INK,1.0)
        for x,y in [(4,-4.5),(7,-.8),(6.2,3.2),(2.7,5.4)]:
            end=(direction*x,y)
            c.spline_line([(direction*1.5,0),(direction*x*.65,y*.65),end],INK,3.8,steps=4)
            c.spline_line([(direction*1.5,0),(direction*x*.65,y*.65),end],fill,2.45,steps=4)
        c.oval((-.7,-.9),3.0,2.3,LIGHT if not far else GOLD,None)


def draw_leg(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    step,lift=GAIT.foot_offset(p.cycle,0 if side<0 else .5)
    hip=(side*16.,-15.,-2.)
    goal=(side*(16.+6*p.dead),-3.-lift*p.stride,step*p.stride+4.)
    knee,ankle=two_bone_ik_spatial(hip,goal,10.,9.,(side*.25,0.,-1.),fold_margin=.3,extension_margin=.3)
    a,b,d=map(Q,(hip,knee,ankle))
    limb_segment(c,name+'_upper',a,b,5.2,4.0,'body',far)
    limb_segment(c,name+'_lower',b,d,4.0,3.5,name+'_upper',far)
    with c.part(name+'_foot',at=d,parent=name+'_lower',key=('foot',yaw,side,far)):
        if c.cached:return
        P,_=yaw_camera(yaw,0.,depth_to_y=.13)
        fill=SHADE if far else GOLD
        # Rounded, padded foot with a broad toe end rather than a claw.
        centre=P((0,0,4.)); toe=P((0,1,11.))
        angle=math.degrees(math.atan2(toe[1]-centre[1],toe[0]-centre[0]))
        rx=6.7+2.6*abs(math.sin(math.radians(yaw)))
        c.oval(centre,rx,4.2,fill,INK,1.3,angle=angle*.3)
        c.oval((centre[0]-.6,centre[1]-1.2),rx*.78,2.3,GOLD if far else LIGHT,None,angle=angle*.3)
        for x in (-2.5,2.5):
            c.spline_line([P((x,-.4,8)),P((x*1.1,1.2,10)),P((x*1.2,2.2,11))],CREASE,.8,steps=4)


def view_frame(p,yaw):
    Q,depth=local_camera(yaw,p)
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.contour = cartoon(INK)
    far,near=sorted((-1,1),key=lambda s:depth((s*20,0,0)))
    draw_leg(c,p,yaw,Q,far,abs(yaw)>12.)
    draw_leg(c,p,yaw,Q,near,False)
    if abs(yaw)>=24.:draw_arm(c,p,yaw,Q,far,True)
    draw_hair(c,p,yaw,Q)
    draw_ear(c,p,yaw,Q,far,True)
    draw_body(c,p,yaw,Q,depth)
    draw_ear(c,p,yaw,Q,near,False)
    draw_eye(c,p,yaw,Q,far,abs(yaw)>15.)
    draw_nose(c,p,yaw,Q)
    draw_mouth(c,p,yaw,Q)
    draw_eye(c,p,yaw,Q,near,False)
    if abs(yaw)<24.:draw_arm(c,p,yaw,Q,far,False)
    draw_arm(c,p,yaw,Q,near,False)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        0. if row.startswith('front_') else (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'hair':'body','nose':'body','mouth':'body'}
for side in ('left','right'):
    TRACK_PARENTS.update({side+'_ear':'body',side+'_eye':'body'})
    name=side+'_arm'
    TRACK_PARENTS.update({name:'body',name+'_hand':name})
    name=side+'_leg'
    TRACK_PARENTS.update({name+'_upper':'body',name+'_lower':name+'_upper',name+'_foot':name+'_lower'})


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
