"""Small Automaton fixtures made from cellular material.

Only the intact frame is published. The room's cellular fracture profile
partitions the actual displayed texture, so no separate debris atlas is needed.
"""
from functools import partial
from math import cos, sin, tau

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, tint
from .automaton_props import CUBE, CUBE_LIGHT, CELL, LIME, AMBER, BLOCK_LIGHT

INK = '#202038'
DARK = '#34304f'
LIGHT = '#a7a5cd'
PALE = '#d9f9ef'


def chamfer(x, y, w, h, d):
    return [(x+d,y),(x+w-d,y),(x+w,y+d),(x+w,y+h-d),
            (x+w-d,y+h),(x+d,y+h),(x,y+h-d),(x,y+d)]


def panel(c, x, y, w, h, d=3, color=CUBE_LIGHT):
    pts = chamfer(x,y,w,h,d)
    c.poly(pts, DARK, INK, 1.4)
    inner = chamfer(x+1.8,y+1.8,w-3.6,h-3.6,max(.5,d-1.8))
    surface(c,inner,(CUBE,tint(color,CUBE,.20),tint(color,BLOCK_LIGHT,.12),tint(color,BLOCK_LIGHT,.72)),kind='metal',seed=int(x+y))
    c.line(pts[:3], LIGHT, .9)
    c.line(pts[3:6], INK, 1.2)


def pixel(c, x, y, s, color, live=True):
    h=s/2
    c.box((x,y),h,h,INK,None,r=.8)
    c.box((x,y),h-.8,h-.8,tint(color,CUBE,.34) if live else CUBE_LIGHT,None,r=.5)
    if live:
        c.box((x,y),h-2,h-2,color,None,r=.4)
        c.line([(x-h+2,y-h+2),(x+h-2,y-h+2)],tint(color,PALE,.7),.75)
        c.line([(x+h-1.6,y-h+2),(x+h-1.6,y+h-2)],tint(color,CUBE,.55),.7)


def matrix(c, rows, x, y, s, color):
    for i,row in enumerate(rows):
        for j,bit in enumerate(row):
            pixel(c,x+j*s,y+i*s,s-.8,color,bit=='1')


def feet(c, x, y, w):
    for cx in (x+8,x+w-8):
        panel(c,cx-6,y-5,12,8,2)


def cache_crate(c):
    feet(c,9,62,58)
    panel(c,7,9,62,53,6)
    panel(c,12,13,52,45,3,CUBE)
    # Recessed binary storage array, four corner locking lugs.
    matrix(c,('1010','0110','0101'),24,25,9,CELL)
    for x in (16,60):
        for y in (18,53):
            c.bolt((x,y),2.5,AMBER)
    c.line([(22,9),(22,14),(54,14),(54,9)],LIGHT,1.6)
    c.line([(28,8),(48,8)],INK,4)
    c.line([(29,7),(47,7)],LIGHT,1.2)


def register_stack(c):
    feet(c,11,82,48)
    for i in range(3):
        y=11+i*24
        panel(c,8,y,54,23,3)
        panel(c,13,y+4,32,15,2,CUBE)
        matrix(c,('101' if i==0 else '011' if i==1 else '110',),20,y+11,9,(CELL,LIME,AMBER)[i])
        c.box((53,y+11),4,5,DARK,INK,.8,r=1)
        c.disk((53,y+11),1.8,(CELL,LIME,AMBER)[i],None)
    c.line([(10,34),(60,34)],INK,1.1)
    c.line([(10,58),(60,58)],INK,1.1)


def logic_console(c):
    feet(c,14,81,46)
    panel(c,13,43,48,37,5)
    panel(c,7,8,60,45,5,CUBE_LIGHT)
    panel(c,13,14,48,32,3,CUBE)
    # AND gate: two inputs, flat left edge, curved output, and one output.
    c.line([(18,23),(27,23)],CELL,1.8)
    c.line([(18,36),(27,36)],CELL,1.8)
    c.poly([(27,19),(36,19),(42,22),(46,29),(42,36),(36,40),(27,40)],DARK,LIME,1.5)
    c.line([(46,29),(56,29)],LIME,1.8)
    for p in ((18,23),(18,36),(56,29)):
        c.disk(p,2.1,PALE,None)
    panel(c,19,56,36,16,2,CUBE)
    for i,color in enumerate((CELL,AMBER,LIME)):
        pixel(c,26+i*11,64,8,color)


