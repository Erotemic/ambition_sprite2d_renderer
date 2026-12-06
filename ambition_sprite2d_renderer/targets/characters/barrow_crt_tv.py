"""A walnut CRT television, ordinary or possessed.

The active 4:3 picture is authored in the same plane as the cabinet front.
The screen corners and the sampled curved aperture are frame anchors, not
measurements of the raster. Both ordinary facings retain the controls on the
same physical side. Screen content can be composited without touching the case.
"""
from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rig import add, rotate_point as rot, frame_phase as phase
from ...core.measure import body_metrics_for_box
from ._appliance_art import projection, draw_power_cord, telescoping_feet
from . import barrow_kitchen_cabinets as cabinet

TARGET_NAME = 'barrow_crt_tv'
FRAME_SIZE = (360, 224)
CENTER_X, GROUND = 180, 198
SIDE_YAW = 68
TURN_YAWS = (112, 101, 90, 79, 68)
DEPTH, WIDTH, HEIGHT = 25, 56, 79
DEPTH_RISE = .035
MOUNTS = tuple((x, z) for x in (-DEPTH+10, DEPTH-10) for z in (-WIDTH+19, WIDTH-19))
CORD = (-DEPTH, -WIDTH+12, -10)
INK, WOOD, WOOD_LIGHT, WOOD_DARK = '#292825', '#926541', '#c49a69', '#573b2e'
TRIM, CHROME, TRIM_DARK = '#b5a991', '#e9dfc8', '#55514a'
RUBBER, RUBBER_LIGHT = '#393b37', '#777b70'
# Front-plane coordinates: u points right in the picture, v points down.
# The 72 x 54 picture is 4:3 before projection. The rounded boundary is
# a superellipse sampled in UV; the exact same polygon is painted and exported.
SCREEN = (-49., -70., 23., -16.)
SCREEN_EXPONENT = 3.6
SCREEN_SAMPLES = 40
ROWS = cabinet.MICROWAVE.rows
LOOPS = cabinet.LOOPS


def project(yaw):
    return projection(yaw, DEPTH_RISE)


def front(yaw):
    P = project(yaw)
    return lambda u,v: P(DEPTH+.75, -u, v)


def rounded(cx, cy, rx, ry, power=5., samples=40):
    """Closed superellipse, clockwise from the midpoint of the right edge."""
    def signed(v):
        return math.copysign(abs(v)**(2/power), v)
    return [(cx+rx*signed(math.cos(i*math.tau/samples)),
             cy+ry*signed(math.sin(i*math.tau/samples))) for i in range(samples)]


def screen_uv_outline():
    return rounded(.5,.5,.5,.5,SCREEN_EXPONENT,SCREEN_SAMPLES)


def screen_uv_point(u,v):
    x0,y0,x1,y1 = SCREEN
    return x0+(x1-x0)*u, y0+(y1-y0)*v


def screen_point(yaw,u,v):
    return front(yaw)(*screen_uv_point(u,v))


def screen_outline(yaw):
    return [screen_point(yaw,u,v) for u,v in screen_uv_outline()]


def pose_geometry(p,yaw,prop_form):
    P = project(yaw)
    origin = (CENTER_X, GROUND-(5 if prop_form else 14)-max(P(x,z,0)[1] for x,z in MOUNTS)+p.bob-9*p.dead)
    angle = p.tilt*(1 if yaw<=90 else -1)
    return origin,angle


def screen_anchors(yaw, origin, angle=0.):
    points = {
        'screen_tl': (0.,0.), 'screen_tr': (1.,0.),
        'screen_br': (1.,1.), 'screen_bl': (0.,1.),
        'screen_center': (.5,.5),
    }
    points.update({f'screen_clip_{i:02d}': uv for i,uv in enumerate(screen_uv_outline())})
    return {name: dict(zip(('x','y'),add(origin,rot(screen_point(yaw,*uv),angle)))) for name,uv in points.items()}


def prop_metadata(yaw):
    origin,angle = pose_geometry(cabinet.Pose(spirit=0),yaw,True)
    return {'anchors': screen_anchors(yaw,origin,angle)}


