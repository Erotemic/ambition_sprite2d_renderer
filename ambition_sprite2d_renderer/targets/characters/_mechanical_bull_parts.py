"""Local artwork and dimensions for the Mechanical Bull family."""
from __future__ import annotations

import math

from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import vec
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L,
    STEEL, STEEL_L, beam, box, rivet,
)


GUN='#383d47'
GUN_L='#555e6a'
GUN_D='#262b34'
GREY='#8d959b'
GREY_L='#c2c7c9'
HORN='#e6d4af'
HORN_D='#ac987d'
HORN_L='#fff0cb'
LEATHER='#a04338'
LEATHER_D='#592c29'
LEATHER_L='#cf7860'
TEAL_D='#264e54'
EYE='#ff8c45'
FAR='#36323c'
PISTON='#cbd3ce'
UPPER, LOWER = 53., 51.
HOOF_BOTTOM=13.


def joint(c,r,far=False):
    c.disk((0,0),r,BLACK,INK,2.)
    c.disk((0,0),r-3,BRASS_D if far else STEEL,INK,1.3)
    c.disk((0,0),r*.67,GUN_D,INK,1.4)
    for a in (45,135,225,315):rivet(c,*vec(r*.73,a),1.6,BRASS)
    c.disk((0,0),r*.31,BRASS,INK,1.1)
    c.line([(-r*.13,-r*.12),(r*.14,r*.12)],GOLD_L,1.4)


def front_shell(c):
    # A buffalo-like withers hump and deep chest, built from one heavy
    # rounded casting. Curved sheet-metal boundaries, not random extrusion.
    curve(c,[(-24,-48),(-11,-61),(0,-76),(23,-81),(44,-91),(72,-80),(85,-62),
             (98,-51),(105,-31),(99,-9),(95,15),(77,31),(55,32),
             (22,37),(-7,27),(-24,15),(-37,-3),(-40,-30),(-24,-48)],GUN,INK,2.8)
    curve(c,[(-28,-30),(-25,-53),(8,-72),(29,-72),(50,-78),(73,-70),(82,-57),
             (75,-53),(66,-46),(54,-42),(20,-48),(-9,-43),(-28,-30)],GUN_L,INK,1.5)
    c.line([(-17,-48),(7,-64),(31,-70),(55,-70),(75,-59)],GREY,2.2)
    c.poly([(-32,7),(-8,16),(30,19),(65,15),(95,2),(77,31),(55,32),(22,37),(-7,27),(-24,15)],GUN_D,None)
    # Red painted chest band and cast steel protection around the neck.
    c.poly([(73,-67),(86,-57),(99,-38),(100,-22),(89,-16),(84,-34),(70,-51)],RED_D,INK,1.5)
    c.line([(78,-60),(90,-45),(96,-28)],RED_L,2.3)
    # Shoulder side plate receives the limb bearing, with the bolted trim
    # visible even when the leg folds back into the chassis.
    c.poly([(19,-45),(41,-61),(68,-58),(88,-35),(82,-9),(64,10),(31,10),(12,-8)],IRON,INK,2.4)
    c.poly([(26,-40),(43,-54),(64,-52),(80,-34),(74,-13),(61,2),(35,1),(20,-10)],GUN_L,INK,1.6)
    c.line([(30,-39),(46,-48),(62,-47),(75,-34)],GREY_L,2.)
    for x,y in [(23,-25),(43,-54),(66,-51),(79,-25),(61,3),(33,3)]:rivet(c,x,y,2.4,BRASS)
    # Vent assembly clear of the shoulder socket.
    c.poly([(-25,-37),(-5,-45),(12,-34),(9,-10),(-9,-4),(-25,-15)],BLACK,INK,1.6)
    for j in range(4):c.line([(-20+7*j,-31),(-18+7*j,-16)],GREY,2.5)
    c.line([(-22,-34),(-5,-40)],BRASS,1.6)
    for x,y in [(-29,-7),(-11,21),(11,28),(82,19),(93,-7)]:rivet(c,x,y,2.1)
    # Lower armored brisket.
    c.poly([(62,17),(89,10),(93,24),(80,38),(48,36),(41,27)],RED_D,INK,1.7)
    c.line([(49,29),(77,31),(87,21)],RED_L,1.7)


