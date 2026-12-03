"""Dromedary on the existing ungulate family; one hump, padded toes, pace."""
from __future__ import annotations
import math
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase
from ._antelope_family import Antelope, AntelopeArt, shape, line, project, LOOPS
from ._heavy_quadruped import blend
from . import _history_africa_kit as H

TARGET_NAME='camel'
PROFILE=Antelope(TARGET_NAME,coat='#c8a174',light='#e4c49a',shade='#a27952',far='#a48566',ink='#543e30',white='#ebd4b3',
    hip=64.,shoulder=50.,rump=31.,withers=44.,belly=34.,chest_width=24.,rump_width=24.,
    neck_rise=92.,neck_reach=43.,neck_base=26.,neck_top=13.,head_length=43.,head_width=18.,ear_length=11.,mane=0.,
    leg_lengths=(48.,45.),hind_lengths=(51.,45.),cannon=29.,leg_bulk=1.25,hoof_scale=1.,tail_length=59.,
    face_markings=False,pale_belly=False,stride=21.,lift=12.,stance=.74,attack_pitch=36.,run_stride=1.52,run_lift=1.55,
    run_bob=5.,run_pitch=3.,run_stance=.56,stance_spread=.80,rounded_chest=True,frame_size=(540,420))
ACTOR_METADATA=H.enemy_metadata(TARGET_NAME,'Dromedary Camel','green_sahara','Quadruped','Large','Heavy','Walk',['animal','camelid','desert','quadruped','no_hands'],
    'A single-humped dromedary with long lashes, a cleft upper lip, broad padded feet, and a lateral pacing gait.')
ACTOR_METADATA['tags']=['animal','history','camelid']
ACTOR_METADATA['animation_bindings'].update({f'locomotion.{name}':{'animation':name,'events':[]} for name in ('run','turnaround','graze')})

