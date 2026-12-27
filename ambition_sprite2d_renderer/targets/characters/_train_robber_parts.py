"""Shared Train Robber art, mechanical dimensions, and gripper attachments."""
from __future__ import annotations

from ...authoring.common_draw import draw_curve as curve
from ...authoring.part_hierarchy import PartPlacement
from ...authoring.rig import rotate_point as rot, vec as polar
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L,
    STEEL, STEEL_L, beam, box, rivet, worn,
)

DRIVER_RADIUS = 38.
CRANK_THROW = 15.
BOILER = '#373840'
BOILER_L = '#51535c'
BOILER_D = '#25262e'
# The jacket of a pressure vessel, from the line where it meets the sky to its belly.
JACKET = ((0., '#39424f'), (.1, '#66788a'), (.2, '#94a9b8'), (.3, '#64748a'), (.48, '#414c5b'),
          (.72, '#2a303b'), (.9, '#20232c'), (1., '#3d3335'))
BRASS_ROUND = ((0., '#8d6539'), (.2, '#e9c67e'), (.34, '#c99a55'), (.7, '#8a6239'), (1., '#5d4230'))
IRON_ROUND = ((0., '#3a3840'), (.2, '#85838c'), (.36, '#55535c'), (.7, '#312f37'), (1., '#25232a'))
GLASS = '#6b969b'
GLASS_D = '#344b54'
TEAL = '#82d5c8'
TEAL_D = '#477c7c'
CREAM = '#fff1c6'
COAL = '#29252a'


def tone_at(ramp, u):
    """Return the colour of a ramp at a place from zero to one."""
    for (a, first), (b, second) in zip(ramp, ramp[1:]):
        if u <= b:
            f = 0. if b == a else max(0., (u-a)/(b-a))
            pair = [[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in (first, second)]
            return '#' + ''.join('%02x' % round(x+(y-x)*f) for x, y in zip(*pair))
    return ramp[-1][1]


def round_strips(c, edges, ramp, count=18):
    """Shade a round thing with strips that lie along it.

    `edges(u)` gives the two ends of the strip at `u`, from the lit side (0)
    to the dark side (1). The strips overlap, so no seam shows when they turn.
    """
    livery = worn()
    ramp = livery.ramps.get(ramp) or [(u, livery.colours.get(tone, tone)) for u, tone in ramp]
    for i in range(count):
        a, b = i/count, min(1., (i+1.35)/count)
        (p0, p1), (q0, q1) = edges(a), edges(b)
        c.poly([p0, p1, q1, q0], tone_at(ramp, (i+.5)/count), None)


def round_box(c, x0, y0, x1, y1, ramp, *, across=False, edge=INK, w=1.6, count=10):
    """A band or a drum: lit at the top, or at the left if `across`."""
    if across:
        round_strips(c, lambda u: ((x0+(x1-x0)*u, y0), (x0+(x1-x0)*u, y1)), ramp, count)
    else:
        round_strips(c, lambda u: ((x0, y0+(y1-y0)*u), (x1, y0+(y1-y0)*u)), ramp, count)
    c.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], None, edge, w)


def lining(c, x0, y0, x1, y1, colour=GOLD, cut=5, w=1.4):
    """A painted line round a panel, with its corners cut in."""
    c.poly([(x0+cut, y0), (x1-cut, y0), (x1-cut, y0+cut), (x1, y0+cut), (x1, y1-cut), (x1-cut, y1-cut),
            (x1-cut, y1), (x0+cut, y1), (x0+cut, y1-cut), (x0, y1-cut), (x0, y0+cut), (x0+cut, y0+cut)],
           None, colour, w)


def wheel(c,r,driver):
    # Use the crank throw for the pin and the rod attachment.
    c.disk((0,0),r,INK,INK,2.)
    c.disk((0,0),r-1.6,STEEL_L,None)
    c.disk((0,0),r-3.6,STEEL,INK,1.2)
    c.disk((0,0),r-5.6,RED if driver else IRON,INK,1.3)
    c.disk((0,0),r-9.4,BLACK,INK,1.2)
    n=12 if driver else 7
    for i in range(n):
        a=360*(i+.5)/n
        c.poly([rot((6,-2.8),a),rot((r-8.6,-1.9),a),rot((r-8.6,1.9),a),rot((6,2.8),a)],RED if driver else STEEL,INK,1.0)
        c.line([rot((9,-1.),a),rot((r-10,-.7),a)],RED_L if driver else STEEL_L,1.0)
    if driver:
        # The counterweight is a crescent against the rim, opposite the
        # crank, so the spokes stay open to the light.
        c.poly([polar(r-6.4,a) for a in range(138,223,7)]+[polar(r*.62,a) for a in range(216,143,-9)],RED_D,INK,1.3)
        c.line([polar(r-9.,a) for a in range(146,215,8)],RED,1.4)
        c.poly([(-3,-8),(CRANK_THROW,-6.6),(CRANK_THROW,6.6),(-3,8)],RED_D,INK,1.3)
        c.disk((CRANK_THROW, 0),6.4,RED_D,INK,1.3)
    c.disk((0,0),r*.23,BRASS_D,INK,1.5)
    c.disk((0,0),r*.15,STEEL_L,INK,1.1)
    if driver:
        c.disk((CRANK_THROW, 0),5.2,BRASS,INK,1.3)
        c.disk((CRANK_THROW, 0),2.6,GOLD_L,INK,.8)