def face_shape(c,F,cx,cy,rx,ry,color,edge=INK,width=1.,power=5.):
    c.poly([F(u,v) for u,v in rounded(cx,cy,rx,ry,power)],color,edge,width)


def rect(c,F,x0,y0,x1,y1,color,edge=None,w=1.):
    c.poly([F(x0,y0),F(x1,y0),F(x1,y1),F(x0,y1)],color,edge,w)


def dial(c,F,u,v,r,angle):
    face_shape(c,F,u,v,r+1.1,r+1.1,TRIM_DARK,INK,.8,2.)
    face_shape(c,F,u,v,r,r,'#beb9a6',INK,.7,2.)
    face_shape(c,F,u,v,r*.71,r*.71,'#44443f',None,power=2.)
    for i in range(9):
        a=math.radians(140+i*32)
        c.line([F(u+math.cos(a)*(r+1.1),v+math.sin(a)*(r+1.1)),
                F(u+math.cos(a)*(r+2.4),v+math.sin(a)*(r+2.4))],CHROME,.55)
    a=math.radians(angle)
    c.line([F(u,v),F(u+math.cos(a)*r*.72,v+math.sin(a)*r*.72)],CHROME,1.35)
    c.line([F(u-r*.6,v-r*.45),F(u-r*.25,v-r*.75)],CHROME,.65)


def cabinet_art(c,yaw):
    P=project(yaw); F=front(yaw)
    # A deep tube case tapers towards its rear rather than looking like a
    # modern flat screen. The front face is nearly vertical in either view.
    plan=rounded(0,-HEIGHT/2,WIDTH,HEIGHT/2,6.,32)
    face=[P(DEPTH,-u,v) for u,v in plan]
    back=[P(-DEPTH,-u*.84, v*.88) for u,v in plan]
    c.poly(back,WOOD_DARK,INK,1.4)
    for i in range(len(plan)):
        j=(i+1)%len(plan)
        u,v=plan[i]
        # Only the outer silhouette remains exposed after the front is drawn.
        color=WOOD_LIGHT if v<-HEIGHT*.78 else ('#745038' if v>-HEIGHT*.24 else WOOD)
        c.poly([back[i],back[j],face[j],face[i]],color,None)
    # Side panel veneer. Horizontal grain follows the actual depth axis.
    sign=1 if yaw<90 else -1
    if abs(math.cos(math.radians(yaw)))>.03:
        for i in range(6):
            y=-64+i*9
            c.line([P(-DEPTH+7,sign*WIDTH*.87,y),P(DEPTH-5,sign*WIDTH*.98,y+1)],'#664730',.65)
        for i in range(5):
            y=-60+i*3.0
            c.line([P(-DEPTH+6,sign*WIDTH*.89,y),P(-DEPTH+17,sign*WIDTH*.94,y+.5)],INK,1.15)
        # Thin bevel seam follows the side panel, not the front artwork.
        c.line([P(-DEPTH+3,sign*WIDTH*.84,-64),P(-DEPTH+3,sign*WIDTH*.84,-13)],'#c08f63',.8)
    c.poly(face,WOOD,INK,1.4)
    face_shape(c,F,0,-HEIGHT/2,53.7,37.3,WOOD_LIGHT,WOOD_DARK,.85,6.)
    face_shape(c,F,0,-HEIGHT/2,51.5,35.5,TRIM_DARK,INK,1.,7.)
    face_shape(c,F,0,-HEIGHT/2,49.8,33.8,TRIM,CHROME,1.,7.)
    # Screen opening: dark rubber inside a bright rolled metal lip.
    cx=(SCREEN[0]+SCREEN[2])/2; cy=(SCREEN[1]+SCREEN[3])/2
    face_shape(c,F,cx,cy,38.9,30.5,'#746e60',INK,1.,4.)
    face_shape(c,F,cx,cy,37.7,29.0,'#d3c7ad',None,power=4.)
    face_shape(c,F,cx,cy,36.9,28.0,'#292c29',INK,.65,SCREEN_EXPONENT)
    # Control panel is on the viewer's right in every independently drawn view.
    face_shape(c,F,36.5,-42,12.1,30.2,'#494840',INK,.9,7.)
    c.line([F(25.8,-66),F(25.8,-18)],CHROME,.7)
    dial(c,F,36.5,-61.5,6.3,-67)
    dial(c,F,36.5,-44.2,5.0,35)
    for k in range(8):
        y=-32+k*2.3
        c.line([F(28.4,y),F(44.6,y)],'#222622',1.15)
        c.line([F(28.7,y+.8),F(44.1,y+.8)],'#73726a',.55)
    # Power switch, status lamp, and small metal maker's plate.
    rect(c,F,29,-11.5,35.5,-7.5,'#262822',INK,.55)
    rect(c,F,29.8,-11,34.8,-9.1,'#989483')
    face_shape(c,F,42,-9.5,1.5,1.5,'#6d402b',INK,.6,2.)
    rect(c,F,-8,-11,9,-7.5,'#5c5a50',None)
    for i in range(5):
        c.line([F(-6.5+i*2.8,-9.6),F(-5.5+i*2.8,-9.6)],'#d4cbb5',.55)
    c.line([F(-47,-4),F(47,-4)],WOOD_DARK,.9)


