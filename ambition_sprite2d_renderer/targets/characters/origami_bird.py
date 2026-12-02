"""A folded paper crane with hinged wings and a folding death pose.

The faces use an orthographic projection. This is a stylized fold model,
not a solution of the exact origami crease pattern.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, frame_phase, smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K

TARGET_NAME = 'origami_bird'
FRAME_SIZE = (224, 216)
ROOT = (112., 106.)
ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 85), ('glide', 8, 100)]
LOOPS = set(K.LOOPS) | {'glide'}
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Origami Bird", "Avian", "Small", "Light", "Fly", ["paper", "flying", "neutral"],
    "A paper crane of the Art dimension, folded from one square, that flies. It does not attack first; struck, it "
    "dives at whoever struck it. Some carry things, and some show the way.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation':'turnaround','events':[]}
INK = '#664865'
PINK = '#e880b8'
PINK_LIGHT = '#f7c7df'
PINK_DARK = '#ab508b'
CYAN = '#81c6dc'
CYAN_DARK = '#5595b5'
PAPER = '#fff3ee'
PAPER_SHADE = '#d9c7db'
CREASE = '#a77b9c'


def project(p, yaw, elevation=18.):
    """Project a 3D point, with x forward and z up."""
    x,y,z=p
    a,b=math.radians(yaw),math.radians(elevation)
    u=x*math.cos(a)+y*math.sin(a)
    depth=-x*math.sin(a)+y*math.cos(a)
    return u,depth*math.sin(b)-z*math.cos(b)


def blend(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def face(c,pts,color,yaw,edge=INK,width=1.15):
    c.poly([project(p,yaw) for p in pts],color,edge,width)


def crease(c,a,b,yaw,color=CREASE,width=.85):
    c.line([project(a,yaw),project(b,yaw)],color,width)


def stripe(c,tri,color,yaw,t0,t1):
    """Print a narrow band across the triangle, inside the paper edge."""
    a,b,tip=tri
    face(c,[blend(a,tip,t0),blend(b,tip,t0),blend(b,tip,t1),blend(a,tip,t1)],color,yaw,None)


def wing_points(sign, angle):
    # Wing hinges run along the fore-aft body axis. Every point rotates
    # about that line together, so the wing does not stretch as it beats.
    a=math.radians(angle)
    def point(x,y,z):
        return (x,sign*(5+y*math.cos(a)-z*math.sin(a)),
                4+y*math.sin(a)+z*math.cos(a))
    return [point(-22,0,0),point(21,0,0),point(-15,57,0),point(-3,12,2.8)]


def wing(c,sign,at,pitch,yaw,flap):
    name='near' if sign>0 else 'far'
    flap=round(flap,6)
    with c.part(name+'_wing',at=at,degrees=pitch,parent='body',key=('wing',sign,yaw,flap)):
        back,front,tip,ridge=wing_points(sign,flap)
        # An underside is cyan. A raised wing exposes the printed surface.
        top=flap>0 if sign>0 else flap<0
        col=PINK if top else CYAN
        shade=PINK_DARK if top else CYAN_DARK
        if sign<0:col=shade;shade=PINK_DARK if top else '#477f9c'
        face(c,[back,front,tip],col,yaw)
        face(c,[back,ridge,tip],shade,yaw,None)
        face(c,[front,ridge,tip],PINK_LIGHT if top and sign>0 else col,yaw,None)
        stripe(c,[front,ridge,tip],PAPER if top else '#b5e0e7',yaw,.42,.48)
        crease(c,ridge,tip,yaw,INK,.9)
        crease(c,back,front,yaw,INK,.8)


def body(c,at,pitch,yaw,fold):
    # Neck and tail pivot at the body. The reversed head fold stays visible.
    # On death both extend toward the plane of the opening paper.
    f=round(fold,6)
    nose=(18,0,5); rump=(-18,0,4); keel=(0,0,-12)
    near=(0,8,3);far=(0,-8,3); top=(0,0,12)
    nt=blend((43,0,36),(55,0,6),f)
    tt=blend((-46,0,29),(-55,0,6),f)
    beak=blend((58,0,28),(61,0,4),f)
    with c.part('tail',at=at,degrees=pitch,parent='body',key=('tail',yaw,f)):
        face(c,[rump,(-7,3,8),tt],PAPER_SHADE,yaw)
        face(c,[rump,(-7,-3,8),tt],PINK_DARK,yaw)
        crease(c,(-12,0,6),tt,yaw)
    with c.part('neck',at=at,degrees=pitch,parent='body',key=('neck',yaw,f)):
        face(c,[nose,(8,-4,6),nt],PAPER_SHADE,yaw)
        face(c,[nose,(8,4,6),nt],PAPER,yaw)
        crease(c,(14,0,6),nt,yaw)
        lower=blend(nt,beak,.22);lower=(lower[0]-3,0,lower[2]-4*(1-f))
        face(c,[nt,lower,beak],PINK,yaw)
        face(c,[nt,blend(nt,beak,.65),beak],PINK_DARK,yaw,None)
    with c.part('body',at=at,degrees=pitch,key=('body',yaw)):
        face(c,[rump,far,keel],PAPER_SHADE,yaw)
        face(c,[far,nose,keel],PINK_DARK,yaw)
        face(c,[rump,top,near],PINK_LIGHT,yaw)
        face(c,[top,nose,near],PAPER,yaw)
        face(c,[near,nose,keel],PAPER_SHADE,yaw)
        face(c,[rump,near,keel],PINK,yaw)


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS);a=math.tau*t
    at=ROOT;pitch=0.;flap=36+39*math.sin(a);fold=0.;fade=1.
    if row in ('idle','walk'):
        at=add(ROOT,(0,3*math.sin(a-.6)));pitch=2+4*math.sin(a)
        if row=='walk':pitch+=6;flap=25+56*math.sin(a)
    elif row=='glide':flap=6+5*math.sin(a);pitch=3
    elif row=='notice':
        k=math.sin(math.pi*t);at=add(ROOT,(0,-6*k));pitch=-14*k;flap=15+57*k
    elif row=='windup':pitch=39;flap=72+5*math.sin(a)
    elif row=='attack_side':
        k=math.sin(math.pi*t);pitch=39-33*t;flap=68-57*k;at=add(ROOT,(12*k,12*k))
    elif row=='hit':pitch=-23;flap=18
    elif row=='death':
        fold=smoothstep(t);at=add(ROOT,(0,30*fold));pitch=40*fold;flap=45*(1-fold)
        fade=max(0.,1-max(0.,t-.76)/.24)
    return at,pitch,flap,fold,fade


def scene(row,i,n,yaw=19.):
    at,pitch,flap,fold,fade=pose(row,i,n)
    c=PartScene(sys.modules[__name__],subpixel=True)
    if row=='death' and fold>=.78:
        # The opened sheet has the same printed faces and diagonal creases.
        with c.part('paper',at=at,degrees=pitch,key='flat_sheet'):
            q=[(-43,0,0),(0,-43,0),(43,0,0),(0,43,0)]
            cols=(PINK,PAPER,CYAN,PINK_LIGHT)
            for j,col in enumerate(cols):face(c,[(0,0,0),q[j],q[(j+1)%4]],col,35.)
            crease(c,q[0],q[2],35.);crease(c,q[1],q[3],35.)
        return c,fade
    wing(c,-1,at,pitch,yaw,flap)
    body(c,at,pitch,yaw,fold)
    wing(c,1,at,pitch,yaw,flap)
    if row=='notice':
        with c.part('notice',at=add(at,(43,-45)),key='notice'):
            c.poly([(-2,-8),(2,-8),(1,0),(-1,0)],CYAN,INK,.9);c.disk((0,5),1.7,CYAN,INK,.9)
    return c,fade


def render_frame(row,i,n):
    if row=='turnaround':
        yaw=90. if i==2 else 53. if i in (1,3) else 19.
        c,_=scene('glide',0,8,yaw);im=c.finish()
        if i<2:
            out=Image.new('RGBA',FRAME_SIZE);rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),(0,0));return out
        return im
    c,fade=scene(row,i,n);im=c.finish()
    return rigdoc.faded_canvas(im,fade) if fade<1 else im


_render_frame=render_frame


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
                    frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                    body_metrics_fn=lambda w,h:body_metrics_for_box((91,85,134,127),w,h),
                    animation_key_map={name:name for name,_,_ in ROWS},parts=True,
                    frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
