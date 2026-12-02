"""Leg tracks, coat, and body paint for the lion-bodied chimeras."""

import math

from ...authoring.rig import sub
from ...core.curves import bezier_segments
from ._imp_parts import bone


INK = '#382728'
FUR = '#b87a40'
GOLD = '#dfa45d'
PALE = '#ebc693'
SHADOW = '#8b5436'


def leg_track(near, fore, *, opposite=False):
    """Get the leg name for the same side of the body in each view."""
    side = 'near' if near != opposite else 'far'
    return f"{side}_{'fore' if fore else 'hind'}"


LEG_TRACK_PARENTS = {}
for near in (False, True):
    for fore in (False, True):
        prefix = leg_track(near, fore)
        parent = 'torso'
        for joint in ('upper', 'lower', 'wrist', 'paw'):
            track = f'{prefix}_{joint}'
            LEG_TRACK_PARENTS[track] = parent
            parent = track


def shape(c, start, *segments, fill, edge=INK, w=2.):
    c.poly(bezier_segments(start, segments, samples=15), fill, edge, w)


def line(c, pts, fill=INK, w=1.5):
    c.line(pts,fill,w)


def paw(c, name, at, *, view='side', angle=0.):
    """Broad feline paws; individual toe ridges, pads and hooked claws."""
    # Occlusion and geometry, not a different coat, distinguish far paws.
    fur, light, dark = FUR, GOLD, SHADOW
    with c.part(name,key=('paw',view),at=at,degrees=angle):
        if view == 'side':
            shape(c,(-14,-6),((-12,-13),(-2,-14),(7,-8)),
                  ((13,-7),(22,-7),(26,-2)),((29,2),(27,7),(21,7)),
                  ((15,8),(7,7),(1,7)),((-8,9),(-17,6),(-17,0)),
                  ((-17,-3),(-16,-5),(-14,-6)),fill=fur,w=2.)
            shape(c,(-12,-5),((-10,-10),(-2,-11),(5,-6)),
                  ((13,-6),(19,-5),(21,-2)),((15,1),(6,0),(-5,1)),
                  ((-9,1),(-13,-2),(-12,-5)),fill=light,edge=None)
            for x in (7,15,23):
                line(c,[(x-3,-2),(x-1,1),(x,5)],dark,1.3)
                shape(c,(x-2,4),((x+1,2),(x+5,4),(x+5,7)),
                      ((x+3,7),(x+1,8),(x,9)),((x-2,8),(x-3,6),(x-2,4)),fill='#483034',w=.8)
        else:
            shape(c,(-15,-6),((-12,-13),(7,-13),(14,-7)),
                  ((20,-4),(22,3),(18,6)),((12,9),(-8,9),(-15,6)),
                  ((-20,3),(-20,-2),(-15,-6)),fill=fur,w=2.)
            shape(c,(-13,-4),((-10,-10),(8,-10),(13,-4)),
                  ((11,0),(-9,1),(-13,-4)),fill=light,edge=None)
            for x in (-11,-3,5,13):
                line(c,[(x-2,-1),(x,2),(x,6)],dark,1.2)
                shape(c,(x-2,4),((x,2),(x+4,4),(x+4,7)),
                      ((x+2,8),(x,9),(x-1,8)),((x-3,7),(x-4,5),(x-2,4)),fill='#483034',w=.8)


def lion_upper(c,name,a,b,*,near,fore):
    """Local curved muscle raster, reused at every joint rotation/length."""
    dx,dy=sub(b,a)
    length=max(.5,math.hypot(dx,dy))
    r=18.0 if fore else 25.0
    r*=1.0 if near else .84
    L=44.0
    col, light, dark = FUR, GOLD, SHADOW
    with c.part(name,key=('upper',near,fore),at=a,
                degrees=math.degrees(math.atan2(-dx,dy)),scale_y=length/L):
        shape(c,(-r*.56,-9),((-r*1.02,-5),(-r*1.05,L*.20),(-r*.82,L*.48)),
              ((-r*.65,L*.75),(-r*.55,L*.90),(-r*.49,L+5)),
              ((-r*.12,L+10),(r*.27,L+8),(r*.48,L+3)),
              ((r*.53,L*.79),(r*.97,L*.50),(r*.96,L*.25)),
              ((r*.91,-6),(r*.33,-13),(-r*.56,-9)),fill=col,w=1.9)
        shape(c,(-r*.53,-3),((-r*.83,L*.08),(-r*.68,L*.39),(-r*.49,L*.62)),
              ((-r*.36,L*.49),(-r*.04,L*.24),(r*.13,L*.08)),
              ((r*.06,-6),(-r*.34,-9),(-r*.53,-3)),fill=light,edge=None)
        shape(c,(r*.80,L*.22),((r*.79,L*.51),(r*.51,L*.72),(r*.42,L+2)),
              ((r*.20,L+6),(r*.03,L+6),(-r*.04,L+3)),
              ((r*.13,L*.74),(r*.58,L*.57),(r*.80,L*.22)),fill=dark,edge=None)
        line(c,[(-r*.30,L*.57),(-r*.15,L*.71),(-r*.19,L*.85)],dark,1.4)