def rear_shell(c):
    # Smaller rump tapers rearward; the hinge is centered at x=0.
    curve(c,[(7,-43),(-18,-53),(-40,-59),(-62,-56),(-87,-54),(-105,-37),(-112,-19),
             (-118,2),(-106,23),(-88,24),(-65,31),(-27,24),(-7,14),
             (8,8),(18,-5),(15,-19),(16,-30),(12,-38),(7,-43)],GUN,INK,2.6)
    c.poly([(-107,-19),(-99,-32),(-82,-45),(-57,-47),(-27,-42),(-12,-31),(-20,-26),(-49,-32),(-80,-30),(-104,-10)],GUN_L,None)
    c.line([(-103,-24),(-90,-36),(-58,-43),(-24,-39)],GREY,2.1)
    c.poly([(-111,8),(-88,17),(-53,18),(-15,10),(8,-1),(8,8),(-7,14),(-27,24),(-65,31),(-88,24),(-106,23)],GUN_D,None)
    c.poly([(-100,-25),(-82,-39),(-54,-35),(-42,-14),(-48,9),(-69,22),(-92,13),(-103,-5)],IRON,INK,2.)
    c.poly([(-94,-23),(-80,-32),(-59,-30),(-49,-13),(-54,5),(-69,14),(-89,8),(-96,-5)],GUN_L,INK,1.4)
    c.line([(-90,-21),(-80,-28),(-62,-26)],GREY_L,2.1)
    for x,y in [(-94,-11),(-79,-32),(-58,-29),(-51,-11),(-67,14),(-90,7)]:rivet(c,x,y,2.4,BRASS)
    # Stripes follow the same shell instead of dangling off the hindquarters.
    c.poly([(-108,-10),(-101,-8),(-97,6),(-103,12),(-111,4)],RED,INK,1.3)
    c.line([(-107,-7),(-103,4)],RED_L,1.5)
    for x,y in [(-90,20),(-53,21),(-22,16),(-21,-38)]:rivet(c,x,y,2.)


def stirrup(c):
    box(c,-4,-3,4,30,LEATHER_D,bevel=2);c.line([(-2,1),(-2,25)],LEATHER_L,1.4)
    c.poly([(-10,29),(10,29),(15,48),(10,54),(-10,54),(-15,48)],BRASS_D,INK,2.)
    c.poly([(-6,34),(6,34),(10,46),(-10,46)],GUN_D,INK,1.4)
    c.line([(-11,48),(11,48)],GOLD,3.)
    rivet(c,0,30,2.2,GOLD)


def neck(c):
    # A short thick bellows with an armored top yoke. Its centerline is
    # aligned to the physical neck link, not a detached floating head.
    curve(c,[(-12,-26),(0,-30),(22,-29),(41,-25),(50,-20),(56,-8),(53,8),
             (49,23),(29,26),(15,24),(-3,23),(-15,11),(-16,-7),(-15,-16),(-14,-22),(-12,-26)],GUN_D,INK,2.4)
    for x in (2,15,28,41):
        c.poly([(x-4,-26),(x+2,-25),(x+7,-16),(x+8,15),(x+2,23),(x-4,22),(x,12),(x,-15)],IRON,INK,1.1)
        c.line([(x-1,-23),(x+3,-15),(x+4,13)],GREY,1.5)
    c.poly([(-13,-25),(-4,-34),(22,-32),(39,-23),(32,-17),(-5,-18)],GUN_L,INK,1.7)
    c.line([(-5,-29),(19,-28),(31,-23)],STEEL_L,1.6)
    c.line([(0,18),(31,21),(46,14)],BRASS_D,3.)


def horn(c,far):
    # Longhorn-inspired swept casting: broad base, an outward rise and a
    # pointed tip that curves UP and forward, not a recurved goat horn.
    fill=HORN_D if far else HORN
    curve(c,[(-12,4),(-18,-7),(-14,-24),(-1,-32),
             (12,-42),(28,-35),(41,-36),(52,-37),(63,-46),(66,-56),
             (69,-35),(53,-21),(38,-20),(25,-19),(15,-26),(7,-15),
             (5,-9),(10,1),(4,7),(-1,12),(-9,10),(-12,4)],fill,INK,2.3)
    c.line([(-9,-10),(-3,-25),(10,-32),(27,-30),(40,-30),(52,-35),(62,-45)],HORN_L if not far else HORN,2.0)
    c.poly([(-15,-3),(-13,-13),(-5,-18),(6,-12),(9,-4),(2,7),(-8,9)],BRASS_D,INK,1.6)
    c.line([(-11,-9),(-4,-13),(3,-10)],GOLD,2.1)
    rivet(c,-5,1,2.4,BRASS)
    c.line([(9,-33),(15,-25)],HORN_D if not far else BRASS_D,1.4)


def ear(c,far):
    curve(c,[(1,5),(-7,2),(-24,-5),(-27,-17),(-20,-22),(-5,-16),(6,-7),(7,-1),(5,4),(1,5)],GUN if not far else FAR,INK,1.7)
    c.poly([(-20,-16),(-11,-14),(-3,-6),(-14,-8)],RED_D,INK,1.)
    c.line([(-22,-17),(-12,-16),(-5,-10)],GREY,1.3)
    rivet(c,0,0,3,BRASS)