class CamelArt(AntelopeArt):
    NOTICE_MARK=False
    def __init__(self):
        super().__init__(PROFILE,ACTOR_METADATA)
        self.BODY_BOX=(round(self.CENTER-83),round(self.GROUND-260),round(self.CENTER+103),round(self.GROUND+1))

    def gait_phases(self,run):
        # The fore and hind feet on one side move nearly together.
        return {'near_fore':0.,'near_hind':.05,'far_fore':.5,'far_hind':.55}

    def torso(self,c,p,yaw):
        b=self.b; B=lambda a,f:blend(a,f,yaw)
        with c.part('torso',at=p.origin,degrees=p.pitch,key=('camel_torso',yaw)):
            # The hump is part of the dorsal contour, not a sphere stuck on it.
            outline=B([(-80,-8),(-74,-26),(-52,-32),(-39,-47),(-22,-78),(-4,-89),(17,-71),(28,-49),(45,-42),(64,-33),(68,-9),(64,14),(47,34),(12,40),(-25,33),(-52,30),(-72,19)],
                      [(-29,-7),(-33,-27),(-24,-38),(-20,-52),(-14,-79),(0,-92),(14,-79),(21,-49),(28,-37),(34,-27),(35,-8),(34,14),(26,32),(8,41),(-12,39),(-28,30),(-35,16)])
            shape(c,outline,b.coat,b.ink,2.)
            shape(c,B([(-68,-17),(-49,-25),(-35,-39),(-20,-69),(-4,-80),(11,-65),(23,-43),(41,-34),(49,-27),(23,-30),(-5,-43),(-23,-29),(-47,-16)],
                      [(-26,-18),(-20,-32),(-15,-47),(-9,-70),(0,-81),(8,-69),(14,-45),(21,-32),(25,-25),(15,-21),(0,-39),(-13,-29),(-22,-21)]),b.light)
            shape(c,B([(-73,3),(-48,15),(-22,21),(10,26),(38,20),(58,5),(62,15),(46,33),(12,39),(-25,32),(-52,29),(-70,17)],
                      [(-30,3),(-22,16),(-10,24),(5,27),(20,20),(30,6),(31,16),(24,31),(8,39),(-11,37),(-27,29),(-32,16)]),b.shade)
            if yaw<60:
                co=math.cos(math.radians(yaw))
                for x,y in [(-34,-47),(-27,-60),(-13,-74),(5,-74),(15,-56),(27,-38),(-54,-20),(39,-24)]:
                    x*=co;line(c,[(x-3,y+3),(x,y-2),(x+3,y+1)],b.shade,1.05)

    def neck(self,c,p,yaw):
        b=self.b; base,head=self.head_pose(p,yaw)
        vx,vy=sub(head,base);L=math.hypot(vx,vy);a=math.degrees(math.atan2(vx,-vy)); D=b.neck_base;T=b.neck_top
        # A curved S neck, with a deeper shoulder overlap so the junction reads as
        # one continuous mass instead of a tube meeting the torso.
        def Q(x,y):return rot((x,y),a)
        with c.part('neck',at=base,parent='torso',key=('camel_neck',yaw,round(L,3),round(a,3),p.pitch)):
            back=[rot((-D-11,30),p.pitch),Q(-D-3,5),Q(-D*.93,-L*.22),Q(-T*.78,-L*.54),Q(-T*1.18,-L*.79),Q(-T,-L-5)]
            front=[Q(T,-L-5),Q(T*1.28,-L*.80),Q(T*1.18,-L*.56),Q(D*.62,-L*.24),Q(D*.86,3),rot((D*.58,34),p.pitch)]
            shape(c,back+front,b.coat)
            # Collarbone/withers bridge at the base. It sits inside the silhouette and
            # softens the visible seam where the neck emerges from the chest.
            shape(c,[rot((-D-10,28),p.pitch),rot((-D*.40,20),p.pitch),rot((D*.12,19),p.pitch),rot((D*.58,28),p.pitch),Q(D*.57,-L*.13),Q(-D*.58,-L*.14)],b.coat)
            line(c,back[1:],b.ink,1.8);line(c,front[:-1],b.ink,1.8)
            shape(c,[Q(T*.52,-L),Q(T*.88,-L*.75),Q(T*.8,-L*.52),Q(D*.56,-L*.22),Q(D*.58,2),rot((D*.33,22),p.pitch),rot((2,18),p.pitch),Q(2,-L*.24),Q(3,-L*.59)],b.shade)
            line(c,[rot((-D*.72,18),p.pitch),Q(-D*.66,-L*.10),Q(-D*.64,-L*.30),Q(-T*.42,-L*.58),Q(-T*.62,-L*.90)],b.light,2.4)
            if yaw!=90:
                for i in range(5):
                    x=-D*.5+i; y=-8-i*5
                    line(c,[Q(x-2,y+3),Q(x,y-2),Q(x+2,y+1)],b.shade,1.0)
        return head

    def head(self,c,p,at,yaw):
        b=self.b; B=lambda a,f:blend(a,f,yaw);angle=p.head_nod+p.pitch+p.nod*.18
        def A(q):return add(at,rot(q,angle))
        for s in (-1,1):
            root=project(-9,-14,s*11,yaw)
            with c.part(f'ear_{s:+d}',at=A(root),degrees=angle+s*9+p.ear,parent='head',key=('ear',yaw,s)):
                shape(c,[(-5,4),(-9,-3),(-7,-10),(-1,-14),(5,-11),(7,-4),(5,4)],b.coat,b.ink,1.3)
                shape(c,[(-4,0),(-5,-6),(-1,-10),(3,-7),(3,0)],b.shade)
        with c.part('head',at=at,degrees=angle,parent='neck',key=('camel_head',yaw,p.blink,round(p.jaw,2))):
            outline=B([(-21,1),(-18,-14),(-8,-23),(6,-22),(16,-13),(22,-5),(37,-2),(47,5),(48,13),(41,20),(27,22),(12,15),(0,15),(-13,10)],
                      [(-20,1),(-19,-14),(-10,-24),(0,-25),(10,-23),(19,-14),(20,-4),(18,5),(18,15),(11,24),(0,26),(-11,23),(-18,15),(-19,8)])
            shape(c,outline,b.coat,b.ink,1.9)
            shape(c,B([(-13,-11),(-6,-20),(5,-19),(15,-11),(22,-5),(4,-7),(-6,-4)], [(-15,-11),(-8,-21),(0,-22),(8,-21),(15,-11),(8,-5),(-8,-5)]),b.light)
            shape(c,B([(18,1),(31,-2),(44,4),(48,11),(42,19),(28,20),(17,12)], [(-16,5),(-8,0),(8,0),(16,5),(14,17),(0,24),(-14,17)]), '#d5bd99',b.ink,1.0)
            for s in ((1,) if yaw==0 else (-1,1)):
                x,y=B([(8,-9)],[(-s*13,-9)])[0]
                if p.blink:line(c,[(x-5,y),(x,y+2),(x+5,y)],b.ink,1.6)
                else:
                    c.oval((x,y),5.,3.5,'#6d523a',b.ink,1.3);c.oval((x+.5,y),3.1,2.,b.ink,None);c.disk((x-1,y-1),.85,'#fff0d2',None)
                line(c,[(x-6,y-1),(x-3,y-4),(x+3,y-3),(x+6,y-1)],b.ink,2.3)
                for k in range(3):c.line([(x-4+k*3,y-3),(x-5+k*3,y-6)],b.ink,.9)
            for s in ((1,) if yaw==0 else (-1,1)):
                x,y=B([(40,7)],[(s*8,7)])[0];c.oval((x,y),3.6,1.7,b.ink,None,angle=-20*s)
            x,y=B([(42,13)],[(0,13)])[0]
            line(c,[(x-10,y+4),(x-4,y+2),(x,y),(x+4,y+2)],b.ink,1.5)
            if yaw!=0:line(c,[(x,y-5),(x,y),(x+7,y+4)],b.ink,1.25)
            if p.jaw>.5:line(c,[(x-10,y+6),(x-2,y+6+p.jaw*.3),(x+5,y+5)],b.shade,1.1)

    def draw_foot(self,c,name,at,angle,yaw,near,fore):
        b=self.b; B=lambda a,f:blend(a,f,yaw);color=b.coat if near or yaw==90 else b.far
        with c.part(name+'_hoof',at=at,degrees=angle,parent=name+'_cannon',key=('camel_pad',yaw,near,fore)):
            shape(c,B([(-6,-9),(1,-10),(6,-4),(11,-1),(13,3),(10,5),(0,5),(-8,3)], [(-9,-8),(-5,-11),(5,-11),(9,-8),(11,0),(10,5),(0,6),(-10,5)]),color,b.ink,1.4)
            shape(c,B([(-7,1),(3,0),(12,2),(10,5),(-6,5)], [(-10,1),(0,1),(10,1),(10,5),(-10,5)]), '#79644d',b.ink,.85)
            for s in (-1,1):
                x,y=B([(9+s*2,1)],[(s*5,2)])[0];c.oval((x,y),2.2,2.1,'#a38d73',b.ink,.7)

ART=CamelArt(); FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
