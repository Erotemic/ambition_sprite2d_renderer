"""Flat modular cistern masonry and coping, intentionally edge-filled tiles.

Unlike independent scenery silhouettes, these cover grid cells exactly. The
scene composer can repeat the logical frame in either axis. No water physics.
"""
from PIL import Image
from functools import lru_cache
from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._noodle_flat_art import rect, arc, clip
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


def entrance_pier(c):
    """Square entrance pier elevation; all four faces share this profile."""
    w,h=c.size
    stone=('#354b47','#526b61','#708778','#99a992')
    brass=('#665641','#9e8554','#c4ab70','#e4d09c')
    rect(c,0,0,w,h,stone[0])
    rect(c,5,0,w-5,h,stone[1])
    # A continuous square pier with recessed fluted pasta panels.
    for top,bottom in ((100,326),(334,560),(568,764)):
        rect(c,12,top,w-12,bottom,stone[0],stone[2],1.5)
        rect(c,19,top+7,w-19,bottom-7,stone[1])
        for x in (27,45,63,81,99,117):
            rect(c,x-4,top+14,x+4,bottom-14,stone[0])
            c.line([(x+3,top+15),(x+3,bottom-15)],stone[2],1.6)
        for y in (top+8,bottom-8):
            c.line([(22,y),(w-22,y)],stone[2],1.5)
    # The cap, base and segment seams remain rectangular in elevation.
    for y,hh in ((0,15),(16,12),(28,26),(56,12),(78,16),
                 (326,8),(560,8),(770,12),(797,12),(822,22),(846,18)):
        rect(c,0,y,w,y+hh,brass[1] if hh<=16 else stone[2])
        c.line([(0,y+1),(w,y+1)],brass[2] if hh<=16 else stone[3],1.4)
        c.line([(0,y+hh-1),(w,y+hh-1)],stone[0],1.2)
    for y in (65,789):
        tile(c,w/2,y,48,24,brass)
    # Frontal pressed ravioli stones on the capital and pedestal.
    for y in (39,813):
        for x in (23,72,121):
            tile(c,x,y,40,19,stone)


def entrance_lintel(c):
    """Repeatable frontal entablature, with straight edge moldings."""
    w,h=c.size
    stone=('#354b47','#526b61','#708778','#99a992')
    brass=('#665641','#9e8554','#c4ab70','#e4d09c')
    rect(c,0,0,w,h,stone[0])
    rect(c,0,10,w,h-12,stone[1])
    for y,hh in ((0,8),(10,5),(72,9),(84,12)):
        rect(c,0,y,w,y+hh,brass[1]);c.line([(0,y+1),(w,y+1)],brass[2],1.4)
        c.line([(0,y+hh-1),(w,y+hh-1)],stone[0],1)
    for x in (32,96):
        tile(c,x,44,53,47,stone)
        tile(c,x,44,27,25,brass)
        c.line([(x-8,44),(x+8,44)],brass[0],1.6)
        c.line([(x,36),(x,52)],brass[0],1.6)


def _fractured_pier(c, *, hanging):
    """A broken elevation, with no receding faces."""
    w,h=c.size
    full=Canvas((144,864),super_scale=c.s)
    entrance_pier(full)
    layer=Canvas(c.size,super_scale=c.s)
    top=0 if hanging else 864-h
    layer.image.alpha_composite(full.image.crop((0,top*c.s,w*c.s,(top+h)*c.s)))
    if hanging:
        edge=[(144,0),(144,h-92),(129,h-83),(120,h-50),(97,h-57),
              (80,h-16),(63,h-5),(46,h-37),(26,h-28),(19,h-70),(0,h-82),(0,0)]
        fractures=[[(144,h-92),(110,h-115),(92,h-156),(96,h-188)],
                   [(46,h-37),(59,h-80),(47,h-115),(68,h-137)]]
    else:
        edge=[(0,h),(0,62),(17,55),(23,22),(41,29),(56,5),(79,17),
              (94,52),(112,46),(126,91),(144,97),(144,h)]
        fractures=[[(56,5),(64,60),(48,99),(58,134)],
                   [(144,97),(111,119),(103,149),(75,159)]]
    for points in fractures:
        layer.line([(x+2,y) for x,y in points],'#85978a',2)
        layer.line(points,'#293f3d',3)
    clip(c,layer,edge)
    c.line(edge[1:-1],'#425a52',1.4)


def ruined_pier_base(c):
    _fractured_pier(c,hanging=False)


def ruined_pier_hanging(c):
    _fractured_pier(c,hanging=True)


PAINTERS={'noodle_cistern_masonry_tile': ((32,32),masonry),
          'noodle_cistern_coping_tile': ((32,16),coping),
          'noodle_cistern_paving_tile': ((32,32),paving),
          'noodle_cistern_entrance_pier': ((144,864),entrance_pier),
          'noodle_cistern_entrance_lintel': ((128,96),entrance_lintel),
          'noodle_cistern_ruined_pier_base': ((144,320),ruined_pier_base),
          'noodle_cistern_ruined_pier_hanging': ((144,440),ruined_pier_hanging)}
SCENE_ASSETS={name:{'size':size} for name,(size,_) in PAINTERS.items()}


@lru_cache(maxsize=12)
def _frame(name,density):
    size,draw=PAINTERS[name];c=Canvas(size,super_scale=3*density);draw(c)
    image=c.image.resize(tuple(n*density for n in size),Image.Resampling.LANCZOS)
    # Full coverage is intentional and required for repeated terrain cells.
    if name not in ('noodle_cistern_ruined_pier_base','noodle_cistern_ruined_pier_hanging'):
        image.putalpha(Image.new('L',image.size,255))
    return image


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3): raise ValueError('Tile has one idle frame')
    return _frame(target,density),PAINTERS[target][0]


ART={name:PropArt(size,lambda name=name:(_frame(name,1),),'stone') for name,(size,_) in PAINTERS.items()}
ROLES={name:'middle' for name in ART}
TARGETS=targets(ART)
