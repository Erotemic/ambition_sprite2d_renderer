"""Giant moa of Aotearoa, with feathered neck and strong running legs.

Local feather, neck, skull and leg rasters move with the joints.
The moa has no wings.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, rotate_point, frame_phase, smooth_track
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...authoring.skeleton import two_bone_ik_points
from ...core.curves import catmull_rom_path
from . import _art_cast_kit as K
from . import _history_americas_kit as A

TARGET_NAME = 'moa'
FRAME_SIZE = (352, 320)
GROUND = 314.
PIVOT_X = 152.
KICK_FRAMES = 20
KICK_CONTACT = (9, 10)
ROWS = [('attack_side', KICK_FRAMES, 80) if row == 'attack_side' else (row, count, ms)
        for row, count, ms in K.ENEMY_ROWS if row != 'windup']
ROWS += [('turnaround', 5, 85)]
TWEENS = ['idle', 'walk', 'notice', 'attack_side', 'hit', 'death']
WALK = Gait(51., .55, 20., swing='cosine')

ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Moa', 'aotearoa', 'Biped', 'Large', 'Heavy', 'Walk', ['bird', 'ratite', 'moa', 'kick'],
    'A giant moa of the History dimension with coarse red-brown plumage, no wings, '
    'a long feathered neck, a small flat head and massive three-toed feet. '
    'It lowers its head and neck, draws one leg up and kicks forward.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#382820'
PLUME = '#98704a'
SHADE = '#715039'
DEEP = '#5b412f'
LIGHT = '#b78a5b'
TIP = '#c39b6a'
MID = '#a67c51'
LEG = '#9c9380'
LEG_DARK = '#6d6455'
LEG_LIGHT = '#c2b6a0'
CLAW = '#51473b'
BEAK = '#cbb995'
BEAK_DARK = '#8f7d61'


def shape(c, points, fill, edge=None, width=1.8):
    c.poly(catmull_rom_path(points, steps=6), fill, edge, width)


def line(c, points, color, width=1.2):
    c.line(catmull_rom_path(points, closed=False, steps=6), color, width)


def feather(c, x, y, w, h, slant, color, accent=None):
    """A narrow tapered group of hair-like feathers."""
    shape(c, [(x-w*.5, y), (x+w*.28, y-2), (x+w*.44+slant*.4, y+h*.48),
              (x+slant, y+h), (x-w*.47+slant*.66, y+h*.46)], color)
    if accent:
        line(c, [(x-w*.16,y+2), (x+slant*.4-w*.13,y+h*.42),
                 (x+slant*.85,y+h*.83)], accent, .85)


def torso(c, at, pitch, view):
    with c.part('torso', at=at, degrees=pitch, key=('torso', view)):
        if view == 'side':
            outline = [(-63,-3),(-58,-23),(-43,-38),(-19,-46),(13,-45),(37,-38),
                       (55,-24),(64,-6),(62,14),(48,36),(35,45),(28,52),(20,45),
                       (12,55),(2,48),(-8,57),(-18,49),(-29,56),(-37,44),
                       (-48,48),(-48,35),(-60,33),(-57,20),(-67,13)]
            dark = [(-60,8),(-48,21),(-22,26),(7,27),(36,19),(58,4),
                    (53,29),(33,44),(13,50),(-12,48),(-33,46),(-51,33)]
            dorsal = [(-55,-14),(-42,-31),(-20,-39),(7,-38),(33,-31),
                      (48,-21),(26,-24),(4,-23),(-22,-19),(-45,-5)]
            groups = [(-44,-18,13,33,-10),(-27,-25,15,39,-9),(-9,-28,17,41,-9),
                      (11,-27,17,40,-7),(31,-22,14,40,-6),(46,-13,12,33,-7),
                      (-48,10,13,23,-9),(-32,6,14,35,-8),(-13,6,15,39,-8),
                      (7,4,15,39,-7),(25,4,15,35,-6),(43,3,13,26,-5)]
        elif view == 'quarter':
            outline = [(-52,-3),(-48,-23),(-30,-38),(-5,-46),(23,-42),(44,-30),
                       (56,-13),(58,7),(49,28),(35,44),(25,51),(16,46),(6,56),
                       (-4,49),(-15,55),(-26,48),(-38,50),(-39,36),(-50,34),(-47,21),(-55,12)]
            dark = [(-48,8),(-29,23),(-3,28),(23,24),(48,10),(53,24),(32,45),
                    (9,50),(-15,49),(-36,44),(-47,28)]
            dorsal = [(-42,-17),(-29,-33),(-6,-39),(20,-35),(38,-26),(23,-22),
                      (2,-24),(-19,-20),(-36,-7)]
            groups = [(-35,-20,13,35,-5),(-16,-27,16,40,-5),(4,-29,17,43,-3),
                      (23,-24,15,39,-2),(40,-15,12,30,-2),(-35,10,13,26,-7),
                      (-18,4,15,39,-5),(1,3,17,41,-4),(21,3,15,36,-2),(39,5,13,27,-3)]
        else:
            outline = [(-46,-1),(-40,-25),(-22,-41),(0,-46),(22,-41),(40,-25),
                       (46,-1),(42,22),(33,38),(25,50),(16,45),(8,54),(0,48),
                       (-8,54),(-16,45),(-25,50),(-33,38),(-42,22)]
            dark = [(-44,5),(-28,23),(0,29),(28,23),(44,5),(37,34),(24,47),
                    (0,50),(-24,47),(-37,34)]
            dorsal = [(-38,-16),(-24,-33),(0,-39),(24,-33),(38,-16),(18,-22),
                      (0,-24),(-18,-22)]
            groups = [(x,-23+abs(x)*.2,13,36, -x*.1) for x in (-31,-15,0,15,31)]
            groups += [(x,7,13,35-abs(x)*.18,-x*.1) for x in (-30,-15,0,15,30)]
        shape(c, outline, PLUME, INK, 2.3)
        shape(c, dark, SHADE)
        shape(c, dorsal, MID)
        for k,(x,y,w,h,s) in enumerate(groups):
            feather(c,x-w*.18,y+2,w*.62,h*.95,s, (MID,PLUME,LIGHT,MID)[k%4],
                    (TIP if k%3==1 else None))
            feather(c,x+w*.29,y+5,w*.48,h*.78,s*.85, (PLUME,MID,MID,PLUME)[k%4],LIGHT)
        # Add small groups to the feather fringe, not a single sawtooth line.
        for x,y,s in ([(-43,23,-5),(-27,28,-5),(-9,32,-3),(10,30,-2),(29,25,-2),(45,18,-1)]
                      if view=='side' else [(-30,22,-3),(-15,29,-2),(0,31,0),(15,29,1),(30,22,2)]):
            feather(c,x,y,6.5,16,s,MID,LIGHT)


def bone_angle(a,b):
    dx,dy=sub(b,a)
    return math.degrees(math.atan2(-dx,dy))


def neck_segment(c, name, a, b, r0, r1, length, parent, view):
    # The local neck points up. Its ends overlap the adjacent neck parts.
    dx,dy=sub(b,a)
    angle=math.degrees(math.atan2(dx,-dy))
    scale=math.hypot(dx,dy)/length
    with c.part(name,at=a,degrees=angle,scale_y=scale,parent=parent,
                key=('neck',name,view)):
        l=length
        left=[(-r0*.84,6),(-r0,1),(-r0*.90,-l*.30),(-r1*1.14,-l*.68),(-r1*.92,-l-6)]
        right=[(r0*.84,6),(r0,1),(r0*.90,-l*.30),(r1*1.14,-l*.68),(r1*.92,-l-6)]
        lpts=catmull_rom_path(left,closed=False,steps=6)
        rpts=catmull_rom_path(right,closed=False,steps=6)
        # A feather tuft at the upper end hides the next part's seam.
        tips=[(-r1*.62,-l-6),(-r1*.24,-l-3),(0,-l-7),(r1*.35,-l-4),(r1*.68,-l-6)]
        c.poly(lpts+tips+rpts[::-1],PLUME,None)
        shade_inner=catmull_rom_path([(r0*.47,6),(r0*.42,0),(r0*.41,-l*.32),
                                      (r1*.45,-l*.72),(r1*.43,-l-6)],closed=False,steps=6)
        c.poly(rpts+shade_inner[::-1],SHADE,None)
        c.line(lpts[2:-4],INK,1.55)
        c.line(rpts[2:-4],INK,1.55)
        for k in range(3):
            y=-l+3+k*(l-8)/3
            w=(r1+(r0-r1)*k/3)*.5
            feather(c,-w*.77,y,w,min(13,l*.58),-1.0,MID,LIGHT)
            feather(c,w*.16,y+2,w*.8,min(11,l*.52),.4,MID,None)


def head(c, at, pitch, view, eyes, opening, parent):
    with c.part('head',at=at,degrees=pitch,parent=parent,key=('head',view)):
        if view=='side':
            outline=[(-15,-2),(-14,-9),(-6,-14),(5,-15),(14,-10),(16,-4),
                     (12,6),(3,11),(-7,11),(-14,6)]
            cheek=[(-9,-2),(-3,-6),(8,-5),(12,1),(8,7),(-1,9),(-8,5)]
            eye_points=[(5,-5)]
        elif view=='quarter':
            outline=[(-16,-2),(-14,-10),(-6,-15),(6,-15),(17,-10),(20,-2),
                     (15,8),(3,12),(-8,10),(-15,5)]
            cheek=[(-9,-2),(-3,-7),(11,-6),(16,1),(11,8),(0,10),(-8,5)]
            eye_points=[(-2,-5),(13,-8)]
        else:
            outline=[(-15,0),(-13,-10),(-6,-15),(0,-16),(6,-15),(13,-10),
                     (15,0),(10,9),(0,12),(-10,9)]
            cheek=[(-11,-1),(-6,-6),(0,-4),(6,-6),(11,-1),(8,7),(0,10),(-8,7)]
            eye_points=[(-9,-5),(9,-5)]
        shape(c,outline,PLUME,INK,1.85)
        shape(c,cheek,MID)
        if view!='front':
            line(c,[(-11,-8),(-5,-11),(3,-12),(9,-10)],LIGHT,1.4)
            for x,y in [(-11,0),(-7,-3),(-5,3)]:
                line(c,[(x,y),(x-1.5,y+4)],SHADE,.9)
        else:
            line(c,[(-8,-10),(0,-12),(8,-10)],LIGHT,1.4)
    # Both mandibles attach to the skull, not to a global position.
    hinge=(12,3) if view=='side' else (12,4) if view=='quarter' else (0,5)
    jaw_at=add(at,rotate_point(hinge,pitch))
    jaw_rot=pitch+(18*opening if view!='front' else 0)
    with c.part('jaw',at=jaw_at,degrees=jaw_rot,parent='head',key=('jaw',view)):
        if view=='side':
            shape(c,[(-3,-1),(7,-1),(13,0),(11,3),(4,4),(-3,3)],BEAK_DARK,INK,1.4)
        elif view=='quarter':
            shape(c,[(-6,-1),(7,-1),(13,3),(6,6),(-3,5),(-6,2)],BEAK_DARK,INK,1.4)
        else:
            shape(c,[(-8,-1),(8,-1),(6,4),(0,6),(-6,4)],BEAK_DARK,INK,1.4)
    with c.part('beak',at=at,degrees=pitch,parent='head',key=('beak',view)):
        if view=='side':
            shape(c,[(12,-7),(19,-6),(25,-3),(28,0),(27,3),(21,2),(12,3),(10,-1)],BEAK,INK,1.65)
            shape(c,[(13,-5),(19,-4.8),(24,-1),(21,-1),(15,-2)],'#e0cba7')
            c.oval((19,-3.1),2.0,.85,BEAK_DARK,None,angle=12)
        elif view=='quarter':
            shape(c,[(10,-6),(18,-6),(25,-1),(27,4),(22,6),(11,5),(8,0)],BEAK,INK,1.65)
            line(c,[(13,-4),(18,-4),(23,-1)],'#e0cba7',1.3)
            c.oval((17,-2.5),1.5,.85,BEAK_DARK,None)
        else:
            shape(c,[(-9,-3),(-4,-6),(4,-6),(9,-3),(8,3),(0,8),(-8,3)],BEAK,INK,1.65)
            c.oval((-4,-1),1.1,.75,BEAK_DARK,None)
            c.oval((4,-1),1.1,.75,BEAK_DARK,None)
    with c.part('eyes',at=at,degrees=pitch,parent='head',key=('eyes',view,eyes)):
        for j,(x,y) in enumerate(eye_points):
            s=.67 if view=='quarter' and j==1 else 1.
            if eyes=='shut':
                line(c,[(x-3.3*s,y),(x,y+.8*s),(x+3.3*s,y)],INK,1.25)
            else:
                ry={'open':2.8,'wide':3.7,'narrow':1.8}[eyes]*s
                c.oval((x,y),3.4*s,ry,'#c48c4e',INK,1.1)
                c.oval((x+.65*s if view!='front' else x,y),1.65*s,ry*.85,'#30251e',None)
                c.disk((x+.35*s,y-.9*s),.65*s,'#f3e3c9',None)
                if eyes=='narrow':
                    line(c,[(x-4*s,y-2.8*s),(x+3*s,y-1.4*s)],INK,1.2)


def leg_segment(c,name,a,b,length,near,thigh,parent,view):
    angle=bone_angle(a,b)
    actual=math.dist(a,b)
    with c.part(name,at=a,degrees=angle,scale_y=actual/length,parent=parent,
                key=('leg',thigh,near,view)):
        L=length
        if thigh:
            col=PLUME if near else SHADE
            sh=SHADE if near else DEEP
            li=LIGHT if near else MID
            shape(c,[(-18,-5),(-19,9),(-15,L*.51),(-10,L-1),(-7,L+4),
                     (0,L+1),(6,L+3),(10,L-7),(13,L*.43),(17,7),(15,-5)],col,INK,1.8)
            shape(c,[(2,0),(14,4),(10,L*.55),(6,L-7),(-1,L-1),(-4,L*.35)],sh)
            for i,x in enumerate((-12,-4,5)):
                feather(c,x,7+i*3,8,27-i*2,-1,li,None)
        else:
            col=LEG if near else LEG_DARK
            sh=LEG_DARK if near else '#514c40'
            li=LEG_LIGHT if near else LEG
            shape(c,[(-8,-6),(-10,2),(-8,11),(-5.7,L*.50),(-5.7,L-5),
                     (-8,L+3),(7,L+4),(8,L-3),(5.4,L*.46),(8,10),(9,-1),(6,-6)],col,INK,1.65)
            shape(c,[(1,-2),(6,0),(5,12),(3,L*.55),(5,L+1),(0,L+1),(-1,L*.5)],sh)
            line(c,[(-5,2),(-5,13),(-3.4,L*.5),(-3.8,L-4)],li,1.2)
            for y in range(12,int(L)-3,6):
                line(c,[(-5.5,y),(-1,y+1.4),(4.7,y)],sh,.9)


def foot(c,name,at,pitch,near,view,parent):
    col=LEG if near else LEG_DARK
    li=LEG_LIGHT if near else LEG
    sh=LEG_DARK if near else '#514c40'
    with c.part(name,at=at,degrees=pitch,parent=parent,key=('foot',near,view)):
        if view=='side':
            # Toe tips separate in silhouette, with broad pads and claws.
            toes=[((1,2),(21,0),(27,3)),((2,4),(24,6),(29,8)),
                  ((-1,5),(15,9),(20,11))]
            shape(c,[(-7,-4),(0,-6),(7,-2),(7,5),(2,9),(-7,7),(-9,2)],col,INK,1.5)
            shape(c,[(-5,2),(-11,5),(-14,7),(-9,8),(-1,6)],sh,INK,1.3)
        elif view=='quarter':
            toes=[((3,0),(23,-2),(28,1)),((3,4),(21,8),(26,10)),
                  ((0,5),(10,11),(13,13))]
            shape(c,[(-7,-4),(1,-6),(8,-1),(7,6),(1,9),(-7,7),(-8,2)],col,INK,1.5)
        else:
            toes=[((-4,2),(-14,7),(-18,9)),((0,4),(0,10),(0,13)),
                  ((4,2),(14,7),(18,9))]
            shape(c,[(-8,-3),(0,-6),(8,-3),(8,5),(0,9),(-8,5)],col,INK,1.5)
        for i,(a,b,tip) in enumerate(toes):
            d=sub(b,a); mag=math.hypot(*d) or 1
            nx,ny=-d[1]/mag,d[0]/mag
            q=lambda p,w:(p[0]+nx*w,p[1]+ny*w)
            shape(c,[q(a,-3),q(b,-3),q(b,2.5),q(a,3)],col if i else sh,INK,1.1)
            line(c,[q(a,-1.4),q(b,-1.4)],li,1.)
            shape(c,[q(b,-2.5),tip,q(b,2.3)],CLAW,INK,.95)
            for u in (.45,.7):
                p=(a[0]+d[0]*u,a[1]+d[1]*u)
                c.line([q(p,-2.2),q(p,2.1)],sh,.7)


@dataclass
class Pose:
    root: tuple[float,float]
    pitch: float
    neck_angles: tuple[float,float,float]
    head_pitch: float
    eyes: str='open'
    opening: float=0.
    walk: float|None=None
    kick: float=0.
    kick_lift: float=0.
    chamber: float=0.
    sink: float=0.
    opacity: float=1.
    alarm: bool=False


def pose(anim,i,n):
    t=frame_phase(i,n,anim in K.LOOPS)
    a=math.tau*t
    p=Pose((142.,195.),0.,(33.,4.,29.),5.)
    if anim=='idle':
        p.neck_angles=(33+5*math.sin(a),4+7*math.sin(a+.4),29+7*math.sin(a+.8))
        p.head_pitch=5+5*math.sin(a+.8)
        p.root=(142,195+1.1*math.sin(2*a))
        p.opening=.3*max(0.,math.sin(2*a))
        p.eyes='shut' if i==4 else 'open'
    elif anim=='walk':
        p.walk=t
        p.root=(142,195-2.2*abs(math.sin(a)))
        p.pitch=3
        p.neck_angles=(37+4*math.sin(2*a),8+4*math.sin(2*a+.6),31+3*math.sin(2*a+1.2))
    elif anim=='notice':
        k=math.sin(math.pi*min(1.,t*1.3))
        p.root=(142,195-3*k)
        p.neck_angles=(33-25*k,4-15*k,29-19*k)
        p.head_pitch=5-10*k
        p.eyes='wide';p.opening=.5*k;p.alarm=True
    elif anim=='attack_side':
        p.chamber=smooth_track(i,[(0,0),(5,1),(7,1),(9,0),(12,.36),(16,0)])
        p.kick=smooth_track(i,[(7,0),(9,1),(10,.92),(13,0)])
        p.kick_lift=smooth_track(i,[(7,38),(9,38),(10,23),(12,12)])
        p.root=(142+8*p.kick,195-3*p.kick)
        p.pitch=2-11*p.kick
        lean=smooth_track(i,[(0,0),(6,1),(10,1),(17,0)])
        p.neck_angles=(33+29*lean-6*p.kick,4+72*lean-6*p.kick,29+54*lean-7*p.kick)
        p.head_pitch=5+3*lean-5*p.kick;p.eyes='narrow';p.opening=.4*p.kick
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        p.root=(142-7*k,195)
        p.pitch=-5*k
        p.neck_angles=(33-27*k,4-17*k,29-23*k)
        p.head_pitch=-14*k;p.eyes='shut';p.opening=.6*k
    elif anim=='death':
        p.sink=min(1.,t/.8)
        k=p.sink
        p.root=(142,195+53*k)
        p.neck_angles=(33+62*k,4+122*k,29+109*k)
        p.pitch=4*k;p.head_pitch=28*k;p.eyes='shut'
        p.opacity=max(0.,1-max(0.,t-.75)/.25)
    return p


def leg_geometry(p,near,view):
    if view=='side':
        hip_offset=(1 if near else -7,20)
        foot_x=PIVOT_X+(13 if near else -21)
    elif view=='quarter':
        hip_offset=(-8 if near else 24,22 if near else 16)
        foot_x=p.root[0]+(-14 if near else 24)
    else:
        hip_offset=(-21 if near else 21,20)
        foot_x=p.root[0]+(-23 if near else 23)
    hip=add(p.root,rotate_point(hip_offset,p.pitch))
    ankle_y=GROUND-(12 if view=='side' else 14)- (3 if view!='front' and not near else 0)
    pitch=0.
    if p.walk is not None:
        dx,lift=WALK.foot_offset(p.walk,0 if near else .5)
        foot_x+=dx;ankle_y-=lift
        pitch=16*lift/WALK.lift
    if near and (p.chamber or p.kick):
        # The standing leg stays on the floor while the other leg kicks.
        foot_x+=p.chamber*19+p.kick*62
        ankle_y-=p.chamber*43+p.kick*p.kick_lift
        pitch=-15*p.kick-17*p.chamber
    if p.sink:
        foot_x+=p.sink*(13 if near else -4)
    goal=(foot_x,ankle_y)
    if view=='front':
        pole=(-1 if near else 1,0)
    else:
        pole=(-1.,0.)
    hock,ankle=two_bone_ik_points(hip,goal,44.,59.,pole=pole)
    if view=='front':
        # The backwards hock bend is in depth in this projection.
        hock=(hip[0]+(.22 if near else -.22)*(ankle[0]-hip[0]),hip[1]+38.)
    elif view=='quarter':
        # The side-plane bend is foreshortened in this view.
        mid_x=(hip[0]+ankle[0])/2
        hock=(mid_x+.58*(hock[0]-mid_x),hock[1])
    return hip,hock,ankle,pitch


def kick_hitbox():
    toe_pad=[(-7,-5),(7,-5),(25,-3),(30,4),(29,10),(8,11),(-6,7)]
    frames=[{'poly':[]} for _ in range(KICK_FRAMES)]
    for i in KICK_CONTACT:
        p=pose('attack_side',i,KICK_FRAMES)
        _,_,ankle,pitch=leg_geometry(p,True,'side')
        frames[i]['poly']=[add(ankle,rotate_point(point,pitch)) for point in toe_pad]
    xs,ys=zip(*(point for frame in frames for point in frame['poly']))
    return {'frames':frames,'poly':[(min(xs),min(ys)),(max(xs),min(ys)),
                                   (max(xs),max(ys)),(min(xs),max(ys))]}


def draw_leg(c,p,near,view):
    side='near' if near else 'far'
    hip,hock,ankle,pitch=leg_geometry(p,near,view)
    lit=near or view=='front'
    thigh=f'{side}_thigh';shank=f'{side}_shank'
    leg_segment(c,thigh,hip,hock,44.,lit,True,'torso',view)
    leg_segment(c,shank,hock,ankle,59.,lit,False,thigh,view)
    foot(c,f'{side}_foot',ankle,pitch,lit,view,shank)


def neck_geometry(p,view):
    if view=='side':
        offset=(34,-23);angles=p.neck_angles
    elif view=='quarter':
        offset=(17,-28);angles=(19,-1,14)
    else:
        offset=(0,-29);angles=(0,0,0)
    base=add(p.root,rotate_point(offset,p.pitch))
    points=[base]
    lengths=(28.,30.,28.,23.)
    a,b,d=angles
    angles=(a,(a+b)*.5,b,d)
    for length,angle in zip(lengths,angles):
        points.append(add(points[-1],rotate_point((0,-length),angle+p.pitch*.4)))
    return points,lengths


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':
        p.root=(turn_center(),195.)
        p.pitch=0;p.head_pitch=0
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.contour=CARTOON
    draw_leg(c,p,False,view)
    draw_leg(c,p,True,view)
    points,lengths=neck_geometry(p,view)
    radii=(18.,14.,11.,9.,8.)
    parents=('torso','neck_base','neck_lower','neck_middle')
    names=('neck_base','neck_lower','neck_middle','neck_top')
    for j in reversed(range(len(names))):
        neck_segment(c,names[j],points[j],points[j+1],radii[j],radii[j+1],lengths[j],parents[j],view)
    torso(c,p.root,p.pitch,view)
    head(c,points[-1],p.head_pitch,view,p.eyes,p.opening,'neck_top')
    if p.alarm:
        # Keep the original notice cue, clear of the head and frame edge.
        x,y=points[-1];mark=(x+27,max(18.,y-23))
        with c.part('notice_mark',at=mark,key='notice'):
            shape(c,[(-3,-10),(3,-10),(2,2),(-2,2)],'#c94735',INK,1.2)
            c.disk((0,7),2.7,'#c94735',INK,1.)
    t=frame_phase(i,n,anim in K.LOOPS)
    if anim=='attack_side' and i in KICK_CONTACT:
        _,_,at,pitch=leg_geometry(p,True,view)
        with c.part('kick_sweep',at=at,degrees=pitch,parent='near_foot',key='sweep'):
            for y in (-7,12):
                line(c,[(7,y),(19,y-1),(27,y-3)],(249,236,203,168),1.8)
    if anim=='hit':
        # Feather tracks move away from the torso when it is hit.
        for j,(x,y,dx,dy) in enumerate([(-44,-27,-15,-19),(-18,-38,-7,-23),
                                         (12,-36,6,-19),(-50,3,-18,-9)]):
            at=add(p.root,(x+t*dx,y+t*dy))
            with c.part(f'loose_feather_{j}',at=at,degrees=25+j*32+t*55,
                        key=('loose_feather',j%2)):
                feather(c,0,-5,4.5,12,-1,LIGHT if j%2 else MID,TIP)
    if anim=='death' and .3<t<1.:
        # The dust is independent of the neck and leg joints.
        u=min(1.,(t-.3)/.5)
        for j,(x,y) in enumerate([(-37,-3),(-18,-10),(2,-5),(24,-11),(39,-2)]):
            at=(p.root[0]+x*(.65+.35*u),GROUND-9+y*u)
            with c.part(f'dust_{j}',at=at,key=('dust',j%2)):
                c.oval((0,0),6+j%2*3,3.2,(165,133,94,108),None)
    return c,p


@cache
def turn_center():
    # Use the same foot column that the sheet measures for the idle frame.
    scene,_=draw_scene('idle',0,6)
    return scene.visible_center_x()


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c,_=draw_scene('idle',0,6,view)
        im=c.finish()
        if i<2:
            # Reflect about the foot anchor, not the center of the cell.
            from PIL import Image
            out=Image.new('RGBA',FRAME_SIZE)
            rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),
                                    (int(2*turn_center()-FRAME_SIZE[0]),0))
            return out
        else:
            return im
    else:
        c,p=draw_scene(anim,i,n)
        im=c.finish()
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im


# Keep the direct-frame entry point for existing preview tools.
_render_frame=render_frame


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    animation_key_map={name:name for name,_,_ in ROWS},
                    attack_hitboxes={'attack_side':kick_hitbox()},
                    parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
