"""The Barrows' haunted upright vacuum: a part rig with a directional hose."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._part_scene import PartScene
from ._clockwork_enemy_art import add, sub, mul, mix, norm, unit, perp, rot, bezier, phase, track

TARGET_NAME = 'barrow_vacuum'
FRAME_SIZE = (256, 184)
BODY_BOX = (95, 49, 149, 164)
CENTER_X = (BODY_BOX[0]+BODY_BOX[2])//2
GROUND = 163
SIDE_YAW = 18
TURN_YAWS = (180-SIDE_YAW, 132, 90, 48, SIDE_YAW)
BASE_ROWS = [('idle',8,140),('walk',12,90),('run',12,70),
             ('turnaround',5,44),('notice',6,95),('windup',8,65),
             ('attack_side',26,65),('hit',6,70),('death',12,85),('death_idle',4,200)]
MIRROR_OF = {f'{row}~mirrored':row for row,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{row}~mirrored',n,ms) for row,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','windup','death_idle'}
# x points toward the intake; z identifies the actual side of the appliance.
# These sockets never change identity on a turn.
# The fixed coupling mounts flush on the motor's physical +z side.
# The flexible tube starts at the outer end, not inside the dust bag.
HOSE_SOCKET = (-10, 14, -20)
HOSE_OUTLET = (-10, 21, -20)
PARKED_NOZZLE = (-17, 18, -65)
NOZZLE_CLIP = (-17, 18, -59)
CORD_SOCKET = (-22, -12, -6)
GHOST_SOCKET = (-17, 5, -92)
WHEEL_Z = 17
WHEEL_R = 9

INK = '#302b2a'
RED, RED_L, RED_D = '#94574c','#bd8070','#603c39'
CREAM, CREAM_L, CREAM_D = '#b8b49b','#e2dac1','#777b70'
METAL, METAL_L, METAL_D = '#909b94','#d1d8c9','#4f5a55'
RUBBER, RUBBER_L = '#3f3e3a','#777267'
CLOTH, CLOTH_L, CLOTH_D = '#a18d6c','#c8b697','#6a5d4d'
GHOST, GHOST_L, GHOST_D = '#91c1a2','#d1ead0','#527f71'
RUST = '#815141'

@dataclass(frozen=True)
class Pose:
    tilt: float = 0.
    bob: float = 0.
    hose: float = 0.
    curl: float = 0.
    spirit: float = 1.
    bag: float = 1.
    cord: float = 0.
    suction: float = 0.
    strike: float = 0.
    dead: float = 0.

IDLE = Pose()
READY = Pose(tilt=-12,bob=-.6,hose=.65,curl=-.3,spirit=1.15,bag=1.08,cord=-.4)
SUCK = Pose(tilt=-7,hose=1,curl=.12,spirit=1.25,bag=1.13,cord=.5,suction=1)
SNAP = Pose(tilt=13,hose=1,curl=.65,spirit=1.2,bag=.95,cord=1,strike=1)
SPENT = Pose(tilt=5,hose=.55,curl=.3,spirit=.48,bag=.92,cord=.45)
DEAD = Pose(tilt=85,hose=.1,spirit=0,bag=.84,dead=1)


def keyed(t, keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row, i, n):
    t=phase(i,n,row in LOOPS)
    s=math.sin(math.tau*t)
    if row=='idle':
        return replace(IDLE,tilt=.9*s,bag=1+.035*s,spirit=1+.035*s,cord=.08*s,curl=.06*s)
    if row in {'walk','run'}:
        fast=row=='run'
        return replace(IDLE,tilt=(8 if fast else 4)+1.5*s,bob=-.35*abs(s),
                       curl=.18 if fast else .07,cord=.28*s,bag=1+.025*s,hose=.1 if fast else .04)
    if row=='notice':
        return keyed(t,[(0,IDLE),(.5,replace(IDLE,tilt=-6,spirit=1.22,hose=.15)),(1,IDLE)])
    if row=='windup':
        return replace(READY,tilt=-12+.7*s,bag=1.08+.02*s,spirit=1.15+.04*s)
    if row=='attack_side':
        # 0.52 s tell, 0.455 s suction, 0.195 s strike, then 0.52 s recovery.
        p=keyed(t,[(0,IDLE),(.25,READY),(.32,SUCK),(.55,SUCK),(.60,SNAP),
                   (.69,SNAP),(.76,SPENT),(1,IDLE)])
        return replace(p,bag=p.bag+.025*p.suction*math.sin(8*math.pi*t))
    if row=='hit':
        return keyed(t,[(0,IDLE),(.25,Pose(tilt=-15,hose=.2,spirit=.55,curl=-.5,cord=-.8)),(1,IDLE)])
    if row=='death':
        return keyed(t,[(0,IDLE),(.25,Pose(tilt=-10,spirit=1.35,bag=1.15,hose=.3)),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':
        return DEAD
    raise ValueError(row)


def projection(yaw):
    a=math.radians(yaw)
    co,si=math.cos(a),math.sin(a)
    return lambda x,z,y:(x*co-z*si,y+.35*(x*si+z*co))


def surface(c, P, pts, fill, edge=INK, w=1.4):
    c.poly([P(*v) for v in pts],fill,edge,w)


def seam(c,P,pts,fill,w=1):
    c.line([P(*v) for v in pts],fill,w)


def head_art(c,yaw,*,prop_form=False):
    """Solid low brush housing, with bevels and intake on the actual front."""
    P=projection(yaw)
    side=1 if math.cos(math.radians(yaw))>=0 else -1
    z=side*20
    side_profile=[(-24,-8),(-22,-15),(10,-17),(26,-12),(29,-4),(28,1),(-24,1)]
    surface(c,P,[(x,z,y) for x,y in side_profile],CREAM_D,INK,1.8)
    surface(c,P,[(-22,z,-13),(9,z,-15),(24,z,-10),(26,z,-4),(-22,z,-4)],CREAM,INK,1.1)
    seam(c,P,[(-20,z,-12),(9,z,-14),(23,z,-9)],CREAM_L,1.2)
    surface(c,P,[(-24,z,-4),(28,z,-4),(28,z,1),(-24,z,1)],RUBBER)
    seam(c,P,[(-20,z,-2),(26,z,-2)],RUBBER_L,.8)
    # Front bumper and its recessed intake grille.
    surface(c,P,[(29,-20,-4),(29,20,-4),(28,20,1),(28,-20,1)],RUBBER)
    surface(c,P,[(28,-17,-5),(28,17,-5),(28,17,-1),(28,-17,-1)],INK,None)
    for zz in range(-15,16,5):
        seam(c,P,[(28,zz,-4),(28,zz,-1)],METAL_D,1)
    surface(c,P,[(-22,-20,-15),(10,-20,-17),(26,-20,-12),
                 (26,20,-12),(10,20,-17),(-22,20,-15)],CREAM,INK,1.4)
    # Connect the sloping top to the front bumper. Without this face the
    # front-on view has a hole between the brush cover and intake grille.
    surface(c,P,[(26,-20,-12),(29,-20,-4),(29,20,-4),(26,20,-12)],CREAM_D,INK,1.3)
    seam(c,P,[(27,-17,-10),(27,17,-10)],CREAM,.9)
    seam(c,P,[(-20,-17,-15),(8,-17,-17),(24,-17,-12)],CREAM_L,1.25)
    surface(c,P,[(10,-14,-17),(23,-14,-13),(23,14,-13),(10,14,-17)],RED,INK,1)
    seam(c,P,[(12,-11,-17),(21,-11,-14)],RED_L,.8)
    # Scuff marks belong to the right-hand bumper only.
    if side==1 and not prop_form:
        seam(c,P,[(19,z,-9),(22,z,-7),(19,z,-6)],RUST,1.1)
        seam(c,P,[(-15,z,-8),(-10,z,-7)],RUST,.8)


def motor_art(c,yaw,*,prop_form=False):
    P=projection(yaw)
    co=math.cos(math.radians(yaw)); z=14*(1 if co>=0 else -1)
    profile=[(-22,-8),(-24,-26),(-20,-35),(-9,-38),(4,-34),(10,-22),(8,-8)]
    surface(c,P,[(x,z,y) for x,y in profile],RED_D,INK,1.8)
    surface(c,P,[(x,z,y) for x,y in [(-20,-11),(-22,-25),(-17,-33),(-8,-35),(2,-31),(7,-22),(6,-11)]],RED,INK,1.1)
    surface(c,P,[(x,z,y) for x,y in [(-20,-26),(-16,-32),(-8,-34),(0,-30),(-11,-29),(-17,-23)]],RED_L,None)
    for y in (-27,-23,-19):
        seam(c,P,[(-19,z,y),(-11,z,y)],INK,1.4)
    surface(c,P,[(4,-14,-34),(10,-14,-22),(8,-14,-8),(8,14,-8),(10,14,-22),(4,14,-34)],RED,INK,1.35)
    surface(c,P,[(-20,-14,-35),(-9,-14,-38),(4,-14,-34),(4,14,-34),(-9,14,-38),(-20,14,-35)],RED_L,INK,1.3)
    # Front manufacturer's plate, no text at gameplay scale.
    surface(c,P,[(10,-8,-24),(10,8,-24),(9,8,-17),(9,-8,-17)],CREAM_D,INK,1.)
    seam(c,P,[(10,-5,-21),(10,5,-21)],CREAM_L,.9)
    if co>0:
        at=P(-5,14,-29)
        c.oval(at,4*co,4,INK,None)
        c.oval(at,2.8*co,2.8,METAL_D,None)
        c.line([at,add(at,(1.5*co,-1.8))],METAL_L,1.)
        if not prop_form:
            seam(c,P,[(-17,14,-12),(-14,14,-15),(-11,14,-12)],RUST,.9)
        # Circular flange bolted to the side panel, surrounding the hose port.
        socket=P(*HOSE_SOCKET)
        c.oval(socket,5.5*co,5.5,INK,None)
        c.oval(socket,4.6*co,4.6,METAL,INK,.65)
        c.oval(socket,3.0*co,3.0,RUBBER,INK,.65)
        for dy in (-4,4):
            c.disk(add(socket,(0,dy)),.65,METAL_L,None)


def handle_art(c,yaw):
    P=projection(yaw)
    # The metal tube and closed grip project from the same x/z positions.
    a,b=P(-12,0,-23),P(-42,0,-103)
    c.line([a,b],INK,6.)
    c.line([a,b],METAL,3.7)
    c.line([add(a,(-.8,-.4)),add(b,(-.8,-.4))],METAL_L,1.)
    grip=[P(-42,-6,-101),P(-44,-7,-114),P(-38,-6,-118),
          P(-31,6,-118),P(-33,7,-110),P(-42,6,-101)]
    c.line(grip+[grip[0]],INK,7.5)
    c.line(grip+[grip[0]],RUBBER,4.7)
    c.line(grip[:3],RUBBER_L,1.1)
    # One red switch on the actual grip end.
    c.line([P(-38,-2,-118),P(-32,2,-118)],RED_L,2.5)
    # The accessory clip is supported by the metal handle, not by the canvas.
    # Paint its arm behind the bag; the retaining jaw is on the outside.
    c.line([P(-25.5,0,-59),P(-25.5,15,-59),P(-17,18,-59)],INK,4.)
    c.line([P(-25.5,0,-59),P(-25.5,15,-59),P(-17,18,-59)],METAL,2.3)


def bag_art(c,yaw,*,prop_form=False):
    P=projection(yaw); co=math.cos(math.radians(yaw)); side=1 if co>=0 else -1
    # A canvas dust bag behind the motor, hanging from a metal clip.
    outline=[(-18,-24),(-32,-31),(-35,-48),(-33,-77),(-27,-91),(-17,-94),(-10,-84),(-8,-56),(-9,-34)]
    z=side*11
    surface(c,P,[(x,z,y) for x,y in outline],CLOTH_D,INK,1.6)
    surface(c,P,[(x,z,y) for x,y in [(-18,-28),(-29,-35),(-31,-50),(-29,-76),(-25,-88),(-17,-89),(-13,-82),(-11,-57),(-12,-36)]],CLOTH,INK,1.)
    surface(c,P,[(x,z,y) for x,y in [(-28,-76),(-24,-87),(-18,-88),(-21,-78),(-25,-52),(-27,-36),(-29,-47)]],CLOTH_L,None)
    # The front face is distinct; the seams do not cross sides.
    surface(c,P,[(-17,-11,-94),(-10,-11,-84),(-8,-11,-56),(-9,-11,-34),
                 (-9,11,-34),(-8,11,-56),(-10,11,-84),(-17,11,-94)],CLOTH,INK,1.2)
    seam(c,P,[(-10,-8,-80),(-8,-8,-57),(-9,-8,-36)],CLOTH_L,.9)
    if prop_form:
        # Intact stitched cap and a hanging strap. Same outline as the torn bag.
        surface(c,P,[(-23,-7,-93),(-12,-7,-93),(-10,2,-92),(-13,10,-92),
                     (-23,10,-92),(-25,2,-92)],CLOTH,INK,1.)
        seam(c,P,[(-23,-7,-93),(-12,-7,-93),(-10,2,-92)],CLOTH_L,1.1)
        seam(c,P,[(-23,9,-92),(-13,9,-92)],CLOTH_D,1.)
        seam(c,P,[(-24,0,-93),(-32,0,-96),(-39,0,-95)],INK,3.2)
        seam(c,P,[(-24,0,-93),(-32,0,-96),(-39,0,-95)],CLOTH_L,1.6)
    else:
        # Torn bag opening: the ghost stays on this physical rim.
        surface(c,P,[(-23,-7,-93),(-12,-7,-93),(-10,2,-92),(-13,10,-92),
                     (-23,10,-92),(-25,2,-92)],CLOTH_D,INK,1.)
        surface(c,P,[(-21,-4,-93),(-14,-4,-93),(-12,3,-92),(-15,8,-92),
                     (-21,8,-92),(-23,3,-92)],INK,None)
        seam(c,P,[(-23,-7,-93),(-12,-7,-93)],CLOTH_L,.9)
    # The zipper and torn patch are on the physical hose side only.
    if co>0:
        seam(c,P,[(-27,11,-82),(-29,11,-58),(-25,11,-38)],CLOTH_D,1.8)
        for y in (-76,-69,-62,-55,-48):
            seam(c,P,[(-30,11,y),(-27,11,y+1)],CLOTH_L,.8)
        if not prop_form:
            surface(c,P,[(-26,11,-51),(-20,11,-55),(-17,11,-49),(-20,11,-43),(-25,11,-45)],CLOTH_D,INK,.8)
            seam(c,P,[(-25,11,-51),(-21,11,-53),(-18,11,-49)],CLOTH_L,.8)


def ghost_art(c, curl):
    # A local deforming component, with separate facial expression below.
    def q(x,y):return (x+curl*(-y)*.28,y)
    pts=[]
    segments=[((0,1),(-10,-3),(-16,-11),(-12,-24)),
              ((-12,-24),(-12,-34),(2,-38),(10,-31)),
              ((10,-31),(16,-30),(17,-19),(11,-14)),
              ((11,-14),(8,-8),(17,-3),(10,1)),
              ((10,1),(5,-3),(2,-1),(0,1))]
    for i,seg in enumerate(segments):pts.extend([q(*v) for v in bezier(*seg,n=10)][int(i>0):])
    c.poly(pts,GHOST,GHOST_D,1.45)
    c.poly([q(-10,-24),q(-12,-13),q(-6,-4),q(8,0),q(-4,-13),q(-7,-24)],GHOST_D,None)
    c.line([q(-8,-29),q(-3,-33),q(4,-32)],GHOST_L,1.55)
    c.line([q(7,-7),q(10,-4)],GHOST_L,.85)


def spirit(c,p,P,upper,yaw,angle):
    if p.spirit<.04:return
    # Bag inflation scales about the collar, including its opening.
    socket=P(*GHOST_SOCKET); collar=P(-18,0,-24)
    at=upper((socket[0],collar[1]+(socket[1]-collar[1])*p.bag))
    forward=math.cos(math.radians(yaw))
    curl=round(p.curl*forward*8)/8
    with c.part('ghost',key=('ghost',curl),at=at,degrees=angle,scale_y=p.spirit*.76):
        if not c.cached:ghost_art(c,curl)
    if p.spirit>.4:
        face=add(at,rot((curl*7.3,-26*p.spirit*.76),angle))
        look=round(forward*2)/2; fierce=p.hose>.5
        with c.part('ghost_face',key=('face',look,fierce),at=face,degrees=angle):
            if not c.cached:
                for x in (-4.5,4.5):
                    c.oval((x,-1),3.3,2.6,GHOST_D,None,angle=-8*look)
                    c.oval((x+look,-1),1.15,1.45,GHOST_L,None)
                c.line([(-8,-4),(-1,-1.8 if fierce else -3.5)],GHOST_D,1.4)
                c.line([(1,-1.8 if fierce else -3.5),(8,-4)],GHOST_D,1.4)
                c.line([(-3,4),(0,3),(3,4)],GHOST_D,1.25)


def wheel(c,name,at,yaw,roll,far):
    # The rim is stationary; the hub turns as a reusable raster. During the
    # discrete turnaround only, the wheel plane is authored foreshortened.
    width=max(.23,abs(math.cos(math.radians(yaw))))
    with c.part(name,key=('tire',round(width,3),far),at=at):
        if not c.cached:
            c.oval((0,0),WHEEL_R*width,WHEEL_R,RUBBER,INK,1.55)
            c.oval((0,0),6.6*width,6.6,METAL_D,INK,1.)
            c.oval((0,0),5.4*width,5.4,METAL,None)
            c.line([(-4*width,-5),(0,-6),(4*width,-5)],RUBBER_L,1.)
    # A threefold symmetric hub allows the loop to close without a full turn.
    # Roll is clockwise for motion to the right in screen coordinates.
    if width>.9:
        with c.part(name+'_hub',key=('hub',far),at=at,degrees=roll):
            if not c.cached:
                for a in (0,120,240):
                    c.line([rot((1.8,0),a),rot((5.1,0),a)],METAL_D,1.65)
                c.disk((0,0),2.1,CREAM_D,INK,.8)
    else:
        with c.part(name+'_hub',key=('hub_turn',round(width,3),far),at=at):
            if not c.cached:
                for a in (0,120,240):
                    x,y=rot((5.1,0),a);c.line([(0,0),(x*width,y)],METAL_D,1.3)
                c.oval((0,0),2.1*width,2.1,CREAM_D,INK,.8)


def hose_points(p,P,upper,yaw):
    """A continuous hose, fixed to its coupling and parked in a real clip.

    All control points are appliance-local: only their projections change on
    a turn. The hose departs outward from the side port; at rest its nozzle
    points down, so the nozzle body sits inside the handle-mounted clip.
    """
    del yaw
    root=upper(P(*HOSE_OUTLET))
    parked=upper(P(*PARKED_NOZZLE))
    target=upper(P(47,9,-30+11*p.strike))
    tip=mix(parked,target,p.hose)
    out=upper(P(-10,31,-20))
    bend=mix(upper(P(-47,27,-28)),upper(P(-35,27,-46)),p.hose)
    mid=mix(upper(P(-45,23,-55)),upper(P(-7,23,-49)),p.hose)
    top=mix(upper(P(-44,23,-87)),upper(P(9,21,-52)),p.hose)
    last=mix(upper(P(-17,18,-81)),upper(P(26,9,-30)),p.hose)
    pts=bezier(root,out,bend,mid,n=12)+bezier(mid,top,last,tip,n=14)[1:]
    return root,tip,pts


def hose(c,p,P,upper,yaw,angle=0.):
    root,tip,pts=hose_points(p,P,upper,yaw)
    # Corrugated hose is a localized deformation flipbook, not a baked actor.
    with c.part('hose',at=root):
        points=[sub(v,root) for v in pts]
        c.line(points,INK,8.5);c.line(points,RUBBER,6.)
        # Sample ribs by arc length so spacing does not bunch at control points.
        distance=0.; next_rib=2.
        for a,b in zip(points,points[1:]):
            seg=norm(sub(b,a))
            while next_rib<=distance+seg and seg>1e-5:
                v=mix(a,b,(next_rib-distance)/seg); n=perp(unit(sub(b,a)))
                c.line([add(v,mul(n,-2.9)),add(v,mul(n,2.9))],RUBBER_L,.9)
                next_rib+=3.2
            distance+=seg
    # A rigid quick-connect fitting bridges the motor panel and tube end.
    # It is fixed in object space even as the hose flexes away from it.
    socket=upper(P(*HOSE_SOCKET))
    v=sub(P(*HOSE_OUTLET),P(*HOSE_SOCKET))
    with c.part('hose_collar',key=('hose_collar',yaw),at=socket,degrees=angle):
        if not c.cached:
            c.line([(0,0),v],INK,10.)
            c.line([(0,0),v],METAL_D,7.5)
            c.line([mul(v,.15),mul(v,.85)],METAL,5.2)
            n=perp(unit(v))
            c.line([add(v,mul(n,-3.5)),add(v,mul(n,3.5))],METAL_L,1.25)
    direction=unit(sub(tip,pts[-2]));angle=math.degrees(math.atan2(direction[1],direction[0]))
    with c.part('nozzle',key=('nozzle',),at=tip,degrees=angle):
        if not c.cached:
            c.poly([(-5,-4),(2,-4),(6,-6),(10,-6),(10,6),(6,6),(2,4),(-5,4)],METAL_D,INK,1.3)
            c.poly([(1,-3),(7,-5),(8,-2),(2,0)],METAL,None)
            c.line([(8,-4),(8,4)],INK,2.1)
            c.line([(-3,-3),(-3,3)],METAL_L,1.1)
    return tip,direction


def nozzle_clip(c,P,upper,yaw,angle=0.):
    at=upper(P(*NOZZLE_CLIP))
    # A spring cradle around the nozzle barrel. It remains visible empty when
    # the ghost unclips the hose to attack.
    co=math.cos(math.radians(yaw))
    with c.part('nozzle_clip',key=('nozzle_clip',yaw),at=at,degrees=angle):
        if not c.cached:
            c.line([(-4,-2),(-5,1),(-3,3),(3,3),(5,1),(4,-2)],INK,3.)
            c.line([(-4,-2),(-5,1),(-3,3),(3,3),(5,1),(4,-2)],METAL_D,1.8)
            c.line([(-3*co,2),(3*co,2)],METAL_L,.8)


def cord(c,P,base,p,yaw,center_x):
    root=base(P(*CORD_SOCKET)); f=math.cos(math.radians(yaw))
    end=(center_x-56*f,GROUND-3-2*abs(p.cord))
    mid=(center_x-42*f,GROUND-1)
    points=bezier(root,add(root,(-14*f,12)),add(mid,(7*f,-5)),mid,n=12)
    points+=bezier(mid,add(mid,(-8*f,3)),add(end,(-4*f,-8)),end,n=10)[1:]
    with c.part('cord',at=root):
        pts=[sub(v,root) for v in points];c.line(pts,INK,3.5);c.line(pts,RUBBER_L,1.3)
    with c.part('plug',key=('plug',),at=end,degrees=0 if f>=0 else 180):
        if not c.cached:
            c.poly([(-5,-3),(2,-3),(4,1),(1,3),(-5,3)],RUBBER,INK,1.)
            for y in (-1.5,1.5):c.line([(-5,y),(-8,y)],METAL_L,1.1)


def airflow(c,p,t,tip,forward):
    if p.suction<.18:return
    # Move visible flecks toward the nozzle; these are authored air, not a
    # shadow or a hitbox. The actual force comes from the moveset windbox.
    side=1 if forward>=0 else -1
    for i in range(6):
        u=(i/6-t*4)%1
        dx=side*(13+42*u)
        y=(i%3-1)*(4+12*u)+math.sin(u*math.pi)*3
        at=add(tip,(dx,y))
        with c.part(f'air_{i}',key=('air',i%3,side),at=at):
            if not c.cached:
                c.line([(0,0),(side*4,-1),(side*9,-.5)],GHOST_D,1.2)
                c.line([(side*1,-.6),(side*5,-1.2)],GHOST_L,.9)
                if i%3==0:c.disk((side*11,-1),1.3,CLOTH_D,None)


def view_frame(p,t,yaw,*,mirrored=False,rolling=0,prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    f=math.cos(math.radians(yaw)); side=1 if f>=0 else -1
    P=projection(yaw)
    # Axle height is fixed; only the upper assembly tilts at the hinge.
    origin=(cx,GROUND-WHEEL_R-max(P(-15,z,0)[1] for z in (-WHEEL_Z,WHEEL_Z)))
    base=lambda q:add(origin,q)
    hinge=base(P(-10,0,-8)); angle=p.tilt*side
    upper_origin=add(hinge,rot(sub(origin,hinge),angle));upper_origin=add(upper_origin,(0,p.bob))
    upper=lambda q:add(upper_origin,rot(q,angle))
    cord(c,P,base,p,yaw,cx)
    wheels=[(P(-15,z,0)[1],name,base(P(-15,z,0))) for z,name in ((-WHEEL_Z,'wheel_a'),(WHEEL_Z,'wheel_b'))]
    # At front yaw both wheels are visible. Their depths set the draw order.
    wheels.sort()
    roll=rolling*side
    wheel(c,wheels[0][1],wheels[0][2],yaw,roll,True)
    with c.part('head',key=('head',yaw,prop_form),at=origin):
        if not c.cached:head_art(c,yaw,prop_form=prop_form)
    # The bag and handle always sit behind the motor. Hide the rear-side
    # hose root behind the motor from the opposite side.
    with c.part('handle',key=('handle',yaw),at=upper_origin,degrees=angle):
        if not c.cached:handle_art(c,yaw)
    bag_anchor=upper(P(-18,0,-24));bag_local=P(-18,0,-24)
    # Keep the bag's bottom collar fixed while its canvas inflates vertically.
    with c.part('bag',anchor=bag_local,key=('bag',yaw,prop_form),at=bag_anchor,degrees=angle,scale_y=p.bag):
        if not c.cached:bag_art(c,yaw,prop_form=prop_form)
    # Hose and its connector must remain the physical z-positive side.
    if f<-.01:
        tip,_=hose(c,p,P,upper,yaw,angle)
        nozzle_clip(c,P,upper,yaw,angle)
    with c.part('motor',key=('motor',yaw,prop_form),at=upper_origin,degrees=angle):
        if not c.cached:motor_art(c,yaw,prop_form=prop_form)
    if not prop_form:
        spirit(c,p,P,upper,yaw,angle)
    if f>=-.01:
        tip,_=hose(c,p,P,upper,yaw,angle)
        nozzle_clip(c,P,upper,yaw,angle)
    wheel(c,wheels[-1][1],wheels[-1][2],yaw,roll,False)
    if not prop_form:
        airflow(c,p,t,tip,f)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):
    """A working-looking, unpossessed vacuum parked with its hose clipped."""
    return view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    if row=='turnaround':
        yaw=TURN_YAWS[n-1-i if left else i]
        return view_frame(IDLE,0,yaw,mirrored=left)
    yaw=180-SIDE_YAW if left else SIDE_YAW
    t=phase(i,n,row in LOOPS)
    # One complete revolution per walk cycle; 2 per run cycle. The wheel
    # rotates in the same direction as its travel, including the reverse row.
    roll=(720 if row=='run' else 360)*t if row in {'walk','run'} else 0
    return view_frame(pose(row,i,n),t,yaw,mirrored=left,rolling=roll)


TRACK_PARENTS={'handle':'motor','bag':'motor','ghost':'motor','ghost_face':'motor',
               'hose':'motor','hose_collar':'motor','nozzle':'motor','nozzle_clip':'motor','cord':'head',
               'wheel_a_hub':'wheel_a','wheel_b_hub':'wheel_b'}
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Haunted Vacuum'},
    'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk'},
    'actions':{'default_preset':'barrow_vacuum_suction'},
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
        'locomotion.turnaround':'turnaround','action.melee.primary':'attack_side',
        'combat.hurt':'hit','combat.death':'death'}.items()},
    'tags':['enemy','undead','barrow','construct'],
}

def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
                        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                        sits_on_ground=True,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                        parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
                               track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
