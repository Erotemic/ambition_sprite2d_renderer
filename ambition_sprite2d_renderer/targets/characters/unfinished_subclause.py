"""Clause's small construction-site instances: surveyor 4(b) and painter 4(c).

Both use one body/helmet rig and fixed, projected object-space attachments.
The surveyor carries the spec and a pencil; the painter grips one continuous
extension pole with both hands. The visor and clothing are curved surfaces,
not screen-facing decals. See ``docs/planning/game/unfinished-dimension.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import _picture_palace_kit as M
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track
from ...authoring.part_scene import PartScene
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...chargen.geometry import Loft, RingKey, View, hull, loft_region, wrap180, add3, sub3, scale3, norm3, cross3
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (144, 160)
CX, GROUND = 71.5, 149.
# Body height/feet are independent of the long pole and its roller.
BODY_BOX = (49, 56, 95, 150)
SIDE_YAW = 60.
TURN_YAWS = tuple(SIDE_YAW * (1. - i / 4.) for i in range(9))
BASE_ROWS = [('idle', 24, 100), ('talk', 16, 55), ('turnaround', len(TURN_YAWS), 40),
             ('hit', 5, 54), ('death', 12, 107)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
LOOPS = {'idle', 'talk'}

INK = '#292630'
CHASSIS, CHASSIS_LIGHT, CHASSIS_DARK = '#494451', '#716b79', '#302c37'
VISOR, VISOR_HI = '#211e2b', '#413b49'
EYE, EYE_CORE, EYE_RIM = '#ffad55', '#ffe0a3', '#8e4a31'
CREAM, CREAM_SHADE, CREAM_LIGHT = '#e8dcc6', '#b9a78e', '#fff2dc'
ORANGE, ORANGE_DARK, ORANGE_HI = '#df793d', '#a94d32', '#f8aa59'
HAT, HAT_DARK, HAT_HI = '#f1bf48', '#b88128', '#ffe49a'
VEST, VEST_DARK, BAND, BAND_DARK = '#db913b', '#ad6332', '#e5e5d9', '#a5aaa9'
PAPER, BOARD = '#f7f0db', '#946843'
SKY, SKY_HI, SKY_DARK = '#85bce2', '#b7e0f4', '#4d85b2'
STEEL, STEEL_HI = '#777a87', '#c4c7cc'

# Local y is down. All these surfaces share the same yaw and root transform.
HEAD = Loft([RingKey(-12,0,0,0), RingKey(-10,8.5,7.8,8.4),
             RingKey(-6,12,10.5,10.5), RingKey(0,12.7,11.8,11.2),
             RingKey(5,11.8,10.6,10.3), RingKey(9,8.2,7.8,7.6), RingKey(11,0,0,0)], shape_preserving=True)
HELMET = Loft([RingKey(-18,0,0,0), RingKey(-17,5.5,5.4,5.4),
               RingKey(-15,9.5,9,9), RingKey(-11,12,11.1,11.3),
               RingKey(-7,13.2,12,12.2)], shape_preserving=True)
TORSO = Loft([RingKey(-30,6.2,5.8,5.2), RingKey(-26,13,8,7.5),
              RingKey(-18,14,9,8.4), RingKey(-8,12.8,8.5,8),
              RingKey(1,10,7,7)], shape_preserving=True)
PONCHO = Loft([RingKey(-30,7.4,6.6,6.2), RingKey(-25,15.4,9.2,9.5),
               RingKey(-16,17.4,11.2,10.8), RingKey(-5,17,11.8,11.2),
               RingKey(5,16,11,10.6)], shape_preserving=True)


def _patch(c, view, loft, y0, y1, fill, margin=None, edge=None, w=1.):
    for poly in loft_region(view, loft, y0, y1, margin, step=.35):
        c.poly(poly, fill, edge, w)


def _oval_margin(a0, y0, da, dy):
    return lambda a,y: 1.-(wrap180(a-a0)/da)**2-((y-y0)/dy)**2


def _mark(c, view, loft, a0, y0, da, dy, color):
    _patch(c,view,loft,y0-dy,y0+dy,color,_oval_margin(a0,y0,da,dy))


def _head(c, view):
    _patch(c,view,HEAD,HEAD.top,HEAD.bottom,CHASSIS,edge=INK,w=1.2)
    _mark(c,view,HEAD,0,0,105,9.6,CHASSIS_LIGHT)
    _mark(c,view,HEAD,0,0,101,8.8,VISOR)
    _mark(c,view,HEAD,0,-4.4,76,1.5,VISOR_HI)
    _mark(c,view,HEAD,0,6.6,58,.6,CHASSIS_LIGHT)


def _eyes(c,view,openness):
    # Each eye has one fixed angular position. Surface clipping gives a
    # continuous partial far eye at the edge, rather than a visibility toggle.
    if openness <= .02:
        return
    for a in (-28.,28.):
        h=3.1*openness
        _mark(c,view,HEAD,a,.3,12.8,h+.6,EYE_RIM)
        _mark(c,view,HEAD,a,.3,10.2,h,EYE)
        if h>.8:
            _mark(c,view,HEAD,a-1.,-.2,5.0,h*.65,EYE_CORE)


def _ear(c,view,side):
    # A shallow cylindrical earpiece on the lateral axis.
    def ring(x,r):
        return [view.project((side*x,1.4+r*math.sin(i*math.tau/36),-2.5+r*math.cos(i*math.tau/36))) for i in range(36)]
    c.poly(hull(ring(11.2,4.7)+ring(14,4.7)),CHASSIS_DARK,INK,1.)
    if view.depth((side,0,0))>0:
        c.poly(ring(14,4.7),CREAM,INK,.9)
        c.poly(ring(14.1,3.1),CREAM_SHADE,None)
        c.poly(ring(14.2,2.2),CHASSIS,None)
        c.poly(ring(14.3,1.05),ORANGE_HI,None)


def _fins(c,view):
    # Clause's crown: a fan of blunt petals anchored behind the skull.
    # The hat covers the top roots, not the back-facing tips.
    fins=[]
    for i in range(7):
        a=math.radians(-94+188*i/6)
        radial=(math.sin(a),-.88*math.cos(a),-.48*math.cos(a))
        d=norm3((radial[0],radial[1]-.12,radial[2]-.60))
        u=norm3(cross3(d,(0,-.48,-.88)))
        root=(0.,-.7,-6.5)
        def p(s,w):return add3(root,add3(scale3(d,s),scale3(u,w)))
        length=21.8-1.3*abs(math.sin(a))
        poly=[p(7,-2.4),p(length-2,-3.1),p(length,0),p(length-2,3.1),p(7,2.4)]
        shade=[p(7,-2.4),p(13,-2.7),p(13,2.7),p(7,2.4)]
        fins.append((sum(view.depth(v) for v in poly)/len(poly),poly,shade))
    for _,poly,shade in sorted(fins):
        c.poly([view.project(p) for p in poly],ORANGE,INK,.9)
        c.poly([view.project(p) for p in shade],ORANGE_DARK,None)


def _helmet(c,view):
    # A real brim with a forward bill, plus a rib on the molded dome.
    def brim(y):
        return [view.project((14.8*math.sin(a),y,(16.4 if math.cos(a)>0 else 12.8)*math.cos(a)))
                for a in (i*math.tau/48 for i in range(48))]
    c.poly(hull(brim(-7.6)+brim(-5.8)),HAT_DARK,INK,1.)
    c.poly(brim(-7.6),HAT,INK,.75)
    _patch(c,view,HELMET,HELMET.top,HELMET.bottom,HAT,edge=INK,w=1.15)
    _patch(c,view,HELMET,-17.4,-8,HAT_HI,lambda a,y: 13.-abs(wrap180(a)))
    _patch(c,view,HELMET,-16.2,-8.2,HAT_DARK,lambda a,y: 2.2-abs(wrap180(a-39.)))
    _patch(c,view,HELMET,-16.2,-8.2,HAT_DARK,lambda a,y: 2.2-abs(wrap180(a+39.)))
    _patch(c,view,HELMET,-8.4,-7,HAT_DARK)
    # Small forward badge on the helmet, separate from the breast insignia.
    _mark(c,view,HELMET,0,-10.2,13,1.5,CREAM_LIGHT)


def _torso(c,view):
    _patch(c,view,TORSO,TORSO.top,TORSO.bottom,CHASSIS,edge=INK,w=1.2)
    def hem(a):return -4.+4.2*math.cos(math.radians(a+40.))+2.3*math.cos(math.radians(a*2.))
    def poncho(a,y):return hem(a)-y
    _patch(c,view,PONCHO,PONCHO.top,PONCHO.bottom,CREAM,poncho,INK,1.1)
    _patch(c,view,PONCHO,-24,5,CREAM_SHADE,lambda a,y:min(poncho(a,y),abs(wrap180(a))-92.))
    _patch(c,view,PONCHO,-13,5,ORANGE,lambda a,y:min(poncho(a,y),2.4-poncho(a,y)))
    # Safety vest, with an open center and real reflective stripes wrapping
    # around the chest. The underlying cream poncho remains recognizable.
    def vest(a,y):
        a=abs(wrap180(a)); v=min(y+26.,-8.-y,poncho(0,y)+5.)
        # Narrow open front, generous armholes, continuous back panel.
        if a<90:
            return min(v,a-9.-max(0.,(-y-18.))*.7,80.-a+max(0.,y+20.)*2.)
        return min(v,a-80.+max(0.,y+20.)*2.)
    _patch(c,view,PONCHO,-26,-8,VEST_DARK,vest,INK,.75)
    _patch(c,view,PONCHO,-25,-9,VEST,lambda a,y:vest(a,y)-.9)
    _patch(c,view,PONCHO,-23,-9,BAND_DARK,lambda a,y:min(vest(a,y),2.1-abs(y+13.5)))
    _patch(c,view,PONCHO,-23,-9,BAND,lambda a,y:min(vest(a,y)-.7,1.1-abs(y+13.7)))
    for a0 in (-38.,38.):
        _patch(c,view,PONCHO,-25,-15,BAND,lambda a,y:min(vest(a,y)-.6,5.5-abs(wrap180(a-a0))))
    # Clause's starburst on the left breast. It turns with the vest.
    def star(a,y):
        u=wrap180(a-20.)/14.; v=(y+19.2)/3.4
        r=math.hypot(u,v); ang=math.atan2(v,u)
        return .38+.62*abs(math.cos(3*ang))**5-r
    _patch(c,view,PONCHO,-23,-15,ORANGE_DARK,star)


@dataclass(frozen=True)
class Pose:
    bob: float=0.
    tilt: float=0.
    head_tilt: float=0.
    eye: float=1.
    gesture: float=0.
    sit: float=0.
    weight: float=0.
    lean: float=0.
    gaze_yaw: float=0.
    gaze_pitch: float=0.
    board_angle: float=0.
    write: float=0.
    point: float=0.
    pole_angle: float=0.
    grip_slide: float=0.


def pose(row,i,n,tool):
    t=phase(i,n,row in LOOPS); cyc=math.tau*t
    def k(*keys):return track(t,keys)
    if row=='idle':
        blink=k((0,1),(.73,1),(.79,.08),(.85,1),(1,1))
        if tool=='clipboard':
            # Read, write two short strokes, then look back up. The wrist
            # leads the pencil; the other arm supports the tilted board.
            read=k((0,0),(.13,1),(.64,1),(.83,0),(1,0))
            stroke=k((0,0),(.19,0),(.32,1),(.40,0),(.55,1),(.65,0),(1,0))
            return Pose(bob=.6*read,tilt=4.5*read,head_tilt=5.*read,eye=blink,
                        weight=1.4*read,lean=1.3*read,gaze_yaw=-8.*read,
                        gaze_pitch=13.*read,board_angle=11.*read,write=stroke,
                        point=.22*(1.-read))
        adjust=k((0,0),(.18,0),(.42,1),(.66,1),(.91,0),(1,0))
        return Pose(bob=1.5*adjust,tilt=-3.5*adjust,head_tilt=-3.*adjust,
                    eye=blink,weight=-2.2*adjust,lean=-1.6*adjust,
                    gaze_yaw=9.*adjust,gaze_pitch=-8.*adjust,
                    gesture=adjust,pole_angle=19.*adjust,grip_slide=4.*adjust)
    if row=='talk':
        g=k((0,0),(.15,1),(.36,.5),(.54,.9),(.80,0),(1,0))
        nod=k((0,0),(.20,0),(.38,1),(.60,0),(1,0))
        if tool=='clipboard':
            return Pose(bob=1.2*nod,tilt=-5.*g,head_tilt=6.*nod,eye=1.-.18*nod,
                        gesture=g,weight=-1.8*g,lean=-1.2*g,gaze_yaw=5.*g,
                        gaze_pitch=8.*nod,board_angle=-12.*g,point=g)
        return Pose(bob=1.4*nod,tilt=5.*g,head_tilt=5.*nod,eye=1.-.18*nod,
                    gesture=g,weight=2.1*g,lean=1.5*g,gaze_yaw=-7.*g,
                    gaze_pitch=6.*nod,pole_angle=-17.*g,grip_slide=-2.5*g)
    if row=='hit':
        recoil=k((0,0),(.25,1),(1,0))
        return Pose(bob=2.5*recoil,tilt=-15*recoil,head_tilt=9*recoil,
                    eye=1.-.85*recoil,gesture=-.6*recoil,weight=-1.8*recoil,
                    lean=-4.*recoil,board_angle=-16.*recoil,point=.5*recoil,
                    pole_angle=22.*recoil,grip_slide=2.*recoil)
    if row=='death':
        slump=k((0,0),(.42,.55),(.8,1),(1,1))
        return Pose(tilt=24*slump,head_tilt=15*slump,eye=max(0.,1.-1.6*t),
                    gesture=-.8*slump,sit=slump,weight=2.5*slump,lean=-3.5*slump,
                    gaze_pitch=10*slump,board_angle=22*slump,pole_angle=6*slump)
    return Pose()


def _dot(a,b):return sum(x*y for x,y in zip(a,b))


def _chain(root,target,lengths,pole):
    """Orient the shared planar IK solver using a preferred 3D bend axis.

    Knees bend forward, elbows outward and down, independent of the direction
    the camera faces or the sign of a small hand displacement.
    """
    delta=sub3(target,root); distance=math.sqrt(_dot(delta,delta))
    along=norm3(delta)
    across=norm3(sub3(pole,scale3(along,_dot(pole,along))))
    joint,tip=two_bone_ik_points((0.,0.),(0.,distance),*lengths,bend=1.,
                                fold_margin=.4,extension_margin=.45)
    def p(q):return add3(root,add3(scale3(across,q[0]),scale3(along,q[1])))
    return p(joint),p(tip)


def _segment(c,name,a,b,r,fill):
    dx,dy=sub(b,a); length=max(1.,round(math.hypot(dx,dy)*2)/2)
    angle=math.degrees(math.atan2(dy,dx)); inset=min(2.,length*.22)
    with c.part(name,at=a,degrees=angle,key=('segment',name,length,r,fill)):
        c.poly([(-.6,-r*.75),(inset,-r),(length-inset,-r*.87),(length+.5,-r*.62),
                (length+.5,r*.62),(length-inset,r*.87),(inset,r),(-.6,r*.75)],fill,INK,.9)
        c.line([(inset,-r*.56),(length-inset,-r*.48)],CHASSIS_LIGHT,.8)
        if length>5.:
            c.poly([(length-2.8,-r*.87),(length-1.,-r*.72),(length-1.,r*.72),
                    (length-2.8,r*.87)],CHASSIS_DARK,None)
            c.line([(length-2.8,-r*.7),(length-2.8,r*.7)],CHASSIS_LIGHT,.6)


def _joint(c,name,p,r):
    with c.part(name,at=p,key=('joint',r)):
        c.disk((0,0),r,CHASSIS_DARK,INK,.9)
        c.disk((0,0),r*.61,CHASSIS_LIGHT,None)
        c.disk((0,0),r*.25,CHASSIS_DARK,None)


def _boot(c,view):
    def shape(profile):
        return hull(view.project((s*w,y,z)) for y,z,w in profile for s in (-1,1))
    c.poly(shape([(-5,-3.5,4),(-5,3,4),(-2,8,4.5),(2,9,4.8),(4,8,4.8),(4,-4.5,4.5)]),CREAM,INK,1.1)
    c.poly(shape([(2,-4.5,4.5),(2,9,4.8),(4,8,4.8),(4,-4.5,4.5)]),CHASSIS_DARK,INK,.6)
    c.poly(shape([(-4.2,-2.8,3.6),(-4.2,2.8,3.6),(-1.7,7.2,4),(-.5,7.2,4),(-.5,-3,3.8)]),CREAM_LIGHT,None)
    c.line([view.project((-3.7,-2.1,3.8)),view.project((3.7,-2.1,3.8))],CREAM_SHADE,.9)


BOARD_U=norm3((.36,0.,-.94))
BOARD_NORMAL=norm3((-.94,0.,-.36))

def _board_point(x,y,z=0.,angle=0.):
    # Pitch about the board's own horizontal axis, preserving its dimensions.
    yy,zz=rot((y,z+.35*y),angle)
    return add3(add3(scale3(BOARD_U,x),(0.,yy,0.)),scale3(BOARD_NORMAL,zz))

def _clipboard(c,view,angle):
    # The board is fixed to the palm at its lower edge. It is a rigid object
    # with thickness, a metal clip, and ruled specification marks.
    def p(x,y,z=0):return view.project(_board_point(x,y,z,angle))
    def rect(x0,y0,x1,y1,z,fill,edge=None,w=.7):
        c.poly([p(x0,y0,z),p(x1,y0,z),p(x1,y1,z),p(x0,y1,z)],fill,edge,w)
    front=view.depth(BOARD_NORMAL)>0.
    c.poly(hull(p(x,y,z) for x in (-9,9) for y in (-20,3) for z in (-1.3,0)),CHASSIS_DARK,INK,1.)
    rect(-9,-20,9,3,0 if front else -1.3,BOARD,INK,1.)
    if front:
        rect(-7.5,-18,7.5,1,.25,PAPER,None)
        rect(-3.8,-21,3.8,-17.2,1.2,STEEL,INK,.8)
        rect(-2.5,-20.2,2.5,-18.6,1.4,STEEL_HI,None)
        for y in (-13,-9,-5):
            c.line([p(-5.4,y,.6),p(5.1,y,.6)],'#777883',.75)
        c.line([p(-5.6,-1,.6),p(-4.1,.1,.6),p(-2.1,-2.2,.6)],'#58816e',.9)


def _pencil(c,view,axis):
    # The pencil is gripped at its middle, not attached to the board.
    a=view.project(scale3(axis,-4.5)); b=view.project(scale3(axis,6.0)); tip=view.project(scale3(axis,8.2))
    c.line([a,b],INK,2.7);c.line([a,b],HAT_HI,1.65)
    c.line([b,tip],CREAM_SHADE,1.3);c.disk(tip,.65,INK,None)


def _roller_shaft(c,projected_scale):
    """Rigid pole along the local x axis, pivoted at the lower grip."""
    def p(s):return (s*projected_scale,0.)
    c.line([p(-9),p(60)],INK,3.3)
    c.line([p(-9),p(60)],STEEL,2.2)
    c.line([p(-7),p(13)],CHASSIS_DARK,3.7)
    c.line([(p(14)[0],-.5),(p(58)[0],-.5)],STEEL_HI,.8)


def _roller_head(c,view,axis):
    """Bent steel bracket and wet cylinder, pivoted at the pole tip."""
    top=(0.,0.,0.)
    # The axle is horizontal in the body frame, so the cylinder is
    # equally readable in the two canonical three-quarter facings.
    axle=norm3(sub3((1.,0.,0.),scale3(axis,axis[0])))
    center=scale3(axis,7.)
    end=add3(center,scale3(axle,-12.8))
    elbow=add3(end,scale3(axis,-5.))
    c.line([view.project(top),view.project(elbow),view.project(end)],INK,2.7)
    c.line([view.project(top),view.project(elbow),view.project(end)],STEEL_HI,1.6)
    v=scale3(axis,-1.); w=norm3(cross3(axle,v))
    def ring(s,r):
        return [view.project(add3(add3(center,scale3(axle,s)),add3(scale3(v,r*math.sin(a)),scale3(w,r*math.cos(a)))))
                for a in (i*math.tau/32 for i in range(32))]
    c.poly(hull(ring(-10.5,4.3)+ring(10.5,4.3)),SKY,INK,1.)
    c.poly(hull(ring(-9.5,3.8)+ring(9.5,3.8)),SKY,None)
    # The light stripe and lower paint buildup follow the cylinder.
    for y,color,width in [(-2.6,SKY_HI,1.5),(2.9,SKY_DARK,1.1)]:
        c.line([view.project(add3(add3(center,scale3(axle,s)),scale3(v,y))) for s in (-9,9)],color,width)
    near=10.5 if view.depth(axle)>0 else -10.5
    c.poly(ring(near,4.3),SKY_DARK,INK,.65)
    c.poly(ring(near+.05*math.copysign(1,near),2.9),SKY_HI,None)
    c.poly(ring(near+.1*math.copysign(1,near),1.2),STEEL,None)
    # A bead of wet sky hangs from the roller, not from empty space.
    bead=view.project(add3(add3(center,scale3(axle,5.2)),scale3(v,4.4)))
    c.oval((bead[0],bead[1]+1.2),1.1,2.1,SKY,None)


TRACK_PARENTS={'head':'torso','helmet':'head','fins':'head','eyes':'head',
               'ear_right':'head','ear_left':'head','neck':'torso'}
for label in ('right','left'):
    TRACK_PARENTS.update({label+'_upper_arm':'torso',label+'_elbow':label+'_upper_arm',
        label+'_forearm':label+'_upper_arm',label+'_hand':label+'_forearm',
        label+'_shin':label+'_thigh',label+'_knee':label+'_thigh',label+'_boot':label+'_shin'})


def _frame(tool):
    name='unfinished_subclause_'+('surveyor' if tool=='clipboard' else 'painter')
    module=SimpleNamespace(TARGET_NAME=name,FRAME_SIZE=FRAME_SIZE,GROUND=GROUND)
    def render_frame(row,i,n):
        left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
        yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (-SIDE_YAW if left else SIDE_YAW)
        view=View('subclause',yaw,'Subclause',pitch=0.)
        q=pose(row,i,n,tool)
        tilt=q.tilt*math.sin(math.radians(yaw))
        shift=(q.weight,0.,q.lean)
        root=add((CX,119.+q.bob+15.*q.sit),view.project(shift))
        def P(p):return add(root,rot(view.project(p),tilt))
        def L(p):return add(root,view.project(p))
        c=PartScene(module,subpixel=True)
        yaw_key=round(yaw,3)
        def draw_leg(side):
            label='left' if side>0 else 'right'
            hip=(side*6.5,0.,0.)
            # Both feet are world-space anchors; shifting the pelvis does
            # not slide them. Stagger the stance in depth for readable knees.
            goal=sub3((side*8.,GROUND-4.5-root[1],2.5-side*2.),shift)
            knee,ankle=_chain(hip,goal,(13.4,13.4),(side*.15,0.,1.))
            a,b,d=map(L,(hip,knee,ankle))
            _segment(c,label+'_thigh',a,b,3.7,CHASSIS)
            _joint(c,label+'_knee',b,3.2)
            _segment(c,label+'_shin',b,d,3.3,CHASSIS)
            with c.part(label+'_boot',at=d,key=('boot',yaw_key)):_boot(c,view)
        # Solve the supporting hand first. The other hand's target is
        # defined relative to the actual held object, not an unrelated pose.
        arms={}
        def solve(side,target):
            shoulder=(side*12.8,-25.5,0.)
            elbow,hand=_chain(shoulder,target,(13.5,14.),(side*.95,1.,-.55))
            arms[side]=(shoulder,elbow,hand)
            return hand
        if tool=='clipboard':
            left_hand=solve(1,(4.+1.5*q.gesture,-9.-3*q.gesture-1.5*q.write,16.+2*q.gesture))
            mark=add3(left_hand,_board_point(-3.+5*q.write,-9.-2*q.write,.8,q.board_angle))
            # During writing the tip is exactly at the paper; on a gesture
            # it lifts and points out beyond the edge of the board.
            writing_axis=norm3((.83,-.18,.53))
            pointing_axis=norm3((.12,-.74,.66))
            pencil_axis=norm3(add3(scale3(writing_axis,1.-q.point),scale3(pointing_axis,q.point)))
            writing_hand=sub3(mark,scale3(writing_axis,8.2))
            # Raise the pencil beside the spec in an explanatory gesture;
            # do not merely wiggle it in the same spot over the paper.
            raised_hand=(-11.,-31.,23.)
            target=add3(scale3(writing_hand,1.-q.point),scale3(raised_hand,q.point))
            right=solve(-1,target)
        else:
            axis=norm3((-.16,-1.,.37))
            y,z=rot((axis[1],axis[2]),q.pole_angle)
            axis=norm3((axis[0],y,z))
            left_hand=solve(1,(1.+2.*q.gesture,-11.-2.*q.gesture,14.+q.gesture))
            right=solve(-1,add3(left_hand,scale3(axis,10.5+q.grip_slide)))
        def draw_arm(side):
            label='left' if side>0 else 'right'
            a,b,d=map(P,arms[side])
            _joint(c,label+'_shoulder',a,3.7)
            _segment(c,label+'_upper_arm',a,b,3.2,CHASSIS)
            _joint(c,label+'_elbow',b,2.8)
            _segment(c,label+'_forearm',b,d,2.7,CHASSIS)
        sides=sorted((-1,1),key=lambda s:view.depth((s,0,0)))
        for side in sides:draw_leg(side)
        draw_arm(sides[0])
        with c.part('torso',at=root,degrees=tilt,key=('torso',yaw_key)):_torso(c,view)
        with c.part('neck',at=P((0,-32,0)),degrees=tilt,key=('neck',)):
            c.oval((0,0),5.5,4.8,CHASSIS_DARK,INK,1.)
            c.line([(-3,-1),(3,-1)],CHASSIS_LIGHT,1.)
        head_at=P((0,-43.5,0)); head_deg=tilt+q.head_tilt*math.sin(math.radians(yaw))
        # Small projected head flipbooks, with independent interpolated pivot/roll.
        head_view=View('subclause_head',yaw+round(q.gaze_yaw/3.)*3.,'Head',
                       pitch=round(q.gaze_pitch/3.)*3.)
        head_key=(round(head_view.yaw,4),round(head_view.pitch,4))
        head_sides=sorted((-1,1),key=lambda side:head_view.depth((side,0,0)))
        with c.part('fins',at=head_at,degrees=head_deg,key=('fins',head_key)):_fins(c,head_view)
        def draw_ear(side):
            label='left' if side>0 else 'right'
            with c.part('ear_'+label,at=head_at,degrees=head_deg,key=('ear',side,head_key)):_ear(c,head_view,side)
        draw_ear(head_sides[0])
        with c.part('head',at=head_at,degrees=head_deg,key=('head',head_key)):_head(c,head_view)
        with c.part('eyes',at=head_at,degrees=head_deg,key=('eyes',head_key,round(q.eye,3))):_eyes(c,head_view,q.eye)
        draw_ear(head_sides[1])
        with c.part('helmet',at=head_at,degrees=head_deg,key=('helmet',head_key)):_helmet(c,head_view)
        draw_arm(sides[1])
        right,left_hand=arms[-1][-1],arms[1][-1]
        if tool=='clipboard':
            with c.part('clipboard',at=P(left_hand),degrees=tilt,key=('clipboard',yaw_key,round(q.board_angle,4))):_clipboard(c,view,q.board_angle)
            with c.part('pencil',at=P(right),degrees=tilt,key=('pencil',yaw_key,pencil_axis)):_pencil(c,view,pencil_axis)
        else:
            # Use the solved hand positions, not independently animated tool
            # offsets. Both grips remain on this exact line.
            axis=norm3(sub3(right,left_hand))
            dx,dy=view.project(axis)
            projected_scale=round(math.hypot(dx,dy),3)
            shaft_angle=tilt+math.degrees(math.atan2(dy,dx))
            with c.part('roller_shaft',at=P(left_hand),degrees=shaft_angle,key=('roller_shaft',projected_scale)):
                _roller_shaft(c,projected_scale)
            with c.part('roller_head',at=P(add3(left_hand,scale3(axis,60))),degrees=tilt,key=('roller_head',yaw_key,axis)):
                _roller_head(c,view,axis)
        for side in sides:
            label='left' if side>0 else 'right'
            # Grip direction is defined by the held object. The cuff and
            # knuckle contours rotate with the wrist, rather than with torso.
            grip=axis if tool=='roller' else (pencil_axis if side<0 else BOARD_U)
            gx,gy=view.project(grip)
            wrist=tilt+math.degrees(math.atan2(gy,gx))
            with c.part(label+'_hand',at=P(arms[side][-1]),degrees=wrist,key=('grip',)):
                c.oval((0,0),3.3,3.5,CHASSIS,INK,.9)
                c.oval((-1.4,-1.9),1.9,1.6,CHASSIS_LIGHT,INK,.6)
                for x in (-.8,.8):
                    c.line([(x,-1.2),(x+.2,1.7)],CHASSIS_DARK,.65)
        return c.finish(ground_lock=True)
    return render_frame


def _target(name,character_id,display_name,tool,description):
    metadata=M.machine_metadata(character_id,display_name,'Biped','Small',['agent','subclause','hard_hat',tool],description,walks=False)
    metadata['tags']=['townsfolk','unfinished','peaceful','agent']
    metadata['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
    frame=_frame(tool)
    parents=dict(TRACK_PARENTS)
    for side in ('left','right'):parents[side+'_shoulder']='torso'
    parents.update({'clipboard':'left_hand','pencil':'right_hand'} if tool=='clipboard' else {'roller_shaft':'left_hand','roller_head':'roller_shaft'})
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    def render(out_dir: str|Path,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        outputs=build_sheet(target=name,rows=ROWS,render_fn=frame,out_dir=out_dir,frame_size=FRAME_SIZE,
            auto_crop=False,actor_metadata=metadata,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
            pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
            parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=tweens)
        parts=publish_rig_flipbook(name,ROWS,frame,outputs,transform,out_dir,track_parents=parents,tween_rows=tweens)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':metadata}


TARGETS={
    'unfinished_subclause_surveyor':_target('unfinished_subclause_surveyor','npc_unfinished_subclause_surveyor','Subclause 4(b)','clipboard',
        'A small instance of Clause in a yellow hard hat and reflective work vest over a cream poncho. The surveyor carries the specification on a clipboard and a pencil.'),
    'unfinished_subclause_painter':_target('unfinished_subclause_painter','npc_unfinished_subclause_painter','Subclause 4(c)','roller',
        'A small instance of Clause in a yellow hard hat and reflective work vest over a cream poncho. The painter holds a long extension pole with a roller wet with sky.'),
}
