"""Part-first retro aliens: two species, with interchangeable role equipment."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, direction_degrees, frame_phase, rotate_point, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

INK = '#202735'
FRAME_SIZE = (208, 208)
CX, GROUND = 104., 184.
BASE_ROWS = [
    ('idle', 12, 100), ('walk', 12, 80), ('run', 12, 55),
    ('talk', 8, 100), ('notice', 6, 80), ('crouch', 6, 80),
    ('jump', 8, 65), ('fall', 8, 80), ('land', 6, 65),
    ('windup', 8, 70), ('attack_side', 10, 55),
    ('hit', 7, 65), ('death', 12, 90), ('death_idle', 1, 200),
    ('turnaround', 5, 90),
]
ROLE_ROWS = {'mechanic': [('work', 12, 85)], 'raygunner': [('aim', 8, 70), ('shoot', 8, 55)],
             'researcher': [('scan', 12, 85)], 'psychic': [('cast', 12, 70)]}
LOOPS = {'idle', 'walk', 'run', 'talk', 'crouch', 'fall', 'death_idle', 'work', 'scan', 'aim'}


@dataclass(frozen=True)
class Anatomy:
    name: str
    skin: str
    light: str
    shade: str
    leg: tuple[float, float]
    arm: tuple[float, float]
    pelvis_height: float
    shoulder: float
    neck: float
    radius: float
    height: int


GREEN = Anatomy('little_green_man', '#82c653', '#c5e880', '#4c8b48',
                (17., 20.), (14., 15.), 42., -25., -30., 5.8, 114)
GREY = Anatomy('grey_alien', '#9daab4', '#d9e1df', '#677681',
               (26., 28.), (21., 23.), 59., -33., -38., 4., 158)


@dataclass(frozen=True)
class AlienSpec:
    name: str
    display: str
    anatomy: Anatomy
    suit: str
    suit_light: str
    trim: str
    role: str = ''


GREEN_CITIZEN = AlienSpec('little_green_man', 'Little Green Man', GREEN,
                          '#c67e38', '#f2bc63', '#e6d9ad')
MECHANIC = replace(GREEN_CITIZEN, name='green_alien_mechanic', display='Green Alien Mechanic',
                   suit='#376a73', suit_light='#71aeb0', trim='#e3b665', role='mechanic')
RAYGUNNER = replace(GREEN_CITIZEN, name='green_alien_raygunner', display='Green Alien Raygunner',
                    suit='#973d51', suit_light='#dd7d77', trim='#e9d696', role='raygunner')
GREY_CITIZEN = AlienSpec('grey_alien', 'Grey Alien', GREY, '#36434d', '#627783', '#9fc8c6')
RESEARCHER = replace(GREY_CITIZEN, name='grey_alien_researcher', display='Grey Researcher',
                     suit='#576a85', suit_light='#93a8b9', trim='#8ed2c7', role='researcher')
PSYCHIC = replace(GREY_CITIZEN, name='grey_alien_psychic', display='Grey Psychic',
                  suit='#463b61', suit_light='#83739f', trim='#d1b2ed', role='psychic')
SPECS = (GREEN_CITIZEN, MECHANIC, RAYGUNNER, GREY_CITIZEN, RESEARCHER, PSYCHIC)


def shape(c, points, color, edge=INK, w=1.5):
    c.spline_polygon(points, color, edge, w, steps=8)


def line(c, points, color, w=1.2):
    c.spline_line(points, color, w, steps=8)


class AlienArt:
    FRAME_SIZE = FRAME_SIZE
    GROUND = GROUND

    def __init__(self, spec):
        self.spec = spec
        self.a = spec.anatomy
        self.green = self.a == GREEN
        self.TARGET_NAME = spec.name
        self.BODY_BOX = (74, int(GROUND-self.a.height), 134, int(GROUND+1))
        self.base_rows = BASE_ROWS + ROLE_ROWS.get(spec.role, [])
        self.mirror_of = {r+'~mirrored': r for r, _, _ in self.base_rows if r != 'turnaround'}
        self.ROWS = self.base_rows + [(r+'~mirrored', n, ms) for r,n,ms in self.base_rows if r != 'turnaround']
        self.TWEENS = [r for r, _, _ in self.ROWS if r != 'turnaround']
        tags = ['alien', self.a.name, 'humanoid', 'western'] + ([spec.role] if spec.role else [])
        bindings = dict(default='idle', **{'locomotion.walk':'walk', 'locomotion.run':'run',
            'locomotion.turnaround':'turnaround', 'locomotion.jump':'jump', 'locomotion.fall':'fall',
            'interaction.talk':'talk', 'combat.hurt':'hit', 'combat.death':'death',
            'action.melee.primary':'attack_side'})
        if spec.role == 'raygunner':
            bindings['action.ranged.primary'] = 'shoot'
        self.ACTOR_METADATA = {
            'actor': {'character_id': spec.name, 'display_name': spec.display},
            'body': {'body_plan':'HumanoidBiped', 'body_kind':'Standard', 'mass_class':'Light',
                     'locomotion_hint':'Walk', 'traits':tags},
            'capabilities': {'traversal': {'walk':True,'jump':True}, 'interactions': {'talk':True}},
            'actions': {'default_preset':'peaceful'},
            'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':tags,
            'animation_bindings': {k:{'animation':v,'events':[]} for k,v in bindings.items()},
            'authoring_description': ('Short lime-green biped with two flexible antennae, a broad face and a retro space suit.' if self.green else
                                      'Slender silver-grey biped with an inverted pear-shaped head, large dark eyes and long fingers.') +
                                     (' Role: '+spec.role+'.' if spec.role else ''),
            'gameplay_description':'Role equipment and poses are authored. Controller and combat behavior are game-owned.',
        }

    def head(self,c,at,pitch,view,blink,mouth,phase):
        a,s=self.a,self.spec
        f,q=view=='front',view=='quarter'
        # The skull has independent yaw silhouettes and facial landmarks.
        with c.part('head',at=at,degrees=pitch,parent='torso',key=('head',view,blink,mouth)):
            if self.green:
                outline = ([(-24,-12),(-21,-26),(-10,-31),(10,-31),(23,-24),(26,-10),(21,2),(9,10),(-9,10),(-22,1)] if f else
                           [(-21,-14),(-17,-28),(-4,-32),(13,-29),(24,-18),(26,-5),(23,3),(13,10),(-7,8),(-20,0)])
                shape(c,outline,a.skin,INK,1.9)
                shape(c,[(-20,-18),(-12,-28),(4,-29),(12,-25),(-2,-22),(-15,-15)],a.light,None)
                if f:
                    c.oval((-24,-4),5,8,a.shade,INK,1.2);c.oval((24,-4),5,8,a.skin,INK,1.2)
                else:
                    c.oval((-18,-3),7,9,a.shade,INK,1.3);c.oval((-18,-3),3.6,5,a.skin,None)
                eyes=[(-10,-11,7,8),(10,-11,7,8)] if f else ([(-2,-12,6,8),(16,-11,6.8,8)] if q else [(14,-12,8.2,9)])
                for x,y,rx,ry in eyes:
                    if blink:line(c,[(x-rx,y),(x,y+1),(x+rx,y)],INK,1.6);continue
                    c.oval((x,y),rx,ry,'#f6efbc',INK,1.2)
                    c.oval((x+1.8,y+.4),rx*.49,ry*.68,'#24332f',None)
                    c.disk((x+1,y-2.1),1.8,'#ffffff',None)
                mx=0 if f else 14
                c.oval((mx+2,-1),3.3,2.4,a.shade,None)
                if mouth: c.oval((mx,4),5,2+mouth*.7,INK,None)
                else: line(c,[(mx-6,3),(mx,5),(mx+5,2)],'#385d3b',1.5)
            else:
                outline=([(-31,-25),(-29,-42),(-17,-54),(0,-58),(17,-54),(29,-42),(31,-25),(23,-10),(12,4),(0,10),(-12,4),(-23,-10)] if f else
                         [(-29,-28),(-27,-43),(-13,-55),(7,-57),(23,-48),(30,-34),(29,-20),(24,-7),(18,0),(12,9),(2,7),(-10,-2),(-24,-14)])
                shape(c,outline,a.skin,INK,1.8)
                shape(c,[(-25,-33),(-18,-46),(-3,-53),(10,-52),(16,-47),(0,-45),(-13,-40)],a.light,None)
                if f:
                    eyes=[(-15,-22,24),(15,-22,-24)]
                elif q: eyes=[(-7,-24,24),(17,-22,-17)]
                else: eyes=[(14,-23,22)]
                for x,y,d in eyes:
                    def E(p): return add((x,y),rotate_point(p,d))
                    if blink:line(c,[E((-10,0)),E((0,2)),E((10,0))],INK,1.7);continue
                    # An almond-shaped eye, tilted down toward the nose.
                    pts=[(-12,0),(-8,-5),(-1,-7),(7,-5),(12,0),(8,5),(0,7),(-8,5)]
                    shape(c,[E(p) for p in pts],'#171d2b','#28303c',1.2)
                    line(c,[E((-6,-4)),E((-1,-5)),E((4,-3))],'#657580',1.35)
                    c.disk(E((-4,-3)),1.05,'#bdcbd0',None)
                mx=0 if f else 17
                c.disk((mx-1,-6),.95,a.shade,None);c.disk((mx+2,-5),.85,a.shade,None)
                if mouth:c.oval((mx,1),3.8,1.2+mouth*.5,'#424c56',None)
                else:line(c,[(mx-4,0),(mx,1),(mx+4,0)],'#59646d',1.2)
                if s.role=='psychic':
                    # Small mineral focus set into the brow, not an eye.
                    c.poly([(mx-5,-40),(mx,-46),(mx+5,-40),(mx,-34)],s.trim,'#514565',1.1)
        if self.green:
            bases=((-12,-27),(12,-27)) if f else ((-11,-27),(8,-28))
            for k,(x,y) in enumerate(bases):
                start=add(at,rotate_point((x,y),pitch))
                d=pitch+((-17 if k==0 else 14) if f else (-26 if k==0 else 9))+6*math.sin(phase+k)
                with c.part('antenna_'+str(k),at=start,degrees=d,parent='head',key=('antenna',k)):
                    line(c,[(0,0),(-1,-8),(1,-15),(0,-21)],INK,4)
                    line(c,[(0,0),(-1,-8),(1,-15),(0,-21)],a.skin,2.6)
                    c.oval((0,-23),4.5,5.4,a.light,INK,1.2)
                    c.disk((-1,-25),1.4,'#e4f6a5',None)
            if s.role=='mechanic':
                with c.part('goggles',at=at,degrees=pitch,parent='head',key=('goggles',view)):
                    line(c,[(-20,-22),(0,-25),(20,-23)],'#42444b',4.5)
                    for x in ((-10,10) if f or q else (11,)):
                        c.oval((x,-24),8,6,'#c3a35c',INK,1.2)
                        c.oval((x,-24),5.8,4.2,'#414d58',INK,.8)
                        c.line([(x-3,-26),(x+1,-27)],'#a9dae1',1.5)

    def torso(self,c,at,pitch,view):
        s,a=self.spec,self.a
        w=17 if self.green else 12
        h=-a.neck
        with c.part('torso',at=at,degrees=pitch,key=('torso',view)):
            shape(c,[(-w,1),(-w-2,-h*.4),(-w,-h*.8),(-w*.55,-h),(w*.55,-h),(w,-h*.8),(w+2,-h*.4),(w,1),(0,6)],s.suit,INK,1.7)
            shape(c,[(-w+2,-h*.75),(-w*.5,-h+3),(w*.35,-h+3),(w*.1,-h*.7),(-w*.65,-h*.46)],s.suit_light,None)
            c.oval((0,-h+1),w*.57,4.5,a.shade,INK,1.2)
            c.oval((0,-h-1),w*.42,3,a.skin,None)
            if self.green:
                # Rounded collar, waist ring and a brass control badge.
                c.line([(-w,-7),(w,-7)],INK,5.2);c.line([(-w,-7),(w,-7)],s.trim,3.1)
                c.oval((5,-h*.63),6.2,5.6,s.trim,INK,1.1)
                c.disk((5,-h*.63),2.3,'#476b69',INK,.8)
                c.line([(-w+3,-h*.5),(-w+3,-12)],s.suit_light,1.4)
            else:
                line(c,[(-w*.7,-h*.75),(0,-h*.55),(w*.7,-h*.75)],s.trim,1.7)
                line(c,[(0,-h*.55),(0,-11)],s.suit_light,1.1)
                c.poly([(-w+1,-7),(w-1,-7),(w*.7,2),(-w*.7,2)],'#282f3f',None)
                if s.role=='researcher':
                    c.poly([(-w,-h*.74),(-w+6,-h*.52),(-w+5,1),(-w,1)],s.suit_light,INK,.8)
                    c.poly([(w,-h*.74),(w-6,-h*.52),(w-5,1),(w,1)],s.suit_light,INK,.8)
                if s.role=='psychic':
                    c.poly([(0,-h*.68),(4,-h*.53),(0,-h*.38),(-4,-h*.53)],s.trim,INK,.8)
                    line(c,[(-w+3,-8),(-w+1,1),(0,5),(w-1,1)],s.trim,1.3)
        if s.role=='mechanic':
            with c.part('tool_pack',at=add(at,rotate_point((-13,-17),pitch)),degrees=pitch,parent='torso',key=('pack',view)):
                shape(c,[(-10,-13),(3,-13),(6,-6),(6,11),(-9,11),(-12,4)],'#354650',INK,1.4)
                c.poly([(-9,-11),(-5,-11),(-5,8),(-9,8)],'#839d9a',None)
                c.line([(-7,-4),(2,-4)],s.trim,2)

    def leg(self,c,name,hip,target,near,view,foot_angle):
        s,a=self.spec,self.a
        k,ankle=two_bone_ik_points(hip,target,*a.leg,bend=(1 if view!='front' or near else -1),extension_margin=.12)
        r=a.radius
        col=s.suit if near or view=='front' else '#33424b' if not self.green else '#705747'
        limb_segment(c,name+'_thigh',hip,k,r,r*.79,col,s.suit_light,INK,parent='torso')
        limb_segment(c,name+'_shin',k,ankle,r*.79,r*.6,col,s.suit_light,INK,parent=name+'_thigh')
        with c.part(name+'_foot',at=ankle,degrees=foot_angle,parent=name+'_shin',key=('foot',near,view)):
            if self.green:
                pts=[(-6,-7),(5,-7),(7,-2),(12 if view!='front' else 7,2),(12 if view!='front' else 7,6),(-7,6),(-9,2)]
                shape(c,pts,'#43474a' if near or view=='front' else '#343b41',INK,1.5)
                line(c,[(-5,-4),(3,-4),(6,0)],s.trim,1.8)
                c.line([(-6,4),(9 if view!='front' else 6,4)],'#8b9d9b',1.1)
            else:
                shape(c,[(-4,-4),(4,-5),(6,0),(10 if view!='front' else 5,4),(7 if view!='front' else 5,6),(-5,6),(-6,1)],a.shade,INK,1.2)
                line(c,[(-1,-1),(4,1),(7 if view!='front' else 4,3)],a.light,.9)

    def equipment(self,c,at,angle,parent):
        s=self.spec
        with c.part('equipment',at=at,degrees=angle,parent=parent,key=('equipment',s.role)):
            if s.role=='raygunner':
                c.poly([(-4,1),(2,1),(4,12),(-3,13),(-6,8)],'#515366',INK,1.5)
                shape(c,[(-12,-6),(-6,-11),(9,-10),(14,-5),(25,-4),(25,3),(13,5),(8,8),(-7,7),(-12,3)],'#c6b376',INK,1.5)
                c.oval((-4,-2),5,5,'#a74857',INK,1)
                for x in (13,18,23):c.oval((x,0),2.2,6,'#708b9a',INK,1)
                c.oval((27,0),3.6,4.5,'#e7a95d',INK,1)
                c.line([(-9,-7),(7,-7)],'#f5e6ad',1.5)
            elif s.role=='mechanic':
                c.poly([(-3,-14),(3,-14),(3,15),(-3,15)],'#9ca8a6',INK,1.1)
                c.poly([(-3,-10),(-9,-16),(-8,-25),(-3,-26),(-3,-19),(3,-19),(3,-26),(8,-25),(9,-16),(3,-10)],'#b9c4b9',INK,1.2)
                c.disk((0,13),3.5,'#829390',INK,1);c.disk((0,13),1.4,INK,None)
            elif s.role=='researcher':
                shape(c,[(-8,-14),(8,-14),(10,0),(8,12),(-8,12),(-10,0)],'#374b61',INK,1.4)
                c.poly([(-6,-10),(6,-10),(6,2),(-6,2)],'#72c4bf',INK,.8)
                c.line([(-4,-6),(-1,-6),(1,-3),(4,-7)],'#def6c9',1)
                for x in (-4,0,4):c.disk((x,7),1.1,'#f0d18b',None)
                c.line([(5,-14),(9,-20)],INK,1.8);c.disk((9,-20),2,'#9ce9c9',INK,.7)

    def arm(self,c,name,shoulder,target,near,view,held,angle,spread):
        s,a=self.spec,self.a
        k,wrist=two_bone_ik_points(shoulder,target,*a.arm,bend=(-1 if view!='front' or not near else 1),extension_margin=.12)
        r=a.radius*.87
        col=s.suit if near or view=='front' else '#4c565e' if not self.green else '#745b45'
        limb_segment(c,name+'_upper',shoulder,k,r,r*.74,col,s.suit_light,INK,parent='torso')
        limb_segment(c,name+'_lower',k,wrist,r*.74,r*.55,col,s.suit_light,INK,parent=name+'_upper')
        if held:
            offset = rotate_point((0,-7),angle) if s.role=='raygunner' else (0,0)
            self.equipment(c,add(wrist,offset),angle,name+'_hand')
        hand_d=angle if held else direction_degrees(k,wrist)-90
        with c.part(name+'_hand',at=wrist,degrees=hand_d,parent=name+'_lower',key=('hand',near,held,spread,view)):
            skin=a.skin if near or view=='front' else a.shade
            if self.green or held:
                shape(c,[(-4,-3),(3,-4),(6,0),(5,5),(1,7),(-5,4),(-6,0)],skin,INK,1.25)
                c.line([(1,1),(4,2)],a.shade,1)
            else:
                # Three long digits and a separate thumb.
                shape(c,[(-3,-3),(3,-3),(4,2),(3,6),(-3,6),(-4,2)],skin,INK,1.05)
                for j in (-1,0,1):
                    x=j*2.5;dx=j*(3.5 if spread else 1.5)
                    c.line([(x,3),(x+dx,8),(x+dx,12-abs(j)*2)],INK,2.9)
                    c.line([(x,3),(x+dx,8),(x+dx,12-abs(j)*2)],skin,1.8)
                c.line([(-3,1),(-6,6)],INK,2.8);c.line([(-3,1),(-6,6)],skin,1.7)
        if spread and s.role=='psychic':
            with c.part(name+'_focus',at=add(wrist,(11 if view!='front' else (11 if near else -11),2)),parent=name+'_hand',key='focus'):
                c.oval((0,0),6,6,'#4e3d75','#cab2f0',1.1)
                c.poly([(0,-4),(4,0),(0,4),(-4,0)],'#ece0ff',None)

    def scene(self,row,i,n,view='side',opposite=False):
        t=frame_phase(i,n,row in LOOPS);phase=math.tau*t
        a,s=self.a,self.spec
        f,q=view=='front',view=='quarter'
        moving=row in ('walk','run');speed=1. if row=='walk' else 1.5
        bob=1.05*math.sin(phase);pitch=1.4*math.sin(phase);head_pitch=0.;crouch=0.;death=0.;strike=0.;gesture=0.;mouth=0
        if moving: bob=-2.2*abs(math.sin(phase));pitch=4*speed
        elif row=='talk':gesture=max(0.,math.sin(phase));mouth=int(2*max(0.,math.sin(phase*2)))
        elif row=='notice':head_pitch=-10*math.sin(math.pi*t);gesture=math.sin(math.pi*t)
        elif row=='crouch':crouch=.85;pitch=10
        elif row=='windup':strike=-smooth_track(t,[(0,0),(1,1)]);pitch=-8*abs(strike)
        elif row=='attack_side':strike=smooth_track(t,[(0,-1),(.2,-.75),(.43,1),(.57,1),(.82,.18),(1,0)]);pitch=13*strike
        elif row=='jump':crouch=.12;pitch=-8;bob=-7
        elif row=='fall':pitch=7;bob=-3
        elif row=='land':crouch=math.sin(math.pi*t);pitch=9*crouch
        elif row=='hit':pitch=-22*math.sin(math.pi*t);mouth=2
        elif row in ('death','death_idle'):
            death=1. if row=='death_idle' else smooth_track(t,[(0,0),(1,1)]);pitch=-88*death
        elif row in ('aim','shoot','scan','work','cast'):
            gesture=1. if row=='aim' else math.sin(math.pi*t) if row in ('cast','shoot') else .65+.35*math.sin(phase)
            pitch=(-6*gesture if row in ('aim','shoot','cast') else 4*gesture)
        root=(CX+6*max(0,strike),GROUND-a.pelvis_height+bob+10*crouch+30*death)
        def B(p):return add(root,rotate_point(p,pitch))
        c=PartScene(self,subpixel=True)
        hips=[(-8,0),(8,0)] if f else [(5,0),(-5,0)] if q else [(-4,0),(1,0)]
        feet=[-11,11] if f else [7,-7] if q else [5,-4]
        shoulders=[(-14,a.shoulder),(14,a.shoulder)] if f else [(10,a.shoulder),(-9,a.shoulder)] if q else [(4,a.shoulder),(-5,a.shoulder)]
        if not self.green:shoulders=[(x*.8,y) for x,y in shoulders]
        def leg(j):
            near=bool(j);name='right_leg' if near!=opposite else 'left_leg'
            x=feet[j];lift=0.;angle=0.;depth=0 if f or near else -4
            if moving:x,lift,angle=sample_step(t+(.5 if (near!=opposite) else 0),x,(10 if self.green else 14)*speed,9*speed,stance=.62)
            if row in ('jump','fall'):x+=11 if near else -10;lift=20 if near else 14;angle=12 if near else -9
            if strike>0:x+=8*strike if near else -5*strike
            if death:x-=22*death if near else 10*death;angle=-45*death
            self.leg(c,name,B(hips[j]),(CX+x,GROUND-7+depth-lift),near,view,angle)
        def arm(j):
            near=bool(j);physical=near!=opposite;name='right_arm' if physical else 'left_arm'
            held=physical and s.role in ('raygunner','mechanic','researcher')
            x=(21 if near else -21) if f else (5 if near else 17)
            y=-1 if self.green else 2
            if moving and not held:x+=10*speed*math.sin(phase+(0 if physical else math.pi));y-=3*abs(math.sin(phase))
            if held:x=18 if f else 22;y=-13 if self.green else -16
            if row in ('talk','notice'):x+=7*gesture if not f or near else -7*gesture;y-=10*gesture
            if row in ('windup','attack_side') and physical:x+=22*strike;y=-12-8*max(0,strike)
            if row in ('aim','shoot','scan','work','cast') and (physical or s.role=='psychic'):
                x+=(11*gesture if not f or near else -11*gesture);y-=18*gesture
            if row in ('jump','fall'):y-=12;x+=7 if not f or near else -7
            angle=(-20 if s.role=='raygunner' else -12 if s.role=='researcher' else -25)
            if row in ('aim','shoot') and s.role=='raygunner':angle=-8-14*math.sin(math.pi*t) if row=='shoot' else 0
            if row=='work':angle=-24+45*math.sin(phase)
            if death:y=0;angle=-65*death
            self.arm(c,name,B(shoulders[j]),B((x,y)),near,view,held,angle,row=='cast' and gesture>.12)
        # Place the far limbs first and the near limbs last. The part names
        # follow the physical limbs when the view reverses.
        leg(0);arm(0);self.torso(c,root,pitch,view);leg(1);arm(1)
        head_at=B((0 if f else 3,a.neck-3))
        blink=row=='idle' and i==n-2
        self.head(c,head_at,pitch*.55+head_pitch,view,blink,mouth,phase)
        return c

    def pose(self,row,i,n,view='side',opposite=False):
        return self.scene(row,i,n,view,opposite).finish(ground_lock=row in ('death','death_idle'))

    def render_frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.pose('idle',0,12,view,opposite=i<2)
            return reflect(self,im) if i<2 else im
        base=self.mirror_of.get(row,row)
        im=self.pose(base,i,n,opposite=row in self.mirror_of)
        return reflect(self,im) if row in self.mirror_of else im

    def render(self,out_dir,**opts):
        from ...authoring.sheet_build import build_sheet
        from ...authoring.part_flipbook import publish_rig_flipbook
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
                        out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,
                        actor_metadata=self.ACTOR_METADATA,
                        body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
                        animation_key_map={r:r for r,_,_ in self.base_rows},mirror_of=self.mirror_of,
                        pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,out_dir,
                                   tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


ART = {spec.name: AlienArt(spec) for spec in SPECS}
TARGETS = {name:{'render':art.render,'actor_metadata':art.ACTOR_METADATA} for name,art in ART.items()}
