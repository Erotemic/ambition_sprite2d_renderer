"""Part-first retro aliens: two anatomical families and interchangeable roles.

Greens have broad cheekbones, flexible antennae and fitted retro pressure
suits. Greys have a long cranium, swept black eyes and an elongated organic
body. Their shared gait, IK and equipment attachments publish reusable parts.
Role equipment does not assign a faction or gameplay capability.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring.common_draw import cartoon
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, direction_degrees, frame_phase, rotate_point, smooth_track, two_bone_ik_spatial, yaw_camera
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

INK = '#202735'
FRAME_SIZE = (240, 224)
CX, GROUND = 120., 196.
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


GREEN = Anatomy('little_green_man', '#76b84d', '#c6e89a', '#427747',
                (19., 22.), (17., 18.), 46., -28., -34., 6.6, 149)
GREY = Anatomy('grey_alien', '#a5b1b5', '#e0e6da', '#677e88',
               (28., 29.), (23., 25.), 62., -35., -42., 5.1, 174)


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
                          '#b76a36', '#e9ad63', '#e6d9ad')
MECHANIC = replace(GREEN_CITIZEN, name='green_alien_mechanic', display='Green Alien Mechanic',
                   suit='#376a73', suit_light='#71aeb0', trim='#e3b665', role='mechanic')
RAYGUNNER = replace(GREEN_CITIZEN, name='green_alien_raygunner', display='Green Alien Raygunner',
                    suit='#973d51', suit_light='#dd7d77', trim='#e9d696', role='raygunner')
GREY_CITIZEN = AlienSpec('grey_alien', 'Grey Alien', GREY, '#485f68', '#94a7a7', '#b0d6d0')
RESEARCHER = replace(GREY_CITIZEN, name='grey_alien_researcher', display='Grey Researcher',
                     suit='#576a85', suit_light='#93a8b9', trim='#8ed2c7', role='researcher')
PSYCHIC = replace(GREY_CITIZEN, name='grey_alien_psychic', display='Grey Psychic',
                  suit='#463b61', suit_light='#83739f', trim='#d1b2ed', role='psychic')
SPECS = (GREEN_CITIZEN, MECHANIC, RAYGUNNER, GREY_CITIZEN, RESEARCHER, PSYCHIC)


def blend(a, b, t):
    """A small palette interpolation for local material shading."""
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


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
        self.BODY_BOX = (int(CX-32), int(GROUND-self.a.height), int(CX+32), int(GROUND+1))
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
        # Independent skull/eye geometry for the three viewing directions.
        with c.part('head',at=at,degrees=pitch,parent='torso',key=('head_v2',view,blink,mouth)):
            if self.green:
                if f:
                    outline=[(-25,-11),(-24,-23),(-16,-32),(-2,-35),(14,-32),(23,-24),(25,-11),(23,0),(15,8),(0,12),(-15,8),(-23,0)]
                    shadow=[(-25,-11),(-21,-7),(-15,-2),(-8,3),(0,5),(9,3),(17,-2),(22,-8),(25,-11),(23,0),(15,8),(0,12),(-15,8),(-23,0)]
                    light=[(-20,-21),(-14,-30),(-2,-33),(12,-30),(16,-25),(5,-26),(-8,-24),(-16,-18)]
                    eyes=[(-11,-13,8.4,6.4,10),(11,-13,8.4,6.4,-10)]
                    mx=0
                elif q:
                    outline=[(-25,-10),(-24,-24),(-13,-33),(1,-35),(15,-30),(24,-21),(28,-8),(25,-1),(19,4),(15,10),(4,12),(-11,8),(-22,1)]
                    shadow=[(-25,-10),(-21,-4),(-12,3),(0,7),(15,6),(23,0),(28,-8),(25,-1),(19,4),(15,10),(4,12),(-11,8),(-22,1)]
                    light=[(-21,-20),(-13,-30),(1,-33),(12,-28),(4,-26),(-7,-25),(-17,-18)]
                    eyes=[(-1,-14,8.3,6.5,8),(19,-13,5.9,6.1,-10)]
                    mx=12
                else:
                    outline=[(-25,-11),(-24,-24),(-13,-33),(1,-35),(14,-31),(22,-23),(25,-15),(26,-7),(31,-2),(28,2),(23,3),(19,9),(9,12),(-6,9),(-19,2)]
                    shadow=[(-25,-11),(-20,-4),(-11,2),(0,5),(13,6),(23,3),(28,2),(23,3),(19,9),(9,12),(-6,9),(-19,2)]
                    light=[(-21,-20),(-13,-30),(1,-33),(12,-29),(15,-24),(0,-26),(-11,-22),(-18,-15)]
                    eyes=[(13,-13,10,7,5)]
                    mx=20
                # A broad cheek/jaw, layered skin shading and distinct ears.
                shape(c,outline,a.skin,INK,1.8)
                shape(c,shadow,a.shade,None)
                shape(c,light,a.light,None)
                line(c,[(-15,-29),(-7,-32),(1,-32)],'#e6f3b5',1.2)
                ear_x=-24 if f else -20
                c.oval((ear_x,-3),5.5,8.2,a.shade,INK,1.35,12)
                c.oval((ear_x,-3),3.6,5.4,'#9ace6b','#395d3d',.85,12)
                line(c,[(ear_x-1,-7),(ear_x-2,-4),(ear_x,-1)],a.light,1.15)
                if f:
                    c.oval((24,-3),5.5,8.2,a.skin,INK,1.35,-12)
                    c.oval((24,-3),3.2,5.3,a.shade,None)
                for x,y,rx,ry,d in eyes:
                    if s.role=='raygunner':ry*=.88
                    elif s.role=='mechanic':ry*=.94
                    def E(p):return add((x,y),rotate_point(p,d))
                    def S(pts,col,edge=None,w=1.):shape(c,[E(p) for p in pts],col,edge,w)
                    # Mounded brow, soft sockets, oversized but non-circular eyes.
                    S([(-rx-2,-2),(-rx*.6,-ry-2),(0,-ry-2.7),(rx*.72,-ry-1),(rx+1,0),(rx*.55,ry+1),(-rx*.6,ry+1)],'#518b46')
                    if blink:
                        line(c,[E((-rx,-.5)),E((0,1.6)),E((rx,-1))],INK,1.55)
                        continue
                    S([(-rx,-.8),(-rx*.68,-ry*.78),(0,-ry),(rx*.67,-ry*.72),(rx,0),(rx*.62,ry*.72),(0,ry),(-rx*.72,ry*.64)],'#f6edcf',INK,1.1)
                    c.oval(E((1.7,.3)),rx*.44,ry*.83,'#b08a40','#383b2d',.8,d)
                    c.oval(E((2.1,.45)),rx*.26,ry*.57,'#24322b',None,angle=d)
                    c.disk(E((.7,-2.2)),1.6,'#fffbe7',None)
                    c.disk(E((3.3,2.5)),.7,'#e4d8ab',None)
                    line(c,[E((-rx-1,-2)),E((-rx*.6,-ry-1.3)),E((0,-ry-2)),E((rx*.73,-ry-.6))],'#304f34',1.25)
                # Small snub nose, raised cheek pads and an expressive grin.
                if f or q:
                    shape(c,[(mx-4,-6),(mx-3,-1),(mx-5,1),(mx,3),(mx+4,1),(mx+2,-2)],a.shade,None)
                    c.oval((mx-1,-1.6),2.6,2.8,'#a1d171',None)
                c.disk((mx+2,1),1.05,'#37553a',None)
                if mouth:
                    shape(c,[(mx-7,3),(mx,3),(mx+6,2),(mx+4,5+mouth),(mx,7+mouth),(mx-5,6)],'#354435',INK,.8)
                    c.poly([(mx-4,3.6),(mx+4,3.1),(mx+3,4.5),(mx-3,4.8)],'#f3e9c6',None)
                    if mouth>1:c.oval((mx,7),3.1,1.3,'#b88668',None)
                else:
                    line(c,[(mx-8,3),(mx-4,4.2),(mx+1,4.2),(mx+6,1.8 if s.role=='raygunner' else 3)],'#315337',1.4)
                    line(c,[(mx-3,8),(mx+2,8)],'#b4d686',.95)
                for x in ((-18,18) if f else (-12,)):
                    c.disk((x,0),1.25,'#578e47',None)
                    c.disk((x+3,1.8),.7,'#578e47',None)
            else:
                if f:
                    outline=[(-31,-26),(-30,-43),(-20,-55),(-5,-60),(9,-59),(24,-52),(31,-39),(31,-25),(24,-12),(15,0),(8,10),(0,13),(-8,10),(-15,0),(-24,-12)]
                    shadow=[(-30,-29),(-26,-18),(-14,-11),(-9,1),(0,8),(9,1),(14,-11),(26,-18),(31,-29),(24,-12),(15,0),(8,10),(0,13),(-8,10),(-15,0),(-24,-12)]
                    eyes=[(-15,-23,26,13.1,8.5),(15,-23,-26,13.1,8.5)]
                    mx=0
                elif q:
                    outline=[(-31,-26),(-31,-43),(-20,-56),(-6,-60),(12,-57),(26,-46),(31,-30),(27,-15),(23,-5),(17,6),(9,13),(0,11),(-14,2),(-25,-12)]
                    shadow=[(-31,-28),(-26,-17),(-13,-9),(-4,2),(7,9),(17,6),(23,-5),(27,-15),(31,-30),(27,-15),(23,-5),(17,6),(9,13),(0,11),(-14,2),(-25,-12)]
                    eyes=[(-6,-23,24,13.4,8.7),(19,-23,-28,8.0,7.7)]
                    mx=14
                else:
                    outline=[(-32,-27),(-32,-43),(-22,-55),(-7,-60),(10,-57),(25,-47),(30,-34),(29,-21),(25,-12),(24,-6),(26,-2),(23,1),(20,8),(12,13),(3,10),(-11,1),(-24,-12)]
                    shadow=[(-32,-27),(-27,-17),(-13,-11),(-4,-1),(8,8),(20,8),(24,-2),(23,1),(20,8),(12,13),(3,10),(-11,1),(-24,-12)]
                    eyes=[(14,-23,24,15,9.2)]
                    mx=22
                # Cooler reflected light and warm pale highlights give the
                # cranium volume without breaking the archetypal silhouette.
                shape(c,outline,a.skin,INK,1.8)
                shape(c,shadow,a.shade,None)
                shape(c,[(-26,-33),(-24,-44),(-15,-53),(-3,-57),(12,-54),(20,-48),(9,-48),(-3,-45),(-16,-39),(-23,-29)],'#c9d4ce',None)
                line(c,[(-23,-43),(-15,-51),(-5,-55),(6,-55)],a.light,1.9)
                line(c,[(-29,-29),(-26,-20),(-20,-15)],'#83939a',.8)
                for x,y,d,rx,ry in eyes:
                    def E(p):return add((x,y),rotate_point(p,d))
                    def S(pts,col,edge=None,w=1.):shape(c,[E(p) for p in pts],col,edge,w)
                    # Sloping upper orbit and raised lower lid, dark glassy eye.
                    S([(-rx-2,0),(-rx*.65,-ry-3),(0,-ry-2),(rx*.8,-ry*.7),(rx+1.6,1),(rx*.4,ry+2),(-rx*.65,ry*.8)],'#7d9397')
                    if blink:
                        line(c,[E((-rx,0)),E((0,1)),E((rx,-1))],'#42545b',1.6)
                        continue
                    S([(-rx,-.2),(-rx*.72,-ry*.66),(-rx*.1,-ry),(rx*.67,-ry*.64),(rx,0),(rx*.7,ry*.63),(0,ry),(-rx*.74,ry*.6)],'#17212a','#35414c',1.0)
                    S([(-rx*.76,-ry*.45),(-rx*.25,-ry*.82),(rx*.28,-ry*.78),(rx*.66,-ry*.25),(rx*.06,-ry*.39),(-rx*.42,-ry*.17)],'#344b58')
                    line(c,[E((-rx*.56,-ry*.42)),E((-rx*.22,-ry*.59)),E((rx*.16,-ry*.55))],'#8fabb0',1.1)
                    c.disk(E((-rx*.4,-ry*.39)),1.2,'#e2f0e8',None)
                    line(c,[E((-rx*.78,ry*.28)),E((0,ry*.94)),E((rx*.64,ry*.54))],'#cad5cb',.85)
                # Narrow jaw, tiny paired nostrils and understated mouth.
                if f or q:
                    shape(c,[(mx-2,-14),(mx-4,-4),(mx-1,-1),(mx+3,-3),(mx+1,-10)],'#91a5a5',None)
                c.disk((mx-2,-3),.9,'#3e555f',None);c.disk((mx+2,-3),.8,'#3e555f',None)
                if mouth:c.oval((mx,3),4.4,1.1+mouth*.65,'#405159',None)
                else:line(c,[(mx-4,3),(mx,3.6),(mx+4,3)],'#526770',1.1)
                line(c,[(mx-4,7),(mx,8),(mx+3,7)],'#c4d1cd',.75)
                if s.role=='psychic':
                    # Mineral focus cradled in a thin forehead implant.
                    x=0 if f else 11 if q else 15
                    shape(c,[(x,-49),(x+6,-42),(x+4,-35),(x,-32),(x-4,-35),(x-6,-42)],'#5f5574',INK,1.1)
                    c.poly([(x,-47),(x+4,-41),(x,-35),(x-4,-41)],'#b6a6e1','#53456e',.8)
                    c.poly([(x,-47),(x,-41),(x-4,-41)],'#f0e3ff',None)
                    c.line([(x-7,-40),(x-11,-37)],'#849ba2',.9)
        if self.green:
            # Two organic antenna stalks, with separate flexible motion.
            bases=((-13,-30),(13,-30)) if f else ((-11,-30),(9,-31))
            for k,(x,y) in enumerate(bases):
                start=add(at,rotate_point((x,y),pitch))
                d=pitch+((-18 if k==0 else 17) if f else (-28 if k==0 else 8))+6*math.sin(phase+k)
                with c.part('antenna_'+str(k),at=start,degrees=d,parent='head',key=('antenna_v2',k)):
                    shape(c,[(-3,2),(-3,-7),(-1,-12),(-2,-20),(0,-22),(2,-20),(2,-13),(0,-7),(3,1)],a.shade,INK,1.)
                    line(c,[(-1,0),(-1,-7),(0,-13),(0,-20)],'#a6d573',1.5)
                    shape(c,[(-4,-21),(-4,-26),(-1,-29),(3,-28),(5,-24),(3,-20),(-1,-19)],a.skin,INK,1.2)
                    c.oval((-1,-25),2.2,2.6,a.light,None)
            if s.role=='mechanic':
                with c.part('goggles',at=at,degrees=pitch,parent='head',key=('goggles_v2',view)):
                    line(c,[(-24,-22),(-9,-27),(10,-27),(24,-23)],'#293b41',4.5)
                    line(c,[(-22,-23),(-9,-28),(10,-28)],'#758479',1.1)
                    for x in ((-11,11) if f else (-3,16) if q else (9,)):
                        c.oval((x,-28),9,7.2,'#665546',INK,1.3)
                        c.oval((x,-29),7.5,5.7,'#d6b675','#635743',1.)
                        c.oval((x,-29),5.9,4.4,'#31505e','#32434b',1.)
                        line(c,[(x-4,-30),(x-1,-32),(x+2,-32)],'#b0dce0',1.4)
                        c.disk((x+3,-27),.9,'#75b8c2',None)

    def torso(self,c,at,pitch,view):
        s,a=self.spec,self.a
        f,q=view=='front',view=='quarter'
        h=-a.neck
        dark=blend(s.suit,INK,.43)
        if self.green:
            w=18 if f or q else 15
            off=0 if f else 5
        else:
            w=14 if f or q else 11.5
            off=0 if f else 3.5
        # The backpack goes behind the pressure suit, not over its chest.
        if s.role=='mechanic':
            with c.part('tool_pack',at=add(at,rotate_point((-w+1,-h*.62),pitch)),degrees=pitch,parent='torso',key=('pack_v2',view)):
                shape(c,[(-12,-12),(-6,-16),(5,-14),(7,-9),(7,13),(1,17),(-11,14),(-14,5)],'#304b51',INK,1.5)
                shape(c,[(-12,-10),(-8,-13),(-4,-12),(-5,12),(-10,11)],'#79948d',None)
                c.poly([(-11,-4),(5,-4),(5,7),(-11,7)],'#58746e',INK,.9)
                c.line([(-10,-1),(4,-1)],s.trim,1.5)
                c.disk((-8,9),2,'#d6b778',INK,.9)
                c.poly([(-7,-19),(-1,-19),(-1,-12),(-7,-12)],'#b6c3b7',INK,.9)
        if s.role=='researcher':
            # Short split clinical coat, its tails distinct from the suit.
            with c.part('coat_tail',at=at,degrees=pitch,parent='torso',key=('coat_tail',view)):
                shape(c,[(-w,-18),(-w-2,-5),(-w-3,15),(-3,13),(1,0),(5,13),(w+2,12),(w-1,-9),(w,-18)],'#6f858b',INK,1.15)
                shape(c,[(-w+1,-9),(-w-1,12),(-5,10),(-5,-5)],'#bbc9c5',None)
                line(c,[(-w-1,10),(-5,10)],'#d9ded2',.95)
        if s.role=='psychic':
            with c.part('mantle',at=at,degrees=pitch,parent='torso',key=('mantle',view)):
                shape(c,[(-w-3,-h+9),(-w*.5,-h+2),(0,-h+4),(w*.5,-h+2),(w+3,-h+9),(w+2,-h+18),(0,-h+15),(-w-2,-h+18)],'#685580',INK,1.1)
                line(c,[(-w-2,-h+9),(-w*.6,-h+4),(0,-h+7),(w*.6,-h+4),(w+2,-h+9)],s.trim,1.15)
        with c.part('torso',at=at,degrees=pitch,key=('torso_v2',view)):
            if self.green:
                # Slightly bulbous pressure suit, inset panels and a round
                # collar ring. Side view is narrower than frontal view.
                shape(c,[(-w,1),(-w-1,-h*.45),(-w,-h*.79),(-w*.68,-h+1),(0,-h-1),(w*.68,-h+1),(w,-h*.79),(w+1,-h*.42),(w,1),(0,6)],dark,INK,1.7)
                shape(c,[(-w+2,-7),(-w,-h*.65),(-w*.62,-h+3),(w*.58,-h+3),(w-1,-h*.66),(w-2,-9),(w*.48,-4),(-w*.65,-4)],s.suit,None)
                shape(c,[(-w+2,-h*.67),(-w*.6,-h+4),(-1,-h+4),(off-2,-h*.66),(-w*.57,-h*.48),(-w*.66,-10)],s.suit_light,None)
                line(c,[(-w+1,-h*.76),(-w*.65,-h+3),(-2,-h+2)],blend(s.suit_light,'#fff3d7',.35),1.25)
                c.oval((off*.3,-h),w*.66,5.1,'#353e43',INK,1.3)
                c.oval((off*.3,-h-1),w*.52,3.9,s.trim,INK,.9)
                c.oval((off*.3,-h-1.5),w*.37,2.5,a.shade,None)
                # Ribbed waist and a small buckle.
                shape(c,[(-w-1,-9),(0,-7),(w+1,-9),(w+1,-2),(0,1),(-w-1,-2)],'#3b484b',INK,1.)
                line(c,[(-w,-6),(0,-4),(w,-6)],s.trim,2.4)
                c.poly([(off-3,-7),(off+4,-7),(off+4,-1),(off-3,-1)],'#b9a674',INK,.9)
                c.poly([(off-1,-5),(off+2,-5),(off+2,-3),(off-1,-3)],'#526a64',None)
                if s.role=='mechanic':
                    # Patch pockets on an actual work suit.
                    c.poly([(off-8,-24),(off+3,-24),(off+3,-13),(off-8,-13)],'#396169','#263b42',1.)
                    c.line([(off-8,-23),(off+3,-23)],'#a8bbb1',1.15)
                    c.poly([(off-6,-27),(off-3,-27),(off-3,-17),(off-6,-17)],'#d4b775',INK,.65)
                    c.line([(off+7,-26),(off+9,-10)],s.trim,1.6)
                else:
                    # Brushed brass control-panel housing; lit inset and screws.
                    c.oval((off,-h*.62),7.6,7.2,'#554b42',INK,1.1)
                    c.oval((off,-h*.63),6.2,5.9,s.trim,INK,.85)
                    c.oval((off,-h*.63),3.9,3.8,'#244c51','#675e4e',.8)
                    c.oval((off-.6,-h*.64),2.1,2.6,'#83d7bb',None)
                    c.disk((off-1.4,-h*.65),.8,'#f1ffe7',None)
                    c.disk((off-5,-h*.62),.7,INK,None)
                    c.disk((off+5,-h*.62),.7,INK,None)
                if s.role=='raygunner':
                    c.poly([(-w,-h*.8),(-w*.55,-h+2),(w*.1,-h+3),(w*.1,-h*.74),(-w*.5,-h*.67)],'#d1b87a',INK,.9)
                    line(c,[(-w*.78,-h*.77),(-w*.48,-h*.83),(w*.05,-h*.79)],'#f2dd9c',1.)
            else:
                # Long, narrow body with an organic ribcage and a tapered
                # waist, rather than a rectangular tunic. Close fitting suit.
                shape(c,[(-w+2,3),(-w*.77,-10),(-w*.73,-17),(-w-1,-27),(-w-1,-h+8),(-w*.48,-h+2),(0,-h-1),(w*.48,-h+2),(w+1,-h+8),(w,-27),(w*.73,-17),(w*.77,-10),(w-2,3),(0,7)],dark,INK,1.6)
                shape(c,[(-w+2,-h+10),(-w*.45,-h+3),(w*.44,-h+3),(w-2,-h+10),(w*.72,-25),(w*.42,-17),(w*.55,-9),(w*.65,0),(0,3),(-w*.65,0),(-w*.55,-9),(-w*.42,-17),(-w*.72,-25)],s.suit,None)
                shape(c,[(-w+2,-h+10),(-w*.4,-h+5),(off-2,-h+6),(off-4,-28),(-w*.45,-24),(-w*.7,-29)],s.suit_light,None)
                # Exposed slender neck and fitted shoulder bands.
                shape(c,[(-4,-h-8),(-4,-h+3),(0,-h+6),(5,-h+3),(4,-h-8)],a.skin,INK,1.15)
                line(c,[(-2,-h-6),(-2,-h+1)],a.light,1.1)
                line(c,[(-w*.82,-h+9),(-w*.4,-h+4),(off,-h+8),(w*.4,-h+4),(w*.82,-h+9)],s.trim,1.6)
                for k in range(3):
                    y=-27+k*4
                    line(c,[(-w*.67,y-2),(off-2,y),(off+3,y)],blend(s.suit_light,INK,.18),.85)
                shape(c,[(-w*.57,-12),(off,-9),(w*.58,-12),(w*.72,0),(0,5),(-w*.72,0)],'#34434d',None)
                line(c,[(-w*.55,-10),(off,-7),(w*.55,-10)],s.trim,1.4)
                if s.role=='researcher':
                    # Two longer overlapping panels evoke a clinical coat,
                    # while maintaining separate leg and arm motion.
                    for sign in (-1,1):
                        shape(c,[(sign*w,-h+10),(sign*(w-4),-h+5),(sign*5,-24),(sign*7,-12),(sign*10,4),(sign*w,5),(sign*w,-15)],s.suit_light,INK,.85)
                        line(c,[(sign*(w-3),-h+10),(sign*6,-24),(sign*8,-9)],'#e3e6dc',.8)
                    c.poly([(off+3,-28),(off+8,-28),(off+8,-22),(off+3,-22)],'#42646b',INK,.7)
                    c.line([(off+4,-26),(off+7,-26)],'#a0e4d8',.9)
                elif s.role=='psychic':
                    shape(c,[(off,-33),(off+5,-26),(off,-19),(off-5,-26)],'#302b48',INK,1.)
                    c.poly([(off,-31),(off+3,-26),(off,-21),(off-3,-26)],s.trim,None)
                    line(c,[(-w*.8,-h+8),(-w*.6,-28),(off,-18),(w*.6,-28),(w*.8,-h+8)],'#b5a1da',1.1)

    def segment(self,c,name,p,q,r0,r1,near,parent,kind):
        s,a=self.spec,self.a
        col=s.suit if near else blend(s.suit,INK,.30)
        light=s.suit_light if near else blend(s.suit_light,col,.48)
        if not self.green and kind=='lower' and s.role!='researcher':
            col=a.skin if near else blend(a.skin,a.shade,.50)
            light=a.light if near else blend(a.light,a.shade,.52)
        dark=blend(col,INK,.48)
        def markings(c,left,right,L):
            # Fill a shaded longitudinal band inside the curved limb, then
            # use its authored local length to attach a shaped inset panel.
            def cross(j,u):
                return ((1-u)*left[j][0]+u*right[j][0],(1-u)*left[j][1]+u*right[j][1])
            c.poly([cross(j,.62) for j in range(1,len(left)-1)]+right[-2:0:-1],dark,None)
            c.line([cross(j,.19) for j in range(3,len(left)-3)],light,1.0)
            if self.green:
                # Padded pressure-suit seams around elbow and knee.
                j=len(left)-3
                c.line([cross(j,.05),cross(j,.5),cross(j,.95)],dark,1.4)
                if kind in ('shin','lower'):
                    for u in (.13,.28):
                        y=L*u
                        c.line([(-r1*.63,y),(0,y+1),(r1*.62,y)],s.trim,.9)
                elif kind=='upper':
                    c.oval((0,L*.2),r0*.64,max(2.0,L*.16),light,dark,.85)
            elif kind=='lower' and s.role!='researcher':
                # Upper section is a fitted sleeve; the lower section is
                # exposed grey skin. Follow the actual segment contour.
                j=5
                c.poly(left[:j+1]+right[j::-1],s.suit,None)
                c.line([cross(j,.03),cross(j,.5),cross(j,.97)],s.trim,1.)
                c.line([cross(j,.27) for j in range(6,len(left)-2)],light,.9)
            elif kind in ('lower','shin'):
                c.line([cross(j,.47) for j in range(4,len(left)-3)],blend(light,a.light,.35),.85)
        return limb_segment(c,name,p,q,r0,r1,col,light,INK,parent=parent,
                            markings=markings,mark_key=('alien_v2',kind,near))

    def leg(self,c,name,hip,k,ankle,near,view,foot_angle):
        s,a=self.spec,self.a
        r=a.radius
        self.segment(c,name+'_thigh',hip,k,r,r*.78,near or view=='front','torso','thigh')
        self.segment(c,name+'_shin',k,ankle,r*.78,r*.63,near or view=='front',name+'_thigh','shin')
        with c.part(name+'_foot',at=ankle,degrees=foot_angle,parent=name+'_shin',key=('foot_v2',near,view)):
            toe=8 if view=='front' else 13
            if self.green:
                # Rounded, substantial pressure boot with separate sole and
                # articulated ankle cuff; shape wraps the foot on turns.
                shape(c,[(-7,-10),(5,-10),(7,-6),(8,-1),(toe,1),(toe+1,5),(toe-1,7),(-7,7),(-9,4),(-8,-2)],'#485354' if near or view=='front' else '#364448',INK,1.5)
                shape(c,[(-7,-8),(5,-8),(6,-4),(3,-2),(-5,-3)],'#86938a',None)
                c.line([(-6,-7),(5,-7)],s.trim,1.7)
                shape(c,[(0,0),(toe-3,0),(toe,2),(toe,4),(4,3)],'#7b8b85',None)
                c.poly([(-8,4),(toe+1,4),(toe,7),(-8,7)],'#27383e',INK,.8)
                c.line([(-5,4),(toe-1,4)],'#a6b3a4',1.)
                for x in range(-5,int(toe),4):c.line([(x,6),(x+1,7)],'#77837e',.75)
            else:
                toe=6 if view=='front' else 11
                shape(c,[(-5,-7),(4,-7),(5,-2),(toe,1),(toe+1,4),(toe-1,6),(-5,6),(-7,2)],'#566c75',INK,1.2)
                shape(c,[(-4,-5),(3,-5),(4,-1),(toe,1),(toe-1,3),(0,1)],'#a7b7b7',None)
                line(c,[(-5,3),(toe,4)],'#344c55',1.25)
                c.line([(-3,-5),(3,-5)],s.trim,.95)

    def equipment(self,c,at,angle,parent):
        s=self.spec
        with c.part('equipment',at=at,degrees=angle,parent=parent,key=('equipment_v2',s.role)):
            if s.role=='raygunner':
                # Retro raygun: sculpted receiver, ribbed emitter, grip and
                # trigger guard. The actual grip remains at the hand pivot.
                shape(c,[(-6,1),(3,1),(6,12),(1,15),(-5,14),(-8,8)],'#3d5158',INK,1.3)
                c.line([(-4,6),(1,6)],'#819c95',1.)
                c.line([(-3,9),(2,9)],'#819c95',1.)
                shape(c,[(-12,-7),(-7,-12),(5,-13),(13,-8),(15,-5),(25,-5),(29,-2),(29,2),(24,5),(14,5),(8,9),(-6,9),(-12,4)],'#b7a37c',INK,1.6)
                shape(c,[(-10,-7),(-5,-10),(5,-11),(11,-7),(4,-5),(-7,-4)],'#f2d8a1',None)
                shape(c,[(-10,1),(-3,5),(8,5),(14,2),(14,5),(8,8),(-6,8),(-10,4)],'#6b6253',None)
                c.oval((-5,-1),5.5,5.5,'#5e4147',INK,.9)
                c.oval((-5,-1),3.8,3.8,'#c16b58','#8a514b',.7)
                c.disk((-6,-2),1.2,'#ffbe81',None)
                c.line([(10,0),(29,0)],'#46636e',4.2)
                for x in (14,19,24):
                    c.oval((x,0),2.5,6.5,'#607b85',INK,1.)
                    c.line([(x-1,-4),(x-1,1)],'#c3d5cd',1.)
                c.oval((29,0),4.2,4.8,'#c7a15d',INK,1.1)
                c.oval((30,0),2.2,2.9,'#f2e4a2','#6b6a50',.8)
                line(c,[(4,7),(7,11),(4,13),(0,12)],INK,1.5)
            elif s.role=='mechanic':
                shape(c,[(-3,-15),(3,-15),(3,13),(5,16),(2,19),(-3,19),(-5,16),(-3,12)],'#a0ada9',INK,1.1)
                c.line([(-1,-12),(-1,10)],'#d5dfd2',1.1)
                c.poly([(-3,-10),(-9,-16),(-8,-25),(-3,-27),(-3,-19),(3,-19),(3,-27),(8,-25),(9,-16),(3,-10)],'#bfc9bf',INK,1.3)
                c.line([(-6,-24),(-7,-16),(-3,-13)],'#f0f0d7',1.1)
                c.disk((0,15),3.3,'#829390',INK,.9);c.disk((0,15),1.45,INK,None)
                c.poly([(-3,2),(3,2),(3,10),(-3,10)],'#a57b49',INK,.8)
            elif s.role=='researcher':
                shape(c,[(-9,-16),(5,-17),(10,-12),(11,8),(7,15),(-7,15),(-10,9),(-11,-10)],'#344751',INK,1.5)
                c.poly([(-8,-13),(5,-14),(8,-11),(8,3),(-8,3)],'#738c91',INK,.9)
                c.poly([(-6,-11),(5,-12),(6,0),(-6,0)],'#203b48','#536e78',.8)
                c.line([(-5,-5),(-2,-6),(0,-3),(3,-9),(5,-7)],'#b8f3ce',1.1)
                c.line([(-5,-1),(5,-1)],'#4d827b',.7)
                for x in (-4,0,4):c.disk((x,7),1.3,'#c1be85',INK,.6)
                c.poly([(-4,10),(5,10),(5,12),(-4,12)],'#78969b',None)
                c.line([(5,-16),(8,-22)],'#9aa7a5',2.)
                c.disk((8,-22),2.2,'#9ce9c9',INK,.85)

    def arm(self,c,name,shoulder,k,wrist,near,view,held,angle,spread):
        s,a=self.spec,self.a
        r=a.radius*.94
        bright=near or view=='front'
        self.segment(c,name+'_upper',shoulder,k,r,r*.72,bright,'torso','upper')
        self.segment(c,name+'_lower',k,wrist,r*.72,r*.60,bright,name+'_upper','lower')
        # Tapered wrist cuffs are attached to the solved hand, not to a
        # world-axis approximation of its forearm.
        hand_d=angle if held else direction_degrees(k,wrist)-90
        with c.part(name+'_cuff',at=wrist,degrees=direction_degrees(k,wrist)-90,parent=name+'_lower',key=('cuff_v2',bright)):
            c.poly([(-r*.7,-5),(r*.7,-5),(r*.66,-.2),(-r*.66,-.2)],'#48585b',INK,1.)
            c.line([(-r*.59,-4),(r*.59,-4)],s.trim,1.3)
        if held:
            offset = rotate_point((0,-7),angle) if s.role=='raygunner' else (0,0)
            self.equipment(c,add(wrist,offset),angle,name+'_hand')
        with c.part(name+'_hand',at=wrist,degrees=hand_d,parent=name+'_lower',key=('hand_v2',near,held,spread,view)):
            skin=a.skin if bright else blend(a.skin,a.shade,.56)
            if self.green or held:
                # Three rounded digits curl over the equipment grip.
                shape(c,[(-4,-3),(3,-3),(5,-1),(6,2),(4,5),(1,8),(-4,6),(-6,2)],skin,INK,1.2)
                shape(c,[(-4,-2),(-1,-2),(2,0),(1,3),(-3,3)],a.light,None)
                line(c,[(1,1),(4,2),(4,4)],a.shade,.95)
                line(c,[(-1,5),(2,6)],a.shade,.85)
            else:
                shape(c,[(-3,-3),(3,-3),(4,2),(3,6),(-3,6),(-4,2)],skin,INK,1.1)
                # Four distinct narrow digits with knuckles and tapered tips.
                for j in (-1,0,1):
                    x=j*2.5;dx=j*(4.7 if spread else 2.2)
                    tip=(x+dx+(1 if j==1 else 0),15-abs(j)*2)
                    path=[(x,3),(x+dx*.6,8),tip]
                    line(c,path,INK,3.0);line(c,path,skin,1.8)
                    c.disk(tip,.8,a.light,None)
                line(c,[(-3,1),(-6,4),(-7.3,7)],INK,2.9)
                line(c,[(-3,1),(-6,4),(-7.3,7)],skin,1.65)
                line(c,[(-2,-1),(-1,2)],a.light,.85)
        if spread and s.role=='psychic':
            with c.part(name+'_focus',at=add(wrist,(13 if view!='front' else (13 if near else -13),2)),parent=name+'_hand',key='focus_v2'):
                c.oval((0,0),8,8,'#42365f','#b8a1e6',1.1)
                c.oval((0,0),5.5,5.5,'#7564a2','#e0cafa',.9)
                c.poly([(0,-4),(4,0),(0,4),(-4,0)],'#f3e6ff',None)
                c.line([(-8,-2),(-7,-5),(-3,-7)],'#e0d1ff',.9)

    def scene(self,row,i,n,view='side',opposite=False):
        t=frame_phase(i,n,row in LOOPS);phase=math.tau*t
        a,s=self.a,self.spec
        f,q=view=='front',view=='quarter'
        moving=row in ('walk','run');speed=1. if row=='walk' else 1.5
        bob=1.05*math.sin(phase);pitch=1.4*math.sin(phase);head_pitch=0.;crouch=0.;death=0.;strike=0.;gesture=0.;mouth=0
        if moving: bob=2.6+1.0*math.cos(2*phase);pitch=6*speed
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
        # Pose the same physical limbs in three dimensions, then project.
        # Lateral, down, forward coordinates. Positive yaw shows the right
        # side of the actor; the mirrored row swaps physical identities.
        yaw=0 if f else 38 if q else 72
        center=CX+6*max(0,strike)*math.sin(math.radians(yaw))
        project,depth=yaw_camera(yaw,center,depth_to_y=.13)
        yroot=GROUND-a.pelvis_height+bob+10*crouch+30*death
        if moving:yroot+=1.4*speed
        # Rotate the torso in its local forward/down plane. A frontal view
        # must not show sideways lean for a forward pitch.
        angle=math.radians(pitch);co,si=math.cos(angle),math.sin(angle)
        screen_pitch=pitch*math.sin(math.radians(yaw))
        def B(p):
            lat,y,fw=p
            return lat,yroot+y*co+fw*si,fw*co-y*si
        c=PartScene(self,subpixel=True)
        c.contour = cartoon(INK)
        limbs=[]
        for side in (1,-1):
            # Object right is negative lateral when looking at the actor
            # face-on. Mirroring moves that same right hand to the far side.
            physical_right=(side<0)!=opposite
            label='right' if physical_right else 'left'
            hip=B((side*(8 if self.green else 6.8),0,0))
            fore=(4 if side>0 else -4)
            lift=0.;foot_angle=0.
            if moving:
                fore,lift,foot_angle=sample_step(t+(.5 if physical_right else 0),0,
                    (9 if self.green else 12)*speed,8*speed,stance=.60)
            if row in ('jump','fall'):
                fore+=11 if physical_right else -10
                lift=20 if physical_right else 14
                foot_angle=12 if physical_right else -9
            if strike>0:fore+=8*strike if physical_right else -5*strike
            if death:fore-=18*death if physical_right else 7*death;foot_angle=-45*death
            foot=(side*(11.5 if self.green else 9.6),GROUND-7-1.3-lift,fore)
            knee,ankle=two_bone_ik_spatial(hip,foot,*a.leg,(side*.04,0.,1.),extension_margin=.12)
            limbs.append((depth(hip), 'leg',label+'_leg',hip,knee,ankle,foot_angle,False,0.,False))

            sh=B((side*(16 if self.green else 11.8),a.shoulder,0.))
            held=physical_right and s.role in ('raygunner','mechanic','researcher')
            fw=1.5 if self.green else 1.
            yy=3 if self.green else 8
            lat=side*(19 if self.green else 15)
            if moving and not held:
                fw+=11*speed*math.sin(phase+(0 if physical_right else math.pi));yy-=2*abs(math.sin(phase))
            if held:fw=18;yy=-13 if self.green else -16;lat=side*(13 if self.green else 10)
            if row in ('talk','notice'):
                fw+=8*gesture;yy-=13*gesture;lat+=side*2*gesture
            if row in ('windup','attack_side') and physical_right:
                fw+=23*strike;yy=-12-9*max(0,strike);lat=side*10
            if row in ('aim','shoot','scan','work','cast') and (physical_right or s.role=='psychic'):
                fw+=12*gesture;yy-=17*gesture
                if s.role=='psychic':lat+=side*10*gesture
            if row in ('jump','fall'):yy-=12;fw+=7
            weapon_angle=-20 if s.role=='raygunner' else -12 if s.role=='researcher' else -25
            if row in ('aim','shoot') and s.role=='raygunner':weapon_angle=-8-14*math.sin(math.pi*t) if row=='shoot' else 0
            if row=='work':weapon_angle=-24+45*math.sin(phase)
            if death:yy=0;weapon_angle=-65*death
            wrist_target=B((lat,yy,fw))
            elbow,wrist=two_bone_ik_spatial(sh,wrist_target,*a.arm,(side*.7,0.,-1.),extension_margin=.12)
            limbs.append((depth(sh)*.55+depth(elbow)*.3+depth(wrist)*.15,'arm',label+'_arm',sh,elbow,wrist,0.,held,weapon_angle,row=='cast' and gesture>.12))
        limbs.sort(key=lambda p:p[0])
        def paint(limb):
            z,kind,name,origin,joint,tip,foot_angle,held,weapon_angle,spread=limb
            near=z>=0 or f
            origin,joint,tip=project(origin),project(joint),project(tip)
            if kind=='leg':self.leg(c,name,origin,joint,tip,near,view,foot_angle*math.sin(math.radians(yaw)))
            else:self.arm(c,name,origin,joint,tip,near,view,held,weapon_angle,spread)
        for limb in limbs:
            if limb[0]<0:paint(limb)
        root=project(B((0,0,0)))
        self.torso(c,root,screen_pitch,view)
        for limb in limbs:
            if limb[0]>=0:paint(limb)
        head_at=project(B((0,a.neck-7 if not self.green else a.neck-6,3 if not f else 0)))
        blink=row=='idle' and i==n-2
        self.head(c,head_at,screen_pitch*.55+head_pitch,view,blink,mouth,phase)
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
