"""Hippopotamus: a low barrel body and independent upper and lower jaws."""
from __future__ import annotations

import math

from ...authoring.rig import add, rotate_point, frame_phase
from . import _history_africa_kit as H
from . import _art_cast_kit as K
from ._heavy_quadruped import (HeavyArt, Anatomy, Coat, Pose, Gait, shape, line,
                               blend, projection, FRAME_SIZE, GROUND, SIDE_YAW)

TARGET_NAME='hippo'
BASE_METADATA=H.enemy_metadata(
    TARGET_NAME, 'Hippo', 'green_sahara', 'Quadruped', 'Large', 'Heavy', 'Walk', ['hippo','beast','charge','jaws'],
    "A hippopotamus of the lakes of the Green Sahara in the History dimension, very angry. "
    "It yawns its jaws wide as a threat, then charges a short way and bites down.",
)
COAT=Coat('#918395','#ad9dad','#766778','#716373','#948598','#4b3b49')
ANATOMY=Anatomy(55.,-48.,22.,25.,(21.5,20.5),(22.,20.),(17.5,12.,10.),(15.,12.,10.),12.4,
                Gait(19,.78,6,swing='cosine'),Gait(28,.70,9,swing='cosine'),COAT,(53,68,203,177))
PINK='#bd8f93'
PINK_L='#d3a4a5'
PINK_D='#9f707e'
GUM='#c66d7d'
THROAT='#673342'
IVORY='#f1dfba'
IVORY_D='#d0b99b'
CHOMP_FRAMES = 24
CHOMP_FRAME_MS = 85
BITE_FRAME = 10

BASE_ROWS = [(row, CHOMP_FRAMES, CHOMP_FRAME_MS) if row == 'attack_side' else (row, n, ms)
             for row, n, ms in HeavyArt.BASE_ROWS if row != 'windup']
MIRROR_OF = {f'{row}~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{row}~mirrored', n, ms) for row, n, ms in BASE_ROWS]
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) not in ('turnaround', 'attack_side')]


