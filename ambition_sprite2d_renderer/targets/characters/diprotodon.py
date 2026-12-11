"""Diprotodon: a high-shouldered, heavy-footed Sahul marsupial."""
from __future__ import annotations

import math

from ...authoring.rig import add, rotate_point, frame_phase
from . import _history_americas_kit as A
from . import _art_cast_kit as K
from ._heavy_quadruped import (HeavyArt, Anatomy, Coat, Pose, Gait, shape, line,
                               blend, projection, FRAME_SIZE, GROUND, SIDE_YAW)

TARGET_NAME = 'diprotodon'
BASE_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Diprotodon', 'sahul', 'Quadruped', 'Large', 'Heavy', 'Walk', ['marsupial', 'wombat', 'shove'],
    "The giant wombat relative of the History dimension's Sahul, as big as a hippo, in coarse brown fur. It rocks back with "
    "its head low, then rushes forward and butts you with its great head.",
)
COAT=Coat('#987052','#b99770','#75543f','#70513e','#99775a','#49362d')
ANATOMY=Anatomy(69.,-49.,31.,23.,(32.,27.),(31.,28.),(18.,12.,8.),(15.5,11.,8.5),11.8,
                Gait(24,.76,8,swing='cosine'),Gait(34,.68,12,swing='cosine'),COAT,(48,55,208,177))
MUZZLE='#d2b18b'
MUZZLE_D='#a58161'
NOSE='#5d4a43'
NOSE_L='#8e7568'
CLAW='#d9c8a8'
SHOVE_FRAMES = 23
SHOVE_FRAME_MS = 80
SHOVE_CONTACT = range(10, 13)

BASE_ROWS = [(row, SHOVE_FRAMES, SHOVE_FRAME_MS) if row == 'attack_side' else (row, n, ms)
             for row, n, ms in HeavyArt.BASE_ROWS if row != 'windup']
MIRROR_OF = {f'{row}~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{row}~mirrored', n, ms) for row, n, ms in BASE_ROWS]
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) not in ('turnaround', 'attack_side')]


