"""Packet Loss: a dragonfly with corrupted wing data.

Four wing textures pivot at their thorax sockets. The abdomen has six
articulated plates. The warning, missing wing packets and death particles
are local part variants, not edits to the composite image. Flight and dive
translation come from the existing aerial actor policy.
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
from ._appliance_art import projection, depth
from ._clockwork_enemy_art import add, sub, rot, norm, smooth, track, phase
from ._part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'packet_loss'
FRAME_SIZE = (176, 144)
CENTER = (88., 68.)
# The long abdomen and wings are visual appendages. The compact core owns
# the collision body and anchor. Both facings use the same symmetric box.
BODY_BOX = (70, 54, 107, 83)
SIDE_YAW = 24.
TURN_YAWS = (156., 139.5, 123., 106.5, 90., 73.5, 57., 40.5, 24.)
BRAIN_TELL_MS = 500
START_MS, ACTIVE_MS, RECOVER_MS = 150, 150, 400
MOVE_MS = START_MS + ACTIVE_MS + RECOVER_MS
BASE_ROWS = [('idle',12,50), ('walk',12,40), ('run',12,40), ('fly',12,40),
             ('turnaround',9,50), ('notice',6,75), ('brain_windup',10,50),
             ('windup',3,50), ('attack_side',14,50), ('hit',6,70),
             ('death',16,75), ('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','fly'}
INK = '#211c29'; DARK = '#302936'; SHELL = '#534657'; RIDGE = '#938293'
MID = '#74637b'; MAGENTA = '#a65391'; PINK = '#d392c3'; WHITE = '#fae7f1'
# Lengths of six consecutive abdomen links, starting at the rear thorax.
LENGTHS = (10.,10.,9.,8.,7.,6.)
RADII = (6.6,6.1,5.4,4.7,3.8,2.9)
WING_SPANS = (39.,35.)


@dataclass(frozen=True)
class Pose:
    beat: float = 0.
    travel: float = 0.
    load: float = 0.
    strike: float = 0.
    warning: float = 0.
    hurt: float = 0.
    dead: float = 0.


def attack_pose(ms):
    if ms < START_MS:
        u=ms/START_MS
        return Pose(beat=.12+.35*u, load=1., warning=1.)
    if ms < START_MS+ACTIVE_MS:
        u=(ms-START_MS)/ACTIVE_MS
        return Pose(beat=.18+.5*u, strike=1., warning=1.-.35*u)
    u=min(1.,(ms-START_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(beat=u*1.5, strike=1.-smooth(u/.65), warning=.4*(1.-u))


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row in LOOPS:
        return Pose(beat=2*t,travel=0. if row=='idle' else .75 if row=='walk' else 1.)
    if row=='turnaround':return Pose(beat=.12)
    if row=='notice':return Pose(beat=.12+t,load=.35*math.sin(math.pi*t),warning=.6*math.sin(math.pi*t))
    if row=='brain_windup':
        # Brain pins this row with an absolute clock. Every sample must
        # read as a tell, regardless of the frame at which the pin begins.
        return Pose(beat=.12+t*.18,load=1.,warning=.72+.28*math.sin(math.pi*t)**2)
    if row=='windup':return attack_pose(i*START_MS/n)
    if row=='attack_side':return attack_pose(i*MOVE_MS/n)
    if row=='hit':return Pose(beat=t, hurt=math.sin(math.pi*t),warning=.5*math.sin(math.pi*t))
    if row=='death':return Pose(beat=t*.5,dead=t)
    if row=='death_idle':return Pose(dead=1.)
    raise ValueError(row)


def body_pitch(p):
    return 5.*p.travel-15.*p.load+25.*p.strike-12.*p.hurt+42.*smooth(p.dead/.65)


def body_transform(p,yaw):
    P=projection(yaw); pitch=body_pitch(p)*math.cos(math.radians(yaw))
    origin=(CENTER[0],CENTER[1]+1.5*math.sin(math.tau*p.beat)-2*p.load+2*p.hurt+16*smooth(p.dead/.8))
    return lambda x,z,y:add(origin,rot(P(x,z,y),pitch))


def abdomen_geometry(p):
    """Rigid link lengths in object space, with a flexing longitudinal axis."""
    pts=[(-8.,0.,2.)]
    for k,L in enumerate(LENGTHS):
        # The tail rises on the tell and trails behind the diving head.
        a=4.*math.sin(math.tau*p.beat-.6*k)-p.load*(9+4*k)+p.strike*(2+3*k)+p.dead*(10+4*k)
        a=math.radians(a)
        x,z,y=pts[-1];pts.append((x-L*math.cos(a),z,y+L*math.sin(a)))
    return pts


def wing_socket(pair,side):
    return (0.5 if pair==0 else -6.,side*7.,-5.5 if pair==0 else -3.5)


def wing_geometry(p,yaw,pair,side):
    """Screen root and tip of an independently flapping physical wing."""
    # Hind wings lag the forewings. The far pair has a small phase offset.
    theta=math.tau*p.beat-pair*.85+side*.22
    flap=22.+55.*math.sin(theta+.48)
    flap=flap*(1.-p.load)+56.*p.load
    flap=flap*(1.-p.strike)+12.*p.strike
    flap=flap*(1.-p.dead)+(-22.+pair*8.)*p.dead
    a=math.radians(flap)
    sweep=6.+pair*8.+p.strike*19.+p.dead*7.
    span=WING_SPANS[pair]
    f=body_transform(p,yaw)
    x,z,y=wing_socket(pair,side)
    root=f(x,z,y); tip=f(x-sweep, z+side*span*math.cos(a), y-span*math.sin(a))
    return root,tip


def draw_wing(c,p,yaw,pair,side,far):
    root,tip=wing_geometry(p,yaw,pair,side)
    dx,dy=sub(tip,root); length=max(.1,norm((dx,dy)))
    angle=math.degrees(math.atan2(-dx,dy))
    # The span axis is a transform of the same canonical wing. The chord
    # changes with view angle in a small bank of texture variants.
    f=body_transform(p,yaw)
    chord=sub(f(1.,0.,0.),f(0.,0.,0.))
    cross=(dy*chord[0]-dx*chord[1])/length
    sign=1 if cross>=0 else -1
    width=max(.42,round(abs(cross)*4)/4)
    hot=p.warning>.65
    # Distal packet disappears only in a few phases. The hinge never moves
    # away from the thorax. This does not change the physical wing length.
    dropout=(int(p.beat*8+pair*3+(0 if side>0 else 4))%11==5 and p.dead==0.) or (p.hurt>.6 and pair==1)
    span=WING_SPANS[pair]
    name=f'wing_{pair}_{side:+d}'
    with c.part(name,key=('wing',pair,far,sign,width,hot,dropout),at=root,degrees=angle,scale_y=length/span):
        if c.cached:return
        def q(x,y):return (sign*width*x,y)
        def poly(pts,col,edge=INK,w=.9):c.poly([q(*v) for v in pts],col,edge,w)
        def line(pts,col,w=.7):c.line([q(*v) for v in pts],col,w)
        # Narrow tapered glass blade, widened hindwing. Stepped tip is a
        # missing texture tile, not an anatomically shortened wing.
        W=8. if pair==0 else 10.
        end=span-5.5 if dropout else span
        outline=[(-1,0),(W*.55,5),(W,14),(W*.86,23),(W*.53,end-4),(W*.15,end),
                 (-W*.32,end-2),(-W*.64,end-8),(-W*.70,17),(-W*.48,7)]
        if dropout:outline[4:7]=[(W*.53,end-4),(W*.48,end-1),(0,end-1),(0,end-4),(-W*.32,end-4)]
        glass='#5f5369' if far else '#b1a0bb'; vein='#9981a4' if far else '#e0c9df'
        poly(outline,glass)
        poly([(0,1),(W*.55,6),(W*.72,15),(W*.47,24),(W*.17,end-3),(-.6,end-5)], '#806780' if far else '#d4b8d0',None)
        poly([(-.5,6),(-W*.46,12),(-W*.61,17),(-W*.32,22),(-.5,20)], MAGENTA if not hot else PINK,None)
        poly([(W*.2,23),(W*.56,24),(W*.4,29),(W*.08,28)], DARK,None)
        if end>=span-1:
            poly([(W*.09,end-7),(W*.44,end-7),(W*.15,end-2),(-W*.12,end-3)], PINK if hot else MAGENTA,None)
        line([(0,1),(.5,10),(1,20),(.25,end-2)],vein,1.)
        for y in (10,16,22):
            line([(.5,y),(W*.62,y+3)],MID if not far else RIDGE,.65)
            line([(.5,y),(-W*.49,y+3)],MID if not far else RIDGE,.65)
        if hot:line([(0,2),(.5,10),(1,20),(.25,end-2)],WHITE,.9)


def shell(c,yaw,rx,rz,ry,hot,kind):
    """A small faceted armor shell with material-space checker panels."""
    P=projection(yaw); a=math.radians(yaw)
    eye=(math.sin(a),math.cos(a),-.35)
    xs=(-rx,-.65*rx,.22*rx,.78*rx,rx)
    radii=(.35,.96,1.,.77,.35)
    n=12
    rings=[[(x,rz*r*math.cos(math.tau*j/n),ry*r*math.sin(math.tau*j/n)) for j in range(n)] for x,r in zip(xs,radii)]
    faces=[]
    def face(poly,color):
        u=[b-a for a,b in zip(poly[0],poly[1])]; v=[b-a for a,b in zip(poly[0],poly[2])]
        normal=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        if sum(a*b for a,b in zip(normal,eye))<=0:return
        d=sum(sum(a*b for a,b in zip(p,eye)) for p in poly)/len(poly)
        faces.append((d,poly,color))
    for i,(l,r) in enumerate(zip(rings,rings[1:])):
        for j in range(n):
            k=(j+1)%n; top=math.sin(math.tau*(j+.5)/n)
            color=RIDGE if top<-.55 else SHELL if top<.3 else DARK
            if kind=='abdomen' and i in (1,2) and (i+j//2)%2==0 and top<.4:
                color=WHITE if hot==2 else PINK if hot else MAGENTA
            if kind=='thorax' and i==1 and top<-.25:color=PINK if hot else MID
            face([l[j],l[k],r[k],r[j]],color)
    face(list(reversed(rings[0])),DARK);face(rings[-1],SHELL)
    for _,pts,color in sorted(faces,key=lambda f:f[0]):c.poly([P(*v) for v in pts],color,INK,.48)
    if kind=='head':
        # Large compound eyes extend from the front and the sides of the
        # head. Their projected centers are physical material points; the
        # front view shows two broad eyes, not two edge-on side decals.
        for side in (-1.,1.):
            facing=side*math.cos(a)
            if facing<-.38:continue
            center=P(rx*.38,side*rz*.66,-ry*.22)
            erx=math.hypot(rx*.61*math.cos(a),rz*.48*math.sin(a))
            ery=ry*.61
            c.oval(center,erx,ery,'#382c43',INK,1.05)
            c.oval(add(center,(-.2,-.35)),erx*.83,ery*.77,PINK if hot else '#a964a3',None)
            # Angular facet boundaries and a bright dorsal reflection.
            cx,cy=center
            c.poly([(cx-erx*.73,cy-ery*.18),(cx-erx*.35,cy-ery*.64),
                    (cx+erx*.20,cy-ery*.66),(cx+erx*.59,cy-ery*.32),
                    (cx+erx*.12,cy-ery*.06),(cx-erx*.41,cy+ery*.04)],
                   WHITE if hot else '#e5acd4',None)
            c.line([(cx-erx*.68,cy+ery*.18),(cx-erx*.12,cy+ery*.30),(cx+erx*.58,cy+ery*.08)],'#714866',.7)
            c.line([(cx+erx*.08,cy-ery*.55),(cx+erx*.28,cy-ery*.02),(cx+erx*.12,cy+ery*.65)],'#91608e',.6)
            c.line([(cx-erx*.45,cy-ery*.35),(cx-erx*.13,cy-ery*.51)],WHITE,1.1)
        # Paired short sensory antennae project from the upper front shield.
        for side in (-1.,1.):
            if side*math.cos(a)<-.4:continue
            c.line([P(rx*.40,side*rz*.30,-ry*.78),P(rx*.64,side*rz*.36,-ry*1.25),
                    P(rx*.92,side*rz*.42,-ry*1.39)],INK,1.05)
            c.disk(P(rx*.92,side*rz*.42,-ry*1.39),.8,RIDGE,None)


def draw_limb(c,name,a,b,length,far,upper):
    dx,dy=sub(b,a); angle=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=('leg',upper,far),at=a,degrees=angle,scale_y=norm((dx,dy))/length):
        if not c.cached:
            c.line([(0,0),(0,length)],INK,2.8 if upper else 2.)
            c.line([(0,1),(0,length-1)],MID if not far else DARK,1.25 if upper else .85)
            if upper:c.disk((0,length),1.25,RIDGE if not far else SHELL,INK,.6)


def leg_geometry(p,yaw,i,side):
    f=body_transform(p,yaw); x=-5.+i*5.
    root=f(x,side*5.,5.)
    # Flying dragonflies tuck their six legs forward under the thorax.
    goal=f(x+9.-3*p.hurt,side*(10.+4*p.hurt),13.-5*p.strike)
    knee,tip=two_bone_ik_points(root,goal,8.,9.,bend=1 if math.cos(math.radians(yaw))>=0 else -1,fold_margin=.1,extension_margin=.1)
    return root,knee,tip


def draw_legs(c,p,yaw,side,far):
    for i in range(3):
        a,b,d=leg_geometry(p,yaw,i,side); name=f'leg_{i}_{side:+d}'
        draw_limb(c,name+'_upper',a,b,8.,far,True);draw_limb(c,name+'_lower',b,d,9.,far,False)


def draw_packets(c,p,yaw):
    if p.strike<.1 and p.warning<.5 and p.hurt<.5:return
    f=body_transform(p,yaw)
    # A short burst of missing rectangular packets trails the tail; it is
    # cosmetic, not a spawned projectile or a second damage volume.
    for i in range(3):
        u=(p.beat*.8+i/3)%1
        at=f(-49.-19*u,0.,-6.+5*i+4*u)
        with c.part(f'packet_{i}',key=('packet',i,p.strike>.5),at=at):
            if c.cached:continue
            c.poly([(-2.5,-2.5),(2.5,-2.5),(2.5,2.5),(-2.5,2.5)],PINK if i%2==0 else DARK,INK,.7)
            c.poly([(-1.8,-1.8),(.4,-1.8),(.4,.4),(-1.8,.4)],WHITE,None)


def dissolve_parts(c,t):
    """Remove stable local pixel blocks before the recorded part blits.

    Wing and abdomen fragments disappear before the core. All pixels drop
    within the reserved frame margin. No full-frame postprocessing.
    """
    if t<.12:return
    if t>=.99:c.ops=[];return
    out=[];s=c.s; tile=3*s; pad=4*s
    for name,im,pivot,at,ang,sy in c.ops:
        delay=0. if name.startswith('wing') else .10 if name.startswith(('abdomen','leg')) else .20
        u=smooth((t-.12-delay)/(.91-.12-delay))
        if u>=.995:continue
        if u<=0:
            out.append(('fragment_'+name,im,pivot,at,ang,sy));continue
        seed=zlib.crc32(name.encode());dst=Image.new('RGBA',(im.width+2*pad,im.height+2*pad))
        for y in range(0,im.height,tile):
            for x in range(0,im.width,tile):
                rank=((seed+73*(x//tile)+157*(y//tile)+19*(x//tile)*(y//tile))%997)/997
                if rank<u:continue
                patch=im.crop((x,y,min(x+tile,im.width),min(y+tile,im.height)))
                if patch.getchannel('A').getbbox() is None:continue
                dx=round(u*pad*((seed+x*31+y*17)%5-2)/2)
                dst.alpha_composite(patch,(x+pad+dx,y+pad))
        if dst.getchannel('A').getbbox() is not None:
            out.append(('fragment_'+name,dst,(pivot[0]+pad,pivot[1]+pad),(at[0],at[1]+round(8*s*u*u)),ang,sy))
    c.ops=out


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True); f=body_transform(p,yaw)
    far=-1 if math.cos(math.radians(yaw))>=0 else 1;near=-far
    pitch=body_pitch(p)*math.cos(math.radians(yaw))
    for pair in (1,0):draw_wing(c,p,yaw,pair,far,True)
    draw_legs(c,p,yaw,far,True)
    pts=abdomen_geometry(p)
    # The plates share fixed object-space attachment points. Draw rear to
    # front according to camera depth to retain coherent turn silhouettes.
    order=sorted(range(len(LENGTHS)),key=lambda i:depth(pts[i],yaw))
    for i in order:
        a,b=pts[i],pts[i+1]
        center=tuple((v+w)/2 for v,w in zip(a,b)); screen=f(*center)
        # Each center is the midpoint of its two rigid FK joints.
        # The principal shell projection handles longitudinal foreshortening.
        # Only the authored tail bend and body pitch rotate its local art.
        bend=math.degrees(math.atan2(b[2]-a[2],a[0]-b[0]))*math.cos(math.radians(yaw))
        hot=2 if p.warning>.7 and (i+int(p.beat*8))%3==0 else int(p.warning>.5)
        rad=RADII[i]
        with c.part(f'abdomen_{i}',key=('abdomen',i,yaw,hot),at=screen,degrees=pitch-bend):
            if not c.cached:shell(c,yaw,LENGTHS[i]*.62,rad,rad*.76,hot,'abdomen')
    for name,x,rx,rz,ry in [('thorax',0.,12.,8.8,10.),('head',15.,10.,10.5,9.5)]:
        hot=int(p.warning>.55)
        with c.part(name,key=(name,yaw,hot),at=f(x,0,0),degrees=pitch):
            if not c.cached:shell(c,yaw,rx,rz,ry,hot,name)
    draw_legs(c,p,yaw,near,False)
    # A tiny bright mandibular clamp marks the exact biting end of the head.
    at=f(22.,0.,4.)
    with c.part('mandibles',key=('jaws',yaw,p.load>.5,p.strike>.5),at=at,degrees=pitch):
        if not c.cached:
            P=projection(yaw); spread=5. if p.load>.5 else 2.2
            for side in (-1,1):
                c.poly([P(0,side*3,-1),P(5,side*spread,1),P(8,side*1.3,2),P(3,side*1.1,4)],DARK,INK,.8)
                c.line([P(1,side*3,0),P(5,side*spread,1),P(7,side*1.3,2)],WHITE if p.strike>.5 else RIDGE,.7)
    for pair in (1,0):draw_wing(c,p,yaw,pair,near,False)
    draw_packets(c,p,yaw)
    if p.dead:dissolve_parts(c,p.dead)
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Packet Loss','Flyer','Floating','Light','Float',
    ['bug','dragonfly','glitch'],'A corrupted dragonfly. Its four wings lose texture packets before it dives at a target.')
ACTOR_METADATA['tags']=['enemy','automaton','bug','dragonfly']
ACTOR_METADATA['actions']={'default_preset':'packet_loss_bite'}
for semantic,row in [('locomotion.fly','fly'),('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']=[
    {'t':START_MS/MOVE_MS,'event':'hitbox_active_start','source':'packet_loss.bite'},
    {'t':(START_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'packet_loss.bite'}]
TRACK_PARENTS={'head':'thorax','mandibles':'head','abdomen_0':'thorax'}
for i in range(1,len(LENGTHS)):TRACK_PARENTS[f'abdomen_{i}']=f'abdomen_{i-1}'
for side in (-1,1):
    for pair in (0,1):TRACK_PARENTS[f'wing_{pair}_{side:+d}']='thorax'
    for i in range(3):
        name=f'leg_{i}_{side:+d}'; TRACK_PARENTS[name+'_upper']='thorax';TRACK_PARENTS[name+'_lower']=name+'_upper'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    # One list for the recording and the publish: the part flipbook refuses
    # tween rows the sheet's recording did not share parts for.
    tween_rows=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,tween_rows=tween_rows,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=tween_rows,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
