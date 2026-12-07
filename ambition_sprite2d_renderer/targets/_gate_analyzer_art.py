"""Rugged handheld gate analyzer, in grip-local design units (+x forward).

The held-art and standalone prop call the same shape emitter. No rasterized
item or alternate hand-painted version is needed.
"""
from __future__ import annotations
from ._authority_insignia import polygons

GRIP = (0., 0.)
TIP = (25., 0.)
BUTT = (-5., 0.)


def draw(poly, stroke, *, rear=False):
    """Emit polygon/line primitives in the common grip-local coordinate space."""
    def rect(x0,y0,x1,y1,col):
        poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],col)
    # Thick case in perspective, rubberized chamfered corners and handle.
    poly([(-5,-3.1),(3,-3.1),(6,-1.8),(6,1.8),(3,3.1),(-5,3.1),(-6,1.9),(-6,-1.9)],'#202633','#111923')
    rect(-4,-1.9,4,1.9,'#6b5240')
    stroke([(-4,-2.1),(4,-2.1)],'#a0805b',.55)
    for x in (-3.,-1.,1.,3.):stroke([(x,-1.7),(x,1.7)],'#342d2c',.55)
    poly([(4,-8),(7,-10),(23,-10),(25,-7.7),(25,7.7),(23,10),(7,10),(4,8)],'#374456','#18202b')
    poly([(5,-7.2),(7.7,-9),(22,-9),(23.6,-7.1),(23.6,7.1),(22,8.8),(7.7,8.8),(5,7.2)],'#667587')
    # Side rails, slightly projecting sensor head and rubber bumpers.
    for sign in (-1,1):
        poly([(6,sign*8.1),(8,sign*10.6),(20,sign*10.6),(22,sign*8.6)],'#29313b','#18202b')
        stroke([(8,sign*9.7),(20,sign*9.7)],'#82909d',.65)
        for x in (9.,12.,15.,18.):
            stroke([(x,sign*9.0),(x,sign*10.0)],'#121e2c',.5)
    # Recessed emitter port remains within the original tip anchor.
    poly([(21,-4),(24,-3.3),(25,0),(24,3.3),(21,4)],'#23313c','#18202b')
    poly([(23.0,-1.8),(24.6,0),(23.0,1.8),(22.3,0)],'#8dd9de')
    if rear:
        rect(7,-6.6,21.4,6.6,'#283445')
        rect(9,-5.2,19.8,5.2,'#475469')
        for x in (10.5,12.,13.5,15.,16.5,18.):
            stroke([(x,-3.6),(x,3.6)],'#23303f',.75)
        for pts in polygons(lambda x,y:(19.7-1.5*y,1.5*x)):
            poly(pts,'#d9b266')
    else:
        rect(7,-6.6,21.4,6.6,'#172b3b')
        rect(8,-5.7,20.5,5.7,'#21465b')
        # Projected gate diagnostic: triangular gate, internal lambda and range grid.
        for x in (9.5,12.,14.5,17.,19.5):stroke([(x,-5.4),(x,5.4)],'#2e6071',.25)
        for y in (-3.,0.,3.):stroke([(8.2,y),(20.3,y)],'#2e6071',.25)
        # Local +x is up when the tablet is held upright. Transform the seal accordingly.
        for pts in polygons(lambda x,y:(14.6-4.35*y,4.35*x)):
            poly(pts,'#9be5e4')
        # Three range contacts and a thin diagnostic sweep line. Keep them
        # distinct from the central emblem at handheld sprite scale.
        for x,y in ((19.8,0.),(10.2,-4.6),(10.2,4.6)):
            rect(x-.48,y-.48,x+.48,y+.48,'#e9be69')
        stroke([(8.5,-4.9),(12.3,-4.9)],'#70aab6',.4)
        stroke([(9,-4.7),(9,-2.7)],'#e9be69',.65)
        stroke([(9,2.7),(9,4.7)],'#e9be69',.65)
        for x in (10.,14.5,19.):rect(x-.75,7.15,x+.75,8.0,'#d9ad58')
    # Reinforced corners and brass status contacts.
    for x in (5.5,22.0):
        for sign in (-1,1):
            y=sign*8.1
            rect(x,y-.8,x+2,y+.8,'#b18a49')
            stroke([(x+.4,y),(x+1.55,y)],'#e9cf8c',.45)
    stroke([(18.5,-10),(20.0,-13.5),(22.,-14.)],'#18202b',1.75)
    stroke([(18.5,-10),(20.0,-13.5),(22.,-14.)],'#a6aeb3',.65)
