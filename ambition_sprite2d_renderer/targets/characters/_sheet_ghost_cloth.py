"""Cloth colors and curved outlines for the sheet ghost family."""
from ...core.curves import catmull_rom_path

INK = '#414854'
CLOTH = '#eaece5'
LIGHT = '#fffdf1'
SHADE = '#b3c1c6'
FAR = '#a6b5bf'
DEEP = '#738993'
HOLE = '#30353f'


def shape(c, points, fill=CLOTH, edge=INK, width=1.8):
    c.poly(catmull_rom_path(points, steps=10), fill, edge, width)


def fold(c, points, color=SHADE, width=1.4):
    c.line(catmull_rom_path(points, closed=False, steps=10), color, width)


def eye(c, x, y, rx, ry, tilt=0):
    # The hole has a folded fabric rim, not a luminous eyeball.
    c.oval((x, y), rx+1.4, ry+1.5, SHADE, None, angle=tilt)
    c.oval((x, y+.4), rx, ry, HOLE, None, angle=tilt)
    fold(c, [(x-rx*.75,y-ry*.85),(x,y-ry-1),(x+rx*.65,y-ry*.72)], LIGHT, .9)
