"""Dangling Pointer: a scorpion from the Automaton software-bug family.

A stale cursor hangs from a six-link armored tail. Its tell cocks the tail
and freezes a hollow cursor at the strike location. It plants its feet and
stabs at that location rather than following a dodging player. The current
content move commits to a body-relative lane; an actual world-space stale
pointer lock is a future gameplay extension, not simulated in this painter.

Runtime parts: abdomen, cephalothorax, eight IK legs, two articulated claws,
six tail links, cursor stinger, local warning effects and local death FX.
The death dissolve modifies individual part rasters before recording; no
unrecorded post-composite edits or full-character death flipbook.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from pathlib import Path
import sys
import zlib

from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._appliance_art import projection
from ...authoring.rig import (
    add, sub, lerp_tuple as mix, rotate_point as rot, norm, smoothstep as smooth, smooth_track as track, frame_phase as phase,
)
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'dangling_pointer'
FRAME_SIZE = (208, 154)
CX, GROUND = 104., 132
# Tail and claws are attack / ornament geometry, not the locomotion body.
BODY_BOX = (68, 90, 141, GROUND + 1)
SIDE_YAW = 14.
TURN_YAWS = (166.,146.,126.,106.,90.,74.,54.,34.,14.)
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 700, 150, 650
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
BASE_ROWS = [('idle',8,125),('walk',12,75),('run',12,55),('turnaround',9,50),
             ('notice',6,100),('windup',14,50),('attack_side',30,50),
             ('hit',6,70),('death',16,75),('death_idle',4,180)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','death_idle'}

INK = '#211d29'; DARK = '#332b38'; SHELL = '#534659'; MID = '#79677c'; RIDGE = '#b2a0b2'
MAGENTA = '#a65391'; PINK = '#db91c8'; WHITE = '#f8e5ef'; FAR = '#453947'
TAIL_LENGTHS = (16.,18.,19.,19.,18.,17.)
IDLE_ANGLES = (-145.,-104.,-58.,-9.,38.,85.)
COCKED_ANGLES = (-155.,-135.,-100.,-54.,-2.,50.)
STRIKE_ANGLES = (-100.,-40.,-3.,15.,32.,50.)
DEAD_ANGLES = (-165.,-173.,-165.,-130.,-75.,-20.)
# The attack reaches the same authored point on every committed strike.
# Pointer shape's tip is 15 units along its local +y.
POINTER_LENGTH = 15.


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    notice: float = 0.
    load: float = 0.
    strike: float = 0.
    warning: float = 0.
    lock: bool = False
    impact: float = 0.
    hurt: float = 0.
    dead: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        u = ms/WINDUP_MS
        return Pose(load=track(u,[(0,0),(.25,.45),(.68,1),(1,1)]),
                    warning=track(u,[(0,0),(.22,.8),(1,1)]), lock=u>=.46)
    if ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        return Pose(strike=1.,impact=1.-.35*u,lock=True,warning=1.)
    u=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(strike=1.-smooth(u/.72),impact=max(0.,1.-u*5)*.45,
                warning=max(0.,1.-u*3)*.5,lock=u<.24)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row=='idle':return Pose(gait=t)
    if row in ('walk','run'):return Pose(gait=t,stride=1. if row=='run' else .65)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(notice=math.sin(math.pi*t),warning=.5*math.sin(math.pi*t))
    if row=='windup':return attack_pose(i*WINDUP_MS/n)
    if row=='attack_side':return attack_pose(i*MOVE_MS/n)
    if row=='hit':return Pose(hurt=math.sin(math.pi*t),warning=math.sin(math.pi*t)*.6)
    if row=='death':return Pose(dead=t)
    if row=='death_idle':return Pose(dead=1.)
    raise ValueError(row)


def body_origin(p,yaw):
    P=projection(yaw)
    depth_floor=max(P(x,z,0)[1] for x in (-29.,-10.,12.,32.) for z in (-23.,23.))
    bob=-1.8*p.stride*abs(math.sin(math.tau*p.gait*2))
    return (CX,GROUND-27-depth_floor+bob+16*smooth(p.dead/.38)+2*p.load+2*p.hurt)


def transform(p,yaw):
    P=projection(yaw); origin=body_origin(p,yaw)
    return lambda x,z,y:add(origin,P(x,z,y))


def tail_geometry(p,yaw):
    """Constant-length object-space FK; projection changes only screen length."""
    P=projection(yaw); root=(-25.,0.,-4.)
    points=[root]; angles=[]
    for k,(length,rest,cock,hit,dead) in enumerate(zip(TAIL_LENGTHS,IDLE_ANGLES,COCKED_ANGLES,STRIKE_ANGLES,DEAD_ANGLES)):
        a=rest+(cock-rest)*p.load
        a+=(hit-a)*p.strike
        a+=p.notice*(4+2*k)-p.hurt*(12-2*k)
        a+=2.2*math.sin(math.tau*p.gait-.5*k)*(1-p.load)*(1-p.strike)*(1-p.dead)
        # Collapse towards the body, then dissolve before the extended tail
        # could intersect the edge of the canvas.
        a+=(dead-a)*smooth(p.dead/.44)
        x,z,y=points[-1]; th=math.radians(a)
        points.append((x+length*math.cos(th),z,y+length*math.sin(th)))
        angles.append(a)
    f=transform(p,yaw); screen=[f(*q) for q in points]
    a=math.radians(angles[-1]+(12.*(1-p.strike)))
    axis=P(math.cos(a),0.,math.sin(a)); axis=tuple(v/max(.001,norm(axis)) for v in axis)
    tip=add(screen[-1],tuple(POINTER_LENGTH*v for v in axis))
    return points,screen,tip


def segment(c,name,a,b,r0,r1,kind,hot=False,far=False):
    v=sub(b,a); length=norm(v); angle=math.degrees(math.atan2(-v[0],v[1]))
    # Same reusable 20-pixel local raster, scaled along its bone only.
    with c.part(name,key=('segment',r0,r1,kind,hot,far),at=a,degrees=angle,scale_y=max(.001,length/20.)):
        if not c.cached:
            fill=FAR if far else SHELL; light=MID if far else RIDGE
            c.disk((0,0),r0*.83,DARK,INK,.85)
            c.poly([(-r0,1),(-r0*.95,5),(-r1,17),(0,21),(r1,17),(r0*.95,5),(r0,1),(0,-1)],fill,INK,1.05)
            c.poly([(-r0*.72,3),(-r0*.62,6),(-r1*.64,16),(0,18),(r1*.26,15),(r0*.22,4)],MID if not far else SHELL,None)
            c.line([(-r0*.66,4),(-r1*.62,15)],light,.8)
            if kind=='tail':
                c.poly([(-r0*.65,5),(0,4),(0,11),(-r1*.72,12)],PINK if hot else MAGENTA,None)
                c.poly([(0,11),(r1*.73,10),(r1*.70,16),(0,17)],WHITE if hot else MAGENTA,None)
                c.line([(-r1,17),(0,20),(r1,17)],DARK,.9)
            c.disk((0,20),r1*.78,DARK,INK,.7)


def shell(c,yaw,xradius,zradius,yradius,kind,hot):
    """Project faceted armor rings in object space (no flat sprite mirroring)."""
    P=projection(yaw); a=math.radians(yaw); eye=(math.sin(a),math.cos(a),-.35)
    xs=(-xradius,-.72*xradius,.15*xradius,.74*xradius,xradius)
    rr=(.64,.94,1.,.9,.66)
    rings=[[(x,zradius*r*math.cos(j*math.tau/16),yradius*r*math.sin(j*math.tau/16)) for j in range(16)] for x,r in zip(xs,rr)]
    def normal_visible(face):
        u=[b-a for a,b in zip(face[0],face[1])];v=[b-a for a,b in zip(face[0],face[2])]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        return sum(x*y for x,y in zip(cross,eye))>1e-8
    def d(face):return sum(sum(x*y for x,y in zip(v,eye)) for v in face)/len(face)
    faces=[]
    for i,(l,r) in enumerate(zip(rings,rings[1:])):
        for j in range(16):
            k=(j+1)%16; face=[l[j],l[k],r[k],r[j]]
            if not normal_visible(face):continue
            top=math.sin((j+.5)*math.tau/16)
            color=RIDGE if top<-.75 else MID if top<-.3 else SHELL if top<.36 else DARK
            if kind=='abdomen' and i in (1,2) and top<.22 and (i+j//2)%2==0:color=PINK if hot else MAGENTA
            faces.append((d(face),face,color))
    for ring in (list(reversed(rings[0])),rings[-1]):
        if normal_visible(ring):faces.append((d(ring),ring,DARK))
    for _,f,color in sorted(faces,key=lambda x:x[0]):c.poly([P(*v) for v in f],color,INK,.36)
    if kind=='head':
        # Paired forward-facing eyes and a smaller side eye; each belongs to
        # its own physical side throughout the turn.
        for side in (-1,1):
            if side*math.cos(a)<-.18:continue
            eye_poly=[(.35*xradius,side*.94*zradius,-.40*yradius),(.83*xradius,side*.70*zradius,-.45*yradius),(.87*xradius,side*.70*zradius,-.08*yradius),(.40*xradius,side*.94*zradius,.05*yradius)]
            c.poly([P(*q) for q in eye_poly],INK,None)
            A=P(.65*xradius,side*.84*zradius,-.26*yradius)
            c.disk(A,2.0,WHITE if hot else PINK,INK,.55)
            c.disk(P(.14*xradius,side*zradius,-.21*yradius),1.15,PINK,INK,.35)
        if math.sin(a)>.35:
            c.poly([P(xradius+.1,z* zradius,y*yradius) for z,y in ((-.33,-.4),(.33,-.4),(.45,.2),(0,.49),(-.45,.2))],MID,INK,.8)
            for z in (-.21,.21):c.disk(P(xradius+.35,z*zradius,-.17*yradius),1.65,WHITE if hot else PINK,INK,.5)


def leg_geometry(i,side,p,yaw):
    f=transform(p,yaw); P=projection(yaw); x=(-17.,-5.,7.,19.)[i]
    hip=f(x,side*9,5)
    u=(p.gait+(i%2)*.5+(0 if side>0 else .5))%1
    step=(1-4*u if u<.5 else -1+4*(u-.5))*6*p.stride
    lift=0 if u<.5 else 5*p.stride*math.sin(math.tau*(u-.5))
    spread=(-12.,-5.,5.,13.)[i]
    # Fixed depth offset from the stance footprint; moving along the ground
    # must not change the contact height during a projected turn.
    base=body_origin(Pose(),yaw)
    rest=P(x+spread,side*23.,25.8-lift)
    foot=add(base,(rest[0]+P(step,0.,0.)[0],rest[1]))
    dead=add(hip,P(spread*.42,side*3.,3.))
    foot=mix(foot,dead,smooth(p.dead/.34))
    # Bend knees away from the center. At a head-on turn the side identity
    # (not a screen mirror) determines the bend.
    bend=1. if (foot[0]-hip[0])>=0 else -1.
    knee,tip=two_bone_ik_points(hip,foot,18.,21.,bend=bend,fold_margin=.1,extension_margin=.1)
    return hip,knee,tip


def draw_leg(c,i,side,p,yaw,far):
    a,b,d=leg_geometry(i,side,p,yaw); name=f'leg_{i}_{side:+d}'
    segment(c,name+'_upper',a,b,2.6,1.8,'leg',far=far)
    segment(c,name+'_lower',b,d,1.9,.8,'leg',far=far)


def claw_geometry(side,p,yaw):
    f=transform(p,yaw)
    root=f(19.,side*9,1.)
    elbow=f(29.-4*p.load,side*(16+4*p.load),-4.-3*p.notice)
    wrist=f(35.-4*p.load+2*p.strike,side*(18+3*p.load),-1.+4*p.strike)
    return root,elbow,wrist


def draw_claw(c,side,p,yaw,far):
    a,b,wrist=claw_geometry(side,p,yaw); name=f'claw_{side:+d}'
    segment(c,name+'_upper',a,b,3.3,2.6,'arm',far=far)
    segment(c,name+'_lower',b,wrist,3.6,3.,'arm',far=far)
    P=projection(yaw); open_=round((.35+.60*p.load+.25*p.notice)*(1-.8*p.strike)*5)/5
    with c.part(name+'_palm',key=('palm',yaw,side,far),at=wrist):
        if not c.cached:
            # Bulky chela palm, separate from the two hooked fingers.
            c.poly([P(*q) for q in ((-4,-4,-3),(-3,-6,3),(4,-7,5),(10,-4,4),(11,2,0),(7,7,-5),(1,6,-6),(-4,2,-4))],FAR if far else SHELL,INK,1.2)
            c.poly([P(*q) for q in ((-2,3,-4),(2,5,-5),(8,2,-4),(10,-1,-2),(4,-2,-1))],MID,None)
            c.line([P(-2,3,-4),P(2,5,-5),P(7,3,-4)],MID if far else RIDGE,1.)
    for prong in (-1,1):
        # A small vertical offset is part of the pincer anatomy, so the
        # inner and outer hooked fingers read separately in profile.
        pivot=add(wrist,P(8.,prong*3.,prong*2.4)); opening=open_
        with c.part(name+f'_pincher_{prong:+d}',key=('prong',yaw,prong,opening,far),at=pivot):
            if not c.cached:
                pts=[(0,0,-1.7),(4,prong*(3+opening*4),prong*1.5-2.8),
                     (10,prong*(4+opening*5),prong*2.-1.8),
                     (13,prong*(1+opening*5),prong*2.),
                     (9,prong*opening*3,prong*.7+1.2),
                     (4,prong*opening*2,2.2),(0,0,1.7)]
                c.poly([P(*q) for q in pts],FAR if far else SHELL,INK,.95)
                c.line([P(1,0,-1.5),P(4,prong*(3+opening*4),prong*1.5-2.),P(9,prong*(4+opening*5),prong*2.-1.4)],MID if far else RIDGE,.9)


def draw_tail(c,p,yaw):
    _,pts,tip=tail_geometry(p,yaw)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        segment(c,f'tail_{i}',a,b,6.0-i*.48,5.1-i*.44,'tail',p.warning>.72 or p.strike>.7)
    v=sub(tip,pts[-1]); angle=math.degrees(math.atan2(-v[0],v[1]))
    hot=p.warning>.65 or p.strike>.65
    # Cursor triangle points along +y, with the recognizable notched stem.
    # Its pivot is at the tail's final anatomical joint, not at the tip.
    with c.part('pointer',key=('pointer',hot),at=pts[-1],degrees=angle):
        if not c.cached:
            c.disk((0,-1),4.,DARK,INK,1.)
            c.poly([(-4,-5),(1,-5),(2,2),(8,0),(0,15),(-8,1),(-2,3)],WHITE if hot else '#e1d5dd',INK,1.15)
            c.poly([(-3,-2),(-2,5),(-5,3),(0,12),(2,4)],PINK if hot else MID,None)
            c.line([(-6,2),(0,13),(6,2)],WHITE,.85)
    return tip


def strike_point(yaw):
    return tail_geometry(Pose(strike=1.),yaw)[2]


def marker(c,p,yaw):
    if p.warning<=.16 or p.dead:return
    # A broken-square target indicator. It stays in the same authored
    # attack lane from the lock beat until recovery, not at the moving tail.
    x,y=strike_point(yaw); q=2 if p.lock else 1
    # A smaller faint marker before lock. It's a cue, never a collision box.
    with c.part('stale_address',key=('marker',q,p.impact>.3),at=(x,y)):
        if not c.cached:
            r=8. if q==2 else 6.; col=WHITE if q==2 else PINK
            for sx in (-1,1):
                for sy in (-1,1):
                    c.line([(sx*r,sy*(r-4)),(sx*r,sy*r),(sx*(r-4),sy*r)],INK,2.)
                    c.line([(sx*r,sy*(r-4)),(sx*r,sy*r),(sx*(r-4),sy*r)],col,1.)
            if q==2:c.disk((0,0),1.1,PINK,None)
            if p.impact>.3:
                for sx,sy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1)):
                    a=(sx*11.,sy*11.); b=(sx*15.,sy*15.)
                    c.line([a,b],PINK,2.)
                c.poly([(6,-13),(10,-13),(10,-9),(6,-9)],WHITE,None)


def dissolve_parts(c,t):
    """Staggered local pixel breakup, still recorded as normal part blits.

    The part-local sprites carry their own tile masks. Only the death rows
    use the distinct fragment tracks; live attachment hierarchy is unchanged.
    One draw per anatomical piece bounds the runtime cost.
    """
    if t<.14:return
    if t>=.99:c.ops=[];return
    out=[]; s=c.s; tile=3*s; pad=4*s
    for name,im,pivot,at,ang,sy in c.ops:
        seed=zlib.crc32(name.encode())
        # Tail and stinger deallocate first, the armored core last.
        delay=.0 if name.startswith(('tail','pointer')) else .12 if name.startswith(('leg','claw')) else .20
        u=smooth((t-.14-delay)/(.83-.14-delay))
        if u>=.995:continue
        if u<=0:
            out.append(('fragment_'+name,im,pivot,at,ang,sy));continue
        dst=Image.new('RGBA',(im.width+2*pad,im.height+2*pad))
        for y in range(0,im.height,tile):
            for x in range(0,im.width,tile):
                value=((seed+73*(x//tile)+157*(y//tile)+19*(x//tile)*(y//tile))%997)/997
                if value<u:continue
                patch=im.crop((x,y,min(x+tile,im.width),min(y+tile,im.height)))
                if patch.getchannel('A').getbbox() is None:continue
                drift=round(u*pad*((seed+x*31+y*17)%5-2)/2)
                dst.alpha_composite(patch,(x+pad+drift,y+pad))
        if dst.getchannel('A').getbbox() is None:continue
        # Drop each plate or appendage fragment as a whole in screen-down
        # direction; no detached FX beyond the reserved lower frame margin.
        drift_y=round(6*s*u*u); drift_x=round(s*u*((seed%5)-2))
        out.append(('fragment_'+name,dst,(pivot[0]+pad,pivot[1]+pad),(at[0]+drift_x,at[1]+drift_y),ang,sy))
    c.ops=out


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True); f=transform(p,yaw)
    far=-1 if math.cos(math.radians(yaw))>=0 else 1; near=-far
    for i in range(4):draw_leg(c,i,far,p,yaw,True)
    draw_claw(c,far,p,yaw,True)
    # Tail is behind the main plates at its root, then rises clear of them.
    # Draw its tip in front when it is striking the fixed address.
    if p.strike<.65:draw_tail(c,p,yaw)
    hot=p.warning>.7
    for name,x,rx,rz,ry in [('abdomen',-14.,17.,12.4,10.),('head',12.,16.,12.1,9.5)]:
        with c.part(name,key=(name,yaw,hot),at=f(x,0,0)):
            if not c.cached:shell(c,yaw,rx,rz,ry,name,hot)
    for i in range(4):draw_leg(c,i,near,p,yaw,False)
    draw_claw(c,near,p,yaw,False)
    if p.strike>=.65:draw_tail(c,p,yaw)
    marker(c,p,yaw)
    if p.dead:dissolve_parts(c,p.dead)
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Dangling Pointer','Multileg','Standard','Medium','Walk',
    ['bug','scorpion','glitch'],'An armored software scorpion. Its corrupted cursor tail commits to a location before stabbing.')
ACTOR_METADATA['tags']=['enemy','automaton','bug','scorpion']
ACTOR_METADATA['actions']={'default_preset':'dangling_pointer_sting'}
for semantic,row in [('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']=[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'dangling_pointer.sting'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'dangling_pointer.sting'}]
TRACK_PARENTS={'head':'abdomen','tail_0':'abdomen','pointer':'tail_5'}
for i in range(1,6):TRACK_PARENTS[f'tail_{i}']=f'tail_{i-1}'
for side in (-1,1):
    for i in range(4):
        name=f'leg_{i}_{side:+d}'; TRACK_PARENTS[name+'_upper']='abdomen' if i<2 else 'head'; TRACK_PARENTS[name+'_lower']=name+'_upper'
    name=f'claw_{side:+d}'; TRACK_PARENTS[name+'_upper']='head';TRACK_PARENTS[name+'_lower']=name+'_upper';TRACK_PARENTS[name+'_palm']=name+'_lower'
    for prong in (-1,1):TRACK_PARENTS[name+f'_pincher_{prong:+d}']=name+'_palm'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','walk','run')]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
