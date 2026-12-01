"""The circuit walk between the logic gates and the Echo Chamber deck."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .neural_props import NODE, PAL, PANEL, PANEL_LIGHT, TRACE


WALK = ((1424, 1552, 832), (1600, 1728, 768), (1808, 1936, 704))


def circuit_walk(canvas,_kit):
    """Circuit packages and connected, right-angle signal traces."""
    for left,right,top in WALK:
        canvas.put(canvas.mask(lambda p:p.poly([(left,top),(right,top),(right-10,top+17),(left+8,top+17)])),PANEL)
        canvas.put(canvas.mask(box(left,top,right,top+3)),TRACE)
        canvas.put(canvas.mask(box(left+6,top+5,right-6,top+11)),PANEL_LIGHT)
        canvas.put(canvas.mask(lambda p:[p.rect(x,top+6,x+4,top+10) for x in range(left+12,right-8,12)]),PANEL)
        for x in (left+14,right-14):
            canvas.put(canvas.mask(lambda p:p.line([(x,top+13),(x,top+30),(x+14,top+42)],6)),PANEL_LIGHT)
            canvas.put(canvas.mask(lambda p:p.line([(x,top+13),(x,top+30),(x+14,top+42)],2)),TRACE)
            canvas.put(canvas.mask(lambda p:p.ellipse(x,top+11,2.5)),NODE)
        mid=(left+right)/2
        canvas.put(canvas.mask(lambda p:p.poly([(mid+8,top+8),(mid-5,top+4),(mid-5,top+12)])),NODE)
    for pts in ([(1404,882),(1438,882),(1452,874)],[(1552,874),(1576,874),(1614,836),(1628,810)],[(1728,810),(1752,810),(1800,762),(1836,746)],[(1936,746),(1956,746),(1988,714)]):
        canvas.put(canvas.mask(lambda p:p.line(pts,5)),PANEL_LIGHT)
        canvas.put(canvas.mask(lambda p:p.line(pts,1.8)),TRACE)
        canvas.put(canvas.mask(lambda p:[p.ellipse(x,y,3) for x,y in (pts[0],pts[-1])]),NODE)


TARGETS = targets({
    "neural_weights_circuit_walk": Piece((1392, 675, 2000, 896), circuit_walk),
}, PAL)
