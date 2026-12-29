"""Articulated monkeys with the Japanese macaque's painted anatomy.

The macaque and howler share hands, feet, articulated limbs, contact
planning and publication. The howler has a separate skull, mantle and
prehensile tail. Profiles select proportions and motion independently.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from PIL import ImageColor

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene, reflect
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path, bezier
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from . import _primate_anatomy as A

FRAME_SIZE = (336, 240)
GROUND = 216.
CENTER = (FRAME_SIZE[0]-1)/2
ROWS = K.ENEMY_ROWS + [('turnaround', 5, 90)]
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
LEAP_CONTACT = (2, 3)
INK = '#40342d'

@dataclass(frozen=True)
class Profile:
    back: float
    arm: tuple[float, float]
    leg: tuple[float, float]
    trunk_depth: float
    tail_length: float
    head_scale: tuple[float, float]
    digits: float
    gait_fore: Gait
    gait_hind: Gait
    fur: str | tuple[int, int, int, int]
    dark: str | tuple[int, int, int, int]
    light: str | tuple[int, int, int, int]
    flank: str | tuple[int, int, int, int]
    flank_light: str | tuple[int, int, int, int]
    face: str | tuple[int, int, int, int]
    face_dark: str | tuple[int, int, int, int]
    face_light: str | tuple[int, int, int, int]
    palm: str | tuple[int, int, int, int]
    coat_depth: float
    winter_ruff: bool = False
    prehensile: bool = False
    skull: str = 'macaque'
    mantle: bool = False
    attack: str = 'leap'
    rest_sit: float = .83
    hip_height: float = 49.
    hip_x: float = 128.
    walk_raise: float = 0.
    rest_raise: float = 0.
    arm_radii: tuple[float,float,float] = (10.2,6.7,3.9)
    leg_radii: tuple[float,float,float] = (13.,8.5,4.3)

RHESUS = Profile(
    48., (28., 29.), (27., 28.), 1.60, 54., (1.82, 1.70), 1.85,
    Gait(28., .66, 9., swing='cosine'), Gait(25., .68, 8., swing='cosine'),
    '#a0927e', '#706052', '#c2b29a', '#ad8665', '#c9a886',
    '#cd8e80', '#99564f', '#eab4a0', '#826056', .88,
    walk_raise=5., arm_radii=(10.5,7.1,4.3), leg_radii=(15.,9.,4.7))
HOWLER = Profile(
    61., (36., 35.), (33., 31.), 1.50, 120., (1.88, 1.83), 2.02,
    Gait(27., .74, 8., swing='cosine'), Gait(25., .72, 7., swing='cosine'),
    '#4c3830', '#302724', '#705344', '#9d7044', '#c19665',
    '#50413b', '#302625', '#846f62', '#66514b', .9,
    prehensile=True, skull='howler', mantle=True, attack='throw',
    rest_sit=.06, hip_height=57., hip_x=123., walk_raise=8., rest_raise=7.,
    arm_radii=(10.6,7.3,4.6), leg_radii=(13.,8.3,4.6))

# The snow monkey uses the original coat and red face. This profile is
# only for the newly authored yaw views; its seven original clips are unchanged.
JAPANESE = Profile(
    48., (28., 29.), (27., 28.), 1.95, 10., (1.95, 1.85), 1.85,
    Gait(28., .66, 9., swing="cosine"), Gait(25., .68, 8., swing="cosine"),
    A.FUR, A.FUR_SHADE, A.FUR_LIGHT, A.FUR, A.FUR_LIGHT,
    A.FACE, A.FACE_SHADE, A.FACE_LIGHT, A.PALM, 1.,
    winter_ruff=True, rest_sit=.79,
    arm_radii=(12.8,8.5,4.8), leg_radii=(17.,10.5,5.))


def curve(c, pts, col, edge=None, w=1.4):
    c.poly(catmull_rom_path(pts, steps=9), col, edge, w)


def line(c, pts, col, w=1.2):
    c.line(catmull_rom_path(pts, closed=False, steps=7), col, w)


class AnatomyBrush:
    """Paint the shared macaque artwork inside a part's local frame."""
    def __init__(self, c, p, scale=(1.,1.), *, far=False, hind=False):
        self.c, self.scale = c, scale
        self.palette = {
            A.FUR:p.flank if hind else p.fur,
            A.FUR_SHADE:p.dark,
            A.FUR_LIGHT:p.flank_light if hind else p.light,
            A.FACE:p.face, A.FACE_SHADE:p.face_dark,
            A.FACE_LIGHT:p.face_light, A.PALM:p.dark if far else p.palm,
            (178,165,145,255):p.fur, (174,158,139,255):p.light,
            (178,164,145,255):p.light,
        }
    def pt(self, pt):
        return (pt[0]*self.scale[0], pt[1]*self.scale[1])
    def color(self, fill):
        return self.palette.get(fill,fill)
    def poly(self, points, fill, body=True):
        self.c.poly([self.pt(pt) for pt in points], self.color(fill), INK if body else None, 1.25)
    def ellipse(self,x,y,rx,ry,fill,body=True):
        self.c.oval(self.pt((x,y)),rx*self.scale[0],ry*self.scale[1],self.color(fill),INK if body else None,1.1)
    def ink(self,pts,width,fill):
        self.c.line([self.pt(pt) for pt in pts],self.color(fill),width*min(self.scale))
    def dot(self,x,y,r,fill):
        self.ellipse(x,y,r,r,fill,False)
    def limb(self,pts,width,fill,body=True):
        pts=[self.pt(pt) for pt in pts]
        w=width*min(self.scale)
        if body:
            self.c.line(pts,INK,w+1.15)
        self.c.line(pts,self.color(fill),w)


