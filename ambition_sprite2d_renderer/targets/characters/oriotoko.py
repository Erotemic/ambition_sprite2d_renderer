"""Oriotoko: a large Void creature with an opening into folded space.

The local ground line is the surface of attachment. Turn the complete actor
about this line to put it on a wall or ceiling. The arms use two-bone IK.
The head, aperture, hands, body and surface lobes are separate runtime parts.
Travel through the aperture and attachment to a surface are gameplay tasks.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rigdoc import squashed_sprite
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    direction_degrees,
    frame_phase as phase, smooth_track as track, smoothstep as smooth, lerp_tuple as mix,
)
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'oriotoko'
FRAME_SIZE = (384, 320)
CX, GROUND = 192., 276.
BODY_BOX = (117, 57, 267, GROUND + 1)
SIDE_YAW = .86
TURN_YAWS = (-SIDE_YAW, -.48, 0., .48, SIDE_YAW)
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 560, 640, 480
SAMPLE_MS = 80
CONTACT_MS = 720
BASE_ROWS = [('idle', 8, 125), ('walk', 12, 90), ('turnaround', 5, 85),
             ('notice', 5, 95), ('windup', CONTACT_MS // SAMPLE_MS, SAMPLE_MS),
             ('attack_side', (WINDUP_MS + ACTIVE_MS + RECOVER_MS) // SAMPLE_MS, SAMPLE_MS),
             ('portal_open', 9, 90), ('portal_idle', 6, 140), ('portal_close', 9, 90),
             ('hit', 6, 80), ('death', 10, 95), ('death_idle', 1, 150)]
MIRROR_OF = {r + '~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r + '~mirrored', n, ms) for r, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'portal_idle'}

BLACK = '#050505'
INK = '#121212'
DARK = '#202020'
MID = '#373737'
EDGE = '#929292'
RIM = '#d7d7d7'
WHITE = '#ffffff'


@dataclass(frozen=True)
class Pose:
    sway: float = 0.
    lift: float = 0.
    lean: float = 0.
    gait: float = 0.
    stride: float = 0.
    opening: float = 0.
    reach: float = 0.
    arm_raise: float = 0.
    grasp: float = 0.
    blink: bool = False
    collapse: float = 0.
    dead: bool = False
    pulse: int = 0


def attack_pose(ms):
    if ms < WINDUP_MS:
        u = ms / WINDUP_MS
        load = smooth(u)
        return Pose(lift=-6*load, lean=-14*load, opening=.45*load,
                    reach=-.65*load, arm_raise=load, grasp=.45*load)
    if ms < WINDUP_MS + ACTIVE_MS:
        u = (ms - WINDUP_MS) / ACTIVE_MS
        return Pose(lift=track(u, [(0, -6), (.25, 1), (1, 3)]),
                    lean=track(u, [(0, -14), (.25, 17), (1, 10)]),
                    opening=track(u, [(0, .45), (.25, 1), (1, 1)]),
                    reach=track(u, [(0, -.65), (.25, 1), (.50, 1), (.75, .35), (1, .25)]),
                    arm_raise=track(u, [(0, 1), (.25, .48), (.50, .48), (1, .15)]),
                    grasp=track(u, [(0, .45), (.25, 0), (.50, 0), (.75, 1), (1, .8)]),
                    pulse=int(u*5)%3)
    u = min(1., (ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    k = 1-smooth(u)
    return Pose(lift=3*k, lean=10*k, opening=k, reach=.25*k, arm_raise=.15*k, grasp=.8*k)


def pose(row, i, n):
    t = phase(i, n, row in LOOPS)
    q = math.tau*t
    if row == 'idle':
        return Pose(sway=2*math.sin(q), lift=2*math.cos(q), blink=i == n-2)
    if row == 'walk':
        return Pose(sway=5*math.sin(q), lift=-3*math.sin(q)**2, lean=8,
                    gait=t, stride=1.)
    if row == 'turnaround':
        return Pose()
    if row == 'notice':
        k = math.sin(math.pi*t)
        return Pose(lift=-9*k, lean=3*k, grasp=.2*k)
    if row in ('windup', 'attack_side'):
        return attack_pose(i*SAMPLE_MS)
    if row == 'portal_open':
        k = smooth(t)
        return Pose(lift=-3*k, opening=k, grasp=.1*k)
    if row == 'portal_idle':
        return Pose(lift=-3, opening=1, grasp=.1, pulse=i%3)
    if row == 'portal_close':
        k = 1-smooth(t)
        return Pose(lift=-3*k, opening=k, grasp=.1*k)
    if row == 'hit':
        k = math.sin(math.pi*t)
        return Pose(lift=8*k, lean=-15*k, grasp=.8*k, blink=k>.4)
    if row == 'death':
        return Pose(collapse=smooth(t), opening=.3*math.sin(math.pi*t), blink=True, dead=t>=1)
    if row == 'death_idle':
        return Pose(dead=True, collapse=1.)
    raise ValueError(row)


def C(c, points, fill, edge=None, w=1.6):
    curve(c, points, fill, edge, w)


def surface(c, index):
    """The flattened lobes remain connected to the surface of attachment."""
    if index == 0:
        C(c, [(-136,-2),(-120,-8),(-115,-17),(-96,-16),
              (-81,-15),(-80,-4),(-64,-9),(-45,-15),(-35,-41),(-8,-44),
              (23,-47),(40,-13),(64,-11),(88,-9),(104,-25),(125,-19),
              (136,-15),(129,-7),(141,-3),(107,1),(88,0),(61,0),
              (19,0),(-25,0),(-53,0),(-90,1),(-112,0),(-136,-2)],BLACK,EDGE,1.5)
        C(c,[(-121,-4),(-109,-7),(-103,-12),(-96,-11),(-85,-9),(-80,-3),(-67,-3),
             (-88,-1),(-110,-2),(-121,-4)],MID)
        C(c,[(68,-3),(89,-6),(101,-15),(116,-15),(122,-16),(124,-12),(124,-10),
             (108,-6),(94,-3),(68,-3)],DARK)
    else:
        C(c, [(-43,-7),(-66,-11),(-77,-27),(-95,-25),(-105,-24),(-106,-13),(-99,-12),
              (-115,-13),(-120,-2),(-94,-2),(-75,-1),(-55,-2),(-43,-7)],INK,EDGE,1.2)


def torso(c, yaw):
    """A continuous mass, not a figure with legs or a detached floor shadow."""
    # The profile and frontal silhouettes use different shoulder positions.
    f = abs(yaw)
    front = 66-13*f
    back = 66-2*f
    a = 1 if yaw>=0 else -1
    def P(x,y): return (x*a,y)
    def B(pts,col,edge=None,w=1.6): C(c,[P(x,y) for x,y in pts],col,edge,w)
    B([(-25,-142),(-47,-138),(-back,-115),(-back,-85),
       (-back-5,-57),(-92,-20),(-84,-3),(-58,3),(-25,-4),(0,-2),
       (24,-3),(50,3),(82,-3),(64,-24),(front,-53),(front,-84),
       (front,-115),(45,-137),(24,-142),(7,-151),(-7,-151),(-25,-142)],BLACK,RIM,2.1)
    B([(-38,-124),(-58,-111),(-56,-80),(-48,-62),(-39,-40),(-68,-15),(-71,-4),
       (-37,-14),(-20,-36),(-32,-62),(-38,-87),(-24,-114),(-38,-124)],DARK)
    B([(30,-133),(48,-117),(50,-101),(46,-83),(34,-54),(65,-18),(66,-7),
       (42,-14),(14,-41),(24,-66),(37,-93),(30,-116),(30,-133)],MID)
    B([(3,-112),(12,-97),(6,-83),(-4,-70),(-13,-53),(-5,-29),(7,-16),
       (-9,-20),(-24,-46),(-14,-68),(-2,-92),(4,-105),(3,-112)],DARK)
    c.line([P(-49,-94),P(-45,-72),P(-49,-51)],'#505050',1.5)
    c.line([P(48,-103),P(43,-83),P(36,-67)],'#616161',1.7)


def arm_segment(c, length, upper, far):
    r = 24 if upper else 15
    tip = 16 if upper else 10
    col = BLACK if not far else INK
    edge = EDGE if not far else '#777777'
    if upper:
        # A round shoulder: the arm grows out of the mass, and its outline
        # runs over the top of it.
        top=[(-r,3),(-r-3,-9),(-r+3,-22),(-4,-25),(9,-27),(r+1,-17),(r,4)]
    else:
        top=[(-r,3),(-r,-10),(r,-11),(r,4)]
    C(c, [*top,(r+2,length*.26),(tip+4,length*.64),(tip,length),
          (tip,length+8),(-tip,length+8),(-tip,length),
          (-tip-2,length*.65),(-r-1,length*.27),(-r,3)] if upper else
         [(-r,3),(-r,-14),(r,-16),(r,4),
          (r+2,length*.26),(tip+4,length*.64),(tip,length),
          (tip,length+8),(-tip,length+8),(-tip,length),
          (-tip-2,length*.65),(-r-1,length*.27),(-r,3)],col)
    if upper and not far:
        c.line(bezier((-r,1),(-r-3,-19),(-r+7,-25),(0,-25)),edge,1.5)
        c.line(bezier((0,-25),(r-6,-26),(r+3,-15),(r,1)),edge,1.5)
    # Open outline runs: the neighboring segment covers the ends.
    c.line(bezier((-r,0),(-r-1,length*.29),(-tip-2,length*.66),(-tip,length-1)),edge,1.5)
    c.line(bezier((r,0),(r+2,length*.26),(tip+4,length*.64),(tip,length-1)),edge,1.5)
    C(c,[(-r+3,1),(-r+2,length*.28),(-tip-4,length*.66),(-tip+1,length-2),
         (-tip+3,length*.57),(-r+10,length*.23),(-r+9,2),
         (-r+7,-4),(-r+4,-4),(-r+3,1)],DARK if not far else MID)
    if upper:
        C(c,[(r-4,9),(r-1,17),(r-6,31),(r-10,39),
             (r-9,25),(r-12,16),(r-4,9)],MID)


def hand(c, closed, left, far):
    """Long tapering fingers share the wrist pivot, with an opposing thumb."""
    # Hand art is local; the wrist rotates independently of the forearm.
    s = -1 if left else 1
    k = closed
    color = BLACK if not far else INK
    edge = '#aaaaaa' if not far else '#777777'
    def P(x,y): return (s*x,y)
    def B(pts,col,ed=None,w=1.5): C(c,[P(x,y) for x,y in pts],col,ed,w)
    # Four fingers with unequal lengths. Their roots lie below the palm.
    for j,(x,L) in enumerate(((-11,23),(-4,34),(4,37),(11,28))):
        spread = x*.40*(1-k)
        kn = x + spread + (2 if j==0 else 0)
        end = kn + (6-x*.3)*k
        y = 13 + L*(1-.47*k)
        B([(x-3,6),(x-5,13),(kn-3,y-14),(kn-3,y-7),
           (kn-3,y),(end-3,y+3),(end,y+1),(end+3,y-1),(end+3,y-8),(kn+3,y-14),
           (kn+3,15),(x+4,8),(x+3,6),(x,4),(x-2,4),(x-3,6)],color,edge,1.3)
    B([(-9,-10),(-11,-4),(-17,5),(-16,12),(-27,18),(-27,28),(-21,29),
       (-17,28),(-12,22),(-9,19),(-4,25),(7,25),(13,18),
       (16,11),(13,3),(9,-10),(4,-14),(-4,-14),(-9,-10)],color)
    c.line([P(x,y) for x,y in [(-10,-8),(-13,0),(-16,12),(-23,20),(-24,25),(-21,28),(-15,25),(-9,19)]],edge,1.35)
    c.line([P(x,y) for x,y in [(9,-8),(12,1),(15,10),(13,18)]],edge,1.35)
    B([(-8,-7),(-6,-1),(4,3),(9,5),(10,10),(5,15),(0,14),
       (-6,13),(-9,5),(-8,-7)],DARK)
    c.line([P(-9,14),P(-4,19),P(2,18)],MID,1.2)


def neck(c, yaw):
    # The beads remain an optional visual motif, with no mouth decoration.
    q=abs(yaw)
    a=1 if yaw>=0 else -1
    for i in range(7):
        u=(i-3)/3
        x=a*(u*(40-8*q)+6*q)
        y=7+12*(1-u*u)
        r=(6.5-1.1*abs(u))*(1-.15*q*max(0,-u))
        c.disk((x,y),r,'#c8c8c8',INK,1.2)
        c.oval((x-1.4,y-1.7),r*.40,r*.27,WHITE,None)
        c.line([(x-r*.6,y+r*.52),(x+r*.35,y+r*.67)],'#858585',1.1)
    c.poly([(-4,22),(4,22),(5,45),(-6,48)],MID,EDGE,1.3)
    c.oval((0,32),2.8,4.,BLACK,'#b0b0b0',1.1)


def head_geometry(yaw, opening):
    f=abs(yaw)
    # In profile the forehead projects forward. The front is more symmetric.
    sign=1 if yaw>=0 else -1
    def P(x,y):return (x*sign,y)
    pts=[(-43+3*f,1),(-54+4*f,-29),(-39+5*f,-56),(-10,-61),
         (15+11*f,-62),(45+8*f,-47),(49+4*f,-13),
         (49+4*f,8),(38+8*f,24+24*opening),(20+12*f,32+36*opening),
         (0,39+38*opening),(-25,34+30*opening),(-35+4*f,22+14*opening),
         (-40+3*f,15),(-43+3*f,7),(-43+3*f,1)]
    return [P(x,y) for x,y in pts]


def head(c, yaw, opening):
    C(c,head_geometry(yaw,opening),BLACK,RIM,2.2)
    a=1 if yaw>=0 else -1; f=abs(yaw)
    def P(x,y):return (a*x,y)
    # A small slate highlight defines the curved cap without a glossy ring.
    C(c,[P(x,y) for x,y in [(-35,-28),(-32,-43),(-15,-55),(5,-55),
          (17,-55),(31,-49),(33,-44),(12,-48),(-10,-47),(-22,-37),
          (-27,-32),(-31,-29),(-35,-28)]],DARK)
    c.line([P(-32,-38),P(-23,-46),P(-13,-49)],'#444444',1.6)


def face(c, yaw, blink):
    f=abs(yaw); s=1 if yaw>=0 else -1
    if f>=.99:
        eyes=[(22,-19,11.5,15)]
    elif f>.01:
        eyes=[(-19+22*f,-18,12.5,15),(23+20*f,-20,12-9*f,14-4*f)]
    else:
        eyes=[(-23,-19,12,15),(23,-19,12,15)]
    for x,y,rx,ry in eyes:
        x*=s
        if blink:
            c.line([(x-rx*.8,y+1),(x+rx*.8,y+1)],'#a9a9a9',2.1)
        else:
            c.oval((x,y),rx,ry,WHITE,None)


def aperture_corners(yaw, opening):
    f=abs(yaw); s=1 if yaw>=0 else -1
    # The aperture stays below the eyes. Its lower edge follows the jaw.
    x=9*f
    half=39-5*f
    top=2
    height=2+61*opening
    return [(s*(x-half),top+3),(s*(x+half),top-1),(s*(x+half-6),top+height-7),
            (s*(x-half+8),top+height)]


def aperture(c, yaw, opening, pulse):
    if opening < .07:
        # No visible lips at rest. A thin dark crease is sufficient.
        f=abs(yaw); s=1 if yaw>=0 else -1
        c.line([(s*(-24+10*f),7),(s*(0+10*f),9),(s*(25+10*f),6)],'#292929',1.25)
        return
    a,b,d,e=aperture_corners(yaw,opening)
    # The opening is a cut in the black surface, with no contrasting rim.
    # The light lies behind the outer edge of the cut.
    def P(u,v):return mix(mix(a,b,u),mix(e,d,u),v)
    # The outer boundary is a rounded irregular tear, not an oval lip.
    boundary=[P(.00,.24),P(.04,.09),P(.15,.015),P(.42,.0),P(.71,.02),P(.92,.04),P(1,.18),P(.99,.60),P(.90,.87),P(.74,.98),P(.30,1.),P(.11,.91),P(.02,.67)]
    c.poly(boundary,'#181818',None)
    if opening < .18:
        c.line([P(.14,.50),P(.48,.58),P(.86,.44)],'#9e9e9e',1.3)
        return
    # A passage of doorways, one inside the next, each lit by the one behind
    # it. At its end a door stands open on the light. All of it is inside the
    # opening; the edge of the mouth stays dark.
    center=(.57+.02*(pulse-1),.55)
    def inner(u,v,k):return P(center[0]+(u-center[0])*k,center[1]+(v-center[1])*k)
    base=[(.10,.10),(.92,.10),(.90,.92),(.13,.92)]
    depths=(1.,.72,.51,.35)
    walls=('#2b2b2b','#4c4c4c','#757575','#a6a6a6')
    for j,k in enumerate(depths):
        a4=[inner(u,v,k) for u,v in base]
        b4=[inner(u,v,depths[j+1] if j+1<len(depths) else .25) for u,v in base]
        tone=walls[j]
        c.poly(a4,tone,None)
        # Ceiling in shade, floor lit, and the jamb that catches the light.
        c.poly([a4[0],a4[1],b4[1],b4[0]],('#1c1c1c','#383838','#5c5c5c','#888888')[j],None)
        c.poly([a4[3],a4[2],b4[2],b4[3]],('#5e5e5e','#8c8c8c','#b8b8b8','#dedede')[j],None)
        for u in (.3,.5,.7):
            c.line([mix(a4[3],a4[2],u),mix(b4[3],b4[2],u)],tone,.8)
        c.line([a4[3],a4[0],a4[1],a4[2]],('#8a8a8a','#b0b0b0','#d2d2d2','#f2f2f2')[j],(1.9,1.5,1.2,1.)[j])
    lit=[inner(u,v,.25) for u,v in base]
    c.poly(lit,WHITE,None)
    if opening>.55:
        # The door itself, swung in toward the viewer, with its handle.
        hinge0,hinge1=lit[0],lit[3]
        lip0,lip1=inner(-.02,.02,.42),inner(.02,1.02,.42)
        c.poly([hinge0,lip0,lip1,hinge1],'#141414','#d8d8d8',1.)
        c.disk(mix(mix(hinge0,lip0,.8),mix(hinge1,lip1,.8),.55),1.3,WHITE,None)


def arm_geometry(p,yaw,side):
    """Return fixed-length joints and a hand angle in surface-local space."""
    a=1 if yaw>=0 else -1
    f=abs(yaw)
    # The far shoulder is displaced into the profile; the near one is visible.
    x0=CX+side*(49-15*f)+p.sway+a*3*f
    y0=GROUND-121+p.lift+5*(side*a>0)*f
    shoulder=(x0,y0)
    g=(p.gait+(0.5 if side<0 else 0.0))%1.
    # Each hand spends half the cycle on the surface, then reaches forward.
    lift=0 if g<.5 else 20*math.sin(math.pi*(g-.5)*2)*p.stride
    walk= (1-4*g if g<.5 else -1+4*(g-.5))*19*p.stride*a
    forward=side*a>0
    reach = p.reach if forward else 0.
    raise_px = 69. * p.arm_raise if forward else 0.
    target=(CX+side*(95-6*f)+walk+a*reach*30.,
            GROUND-28-lift-raise_px)
    L1,L2=(70.,67.) if side*a<0 or f<.01 else (68.,65.)
    elbow,wrist=two_bone_ik_points(shoulder,target,L1,L2,-side)
    # At rest the fingers run along the surface, rather than through it.
    angle=-side*83 + side*(lift*.7 + 32.*min(0., reach))
    return shoulder,elbow,wrist,angle,L1,L2


def angle(a,b):return direction_degrees(a, b)-90


def draw_arm(c,p,yaw,side,far):
    prefix=f'arm_{side:+d}'
    a,b,w,h,L1,L2=arm_geometry(p,yaw,side)
    upper,lower=prefix+'_upper',prefix+'_lower'
    with c.part(upper,key=('arm',L1,True,far),at=a,degrees=angle(a,b),parent='torso'):
        arm_segment(c,L1,True,far)
    with c.part(lower,key=('arm',L2,False,far),at=b,degrees=angle(b,w),parent=upper):
        arm_segment(c,L2,False,far)
    k=round(p.grasp*5)/5 if not far else 0.
    with c.part(prefix+'_hand',key=('hand',k,side<0,far),at=w,degrees=h,parent=lower):
        hand(c,k,side<0,far)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    if p.dead:return c.finish()
    # The rest of the actor grows from this contact line. Collapse scales
    # these same parts toward the surface, rather than dropping a corpse.
    direction=1 if yaw>=0 else -1
    far=-direction
    for j in (1,0):
        with c.part('surface_'+str(j),key=('surface',j),at=(CX+p.sway*.5,GROUND-1),degrees=0,
                    scale_y=1+.12*math.sin(math.tau*p.gait+j)*p.stride):
            surface(c,j)
    draw_arm(c,p,yaw,far,True)
    with c.part('torso',key=('torso',yaw),at=(CX+p.sway,GROUND-2),scale_y=1+p.lift/150):
        torso(c,yaw)
    neck_at=(CX+p.sway+direction*p.lean*.5,GROUND-139+p.lift)
    # Head and face share a local origin and angle. The aperture and head
    # shape use the same finite opening state, so the jaw cannot detach.
    gape=round(p.opening*10)/10
    h_at=(neck_at[0]+direction*8*abs(yaw),neck_at[1]-33)
    tilt=-direction*p.lean*.33
    with c.part('neck',key=('neck',yaw),at=neck_at,degrees=tilt,parent='torso'):neck(c,yaw)
    # The head hangs forward of the near shoulder, so nothing covers the door.
    draw_arm(c,p,yaw,-far,False)
    with c.part('head',key=('head',yaw,gape),at=h_at,degrees=tilt,parent='torso'):head(c,yaw,gape)
    with c.part('eyes',key=('eyes',yaw,p.blink),at=h_at,degrees=tilt,parent='head'):face(c,yaw,p.blink)
    with c.part('aperture',key=('aperture',yaw,gape,p.pulse if gape>=.2 else 0),at=h_at,degrees=tilt,parent='head'):
        aperture(c,yaw,gape,p.pulse)
    if p.collapse:
        # Move all part pivots toward the attachment plane. Compress the
        # local Y axis; the root rotation is still supplied by the actor.
        s=c.s; k=1-.90*p.collapse; ground=GROUND*s
        collapsed = []
        for draw in c.ops:
            # Filter each compressed part before the supersample reduction.
            # Reducing it first loses the information needed for the thin
            # shape at the end of the collapse.
            image, pivot = squashed_sprite(draw.image, draw.pivot, draw.scale_y * k)
            x, y = draw.at
            collapsed.append(replace(
                draw, image=image, pivot=pivot, at=(x, round(ground + (y - ground) * k)),
                degrees=draw.degrees * k, scale_y=1.0,
            ))
        c.ops = collapsed
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else -SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Oriotoko','Blob','Large','Heavy','Walk',
    ['void','manifold','surface_dweller'], 'A large Void creature that lives on surfaces. Its mouth opens into folded space. It reaches with long arms and can hold the passage open.')
ACTOR_METADATA['tags']=['enemy','void','manifold']
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
        tween_rows=tweens)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
