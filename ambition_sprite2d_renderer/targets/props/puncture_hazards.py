"""Path-driven puncture traps, with one narrow DamageVolume per moving tip.

Up-facing authoring coordinates: the opaque cassette covers the entire
retracted head. Place it over solid terrain, not over a traversable passage.
The simulation translates the head; the sheet never animates a hitbox.
See puncture-placement.md for exact center paths and rotated variants.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
import random

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import catmull_rom_path


@dataclass(frozen=True)
class Style:
    label: str
    width: int
    height: int
    ink: str
    shadow: str
    mid: str
    light: str
    shine: str
    accent: str

    @property
    def head_size(self):
        return self.width, self.height

    @property
    def housing_size(self):
        return self.width + 16, self.height + 8

    @property
    def extension(self):
        # 8 px remain concealed at full extension.
        return self.height - 8


STYLES = {
    'iron': Style('Forged dungeon spike', 24, 56, '#292b31', '#484951', '#8c9295', '#c3c9c6', '#f2ede0', '#b08b57'),
    'spear': Style('Clockwork spear trap', 20, 72, '#302d2b', '#594c3e', '#927652', '#c4a674', '#f4dfac', '#e0a44c'),
    'bamboo': Style('Bamboo stake trap', 22, 64, '#35402a', '#566338', '#87964c', '#b3c16c', '#f5e1ab', '#c3a36a'),
    'thorn': Style('Bramble thorn', 24, 56, '#352a2e', '#573738', '#855348', '#be8265', '#efbda0', '#7e9a59'),
    'neural': Style('Cortex fang', 24, 60, '#4c2943', '#783b62', '#c27691', '#e9abb6', '#fff0d6', '#adf3e4'),
    'void': Style('Void splinter', 24, 64, '#14151a', '#292a30', '#52535b', '#a6a7af', '#f5f5ee', '#d6d6d5'),
    'fork': Style('Noodle fork trap', 28, 64, '#3d3533', '#77716b', '#aba9a3', '#d6d9d4', '#fff8e7', '#d2a451'),
}
# Image coordinates, starting from the up-facing original.
ROTATIONS = {'up': None, 'down': Image.Transpose.ROTATE_180,
             'left': Image.Transpose.ROTATE_90, 'right': Image.Transpose.ROTATE_270}
ROWS = [('idle', 1, 1000)]


def polygon(c, pts, fill, edge=None, w=1.0):
    c.poly(pts, fill, edge, w)


def line(c, pts, col, w=1.0):
    c.line(pts, col, w)


def rect(c, x0, y0, x1, y1, fill, edge=None, w=1.):
    polygon(c, [(x0,y0),(x1,y0),(x1,y1),(x0,y1)], fill, edge, w)


def smooth(pts):
    return catmull_rom_path(pts, closed=False, steps=6)


def bevel(c, x0, y0, x1, y1, p, face=None, k=2.):
    # Front orthographic silhouette with a shallow edge bevel.
    polygon(c, [(x0+k,y0),(x1-k,y0),(x1,y0+k),(x1,y1-k),
                (x1-k,y1),(x0+k,y1),(x0,y1-k),(x0,y0+k)], p.shadow, p.ink, 1.3)
    rect(c,x0+2,y0+2,x1-2,y1-2,face or p.mid)
    line(c,[(x0+2,y1-2),(x0+2,y0+2),(x1-2,y0+2)],p.light,1.1)
    line(c,[(x1-2,y0+3),(x1-2,y1-2),(x0+3,y1-2)],p.shadow,1.)


def bolt(c,x,y,p):
    c.disk((x,y),2.35,p.ink,None)
    c.disk((x-.18,y-.2),1.6,p.light,None)
    line(c,[(x-.9,y+.7),(x+.8,y-.7)],p.shadow,.7)


def collar(c,x,y,r,p,depth=7):
    bevel(c,x-r,y,x+r,y+depth,p,k=1.4)
    line(c,[(x-r+2,y+2),(x+r-2,y+2)],p.shine,.85)


def metal_blade(c,p):
    w,h=p.head_size; x=w/2
    # Broad forged base and two distinct sharpened faces.
    pts=[(x,1.2),(w-1.2,20),(w-2.2,h-7),(w-4.5,h-2),
         (4.5,h-2),(2.2,h-7),(1.2,20)]
    polygon(c,pts,p.mid,p.ink,1.4)
    polygon(c,[(x,2.5),(x-2,22),(x-2,h-8),(3.8,h-8),(2.8,21)],p.light)
    polygon(c,[(x,2.5),(w-2.7,21),(w-3.7,h-8),(x+2,h-8),(x+1,22)],p.shadow)
    line(c,[(x,4),(x-.6,25),(x-.6,h-8)],p.shine,1.4)
    line(c,[(3.6,25),(4.2,h-10)],p.shine,.65)
    for y in (30,38,46):
        line(c,[(x+3,y),(x+7,y-2)],p.light,.65)
    collar(c,x,h-9,w/2-1.4,p,7)


def spear(c,p):
    w,h=p.head_size; x=w/2
    # The dark shaft is almost as wide as the narrow contact rectangle.
    bevel(c,3.3,25,w-3.3,h-2,p,face='#8b6a43',k=1.2)
    for y in range(32,h-7,8):
        line(c,[(6,y),(w-6,y-1.7)],'#b29368',.7)
    collar(c,x,25,w/2-1.3,p,8)
    pts=[(x,1.3),(w-1.3,17),(w-4,24),(x+3,29),(x-3,29),(4,24),(1.3,17)]
    polygon(c,pts,'#b8bfc0',p.ink,1.3)
    polygon(c,[(x,2.5),(x,27),(4,22),(2.6,17)],'#f0eee0')
    polygon(c,[(x,2.5),(w-2.7,17),(w-4.8,23),(x,27)],'#6b747a')
    line(c,[(x,4),(x,25)],'#fff6d7',1.1)
    collar(c,x,h-9,w/2-1.3,p,7)


def bamboo(c,p):
    w,h=p.head_size; x=w/2
    pts=[(w-3,1.8),(w-1.5,22),(w-2,h-3),(2,h-3),(1.7,24)]
    polygon(c,pts,p.mid,p.ink,1.3)
    polygon(c,[(w-3,3.4),(w-3.7,19),(4,25),(4.4,20)],p.shine)
    polygon(c,[(4,25),(w-3.7,19),(w-5,h-4),(4.2,h-4)],p.mid)
    polygon(c,[(w-6.5,24),(w-2.6,22),(w-3,h-4),(w-6.2,h-4)],p.shadow)
    line(c,[(5.3,25),(5.8,h-5)],p.light,2.2)
    for y in (31,49):
        bevel(c,1.5,y-1.6,w-1.5,y+3.1,p,face=p.shadow,k=.9)
        line(c,[(3,y),(w-3,y)],p.light,.9)
    for xx in (8,11.5,15):
        line(c,[(xx,34),(xx+.6,45)],p.shadow,.55)
    line(c,[(w-4.5,6),(w-8,12),(w-11,19)],'#a98758',.75)


def thorn(c,p):
    w,h=p.head_size
    # A recurved thorn with a woody, nearly full-width stalk and sharp point.
    left=[(3,h-2),(2,39),(4,26),(9,15),(17,7),(22,1.5)]
    right=[(22,1.5),(19,13),(18,24),(22,37),(21,h-2)]
    outline=smooth(left)+smooth(right)[1:]
    polygon(c,outline,p.mid,p.ink,1.25)
    polygon(c,smooth([(5,h-4),(4.5,39),(7,26),(13,15),(21,4)])+
                smooth([(21,4),(14,22),(10,38),(9,h-4)])[1:],p.light)
    line(c,smooth([(19,17),(15,28),(17,38),(17,h-4)]),p.shadow,2.)
    line(c,smooth([(5,37),(8,26),(13,17),(19,8)]),p.shine,1.)
    for y,x in ((29,7),(38,4),(48,6)):
        line(c,[(x,y),(x+4,y-3)],p.shadow,.8)
    # Root binding is still part of the moving hazard.
    polygon(c,smooth([(3,h-9),(10,h-12),(20,h-9),(21,h-3),(3,h-3)]),p.shadow,p.ink,.9)
    line(c,[(6,h-6),(12,h-9),(18,h-6)],p.accent,1.5)


def neural(c,p):
    w,h=p.head_size; x=w/2
    # Curved enamel cusp, split enamel shading, living red-pink root.
    pts=smooth([(x+4,1.5),(x+8,14),(w-2,31),(w-3,45),(x+6,h-3),
                (x-7,h-3),(2,45),(2,30),(x-5,15),(x+4,1.5)])
    polygon(c,pts,'#ded1be',p.ink,1.2)
    polygon(c,smooth([(x+3,4),(x-5,17),(5,32),(6,44),(10,50),(x+1,31),(x+4,4)]),'#fff1d9')
    line(c,smooth([(x+7,17),(x+9,32),(x+7,45)]),'#b29a9d',1.8)
    polygon(c,smooth([(2,42),(6,38),(11,44),(17,39),(w-2,43),(w-3,h-3),(3,h-3),(2,42)]),p.mid,p.ink,1.)
    line(c,smooth([(5,45),(9,48),(10,h-5)]),p.light,2.)
    line(c,[(16,46),(15,h-4)],p.shadow,1.7)
    c.disk((8,h-8),1.5,p.accent,None)


def void(c,p):
    w,h=p.head_size; x=w/2
    pts=[(x+4,1.5),(w-1.4,22),(w-5,33),(w-1.6,45),(w-3,h-2),
         (3,h-2),(1.5,42),(5,28),(2,20)]
    polygon(c,pts,p.ink,'#777981',1.15)
    polygon(c,[(x+4,2.5),(x-1,20),(4,21),(x+1,32),(7,42),(7,h-3),(3.3,h-3),(2.5,42),(6,28),(3.2,20)],'#e7e7e3')
    polygon(c,[(x+4,2.5),(w-2.8,22),(w-6.3,33),(w-3,44),(w-4,h-3),(x+2,h-3),(x+4,45),(x+1,32),(x+5,20)],'#43454e')
    line(c,[(x-1,25),(x+4,34),(x+1,44),(x+4,51)],'#f4f4ef',.85)
    for xx,yy in ((15,25),(7,41),(17,48)):
        polygon(c,[(xx,yy-2),(xx+1.5,yy),(xx,yy+2),(xx-1.5,yy)],p.shine)


def fork(c,p):
    w,h=p.head_size; x=w/2
    # Three closely spaced long tines with a pronounced utensil shoulder.
    # The narrow gaps are decorative; one rectangular volume covers this head.
    pts=[(2,2),(7,1.5),(8.5,25),(11,27),(12,2),(16,2),(17,27),
         (19.5,25),(21,1.5),(26,2),(26,31),(23,39),(20,43),(20,h-2),
         (8,h-2),(8,43),(5,39),(2,31)]
    polygon(c,pts,p.mid,p.ink,1.35)
    polygon(c,[(4,4),(5.8,4),(6.8,27),(9,31),(11.5,32),(12.8,4),(14.2,4),
               (14.2,33),(13,40),(11,44),(11,h-4),(9,h-4),(9,42),(5,36),(4,30)],p.light)
    polygon(c,[(23,4),(25,4),(25,30),(22,38),(19,42),(19,h-4),(16,h-4),(16,43),(20,36),(22,30)],p.shadow)
    for a in (4.7,13.5,22.7): line(c,[(a,5),(a,25)],p.shine,.8)
    line(c,[(11,47),(11,h-5)],p.shine,1.)
    collar(c,x,h-9,8,p,7)


HEADS = {'iron':metal_blade,'spear':spear,'bamboo':bamboo,'thorn':thorn,
         'neural':neural,'void':void,'fork':fork}


def draw_housing(theme,p):
    w,h=p.housing_size; x=w/2; c=Canvas((w,h),4)
    # Deliberately opaque across the moving head's whole resting footprint.
    # A shallow bezel at the surface, visible deep cartridge in the wall.
    if theme in ('thorn','neural'):
        # Rounded, asymmetric root casing, rather than a mechanical cabinet.
        outline=smooth([(4,3),(2,12),(3,26),(1.9,39),(3.5,h-12),(7,h-3),
                        (x,h-2),(w-5,h-4),(w-2,h-15),(w-3,39),
                        (w-2,23),(w-4,8),(w-6,3)])
        polygon(c,outline,p.shadow,p.ink,1.15)
        # The resting head must be masked even at the organic edges.
        rect(c,6,2,w-6,h-3,p.shadow)
    else:
        bevel(c,1,0.8,w-1,h-1,p,k=2.4)
    rect(c,5,8,w-5,h-6,p.shadow)
    if theme=='iron':
        rng=random.Random(471)
        for yy in range(9,h-7,13):
            for xx in (6, x+1):
                ww=x-7; hh=min(11,h-7-yy)
                if hh<3: continue
                shade=rng.choice(('#797670','#908b81','#a19a8d'))
                rect(c,xx,yy,xx+ww,yy+hh,shade,p.ink,.55)
                line(c,[(xx+1,yy+1),(xx+ww-1,yy+1)],'#c4b7a3',.7)
        for xx in (5,w-5):
            bevel(c,xx-2.6,6,xx+2.6,h-4,p,face=p.mid,k=1)
            for yy in (13,h-12): bolt(c,xx,yy,p)
    elif theme=='spear':
        # Bronze mechanical cassette, riveted into a masonry wall.
        bevel(c,6,10,w-6,h-9,p,face=p.mid,k=2)
        for yy in range(16,h-15,8):
            rect(c,9,yy,w-9,yy+2.8,p.shadow)
            line(c,[(10,yy),(w-10,yy)],p.light,.7)
        bevel(c,x-5,h-20,x+5,h-9,p,face=p.shadow,k=1)
        c.disk((x,h-14),2.2,p.accent,p.ink,.8)
    elif theme=='bamboo':
        # Hardwood housing with four lashed bamboo struts.
        rect(c,5,8,w-5,h-5,'#63513a')
        for i in range(4):
            xx=6+(w-12)*i/3
            c.box((xx,h/2),3.4,(h-14)/2,p.mid,p.ink,.9,r=2)
            line(c,[(xx-1.5,10),(xx-1.5,h-8)],p.light,1.3)
            for yy in (22,42,60):
                if yy<h-8: line(c,[(xx-3,yy),(xx+3,yy)],p.shadow,1.4)
        for yy in (14,h-12):
            rect(c,2,yy-4,w-2,yy+4,'#59472f',p.ink,.85)
            for xx in range(3,w-2,4): line(c,[(xx,yy+3),(xx+2,yy-3)],p.accent,1.65)
    elif theme=='thorn':
        # Root sheath, irregular bark ridges and small living green seams.
        rect(c,4,6,w-4,h-5,p.shadow)
        for i in range(5):
            xx=5+(w-10)*i/4
            pts=smooth([(xx,7),(xx+1.8,19),(xx-1.2,33),(xx+2,47),(xx,h-4)])
            line(c,pts,p.mid,5.0);line(c,[(a-.9,b) for a,b in pts],p.light,1.3)
        for yy,sign in ((17,1),(35,-1),(49,1)):
            xx=7 if sign==1 else w-7
            line(c,smooth([(xx,yy+7),(xx+sign*8,yy),(xx+sign*12,yy-5)]),p.accent,1.5)
        line(c,smooth([(5,h-10),(10,h-5),(x,h-6),(w-8,h-7),(w-4,h-12)]),p.light,1.3)
    elif theme=='neural':
        # Layered gum and myelinated root fibres. No transparent gaps.
        rect(c,4,6,w-4,h-5,p.shadow)
        for i in range(4):
            xx=6+(w-12)*i/3
            pts=smooth([(xx,6),(xx+2,18),(xx-1,33),(xx+1,47),(xx,h-7)])
            line(c,pts,p.mid,7.0); line(c,[(a-1,b) for a,b in pts],p.light,1.7)
        for xx,yy in ((10,21),(w-11,34),(13,50),(w-12,h-11)):
            c.oval((xx,yy),2.7,4.1,p.shadow,p.ink,.7)
            c.oval((xx-.5,yy-.6),1.5,2.9,p.accent,None)
        c.box((x,5.1),x-2.5,4.2,p.mid,p.ink,1.,r=2.8)
        line(c,[(5,5),(w-5,5)],p.light,1.5)
    elif theme=='void':
        # A faceted black-and-white well, no purple glow.
        rect(c,4,5,w-4,h-5,p.ink)
        for pts in ([(4,8),(x+6,13),(x-4,28),(4,34)],
                    [(w-4,23),(x+1,31),(x+6,48),(w-4,56)],
                    [(4,h-19),(x-2,h-30),(x+5,h-10),(4,h-6)]):
            polygon(c,pts,p.mid)
            line(c,pts[:2],p.shine,1.)
        for yy in (17,40,h-12):
            polygon(c,[(x,yy-3),(x+2.5,yy),(x,yy+3),(x-2.5,yy)],p.shine)
        bevel(c,2,h-8,w-2,h-1,p,face=p.shadow,k=1.5)
    elif theme=='fork':
        # Brass-lined tiled kitchen trap, cream enamel face.
        rect(c,4,8,w-4,h-5,'#a39580')
        for yy in range(9,h-7,13):
            for xx in (5,x+1):
                rect(c,xx,yy,xx+x-6,min(yy+11,h-6),'#ded1ad','#85735b',.8)
                line(c,[(xx+1,yy+1),(xx+x-7,yy+1)],'#fff2ca',.8)
        bevel(c,x-5,11,x+5,h-8,p,face=p.accent,k=2.)
        for yy in (17,h-15): bolt(c,x,yy,p)
    # Surface collar, drawn last. The dark mouth is painted, not a hole
    # through which the always-enabled buried DamageVolume could show.
    if theme not in ('neural','thorn','void'):
        bevel(c,1,.8,w-1,8.8,p,face=p.light,k=1.1)
        rect(c,6,1.5,w-6,5.2,p.ink)
        line(c,[(7,5.6),(w-7,5.6)],p.shine,.9)
        for xx in (3.5,w-3.5): bolt(c,xx,4.5,p)
    else:
        c.box((x,4.5),x-1.4,3.7,p.mid,p.ink,1.,r=2.5)
        rect(c,6,1.7,w-6,4.6,p.ink)
        line(c,[(7,5.4),(w-7,5.4)],p.light,1.0)
    # Keep a transparent sampling border on the static casing. Its inner
    # face still covers the complete buried path.
    image=Image.new('RGBA',(w,h))
    # Opaque backing exactly behind the swept shaft, independent of rim AA.
    image.paste(p.shadow,(7,2,w-7,h-4))
    image.alpha_composite(c.finish().resize((w-2,h-2),Image.Resampling.LANCZOS),(1,1))
    return image


@lru_cache(maxsize=None)
def part_image(theme,part,direction='up'):
    p=STYLES[theme]
    if part=='head':
        c=Canvas(p.head_size,4); HEADS[theme](c,p); img=c.finish()
    else:
        img=draw_housing(theme,p)
    rotate=ROTATIONS[direction]
    return img if rotate is None else img.transpose(rotate)


def target(theme,part,direction):
    p=STYLES[theme]; suffix='' if direction=='up' else '_'+direction
    name=f'puncture_{theme}{suffix}_{part}'
    size=p.head_size if part=='head' else p.housing_size
    if direction in ('left','right'): size=size[::-1]
    tags=['prop','puncture',theme,'hazard' if part=='head' else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{p.label} {part} ({direction})'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(*_): return part_image(theme,part,direction)
    def anchors(*_):
        w,h=size
        return {'anchors':{'origin':{'x':w/2,'y':h/2},'center':{'x':w/2,'y':h/2}}}
    def render(out_dir,**_):
        out=build_sheet(target=name,rows=ROWS,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=False,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,ROWS,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(theme,part,direction) for theme in STYLES
             for direction in ROTATIONS for part in ('head','housing'))
