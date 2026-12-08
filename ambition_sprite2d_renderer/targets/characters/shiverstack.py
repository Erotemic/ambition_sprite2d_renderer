"""Shiverstack, a field-bound colony of independently motile mineral shells.

The shells are separate organs rather than segments of a solid body. Their
individual pivots, field bridges and jointed manipulators are runtime parts.
These poses express intent; the game owns levitation, damage and movement.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, rotate_point, yaw_camera, frame_phase, smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'shiverstack'
FRAME_SIZE = (288, 288)
CX, GROUND = 144., 274.
BODY_BOX = (91, 36, 197, 247)
YAW = 55.
BASE_ROWS = [('idle', 20, 65), ('walk', 20, 55), ('run', 16, 50),
             ('turnaround', 15, 45), ('talk', 20, 65), ('notice', 9, 65),
             ('windup', 12, 55), ('attack_side', 16, 50), ('guard', 10, 60),
             ('hit', 8, 65), ('death', 18, 65), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS if r != 'turnaround']
LOOPS = {'idle', 'walk', 'run', 'talk'}
TWEENS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
ACTOR_METADATA = {
    'actor': {'character_id':'npc_shiverstack','display_name':'Shiverstack'},
    'body': {'body_plan':'Floating','body_kind':'Standard','mass_class':'Medium',
             'locomotion_hint':'Hover','traits':['alien','floating','colonial','mineralized']},
    'visual': {'default_pose':'idle','portrait':{'animation':'talk','frame':0}},
    'tags':['alien','townsfolk'],
    'authoring_description': ('A colonial alien composed of five distinct levitating mineral-organic '
        'organs. It communicates with field pulses and moves by altering the spacing, offset and '
        'attitude of its shells. Its paired manipulators grow from sockets on the second organ.'),
    'animation_bindings': {k:{'animation':v,'events':[]} for k,v in (
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('dialogue.talk','talk'),
        ('combat.notice','notice'),('combat.windup','windup'),
        ('action.melee.primary','attack_side'),('combat.hurt','hit'),('combat.death','death'))},
}

INK = '#28212f'
BASALT = '#383040'
PLUM = '#634450'
MAUVE = '#9d6972'
COPPER = '#ad775b'
GOLD = '#d5a16b'
SAND = '#d5b18b'
IVORY = '#f0d8b7'
OPAL = '#b2c9bb'
LILAC = '#c1a6b7'
GLINT = '#fff3d5'
VERDIGRIS = '#315d5b'
TEAL = '#529f91'
MINT = '#9ce8cb'
LIGHT = '#d9fff2'


@dataclass(frozen=True)
class Shell:
    """An individual organ, with its own dimensions and sculpted silhouette."""
    radius_x: float
    radius_z: float
    rise: float
    thickness: float
    phase: float
    y: float
    offset: float
    base: str


# The top organ houses the largest sensory structures, the middle ones carry
# smaller distributed senses, and the narrow root organ anchors the field.
SHELLS = (
    Shell(43, 28, 22, 12, .55, -74, -2, IVORY),
    Shell(36, 23,  8, 12, 2.0, -29, 2, SAND),
    Shell(29, 26,  7, 11, 3.4,  12, -3, OPAL),
    Shell(25, 15,  6,  9, 4.8,  48,  2, LILAC),
    Shell(18, 16,  6, 21, 6.0,  79, -1, IVORY),
)


def mix(a, b, t):
    t=max(0.,min(1.,t))
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


def shape(c, pts, fill, edge=INK, w=1.2):
    c.spline_polygon(pts,fill,edge,w,steps=5)


def stroke(c, pts, fill, w=1.):
    c.spline_line(pts,fill,w,steps=5)


def shell_point(s, theta, r, bottom=0.):
    """One sculpted shell in object coordinates (lateral, down, forward)."""
    # Asymmetric overlapping shell lobes, not identical elliptical disks.
    lobes=4 if s.phase>4. and s.thickness<18 else 3
    ripple = 1 + .19*math.cos(lobes*theta+s.phase) + .085*math.sin(5*theta-s.phase)
    x=s.radius_x*r*ripple*math.cos(theta)
    z=s.radius_z*r*ripple*math.sin(theta)
    if bottom:
        x*=1-.45*bottom if s.thickness>18 else 1-.16*bottom
        z*=1-.55*bottom if s.thickness>18 else 1-.18*bottom
        y=s.thickness*bottom + 1.6*math.sin(theta*3+s.phase)*r
    else:
        crest=(1-r*r)**1.2
        y=-s.rise*crest*(.91+.09*math.cos(2*theta+s.phase))
        y+=3.6*r*r*math.sin(theta*3+s.phase)
    return (x,y,z)


def shell_art(c, k, yaw):
    s=SHELLS[k]
    P,depth=yaw_camera(yaw,0,depth_to_y=.34)
    N=48
    angles=[math.tau*i/N for i in range(N)]
    def Q(t,r=1.,bot=0.):return P(shell_point(s,t,r,bot))
    def ring(r,bot=0.):return [Q(t,r,bot) for t in angles]
    outer=ring(1); lower=ring(1,1.)
    # Draw the continuous lower hull first, then the visible bevels. The
    # tapered underside is especially deep on the anchor organ.
    c.poly(lower,BASALT,INK,1.6)
    faces=[]
    for i,t in enumerate(angles):
        u=angles[(i+1)%N]; m=t+math.pi/N
        d=depth((math.cos(m),0,math.sin(m)))
        if d < -.05:continue
        faces.append((d,i,t,u,m))
    for d,i,t,u,m in sorted(faces):
        wall=[outer[i],outer[(i+1)%N],lower[(i+1)%N],lower[i]]
        c.poly(wall,mix(PLUM,MAUVE,.25+.5*d),None)
        # A pale mineral lip on top of darker, fleshy underside.
        c.poly([outer[i],outer[(i+1)%N],Q(u,1,.22),Q(t,1,.22)],
               mix(COPPER,GOLD,.40+.25*d),None)
        c.poly([Q(t,1,.72),Q(u,1,.72),lower[(i+1)%N],lower[i]],BASALT,None)
    # Surface is a raised ridged organ, smoothly shaded with a small number
    # of annular bands; seams below are biological divisions, not mesh lines.
    c.poly(outer,mix(s.base,COPPER,.32),INK,1.5)
    bands=(1.,.85,.66,.44,.23,.0)
    for j in range(len(bands)-1):
        a,b=bands[j:j+2]
        faces=[]
        for i,t in enumerate(angles):
            u=angles[(i+1)%N];m=t+math.pi/N
            d=depth(shell_point(s,m,a))
            # Left/front lighting, separate warm and cool mineral tones.
            light=.42+.29*math.cos(m+2.2)+.29*(1-a)+.065*math.sin(3*m+s.phase)
            color=mix(mix(PLUM,COPPER,.68),s.base,light+.06)
            if a<.45:color=mix(color,GLINT,.25)
            faces.append((d,[Q(t,a),Q(u,a),Q(u,b),Q(t,b)],color))
        for _,pts,color in sorted(faces,key=lambda v:v[0]):c.poly(pts,color,None)
    # Raised sculptural shell blades and exposed purple mineral valleys.
    # Each accent is a sector of the same projected surface, so the markings
    # stay attached to the organ when it turns. The leading crescent rim is
    # deliberately darker than its porcelain lobes.
    for j in range(3):
        t=s.phase*.62+j*math.tau/3
        angles2=[t-.48+i*.96/14 for i in range(15)]
        valley=[Q(u,.96) for u in angles2]+[Q(u,.75+.07*math.cos((u-t)*5)) for u in reversed(angles2)]
        c.poly(valley,mix(PLUM,MAUVE,.24 if j%2 else .44),None)
        stroke(c,[Q(u,.95) for u in angles2[2:-1]],GOLD,.85)
        # Turquoise filaments are grown into the recess, never a floating decal.
        stroke(c,[Q(t-.29,.88),Q(t-.12,.83),Q(t+.02,.87),Q(t+.18,.81),Q(t+.30,.88)],TEAL,1.2)
        stroke(c,[Q(t-.25,.88),Q(t-.12,.83),Q(t+.02,.87)],MINT,.65)
        c.oval(Q(t+.27,.88),1.15,.75,MINT,None)
        # Pale lobes sweep down on each side of the dark seam, following the
        # surface instead of drawing a featureless round disc.
        u=t+1.0
        patch=[Q(u-.30,.46),Q(u-.39,.70),Q(u-.28,.94),Q(u+.02,.98),
               Q(u+.22,.89),Q(u+.34,.65),Q(u+.15,.44),Q(u,.35)]
        shape(c,patch,mix(s.base,GLINT,.30),mix(COPPER,PLUM,.28),.8)
        stroke(c,[Q(u-.22,.49),Q(u-.28,.70),Q(u-.18,.89),Q(u+.04,.94)],GLINT,1.0)
    # Radial seams stop at the living edge instead of turning the entire
    # silhouette into a polygon mesh.
    for i in range(6 if k==0 else 4):
        t=s.phase*.35+i*math.tau/(6 if k==0 else 4)
        pts=[Q(t+.19*(1-r),r) for r in (.24,.40,.57,.72,.88,.98)]
        stroke(c,pts,mix(COPPER,PLUM,.52),.85)
        stroke(c,[Q(t+.065+.19*(1-r),r) for r in (.33,.49,.64,.82,.92)],GLINT,.70)
    # A fluted lower membrane is exposed under the mineral lip.
    for i in range(0,N,3):
        t=angles[i]
        if depth((math.cos(t),0,math.sin(t)))>.30:
            stroke(c,[Q(t,1,.54),Q(t+.035,1,.73),Q(t+.06,1,.89)],PLUM,.9)
    # Select visible rim features in object space. The crown has larger
    # distributed sensory organs and a raised crest; other organs have
    # smaller, individually positioned recessed eyes.
    eye_angles=((.12,1.03,1.75,2.5,3.2,4.5) if k==0 else
                (s.phase*.31, s.phase*.31+1.48, s.phase*.31+3.13, s.phase*.31+4.65))
    for t in eye_angles:
        d=depth((math.cos(t),0,math.sin(t)))
        if d<.25:continue
        x,y=Q(t,1,.44)
        rx=(5.8 if k==0 else 3.5 if k<3 else 2.3)*(.52+.48*d)
        ry=3.2 if k==0 else 2.65 if k==1 else 2.1 if k<4 else 1.7
        c.oval((x,y),rx+1.25,ry+1.,GOLD,INK,.8)
        c.oval((x,y),rx,ry,BASALT,None)
        c.oval((x+.15,y+.1),rx*.70,ry*.76,VERDIGRIS,None)
        c.oval((x+.2,y+.15),rx*.48,ry*.48,MINT,None)
        c.oval((x-rx*.24,y-ry*.26),max(.45,rx*.16),.65,LIGHT,None)
    # Small natural copper streaks and sparse turquoise pores on the top.
    for j in range(5):
        t=s.phase+j*1.17
        r=.68+.08*math.sin(j*2.4)
        x,y=Q(t,r)
        c.oval((x,y),1.4,.75,mix(VERDIGRIS,TEAL,.4),None)
        c.oval((x-.35,y-.35),.6,.4,MINT,None)
    if k==0:
        # A swept dorsal crest grows continuously from the crown; its
        # pointed leading edge makes the profile unlike the middle plates.
        crest=[P(v) for v in ((-19,-8,-12),(-15,-21,-10),(-7,-29,-4),
                              (3,-34,4),(10,-29,10),(14,-21,14),(18,-8,18),
                              (4,-15,11),(-5,-17,-2))]
        shape(c,crest,PLUM,INK,1.3)
        shape(c,[P(v) for v in ((-17,-10,-11),(-13,-20,-10),(-7,-27,-4),
                                (3,-32,4),(10,-27,10),(12,-20,13),(14,-12,15),
                                (3,-17,8),(-5,-18,-2))],IVORY,None)
        stroke(c,[P(v) for v in ((-15,-16,-10),(-7,-27,-4),(3,-32,4))],GLINT,1.2)
        stroke(c,[P(v) for v in ((3,-31,4),(10,-27,10),(13,-20,13))],GOLD,.9)
        p=P((3,-19,10));c.oval(p,3.3,3.0,BASALT,INK,.8,angle=-20)
        c.oval(p,2.0,1.8,TEAL,None,angle=-20)
        c.oval((p[0]-.5,p[1]-.6),1.,.9,MINT,None)
    if k==4:
        # A visible lower keel and divided luminous seam, rather than a foot.
        p=P((0,18,5));c.oval(p,2.2,3.2,VERDIGRIS,INK,.8)
        c.oval(p,1.1,1.9,MINT,None)


def field_art(c,k):
    """A local energy organ between neighboring shells, not a single rod."""
    # Draw a forked, curved field sheath and a bright, tapering inner cord.
    w=12.5-k*.9
    shape(c,[(-w,0),(-w*.63,6),(-w*.53,13),(-w*.87,21),(-w*.75,28),
             (w*.75,28),(w*.87,21),(w*.53,13),(w*.63,6),(w,0)],(40,91,89,180),None)
    shape(c,[(-w*.8,0),(-w*.31,7),(-w*.40,13),(-w*.13,21),(-w*.55,28),
             (w*.48,28),(w*.18,19),(w*.45,12),(w*.30,6),(w*.8,0)],TEAL,None)
    stroke(c,[(-w*.43,0),(w*.28,7),(-w*.24,14),(w*.25,21),(-w*.40,28)],MINT,3.15)
    stroke(c,[(w*.34,0),(-w*.19,7),(w*.28,14),(-w*.22,21),(w*.38,28)],LIGHT,1.9)
    # A bead of concentrated field matter with a darker outer halo.
    c.oval((0,14),4.4,5.6,VERDIGRIS,None)
    c.oval((0,14),3.0,4.3,MINT,None)
    c.oval((-.5,13),1.35,2.9,LIGHT,None)
    # Arcs cross the two strands without filling the open air on either side.
    for y in (7,21):
        stroke(c,[(-w*.82,y-1),(-w*.6,y+1),(0,y+1.8),(w*.64,y+1),(w*.82,y-1)],TEAL,1.2)
        stroke(c,[(-w*.6,y+1),(0,y+1.8),(w*.64,y+1)],MINT,.7)


def limb_art(c,L,j,far):
    """Carved shell splints surrounding soft joint tissue."""
    w=(4.8,3.7,2.9)[j]
    col=mix(SAND,PLUM,.34) if far else SAND
    shape(c,[(-w,-1),(-w*1.05,L*.30),(-w*.7,L*.62),(-w*.62,L),
             (w*.55,L),(w*.78,L*.60),(w*1.08,L*.26),(w,-1)],PLUM,INK,1.1)
    shape(c,[(-w*.95,0),(-w*.8,L*.32),(-w*.49,L*.67),(-w*.18,L*.80),
             (w*.16,L*.56),(w*.47,L*.19),(w*.44,0)],col,INK,.65)
    stroke(c,[(-w*.59,1),(-w*.52,L*.29),(-w*.26,L*.58)],IVORY,.85)
    stroke(c,[(w*.55,4),(w*.36,L*.43),(w*.49,L*.72)],MAUVE,.8)
    c.disk((0,L-.6),w*.55,BASALT,INK,.7)
    c.disk((0,L-.7),w*.29,GOLD,None)


def claw_art(c,L,far):
    shape(c,[(-2.3,-1),(-3.2,L*.25),(-2.0,L*.65),(.8,L),
             (3.,L+1.5),(1.4,L*.67),(1.1,L*.30),(2,0)],
          PLUM if far else COPPER,INK,.85)
    stroke(c,[(-1.3,0),(-1.8,L*.25),(-.9,L*.57),(1.8,L-.3)],SAND,.8)
    shape(c,[(-.4,L*.64),(1.4,L*.68),(3,L+1.5),(.9,L+.4)],MINT,INK,.55)


@dataclass(frozen=True)
class Pose:
    phase:float=0.
    bob:float=0.
    bank:float=0.
    spread:float=0.
    shift:float=0.
    reach:float=0.
    gesture:float=0.
    recoil:float=0.
    collapse:float=0.


def pose(row,t):
    a=math.tau*t
    if row=='idle':return Pose(t,bob=2.0*math.sin(a),spread=.07*math.sin(a),shift=1.5*math.sin(a))
    if row=='talk':return Pose(t,bob=1.6*math.sin(a),spread=.14+.10*math.sin(2*a),gesture=.45+.42*math.sin(a),shift=2.8*math.sin(a))
    if row in ('walk','run'):
        f=row=='run'
        return Pose(t,bob=(3 if f else 2)*math.sin(a),bank=14 if f else 7,
                    spread=.07*math.cos(a),shift=(8 if f else 4.5),reach=-.25 if f else -.12)
    if row=='notice':
        u=math.sin(math.pi*t);return Pose(t,bob=-6*u,bank=-4*u,spread=.17*u,gesture=.65*u)
    if row=='windup':
        u=smoothstep(t);return Pose(t,bob=4*u,bank=-13*u,spread=-.30*u,shift=-7*u,reach=-u)
    if row=='attack_side':
        pre=1-smoothstep(t/.30);u=smoothstep(t/.30)*(1-smoothstep((t-.52)/.48))
        return Pose(t,bob=4*pre-6*u,bank=-13*pre+10*u,spread=-.30*pre+.17*u,
                    shift=-7*pre+24*u,reach=-pre+1.3*u)
    if row=='guard':
        u=smoothstep(t/.60);return Pose(t,bob=4*u,spread=-.32*u,reach=-.85*u,bank=-5*u)
    if row=='hit':
        u=1-smoothstep(t);return Pose(t,bob=-4*u,bank=-15*u,spread=.18*u,shift=-12*u,recoil=u,reach=-.7*u)
    if row in ('death','death_idle'):
        u=smoothstep(t) if row=='death' else 1.
        return Pose(t,bob=58*u,bank=32*u,spread=-.63*u,reach=-.7*u,collapse=u)
    return Pose(t)


def between(c,name,a,b,k):
    dx,dy=sub(b,a);L=math.hypot(dx,dy)
    with c.part(name,key=('field',k),at=a,degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.05,L/28.)):
        if not c.cached:field_art(c,k)


def manipulator(c,p,root,angle,yaw,side,far):
    # Physical left and right sockets survive the turn. Use the existing
    # parent's projected attachment, not an arbitrary mirrored screen root.
    direction=math.sin(math.radians(yaw))
    out=side*math.cos(math.radians(yaw))-.48*direction
    a=math.tau*p.phase+side*.85
    g=p.gesture*(1 if side==1 else .45)
    r=p.reach*(1 if side==1 else .42)
    angles=[-out*66+9*math.sin(a),-out*32+13*math.sin(a-.9),out*16+9*math.cos(a)]
    if r>0 or g>0:
        v=smoothstep(max(r/1.3,g*.70))
        goals=[-direction*83-out*22,-direction*104,-direction*86+side*8]
        angles=[x+(y-x)*v for x,y in zip(angles,goals)]
    if r<0:
        v=min(1.,-r);angles=[x+(y-x)*v for x,y in zip(angles,[-out*27,out*48,out*85])]
    Ls=(16.,19.,13.)
    q=root
    name='right' if side==1 else 'left'
    for j,(L,d) in enumerate(zip(Ls,angles)):
        d=d*(1-p.collapse)+(side*(50+34*j))*p.collapse+angle*.4
        with c.part(f'{name}_limb{j}',key=('limb',j,far),at=q,degrees=d):
            if not c.cached:limb_art(c,L,j,far)
        q=add(q,rotate_point((0,L-1),d))
    with c.part(f'{name}_palm',key=('palm',far),at=q,degrees=d):
        if not c.cached:
            shape(c,[(-3,-4),(-4,0),(-3,4),(0,5),(3.2,3),(4,-1),(2,-4)],COPPER if far else SAND,INK,1.)
            c.oval((0,0),1.8,2.1,PLUM,None)
    for i,sign in enumerate((-1,1)):
        a=add(q,rotate_point((sign*2.4,3),d));L=11. if i==0 else 9.5
        dg=d+sign*(32+18*max(0,r)+12*g)
        with c.part(f'{name}_claw{i}',key=('claw',i,far),at=a,degrees=dg):
            if not c.cached:claw_art(c,L,far)


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    face=math.sin(math.radians(yaw));a=math.tau*p.phase
    center=(CX,GROUND-139+p.bob)
    bank=p.bank*face
    placements=[]
    for k,s in enumerate(SHELLS):
        phase=a+k*.94
        # Phase-shifted individual motion, not a rigid sprite translating.
        x=s.offset+2.4*math.sin(phase)+p.shift*face*(.56 if k==1 else .16*math.cos(k))
        y=s.y*(1+p.spread)+1.6*math.sin(phase+.8)
        if p.collapse:
            x+=p.collapse*((-1)**k)*(9+3*k)
        pos=add(center,rotate_point((x,y),bank))
        tilt=bank*.54+4.5*math.sin(phase)+p.recoil*((-1)**k)*11+p.collapse*((-1)**k)*(17+3*k)
        if k==1:tilt+=p.reach*face*9
        # Shells yaw with the actor; their independent in-plane rotations
        # retain a fixed raster during loops for stable interpolation.
        placements.append((pos,tilt))
    # Field bridges are independent tracks, stretching along the actual
    # separation. Their ends intentionally penetrate the shell surfaces.
    if p.collapse<.92:
        for k in range(len(SHELLS)-1):
            q,r=placements[k];b,s=placements[k+1]
            between(c,f'field{k}',add(q,rotate_point((0,3),r)),
                    add(b,rotate_point((0,-3),s)),k)
    q,rot=placements[1]
    P,depth=yaw_camera(yaw,0,depth_to_y=.34)
    arms=[(side,(side*29,4.,2.)) for side in (-1,1)]
    for side,v in arms:
        if depth(v)<0:manipulator(c,p,add(q,rotate_point(P(v),rot)),rot,yaw,side,True)
    # Paint top-to-bottom: on compression the lower hulls cover the lower
    # part of the preceding organ. A collapse is not a dissolving sprite.
    for k,(q,rot) in enumerate(placements):
        with c.part(f'shell{k}',key=('shell',k,round(yaw,5)),at=q,degrees=rot):
            if not c.cached:shell_art(c,k,yaw)
    for side,v in arms:
        if depth(v)>=0:manipulator(c,p,add(placements[1][0],rotate_point(P(v),placements[1][1])),placements[1][1],yaw,side,False)
    if p.collapse:
        bounds=c.visible_y_bounds()
        if bounds and (bounds[1]>=GROUND*c.s or p.collapse>.999):c.align_ground(GROUND)
    return c.finish()


def render_frame(row,i,n):
    left=row in MIRROR_OF;base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,base in LOOPS)
    yaw=-YAW+2*YAW*i/max(1,n-1) if base=='turnaround' else (-YAW if left else YAW)
    return render_pose(pose(base,t),yaw)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
        mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,tween_rows=TWEENS,
        row_looping={r:r in LOOPS for r,_,_ in BASE_ROWS})
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                                tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
