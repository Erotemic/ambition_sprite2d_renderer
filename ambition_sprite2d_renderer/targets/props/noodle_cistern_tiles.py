"""Flat modular cistern masonry and coping, intentionally edge-filled tiles.

Unlike independent scenery silhouettes, these cover grid cells exactly. The
scene composer can repeat the logical frame in either axis. No water physics.
"""
from PIL import Image
from functools import lru_cache
from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._noodle_flat_art import rect, arc
from .noodle_temple_sanctuary import tile, TEAL, DOUGH, GILT

MORTAR='#354b45'


def masonry(c):
    w,h=c.size
    rect(c,0,0,w,h,MORTAR)
    # Pressed ravioli blocks, alternate courses within a seamless 32x32 tile.
    for y in (8,24):
        centers=(8,24) if y==8 else (0,16,32)
        for x in centers:
            tile(c,x,y,15,14,('#394e46','#60786c','#7f9985','#a6b69a'))
    # A restrained edge highlight, no simulated extrusion.
    c.line([(0,1),(w,1)],'#637d70',.6)


def paving(c):
    """A plan view of pressed stone slabs with no projected sides."""
    w,h=c.size
    rect(c,0,0,w,h,'#354b45')
    rect(c,1,1,w-1,h-1,'#657b6b','#4a6257',.7)
    rect(c,2.5,2.5,w-2.5,h-2.5,'#758979')
    c.line([(4,4),(w-4,4)],'#819483',.7)
    for x,y in ((8,12),(21,24),(25,8),(13,19)):
        c.disk((x,y),.65,'#647969',None)


def coping(c):
    w,h=c.size
    rect(c,0,0,w,h,'#665741')
    rect(c,0,0,w,3,'#c4ad74')
    rect(c,0,3,w,11,'#a08d5b')
    rect(c,0,11,w,h,'#685e42')
    for x in (8,24):
        c.disk((x,7),3.6,'#6a644b','#d3b984',.8)
        for i in range(6):
            import math
            a=math.tau*i/6
            c.line([(x,7),(x+2.6*math.cos(a),7+2.6*math.sin(a))],'#c1ad77',.65)
    c.line([(0,1),(w,1)],'#e4d4a0',.8)


PAINTERS={'noodle_cistern_masonry_tile': ((32,32),masonry),
          'noodle_cistern_coping_tile': ((32,16),coping),
          'noodle_cistern_paving_tile': ((32,32),paving)}
SCENE_ASSETS={name:{'size':size} for name,(size,_) in PAINTERS.items()}


@lru_cache(maxsize=12)
def _frame(name,density):
    size,draw=PAINTERS[name];c=Canvas(size,super_scale=3*density);draw(c)
    image=c.image.resize(tuple(n*density for n in size),Image.Resampling.LANCZOS)
    # Full coverage is intentional and required for repeated terrain cells.
    image.putalpha(Image.new('L',image.size,255))
    return image


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3): raise ValueError('Tile has one idle frame')
    return _frame(target,density),PAINTERS[target][0]


ART={name:PropArt(size,lambda name=name:(_frame(name,1),),'stone') for name,(size,_) in PAINTERS.items()}
ROLES={name:'middle' for name in ART}
TARGETS=targets(ART)
