"""Foldweaver: a ribbon-bodied, two-ended ambulatory alien.

The thick muscular ribbon arches between two independent gripping pads. Its
folds are overlapping local parts, not separate floating organs. The walking
cycle is a slinky-like end-over-end transfer: each pad anchors the body
while the other lifts, curls over it and lands ahead. Both physical ends
exchange roles; neither is permanently the leading end. Locomotion is
strictly planar: no yaw, lateral displacement, or depth-driven head views.
The sensory hood stays in profile and rolls through 180 degrees per transfer,
so it is inverted in the alternate resting arch. All animation here
is presentation; physical crawling, combat and collision belong to the game.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, rotate_point, yaw_camera, frame_phase, smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'foldweaver'
FRAME_SIZE = (288, 256)
CX, GROUND = 144., 241.
BODY_BOX = (67, 57, 221, 241)
YAW = 90.  # Side profile, not a three-quarter locomotion view.
BASE_ROWS = [('idle', 18, 75), ('walk', 40, 45), ('run', 32, 32),
             ('turnaround', 15, 48), ('talk', 18, 75), ('notice', 9, 65),
             ('windup', 10, 70), ('attack_side', 16, 55), ('guard', 10, 65),
             ('hit', 8, 65), ('death', 18, 70), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS if r != 'turnaround']
LOOPS = {'idle', 'walk', 'run', 'talk'}
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_foldweaver', 'display_name': 'Foldweaver'},
    'body': {'body_plan': 'Crawler', 'body_kind': 'Standard', 'mass_class': 'Medium',
             'locomotion_hint': 'Walk', 'traits': ['alien', 'ribbon_bodied', 'gripping_pads']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'talk', 'frame': 0}},
    'tags': ['alien', 'townsfolk'],
    'authoring_description': ('An ambulatory alien whose continuous flattened muscular ribbon arches '
        'between two gripping pads. It advances end over end like a slinky, compressing '
        'the ribbon as the rear pad rolls over the planted pad, entirely in the travel plane. '
        'The sensory hood inverts with each transfer. Its lateral feeding fans and grasping palps '
        'are located near one end. It communicates by bending its hood and fluttering its fans.'),
    'animation_bindings': {k: {'animation': v, 'events': []} for k,v in (
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'), ('dialogue.talk','talk'),
        ('combat.notice','notice'), ('combat.windup','windup'),
        ('action.melee.primary','attack_side'), ('combat.hurt','hit'), ('combat.death','death'))},
}

INK = '#282735'
DARK = '#243c4c'
OCEAN = '#315b69'
JADE = '#468e83'
MINT = '#9fceae'
PALE = '#e1e6b9'
RUST = '#a44d4c'
CORAL = '#d57858'
AMBER = '#e9a25f'
GOLD = '#f8c779'
CREAM = '#ffdfab'
LIME = '#d6ef84'
BLACK = '#20202b'
N = 11
# A complete cycle exchanges the physical ends twice. The origin advances
# by twice this span over the cycle at the matching ground speed.
SLINKY_SPAN = 108.


def mix(a,b,t):
    t = max(0.,min(1.,t))
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


def shape(c, pts, fill, edge=INK, w=1.25):
    c.spline_polygon(pts, fill, edge, w, steps=6)


def line(c, pts, color, w=1.):
    c.spline_line(pts, color, w, steps=5)


def fold_art(c, i, yaw):
    """One broad muscle fold, painted along +y. Adjacent folds overlap."""
    u = (i+.5)/N
    w = (12.8 + 8.8*math.sin(math.pi*u)**.8) * (1-.20*abs(math.sin(math.radians(yaw))))
    s = math.sin(math.radians(yaw))
    # A wide dark inner membrane, then overlapping orange muscular plates.
    shape(c,[(-.78*w,-4),(-w,1),(-.99*w,11),(-.72*w,21),(-.30*w,27),
             (.46*w,26),(.90*w,20),(w,8),(.88*w,-2),(.1*w,-5)],OCEAN,INK,1.1)
    shape(c,[(-.75*w,-2),(-.82*w,3),(-.76*w,12),(-.52*w,19),(.10*w,22),
             (.70*w,21),(.91*w,8),(.75*w,-1),(.12*w,-3)],JADE,None)
    # Fleshy overlapping dorsal ribbon, curved around each cross-section.
    # The golden ridge is on the outward side of the bend in either facing;
    # front views expose the striped center of the ribbon instead.
    cx = s*w*.34
    shape(c,[(cx-.69*w,-3),(cx-.76*w,3),(cx-.67*w,11),(cx-.36*w,20),
             (cx+.19*w,24),(cx+.64*w,19),(cx+.72*w,7),(cx+.62*w,-2),
             (cx+.12*w,-5)],RUST,mix(RUST,DARK,.40),.75)
    shape(c,[(cx-.62*w,-2),(cx-.64*w,2),(cx-.55*w,12),(cx-.24*w,17),
             (cx+.17*w,20),(cx+.49*w,15),(cx+.55*w,4),(cx+.41*w,-2),
             (cx-.02*w,-4)],CORAL,None)
    shape(c,[(cx-.53*w,-2),(cx-.49*w,3),(cx-.25*w,8),(cx+.10*w,11),
             (cx+.37*w,7),(cx+.42*w,1),(cx+.22*w,-3)],AMBER,None)
    line(c,[(cx-.52*w,1),(cx-.37*w,5),(cx-.10*w,7),(cx+.15*w,7.5)],GOLD,1.65)
    line(c,[(-.84*w,12),(-.70*w,18),(-.32*w,23),(.28*w,23.5),(.74*w,19)],DARK,1.3)
    line(c,[(-.69*w,16),(-.32*w,20),(.16*w,20.5),(.56*w,17.5)],MINT,.8)
    # Tiny clustered pores, repeated with a different pattern along the body.
    for k in range(3):
        x=cx + (k-1)*w*.22 + .7*math.sin(i*1.8+k)
        y=3.8+k*1.8+1.1*math.sin(i*2.1+k)
        c.oval((x,y),1.6,.95,RUST,None,angle=18)
        c.oval((x-.1,y-.32),.62,.42,CREAM,None)
    # Small lateral pale markings on the living underside, set into the
    # membrane rather than the dorsal ridge. They form a broken stripe.
    bx=-s*w*.57
    for j in range(2):
        c.oval((bx+(j-.5)*2.9,17.8+j*2.2),1.35,.75,PALE,None,angle=-20*s)
    # Soft fins on the dorsal portion of the arch. They are deliberately
    # asymmetric and small; this is a muscular ribbon, not a plated machine.
    if 2 <= i <= 6:
        sign=1 if s>=0 else -1
        h=(8.+4.5*math.sin(math.pi*(i-1)/6))*abs(s)
        x=sign*w*.75
        if h>.3:
            # A scalloped, vascular fin, tipped with a fine orange line.
            shape(c,[(x,-2),(x+sign*h*.48,-2),(x+sign*h*.95,2),
                     (x+sign*h,7),(x+sign*h*.72,12),(x,19)],RUST,INK,.85)
            shape(c,[(x+sign*1.3,0),(x+sign*h*.48,0),(x+sign*h*.78,3),
                     (x+sign*h*.86,7),(x+sign*h*.54,11),(x+sign*1.3,15)],CORAL,None)
            for k in range(3):
                line(c,[(x,4+k*4),(x+sign*h*.38,5+k*1.7),
                        (x+sign*h*(.72+.04*k),3+k*3)],GOLD,.7)


def pad_art(c,yaw,fore):
    """A muscular sucker shoe with four soft grasping digits."""
    P,dep=yaw_camera(yaw,0,depth_to_y=.14)
    def Q(x,y,z): return P((x,y,z))
    # Project the radial digits before painting the muscular pad above them.
    digits=[(-11,9),(-5,15),(4,16),(12,10)] if fore else [(-13,-5),(-5,-13),(5,-14),(13,-6)]
    for x,z in sorted(digits,key=lambda p:dep((p[0],0,p[1]))):
        q=Q(x,-2.5,z); a=Q(.65*x,-6,.50*z)
        dx,dy=sub(q,a);L=math.hypot(dx,dy) or 1
        n=(-dy/L,dx/L)
        shape(c,[(a[0]+3*n[0],a[1]+3*n[1]),(q[0]+4*n[0],q[1]+4*n[1]),
                 (q[0],q[1]+1),(q[0]-4*n[0],q[1]-4*n[1]),(a[0]-3*n[0],a[1]-3*n[1])],JADE,INK,.9)
        c.oval((q[0],q[1]-.4),2.1,.85,MINT,None)
    # Oval pad surface with a tapered tendon reaching into the first fold.
    width=20+6*abs(math.cos(math.radians(yaw)))
    f=math.sin(math.radians(yaw))*(1 if fore else -1)
    shape(c,[(-width*.88,-1),(-width,-7),(-width*.57,-12),(-7,-20),(4,-21),
             (width*.60,-13),(width,-6),(width*.90,-.8),(.2*width,2),(-.32*width,2)],DARK)
    shape(c,[(-width*.87,-5),(-width*.52,-11),(-6,-18),(4,-18),(width*.54,-10),
             (width*.88,-5),(width*.55,-2),(-.45*width,-2)],JADE,None)
    shape(c,[(-7,-18),(-11,-11),(-5,-7),(5,-8),(10,-12),(5,-18)],CORAL,INK,.75)
    line(c,[(-7,-16),(-8,-12),(-4,-9)],GOLD,1.2)
    for k in (-1,0,1):
        c.oval((k*7+f*2,-5.8),2.2,1.35,DARK,None)
        c.oval((k*7+f*2-.4,-6.1),1.0,.65,MINT,None)


def hood_art(c,yaw,closed=False):
    """Living sensory hood. Its eyes and fins are placed in object space."""
    P,depth=yaw_camera(yaw,0,depth_to_y=.17)
    def Q(x,y,z):return P((x,y,z))
    # Wide double-lobed head, tapering into the lower feeding groove.
    a=math.radians(yaw);f=math.sin(a);w=31-6*abs(f)
    # The back mantle trails behind the ocular lobe. Soft ruffled edges,
    # layered organic color, rather than rigid armor.
    shape(c,[(-w+f*4,-2),(-w*.84+f*5,-19),(-w*.48,-28),(0,-30),
             (w*.53+f*6,-25),(w+f*10,-13),(w+f*9,3),(w*.66+f*9,14),
             (w*.19+f*7,24),(-w*.19+f*6,22),(-w*.65+f*4,12)],DARK)
    shape(c,[(-w*.92+f*3,-9),(-w*.76+f*4,-20),(-w*.40,-27),(0,-28),
             (w*.50+f*6,-23),(w*.91+f*9,-13),(w*.85+f*9,-3),
             (w*.47+f*4,1),(0,0),(-w*.46,-1)],CORAL,INK,1.)
    shape(c,[(-w*.68+f*3,-20),(-w*.36,-25),(.04*w,-26),(w*.45+f*4,-21),
             (w*.63+f*6,-14),(w*.18+f*3,-16),(-w*.18,-12),(-w*.46,-14)],AMBER,None)
    line(c,[(-w*.66+f*4,-20),(-w*.27,-24),(0,-25),(w*.36+f*3,-22)],CREAM,1.7)
    # Lower face, a dusky teal with a pale fleshy collar.
    shape(c,[(-w*.86+f*4,-4),(-w*.38,-10),(0,-9),(w*.52+f*4,-8),
             (w*.93+f*8,-2),(w*.72+f*8,10),(w*.30+f*7,18),
             (w*.12+f*6,21),(-w*.34+f*5,18),(-w*.66+f*4,8)],JADE,INK,.85)
    shape(c,[(-w*.64+f*4,5),(-w*.25+f*4,9),(w*.27+f*5,10),(w*.68+f*6,5),
             (w*.42+f*6,15),(w*.14+f*6,19),(-w*.30+f*5,16)],MINT,None)
    # Eye pits on two sides of the broad hood, and three smaller secondary
    # eyes under each main eye. Visibility depends on physical yaw.
    for side in sorted((-1,1),key=lambda s:depth((s*18,0,13))):
        d=depth((side*.86,0,.62))
        if d<-.38: continue
        q=Q(side*17,-6,17); x,y=q
        r=8.1*(.60+.40*max(0,d))
        c.oval((x,y),r+2.0,9.2,RUST,INK,1.0,angle=side*18)
        c.oval((x,y),r+.5,7.6,GOLD,None,angle=side*18)
        c.oval((x,y),r,6.7,BLACK,INK,.55,angle=side*18)
        if closed:
            line(c,[(x-r*.77,y),(x,y+1),(x+r*.77,y)],AMBER,1.4)
        else:
            c.oval((x+f*1.2,y+.2),r*.58,5.2,'#65532c',None,angle=side*15)
            c.oval((x+f*1.5,y+.3),r*.39,4.1,LIME,None,angle=side*12)
            c.oval((x+f*1.7,y+.6),r*.16,3.9,BLACK,None,angle=side*12)
            c.oval((x-r*.31,y-2.6),r*.27,1.55,CREAM,None,angle=-25)
        for j in range(3):
            p=Q(side*(11+j*4),5+j*.6,18-j*1.3)
            c.oval(p,2.1-j*.23,1.55,DARK,None)
            c.oval((p[0]-.25,p[1]-.25),.86,.65,GOLD,None)
    # A small feeding opening, framed by pleated lip tissue, not a smile.
    q=Q(0,15,20)
    c.oval(q,6.8,3.3,DARK,INK,.8,angle=5*f)
    for k in range(5):
        x=q[0]+(k-2)*2.3
        line(c,[(x,q[1]-3.3),(x+.5,q[1]-1.9)],PALE,.95)
    # A layered cheek fold and small stripes that follow the hood, above
    # the pale collar. These are pigmentation and vascular tissue.
    for side in (-1,1):
        if depth((side,0,.35))<-.35:continue
        for j in range(3):
            pts=[Q(side*(15+j*2),10+j*.65,12),Q(side*(17+j*2),12+j*.5,13),
                 Q(side*(17+j*2),15+j*.3,11)]
            line(c,pts,mix(OCEAN,JADE,.32),.85)
    # Scattered freckles and curved raised ridge.
    for x,y,z in [(-11,-19,14),(-6,-23,13),(0,-21,16),(7,-22,13),(13,-16,15)]:
        p=Q(x,y,z);c.oval(p,1.8,1.0,RUST,None);c.oval((p[0],p[1]-.4),.8,.45,GOLD,None)


def fan_art(c,side,far):
    # The three overlapping membranes move as a single soft sensory fan.
    base=mix(CORAL,RUST,.35) if far else CORAL
    for j in range(3):
        s=side;u=15+j*4;v=22-j*4
        shape(c,[(0,0),(s*(u*.48),-4+j*4),(s*u,-2+j*7),(s*(u+5),8+j*5),
                 (s*(u*.45),v),(s*2,8)],base,INK,.85)
        shape(c,[(s*3,4),(s*u*.75,2+j*5),(s*(u+2),8+j*5),(s*u*.45,v-2)],GOLD if j==1 else AMBER,None)
        line(c,[(s*2,3),(s*u*.46,4+j*3),(s*(u+1),8+j*5)],RUST,.8)
    c.oval((0,2),3.0,4.6,JADE,INK,.8)


def palp_art(c,j,far):
    length=(16.,15.,12.)[j];w=(4.3,3.4,2.5)[j]
    shape(c,[(-w,-2),(-w*1.05,4),(-w*.74,length*.72),(-w*.50,length),
             (w*.51,length),(w*.77,length*.66),(w,5),(w,-1)],DARK if far else OCEAN,INK,.9)
    shape(c,[(-w*.68,0),(-w*.7,5),(-w*.42,length*.75),(.1*w,length-1),
             (.46*w,length*.56),(.55*w,1)],JADE,None)
    line(c,[(-w*.45,1),(-w*.37,5),(-w*.18,length*.61)],MINT,.85)
    if j==2:
        # Soft two-fingered grasping split instead of a mechanical claw.
        for s in (-1,1):
            shape(c,[(s*.5,length-2),(s*4.2,length+1),(s*5.1,length+6),
                     (s*2.6,length+8),(s*2.4,length+3),(0,length)],CORAL,INK,.7)
            line(c,[(s*2,length+.7),(s*3.4,length+4)],GOLD,.7)


@dataclass(frozen=True)
class Pose:
    phase:float=0.
    slinky:bool=False
    fast:bool=False
    height:float=0.
    span:float=0.
    lean:float=0.
    hood:float=0.
    gesture:float=0.
    reach:float=0.
    collapse:float=0.
    blink:bool=False


def pose(row,t):
    a=math.tau*t
    if row=='idle':return Pose(t,height=2*math.sin(a),hood=2.7*math.sin(a),blink=.69<t<.77)
    if row=='talk':return Pose(t,height=2*math.sin(a),hood=5*math.sin(a),gesture=.55+.40*math.sin(a*2))
    if row in ('walk','run'):
        return Pose(t,slinky=True,fast=row=='run',gesture=.15)
    if row=='notice':
        u=math.sin(math.pi*t);return Pose(t,height=11*u,span=-8*u,hood=-13*u,gesture=u)
    if row=='windup':
        u=smoothstep(t);return Pose(t,height=-17*u,span=10*u,lean=-13*u,hood=-15*u,reach=-u)
    if row=='attack_side':
        pre=1-smoothstep(t/.28);u=smoothstep(t/.28)*(1-smoothstep((t-.60)/.40))
        return Pose(t,height=-17*pre-9*u,span=10*pre+18*u,lean=-13*pre+21*u,hood=-15*pre+22*u,reach=-pre+u*1.35)
    if row=='guard':
        u=smoothstep(t);return Pose(t,height=-43*u,span=-17*u,hood=17*u,reach=-u)
    if row=='hit':
        u=1-smoothstep(t);return Pose(t,height=-18*u,span=11*u,lean=-16*u,hood=-22*u,reach=-.75*u,blink=u>.45)
    if row in ('death','death_idle'):
        u=smoothstep(t) if row=='death' else 1.
        return Pose(t,height=-99*u,span=29*u,lean=-10*u,hood=40*u,collapse=u,reach=-u,blink=u>.4)
    return Pose(t)


@dataclass(frozen=True)
class Transfer:
    """One half of the two-ended rolling gait, in the travel frame.

    The nominal root progresses linearly. The planted end stays at a fixed
    world coordinate, while the free end describes a high arc over it.
    At the next half-cycle their physical identities exchange roles.
    """
    moving_fore:bool
    anchor:float
    free:float
    lift:float
    squeeze:float
    bow:float
    roll:float  # Unwrapped in-plane rotation of the sensory end.


def slinky_transfer(phase,fast=False):
    t=(phase%1.)*2
    moving_fore=t>=1.
    u=t-int(t)
    s=smoothstep(u)
    roll=math.pi*s
    swing=math.sin(roll)
    anchor=SLINKY_SPAN*(.5-u)
    return Transfer(moving_fore,anchor,anchor-SLINKY_SPAN*math.cos(roll),
                    (130. if fast else 116.)*swing,
                    swing**1.35,-34.*swing*swing,
                    180.*(int(moving_fore)+s))


def slinky_spine(transfer,t):
    """The 2D axial ribbon in travel coordinates (horizontal, down).

    The apex folds into a compressed C,
    then unfurls into a new arch beyond the pivot. Parameter t is anatomical
    (rear -> fore), NOT travel direction, and never jumps between ends.
    """
    q=t if transfer.moving_fore else 1.-t
    th=math.pi*q
    arc=math.sin(th)
    x=transfer.anchor+(transfer.free-transfer.anchor)*(.5-.5*math.cos(th))+transfer.bow*arc
    y=GROUND-22.-transfer.lift*q-(125.-102.*transfer.squeeze)*arc
    return (x,y)


def head_roll(transfer, facing):
    """Same profile art throughout: upright, inverted, upright.

    Roll in the plane of the ribbon, never turn the head through camera yaw.
    The two physical ends change roles each half-cycle.
    """
    return facing*transfer.roll


def draw_palp(c,p,q,yaw,side,far,roll=0.):
    f=math.sin(math.radians(yaw));lat=math.cos(math.radians(yaw));a=math.tau*p.phase
    s=side
    # Angle measured from the local downward axis. Gesture and attack reach
    # rotate the chain while maintaining fixed segment lengths.
    g=p.gesture*(1 if side==-1 else .58)
    r=p.reach*(1 if side==-1 else .38)
    angles=[-s*lat*57-f*38+7*math.sin(a+s),-s*lat*38-f*18+8*math.sin(a-.8+s),s*lat*32+f*24]
    if r>0 or g>0:
        u=min(1.,max(r/1.2,g*.8));goal=[-f*75-s*lat*27,-f*101,-f*88]
        angles=[x+(y-x)*u for x,y in zip(angles,goal)]
    if r<0:
        u=min(1.,-r);goal=[s*lat*18+f*18,s*lat*50+f*82,-s*lat*32+f*150]
        angles=[x+(y-x)*u for x,y in zip(angles,goal)]
    for j,(L,d) in enumerate(zip((16.,15.,12.),angles)):
        d=d*(1-p.collapse)+(f*(73+j*27))*p.collapse+roll
        with c.part(f'palp{side}_{j}',key=('palp',j,far),at=q,degrees=d):
            if not c.cached:palp_art(c,j,far)
        q=add(q,rotate_point((0,L-1),d))


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P,depth=yaw_camera(yaw,CX,depth_to_y=0.)
    f=math.sin(math.radians(yaw));a=math.tau*p.phase
    transfer=slinky_transfer(p.phase,p.fast) if p.slinky else None
    # Locomotion has only two spatial coordinates, and the profile art
    # is constant through both half-cycles. The turnaround row alone keeps
    # the existing projected pose so the character can face the camera.
    facing=1. if yaw>=0 else -1.
    art_yaw=yaw
    planar=abs(yaw)==YAW
    if transfer is not None:
        art_yaw=facing*YAW
        def spine(t):
            x,y=slinky_spine(transfer,t)
            return (CX+facing*x,y),-t
    else:
        start=-54-p.span/2;end=54+p.span/2
        H=max(18.,125+p.height-.30*((end-start)-108))
        def spine(t):
            th=math.pi*t;arc=math.sin(th)
            z=start+(end-start)*(.5-.5*math.cos(th))+p.lean*arc
            y=GROUND-22-H*arc
            if planar:
                return (CX+facing*z,y),-t
            x=-35+70*t+5.5*math.sin(2*th)+2.3*math.sin(a+th)*arc
            return P((x,y,z)),depth((x,y,z))
    points=[spine(j/N)[0] for j in range(N+1)]
    # The lower pads are below the continuous muscle ribbon. During turns
    # the farther physical end is drawn first.
    pads=[(0,False),(N,True)]
    for j,fore in sorted(pads,key=lambda x:spine(x[0]/N)[1]):
        # A free pad rolls with the end of the spring; the anchor keeps its
        # sole horizontal. Rotate the tendon offset with the pad as well.
        roll=0.
        if transfer is not None and transfer.moving_fore==fore:
            # Follow the local endpoint tangent; the free sole points away
            # from the body. Near touchdown both pads lie flat.
            v=sub(spine(1.-.025 if fore else .025)[0],points[j])
            roll=math.degrees(math.atan2(v[0],-v[1]))*min(1.,4.*transfer.squeeze)
        at=add(points[j],rotate_point((0.,16.),roll))
        with c.part('front_pad' if fore else 'rear_pad',key=('pad',fore,round(yaw,4)),at=at,degrees=roll):
            if not c.cached:pad_art(c,yaw,fore)
    # Paint from rear to front, reversing only when the back is genuinely
    # nearer to the camera. Local folds overlap to make a continuous body.
    order=sorted(range(N),key=lambda j:spine((j+.5)/N)[1])
    for j in order:
        q=points[j];v=points[j+1];dx,dy=sub(v,q);L=math.hypot(dx,dy)
        ang=math.degrees(math.atan2(-dx,dy))
        with c.part(f'fold{j}',key=('fold',j,round(yaw,4)),at=q,degrees=ang,scale_y=max(.18,L/22.)):
            if not c.cached:fold_art(c,j,yaw)
    # A sensory hood grows from the fore third of the continuous ribbon.
    # Its physical attachment moves with the ribbon, while its local frame
    # rolls in 2D. The same head, fans, eyes and palps invert together.
    p0,_=spine(.72)
    tilt=head_roll(transfer,facing) if transfer is not None else f*p.hood
    f_art=math.sin(math.radians(art_yaw))
    hood_at=add(p0,rotate_point((f_art*(15+9*max(0,p.reach)),-5.),tilt))
    Q,dep=yaw_camera(art_yaw,0,depth_to_y=.12)
    def socket(v):return add(hood_at,rotate_point(Q(v),tilt))
    arms=[(-1,(-19,9,3)),(1,(19,9,3))]
    for side,v in sorted(arms,key=lambda x:dep(x[1])):
        if dep(v)<0:
            draw_palp(c,p,socket(v),art_yaw,side,True,tilt if transfer else 0.)
    # Attached feeding/sensory fans, behind the hood and fluttering on talk.
    for side,v in sorted([(-1,(-26,-13,-8)),(1,(26,-13,-8))],key=lambda x:dep(x[1])):
        side2=side
        with c.part(f'fan{side}',key=('fan',side2,dep(v)<0),at=socket(v),
                    degrees=tilt+side*(15+14*p.gesture*math.sin(a*2+side))):
            if not c.cached:fan_art(c,side2,dep(v)<0)
    with c.part('hood',key=('hood',round(art_yaw,4),p.blink),at=hood_at,degrees=tilt):
        if not c.cached:hood_art(c,art_yaw,p.blink)
    for side,v in sorted(arms,key=lambda x:dep(x[1])):
        if dep(v)>=0:draw_palp(c,p,socket(v),art_yaw,side,False,tilt if transfer else 0.)
    # Drawn parts never contain a detached shadow. Correct small residual
    # floor error in the collapse only, so ordinary gait is not bobbed by
    # an unrelated appendage crossing the ground.
    if p.collapse>.0:
        bounds=c.visible_y_bounds()
        if bounds and bounds[1]>=GROUND*c.s:c.align_ground(GROUND)
    return c.finish()


def render_frame(row,i,n):
    left=row in MIRROR_OF;base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,base in LOOPS)
    yaw=-YAW+2*YAW*i/max(1,n-1) if base=='turnaround' else (-YAW if left else YAW)
    return render_pose(pose(base,t),yaw)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
        mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,tween_rows=TWEENS,
        row_looping={r:r in LOOPS for r,_,_ in BASE_ROWS})
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                              tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
