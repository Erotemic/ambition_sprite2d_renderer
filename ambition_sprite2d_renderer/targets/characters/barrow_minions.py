"""Draw the haunted toaster from the Barrows."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
import sys
from pathlib import Path

from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.part_scene import PartScene
from ...core.measure import body_metrics_for_box
from ...authoring.rig import (
    add, lerp_tuple as mix, frame_phase as phase, rotate_point as rot, smooth_track as track,
)
from ...core.curves import bezier
from ._appliance_art import projection, depth

BASE_ROWS = [
    ("idle", 8, 140), ("walk", 12, 100), ("run", 12, 84),
    ("turnaround", 5, 44), ("notice", 6, 100), ("windup", 6, 110), ("attack_side", 22, 65),
    ("hit", 5, 90), ("death", 10, 100), ("death_idle", 4, 200),
]
# True opposite-facing artwork, not a reflection of the occupied slot.
MIRROR_OF = {f"{row}~mirrored": row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f"{row}~mirrored", count, ms) for row, count, ms in BASE_ROWS]
LOOPS = {"idle", "walk", "run", "windup", "death_idle"}
TARGET_NAME = "barrow_toaster"
FRAME_SIZE = (192, 152)
BODY_BOX = (61, 70, 124, 139)
# The metal case is rigid. The legs, cord, lever and spirit move separately.
INK = '#302b2b'
ENAMEL, ENAMEL_L, ENAMEL_D = '#b5b4a0', '#e0d9be', '#777c73'
STEEL, STEEL_L, STEEL_D = '#979f99', '#dbdfd0', '#59635f'
BASE, BASE_L = '#59423a', '#846054'
RUST, RUST_L = '#835443', '#aa7650'
GHOST, GHOST_D, GHOST_L = '#91c1a2', '#527f71', '#cdebd0'
GROUND = 134
CENTER_X = (BODY_BOX[0] + BODY_BOX[2]) // 2
SIDE_YAW = 20
TURN_YAWS = (180-SIDE_YAW, 130, 90, 50, SIDE_YAW)
HALF_LENGTH = 28
LID_Y = -19
SLOT_ZS = (-7, 7)
# Object-space coordinates: +x is the control end, +z is the side with the dial.
# The spirit belongs to this one slot, even when that slot is on the far side.
OCCUPIED_SLOT = (-3, SLOT_ZS[1], LID_Y)
CORD_SOCKET = (-HALF_LENGTH, 9, 13)


@dataclass(frozen=True)
class Pose:
    pitch: float = 0
    bob: float = 0
    step: float = 0
    crouch: float = 0
    lean: float = 0
    spirit: float = 1
    curl: float = 0
    lever: float = 0
    cord: float = 0
    dead: float = 0


IDLE = Pose()
READY = Pose(pitch=-10, bob=4, crouch=1, lean=-1, spirit=1.4,
             curl=-.6, lever=1, cord=-.5)
RUSH = Pose(pitch=12, bob=-2, lean=1, spirit=1.2, curl=1,
            lever=.15, cord=1)
SPENT = Pose(pitch=6, bob=3, crouch=.6, lean=.2, spirit=.42,
             lever=1, cord=.35)
DEAD = Pose(pitch=28, bob=15, crouch=1, spirit=0, lever=1, dead=1)


def _keys(t, keys):
    return Pose(**{name: track(t, [(at, getattr(p, name)) for at, p in keys])
                   for name in Pose.__dataclass_fields__})


def pose(anim, frame, frames):
    t = phase(frame, frames, anim in LOOPS)
    p = math.tau*t
    s = math.sin(p)
    if anim == 'idle':
        return replace(IDLE, bob=.65*s, spirit=1+.06*s, curl=.05*s, cord=.12*s)
    if anim in {'walk', 'run'}:
        fast = anim == 'run'
        return replace(IDLE, pitch=(4 if fast else 1.5)+2.5*s,
                       bob=-1.5*abs(s), step=1.2 if fast else 1, lean=.45 if fast else .12,
                       spirit=.95, curl=.32 if fast else .12, cord=s*.45)
    if anim == 'notice':
        up = replace(IDLE, pitch=-5, bob=-2, spirit=1.27, curl=-.18)
        return _keys(t, [(0,IDLE),(.4,up),(1,up)])
    if anim == 'windup':
        return replace(READY, bob=4+.5*s, spirit=1.4+.04*s, curl=-.625)
    if anim == 'attack_side':
        # Eight frames of windup, three frames of rush, eleven frames of recovery.
        return _keys(frame/frames, [(0,IDLE),(4/frames,READY),(7/frames,READY),
                   (8/frames,RUSH),(10/frames,RUSH),(11/frames,SPENT),
                   (16/frames,SPENT),(21/frames,IDLE)])
    if anim == 'hit':
        hit = replace(IDLE, pitch=-12, bob=-2, spirit=.66, curl=-.6, cord=-1)
        return _keys(t, [(0,IDLE),(.25,hit),(.55,hit),(1,IDLE)])
    if anim == 'death':
        fall = replace(IDLE, pitch=-9, bob=-1, spirit=1.3, curl=-.5, lever=1)
        return _keys(t, [(0,IDLE),(.22,fall),(.75,DEAD),(1,DEAD)])
    if anim == 'death_idle':
        return DEAD
    raise ValueError(anim)


class Part:
    """Draw a part with coordinates relative to the case pivot."""
    def __init__(self, canvas, origin, angle):
        self.canvas, self.origin, self.angle = canvas, origin, angle

    def point(self, p):
        return add(self.origin, rot(p, self.angle))

    def poly(self, pts, fill, edge=INK, width=1.5):
        self.canvas.poly([self.point(p) for p in pts], fill, edge, width)

    def line(self, pts, fill=INK, width=1.5, closed=False):
        self.canvas.line([self.point(p) for p in pts], fill, width, closed)

    def oval(self, center, rx, ry, fill, edge=INK, width=1.3, angle=0):
        self.canvas.oval(self.point(center), rx, ry, fill, edge, width, angle+self.angle)


def _curve(*segments):
    """Join a sequence of cubic curves without duplicate endpoints."""
    return [p for i, segment in enumerate(segments)
            for p in bezier(*segment, n=10)[int(i > 0):]]


def _local(c):
    return Part(c.local, c.center, 0)


def draw_cord(c, root, p, yaw, center_x, *, prop_form=False):
    # Trail behind the control end, including when facing left. At front yaw
    # the cord mostly disappears behind the case, rather than changing sides.
    forward = math.cos(math.radians(yaw))
    tail = (center_x-forward*(49+4*p.cord),
            129-4*abs(p.cord)+2*p.dead)
    mid = (center_x-forward*44, 132)
    if prop_form:
        # On a counter the unplugged lead rests in a short loose loop.
        tail = (center_x-forward*47, GROUND-4)
        mid = (center_x-forward*50, GROUND-2)
    local_tail = (tail[0]-root[0], tail[1]-root[1])
    local_mid = (mid[0]-root[0], mid[1]-root[1])
    with c.part('cord', at=root):
        q = _local(c)
        curve = _curve(((0,0),(-12*forward,4),add(local_mid,(7*forward,5)),local_mid),
                       (local_mid,add(local_mid,(-7*forward,-3)),
                        add(local_tail,(-3*forward,-7)),local_tail))
        q.line(curve, INK, 3.8)
        q.line(curve, '#605047', 2)
    # The plug has no one-sided decoration; rotation suffices for both facings.
    with c.part('plug', key=('plug',), at=tail, degrees=0 if forward>=0 else 180):
        if not c.cached:
            q = _local(c)
            q.line([(-4,-2),(0,0)], '#9b7f64', 1.1)
            q.poly([(-4,-3),(1,-3),(2,2),(-3,3)], BASE, INK, 1.2)
            for dy in (-1.4,1.5):
                q.line([(-4,dy),(-7,dy)], '#b1a18a', 1.1)


def _metal_segment(c, label, a, b, length, radius, far):
    metal, light, dark = (STEEL_D, '#859087', '#424946') if far else (STEEL, STEEL_L, STEEL_D)
    angle = math.degrees(math.atan2(a[0]-b[0], b[1]-a[1]))
    with c.part(label, key=('leg_segment',length,radius,far), at=a, degrees=angle):
        if not c.cached:
            c.local.tube(c.center, add(c.center,(0,length)), radius, metal,light,dark,INK)


def draw_leg(c, label, hip, foot_goal, far, *, bend=-1, forward=1.):
    # Fixed-length links; use the shared IK solver and its actual clamped tip.
    upper, lower = (13.,13.) if far else (14.,14.)
    knee, foot = two_bone_ik_points(hip, foot_goal, upper, lower, bend=bend,
                                    fold_margin=1.5, extension_margin=.15)
    metal, light, dark = (STEEL_D, '#859087', '#424946') if far else (STEEL, STEEL_L, STEEL_D)
    _metal_segment(c,label+'_upper',hip,knee,upper,2.8,far)
    _metal_segment(c,label+'_lower',knee,foot,lower,2.4,far)
    with c.part(label+'_joint', key=('joint',far), at=knee):
        if not c.cached:
            c.disk((0,0),3.1,dark,INK,1.)
            c.disk((0,0),1.35,light,None)
    # The toe points along the projected forward axis; front view is
    # foreshortened, and left-facing feet genuinely point left.
    toe = round(forward*8)/8
    with c.part(label+'_foot', key=('foot',far,toe), at=foot):
        if not c.cached:
            lo, hi = min(-3,6*toe), max(3,6*toe)
            c.poly([(-2.6,-2.4),(2.6,-2.4),(hi,-.6),(hi,1.6),
                    (lo,1.6),(lo,-.6)],dark,INK,1.15)
            if not far:
                c.line([(0,-.6),(4*toe,.1)],light,.8)
    return foot


def _gait(t, index):
    """Forward displacement, lift. During stance the foot travels BACKWARD.

    Linear stance minimizes skating at constant body velocity. Swing is a
    smooth return to the forward extreme, lifted clear of the ground.
    """
    u = (t + index*.5) % 1.
    if u < .5:
        return 1-4*u, 0.
    swing = 2*u-1
    return -math.cos(math.pi*swing), math.sin(math.pi*swing)


def _foot_goal(p, t, x, z, yaw, center_x=CENTER_X):
    P = _turn_projection(yaw)
    dx, _ = P(x,z,0)
    forward = math.cos(math.radians(yaw))
    fore, dial_side = x>0, z>0
    index = int(fore == dial_side)
    wave, lift = _gait(t,index)
    # Do not attach planted feet to the pitching chassis; only hips follow it.
    ground = GROUND-4
    stride = 7*p.step
    reach = 3 + stride*wave + (6*p.lean+3*p.crouch)*(-1 if index else 1)
    return (center_x+dx+forward*reach,ground-8*p.step*lift)


def draw_spirit_body(part, curl, base_width=1.):
    # Authored deformation variants at a fixed root; height is a runtime scale.
    root = (0,0)
    height = 25
    dx = 19*curl
    w = 11
    def q(x, y):
        return (root[0]+x*w*(base_width+(1-base_width)*min(1,max(0,y*3)))+dx*y, root[1]-height*y)
    outline = _curve((q(-.54,0),q(-1,.15),q(-1,.39),q(-.9,.65)),
                     (q(-.9,.65),q(-1.16,.91),q(-.57,1.10),q(.1,1)),
                     (q(.1,1),q(.54,.94),q(.74,1.13),q(.98,1.15)),
                     (q(.98,1.15),q(.76,.88),q(1.23,.72),q(.98,.52)),
                     (q(.98,.52),q(.85,.31),q(.22,.24),q(.65,0)),
                     (q(.65,0),q(.30,.05),q(-.30,.03),q(-.54,0)))
    part.poly(outline, GHOST, GHOST_D, 1.45)
    part.poly(_curve((q(-.61,.08),q(-.92,.31),q(-.88,.54),q(-.69,.7)),
                     (q(-.69,.7),q(-.66,.36),q(-.18,.19),q(.28,.06)),
                     (q(.28,.06),q(-.05,.06),q(-.33,.04),q(-.61,.08))), GHOST_D, None)
    part.line(_curve((q(-.69,.74),q(-.79,.91),q(-.44,.99),q(-.12,.94))), GHOST_L, 1.5)
    part.line([q(-.33,.1),q(-.22,.24)], GHOST_L, .9)


def draw_spirit(c, case, p, root, yaw):
    if p.spirit < .035:
        return
    # Quantized curl is a small component flipbook. The ghost's root, pitch
    # and height remain independently posed; the face uses a stable raster.
    forward = math.cos(math.radians(yaw))
    curl = round(p.curl*forward*8)/8
    base_width = round((.48+.52*abs(forward))*8)/8
    look = round(forward*2)/2
    at = case.point(root)
    with c.part('spirit_body',key=('spirit_body',curl,base_width),at=at,
                degrees=case.angle,scale_y=p.spirit):
        if not c.cached:
            draw_spirit_body(_local(c),curl,base_width)
    if p.spirit > .35:
        face = case.point(add(root,(19*curl*.70,-25*p.spirit*.70)))
        fierce = p.curl>.35 or p.lever>.6
        with c.part('spirit_face',key=('face',look,fierce),at=face,degrees=case.angle+curl*5):
            if not c.cached:
                q = _local(c)
                for x,rx in ((-4,3.1),(4,3.0)):
                    q.oval((x,-.1),rx,2.5,GHOST_D,None,angle=-12*look)
                    q.oval((x+.6*look,-.2),1.15,1.3,GHOST_L,None)
                brow = 2.6 if fierce else 1.3
                q.line([(-7,-3.4),(-1,-3.4+brow)],GHOST_D,1.35)
                q.line([(1,-3.4+brow),(7,-3.4)],GHOST_D,1.35)
                q.line([(-1,4),(1,3.6),(3,4.1)],GHOST_D,1.1)


def _turn_projection(yaw):
    # Orthographic yaw of a solid, beveled rectangular appliance. The side
    # and end are distinct surfaces; slots are actual parallel lid geometry.
    # Slightly more top visibility than a cabinet: both slots must read.
    return projection(yaw, .18)


def draw_turn_case(q, yaw, *, prop_form=False):
    P = _turn_projection(yaw)
    def poly(points,fill,edge=INK,w=1.35):
        q.poly([P(*p) for p in points],fill,edge,w)
    def line(points,fill,w=1.):
        q.line([P(*p) for p in points],fill,w)
    # Beveled profile on the broad side; short end has the control channel.
    co=math.cos(math.radians(yaw))
    # The visible broad side changes at front yaw; the dial and its wear do
    # not. Draw its opposite panel from the same chassis coordinates.
    side=1 if co>0 else -1
    if abs(co)>.01:
        def broad(points,fill,edge=INK,w=1.35):
            poly([(x,z*side,y) for x,z,y in points],fill,edge,w)
        def broad_line(points,fill,w=1.):
            line([(x,z*side,y) for x,z,y in points],fill,w)
        broad([(-28,16,-19),(26,16,-19),(28,16,-15),(28,16,12),
              (22,16,17),(-24,16,17),(-28,16,12)],STEEL_D,INK,1.9)
        broad([(-23,16,-16),(21,16,-16),(23,16,-12),(23,16,9),
              (20,16,12),(-20,16,12),(-23,16,9)],ENAMEL,INK,1.2)
        broad([(-22,16,-12),(-19,16,-15),(20,16,-15),(21,16,-10),
              (-18,16,-9),(-21,16,7),(-22,16,7)],ENAMEL_L,None)
        broad([(-23,16,7),(-19,16,10),(20,16,10),(23,16,7),
              (23,16,10),(20,16,13),(-20,16,13)],ENAMEL_D,None)
        broad([(-28,16,11),(-22,16,15),(22,16,15),(28,16,11),
              (26,16,17),(-22,16,18),(-28,16,14)],BASE)
        broad_line([(-24,16,15),(-20,16,16),(20,16,16),(24,16,14)],BASE_L,.8)
        if side==1:
            if not prop_form:
                broad([(-21,16,5),(-17,16,3),(-15,16,7),(-18,16,10),(-22,16,9)],RUST,None)
            broad_line([(-19,16,-9),(-8,16,-9)],STEEL_D,2.)
            broad_line([(-18,16,-9.3),(-9,16,-9.3)],ENAMEL_L,.6)
            if not prop_form:
                broad_line([(-10,16,-1),(-7,16,1),(-9,16,3),(-4,16,4)],'#858678',1.)
                broad_line([(-10,16,-2),(-7,16,0)],ENAMEL_L,.7)
            center=P(12,16,5)
            q.oval(center,5.2*abs(co),5.2,BASE,INK,1.2)
            q.oval(center,3.7*abs(co),3.7,'#7e6550',None)
            q.line([center,add(center,(2.4*co,-2.2))],ENAMEL_L,.9)
            for a in (200,245,290,335):
                v=rot((6.6,0),a)
                w=rot((7.5,0),a)
                q.line([add(center,(v[0]*co,v[1])),add(center,(w[0]*co,w[1]))],INK,.65)
        else:
            # Different wear on the real opposite side, with no second dial.
            if not prop_form:
                broad([(13,16,8),(16,16,5),(21,16,6),(23,16,10),(18,16,11)],RUST,None)
            broad_line([(-19,16,-9),(-8,16,-9)],STEEL_D,1.8)
            if not prop_form:
                broad_line([(-3,16,1),(0,16,3),(4,16,2)],'#858678',1.)
    poly([(28,-16,-19),(28,16,-19),(28,16,12),(28,12,17),
          (28,-12,17),(28,-16,12)],STEEL_D,INK,1.8)
    poly([(28,-13,-15),(28,13,-15),(28,13,9),(28,10,12),
          (28,-10,12),(28,-13,9)],ENAMEL_D,INK,1.1)
    poly([(28,-12,-13),(28,11,-13),(28,11,8),(28,-12,8)],'#929788',None)
    line([(28,-11,-12),(28,-11,7)],STEEL_L,.9)
    poly([(28,-16,11),(28,-12,15),(28,12,15),(28,16,11),
          (28,12,17),(28,-12,17)],BASE)
    line([(28,0,-13),(28,0,2)],INK,3.)
    # The rounded chrome lid has separate slot recesses and an inset rim.
    corners=[(-28,-11,-19),(-21,-16,-19),(21,-16,-19),(28,-11,-19),
             (28,11,-19),(21,16,-19),(-21,16,-19),(-28,11,-19)]
    poly(corners,STEEL,INK,1.7)
    line([(-24,-10,-19),(-20,-14,-19),(20,-14,-19),(24,-10,-19)],STEEL_L,1.3)
    line([(-23,11,-19),(-20,14,-19),(20,14,-19),(24,10,-19)],STEEL_L,.9)
    for z in SLOT_ZS:
        poly([(-18,z-3.1,LID_Y),(17,z-3.1,LID_Y),(20,z,LID_Y),
              (17,z+3.1,LID_Y),(-18,z+3.1,LID_Y),(-20,z,LID_Y)],INK,None)
        line([(-17,z+3.2,LID_Y),(17,z+3.2,LID_Y)],STEEL_L,.85)


def _lever_art(q, yaw):
    P=_turn_projection(yaw)
    # A real projecting handle with a wide cap, on the same control channel
    # in every view, including the front. Coordinates relative to its root.
    q.line([P(0,0,0),P(7,0,0)],INK,3.3)
    # A softly bevelled, solid Bakelite tab (no self-intersecting outline).
    cap = [(5,-3.5),(7,-5),(11,-5),(13,-3.5),(13,3.5),(11,5),(7,5),(5,3.5)]
    q.poly([P(x,z,1.6) for x,z in cap],BASE,INK,1.2)
    q.poly([P(x,z,-2) for x,z in cap],BASE_L,INK,1.2)
    q.line([P(7,-3.5,-2),P(11,-3.5,-2)],'#b68b70',.9)


def _rubber_foot(c, name, case, P, x, z, yaw):
    """The same four chassis mounts carry ordinary short rubber feet."""
    at = case.point(P(x,z,14))
    # Keep the real mounting points; vary the exposed length so all soles
    # meet the same counter plane, rather than a second isometric plane.
    sole = 7 + max(P(a,b,0)[1] for a in (-18,18) for b in (-12,12)) - P(x,z,0)[1]
    with c.part(name, key=('rubber_foot',yaw,x,z), at=at, degrees=case.angle):
        if not c.cached:
            q = _local(c)
            q.poly([(-4,-1),(4,-1),(3.5,sole),(-3.5,sole)],BASE,INK,1.)
            q.line([(-2,sole-1.5),(2,sole-1.5)],BASE_L,.9)


def _view_frame(p, t, yaw, *, mirrored=False, prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    # The runtime's mirror rows stand on the mirrored feet anchor. Both
    # directions share a world-space origin even though frame x differs.
    center_x=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    center=(center_x,(109 if prop_form else 99)+p.bob-8*p.dead)
    forward=math.cos(math.radians(yaw))
    side=1 if forward>=0 else -1
    case=Part(None,center,p.pitch*side)
    P=_turn_projection(yaw)
    draw_cord(c,case.point(P(*CORD_SOCKET)),p,yaw,center_x,prop_form=prop_form)
    if prop_form:
        mounts = sorted((P(x,z,0)[1],x,z) for x in (-18,18) for z in (-12,12))
        for _,x,z in mounts:
            _rubber_foot(c,f'rubber_foot_{x}_{z}',case,P,x,z,yaw)
    else:
        legs=[]
        for x,fore in ((-18,False),(18,True)):
            for z,dial_side in ((-12,False),(12,True)):
                hip=case.point(P(x,z,14))
                d=depth((x,z,0),yaw)
                foot=_foot_goal(p,t,x,z,yaw,center_x)
                if p.dead:
                    foot=mix(foot,case.point(P(x*.55,z,5)),p.dead)
                # Labels identify physical legs; depth sorting handles occlusion.
                label=('near' if dial_side else 'far')+('_fore' if fore else '_rear')
                legs.append((d,label,hip,foot,d<0))
        for _,label,hip,foot,far in sorted(legs):
            bend=-side if abs(forward)>.1 else (1 if hip[0]>center_x else -1)
            draw_leg(c,label,hip,foot,far,bend=bend,forward=forward)
    with c.part('case',key=('case',yaw,prop_form),at=center,degrees=case.angle):
        if not c.cached:
            draw_turn_case(_local(c),yaw,prop_form=prop_form)
    with c.part('lever',key=('lever',yaw),at=case.point(P(HALF_LENGTH,0,-12+12*p.lever)),
                degrees=case.angle):
        if not c.cached:
            _lever_art(_local(c),yaw)
    if not prop_form:
        draw_spirit(c,case,p,root=P(*OCCUPIED_SLOT),yaw=yaw)
        if p.lean>.75:
            # Light the lower edge of the chassis during the ram.
            with c.part('hot_bumper',key=('hot_bumper',yaw),at=center,degrees=case.angle):
                if not c.cached:
                    edge=[P(20,16*side,13),P(28,16*side,11),P(28,12*side,15),
                          P(28,-12*side,15),P(28,-16*side,11)]
                    c.line(edge,'#9d502c',5.0)
                    c.line(edge,'#eb9c4a',2.8)
                    c.line(edge[1:4],'#fce4a1',1.35)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):
    """Intact, unpossessed appliance, using the actual enemy chassis."""
    return _view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(anim,i,n):
    left=anim in MIRROR_OF
    anim=MIRROR_OF.get(anim,anim)
    if anim=='turnaround':
        assert n==len(TURN_YAWS)
        # Runtime selects a distinct mirror row on the new facing. Its first
        # pose is the old-facing idle; both turns share the same front pose.
        yaw=TURN_YAWS[n-1-i if left else i]
        return _view_frame(IDLE,0,yaw,mirrored=left)
    yaw=180-SIDE_YAW if left else SIDE_YAW
    return _view_frame(pose(anim,i,n),phase(i,n,anim in LOOPS),yaw,mirrored=left)


# The runtime uses the same parent-relative interpolation as the preview.
# Deforming cable/ghost textures can step independently of these transforms.
TRACK_PARENTS={'lever':'case','spirit_body':'case','spirit_face':'case','cord':'case','hot_bumper':'case'}
for label in ('far_rear','far_fore','near_rear','near_fore'):
    TRACK_PARENTS.update({label+'_upper':'case',label+'_lower':label+'_upper',
                          label+'_joint':label+'_upper',label+'_foot':label+'_lower'})



def target(name, title, bounds, action):
    metadata = {
        "actor": {"character_id": name, "display_name": title},
        "body": {"body_plan": "Prop", "body_kind": "Standard",
                 "mass_class": "Medium", "locomotion_hint": "Walk"},
        "actions": {"default_preset": action},
        "animation_bindings": {
            "default": {"animation": "idle", "events": []},
            "locomotion.walk": {"animation": "walk", "events": []},
            "locomotion.run": {"animation": "run", "events": []},
            "locomotion.turnaround": {"animation": "turnaround", "events": []},
            "action.melee.primary": {"animation": "attack_side", "events": []},
            "combat.hurt": {"animation": "hit", "events": []},
            "combat.death": {"animation": "death", "events": []},
        },
        "tags": ["enemy", "undead", "barrow"],
    }

    def render(out_dir: str | Path, **opts):
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True,exist_ok=True)
        transform = {}
        outputs = build_sheet(
            target=name, rows=ROWS, render_fn=_render_frame, out_dir=out_dir, frame_size=FRAME_SIZE,
            auto_crop=False, actor_metadata=metadata, sits_on_ground=True,
            body_metrics_fn=lambda w,h: body_metrics_for_box(bounds,w,h),
            animation_key_map={row:row for row,_,_ in BASE_ROWS},
            mirror_of=MIRROR_OF,
            parts=True, frame_transform_out=transform, track_parents=TRACK_PARENTS,
        )
        parts = publish_rig_flipbook(name,ROWS,_render_frame,outputs,transform,out_dir,
                                     track_parents=TRACK_PARENTS)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
                if outputs.get(k)] + list(parts.values())

    return {"render": render, "actor_metadata": metadata}


TARGETS = {
    "barrow_toaster": target(TARGET_NAME, "Haunted Toaster", BODY_BOX, "barrow_toaster_rush"),
}
