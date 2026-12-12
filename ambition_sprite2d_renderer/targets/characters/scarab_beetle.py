"""Nile scarab, with articulated digging legs and independent dung ball.

The body uses flat, inked contours. The three leg pairs share the spatial
joint solver and contact gait with the other arthropods. The elytra hinge
at the thorax; the ball has its own rotation track.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import direction_degrees, frame_phase, rotate_point, smooth_track, smoothstep, yaw_camera
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from . import _history_ancient_kit as H
from ._hermit_crab_lineage import chitin_section

TARGET_NAME = 'scarab_beetle'
FRAME_SIZE = (352, 208)
CX, GROUND = 176., 177.
BODY_BOX = (120, 102, 227, 178)
ROWS = [
    (row, 33, 33) if row == 'attack_side' else (row, count, ms)
    for row, count, ms in K.ENEMY_ROWS
] + [('turnaround', 5, 85)]
TWEENS = ['idle', 'walk']
YAW = 78.
TURN_YAWS = (-90., -45., 0., 45., 90.)
BALL_RADIUS = 31.
LEG_LENGTHS = ((29., 33.), (29., 31.), (31., 34.))
INK = '#223641'
SHELL = '#269997'
LIGHT = '#76d7c5'
PALE = '#b7efe1'
DARK = '#175665'
MID = '#246f7b'
FAR = '#256775'
FAR_LIGHT = '#4a9a9b'
LEG = '#315963'
JOINT = '#203f4c'
VIOLET = '#786baa'
GOLD = '#e2bf75'
DUNG = '#9d724e'
DUNG_DARK = '#725039'
DUNG_LIGHT = '#c49a68'
STRAW = '#e4c38b'

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Scarab Beetle', 'nile', 'Multileg', 'Small', 'Light', 'Walk',
    ['beetle', 'scarab', 'faience'],
    'A big blue-green scarab of the History dimension\'s Nile that rolls a dung ball in front of it. It scurries '
    'fast, backs off and digs in, then shoves the ball at you and runs in behind it.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}


@dataclass(frozen=True)
class Pose:
    shift: float = 0.
    bob: float = 0.
    tilt: float = 0.
    gait: float = 0.
    stride: float = 0.
    ball_shift: float = 0.
    spin: float = 0.
    fan: float = .5
    antenna: float = 0.
    spread: float = 0.
    brace: float = 0.
    reach: float = 0.
    flip: float = 0.
    wave: float = 0.
    eyes: str = 'open'
    fade: float = 1.
    dust: float = 0.
    push_ball: bool = True


def pose(row, i, n):
    t = frame_phase(i, n, row in K.LOOPS)
    q = math.tau*t
    if row == 'idle':
        return Pose(bob=.6*math.sin(q), fan=.5+.26*math.sin(q), antenna=5*math.sin(q))
    elif row == 'walk':
        return Pose(bob=-1.1*abs(math.sin(q*2)), gait=t, stride=1., spin=360*t,
                    fan=.4, antenna=4*math.sin(q*2))
    elif row == 'notice':
        k=math.sin(math.pi*min(1.,t*1.3))
        return Pose(shift=-4*k,bob=-4*k,tilt=-17*k,fan=.5+.5*k,
                    antenna=-12*k,reach=-k,eyes='wide')
    elif row == 'windup':
        k=.5+.5*math.sin(q*2)
        return Pose(shift=-9,bob=2,tilt=5+2*k,gait=t,stride=.45,fan=.2,
                    antenna=8,brace=.65+.3*k,reach=-.5,eyes='narrow',dust=k)
    elif row == 'attack_side':
        brace = smooth_track(t, [(0, 0), (.29, 1), (.35, 1), (.42, 0), (1, 0)])
        push = smooth_track(t, [(0, 0), (.35, 0), (.43, 1), (.53, 1), (.72, 0), (1, 0)])
        roll = max(0., min(1., (t - .35) / .20))
        return Pose(shift=-10*brace+8*push, bob=2*brace, tilt=6*brace-3*push,
                    ball_shift=9*push, spin=235*roll, gait=roll*2,
                    stride=.8*push, brace=brace, reach=.7*push-.5*brace,
                    fan=.4, antenna=8*(brace+push), eyes='narrow' if brace+push>.15 else 'open',
                    dust=.8*push)
    elif row == 'hit':
        k=math.sin(math.pi*t)
        return Pose(shift=-6*k,bob=-3*k,tilt=-10*k,spread=k,fan=.5+.5*k,
                    antenna=-15*k,eyes='shut')
    elif row == 'death':
        u=smoothstep(min(1.,t/.6))
        return Pose(shift=-5*u,bob=-23*math.sin(math.pi*u)+8*u,tilt=-180*u,
                    flip=u,wave=(1-t)*math.sin(q*4),spread=.25*u,
                    ball_shift=10*u,spin=60*u,fan=.15,eyes='shut',
                    fade=max(0.,1-max(0.,t-.75)/.25))
    elif row == 'turnaround':
        return Pose(push_ball=False)
    else:
        raise ValueError(row)


def body_point(p, lateral, down, forward):
    return lateral, GROUND-32+p.bob+down, forward+p.shift


def leg_root(p, side, pair):
    # All three pairs attach to the thorax, not the wing cases.
    return body_point(p, side*(14.,17.,14.)[pair], 3., (-13.,0.,15.)[pair])


def foot_goal(p, side, pair):
    root=leg_root(p,side,pair)
    if p.flip:
        return (side*(31+5*p.wave), root[1]+(24+5*p.wave), root[2]+(-15.,2.,20.)[pair])
    else:
        step,lift,_=sample_step(p.gait+.5*((pair+(side>0))%2),0.,9*p.stride,7*p.stride,stance=.63) if p.stride else (0.,0.,0.)
        forward=(-47.,-3.,43.)[pair]+p.shift+step
        y=GROUND-4-lift
        width=(34.,46.,32.)[pair]
        if pair==0:
            forward-=6*p.brace
        elif pair==2:
            # Forelegs reach toward the rear of the ball. During notice they lift.
            if p.push_ball:
                forward+=7+7*p.reach
                width=17.
                y-=18+8*max(0.,-p.reach)+8*max(0.,p.reach)
                if p.brace:
                    y+=12*p.brace
        return side*width,y,forward


def leg_chain(p,side,pair):
    root=leg_root(p,side,pair)
    return root,*two_bone_ik_spatial(root,foot_goal(p,side,pair),*LEG_LENGTHS[pair],
                                    (side*.65,-.85,(-1.3,-.65,1.3)[pair]),
                                    fold_margin=.2,extension_margin=.2)


def shape(c,points,color,edge=INK,w=1.8):
    c.spline_polygon(points,color,edge,w,steps=8)


def line(c,points,color,w=1.4):
    c.spline_line(points,color,w,steps=7)


def local_segment(c,name,a,b,role,far,parent,chirality=1):
    length=max(.5,math.dist(a,b)); L=max(5.,5.*round(length/5))
    radius={'femur':4.4,'tibia':3.1,'digging':5.3}[role]*(.86 if far else 1.)
    color,light=(FAR,FAR_LIGHT) if far else (LEG,LIGHT)
    angle=direction_degrees(a,b)-90.
    with c.part(name,key=('leg',role,far,L,chirality),at=a,degrees=angle,scale_y=length/L,parent=parent):
        # The shared chitin painter gives the femur a rigid, overlapping plate.
        if role=='femur':
            chitin_section(c,L,radius,color,light,DARK,JOINT,INK,taper=.62)
        elif role=='digging':
            # The digging blade widens toward its distal edge. Three blunt
            # teeth are part of the outer contour, not separate spikes.
            h=chirality;r=radius
            pts=[(-2.8,-3),(-3.3,3),(-3.7,L*.48),(-4.9,L*.82),
                 (-4.4,L+1),(1.5,L+2),(5.2,L+1),(9.1,L*.84),
                 (5.5,L*.70),(8.2,L*.60),(4.4,L*.48),(6.5,L*.35),
                 (3.5,L*.24),(2.7,0),(0,-4)]
            c.poly([(h*x,y) for x,y in pts],color,INK,1.45)
            line(c,[(h*-1.4,1),(h*-2.1,L*.40),(h*-3.0,L*.86)],light,1.25)
            line(c,[(h*2.9,L*.27),(h*3.8,L*.53),(h*4.7,L*.78)],DARK,1.15)
        else:
            r=radius
            shape(c,[(-r*.65,-3),(-r,2),(-r*.88,L*.5),(-r*.55,L),
                     (0,L+2),(r*.7,L),(r,L*.38),(r*.7,1),(0,-4)],color,INK,1.6)
            line(c,[(-r*.6,2),(-r*.5,L*.48),(-r*.22,L-1)],light,1.15)
    return angle


def draw_leg(c,p,side,pair,project,far,roll,yaw):
    a,b,d=map(project,leg_chain(p,side,pair));name=f'leg_{side:+d}_{pair}'
    local_segment(c,name+'_femur',a,b,'femur',far,'thorax')
    chirality=side if abs(yaw)<20 else (1 if yaw>=0 else -1)
    ang=local_segment(c,name+'_tibia',b,d,'digging' if pair==2 else 'tibia',far,name+'_femur',chirality)
    toe_angle=ang*.36+roll*.64 if pair==2 or p.flip else roll
    sign=side if abs(yaw)<20 else (1 if yaw>=0 else -1)
    with c.part(name+'_tarsus',key=('tarsus',far,pair,sign),at=d,degrees=toe_angle,parent=name+'_tibia'):
        col=FAR if far else LEG
        shape(c,[(sign*x,y) for x,y in [(-2.4,-3),(1.5,-3),(3.8,.4),(8.,2.),(9.,4.),(4.6,4.4),(0.,3.1),(-2.,1.)]],col,INK,1.15)
        c.line([(sign*3.,1.5),(sign*4.,3.7)],JOINT,1.1)
        c.line([(sign*6.,2.4),(sign*7.,4.)],JOINT,1.0)
        c.line([(sign*8.,3.5),(sign*10.,5.2),(sign*8.5,5.8)],INK,1.2)


def thorax(c,yaw,flip):
    # View-dependent flat contours, not a lit surface mesh.
    a=math.radians(yaw);w=math.hypot(23*math.sin(a),25*math.cos(a));h=24.
    shape(c,[(-w,-8),(-w*.84,-h*.82),(-w*.40,-h),(w*.26,-h*.83),
             (w*.83,-h*.55),(w,-1),(w*.73,11),(0,14),(-w*.8,11)],SHELL,INK,2.2)
    shape(c,[(-w*.84,2),(-w*.28,9),(w*.35,8),(w*.91,1),(w*.72,13),(0,16),(-w*.75,12)],DARK,None)
    shape(c,[(-w*.77,-13),(-w*.45,-20),(w*.25,-17),(w*.69,-11),(w*.36,-12),(-w*.24,-14)],LIGHT,None)
    line(c,[(-w*.78,4),(-w*.3,11),(w*.29,11),(w*.78,5)],MID,1.2)
    for side in (-1,1):
        for x,y in [(.66,-7),(.74,-3),(.60,0)]:c.disk((side*x*w,y),.85,MID,None)
    if flip>.5:
        for y in (-4,3,10):line(c,[(-w*.57,y),(0,y+2),(w*.57,y)],JOINT,1.2)


def abdomen(c,yaw):
    a=math.radians(yaw); w=math.hypot(29*math.sin(a),24*math.cos(a))
    shape(c,[(-w,-5),(-w*.8,-20),(0,-26),(w*.84,-18),(w,0),(w*.72,15),
             (0,20),(-w*.73,14)],DARK,INK,2.)
    for y in (1,8,14):line(c,[(-w*.80,y-4),(0,y+1),(w*.80,y-4)],JOINT,1.4)


def case_outline(c,yaw,side,far):
    # Each case is attached to the front of the abdomen. Blend hand-authored
    # side and frontal silhouettes by the view's sine; retain the medial seam.
    a=math.radians(yaw); s=math.sin(a); f=math.cos(a)
    sign=1 if s>=0 else -1; q=abs(s)
    side_pts=[(3,-11),(-10,-25),(-30,-29),(-47,-20),(-53,-5),(-49,7),(-35,14),(-15,15),(1,8),(5,-1)]
    front_pts=[(0,-12),(8,-24),(19,-27),(28,-20),(31,-6),(28,7),(20,14),(9,14),(1,8),(0,-1)]
    def P(k):
        x,y=side_pts[k];u,v=front_pts[k]
        return (q*sign*x+f*side*u, (q*y+f*v)/(q+f))
    points=[P(k) for k in range(len(side_pts))]
    col=FAR if far else SHELL;light=FAR_LIGHT if far else LIGHT
    shape(c,points,col,INK,2.1)
    def blend(x,y,u,v):return(q*sign*x+f*side*u,(q*y+f*v)/(q+f))
    shape(c,[blend(-49,-5,28,-4),blend(-43,6,23,6),blend(-24,10,12,10),
             blend(-4,5,2,5),blend(1,8,1,8),blend(-15,14,9,13),blend(-35,13,20,13),blend(-48,6,27,6)],DARK,None)
    shape(c,[blend(-48,-14,26,-16),blend(-33,-24,18,-24),blend(-15,-22,7,-21),
             blend(-6,-15,2,-14),blend(-22,-17,11,-17),blend(-35,-18,18,-18)],light,None)
    line(c,[blend(-40,-23,20,-25),blend(-28,-27,15,-26),blend(-17,-25,10,-23)],VIOLET,2.3)
    line(c,[blend(-47,-15,25,-15),blend(-43,-20,23,-19)],GOLD,1.45)
    # Longitudinal striae and punctures are painted on the case, not on the torso.
    for j in range(3):
        y=-8+6*j; u=9+5*j
        line(c,[blend(-46,y-2,u,-19),blend(-32,y-5,u+2,-7),
                blend(-16,y-3,u+1,4),blend(-2,y+1,u*.7,10)],MID,1.1)
        for k in range(3):
            c.disk(blend(-38+10*k,y-2,u+2,k*6-12),.75,DARK,None)


def wing(c,yaw,side):
    a=math.radians(yaw);s=math.sin(a);f=math.cos(a)
    def P(x,y):return (s*x+side*f*(-x)*.5,y)
    shape(c,[P(0,0),P(-18,-23),P(-39,-29),P(-50,-20),P(-45,-8),P(-23,3)],
          '#83b3af',DARK,1.4)
    for x,y in [(-39,-29),(-50,-20),(-45,-8)]:line(c,[P(0,0),P(x*.5,y*.62),P(x,y)],'#608f90',1.1)


def head(c,yaw,eyes):
    a=math.radians(yaw);q=abs(math.sin(a));f=math.cos(a);sign=1 if yaw>=0 else -1
    def P(x,y,u,v):return(q*sign*x+f*u,(q*y+f*v)/(q+f))
    points=[P(-14,-5,-17,-5),P(-8,-12,-9,-14),P(5,-12,9,-14),P(15,-6,17,-5),
            P(18,2,15,7),P(12,8,8,11),P(-7,8,-8,11),P(-15,4,-15,7)]
    shape(c,points,MID,INK,2.)
    shape(c,[P(-10,-6,-12,-6),P(-4,-10,-7,-10),P(5,-10,7,-10),P(9,-6,12,-6),P(1,-4,0,-4)],LIGHT,None)
    # A clypeal digging rake with rounded teeth, not a pair of mandibles.
    rake=[P(7,2,-12,3),P(16,-1,-14,8),P(20,2,-12,12),P(19,6,12,12),P(14,10,14,8),P(6,8,12,3)]
    shape(c,rake,DARK,INK,1.4)
    for j in range(5):
        if q>.85 and j>2:continue
        p=P(17.5-j*.9,1.8+j*2.3,-11+j*5.5,11.)
        c.poly([(p[0]-2,p[1]-1.2),(p[0]+2,p[1]-1.2),
                (p[0]+q*sign*4,p[1]+f*4+1.4)],DARK,INK,.9)
    for side in (-1,1):
        if q>.85 and side==(1 if yaw>0 else -1):continue
        x,y=P(-3,-2,side*13,-1)
        x+=side*f*.7
        c.oval((x,y),3.8,4.4 if eyes=='wide' else 3.7,INK,DARK,1.)
        if eyes=='shut':c.line([(x-2,y),(x+2,y+.5)],GOLD,1.1)
        else:
            c.oval((x+.45*sign,y+.1),2.2,2.35 if eyes!='narrow' else 1.4,GOLD,None)
            c.disk((x+.8*sign,y),1.2,INK,None);c.disk((x-.6,y-1.2),.75,PALE,None)
    line(c,[P(7,0,-8,1),P(12,1,0,3),P(13,3,8,1)],INK,1.)


def antenna(c,fan,far,side,front):
    h=side if front else 1
    color=FAR if far else LEG
    line(c,[(0,0),(h*4,-5),(h*8,-13)],INK,3.8)
    line(c,[(0,0),(h*4,-5),(h*8,-13)],color,2.2)
    tip=(h*8,-13)
    # Lamellae share a root and spread into three flat rounded leaves.
    for j in (-1,0,1):
        a=(j*(10+30*fan))*h
        points=[(0,0),(-2.7,-4),(-2.8,-10),(0,-13),(2.8,-10),(2.4,-4)]
        pts=[rotate_point(pt,a) for pt in points]
        shape(c,[(x+tip[0],y+tip[1]) for x,y in pts],DARK if far else MID,INK,1.05)
        x,y=rotate_point((-1,-8),a);c.line([tip,(tip[0]+x,tip[1]+y)],FAR_LIGHT if far else LIGHT,.85)


def draw_ball(c,at,spin):
    with c.part('ball',key='ball',at=at):
        pts=K.ellipse_points(0,0,BALL_RADIUS,BALL_RADIUS,54,1.2,random.Random('scarab-ball'))
        shape(c,pts,DUNG,INK,2.)
    with c.part('ball_texture',key='ball_texture',at=at,degrees=spin,parent='ball'):
        rng=random.Random('scarab-ball-texture')
        for j in range(24):
            a=rng.random()*math.tau;d=math.sqrt(rng.random())*(BALL_RADIUS-6)
            x,y=math.cos(a)*d,math.sin(a)*d;r=rng.uniform(1.4,4.4)
            if j%3==0:
                line(c,[(x-r,y+1),(x,y-2),(x+r,y-1)],STRAW,1.25)
            else:
                line(c,[(x-r,y),(x-.3*r,y+r*.65),(x+r,y+r*.1)],DUNG_DARK,1.45)
                c.disk((x-r*.2,y-r*.6),1.25,DUNG_LIGHT,None)
    # Keep the light cue fixed as the material rotates underneath.
    with c.part('ball_lighting',key='ball_lighting',at=at,parent='ball'):
        line(c,[(-23,-12),(-18,-21),(-9,-25),(2,-26)],DUNG_LIGHT,3.)
        line(c,[(24,13),(18,22),(7,28),(-5,28)],DUNG_DARK,3.4)


def view_frame(p,yaw,*,show_ball=True):
    c=PartScene(sys.modules[__name__],subpixel=True)
    project,depth=yaw_camera(yaw,CX,depth_to_y=.09)
    root=project(body_point(p,0,0,0));roll=p.tilt*(1 if yaw>=0 else -1)
    def proj(pt):
        x,y=project(pt);dx,dy=rotate_point((x-root[0],y-root[1]),roll)
        return root[0]+dx,root[1]+dy
    def at(x,y,z):return proj(body_point(p,x,y,z))
    far,near=sorted((-1,1),key=lambda s:depth(body_point(p,s*15,0,0)))
    c.bind('thorax',root,degrees=roll)
    ball_at=(CX+math.sin(math.radians(yaw))*(87+p.ball_shift),GROUND-BALL_RADIUS)
    if show_ball and not p.flip:
        draw_ball(c,ball_at,p.spin)
    for pair in (0,1,2):draw_leg(c,p,far,pair,proj,abs(yaw)>1.,roll,yaw)
    with c.part('abdomen',key=('abdomen',yaw),at=at(0,0,-25),degrees=roll,parent='thorax'):
        abdomen(c,yaw)
    for side in (far,near):
        hinge=at(side*8,-4,1)
        # Raise both cases behind the pronotum; the two hinge axes are distinct.
        open_angle=(1 if yaw>=0 else -1)*30*p.spread*abs(math.sin(math.radians(yaw)))+side*25*p.spread*math.cos(math.radians(yaw))
        if p.spread>.02:
            with c.part(f'wing_{side:+d}',key=('wing',yaw,side),at=hinge,degrees=roll+open_angle*1.8,parent='abdomen'):
                wing(c,yaw,side)
        with c.part(f'elytron_{side:+d}',key=('elytron',yaw,side,side==far and abs(yaw)>1.),at=hinge,
                    degrees=roll+open_angle,parent='abdomen'):
            case_outline(c,yaw,side,side==far and abs(yaw)>1.)
    with c.part('thorax',key=('thorax',yaw,p.flip>.5)):
        thorax(c,yaw,p.flip)
    for pair in (0,1,2):draw_leg(c,p,near,pair,proj,False,roll,yaw)
    head_at=at(0,1,26)
    front=abs(yaw)<30
    for side in (far,near):
        if side==near:continue
        with c.part(f'antenna_{side:+d}',key=('antenna',side,front,True,round(p.fan,3)),at=at(side*8,-8,32),
                    degrees=roll+p.antenna+(side*10 if front else 0),parent='head'):
            antenna(c,p.fan,True,side,front)
    with c.part('head',key=('head',yaw,p.eyes),at=head_at,degrees=roll,parent='thorax'):
        head(c,yaw,p.eyes)
    with c.part(f'antenna_{near:+d}',key=('antenna',near,front,False,round(p.fan,3)),at=at(near*8,-9,35),
                degrees=roll+p.antenna+(near*10 if front else 0),parent='head'):
        antenna(c,p.fan,False,near,front)
    if p.dust>.06:
        with c.part('dust',key=('dust',round(p.dust,3)),at=(root[0]-35,GROUND-3)):
            for x,y,r in [(-15,-1,4),(-5,-5,5),(4,-3,4)]:c.oval((x*p.dust,y),r*p.dust,r*.5*p.dust,'#b99770',None)
    if p.flip:
        c.align_ground(GROUND)
        if show_ball:
            draw_ball(c,ball_at,p.spin)
    image=c.finish()
    return rigdoc.faded_canvas(image,p.fade) if p.fade<1 else image


def _render_frame(row,i,n):
    # Turnaround omits the separate carried prop to expose the full body.
    return view_frame(pose(row,i,n),TURN_YAWS[i] if row=='turnaround' else YAW,show_ball=row!='turnaround')


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
                    frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                    body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={r:r for r,_,_ in ROWS},parts=True,
                    frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
