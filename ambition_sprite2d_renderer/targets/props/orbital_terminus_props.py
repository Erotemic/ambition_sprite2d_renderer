"""The tether terminus (`orbital_station_tether_terminus`, the Science
dimension): the station end of Eureka's space elevator, where the car comes
up through the floor.

Use the room dimensions in `eureka/make_specs.py`. Use the collision
height of 944 units for the floor.

- `terminus_hall`: hull plate, the tether collars, the viewing gallery,
  the window, the west exit to the docking bay, the arrivals board, and
  the souvenir kiosk.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_tether_props import detail_window, instrument_panel, deck_face, fasteners, rect, line, ellipse, poly, gallery_rail
from .orbital_station import AMBER, CYAN, GREEN, HULL, HULL_DARK, HULL_LIGHT, INK, LEAF, LEAF_DARK, RED, STEEL, STEEL_DARK, STEEL_LIGHT, hazard, lamp, plate, screen

W, FLOOR, VAULT = 1280, 944, 48
SHAFT = (576, 704)
GALLERIES = ((192, 576, 720), (704, 1136, 720))
STEPS = ((128, 240, 880), (192, 304, 816), (256, 368, 752),
         (1104, 1216, 880), (1040, 1152, 816), (976, 1088, 752))
WIN = (800, 250, 1120, 700)
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
SPACE = (8, 10, 22)
OCEAN = (40, 96, 176)
LAND = (96, 140, 84)
CLOUD = (236, 242, 248)
PANEL = (29, 45, 57)


def notice(c,x0,y0,x1,y1):
    detail_window(c,(x0,y0,x1,y1),instrument_panel,x0,y0,x1,y1)


def deck(c,left,right,top):
    c.put(c.mask(lambda p:[p.line([(x,top+16),(x+17,top+38)],5)
                            for x in (left+13,right-38)]),STEEL_DARK)
    detail_window(c,(left,top,right,top+16),deck_face,left,right,top,16)


def planet_view(c, bounds):
    """Orthographic illuminated planet, cloud bands and atmospheric limb.

    The broad window looks onto a full disk from the orbital station. No
    literal Earth geography is implied: this is the Science dimension.
    """
    x0,y0,x1,y1=bounds
    glass=c.mask(lambda p:(p.rect(x0+30,y0,x1-30,y1),p.rect(x0,y0+30,x1,y1-30),
                          [p.ellipse(x,y,30) for x in (x0+30,x1-30) for y in (y0+30,y1-30)]))
    c.put(glass,(7,11,25))
    rng=c.rand('terminus_stars')
    stars=[(rng.uniform(x0+6,x1-6),rng.uniform(y0+6,y1-6),rng.uniform(.35,1.1)) for _ in range(95)]
    c.put(glass*c.mask(lambda p:[p.ellipse(x,y,r) for x,y,r in stars]),(180,204,232),.75)
    cx,cy,r=(x0+x1)/2,(y0+y1)/2+30,126
    # 3D normal on the visible hemisphere and directional illumination.
    nx,ny=(c.x-cx)/r,(c.y-cy)/r
    radial=nx*nx+ny*ny
    nz=np.sqrt(np.clip(1-radial,0,1))
    diffuse=np.clip(-.55*nx-.43*ny+.71*nz,0,1)
    world=glass*c.mask(lambda p:p.ellipse(cx,cy,r))
    # Land masses and cloud fields, stretched into belts, with coherent
    # multi-scale variation; shade both by the same light vector.
    land=c.noise('terminus_continents',5,5,4)
    coast=np.clip((land-.51)*22,0,1)
    dry=np.clip(.65-np.abs(ny),0,1)*coast
    color=np.empty((*radial.shape,3),np.float32)
    for i,(o,l,d) in enumerate(zip((35,95,167),(88,137,96),(182,162,102))):
        color[...,i]=o*(1-coast)+l*coast+(d-l)*dry*.7
    cloud=c.noise('terminus_cloud_belts',6,14,4)
    wisps=np.clip((cloud-.55+.07*np.sin(ny*14+nx*3))*6,0,.91)
    color=color*(1-wisps[...,None])+np.asarray((230,239,243))*wisps[...,None]
    shade=.15+.85*diffuse
    color=color*shade[...,None]
    limb=np.clip((1-nz)**3,0,1)*(.2+.8*diffuse)
    color=color*(1-.47*limb[...,None])+np.asarray((81,163,230))*.47*limb[...,None]
    c.paint(world,np.clip(color,0,255))
    halo=glass*c.mask(lambda p:p.ring(cx,cy,r+1.8,2.6),blur=1.2)
    c.light(halo,(95,178,245),.70)
    # A low-reflection protective viewport, with its original rounded rim.
    c.light(glass*c.mask(lambda p:p.poly([(x0+42,y1),(x0+61,y1),(x0+207,y0),(x0+190,y0)]),blur=2), (211,236,250),.12)
    rim=c.mask(lambda p:(p.rect(x0+30,y0-12,x1-30,y0),p.rect(x0+30,y1,x1-30,y1+12),
                         p.rect(x0-12,y0+30,x0,y1-30),p.rect(x1,y0+30,x1+12,y1-30),
                         [p.ring(x,y,36,12) for x in (x0+30,x1-30) for y in (y0+30,y1-30)]))*(1-glass)
    c.put(rim,STEEL_DARK)
    c.put(rim*c.mask(lambda p:(p.rect(x0+30,y0-11,x1-30,y0-7),p.rect(x0-11,y0+30,x0-7,y1-30))),STEEL_LIGHT)
    c.put(rim*c.mask(lambda p:(p.rect(x0+30,y1+3,x1-30,y1+8),p.rect(x1+3,y0+30,x1+8,y1-30))),STEEL)
    fasteners(c,[(x,y) for x in (x0-6,x1+6) for y in range(y0+48,y1-31,44)],2.6)
    fasteners(c,[(x,y) for x in range(x0+48,x1-31,44) for y in (y0-6,y1+6)],2.6)


def docking_collar(c, y, h):
    """Visible bolted collar around the ribbon, open in the centre."""
    left,right=SHAFT[0]-12,SHAFT[1]+12
    mid=(left+right)/2
    rect(c,left,y,right,y+h,STEEL_DARK)
    for a,b in ((left,mid-10),(mid+10,right)):
        rect(c,a+1,y+1,b-1,y+h-1,STEEL)
        rect(c,a+1,y+1,b-1,y+4,HULL_LIGHT)
        rect(c,a+4,y+7,b-4,y+h-4,INK)
        for x in range(int(a)+9,int(b)-5,10):
            rect(c,x,y+8,x+4,y+h-6,STEEL_LIGHT)
        fasteners(c,[(a+6,y+4),(b-6,y+4)],1.8)
    rect(c,mid-9,y,mid+9,y+h,(32,40,50))
    rect(c,mid-6,y,mid+6,y+h,(69,85,101))
    rect(c,mid-6,y,mid-4,y+h,STEEL_LIGHT)


def gallery_support(c,x,top):
    rect(c,x,top+16,x+12,FLOOR,STEEL_DARK)
    rect(c,x+2,top+18,x+5,FLOOR-4,STEEL_LIGHT)
    poly(c,[(x+12,top+16),(x+37,top+16),(x+12,top+46)],STEEL)
    line(c,[(x+13,top+44),(x+35,top+18)],2,STEEL_LIGHT)
    rect(c,x-5,FLOOR-8,x+17,FLOOR,STEEL_DARK)
    rect(c,x-4,FLOOR-8,x+16,FLOOR-5,STEEL_LIGHT)
    fasteners(c,[(x+6,top+26),(x+6,FLOOR-15)],1.6)


def fern(c):
    """Fronds branch into leaflets rather than a handful of straight rods."""
    x,y=760,FLOOR-30
    poly(c,[(x-20,y),(x+20,y),(x+16,FLOOR),(x-16,FLOOR)],INK)
    poly(c,[(x-18,y+2),(x+18,y+2),(x+14,FLOOR-2),(x-14,FLOOR-2)],(111,128,135))
    rect(c,x-20,y,x+20,y+4,STEEL_LIGHT)
    for j,(dx,dy) in enumerate(((-31,35),(-21,49),(-4,57),(17,47),(30,32))):
        pts=[(x+dx*t,y-dy*t-6*4*t*(1-t)) for t in np.linspace(0,1,13)]
        line(c,pts,1.4,LEAF_DARK)
        for i,t in enumerate(np.linspace(.19,.90,8)):
            px=x+dx*t;py=y-dy*t-24*t*(1-t)
            length=9*(1-.65*t)
            for side in (-1,1):
                poly(c,[(px,py),(px+side*length*.8,py-length*.45),(px+side*length,py-length),(px+side*length*.4,py-length*.8)],LEAF if (i+j+side)%2 else (115,171,100))


def hall(c, k):
    rng = c.rand("terminus")
    plate(c, 16, VAULT, W - 16, FLOOR, HULL, "terminus_wall", seams=64.0)
    # A band of darker plate along the foot of the wall.
    plate(c, 16, FLOOR - 120, W - 16, FLOOR, HULL_DARK, "terminus_dado", seams=64.0, rivets=False)
    # Flush overhead equipment ribs, warm-white strip lights. Darker
    # recesses behind the existing pale hull keep the walkable levels clear.
    c.put(c.mask(box(16,VAULT,W-16,VAULT+28)),STEEL_DARK)
    c.put(c.mask(box(16,VAULT+28,W-16,VAULT+33)),STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.rect(x,VAULT+6,x+110,VAULT+17) for x in (98,328,838,1068)]),HULL)
    c.put(c.mask(lambda p:[p.rect(x+4,VAULT+9,x+106,VAULT+14) for x in (98,328,838,1068)]),(247,237,210))
    # Secondary vertical equipment channels inset into the bulkhead.
    for x in (56,214,724,1182):
        rect(c,x,VAULT+33,x+12,FLOOR-120,STEEL_DARK)
        rect(c,x+1,VAULT+33,x+4,FLOOR-120,STEEL_LIGHT)
    detail_window(c,(WIN[0]-14,WIN[1]-14,WIN[2]+14,WIN[3]+14),planet_view,WIN)
    # The tether: a ribbon up the middle, through a collar in floor and vault.
    mx = (SHAFT[0] + SHAFT[1]) / 2
    c.put(c.mask(box(mx - 6, VAULT, mx + 6, FLOOR)), (40, 40, 46))
    c.put(c.mask(box(mx - 6, VAULT, mx - 3, FLOOR)), (145, 164, 178))
    c.put(c.mask(lambda p:[p.rect(mx-3,y,mx+5,y+2) for y in range(VAULT+20,FLOOR,64)]),(93,112,128))
    for y, h in ((VAULT, 26), (FLOOR - 30, 30)):
        detail_window(c,(SHAFT[0]-12,y,SHAFT[1]+12,y+h),docking_collar,y,h)
        hazard(c, SHAFT[0] - 12, y + h - 8 if y == VAULT else y, SHAFT[1] + 12, y + h if y == VAULT else y + 8, tag=("collar_h", y))
    for x in (SHAFT[0] - 4, SHAFT[1] + 4):
        lamp(c, x, FLOOR - 40, GREEN, r=3, glow=10)
    plate(c, 16, 816, 96, 832, STEEL_DARK, "bay_frame", seams=0)
    c.put(c.mask(box(86, 828, 96, FLOOR)), STEEL)
    lamp(c, 43, 827, GREEN, r=3, glow=10)
    notice(c, 21, 780, 233, 823)
    notice(c, 231, 473, 569, 520)
    notice(c, 252, 539, 548, 672)
    screen(c, 269, 605, 532, 658, tint=AMBER, rows=3, tag="arrivals")
    for x in (212,493,738,1115):
        detail_window(c,(x-6,736,min(x+38,W-16),FLOOR),gallery_support,x,720)
    for left, right, top in GALLERIES:
        deck(c, left, right, top)
        detail_window(c,(left+6,top-36,right-6,top),gallery_rail,left+6,right-6,top,41)
    for span in STEPS:
        deck(c, *span)
    hazard(c, 552, 720, 576, 726, tag="gallery_lip_w")
    hazard(c, 704, 720, 728, 726, tag="gallery_lip_e")
    # A handrail along the wall at waist height, clear of the doors, the
    # window's plant and the kiosk.
    for a, b in ((103, 275), (480, SHAFT[0] - 30), (800, 1240)):
        c.put(c.mask(lambda p: (p.rect(a, FLOOR - 40, b, FLOOR - 37), [p.rect(x, FLOOR - 37, x + 3, FLOOR) for x in np.arange(a + 6, b - 4, 60)])), STEEL_LIGHT)
    # The souvenir kiosk, at a person's scale (a body is 64 tall): awning,
    # counter, shirts on a line, globes, bottles.
    k0, k1 = 300, 450
    notice(c, 284, 766, 466, 820)
    c.put(c.mask(lambda p: [p.rect(x, FLOOR - 112, x + 3, FLOOR - 36) for x in (k0 + 4, k1 - 7)]), STEEL)
    awning = c.mask(lambda p: p.poly([(k0 - 6, FLOOR - 118), (k1 + 6, FLOOR - 118), (k1 + 12, FLOOR - 104), (k0 - 12, FLOOR - 104)]))
    c.put(awning, HULL_LIGHT)
    c.tone(awning*np.clip((c.y-(FLOOR-118))/14,0,1),-.16)
    c.put(awning * c.mask(lambda p: [p.rect(x, FLOOR - 118, x + 12, FLOOR - 104) for x in range(k0 - 12, k1 + 12, 24)]), RED)
    def kiosk_trim(tile):
        # Folded canvas valance over the hanging shirts.
        for i,x in enumerate(range(k0-12,k1+12,12)):
            col=RED if i%2==0 else HULL_LIGHT
            poly(tile,[(x,FLOOR-104),(min(x+12,k1+12),FLOOR-104),(min(x+11,k1+12),FLOOR-101),(x+2,FLOOR-101)],col)
        line(tile,[(k0+10,FLOOR-96),(k1-10,FLOOR-96)],1.2,INK)
        for x in (k0+4,k1-7):
            rect(tile,x,FLOOR-100,x+2,FLOOR-36,HULL_LIGHT)
    detail_window(c,(k0-13,FLOOR-105,k1+13,FLOOR-35),kiosk_trim)
    for i, colour in enumerate((AMBER, CYAN, GREEN, RED)):
        sx = k0 + 30 + i * 30
        shirt = c.mask(lambda p: p.poly([(sx - 8, FLOOR - 95), (sx + 8, FLOOR - 95), (sx + 13, FLOOR - 89), (sx + 8, FLOOR - 87), (sx + 7, FLOOR - 72), (sx - 7, FLOOR - 72), (sx - 8, FLOOR - 87), (sx - 13, FLOOR - 89)]))
        c.put(shirt, colour)
        c.put(c.mask(lambda p: p.ellipse(sx, FLOOR - 82, 3)), OCEAN)
    plate(c, k0, FLOOR - 36, k1, FLOOR, STEEL_DARK, "counter", seams=30.0, rivets=False)
    # Recessed enamel counter panels and brass lower trim, inside its old outline.
    c.put(c.mask(lambda p:[p.rect(x,FLOOR-30,x+40,FLOOR-7) for x in (k0+6,k0+55,k0+104)]),STEEL_DARK)
    c.put(c.mask(lambda p:[p.rect(x+2,FLOOR-28,x+38,FLOOR-9) for x in (k0+6,k0+55,k0+104)]),(48,83,111))
    c.put(c.mask(box(k0 - 3, FLOOR - 39, k1 + 3, FLOOR - 35)), STEEL_LIGHT)
    c.put(c.mask(box(k0+3,FLOOR-4,k1-3,FLOOR-2)),AMBER)
    for gx in (k0 + 16, k0 + 32, k0 + 48):
        c.put(c.mask(lambda p: p.rect(gx - 5, FLOOR - 42, gx + 5, FLOOR - 39)), STEEL)
        c.put(c.mask(lambda p: p.ellipse(gx, FLOOR - 47, 5.5)), (210, 230, 245), 0.55)
        c.put(c.mask(lambda p: p.ellipse(gx, FLOOR - 47, 2.4)), OCEAN)
    for bx_ in range(k1 - 50, k1 - 6, 9):
        c.put(c.mask(lambda p: (p.rect(bx_ - 2.5, FLOOR - 52, bx_ + 2.5, FLOOR - 39), p.rect(bx_ - 1.2, FLOOR - 56, bx_ + 1.2, FLOOR - 52))), (200, 230, 240), 0.6)
        c.put(c.mask(lambda p: p.rect(bx_ - 2.5, FLOOR - 48, bx_ + 2.5, FLOOR - 44)), AMBER)
    # A potted fern by the window, the station's one plant.
    detail_window(c,(718,FLOOR-94,801,FLOOR),fern)


PIECES: Dict[str, Piece] = {
    "terminus_hall": Piece((16, VAULT, W - 16, FLOOR), hall),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
