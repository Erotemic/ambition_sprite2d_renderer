"""Natural platypus using the small-mammal limbs and beaver webbed feet."""
from __future__ import annotations

import math
from dataclasses import replace

from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track
from ...authoring.surface_gait import Gait
from ._heavy_quadruped import Anatomy, Coat, LegPose, blend, projection, shape, line
from ._quadruped_contours import articulated
from ._small_mammals import BeaverArt, SmallMammalArt, MammalPose, metadata, rows

TARGET_NAME='platypus'
COAT=Coat('#80634d','#aa8c69','#5b473a','#6d5544','#977a62','#3e322b')
ANATOMY=Anatomy(34.,-33.,29.,15.,(17.,16.),(14.,16.),(12.,7.,4.),(10.,6.,4.),6.,
                Gait(12,.73,4.5,'cosine'),Gait(19,.58,7.,'cosine'),COAT,(88,119,227,199))
META=metadata(TARGET_NAME,'Platypus',['monotreme','platypus'],
              'A low-slung duck-billed monotreme with furred paddle tail and broad webbed forefeet.',('swim',))


class PlatypusArt(BeaverArt):
    HEAD_AT=(37.,0.,-9.)
    BELLY='#c8b18d'; PAW='#6a5750'
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('swim',20,55),('forage',12,100)])

    def __init__(self,name,anatomy,meta):
        super().__init__(name,anatomy,meta)
        for s in (-1,1):self.TRACK_PARENTS.pop(f'ear_{s:+d}',None)

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('swim','forage')); a=math.tau*t
        if row=='swim':
            return MammalPose(phase=t,swim=1.,bob=-9+1.2*math.sin(a),tilt=2*math.sin(a),tail=5*math.sin(a-.8),nod=2*math.cos(a))
        if row=='forage':
            return MammalPose(bob=1.,nod=21+4*math.sin(a*2),tail=4*math.sin(a))
        p=SmallMammalArt.pose(self,row,i,n)
        if row=='notice':return replace(p,rear=0.,tilt=-5*p.rear,bob=0.,nod=-12*p.rear)
        if row=='death':return replace(p,bob=p.bob*.45)
        return p

    def leg_pose(self,p,leg,yaw):
        if not p.swim:return super().leg_pose(p,leg,yaw)
        # The forefeet supply thrust in paired alternating strokes; the
        # smaller hind feet steer and do not duplicate that large sweep.
        P=projection(yaw); a=math.tau*(p.phase+(0 if leg.side==1 else .5))
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        if leg.kind=='fore':
            local=(leg.x+14*math.cos(a),16+8*math.sin(a));pitch=24*math.cos(a)-12
        else:
            local=(leg.x-9+3*math.cos(a),19+3*math.sin(a));pitch=5*math.cos(a)
        target=add((p.dx,p.bob),rot(local,p.tilt))
        knee,ankle,foot=articulated(root,target,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(knee),Q(ankle),Q(foot),Q(target),pitch*math.cos(math.radians(yaw)))

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            shape(c,B([(-51,-2),(-48,-17),(-30,-26),(-9,-28),(13,-24),(34,-17),(45,-6),(44,8),(31,19),(9,23),(-15,22),(-36,17),(-49,9)],
                      [(-26,-2),(-24,-17),(-15,-26),(-5,-28),(7,-26),(19,-18),(26,-6),(26,8),(18,19),(6,23),(-8,22),(-20,17),(-25,9)]),COAT.base,COAT.ink,1.65)
            shape(c,B([(-43,-10),(-29,-21),(-8,-23),(15,-18),(32,-13),(37,-6),(10,-7),(-15,-10),(-35,-7)],
                      [(-21,-10),(-15,-21),(-5,-23),(8,-21),(18,-13),(22,-6),(9,-7),(-8,-10),(-18,-7)]),COAT.light)
            shape(c,B([(-43,9),(-25,10),(-6,13),(16,14),(36,7),(35,15),(16,22),(-8,22),(-34,16)],
                      [(-22,9),(-12,11),(0,13),(12,11),(22,7),(18,16),(6,22),(-6,22),(-18,16)]),self.BELLY)
            for x,y in [(-35,-6),(-18,-13),(1,-9),(18,-6),(-25,5)]:
                x*=math.cos(math.radians(yaw));line(c,[(x-4,y-2),(x,y),(x+3,y+1)],COAT.shade,.85)

    def draw_tail(self,c,p,yaw):
        # Same flattened paddle topology as the beaver, but smaller and
        # fur-covered instead of scaly. Roll reveals its broad dorsal face.
        root=(-43.,0.,5.);at=self.body_point(p,yaw,root)
        pitch=math.radians(-5+p.tail-p.tilt);roll=math.radians(29.)
        def Q(x,z,thick=0.):
            dz=z*math.cos(roll)-thick*math.sin(roll);dy=z*math.sin(roll)+thick*math.cos(roll)
            xx=x*math.cos(pitch)-dy*math.sin(pitch);yy=x*math.sin(pitch)+dy*math.cos(pitch)
            return sub(self.body_point(p,yaw,(root[0]+xx,dz,root[2]+yy)),at)
        outline=[(5,-5),(-8,-7),(-20,-12),(-39,-15),(-53,-12),(-61,-6),(-63,0),(-60,8),(-49,13),(-32,15),(-17,10),(-5,6),(5,5)]
        with c.part('tail',at=at,parent='torso',key=('tail',yaw,p.tail,p.tilt)):
            shape(c,[Q(x,z,2.5) for x,z in outline],COAT.shade,COAT.ink,1.3)
            shape(c,[Q(x,z,-1.7) for x,z in outline],COAT.base,COAT.ink,1.2)
            shape(c,[Q(x,z,-2) for x,z in [(-6,-4),(-20,-9),(-37,-11),(-53,-7),(-57,-1),(-41,-3),(-21,-3)]],COAT.light)
            for x,z in [(-20,-4),(-29,2),(-38,-6),(-46,3),(-53,-3)]:
                line(c,[Q(x+3,z,-2),Q(x-1,z+1,-2),Q(x-4,z,-2)],COAT.shade,.8)

    def draw_head(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);at=self.body_point(p,yaw,self.HEAD_AT)
        with c.part('head',at=at,degrees=p.nod+p.tilt,parent='torso',key=('head',yaw,p.eye,p.gape)):
            shape(c,B([(-21,0),(-19,-13),(-8,-20),(7,-19),(18,-13),(23,-5),(22,6),(14,14),(-1,16),(-14,11)],
                      [(-22,0),(-19,-13),(-10,-20),(0,-21),(10,-20),(19,-13),(22,0),(17,11),(0,16),(-17,11)]),COAT.base,COAT.ink,1.6)
            shape(c,B([(-14,-9),(-6,-16),(7,-16),(17,-10),(7,-5),(-7,-6)], [(-16,-8),(-8,-16),(0,-18),(8,-16),(16,-8),(0,-5)]),COAT.light)
            # Small eyes sit well behind the broad flexible bill. There
            # are no external ears or duck-like nasal feather boundaries.
            
            line(c,B([(-9,-2),(-11,2),(-9,6)], [(-20,-2),(-21,2),(-19,6)]),COAT.shade,1.)
            bill='#595d5b'; bright='#858983'; dark='#424947'
            shape(c,B([(16,-7),(25,-8),(39,-6),(49,-2),(50,5),(43,9),(27,11),(17,6)],
                      [(-16,-5),(-13,-9),(13,-9),(16,-5),(22,1),(19,10),(0,14),(-19,10)]),bill,COAT.ink,1.35)
            shape(c,B([(20,-5),(28,-6),(42,-4),(47,0),(38,1),(27,0),(20,2)],
                      [(-14,-4),(0,-7),(14,-4),(18,1),(9,4),(-9,4),(-18,1)]),bright)
            line(c,B([(20,5),(31,6),(42,5),(48,4)], [(-18,6),(-8,9),(8,9),(18,6)]),dark,1.2)
            for s in ((1,) if yaw<35 else (-1,1)):
                x,y=B([(38,-3)],[(s*8,-3)])[0];c.oval((x,y),1.6,.8,dark,None)
            # Eye landmarks sit above the bill's upper edge in every view.
            for s in ((1,) if yaw<35 else (-1,1)):
                x,y=B([(8,-11)],[(s*-14,-13)])[0]
                if s==-1 and yaw<65:x=8+10*math.sin(math.radians(yaw))
                if p.eye=='shut':line(c,[(x-2.5,y),(x,y+.8),(x+2.5,y)],COAT.ink,1.05)
                else:
                    c.disk((x,y),2.8 if s==1 else 2.4,self.NOSE,COAT.ink,.7)
                    c.disk((x-.6,y-.8),.8,'#eee4d4',None)

    def paint_paw(self,c,B,leg,col):
        if leg.kind=='fore':
            # Reuse the broad five-toe beaver web, on the propulsive forelimbs.
            BeaverArt.paint_paw(self,c,B,replace(leg,kind='hind'),col)
        else:
            SmallMammalArt.paint_paw(self,c,B,leg,col)


ART=PlatypusArt(TARGET_NAME,ANATOMY,META)
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
