"""Directional air movers and force-field presentation.

The prop loader advances baked idle sheets. Each device's housing and rotor
are painted together for that consumer; an inactive still and an independent
flow strip are published alongside it. The latter is presentation only:
ForceZone (or another gameplay operation) owns the direction and strength.

A right-facing reference has a mouth at (156,60) in a 160x120 frame. Its
192x80 flow carrier begins at (152,20), overlapping the mouth by four units.
Quarter turns transform both coordinates, without independently flipping art.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import math
import random

from PIL import Image, ImageColor

from ...authoring.common_draw import Canvas, mix_color
from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import catmull_rom_path

TAU = math.tau
DEVICE_SIZE = (160, 120)
FLOW_SIZE = (192, 80)
MOUTH = (156, 60)
N = 16
FRAME_MS = 50
ROTATIONS = {'right': None, 'up': Image.Transpose.ROTATE_90,
             'left': Image.Transpose.ROTATE_180, 'down': Image.Transpose.ROTATE_270}


@dataclass(frozen=True)
class Style:
    label: str
    colors: tuple[str, ...]  # ink, dark, base, highlight, edge, accent
    flow: tuple[tuple[int, int, int], tuple[int, int, int]]
    pull: bool = False


STYLES = {
    'steel': Style('Industrial ducted fan', ('#222b32','#43515a','#778b91','#bdcdcb','#e4eae0','#d4a248'), ((90,155,170),(218,245,240))),
    'western': Style('Belt-driven workshop blower', ('#332b2a','#654b3b','#a6764e','#dcb57a','#f4d7a3','#b85b3c'), ((156,147,106),(246,228,186))),
    'science': Style('Laboratory axial turbine', ('#26333d','#425c68','#86a5aa','#ccdfd8','#eff6e8','#53cbbd'), ((70,166,180),(200,250,247))),
    'automaton': Style('Automaton pressure impeller', ('#242b37','#3b495d','#738ba1','#bed3d4','#e7efde','#d4a351'), ((100,159,175),(215,239,240))),
    'math': Style('Vector-field projector', ('#29313d','#465b78','#718faa','#b1d3e2','#edf5ee','#efbd66'), ((104,151,208),(223,247,253))),
    'noodle': Style('Colander vacuum extractor', ('#47322a','#79513a','#bd8d53','#efd39c','#fff0cf','#a34d33'), ((179,146,89),(252,231,184)), True),
    'void': Style('Negative-space suction rift', ('#111218','#25262a','#525359','#d5d6d5','#fafaf4','#f5f5ef'), ((28,29,34),(243,243,235)), True),
}


def rgb(c):
    return ImageColor.getrgb(c) if isinstance(c, str) else c


def mix(a, b, t):
    return mix_color(rgb(a), rgb(b), max(0., min(1., t)))


def rect(c, x, y, X, Y, fill, edge=None, w=1.):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,w)


def arc_points(x, y, r, a, b, n=40):
    return [(x+r*math.cos(a+(b-a)*i/n), y+r*math.sin(a+(b-a)*i/n)) for i in range(n+1)]


def polar(x,y,r,a):
    return x+r*math.cos(a),y+r*math.sin(a)


def panel(c, bounds, p, cut=5, fill=None):
    x,y,X,Y=bounds; ink,dark,base,hi,edge,accent=p.colors
    points=[(x+cut,y),(X-cut,y),(X,y+cut),(X,Y-cut),(X-cut,Y),(x+cut,Y),(x,Y-cut),(x,y+cut)]
    c.poly(points,fill or base,ink,1.8)
    c.line([(x+2,Y-cut),(x+2,y+cut),(x+cut,y+2),(X-cut,y+2)],hi,1.3)
    c.line([(X-2,y+cut),(X-2,Y-cut),(X-cut,Y-2),(x+cut,Y-2)],dark,2.)


def bolts(c,p,points,r=2.5):
    for x,y in points:
        c.bolt((x,y),r,p.colors[3])


def collar(c,p,x=150,y=60,h=54,depth=10, lit=True):
    ink,dark,base,hi,edge,accent=p.colors
    panel(c,(x-depth,y-h/2,x+7,y+h/2),p,3,dark)
    rect(c,x+1,y-h/2+4,x+5,y+h/2-4,base,ink,.9)
    c.line([(x-5,y-h/2+5),(x+4,y-h/2+5)],hi,1.2)
    bolts(c,p,[(x-5,y-h/2+8),(x-5,y+h/2-8)],1.8)
    if lit:
        c.line([(x+4,y-h/2+9),(x+4,y+h/2-9)],hi,1.)


def lamp(c,p,x,y,active):
    ink,dark,base,hi,edge,accent=p.colors
    c.box((x,y),7,4,dark,ink,1.,r=2)
    c.box((x,y),4.7,2.2,accent if active else '#55565b',None,r=1.7)
    if active: c.line([(x-2.8,y-1.1),(x+2.8,y-1.1)],edge,.7)


def impeller(c,p,center,r,n,phase,*,variant='steel'):
    """A radial impeller on the face of a tangential discharge blower."""
    ink,dark,base,hi,edge,accent=p.colors; x,y=center
    c.disk(center,r+3,ink,ink,1.)
    c.disk(center,r,dark,None)
    c.disk(center,r-3,'#24282b',None)
    for j in range(n):
        a=TAU*(j+phase)/n
        def q(s,ang): return polar(x,y,r*s,a+ang)
        if variant=='automaton':
            points=[q(.19,-.22),q(.5,-.23),q(.83,-.05),q(.94,.20),q(.91,.44),q(.67,.40),q(.41,.19),q(.2,.07)]
            c.poly(points,base,ink,1.1)
            c.poly([q(.43,-.12),q(.83,.01),q(.94,.20),q(.87,.27),q(.57,.09)],hi,None)
            c.line([q(.52,.25),q(.69,.35),q(.88,.38)],dark,2.)
            c.line([q(.86,.04),q(.91,.17)],edge,1.)
        else:
            points=[q(.18,-.16),q(.38,-.24),q(.68,-.18),q(.91,.01),q(.95,.24),q(.82,.49),q(.50,.32),q(.20,.11)]
            c.poly(points,base,ink,1.2)
            c.poly([q(.20,-.14),q(.39,-.21),q(.68,-.15),q(.91,.03),q(.95,.24),q(.78,.20),q(.48,.06),q(.25,.03)],hi,None)
            c.line([q(.49,.30),q(.79,.46),q(.90,.30)],dark,1.4)
            c.line([q(.80,-.04),q(.91,.09),q(.93,.22)],edge,1.)
    c.disk(center,r*.27,dark,ink,1.4)
    c.disk(center,r*.21,accent,ink,1.)
    c.disk(center,r*.115,base,ink,1.)
    c.line([(x-r*.08,y-r*.07),(x+r*.07,y-r*.07)],edge,1.)
    # Stationary rim, not a rotating highlight.
    c.line(arc_points(x,y,r+1,math.pi*.94,math.pi*1.82),hi,1.6)
    c.line(arc_points(x,y,r+1,0,math.pi*.84),dark,2.)


def scroll_blower(c,p,phase,active,theme):
    """Visible radial rotor in a volute connected to a right-facing duct."""
    ink,dark,base,hi,edge,accent=p.colors
    # Motor feet / wall brackets, all attached to the case.
    panel(c,(13,96,94,116),p,4,dark)
    bolts(c,p,[(23,108),(83,108)],3.)
    panel(c,(109,75,139,93),p,3,dark)
    bolts(c,p,[(124,85)],2.3)
    # Air exits tangentially at the upper edge of the wheel then bends to the port.
    if theme=='automaton':
        outline=[(8,50),(27,24),(65,14),(94,20),(108,31),(130,35),(148,35),(148,85),(110,85),(100,106),(66,115),(28,104),(9,83)]
    else:
        outline=catmull_rom_path([(8,64),(15,34),(44,19),(77,20),(102,30),(128,36),(148,36),(148,84),(115,84),(98,101),(68,112),(34,108),(14,94)], steps=6)
    c.poly(outline,base,ink,2.2)
    # Outlet duct is part of the casing, with a clearly visible internal flow path.
    c.poly([(77,33),(102,39),(120,43),(147,43),(147,77),(115,77),(102,81),(88,86)],dark,ink,1.2)
    c.poly([(91,40),(118,46),(146,46),(146,52),(116,52),(95,49)],hi,None)
    c.poly([(95,75),(116,69),(146,69),(146,76),(115,76),(104,82)],mix(base,dark,.35),None)
    c.line([(112,39),(112,46)],edge,1.)
    c.line([(112,77),(112,81)],ink,1.3)
    # Face flange and exposed impeller. Open vane silhouettes remain visible.
    cx,cy=(56,68)
    c.disk((cx,cy),46,dark,ink,1.7)
    c.disk((cx,cy),43,base,ink,1.1)
    c.line(arc_points(cx,cy,43,math.pi,math.pi*1.83),hi,2.1)
    c.line(arc_points(cx,cy,43,0,math.pi*.9),dark,2.1)
    impeller(c,p,(cx,cy),34,9 if theme=='automaton' else 6,phase,variant=theme)
    bolts(c,p,[polar(cx,cy,40,a*TAU/8) for a in range(8)],2.1)
    if theme=='western':
        # Narrow leather drive belt and small shaft pulley to one side of the impeller.
        c.tube((36,106),(56,68),3.3,'#513a2d','#987455','#362b25',ink)
        c.disk((36,106),8,dark,ink,1.2); c.disk((36,106),5,base,ink,.9)
        c.disk((56,68),8,dark,ink,1.2); c.disk((56,68),5,hi,ink,.9)
        c.line([(32,103),(52,65)],'#c39b69',1.)
        panel(c,(112,54,133,69),p,2,base)
        for i in range(3): c.line([(116+i*6,58),(116+i*6,65)],dark,1.2)
    else:
        # Segmented automated casing, inset status panel and mechanical fasteners.
        for x in (104,114,124,134):
            c.line([(x,56),(x+3,56),(x+3,65),(x,65)],hi,.85)
        lamp(c,p,120,92,active)
        c.poly([(10,51),(18,39),(25,44),(16,57)],accent,ink,.9)
        c.poly([(75,108),(88,103),(90,107),(80,112)],accent,ink,.9)
    collar(c,p,h=55)


def axial(c,p,phase,active,theme):
    """Side elevation of a ducted axial fan or multi-stage turbine, cut away.

    The rotor axis lies in the play plane. Rotating vanes are projected into
    the visible section; an entirely face-on rotor would imply out-of-plane flow.
    """
    ink,dark,base,hi,edge,accent=p.colors
    sci=theme=='science'
    # Flanged inlet and tapered outlet. The central section is a dark cutaway.
    panel(c,(12,88,126,105),p,4,dark)
    for x in (26,112):
        panel(c,(x-13,100,x+13,112),p,3,base); bolts(c,p,[(x-6,106),(x+6,106)],1.8)
    body=[(10,35),(25,23),(106,23),(129,35),(147,35),(147,85),(129,85),(106,97),(25,97),(10,85)]
    c.poly(body,base,ink,2.)
    c.poly([(15,39),(29,29),(104,29),(129,41),(144,41),(144,79),(129,79),(104,91),(29,91),(15,81)],dark,ink,1.1)
    c.poly([(17,40),(29,32),(105,32),(130,44),(144,44),(144,76),(130,76),(105,88),(29,88),(17,80)],'#202b33',None)
    # Shaft and compressor stages. Dark back vanes first, front vanes second.
    c.tube((28,60),(132,60),5.5,base,hi,dark,ink)
    stages=[(51,25,7,0),(84,24,9,.45),(111,18,7,.9)] if sci else [(62,28,5,0)]
    for x,r,num,offset in stages:
        angles=[TAU*(j+phase+offset)/num for j in range(num)]
        for a in sorted(angles,key=math.cos):
            s=math.sin(a); z=math.cos(a); y=60+r*s
            # Project radial blade taper/lean, with back-facing blades subdued.
            width=(3.6+2.3*abs(z))*(.85 if sci else 1.65)
            tipx=x+4.5*z+(2.5 if sci else 5.0)*s
            rootx=x-2.5*z
            rooty=60+5.5*s
            points=[(rootx-width*.62,rooty),(tipx-width*.70,y-1.7),(tipx+width*.48,y),(rootx+width*.42,rooty)]
            color=mix(dark,hi,.30+.65*max(0.,z))
            c.poly(points,color,ink,1.)
            if z>0: c.line([(rootx-width*.62,rooty),(tipx-width*.70,y-1.7)],edge,.85)
        c.oval((x,60),4.5,8.2,base,ink,1.)
        c.line([(x-1.8,55),(x-1.8,64)],hi,.8)
    # Motor nacelle / stationary stators do not rotate with the shaft.
    if not sci:
        panel(c,(76,48,111,72),p,4,base)
        for x in range(81,109,6): c.line([(x,51),(x,69)],dark,1.6)
        c.poly([(96,48),(103,37),(109,37),(103,48)],base,ink,1.)
        c.poly([(96,72),(103,83),(109,83),(103,72)],base,ink,1.)
    else:
        for x in (70,99):
            for sign in (-1,1):
                c.poly([(x,60+sign*8),(x+3,60+sign*24),(x+7,60+sign*23),(x+4,60+sign*8)],dark,ink,.75)
        c.poly([(122,55),(134,58),(134,62),(122,65)],hi,ink,.9)
    # Repaint top/bottom casing ribs over the cutaway edges.
    for y,sign in ((26,1),(94,-1)):
        c.poly([(25,y),(105,y),(129,38 if sign==1 else 82),(129,44 if sign==1 else 76),(103,y+sign*9),(28,y+sign*9)],hi if sign==1 else base,ink,1.)
        c.line([(28,y+sign*2),(103,y+sign*2)],edge if sign==1 else dark,1.3)
    for x in ((29,122) if sci else (31,118)):
        for y in (28,92): bolts(c,p,[(x if x<100 else x-10,y)],2.)
    if sci:
        for x in (40,95):
            rect(c,x,25,x+5,34,accent,ink,.75); rect(c,x,86,x+5,95,accent,ink,.75)
        panel(c,(65,8,103,23),p,3,dark)
        c.box((75,15),5,3,accent if active else dark,ink,.7,r=1)
        for x in (85,92,97): c.line([(x,12),(x,17)],hi,1.2)
    else:
        panel(c,(71,8,104,23),p,3,dark)
        for x in (78,85,92): c.line([(x,11),(x,18)],base,2.)
        lamp(c,p,116,103,active)
        for x in (28,37): c.poly([(x,24),(x+4,24),(x+9,32),(x+5,32)],accent,ink,.65)
    collar(c,p,x=11,h=56,depth=5,lit=False)
    collar(c,p,h=54)


def extractor(c,p,phase,active):
    """A kitchen colander-like bell intake with a copper extraction motor."""
    ink,dark,base,hi,edge,accent=p.colors
    panel(c,(11,92,78,113),p,5,dark); bolts(c,p,[(23,105),(66,105)],2.5)
    c.disk((44,64),37,dark,ink,1.8); c.disk((44,64),34,base,ink,1.3)
    impeller(c,p,(44,64),27,6,phase,variant='western')
    for a in range(6): bolts(c,p,[polar(44,64,32,a*TAU/6)],1.9)
    # Smooth reduction from the broad perforated copper bowl to the suction pipe.
    c.poly([(71,50),(86,50),(102,38),(123,29),(147,23),(147,97),(123,91),(102,82),(86,70),(71,70)],base,ink,1.8)
    c.poly([(75,53),(87,53),(104,42),(124,33),(145,27),(145,44),(126,48),(107,54),(88,60),(75,60)],hi,None)
    c.poly([(74,65),(91,64),(108,70),(127,81),(145,85),(145,93),(124,87),(103,78),(87,67)],dark,None)
    # Perforations follow the flared bowl, not a flat grille across the mouth.
    for x in (106,118,130,140):
        spread=(x-98)*.59
        for j in range(-2,3):
            y=60+j*spread*.38
            c.oval((x,y),1.85+abs(j)*.18,2.3,ink,dark,.5)
            c.line([(x-.6,y+1.5),(x+.8,y+1.5)],hi,.7)
    for x in (85,96):
        top=50 if x==85 else 43
        rect(c,x,top,x+3,120-top,accent,ink,.8)
        c.line([(x+1,top+2),(x+1,118-top)],hi,1.)
    c.box((122,28),13,3.7,dark,ink,1.1,r=2.5)
    c.box((122,92),13,3.7,dark,ink,1.1,r=2.5)
    c.line([(112,27),(132,27)],hi,1.1); c.line([(112,91),(132,91)],hi,1.1)
    c.box((149,60),6,39,base,ink,1.6,r=3)
    c.line([(152,25),(152,95)],hi,2.)
    lamp(c,p,62,101,active)


def vector_projector(c,p,phase,active):
    ink,dark,base,hi,edge,accent=p.colors
    # An angular vector-field instrument with an exposed rotating compass dial.
    outline=[(8,60),(33,18),(76,18),(104,35),(126,35),(148,24),(148,96),(126,85),(104,85),(76,102),(33,102)]
    c.poly(outline,dark,ink,2.)
    c.poly([(13,60),(36,23),(74,23),(102,40),(126,40),(142,31),(142,89),(126,80),(102,80),(74,97),(36,97)],base,ink,1.2)
    c.poly([(14,60),(36,23),(74,23),(102,40),(126,40),(142,31),(142,37),(126,47),(101,47),(73,30),(39,30)],hi,None)
    c.poly([(16,60),(39,90),(72,90),(100,74),(126,74),(142,84),(142,89),(126,80),(102,80),(74,97),(36,97)],dark,None)
    cx,cy=56,60
    c.disk((cx,cy),31,dark,ink,1.8); c.disk((cx,cy),26,'#293746',ink,1.)
    for i in range(24):
        a=TAU*i/24; c.line([polar(cx,cy,22 if i%6 else 19,a),polar(cx,cy,25,a)],hi,1.2 if i%6 else 1.8)
    for k in range(3):
        a=TAU*(k/3+phase/3); q=lambda r,b=0:polar(cx,cy,r,a+b)
        c.poly([q(5,-.35),q(15,-.30),q(21),q(15,.30),q(5,.35)],accent if active else base,ink,.9)
        c.line([q(7,-.28),q(15,-.22),q(20)],edge,.8)
    c.disk((cx,cy),5,hi,ink,1.)
    for x in (101,114,127):
        c.line([(x-7,49),(x+1,60),(x-7,71)],dark,6.3)
        c.line([(x-7,49),(x+1,60),(x-7,71)],accent if active else base,3.)
    c.poly([(147,24),(155,29),(155,91),(147,96)],hi,ink,1.3)
    c.line([(152,38),(152,82)],accent if active else dark,2.)
    bolts(c,p,[(36,28),(36,92),(75,29),(75,91)],2.)


def rift(c,p,phase,active):
    # A one-sided black-and-white tear, rather than a purple portal or a rotor.
    # Its mouth opens to the right; flow art converges on that edge.
    ink,dark,base,hi,edge,accent=p.colors
    t=TAU*phase if active else 0.
    cx=129
    def profile(sign, width):
        pts=[]
        for j in range(27):
            y=8+104*j/26
            envelope=max(0.,math.sin(math.pi*j/26))**.60
            x=cx+sign*width*envelope+2.8*envelope*math.sin(j*1.4+t)+1.5*envelope*math.sin(j*2.4-t)
            pts.append((x,y))
        return pts
    if not active:
        # A closed scar still has the same mouth coordinate as the open tear.
        scar=profile(-1,4)+profile(1,2)[::-1]
        c.poly(scar,ink,edge,1.3)
        c.line([(126,45),(117,36),(110,39)],edge,1.3)
        c.line([(127,75),(117,82),(111,96)],edge,1.3)
        return
    outer=profile(-1,50)+profile(1,24)[::-1]
    c.poly(outer,edge,ink,1.3)
    inner=profile(-1,44)+profile(1,20)[::-1]
    c.poly(inner,'#121217',None)
    c.poly(profile(-1,36)+profile(-1,42)[::-1],dark,None)
    c.line(profile(1,22),hi,2.1)
    c.line(profile(-1,47),hi,1.3)
    # Irregular branching cracks grow out of the solid side of the tear.
    branches=[[(108,31),(87,20),(77,24),(61,12)],
              [(90,49),(74,43),(64,49),(50,45)],
              [(88,69),(72,65),(66,69),(57,79)],
              [(107,94),(91,101),(84,95),(66,111)]]
    for k,points in enumerate(branches):
        deform=[(x+math.sin(t+k+j*.9)*1.3*j,y+math.cos(t+k*1.7)*.9*j) for j,(x,y) in enumerate(points)]
        c.poly([deform[0],deform[1],deform[2],deform[3],(deform[2][0]+3,deform[2][1]+4),
                (deform[1][0]+2,deform[1][1]+6)],ink,edge,1.1)
        if k in (0,2):
            x,y=deform[1];c.poly([(x,y),(x-7,y-9),(x-17,y-11),(x-9,y-4)],ink,edge,.8)
    for k,(x,y) in enumerate([(99,33),(94,55),(89,78),(105,94)]):
        q=1.2*math.sin(t+k*1.5)
        c.poly([(x,y+q),(x+5,y-3+q),(x+14,y-2+q),(x+6,y+1+q)],hi,None)



@lru_cache(maxsize=128)
def device(theme, i=0, active=True):
    c=Canvas(DEVICE_SIZE,super_scale=3); p=STYLES[theme]; phase=(i%N)/N if active else 0.
    if theme in ('steel','science'): axial(c,p,phase,active,theme)
    elif theme in ('western','automaton'): scroll_blower(c,p,phase,active,theme)
    elif theme=='noodle': extractor(c,p,phase,active)
    elif theme=='math': vector_projector(c,p,phase,active)
    else: rift(c,p,phase,active)
    return c.finish()


def fade(q):
    return max(0.,math.sin(math.pi*max(0.,min(1.,q))))**.65


@lru_cache(maxsize=128)
def flow(theme,i=0):
    """Open streamlines and particles with the correct signed transport.

    Each streak is parameterized from mouth to field edge, with narrower
    streamlines near the mouth. Suction runs the same trajectories backward.
    The ends fade in/out: no flashing collision implication at loop boundaries.
    """
    p=STYLES[theme]; c=Effect(FLOW_SIZE,scale=3); w,h=FLOW_SIZE
    mid=h/2; t=(i%N)/N; dark,light=p.flow; sign=-1 if p.pull else 1
    rng=random.Random(81)
    # Several staggered, parallel streamlines. Every lane has its own phase
    # so a snapshot never collapses the airflow into one diagonal band.
    for lane_idx in range(7):
        lane=(lane_idx-3)/3
        shift=rng.random(); amplitude=rng.uniform(2.3,4.4)
        for j in range(3):
            q=(j/3+shift+t*sign)%1
            length=rng.uniform(.23,.32)
            pts=[]; widths=[]
            for k in range(22):
                u=k/21; z=q+(u-.5)*length
                if z<.012 or z>.988: continue
                x=2+(w-4)*z
                y=mid+lane*(20+15*z)+amplitude*math.sin(TAU*(z*.9+shift))*(.3+.7*z)
                y=max(3.,min(h-3.,y))
                pts.append((x,y)); widths.append((.06+1.03*math.sin(math.pi*u)**.9)*fade(z))
            if len(pts)>=2:
                a=.84*fade(q)
                c.ribbon(pts,[v*1.9 for v in widths],dark,a*.78)
                c.ribbon(pts,widths,light,a)
    # Small distinct, directional streaks carry motion through the space
    # between the long streamlines. The tail always trails the direction.
    for j in range(27):
        q=(rng.random()+t*sign)%1; lane=rng.uniform(-.94,.94); x=4+(w-8)*q
        y=mid+lane*(19+16*q)+1.5*math.sin(TAU*(q+j*.17)); a=fade(q)*.82
        length=rng.uniform(3.5,11); x2=x-sign*length
        if 3<x2<w-3 and 4<y<h-4:
            c.ribbon([(x2,y+lane*.8),(x-sign*length*.40,y+.4),(x,y)],[.06,.7,1.1],dark,a)
            c.ellipse((x,y),1.8,.78,light,a*.98)
    if theme=='math':
        # Moving vector heads on a dashed field: true signed arrows, not a laser.
        for row in (-1,0,1):
            for j in range(4):
                q=(j/4+t)%1; x=9+(w-18)*q; y=mid+row*(15+10*q); a=fade(q)*.90
                if 10<x<w-10:
                    c.line([(x-9,y),(x+5,y)],light,1.2,a)
                    c.poly([(x+8,y),(x+1,y-4),(x+1,y+4)],light,a)
    elif theme=='void':
        # Flat paper-like shards get smaller as they approach the mouth.
        for j in range(12):
            q=(j/12-t)%1; lane=(-1 if j%2 else 1)*(.25+.68*((j*7)%11)/10)
            x=4+(w-8)*q; y=mid+lane*(16+18*q)
            length=3+8*q
            if x+length<w-2:
                points=[(x,y),(x+length,y-1.3-1.4*q),(x+length*.65,y+1.5+q)]
                c.poly(points,light,fade(q)*.93); c.line(points,dark,.7,fade(q)*.8)
    return c.finish()


def orient_image(im, direction):
    rotation=ROTATIONS[direction]
    return im if rotation is None else im.transpose(rotation)


def rotate_point(p,size,direction):
    x,y=p; w,h=size
    return {'right':(x,y),'up':(y,w-x),'left':(w-x,h-y),'down':(h-y,x)}[direction]


def part_image(theme,part,direction='right',i=0):
    im=flow(theme,i) if part=='flow' else device(theme,i,active=part!='off')
    return orient_image(im,direction)


def target(theme,part,direction):
    p=STYLES[theme]; suffix='' if direction=='right' else '_'+direction
    name=f'airflow_{theme}{suffix}_{part}'
    base_size=FLOW_SIZE if part=='flow' else DEVICE_SIZE
    size=base_size[::-1] if direction in ('up','down') else base_size
    rows=[('idle',1,1000)] if part=='off' else [('idle',N,FRAME_MS)]
    tags=['prop','scenery','airflow',theme,'suction' if p.pull else 'blower',part]
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{p.label} {part} ({direction})'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n): return part_image(theme,part,direction,i)
    def anchors(*_):
        w,h=size; origin=(w/2,h/2)
        pts={'origin':origin,'center':origin,'mouth':rotate_point((4,40) if part=='flow' else MOUTH,base_size,direction)}
        return {'anchors':{key:{'x':float(x),'y':float(y)} for key,(x,y) in pts.items()}}
    def render(out_dir,**_):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=False,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(theme,part,direction) for theme in STYLES
             for direction in ROTATIONS for part in ('device','off','flow'))


FACE_ROTOR_SIZE = (112, 112)
FACE_FRAME_SIZE = (144, 144)


@lru_cache(maxsize=32)
def face_rotor(i=0):
    c=Canvas(FACE_ROTOR_SIZE,super_scale=3); x=y=56
    p=STYLES['steel']; ink,dark,base,hi,edge,accent=p.colors
    for j in range(5):
        a=TAU*(j+(i%N)/N)/5
        q=lambda r,b: polar(x,y,r,a+b)
        outer=[q(10,-.26),q(20,-.27),q(35,-.08),q(47,.15),q(50,.34),q(47,.55),q(35,.57),q(20,.25),q(10,.13)]
        c.poly(catmull_rom_path(outer,steps=5),base,ink,1.45)
        c.poly(catmull_rom_path([q(11,-.24),q(20,-.25),q(35,-.05),q(47,.17),q(50,.33),q(38,.33),q(23,.03),q(11,-.04)],steps=5),hi,None)
        c.line([q(35,.00),q(46,.19),q(48,.32)],edge,1.2)
        c.line([q(23,.22),q(36,.53),q(45,.51)],dark,1.4)
    c.disk((x,y),14,dark,ink,1.8);c.disk((x,y),11,base,ink,1.1)
    c.disk((x,y),7,accent,ink,1.1);c.disk((x,y),3.3,hi,ink,.8)
    return c.finish()


@lru_cache(maxsize=2)
def face_shroud():
    c=Canvas(FACE_FRAME_SIZE,super_scale=3);p=STYLES['steel'];ink,dark,base,hi,edge,accent=p.colors
    panel(c,(5,5,139,139),p,12,dark)
    panel(c,(9,9,135,135),p,11,base)
    c.disk((72,72),62,ink,None);c.disk((72,72),60,dark,None);c.disk((72,72),57,base,None)
    c.line(arc_points(72,72,59,math.pi,math.pi*1.78),hi,2.)
    c.line(arc_points(72,72,59,.03,math.pi*.86),dark,2.)
    # Clear the real aperture. The rotor and shroud have distinct bounds.
    c.disk((72,72),53,(0,0,0,0),None)
    bolts(c,p,[(18,18),(126,18),(18,126),(126,126)],3.5)
    for x in (40,49,58):
        c.poly([(x,130),(x+5,130),(x+9,135),(x+4,135)],accent,ink,.65)
    return c.finish()


@lru_cache(maxsize=2)
def face_grille():
    c=Canvas(FACE_FRAME_SIZE,super_scale=3);p=STYLES['steel'];ink,dark,base,hi,edge,accent=p.colors
    for r in (22,37,51):
        c.line(arc_points(72,72,r,0,TAU,n=80),ink,2.3)
        c.line(arc_points(72,72,r,math.pi*.82,math.pi*1.84),base,.95)
    for j in range(6):
        a=TAU*j/6+math.pi/6;a0=polar(72,72,11,a);a1=polar(72,72,54,a)
        c.line([a0,a1],ink,2.4);c.line([a0,a1],base,1.)
    c.disk((72,72),9,base,ink,1.2);c.disk((72,72),4,hi,ink,.85)
    return c.finish()


def face_image(part,i=0):
    if part=='rotor':return face_rotor(i)
    if part=='reverse':return face_rotor(-i%N)
    if part=='shroud':return face_shroud()
    if part=='grille':return face_grille()
    # Ordinary prop art draws a complete guarded fan. Do not infer a damage
    # volume from the complete prop, or an in-plane force from its screen face.
    im=Image.new('RGBA',FACE_FRAME_SIZE)
    c=Canvas(FACE_FRAME_SIZE,super_scale=3);c.disk((72,72),54,'#20282f',None)
    im.alpha_composite(c.finish());im.alpha_composite(face_rotor(i),(16,16));im.alpha_composite(face_shroud());im.alpha_composite(face_grille())
    return im


def face_target(part):
    name='airflow_fan_face_'+part
    size=FACE_ROTOR_SIZE if part in ('rotor','reverse') else FACE_FRAME_SIZE
    rows=[('idle',1,1000)] if part in ('shroud','grille') else [('idle',N,FRAME_MS)]
    tags=['prop','scenery','airflow','industrial',part]
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'Face-on industrial fan {part}'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n):return face_image(part,i)
    def anchors(*_):
        w,h=size;return {'anchors':{k:{'x':w/2,'y':h/2} for k in ('origin','center','axle')}}
    def render(out_dir,**_):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),frame_size=size,
                        frame_meta_fn=anchors,auto_crop=False,trim=False,actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS.update(dict(face_target(part) for part in ('rotor','reverse','shroud','grille','complete')))
