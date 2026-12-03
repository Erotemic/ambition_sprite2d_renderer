"""Dire wolf: robust extinct canid on the woodland contact and brush rig."""
from dataclasses import replace
import math
from ...authoring.rig import frame_phase, lerp_point
from ...authoring.surface_gait import Gait
from ._heavy_quadruped import Anatomy, Coat, shape, line, blend
from ._prehistoric_fur import fur_outline
from ._woodland_carnivores import FoxArt, wildlife_metadata
from ._small_mammals import rows

TARGET_NAME = 'dire_wolf'
COAT = Coat('#807368','#ac9d8a','#5e554f','#685d56','#958678','#37312e')
ANATOMY = Anatomy(78.,-43.,42.,19.,(39.,38.),(35.,41.),(20.,10.,5.8),(18.,9.,5.7),8.,
    Gait(28.,.68,9.,'cosine'),Gait(42.,.47,15.,'cosine'),COAT,(152,105,318,277))
META = wildlife_metadata(TARGET_NAME,'Dire Wolf',['canid','ice_age','prehistoric'],
    'A heavy-headed, deep-chested Pleistocene canid with a broad muzzle and strong jaws.',('forage','pounce','howl'))
META['body'].update(body_kind='Large',mass_class='Medium')

class DireWolfArt(FoxArt):
    FRAME_SIZE=(420,308); CENTER=210.; GROUND=277.
    HEAD_AT=(54.,0.,-34.)
    BODY_SIDE=((-66,-2),(-59,-25),(-38,-32),(-14,-28),(13,-39),(37,-49),(59,-36),(67,6),(47,32),(14,28),(-17,14),(-45,25),(-62,15))
    BODY_FRONT=((-29,-2),(-28,-26),(-17,-36),(-2,-38),(15,-44),(28,-37),(34,-21),(34,7),(23,32),(6,34),(-12,26),(-25,24),(-33,12))
    HEAD_SIDE=((-32,-3),(-29,-20),(-15,-29),(5,-29),(18,-24),(25,-15),(43,-12),(52,-6),(52,5),(32,15),(8,24),(-23,18))
    HEAD_FRONT=((-26,-4),(-25,-19),(-14,-29),(0,-30),(14,-29),(25,-19),(29,-6),(29,5),(21,18),(8,25),(-9,25),(-23,16))
    TAIL_ROOT=(-60.,0.,-10.); TAIL_LENGTHS=(23.,23.,20.,12.); TAIL_ANGLES=(153,145,136,135); TAIL_WIDTHS=(8.,11.,12.,8.,1.)
    NOSE_SIDE=(49.,-1.); NOSE_FRONT=(0.,7.); EYE_SIDE=(13.,-11.); EYE_FRONT=14.; EYE_RADIUS=3.6
    EAR_OUTLINE=((-9,5),(-11,-6),(-8,-19),(-2,-29),(5,-22),(10,-10),(11,2),(5,7))
    EAR_INNER=((-5,0),(-7,-5),(-5,-15),(-2,-22),(4,-13),(7,-3),(3,2))
    BELLY='#dfd0b5'; PAW='#665a50'; EAR='#92766d'; STOCKING=None
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('forage',16,85),('pounce',14,50),('howl',16,90)])

    def pose(self,row,i,n):
        if row=='howl':
            t=frame_phase(i,n,True); k=math.sin(math.pi*t)**2
            p=super().pose('idle',i,n)
            return replace(p,nod=-32*k,gape=.65*k,ear=-10*k,tail=4*math.sin(math.tau*t))
        p=super().pose(row,i,n)
        if row=='hit':return replace(p,bob=p.bob*.35,tilt=p.tilt*.4)
        return p

    def ear_socket(self,s):return (-15.,s*15.,-22.)

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);co=self.a.coat
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            outline=B(self.BODY_SIDE,self.BODY_FRONT)
            c.poly(fur_outline(outline,{1,2,3,4,5,6,7,8,9,11},3.1),co.base,co.ink,1.65)
            # The pale throat/ruff flares from the shoulder into the chest.
            ruff=B([(18,-32),(36,-43),(56,-31),(63,-8),(63,8),(54,26),(42,29),
                    (32,20),(24,22),(20,10),(16,14),(10,0),(20,-12)],
                   [(-25,-26),(-13,-40),(13,-40),(27,-26),(29,-9),(25,20),(14,31),
                    (6,24),(0,32),(-7,24),(-15,28),(-26,9),(-28,-10)])
            c.poly(ruff,self.BELLY,None)
            # Subtle tapered locks follow the neck into the chest.
            for j in (5,6,7,8,9,10):
                a=ruff[j]; inner=lerp_point(a,(22.,-21.) if yaw<40 else (0.,-20.),.24)
                line(c,[inner,lerp_point(inner,a,.60),lerp_point(inner,a,.88)],co.light,1.25)
            saddle=B([(-59,-15),(-47,-27),(-26,-28),(-5,-25),(20,-34),(37,-42),(54,-31),
                      (42,-22),(31,-16),(20,-20),(8,-13),(-9,-18),(-26,-11),(-43,-19)],
                     [(-25,-12),(-22,-24),(-13,-32),(0,-34),(13,-37),(24,-30),(28,-19),
                      (24,-12),(17,-13),(12,-21),(3,-16),(-8,-21),(-16,-12),(-23,-15)])
            c.poly(saddle,co.shade,None)
            shape(c,B([(-58,4),(-43,13),(-24,12),(-8,10),(8,17),(16,22),(-16,15),(-42,23),(-58,17)],
                      [(-26,4),(-17,14),(-8,18),(2,18),(13,17),(19,22),(8,30),(-10,27),(-23,20)]),self.BELLY)
            for j in (2,3,4,8,9,10,11):
                x,y=lerp_point(outline[j],(0.,0.),.29)
                line(c,[(x-6,y-2),(x-1,y+1),(x+3,y+5)],co.shade,.9)

    def paint_paw(self,c,B,leg,col):
        edge=self.a.coat.ink
        shape(c,B([(-8,-7),(-2,-10),(6,-7),(13,-3),(16,3),(12,6),(0,6),(-8,3)],
                  [(-8,-7),(-5,-10),(5,-10),(8,-5),(10,3),(6,6),(-6,6),(-10,3)]),col,edge,1.25)
        for j in range(3):
            x,y=B([(8+j*2,2+j*.6)],[((j-1)*5.2,3.5)])[0]
            line(c,[(x-1,y-2),(x,y+1)],edge,.8)

    def face_markings(self,c,B,yaw):
        co=self.a.coat
        # The heavy cheek and broad nose distinguish it from the fox.
        shape(c,B([(-22,2),(-13,-1),(0,3),(18,1),(46,0),(49,5),(39,12),(12,20),(-11,15)],
                  [(-22,3),(-15,-1),(-7,1),(0,4),(7,1),(15,-1),(22,4),(10,22),(-10,22)]),self.BELLY)
        shape(c,B([(-17,-15),(-7,-22),(7,-22),(19,-15),(30,-10),(8,-7),(-4,-10)],
                  [(-18,-15),(-10,-24),(0,-25),(10,-24),(18,-15),(8,-9),(-8,-9)]),co.shade)
        for s in ((1,) if yaw<40 else (-1,1)):
            x,y=B([(13,-11)],[(s*13,-9)])[0]
            line(c,[(x-5,y-2),(x,y-3),(x+5,y)],co.ink,1.05)

    def paint_head(self,c,B,p,yaw):
        co=self.a.coat
        shape(c,B(self.HEAD_SIDE,self.HEAD_FRONT),co.base,co.ink,1.5)
        self.face_markings(c,B,yaw)
        self.eyes(c,B,p,yaw,side=self.EYE_SIDE,front=self.EYE_FRONT,r=self.EYE_RADIUS)
        self.snout(c,B,p,yaw,self.NOSE_SIDE,self.NOSE_FRONT)

    def snout(self,c,B,p,yaw,side,front,**opts):
        co=self.a.coat;x,y=B([side],[front])[0]
        # A broad dark nasal pad, with the upper muzzle held nearly level.
        shape(c,[(x-5,y-4),(x+4,y-4),(x+5,y),(x+2,y+4),(x-3,y+3),(x-5,y)],self.NOSE,co.ink,.9)
        line(c,[(x-3,y-2),(x+1,y-2)],co.light,.8)
        # Use corresponding mouth landmarks so the gape remains readable
        # at intermediate yaw angles. The jaw is a shape on the head part.
        upper=B([(49.,3.),(39.,6.),(26.,7.),(18.,5.)],[(9.,12.),(5.,11.),(-5.,11.),(-9.,12.)])
        if p.gape>.05:
            lower=[(u,v+(3.+10.*p.gape)*f) for (u,v),f in zip(upper,(.25,1.,.76,0.))]
            shape(c,upper+lower[::-1],co.ink,co.ink,.9)
            if p.gape>.35:
                tx,ty=upper[1];c.poly([(tx-2,ty),(tx+2,ty),(tx,ty+4.5)],'#eee4d3',None)
            line(c,lower,self.BELLY,1.1)
        else:
            line(c,upper,co.ink,1.15)

    def tail_markings(self,c,a,b,co):
        # Same tapered brush, without the fox's white tip.
        from ._woodland_carnivores import WoodlandArt
        WoodlandArt.tail_markings(self,c,a,b,co)

ART=DireWolfArt(TARGET_NAME,ANATOMY,META)
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