def tint(a,b,t):
    aa=ImageColor.getcolor(a,'RGBA') if isinstance(a,str) else a
    bb=ImageColor.getcolor(b,'RGBA') if isinstance(b,str) else b
    return tuple(round(v*(1-t)+w*t) for v,w in zip(aa,bb))


def paint_primate_segment(c, name, a, b, ra, rb, col, light, shade, *, parent, upper, fore):
    """Paint a curved muscle mass with an open overlap at both joints.

    Longitudinal scaling keeps the raster on the solved bone. The lower
    limb covers the end of the upper limb; no ring is drawn at the elbow.
    """
    dx, dy = sub(b, a)
    length = math.hypot(dx, dy)
    L = max(4, 4*round(length/4))
    angle = math.degrees(math.atan2(-dx,dy))
    with c.part(name, at=a, degrees=angle, scale_y=length/L, parent=parent,
                key=('primate_segment', ra, rb, col, light, shade, L, upper, fore)):
        top = -min(ra*.62, L*.24)
        end = L+min(rb*.65,L*.20)
        # Proximal bulge describes the shoulder or haunch. The distal
        # contour is narrow, with the cap hidden by the adjacent bone.
        bulge = 1.12 if upper and not fore else 1.02
        left = bezier((-ra*.64,top),(-ra*bulge,L*.13),(-rb*1.05,L*.70),(-rb*.72,end),18)
        right = bezier((ra*.67,top),(ra*.93,L*.30),(rb*.90,L*.75),(rb*.74,end),18)
        c.poly(left+right[::-1],col,None)
        c.oval((0,0),ra*.76,ra*.65,col,None)
        c.oval((0,L),rb*.76,rb*.67,col,None)
        # Keep the line off the proximal and distal overlaps. Dark fur
        # accents and broad curved highlights replace straight bone stripes.
        c.line(left[3:16],INK,1.15)
        c.line(right[4:15],shade,1.0)
        highlight = bezier((-ra*.35,L*.03),(-ra*.79,L*.21),(-rb*.61,L*.56),(-rb*.35,L*.82),18)
        highlight += bezier((-rb*.35,L*.82),(-rb*.12,L*.60),(-ra*.14,L*.21),(-ra*.35,L*.03),18)[1:]
        c.poly(highlight,tint(col,light,.65),None)
        if upper:
            accent=bezier((ra*.52,L*.24),(ra*.72,L*.36),(rb*.75,L*.64),(rb*.54,L*.79),14)
            accent+=bezier((rb*.54,L*.79),(rb*.18,L*.64),(ra*.28,L*.42),(ra*.52,L*.24),14)[1:]
            c.poly(accent,tint(col,shade,.48),None)



@dataclass(frozen=True)
class Pose:
    hip: tuple[float,float]
    pitch: float = -6.
    head_pitch: float = 0.
    sit: float = 0.
    mouth: float = 0.
    brow: float = 0.
    eye: str = 'open'
    walk: float | None = None
    grab: float = 0.
    tail: float = 0.
    fold: float = 0.
    attack_frame: int | None = None
    throw_angle: float | None = None
    hold: bool = False
    alarm: bool = False
    opacity: float = 1.


