"""Haunted handheld dryer, with an intact household form using the same shell.

Object-space x points down the nozzle; +z is the switch side. Heat is a
local effect, never part of the collision body or ordinary prop.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, rotate_point as rot, frame_phase as phase, smooth_track as track
from ._appliance_art import SIDE_ON_RISE, side_on_projection as projection, surface, seam, draw_power_cord

TARGET_NAME = 'barrow_hair_dryer'
FRAME_SIZE = (256, 170)
CENTER_X = 128
GROUND = 119
BODY_BOX = (90, 49, 166, 119)
SIDE_YAW = 18
TURN_YAWS = (162, 132, 90, 48, 18)
BASE_ROWS = [('idle',8,125), ('walk',12,80), ('run',12,65), ('turnaround',5,45),
             ('notice',6,95), ('windup',8,65), ('attack_side',24,65),
             ('hit',6,70), ('death',12,85), ('death_idle',4,200)]
MIRROR_OF = {f'{r}~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{r}~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','windup','death_idle'}
CORD_SOCKET = (-20,0,32)
SWITCH_SOCKET = (-16,8,10)
NOZZLE = (36,0,-15)
INTAKE = (-32,0,-15)
INK = '#332b29'
ENAMEL,LIGHT,DARK = '#a56b54','#d8a084','#754c40'
METAL,METAL_L,METAL_D = '#a39f93','#dfd6bb','#5e5d57'
RUBBER,RUBBER_L = '#413d38','#797166'
GHOST,GHOST_L,GHOST_D = '#91c1a2','#d1ead0','#527f71'
HOT,HOT_L,HOT_D = '#eea354','#ffe0a0','#bd6243'

@dataclass(frozen=True)
class Pose:
    tilt: float = 0.
    bob: float = 0.
    spirit: float = 1.
    heat: float = 0.
    blast: float = 0.
    cord: float = 0.
    dead: float = 0.

IDLE=Pose()
READY=Pose(tilt=-9,bob=-1,spirit=1.12,heat=1,cord=.4)
FIRE=Pose(tilt=0,bob=-1,spirit=1.12,heat=1,blast=1,cord=.8)
SPENT=Pose(tilt=7,spirit=.75,heat=.35,cord=.4)
DEAD=Pose(tilt=75,spirit=0,dead=1)


def keyed(t,keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); s=math.sin(math.tau*t)
    if row=='idle':return replace(IDLE,tilt=1.3*s,bob=1.6*s,cord=.25*s)
    if row in {'walk','run'}:
        return replace(IDLE,tilt=(7 if row=='run' else 4)+1.8*s,bob=2*s,cord=.5*s)
    if row=='notice':return keyed(t,[(0,IDLE),(.5,Pose(tilt=-9,bob=-3,spirit=1.12)),(1,IDLE)])
    if row=='windup':return replace(READY,tilt=-9+.75*s,heat=.9+.1*s)
    if row=='attack_side':
        # 8 tell, 8 active, 8 recovery. Keep full reach in the active window.
        p=keyed(i/n,[(0,IDLE),(4/n,READY),(7/n,READY),(8/n,FIRE),(15/n,FIRE),
                     (16/n,SPENT),(22/n,IDLE),(1,IDLE)])
        return replace(p,tilt=p.tilt+.8*p.heat*math.sin(math.pi*i/2))
    if row=='hit':return keyed(t,[(0,IDLE),(.25,Pose(tilt=-15,spirit=.65,cord=-.7)),(1,IDLE)])
    if row=='death':return keyed(t,[(0,IDLE),(.24,Pose(tilt=-12,spirit=1.2)),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':return DEAD
    raise ValueError(row)


def section(x,rz,ry,cy=-15,n=16):
    return [(x,rz*math.cos(math.tau*i/n),cy+ry*math.sin(math.tau*i/n)) for i in range(n)]


def tube(c,P,yaw,rings,palettes):
    """Cull and depth-sort actual loft faces, including the end caps."""
    a=math.radians(yaw); eye=(math.sin(a),math.cos(a),-SIDE_ON_RISE)
    def visible(pts):
        u=[b-a for a,b in zip(pts[0],pts[1])];v=[b-a for a,b in zip(pts[0],pts[2])]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        return sum(x*y for x,y in zip(cross,eye))>1e-6
    def distance(pts):return sum(sum(x*y for x,y in zip(q,eye)) for q in pts)/len(pts)
    faces=[]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(a)):
            k=(i+1)%len(a);pts=[a[i],a[k],b[k],b[i]]
            if not visible(pts):continue
            colors=palettes[j]; q=math.sin(math.tau*(i+.5)/len(a))
            idx=0 if q<-.35 else 2 if q>.4 else 1
            faces.append((distance(pts),pts,colors[idx]))
    for pts,fill in ((list(reversed(rings[0])),DARK),(rings[-1],palettes[-1][1])):
        if visible(pts):faces.append((distance(pts),pts,fill))
    # Outline the projected convex silhouette, not every tessellated facet.
    pts=sorted(set(P(*v) for ring in rings for v in ring))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def chain(points):
        out=[]
        for q in points:
            while len(out)>=2 and cross(out[-2],out[-1],q)<=0:out.pop()
            out.append(q)
        return out
    hull=chain(pts)[:-1]+chain(reversed(pts))[:-1]
    c.poly(hull,DARK,INK,1.4)
    for _,pts,fill in sorted(faces,key=lambda item:item[0]):surface(c,P,pts,fill,None)
    c.line(hull+[hull[0]],INK,1.)


def shell_art(c,yaw,prop_form):
    P=projection(yaw)
    rings=[section(-30,11,12),section(-26,15,16),section(-12,16,17),
           section(8,13,14),section(24,9,10),section(32,9,9)]
    tube(c,P,yaw,rings,[(LIGHT,ENAMEL,DARK)]*5)
    # Mold seam and ribbed intake collar: the rear plane is not the nozzle.
    for x in (-29,-25,-21):
        r=section(x,12 if x==-29 else 15,13 if x==-29 else 16)
        for i in range(len(r)):
            a=math.tau*(i+.5)/len(r)
            if math.cos(a)*math.cos(math.radians(yaw))-SIDE_ON_RISE*math.sin(a)>.12:
                seam(c,P,[r[i],r[(i+1)%len(r)]],METAL_D if x==-29 else DARK,.9)
    if math.cos(math.radians(yaw))>.12:
        seam(c,P,[(-10,15,-24),(2,13,-23),(13,11,-20)],LIGHT,1.8)
        seam(c,P,[(-12,16,-9),(5,14,-9),(19,10,-10)],DARK,.9)
        # A molded badge and optional scuffs share the real side of the shell.
        surface(c,P,[(-10,16,-17),(1,15,-17),(1,15,-13),(-10,16,-13)],METAL_L,DARK,.6)
        if not prop_form:seam(c,P,[(-18,15,-5),(-14,15,-9),(-11,15,-7)],'#775343',1.15)
    # Intake vents on the cylindrical rear cap; visible in either oblique view.
    if abs(math.cos(math.radians(yaw)))>.35:
        for j in range(4):
            a=-25+j*3; z=14 if math.cos(math.radians(yaw))>=0 else -14
            seam(c,P,[(a,z,-21),(a,z,-11)],RUBBER,1.5)


def handle_art(c,yaw,prop_form):
    P=projection(yaw)
    # Two sides of a tapered pistol grip, mounted well into the barrel.
    outline=[(-18,-7),(-4,-5),(-5,4),(-15,30),(-17,33),(-27,31),(-29,27),(-19,0)]
    a=[(x,-7,y) for x,y in outline];b=[(x,7,y) for x,y in outline]
    near=b if math.cos(math.radians(yaw))>=0 else a;far=a if near is b else b
    surface(c,P,far,DARK,INK,1.2)
    for i in range(len(a)):
        k=(i+1)%len(a);surface(c,P,[far[i],far[k],near[k],near[i]],DARK,INK,.65)
    surface(c,P,near,ENAMEL,INK,1.3)
    s=7 if near is b else -7
    seam(c,P,[(-17,s,0),(-21,s,17),(-25,s,27)],LIGHT,1.25)
    # Rubber strain relief connects to the cord's actual socket.
    surface(c,P,[(-25,-5,29),(-15,-5,29),(-15,5,29),(-25,5,29)],RUBBER,INK,.8)
    for x in (-23,-20,-17):seam(c,P,[(x,-5,31),(x,5,31)],RUBBER_L,.85)


def switch_art(c,yaw,heat):
    P=projection(yaw)
    surface(c,P,[(-4,0,-6),(4,0,-6),(4,0,7),(-4,0,7)],RUBBER,INK,.85)
    y=-2-heat*3
    surface(c,P,[(-3,1,y-2),(3,1,y-2),(3,1,y+2),(-3,1,y+2)],METAL_L,INK,.6)
    c.disk(P(0,1,5),.95,HOT if heat else METAL_D,None)


def nozzle_art(c,yaw,heat):
    P=projection(yaw)
    # Flared concentrator with an inset dark mouth and visible heating grille.
    rings=[section(27,10,10),section(32,12,9),section(36,13,7.5)]
    tube(c,P,yaw,rings,[(METAL_L,METAL,METAL_D),(METAL,METAL_D,RUBBER)])
    surface(c,P,rings[-1],METAL_D,INK,1.2)
    inner=section(36.25,10.4,5.6)
    surface(c,P,inner,'#3a2926' if heat else RUBBER,INK,.7)
    for zz in (-7,-3.5,0,3.5,7):
        seam(c,P,[(36.4,zz,-19.5),(36.4,zz,-10.5)],HOT if heat else METAL,.95)
    if heat:
        seam(c,P,[(36.6,-8,-15),(36.6,-4,-17),(36.6,0,-13),(36.6,4,-17),(36.6,8,-15)],HOT_L,1.2)


def ghost_art(c,look):
    # A wisp anchored to the rear intake; its tail curves back into the vent.
    c.poly([(-2,15),(-10,8),(-14,0),(-12,-11),(-6,-18),(3,-18),(10,-12),
            (12,-4),(8,3),(3,7),(4,11)],GHOST,GHOST_D,1.25)
    c.line([(-11,-4),(-8,-13),(-3,-16),(3,-16)],GHOST_L,1.4)
    for x in (-5,5):
        c.oval((x,-5),2.8,3.1,GHOST_D,None)
        c.oval((x+look,-5),1.05,1.35,GHOST_L,None)
    c.line([(-8,-10),(-2,-7)],GHOST_D,1.3);c.line([(2,-7),(8,-10)],GHOST_D,1.3)
    c.line([(-3,2),(0,0),(3,2)],GHOST_D,1.2)


# The visible cone ends at the authored hitbox's far edge (90 px forward
# from the body center). The nozzle is about 34 px forward in the side view.
HEAT_REACH = 56


def heat_plume_art(c, sign, phase_index):
    """An advecting, translucent air volume, not outlined ribbons or sparks.

    The scalar field gives the jet a feathered edge and moving compression
    fronts. It is published as a localized flipbook component of the rig.
    """
    s = c.s
    xs = np.arange(-2*s, (HEAT_REACH+1)*s)/s
    ys = np.arange(-19*s, 19*s)/s
    x, y = np.meshgrid(xs, ys)
    u = np.clip(x/HEAT_REACH, 0, 1)
    t = phase_index/8
    # The width grows downstream, with a little rolling turbulence at the edge.
    w = 5.0 + 9.0*u
    travel = x/15 - 2*t
    center = u*1.5*np.sin(math.tau*(travel*.53+.17))
    edge = 1.0 + .16*u*np.cos(math.tau*travel + np.sign(y)*1.7)
    q = np.abs(y-center)/(w*edge)
    smooth = lambda v: np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
    envelope = smooth((1.12-q)/.30)
    fade = smooth((HEAT_REACH-x)/12)*smooth((x+2)/3)
    # Broad pressure fronts arc across the stream, advancing toward the tip.
    # They modulate the entire volume, rather than drawing parallel lines.
    front = .5+.5*np.cos(math.tau*(travel+.24*(y/w)**2 + .11*y/w + .09*np.sin(math.tau*(y/23+x/41-t))))
    turbulence = .5+.5*np.sin(math.tau*(x/10-3*t+y/19))
    density = (.48+.34*front**3+.18*turbulence)*envelope*fade
    core = np.exp(-2.8*((y-center)/w)**2)*np.exp(-x.clip(0)/24)
    pale = np.clip(.23+.65*core+.39*front**4,0,1)
    warm = np.array([224,139,78]); white = np.array([255,250,222])
    rgb = warm[None,None,:]*(1-pale[...,None])+white[None,None,:]*pale[...,None]
    alpha = 228*density
    # The leading faces of compression fronts catch a brief pale highlight.
    # These are short transverse wisps, not continuous streamwise strokes.
    crest = front**12 * smooth((.86-q)/.28)
    crest *= (.42+.58*np.cos(math.tau*(y/35 + .3*t + x/47))**2) * fade
    rgb = rgb*(1-.65*crest[...,None])+white[None,None,:]*(.65*crest[...,None])
    alpha = np.maximum(alpha, 200*crest)
    # No colored pixels beyond the stream's silhouette, and no black stroke.
    rgba = np.dstack((rgb,alpha)).clip(0,255).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    ox, oy = c.center
    if sign < 0:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        x0 = -(HEAT_REACH+1)*s+1
    else:
        x0 = -2*s
    c.local.image.alpha_composite(im,(ox*s+x0,oy*s-19*s))


def heat_stream(c,p,t,yaw,body):
    if p.blast<.05:return
    sign=1 if math.cos(math.radians(yaw))>=0 else -1
    muzzle=body(projection(yaw)(*NOZZLE))
    k=round(t*23)%8
    with c.part('heat_plume',key=('heat_plume',sign,k),at=muzzle):
        if not c.cached:heat_plume_art(c,sign,k)


def view_frame(p,t,yaw,*,mirrored=False,prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P=projection(yaw); f=math.cos(math.radians(yaw)); side=1 if f>=0 else -1
    angle=(35 if prop_form else p.tilt)*side
    if prop_form:
        # Rest the hard shell/grip on the surface, not on the cord.
        supports=[P(*v) for x,rz,ry in ((-26,15,16),(-12,16,17),(36,13,7.5)) for v in section(x,rz,ry)]
        supports += [P(x,z,y) for x,y in ((-17,33),(-27,31),(-29,27)) for z in (-7,7)]
        bottom=max(rot(q,angle)[1] for q in supports)
        origin=(CENTER_X,GROUND-bottom-1)
    else:
        # Gravity-bound actor skims a few pixels above the same floor anchor.
        # Keep the plug on the floor and let the shell bob independently.
        origin=(CENTER_X,81+p.bob+12*p.dead)
    body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,CENTER_X,socket=CORD_SOCKET,
                    ground=GROUND)
    with c.part('handle',key=('handle',yaw,prop_form),at=origin,degrees=angle):
        if not c.cached:handle_art(c,yaw,prop_form)
    if math.cos(math.radians(yaw))>.12:
        heat=round(p.heat*4)/4
        with c.part('switch',key=('switch',yaw,heat),at=body(P(*SWITCH_SOCKET)),degrees=angle):
            if not c.cached:switch_art(c,yaw,heat)
    if not prop_form and p.spirit>.02:
        root=body(P(*INTAKE)); look=round(f*2)/2
        at=add(root,rot((-3*side,-18*p.spirit),angle))
        with c.part('ghost',key=('ghost',look),at=at,degrees=angle,scale_y=p.spirit):
            if not c.cached:ghost_art(c,look)
    with c.part('shell',key=('shell',yaw,prop_form),at=origin,degrees=angle):
        if not c.cached:shell_art(c,yaw,prop_form)
    heat=round(p.heat*3)/3
    with c.part('nozzle',key=('nozzle',yaw,heat),at=origin,degrees=angle):
        if not c.cached:nozzle_art(c,yaw,heat)
    if not prop_form:heat_stream(c,p,t,yaw,body)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):return view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    if row=='turnaround':return view_frame(IDLE,0,TURN_YAWS[n-1-i if left else i],mirrored=left)
    return view_frame(pose(row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW,mirrored=left)


TRACK_PARENTS={k:'shell' for k in ('handle','switch','ghost','nozzle','cord','heat_plume')}
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Haunted Hair Dryer'},
    'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Light','locomotion_hint':'Walk'},
    'actions':{'default_preset':'barrow_hair_dryer_blast'},
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
        'locomotion.turnaround':'turnaround','action.melee.primary':'attack_side',
        'combat.hurt':'hit','combat.death':'death'}.items()},
    'tags':['enemy','undead','barrow','construct'],
}


def render(out_dir: str | Path,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