def eye(c,blink,mood):
    # A shaded lens set underneath the heavy brow, no decorative eye floating
    # above the casing. A variable lid conveys expression even at small size.
    c.poly([(-14,-8),(-6,-13),(12,-10),(16,0),(10,10),(-10,9),(-15,1)],BLACK,INK,1.8)
    ry=max(1.,6.8*(1-blink))
    c.oval((0,0),10.6,ry,TEAL_D,INK,1.1)
    if ry>2.:
        c.oval((1.7,.1),7.7,ry*.78,EYE,INK,.8)
        c.oval((3,.4),2.7,ry*.70,BLACK,None)
        c.disk((-1,-ry*.3),1.5,HORN_L,None)
    c.poly([(-14,-10),(-5,-13),(14,-8+4*mood),(13,-3+4*mood),(-12,-6)],GUN,INK,1.3)
    c.line([(-11,-10),(-5,-11),(11,-7+4*mood)],BRASS,1.8)


def nose_ring(c):
    pts=[(10*math.cos(math.tau*j/40),12*math.sin(math.tau*j/40)) for j in range(41)]
    c.line(pts,INK,5.3);c.line(pts,GOLD,3.3)
    c.line(pts[19:32],GOLD_L,1.3)
    c.disk((0,-10),3.6,BRASS_D,INK,1.1)


def upper(c,L,fore,far):
    # Heavy shoulder / thigh housing around a real actuator shaft.
    r=20 if fore else 15
    fill=FAR if far else GUN
    beam(c,L,8,IRON)
    c.poly([(-8,-r),(6,-r-5),(L-14,-r+1),(L-3,-10),(L+3,8),(L-11,r-1),(8,r+3),(-7,r-1)],fill,INK,2.3)
    c.poly([(8,-r+2),(L-15,-r+4),(L-7,-7),(L-10,7),(9,10),(3,1)],IRON,INK,1.5)
    c.line([(8,-r+3),(L-17,-r+6),(L-9,-7)],GREY if far else GREY_L,2.)
    box(c,13,-6,L-10,6,BLACK,bevel=3)
    box(c,16,-3,L-14,3,PISTON,INK,.8,2)
    for x in (8,L-10):rivet(c,x,9,2.1,BRASS)


def lower(c,L,fore,far):
    beam(c,L,8,GUN_D)
    c.poly([(-5,-12),(10,-15),(L-9,-10),(L+3,-6),(L+3,8),(L-12,13),(9,15),(-5,11)],FAR if far else GUN,INK,2.2)
    box(c,6,-9,L-10,9,BLACK,bevel=3)
    # Polished chrome rod and dark hydraulic cylinder read as different materials.
    box(c,9,-7,31,7,IRON,bevel=2)
    c.line([(11,-5),(29,-5)],GREY_L,1.7)
    box(c,29,-3,L-7,3,PISTON,INK,.9,1)
    c.line([(31,-1),(L-9,-1)],STEEL_L,1.4)
    box(c,L-14,-10,L-9,10,BRASS_D,bevel=1)
    for x in (5,L-8):rivet(c,x,0,2.5,BRASS)


def hoof(c,far):
    # Wide cloven steel shoe: no human boot or heel sticking out behind it.
    c.poly([(-13,-17),(9,-17),(16,-7),(21,7),(18,13),(-17,13),(-21,8),(-18,-5)],FAR if far else GUN,INK,2.2)
    c.poly([(-12,-12),(7,-12),(13,-5),(17,5),(-16,5),(-15,-5)],IRON,INK,1.4)
    c.line([(-10,-10),(6,-10),(12,-4)],GREY_L,1.9)
    c.poly([(-18,5),(19,5),(18,13),(-17,13)],BLACK,INK,1.5)
    # The two toe blocks have a real center cleft and recessed seam.
    c.line([(8,-2),(10,5),(10,13)],INK,2.1)
    c.line([(12,6),(15,6)],STEEL,1.6)
    rivet(c,-8,-3,2.1,BRASS)


def tail_link(c,L,far=False):
    beam(c,L,4.,IRON if not far else FAR)
    c.line([(4,-2),(L-4,-2)],GREY_L,1.3)
    c.disk((0,0),5.5,BRASS_D,INK,1.4);c.disk((0,0),2.2,BRASS,INK,.9)


def tail_tuft(c):
    # Segmented steel tail ends in a red leather lash like a rodeo tassel.
    c.poly([(-2,-3),(8,-8),(17,-8),(26,-1),(22,3),(26,9),(14,12),(3,6)],RED,INK,1.7)
    c.line([(6,-3),(15,-4),(22,0)],RED_L,1.8)
    c.line([(11,2),(19,9)],RED_D,1.5)
    box(c,-4,-5,4,5,BRASS,bevel=2)
