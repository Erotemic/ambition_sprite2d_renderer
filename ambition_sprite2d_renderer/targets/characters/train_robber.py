"""Train Robber: a literal outlaw locomotive of the techno-Western frontier.

The Rustler scenery supplies the black/red/brass design language and the
freight-stealing rear grapples. This is a separate moving actor, not a
replacement for the traversable scenery. Drawn in orthographic rail profile:
there is no implausible in-place turn of a long locomotive on the tracks.
Wheel pins, coupling rod and piston all derive from the same crank phase.
Booms use the shared two-bone solver; claws stay attached to solved tips.
The game owns travel, collisions, damage and any actual freight attachment.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.skeleton import two_bone_ik_points
from ...authoring.common_draw import draw_curve as curve, draw_star as star
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, direction_degrees, frame_phase as phase, rotate_point as rot
from ...authoring.rig import smooth_track as track, smoothstep as smooth, vec as polar

from . import train_robber_transform as transformation
from ._train_robber_parts import (
    BOILER, BOILER_D, BOILER_L, COAL, CRANK_THROW, DRIVER_RADIUS as RADIUS,
    GLASS, GLASS_D, TEAL, headlamp, pressure_gauge, scarf, wheel,
)
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L,
    STEEL, STEEL_L, Profile, beam, box, rivet,
)
from ._western_mechanics import paint_part as part

TARGET_NAME = 'train_robber'
FRAME_SIZE = (700, 324)
CX, GROUND = 350., 298.
AXLE_Y = GROUND - RADIUS
BODY_BOX = (CX-216, AXLE_Y-183, CX+216, GROUND+1)
DRIVERS = (-77., 0., 77.)
TRUCKS = ((-190., 19.), (-143., 19.), (133., 19.))
BASE_ROWS = [('idle',12,110), ('walk',16,65), ('reverse',16,65),
             ('notice',8,75), ('talk',10,100), ('windup',12,65),
             ('attack_side',16,55), ('brake',10,70), ('grapple',22,65),
             ('hit',8,65), ('death',16,85), ('death_idle',8,120)]
LOOPS = {'idle','walk','reverse','talk','windup','death_idle'}
RAIL_BODY_BOX = (124., 296., 536., transformation.GROUND + 1.)
ARRIVAL_ROWS = BASE_ROWS + [('transform', transformation.FRAME_COUNT, transformation.FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in ARRIVAL_ROWS}
ROWS = ARRIVAL_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in ARRIVAL_ROWS]
# Do not tween the connecting rod independently of its wheel pins. The
# authored mechanical samples are synchronized, including the crank wrap.
CANONICAL_LOOKS = ("standalone",)
SMOKE='#66616a'; ASH='#a29b98'
TRAITS=['western','mechanical','vehicle','locomotive','outlaw']
ACTOR_METADATA={
    'actor': {'character_id':TARGET_NAME,'display_name':'Train Robber'},
    'body': {'body_plan':'vehicle','body_kind':'Wide','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags':['enemy',*TRAITS],
    'authoring_description': ('An actual steam locomotive turned outlaw. The Rustler\'s black iron, red trim, brass fittings and rear freight grapples inspire the design. A bandana, hat-shaped cab roof and expressive headlamp make its face legible without adding humanoid limbs. A subtly luminous pressure gauge hints at the space-western setting.'),
    'gameplay_description': ('It accelerates into a pilot-first ram, brakes hard and deploys its rear grapples to seize freight. Both grapples and the drive train are articulated. Moving the actor, selecting attacks, coupling to cars and damage remain game-owned.'),
    'animation_bindings': {
        'default':{'animation':'idle','events':[]},
        'transform':{'animation':'transform','events':[]},
        'locomotion.walk':{'animation':'walk','events':[]},
        'interaction.talk':{'animation':'talk','events':[]},
        'action.melee.primary':{'animation':'attack_side','events':[
            {'t':.31,'event':'hitbox_active_start','source':'train_robber.ram'},
            {'t':.65,'event':'hitbox_active_end','source':'train_robber.ram'}]},
        'action.special.primary':{'animation':'grapple','events':[
            {'t':.42,'event':'hitbox_active_start','source':'train_robber.grapple'},
            {'t':.63,'event':'hitbox_active_end','source':'train_robber.grapple'}]},
        'combat.hurt':{'animation':'hit','events':[]},
        'combat.death':{'animation':'death','events':[]},
    },
}

@dataclass(frozen=True)
class Pose:
    crank:float=0.
    bounce:float=0.
    squint:float=.15
    blink:float=0.
    gaze:float=0.
    mouth:float=0.
    pressure:float=.25
    steam:float=.45
    reach:float=0.
    grip:float=0.
    scarf:float=0.
    damage:float=0.
    sparks:float=0.
    time:float=0.


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); a=math.tau*t
    if row=='idle':
        return Pose(blink=max(0.,math.cos(a-4.5))**36,mouth=.1*math.sin(a),
                    pressure=.29+.07*math.sin(a),scarf=3*math.sin(a),time=t)
    if row in ('walk','reverse'):
        sign=1 if row=='walk' else -1
        return Pose(crank=sign*360*t,bounce=.8*math.sin(2*a),squint=.3,
                    pressure=.62,steam=.83,scarf=8+5*math.sin(2*a),time=t)
    if row=='notice':
        k=math.sin(math.pi*t/2)
        return Pose(squint=-.6*k,gaze=.9*k,mouth=.45*k,pressure=.32+.35*k,
                    steam=.35,scarf=-6*k,time=t)
    if row=='talk':
        return Pose(squint=-.15+.25*math.sin(a),mouth=.12+.65*abs(math.sin(2*a)),
                    pressure=.35,steam=.33,scarf=3*math.sin(a),time=t)
    if row=='windup':
        return Pose(bounce=1.4*math.sin(3*a),squint=.9,gaze=.6,mouth=-.5,
                    pressure=.85+.13*math.sin(2*a),steam=.95,scarf=5*math.sin(2*a),time=t)
    if row=='attack_side':
        power=track(t,[(0,.3),(.25,1),(.64,1),(1,.25)])
        return Pose(crank=720*t*t,bounce=1.4*power*math.sin(9*a),squint=.85*power,
                    gaze=.85*power,mouth=-.65*power,pressure=power,steam=.55+.45*power,
                    scarf=16*power+4*math.sin(3*a),time=t)
    if row=='brake':
        return Pose(crank=220*(1-(1-t)**3),bounce=2*math.sin(4*a)*(1-t),
                    squint=-.35,mouth=.45,pressure=.55*(1-t),steam=.5,
                    sparks=math.sin(math.pi*t),scarf=-15*(1-t),time=t)
    if row=='grapple':
        reach=track(t,[(0,0),(.18,.24),(.42,1),(.64,1),(.86,.28),(1,0)])
        grip=track(t,[(0,0),(.26,0),(.44,.05),(.56,1),(.84,1),(1,0)])
        return Pose(squint=.46,gaze=-.8,mouth=-.2,pressure=.55+.35*reach,
                    steam=.55,reach=reach,grip=grip,scarf=3*math.sin(a),time=t)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(bounce=2.5*k*math.cos(3*a),squint=-.8*k,blink=.9*k,
                    mouth=.65*k,pressure=.45,steam=.9*k,scarf=-10*k,time=t)
    if row in ('death','death_idle'):
        d=smooth(t) if row=='death' else 1.
        return Pose(bounce=4*d,squint=-.3,blink=d,mouth=.6*d,pressure=.02,
                    steam=.45,reach=.22*d,grip=.2*d,scarf=-8*d,
                    damage=d,time=t)
    return Pose()


def chassis(c):
    # One continuous underframe and distinct tender/coupler.
    box(c,-216,-37,-129,-24,IRON,bevel=2)
    box(c,-137,-38,154,-22,BLACK,bevel=3)
    box(c,-137,-39,154,-31,RED,bevel=1)
    c.line([(-134,-37),(150,-37)],RED_L,1.6)
    for x in range(-125,153,28): rivet(c,x,-28,1.8,BRASS)
    for x in (-203,-154,124):
        box(c,x-11,-27,x+11,-15,IRON)
        c.line([(x-6,-23),(x+6,-23)],STEEL_L,1.3)
    box(c,-230,-31,-215,-24,STEEL,bevel=1)
    box(c,-227,-34,-221,-20,IRON)
    box(c,-135,-28,-123,-23,STEEL,bevel=1)
    # Cab steps and short footplate.
    for y,x in [(-17,-122),(-7,-118)]:
        box(c,x-8,y-2,x+8,y+2,STEEL,bevel=1)
    c.line([(-126,-27),(-118,-7)],IRON,3)


def bogie(c):
    # Tender truck connects both axles to the sprung sill. The visible
    # triangular axle-box housings reach the centres of the small wheels.
    box(c,-209,-25,-126,-12,IRON,bevel=3)
    c.poly([(-205,-16),(-128,-16),(-130,4),(-143,19),(-154,16),
            (-179,16),(-190,19),(-204,3)],BLACK,INK,1.9)
    box(c,-193,-5,-141,8,STEEL,bevel=2)
    for x in (-190,-143):
        c.poly([(x-13,-8),(x+13,-8),(x+9,19),(x-9,19)],IRON,INK,1.3)
        for j in range(4):
            c.line([(x-8,-4+j*3),(x+8,-4+j*3)],STEEL_L,1.45)
        box(c,x-11,7,x+11,21,STEEL,bevel=2)
        rivet(c,x,12,2.,BRASS)
    # A forward pony truck pivots below the piston guide and cowcatcher.
    c.poly([(108,-22),(149,-22),(147,3),(137,20),(129,20),(120,-5)],IRON,INK,1.9)
    c.line([(115,-18),(127,8),(137,11)],STEEL_L,2.)
    box(c,123,9,143,22,STEEL,bevel=2)


def tender(c):
    box(c,-216,-94,-137,-39,BLACK,bevel=4)
    box(c,-212,-90,-141,-46,BOILER,bevel=2)
    box(c,-215,-54,-138,-46,RED,bevel=1)
    c.line([(-211,-52),(-142,-52)],RED_L,1.5)
    for x in (-207,-181,-153):
        box(c,x-2,-90,x+3,-55,IRON,bevel=1)
        rivet(c,x,-84,1.6); rivet(c,x,-59,1.6)
    # Coal load reads as a heap of angular chunks, not a second boiler.
    for j,(x,h,w) in enumerate([(-207,8,10),(-197,15,12),(-184,10,12),(-172,16,13),(-157,9,12),(-146,5,7)]):
        c.poly([(x-w/2,-94),(x-w*.38,-94-h*.68),(x+1,-94-h),
                (x+w*.38,-94-h*.68),(x+w/2,-94)],COAL,INK,1.2)
        c.line([(x-w*.28,-94-h*.68),(x+1,-94-h)],IRON,1.2)
    c.line([(-215,-94),(-138,-94)],STEEL_L,2.1)
    # Diamond emblem matches the scene's diamond badge without baking text.
    c.poly([(-176,-84),(-163,-72),(-176,-60),(-189,-72)],BRASS,INK,1.2)
    c.poly([(-176,-80),(-167,-72),(-176,-64),(-185,-72)],RED_D,INK,1.)
    c.poly([(-176,-77),(-173,-72),(-176,-67),(-179,-72)],GOLD,None)


def boiler(c):
    # Flat side silhouette, with metal material bands rather than a projected
    # side plane. The smokebox is wider in height than the boiler shell.
    curve(c,[(-79,-111),(-48,-119),(19,-119),(84,-115),(99,-115),(119,-119),(136,-113),
             (148,-108),(151,-95),(151,-81),(151,-63),(143,-49),(134,-45),
             (63,-44),(-17,-45),(-72,-44),(-88,-50),(-91,-67),(-91,-85),
             (-91,-97),(-87,-109),(-79,-111)],BOILER,INK,2.3)
    c.poly([(-83,-62),(134,-62),(148,-68),(145,-48),(133,-45),(-77,-45),(-87,-51)],BOILER_D,None)
    c.line([(-78,-109),(4,-112),(78,-110)],BOILER_L,3)
    c.line([(-77,-104),(26,-107),(77,-105)],STEEL,1.2)
    # Pressure jacket bands, machined edges and rivet heads.
    for x in (-65,-10,47):
        box(c,x-4,-114,x+5,-44,BRASS_D,INK,1.2,1)
        box(c,x-2,-114,x+2,-44,BRASS,None,bevel=1)
        c.line([(x-1,-110),(x-1,-49)],GOLD,1.4)
        rivet(c,x,-101,1.45,GOLD);rivet(c,x,-53,1.45,GOLD)
    box(c,79,-116,89,-44,IRON,INK,1.5,2)
    c.line([(82,-112),(82,-48)],STEEL_L,1.6)
    # Actual forward smokebox rim in side profile.
    c.line([(140,-109),(148,-99),(150,-84),(147,-65),(140,-52)],STEEL,2.6)
    for y in (-107,-82,-58):rivet(c,142,y,1.7)
    # Brass handrail along the boiler, below the pressure jacket highlights.
    c.line([(-70,-78),(68,-78)],GOLD,2.3)
    for x in (-66,-33,4,41,67):
        c.line([(x,-78),(x,-70)],BRASS_D,2.1);rivet(c,x,-78,1.8,GOLD)
    box(c,-65,-46,79,-39,IRON,INK,1.4)


def cab(c):
    # Open cab window, red waist rail and a curled Western roof profile.
    box(c,-137,-151,-67,-40,RED_D,bevel=4)
    box(c,-132,-145,-72,-44,RED,bevel=2)
    box(c,-125,-137,-78,-89,BRASS_D,INK,1.6,3)
    box(c,-120,-133,-83,-93,GLASS_D,INK,1.7,3)
    c.poly([(-118,-130),(-96,-130),(-117,-105)],GLASS,None)
    c.line([(-119,-130),(-119,-96)],GLASS,1.5)
    box(c,-104,-134,-100,-93,BRASS,INK,.9,0)
    box(c,-125,-84,-80,-53,RED_D,INK,1.5,2)
    c.line([(-122,-81),(-84,-81)],RED_L,1.6)
    for x in (-122,-83): rivet(c,x,-57,1.9,BRASS)
    # Angular cab insignia echoes the original Rustler badge.
    c.poly([(-102,-77),(-90,-68),(-102,-58),(-114,-68)],BRASS,INK,1.1)
    c.poly([(-102,-74),(-94,-68),(-102,-62),(-110,-68)],BLACK,None)
    star(c,(-102,-68),4.8,GOLD,INK,points=4)
    # Broad brim and shaped crown form the actual roof, not a floating hat.
    curve(c,[(-148,-152),(-158,-153),(-161,-160),(-159,-166),(-149,-163),(-136,-163),(-128,-162),
             (-95,-160),(-76,-164),(-64,-170),(-55,-171),(-51,-167),(-53,-161),
             (-64,-150),(-76,-149),(-96,-149),(-121,-149),(-140,-148),(-148,-152)],BLACK,INK,2.1)
    curve(c,[(-134,-162),(-133,-168),(-131,-179),(-123,-180),(-111,-184),(-107,-176),(-101,-176),
             (-91,-176),(-83,-183),(-77,-179),(-73,-174),(-71,-167),(-70,-161),
             (-92,-157),(-115,-158),(-134,-162)],IRON,INK,1.8)
    c.line([(-133,-163),(-111,-159),(-89,-159),(-71,-163)],BRASS,2.1)
    c.line([(-153,-157),(-135,-153),(-84,-153),(-59,-160)],STEEL,1.8)
    c.line([(-121,-177),(-111,-174),(-102,-173),(-90,-175)],STEEL,1.5)


def fittings(c):
    # Steam dome, sand dome and distinctive flared smokestack.
    for x,h,r in [(-35,-140,13),(24,-135,10)]:
        curve(c,[(x-r,-112),(x-r,-118),(x-r,h+4),(x-r+3,h+2),
                 (x-r+5,h-5),(x+r-5,h-5),(x+r-3,h+2),
                 (x+r,h+4),(x+r,-118),(x+r,-112),
                 (x+r*.4,-109),(x-r*.4,-109),(x-r,-112)],BRASS,INK,1.7)
        c.line([(x-r+3,h+4),(x-r+3,-116)],GOLD,2.1)
        box(c,x-r-3,-117,x+r+3,-112,BRASS_D,bevel=1)
    # The whistle is an independent mechanical fitting, not a gun.
    box(c,-3,-130,2,-113,BRASS,bevel=1)
    box(c,-5,-134,4,-129,GOLD,bevel=1)
    curve(c,[(83,-117),(86,-135),(86,-152),(78,-165),(74,-168),(72,-175),(76,-178),
             (87,-181),(108,-181),(119,-178),(123,-175),(120,-169),(116,-165),
             (108,-151),(109,-132),(112,-117),(103,-112),(91,-112),(83,-117)],BLACK,INK,2.2)
    c.line([(87,-164),(92,-152),(93,-122)],STEEL,2.5)
    box(c,77,-178,118,-172,IRON,bevel=2)
    c.line([(80,-177),(115,-177)],STEEL_L,1.4)
    box(c,80,-122,115,-115,BRASS_D,bevel=1)
    c.line([(82,-121),(112,-121)],BRASS,1.6)
    for x in (84,110):rivet(c,x,-118,1.5)


def pilot(c):
    # The wedge reads as a real rail pilot/cowcatcher, with a reinforced nose.
    box(c,144,-42,176,-29,RED,bevel=2)
    c.line([(147,-40),(173,-40)],RED_L,1.9)
    for x in (150,160,171):rivet(c,x,-34,1.7,BRASS)
    c.poly([(150,-29),(175,-29),(195,22),(184,26),(139,26)],IRON,INK,2.2)
    c.poly([(154,-24),(171,-24),(190,20),(143,20)],BLACK,None)
    for j in range(5):
        x=153+j*4.2; bx=145+j*9.4
        c.line([(x,-25),(bx,21)],STEEL_L,2.7)
    box(c,137,21,196,27,RED_D,INK,1.6,2)
    c.line([(140,22),(193,22)],RED_L,1.5)
    box(c,174,-38,186,-32,STEEL,bevel=1)
    box(c,182,-42,187,-28,IRON,bevel=1)


def bandana(c,q):
    # Steel bandana motif, with an actual knot and two cloth ends. The lower
    # smokebox panel changes expression like a vented mouth under the mask.
    curve(c,[(83,-76),(101,-75),(124,-80),(148,-78),(155,-75),(154,-65),(149,-58),
             (129,-55),(106,-57),(86,-60),(80,-64),(78,-71),(83,-76)],RED,INK,1.8)
    c.poly([(85,-62),(112,-61),(147,-65),(149,-58),(129,-55),(106,-57)],RED_D,None)
    c.line([(86,-73),(115,-71),(143,-75)],RED_L,1.4)
    # Vent mouth: a variable aperture with a row of pale metal grille teeth.
    h=max(2.4,5+6*q.mouth)
    c.poly([(107,-62),(128,-64),(145,-66),(143,-66+h),(129,-63+h),(109,-61+h)],BLACK,INK,1.)
    for x in (114,121,128,135,141):
        yy=-62-(x-107)*.10
        c.line([(x,yy+1),(x,yy+max(1.,h-1))],STEEL_L,1.3)
    c.disk((83,-67),5.5,RED_D,INK,1.2)
    c.line([(80,-69),(86,-65)],RED_L,1.3)


def link(c,length,far):
    # Flat mechanical boom with reinforcing ribs. Art is rigid and reusable.
    beam(c,length,5.5 if far else 7.2,IRON if far else STEEL)
    c.line([(7,2),(length-7,2)],BLACK,1.8)
    for x in (9,length-9):rivet(c,x,0,2.3,BRASS)


def claw_base(c,far):
    box(c,-8,-8,11,8,IRON if far else STEEL,bevel=3)
    c.disk((6,0),5.5,BRASS_D,INK,1.3)
    c.disk((6,0),2.8,GOLD,INK,.8)


def claw_finger(c,upper,far):
    s=-1 if upper else 1
    c.poly([(0,0),(9,s*4),(18,s*13),(26,s*11),(31,s*5),(29,0),
            (24,s*3),(22,s*6),(16,s*6),(8,s*2),(0,s*5)],STEEL if far else STEEL_L,INK,1.5)
    c.line([(8,s*4),(18,s*10),(26,s*8),(29,s*4)],IRON,1.4)


PISTON_ROD_LENGTH = 59.


def drive_geometry(crank):
    """Three synchronized crank pins and the slider of the forward piston."""
    pins=tuple(add((x,0),polar(CRANK_THROW,crank)) for x in DRIVERS)
    pin=pins[-1]; guide_y=-10.
    crosshead=(pin[0]+math.sqrt(PISTON_ROD_LENGTH**2-(guide_y-pin[1])**2),guide_y)
    return pins,crosshead


def view_frame(q,face):
    q=replace(q,squint=round(q.squint,3),blink=round(q.blink,3),gaze=round(q.gaze,3),
              mouth=round(q.mouth,3),pressure=round(q.pressure,2))
    c=PartScene(sys.modules[__name__],subpixel=True)
    def world(p,body=True):return (CX+face*p[0],AXLE_Y+p[1]+(q.bounce if body else 0.))
    def mounted(name,p,paint,key=None,angle=0.,body=True,art_anchor=(0.,0.),*,parent=None):
        part(c,name,world(add(p,art_anchor),body),(name,face,key),paint,face,angle*face,
             anchor=(face*art_anchor[0],art_anchor[1]),parent=parent)
    def arm(name,root,goal,far):
        # The links are in local profile space, then reflected together.
        elbow,tip=two_bone_ik_points(root,goal,54.,59.,bend=-1.,fold_margin=10.,extension_margin=.8)
        for label,a,b,length in [('upper',root,elbow,54.),('lower',elbow,tip,59.)]:
            angle=direction_degrees(a,b)
            bearing=name+('_mount' if label=='upper' else '_elbow')
            mounted(name+'_'+label,a,lambda d,L=length:link(d,L,far),far,angle,parent=bearing)
        for label,p,bearing in [('mount',root,'tender'),('elbow',elbow,name+'_upper')]:
            track=name+'_'+label
            mounted(track,p,lambda d:d.disk((0,0),8.5 if label=='mount' else 6.5,IRON,INK,1.5),far,parent=bearing)
            mounted(track+'_pin',p,lambda d:d.disk((0,0),3.3,BRASS,INK,1.),far,parent=track)
        angle=direction_degrees(elbow,tip)
        mounted(name+'_claw',tip,lambda d:claw_base(d,far),far,angle,parent=name+'_lower')
        pivot=add(tip,rot((6,0),angle))
        for upper in (True,False):
            spread=(1-q.grip)*27
            finger_angle=angle+(-spread if upper else spread)
            mounted(name+('_finger_upper' if upper else '_finger_lower'),pivot,
                    lambda d,u=upper:claw_finger(d,u,far),(far,upper),finger_angle,parent=name+'_claw')
    # Near and far grapples share anatomy but are deliberately offset; the
    # far arm is drawn behind the tender and the near arm in front of it.
    arm('grapple_far',(-170,-85),(-204-49*q.reach,-139+68*q.reach),True)
    mounted('bogie',(0,0),bogie,body=False,parent='underframe')
    mounted('underframe',(0,0),chassis)
    mounted('tender',(0,0),tender,parent='underframe')
    mounted('cab',(0,0),cab,art_anchor=(-102,-100),parent='underframe')
    mounted('boiler',(0,0),boiler,parent='underframe')
    mounted('fittings',(0,0),fittings,art_anchor=(40,-130),parent='boiler')
    mounted('pilot',(0,0),pilot,parent='underframe')
    mounted('pressure_gauge',(65,-96),lambda d:pressure_gauge(d,q.pressure),round(q.pressure,2),parent='boiler')
    mounted('eye',(119,-96),lambda d:headlamp(d,blink=q.blink,squint=q.squint,gaze=q.gaze),(round(q.squint,3),round(q.blink,3),round(q.gaze,3)),parent='boiler')
    mounted('scarf_tails',(83,-67),scarf,angle=q.scarf,parent='bandana')
    mounted('bandana',(0,0),lambda d:bandana(d,q),round(q.mouth,3),parent='boiler')
    arm('grapple_near',(-192,-82),(-222-54*q.reach,-128+62*q.reach),False)
    # Every wheel remains rail-locked. Small wheels rotate in proportion to
    # radius, rather than sharing the driver's angular velocity.
    for i,(x,r) in enumerate(TRUCKS):
        mounted('truck_'+str(i),(x,RADIUS-r),lambda d,r=r:wheel(d,r,False),r,q.crank*RADIUS/r,False,
                parent='underframe')
    pins,crosshead=drive_geometry(q.crank)
    for i,x in enumerate(DRIVERS):
        mounted('driver_'+str(i),(x,0),lambda d:wheel(d,RADIUS,True),RADIUS,q.crank,False,parent='underframe')
    mounted('coupling_rod',pins[0],lambda d:beam(d,DRIVERS[-1]-DRIVERS[0],4.1,STEEL),body=False,parent='driver_0')
    for i,p in enumerate(pins):
        mounted('crank_pin_'+str(i),p,lambda d:d.disk((0,0),4.4,BRASS,INK,1.15),body=False,parent='driver_'+str(i))
    # Exact slider-crank: crosshead slides on a fixed horizontal guide. The
    # connecting rod retains its authored length at every crank angle.
    pin=pins[-1]; rod_len=PISTON_ROD_LENGTH
    mounted('slider_guide',(0,0),lambda d:box(d,108,-17,155,-4,IRON,INK,1.5),body=False,parent='underframe')
    ang=direction_degrees(pin,crosshead)
    mounted('piston_rod',pin,lambda d:beam(d,rod_len,3.7,STEEL_L),angle=ang,body=False,parent='driver_2')
    mounted('crosshead',crosshead,lambda d:box(d,-7,-5,7,5,BRASS,INK,1.2,2),body=False,parent='slider_guide')
    mounted('piston_cylinder',(151,-10),lambda d:box(d,-7,-10,12,10,BLACK,INK,1.6,2),body=False,parent='underframe')
    # Effects are independent of body bounds and never determine hit geometry.
    if q.damage>.02:
        def damage(d):
            d.line([(-55,-107),(-45,-94),(-51,-88),(-42,-76)],BLACK,2.7)
            d.line([(-54,-106),(-44,-94),(-49,-87)],STEEL_L,1.1)
            d.line([(91,-49),(100,-54),(108,-47),(117,-52)],BLACK,2.4)
            d.line([(-125,-82),(-114,-76),(-120,-64)],BLACK,2.2)
        mounted('damage',(0,0),damage,parent='underframe')
    # Small coherent smoke puffs, not a large unbounded sprite-sized cloud.
    for j in range(5):
        u=(q.time*(2 if q.steam>.75 else 1)+j/5)%1
        # Quantize shape/opacity so previews reuse puffs across clips.
        alpha=int(155*q.steam*(1-u)**.55)//12*12
        if alpha<12:continue
        size=round(4+10*u); dx=-(9+32*u)*(1.0+q.steam*.5); dy=-8-36*u
        p=(98+dx,-181+dy)
        def puff(d,size=size,alpha=alpha):
            d.oval((0,0),size,size*.62,(102,99,105,alpha),None)
            d.oval((-size*.30,-size*.24),size*.58,size*.45,(167,159,151,alpha),None)
        mounted('smoke_'+str(j),p,puff,(size,alpha),parent='fittings')
    if q.steam>.75 and q.pressure>.65:
        for j in range(3):
            u=(q.time*3+j/3)%1
            size=round(4+8*u);alpha=int(155*(1-u))//12*12
            if alpha<12:continue
            p=(136-23*u,-17-8*u)
            def vapor(d,size=size,alpha=alpha):
                d.oval((0,0),size,size*.57,(189,208,207,alpha),None)
                d.oval((-size*.26,-size*.17),size*.62,size*.39,(231,232,220,alpha),None)
            mounted('cylinder_steam_'+str(j),p,vapor,(size,alpha),parent='piston_cylinder')
    if q.sparks>.1:
        for j in range(4):
            p=(DRIVERS[0]-8-j*9*q.sparks,29-j*3*q.sparks)
            mounted('brake_spark_'+str(j),p,lambda d:star(d,(0,0),4.5,GOLD_L,RED_D,points=4),body=False,
                    parent='driver_0')
    return c.finish()


def render_frame(row,i,n):
    base = MIRROR_OF.get(row, row)
    face = -1 if row in MIRROR_OF else 1
    if base == 'transform':
        return transformation.frame_at(1. - phase(i, n, loop=False), face)
    value = pose(base, i, n)
    steam = value.steam * smooth(math.sin(math.pi * value.time) * 2.) if base == 'idle' else value.steam
    motion = transformation.TrainMotion(
        lean=value.bounce * .7,
        near_hand=(-78. * value.reach, -24. * value.reach),
        far_hand=(-46. * value.reach, -28. * value.reach),
        grip=.95 - .75 * value.reach * (1. - value.grip),
        crank=value.crank, pressure=round(.3 + value.pressure - .29, 2),
        blink=round(value.blink, 1), squint=round(.26 + value.squint - .15, 2),
        gaze=round(.35 + value.gaze, 2), exhaust=round(steam, 2),
        exhaust_phase=value.time, sparks=round(value.sparks, 2),
    )
    return transformation.frame_at(0., face, motion=motion)


def render_canonical(out_dir, **opts):
    if opts.get("look") is None:
        render(out_dir, **opts)
        return Path(out_dir) / f"{TARGET_NAME}_canonical_transparent.png"
    out = Path(out_dir) / f"{TARGET_NAME}.standalone_canonical.png"
    view_frame(pose('idle', 0, BASE_ROWS[0][1]), 1).save(out)
    return out

def render(out_dir,**opts):
    return transformation.render_form(out_dir, TARGET_NAME, ROWS, MIRROR_OF, render_frame,
                                      RAIL_BODY_BOX, ACTOR_METADATA)

TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA,
                         'render_canonical': render_canonical, 'canonical_looks': CANONICAL_LOOKS}}