def leg(c, name, hip, knee, ankle, foot, *, near, fore, view='side', angle=0.):
    col, light = FUR, GOLD
    paw(c,name+'_paw',foot,view=view,angle=angle)
    bone(c,name+'_wrist',ankle,foot,8.7,8.,col,light,INK,bulk=1.0)
    bone(c,name+'_lower',knee,ankle,12.0 if fore else 13.5,8.8,col,light,INK,bulk=1.15)
    lion_upper(c,name+'_upper',hip,knee,near=near,fore=fore)


def torso(c, at, *, view='side', angle=0.):
    with c.part('torso',key=view,at=at,degrees=angle):
        if view == 'side':
            shape(c,(-101,-6),((-110,-24),(-96,-47),(-75,-48)),
                  ((-54,-55),(-28,-44),(-10,-39)),((16,-39),(42,-56),(63,-52)),
                  ((90,-47),(102,-27),(93,-4)),((93,16),(71,36),(50,36)),
                  ((12,32),(-7,20),(-32,25)),((-60,37),(-85,25),(-99,12)),
                  ((-105,5),(-104,0),(-101,-6)),fill=FUR,w=2.8)
            shape(c,(-91,-23),((-87,-39),(-67,-47),(-49,-39)),
                  ((-30,-32),(-5,-29),(18,-36)),((38,-43),(56,-47),(73,-42)),
                  ((60,-29),(41,-24),(22,-24)),((-14,-20),(-40,-27),(-64,-27)),
                  ((-78,-26),(-84,-20),(-91,-23)),fill=GOLD,edge=None)
            shape(c,(-78,11),((-58,21),(-45,16),(-20,15)),
                  ((7,13),(30,24),(55,25)),((60,36),(37,33),(12,28)),
                  ((-16,23),(-35,22),(-57,24)),((-70,22),(-78,17),(-78,11)),fill=PALE,edge=None)
            shape(c,(-92,-8),((-87,-27),(-67,-35),(-53,-21)),
                  ((-67,-16),(-76,-1),(-76,19)),((-89,17),(-95,6),(-92,-8)),fill=SHADOW,edge=None)
            shape(c,(35,-29),((47,-44),(76,-42),(85,-25)),
                  ((68,-25),(63,-8),(51,6)),((44,3),(38,-12),(35,-29)),fill=GOLD,edge=None)
            line(c,[(-81,-27),(-66,-12),(-70,7)],SHADOW,2.1)
            line(c,[(36,-32),(26,-18),(34,-5)],SHADOW,2.)
            for x,y in [(-85,-11),(-64,-24),(-41,-22),(-25,-16),(2,-14),(26,-10)]:
                line(c,[(x,y),(x+8,y+3),(x+13,y+1)],SHADOW,1.25)
        elif view == 'quarter':
            shape(c,(-96,-17),((-102,-41),(-80,-57),(-55,-49)),
                  ((-30,-47),(-19,-38),(5,-43)),((36,-56),(65,-50),(78,-26)),
                  ((94,-5),(75,24),(53,37)),((26,40),(2,27),(-18,25)),
                  ((-42,30),(-69,16),(-90,6)),((-98,-1),(-100,-9),(-96,-17)),fill=FUR,w=2.7)
            shape(c,(-84,-27),((-78,-46),(-62,-49),(-45,-42)),
                  ((-22,-32),(2,-32),(21,-41)),((39,-46),(59,-43),(66,-33)),
                  ((39,-24),(21,-21),(1,-23)),((-32,-22),(-55,-33),(-84,-27)),fill=GOLD,edge=None)
            shape(c,(-50,9),((-24,17),(-6,21),(16,19)),((34,20),(48,26),(56,34)),
                  ((29,34),(8,29),(-16,24)),((-36,20),(-46,15),(-50,9)),fill=PALE,edge=None)
            shape(c,(-83,-9),((-79,-32),(-57,-35),(-42,-20)),(( -53,-14),(-59,0),(-56,15)),
                  ((-72,11),(-83,4),(-83,-9)),fill=SHADOW,edge=None)
            line(c,[(-75,-27),(-60,-11),(-63,7)],SHADOW,2.)
        else:
            shape(c,(-58,-34),((-51,-59),(-23,-58),(0,-48)),
                  ((23,-58),(51,-59),(58,-34)),((72,-5),(65,26),(43,36)),
                  ((19,48),(-19,48),(-43,36)),((-65,26),(-72,-5),(-58,-34)),fill=FUR,w=2.7)
            shape(c,(-24,-20),((-14,-38),(14,-38),(24,-20)),
                  ((35,0),(32,26),(12,35)),((-9,41),(-29,28),(-30,9)),
                  ((-31,-3),(-29,-11),(-24,-20)),fill=PALE,edge=None)
            for s in (-1,1):
                line(c,[(s*40,-23),(s*35,-7),(s*36,12)],SHADOW,2.)
