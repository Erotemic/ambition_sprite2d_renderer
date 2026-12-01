"""Train Robber's bipedal configuration, using the locomotive's fittings.

Robot-form authoring only: the existing train_robber target remains intact.
The wheel flanges, crank pins, cab colors, headlamp, gauge and scarf are the
same artwork as in the rail configuration. Named parts deliberately expose
those components for a future shared transformation rig. No transformation,
locomotive movement, attack displacement or damage is simulated here.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve, draw_star as star
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, frame_phase as phase, rotate_point as rot
from ...authoring.rig import smooth_track as track, smoothstep as smooth, vec as polar
from . import train_robber as rail
from .train_robber import (INK, BLACK, IRON, STEEL, STEEL_L, BOILER, BOILER_L,
    BOILER_D, RED, RED_D, RED_L, BRASS, BRASS_D, GOLD, GOLD_L, GLASS_D,
    TEAL, TEAL_D, COAL, CREAM, box, rivet, wheel, eye, gauge, scarf, beam)

TARGET_NAME = 'train_robber_robot'
FRAME_SIZE = (700, 500)
CX, GROUND = 350., 450.
BODY_BOX = (CX-88, 34, CX+88, GROUND+1)
BASE_ROWS = [('idle',10,110), ('walk',12,80), ('talk',8,110),
             ('notice',6,85), ('windup',8,75), ('attack_side',16,65),
             ('stomp',14,75), ('grapple',14,75), ('steam_blast',14,70),
             ('hit',6,80), ('death',12,95), ('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','talk','windup','death_idle'}
# IK and articulated effects are synchronized in each authored sample.
TWEEN_ROWS = []
TRAITS = ['enemy','western','mechanical','locomotive','outlaw','robot']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Train Robber (Robot Form)'},
    'body': {'body_plan':'Biped','body_kind':'Standard','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': TRAITS,
    'authoring_description': ('The bipedal form of Train Robber: a giant mechanical outlaw. '
        'His vertical boiler jacket, smokebox breastplate, cab-roof hat, headlamp eye, coal tender, '
        'freight grapple hands, driving wheels and cowcatcher armor echo the locomotive form.'),
    'gameplay_description': ('A heavy mechanical biped with a punch, stomp, freight-grapple '
        'and steam vent animation. Combat and transformation are game-owned; this target supplies visual poses only.'),
    'animation_bindings': {
        'default': {'animation':'idle','events':[]},
        'locomotion.walk': {'animation':'walk','events':[]},
        'interaction.talk': {'animation':'talk','events':[]},
        'action.melee.primary': {'animation':'attack_side','events':[
            {'t':.40,'event':'hitbox_active_start','source':'train_robber_robot.punch'},
            {'t':.60,'event':'hitbox_active_end','source':'train_robber_robot.punch'}]},
        'action.special.primary': {'animation':'grapple','events':[
            {'t':.40,'event':'hitbox_active_start','source':'train_robber_robot.grapple'},
            {'t':.64,'event':'hitbox_active_end','source':'train_robber_robot.grapple'}]},
        'combat.hurt': {'animation':'hit','events':[]},
        'combat.death': {'animation':'death','events':[]},
    },
}

@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    lean: float = 3.
    head: float = -3.
    stride: float = 0.
    cycle: float = 0.
    punch: float = 0.
    grab: float = 0.
    grip: float = .7
    stomp: float = 0.
    brace: float = 0.
    vent: float = 0.
    pressure: float = .3
    squint: float = .2
    blink: float = 0.
    gaze: float = .4
    mouth: float = 0.
    damage: float = 0.
    time: float = 0.


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); a=math.tau*t
    p=Pose(time=t,blink=max(0.,math.cos(a-4.4))**38,bob=1.1*math.sin(a))
    if row=='walk':
        return replace(p,bob=-3*abs(math.sin(a)),lean=8,head=-5,stride=1,cycle=t,
                       pressure=.55,squint=.35)
    if row=='talk':return replace(p,mouth=.2+.7*abs(math.sin(2*a)),squint=.1+.25*math.sin(a),grip=.5)
    if row=='notice':
        k=math.sin(math.pi*t/2);return replace(p,lean=-7*k,head=-7*k,squint=-.4*k,gaze=.9)
    if row=='windup':return replace(p,bob=8+1.2*math.sin(2*a),lean=-12,head=-5,punch=-.75,brace=.7,pressure=.9,squint=.9)
    if row=='attack_side':
        strike=track(t,[(0,0),(.25,-.83),(.40,1),(.54,.93),(.77,.22),(1,0)])
        return replace(p,punch=strike,lean=track(t,[(0,3),(.25,-14),(.40,15),(.57,13),(1,3)]),
                       head=-5+6*max(0,strike),bob=track(t,[(0,0),(.25,8),(.4,1),(1,0)]),
                       brace=.7*abs(strike),grip=1,pressure=.38+.58*abs(strike),squint=.85)
    if row=='grapple':
        g=track(t,[(0,0),(.22,.28),(.42,1),(.66,.94),(1,0)])
        return replace(p,grab=g,grip=track(t,[(0,.7),(.32,0),(.43,0),(.57,1),(.8,1),(1,.7)]),lean=5+11*g,brace=.65*g,pressure=.42+.5*g,squint=.65)
    if row=='stomp':
        st=track(t,[(0,0),(.30,1),(.43,.9),(.51,0),(.62,0),(1,0)])
        return replace(p,stomp=st,bob=4*st+7*math.exp(-((t-.55)/.09)**2),lean=-5*st,brace=.6,squint=.7,pressure=.65)
    if row=='steam_blast':
        v=track(t,[(0,0),(.30,.15),(.43,1),(.66,1),(1,0)])
        return replace(p,vent=v,pressure=track(t,[(0,.35),(.30,1),(.60,.8),(1,.3)]),lean=-8*v,brace=.7*v,squint=.9*v,mouth=v)
    if row=='hit':
        k=math.sin(math.pi*t);return replace(p,lean=-23*k,head=-8*k,bob=3*k,squint=-.45*k,blink=k,grip=.7-.3*k,mouth=.9*k)
    if row in ('death','death_idle'):
        d=smooth(t) if row=='death' else 1.
        return replace(p,damage=d,bob=53*d,lean=-53*d,head=17*d,blink=d,grip=.15,pressure=.02,mouth=.6*d)
    return p


def _joint(c,r,far=False):
    c.disk((0,0),r,BLACK,INK,2.0)
    c.disk((0,0),r-3,IRON if far else STEEL,INK,1.35)
    c.disk((0,0),r*.54,BRASS_D,INK,1.4)
    c.disk((0,0),r*.30,STEEL_L,INK,1.0)
    c.line([(-r*.22,-r*.15),(r*.22,r*.15)],IRON,1.4)


def _boiler(c):
    # The boiler stands upright. Strong flat silhouette, pressure jacket
    # bands, rivets and a central round smokebox cover: not extruded cubes.
    curve(c,[(-57,-13),(-68,-32),(-71,-67),(-70,-106),(-69,-135),(-50,-145),(-21,-146),
             (7,-147),(40,-146),(61,-136),(71,-119),(72,-86),(67,-53),(60,-26),(46,-9),
             (0,5),(-27,3),(-47,-3),(-57,-13)],BOILER,INK,3.)
    c.poly([(-66,-122),(-49,-136),(-42,-126),(-44,-35),(-33,-9),(-55,-17),(-66,-51)],BOILER_D,None)
    c.line([(-41,-134),(-44,-102),(-42,-48),(-34,-23)],BOILER_L,3.5)
    for y in (-131,-91,-45):
        c.poly([(-65,y-5),(64,y-5),(67,y+4),(57,y+8),(-57,y+8),(-67,y+4)],BRASS_D,INK,1.7)
        c.line([(-61,y-2),(60,y-2)],GOLD,2.0)
        for x in (-54,54):rivet(c,x,y+2,2.4,BRASS)
    # Circular pressure door, massive central bearing and six locking dogs.
    c.disk((4,-78),49,BLACK,INK,2.6)
    c.disk((4,-78),44,IRON,INK,2.)
    c.disk((4,-78),39,BOILER_D,INK,1.6)
    c.oval((4,-79),35,35,BOILER,INK,1.3)
    for a in range(0,360,60):
        x,y=add((4,-78),polar(40,a));rivet(c,x,y,3.0,BRASS)
    c.line([(-17,-103),(-26,-94),(-29,-80)],STEEL,3.)
    c.disk((4,-78),15,BRASS_D,INK,1.8)
    c.disk((4,-78),11,BRASS,INK,1.3)
    # A brass diamond matches the tender emblem. No lettering.
    c.poly([(4,-87),(13,-78),(4,-69),(-5,-78)],RED_D,INK,1.2)
    star(c,(4,-78),5,GOLD,None,points=4)
    # Handrail reused as grab handle on the breastplate.
    c.line([(-43,-30),(40,-30)],GOLD,3.1)
    for x in (-42,0,40):c.line([(x,-30),(x,-23)],BRASS_D,3.1);rivet(c,x,-30,2.1,GOLD)


def _collar(c):
    box(c,-45,-15,45,13,IRON,bevel=5)
    box(c,-34,-9,34,12,BOILER_D,bevel=4)
    for x in (-35,35):rivet(c,x,1,3.,BRASS)
    box(c,-14,-28,14,7,STEEL,bevel=3)
    for y in (-21,-14,-7,0):c.line([(-11,y),(11,y)],BLACK,2.)


def _tender(c):
    # Same red-edged coal bunker language as the rail tender, adapted as a
    # back-mounted pack. Visible left of the boiler; no depth-for-depth's-sake.
    c.poly([(-46,-103),(17,-103),(30,-89),(30,-9),(21,0),(-46,0),(-55,-11),(-55,-88)],BLACK,INK,2.5)
    box(c,-50,-99,23,-14,IRON,bevel=4)
    box(c,-52,-30,25,-17,RED,bevel=2)
    c.line([(-48,-26),(20,-26)],RED_L,2.)
    for x in (-41,-14,14):
        box(c,x-3,-94,x+3,-32,BOILER_D,bevel=1)
        rivet(c,x,-88,2.3,BRASS);rivet(c,x,-36,2.1,BRASS)
    for x,h in [(-43,9),(-29,15),(-13,11),(3,17),(16,8)]:
        c.poly([(x-9,-102),(x-6,-102-h*.7),(x,-102-h),(x+8,-102-h*.7),(x+10,-102)],COAL,INK,1.5)
        c.line([(x-5,-102-h*.6),(x,-102-h)],STEEL,1.2)
    c.line([(-51,-102),(23,-102)],STEEL_L,2.)
    # Coupler and hose socket: future train-form attachment point.
    box(c,-62,-14,-49,0,STEEL,bevel=2);box(c,-69,-11,-60,-3,BRASS_D,bevel=1)


def _stack(c):
    # A flared locomotive stack, now a shoulder exhaust.
    curve(c,[(-17,0),(-19,-16),(-15,-34),(-17,-46),(-26,-59),(-28,-65),(-23,-69),
             (-13,-72),(13,-72),(23,-69),(28,-65),(25,-58),(18,-46),(15,-34),(19,-16),
             (17,0),(6,5),(-6,5),(-17,0)],BLACK,INK,2.2)
    box(c,-27,-69,27,-61,IRON,bevel=3)
    c.oval((0,-65),22,4,BOILER_D,INK,1.4)
    c.line([(-20,-60),(-13,-49),(-12,-13)],STEEL,2.7)
    box(c,-19,-13,19,-3,BRASS_D,bevel=1)
    c.line([(-15,-10),(15,-10)],GOLD,1.6)
    for x in (-14,14):rivet(c,x,-7,2.2)


def _head(c,q):
    # Armored cab-like face. The round headlamp is added separately.
    c.poly([(-35,-24),(-26,-39),(17,-40),(35,-27),(40,-7),(37,24),(23,34),(-22,33),(-38,20),(-41,-7)],BLACK,INK,2.4)
    c.poly([(-34,-25),(-25,-33),(17,-34),(33,-23),(33,12),(-30,12)],IRON,INK,1.5)
    c.line([(-27,-24),(-26,-8)],STEEL_L,2.3)
    for x in (-32,31):rivet(c,x,17,2.4,BRASS)
    # Red steel bandana and grille mouth, also a literal rail mask.
    c.poly([(-38,10),(-24,16),(25,13),(38,6),(37,24),(21,34),(-20,33),(-37,24)],RED,INK,2.)
    c.poly([(-36,23),(-16,27),(18,28),(35,22),(23,33),(-20,33)],RED_D,None)
    c.line([(-32,14),(-17,19),(22,16),(33,12)],RED_L,1.8)
    h=max(3.,5+6*q.mouth)
    box(c,-14,21-h*.5,23,21+h*.5,BLACK,bevel=2)
    for x in range(-9,22,6):c.line([(x,21-h*.35),(x,21+h*.35)],STEEL_L,1.6)
    c.disk((-37,17),6,RED_D,INK,1.5)


def _hat(c):
    # The locomotive cab roof is the outlaw's oversized iron cowboy hat.
    curve(c,[(-56,-30),(-65,-34),(-70,-42),(-68,-49),(-55,-44),(-37,-40),(-25,-40),
             (4,-39),(34,-41),(51,-46),(64,-54),(69,-52),(69,-45),(64,-35),(50,-29),
             (26,-25),(-14,-24),(-42,-25),(-56,-30)],BLACK,INK,2.8)
    curve(c,[(-41,-40),(-42,-53),(-40,-66),(-33,-72),(-24,-77),(-13,-76),(-5,-69),
             (4,-68),(12,-73),(22,-77),(33,-74),(39,-64),(41,-51),(41,-41),
             (21,-35),(0,-36),(-24,-36),(-37,-38),(-41,-40)],IRON,INK,2.4)
    c.poly([(-40,-53),(-20,-48),(7,-47),(39,-53),(40,-42),(18,-37),(-17,-37),(-41,-42)],RED_D,INK,1.5)
    c.line([(-37,-52),(-12,-48),(13,-48),(36,-52)],BRASS,2.3)
    c.poly([(13,-54),(22,-48),(13,-42),(4,-48)],GOLD,INK,1.1)
    c.line([(-61,-39),(-42,-32),(-14,-28),(22,-28),(53,-36),(64,-44)],STEEL_L,2.3)
    c.line([(-29,-71),(-19,-73),(-5,-66),(5,-66),(20,-73),(30,-71)],STEEL,2.2)


def _shoulder(c,far):
    c.poly([(-37,-21),(-23,-35),(25,-35),(39,-19),(40,13),(30,27),(-29,26),(-41,12)],RED_D if far else RED,INK,2.5)
    c.poly([(-31,-19),(-20,-29),(24,-29),(34,-18),(32,-9),(-31,-9)],IRON,INK,1.6)
    c.line([(-31,-18),(-20,-27),(24,-27),(33,-18)],RED_L,2.3)
    box(c,-33,7,33,19,BLACK,bevel=4)
    for x in (-26,26):rivet(c,x,0,3.0,BRASS)
    c.disk((0,3),15,BRASS_D,INK,1.8)
    c.disk((0,3),10,IRON,INK,1.5)
    c.disk((0,3),5,STEEL_L,INK,1.1)


def _upper_arm(c,L,far):
    beam(c,L,12,BOILER_D)
    box(c,8,-18,L-8,18,IRON if far else STEEL,bevel=6)
    box(c,13,-13,L-13,13,BOILER_D,bevel=4)
    box(c,15,-11,L-14,-4,BRASS_D,bevel=2)
    c.line([(18,-7),(L-18,-7)],GOLD,2.)
    c.line([(16,8),(L-17,8)],STEEL_L,2.2)
    for x in (15,L-15):rivet(c,x,0,2.8,BRASS)


def _forearm(c,L,far):
    # Folded front frame and heavy freight-grapple gauntlet.
    beam(c,L,15,BLACK)
    c.poly([(5,-21),(15,-26),(L-9,-27),(L+4,-17),(L+5,19),(L-6,26),(15,24),(5,17)],IRON if far else BOILER,INK,2.6)
    c.poly([(11,-19),(19,-22),(L-11,-22),(L-4,-15),(L-4,-9),(10,-9)],STEEL,INK,1.4)
    c.line([(15,-19),(L-12,-19)],STEEL_L,2.3)
    box(c,12,10,L-9,20,RED_D if far else RED,bevel=3)
    c.line([(16,13),(L-13,13)],RED_L,1.6)
    for x in (16,L-13):rivet(c,x,-1,3.,BRASS)
    box(c,L-13,-24,L-6,24,BRASS_D,bevel=2)
    c.line([(L-11,-20),(L-11,20)],GOLD,1.8)


def _palm(c,far):
    c.poly([(-9,-17),(12,-23),(29,-20),(36,-10),(36,15),(26,23),(4,22),(-9,14)],IRON if far else BOILER,INK,2.4)
    box(c,4,-15,24,15,STEEL,bevel=4)
    box(c,7,-11,20,11,BOILER_D,bevel=3)
    rivet(c,14,0,4.,BRASS)
    c.line([(7,-12),(19,-12)],STEEL_L,2.)


def _finger(c,L,far):
    c.poly([(-2,-6),(L-5,-7),(L+4,-2),(L+4,5),(L-3,9),(0,7)],IRON if far else STEEL,INK,1.8)
    c.line([(3,-4),(L-5,-4)],STEEL_L,1.7)
    rivet(c,3,0,2.1,BRASS)


def _pelvis(c):
    # Rail pilot splits into armor plates around the mechanical hips.
    box(c,-47,-14,47,22,BLACK,bevel=4)
    box(c,-42,-12,42,-2,RED,bevel=2)
    c.poly([(-39,-1),(39,-1),(54,34),(36,39),(-37,39),(-54,34)],IRON,INK,2.6)
    c.poly([(-34,4),(34,4),(43,30),(-43,30)],BOILER_D,None)
    for j in range(7):
        x=-28+j*9.4; c.line([(x,4),(x*1.4,32)],STEEL_L,3.)
    box(c,-46,30,46,39,RED_D,bevel=3)
    c.line([(-41,32),(41,32)],RED_L,2.)
    for x in (-38,38):rivet(c,x,-7,2.3,BRASS)


def _thigh(c,L,far):
    beam(c,L,14,BOILER_D)
    c.poly([(5,-23),(18,-27),(L-12,-24),(L+4,-16),(L+4,17),(L-14,25),(17,24),(5,16)],IRON if far else BOILER,INK,2.3)
    box(c,12,-17,L-12,17,IRON,bevel=5)
    box(c,17,-11,L-18,11,BLACK,bevel=3)
    c.line([(20,-6),(L-20,-6)],STEEL_L,3.)
    for x in (17,L-17):rivet(c,x,0,3.0,BRASS)


def _shin(c,L,far):
    # Piston guide and paired rails down the lower leg.
    beam(c,L,17,BLACK)
    c.poly([(2,-22),(18,-27),(L-6,-24),(L+5,-16),(L+6,18),(L-6,25),(17,25),(3,17)],IRON if far else BOILER,INK,2.5)
    box(c,10,-17,L-9,17,IRON,bevel=4)
    for y in (-10,10):c.line([(12,y),(L-12,y)],STEEL_L,3.0)
    box(c,14,-6,L-15,6,BOILER_D,bevel=2)
    for x in (17,L-15):rivet(c,x,0,2.9,BRASS)


def _boot(c,far):
    # Broad rail shoe, heel and cowcatcher-like toe; ankle pivot at (0,0).
    c.poly([(-24,-17),(14,-17),(26,-4),(49,2),(55,12),(52,19),(-29,19),(-36,11),(-33,-5)],IRON if far else BOILER,INK,2.8)
    c.poly([(-23,-13),(12,-13),(24,-1),(45,4),(49,10),(-30,10),(-29,-3)],STEEL,INK,1.5)
    c.line([(-22,-10),(11,-10),(23,1),(42,5)],STEEL_L,2.)
    box(c,-33,10,52,19,BLACK,bevel=3)
    box(c,-31,10,49,14,RED_D if far else RED,bevel=1)
    c.line([(-28,11),(46,11)],RED_L,1.7)
    for x in (-23,0,25,44):rivet(c,x,6,2.2,BRASS)
    # tread scallops stay on the base, not floating below the boot.
    for x in (-26,-11,4,19,34,46):c.line([(x,17),(x+2,19)],STEEL,1.6)


def view_frame(q,face):
    q=replace(q,squint=round(q.squint,1),blink=round(q.blink,1),gaze=round(q.gaze,1),
              mouth=round(q.mouth,1),pressure=round(q.pressure,1))
    c=PartScene(sys.modules[__name__],subpixel=True)
    hip=(0.,GROUND-155+q.bob)
    def b(p):return add(hip,rot(p,q.lean))
    def mounted(name,p,paint,key=None,angle=0.):
        rail.part(c,name,(CX+face*p[0],p[1]),(name,face,key),paint,face,angle*face)
    def theta(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    def limb(name,root,goal,lengths,bend,far,upper,lower):
        joint,tip=two_bone_ik_points(root,goal,*lengths,bend=bend,fold_margin=8.,extension_margin=.8)
        mounted(name+'_upper',root,lambda d:upper(d,lengths[0],far),far,theta(root,joint))
        mounted(name+'_lower',joint,lambda d:lower(d,lengths[1],far),far,theta(joint,tip))
        mounted(name+'_joint',joint,lambda d:_joint(d,15 if upper is _upper_arm else 18,far),far)
        return joint,tip
    def leg(name,far):
        s=1 if far else -1
        ph=math.tau*q.cycle+(math.pi if far else 0)
        step=23*q.stride*math.cos(ph); lift=12*q.stride*max(0.,math.sin(ph))
        lift+=32*q.stomp if not far else 0.
        root=b((s*30,9))
        x=s*45+step+(12 if not far else -9)*q.brace+28*q.damage
        goal=(x,GROUND-19-lift)
        knee,ankle=limb(name,root,goal,(65.,72.),-1.,far,_thigh,_shin)
        # One actual 38-pixel locomotive driving wheel on each lower leg.
        # The coupling rods have become individual knee/ankle actuators.
        center=add(knee,rot((34,0),theta(knee,ankle)))
        crank=360*q.cycle+45*s
        mounted(name+'_driver',center,lambda d:wheel(d,rail.RADIUS,True),far,crank)
        # A visible linkage remains anchored to its true wheel pin.
        pin=add(center,polar(15,crank)); a=theta(pin,ankle); L=math.dist(pin,ankle)
        mounted(name+'_rod',pin,lambda d:beam(d,round(L,1),3.4,STEEL_L),(far,round(L,1)),a)
        mounted(name+'_pin',pin,lambda d:d.disk((0,0),4.3,BRASS,INK,1.2),far)
        mounted(name+'_boot',ankle,lambda d:_boot(d,far),far,0.)
    def arm(name,far):
        s=1 if far else -1
        root=b((s*70,-114))
        swing=14*q.stride*math.cos(math.tau*q.cycle+(math.pi if far else 0))
        if far:
            # Front arm reaches toward the opponent; elbow branch stays fixed.
            local=(112+swing+54*q.grab,-19-48*q.grab)
            local=(local[0]+12*max(0,q.punch),local[1]-9*max(0,q.punch))
        else:
            local=(-91+swing+35*max(0,q.punch)+9*min(0,q.punch)+143*q.grab,
                   -9-42*abs(q.punch)-51*q.grab)
        if q.damage:local=(local[0]+23*q.damage,local[1]+23*q.damage)
        goal=b(local)
        if far and q.punch:
            k=abs(q.punch)
            target=add(root,(131,2)) if q.punch>0 else add(root,(22,51))
            goal=(goal[0]*(1-k)+target[0]*k,goal[1]*(1-k)+target[1]*k)
        elbow,wrist=limb(name,root,goal,(65.,70.),-1. if far else 1.,far,_upper_arm,_forearm)
        hand_angle=theta(elbow,wrist)
        mounted(name+'_shoulder',root,lambda d:_shoulder(d,far),far,q.lean*.7)
        mounted(name+'_palm',wrist,lambda d:_palm(d,far),far,hand_angle)
        # Segmented fingers close into a broad fist, or spread for a grab.
        grip=round(q.grip,2)
        for i,y in enumerate((-13,0,13)):
            base=add(wrist,rot((29,y),hand_angle))
            angle=hand_angle+(y/13)*(1-grip)*26
            mounted(name+'_finger'+str(i),base,lambda d:_finger(d,19,far),far,angle)
            tip=add(base,polar(17,angle)); close=angle+(106*grip if i!=0 else 91*grip)
            mounted(name+'_tip'+str(i),tip,lambda d:_finger(d,13,far),far,close)
        thumb=add(wrist,rot((9,-21),hand_angle));angle=hand_angle-43+35*grip
        mounted(name+'_thumb',thumb,lambda d:_finger(d,19,far),far,angle)
    # Far leg and arm behind the main boiler. Near arm and leg in front.
    leg('far_leg',True)
    leg('near_leg',False)
    arm('far_arm',True)
    mounted('tender',b((-67,-15)),_tender,angle=q.lean)
    mounted('exhaust',b((-51,-143)),_stack,angle=q.lean*.5)
    mounted('pelvis',hip,_pelvis,angle=q.lean*.65)
    mounted('boiler',hip,_boiler,angle=q.lean)
    mounted('pressure_gauge',b((42,-116)),lambda d:gauge(d,q),q.pressure,q.lean)
    mounted('collar',b((7,-145)),_collar,angle=q.lean)
    head=b((15,-182)); ha=q.lean*.55+q.head
    mounted('scarf_tails',add(head,rot((-36,18),ha)),scarf,angle=ha+5*math.sin(math.tau*q.time))
    mounted('head',head,lambda d:_head(d,q),q.mouth,ha)
    mounted('eye',add(head,rot((7,-9),ha)),lambda d:eye(d,q),(q.squint,q.blink,q.gaze),ha)
    mounted('hat',head,_hat,angle=ha)
    arm('near_arm',False)
    # Compact, separately named exhaust puffs; no ground shadow.
    stack_tip=add(b((-51,-143)),rot((0,-69),q.lean*.5))
    for i in range(4):
        u=(q.time*(2 if q.vent>.4 else 1)+i/4)%1
        size=round(4+8*u);alpha=int((85+110*q.vent)*(1-u))//16*16
        if alpha<16:continue
        def puff(d):
            d.oval((0,0),size,size*.66,(105,99,104,alpha),None)
            d.oval((-size*.22,-size*.3),size*.65,size*.40,(169,163,155,alpha),None)
        mounted('smoke_'+str(i),add(stack_tip,(-8-18*u,-5-22*u)),puff,(size,alpha))
    if q.vent>.05:
        for i in range(4):
            u=(q.time*2+i/4)%1
            size=round(7+13*u); alpha=int(165*q.vent*(1-u))//16*16
            if alpha<16:continue
            def vapor(d):
                d.oval((0,0),size,size*.66,(218,226,221,alpha),None)
                d.oval((-size*.18,-size*.25),size*.62,size*.42,(243,240,225,alpha),None)
            mounted("vent_"+str(i),add(b((54,-42)),(12+48*u,-12*u)),vapor,(size,alpha))
    if q.damage>.15:
        def crack(d):
            d.line([(-43,-119),(-34,-103),(-40,-96),(-27,-81)],BLACK,3.)
            d.line([(-42,-117),(-33,-103),(-38,-96)],STEEL_L,1.3)
        mounted('damage',hip,crack,angle=q.lean)
    return c.finish(ground_lock=q.damage>0.)


def render_frame(row,i,n):
    return view_frame(pose(MIRROR_OF.get(row,row),i,n),-1 if row in MIRROR_OF else 1)


TRACK_PARENTS={'tender':'boiler','exhaust':'boiler','pelvis':'boiler','pressure_gauge':'boiler',
               'collar':'boiler','head':'collar','eye':'head','hat':'head','scarf_tails':'head','damage':'boiler'}
for name in ('far_leg','near_leg','far_arm','near_arm'):
    root='pelvis' if name.endswith('leg') else 'boiler'
    TRACK_PARENTS.update({name+'_upper':root,name+'_joint':name+'_upper',name+'_lower':name+'_joint'})
    if name.endswith('leg'):
        TRACK_PARENTS.update({name+'_driver':name+'_lower',name+'_rod':name+'_lower',name+'_pin':name+'_driver',name+'_boot':name+'_lower'})
    else:
        TRACK_PARENTS.update({name+'_shoulder':root,name+'_palm':name+'_lower',name+'_thumb':name+'_palm'})
        for i in range(3):TRACK_PARENTS.update({name+'_finger'+str(i):name+'_palm',name+'_tip'+str(i):name+'_finger'+str(i)})
for i in range(4):
    TRACK_PARENTS['smoke_'+str(i)]='exhaust'
    TRACK_PARENTS['vent_'+str(i)]='boiler'


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEEN_ROWS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
        track_parents=TRACK_PARENTS,tween_rows=TWEEN_ROWS)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