class PrimateArt:
    def __init__(self, profile, module):
        self.p, self.module = profile,module
        self.GROUND = GROUND
        self.BODY_BOX = module.BODY_BOX

    def pose(self, row, i, n):
        p=self.p
        t=frame_phase(i,n,row in K.LOOPS)
        a=math.tau*t
        h=p.hip_height
        x=p.hip_x
        y=GROUND-h
        if row=='idle' or row=='turnaround':
            # Rhesus rests on folded haunches. The heavier howler stays
            # mostly quadrupedal, with its head above the shoulders.
            sit=p.rest_sit
            if row=='turnaround':
                a=0.
            return Pose((x+20*sit,y+25*sit-p.rest_raise+math.sin(a)), -6-69*sit,
                        head_pitch=3*math.sin(a),sit=sit,eye='shut' if row=='idle' and i==3 else 'open',tail=.15*math.sin(a))
        if row=='walk':
            return Pose((x,y-p.walk_raise-1.2*abs(math.sin(2*a))),pitch=-6+2.4*math.sin(2*a),
                        head_pitch=-2*math.sin(2*a),walk=t,tail=.25*math.sin(a))
        if row=='notice':
            k=math.sin(math.pi*min(1.,1.25*t))
            sit=p.rest_sit + (0.08 if p.skull=='macaque' else .46)*k
            return Pose((x+20*sit,y+25*sit),-6-69*sit,-(12 if p.skull=='macaque' else 28)*k,
                        sit=sit,mouth=.85*k,brow=k,eye='wide',alarm=i in (1,2),tail=.3*k)
        if row in ('windup','brain_windup'):
            if p.attack=='throw':
                return Pose((x+29,y+15),-76.,-4.,sit=1.,mouth=.35,eye='narrow',
                            tail=.12*math.sin(a),throw_angle=-136+5*math.sin(2*a),hold=True,grab=1.)
            return Pose((x-8,y+8+1.5*math.sin(a)),7.,-9.,mouth=.55,brow=.8,eye='narrow',grab=.2,tail=.6)
        if row=='shoot' and p.attack=='throw':
            release=3
            if i<release:
                return Pose((x+29+i,y+15),-76.,-4.,sit=1.,mouth=.35,eye='narrow',
                            tail=.15,throw_angle=(-136.,-108.,-44.)[i],hold=True,grab=1.)
            elapsed=(i-release)/max(1,n-release-1)
            follow=smooth_track(elapsed,[(0,0),(.4,1),(1,1)])
            sit=1.-smooth_track(elapsed,[(0,0),(.35,0),(1,1)])
            return Pose((x+(32+2*follow)*sit,y+15*sit-p.rest_raise*(1-sit)),
                        -6-70*sit,(-4-6*follow)*sit,
                        sit=sit,mouth=.55-.35*follow,grab=0.,tail=.15,
                        throw_angle=5.+30*follow)
        if row=='attack_side':
            dx,dy,pitch,nod,grab=[(-8,8,7,-9,0),(0,-5,-17,5,0),(8,-18,-9,0,.45),
                                  (14,-6,10,-10,.9),(15,6,8,-9,.7),(8,0,-4,0,.1)][i]
            return Pose((x+dx,y+dy),pitch,nod,mouth=[.55,.75,.75,.4,.2,.05][i],eye='narrow',
                        grab=grab,tail=.5,attack_frame=i)
        if row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return Pose((x-10*k,y+3*k),-6-10*k,-18*k,mouth=.35,eye='shut',tail=-.2*k)
        if row=='death':
            k=smooth_track(t,[(0,0),(.25,.28),(.7,1),(1,1)])
            return Pose((x-5*k,y+15*k),-6+3*k,9*k,eye='shut',fold=k,tail=-k,opacity=1-max(0.,t-.75)/.25)
        raise ValueError(row)

    def shoulder(self, pose):
        return add(pose.hip,rot((self.p.back,0.),pose.pitch))

    def head_position(self, pose):
        return add(self.shoulder(pose),(16-7*pose.sit,-14-4*pose.sit+8*pose.fold))

    def limb_geometry(self, pose, fore, near, view='side'):
        p=self.p
        length=p.arm if fore else p.leg
        sh=self.shoulder(pose)
        depth=0. if near else -7.
        root=add(sh if fore else pose.hip,((1 if near else -4),4+depth*.45))
        fx=(pose.hip[0]+p.back+9 if fore else pose.hip[0]-1)+(0 if near else -9)
        fy=GROUND-6+depth
        pitch=0.
        if pose.sit>.35:
            if fore:
                # The wrists rest on the knees, not on an unreachable floor.
                fx=pose.hip[0]+25+(0 if near else 8)
                fy=GROUND-15+(0 if near else -4)
            else:
                fx=pose.hip[0]+12+(0 if near else -10)
        if pose.walk is not None:
            ph=(.72 if fore else 0.)+(.5 if not near else 0.)
            gait=p.gait_fore if fore else p.gait_hind
            dx,lift=gait.foot_offset(pose.walk,ph)
            fx+=dx; fy-=lift
            pitch=18*lift/max(1.,gait.lift)
        if pose.attack_frame is not None:
            i=pose.attack_frame
            # Separate reach and push-off targets for all four limbs.
            if fore:
                dx,dy=[(18,47),(38,10),(50,17),(45,28),(25,43),(12,45)][i]
                if i in (1,2,3):
                    fx,fy=add(root,(dx-(0 if near else 8),dy+(0 if near else 8)))
                    pitch=-6 if i==2 else 22
                else:
                    fx,fy=pose.hip[0]+p.back+dx,GROUND-6+depth
            else:
                dx,dy=[(-7,44),(-33,38),(-39,29),(-7,28),(5,44),(4,44)][i]
                if i in (1,2,3):
                    fx,fy=add(root,(dx+(0 if near else 9),dy-(0 if near else 7)))
                    pitch=-20 if i==2 else 10
                else:
                    fx,fy=pose.hip[0]+dx,GROUND-6+depth
        if pose.throw_angle is not None and fore:
            weight=min(1.,pose.sit*1.7)
            if near:
                tx,ty=add(root,rot((sum(length)*.82,0),pose.throw_angle))
                pitch=(pose.throw_angle+20)*weight
            else:
                tx,ty=add(root,(26,36))
                pitch=18.*weight
            fx+=(tx-fx)*weight
            fy+=(ty-fy)*weight
        if pose.fold:
            fx+=18*pose.fold if fore else -9*pose.fold
            fy=GROUND-6+depth
        if view != 'side':
            # Independent frontal projections of a neutral pose. The far
            # side is shallower and sits on a distinct ground depth row.
            hip,shoulder = self.view_centers(view,pose)
            near_x=1. if near else -1.
            if view=='front':
                # The hind knees flank the chest when seated. The forearms
                # hang in front of the belly rather than bowing out sideways.
                root=add(shoulder if fore else hip,(near_x*(18 if fore else 23),4))
                if pose.sit>.35:
                    if fore:
                        fx=CENTER+near_x*22
                        fy=GROUND-15
                    else:
                        root=add(hip,(near_x*17,13))
                        fx=CENTER+near_x*34
                        fy=GROUND-9
                    # Foreshortening of the folded thigh and shin along
                    # the camera axis. These are projected lengths.
                    length=(p.arm[0]*.88,p.arm[1]*.88) if fore else (p.leg[0]*.81,p.leg[1]*.89)
                else:
                    fx=CENTER+near_x*(20 if fore else 32)
                    fy=GROUND-7 if fore else GROUND-18
                    length=p.arm if fore else (p.leg[0]*.74,p.leg[1]*.80)
            else:
                root=add(shoulder if fore else hip,((12 if near else -9),5))
                if pose.sit>.35:
                    if fore:
                        fx=CENTER+(25 if near else 1)
                        fy=GROUND-10 if near else GROUND-18
                    else:
                        root=add(hip,((12 if near else -9),12))
                        fx=CENTER+(9 if near else -25)
                        fy=GROUND-8 if near else GROUND-15
                    length=(p.arm[0]*.96,p.arm[1]*.98) if fore else (p.leg[0]*.75,p.leg[1]*.78)
                else:
                    fx=root[0]+(9 if fore else -5)+(5 if near else -4)
                    fy=GROUND-6 if near else GROUND-14
                    length=(p.arm[0]*.95,p.arm[1]*.98) if fore else (p.leg[0]*.88,p.leg[1]*.92)
        # Select fixed bend sides. In the front projection the knees and
        # elbows project outward, not through the torso.
        bend=(-1. if fore else 1.)
        if view=='quarter' and pose.sit>.35 and not fore and not near:
            bend=-1.
        if view=='front':
            bend=1. if near else -1.
        # Use fixed-length chains. Contact tests check that the pose and
        # the foot targets remain within reach.
        target=(fx,fy)
        joint,tip=two_bone_ik_points(root,target,*length,bend=bend,
                                      fold_margin=.3,extension_margin=.2)
        return root,joint,tip,pitch,length,target

    def view_centers(self,view,pose):
        if view=='side':
            return pose.hip,self.shoulder(pose)
        if view=='front':
            hip=(CENTER,pose.hip[1]-5)
            return hip,(CENTER,hip[1]-(30 if pose.sit>.35 else 9))
        hip=(CENTER-(11 if pose.sit>.35 else 23),pose.hip[1]-3)
        return hip,(CENTER+10,hip[1]-(32 if pose.sit>.35 else 9))

    def draw_limb(self,c,pose,fore,near,view):
        p=self.p
        name=('near' if near else 'far')+('_arm' if fore else '_leg')
        root,joint,tip,pitch,_,_=self.limb_geometry(pose,fore,near,view)
        visible=near or view=='front'
        color=(p.fur if fore or p.mantle or p.winter_ruff else p.flank) if visible else p.dark
        light=(p.light if fore or p.mantle or p.winter_ruff else p.flank_light) if visible else p.fur
        scale=1. if visible else .86
        radii=p.arm_radii if fore else p.leg_radii
        r0,r1,r2=(v*scale for v in radii)
        paint_primate_segment(c,name+'_upper',root,joint,r0,r1,color,light,p.dark,
                              parent='torso',upper=True,fore=fore)
        paint_primate_segment(c,name+'_lower',joint,tip,r1,r2,color,light,p.dark,
                              parent=name+'_upper',upper=False,fore=fore)
        with c.part(name+'_digits',at=tip,degrees=pitch,parent=name+'_lower',
                    key=('digits',fore,near,view,pose.grab)):
            if view=='front':
                # A weight-bearing palm or a longer plantigrade foot.
                sign=1 if near else -1
                skin=p.palm
                length=7.4 if fore else 10.0
                curve(c,[(-5,-2),(-6,1),(-5,5),(0,6),(5,5),(6,1),(4,-2)],skin,INK,1.)
                for j in range(4):
                    x=(j-1.5)*3.0
                    y=length-abs(j-1.5)*.8
                    c.line([(x*.78,2.5),(x,y-1),(x+sign*.4,y)],INK,3.5)
                    c.line([(x*.78,2.5),(x,y-1),(x+sign*.4,y)],skin,2.25)
                c.line([(sign*-3,0),(sign*-6,2.4),(sign*-7,5)],INK,3.7)
                c.line([(sign*-3,0),(sign*-6,2.4),(sign*-7,5)],skin,2.4)
            else:
                brush=AnatomyBrush(c,p,(p.digits*(.85 if view=='quarter' else 1),p.digits),far=not near)
                if fore:
                    A.paint_primate_hand(brush,(0.,0.),0.,pose.grab,near)
                else:
                    A.paint_primate_foot(brush,(0.,0.),0.,near)
        return tip

    def tail_geometry(self,pose,view):
        p=self.p
        hip,_=self.view_centers(view,pose)
        root=add(hip,rot((-5,-5),pose.pitch if view=='side' else -12))
        n=12 if p.prehensile else 2 if p.winter_ruff else 7
        length=p.tail_length/n
        points=[root]
        for j in range(n):
            u=j/(n-1)
            if p.prehensile:
                # A long, weight-bearing-looking tail with a curled tip.
                angle=178+192*u**1.45+pose.tail*19*u
                if view=='quarter': angle+=12
                if view=='front': angle=190+130*u
            else:
                angle=180+112*u+pose.sit*18+pose.tail*30*u
                if view=='quarter': angle+=22
                if view=='front': angle=205+130*u
            if p.winter_ruff:
                angle=175+15*u
            if pose.fold:
                angle=angle*(1-pose.fold)+(208+128*u)*pose.fold
            points.append(add(points[-1],rot((length,0),angle)))
        return points

    def draw_tail(self,c,pose,view):
        p=self.p; pts=self.tail_geometry(pose,view)
        if p.winter_ruff and view=='front':
            return
        root=pts[0]
        rel=[sub(v,root) for v in pts]
        if view=='front':
            # The tail runs back from the pelvis. Show its lateral sweep,
            # not its entire side-plane length in the front projection.
            rel=[(x*.53,y*.58) for x,y in rel]
        elif view=='quarter':
            rel=[(x*.84,y*.90) for x,y in rel]
        # Local raster for a continuous curved outline. The sampled shape
        # is an authored deformation, not a chain of disconnected discs.
        with c.part('tail',at=root,parent='torso',key=('tail',view,tuple((round(x,3),round(y,3)) for x,y in rel))):
            mid=catmull_rom_path(rel,closed=False,steps=6)
            left,right=[],[]
            for i,(x,y) in enumerate(mid):
                dx,dy=sub(mid[min(i+1,len(mid)-1)],mid[max(0,i-1)])
                ll=math.hypot(dx,dy) or 1.
                u=i/(len(mid)-1)
                radius=(6.3 if p.prehensile else 6.1 if p.winter_ruff else 4.6)*(1-(.24 if p.winter_ruff else .66)*u)
                left.append((x-dy/ll*radius,y+dx/ll*radius))
                right.append((x+dy/ll*radius,y-dx/ll*radius))
            c.poly(left+right[::-1],p.fur if not p.prehensile else p.dark,INK,1.25)
            c.line([(x*.7+xx*.3,y*.7+yy*.3) for (x,y),(xx,yy) in zip(right,left)][2:-2],p.light,1.2)
            if p.prehensile:
                # The grasping underside has a short bare contact surface.
                line(c,mid[-12:],p.palm,3.)

    def draw_torso(self,c,pose,view):
        p=self.p; hip,sh=self.view_centers(view,pose)
        center=((hip[0]+sh[0])/2,(hip[1]+sh[1])/2)
        angle=math.degrees(math.atan2(sh[1]-hip[1],sh[0]-hip[0]))
        with c.part('torso',at=center,degrees=angle,key=('torso',view)):
            if view=='side' and not p.mantle:
                # Inherit the snow monkey's original curved anatomical
                # contour; reduce winter coat depth and warm the hips.
                brush=AnatomyBrush(c,p,(p.back/24,p.trunk_depth))
                A.paint_macaque_body(brush,(-12.,0.),(12.,0.),0.)
                curve(c,[(-p.back*.62,-5),(-p.back*.47,-14),(-p.back*.28,-10),(-p.back*.13,0),
                         (-p.back*.30,12),(-p.back*.50,13)],tint(p.fur,p.flank,.70))
                line(c,[(-29,-6),(-24,-12),(-16,-9)],tint(p.fur,p.flank_light,.50),1.2)
                # Bare ischial skin is below the tail, not a red tail tip.
                curve(c,[(-p.back*.77,1),(-p.back*.82,5),(-p.back*.73,10),
                         (-p.back*.61,8),(-p.back*.65,2)],p.face_dark)
                c.oval((-p.back*.72,5),3.5,3.6,p.face,None)
            elif view=='side':
                b=p.back/2
                curve(c,[(-b-11,1),(-b-8,-15),(-b*.56,-22),(-b*.05,-21),
                         (b*.45,-23),(b+8,-16),(b+13,-5),(b+12,8),(b+3,17),
                         (b*.31,21),(b*.13,22),(-b*.18,23),(-b*.49,24),(-b-8,15)],p.fur,INK,1.8)
                curve(c,[(-b-7,-9),(-b*.44,-19),(-b*.02,-17),(b*.47,-20),
                         (b+4,-13),(b*.53,-11),(b*.13,-13),(-b*.24,-11)],tint(p.fur,p.light,.82))
                # Broad mantle fringe integrated into the dark flank.
                curve(c,[(-b-7,5),(-b*.70,1),(-b*.45,5),(0,8),(b*.50,6),(b*.82,10),
                         (b+5,13),(b*.52,22),(b*.34,19),(b*.1,24),(-b*.19,20),
                         (-b*.44,23),(-b*.76,18),(-b-7,15)],p.flank)
                for x in (-30,-20,-10,0,10,20):
                    curve(c,[(x+1,7),(x+2,10),(x-2,17),(x-5,20),(x-4,13)],tint(p.flank,p.flank_light,.63))
            else:
                # Rotate projected anatomical contours back into the local
                # spine frame. A seated monkey has broad folded haunches
                # and a narrower, rounded shoulder girdle.
                def local(points):
                    return [rot(sub(v,center),-angle) for v in points]
                def shape(points,col,edge=None,w=1.4):
                    curve(c,local(points),col,edge,w)
                x,y=hip; sx,sy=sh
                seated=pose.sit>.35
                if view=='front':
                    w=34 if p.winter_ruff else 30 if seated else 28
                    shape([(sx-15,sy-9),(sx-25,sy-2),(x-w,y-10),(x-w-1,y+7),
                           (x-w*.66,y+17),(x,y+19),(x+w*.66,y+17),(x+w+1,y+7),
                           (x+w,y-10),(sx+25,sy-2),(sx+15,sy-9)],p.fur,INK,1.7)
                    shape([(sx-13,sy-6),(sx-19,sy+8),(x-15,y+3),(x-9,y+14),
                           (x+9,y+15),(x+16,y+4),(sx+19,sy+8),(sx+13,sy-6),
                           (sx,sy-2)],p.light)
                    if p.mantle:
                        for sign in (-1,1):
                            shape([(x+sign*13,y-10),(x+sign*25,y-11),(x+sign*30,y+6),
                                   (x+sign*21,y+14),(x+sign*12,y+9)],p.flank)
                else:
                    w=31 if p.winter_ruff else 27 if seated else 26
                    shape([(x-w,y-7),(x-w+4,y-19),(sx-22,sy-11),(sx-9,sy-17),
                           (sx+13,sy-13),(sx+25,sy+4),(sx+17,sy+16),(x+w,y+13),
                           (x+12,y+22),(x-15,y+18),(x-w,y+8)],p.fur,INK,1.7)
                    shape([(x-w+5,y-10),(x-w+9,y-18),(sx-19,sy-12),(sx-7,sy-12),
                           (sx+3,sy-9),(sx-5,sy+3),(x-7,y+3),(x-w+5,y+2)],p.light)
                    shape([(sx+15,sy+5),(sx+23,sy+11),(x+24,y+14),(x+9,y+19),
                           (x-9,y+14),(x+6,y+5)],p.dark)
                    if p.mantle:
                        shape([(x-w+2,y-7),(x-10,y-10),(sx-10,sy+10),(sx-2,sy+18),
                               (x+13,y+20),(x+5,y+15),(x-1,y+20),(x-11,y+14),(x-22,y+12)],p.flank)
                # Short swept accents, not stripes over the torso axis.
                if (p.winter_ruff or p.mantle) and view=='quarter':
                    for xx,yy in ((x-12,y-8),(x+9,y-4),(sx-11,sy+5)):
                        shape([(xx-5,yy-2),(xx+3,yy-5),(xx+7,yy-4),(xx+1,yy-1),(xx-3,yy+3)],p.dark)

    def side_head(self,c,pose):
        p=self.p
        if p.skull=='macaque':
            brush=AnatomyBrush(c,p,p.head_scale)
            A.paint_macaque_head(brush,(0.,0.),0.,pose.brow,pose.mouth,pose.eye,coat_depth=p.coat_depth)
        else:
            # Small bare face on a heavy rounded skull and deep hyoid throat.
            curve(c,[(-23,8),(-25,-7),(-17,-22),(-4,-26),(10,-24),(18,-16),(20,-7),
                     (17,9),(13,25),(7,32),(-3,35),(-11,30),(-17,24),(-21,15)],p.fur,INK,1.8)
            curve(c,[(-22,-8),(-15,-20),(-4,-23),(9,-21),(12,-17),(1,-17),(-8,-12),(-13,-3)],tint(p.fur,p.light,.80))
            for x,y in [(-18,-9),(-12,-14),(-5,-19)]:
                curve(c,[(x-3,y+3),(x+4,y-5),(x+7,y-4),(x+2,y),(x,y+4)],p.dark)
            c.oval((-14,-5),5.1,6.5,p.dark,INK,1.05)
            c.oval((-14,-5),2.8,4.0,p.face_light,None)
            curve(c,[(-2,-13),(7,-18),(15,-14),(19,-7),(18,-2),(26,0),(29,5),
                     (25,10),(14,11),(6,8),(1,4),(-4,-3)],p.face,INK,1.3)
            curve(c,[(0,-13),(8,-15),(15,-12),(15,-9),(8,-10),(2,-8)],p.face_light)
            curve(c,[(13,-4),(18,-3),(20,0),(26,1),(26,5),(18,4),(15,1)],p.face_light)
            c.oval((26,4),1.8,1.25,p.face_dark,None)
            ex,ey=9.,-8.
            if pose.eye=='shut':
                line(c,[(ex-4,ey),(ex,ey+.9),(ex+4,ey)],p.face_dark,1.5)
            else:
                c.oval((ex,ey),4.3,1.8 if pose.eye=='narrow' else 2.65,p.face_dark,None)
                c.oval((ex+.7,ey),1.9,1.9,'#b98b56',None)
                c.disk((ex+1.2,ey),1.35,'#292324',None)
                c.disk((ex+.3,ey-.65),.55,'#f0d7b4',None)
                line(c,[(ex-4,ey-2.3),(ex-.5,ey-3.7),(ex+3.8,ey-2.5)],p.face_dark,1.6)
            # The throat hangs behind the lower jaw, which opens separately.
            curve(c,[(-18,10),(-9,7),(2,12),(13,13),(15,22),(8,30),(0,34),
                     (-8,30),(-15,25),(-19,19)],p.dark)
            curve(c,[(-15,12),(-8,13),(-3,19),(0,28),(-6,26),(-12,21)],p.light)

    def face_view(self,c,pose,view):
        A.paint_primate_yaw_head(c,self.p,view,pose.eye,pose.brow,pose.mouth)

    def draw_head(self,c,pose,view):
        p=self.p
        _,sh=self.view_centers(view,pose)
        pos=self.head_position(pose) if view=='side' else add(sh,(11 if view=='quarter' else 0.,-16.))
        with c.part('head',at=pos,degrees=pose.head_pitch,parent='torso',
                    key=('head',view,pose.eye,pose.mouth,pose.brow)):
            if view=='side': self.side_head(c,pose)
            else: self.face_view(c,pose,view)
        if p.skull=='howler' and view=='side':
            # A separate jaw moves at the hinge; the dark cavity is visible
            # between the upper muzzle and the lowered mandible.
            at=add(pos,rot((8.,8.),pose.head_pitch))
            if pose.mouth>.08:
                with c.part('mouth',at=pos,degrees=pose.head_pitch,parent='head',key=('mouth',pose.mouth)):
                    curve(c,[(8,6),(25,8),(26,11+11*pose.mouth),(18,18+9*pose.mouth),(9,11)],'#4c2227')
                    c.poly([(21,9),(25,10),(22,14)],'#eddfc4',None)
            with c.part('jaw',at=at,degrees=pose.head_pitch+40*pose.mouth,parent='head',key=('howler_jaw',pose.mouth>.25)):
                curve(c,[(-2,0),(10,2),(20,0),(20,6),(12,10),(3,9),(-2,5)],p.face,INK,1.4)
                line(c,[(2,6),(10,8),(17,5)],p.face_light,1.3)
                if pose.mouth>.25:
                    c.poly([(14,2),(17,-2),(18,2)],'#e6d8bd',None)
        return pos

    def fruit(self,c,name,at,parent=None):
        with c.part(name,at=at,parent=parent,key='fruit'):
            c.oval((0,0),8.2,7.7,'#bd4031',INK,1.2)
            c.oval((-2.5,-2.8),3.,1.8,'#ed8860',None)
            curve(c,[(-1,-6),(0,-10),(6,-12),(5,-8),(2,-6)],'#68894a',INK,.8)

    def draw_scene(self,row,i,n,view='side'):
        pose=self.pose(row,i,n)
        c=PartScene(self.module,subpixel=True)
        c.contour=CARTOON
        self.draw_tail(c,pose,view)
        if view!='front':
            self.draw_limb(c,pose,False,False,view)
        if view!='front':
            self.draw_limb(c,pose,True,False,view)
        self.draw_torso(c,pose,view)
        if view=='front':
            self.draw_limb(c,pose,False,False,view)
        self.draw_limb(c,pose,False,True,view)
        if view=='front':
            self.draw_limb(c,pose,True,False,view)
        head=self.draw_head(c,pose,view)
        hand=self.draw_limb(c,pose,True,True,view)
        if pose.hold:
            self.fruit(c,'held_fruit',add(hand,rot((8,0),pose.throw_angle+20)),parent='near_arm_digits')
        if pose.alarm:
            with c.part('notice',at=add(head,(14,-44)),key='notice'):
                c.poly([(-2.6,-9),(2.6,-9),(1.9,2),(-1.9,2)],'#c64a36',INK,1.)
                c.disk((0,6),2.,'#c64a36',INK,.8)
            if self.p.skull=='howler':
                with c.part('howl',at=add(head,(27,-8)),key='howl'):
                    for r in (9,16,23):
                        c.line([(r*math.cos(math.radians(a)),r*math.sin(math.radians(a))) for a in range(-70,41,11)],'#e6d4aa',1.5)
        return c,pose

    def render_frame(self,row,i,n):
        view='side'
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c,pose=self.draw_scene(row,i,n,view)
        image=c.finish()
        if row=='turnaround' and i<2:
            image=reflect(self.module,image)
        if pose.opacity<.999:
            image=rigdoc.faded_canvas(image,max(0.,pose.opacity))
        return image

    def palm_hitbox(self):
        """Sample the near palm as it reaches and folds down."""
        count = next(count for row, count, _ in ROWS if row == 'attack_side')
        frames = [{'poly': []} for _ in range(count)]
        for i in LEAP_CONTACT:
            pose = self.pose('attack_side', i, count)
            _, _, tip, pitch, _, _ = self.limb_geometry(pose, True, True)
            palm = [(-3.5, -3.3), (3.0, -4.3), (6.2, -1.7), (5.4, 2.7), (-3.5, 3.3)]
            frames[i]['poly'] = [add(tip, rot((x*self.p.digits, y*self.p.digits), pitch)) for x,y in palm]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def render(self,out_dir,**opts):
        m=self.module
        out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=m.TARGET_NAME,rows=m.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=m.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(m.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in m.ROWS},pose_bodies='authored',
            attack_hitboxes={'attack_side': self.palm_hitbox()} if self.p.attack == 'leap' else None,
            parts=True,frame_transform_out=transform,tween_rows=m.TWEENS)
        parts=publish_rig_flipbook(m.TARGET_NAME,m.ROWS,self.render_frame,out,transform,
                                  out_dir,tween_rows=m.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                                 'canonical_transparent') if out.get(k)]+list(parts.values())
