"""Shared heavy quadruped contacts, projection and part publication.

Species own the body contour, head, feet, proportions and action poses.
The gait moves contacts, not the entire character through the world.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene, reflect
from ...authoring.rig import add, rotate_point, lerp_point
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import bezier
from PIL import ImageColor
from ...core.measure import body_metrics_for_box
from ._quadruped_contours import articulated
from ._rat_parts import limb_segment
from . import _art_cast_kit as K

FRAME_SIZE = (256, 192)
GROUND = 176.
CENTER = 128.
SIDE_YAW = 12.
TURN_YAWS = tuple(168.-19.5*i for i in range(9))
BASE_ROWS = K.ENEMY_ROWS + [('turnaround', len(TURN_YAWS), 65)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
TWEENS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) != 'turnaround']
PHASES = {('hind',-1):.5, ('fore',-1):.25, ('hind',1):0., ('fore',1):.75}


def shape(c, points, color, edge=None, width=1.5):
    c.spline_polygon(points,color,edge,width,steps=9)


def line(c, points, color, width=1.1):
    c.spline_line(points,color,width,steps=7)


def blend(side, front, yaw):
    """Blend authored side/front contour landmarks for a turn."""
    if len(side) != len(front):
        raise ValueError('Contour landmarks must correspond')
    t = math.sin(math.radians(yaw))**1.45
    return [lerp_point(a,b,t) for a,b in zip(side,front)]


def tint(base, light, amount):
    return tuple(round(a+(b-a)*amount) for a,b in zip(ImageColor.getrgb(base),ImageColor.getrgb(light)))+(255,)


def projection(yaw):
    a=math.radians(yaw)
    co,si=math.cos(a),math.sin(a)
    return lambda x,z,y:(x*co-z*si, y+.19*(x*si+z*co))


@dataclass(frozen=True)
class Coat:
    base: str
    light: str
    shade: str
    far: str
    far_light: str
    ink: str


@dataclass(frozen=True)
class Anatomy:
    height: float
    hind: float
    fore: float
    half_width: float
    hind_lengths: tuple[float,float]
    fore_lengths: tuple[float,float]
    hind_radii: tuple[float,float,float]
    fore_radii: tuple[float,float,float]
    foot_width: float
    gait: Gait
    charge_gait: Gait
    coat: Coat
    body_box: tuple[int,int,int,int]


@dataclass(frozen=True)
class Pose:
    dx: float=0.
    bob: float=0.
    tilt: float=0.
    nod: float=0.
    gape: float=0.
    phase: float|None=None
    charge: bool=False
    paw: float=0.
    ear: float=0.
    tail: float=0.
    eye: str='open'
    snort: float=0.
    fold: float=0.
    fade: float=1.
    alarm: bool=False
    impact: bool=False


@dataclass(frozen=True)
class Leg:
    kind: str
    side: int
    x: float
    z: float
    lengths: tuple[float,float]
    radii: tuple[float,float,float]

    @property
    def name(self):
        return f'{self.kind}_{self.side:+d}'


@dataclass(frozen=True)
class LegPose:
    root: tuple[float,float]
    knee: tuple[float,float]
    ankle: tuple[float,float]
    foot: tuple[float,float]
    target: tuple[float,float]
    angle: float


class HeavyArt:
    FRAME_SIZE=FRAME_SIZE
    GROUND=GROUND
    ROWS=ROWS
    BASE_ROWS=BASE_ROWS
    MIRROR_OF=MIRROR_OF
    TWEENS=TWEENS
    TURN_YAWS=TURN_YAWS
    CENTER=CENTER
    # New anatomically authored animals can solve in the sagittal plane
    # before projection, avoiding sideways knee bends in a frontal pose.
    SAGITTAL_LEGS=False

    def __init__(self, name, anatomy, metadata):
        self.TARGET_NAME=name
        self.a=anatomy
        self.BODY_BOX=anatomy.body_box
        self.ACTOR_METADATA={**metadata,'animation_bindings':{
            **metadata['animation_bindings'],
            'locomotion.turnaround':{'animation':'turnaround','events':[]}}}
        self.TRACK_PARENTS={'head':'torso','jaw':'head','tail':'torso'}
        for leg in self.legs():
            name=leg.name
            self.TRACK_PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',
                                       name+'_foot':name+'_lower'})

    def legs(self):
        a=self.a
        for side in (-1,1):
            yield Leg('hind',side,a.hind,side*a.half_width,a.hind_lengths,a.hind_radii)
            yield Leg('fore',side,a.fore,side*a.half_width,a.fore_lengths,a.fore_radii)

    def rest_origin(self,yaw):
        P=projection(yaw)
        depth=max(P(l.x,l.z,0)[1] for l in self.legs())
        return (self.CENTER, self.GROUND-self.a.height-depth)

    def origin(self,p,yaw):
        return add(self.rest_origin(yaw),(p.dx,p.bob))

    def body_point(self,p,yaw,local):
        return add(self.origin(p,yaw),rotate_point(projection(yaw)(*local),p.tilt))

    def leg_lengths(self,leg,yaw):
        # The limb bends in the animal's sagittal plane. At the front,
        # its projected links lose the longitudinal component of that bend.
        # Keep a small projected bend instead of showing a sideways knee.
        weight=max(0.,(math.sin(math.radians(yaw))-math.sin(math.radians(SIDE_YAW)))/
                   (1-math.sin(math.radians(SIDE_YAW))))
        total=sum(leg.lengths)
        projected=self.a.height-12-self.leg_root_height(leg)+1.6
        factor=1-weight*weight*(1-projected/total)
        return tuple(length*factor for length in leg.lengths)

    def leg_root_height(self,leg):
        return 5.

    def gait_phase(self,p,leg):
        return PHASES[leg.kind,leg.side]

    def paw_offset(self,p,leg):
        return 9*p.paw,11*abs(p.paw)

    def leg_pose(self,p,leg,yaw):
        a=self.a; P=projection(yaw)
        co=math.cos(math.radians(yaw))
        # Place the root slightly inside the shoulder or haunch. The foot
        # is evaluated in the ground frame, not in the bobbing torso frame.
        root=self.body_point(p,yaw,(leg.x,leg.z,self.leg_root_height(leg)))
        offset=3. if leg.kind=='fore' else -2.
        dx=lift=0.
        if p.phase is not None:
            gait=a.charge_gait if p.charge else a.gait
            dx,lift=gait.foot_offset(p.phase,self.gait_phase(p,leg))
        if p.paw and leg.kind=='fore' and leg.side==1:
            paw_dx,paw_lift=self.paw_offset(p,leg)
            dx+=paw_dx
            lift+=paw_lift
        if p.fold:
            offset+=p.fold*(-15. if leg.kind=='fore' else 19.)
        x,_=P(leg.x+offset+dx,leg.z,0)
        _,y=P(leg.x,leg.z,0)
        # Keep depth rows separate. Turnaround does not change body scale.
        depth=max(P(l.x,l.z,0)[1] for l in self.legs())
        target=(self.CENTER+x,self.GROUND-6+y-depth-lift)
        angle=-lift*.8*co + p.fold*(18 if leg.kind=='hind' else -20)*co
        if self.SAGITTAL_LEGS:
            # Solve in anatomical coordinates, then project the entire chain.
            # The foot stays in the rest ground plane, independent of bob.
            r=add((p.dx,p.bob),rotate_point((leg.x,self.leg_root_height(leg)),p.tilt))
            goal=(leg.x+offset+dx,self.a.height-6-lift)
            pitch=-lift*.8 + p.fold*(18 if leg.kind=='hind' else -20)
            knee,ankle,foot=articulated(r,goal,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
            Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
            return LegPose(Q(r),Q(knee),Q(ankle),Q(foot),Q(goal),pitch*co)
        # The joint bend is fixed in the animal frame. In the front view
        # the bend lies mostly along the viewing axis.
        distal=(2.8*co,7.)
        bend=1 if leg.kind=='hind' else -1
        if yaw>=80:
            bend=-leg.side
        knee,ankle,foot=articulated(root,target,self.leg_lengths(leg,yaw),distal,bend,angle)
        return LegPose(root,knee,ankle,foot,target,angle)

    def draw_leg(self,c,p,leg,yaw):
        g=self.leg_pose(p,leg,yaw); a=self.a; co=a.coat
        near=leg.side==1 or yaw>72
        color,light=(co.base,co.light) if near else (co.far,co.far_light)
        name=leg.name
        ra,rb,rc=(r*(1. if near else .88) for r in leg.radii)
        self.draw_foot(c,name,g.foot,g.angle,yaw,leg,near)
        limb_segment(c,name+'_lower',g.knee,g.ankle,rb,rc,color,tint(color,light,.34),co.shade,parent=name+'_upper')
        # The proximal mass has no outline across its root or distal join.
        # It overlaps the torso and the shin with the same material.
        dx=g.knee[0]-g.root[0];dy=g.knee[1]-g.root[1]
        length=math.hypot(dx,dy); L=max(4,4*round(length/4))
        angle=math.degrees(math.atan2(-dx,dy))
        with c.part(name+'_upper',at=g.root,degrees=angle,scale_y=length/L,
                    parent='torso',key=('upper',leg.kind,near,ra,rb,L)):
            if not c.cached:
                top=-ra*.72
                left=bezier((0,top),(-ra*1.32,top),(-ra*1.08,L*.37),(-rb*.82,L+rb*.22),n=16)
                right=bezier((rb*.82,L+rb*.22),(ra*.9,L*.55),(ra*1.27,top),(0,top),n=16)
                c.poly(left+right,color,None)
                c.line(left[8:-3],co.shade,1.05)
                c.line(right[3:-8],co.shade,1.05)
                if near:
                    shape(c,[(-ra*.68,-ra*.15),(-ra*.40,-ra*.46),(-ra*.06,-ra*.44),
                             (ra*.08,-ra*.18),(-ra*.25,L*.38),(-ra*.50,L*.66),
                             (-ra*.57,L*.31)],tint(color,light,.42))

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        raise NotImplementedError

    def draw_torso(self,c,p,yaw):
        raise NotImplementedError

    def draw_head(self,c,p,yaw):
        raise NotImplementedError

    def draw_tail(self,c,p,yaw):
        raise NotImplementedError

    def pose(self,row,i,n):
        raise NotImplementedError

    def scene(self,p,yaw):
        c=PartScene(self,subpixel=True)
        c.contour=CARTOON
        a=math.radians(yaw)
        legs=sorted(self.legs(),key=lambda l:l.x*math.sin(a)+l.z*math.cos(a))
        self.draw_tail(c,p,yaw)
        for leg in legs[:2]:self.draw_leg(c,p,leg,yaw)
        self.draw_torso(c,p,yaw)
        for leg in legs[2:]:self.draw_leg(c,p,leg,yaw)
        self.draw_head(c,p,yaw)
        if p.alarm:
            with c.part('alarm',at=(self.CENTER+53,24),key='alarm'):
                c.poly([(-2.6,-8),(2.6,-8),(1.5,2),(-1.5,2)],'#b85138',self.a.coat.ink,.8)
                c.disk((0,6),1.9,'#b85138',self.a.coat.ink,.65)
        return c

    def render_frame(self,row,i,n):
        left=row in self.MIRROR_OF
        row=self.MIRROR_OF.get(row,row)
        yaw=self.TURN_YAWS[i] if row=='turnaround' else SIDE_YAW
        if left:yaw=180-yaw
        flip=yaw>90.
        c=self.scene(self.pose(row,i,n),180-yaw if flip else yaw)
        im=c.finish()
        if flip:im=reflect(self,im)
        p=self.pose(row,i,n)
        return rigdoc.faded_canvas(im,p.fade) if p.fade<1 else im

    def render(self,out_dir,*,attack_hitboxes=None,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transforms={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),pose_bodies='authored',
            animation_key_map={r:r for r,_,_ in self.BASE_ROWS},mirror_of=self.MIRROR_OF,parts=True,
            frame_transform_out=transforms,track_parents=self.TRACK_PARENTS,tween_rows=self.TWEENS,
            attack_hitboxes=attack_hitboxes)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transforms,out_dir,
            tween_rows=self.TWEENS,track_parents=self.TRACK_PARENTS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                'canonical_transparent') if out.get(k)]+list(parts.values())