def headlamp(c, *, blink, squint, gaze):
    """Paint the headlamp with the selected eyelid and pupil position."""
    squint = min(1., squint + worn().squint)
    c.disk((0,0),22.,BLACK,INK,2.0)
    c.disk((0,0),19.4,BRASS_D,INK,1.5)
    c.disk((0,0),17.2,GOLD,INK,1.15)
    c.oval((0,0),14.8,14.8,GLASS_D,INK,1.2)
    ry=max(1.3,11.8*(1-blink)-max(0,squint)*4.2)
    c.oval((.2,1.1),13.5,ry,CREAM,INK,1.0)
    if ry>2.0:
        gx=3.1+4.7*gaze
        c.oval((gx,1.4),5.4,ry*.86,BRASS,INK,.9)
        c.oval((gx+1.15,1.4),2.4,ry*.68,INK,None)
        c.disk((gx-1.2,1.4-ry*.38),1.7,GOLD_L,None)
    # The upper metal eyelid moves with the squint.
    a=7*squint
    c.poly([(-14,-12),(-8,-15),(10,-14),(15,-10+a),(12,-7+a),(-12,-10-a*.45)],BLACK,INK,1.1)
    c.line([(-11,-14),(-2,-15),(10,-13)],STEEL_L,1.1)
    for p in ((-17,0),(17,0),(0,17)):rivet(c,*p,1.35,GOLD_L)


def scarf(c):
    curve(c,[(1,-3),(-9,-8),(-22,-5),(-33,-10),(-30,-3),(-33,0),(-38,1),
             (-27,6),(-13,3),(-2,5),(1,4),(3,0),(1,-3)],RED,INK,1.3)
    c.line([(-3,0),(-18,0),(-31,-6)],RED_L,1.2)
    curve(c,[(1,1),(-12,3),(-20,13),(-29,18),(-23,19),(-21,23),(-19,23),
             (-10,16),(-5,9),(3,5),(4,4),(4,1),(1,1)],RED_D,INK,1.2)


def pressure_gauge(c, pressure):
    """Paint the gauge needle at the pressure from zero to one."""
    c.disk((0,0),11.2,BRASS_D,INK,1.4)
    c.disk((0,0),8.5,GLASS_D,INK,1.1)
    for a in (210,250,290,330):
        c.line([polar(5.7,a),polar(7.3,a)],TEAL_D,1.1)
    c.line([(0,0),polar(6.3,210+120*pressure)],TEAL,1.7)
    c.disk((0,0),1.6,GOLD,INK,.8)
    c.line([(-4,-5),(1,-6)],GLASS,1.)


def joint(c,r,far=False):
    c.disk((0,0),r,BLACK,INK,2.0)
    c.disk((0,0),r-3,IRON if far else STEEL,INK,1.35)
    c.disk((0,0),r*.54,BRASS_D,INK,1.4)
    c.disk((0,0),r*.30,STEEL_L,INK,1.0)
    c.line([(-r*.22,-r*.15),(r*.22,r*.15)],IRON,1.4)


def stack(c):
    if worn().stack:
        return worn().stack(c)
    # A flared outlaw stack: a rolled iron body, a red band and a brass lip.
    half=((5,17),(0,17),(-16,19),(-34,15),(-46,17),(-59,26),(-65,28))
    for (y0,h0),(y1,h1) in zip(half,half[1:]):
        round_strips(c,lambda u:((h0*(2*u-1),y0),(h1*(2*u-1),y1)),IRON_ROUND,14)
    c.poly([(-h,y) for y,h in half]+[(h,y) for y,h in reversed(half)],None,INK,2.3)
    round_box(c,-17,-43,17,-36,((0.,RED_D),(.25,RED_L),(.5,RED),(1.,RED_D)),across=True,w=1.4)
    round_box(c,-29,-70,29,-61,BRASS_ROUND,across=True,w=1.8,count=14)
    c.oval((0,-70),29,4.6,BRASS_D,INK,1.8)
    c.oval((0,-69.6),23,3.,BLACK,INK,1.)
    round_box(c,-21,-13,21,-2,BRASS_ROUND,across=True,w=1.6,count=12)
    for x in (-14,0,14):rivet(c,x,-7.5,2.)


def shoulder(c,far):
    c.poly([(-37,-21),(-23,-35),(25,-35),(39,-19),(40,13),(30,27),(-29,26),(-41,12)],RED_D if far else RED,INK,2.5)
    c.poly([(-31,-19),(-20,-29),(24,-29),(34,-18),(32,-9),(-31,-9)],IRON,INK,1.6)
    c.line([(-31,-18),(-20,-27),(24,-27),(33,-18)],RED_L,2.3)
    box(c,-33,7,33,19,BLACK,bevel=4)
    for x in (-26,26):rivet(c,x,0,3.0,BRASS)
    c.disk((0,3),15,BRASS_D,INK,1.8)
    c.disk((0,3),10,IRON,INK,1.5)
    c.disk((0,3),5,STEEL_L,INK,1.1)


