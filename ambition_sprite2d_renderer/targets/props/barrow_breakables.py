"""Incidental funerary props for the Barrows.

Publish intact-only art for automatic fracture. Piles are the exception:
scatter their existing constituent bones with an authored presentation row,
using the same painted layers for both the pile and the full loose bones.
The catalog chooses material and presentation, and each placement chooses
whether to be breakable. No motion, drop, health or collision policy here.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import Callable

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet
from ._barrow_bone_art import BonePiece, draw_piece
from ._town_kit import Canvas as StoneCanvas
from .barrow_masonry import STONE, DARK_STONE, LIME, BRONZE, INLAY
from .fantasy_country_props import stone_face, polygon, line, rect
from .ceramic_vessels import Vessel, draw_vessel
from .breakable_vessels import vessel

B = BonePiece

# Back to front, with individual bones at different heights and orientations.
# A single source of truth for both the assembled heap and its released bones.
PILES = {
    'barrow_bone_pile': ((84, 43), (
        B('femur',(24,30),-15,.94,True), B('rib',(57,26),15,.92,True),
        B('small_bone',(60,34),5,.84), B('vertebra',(41,34),32,.86),
        B('skull',(39,22),-17,.89), B('small_bone',(20,36),11,.76))),
    'barrow_skull_cairn': ((79, 66), (
        B('femur',(40,55),-4,1.1,True), B('skull',(55,47),11,.89,True),
        B('front_skull',(24,46),-15,.91), B('front_skull',(39,20),8,.94),
        B('small_bone',(50,58),8,.9))),
    'barrow_long_bone_heap': ((99, 42), (
        B('femur',(31,20),26,1.06,True), B('femur',(57,25),-26,1.11,True),
        B('rib',(26,28),-17,1.04), B('femur',(50,32),-5,1.22),
        B('small_bone',(78,32),13,.88), B('vertebra',(20,33),-9,.88))),
    'barrow_ossuary_heap': ((111, 65), (
        B('femur',(28,42),-31,1.08,True), B('rib',(69,28),-18,1.05,True),
        B('femur',(80,43),27,1.05,True), B('front_skull',(42,24),-12,.96,True),
        B('femur',(39,51),10,1.25), B('skull',(78,40),13,.94),
        B('vertebra',(19,51),22,1.0), B('front_skull',(43,45),-9,.89),
        B('small_bone',(68,57),-8,.84), B('rib',(92,52),-43,.76))),
}

LOOSE = {
    'barrow_loose_skull': ((37,43), B('front_skull',(18.5,22),-4,1.0)),
    'barrow_loose_femur': ((48,19), B('femur',(24,9.5),-3,1.08)),
    'barrow_loose_rib': ((35,32), B('rib',(17.5,17),4,1.0)),
    'barrow_loose_vertebra': ((23,23), B('vertebra',(11.5,12),15,1.1)),
}


def pile_layers(size, pieces):
    return tuple(draw_piece(size, piece) for piece in pieces)


def assembled(size, layers):
    image = Image.new('RGBA', size)
    for layer in layers:
        image.alpha_composite(layer)
    return image


def presentation_recipe(name, size, pieces):
    """Publish complete bones, not raster partitions of their visible pixels."""
    def render(out_dir, **_):
        layers = pile_layers(size, pieces)
        idle = assembled(size, layers)
        # Lower quality tiers take a prefix: retain the largest bones first.
        debris = sorted(layers, key=lambda im: -sum(i*n for i,n in
                                                    enumerate(im.getchannel('A').histogram())))
        frames = {'idle': (idle,), 'fracture': debris}
        outputs = build_sheet(target=name, rows=[('idle',1,400),('fracture',len(debris),100)],
                              render_fn=lambda row,index,_: frames[row][index],
                              out_dir=out_dir,frame_size=size,auto_crop=False,trim=True)
        return [outputs[key] for key in ('canonical','canonical_transparent','spritesheet','yaml','ron','preview')]
    return {'render': render}


# Share the existing ceramic vessel profiles and painter. These variations
# retain the grave stone / bronze palette rather than household glazes.
URNS = {
    'barrow_ash_urn': Vessel((69,76),((0,.57),(.07,.59),(.17,.52),(.28,.73),
        (.44,1.),(.65,.94),(.83,.75),(.96,.55),(1,.58)),
        ('#998269','#c2aa87','#6d5745'),'incised',accent='#5d5141',lid=True),
    'barrow_funeral_urn': Vessel((82,106),((0,.47),(.07,.48),(.14,.31),(.26,.33),
        (.37,.73),(.49,1.),(.65,.93),(.8,.66),(.91,.40),(.96,.40),(1,.56)),
        ('#a66d4d','#c6986d','#754c3b'),'key','double',accent='#6d523e'),
    'barrow_ossuary_jar': Vessel((83,93),((0,.68),(.08,.72),(.18,.78),(.27,.91),
        (.43,1.),(.74,.95),(.90,.87),(1,.70)),
        ('#a09a7b','#c9b798','#6f6b53'),'glaze',glaze='#747b6a',accent='#504a3e',lid=True),
    'barrow_offering_bowl': Vessel((83,45),((0,1.),(.08,1.),(.22,.90),(.42,.74),
        (.66,.54),(.82,.43),(.92,.49),(1,.54)),
        ('#a27a52','#d5b587','#6c4e3b'),'rings',accent='#705844'),
}


def burial_vessel(name, spec):
    """Paint Barrow-specific incised decorations over the shared vessel art."""
    image = draw_vessel(spec)
    if name not in ('barrow_ash_urn', 'barrow_ossuary_jar'):
        return image
    w,h = spec.size
    c = Canvas(spec.size)
    cx = w/2
    cy = h*.60
    if name == 'barrow_ash_urn':
        # Repeated small lozenges echo the burial niche stone carvings.
        for dx in (-15, 0, 15):
            x=cx+dx
            c.poly([(x,cy-5),(x+4,cy),(x,cy+5),(x-4,cy)],'#6d5944',None)
            c.line([(x-3,cy),(x,cy-3),(x+3,cy)],'#c9ac82',.8)
    else:
        # A worn pale inlay follows the glazed central face.
        c.poly([(cx,cy-10),(cx+8,cy),(cx,cy+10),(cx-8,cy)],'#575d4e',None)
        c.line([(cx,cy-7),(cx+5,cy),(cx,cy+7),(cx-5,cy),(cx,cy-7)],'#c8ba91',1.15)
        c.line([(cx,cy-4),(cx,cy+4)],'#c8ba91',.9)
        for dx in (-15,15):
            c.line([(cx+dx-3,cy),(cx+dx+3,cy)],'#b0a583',1.)
    image.alpha_composite(c.finish())
    return image


def stone_coffer():
    # Same stone-face and bevel painter used for the royal tomb stonework.
    c = StoneCanvas('barrow_stone_coffer', 104, 64, ppu=1)
    stone_face(c,[(10,50),(94,50),(98,57),(94,61),(10,61),(6,57)],DARK_STONE,'base',bevel=1.1)
    stone_face(c,[(12,23),(92,23),(91,54),(13,54)],STONE,'face',bevel=2.1)
    rect(c,17,31,87,48,(76,68,55))
    for x in (24,52,80):
        polygon(c,[(x,33),(x+6,39.5),(x,46),(x-6,39.5)],(142,125,89))
        line(c,[(x-4,39.5),(x,35),(x+4,39.5)],1.0,INLAY)
    # Sloped, overhanging stone lid with an incised lozenge.
    stone_face(c,[(7,23),(18,12),(86,12),(97,23),(94,28),(10,28)],LIME,'lid',bevel=1.8)
    line(c,[(12,24),(92,24)],1.3,DARK_STONE)
    polygon(c,[(48,15),(52,12.7),(58,17.5),(52,21),(46,17.5)],BRONZE)
    line(c,[(48,17.5),(52,14),(56,17.5)],.85,INLAY)
    # Age cracks remain on the body, not as separate debris shapes.
    line(c,[(14,28),(21,35),(19,40),(24,45)],.95,DARK_STONE)
    line(c,[(88,47),(83,51),(85,54)],.8,DARK_STONE)
    return c.image()


def wood_reliquary():
    c = Canvas((90,58))
    ink='#4a3b32'; wood='#866348'; light='#ab8560'; shade='#634c3d'
    band='#a88c58'; brass='#d3b47c'; oxide='#6e786a'
    c.poly([(8,25),(82,25),(81,50),(77,54),(12,54),(9,50)],wood,ink,1.35)
    c.poly([(12,27),(78,27),(76,48),(14,48)],shade,ink,.9)
    for i,y in enumerate((30,36,42)):
        c.poly([(15,y),(75,y),(75,y+5),(15,y+5)], wood if i%2 else light,None)
        c.line([(18,y+2),(30,y+1),(42,y+3),(54,y+1),(72,y+2)],shade,.65)
    # Domed lid, its curved profile and front seam remain distinct from a crate.
    c.poly([(6,24),(11,14),(25,7),(65,7),(79,14),(84,24),(80,28),(10,28)],wood,ink,1.5)
    c.poly([(11,15),(26,9),(64,9),(77,15),(81,21),(10,21)],light,None)
    c.line([(10,23),(79,23)],shade,1.1)
    for x in (18,72):
        c.poly([(x-4,13),(x+3,9),(x+4,51),(x-3,51)],band,ink,.8)
        c.line([(x-2,14),(x-1,48)],brass,1.0)
        for y in (18,34,48): c.disk((x,y),1.3,oxide,ink,.5)
    c.poly([(38,24),(52,24),(54,33),(45,39),(36,33)],band,ink,1.1)
    c.disk((45,30),2.1,ink,None)
    c.line([(45,31),(45,34)],ink,1.2)
    # Absent jewels / faded decoration make this look like grave furniture.
    for x in (28,62):
        c.poly([(x,35),(x+4,39),(x,43),(x-4,39)],brass,ink,.6)
    return c.finish()


def censer():
    c = Canvas((59,64))
    ink='#4a3c2f'; bronze='#987548'; hi='#d1b37a'; shadow='#69563f'; patina='#688074'
    c.oval((29.5,57),17,3.2,shadow,ink,1.1)
    c.poly([(21,54),(25,44),(34,44),(38,54)],bronze,ink,1.2)
    c.poly([(7,31),(9,40),(16,47),(29.5,50),(43,47),(50,40),(52,31)],bronze,ink,1.4)
    c.poly([(12,32),(15,39),(23,44),(30,45),(30,48),(18,46),(10,39)],hi,None)
    c.line([(32,48),(42,45),(49,37)],patina,2.1)
    c.oval((29.5,30),22,4.7,shadow,ink,1.0)
    c.poly([(9,28),(15,17),(24,12),(35,12),(44,17),(50,28),(45,32),(14,32)],bronze,ink,1.4)
    c.line([(13,26),(17,18),(25,14)],hi,1.5)
    for x,y in ((17,24),(29.5,21),(42,24)):
        c.poly([(x-2.7,y),(x,y-3.8),(x+2.7,y),(x,y+3.3)],ink,None)
        c.line([(x-2.5,y+1),(x,y+3.1)],hi,.7)
    c.oval((29.5,11),5.1,4.5,bronze,ink,1.2)
    c.disk((29.5,11),2.1,ink,None)
    c.line([(9,33),(28,35),(48,33)],hi,1.1)
    return c.finish()


def votive_candles():
    c = Canvas((69,59))
    ink='#54483a'; clay='#8d7761'; wax='#cebb92'; light='#ebd6ab'; shade='#99846a'
    # Old unlit wax stubs, one low ceramic tray. No baked light or flame.
    c.oval((34.5,50),29,6.0,clay,ink,1.2)
    c.oval((34.5,48),25,4.0,'#635140',ink,.9)
    for x,top,w in ((18,23,7),(33,7,8),(49,18,6.5)):
        foot=49
        c.poly([(x-w,top),(x+w,top),(x+w,foot-2),(x+3,foot),
                (x-4,foot),(x-w,foot-3)],wax,ink,1.0)
        c.poly([(x+2,top),(x+w,top),(x+w,foot-2),(x+3,foot)],shade,None)
        c.oval((x,top),w,2.7,light,ink,.7)
        c.oval((x,top+.3),w*.57,1.3,shade,None)
        c.line([(x,top+.2),(x+.7,top-3)],ink,1.2)
        c.line([(x-w+2,top+4),(x-w+2,foot-5)],light,1.3)
        for dx,length in ((-w+1,8),(w-2,12)):
            c.line([(x+dx,top+1),(x+dx,top+length)],light,2.0)
            c.disk((x+dx,top+length),1.0,light,None)
    c.line([(9,52),(21,55),(48,55),(60,52)],'#a58a6c',1.1)
    return c.finish()


@dataclass(frozen=True)
class PropArt:
    size: tuple[int,int]
    paint: Callable[[],Image.Image]
    material: str


AUTOMATIC = {name: PropArt(size,partial(draw_piece,size,piece),'bone') for name,(size,piece) in LOOSE.items()}
AUTOMATIC.update({name: PropArt(spec.size,partial(burial_vessel,name,spec),'ceramic') for name,spec in URNS.items()})
AUTOMATIC.update({
    'barrow_stone_coffer': PropArt((104,64),stone_coffer,'stone'),
    'barrow_wood_reliquary': PropArt((90,58),wood_reliquary,'wood'),
    'barrow_bronze_censer': PropArt((59,64),censer,'metal'),
    'barrow_votive_candles': PropArt((69,59),votive_candles,'ceramic'),
})
PROP_ROLE = "interactable"
TARGETS = {name:vessel(name,art.size,art.paint) for name,art in AUTOMATIC.items()}
TARGETS.update({name:presentation_recipe(name,size,pieces) for name,(size,pieces) in PILES.items()})


# The scene preview can display existing breakable placements without
# substituting static decorative piles on the playable plane. These legacy
# painters produce their native raster; preview density resamples that art.
SCENE_ASSETS = {name: {'size': art.size} for name, art in AUTOMATIC.items()}
SCENE_ASSETS.update({name: {'size': size} for name, (size, _) in PILES.items()})


def source_frame(target, row, index, density=1):
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Barrow breakable preview supports the intact idle frame')
    if target in PILES:
        size, pieces = PILES[target]
        image = assembled(size, pile_layers(size, pieces))
    else:
        art = AUTOMATIC[target]
        size, image = art.size, art.paint()
    if density != 1:
        image = image.resize(tuple(n*density for n in size), Image.Resampling.LANCZOS)
    return image, size
