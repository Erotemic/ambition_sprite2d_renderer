"""Articulated antelope anatomy. Cattle supply the cloven hoof painter.

Use the quadruped joint solver and the shared limb painter. A profile
specifies the body landmarks, head markings, horns and gait separately.
The frontal and quarter views use the same spatial horn and leg landmarks.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, mul, unit, perp, rotate_point as rot, frame_phase, smooth_track as track
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ...rigbuild.quadruped import WALK_PHASES, GALLOP_PHASES
from ._quadruped_contours import articulated
from ._rat_parts import limb_segment
from ._cloven_hoof import hoof
from . import _art_cast_kit as K

ROWS = K.ENEMY_ROWS + [('turnaround',5,80),('run',12,65),('graze',12,120)]
LOOPS = {'idle','walk','run','windup','graze'}
TWEENS = ['idle','walk','run','graze','windup','attack_side']


@dataclass(frozen=True)
class Antelope:
    name: str
    coat: str = '#40393a'
    light: str = '#695b55'
    shade: str = '#30292c'
    far: str = '#352e31'
    ink: str = '#211d23'
    white: str = '#eee8d9'
    horn: str = '#514749'
    horn_light: str = '#82746a'
    hip: float = 60.
    shoulder: float = 48.
    rump: float = 35.
    withers: float = 41.
    belly: float = 34.
    chest_width: float = 29.
    rump_width: float = 23.
    neck_rise: float = 43.
    neck_reach: float = 29.
    neck_base: float = 28.
    neck_top: float = 15.
    head_length: float = 37.
    head_width: float = 16.
    ear_length: float = 23.
    mane: float = 9.
    leg_lengths: tuple[float,float] = (37.,36.)
    hind_lengths: tuple[float,float] = (38.,35.)
    cannon: float = 22.
    leg_bulk: float = 1.08
    hoof_scale: float = .76
    horn_rise: float = 76.
    horn_sweep: float = 84.
    horn_spread: float = 17.
    horn_base: float = 6.8
    horn_tip_drop: float = 12.
    horn_ridges: int = 17
    face_markings: bool = True
    pale_belly: bool = True
    tail_length: float = 48.
    stride: float = 17.
    lift: float = 10.
    stance: float = .76
    attack_pitch: float = 72.


SABLE = Antelope('giant_sable')


def shape(c, pts, col, edge=None, width=1.65):
    c.poly(catmull_rom_path(pts,steps=9),col,edge,width)


def line(c, pts, col, width=1.2):
    c.line(catmull_rom_path(pts,closed=False,steps=8),col,width)


def project(x,y,z,yaw):
    """Project forward, vertical and lateral axes; preserve vertical scale."""
    a=math.radians(yaw)
    return (x*math.cos(a)-z*math.sin(a),y+.18*(x*math.sin(a)+z*math.cos(a)))


def horn_points(b, sign, yaw):
    """Project the paired swept horn centerlines from anatomical space.

    Start vertically and curve back over the neck. The tips point back and
    slightly down. Left and right differ only by their lateral coordinate.
    """
    L,H,W=b.horn_sweep,b.horn_rise,b.horn_spread
    def curve(a,b,c,d,t):
        s=1-t
        return s**3*a+3*s*s*t*b+3*s*t*t*c+t**3*d
    return [project(curve(0,7,-L*.49,-L,t),
                    curve(0,-H*1.10,-H*1.53,-H+b.horn_tip_drop,t),
                    sign*curve(0,W*.52,W,W*.85,t),yaw)
            for t in (i/40 for i in range(41))]


@dataclass
class Pose:
    origin: tuple[float,float]
    pitch: float = 0.
    nod: float = 0.
    tail: float = 0.
    ear: float = 0.
    blink: bool = False
    fold: float = 0.
    jaw: float = 0.
    head_nod: float = 0.


class AntelopeArt:
    FRAME_SIZE=(464,344)
    CENTER=218.
    GROUND=321.
    ROWS=ROWS

    def __init__(self,profile,metadata):
        self.b=profile
        self.TARGET_NAME=profile.name
        self.ACTOR_METADATA=metadata
        # Body bounds exclude the long horns and tail.
        self.BODY_BOX=(round(self.CENTER-profile.hip-18),round(self.GROUND-100-profile.withers-profile.neck_rise*.50),
                       round(self.CENTER+profile.hip+18),round(self.GROUND+1))

    def pose(self,anim,i,n):
        b=self.b;t=frame_phase(i,n,anim in LOOPS);w=math.tau*t
        y=self.GROUND-6- (b.leg_lengths[0]+b.leg_lengths[1]+b.cannon-5)
        p=Pose((self.CENTER,y))
        dx=dy=0.
        if anim=='idle':
            dy=.8*math.sin(w);p.nod=2.5*math.sin(w-.4);p.tail=8*math.sin(w);p.ear=5*math.sin(2*w);p.blink=i==3
        elif anim in ('walk','run'):
            run=anim=='run';dy=(4.5 if run else 1.8)*math.sin(2*w);p.pitch=(4.0 if run else 1.6)*math.sin(w)
            p.nod=(7 if run else 3)*math.sin(w-.5)+(10 if run else 1);p.tail=(17 if run else 0)+9*math.sin(w)
        elif anim=='notice':
            k=math.sin(math.pi*t);p.nod=-16*k;dy=-2*k;dx=-3*k;p.ear=-9*k;p.tail=10*k
        elif anim=='windup':
            dx=-12;dy=6;p.pitch=4;p.nod=b.attack_pitch+2*math.sin(2*w);p.ear=13;p.tail=22
        elif anim=='attack_side':
            dx=track(t,[(0,-8),(.4,9),(.65,10),(1,0)]);dy=track(t,[(0,6),(.25,-4),(.5,-2),(.8,5),(1,0)])
            p.pitch=track(t,[(0,4),(.4,3),(.66,-7),(1,0)])
            p.nod=track(t,[(0,b.attack_pitch),(.42,b.attack_pitch),(.65,-13),(.82,15),(1,0)])
            p.tail=track(t,[(0,22),(.4,38),(1,0)]);p.ear=12
        elif anim=='graze':
            k=track(t,[(0,0),(.24,1),(.73,1),(1,0)]);p.nod=109*k;p.pitch=5*k;dy=34*k;p.head_nod=-20*k;p.jaw=k*(3+3*math.sin(4*w));p.tail=6*math.sin(w)
        elif anim=='hit':
            k=math.sin(math.pi*t);dx=-7*k;dy=3*k;p.nod=-21*k;p.blink=k>.4
        elif anim=='death':
            p.fold=track(t,[(0,0),(.4,.45),(.8,1),(1,1)]);dy=52*p.fold;dx=-5*p.fold;p.nod=60*p.fold;p.pitch=4*p.fold;p.blink=p.fold>.25
        p.origin=add(p.origin,(dx,dy))
        # Keep the desired stance contacts reachable. Lower the torso by
        # the minimum needed clearance, rather than clamping the foot in IK.
        clearance=0.
        for name in ('far_hind','far_fore','near_hind','near_fore'):
            fore=name.endswith('fore');x=b.shoulder if fore else -b.hip
            root=add(p.origin,rot((x,-2 if fore else 0),p.pitch))
            goal,angle=self.foot_goal(anim,i,n,p,name)
            ankle=sub(goal,rot((2. if fore else 4.,b.cannon),angle))
            reach=sum(b.leg_lengths if fore else b.hind_lengths)-.18
            dx=ankle[0]-root[0]
            if abs(dx)>=reach:raise ValueError('Stride exceeds leg reach')
            clearance=max(clearance,ankle[1]-root[1]-math.sqrt(reach**2-dx**2))
        p.origin=add(p.origin,(0,clearance))
        return p

    def body_point(self,p,x,y,z,yaw):
        return add(p.origin,rot(project(x,y,z,yaw),p.pitch))

    def foot_goal(self,anim,i,n,p,name):
        b=self.b;fore=name.endswith('fore');near=name.startswith('near');t=frame_phase(i,n,anim in LOOPS)
        x=b.shoulder if fore else -b.hip
        rest=self.CENTER+x+(5 if fore else -4)+(5 if near else -5)
        gx,gy=rest,self.GROUND-5.;angle=0.
        if anim in ('walk','run'):
            run=anim=='run';phases=GALLOP_PHASES if run else WALK_PHASES
            gx,lift,angle=sample_step(t+phases[name],rest,b.stride*(1.55 if run else 1),b.lift*(1.8 if run else 1),stance=.52 if run else b.stance,pitch_per_lift=-.9);gy-=lift
        elif anim=='windup' and fore and near:
            k=math.sin(math.pi*t)**2;gx+=14*k;gy-=14*k;angle=-22*k
        elif anim=='attack_side':
            gx,lift,angle=sample_step(t*1.3+GALLOP_PHASES[name],rest,b.stride*1.25,b.lift*1.55,stance=.56,pitch_per_lift=-.9);gy-=lift
        elif anim=='graze' and fore:
            gx+=(9 if near else -7)*math.sin(math.pi*t)
        elif p.fold:
            gx+=(27 if fore else -24)*p.fold;angle=(-15 if fore else 20)*p.fold
        return (gx,gy),angle

    def leg_geometry(self,anim,i,n,p,name):
        b=self.b;fore=name.endswith('fore');near=name.startswith('near')
        x=b.shoulder if fore else -b.hip
        z=(b.chest_width if fore else b.rump_width)*(.72 if near else -.72)
        root=add(p.origin,rot((x,-2 if fore else 0),p.pitch))
        (gx,gy),angle=self.foot_goal(anim,i,n,p,name)
        lengths=b.leg_lengths if fore else b.hind_lengths
        distal=(2. if fore else 4.,b.cannon)
        knee,hock,foot=articulated(root,(gx,gy),lengths,distal,-1 if fore else 1,angle)
        return (root,knee,hock,foot),(gx,gy),lengths,z,angle

    def leg(self,c,anim,i,n,p,name,yaw):
        b=self.b;fore=name.endswith('fore');near=name.startswith('near')
        pts,_,_,z,angle=self.leg_geometry(anim,i,n,p,name)
        # Project the solved side-space skeleton at the animal's yaw. The
        # lower segments converge toward the planted hoof, not the torso.
        points=[add(p.origin,project(x-p.origin[0],y-p.origin[1],z*(1+.06*j),yaw)) for j,(x,y) in enumerate(pts)]
        col=b.coat if near or yaw==90 else b.far;hi=b.light if near or yaw==90 else b.shade
        width=b.leg_bulk*(1 if near or yaw==90 else .88)
        a,r,s=(12.,5.5,3.) if fore else (16.,7.3,3.)
        for j,label in enumerate(('upper','middle','cannon')):
            radii=(a,r,s,2.8);limb_segment(c,name+'_'+label,points[j],points[j+1],radii[j]*width,radii[j+1]*width,col,hi,b.ink)
        hoof(c,name+'_hoof',points[-1],angle*math.cos(math.radians(yaw)),b.hoof_scale,near,fore,'#302b31',b.light,b.ink,height=.83,view='front' if yaw==90 else 'quarter' if yaw else 'side',parent=name+'_cannon')

    def tail(self,c,p,yaw):
        b=self.b;at=self.body_point(p,-b.hip-14,-b.rump+13,0,yaw)
        L=b.tail_length;sc=math.cos(math.radians(yaw))
        with c.part('tail',at=at,degrees=p.tail*sc,key=('tail',yaw)):
            shape(c,[(2,-2),(-6*sc-2,0),(-8*sc-2,L*.31),(-5*sc-2,L*.68),(-9*sc-2,L*.89),(-4*sc,L),(2,L*.88),(1,L*.68),(0,L*.30),(4,0)],b.coat,b.ink,1.3)
            shape(c,[(-5*sc,L*.72),(-12*sc-3,L*.89),(-10*sc-3,L*1.05),(-3,L*1.10),(3,L*1.02),(2,L*.87)],b.shade,b.ink,1.1)

    def torso(self,c,p,yaw):
        b=self.b;h,s,r,w,v=b.hip,b.shoulder,b.rump,b.withers,b.belly
        with c.part('torso',at=add(p.origin,(0,5 if yaw==90 else 2 if yaw else 0)),degrees=p.pitch,key=('torso',yaw)):
            if yaw==0:
                outline=[(-h-15,-10),(-h-12,-r+6),(-h-2,-r),(-h+16,-r+3),(-15,-r+6),(12,-w+12),(s-7,-w),(s+8,-w+4),(s+18,-w+18),(s+15,1),(s+8,v),(s-9,v+3),(11,v+4),(-15,v+1),(-h+15,v-7),(-h+2,v-3),(-h-11,v-7),(-h-17,4)]
                highlight=[(-h-9,-r+10),(-h+3,-r+4),(-h+22,-r+9),(-8,-r+13),(15,-w+15),(s-6,-w+6),(s+9,-w+14),(s-3,-w+22),(16,-w+24),(-13,-r+20),(-h+8,-r+15)]
                belly=[(-h+5,v-11),(-23,v-4),(5,v-2),(s-8,v-3),(s+10,v-8),(s+4,v),(s-10,v+2),(6,v+3),(-23,v),(-h+5,v-5)]
                seams=[[(s-8,-w+13),(s-12,-11),(s-7,6),(s-13,v-7)],[(-h+4,-r+10),(-h+17,-7),(-h+15,5),(-h+3,v-6)]]
            elif yaw==90:
                a=b.chest_width;rw=b.rump_width
                outline=[(-rw,-r+4),(-a-6,-w+9),(-a-9,-14),(-a-8,7),(-a+2,v), (0,v+7),(a-2,v),(a+8,7),(a+9,-14),(a+6,-w+9),(rw,-r+4),(0,-w)]
                highlight=[(-a-2,-w+12),(-a-4,-14),(-a,0),(-a+8,5),(-a+6,-11),(-a+12,-w+10),(0,-w+5),(a-12,-w+10),(a-6,-11),(a-8,5),(a,0),(a+4,-14),(a+2,-w+12),(0,-w+1)]
                belly=[(-a+3,v-3),(0,v-1),(a-3,v-3),(a-8,v+2),(0,v+6),(-a+8,v+2)]
                seams=[[(-a+3,-8),(-a+7,8),(-a+5,v-3)],[(a-3,-8),(a-7,8),(a-5,v-3)]]
            else:
                # The quarter view keeps the receding rump narrower and the
                # camera-side shoulder broad. The chest wraps around the neck.
                u=math.cos(math.radians(yaw));a=b.chest_width;rh=h*u;sh=s*u
                outline=[(-rh-b.rump_width*.62,-10),(-rh-9,-r+4),(-rh+3,-r),(-rh+21,-r+2),(-9,-r+6),(sh-9,-w),(sh+13,-w+6),(sh+a*.70,-16),(sh+a*.79,5),(sh+a*.35,v+3),(sh-8,v+9),(3,v+5),(-rh+5,v-4),(-rh-12,v-9)]
                highlight=[(-rh-8,-r+12),(-rh+6,-r+5),(-14,-r+12),(sh-8,-w+7),(sh+5,-w+11),(sh+12,-w+19),(sh-9,-w+21),(-16,-r+20),(-rh+4,-r+19)]
                belly=[(-rh+4,v-11),(-10,v-2),(sh-5,v+3),(sh+a*.5,v-2),(sh+a*.3,v+4),(sh-8,v+8),(-10,v+4),(-rh+4,v-5)]
                seams=[[(sh-14,-w+12),(sh-18,-8),(sh-13,10),(sh-5,v-3)],[(-rh+2,-r+10),(-rh+11,-5),(-rh+7,10)]]
            shape(c,outline,b.coat,b.ink,2.)
            shape(c,highlight,b.light)
            if b.pale_belly:shape(c,belly,b.white)
            for pts in seams:line(c,pts,b.shade,1.6)

    def head_pose(self,p,yaw):
        b=self.b
        base=self.body_point(p,b.shoulder-3,-b.withers+11,0,yaw)
        # Rotate the anatomical neck in the side plane, then project it.
        vx,vy=rot((b.neck_reach,-b.neck_rise),p.nod+p.pitch)
        return base,add(base,project(vx,vy,0,yaw))

    def neck(self,c,p,yaw):
        b=self.b;base,head=self.head_pose(p,yaw)
        v=sub(head,base);L=math.hypot(*v);a=math.degrees(math.atan2(v[0],-v[1]))
        # The neck cross sections turn toward the poll, but the shoulder
        # attachment does not rotate out of the chest. This prevents a
        # rectangular collar from appearing when the bull lowers its head.
        D=b.neck_base*(.90 if yaw==90 else 1.);T=b.neck_top
        top0=add(rot((-D-5,10),p.pitch),(0,0));bottom0=rot((D-4,26),p.pitch)
        def Q(x,y):return rot((x,y),a)
        top=[top0,rot((-D-2,-5),p.pitch),Q(-D*.78,-L*.31),Q(-T-2,-L*.73),Q(-T,-L-3)]
        bottom=[Q(T,-L-3),Q(T+3,-L*.72),Q(D*.73,-L*.34),rot((D-1,5),p.pitch),bottom0]
        # Cache a local deforming neck sample; the head and horns are rigid
        # attached parts. Never bake the entire animal as a frame.
        with c.part('neck',at=base,key=('neck',yaw,round(L,4),round(a,4),round(p.pitch,4))):
            shape(c,top+bottom+[rot((0,29),p.pitch)],b.coat)
            line(c,top[1:],b.ink,1.65);line(c,bottom[:4],b.ink,1.65)
            if yaw==90:
                shape(c,[Q(-T*.43,-L+3),Q(T*.43,-L+3),Q(D*.40,-L*.39),rot((D*.44,13),p.pitch),rot((0,19),p.pitch),rot((-D*.44,13),p.pitch),Q(-D*.40,-L*.39)],b.shade)
                for sign in (-1,1):line(c,[rot((sign*(D-7),6),p.pitch),Q(sign*D*.59,-L*.38),Q(sign*(T-4),-L*.79)],b.light,1.3)
            else:
                shape(c,[Q(T-1,-L),Q(T+1,-L*.72),Q(D*.60,-L*.34),rot((D-5,1),p.pitch),rot((D-9,19),p.pitch),rot((7,15),p.pitch),Q(6,-L*.37),Q(7,-L*.76)],b.shade)
                line(c,[rot((-D+5,2),p.pitch),Q(-D*.65,-L*.32),Q(-T+2,-L*.72),Q(-T+4,-L+2)],b.light,1.7)
                if b.mane>0:
                    edge=catmull_rom_path(top[1:],closed=False,steps=5)
                    for j in range(1,len(edge)-2,2):
                        x,y=edge[j];normal=unit(sub(edge[j+1],edge[j-1]));out=perp(normal)
                        # For an upward directed crest, the outer normal
                        # points toward the dorsal (left) edge.
                        out=mul(out,-1);d=b.mane*(.75+.25*math.sin(j*2.2))
                        c.poly([add((x,y),mul(normal,-4)),add(add((x,y),mul(out,d)),mul(normal,-1)),add((x,y),mul(normal,4))],b.shade,None)
        return head

    def horn(self,c,at,angle,yaw,sign):
        b=self.b;near=sign==1;pts=horn_points(b,sign,yaw)
        left=[];right=[]
        for j,q in enumerate(pts):
            f=j/(len(pts)-1);normal=perp(unit(sub(pts[min(j+1,40)],pts[max(0,j-1)])))
            w=.28+b.horn_base*(1-f)**1.05
            left.append(add(q,mul(normal,w)));right.append(add(q,mul(normal,-w)))
        with c.part('horn_near' if near else 'horn_far',at=at,degrees=angle,key=('horn',yaw,sign),parent='head'):
            c.poly(left+right[::-1],b.horn if near or yaw==90 else b.shade,b.ink,1.3)
            c.line([(a[0]*.32+bb[0]*.68,a[1]*.32+bb[1]*.68) for a,bb in zip(left,right)][1:-2],b.horn_light,1.2)
            for k in range(b.horn_ridges):
                j=3+round(k*28/max(1,b.horn_ridges-1))
                a,bb=left[j],right[j];mid=pts[max(1,j-1)]
                c.line([a,((a[0]+bb[0]+mid[0]*2)/4,(a[1]+bb[1]+mid[1]*2)/4),bb],b.ink,1.1)
                c.line([left[j-1],((left[j-1][0]+right[j-1][0])*.5,(left[j-1][1]+right[j-1][1])*.5)],b.horn_light,.75)

    def head(self,c,p,at,yaw):
        b=self.b;L=b.head_length;W=b.head_width
        angle=(p.nod*.76+p.pitch+p.head_nod)*math.cos(math.radians(yaw))
        def A(x,y):return add(at,rot((x,y),angle))
        # Cranial landmarks: poll, eye and tapered nose in three views.
        if yaw==0:
            skull=[(-16,-9),(-10,-19),(3,-22),(12,-15),(16,-5),(L*.55,4),(L*.82,10),(L,11),(L+1,20),(L-4,25),(L*.60,23),(L*.37,20),(1,15),(-12,10),(-18,0)]
            marks=[[(1,-16),(6,-15),(4,-5),(6,2),(16,7),(L*.66,13),(L*.86,15),(L*.76,20),(L*.49,16),(8,9),(0,2),(-2,-5)]]
            muzzle=[(L*.79,11),(L-1,10),(L+2,14),(L+1,21),(L-4,25),(L*.74,23),(L*.69,18)]
            eyes=[(8,-6,False)];nose=[(L-2,16)];ear_roots=[(-11,-9),(-9,-11)];horn_roots=[(9,-18),(-5,-17)]
        elif yaw==90:
            skull=[(-W,-15),(-W*.66,-22),(0,-25),(W*.66,-22),(W,-15),(W*1.12,-3),(W*.92,8),(W*.66,17),(W*.66,28),(W*.42,35),(0,37),(-W*.42,35),(-W*.66,28),(-W*.66,17),(-W*.92,8),(-W*1.12,-3)]
            marks=[[(s*W*.52,-19),(s*W*.86,-14),(s*W,-5),(s*W*.83,5),(s*W*.55,16),(s*W*.5,25),(s*W*.31,26),(s*W*.26,15),(s*W*.42,5),(s*W*.54,-3)] for s in (-1,1)]
            muzzle=[(-W*.63,23),(-W*.43,20),(0,20),(W*.43,20),(W*.63,23),(W*.59,32),(0,37),(-W*.59,32)]
            eyes=[(-W*.77,-5,False),(W*.77,-5,False)];nose=[(-W*.34,28),(W*.34,28)];ear_roots=[(W*.83,-12),(-W*.83,-12)];horn_roots=[(W*.69,-20),(-W*.69,-20)]
        else:
            skull=[(-W-6,-10),(-W,-21),(0,-24),(W*.72,-17),(W*.9,-7),(L*.49,4),(L*.65,12),(L*.73,21),(L*.60,28),(L*.39,30),(L*.13,23),(-W*.43,18),(-W-5,8)]
            marks=[[(-W*.63,-19),(-W*.14,-16),(W*.2,-6),(W*.45,5),(L*.40,15),(L*.51,21),(L*.31,22),(W*.02,15),(-W*.33,6),(-W*.52,-3)],[(W*.77,-12),(W*.94,-5),(L*.54,8),(L*.62,14),(L*.50,13),(W*.74,3)]]
            muzzle=[(L*.44,12),(L*.66,13),(L*.74,20),(L*.63,27),(L*.40,30),(L*.20,24),(L*.24,17)]
            eyes=[(W*.88,-6,True),(-W*.30,-5,False)];nose=[(L*.42,21),(L*.63,19)];ear_roots=[(W*.63,-11),(-W*.90,-10)];horn_roots=[(W*.56,-20),(-W*.55,-20)]
        # Sign 1 is the camera-side (left on a frontal image) horn.
        self.horn(c,A(*horn_roots[0]),angle,yaw,-1)
        def ear(j):
            near=j==1;root=ear_roots[j];E=b.ear_length;sign=-1 if near or yaw==0 else 1
            if yaw==0 and not near:sign=-1;E*=.85
            turn=p.ear*(1 if near else -1)+(11 if not near and yaw==0 else 0)
            with c.part('ear_near' if near else 'ear_far',at=A(*root),degrees=angle+turn,key=('ear',yaw,j),parent='head'):
                shape(c,[(0,3),(sign*E*.28,-E*.32),(sign*E*.75,-E*.77),(sign*E,-E*.79),(sign*E*.91,-E*.37),(sign*E*.59,-E*.03),(sign*E*.25,7)],b.coat if near or yaw==90 else b.far,b.ink,1.4)
                shape(c,[(sign*E*.22,0),(sign*E*.48,-E*.30),(sign*E*.83,-E*.66),(sign*E*.72,-E*.24),(sign*E*.45,1)],'#b69e8b' if near or yaw==90 else b.light)
        ear(0)
        if yaw==90:ear(1)
        with c.part('head',at=at,degrees=angle,key=('head',yaw,p.blink,round(p.jaw,2))):
            shape(c,skull,b.coat,b.ink,1.8)
            if b.face_markings:
                for mark in marks:shape(c,mark,b.white)
            # Muzzle hair surrounds the smaller dark nose pad, not a disc.
            shape(c,muzzle,b.white if b.face_markings else b.light)
            for x,y in nose:c.oval((x,y),3.,2.,b.ink,None,angle=-20 if yaw!=90 else 0)
            if yaw==0:
                line(c,[(L*.55,21),(L*.81,23),(L,21)],b.shade,1.15)
                if p.jaw>.2:line(c,[(L*.53,24),(L*.76,24+p.jaw*.22),(L*.95,23)],b.ink,1.1)
            else:line(c,[(nose[0][0]-4,nose[0][1]+6),(sum(x for x,y in nose)/len(nose),max(y for x,y in nose)+7),(nose[-1][0]+4,nose[-1][1]+5)],b.shade,1.2)
            for x,y,far in eyes:
                rx=2.7 if far else 4.0;ry=2.3 if far else 2.9
                if p.blink:line(c,[(x-rx,y),(x,y+1),(x+rx,y)],b.ink,1.5)
                else:
                    c.oval((x,y),rx+1,ry+1,b.shade,None)
                    c.oval((x,y),rx,ry,'#a87943',b.ink,1.15)
                    c.oval((x+(.7 if yaw!=90 else 0),y+.2),rx*.77,ry*.57,b.ink,None)
                    c.disk((x-.8,y-.9),.7,'#f4e9cb',None)
                    line(c,[(x-rx-1,y-2),(x,y-ry-1),(x+rx+.5,y-1.6)],b.ink,1.4)
        if yaw!=90:ear(1)
        self.horn(c,A(*horn_roots[1]),angle,yaw,1)

    def draw_scene(self,anim,i,n):
        yaw=(90 if i==2 else 45 if i in (1,3) else 0) if anim=='turnaround' else 0
        p=self.pose(anim,i,n);c=PartScene(self,subpixel=True)
        self.tail(c,p,yaw)
        rear=('far_hind','near_hind') if yaw==90 else ('far_hind','far_fore')
        front=('far_fore','near_fore') if yaw==90 else ('near_hind','near_fore')
        for name in rear:self.leg(c,anim,i,n,p,name,yaw)
        self.torso(c,p,yaw)
        for name in front:self.leg(c,anim,i,n,p,name,yaw)
        head=self.neck(c,p,yaw);self.head(c,p,head,yaw)
        if anim=='notice' and i in (1,2):
            with c.part('notice_mark',at=(head[0]+37,head[1]-54),key='notice'):
                c.poly([(-2,-8),(2,-8),(1,2),(-1,2)],'#b85b45',self.b.ink,.8);c.disk((0,6),1.8,'#b85b45',None)
        return c

    def render_frame(self,anim,i,n):
        im=self.draw_scene(anim,i,n).finish(ground_lock=anim in ('death','turnaround'))
        return reflect(self,im) if anim=='turnaround' and i<2 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        sheet=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,out_dir=out_dir,
            frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),animation_key_map={name:name for name,_,_ in self.ROWS},
            pose_bodies='authored',sits_on_ground=True,parts=True,frame_transform_out=transform,tween_rows=TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,sheet,transform,out_dir,tween_rows=TWEENS,require_parts=True)
        return [sheet[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if sheet.get(k)]+list(parts.values())
