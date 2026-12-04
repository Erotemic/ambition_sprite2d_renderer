"""Parchment rolls, individually sealed letters and a leather document tube."""
from functools import partial
from math import sin, cos, tau

from ._incidental_prop_art import PropArt, targets
from ._incidental_batch3_art import cubic, line, light, dark, part, paper, roll, strap, INK


def tube(c):
    base='#8a6445'; shade='#5c422f'; hi='#b18b5a'
    # Local axis is horizontal, so the same projection can be rotated for storage.
    L,r=25,9
    top=cubic((-L+2,-r),(-12,-r-1),(12,-r-1),(L-3,-r))
    bottom=cubic((L-3,r),(12,r+1),(-12,r+1),(-L+2,r))
    c.poly(top+bottom,base,INK,1)
    c.poly([(-L+2,-r*.76),(L-4,-r*.82),(L-4,-r*.26),(-L+2,-r*.22)],hi,None)
    c.poly([(-L+2,r*.35),(L-4,r*.35),(L-3,r),(-L+2,r)],shade,None)
    for x in (-L+3,L-8):
        c.box((x,0),3,r+.7,'#9c8151',INK,.85,r=1.7)
        c.line([(x-1.4,-r+.4),(x-1.4,r-.5)],'#d7b875',.85)
        c.line([(x+1.5,-r+.8),(x+1.5,r-.8)],'#66513b',.7)
    c.oval((L-2,0),4.5,r,'#b69b72',INK,.95)
    c.oval((L-1.6,0),2.8,r*.69,'#76563d',None)
    c.oval((L-1.5,0),1.55,r*.48,'#cdb38a',None)
    for x in range(-13,13,3):
        c.line([(x,r*.54),(x+1.2,r*.54)],'#dfbb81',.65)
    # Real attachment loop, passing outside the tube on one side.
    pts=cubic((-16,-r+1),(-12,-r-14),(10,-r-14),(15,-r+1))
    c.line(pts,INK,3.4);c.line(pts,'#765438',2.2)
    for x in (-16,15):
        c.box((x,-r+1),2.4,2.1,'#ad9062',INK,.7,r=1)
    c.line([(-7,-3),(10,-3)],'#d1ac73',.75)
    c.line([(-3,1),(7,1)],'#684a36',.7)


def bundle(size):
    return (part(size,(31,33),-7,roll,44,7.4,'#d6c09a',81),
            part(size,(45,39),8,roll,46,8.2,'#e3cba3',82),
            part(size,(40,21),4,roll,39,7.6,'#e9d8b1',83))


def maps(size):
    return (part(size,(40,31),-6,paper,59,25,90,map_sheet=True),
            part(size,(24,26),-55,roll,32,5.7,'#e2d1ac',91,tied=False),
            part(size,(49,35),8,roll,44,6.9,'#dcc398',92))


def charter(size):
    return (part(size,(35,39),-70,tube),)


def parchments(size):
    return (part(size,(34,36),-13,paper,48,24,101),
            part(size,(47,37),14,paper,42,27,102,map_sheet=True),
            part(size,(39,23),-3,paper,45,25,103,seal=True))


SPECS={
 'incidental_tied_scroll_bundle':((76,54),bundle),
 'incidental_map_roll_pair':((80,50),maps),
 'incidental_charter_tube':((64,70),charter),
 'incidental_loose_parchments':((82,58),parchments),
}
ART={name:PropArt(size,partial(paint,size),'paper',name!='incidental_charter_tube') for name,(size,paint) in SPECS.items()}
TARGETS=targets(ART)