def tape_spool(c):
    # Front view. The tape is wound around the same axle as the spokes.
    cx,cy=39,36
    c.disk((cx,cy),29,DARK,INK,1.5)
    for r in (26,23,20):
        c.disk((cx,cy),r,tint(CUBE_LIGHT,CUBE,.35),LIGHT,.8)
    c.disk((cx,cy),18,CUBE,INK,1.1)
    for i in range(6):
        a=i*tau/6
        c.tube((cx+cos(a)*7,cy+sin(a)*7),(cx+cos(a)*19,cy+sin(a)*19),3,CUBE_LIGHT,LIGHT,DARK,INK)
        pixel(c,cx+cos(a)*23,cy+sin(a)*23,6,CELL,i%3!=1)
    c.disk((cx,cy),8,BLOCK_LIGHT,INK,1.3)
    c.disk((cx,cy),3,CUBE,INK,1)
    # The loose tape descends from the right-hand tangent.
    c.poly([(65,35),(69,38),(70,58),(64,68),(44,68),(44,61),(60,61),(64,55)],DARK,INK,1)
    for x in (48,55): pixel(c,x,64.5,5,LIME,x==48)


def latch_canister(c):
    feet(c,13,77,44)
    # Cylindrical data capsule, axial ribs and two mechanical collars.
    c.box((35,43),22,31,DARK,INK,1.4,r=10)
    pts=[(15,23),(55,23),(55,62),(48,70),(22,70),(15,62)]
    surface(c,pts,(CUBE,(52,48,79),CUBE_LIGHT,BLOCK_LIGHT),kind='metal',seed=17)
    c.oval((35,17),23,7,CUBE_LIGHT,INK,1.2)
    c.oval((35,17),15,4.5,CUBE,INK,.9)
    c.box((35,25),23,4,DARK,INK,1,r=2)
    c.box((35,64),23,4,DARK,INK,1,r=2)
    for x in (18,52):
        c.line([(x,31),(x,58)],LIGHT,1.3)
    panel(c,23,32,24,23,3,CUBE)
    matrix(c,('01','11'),31,39,9,LIME)
    c.box((35,10),8,4,CUBE_LIGHT,INK,1,r=2)


def lattice_lantern(c):
    # True open sides. Only the lattice and a cell cluster occupy the holes.
    panel(c,9,66,60,12,4)
    panel(c,15,10,48,10,3)
    for x in (17,61):
        panel(c,x-4,19,8,48,2)
    for x in (27,51):
        c.line([(x,20),(x,65)],CUBE_LIGHT,2.2)
    c.line([(20,60),(38,25),(58,60)],LIGHT,1.6)
    matrix(c,('010','111','010'),29,32,10,AMBER)
    c.box((39,8),8,3,DARK,INK,1,r=1.5)
    c.line([(22,70),(56,70)],LIGHT,1.1)


def layers(size, painter):
    c=Canvas(size)
    painter(c)
    return (c.finish(),)


ART = {
    'automaton_cache_crate': PropArt((76,72),partial(layers,(76,72),cache_crate),'cellular'),
    'automaton_register_stack': PropArt((70,92),partial(layers,(70,92),register_stack),'cellular'),
    'automaton_logic_console': PropArt((74,91),partial(layers,(74,91),logic_console),'cellular'),
    'automaton_tape_spool': PropArt((78,76),partial(layers,(78,76),tape_spool),'cellular'),
    'automaton_latch_canister': PropArt((70,87),partial(layers,(70,87),latch_canister),'cellular'),
    'automaton_lattice_lantern': PropArt((78,86),partial(layers,(78,86),lattice_lantern),'cellular'),
}
TARGETS=targets(ART)