def glass_art(c,yaw):
    F=front(yaw)
    # Opaque switched-off glass. The eventual picture covers exactly this
    # polygon; no opaque reflection or bezel is baked across its boundary.
    c.poly(screen_outline(yaw),'#253b39',None)
    x0,y0,x1,y1=SCREEN;cx=(x0+x1)/2;cy=(y0+y1)/2
    for k in range(1,17):
        scale=1-k*.047
        # Soft curved, green-grey phosphor glass, darker at the corners.
        rgb=(37+k*2,59+k*2,57+k*2)
        face_shape(c,F,cx-.35*k,cy-.22*k,(x1-x0)/2*scale,(y1-y0)/2*scale,rgb,None,power=SCREEN_EXPONENT)
    c.line([F(-43,-53),F(-41.5,-62),F(-34,-65),F(-18,-65.8)],'#90a39a',1.0)
    c.line([F(-42,-48),F(-42,-52)],'#91a59a',.7)
    c.line([F(10,-21),F(17,-23),F(19,-28)],'#536d63',.65)


def static_art(c,yaw,charge,index):
    # A ghost on the phosphor, with deterministic interference entirely inside
    # the aperture. This is a separate local raster on the cabinet track.
    F=front(yaw); x0,y0,x1,y1=SCREEN
    c.poly(screen_outline(yaw),'#213b37',None)
    for k in range(19):
        v=(k+.5)/19
        half=.5*(1-abs(2*v-1)**SCREEN_EXPONENT)**(1/SCREEN_EXPONENT)
        u0,u1=.5-half+.014,.5+half-.014
        col=('#7fa799' if (k+index)%5==0 else '#476c61') if charge else '#3b5951'
        c.line([screen_point(yaw,u0,v),screen_point(yaw,u1,v)],col,.7 if charge else .48)
        u=.5+math.sin(k*9.87+index*3.1)*half*.65
        c.line([screen_point(yaw,u,v),screen_point(yaw,min(u1,u+.12),v)],'#b0c9ab' if charge else '#5b8575',.75)
    # A spectral face, not a face-shaped sticker on the wooden cabinet.
    for u in (-28,1):
        face_shape(c,F,u,-47,7.1,9.0,'#a9d3ab',None,power=2.)
        face_shape(c,F,u+(2 if yaw<=90 else -2),-45,3.2,5.2,'#182d29',None,power=2.)
    c.line([F(-35,-57),F(-22,-52 if charge else -57)],'#c6e4c1',1.8)
    c.line([F(-5,-52 if charge else -57),F(8,-57)],'#c6e4c1',1.8)
    mouth=[F(-24,-32),F(-18,-37),F(-11,-34),F(-4,-38),F(3,-32),F(-5,-28),F(-17,-28)]
    c.poly(mouth,'#c4e5c0','#82aa8b',.85)
    c.line([F(-17,-32),F(-6,-32)],'#263b32',1.4)
    face_shape(c,F,42,-9.5,1.5,1.5,'#e4a058',None,power=2.)


