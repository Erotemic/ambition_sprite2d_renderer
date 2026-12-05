"""Soft travel gear: compressed rolled textiles and leather satchel."""
from functools import partial

from ._incidental_prop_art import PropArt, targets
from ._incidental_batch3_art import INK, cubic, curve, fold, line, part, roll


def satchel(c):
    base='#92704d'; shade='#6e503a'; hi='#bd9565'
    pts=curve([(-16,-11),(-11,-15),(10,-14),(15,-9),(17,3),(14,12),(5,15),(-12,13),(-17,5)],closed=True)
    c.poly(pts,base,INK,1.15)
    c.poly(curve([(7,-11),(14,-9),(15,6),(11,12),(5,13),(8,4)],closed=True),shade,None)
    # Body seam and flap are separate visible folds.
    flap=cubic((-16,-10),(-7,-14),(6,-14),(15,-10))+cubic((15,-10),(16,-1),(9,2),(5,3))[1:]+cubic((5,3),(-2,7),(-15,3),(-16,-10))[1:]
    c.poly(flap,'#a68055',INK,.95)
    line(c,[(-13,-8),(-4,-10),(7,-9),(12,-7)],hi,.85)
    line(c,[(-13,2),(-14,7),(-9,11),(6,12)],'#d0a775',.65)
    for x in range(-9,8,3):
        c.line([(x,11.5),(x+1.3,11.5)],'#e3bb85',.55)
    c.poly([(-2,-9),(2,-9),(3,7),(-1.8,8)],'#674a35',INK,.8)
    c.box((.5,4.3),2.5,2.4,'#c0a373',INK,.7,r=.6)
    c.box((.5,4.3),1.1,1.1,'#6b4b35',None,r=.25)
    # Handle, partially occluded by the flap.
    handle=cubic((-7,-12),(-7,-23),(6,-23),(6,-12))
    c.line(handle,INK,3.5); c.line(handle,'#9b754b',2.0)


def canvas_roll(size):
    return (part(size,(40,35),-3,roll,62,13,'#a89a79',201,cloth=True),)


def quilted(size):
    return (part(size,(39,36),-2,roll,57,14,'#657b8e',202,cloth=True,quilt=True),)


def travel(size):
    # Satchel has its own handle and fastener; the roll's own straps keep it
    # bound after separation. Whole objects are valid independently.
    return (part(size,(36,42),1,satchel),
            part(size,(32,23),-7,roll,46,9.2,'#7b8b62',203,cloth=True))


def mat(size):
    return (part(size,(42,31),-1,roll,65,10.8,'#ae9b68',204,cloth=True,mat=True),)


SPECS={
 'incidental_bedroll_canvas':((84,52),canvas_roll),
 'incidental_bedroll_quilted':((82,54),quilted),
 'incidental_travel_bundle':((70,62),travel),
 'incidental_mat_bundle':((86,46),mat),
}
ART={name:PropArt(size,partial(paint,size),'cloth',name=='incidental_travel_bundle') for name,(size,paint) in SPECS.items()}
TARGETS=targets(ART)
