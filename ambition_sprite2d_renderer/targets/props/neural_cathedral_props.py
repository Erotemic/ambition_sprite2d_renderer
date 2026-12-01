"""The moving deck and its supports at the west end of the memory gallery."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .neural_props import DENDRITE, FLESH, FLESH_DARK, FLESH_LIGHT, PAL, SPARK, branch, glow_bulb


def lift_fibres(canvas,_kit):
    """Paired organic lift fibres, with no change to the lift lane."""
    for x in (484,588):
        path=[(x,522),(x+3,626),(x-2,778),(x+1,924),(x,1024)]
        branch(canvas,path,11,FLESH_DARK)
        branch(canvas,path,6,DENDRITE)
        branch(canvas,[(xx+5,yy) for xx,yy in path],2,FLESH_LIGHT)
        for y in (538,644,752,864,968,992):
            canvas.put(canvas.mask(lambda p:p.ellipse(x,y,6,8)),FLESH_DARK)
            glow_bulb(canvas,x,y,3,SPARK,.65)
    branch(canvas,[(484,522),(541,518),(588,522),(615,545)],16,FLESH_DARK)
    branch(canvas,[(484,522),(541,518),(588,522),(615,545)],7,DENDRITE)


def memory_lift(canvas,_kit):
    """Deck top remains exactly x 8..120 at y 10."""
    canvas.put(canvas.mask(lambda p:p.poly([(8,10),(120,10),(113,23),(64,33),(15,23)])),FLESH_DARK)
    canvas.put(canvas.mask(lambda p:p.poly([(12,15),(116,15),(109,22),(64,29),(19,22)])),DENDRITE)
    canvas.put(canvas.mask(box(8,10,120,17)),FLESH)
    canvas.put(canvas.mask(box(8,10,120,12)),FLESH_LIGHT)
    canvas.put(canvas.mask(lambda p:[p.line([(x-5,17),(x,24),(x+5,17)],1.5) for x in (26,45,64,83,102)]),FLESH_DARK)
    for x in (26,45,64,83,102):
        glow_bulb(canvas,x,23,2,SPARK,.6)


TARGETS = targets({
    "neural_cathedral_lift_fibres": Piece((460, 510, 624, 1026), lift_fibres),
    "neural_cathedral_memory_lift": Piece((0, 0, 128, 40), memory_lift),
}, PAL)
