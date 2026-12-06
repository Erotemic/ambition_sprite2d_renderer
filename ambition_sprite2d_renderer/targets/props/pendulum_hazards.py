"""Rigid pendulum/rotor artwork, with authored attachment points.

The game owns motion and hit geometry. The three parts are separate static
prop sheets, plus a convenience rest-pose scenery target. No baked damage
clock or independent art-only swing is published. Coordinates are face-on,
in design pixels, with Y down.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import bezier_path


@dataclass(frozen=True)
class Style:
    label: str
    head_size: tuple[int, int]
    length: int                # pivot to head socket, not center of frame
    arm_width: int
    arm_kind: str
    colors: tuple[str, ...]    # ink, dark, face, highlight, edge, accent


STYLES = {
    'axe': Style('Executioner axe', (120, 104), 142, 20, 'chain',
                 ('#302d34','#4e505b','#92969e','#d6d6cc','#f1eee3','#906b45')),
    'anchor': Style('Corsair anchor', (120, 124), 132, 22, 'chain',
                    ('#293338','#3d5052','#687f7d','#b6c6ac','#d4d5b6','#bd9360')),
    'hammer': Style('Railway demolition hammer', (126, 88), 144, 30, 'bar',
                    ('#2c2f32','#4b4c50','#8e8270','#d0bea0','#eee0c5','#b87e39')),
    'cleaver': Style('Automaton chain cleaver', (112, 108), 142, 24, 'chain',
                    ('#252e3a','#434c60','#8299a4','#c3dadc','#e7f9f3','#e0ad48')),
    'crescent': Style('Lunar crescent', (120, 120), 134, 20, 'magic',
                      ('#45354c','#725176','#b7a0b9','#e9d6df','#fff2ca','#e6b86a')),
    'void': Style('Void sickle', (116, 120), 136, 20, 'void',
                  ('#0b0c10','#2d3037','#66676d','#c1c2c4','#f9f9f9','#ffffff')),
}
PIVOT_SIZE = (64, 56)
PIVOT = (32., 31.)
# 10 px of frame margin at each end; the attachment points are inside the
# frame, rather than on a clipped edge.
ARM_TOP = 10.
SOCKET_Y = 14.
PARTS = ('pivot', 'arm', 'head', 'rest')


def path(points):
    return bezier_path(points, samples=15)


def poly(c, pts, fill, edge=None, w=1.2):
    c.poly(pts, fill, edge, w)


def panel(c, x, y, X, Y, p, cut=4, face=None):
    ink, dark, mid, hi, edge, acc = p.colors
    pts=[(x+cut,y),(X-cut,y),(X,y+cut),(X,Y-cut),(X-cut,Y),(x+cut,Y),(x,Y-cut),(x,y+cut)]
    poly(c,pts,dark,ink,1.6)
    poly(c,[(x+cut,y+2),(X-cut,y+2),(X-2,y+cut),(X-2,Y-cut),(X-cut,Y-2),
            (x+cut,Y-2),(x+2,Y-cut),(x+2,y+cut)],face or mid)
    c.line([(x+2,Y-cut),(x+2,y+cut),(x+cut,y+2),(X-cut,y+2)],hi,1.15)
    c.line([(X-2,y+cut),(X-2,Y-cut),(X-cut,Y-2),(x+cut,Y-2)],dark,1.1)


def rune(c,x,y,r,col,k=0):
    c.line([(x,y-r),(x+r*.67,y),(x,y+r),(x-r*.67,y),(x,y-r)],col,1.2)
    c.line([(x-r*.8,y if k%2 else y-r*.35),(x+r*.8,y if k%2 else y+r*.35)],col,.85)


def pivot_image(theme):
    p=STYLES[theme]; ink,dark,mid,hi,edge,acc=p.colors
    c=Canvas(PIVOT_SIZE,4); x,y=PIVOT
    if theme in ('crescent','void'):
        poly(c,[(11,5),(53,5),(60,14),(54,36),(32,51),(10,36),(4,14)],dark,ink,1.6)
        c.line([(8,14),(13,8),(51,8),(56,14)],hi,1.1)
        c.disk((x,y),18,mid,ink,1.3); c.disk((x,y),14,dark,hi,1.1)
        for k in range(6):
            a=math.tau*k/6
            rune(c,x+12*math.cos(a),y+12*math.sin(a),3,edge,k)
        c.disk((x,y),6,ink,edge,1.5)
        c.oval((x-1.5,y-2),2,2.8,hi,None)
    else:
        panel(c,4,4,60,18,p,4,dark)
        for xx in (12,52): c.bolt((xx,11),3,hi)
        poly(c,[(14,16),(50,16),(55,27),(50,42),(42,49),(22,49),(14,42),(9,27)],mid,ink,1.6)
        c.line([(13,28),(18,19),(46,19),(51,27)],hi,1.3)
        if theme=='hammer':
            for i in range(3):
                xx=17+i*6; poly(c,[(xx,6),(xx+3,6),(xx-1,15),(xx-4,15)],acc)
        if theme=='cleaver':
            c.gear((x,y),15,10,0,dark,mid,ink)
            c.line([(13,26),(17,26)],acc,2.8)
            c.line([(47,26),(51,26)],acc,2.8)
        else:
            c.disk((x,y),16,dark,ink,1.5); c.disk((x,y),12,mid,hi,1.0)
        c.disk((x,y),7,ink,hi,1.2); c.disk((x,y),4,mid,None)
        c.line([(x-2,y+1),(x+2,y-1)],dark,1.2)
    return c.finish()


def arm_image(theme):
    p=STYLES[theme]; ink,dark,mid,hi,edge,acc=p.colors
    w=p.arm_width; h=p.length+20; c=Canvas((w,h),4); x=w/2
    y0=ARM_TOP; y1=y0+p.length
    if p.arm_kind=='chain':
        # Alternating face-on links and edge-on links. Transparent holes in
        # the chain, with a short overlap where adjacent links actually join.
        n=round(p.length/11); step=p.length/n
        # Paint the face-on rings before the edge-on bars, otherwise
        # punching the later ring's hole would erase the connecting link.
        for k in range(2,n,2):
            y=y0+k*step
            c.box((x,y),w*.36,step*.73,ink,None,r=w*.29)
            c.box((x,y),w*.30,step*.66,mid,None,r=w*.24)
            c.box((x,y),w*.15,step*.37,(0,0,0,0),None,r=w*.12)
            c.line([(x-w*.24,y+step*.28),(x-w*.26,y-step*.23),(x-w*.10,y-step*.50)],hi,1.15)
            c.line([(x+w*.24,y-step*.18),(x+w*.20,y+step*.43)],dark,1.)
        for k in range(1,n,2):
            y=y0+k*step
            c.box((x,y),3.0,step*.78,dark,ink,.8,r=2.4)
            c.box((x-.35,y),1.75,step*.69,mid,None,r=1.4)
            c.line([(x-1.1,y-step*.52),(x-1.1,y+step*.52)],hi,.95)
        for k in (0,n):
            y=y0+k*step
            c.oval((x,y),w*.32,4.1,mid,ink,1.1)
            c.disk((x,y),2.2,ink,None)
        if theme=='cleaver':
            for k in range(2,n,4):
                y=y0+k*step
                c.line([(x+w*.27,y-2),(x+w*.27,y+2)],acc,1.7)
    elif p.arm_kind=='bar':
        c.tube((x,y0),(x,y1),w*.29,mid,hi,dark,ink)
        c.box((x,(y0+y1)/2),w*.38,10,dark,ink,1.1,r=2.5)
        for y in (y0+15,y1-15):
            c.box((x,y),w*.38,7,mid,ink,1.3,r=2)
            c.bolt((x,y),3,hi)
        c.line([(x-2,y0+26),(x-2,y1-26)],dark,1.1)
        for y in (y0,y1): c.disk((x,y),5,mid,ink,1.2)
    else:
        # An opaque magical suspension spine; these aren't particle trails.
        c.tube((x,y0),(x,y1),2.4,dark,hi,ink,ink)
        for i in range(1,10):
            y=y0+i*p.length/10
            if theme=='void':
                poly(c,[(x,y-7),(x+5,y),(x,y+7),(x-4,y)],ink,edge,1.0)
                c.line([(x-1,y-4),(x+1,y+2)],hi,.9)
            else:
                c.disk((x,y),4.3,dark,acc,1.1); rune(c,x,y,3,edge,i)
        for y in (y0,y1): c.disk((x,y),4.8,dark,edge,1.2)
    return c.finish()


def socket(c,p,x,y, *, r=9):
    ink,dark,mid,hi,edge,acc=p.colors
    c.oval((x,y),r,r*.9,dark,ink,1.45)
    c.oval((x,y),r-2.3,r*.65,mid,hi,.9)
    c.disk((x,y),r*.38,ink,None)
    c.line([(x-2,y-3),(x+2,y-3)],hi,1.)


def axe(c,p):
    # Mirror the crescent cutting wings around their thick steel eye.
    ink,dark,mid,hi,edge,acc=p.colors
    wing=path([(0,43),(15,42),(30,32),(44,20),(57,39),(57,75),(45,95),
               (29,81),(14,72),(0,72),(0,63),(0,50),(0,43)])
    inner=path([(8,48),(24,47),(37,39),(45,31),(53,46),(52,71),(45,85),
                (32,76),(22,68),(8,67),(8,60),(8,52),(8,48)])
    for s in (-1,1):
        xf=lambda pts:[(60+s*x,y) for x,y in pts]
        poly(c,xf(wing),hi,ink,1.7); poly(c,xf(inner),mid,dark,1.1)
        c.line(xf(path([(45,24),(55,46),(54,72),(45,91)])),edge,2.4)
        poly(c,xf([(9,49),(33,40),(45,32),(49,45),(29,57),(9,60)]),hi)
        poly(c,xf([(9,63),(28,65),(44,80),(45,85),(30,75),(9,67)]),dark)
        c.line(xf([(14,50),(33,42),(43,34)]),edge,1.2)
        for i in range(3):
            x=28+i*5; y=56+i*3
            c.line(xf([(x,y),(x+3,y-1)]),dark,.7)
        c.line(xf([(18,67),(32,71),(42,80)]),dark,1.2)
        for x,y in [(37,47),(44,55),(24,61),(40,70)]:
            c.line(xf([(x-2,y+.4),(x+1,y-.6)]),hi,.7)
    c.tube((60,14),(60,88),8,acc,'#c29b6a','#624934',ink)
    panel(c,46,40,74,76,p,5,dark)
    c.bolt((54,49),3,hi);c.bolt((66,67),3,hi)
    c.box((60,88),11,4,dark,ink,1.3,r=2)
    socket(c,p,60,SOCKET_Y)


def anchor(c,p):
    ink,dark,mid,hi,edge,acc=p.colors
    # Curved flukes, with open water between the shaft and each point.
    shape=path([(60,107),(38,111),(13,95),(9,69),(4,64),(3,52),(7,44),
                (17,54),(26,65),(38,70),(31,72),(24,74),(19,73),
                (25,86),(39,93),(49,94),(56,78),(51,48),(53,29),
                (57,27),(63,27),(67,29),(69,48),(64,78),(71,94),
                (81,93),(95,86),(101,73),(96,74),(89,72),(82,70),
                (94,65),(103,54),(113,44),(117,52),(116,64),(111,69),
                (107,95),(82,111),(60,107)])
    poly(c,shape,mid,ink,1.8)
    c.line(path([(8,49),(15,56),(23,64),(34,69)]),edge,2.)
    c.line(path([(112,49),(105,56),(97,64),(86,69)]),edge,2.)
    c.line(path([(13,72),(19,94),(43,106),(60,104),(77,106),(101,94),(107,72)]),dark,3.1)
    c.line(path([(18,77),(27,90),(39,97),(51,98)]),hi,1.8)
    c.line(path([(69,98),(83,97),(94,90),(102,77)]),hi,1.6)
    c.line([(57,35),(57,79),(55,94)],hi,1.5)
    c.line([(65,43),(65,76),(68,94)],dark,2.2)
    c.line(path([(24,92),(34,100),(46,102),(55,101)]),mid,1.1)
    c.line(path([(65,101),(80,102),(92,96),(98,90)]),mid,1.1)
    c.box((60,37),34,5,acc,ink,1.5,r=2.5)
    for xx in (28,92):
        c.box((xx,37),5.5,8,dark,ink,1.15,r=1.5)
        c.line([(xx-2,31),(xx-2,42)],hi,1.1)
    for xx,yy in [(26,88),(43,100),(78,99),(96,86),(61,57),(64,73)]:
        c.line([(xx-2,yy),(xx+1,yy-1),(xx+3,yy+1)],acc,1.2)
    socket(c,p,60,SOCKET_Y,r=9)
    c.box((60,25),6,6,dark,ink,1.,r=2)


def hammer(c,p):
    ink,dark,mid,hi,edge,acc=p.colors
    c.tube((63,14),(63,72),10,dark,hi,ink,ink)
    panel(c,10,34,116,77,p,9)
    panel(c,4,31,23,80,p,5,dark)
    panel(c,103,31,122,80,p,5,dark)
    for x in (9,108):
        c.line([(x,37),(x,73)],hi,1.8)
        for y in (43,55,67): c.bolt((x+5,y),2.7,mid)
    # Solid forged striking faces, deep inset cheek with a brass maker plate.
    panel(c,30,41,96,70,p,4,dark)
    panel(c,46,43,80,63,p,3,acc)
    c.line([(51,48),(75,48)],hi,1.)
    c.line([(53,52),(73,52)],ink,1.2)
    c.line([(57,56),(69,56)],ink,1.)
    for x in (34,91): c.bolt((x,47),3,hi);c.bolt((x,64),3,hi)
    c.line([(26,34),(100,34)],edge,1.4)
    c.line([(27,74),(99,74)],dark,1.3)
    socket(c,p,63,SOCKET_Y,r=10)


def cleaver(c,p):
    ink,dark,mid,hi,edge,acc=p.colors
    # Compact squared guillotine, cutting edge at the lower outside corner.
    outer=[(15,33),(79,27),(101,37),(107,67),(94,95),(8,104),(7,53)]
    poly(c,outer,hi,ink,1.8)
    poly(c,[(18,39),(79,34),(94,42),(99,66),(88,84),(16,93),(14,54)],mid,dark,1.2)
    poly(c,[(14,54),(17,93),(88,84),(94,77),(91,89),(11,99)],edge)
    c.line([(10,101),(93,92),(104,69)],edge,2.1)
    panel(c,36,27,76,65,p,5,dark)
    for x in (44,68): c.bolt((x,36),3,hi); c.bolt((x,56),3,hi)
    c.box((56,44),6,5,ink,None,r=2)
    c.disk((56,44),2.8,acc,None)
    for k in range(3):
        x=24+k*8;poly(c,[(x,72),(x+4,72),(x-1,82),(x-5,82)],dark)
    c.line([(82,40),(90,45),(94,62)],hi,1.4)
    c.tube((56,14),(56,30),7,dark,hi,ink,ink)
    socket(c,p,56,SOCKET_Y,r=9)


def crescent(c,p,void=False):
    ink,dark,mid,hi,edge,acc=p.colors
    x=p.head_size[0]/2
    # Broad curved edge with a concave inner face. The hanging eye is
    # integral to the blade, not floating at the center of the open crescent.
    outer=path([(x,23),(34,15),(12,30),(8,53),(2,85),(23,111),(53,114),
                (84,117),(107,95),(110,65),(99,79),(82,88),(63,86),
                (41,84),(28,70),(32,50),(36,36),(48,27),(x,23)])
    inner=path([(x-8,24),(33,22),(16,36),(14,56),(10,81),(28,101),(53,106),
                (78,111),(99,91),(104,77),(91,88),(78,94),(63,92),
                (40,90),(21,72),(26,49),(31,36),(40,29),(x-8,24)])
    poly(c,outer,edge if not void else hi,ink,1.8)
    poly(c,inner,mid if not void else ink,dark if not void else edge,1.)
    c.line(path([(x-8,27),(24,23),(8,47),(9,69),(10,97),(39,113),(60,112),
                 (84,112),(104,88),(110,65)]),edge,2.0)
    if not void:
        c.line(path([(29,38),(14,64),(26,96),(57,101),(78,105),(91,92),(99,83)]),acc,1.5)
        for k,(xx,yy) in enumerate([(19,58),(22,80),(35,95),(56,102),(78,97)]):
            rune(c,xx,yy,4,edge,k)
        c.oval((37,44),3,6,acc,ink,1.,angle=29)
    else:
        # Black blade, sharp silver boundary and thin fractured white veins.
        for pts in [[(17,49),(21,60),(17,67),(22,76)],[(31,91),(41,94),(45,102)],
                    [(65,104),(69,98),(79,96),(81,92)]]:
            c.line(pts,edge,1.2)
        c.line([(14,53),(11,65),(15,77)],hi,1.4)
    # The short suspension yoke connects to the thick horn of the crescent.
    c.tube((x,SOCKET_Y),(x-7,28),5.6,dark,hi,ink,ink)
    socket(c,p,x,SOCKET_Y,r=8.5)


@lru_cache(maxsize=None)
def head_image(theme):
    p=STYLES[theme]; c=Canvas(p.head_size,4)
    if theme=='axe': axe(c,p)
    elif theme=='anchor': anchor(c,p)
    elif theme=='hammer': hammer(c,p)
    elif theme=='cleaver': cleaver(c,p)
    else: crescent(c,p,theme=='void')
    return c.finish()


def part_size(theme,part):
    p=STYLES[theme]
    if part=='pivot': return PIVOT_SIZE
    if part=='arm': return p.arm_width,p.length+20
    if part=='head': return p.head_size
    if part=='rest': return max(p.head_size[0],PIVOT_SIZE[0]),int(PIVOT[1]+p.length-SOCKET_Y+p.head_size[1])
    raise KeyError(part)


def anchors(theme,part):
    p=STYLES[theme];w,h=part_size(theme,part)
    out={'origin':(w/2,h/2),'center':(w/2,h/2)}
    if part=='pivot': out['pivot']=PIVOT
    elif part=='arm':out.update(pivot=(w/2,ARM_TOP),socket=(w/2,ARM_TOP+p.length))
    elif part=='head':out['socket']=(w/2,SOCKET_Y)
    else:out.update(pivot=(w/2,PIVOT[1]),socket=(w/2,PIVOT[1]+p.length))
    return out


@lru_cache(maxsize=None)
def part_image(theme,part):
    if part=='head':return head_image(theme)
    if part=='pivot':return pivot_image(theme)
    if part=='arm':return arm_image(theme)
    p=STYLES[theme]; w,h=part_size(theme,part)
    out=Image.new('RGBA',(w,h))
    out.alpha_composite(part_image(theme,'arm'),((w-p.arm_width)//2,int(PIVOT[1]-ARM_TOP)))
    out.alpha_composite(part_image(theme,'head'),((w-p.head_size[0])//2,int(PIVOT[1]+p.length-SOCKET_Y)))
    out.alpha_composite(part_image(theme,'pivot'),((w-PIVOT_SIZE[0])//2,0))
    return out


ROTOR_SIZE=(144,144)


def rotor_image(part):
    # Independent hub and balanced, three-winged rune cutter. Rigid rotation
    # belongs to a runtime transform; the authoring preview rotates this part.
    c=Canvas(ROTOR_SIZE,4); x=y=72
    ink,dark,mid,hi,edge,acc=STYLES['crescent'].colors
    if part in ('blades','rest'):
        wing=path([(12,-8),(26,-14),(44,-34),(48,-61),(69,-44),(70,-18),(51,2),
                   (39,17),(21,23),(9,15),(8,9),(9,-1),(12,-8)])
        face=path([(17,-5),(32,-14),(48,-37),(49,-51),(62,-36),(62,-18),(47,-3),
                   (33,12),(23,16),(15,11),(15,6),(16,0),(17,-5)])
        for k in range(3):
            a=math.tau*k/3; co=math.cos(a);si=math.sin(a)
            xf=lambda pts:[(x+u*co-v*si,y+u*si+v*co) for u,v in pts]
            # The entire cutter must stay within its 68px nominal radius.
            def shrink(pts):return [(u*.84,v*.84) for u,v in pts]
            poly(c,xf(shrink(wing)),hi,ink,1.6);poly(c,xf(shrink(face)),mid,dark,1.0)
            c.line(xf(shrink(path([(48,-60),(67,-43),(69,-18),(51,2)]))),edge,2.1)
            c.line(xf(shrink([(20,-4),(35,-15),(46,-33)])),acc,1.4)
            for u,v in [(32,3),(43,-11),(51,-29)]:
                xx,yy=xf([(u*.84,v*.84)])[0];rune(c,xx,yy,3.5,edge,k)
        c.disk((x,y),17,dark,ink,1.6)
    if part in ('hub','rest'):
        c.disk((x,y),19,dark,ink,1.6); c.disk((x,y),15,mid,acc,1.3)
        for i in range(6):
            a=math.tau*i/6; rune(c,x+11*math.cos(a),y+11*math.sin(a),3,edge,i)
        c.disk((x,y),5,ink,edge,1.1)
    return c.finish()


def target(theme,part):
    is_rotor=theme=='rotor'; label='Runic rotor' if is_rotor else STYLES[theme].label
    name=f'pendulum_{theme}_{part}'
    size=ROTOR_SIZE if is_rotor else part_size(theme,part)
    rows=[('idle',1,1000)]
    tags=['prop','pendulum_hazard',theme, 'hazard_part' if part in ('head','blades') else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{label} {part}'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(*_): return rotor_image(part) if is_rotor else part_image(theme,part)
    def frame_meta(*_):
        points={'origin':(72,72),'center':(72,72),'pivot':(72,72)} if is_rotor else anchors(theme,part)
        return {'anchors':{k:{'x':x,'y':y} for k,(x,y) in points.items()}}
    def render(out_dir,**_):
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=frame_meta,auto_crop=False,trim=False,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict([target(theme,part) for theme in STYLES for part in PARTS]
             +[target('rotor',part) for part in ('hub','blades','rest')])