def upper_arm(c,L,far):
    beam(c,L,12,BOILER_D)
    box(c,8,-18,L-8,18,IRON if far else STEEL,bevel=6)
    box(c,13,-13,L-13,13,BOILER_D,bevel=4)
    box(c,15,-11,L-14,-4,BRASS_D,bevel=2)
    c.line([(18,-7),(L-18,-7)],GOLD,2.)
    c.line([(16,8),(L-17,8)],STEEL_L,2.2)
    for x in (15,L-15):rivet(c,x,0,2.8,BRASS)


def forearm(c,L,far):
    beam(c,L,15,BLACK)
    c.poly([(5,-21),(15,-26),(L-9,-27),(L+4,-17),(L+5,19),(L-6,26),(15,24),(5,17)],IRON if far else BOILER,INK,2.6)
    c.poly([(11,-19),(19,-22),(L-11,-22),(L-4,-15),(L-4,-9),(10,-9)],STEEL,INK,1.4)
    c.line([(15,-19),(L-12,-19)],STEEL_L,2.3)
    box(c,12,10,L-9,20,RED_D if far else RED,bevel=3)
    c.line([(16,13),(L-13,13)],RED_L,1.6)
    for x in (16,L-13):rivet(c,x,-1,3.,BRASS)
    box(c,L-13,-24,L-6,24,BRASS_D,bevel=2)
    c.line([(L-11,-20),(L-11,20)],GOLD,1.8)


def palm(c,far):
    c.poly([(-9,-17),(12,-23),(29,-20),(36,-10),(36,15),(26,23),(4,22),(-9,14)],IRON if far else BOILER,INK,2.4)
    box(c,4,-15,24,15,STEEL,bevel=4)
    box(c,7,-11,20,11,BOILER_D,bevel=3)
    rivet(c,14,0,4.,BRASS)
    c.line([(7,-12),(19,-12)],STEEL_L,2.)


def finger(c,L,far):
    c.poly([(-2,-6),(L-5,-7),(L+4,-2),(L+4,5),(L-3,9),(0,7)],IRON if far else STEEL,INK,1.8)
    c.line([(3,-4),(L-5,-4)],STEEL_L,1.7)
    rivet(c,3,0,2.1,BRASS)


def gripper_digits(name,wrist,angle,grip,*,first_tip_flexion=106.):
    """Return the digit placements and paint lengths for this wrist pose."""
    palm=PartPlacement(name+'_palm',wrist,angle)
    for i,y in enumerate((-13,0,13)):
        finger=palm.attach(name+'_finger'+str(i),offset=(29,y),degrees=(y/13)*(1-grip)*26)
        flexion=first_tip_flexion if i==0 else 106.
        yield finger,19
        yield finger.attach(name+'_tip'+str(i),offset=(17,0),degrees=flexion*grip),13
    yield palm.attach(name+'_thumb',offset=(9,-21),degrees=-43+35*grip),19


def thigh(c,L,far):
    beam(c,L,14,BOILER_D)
    c.poly([(5,-23),(18,-27),(L-12,-24),(L+4,-16),(L+4,17),(L-14,25),(17,24),(5,16)],IRON if far else BOILER,INK,2.3)
    box(c,12,-17,L-12,17,IRON,bevel=5)
    box(c,17,-11,L-18,11,BLACK,bevel=3)
    c.line([(20,-6),(L-20,-6)],STEEL_L,3.)
    for x in (17,L-17):rivet(c,x,0,3.0,BRASS)


def shin(c,L,far):
    # Piston guide and paired rails down the lower leg.
    beam(c,L,17,BLACK)
    c.poly([(2,-22),(18,-27),(L-6,-24),(L+5,-16),(L+6,18),(L-6,25),(17,25),(3,17)],IRON if far else BOILER,INK,2.5)
    box(c,10,-17,L-9,17,IRON,bevel=4)
    for y in (-10,10):c.line([(12,y),(L-12,y)],STEEL_L,3.0)
    box(c,14,-6,L-15,6,BOILER_D,bevel=2)
    for x in (17,L-15):rivet(c,x,0,2.9,BRASS)


def hat_front(c, fill, line, half=37):
    """The front of a brim, at the foot of the crown. It joins the two leaves
    at their own height, so the brim is one piece across the brow. Its ends
    have no outline, because the leaves go on from there."""
    top = [(-half,6.5),(-30,-1),(30,-1),(half,6.5)]
    foot = [(half,15.5),(24,17.5),(-24,17.5),(-half,15.5)]
    c.poly(top+foot, fill, None)
    c.line(top[:2], INK, 2.)
    c.line(top[2:], INK, 2.)
    c.line(foot, INK, 2.)
    c.line([(-half+3,9),(-20,12),(20,12),(half-3,9)], line, 1.7)
