"""A natural crow with grounded gait and articulated flight wings."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_scene import CARTOON, PartScene, reflect
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track, smoothstep, lerp
from ...authoring.surface_gait import Gait
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._flight_bird_family import BirdSpec, Pose, feather, line, shape
from ._flight_bird_variants import PlanformBird, PARROT_WING
from ._rat_parts import limb_segment
from . import _art_cast_kit as K

TARGET_NAME='crow'
SPEC=BirdSpec('crow',(288,232),(144.,168.),32.,40.,21.,7,44.,(31.,22.),(17.,18.),
              '#1e2028','#343944','#495160','#68717c','#282c36','#252a33','#555961','#8c8170')
FRAME_SIZE=SPEC.frame
BODY_BOX=(104,119,184,216)
BASE_ROWS=[('idle',12,100),('walk',16,65),('run',12,50),('notice',8,80),('windup',8,50),
           ('attack_side',16,40),('hit',6,60),('death',12,80),('turnaround',5,85),
           ('takeoff',12,50),('fly',12,50),('glide',8,100),('land',12,50),('perch',12,110)]
MIRROR_OF={r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS=BASE_ROWS+[(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
TWEENS=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r)!='turnaround']
LOOPS={'idle','walk','run','fly','glide','perch'}
ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Crow','Avian','Small','Light','Walk',
    ['animal','bird','corvid','no_hands'],'A black crow with glossy plumage, a straight dark bill, walking and hopping poses, and broad flight wings.')
ACTOR_METADATA['tags']=['animal','bird','corvid']
for key in ('run','turnaround','takeoff','fly','glide','land'):
    ACTOR_METADATA['animation_bindings']['locomotion.'+key]={'animation':key,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}


@dataclass
class CrowPose(Pose):
    flight: float=0.
    gait: float|None=None
    hop: float=0.
    peck: float=0.
    head_bob: float=0.
    perch: float=0.


class CrowArt(PlanformBird):
    plan=replace(PARROT_WING,primary_tips=((-1.05,-.42),(-1.13,-.68),(-.97,-.93),(-.68,-1.11),(-.31,-1.16),(.08,-1.12),(.30,-.91)),
                 primary_widths=(.20,.22,.21,.20,.18,.17,.15),pointed=True)
    front_angles=(-72.,-89.)
    quarter_angles=((-68.,-85.),(49.,79.))
    far_offset=(25.,32.)
    shoulder=(-.13,.54)
    GROUND=215.
    gait=Gait(23.,.66,7.,'cosine')
    TRACK_PARENTS={'head':'torso','tail':'torso'}
    for side in ('near','far'):
        TRACK_PARENTS.update({side+'_wing':'torso',side+'_hand':side+'_wing',
            side+'_thigh':'torso',side+'_shank':side+'_thigh',side+'_foot':side+'_shank'})

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in LOOPS);a=math.tau*t
        p=CrowPose(self.s.root)
        if row in ('idle','perch','turnaround'):
            p.root=add(p.root,(0,.8*math.sin(a)))
            p.head_bob=2*math.sin(a)
            p.eye='shut' if row!='turnaround' and i in (9,10) else 'open'
            p.tail=2*math.sin(a)
            p.perch=1. if row=='perch' else 0.
        elif row=='walk':
            p.gait=t;p.pitch=5+2*math.sin(a);p.head_bob=5*math.sin(2*a);p.tail=-3+3*math.sin(a)
            p.root=add(p.root,(0,-1.2*math.cos(2*a)))
        elif row=='run':
            p.gait=t;p.hop=math.sin(math.pi*t)**2;p.pitch=11.;p.head_bob=3*math.sin(a)
            p.root=add(p.root,(0,-5*p.hop));p.tail=-8+4*math.sin(a)
        elif row=='notice':
            k=math.sin(math.pi*t);p.pitch=-9*k;p.head_bob=-7*k;p.gape=.3*k;p.eye='wide';p.tail=6*k
        elif row=='windup':
            p.pitch=8;p.root=add(p.root,(0,5));p.peck=.12;p.eye='narrow'
        elif row=='attack_side':
            p.peck=smooth_track(t,[(0,.12),(.28,.12),(.46,1),(.58,1),(.83,0),(1,0)])
            p.pitch=13*p.peck;p.root=add(p.root,(4*p.peck,2*p.peck));p.gape=.5*p.peck;p.eye='narrow'
        elif row=='hit':
            k=math.sin(math.pi*t);p.root=add(p.root,(-5*k,-3*k));p.pitch=-13*k;p.eye='shut';p.flight=.2*k;p.wing=-35;p.wrist=-25
        elif row=='death':
            k=smoothstep(t);p.root=add(p.root,(-8*k,7*k));p.pitch=72*k;p.eye='shut';p.flight=.2*k
            p.wing=-80;p.wrist=-22;p.opacity=max(0.,1-max(0.,t-.8)/.2)
        elif row in ('fly','glide','takeoff','land'):
            f=1. if row in ('fly','glide') else smoothstep(t) if row=='takeoff' else 1-smoothstep(t)
            p.flight=f
            p.wing=-76+53*math.cos(a) if row!='glide' else -79+3*math.sin(a)
            p.wrist=-17-25*math.sin(a+.3) if row!='glide' else -12
            p.root=add(p.root,(0,-48*f+2*f*math.sin(a)))
            p.pitch=7*f;p.tail=-8*f;p.foot=f
        else:
            raise ValueError(row)
        return p

    def torso_outline(self,view):
        if view=='side':
            return ([(-1.07,.06),(-.86,-.49),(-.40,-.78),(.20,-.98),(.78,-.66),(1.05,-.10),(.84,.63),(.34,.96),(-.28,.91),(-.76,.55)],
                    [(-.81,-.18),(-.37,-.65),(.19,-.84),(.65,-.55),(.46,-.31),(-.10,-.25)],
                    [(-.75,.42),(-.25,.62),(.42,.69),(.83,.30),(.69,.78),(.24,.95),(-.28,.88)])
        if view=='quarter':
            return ([(-.94,.02),(-.74,-.57),(-.22,-.87),(.43,-.92),(.85,-.45),(.91,.23),(.59,.84),(-.07,.98),(-.65,.66)],
                    [(-.71,-.30),(-.25,-.71),(.30,-.76),(.68,-.38),(.24,-.21),(-.31,-.24)],
                    [(-.75,.27),(-.31,.66),(.32,.68),(.78,.25),(.56,.87),(-.07,.95),(-.60,.62)])
        return ([(-.73,-.28),(-.52,-.82),(0,-.97),(.52,-.82),(.73,-.28),(.78,.39),(.49,.87),(0,1.),(-.49,.87),(-.78,.39)],
                [(-.63,-.30),(-.39,-.70),(0,-.82),(.39,-.70),(.63,-.30),(0,-.20)],
                [(-.67,.34),(-.37,.66),(0,.76),(.37,.66),(.67,.34),(.48,.85),(0,.97),(-.48,.85)])

    def breast_feathers(self,c,view):
        s=self.s
        for j in range(3):
            for k in range(4):
                x=(-.39+.25*k+.06*(j%2))*s.body[0];y=(-.15+j*.25)*s.body[1]
                line(c,[(x-2,y-1),(x,y+1.5),(x+3,y)],s.mid,.85)

    def wing_geometry(self,p,near,view):
        # The flight rig keeps both bones attached. On the ground, the
        # upper wing folds forward and the primaries sweep back over it.
        shoulder,wrist,tip,a,b,mirror=super().wing_geometry(p,near,view)
        if view=='side':
            fa,fb=(90.,-85.) if near else (98.,-91.)
        elif view=='quarter':
            fa,fb=(158.,-128.) if near else (-151.,138.)
        else:
            fa,fb=(163.,-153.) if near else (-163.,153.)
        # Fold geometry rotates through the shortest arc.
        def angle(x,y):return x+((y-x+180)%360-180)*p.flight
        a=angle(fa+p.pitch,a);b=angle(fb+p.pitch,b)
        wrist=add(shoulder,rot((0,-self.s.arm),a));tip=add(wrist,rot((0,-self.s.hand),b))
        return shoulder,wrist,tip,a,b,mirror

    def wing(self,c,p,near,view):
        if p.flight>.02:
            return super().wing(c,p,near,view)
        # A compact folded wing has overlapping coverts and primaries.
        # Reuse the common feather painter and keep a separate distal fan.
        s=self.s;name='near' if near else 'far';shaded=not near and view!='front'
        col=s.dark if shaded else s.plumage;mid=s.plumage if shaded else s.mid
        if view=='side':
            root=self.point(p,(-12 if near else -4,0 if near else -2));direction=-1.;span=31.
            upper=[(-2,-12),(7,-16),(15,-15),(20,-10),(19,-3),(13,2),(5,4),(-2,1),(-5,-5)]
            lower=[(-4,-5),(1,-10),(span*.18,-12),(span*.48,-10),(span*.79,-2),(span*.75,6),(span*.46,12),(span*.15,12),(-4,7)]
        elif view=='quarter':
            root=self.point(p,(-14 if near else 5,-2 if near else -5));direction=-1. if near else 1.;span=26.
            upper=[(-2,-11),(6,-15),(13,-13),(17,-8),(16,-2),(11,3),(4,4),(-2,1),(-4,-4)]
            lower=[(-4,-5),(0,-10),(span*.18,-12),(span*.47,-9),(span*.75,-1),(span*.70,6),(span*.44,11),(span*.15,11),(-4,7)]
        else:
            root=self.point(p,(-16 if near else 16,-3));direction=-1. if near else 1.;span=9.
            upper=[(-2,-9),(2,-12),(6,-10),(7,-5),(5,0),(0,2),(-4,0),(-5,-4)]
            lower=[(-3,-3),(0,-7),(span*.30,-8),(span*.65,-4),(span*.73,2),(span*.45,8),(span*.10,8),(-3,4)]
        with c.part(name+'_hand',at=root,degrees=p.pitch,parent=name+'_wing',key=('folded_primary',view,near)):
            for j in range(6):
                y=-6+j*4.;a=(0,y*.35);b=(direction*(span-2*j),y+8)
                feather(c,a,b,5.0 if view!='front' else 3.3,s.flight,s.ink,mid)
        with c.part(name+'_wing',at=root,degrees=p.pitch,parent='torso',key=('folded_cover',view,near)):
            d=direction;L=span
            shape(c,[(d*x,y) for x,y in upper],col,s.ink,1.35)
            shape(c,[(d*x,y) for x,y in lower],col,s.ink,1.4)
            # Blend the shoulder coverts into the primaries so the folded wing
            # reads as one mass instead of two hard-stacked pieces.
            shape(c,[(d*x,y) for x,y in [(-2,-8),(L*.07,-12),(L*.20,-12.5),(L*.35,-10.5),
                                         (L*.44,-7),(L*.40,-2.5),(L*.26,1),(L*.10,.6),(-1,-1)]],col)
            shape(c,[(d*x,y) for x,y in [(-2,-8),(L*.10,-11),(L*.24,-10),(L*.22,-4),(L*.11,0),(0,-1)]],s.mid)
            for j in range(4):
                x=L*(.12+j*.12)
                feather(c,(d*x,-9),(d*(x+L*.18),7-j*.7),3.6,mid,None)
            line(c,[(d*-1,-11),(d*(L*.12),-13),(d*(L*.28),-11),(d*(L*.42),-7)],s.light,1.0)
            line(c,[(d*2,-2),(d*(L*.18),1),(d*(L*.35),6)],s.dark,0.9)

    def tail(self,c,p,view):
        s=self.s;at=self.point(p,(-25.,9.) if view=='side' else (-14.,10.) if view=='quarter' else (0.,8.))
        with c.part('tail',at=at,degrees=p.pitch+p.tail if view=='side' else 0.,parent='torso',key=('tail',view)):
            for j in range(7):
                v=j-3
                if view=='front':a=(v*1.3,0);b=(v*2.8,20-abs(v)*1.4)
                else:a=(0,v*1.3);b=(-(s.tail if view=='side' else 28)+abs(v)*1.1,9+v*2.5)
                feather(c,a,b,4.3,s.flight,s.ink,s.mid)

    def leg_geometry(self,p,near,view):
        s=self.s;sign=1 if near else -1
        hip=self.point(p,((6 if near else -6),13) if view=='side' else ((-1 if near else 1)*12,15))
        x=hip[0]; floor=self.GROUND-(0 if near else 4)
        if view=='side':
            dx=lift=0.
            if p.gait is not None:
                if p.hop:
                    dx,lift=self.gait.foot_offset(p.gait,0.03 if near else 0.)
                    lift=max(lift,9*p.hop)
                else:dx,lift=self.gait.foot_offset(p.gait,0. if near else .5)
            x=s.root[0]+(6 if near else -6)+dx;floor-=lift
        goal=(x,floor-3)
        tucked=add(hip,(-12,9) if view=='side' else (sign*2,7))
        goal=(lerp(goal[0],tucked[0],p.flight),lerp(goal[1],tucked[1],p.flight))
        if p.opacity<1 or p.pitch>48:goal=add(hip,(-9,10))
        if view=='side':
            joint,foot=two_bone_ik_points(hip,goal,17.,24.,bend=1.,fold_margin=.1,extension_margin=.1)
        else:
            # Foreshorten the sagittal bend, rather than bowing the legs
            # outward in the frontal view. Feet keep their depth row.
            j,tip=two_bone_ik_points((0.,0.),(0.,goal[1]-hip[1]),17.,24.,bend=1.,fold_margin=.1,extension_margin=.1)
            foreshorten=.38 if view=='quarter' else .10
            joint=add(hip,(j[0]*foreshorten,j[1]));foot=add(hip,(tip[0]*foreshorten,tip[1]))
        return hip,joint,foot,goal

    def feet(self,c,p,near,view):
        s=self.s;name='near' if near else 'far';hip,knee,foot,_=self.leg_geometry(p,near,view)
        col=s.feet if near or view=='front' else s.dark
        limb_segment(c,name+'_thigh',hip,knee,6.,3.1,s.plumage,s.mid,s.ink,parent='torso')
        limb_segment(c,name+'_shank',knee,foot,2.6,2.,col,s.mid,s.ink,parent=name+'_thigh')
        with c.part(name+'_foot',at=foot,degrees=-35*p.flight,parent=name+'_shank',key=('foot',near,view,round(p.flight,3),p.perch)):
            # Three forward toes and the rear hallux. The toes curl on a
            # perch and when tucked against the belly in flight.
            curl=max(p.perch,p.flight);d=1 if view=='side' else (-1 if near else 1)
            for j in range(3):
                if view=='side':end=(11+2*j-4*curl,1+j*1.4+3*curl)
                else:end=((j-1)*4+2*d,5+2*curl)
                middle=(end[0]*.60,-1+end[1]*.25)
                c.spline_line([(0,0),middle,end],s.ink,3.2,steps=6)
                c.spline_line([(0,0),middle,end],col,1.9,steps=6)
                line(c,[end,add(end,(2*d,1.6))],s.ink,1.1)
            end=(-7+2*curl,3) if view=='side' else (-d*4,-4+2*curl)
            c.line([(0,0),end],s.ink,2.8);c.line([(0,0),end],col,1.7)

    def head(self,c,p,view):
        s=self.s
        local=(20.,-24.) if view=='side' else (11.,-25.) if view=='quarter' else (0.,-28.)
        local=add(local,(p.head_bob+19*p.peck,26*p.peck))
        at=self.point(p,local);angle=p.pitch*.38+36*p.peck
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',view,p.eye,round(p.gape,3))):
            if view=='side':
                o=[(-19,7),(-21,-6),(-14,-17),(-2,-21),(10,-17),(17,-9),(19,3),(13,12),(3,18),(-11,16)]
                beak=[(10,-8),(19,-11),(30,-8),(40,-1),(38,3),(28,6),(16,7),(9,3)]
                eyes=[(9,-8,3.6)];nostril=(24,-5)
                top=[(13,-7),(23,-8),(32,-5),(37,-2),(23,-3),(14,-1)]
                mouth=[(11,2),(23,3),(34,1),(38,2)]
            elif view=='quarter':
                o=[(-19,6),(-20,-7),(-12,-18),(2,-21),(15,-16),(20,-6),(20,5),(11,15),(0,19),(-12,14)]
                beak=[(5,-9),(15,-11),(24,-8),(30,-1),(27,5),(18,9),(8,6),(2,1)]
                eyes=[(-5,-7,3.7),(15,-9,2.5)];nostril=(17,-5)
                top=[(7,-7),(15,-8),(23,-5),(27,-2),(17,-3),(8,-2)]
                mouth=[(5,2),(14,5),(24,3),(28,0)]
            else:
                o=[(-19,6),(-19,-9),(-10,-19),(0,-22),(10,-19),(19,-9),(19,6),(11,15),(0,19),(-11,15)]
                beak=[(0,-12),(-8,-10),(-10,-1),(-7,8),(0,15),(7,8),(10,-1),(8,-10)]
                eyes=[(-12,-7,3.5),(12,-7,3.5)];nostril=(0,-5)
                top=[(0,-9),(-5,-5),(-4,3),(0,8),(3,1),(4,-5)]
                mouth=[(-8,2),(0,9),(8,2)]
            shape(c,o,s.plumage,s.ink,1.6)
            shape(c,[(-13,-8),(-8,-16),(1,-18),(10,-13),(6,-8),(-4,-6)],s.mid)
            shape(c,[(-15,8),(-6,9),(5,11),(14,7),(11,15),(1,18),(-11,14)],s.dark)
            shape(c,beak,'#3a4048',s.ink,1.35);shape(c,top,s.light)
            if p.gape>.05:
                shape(c,mouth+[(x,y+6*p.gape) for x,y in reversed(mouth)],'#1e2028',s.ink,.8)
            line(c,mouth,s.ink,1.1)
            if view=='front':
                for x in (-4,4):c.oval((x,-5),1.,.65,s.ink,None)
            else:c.oval(nostril,1.8,.85,s.ink,None,angle=-13)
            for x,y,r in eyes:
                if p.eye=='shut':line(c,[(x-r,y),(x,y+1),(x+r,y)],s.ink,1.4)
                else:
                    c.disk((x,y),r,'#15191f',s.ink,.8);c.disk((x-.6,y-1.1),r*.25,'#e4e4df',None)
                    line(c,[(x-r,y-2),(x,y-r-1),(x+r,y-2)],s.light,.75)
        return at

    def frame(self,row,i,n):
        left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side';flip=(i<2)^left
            p=self.pose('turnaround',0,1)
        else:
            view='side';flip=left;p=self.pose(row,i,n)
        c=PartScene(self.module,subpixel=True)
        c.contour=CARTOON
        self.wing(c,p,False,view);self.tail(c,p,view);self.feet(c,p,False,view)
        self.torso(c,p,view);self.feet(c,p,True,view);self.wing(c,p,True,view);self.head(c,p,view)
        im=c.finish()
        if flip:im=reflect(self.module,im)
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
        out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=self.frame,out_dir=out_dir,
            frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
            animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
            frame_transform_out=transforms,track_parents=self.TRACK_PARENTS,tween_rows=TWEENS)
        parts=publish_rig_flipbook(TARGET_NAME,ROWS,self.frame,out,transforms,out_dir,
            tween_rows=TWEENS,track_parents=self.TRACK_PARENTS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


import sys
ART=CrowArt(sys.modules[__name__],SPEC)
render=ART.render;_render_frame=ART.frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