class DiprotodonArt(HeavyArt):
    BASE_ROWS = BASE_ROWS
    MIRROR_OF = MIRROR_OF
    ROWS = ROWS
    TWEENS = TWEENS

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in K.LOOPS); a=math.tau*t
        if row=='idle':
            return Pose(bob=.7*math.sin(a),nod=7+4*math.sin(a),ear=5*math.sin(2*a),eye='shut' if i==4 else 'open')
        if row=='walk':
            return Pose(bob=-1.3+1.3*math.cos(2*a),tilt=1.5*math.sin(2*a),nod=7+3*math.sin(2*a-.5),phase=t)
        if row=='notice':
            k=math.sin(math.pi*min(1.,t*1.25))
            return Pose(nod=7-19*k,tilt=-2*k,eye='wide',snort=k,alarm=i in (1,2))
        if row=='attack_side':
            if i < SHOVE_CONTACT.start-2:
                weight = math.sin(math.pi/2*min(1.,(i+1)/5))
                return Pose(dx=-5*weight,bob=3*weight,tilt=-3*weight,nod=7+19*weight,
                            eye='narrow',snort=.8*math.sin(math.pi*(i+1)/9))
            if i < SHOVE_CONTACT.stop:
                step = i-SHOVE_CONTACT.start+2
                return Pose(dx=(-2,1,5,7,6)[step],bob=(2,4,7,9,9)[step],
                            tilt=(-1,2,4,4,2)[step],nod=(24,32,41,40,35)[step],
                            charge=True,phase=.18*step,eye='narrow',impact=i==SHOVE_CONTACT.start)
            weight = 1-(i-SHOVE_CONTACT.stop)/(n-SHOVE_CONTACT.stop-1)
            rebound = math.sin(math.pi*weight)
            return Pose(dx=5*weight,bob=8*weight,tilt=2*weight,nod=7+24*weight-24*rebound,
                        eye='narrow',snort=.72*rebound)
        if row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return Pose(dx=-5*k,bob=2*k,tilt=-3*k,nod=-16*k,eye='shut',snort=.7*k)
        if row=='death':
            f=min(1.,t/.72)
            return Pose(dx=-3*f,bob=32*f,tilt=2*f,nod=13*f,eye='shut',fold=f,fade=1-max(0.,t-.75)/.25)
        if row=='turnaround':return Pose(nod=5)
        raise ValueError(row)

    def draw_tail(self,c,p,yaw):
        if yaw>58:return
        at=self.body_point(p,yaw,(-74,0,4))
        with c.part('tail',at=at,degrees=p.tilt,key='tail',parent='torso'):
            shape(c,[(-1,-7),(-7,-6),(-9,-2),(-7,4),(-1,5),(4,0)],COAT.shade,COAT.ink,1.1)
            line(c,[(-7,-4),(-4,-5),(-1,-4)],COAT.light,.9)

    def draw_torso(self,c,p,yaw):
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            if c.cached:return
            def B(s,f):return blend(s,f,yaw)
            # Raised withers, a sloping back, a short neck and deep hindquarters.
            body=B([(-79,-1),(-76,-21),(-61,-34),(-37,-42),(-9,-46),(16,-51),(37,-45),(48,-28),(55,-5),(45,23),(26,35),(-12,34),(-46,31),(-71,19)],
                   [(-40,1),(-39,-23),(-30,-39),(-19,-48),(-5,-50),(10,-50),(24,-45),(36,-29),(41,-3),(37,22),(21,34),(0,37),(-22,33),(-36,20)])
            shape(c,body,COAT.base,COAT.ink,1.8)
            shape(c,B([(-73,5),(-56,21),(-24,26),(8,25),(34,15),(50,0),(43,21),(25,33),(-11,32),(-43,29),(-65,17)],
                      [(-37,3),(-28,17),(-13,24),(10,25),(29,16),(38,3),(35,20),(20,32),(0,35),(-21,31),(-33,18)]),COAT.shade)
            shape(c,B([(-73,-13),(-59,-30),(-34,-38),(-8,-42),(16,-47),(33,-41),(43,-31),(21,-36),(1,-33),(-28,-29),(-50,-21)],
                      [(-34,-20),(-26,-35),(-16,-44),(-4,-46),(11,-46),(23,-40),(32,-29),(18,-35),(0,-35),(-15,-32),(-28,-25)]),COAT.light)
            # Break the highlights into short tapered tufts rather than stripes.
            for j in range(8):
                x=-61+j*13; y=-18+4*math.sin(j*1.9)
                u=B([(x,y),(x-3,y+6),(x-7,y+9)],[(x*.48,y),(x*.48-1,y+6),(x*.48-3,y+8)])
                line(c,u,'#896249',1.)
                if j%2==0:
                    line(c,[(u[0][0]+3,u[0][1]+3),(u[1][0]+3,u[1][1]+3)],'#b18b66',.9)
            for j in range(4):
                x=-31+j*15; y=12+2*math.sin(j*2)
                line(c,B([(x,y),(x-3,y+5)],[(x*.52,y),(x*.52-1,y+5)]),'#846048',.9)
            # The shoulder fur extends into the head attachment.
            shape(c,B([(24,-37),(38,-36),(48,-24),(48,-7),(36,1),(27,-13),(32,-22)],
                      [(11,-39),(28,-34),(36,-23),(37,-7),(25,0),(13,-13),(17,-27)]),'#b68b64')

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        co=self.a.coat; w=self.a.foot_width*(1 if near else .9)
        col=co.base if near else co.far; light=co.light if near else co.far_light
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',yaw,leg.kind,near)):
            if c.cached:return
            B=lambda s,f:blend(s,f,yaw)
            shape(c,B([(-8,-10),(-3,-12),(5,-10),(8,-5),(w+1,0),(w,4),(5,6),(-5,6),(-10,2)],
                      [(-w,-5),(-w*.65,-11),(0,-12),(w*.65,-11),(w,-5),(w,3),(w*.50,6),(-w*.50,6),(-w,3)]),col,co.ink,1.1)
            shape(c,B([(-6,-7),(-1,-9),(5,-7),(7,-2),(2,-1),(-4,-2)],
                      [(-w*.7,-4),(-w*.38,-8),(w*.38,-8),(w*.70,-4),(w*.25,0),(-w*.25,0)]),light)
            for j in range(4):
                x,y=B([(6+j*1.5,-1+j*1.45)], [((j-1.5)*w*.46,4)])[0]
                c.oval((x,y),2.0,1.2,CLAW,co.ink,.55,angle=18 if yaw<45 else 80)

    def head_frame(self,p,yaw):
        return self.body_point(p,yaw,(38,0,-17)), p.nod+p.tilt

    def shove_hitbox(self):
        frames = [{'poly': []} for _ in range(SHOVE_FRAMES)]
        for i in SHOVE_CONTACT:
            p = self.pose('attack_side', i, SHOVE_FRAMES)
            at, angle = self.head_frame(p, SIDE_YAW)
            frames[i]['poly'] = [add(at, rotate_point(point, angle)) for point in
                                 ((31,-13),(43,-11),(48,-3),(48,9),(37,14),(31,9))]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def render(self, out_dir, **opts):
        return super().render(out_dir, attack_hitboxes={'attack_side': self.shove_hitbox()}, **opts)

    def draw_head(self,c,p,yaw):
        co=self.a.coat; P=projection(yaw)
        at,angle=self.head_frame(p,yaw)
        B=lambda s,f:blend(s,f,yaw)
        def loc(v):return add(at,rotate_point(v,angle))
        def ear(side):
            e=P(-5,side*19,-27)
            with c.part(f'ear_{side:+d}',at=loc(e),degrees=angle+side*(8+p.ear),parent='head',key=('ear',side,yaw)):
                shape(c,[(-7,1),(-7,-6),(-2,-10),(4,-9),(8,-4),(6,3),(0,6)],co.base,co.ink,1.3)
                shape(c,[(-3,0),(-3,-5),(0,-7),(4,-5),(4,0),(0,3)],'#80604e')
                line(c,[(-5,-3),(-3,-7),(1,-8)],co.light,1.)
        ear(-1)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',yaw)):
            if not c.cached:
                # A long, downward-sloping skull, not the short bear muzzle.
                skull=B([(-24,-4),(-18,-21),(-6,-31),(10,-31),(24,-24),(35,-15),(44,-5),(45,9),(36,20),(20,26),(1,25),(-17,17)],
                        [(-31,-3),(-28,-19),(-18,-30),(-5,-33),(11,-31),(24,-24),(31,-9),(32,8),(24,23),(9,29),(-10,29),(-25,20)])
                shape(c,skull,co.base,None)
                # Keep the neck open to the body in side view.
                line(c,skull[2:11] if yaw<45 else skull+[skull[0]],co.ink,1.55)
                shape(c,B([(-16,-14),(-5,-27),(9,-27),(22,-21),(17,-15),(6,-15),(-5,-7)],
                          [(-23,-16),(-13,-27),(0,-29),(15,-26),(22,-15),(0,-18),(-14,-13)]),co.light)
                shape(c,B([(-12,6),(5,15),(21,17),(39,11),(35,21),(19,25),(1,24),(-14,16)],
                          [(-27,5),(-15,17),(0,20),(26,7),(23,22),(8,27),(-10,27),(-23,18)]),co.shade)
                # Broad pale cheeks and fleshy muzzle. The nose widens toward front.
                shape(c,B([(10,-11),(23,-13),(36,-9),(44,1),(43,12),(31,19),(16,15),(7,5)],
                          [(-26,1),(-20,-13),(-4,-18),(14,-14),(26,0),(23,15),(0,21),(-23,15)]),MUZZLE)
                shape(c,B([(14,-8),(27,-10),(36,-5),(37,0),(25,1),(15,5)],
                          [(-20,-3),(-12,-11),(0,-13),(12,-11),(19,-4),(0,-6)]),'#e3c29a')
                shape(c,B([(36,-12),(42,-9),(47,-2),(47,7),(43,12),(36,9),(33,0)],
                          [(-21,-6),(-12,-12),(12,-12),(21,-6),(18,6),(0,11),(-18,6)]),NOSE,co.ink,1.)
                shape(c,B([(36,-8),(41,-7),(45,-2),(43,1),(37,-1)],
                          [(-16,-5),(-8,-9),(10,-8),(15,-3),(0,-3)]),NOSE_L)
                for side in (-1,1):
                    if side==-1 and yaw<36:continue
                    # Place the nostrils on the blended nose surface.
                    x,y=B([(43,3)], [(-side*10,0)])[0]
                    c.oval((x,y),2.7,1.65,co.ink,None,angle=-side*17)
                line(c,B([(40,13),(34,16),(26,17),(20,15)], [(-18,15),(-8,17),(8,17),(18,15)]),co.ink,1.25)
                for j in range(3):
                    line(c,B([(2+j*4,7+j*2),(0+j*4,10+j*2)], [(-19+j*3,10+j*2),(-21+j*3,13+j*2)]),MUZZLE_D,.9)
        ear(1)
        for side in (-1,1):
            if side==-1 and yaw<36:continue
            x,y=B([(17,-14)], [(-side*19,-14)])[0]
            with c.part(f'eye_{side:+d}',at=loc((x,y)),degrees=angle,parent='head',key=('eye',p.eye,side)):
                c.oval((0,0),4.3,3.5,co.shade,None)
                if p.eye=='shut':line(c,[(-3,0),(0,.7),(3,0)],co.ink,1.15)
                else:
                    ry={'open':2.5,'wide':3.1,'narrow':1.6}[p.eye]
                    c.oval((0,0),3.3,ry,'#392c28',None)
                    c.disk((.8,-.8),.85,'#f2dfc4',None)
                    if p.eye=='narrow':line(c,[(-4,-2.8),(0,-2.8),(3.8,-1)],co.ink,1.3)
        if p.snort>.08:
            tip=loc(B([(47,4)],[(0,10)])[0])
            with c.part('huff',at=tip,key=('huff',round(p.snort,3))):
                for j in range(3):
                    c.oval((5+j*4*p.snort,-1+j*1.5),2+j*1.1,1.4+j*.65,(239,224,204,round(125*p.snort)),None)


ART=DiprotodonArt(TARGET_NAME,ANATOMY,BASE_METADATA)
ACTOR_METADATA=ART.ACTOR_METADATA
BODY_BOX=ART.BODY_BOX
render=ART.render
_render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
