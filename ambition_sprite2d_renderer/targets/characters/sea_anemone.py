"""A sea anemone enemy with a radial crown of flexible stinging tentacles.

The column, pedal disc, oral disc, eyes and each tentacle use separate part
tracks. Tentacle roots stay on the oral disc in body coordinates. Project
these coordinates for each view. The pedal disc creeps along a surface.
Damage, venom, and surface attachment are gameplay tasks.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._history_modern_kit import tapered
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    lerp_tuple as mix, frame_phase as phase, rotate_point as rot, smoothstep as smooth, smooth_track as track,
)
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'sea_anemone'
FRAME_SIZE = (416, 320)
CX, GROUND = 208., 276.
BODY_BOX = (148, 151, 268, 277)
TURN_YAWS = (-90, -45, 0, 45, 90)
SIDE_YAW = 90
OUTER_COUNT, INNER_COUNT = 10, 6
TENTACLE_COUNT = OUTER_COUNT + INNER_COUNT
SAMPLE_MS = 80
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 480, 320, 480
BASE_ROWS = [('idle', 8, 125), ('walk', 8, 100), ('turnaround', 5, 90),
             ('notice', 5, 80), ('windup', WINDUP_MS//SAMPLE_MS, SAMPLE_MS),
             ('attack_side', (WINDUP_MS+ACTIVE_MS+RECOVER_MS)//SAMPLE_MS, SAMPLE_MS),
             ('retract', 7, 85), ('retract_idle', 4, 150), ('emerge', 7, 85),
             ('hit', 5, 85), ('death', 8, 100), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','retract_idle'}

INK = '#392135'
DEEP = '#71324e'
BODY = '#bc5467'
BODY_LT = '#e88a7a'
BODY_SH = '#9b405f'
BASE = '#a94960'
RIM = '#e6a389'
DISC = '#953b60'
DISC_LT = '#c26479'
MOUTH = '#4a213b'
TENTACLE = '#d77e97'
TENTACLE_SH = '#a34b76'
TENTACLE_LT = '#f4b0b1'
INNER = '#bf75a7'
INNER_SH = '#88456f'
INNER_LT = '#e6b0d2'
TIP = '#92d1ba'
TIP_LT = '#cdebc1'
TIP_SH = '#559e95'
STING = '#f8e99d'


@dataclass(frozen=True)
class Pose:
    clock: float = 0.
    creep: float = 0.
    retract: float = 0.
    lash: float = 0.
    charge: float = 0.
    gape: float = 0.
    lean: float = 0.
    blink: bool = False
    slump: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        k=smooth(ms/WINDUP_MS)
        return Pose(retract=.58*k,charge=k,lash=-.35*k,gape=.2*k,lean=-7*k)
    if ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        return Pose(retract=track(u,[(0,.58),(.25,0),(1,.08)]),
                    charge=track(u,[(0,1),(.65,1),(1,.3)]),
                    lash=track(u,[(0,-.35),(.25,1),(.75,.9),(1,.45)]),
                    gape=track(u,[(0,.2),(.3,.8),(1,.4)]),
                    lean=track(u,[(0,-7),(.25,13),(1,7)]))
    k=1-smooth((ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(retract=.08*k,charge=.3*k,lash=.45*k,gape=.4*k,lean=7*k)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    q=math.tau*t
    if row=='idle': return Pose(clock=t,gape=.05*(1+math.sin(q)),blink=i==n-2)
    if row=='walk': return Pose(clock=t,creep=1.,lean=7+4*math.sin(q),retract=.07*(1+math.cos(q)))
    if row=='turnaround': return Pose()
    if row=='notice':
        k=math.sin(math.pi*t)
        return Pose(lean=4*k,gape=.3*k,charge=.25*k)
    if row in ('windup','attack_side'): return attack_pose(i*SAMPLE_MS)
    if row=='retract': return Pose(retract=smooth(t),blink=t>.55)
    if row=='retract_idle': return Pose(retract=1.,blink=True)
    if row=='emerge': return Pose(retract=1-smooth(t),blink=t<.45)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(retract=.48*k,lean=-12*k,blink=k>.25,gape=.26*k)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(slump=k,retract=.86*k,blink=k>.15)
    raise ValueError(row)


def camera(yaw):
    a=math.radians(yaw);s,c=math.sin(a),math.cos(a)
    def depth(p): return p[2]*c-p[0]*s
    def project(p): return CX+p[0]*c+p[2]*s,p[1]+.30*depth(p)
    return project,depth


def crown(p):
    return (0.,GROUND-103+62*p.retract+24*p.slump+3*p.creep*math.sin(math.tau*p.clock),p.lean)


def crown_radius(p): return 54-11*p.retract+6*p.slump


def ring_info(j):
    if j<OUTER_COUNT:
        return math.tau*(j+.5)/OUTER_COUNT,1.,False
    return math.tau*(j-OUTER_COUNT+.22)/INNER_COUNT,.52,True


def tentacle_root(p,j):
    a,r,inner=ring_info(j)
    x,y,z=crown(p)
    r*=crown_radius(p)*.91
    return (x+r*math.sin(a),y+1,z+r*math.cos(a))


def tentacle_path(p,j):
    """Get a curved tentacle with a fixed root on one of two crown rings."""
    a,_,inner=ring_info(j); root=tentacle_root(p,j)
    q=math.tau*p.clock+j*2.39
    # Each tentacle has a distinct relaxed length and curl direction.
    variation=(.94,1.06,.89,1.13,.98,.91,1.08,.95,1.03,.91,.96,1.04,.9,1.08,.99,.93)[j]
    sign=1 if j%2==0 else -1
    forward=max(0.,math.cos(a))**2
    lash=max(0.,p.lash)*forward
    pulled=max(0.,-p.lash)*forward
    shrink=1-.88*p.retract
    height=((51+8*math.sin(j*2.7)) if inner else (79+14*math.sin(j*2.8)))*variation*shrink*(1-.66*lash)
    radius=(28 if inner else (85+10*math.sin(j*2.1)))*variation*shrink*(1-.32*pulled)
    points=[]
    for i in range(31):
        t=i/30
        # Start upright. Curve away from the oral disc, then curl at the tip.
        theta=a+sign*(.27*t+.34*t**3)+.20*math.sin(q+4*t)*t*t*(1-p.retract)
        r=radius*(.32*t+.68*t**1.7)
        x=root[0]+r*math.sin(theta)
        z=root[2]+r*math.cos(theta)+68*lash*t*t
        y=root[1]-height*(1-(1-t)**2.2)+height*(.22 if inner else .40)*t**4
        y+=8.5*math.sin(q+5*t)*t*t*(1-p.retract)
        y+=16*lash*t*t+10*max(0.,p.lash)*p.retract*t
        # When closed, the curled tips fold toward the center of the column.
        x-=root[0]*p.retract*.78*t*t
        z-=(root[2]-crown(p)[2])*p.retract*.78*t*t
        y+=10*p.slump*t*t
        points.append((x,y,z))
    return points


def tentacle_geometry(p,j,yaw):
    project,_=camera(yaw)
    return [project(v) for v in tentacle_path(p,j)]


def tentacle_art(c,pts,j,far,charged,retracted):
    _,_,inner=ring_info(j)
    base=15. if inner else 20.
    widths=[(base*(1-.68*(i/30)**.83)+6.0*math.exp(-((i/30-.91)/.10)**2))*(1-.20*retracted)
            for i in range(31)]
    # A rounded, fleshy terminal bulb.
    for k in range(28,31):
        widths[k]*=math.sqrt(max(.005,1-((k-27)/3)**2))
    L,R=tapered(pts,widths)
    shade=INNER_SH if inner else TENTACLE_SH
    fill=INNER if inner else TENTACLE
    hi=INNER_LT if inner else TENTACLE_LT
    c.poly(L+R[::-1],shade if far else fill,INK,1.45)
    # A continuous lit stripe and an underside band give the muscular tube volume.
    e1,e2=(L,R) if pts[-1][0]>=pts[0][0] else (R,L)
    center=[mix(a,b,.32) for a,b in zip(e1,e2)]
    c.poly(e1[2:-1]+center[2:-1][::-1],fill if far else hi,None)
    shadow=[mix(a,b,.24) for a,b in zip(e2,e1)]
    c.poly(e2[2:-2]+shadow[2:-2][::-1],shade,None)
    # Each tip is a colored terminal bulb. The sting state changes this color.
    cut=25
    tc=STING if charged else TIP
    c.poly(L[cut:]+R[cut:][::-1],TIP_SH if far and not charged else tc,None)
    cap=[mix(a,b,.42) for a,b in zip(e1,e2)]
    c.poly(e1[26:-1]+cap[26:-1][::-1],tc if far else TIP_LT,None)
    c.line([L[cut],mix(L[cut],R[cut],.55),R[cut]],shade,.55)
    # Small transverse folds where the tentacle bends away from its root.
    for k in (5,9,14):
        c.line([mix(L[k],R[k],.14),mix(L[k+1],R[k+1],.45)],shade,.85)


def draw_tentacle(c,p,j,yaw,far):
    pts=tentacle_geometry(p,j,yaw);root=pts[0]
    ang=math.degrees(math.atan2(pts[7][1]-root[1],pts[7][0]-root[0]))
    local=[rot((x-root[0],y-root[1]),-ang) for x,y in pts]
    with c.part(f'tentacle_{j}',at=root,degrees=ang):
        tentacle_art(c,local,j,far,p.charge>.58,p.retract)


def foot_art(c,p):
    stretch=8*p.creep*math.sin(math.tau*p.clock)+7*p.slump
    curve(c,[(-59-stretch,-11),(-72-stretch,-14),(-65-stretch,-25),(-44,-28),
             (-25,-35),(21,-33),(41,-27),(62+stretch,-25),(72+stretch,-13),(58+stretch,-8),
             (42,-1),(-37,1),(-59-stretch,-11)],BASE,INK,2.0)
    curve(c,[(-56-stretch,-11),(-30,-3),(30,-3),(56+stretch,-10),
             (40,1),(-39,2),(-56-stretch,-11)],DEEP,None)
    c.line([(-47-stretch,-12),(-30,-8),(-8,-7),(18,-7),(45+stretch,-12)],BODY_LT,2.1)
    for x in (-43,-26,-9,11,30,45):
        c.line([(x,-20),(x+2,-12)],BODY_SH,1.25)


def column_art(c,p):
    # A soft muscular column, narrow at its middle and broad at both ends.
    r=crown_radius(p); height=GROUND-crown(p)[1]
    top=-height; bot=-16.; lean=p.lean
    def point(u,side):
        width=(52*(1-u)+r*u-14*math.sin(math.pi*u)**1.3 +
               3.0*math.sin(math.pi*u)*math.cos(4*math.pi*u+side*.8))
        return side*width+lean*u*u,bot+(top-bot)*u
    L=[point(i/30,-1) for i in range(31)];R=[point(i/30,1) for i in range(31)]
    c.poly(L+R[::-1],BODY,INK,2.0)
    c.poly(L+[mix(a,b,.28) for a,b in zip(L,R)][::-1],BODY_SH,None)
    c.poly(R+[mix(a,b,.73) for a,b in zip(L,R)][::-1],BODY_LT,None)
    # Fold ridges follow the shape of the column, rather than straight grooves.
    for j,u in enumerate((.13,.30,.49,.67,.85)):
        ridge=[mix(L[k],R[k],u+.019*math.sin(k*.22+j)) for k in range(3,28)]
        c.line(ridge,BODY_SH,2.05 if j%2 else 1.55)
        c.line([(x+1.8,y) for x,y in ridge[2:-2]],BODY_LT,1.15)
    # Scattered verrucae and pigment spots.
    for u,v,radius in ((.2,.48,2.4),(.35,.27,2),(.72,.43,2.8),(.8,.63,2.3),(.55,.64,1.6),(.28,.78,1.9),(.68,.19,1.8)):
        k=round(v*30); x,y=mix(L[k],R[k],u)
        c.oval((x,y),radius,radius*1.25,BODY_SH,None)
        c.oval((x+.55,y-.9),radius*.35,radius*.46,BODY_LT,None)

def oral_disc(c,p):
    r=crown_radius(p); h=r*.30
    c.oval((0,2),r+3,h+4,DEEP,INK,2.0)
    c.oval((0,0),r,h+1.5,RIM,INK,1.5)
    c.oval((0,-.7),r*.82,h*.82,DISC_LT,None)
    c.oval((0,-.9),r*.57,h*.60,DISC,None)
    # Radial seams converge on the oral opening, following the disc plane.
    for i in range(18):
        a=math.tau*i/18
        c.line([(r*.30*math.sin(a),h*.28*math.cos(a)),
                (r*.50*math.sin(a+.04),h*.50*math.cos(a+.04)),
                (r*.79*math.sin(a),h*.78*math.cos(a))],DEEP,.95)
    g=p.gape
    if p.retract<.84:
        c.oval((0,-.8),15+11*g,3+7*g,MOUTH,None)
        c.line([(-12,-1),(0,-3),(12,-1)],DEEP,1.1)
        if g>.3:
            for a in (0,math.pi):
                c.line([(5*math.cos(a),-1.4),(12*math.cos(a),-1.0)],RIM,1.1)
    else:
        c.line([(-13,-2),(0,0),(13,-2)],DEEP,1.6)
    # Beadlike marginal stinging structures.
    for i in range(14):
        a=math.tau*(i+.5)/14
        x=r*.92*math.sin(a);y=h*.93*math.cos(a)
        c.oval((x,y),2.6,1.7,TIP_SH,DEEP,.7)
        c.oval((x+.3,y-.5),1.3,.7,TIP_LT,None)


def closing_hood(c,p):
    """Soft folds cover the crown as its tentacles withdraw."""
    k=smooth((p.retract-.68)/.32)
    r=crown_radius(p)+2
    high=4+24*k
    # A rounded, lobed disc grows over the tentacle roots. It is not a lid.
    curve(c,[(-r,4),(-r-2,-6),(-r*.64,-high),(-r*.25,-high),
             (-r*.12,-high-1),(-3,-high+4),(0,-high+5),
             (r*.22,-high-1),(r*.59,-high),(r*.76,-high*.75),
             (r+3,-8),(r+2,5),(r,6),
             (r*.60,17),(-r*.60,17),(-r,4)],BODY,INK,1.8)
    curve(c,[(-r+3,4),(-r*.7,10),(-r*.28,13),(0,12),
             (r*.24,14),(r*.68,10),(r-3,4),
             (r*.7,17),(-r*.66,18),(-r+3,4)],BODY_SH,None)
    c.line([(-r*.76,-3),(-r*.50,-high*.72),(-r*.25,-high+3),(-r*.12,-high+5)],BODY_LT,2.0)
    c.line([(r*.12,-high+5),(r*.34,-high+3),(r*.70,-high*.5)],BODY_LT,1.9)
    c.line([(-r*.43,-high*.46),(-r*.17,-high*.52),(0,-high*.30),(r*.17,-high*.52),(r*.41,-high*.46)],DEEP,1.8)


def eye_art(c,blink,side,foreshorten):
    # Sensory organs sit in raised folds of the column.
    c.oval((0,0),13.2*foreshorten,9.7,BODY_SH,None)
    c.oval((0,-.6),12.*foreshorten,8.5,BODY_LT,None)
    c.oval((0,0),10.4*foreshorten,7.4,DEEP,INK,1.2)
    if blink:
        c.line([(-8*foreshorten,-1),(0,1),(8*foreshorten,-1)],INK,1.8)
        return
    curve(c,[(x*foreshorten,y) for x,y in [(-9,1),(-9,-5),(-2,-7),(5,-6),(10,-4),(10,0),(7,3),
             (3,6),(-5,5),(-9,1)]],'#f4ca77',INK,1.1)
    c.oval((1.4*side*foreshorten,-.25),3.3*foreshorten,4.3,INK,None)
    c.disk(((1.4*side-1.4)*foreshorten,-2.5),1.15,'#fff3c7',None)
    c.line([(-8*foreshorten,-4),(0,-6),(7*foreshorten,-5)],BODY_SH,1.4)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    project,depth=camera(yaw)
    origin=(CX,GROUND)
    # Project column lean in the same direction as the crown.
    # The body is radial, so only the projected forward lean changes with yaw.
    body_pose=Pose(**{**p.__dict__,'lean':p.lean*math.sin(math.radians(yaw))})
    with c.part('column',at=origin): column_art(c,body_pose)
    with c.part('pedal_disc',at=origin): foot_art(c,p)
    order=sorted(range(TENTACLE_COUNT),key=lambda j:depth(tentacle_root(p,j)))
    far=[j for j in order if depth(tentacle_root(p,j))-depth(crown(p))<0]
    near=[j for j in order if j not in far]
    for j in far: draw_tentacle(c,p,j,yaw,True)
    with c.part('oral_disc',at=project(crown(p))): oral_disc(c,p)
    # Sensory organs sit on the front of the column and are occluded by the
    # column in profile. Draw them before the foreground tentacles.
    a=math.radians(yaw)
    for side in (-1,1):
        angle=side*.68
        x,y,z=crown(p)
        pt=(40*math.sin(angle),y+min(30.,(GROUND-y)*.50),z*.73+40*math.cos(angle))
        if math.cos(angle+a)>.08 and p.retract<.90:
            foreshorten=round(max(.45,math.cos(angle+a)),2)
            with c.part(f'eye_{side:+d}',at=project(pt),key=('eye',p.blink,side,foreshorten)):
                eye_art(c,p.blink,side,foreshorten)
    for j in near: draw_tentacle(c,p,j,yaw,False)
    if p.retract>.68:
        with c.part('closing_hood',at=project(crown(p))): closing_hood(c,p)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(base,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Sea Anemone','Blob','Standard','Medium','Crawl',
    ['aquatic','cnidarian','stinging_tentacles','surface_creep'],
    'A sea anemone creature with a radial crown of stinging tentacles. It creeps on its pedal disc, retracts into its column, and lashes at nearby prey.')
ACTOR_METADATA['tags']=['enemy','aquatic']
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}
TRACK_PARENTS={'column':'pedal_disc','oral_disc':'column','closing_hood':'oral_disc',
    **{f'eye_{s:+d}':'column' for s in (-1,1)},
    **{f'tentacle_{j}':'oral_disc' for j in range(TENTACLE_COUNT)}}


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
