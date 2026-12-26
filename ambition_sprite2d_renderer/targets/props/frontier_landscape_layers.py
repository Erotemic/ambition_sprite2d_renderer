"""Independent frontal desert landscape cards for the Western moon.

The cards supply silhouettes and illustrated material, not projected floors,
side faces or baked parallax. Place them in world depth with the scene composer.
"""
from functools import partial
from math import sin, cos, pi, sqrt
from random import Random

import numpy as np
from PIL import Image
from .math_town_interiors import LETTERS

from ...authoring import western_toon as west
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint


def planet(c):
    w,h=c.size
    west.paint(c, lambda p: west.planet(p,w*.5,h*.5,h*.33,5.0))


PROFILES={
 'table': [(0,.95),(.08,.81),(.18,.62),(.23,.25),(.28,.19),(.37,.20),(.43,.17),(.53,.18),(.61,.15),(.69,.18),(.72,.35),(.77,.61),(.86,.77),(1,.95)],
 'buttes': [(0,.95),(.12,.80),(.18,.55),(.22,.24),(.27,.21),(.31,.32),(.36,.68),(.43,.80),(.49,.75),(.55,.39),(.59,.12),(.64,.10),(.68,.16),(.71,.46),(.79,.73),(.91,.85),(1,.95)],
 'cliffs': [(0,.79),(.10,.64),(.13,.29),(.22,.26),(.34,.29),(.38,.37),(.51,.42),(.57,.65),(.68,.78),(.75,.57),(.81,.51),(.89,.66),(1,.89)],
 'ridge': [(0,.95),(.1,.74),(.24,.68),(.35,.52),(.44,.57),(.52,.45),(.64,.49),(.73,.62),(.86,.66),(1,.95)],
}


def mesa(c,kind):
    w,h=c.size
    knots=[(12+x*(w-24),12+y*(h-24)) for x,y in PROFILES[kind]]
    beds=west.EARTH if kind=='ridge' else west.SANDSTONE
    west.paint(c, lambda p: west.rock(p,knots,h-9,732+list(PROFILES).index(kind),beds,5.0))


def ground(c):
    w,h=c.size
    west.paint(c, lambda p: west.ground(p,[(12,14),(w-12,14)],h-9,294))


def verge(c):
    """A low bank in front, with a worn edge."""
    w,h=c.size
    top=[(12+(w-24)*i/12, 20+(h-44)*abs(i/6-1)**3) for i in range(13)]
    west.paint(c, lambda p: west.ground(p,top,h-9,418))


def scrub(c,kind):
    w,h=c.size
    if kind=='yucca':
        west.paint(c, lambda p: west.blades(p,w*.5,h-13,w*.8,h*.8,91,n=9))
    else:
        west.paint(c, lambda p: west.bush(p,w*.5,h-13,w*.8,h*.72,90,west.blend(west.LEAF,west.TURQUOISE,.45)))


def pole(c):
    w,h=c.size; x=w*.5; bottom=h-12
    c.poly([(x-8,bottom),(x-5,19),(x+5,19),(x+9,bottom)],'#73523e','#493b35',1.5)
    c.line([(x-2,24),(x-4,bottom-2)],'#bd8a60',2)
    for y in (43,75):
        c.box((x,y),w*.37,4,'#805f46','#493b35',1.6,r=1)
        for dx in (-w*.30,-w*.16,w*.16,w*.30):
            c.line([(x+dx,y-8),(x+dx,y)],'#483f37',3)
            c.oval((x+dx,y-8),4,5,'#69938a','#3a4d4b',1.1)
    c.line([(x-4,78),(x-20,49)],'#513e35',2)
    c.line([(x+4,78),(x+20,49)],'#513e35',2)


def sign(c, text):
    w,h=c.size; unit=min(3.3,(w-24)/(5.4*len(text)))
    left=(w-unit*(5.4*len(text)-1.4))/2; top=(h-6*unit)/2
    for i,ch in enumerate(text):
        for path in LETTERS.get(ch,[]):
            pts=[(left+(5.4*i+a)*unit,top+b*unit) for a,b in path]
            c.line([(x+.8,y+1) for x,y in pts],'#39362e',2.1)
            c.line(pts,'#e9d5ae',1.65)


def wire(c):
    w,h=c.size
    for off in (0,8):
        pts=[(10+i*(w-20)/60,14+off+(h-42)*sin(pi*i/60)) for i in range(61)]
        c.line(pts,'#5f5550',1.5)


GROUPS=(('gas_giant',(1000,640),planet,'air','backdrop'),
        *((kind,(850,350),partial(mesa,kind=kind),'stone','backdrop') for kind in PROFILES),
        ('street_cut',(1600,270),ground,'soil','terrain'),
        ('dry_verge',(680,360),verge,'soil','foreground'),
        ('sage',(160,95),partial(scrub,kind='sage'),'plant','foreground'),
        ('yucca',(140,180),partial(scrub,kind='yucca'),'plant','foreground'),
        ('telegraph_pole',(104,360),pole,'wood','backdrop'),
        ('telegraph_wire',(540,78),wire,'metal','backdrop'),
        ('inn_lettering',(260,36),partial(sign,text='THE LIE-DOWN INN'),'wood','middle'),
        ('mercantile_lettering',(260,36),partial(sign,text='HALFWAY MERCANTILE'),'wood','middle'),
        ('telegraph_lettering',(180,36),partial(sign,text='TELEGRAPH'),'wood','middle'),
        ('trestle_lettering',(400,36),partial(sign,text='SPROCKET ROW - OVER THE TRESTLE'),'wood','middle'),
        ('dry_dock_lettering',(365,36),partial(sign,text='DRY DOCK - BY RAIL'),'wood','middle'))
ART={'frontier_layer_'+name:flat_art(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'frontier_layer_'+name:role for name,size,paint,material,role in GROUPS}
TARGETS=targets(ART)
