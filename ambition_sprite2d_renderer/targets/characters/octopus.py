"""An octopus with eight flexible arms, a mantle, and a siphon.

The arm roots and curves use body coordinates. Project the same pose into
five views. Each arm has its own part track. Its local raster changes when
it bends; do not bake all eight arms into one image. Water, ink projectiles,
and grappling are gameplay tasks.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    frame_phase as phase, rotate_point as rot, smoothstep as smooth, smooth_track as track,
)
from ...core.curves import bezier
from ._history_modern_kit import tapered
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'octopus'
FRAME_SIZE = (320, 248)
CX, GROUND = 160., 212.
BODY_BOX = (117, 65, 203, 199)
TURN_YAWS = (-90, -45, 0, 45, 90)
SIDE_YAW = 90
ARM_COUNT = 8
SAMPLE_MS = 80
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 400, 320, 480
BASE_ROWS = [('idle', 8, 120), ('walk', 10, 90), ('turnaround', 5, 90),
             ('notice', 5, 80), ('windup', 5, 80), ('attack_side', 15, 80),
             ('swim', 10, 90), ('ink', 8, 85), ('hit', 5, 80),
             ('death', 8, 100), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'swim'}

INK = '#46262c'
SKIN = '#bb6853'
SHADE = '#914a46'
DEEP = '#6c3a3c'
LIGHT = '#dc9370'
PALE = '#edb58c'
BELLY = '#d49b80'
CUP = '#efc6a4'
CUP_SHADE = '#b67c6b'
CUP_HOLE = '#84504b'
EYE = '#e4bd65'


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    bob: float = 0.
    mantle: float = 0.
    reach: float = 0.
    curl: float = 0.
    swim: float = 0.
    blink: bool = False
    slump: float = 0.
    ink: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        k = smooth(ms / WINDUP_MS)
        return Pose(bob=-6*k, reach=-.65*k, curl=.8*k, mantle=5*k)
    if ms < WINDUP_MS+ACTIVE_MS:
        t = (ms-WINDUP_MS)/ACTIVE_MS
        return Pose(bob=track(t, [(0,-6),(.32,-10),(1,0)]),
                    reach=track(t, [(0,-.65),(.32,1),(1,.8)]),
                    curl=track(t, [(0,.8),(.4,-.25),(1,1)]),
                    mantle=track(t, [(0,5),(.4,-7),(1,0)]))
    k = 1-smooth((ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(reach=.8*k, curl=k)


def pose(row, i, n):
    t = phase(i,n,row in LOOPS)
    q = math.tau*t
    if row == 'idle':
        return Pose(gait=t, bob=1.3*math.sin(q), mantle=2*math.cos(q), blink=i==n-2)
    if row == 'walk':
        return Pose(gait=t, stride=1., bob=2*math.cos(2*q), mantle=2*math.sin(2*q))
    if row == 'turnaround':
        return Pose()
    if row == 'notice':
        k=math.sin(math.pi*t)
        return Pose(bob=-5*k,mantle=5*k,curl=.35*k)
    if row in ('windup','attack_side'):
        return attack_pose(i*SAMPLE_MS)
    if row == 'swim':
        return Pose(gait=t, swim=1., bob=-25+4*math.sin(q), mantle=5*math.cos(q),
                    curl=.45+.35*math.sin(q),stride=.6)
    if row == 'ink':
        k=math.sin(math.pi*t)
        return Pose(bob=-3*k,mantle=-8*k,curl=.4*k,ink=k)
    if row == 'hit':
        k=math.sin(math.pi*t)
        return Pose(bob=4*k,mantle=-6*k,curl=.85*k,blink=k>.3)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=39*k,mantle=-22*k,curl=.55*k,slump=k,blink=k>.25)
    raise ValueError(row)


def camera(yaw):
    a=math.radians(yaw)
    f,c=math.sin(a),math.cos(a)
    def depth(point):
        u,_,z=point
        return z*c-u*f
    def project(point):
        u,y,z=point
        return (CX+u*c+z*f,y+.22*depth(point))
    return project,depth


def arm_angle(j):
    return math.tau*(j+.5)/ARM_COUNT


def hub(p):
    return (0.,GROUND-51+p.bob,0.)


def arm_root(p,j):
    a=arm_angle(j)
    return (24*math.sin(a),hub(p)[1]+5,22*math.cos(a))


def arm_path(p,j):
    """Get a smooth arm from a fixed root to a moving tip in body space."""
    a=arm_angle(j)
    root=arm_root(p,j)
    q=math.tau*p.gait+j*math.pi*.75
    handed=1 if j%2==0 else -1
    # Alternate the lift phase and sweep during the crawl.
    lift=max(0.,math.sin(q))*p.stride
    stroke=math.cos(q)*p.stride
    reach=p.reach*max(0.,math.cos(a))
    radius=(91,105,88,99,96,89,104,94)[j]+32*reach-9*p.slump
    twist=handed*(.13+.12*math.sin(q)+.34*p.curl)+.16*stroke
    floor=GROUND-7-14*lift-28*max(0.,reach)
    if p.swim:
        # The mantle leads, the arms trail, and each tip pulses.
        floor=hub(p)[1]+27+14*math.sin(q)
        twist+=handed*.27
    if p.slump:
        floor=GROUND-6
    points=[]
    for k in range(37):
        s=k/36
        r=radius*s
        theta=a+twist*s*s+handed*(.40+.75*p.curl)*max(0.,(s-.69)/.31)**2
        u=root[0]+r*math.sin(theta)
        z=root[2]+r*math.cos(theta)+22*reach*s*s+9*stroke*s*s
        # The distal end lifts and curls independently of the root.
        y=root[1]+(floor-root[1])*math.sin(math.pi*.5*min(1.,s*1.7))
        y-= ((6,18,10,24,8,18,13,24)[j]+13*max(0.,p.curl)+12*max(0.,reach))*max(0.,(s-.66)/.34)**1.6
        if p.swim:
            u*=1-.40*s
            z=z*(1-.55*s)-75*s
            y+=7*math.sin(q+5*s)*s
        points.append((u,y,z))
    return points


def arm_geometry(p,j,yaw):
    project,_=camera(yaw)
    return [project(q) for q in arm_path(p,j)]


def _lerp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def _local_arm(c,points,widths,far,under):
    """Draw a tapered muscular arm with paired suckers on its underside."""
    left,right=tapered(points,widths)
    skin=SHADE if far else SKIN
    shadow=DEEP if far else SHADE
    # The outline is continuous from the root to the tip.
    c.poly(left+right[::-1],skin,INK,1.55)
    edge=left if under else right
    opposite=right if under else left
    inner=[_lerp(a,b,.49) for a,b in zip(edge,opposite)]
    c.poly(edge[2:]+inner[2:][::-1],BELLY if not far else CUP_SHADE,None)
    shade_edge=[_lerp(a,b,.20) for a,b in zip(opposite,edge)]
    c.poly(opposite[2:-1]+shade_edge[2:-1][::-1],shadow,None)
    hi=[_lerp(a,b,.27) for a,b in zip(opposite,edge)]
    c.line(hi[4:24],LIGHT if not far else SKIN,1.35)
    # Two staggered rows. The shallow row is partly hidden by the arm edge.
    for row in range(2):
        for k in range(6+row*2,35,4):
            w=widths[k]
            if w<3.7:
                continue
            pos=_lerp(edge[k],opposite[k],.14+.23*row)
            tangent=math.degrees(math.atan2(points[k+1][1]-points[k-1][1],points[k+1][0]-points[k-1][0]))
            rx=max(1.,w*.19); ry=max(.75,w*(.13 if row else .15))
            c.oval(pos,rx,ry,CUP if not far else BELLY,CUP_SHADE,.65,tangent)
            c.oval(pos,rx*.43,ry*.48,CUP_HOLE,None,angle=tangent)
    # A few freckles, not a second outline.
    for k in (6,11,16,21):
        pos=_lerp(opposite[k],edge[k],.39)
        c.disk(pos,max(.6,widths[k]*.060),shadow,None)


def draw_arm(c,p,j,yaw,far):
    pts=arm_geometry(p,j,yaw)
    root=pts[0]
    # Keep the root pivot and the arm direction separate from its local bend.
    a=math.degrees(math.atan2(pts[9][1]-root[1],pts[9][0]-root[0]))
    local=[rot((x-root[0],y-root[1]),-a) for x,y in pts]
    widths=[(25*(1-k/36)**1.17+1.8) for k in range(37)]
    # The visible sucker edge is on the lower side of the proximal arm.
    under=math.cos(math.radians(a))>=0
    # A changing curve is a deforming part, not a persistent cache entry.
    with c.part(f'arm_{j}',at=root,degrees=a):
        _local_arm(c,local,widths,far,under)


def mantle_art(c,yaw,shape):
    """A muscular, pear-shaped mantle. Its posterior tip is behind the head."""
    f=math.sin(math.radians(yaw))
    sign=1 if f>=0 else -1
    side=abs(f)
    def P(x,y):return (x*sign,y)
    def C(points,fill,edge=None,w=1.8):curve(c,[P(*q) for q in points],fill,edge,w)
    # The rear of the mantle expands in profile. The front is narrower.
    back=-15-20*side
    top=-40-shape*.55
    C([(back-18,-7),(back-29,-26),(back-16,top-7),(back+3,top-6),
       (back+26,top-8),(30,-31),(34,-8),
       (39,14),(24,35),(4,39),
       (-18,40),(back-18,19),(back-18,-7)],SKIN,INK,2.1)
    C([(back-16,-5),(back-23,12),(-20,32),(4,38),
       (22,37),(31,25),(34,12),
       (17,25),(-7,24),(back-16,-5)],SHADE)
    C([(back-14,-11),(back-17,-28),(back-1,top-2),(back+10,top),
       (back+27,top-1),(18,-28),(19,-17),
       (5,-29),(back-6,-23),(back-14,-11)],LIGHT)
    # Irregular chromatophore marks follow the top of the mantle.
    for x,y,r in ((-24,-19,2.0),(-15,-27,1.3),(-5,-29,1.8),(7,-26,1.1),
                  (17,-17,1.6),(-19,-5,1.5),(-8,-10,1.1),(6,-16,1.4),
                  (23,-5,1.4),(-28,3,1.2),(-10,4,1.7),(13,7,1.2)):
        c.oval(P(x-side*8,y),r,r*.72,SHADE,None)
    c.line([P(-14,28),P(-4,31),P(9,30)],DEEP,1.25)


def head_art(c,yaw,blink):
    f=math.sin(math.radians(yaw)); side=abs(f); sign=1 if f>=0 else -1
    def P(x,y):return (sign*x,y)
    def C(points,fill,edge=None,w=1.8):curve(c,[P(*q) for q in points],fill,edge,w)
    outline=[(-35,1),(-39,-17),(-19,-26),(1,-25),
             (22,-27),(38,-13),(38,3),
             (40,16),(25,27),(4,26),
             (-14,28),(-30,19),(-35,1)]
    C(outline,SKIN)
    # Keep the connection to the mantle open. The two lower arcs are the
    # free edges of the head; the top edge lies inside the mantle.
    c.line([P(*q) for q in bezier(outline[6],*outline[7:10])+
        bezier(outline[9],*outline[10:13])[1:]],INK,1.8)
    c.line([P(*q) for q in bezier(outline[3],*outline[4:7])[7:]],INK,1.8)
    C([(-32,2),(-30,16),(-14,25),(5,25),
       (19,25),(30,17),(34,10),
       (14,17),(-18,17),(-32,2)],SHADE)
    C([(-28,-6),(-21,-20),(-6,-21),(7,-20),
       (18,-22),(28,-13),(27,-8),
       (9,-15),(-11,-12),(-28,-6)],LIGHT)
    # Eyes sit on the lateral lobes, not on the top of the mantle.
    eyes=[(-19+24*side,-4,10-1.1*side)]
    if side<.92:
        eyes.append((19+9*side,-5,10*(1-.60*side)))
    for x,y,rx in eyes:
        c.oval(P(x,y),rx+2.5,8.5,SKIN,None)
        c.oval(P(x,y+1),rx+1.4,6.6,DEEP,None)
        if blink:
            c.line([P(x-rx,y),P(x,y+2),P(x+rx,y)],INK,2.0)
        else:
            c.oval(P(x,y),rx,5.5,EYE,INK,1.15)
            c.oval(P(x+1.5*side,y+.4),rx*.73,1.65,INK,None)
            c.disk(P(x-rx*.38,y-2.4),1.4,'#fff0bb',None)
            c.line([P(x-rx-1,y-3),P(x,y-5),P(x+rx,y-3)],DEEP,1.7)
    for x,y,r in ((-23,10,1.3),(-20,14,1.0),(-16,10,1.0),(23,12,1.1),(17,15,1.3)):
        c.disk(P(x,y),r,DEEP,None)


def siphon_art(c,yaw,pulse):
    f=math.sin(math.radians(yaw)); side=abs(f); sign=1 if f>=0 else -1
    def P(x,y):return (sign*x,y)
    curve(c,[P(*q) for q in [(-9,-5),(-6,-10),(4,-10),(9,-5),
        (12,-1),(13,4+3*pulse),(9,8+4*pulse),
        (1,13),(-8,8),(-9,-5)]],BELLY,INK,1.3)
    c.oval(P(3*side,5+2*pulse),4.6,3.0+1.7*pulse,DEEP,INK,1.1)
    c.line([P(-5,-4),P(-2,0),P(1,1)],PALE,1.3)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    project,depth=camera(yaw)
    base=hub(p)
    # Sort by the depth of the root and middle of the arm. The eight
    # anatomical identities remain fixed when the camera turns.
    def arm_depth(j):
        path=arm_path(p,j)
        return .7*depth(path[0])+.3*depth(path[18])
    order=sorted(range(ARM_COUNT),key=arm_depth)
    for j in order[:4]:draw_arm(c,p,j,yaw,True)
    # Shift the mantle backwards as a single volume; draw the head in front.
    tilt=math.sin(math.radians(yaw))*(4-49*p.swim-28*p.slump)
    m=project((0.,base[1]-47+9*p.swim+12*p.slump,-18-25*p.swim))
    h=project((0.,base[1]-15-5*p.swim,4.))
    form=round(p.mantle)
    with c.part('mantle',key=('mantle',yaw,form),at=m,degrees=tilt):
        mantle_art(c,yaw,form)
    with c.part('head',key=('head',yaw,p.blink),at=h,degrees=tilt*.35):
        head_art(c,yaw,p.blink)
    for j in order[4:]:draw_arm(c,p,j,yaw,False)
    # The funnel is below the eye and stays on the head, above the arm web.
    sp=project((0.,base[1]+3,14.))
    pulse=round(p.ink*4)/4
    with c.part('siphon',key=('siphon',yaw,pulse),at=sp,degrees=-math.sin(math.radians(yaw))*20):
        siphon_art(c,yaw,pulse)
    return c.finish(ground_lock=not p.swim)


def _render_frame(row,i,n):
    left=row in MIRROR_OF
    base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(base,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Octopus','Blob','Standard','Medium','Crawl',
    ['aquatic','cephalopod','eight_arms'],
    'An octopus with eight muscular arms and paired suckers. It crawls and swims, reaches with its arms, and expels ink.')
ACTOR_METADATA['tags']=['enemy','aquatic']
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}
TRACK_PARENTS={'head':'mantle','siphon':'head',**{f'arm_{j}':'head' for j in range(ARM_COUNT)}}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
