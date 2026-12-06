"""Reusable side-on belts, lift cars and railway signals.

The belt loop is surface artwork; it never moves a body by itself. Lift cars
are static layered platform looks, moved by MovingPlatformState. A crossing
arm is a rigid part (hinge at a named anchor), with end-pose props for use with
existing switched gates. No baked world motion, detached shadows or hazard
activation clocks. The existing Frontier semaphore and Eureka guide-rail
painters supply their standalone versions.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache, partial
from pathlib import Path
import math

from PIL import Image
from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet
from ._town_kit import Canvas as TownCanvas
from .eureka_tether_props import guide_rail
from .frontier_slice_props import _railhead_semaphore

INK = '#252a32'
TAU = math.tau
BELT_SIZE = (240, 80)
BELT_SPAN = (28, 212)
BELT_TOP = 10
LIFT_SIZE = (192, 124)
LIFT_SPAN = (16, 176)
LIFT_TOP = 92
LIFT_RIM = 19


@dataclass(frozen=True)
class Material:
    dark: str
    face: str
    light: str
    trim: str
    accent: str
    tread: str
    tread_hi: str


STEEL = Material('#394752','#627989','#b4c6ca','#40505d','#e2b653','#313d45','#70838c')
BRASS = Material('#594035','#99754d','#dcb77b','#805337','#c38a42','#554b42','#b6a88a')
FOOD = Material('#6f4730','#ba8550','#f1d19b','#9e6035','#ad4734','#b6a078','#ead7ad')
AUTO = Material('#303f51','#597992','#b5d7d8','#37647a','#78e1c5','#304750','#87aeb9')


def rect(c,x,y,X,Y,fill,edge=None,w=1):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,w)


def plate(c,x,y,X,Y,m,fill=None,ch=3):
    ch=min(ch,(X-x)/3,(Y-y)/3)
    pts=[(x+ch,y),(X-ch,y),(X,y+ch),(X,Y-ch),(X-ch,Y),(x+ch,Y),(x,Y-ch),(x,y+ch)]
    c.poly(pts,fill or m.face,INK,1.25)
    c.line([(x+1,Y-ch),(x+1,y+ch),(x+ch,y+1),(X-ch,y+1)],m.light,1)
    c.line([(X-1,y+ch),(X-1,Y-ch),(X-ch,Y-1),(x+ch,Y-1)],m.dark,1.25)


def ring(c,x,y,r,m,phase=0):
    c.disk((x,y),r,INK,None)
    c.disk((x,y),r-1.3,m.face,INK,.6)
    c.disk((x,y),r*.72,m.dark,None)
    for j in range(5):
        a=TAU*(phase+j/5)
        c.tube((x+math.cos(a)*r*.22,y+math.sin(a)*r*.22),
               (x+math.cos(a)*r*.78,y+math.sin(a)*r*.78),1.45,m.face,m.light,edge=None)
    c.disk((x,y),r*.30,m.light,INK,.9)
    c.bolt((x,y),max(1.5,r*.15),m.trim)


def motor(c,x,y,m,phase):
    plate(c,x-5,y-5,x+45,y+22,m,m.dark)
    c.box((x+12,y+8),16,10,m.face,INK,1.3,r=5)
    for i in range(6):
        xx=x+i*4
        c.line([(xx,y),(xx,y+15)],m.dark,2.2)
        c.line([(xx+1,y+1),(xx+1,y+13)],m.light,.9)
    plate(c,x+26,y-2,x+42,y+18,m)
    ring(c,x+34,y+8,6,m,phase)
    c.disk((x+6,y+19),1.6,m.accent,INK,.5)


# A closed capsule has a real return run: marks moving right along its top
# travel left along its bottom. End drums use the same arc-length phase.
R=14.0
A,B=BELT_SPAN
CY=BELT_TOP+R
STRAIGHT=B-A
LENGTH=2*STRAIGHT+TAU*R
TEETH=26


def belt_site(s):
    s=s%LENGTH
    if s<STRAIGHT:return A+s,CY-R,0.
    s-=STRAIGHT
    if s<math.pi*R:
        a=-math.pi/2+s/R
        return B+R*math.cos(a),CY+R*math.sin(a),a+math.pi/2
    s-=math.pi*R
    if s<STRAIGHT:return B-s,CY+R,math.pi
    a=math.pi/2+(s-STRAIGHT)/R
    return A+R*math.cos(a),CY+R*math.sin(a),a+math.pi/2


def belt(p,style='steel',direction=1):
    m={'steel':STEEL,'western':BRASS,'noodle':FOOD}[style]
    c=Canvas(BELT_SIZE,3)
    # Braced frame below the moving loop. No supports intrude above its top.
    for x in (37,120,203):
        c.poly([(x-10,42),(x+10,42),(x+8,70),(x-9,70)],m.dark,INK,1.2)
        c.poly([(x-7,44),(x-3,44),(x-3,68),(x-7,68)],m.face,None)
        plate(c,x-17,69,x+17,75,m,m.trim,ch=2)
        side=-1 if x==203 else 1
        c.tube((x+side*9,66),(x+side*29,45),2.8,m.face,m.light,m.dark)
    plate(c,23,40,217,51,m,'#e6d6ad' if style=='noodle' else m.trim)
    if style=='noodle':
        for x in (37,120,203):
            c.box((x,55),7,4,'#9b5035',INK,.9,r=2)
            c.bolt((x,55),1.8,'#e4bc79')
        for x in (28,212):c.bolt((x,46),2,m.face)
    motor(c,151,51,m,p*direction)
    # Side face of the closed loop, with visible spaced support rollers.
    c.box((120,CY),STRAIGHT/2+R,R,m.tread,INK,1.25,r=R)
    c.box((120,CY),STRAIGHT/2+R-4,R-4,m.dark,INK,.75,r=R-4)
    for x in (A, B):
        ring(c,x,CY,10.5,m,p*direction*.4)
    for x in range(50,212,23):
        ring(c,x,CY,7.7,m,p*direction*.8)
    # Cross-section of a moving belt/slat. Travel by two pitches per cycle.
    # The upper edge stays level for all frames, independent of tread phase.
    for j in range(TEETH):
        x,y,a=belt_site((j+2*p*direction)*LENGTH/TEETH)
        tx,ty=math.cos(a),math.sin(a)
        nx,ny=-ty,tx  # inward normal
        d=4.7 if style!='noodle' else 5.4
        thick=4 if style=='western' else 3.2
        q=[(x-tx*d+nx*.35,y-ty*d+ny*.35),(x+tx*d+nx*.35,y+ty*d+ny*.35),
           (x+tx*d+nx*thick,y+ty*d+ny*thick),(x-tx*d+nx*thick,y-ty*d+ny*thick)]
        c.poly(q,m.tread_hi if style!='western' else m.face,None)
        c.line(q[:2],m.light,.85)
        if style=='western':
            c.disk((x+nx*2,y+ny*2),1,m.dark,None)
        elif style=='noodle':
            # Stitching on the food-safe canvas edge. Keep the marks attached
            # to the traveling surface rather than to the stationary frame.
            c.line([(x-tx*2.8+nx*2,y-ty*2.8+ny*2),(x+tx*2.8+nx*2,y+ty*2.8+ny*2)],m.tread,.65)
            for d0 in (-2.5,2.5):c.disk((x+tx*d0+nx*2.1,y+ty*d0+ny*2.1),.45,'#f7ebcd',None)
    # Protective side girder leaves the upper and lower moving runs visible.
    plate(c,42,19,198,29,m,m.trim,ch=2)
    for x in (47,77,107,137,167,193):c.bolt((x,24),1.65,m.light)
    if style=='steel':
        if direction:
            for x in (91,111,131):
                c.poly([(x+direction*dx,y) for dx,y in ((-6,20),(0,20),(6,24),(0,28),(-6,28),(0,24))],m.accent,None)
        else:
            for x in (106,114):rect(c,x,20,x+3,28,m.accent)
    elif style=='western':
        for x in (88,120,152):c.line([(x-6,25),(x+6,25)],m.light,1.1)
    else:
        # Cream enamel, wood braces and a small red manufacturer's badge.
        plate(c,95,20,145,28,m,'#eee0bd',ch=1)
        for x in (106,120,134):c.oval((x,24),3,1.6,m.accent,None)
    return c.finish()


def lift_car(theme='steel',front=False):
    m={'steel':STEEL,'mine':BRASS,'automaton':AUTO}[theme]
    c=Canvas(LIFT_SIZE,3)
    left,right=LIFT_SPAN; top=LIFT_TOP
    if front:
        # One low near guard, matched to the platform look's rim_px. This
        # row is not used as a physical wall; riders can jump over it.
        plate(c,left,top-6,right,top+7,m,m.trim,ch=2)
        for x in (left+4,60,104,148,right-4):
            c.tube((x,top-2),(x,top-LIFT_RIM+2),1.9,m.dark,m.light,edge=INK)
        plate(c,left,top-LIFT_RIM,right,top-LIFT_RIM+4,m,m.face,ch=1)
        for x in (left+5,right-5):c.bolt((x,top+1),2.1,m.light)
        return c.finish()
    # The underside and suspension load path are physically connected.
    for x in (32,160):
        plate(c,x-11,top-1,x+11,top+19,m,m.dark)
        ring(c,x,top+12,7,m)
        c.tube((x,top+11),(x+(-11 if x<96 else 11),top+21),2.0,m.face,m.light)
    plate(c,left,top,right,top+17,m,m.face,ch=2)
    rect(c,left,top,right,top+2,m.light)
    if theme=='mine':
        for x in range(left+2,right-2,16):
            c.line([(x,top+3),(x,top+15)],m.dark,1.2)
            c.line([(x+3,top+6),(x+10,top+7),(x+13,top+6)],m.light,.65)
        # Timber hoist cage, forged straps and crossed back bracing.
        for x in (left+6,right-6):
            plate(c,x-6,27,x+6,top,m,'#9e734c',ch=1.5)
            for y in range(33,top-4,21):
                rect(c,x-6,y,x+6,y+4,STEEL.dark,INK,.65)
                c.bolt((x,y+2),1.3,STEEL.light)
        c.tube((left+12,top-3),(right-12,32),2.6,m.dark,m.face,edge=INK)
        c.tube((left+12,32),(right-12,top-3),2.6,m.dark,m.face,edge=INK)
        plate(c,left-1,22,right+1,34,m,m.dark)
        plate(c,58,15,134,24,m,m.face)
        for x in (64,128):c.bolt((x,20),2.0,m.light)
    elif theme=='steel':
        for x in (left+5,right-5):
            plate(c,x-5,27,x+5,top,m,m.dark,ch=2)
            rect(c,x-3,30,x-1,top-2,m.light)
        for x in range(left+15,right-4,16):
            c.tube((x,top-4),(x,52),1.2,m.face,edge=None)
        for y in range(52,top-3,13):c.line([(left+8,y),(right-8,y)],m.dark,1.3)
        plate(c,left-1,21,right+1,32,m,m.trim)
        for x in range(32,168,24):c.bolt((x,26.5),1.8,m.light)
        for x in range(21,160,20):
            c.poly([(x,top+5),(x+8,top+5),(x+16,top+14),(x+8,top+14)],m.accent,None)
    else:
        # Open sided maglev service pallet; guide shoes and power bus are
        # below the deck, not floating decorative elements in the passage.
        for x in (26,166):
            plate(c,x-12,top+2,x+12,top+20,m,m.dark)
            c.box((x,top+12),8,4,m.accent,INK,1,r=2)
        plate(c,49,top+4,143,top+23,m,m.trim)
        for x in range(58,140,13):
            rect(c,x,top+8,x+5,top+19,m.dark)
            rect(c,x+1,top+8,x+2,top+18,m.light)
        # Raised posts only at the rear corners; no roof obstructing jumps.
        for x in (left+5,right-5):
            plate(c,x-4,top-24,x+4,top,m,m.dark,ch=1)
            c.disk((x,top-19),2.8,m.accent,INK,.7)
        c.line([(left+9,top-18),(right-9,top-18)],m.face,2.0)
        return c.finish()
    # Roof clevis and cable socket for either suspended cage.
    c.tube((73,22),(96,10),2.8,m.dark,m.light)
    c.tube((119,22),(96,10),2.8,m.dark,m.light)
    c.disk((96,10),5.5,m.face,INK,1.3)
    c.disk((96,10),2.4,INK,None)
    return c.finish()


def shaft_rails(p):
    # The Eureka tether and this shaft use the same machined channel kit.
    # 2px/unit is already the established guide-rail art density.
    c=TownCanvas('infrastructure_shaft',112,96,ppu=2)
    guide_rail(c,3,3,93)
    guide_rail(c,99,3,93)
    return c.image()


def head_sheave(p):
    c=Canvas((320,88),3);m=STEEL
    for x in (17,303):
        plate(c,x-8,12,x+8,79,m,m.dark)
        c.tube((x,70),(x+(35 if x<160 else -35),30),4,m.face,m.light,m.dark)
    plate(c,7,7,313,22,m,m.trim)
    plate(c,51,24,304,37,m,m.dark)
    for x in (17,303,56,298):c.bolt((x,15 if x in (17,303) else 30),2.7,m.light)
    # Two sheaves let the return cable and counterweight occupy a separate
    # lane. Both outgoing cables meet their tangent and share a top run.
    for x in (104,272):
        plate(c,x-30,24,x+30,58,m,m.dark)
        ring(c,x,42,24,m,p)
    c.line([(104,18),(272,18)],INK,3)
    c.line([(104,17.4),(272,17.4)],m.light,.75)
    for x in (80,296):
        c.line([(x,42),(x,80)],INK,3)
        c.line([(x-.7,42),(x-.7,80)],m.light,.7)
    return c.finish()


def cable(p):
    c=Canvas((16,128),3)
    # No baked payout. A repeatable cable raster can be stretched along a
    # simulation-defined line, or placed as a fixed shaft prop.
    rect(c,5,3,11,125,'#39434b')
    rect(c,6,3,8,125,'#a0aeb3')
    for y in range(5,121,6):
        c.line([(5,y),(11,y+4)],'#57676f',1.25)
    return c.finish()


def counterweight(p):
    c=Canvas((64,100),3);m=STEEL
    c.tube((32,9),(32,20),2.6,m.dark,m.light)
    c.disk((32,9),4.5,m.face,INK,1.2);c.disk((32,9),1.9,INK,None)
    plate(c,12,18,52,91,m,m.dark)
    for y in range(23,85,12):
        plate(c,17,y,47,y+10,m,m.face,ch=1)
        c.bolt((22,y+5),1.7,m.light);c.bolt((42,y+5),1.7,m.light)
    for x in (9,55):
        plate(c,x-3,20,x+3,90,m,m.trim,ch=1)
    return c.finish()


SIGNAL_SIZE=(72,144)
GATE_SIZE=(184,200)
GATE_PIVOT=(38,150)
GATE_END=(176,150)
ARM_SIZE=(168,24)
ARM_PIVOT=(24,12)


def crossing_mast(p,warning=False):
    c=Canvas(SIGNAL_SIZE,3);m=STEEL
    plate(c,32,16,40,136,m,m.dark,ch=1)
    plate(c,23,132,49,140,m,m.face)
    for y in (61,103):plate(c,30,y,42,y+5,m,m.trim,ch=1)
    # Crossbuck, not a painted danger area.
    for a in (-39,39):
        c.box((36,27),25,5,'#e7e3cd',INK,1.1,r=1,angle=a)
        t=math.radians(a);v=(math.cos(t),math.sin(t))
        for z in (-15,15):
            c.disk((36+z*v[0],27+z*v[1]),1.6,m.dark,None)
    plate(c,10,49,62,59,m,m.dark)
    for j,x in enumerate((20,52)):
        c.disk((x,56),13,INK,None)
        c.disk((x,57),10.4,m.dark,INK,.6)
        on=warning and ((p*2)%2<1 if j==0 else (p*2)%2>=1)
        c.disk((x,57),7.8,'#f45235' if on else '#632e2c',INK,.8)
        c.oval((x-1.8,54),3.9,2.4,'#ffba77' if on else '#9b5744',None)
        c.poly([(x-12,53),(x-9,44),(x+9,44),(x+12,53),(x+8,50),(x-8,50)],m.dark,INK,.8)
    return c.finish()


def gate_arm(p):
    c=Canvas(ARM_SIZE,3)
    # Short counterweighted tail and a long striped beam; pivot remains at
    # (24,12). Art may be rotated by the engine, not by the idle loop.
    plate(c,4,5,28,19,STEEL,STEEL.dark,ch=2)
    c.poly([(24,7),(158,8),(162,12),(158,16),(24,17)],'#e8e4d2',INK,1.2)
    for x in range(35,150,24):
        c.poly([(x,7.5),(x+11,7.6),(x+18,16.4),(x+7,16.5)],'#b64c38',None)
        c.line([(x+2,8.2),(x+10,8.2)],'#f28568',.85)
    c.line([(28,8),(157,9)],'#ffefcc',.7)
    c.disk(ARM_PIVOT,6,STEEL.face,INK,1.2)
    c.bolt(ARM_PIVOT,2.5,STEEL.light)
    return c.finish()


def gate_base(p):
    c=Canvas((76,72),3);m=STEEL
    plate(c,11,59,65,68,m,m.dark)
    plate(c,25,16,51,60,m,m.face)
    plate(c,18,11,58,40,m,m.trim)
    for x in (24,52):c.bolt((x,16),2.3,m.light)
    ring(c,38,28,10,m)
    plate(c,27,43,49,55,m,m.dark)
    for x in range(31,49,5):c.line([(x,46),(x,52)],m.light,.8)
    return c.finish()


def gate_pose(p,raised=False):
    c=Image.new('RGBA',GATE_SIZE)
    # Same pivot in both end poses, using the same independently authored arm.
    c.alpha_composite(gate_base(0),(0,122))
    a=gate_arm(0)
    if raised:
        a=a.transpose(Image.Transpose.ROTATE_90)
        pivot=(ARM_PIVOT[1],ARM_SIZE[0]-1-ARM_PIVOT[0])
    else:pivot=ARM_PIVOT
    c.alpha_composite(a,(GATE_PIVOT[0]-pivot[0],GATE_PIVOT[1]-pivot[1]))
    return c


def semaphore(p,clear=False):
    c=TownCanvas('standalone_semaphore',64,80,ppu=2)
    _railhead_semaphore(c,10,5,76,clear=clear)
    return c.image()


@dataclass(frozen=True)
class Spec:
    size: tuple[int,int]
    draw: object
    anchors: dict
    n: int=1
    ms: int=400
    front: object=None


SPECS={}
for style in ('steel','western','noodle'):
    for suffix,direction in (('right',1),('left',-1),('off',0)):
        # A two-pitch loop requires eight samples per pitch at minimum.
        # Reverse changes motion, not material lighting or fixed hardware.
        SPECS[f'infra_belt_{style}_{suffix}']=Spec(BELT_SIZE,partial(belt,style=style,direction=direction),
            {'origin':(120,40),'surface_left':(A,BELT_TOP),'surface_right':(B,BELT_TOP)},
            n=16 if direction else 1,ms=50 if direction else 400)
for theme in ('steel','mine','automaton'):
    anchors={'origin':(96,LIFT_TOP),'deck_left':(16,LIFT_TOP),'deck_right':(176,LIFT_TOP)}
    if theme!='automaton':anchors['cable']=(96,10)
    SPECS[f'infra_lift_{theme}']=Spec(LIFT_SIZE,partial(lift_car,theme),anchors,
        front=partial(lift_car,theme,True) if theme!='automaton' else None)
SPECS.update({
    'infra_shaft_rails':Spec((224,192),shaft_rails,{'origin':(112,96),'rail_left':(16,96),'rail_right':(208,96)}),
    'infra_head_sheave':Spec((320,88),head_sheave,{'origin':(160,42),'cable_left':(80,80),'cable_right':(296,80)}),
    'infra_cable':Spec((16,128),cable,{'start':(8,4),'end':(8,124)}),
    'infra_counterweight':Spec((64,100),counterweight,{'cable':(32,9),'origin':(32,54)}),
    'infra_crossing_clear':Spec(SIGNAL_SIZE,crossing_mast,{'foot':(36,140)}),
    'infra_crossing_warning':Spec(SIGNAL_SIZE,partial(crossing_mast,warning=True),{'foot':(36,140)},n=12,ms=100),
    'infra_crossing_arm':Spec(ARM_SIZE,gate_arm,{'pivot':ARM_PIVOT,'tip':(162,12)}),
    'infra_crossing_base':Spec((76,72),gate_base,{'pivot':(38,28),'foot':(38,68)}),
    'infra_crossing_closed':Spec(GATE_SIZE,gate_pose,{'pivot':GATE_PIVOT,'tip':GATE_END,'foot':(38,190)}),
    'infra_crossing_raised':Spec(GATE_SIZE,partial(gate_pose,raised=True),{'pivot':GATE_PIVOT,'tip':(38,12),'foot':(38,190)}),
    'infra_semaphore_stop':Spec((128,160),semaphore,{'foot':(20,152)}),
    'infra_semaphore_clear':Spec((128,160),partial(semaphore,clear=True),{'foot':(20,152)}),
})


@lru_cache(maxsize=100)
def frame(name,i=0,row='idle'):
    s=SPECS[name]
    return s.front() if row=='front' else s.draw((i%s.n)/s.n)


def target(name,s):
    traits=['prop','scenery','infrastructure']
    metadata={'actor':{'character_id':'prop_'+name,'display_name':name.replace('_',' ').title()},
              'body':{'body_plan':'Prop','body_kind':'Scenery','mass_class':'Heavy','locomotion_hint':'Static','traits':traits},
              'brain':{'default_preset':'stand_still'},'actions':{'default_preset':'peaceful'},
              'animation_bindings':{'default':{'animation':'idle','events':[]}},'tags':traits}
    def render(out_dir,**_):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        def meta(*_):return {'anchors':{key:{'x':float(x),'y':float(y)} for key,(x,y) in s.anchors.items()}}
        rows=[('idle',s.n,s.ms)]+([('front',1,400)] if s.front else [])
        outputs=build_sheet(target=name,rows=rows,render_fn=lambda row,i,n:frame(name,i,row),
            out_dir=out_dir,frame_size=s.size,frame_meta_fn=meta,auto_crop=False,trim=False,
            actor_metadata=metadata,row_looping={'idle':True})
        return [outputs[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render,'actor_metadata':metadata}


TARGETS={name:target(name,spec) for name,spec in SPECS.items()}
