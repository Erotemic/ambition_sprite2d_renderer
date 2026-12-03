"""Small carnivorans on the existing small-mammal/hoof-contact part rig.

The profiles supply anatomy and coat landmarks, not a second skeleton.
Fox stockings and badger claws are painted on the existing limb tracks;
brush and tapered tails share the continuous articulated contour utility.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.rig import add, sub, rotate_point as rot, lerp_point, frame_phase, smooth_track
from ...authoring.surface_gait import Gait
from ._heavy_quadruped import Anatomy, Coat, LegPose, blend, projection, shape, line, tint
from ._small_mammals import SmallMammalArt, MammalPose, metadata, rows
from ._quadruped_contours import articulated, sweep
from ._rat_parts import limb_segment
from ._lagomorph import gait_phase as rabbit_bound
from ._scorpion_parts import tail_chain


@dataclass(frozen=True)
class WoodlandPose(MammalPose):
    leap: float=0.
    digging: bool=False


def wildlife_metadata(name,label,traits,description,extra):
    meta=metadata(name,label,traits,description,extra)
    meta['actions']={'default_preset':'peaceful'}
    return meta


class WoodlandArt(SmallMammalArt):
    FRAME_SIZE=(340,250)
    CENTER=170.
    GROUND=225.
    # Corresponding contour landmarks in side and front projections.
    BODY_SIDE=()
    BODY_FRONT=()
    HEAD_SIDE=()
    HEAD_FRONT=()
    TAIL_ROOT=(-44.,0.,0.)
    TAIL_LENGTHS=(20.,20.,20.,15.)
    TAIL_ANGLES=(-175.,-169.,-161.,-155.)
    TAIL_WIDTHS=(6.,10.,12.,8.,1.)
    TAIL_AZIMUTH=15.
    STOCKING=None
    BRUSH=False
    EYE_RADIUS=3.3
    EYE_SIDE=(8.,-8.)
    EYE_FRONT=11.
    NOSE_SIDE=(30.,2.)
    NOSE_FRONT=(0.,5.)
    EAR_OUTLINE=((-6,4),(-8,-4),(-6,-12),(0,-15),(7,-11),(8,-3),(5,5))
    EAR_INNER=((-4,0),(-5,-5),(-3,-10),(1,-11),(5,-6),(4,0))
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('forage',16,90)])

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('forage','dig','swim','threat','scent'))
        w=math.tau*t
        if row=='forage':
            return MammalPose(bob=2.,nod=20+7*math.sin(w*2),tail=5*math.sin(w))
        p=super().pose(row,i,n)
        # Ordinary carnivorans alert with a raised head, not upright like
        # a feeding rodent. Keep all four paws planted.
        if row=='notice':return replace(p,rear=0.,tilt=-3*p.rear,bob=0.,nod=-13*p.rear)
        if row=='death':return replace(p,bob=p.bob*.62,tilt=p.tilt*.65)
        if row=='attack_side':return replace(p,bob=2-3*p.paw,dx=p.dx*.50,tilt=p.tilt*.65)
        if row=='windup':return replace(p,bob=3.,tilt=3.)
        return p

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw)
        co=self.a.coat
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            outline=B(self.BODY_SIDE,self.BODY_FRONT)
            shape(c,outline,co.base,co.ink,1.6)
            # Dorsal and ventral regions follow the same species outline.
            # Inset the marking vertices to avoid painting past the silhouette.
            def inset(j,f):return lerp_point(outline[j],(0.,0.),f)
            shape(c,[inset(j,.13) for j in range(1,7)]+[inset(j,.58) for j in range(6,0,-1)],co.light)
            shape(c,[inset(j,.12) for j in range(7,13)]+[inset(j,.56) for j in range(12,6,-1)],self.BELLY)
            self.body_markings(c,B,yaw,outline)

    def body_markings(self,c,B,yaw,outline):
        co=self.a.coat
        for j in (2,3,4,10,11):
            x,y=lerp_point(outline[j],(0.,0.),.38)
            line(c,[(x-3,y-1),(x,y+1),(x+3,y+1)],co.shade,.8)

    def draw_leg(self,c,p,leg,yaw):
        if self.STOCKING is None:
            return super().draw_leg(c,p,leg,yaw)
        # The existing limb painter accepts clipped-in-contour markings.
        # Keep the upper and lower base color identical at the joint and
        # extend the dark stocking gradually down the distal segment.
        g=self.leg_pose(p,leg,yaw);co=self.a.coat
        near=leg.side==1 or yaw>72
        col,light=(co.base,co.light) if near else (co.far,co.far_light)
        ra,rb,rc=(v*(1. if near else .88) for v in leg.radii)
        name=leg.name; dark=self.STOCKING if near else co.ink
        def stocking(c,left,right,length):
            k=3
            # irregular fur edge rather than a straight boot cuff
            edge=[lerp_point(left[k+(j%2)],right[k+(j%2)],j/5) for j in range(6)]
            c.poly(edge+right[k+1:]+left[k+1:][::-1],dark,None)
            line(c,[lerp_point(a,b,.26) for a,b in zip(left[k+3:-2],right[k+3:-2])],co.shade,.8)
        self.draw_foot(c,name,g.foot,g.angle,yaw,leg,near)
        limb_segment(c,name+'_lower',g.knee,g.ankle,rb,rc,col,tint(col,light,.38),co.ink,
                     parent=name+'_upper',markings=stocking,mark_key=('stocking',dark))
        limb_segment(c,name+'_upper',g.root,g.knee,ra,rb,col,tint(col,light,.48),co.shade,
                     parent='torso',extension=3.)

    def paint_ear(self,c,co):
        shape(c,self.EAR_OUTLINE,co.base,co.ink,1.25)
        shape(c,self.EAR_INNER,self.EAR)

    def paint_head(self,c,B,p,yaw):
        co=self.a.coat
        shape(c,B(self.HEAD_SIDE,self.HEAD_FRONT),co.base,co.ink,1.5)
        self.face_markings(c,B,yaw)
        self.eyes(c,B,p,yaw,side=self.EYE_SIDE,front=self.EYE_FRONT,r=self.EYE_RADIUS)
        self.snout(c,B,p,yaw,self.NOSE_SIDE,self.NOSE_FRONT,whiskers=False)
        if p.gape>.1:
            x,y=B([self.NOSE_SIDE],[self.NOSE_FRONT])[0]
            shape(c,[(x-2,y+3),(x-9,y+3),(x-12,y+6),(x-8,y+6+5*p.gape),(x-3,y+5)],co.ink)
            if p.gape>.4:c.poly([(x-5,y+3),(x-8,y+3),(x-6,y+6)],'#eee4d3',None)

    def face_markings(self,c,B,yaw):
        pass

    def tail_points(self,p):
        return tail_chain(self.TAIL_ROOT,self.TAIL_LENGTHS,
            tuple(a+p.tail*(.45+.55*i/(len(self.TAIL_LENGTHS)-1))-p.tilt*.40
                  for i,a in enumerate(self.TAIL_ANGLES)))

    def draw_tail(self,c,p,yaw):
        co=self.a.coat; points=self.tail_points(p);root=points[0];at=self.body_point(p,yaw,root)
        az=math.radians(self.TAIL_AZIMUTH)
        pts=[sub(self.body_point(p,yaw,(root[0]+(x-root[0])*math.cos(az),
                (x-root[0])*math.sin(az),y)),at) for x,z,y in points]
        # Avoid degenerate normals in head-on views while retaining the
        # species' projected taper, rather than drawing a second tail.
        widths=tuple(w*(1-.18*math.sin(math.radians(yaw))) for w in self.TAIL_WIDTHS)
        outline=sweep(pts,widths);n=len(outline)//2
        a,b=outline[:n],outline[n:][::-1]
        if self.BRUSH:
            # Small fur locks lean along the tail; they do not change its
            # skeleton or interrupt the outer contour at bone joints.
            def locks(edge,other):
                result=[]
                for i,q in enumerate(edge):
                    if 5<i<n-4 and i%5 in (1,2):
                        across=sub(q,other[i]);d=math.hypot(*across)
                        if d>2.:
                            strength=(1.4 if i%5==2 else .45)*min(1.,d/9.)
                            tangent=sub(edge[min(n-1,i+2)],q)
                            q=add(q,(strength*across[0]/d+.20*tangent[0],strength*across[1]/d+.20*tangent[1]))
                    result.append(q)
                return result
            a,b=locks(a,b),locks(b,a)
            outline=a+b[::-1]
        with c.part('tail',at=at,parent='torso',key=('tail',yaw,p.tail,p.tilt)):
            c.poly(outline,co.base,None)
            self.tail_markings(c,a,b,co)
            c.line(outline+[outline[0]],co.ink,1.25)

    def tail_markings(self,c,a,b,co):
        c.poly([lerp_point(u,v,.69) for u,v in zip(a,b)]+b[::-1],co.shade,None)
        line(c,[lerp_point(u,v,.24) for u,v in zip(a[2:-3],b[2:-3])],co.light,1.1)


class FoxArt(WoodlandArt):
    HEAD_AT=(43.,0.,-20.)
    BRUSH=True
    BELLY='#e9d2b0';PAW='#3b302d';EAR='#a66c60';STOCKING='#443434'
    BODY_SIDE=((-49,-1),(-44,-20),(-28,-25),(-6,-20),(18,-26),(37,-27),(48,-16),(47,4),(32,20),(8,19),(-12,10),(-34,19),(-47,11))
    BODY_FRONT=((-19,-1),(-18,-19),(-11,-25),(0,-23),(10,-26),(19,-23),(23,-12),(23,5),(15,22),(4,24),(-8,20),(-18,17),(-23,8))
    HEAD_SIDE=((-19,-2),(-16,-13),(-7,-19),(4,-19),(14,-13),(22,-7),(34,-2),(42,3),(38,8),(22,12),(7,16),(-11,12))
    HEAD_FRONT=((-19,-3),(-16,-14),(-9,-20),(0,-22),(9,-20),(17,-14),(21,-5),(21,4),(15,11),(6,16),(-6,16),(-16,10))
    TAIL_ROOT=(-44.,0.,-2.);TAIL_LENGTHS=(24.,25.,23.,15.);TAIL_ANGLES=(-167,-163,-172,-192);TAIL_WIDTHS=(7,13,17,13,.9)
    NOSE_SIDE=(39.,3.);EYE_SIDE=(11.,-9.)
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('forage',16,85),('pounce',14,50)])
    EAR_OUTLINE=((-8,5),(-10,-7),(-8,-22),(-3,-31),(3,-25),(11,-12),(12,0),(5,6))
    EAR_INNER=((-5,0),(-6,-8),(-4,-20),(-2,-24),(4,-13),(7,-4),(3,1))

    def ear_socket(self,s):return (-8.,s*11.,-15.)

    def leg_root_height(self,leg):
        return -3. if leg.kind=='hind' else -4.

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        B=lambda a,b:blend(a,b,yaw)
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('paw',yaw,leg.kind,near)):
            self.paint_paw(c,B,leg,self.PAW if near else self.a.coat.ink)

    def gait_phase(self,p,leg):
        if p.charge:return rabbit_bound(0.,leg.kind=='fore',leg.side==1)
        return super().gait_phase(p,leg)

    def pose(self,row,i,n):
        if row=='pounce':
            t=frame_phase(i,n,False);k=math.sin(math.pi*t)**2
            return WoodlandPose(leap=k,bob=-11*k,tilt=-8*math.sin(math.tau*t),tail=12*k,nod=8*k)
        p=super().pose(row,i,n)
        if row=='run':return replace(p,bob=p.bob*.55,tilt=p.tilt*.7)
        return p

    def leg_pose(self,p,leg,yaw):
        if not isinstance(p,WoodlandPose) or not p.leap:return super().leg_pose(p,leg,yaw)
        P=projection(yaw);k=p.leap
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        offset=3. if leg.kind=='fore' else -2.
        target=(leg.x+offset+(14 if leg.kind=='fore' else -11)*k,self.a.height-6-19*k)
        pitch=-18*k if leg.kind=='fore' else 15*k
        j,a,f=articulated(root,target,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(j),Q(a),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))

    def face_markings(self,c,B,yaw):
        co=self.a.coat
        shape(c,B([(-17,3),(-9,0),(5,2),(17,0),(35,2),(39,5),(30,10),(9,16),(-8,13)],
                  [(-18,4),(-11,-1),(-6,1),(0,2),(6,1),(11,-1),(18,4),(8,16),(-8,16)]),self.BELLY)
        shape(c,B([(-12,-12),(-4,-17),(8,-16),(17,-10),(9,-7),(-2,-8)],
                  [(-13,-12),(-7,-17),(0,-19),(7,-17),(13,-12),(0,-8)]),co.light)
        for s in ((1,) if yaw<40 else (-1,1)):
            x,y=B([(13,-7)],[(s*11,-7)])[0]
            line(c,[(x-5,y-2),(x,y-3),(x+4,y)],co.shade,1.)

    def tail_markings(self,c,a,b,co):
        super().tail_markings(c,a,b,co)
        i=int((len(a)-1)*.73)
        c.poly([lerp_point(a[i-1],b[i-1],j/5) if j%2==0 else lerp_point(a[i+2],b[i+2],j/5) for j in range(6)]+b[i+2:]+a[i+2:][::-1],self.BELLY,None)


class BadgerArt(WoodlandArt):
    HEAD_AT=(42.,0.,-6.)
    BELLY='#62605c';PAW='#393738';EAR='#837d79';STOCKING='#454244'
    BODY_SIDE=((-53,-2),(-49,-23),(-32,-34),(-12,-35),(14,-30),(35,-25),(49,-15),(51,5),(35,23),(11,26),(-15,26),(-39,22),(-51,12))
    BODY_FRONT=((-26,-2),(-25,-23),(-17,-34),(-3,-36),(12,-32),(24,-24),(30,-14),(30,5),(23,23),(8,27),(-8,27),(-23,22),(-29,12))
    HEAD_SIDE=((-24,-1),(-23,-13),(-12,-21),(3,-22),(13,-16),(24,-10),(35,-5),(39,1),(35,7),(21,12),(6,17),(-16,13))
    HEAD_FRONT=((-23,-1),(-22,-14),(-13,-22),(0,-24),(13,-22),(22,-14),(24,-4),(24,5),(16,12),(7,17),(-7,17),(-17,12))
    TAIL_ROOT=(-48.,0.,0.);TAIL_LENGTHS=(13.,12.,8.);TAIL_ANGLES=(-151,-165,-179);TAIL_WIDTHS=(7,9,7,1.)
    EYE_RADIUS=2.8;EYE_SIDE=(11.,-8.);NOSE_SIDE=(36.,0.)
    EAR_OUTLINE=((-5,4),(-7,-3),(-5,-9),(0,-11),(6,-7),(6,1),(3,5))
    EAR_INNER=((-3,1),(-4,-4),(0,-7),(3,-4),(3,1))
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('dig',20,55),('forage',16,85)])

    def ear_socket(self,s):return (-13.,s*13.,-16.)

    def pose(self,row,i,n):
        if row=='dig':
            t=frame_phase(i,n,True);w=math.tau*t
            return WoodlandPose(digging=True,bob=2+1.3*math.sin(2*w),tilt=4.,nod=15+3*math.sin(2*w),feed=t,tail=6*math.sin(w))
        return super().pose(row,i,n)

    def leg_pose(self,p,leg,yaw):
        # Only dig's authored feed channel drives alternating scoops.
        if isinstance(p,WoodlandPose) and p.digging and leg.kind=='fore':
            P=projection(yaw);a=math.tau*(p.feed+(0 if leg.side==1 else .5))
            root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
            target=(leg.x+3+10*math.cos(a),self.a.height-6-max(0.,7*math.sin(a)))
            pitch=-max(0.,15*math.sin(a))
            k,j,f=articulated(root,target,leg.lengths,(2.8,7.),-1,pitch)
            Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
            return LegPose(Q(root),Q(k),Q(j),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))
        return super().leg_pose(p,leg,yaw)

    def paint_paw(self,c,B,leg,col):
        super().paint_paw(c,B,leg,col)
        if leg.kind=='fore':
            for i in range(4):
                x,y=B([(9+i*.45,1+i*1.3)],[(-5.5+i*3.5,4)])[0]
                c.poly([(x-1,y),(x+1,y),(x+3,y+4),(x+1,y+4)],'#c7bdb1',self.a.coat.ink,.6)

    def face_markings(self,c,B,yaw):
        # Eurasian badger: two dark stripes running nose -> eyes -> ears,
        # not the transverse eye mask used by the raccoon.
        pale='#e6dfce';dark='#383638'
        shape(c,B([(-22,-4),(-19,-14),(-8,-20),(4,-20),(15,-13),(26,-8),(37,0),(32,7),(19,11),(5,15),(-15,11)],
                  [(-21,-4),(-20,-14),(-12,-20),(0,-22),(12,-20),(20,-14),(22,-4),(21,5),(13,12),(0,16),(-14,12)]),pale)
        for s in ((1,) if yaw<38 else (-1,1)):
            side=[(-22,-12),(-15,-18),(-6,-13),(9,-12),(24,-7),(35,-1),(31,5),(17,3),(5,-2),(-10,-2),(-20,-6)]
            front=[(s*21,-15),(s*15,-21),(s*9,-17),(s*8,-10),(s*5,-1),(s*4,5),(s*8,8),(s*13,3),(s*16,-3),(s*20,-8),(s*23,-12)]
            if s==-1:side=[(13+x*.45,y*.85) for x,y in side]
            shape(c,B(side,front),dark)

    def body_markings(self,c,B,yaw,outline):
        co=self.a.coat
        for j in range(4):
            for k in range(5):
                x,y=B([(-36+k*17,-21+j*9)],[(-17+k*8,-22+j*9)])[0]
                line(c,[(x-3,y-2),(x,y),(x+3,y+1)],co.shade if (j+k)%2 else co.light,.75)


class SkunkArt(WoodlandArt):
    HEAD_AT=(35.,0.,-14.)
    BRUSH=True
    BELLY='#2d2c32';PAW='#302d31';EAR='#837a82'
    BODY_SIDE=((-43,-3),(-39,-24),(-23,-30),(-4,-27),(18,-25),(34,-20),(42,-9),(40,6),(27,19),(6,21),(-15,19),(-32,18),(-42,10))
    BODY_FRONT=((-20,-3),(-19,-24),(-12,-29),(0,-30),(12,-27),(21,-21),(24,-9),(23,6),(15,20),(5,22),(-6,22),(-17,18),(-22,10))
    HEAD_SIDE=((-19,-2),(-17,-13),(-8,-19),(4,-18),(14,-13),(22,-7),(29,-2),(33,3),(28,9),(15,12),(2,15),(-13,11))
    HEAD_FRONT=((-18,-2),(-16,-14),(-9,-20),(0,-21),(9,-20),(16,-14),(20,-4),(20,4),(14,10),(6,15),(-6,15),(-14,10))
    TAIL_ROOT=(-38.,0.,-1.);TAIL_LENGTHS=(16.,21.,23.,20.,12.);TAIL_ANGLES=(-150,-120,-101,-88,-66);TAIL_WIDTHS=(6,12,17,19,15,1.8);TAIL_AZIMUTH=17.
    NOSE_SIDE=(30.,3.);EYE_SIDE=(9.,-8.);EYE_RADIUS=3.0
    EAR_OUTLINE=((-5,3),(-7,-4),(-4,-10),(1,-12),(7,-8),(7,-1),(4,5))
    EAR_INNER=((-3,1),(-4,-4),(0,-8),(4,-5),(4,0))
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('threat',18,65),('forage',16,85)])

    def ear_socket(self,s):return (-10.,s*10.,-14.)

    def pose(self,row,i,n):
        if row=='threat':
            t=frame_phase(i,n,False);k=smooth_track(t,[(0,0),(.25,1),(.8,1),(1,0)])
            return MammalPose(tail=35*k,bob=1.5*k,tilt=4*k,nod=-8*k,paw=.35*k*max(0,math.sin(math.tau*3*t)),eye='narrow')
        p=super().pose(row,i,n)
        if row=='attack_side':return replace(p,tail=35*p.paw,nod=-6*p.paw,gape=0.)
        return p

    def body_markings(self,c,B,yaw,outline):
        # White dorsal bands: split on the back, join at the nape. Each
        # view is authored; the belly remains black.
        white='#ded9d1'
        shape(c,B([(-40,-14),(-33,-23),(-18,-25),(1,-23),(19,-22),(34,-17),(30,-14),(13,-17),(-7,-15),(-26,-13)],
                  [(-17,-16),(-14,-25),(-8,-27),(-4,-25),(-3,-19),(-6,-13),(-10,-10),(-13,-12),(-16,-13),(-18,-14)]),white)
        if yaw>=28:
            shape(c,B([(-33,-25),(-25,-28),(-14,-27),(0,-25),(14,-23),(27,-19),(24,-17),(8,-21),(-10,-23),(-24,-23)],
                      [(17,-16),(14,-25),(8,-27),(4,-25),(3,-19),(6,-13),(10,-10),(13,-12),(16,-13),(18,-14)]),white)

    def face_markings(self,c,B,yaw):
        shape(c,B([(-16,-13),(-8,-17),(3,-16),(14,-11),(22,-6),(16,-7),(5,-11),(-7,-12)],
                  [(-5,-17),(0,-19),(5,-17),(3,-8),(2,0),(0,4),(-2,0),(-3,-8)]),'#ddd8d0')
        shape(c,B([(-12,6),(-3,2),(10,2),(24,4),(20,10),(7,13),(-8,10)],
                  [(-11,5),(-5,0),(5,0),(11,5),(6,12),(0,14),(-6,12)]),'#444048')

    def tail_markings(self,c,a,b,co):
        # Long white plume divided by a dark central axis.
        n=len(a);i=max(1,n//8)
        c.poly(a[i:]+[lerp_point(u,v,.40) for u,v in zip(a[i:],b[i:])][::-1],'#dcd7d1',None)
        c.poly([lerp_point(u,v,.73) for u,v in zip(a[i:],b[i:])]+b[i:][::-1],'#bdb9bb',None)


class OtterArt(WoodlandArt):
    HEAD_AT=(46.,0.,-9.)
    BELLY='#c6a481';PAW='#725342';EAR='#8b6f5d'
    BODY_SIDE=((-60,-1),(-55,-17),(-37,-24),(-14,-24),(11,-22),(35,-22),(50,-13),(51,3),(37,17),(12,20),(-14,20),(-40,17),(-56,10))
    BODY_FRONT=((-22,-1),(-21,-17),(-13,-24),(0,-25),(12,-23),(22,-20),(26,-11),(26,3),(18,17),(5,21),(-7,21),(-19,17),(-24,9))
    HEAD_SIDE=((-23,-1),(-21,-13),(-12,-20),(2,-21),(13,-17),(23,-10),(33,-5),(37,2),(33,9),(19,15),(4,17),(-15,12))
    HEAD_FRONT=((-23,-1),(-21,-14),(-12,-21),(0,-23),(12,-21),(21,-14),(24,-3),(24,5),(17,13),(7,17),(-7,17),(-17,12))
    TAIL_ROOT=(-54.,0.,4.);TAIL_LENGTHS=(24.,25.,25.,20.);TAIL_ANGLES=(-171,-177,-182,-187);TAIL_WIDTHS=(12,10,8,5,2.0)
    TAIL_AZIMUTH=17.;NOSE_SIDE=(33.,0.);NOSE_FRONT=(0.,3.);EYE_SIDE=(10.,-9.);EYE_RADIUS=3.4
    EAR_OUTLINE=((-5,3),(-6,-3),(-4,-8),(1,-9),(6,-6),(6,0),(3,4))
    EAR_INNER=((-3,1),(-3,-4),(1,-6),(3,-3),(3,0))
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('swim',24,55),('forage',16,85)])

    def ear_socket(self,s):return (-13.,s*13.,-15.)

    def pose(self,row,i,n):
        if row=='swim':
            t=frame_phase(i,n,True);w=math.tau*t
            return MammalPose(phase=t,swim=1.,bob=-8+2*math.sin(w),tilt=3*math.sin(w),nod=-2*math.sin(w),tail=12*math.sin(w-.9))
        p=super().pose(row,i,n)
        if row=='death':return replace(p,bob=p.bob*.6)
        return p

    def leg_pose(self,p,leg,yaw):
        if not p.swim:return super().leg_pose(p,leg,yaw)
        P=projection(yaw);a=math.tau*(p.phase+(0. if leg.side==1 else .5))
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        # Hind feet drive the stroke; forefeet tuck and steer near chest.
        if leg.kind=='hind':local=(leg.x-6+13*math.cos(a),18+6*math.sin(a));pitch=-18+22*math.cos(a)
        else:local=(leg.x+3*math.cos(a),16+3*math.sin(a));pitch=-25+8*math.cos(a)
        target=add((p.dx,p.bob),rot(local,p.tilt))
        k,j,f=articulated(root,target,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(k),Q(j),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))

    def tail_points(self,p):
        if p.swim:
            w=math.tau*p.phase
            return tail_chain(self.TAIL_ROOT,self.TAIL_LENGTHS,tuple(a+14*math.sin(w-i*.65)-p.tilt for i,a in enumerate(self.TAIL_ANGLES)))
        return super().tail_points(p)

    def paint_paw(self,c,B,leg,col):
        # Reuse the beaver's webbed rear paw, with the otter's palette.
        from ._small_mammals import BeaverArt
        return BeaverArt.paint_paw(self,c,B,leg,col) if leg.kind=='hind' else super().paint_paw(c,B,leg,col)

    def face_markings(self,c,B,yaw):
        pale='#cdae90'
        shape(c,B([(-21,4),(-12,-1),(0,1),(12,-2),(25,-1),(35,2),(32,9),(18,15),(2,16),(-14,11)],
                  [(-21,4),(-12,-2),(-6,0),(0,-2),(6,0),(12,-2),(21,4),(13,15),(0,17),(-13,15)]),pale)
        shape(c,B([(-15,-12),(-7,-17),(5,-17),(13,-10),(4,-7),(-6,-8)],
                  [(-15,-12),(-7,-18),(0,-20),(7,-18),(15,-12),(0,-8)]),self.a.coat.light)
        for s in ((1,) if yaw<38 else (-1,1)):
            x,y=B([(23,5)],[(s*10,8)])[0]
            for j in range(3):
                c.disk((x-s*(j%2)*1.7,y+j*1.4),.65,self.a.coat.ink,None)
                line(c,[(x,y+j),(x+s*8,y+j*2-2),(x+s*15,y+j*3-4)],'#e1cdb4',.7)


FOX=Anatomy(60.,-33.,31.,13.,(28.,29.),(26.,31.),(13.,7.,3.7),(10.,6.,3.5),5.,Gait(21,.67,8.,'cosine'),Gait(35,.46,14.,'cosine'),Coat('#b96535','#df9256','#8d472e','#985333','#ba7547','#49332c'),(115,115,255,225))
BADGER=Anatomy(39.,-34.,32.,16.,(20.,18.),(19.,19.),(15.,8.,4.6),(13.,8.,4.5),7.,Gait(16,.73,5.,'cosine'),Gait(22,.55,8.,'cosine'),Coat('#88837e','#b3aea4','#67625e','#6d6964','#96918b','#393638'),(110,145,255,225))
SKUNK=Anatomy(42.,-28.,27.,13.,(21.,20.),(19.,20.),(13.,7.,4.),(9.,6.,3.7),5.,Gait(16,.69,6.,'cosine'),Gait(24,.55,10.,'cosine'),Coat('#35333c','#55515c','#26252d','#28272f','#45414c','#1f1e25'),(120,112,246,225))
OTTER=Anatomy(36.,-40.,34.,15.,(19.,18.),(17.,18.),(13.,7.,4.),(10.,6.,4.),6.,Gait(16,.72,5.,'cosine'),Gait(24,.52,8.,'cosine'),Coat('#855e45','#ac8460','#604534','#6f503d','#957254','#443127'),(108,144,260,225))