def scene(p,t,yaw,*,prop_form=False):
    c=PartScene(SimpleNamespace(TARGET_NAME=TARGET_NAME,FRAME_SIZE=FRAME_SIZE,GROUND=GROUND),subpixel=True)
    P=project(yaw);origin,angle=pose_geometry(p,yaw,prop_form)
    body=lambda q:add(origin,rot(q,angle))
    if not prop_form:
        draw_power_cord(c,P,body,p,yaw,CENTER_X,socket=CORD,ground=GROUND)
    telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=MOUNTS,ground=GROUND,
                     ink=INK,rubber=RUBBER,rubber_l=RUBBER_LIGHT,metal_d='#575b51',metal_l='#b7b8a6',
                     project=project,level_floor=True,prop_support=True)
    with c.part('cabinet',key=('cabinet',yaw),at=origin,degrees=angle):
        if not c.cached:cabinet_art(c,yaw)
    with c.part('glass',key=('glass',yaw),at=origin,degrees=angle):
        if not c.cached:glass_art(c,yaw)
    if not prop_form and p.spirit>.02:
        charge=p.charge>.45; index=round(t*12)%4
        with c.part('phosphor',key=('phosphor',yaw,charge,index),at=origin,degrees=angle):
            if not c.cached:static_art(c,yaw,charge,index)
    if not prop_form and p.blast:
        side=1 if yaw<=90 else -1
        root=body(screen_point(yaw,.84 if side>0 else .16,.53))
        index=round(t*40)%cabinet.MICROWAVE.active
        # Reuse the existing spectral-pulse effect and timing for the initial
        # enemy art; gameplay design can replace it independently of the TV.
        with c.part('blast',key=('blast',side,index),at=root):
            if not c.cached:cabinet.blast_art(c,cabinet.MICROWAVE,side,index)
    return c


def prop_frame(yaw=SIDE_YAW):
    # No post-render floor correction: the shared geometry establishes the
    # ground plane, and the authored screen anchors match this exact placement.
    return scene(cabinet.Pose(spirit=0),0.,yaw,prop_form=True).finish()


def frame_pose(row,i,n):
    left=row.endswith('~mirrored'); row=row.removesuffix('~mirrored')
    if row=='turnaround':
        return cabinet.idle(cabinet.MICROWAVE),0.,TURN_YAWS[n-1-i if left else i]
    return cabinet.pose(cabinet.MICROWAVE,row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW


def render_frame(row,i,n):
    p,t,yaw=frame_pose(row,i,n)
    return scene(p,t,yaw).finish(ground_lock=p.dead>0)


METADATA={'actor':{'character_id':TARGET_NAME,'display_name':'Haunted CRT Television'},
          'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk'},
          'actions':{'default_preset':'barrow_microwave_pulse'},
          'animation_bindings':{k:{'animation':a,'events':[]} for k,a in {
              'default':'idle','locomotion.walk':'walk','locomotion.run':'run','locomotion.turnaround':'turnaround',
              'action.melee.primary':'attack_side','combat.hurt':'hit','combat.death':'death'}.items()},
          'tags':['enemy','undead','barrow','construct']}


def render(out_dir:str|Path,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    mirror={f'{r}~mirrored':r for r,_,_ in ROWS}
    rows=ROWS+[(f'{r}~mirrored',n,ms) for r,n,ms in ROWS]
    parents={k:'cabinet' for k in ('glass','phosphor','cord','plug','blast')}
    for x,z in MOUNTS:
        name=f'foot_{x}_{z}';parents[name+'_stem']='cabinet';parents[name]=name+'_stem'
    outputs=build_sheet(target=TARGET_NAME,rows=rows,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=METADATA,sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box((CENTER_X-62,GROUND-95,CENTER_X+62,GROUND+1),w,h),
        animation_key_map={r:r for r,_,_ in ROWS},mirror_of=mirror,parts=True,
        frame_transform_out=transform,track_parents=parents)
    parts=publish_rig_flipbook(TARGET_NAME,rows,render_frame,outputs,transform,out_dir,track_parents=parents)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':METADATA}}
