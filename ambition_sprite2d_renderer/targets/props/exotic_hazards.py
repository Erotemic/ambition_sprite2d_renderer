"""Dimension-specific hazard parts and effects.

Fixed-envelope artwork is deliberately separate from shape-changing effects.
The latter require matching simulation geometry before they are contact
hazards. The prop consumer samples idle flipbooks, so deforming energy, tissue
and glitch effects are baked; rigid moving parts are single-frame props.
No gameplay timing is encoded in any of these animation loops.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable
import math
import random

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import catmull_rom_path

TAU = math.tau
N = 24
MS = 65
INK = '#292934'
ROT = {'right': None, 'up': Image.Transpose.ROTATE_90,
       'left': Image.Transpose.ROTATE_180, 'down': Image.Transpose.ROTATE_270}


def rect(c, x, y, X, Y, fill, edge=None, w=1):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,w)


def polar(o,r,a):
    return o[0]+r*math.cos(a),o[1]+r*math.sin(a)


def curve(c, pts, color, width=1.5):
    c.line(catmull_rom_path(pts, closed=False, steps=8),color,width)


def ring(c,o,r,n,theta,color,width):
    c.line([polar(o,r,theta+TAU*j/n) for j in range(n)],color,width,closed=True)


def phase(i):
    return TAU * (i % N) / N


# MATHEMATICS -------------------------------------------------------------
WAVE_SIZE = (256, 112)
TERMINAL_SIZE = (40, 56)
POLYGON_SIZE = (160, 160)


def sine_wave(i):
    """Standing wave, with fixed endpoints and changing actual centerline."""
    c=Canvas(WAVE_SIZE,super_scale=3)
    p=phase(i)
    pts=[(11+234*j/124,56+42*math.sin(TAU*j/124)*math.cos(p)) for j in range(125)]
    # Strong dark outline and a luminous mathematical ribbon. The tick marks
    # travel along the curve, not along the bounding rectangle.
    c.line(pts,(99,172,222,45),19)
    c.line(pts,(69,117,173,120),12)
    c.line(pts,'#203b63',8.4)
    c.line(pts,'#72c7ec',5.8)
    c.line(pts,'#e8fbff',2.0)
    for j in range(8):
        t=(j+i/N)/8
        x=11+234*t; y=56+42*math.sin(TAU*t)*math.cos(p)
        slope=42*TAU/234*math.cos(TAU*t)*math.cos(p)
        u=1/math.sqrt(1+slope*slope)
        c.line([(x+3.2*slope*u,y-3.2*u),(x-3.2*slope*u,y+3.2*u)],'#fff1bd',1.7)
    return c.finish()


def terminal(_):
    c=Canvas(TERMINAL_SIZE,super_scale=3)
    c.poly([(4,8),(12,4),(29,4),(35,12),(35,44),(29,52),(12,52),(4,48)],'#526b84',INK,1.6)
    rect(c,8,11,13,45,'#8eabb7',INK,.7)
    for y in (12,44): c.bolt((20,y),3,'#e1d6b5')
    c.poly([(16,19),(28,19),(35,25),(35,31),(28,37),(16,37)],'#273d58',INK,1.2)
    c.poly([(22,21),(29,21),(35,27),(35,29),(29,35),(22,35)],'#7dbbd6',INK,1.)
    c.disk((33,28),3.5,'#e8fbff','#3c789d',1.)
    return c.finish()


def polygon_pulse(i):
    """A hexagonal wavefront that expands and contracts, not a filled disk."""
    c=Canvas(POLYGON_SIZE,super_scale=3); o=(80,80); p=phase(i)
    r=29+39*(.5-.5*math.cos(p)); a=math.pi/6+p/6
    # A second, thin inner contour shows the geometric wavefront thickness.
    ring(c,o,r,6,a,(111,172,222,45),15)
    ring(c,o,r,6,a,'#213953',9)
    ring(c,o,r,6,a,'#8fc9e5',6.2)
    ring(c,o,r,6,a,'#edfaff',2.0)
    ring(c,o,r-8,6,a,(133,198,230,150),1.3)
    for j in range(6):
        b=a+j*TAU/6; q=polar(o,r,b)
        c.disk(q,4.4,'#344a65','#c3e6ec',1.)
        c.disk(q,2.3,'#ffe8a4',None)
        # Short interior construction lines, subdued, no filled danger disc.
        c.line([polar(o,r-13,b),polar(o,r-22,b)],(164,210,231,150),1.)
    return c.finish()


def polygon_core(_):
    c=Canvas((40,40),super_scale=3); o=(20,20)
    c.poly([polar(o,16,math.pi/6+j*TAU/6) for j in range(6)],'#33475d',INK,1.4)
    c.poly([polar(o,12,math.pi/6+j*TAU/6) for j in range(6)],'#6c99ba','#badce6',1.1)
    for j in range(6):
        a=math.pi/6+j*TAU/6
        c.line([o,polar(o,11,a)],'#3c5f82',1.)
    c.disk(o,5,'#ecf7f6','#25445c',1.3)
    c.disk(o,2.6,'#ffe5a5',None)
    return c.finish()


# NEURAL ------------------------------------------------------------------
TISSUE_SIZE = (160, 64)


def tissue_bank(i):
    """Down-facing muscle cushion; only its interior pulses.

    Translate this rigid envelope along an authored path to form a crusher.
    Its root/back edge is flat, with a shallow lobed compression surface.
    """
    c=Canvas(TISSUE_SIZE,super_scale=3); p=phase(i)
    # A continuous muscle bank with an irregular but stationary pressure lip.
    lip=[(151,42),(150,50),(139,55),(125,53),(114,56),(100,54),
         (88,57),(75,55),(62,53),(50,56),(38,54),(25,56),(13,52),(9,43)]
    outline=[(5,7),(155,7)]+catmull_rom_path(lip,closed=False,steps=6)+[(5,7)]
    c.poly(outline,'#a64672','#431e3d',1.8)
    # Broad twisting longitudinal muscle bundles. Interior pulses do not
    # alter the silhouette or create apparent safe openings.
    for j in range(8):
        x=16+18.2*j; y=24+3*math.sin(j*1.7)
        path=catmull_rom_path([(x-5,12),(x+3,17),(x+5,y),(x+1,39),(x-4,48)],closed=False,steps=7)
        c.line(path,'#74294f',8.6)
        c.line([(a-1.3,b-1) for a,b in path],'#d978a7',5.4)
        c.line([(a-1.8,b-1.5) for a,b in path[4:-4]],'#f2a8c7',1.35)
    # Branching nerve fibers and small traveling activity points.
    for j in range(3):
        y=15+11*j
        pts=[(10+140*k/48,y+3*math.sin(k*.28+j*1.2)+1.2*math.sin(k*.6)) for k in range(49)]
        c.line(pts,'#652b59',2.9)
        c.line(pts,'#c183b6',1.15)
        for k in range(2):
            t=(i/N+k/2+j*.14)%1
            x=10+140*t; yy=y+3*math.sin(t*48*.28+j*1.2)+1.2*math.sin(t*48*.6)
            c.disk((x,yy),2.5,(255,218,155,220),None)
            c.disk((x,yy),1.1,'#fff3ce',None)
    # Soft continuous contact ridge, rather than a row of identical teeth.
    rim=catmull_rom_path([(x,y-3) for x,y in lip],closed=False,steps=6)
    c.line(rim,'#752b56',9.2)
    c.line(rim,'#d484ae',6.9)
    c.line([(x,y-1.3) for x,y in rim[8:-8]],'#f6b9d3',2.1)
    for x,y in [(22,51),(49,51),(78,52),(110,51),(139,50)]:
        curve(c,[(x-7,y-8),(x-2,y-4),(x,y+1)],'#9b3e73',1.4)
        c.line([(x+1,y-4),(x+4,y-1)],'#eaa4c4',1.2)
    c.poly([(5,7),(155,7),(155,12),(123,14),(96,12),(65,15),(30,12),(5,13)],'#743252','#431e3d',1.)
    curve(c,[(8,8),(44,9),(81,8),(119,9),(152,8)],'#d67eaa',1.)
    return c.finish()


# VOID --------------------------------------------------------------------
CORRUPTION_SIZE = (192, 48)
LASH_SIZE = (200, 112)


def void_front(i):
    """An almost rectangular opaque band. Internal corruption flows within it."""
    c=Canvas(CORRUPTION_SIZE,super_scale=3); p=phase(i)
    # Black core and a constant readable dangerous rim. Small edge variation
    # stays within a four-unit inset of the nominal collision silhouette.
    upper=[(4+184*j/46,5+2*math.sin(j*.72+p)) for j in range(47)]
    lower=[(4+184*j/46,43+1.5*math.sin(j*.79-p)) for j in range(47)]
    c.poly(upper+lower[::-1],'#141416','#e4e4e1',1.45)
    c.line([(x,y+3.7) for x,y in upper],'#575758',2.2)
    c.line([(x,y-3.1) for x,y in lower],'#575758',1.8)
    # Long, torn bands of white creep through the black carrier. Their
    # branching is coherent but irregular, not tiled stars or a metal chain.
    for j in range(4):
        yy=12+j*8
        line=[(7+178*k/80,max(9,min(39,yy+2.6*math.sin(k*.22+j*2.2+p)+1.2*math.sin(k*.52-p+j)))) for k in range(81)]
        c.line(line,'#38383a',4.4)
        c.line(line,'#848485',.9)
        for k in range(3+j%2,73,17):
            a=line[k];b=line[k+3];q=line[k+7]
            length=4+4*(.5+.5*math.sin(j+k*.45+p))
            # Split white sliver, roughly following the flow.
            c.poly([a,(b[0]-1,max(8,b[1]-length)),(b[0]+1,b[1]-1),q,
                    (b[0]+2,min(40,b[1]+3.1)),(a[0]+1,a[1]+1.5)],'#e8e8e6',None)
    for j in range(16):
        x=9+(j*37+int(174*i/N))%174; y=12+(j*19)%24
        c.poly([(x,y),(x+3.2,y-1),(x+4.7,y+1),(x+1,y+2.4)],'#7f7f80',None)
    return c.finish()


def void_lash(i):
    """Deforming tendril art: requires shape-aware contact before use as a trap."""
    c=Canvas(LASH_SIZE,super_scale=3); p=phase(i)
    center=[(9+181*t,56+31*t*math.sin(TAU*t*.70-p)+9*t*math.sin(TAU*t*1.5+p)) for t in [j/72 for j in range(73)]]
    # Normal offsets around the same evaluated curve, tapered to a point.
    top=[]; bot=[]
    for j,(x,y) in enumerate(center):
        t=j/(len(center)-1)
        a=center[max(0,j-1)]; b=center[min(j+1,len(center)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; norm=math.hypot(dx,dy)
        r=1+19*(1-t)**1.30+3*math.sin(math.pi*t)*math.cos(p+9*t)
        nx,ny=-dy/norm,dx/norm
        top.append((x-r*nx,y-r*ny));bot.append((x+r*nx,y+r*ny))
    c.poly(top+bot[::-1],'#101012','#e8e8e5',1.35)
    c.line(top[3:-5],'#a3a3a4',2.2)
    # Thin wandering interior strands run along the length, tapering and
    # merging, rather than regular cross-sectional stripes.
    for side in (-1,1):
        line=[]
        for j in range(2,67):
            a=top[j]; b=bot[j]; t=j/72
            f=.5+side*(.20+.12*math.sin(10*t+p+side))
            line.append((a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f))
        c.line(line,'#48484b',2.4)
        c.line(line[5:54],'#8f8f90',.8)
    for j in (9,23,42,57):
        a=top[j]; b=bot[j]; q=center[min(j+11,72)]
        c.poly([a,(a[0]+2,a[1]+1),q,center[j+1]],'#c7c7c7',None)
        if j<50:c.poly([b,center[j+3],(b[0]+3,b[1]-1)],'#6d6d70',None)
    # Ragged root/spreading base, to embed in a wall, rather than a hose mouth.
    c.poly(catmull_rom_path([(5,28),(13,35),(23,33),(30,39),(23,52),
                            (29,66),(19,73),(13,70),(5,83),(7,66),(3,56),(7,46)],steps=6),
           '#121214','#d4d4d3',1.1)
    curve(c,[(7,34),(14,43),(10,56),(17,69),(7,77)],'#777779',1.4)
    return c.finish()


# UNFINISHED --------------------------------------------------------------
BLOCK_SIZE=(96,96)


def glitch_block(i, state='active'):
    """The unfinished world's blueprint/constructed boundary.

    Active never turns transparent, and off is an independent non-hazard prop.
    The visual state transition must be driven by the actual collision state.
    """
    c=Canvas(BLOCK_SIZE,super_scale=3)
    if state!='active':
        color='#e5b95e' if state=='warning' else '#799ec8'
        # Inactive: drafting outline only, not a dangerous solid fill.
        for k in range(5,91,12):
            for y in (5,91):c.line([(k,y),(min(k+7,91),y)],color,1.7)
            for x in (5,91):c.line([(x,k),(x,min(k+7,91))],color,1.7)
        for k in range(20,91,14):
            c.line([(5,k),(91,k)],(103,137,177,60),.75)
            c.line([(k,5),(k,91)],(103,137,177,60),.75)
        for x in (5,91):
            for y in (5,91):
                c.line([(x+(7 if x==5 else -7),y),(x,y),(x,y+(7 if y==5 else -7))],color,3)
        if state=='warning':
            c.poly([(48,24),(64,53),(32,53)],'#513f32',color,1.4)
            c.line([(48,34),(48,44)],color,2.5);c.disk((48,48),1.4,color,None)
        return c.finish()
    rect(c,4,4,92,92,'#303744','#bdd0dd',1.65)
    # Material cells: concrete, blueprint, exposed unfinished substrate.
    palette=('#6f777f','#9fa09e','#3d5575','#536884','#48505a')
    r=random.Random(481)
    for y in range(7,90,16):
        for x in range(7,90,16):
            j=r.randrange(len(palette));X=min(x+15,89);Y=min(y+15,89)
            rect(c,x,y,X,Y,palette[j])
            if j in (2,3):
                c.line([(x,y),(X,Y)],'#92afce',.75)
                c.line([(x,Y),(X,y)],'#6f93b6',.65)
            else:
                c.line([(x+1,Y-1),(x+1,y+1),(X-1,y+1)],'#b5b4ae',.65)
    # A few short displaced scan bars; no strobe and no empty holes.
    for j in range(5):
        y=9+(j*17+int(i*3.5))%76; x=9+(j*23+int(9*math.sin(phase(i)+j)))%35
        X=min(88,x+32+7*(j%3))
        rect(c,x,y,X,y+3,'#263648')
        c.line([(x+3,y),(X,y)],'#c8d9e6',1.)
        if j%2==0:c.line([(x,y+3),(X-7,y+3)],'#d0ad64',1.)
    for x in (5,91):
        for y in (5,91):
            c.line([(x+(11 if x==5 else -11),y),(x,y),(x,y+(11 if y==5 else -11))],'#f0ce77',3.2)
    return c.finish()


# ART ---------------------------------------------------------------------
CUTTER_FRAME_SIZE=(192,192)
CUTTER_HEAD_SIZE=(148,56)
KNIFE_BLADE_SIZE=(96,56)
KNIFE_HANDLE_SIZE=(108,56)
KNIFE_FULL_SIZE=(192,56)


def metal_rect(c,x,y,X,Y):
    rect(c,x,y,X,Y,'#586971','#252a33',1.4)
    c.line([(x+2,Y-2),(x+2,y+2),(X-2,y+2)],'#a6bcc0',1.4)
    c.line([(X-2,y+3),(X-2,Y-2),(x+3,Y-2)],'#37434b',1.7)


def paper_frame(_):
    """Printmaking guillotine, stationary guides with a clear central opening."""
    c=Canvas(CUTTER_FRAME_SIZE,super_scale=3)
    # Cast iron uprights and guide tracks. Leave the entire aperture transparent.
    for x in (8,166):
        c.poly([(x,24),(x+17,24),(x+17,175),(x+23,181),(x+23,187),(x-3,187),(x-3,181),(x,175)],'#556f6a','#283e3c',1.8)
        metal_rect(c,x+3,33,x+10,170)
        c.line([(x+15,32),(x+15,168)],'#91ac9d',1.6)
        for y in (38,166,181):c.bolt((x+7,y),2.6,'#c4bc97')
    # Top yoke and wound brass screw mechanism.
    c.poly([(8,15),(19,6),(173,6),(184,15),(184,29),(8,29)],'#48665e','#263a39',2.)
    c.line([(13,16),(22,10),(170,10),(180,16)],'#a6bca9',2.)
    for x in (21,171):c.bolt((x,20),4,'#bcb49a')
    c.box((96,17),18,10,'#b99d61','#544a35',1.6,r=3)
    for x in range(83,111,6):c.line([(x,10),(x-2,23)],'#746448',1.)
    c.disk((96,16),5.5,'#6e7e76','#293638',1.)
    # Wood-covered cutting bed and steel cutting groove.
    c.poly([(7,174),(185,174),(188,181),(188,188),(4,188),(4,181)],'#8f644e','#48372f',1.7)
    rect(c,10,175,182,179,'#ddb184','#77523e',.9)
    c.line([(27,176),(165,176)],'#3b4445',2.)
    for x in range(34,163,10):c.line([(x,182),(x,185)],'#d3a16d',1.)
    return c.finish()


def paper_blade(_):
    c=Canvas(CUTTER_HEAD_SIZE,super_scale=3)
    # Angled edge of a real guillotine paper knife; shallow bevel keeps
    # the silhouette close to a rectangle for existing path damage boxes.
    c.poly([(4,4),(144,4),(144,38),(4,52)],'#8fa4ad','#303b45',1.6)
    c.poly([(5,29),(143,29),(143,38),(5,51)],'#d8e3df','#5f747e',.85)
    c.line([(5,51),(143,38)],'#faf5de',1.4)
    c.poly([(8,9),(140,9),(140,23),(8,23)],'#657d84','#32464b',1.1)
    c.line([(9,11),(138,11)],'#bbcbcd',1.15)
    for x in (15,44,74,104,133): c.bolt((x,16),3,'#e0d2b2')
    # Narrow green guide shoes.
    for x in (4,138):
        rect(c,x,6,x+6,30,'#4c7065','#2c453e',.9)
    return c.finish()


def palette_blade(_):
    c=Canvas(KNIFE_BLADE_SIZE,super_scale=3)
    # Offset palette knife: flexible flattened, rounded diamond blade with
    # a bent tang. Its broad end is quite unlike a combat dagger.
    c.tube((5,28),(13,28),2.7,'#8b9b9c','#e3e5df','#526568',INK)
    c.tube((13,28),(22,18),2.7,'#9aabab','#f0ebdb','#536568',INK)
    c.tube((22,18),(33,18),2.7,'#9aabab','#e5e7de','#536568',INK)
    shape=catmull_rom_path([(31,16),(47,7),(68,8),(90,21),(90,27),(72,42),(51,46),(35,35),(28,23)],steps=8)
    c.poly(shape,'#98aeb5','#354650',1.65)
    c.poly(catmull_rom_path([(34,18),(48,10),(67,11),(88,22),(74,23),(50,21),(34,24)],steps=6),'#e3ece9',None)
    c.poly(catmull_rom_path([(34,28),(49,35),(69,34),(90,26),(70,41),(52,43),(38,35)],steps=6),'#637b88',None)
    curve(c,[(34,17),(48,10),(68,11),(89,22)],'#fcf3d9',1.25)
    # Small dried painter's pigment smears stay away from cutting edge.
    for pts,col in [([(42,19),(49,15),(58,19),(56,24),(46,25)],'#b75d4e'), ([(54,25),(61,22),(69,26),(61,31)],'#daa85e')]:
        c.poly(catmull_rom_path(pts,steps=5),col,None)
    return c.finish()


def palette_handle(_):
    c=Canvas(KNIFE_HANDLE_SIZE,super_scale=3)
    body=catmull_rom_path([(5,28),(11,18),(24,14),(43,16),(60,20),(83,22),(98,24),(98,32),(80,34),(62,36),(43,41),(24,42),(11,37)],steps=7)
    c.poly(body,'#85513d','#432b2a',1.7)
    curve(c,[(11,25),(24,19),(43,21),(63,25),(81,26)],'#cf9866',3.3)
    for y in (25,30,35):
        curve(c,[(14,y),(30,y-1),(47,y+1),(67,y),(82,29)],'#6b4236',.9)
    c.disk((15,28),3.4,'#d5ba87','#513a31',.9)
    c.poly([(83,22),(100,23),(100,33),(83,34)],'#b89b63','#564838',1.35)
    c.line([(85,24),(98,25)],'#efda9a',1.2)
    c.tube((100,28),(106,28),2.9,'#88999c','#e3e5df','#56686e',INK)
    return c.finish()


def palette_complete(_):
    im=Image.new('RGBA',KNIFE_FULL_SIZE)
    im.alpha_composite(palette_handle(0),(0,0))
    im.alpha_composite(palette_blade(0),(96,0))
    return im


# PUBLICATION -------------------------------------------------------------
@dataclass(frozen=True)
class Part:
    size: tuple[int,int]
    draw: Callable[[int],Image.Image]
    frames: int = 1
    anchors: tuple[tuple[str,tuple[float,float]], ...] = ()


PARTS = {
    'math_sine': Part(WAVE_SIZE,sine_wave,N,(('start',(11,56)),('end',(245,56)))),
    'math_terminal': Part(TERMINAL_SIZE,terminal,1,(('port',(33,28)),)),
    'math_polygon': Part(POLYGON_SIZE,polygon_pulse,N),
    'math_polygon_core': Part((40,40),polygon_core),
    'neural_tissue': Part(TISSUE_SIZE,tissue_bank,N,(('root',(80,7)),('contact',(80,58)))),
    'void_front': Part(CORRUPTION_SIZE,void_front,N),
    'void_lash': Part(LASH_SIZE,void_lash,N,(('root',(12,56)),)),
    'unfinished_block': Part(BLOCK_SIZE,glitch_block,N),
    'unfinished_off': Part(BLOCK_SIZE,lambda i:glitch_block(i,'off')),
    'unfinished_warning': Part(BLOCK_SIZE,lambda i:glitch_block(i,'warning')),
    'art_paper_frame': Part(CUTTER_FRAME_SIZE,paper_frame,1,(('blade_open',(96,57)),('blade_closed',(96,145)))),
    'art_paper_blade': Part(CUTTER_HEAD_SIZE,paper_blade),
    'art_palette_blade': Part(KNIFE_BLADE_SIZE,palette_blade,1,(('socket',(5,28)),)),
    'art_palette_handle': Part(KNIFE_HANDLE_SIZE,palette_handle,1,(('socket',(101,28)),)),
    'art_palette_complete': Part(KNIFE_FULL_SIZE,palette_complete),
}
# A tissue bank's unrotated contact face points down; all other directional
# art uses a right-facing reference. These are actual image quarter turns.
ORIENTATIONS = {
    'math_sine': ('right','up'), 'math_terminal': tuple(ROT),
    'neural_tissue': tuple(ROT), 'void_front': ('right','up'),
    'void_lash': tuple(ROT),
    'art_palette_blade': tuple(ROT), 'art_palette_handle': tuple(ROT),
    'art_palette_complete': tuple(ROT),
}


def orient_point(p,size,direction):
    x,y=p;w,h=size
    if direction=='up':return y,w-x
    if direction=='left':return w-x,h-y
    if direction=='down':return h-y,x
    return x,y


@lru_cache(maxsize=128)
def image(part,i=0,direction='right'):
    spec=PARTS[part]; im=spec.draw(i%spec.frames)
    return im if ROT[direction] is None else im.transpose(ROT[direction])


def target(part,direction):
    spec=PARTS[part]
    # Tissue's reference drawing faces down, not right. Name the published
    # orientation by the actual contact direction, not by its rotation key.
    if part=='neural_tissue':
        face={'right':'down','up':'right','left':'up','down':'left'}[direction]
        name='exotic_'+part+'_'+face
    else:
        name='exotic_'+part+('' if direction=='right' else '_'+direction)
    size=spec.size[::-1] if direction in ('up','down') else spec.size
    rows=[('idle',spec.frames,MS if spec.frames>1 else 1000)]
    tags=['prop','scenery','exotic_hazard',part.split('_')[0]]
    meta={'actor':{'character_id':f'prop_{name}','display_name':name.removeprefix('exotic_').replace('_',' ').title()},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n):return image(part,i,direction)
    def anchors(*_):
        w,h=spec.size
        pts={'center':(w/2,h/2), 'origin':(w/2,h/2), **dict(spec.anchors)}
        return {'anchors':{key:{'x':float(x),'y':float(y)} for key,p in pts.items()
                           for x,y in [orient_point(p,spec.size,direction)]}}
    def render(out_dir,**_):
        Path(out_dir).mkdir(parents=True,exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),frame_size=size,
                        frame_meta_fn=anchors,auto_crop=False,trim=False,actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        Path(out_dir).mkdir(parents=True,exist_ok=True)
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(p,d) for p in PARTS for d in ORIENTATIONS.get(p,('right',)))