class HippoArt(HeavyArt):
    BASE_ROWS = BASE_ROWS
    MIRROR_OF = MIRROR_OF
    ROWS = ROWS
    TWEENS = TWEENS

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in K.LOOPS); a=math.tau*t
        if row=='idle':
            return Pose(bob=.7*math.sin(a),gape=7+3*math.sin(a),nod=1+2*math.sin(a),ear=6*math.sin(2*a),tail=8*math.sin(a),eye='shut' if i==4 else 'narrow')
        if row=='walk':
            return Pose(bob=-.8+1.1*math.cos(2*a),tilt=1.8*math.sin(2*a),nod=2*math.sin(2*a-.5),gape=5,phase=t,tail=14*math.sin(a),eye='narrow')
        if row=='notice':
            k=math.sin(math.pi*min(1.,t*1.15))
            return Pose(nod=-8*k,gape=7+69*k,eye='wide',alarm=i in (1,2))
        if row=='attack_side':
            if i < BITE_FRAME - 2:
                load = math.sin(math.pi / 2 * min(1., (i + 1) / 5))
                return Pose(dx=-5*load, bob=2*load, tilt=-3*load, nod=-9*load,
                            gape=7+70*load, paw=.4*load, ear=3*load, eye='narrow')
            if i < BITE_FRAME + 2:
                step = i - BITE_FRAME + 2
                return Pose(dx=(-1, 2, 6, 5)[step], bob=(0, -2, 3, 4)[step],
                            tilt=(-1, 1, 4, 4)[step], nod=(-7, -2, 11, 9)[step],
                            gape=(72, 46, 0, 2)[step], charge=True, phase=.26*step,
                            impact=i == BITE_FRAME, eye='narrow')
            weight = 1 - (i-BITE_FRAME-2)/(n-BITE_FRAME-3)
            return Pose(dx=4*weight, bob=4*weight, tilt=2*weight, nod=6*weight,
                        gape=7-3*weight, eye='narrow', snort=math.sin(math.pi*weight)*.68)
        if row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return Pose(dx=-5*k,bob=2*k,tilt=-3*k,nod=-12*k,gape=12+10*k,eye='shut',snort=k)
        if row=='death':
            f=min(1.,t/.72)
            return Pose(dx=-2*f,bob=22*f,tilt=-5*f,nod=8*f,gape=13*f,eye='shut',fold=f,fade=1-max(0.,t-.75)/.25)
        if row=='turnaround':return Pose(gape=3,eye='narrow')
        raise ValueError(row)

    def draw_tail(self,c,p,yaw):
        if yaw>58:return
        at=self.body_point(p,yaw,(-72,0,-12))
        with c.part('tail',at=at,degrees=p.tilt+p.tail,parent='torso',key='tail'):
            shape(c,[(1,-4),(-5,-4),(-9,3),(-10,12),(-14,16),(-13,21),(-6,19),(-5,12),(-3,4),(4,0)],COAT.shade,COAT.ink,1.25)
            line(c,[(-9,13),(-9,17),(-11,19)],'#544453',1.)

    def draw_torso(self,c,p,yaw):
        co=self.a.coat
        B=lambda s,f:blend(s,f,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            if c.cached:return
            shape(c,B([(-77,0),(-74,-21),(-58,-35),(-32,-42),(-3,-43),(19,-39),(36,-28),(44,-11),(44,9),(31,26),(8,32),(-24,33),(-53,27),(-71,15)],
                      [(-43,0),(-41,-20),(-31,-34),(-18,-40),(-3,-43),(14,-40),(31,-32),(41,-17),(44,5),(36,23),(19,33),(0,36),(-25,31),(-39,18)]),co.base,co.ink,1.7)
            shape(c,B([(-71,-14),(-58,-29),(-32,-37),(-5,-38),(17,-34),(31,-25),(12,-29),(-10,-30),(-38,-29),(-57,-22)],
                      [(-38,-14),(-29,-29),(-17,-36),(0,-38),(17,-35),(29,-27),(15,-30),(0,-30),(-17,-29),(-29,-22)]),co.light)
            shape(c,B([(-72,7),(-55,18),(-28,23),(2,22),(25,15),(40,5),(32,25),(7,30),(-25,31),(-51,26),(-66,18)],
                      [(-41,6),(-28,17),(-12,22),(12,22),(29,15),(41,6),(35,23),(17,31),(0,34),(-24,29),(-37,18)]),PINK_D)
            shape(c,B([(-60,16),(-40,22),(-15,25),(8,23),(31,16),(25,24),(4,28),(-23,29),(-44,25)],
                      [(-32,15),(-19,22),(0,25),(19,22),(32,15),(26,25),(12,29),(-12,29),(-25,25)]),PINK)
            # Skin folds curve around the limbs instead of cutting across the barrel.
            for x in (-54,25):
                s=[(x,-24),(x-7,-13),(x-6,0),(x+1,9)] if x<0 else [(x,-29),(x-6,-16),(x-4,-5),(x+4,7)]
                f=[(x*.55,-27),(x*.60,-17),(x*.61,-6),(x*.55,6)]
                line(c,B(s,f),co.shade,1.4)
                line(c,B([(u+2,v) for u,v in s],[(u+2,v) for u,v in f]),co.light,.9)
            for j in range(4):
                x=-26+j*13;y=-8+(j%2)*5
                line(c,B([(x,y),(x+3,y+3),(x+4,y+6)],[(x*.6,y),(x*.6+2,y+3),(x*.6+3,y+5)]),'#a38c9d',.8)

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        co=self.a.coat; w=self.a.foot_width*(1 if near else .88)
        col=co.base if near else co.far; light=co.light if near else co.far_light
        B=lambda s,f:blend(s,f,yaw)
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',yaw,leg.kind,near)):
            if c.cached:return
            shape(c,B([(-w*.72,-11),(-w*.25,-12),(w*.42,-10),(w*.72,-4),(w,0),(w*.8,5),(w*.35,6),(-w*.7,6),(-w,2)],
                      [(-w,-7),(-w*.52,-11),(0,-12),(w*.53,-11),(w,-5),(w*.91,4),(w*.42,6),(-w*.63,6),(-w,3)]),col,co.ink,1.25)
            shape(c,B([(-w*.68,-7),(0,-9),(w*.55,-5),(w*.65,0),(0,-1),(-w*.65,-2)],
                      [(-w*.68,-6),(-w*.32,-9),(w*.32,-9),(w*.68,-6),(w*.25,-1),(-w*.25,-1)]),light)
            for j in range(4):
                x,y=B([(w*.24+j*1.9,3.6-j*.3)], [((j-1.5)*w*.45,4.1)])[0]
                c.oval((x,y),1.9,1.6,'#bda7ad' if near else '#9b858d',co.ink,.5)

    def jaws(self, p, yaw):
        at = self.body_point(p, yaw, (30, 0, -12))
        pitch = p.tilt + p.nod
        g=p.gape*math.cos(math.radians(yaw))
        return at, g, pitch-.60*g, pitch+.40*g

    def bite_hitbox(self):
        frames = [{'poly': []} for _ in range(CHOMP_FRAMES)]
        for index in (BITE_FRAME, BITE_FRAME + 1):
            pose = self.pose('attack_side', index, CHOMP_FRAMES)
            at, _, upper, lower = self.jaws(pose, SIDE_YAW)
            frames[index]['poly'] = [
                add(at, rotate_point(point, angle))
                for point, angle in (((35, -9), upper), ((65, -9), upper),
                                     ((65, 10), lower), ((35, 9), lower))
            ]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def render(self, out_dir, **opts):
        return super().render(out_dir, attack_hitboxes={'attack_side': self.bite_hitbox()}, **opts)

    def draw_head(self,c,p,yaw):
        co=self.a.coat; P=projection(yaw)
        B=lambda s,f:blend(s,f,yaw)
        at,g,upper,lower=self.jaws(p,yaw)
        def local(pt,ang):return add(at,rotate_point(pt,ang))
        # A fixed cheek and short thick neck hide the two jaw hinges.
        with c.part('cheek',at=at,degrees=p.tilt,parent='torso',key=('cheek',yaw)):
            shape(c,B([(-22,-27),(-7,-29),(8,-22),(15,-4),(9,17),(-6,24),(-20,17),(-26,0)],
                      [(-34,-23),(-15,-31),(15,-31),(34,-23),(31,11),(15,22),(-15,22),(-31,11)]),co.base,None)
            shape(c,B([(-17,4),(-6,12),(6,10),(11,15),(-3,22),(-17,16)],
                      [(-28,8),(-12,16),(12,16),(28,8),(16,21),(-16,21)]),PINK_D)
        # The rear of the throat stretches between the two hinge frames.
        # The front remains open, with visible teeth and a negative-space gape.
        if g>5:
            top=rotate_point((24,-1),upper); bot=rotate_point((23,3),lower)
            with c.part('throat',at=at,parent='cheek',key=('throat',round(upper,3),round(lower,3))):
                shape(c,[(-5,-6),top,((top[0]+bot[0])*.47,(top[1]+bot[1])*.5),bot,(-7,7)],THROAT,co.ink,.8)
                line(c,[(-2,-3),(7,0),(-1,6)],GUM,1.1)
        # Each tooth is painted on its jaw, and follows that jaw's rotation.
        with c.part('jaw',at=at,degrees=lower,parent='head',key=('lower',yaw,g>12)):
            if not c.cached:
                shape(c,B([(-7,0),(8,-1),(25,0),(47,-1),(61,2),(64,11),(54,22),(34,26),(11,23),(-4,15)],
                          [(-34,2),(-22,-1),(0,-1),(22,-1),(34,2),(36,10),(26,22),(0,26),(-26,22),(-36,10)]),co.base,co.ink,1.7)
                shape(c,B([(1,15),(17,20),(34,22),(54,18),(60,10),(57,18),(35,24),(15,22)],
                          [(-31,10),(-18,18),(0,22),(18,18),(31,10),(26,19),(0,24),(-26,19)]),PINK)
                shape(c,B([(7,0),(29,-1),(51,-1),(61,2),(60,6),(31,5),(9,5)],
                          [(-28,2),(-13,-1),(13,-1),(28,2),(27,6),(0,7),(-27,6)]),GUM)
                if g>12:
                    for x in (19,28,37):
                        shape(c,[(x-2.3,1),(x-2,-3),(x,-5),(x+2,-3),(x+2,1)],IVORY,co.ink,.55)
                    for x,col in ((49,IVORY_D),(56,IVORY)):
                        # Curved lower canines, much larger than the molars.
                        shape(c,[(x-4,3),(x-4,-3),(x-2,-10),(x-4,-17),(x+1,-15),(x+4,-9),(x+4,1)],col,co.ink,.75)
                        line(c,[(x-2,-10),(x-1,-5),(x-1,0)],'#fff0d0',.9)
        def ear(side):
            e=P(-8,side*24,-31)
            with c.part(f'ear_{side:+d}',at=local(e,upper),degrees=upper+side*(10+p.ear),parent='head',key=('ear',side,yaw)):
                shape(c,[(-4,2),(-6,-4),(-3,-8),(2,-9),(6,-5),(4,1),(0,4)],co.base,co.ink,1.1)
                shape(c,[(-3,-1),(-3,-5),(0,-6),(3,-4),(2,0)],PINK)
                line(c,[(-3,-5),(-1,-7),(2,-7)],co.light,.9)
        ear(-1)
        with c.part('head',at=at,degrees=upper,parent='torso',key=('upper',yaw,g>12)):
            if not c.cached:
                # Low cranial shelf, raised eye sockets and a broad rounded snout.
                skull=B([(-13,-5),(-12,-21),(-5,-28),(6,-33),(15,-30),(23,-24),(39,-25),(54,-25),(64,-18),(66,-6),(59,1),(34,2),(9,1),(-5,5)],
                        [(-33,-7),(-33,-21),(-27,-30),(-17,-34),(-6,-31),(4,-28),(17,-34),(28,-30),(35,-18),(35,-5),(28,5),(0,7),(-28,5),(-36,-2)])
                shape(c,skull,co.base,None)
                line(c,skull[1:] if yaw<45 else skull+[skull[0]],co.ink,1.55)
                shape(c,B([(0,-25),(8,-29),(15,-25),(26,-20),(42,-22),(56,-21),(62,-16),(47,-15),(30,-15),(15,-18)],
                          [(-28,-24),(-19,-29),(-9,-25),(0,-20),(10,-25),(20,-29),(29,-23),(18,-19),(0,-17),(-18,-19)]),co.light)
                # Puffy muzzle with darker lip and high nostrils.
                shape(c,B([(25,-19),(43,-23),(57,-22),(63,-16),(64,-6),(58,-1),(43,-1),(29,-3)],
                          [(-31,-9),(-25,-20),(0,-24),(25,-20),(31,-9),(27,3),(0,6),(-27,3)]),'#a797a4')
                shape(c,B([(34,-6),(48,-7),(61,-9),(62,-4),(57,0),(37,0)],
                          [(-29,-4),(-15,-2),(15,-2),(29,-4),(26,3),(-26,3)]),PINK)
                line(c,B([(15,0),(34,1),(53,1),(62,-3)], [(-29,4),(-10,6),(10,6),(29,4)]),co.ink,1.4)
                for side in (-1,1):
                    if side==-1 and yaw<35:continue
                    x,y=B([(54,-20)], [(-side*16,-16)])[0]
                    c.oval((x,y),4.7,3.4,PINK_D,None,angle=-side*14)
                    c.oval((x,y-.3),3.25,1.9,co.ink,None,angle=-side*14)
                    line(c,[(x-3.4,y-2.3),(x,y-3.2),(x+3,y-2.3)],co.light,.9)
                for j in range(4):
                    x,y=B([(44+j*4,-5+(j%2)*2)], [(-14+j*9,-3+(j%2)*2)])[0]
                    c.disk((x,y),.65,co.shade,None)
                if g>12:
                    for x in (20,29,38,47):
                        shape(c,[(x-2.3,1),(x+2.3,1),(x+1.8,4),(x,5.5),(x-1.8,4)],IVORY,co.ink,.55)
                    shape(c,[(54,0),(59,0),(58,6),(56,9),(54,5)],IVORY,co.ink,.7)
        ear(1)
        for side in (-1,1):
            if side==-1 and yaw<35:continue
            x,y=B([(8,-27)], [(-side*23,-27)])[0]
            with c.part(f'eye_{side:+d}',at=local((x,y),upper),degrees=upper,parent='head',key=('eye',side,p.eye)):
                c.oval((0,0),7.5,6.2,co.base,co.ink,1.15)
                c.oval((0,-.5),5.2,4.3,co.shade,None)
                if p.eye=='shut':line(c,[(-3.4,0),(0,1),(3.4,0)],co.ink,1.3)
                else:
                    ry=3.25 if p.eye=='wide' else 2.1
                    c.oval((.3,0),3.8,ry,'#d3b578',co.ink,.7)
                    c.oval((1,0),1.65,ry*.9,'#372a37',None)
                    c.disk((-.4,-.6),.75,'#f7e8cc',None)
                    if p.eye=='narrow':line(c,[(-5,-2.7),(0,-3.3),(4.7,-1.3)],co.ink,1.8)
        if p.snort>.08:
            tip=local(B([(55,-23)],[(0,-19)])[0],upper)
            with c.part('spray',at=tip,key=('spray',round(p.snort,3))):
                for j in range(3):
                    c.oval((5+j*5*p.snort,-5-j*4*p.snort),1.5+j*.6,2.3+j*.5,(155,204,225,round(180*p.snort)),None,angle=42)
        if p.impact:
            tip=local((65,0),upper)
            with c.part('bite_cue',at=tip,key='bite_cue'):
                for j in (-1,0,1):c.line([(4,5*j),(10,8*j)],'#e8dccf',1.2)


ART=HippoArt(TARGET_NAME,ANATOMY,BASE_METADATA)
ACTOR_METADATA=ART.ACTOR_METADATA
BODY_BOX=ART.BODY_BOX
render=ART.render
_render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
