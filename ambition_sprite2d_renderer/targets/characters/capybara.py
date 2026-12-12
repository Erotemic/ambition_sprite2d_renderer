"""Capybara with articulated caviid anatomy and a four-beat walk.

Reuse the rat family's limb painter and the quadruped joint solver. The
capybara has its own skull, barrel-shaped torso, short ears and webbed feet.
It does not have the rat's long tail, large pinnae or bounding gait.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, frame_phase, rotate_point as rot, smooth_track
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment
from ._quadruped_contours import articulated
from . import _art_cast_kit as K

TARGET_NAME = 'capybara'
FRAME_SIZE = (288, 184)
GROUND = 165.
ROOT = (125., 108.)
BODY_BOX = (58, 50, 221, 165)
HEADBUTT_FRAMES = 18
HEADBUTT_CONTACT = (7, 8)
ROWS = [('attack_side', HEADBUTT_FRAMES, 80) if row == 'attack_side' else (row, count, ms)
        for row, count, ms in K.ENEMY_ROWS if row != 'windup']
ROWS += [('turnaround', 5, 75), ('swim', 12, 95)]
LOOPS = K.LOOPS | {'swim'}
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
WALK = Gait(23., .72, 6.5, swing='cosine')
CHARGE = Gait(34., .58, 9., swing='cosine')
# A four-beat lateral sequence. Each foot lifts after the other foot on
# the same side. The long support phase keeps two or more feet down.
PHASES = {'near_hind': 0., 'near_fore': .75,
          'far_hind': .5, 'far_fore': .25}
# The side chains are the longitudinal anatomical lengths. The turnaround
# has its own projected lengths, not a widened copy of the side pose.
LENGTHS = {True: (23., 23.), False: (24., 23.)}


def leg_lengths(spec, view):
    _, _, _, _, fore, near = spec
    if view=='front':
        return (20., 20.) if fore else (14., 14.)
    elif view=='quarter':
        return (20., 21.) if near else (17., 17.)
    else:
        return LENGTHS[fore]

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Capybara', 'Quadruped', 'Standard', 'Medium', 'Walk',
    ['rodent', 'capybara', 'charge', 'headbutt'],
    'A heavy South American caviid with coarse brown hair, a blunt muzzle, '
    'small high ears and eyes, webbed toes and no visible tail. It walks, '
    'swims and lowers its head for a short defensive charge.')
ACTOR_METADATA['tags'] = ['enemy', 'history', 'amazonia', 'brazil']
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {
    'animation': 'turnaround', 'events': []}

INK = '#49352c'
FAR_INK = '#594138'
FUR = '#a88055'
LIGHT = '#c39c6c'
LIT = '#d2b184'
DARK = '#886344'
DEEP = '#70503b'
BELLY = '#b49a74'
FAR = '#886748'
FAR_LIGHT = '#a38763'
SKIN = '#685044'
SKIN_LIGHT = '#9c7d65'
NOSE = '#58463b'
NAIL = '#494039'
EYE = '#2d2925'


def shape(c, pts, col, edge=None, width=1.6):
    c.poly(catmull_rom_path(pts, steps=9), col, edge, width)


def line(c, pts, col, width=1.1):
    c.line(catmull_rom_path(pts, closed=False, steps=7), col, width)


@dataclass(frozen=True)
class Pose:
    root: tuple[float, float] = ROOT
    pitch: float = 0.
    nod: float = 0.
    neck_reach: float = 0.
    chew: int = 0
    ear: float = 0.
    eye: str = 'open'
    gait: Gait | None = None
    phase: float = 0.
    fold: float = 0.
    swim: float = 0.
    opacity: float = 1.
    alarm: bool = False
    impact: bool = False


def pose(anim, i, n):
    t = frame_phase(i, n, anim in LOOPS)
    a = math.tau*t
    if anim == 'idle':
        return Pose(root=(ROOT[0],ROOT[1]+.75*math.sin(a)),
                    nod=1.7*math.sin(a+.5), chew=int(math.sin(2*a)>.2),
                    ear=5*math.sin(a+.9), eye='shut' if i==4 else 'open')
    elif anim == 'walk':
        return Pose(root=(ROOT[0],ROOT[1]-1.2*abs(math.sin(2*a))),
                    pitch=1.6*math.sin(a), nod=2*math.sin(2*a+.4),
                    ear=4*math.sin(2*a), gait=WALK, phase=t)
    elif anim == 'notice':
        k=math.sin(math.pi*min(1.,t*1.3))
        return Pose(root=(ROOT[0],ROOT[1]-1.6*k),pitch=-2*k,nod=-13*k,
                    ear=-16*k, eye='wide',alarm=True)
    elif anim == 'attack_side':
        brace = smooth_track(i, [(0, 0), (3, 1), (5, 1), (7, 0)])
        drive = smooth_track(i, [(5, 0), (7, 1), (8, .92), (11, 0)])
        return Pose(root=(ROOT[0]-5*brace+11*drive, ROOT[1]+4*brace),
                    pitch=5*brace+3*drive, nod=18*brace+4*drive,
                    neck_reach=-3*brace+8*drive, eye='narrow' if i < 12 else 'open',
                    ear=12*brace+8*drive, gait=CHARGE if 5 <= i <= 8 else None,
                    phase=(i-5)*.22, impact=i in HEADBUTT_CONTACT)
    elif anim == 'hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        return Pose(root=(ROOT[0]-7*k,ROOT[1]+2*k),pitch=-6*k,nod=-12*k,
                    ear=13*k,eye='shut')
    elif anim == 'death':
        fold=smooth_track(t,[(0,0),(.2,.26),(.62,1),(1,1)])
        return Pose(root=(ROOT[0]-3*fold,ROOT[1]+25*fold),pitch=6*fold,
                    nod=18*fold,neck_reach=3*fold,ear=15*fold,fold=fold,
                    eye='shut' if t>.25 else 'open',opacity=1-max(0.,t-.7)/.3)
    elif anim == 'swim':
        return Pose(root=(ROOT[0],ROOT[1]+5+.9*math.sin(a)),
                    pitch=-5,nod=-4,ear=-4,swim=1.,phase=t)
    elif anim == 'turnaround':
        return Pose()
    else:
        raise ValueError(anim)


def body_point(p, pt):
    return add(p.root, rot(pt,p.pitch))


def limb_specs(view):
    # The coordinates are root, resting foot x and depth offset. Do not
    # mirror the side-view leg layout to make the frontal stance.
    if view=='side':
        return [('far_hind',(-39,8),-49,-7,False,False),
                ('far_fore',(35,9),43,-6,True,False),
                ('near_hind',(-42,9),-37,0,False,True),
                ('near_fore',(40,9),44,0,True,True)]
    elif view=='quarter':
        return [('far_hind',(-36,4),-44,-12,False,False),
                ('far_fore',(40,8),45,-7,True,False),
                ('near_hind',(-33,5),-31,-2,False,True),
                ('near_fore',(16,8),20,0,True,True)]
    else:
        return [('far_hind',(-27,10),-30,-10,False,False),
                ('near_hind',(27,10),30,-10,False,True),
                ('far_fore',(-19,7),-22,0,True,False),
                ('near_fore',(19,7),22,0,True,True)]


def leg_geometry(p, spec, view='side'):
    name, local, x, depth, fore, near=spec
    top=body_point(p,local)
    lift=0.
    angle=0.
    if p.gait:
        step,lift=p.gait.foot_offset(p.phase,PHASES[name])
        x+=step
        angle=lift*.7
    if p.fold:
        x+=p.fold*(23 if fore else 24)
        angle=-12*p.fold
    if p.swim:
        phase=(p.phase+PHASES[name])*math.tau
        x+=20*math.cos(phase)
        lift=3+7*(1+math.sin(phase))
        angle=20*math.cos(phase)
    # The foot positions do not follow small body bobs or rotations.
    target=(p.root[0]+x,GROUND-6+depth-lift)
    distal=(3.,5.) if view!='front' else (0.,5.)
    bend=(-1 if fore else 1) if view!='front' else (-1 if x<0 else 1)
    knee,ankle,foot=articulated(top,target,leg_lengths(spec,view),distal,bend,angle)
    return top,knee,ankle,foot,angle,target


def paw(c,name,at,angle,fore,near,view):
    # Caviids have four forefoot digits and three hindfoot digits. Paint
    # the web between the short toes, not long rat-like fingers.
    col,edge=(SKIN,INK) if near or view=='front' else (DEEP,FAR_INK)
    count=4 if fore else 3
    with c.part(name,at=at,degrees=angle,key=('paw',fore,near,view),parent=name.replace('_paw','_wrist')):
        if view=='front':
            shape(c,[(-8,-4),(-5,-7),(5,-7),(8,-4),(10,2),(8,5),(-8,5),(-10,2)],col,edge,1.5)
            for j in range(count):
                x=(j-(count-1)/2)*5.
                c.oval((x,3.),3.1,2.7,col,edge,.7)
                c.oval((x,4.8),1.8,1.6,NAIL,None)
        else:
            shape(c,[(-5,-5),(2,-5),(7,-2),(13,0),(14,3),(8,5),(-3,5),(-7,2)],col,edge,1.5)
            for j in range(count):
                x=3+j*2.8
                y=1.5+(j/(count-1))*1.4
                line(c,[(x-1,y-2),(x,y),(x+1.5,y+1)],SKIN_LIGHT,.9)
                c.oval((x+1.7,y+1.5),1.7,1.3,NAIL,None,angle=-15)
        line(c,[(-4,-2),(1,-3),(5,-1)],SKIN_LIGHT,1.)


def draw_leg(c,p,spec,view):
    name,_,_,_,fore,near=spec
    top,knee,ankle,foot,angle,_=leg_geometry(p,spec,view)
    col,light,edge=(FUR,LIGHT,INK) if near or view=='front' else (FAR,FAR_LIGHT,FAR_INK)
    ra,rb,rc=(10.5,6.8,4.5) if fore else (15.5,9.0,4.9)
    if not near and view!='front':
        ra,rb,rc=ra*.86,rb*.86,rc*.86
    # Use the same continuous joint overlap and longitudinal raster scale
    # as the giant/plague rat family. The radii and pose belong to this animal.
    paw(c,name+'_paw',foot,angle,fore,near,view)
    limb_segment(c,name+'_wrist',ankle,foot,rc,rc*.78,SKIN,SKIN_LIGHT,edge,parent=name+'_lower')
    limb_segment(c,name+'_lower',knee,ankle,rb,rc,col,light,edge,parent=name+'_upper')
    limb_segment(c,name+'_upper',top,knee,ra,rb,col,light,edge,parent='torso')


def fur_marks(c, marks, col=DARK):
    for i,(x,y) in enumerate(marks):
        line(c,[(x,y),(x-2.5,y+1.5),(x-4.7,y+3.4)],col,.70+(i%3)*.13)


def torso(c,p,view):
    with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
        if view=='side':
            outer=[(-65,-8),(-62,-28),(-45,-39),(-22,-44),(4,-42),
                   (25,-35),(44,-26),(51,-9),(47,15),(32,29),
                   (8,35),(-19,34),(-43,27),(-60,15)]
            top=[(-57,-22),(-43,-34),(-20,-39),(5,-37),(28,-30),(40,-22),
                 (22,-23),(0,-27),(-22,-27),(-44,-20)]
            shade=[(-62,2),(-47,11),(-22,20),(5,21),(30,17),(47,7),
                   (43,21),(30,29),(6,34),(-19,33),(-45,25),(-57,14)]
            belly=[(-48,20),(-24,27),(1,28),(22,25),(32,23),(29,29),(5,33),(-22,32),(-39,27)]
            marks=[(-46,-15),(-31,-24),(-19,-18),(-2,-25),(14,-19),(29,-10),
                   (-44,0),(-29,-3),(-15,6),(2,-5),(21,4),(-35,14),(-10,18),(10,15)]
        elif view=='quarter':
            outer=[(-57,-9),(-52,-30),(-33,-42),(-10,-43),(15,-35),(34,-24),
                   (43,-4),(43,16),(30,29),(3,35),(-25,30),(-45,20)]
            top=[(-50,-24),(-33,-36),(-11,-39),(12,-32),(28,-23),(9,-24),(-11,-28),(-30,-28)]
            shade=[(-53,3),(-37,13),(-12,22),(14,19),(38,9),(40,21),(25,29),(0,34),(-23,29),(-45,19)]
            belly=[(-38,21),(-18,28),(7,28),(29,23),(23,29),(0,33),(-21,28)]
            marks=[(-42,-16),(-28,-23),(-11,-23),(6,-15),(23,-8),(-37,2),(-22,5),(-6,7),(8,12),(-27,18)]
        else:
            outer=[(-41,-7),(-37,-28),(-24,-39),(0,-42),(24,-39),(37,-28),(41,-7),
                   (36,17),(23,29),(0,33),(-23,29),(-36,17)]
            top=[(-32,-22),(-18,-34),(0,-36),(18,-34),(32,-22),(16,-24),(0,-26),(-16,-24)]
            shade=[(-38,3),(-26,15),(0,19),(26,15),(38,3),(34,21),(22,28),(0,32),(-22,28),(-34,21)]
            belly=[(-22,21),(0,24),(22,21),(18,28),(0,31),(-18,28)]
            marks=[(-30,-8),(-24,-19),(-17,-5),(24,-19),(30,-8),(17,-5),(-23,11),(23,11)]
        shape(c,outer,FUR,INK,2.2)
        shape(c,top,LIGHT)
        shape(c,shade,DARK)
        shape(c,belly,BELLY)
        # Short coarse hairs follow the flank. The outer contour remains
        # readable at small sprite sizes; there are no heavy fur stripes.
        fur_marks(c,marks)
        fur_marks(c,[(x+4,y+6) for x,y in marks if y<15],DARK)
        if view!='front':
            fur_marks(c,[(-50,-23),(-33,-32),(-14,-34),(3,-32),(18,-25)],LIT)


def head_position(p,view):
    if view=='side':
        offset=(43+p.neck_reach,-20+10*p.fold)
    elif view=='quarter':
        offset=(23,-22)
    else:
        offset=(0,-24)
    return body_point(p,offset)


def muzzle_point(p, point):
    return add(head_position(p, 'side'), rot(point, p.pitch+p.nod))


def headbutt_hitbox():
    muzzle = [(19, -12), (43, -17), (50, -10), (50, 8), (45, 16), (21, 18)]
    frames = [{'poly': []} for _ in range(HEADBUTT_FRAMES)]
    for i in HEADBUTT_CONTACT:
        p = pose('attack_side', i, HEADBUTT_FRAMES)
        frames[i]['poly'] = [muzzle_point(p, point) for point in muzzle]
    xs, ys = zip(*(point for frame in frames for point in frame['poly']))
    return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                      (max(xs), max(ys)), (min(xs), max(ys))]}


def ears(c,head_at,angle,view,near,ear):
    if view=='side':
        at=(-12,-27) if near else (-5,-30)
        width=6.7 if near else 4.8
        height=9.3 if near else 6.6
    elif view=='quarter':
        at=(-18,-29) if near else (17,-32)
        width=8.2 if near else 6.2
        height=9.5 if near else 7.6
    else:
        at=(24,-27) if near else (-24,-27)
        width,height=8.,9.5
    loc=add(head_at,rot(at,angle))
    d=angle+ear*(1 if near else .65)
    with c.part(('near' if near else 'far')+'_ear',at=loc,degrees=d,
                key=('ear',view,near),parent='head'):
        shape(c,[(-width,3),(-width,-4),(-3,-height),(2,-height),
                 (width,-5),(width-1,1),(2,6),(-4,6)],FUR if near else FAR,INK,1.5)
        shape(c,[(-4,2),(-4,-4),(-1,-7),(2,-6),(4,-2),(2,4)],SKIN)
        line(c,[(-3,-4),(0,-6),(3,-4)],SKIN_LIGHT,1.)


def draw_head(c,p,view):
    at=head_position(p,view)
    angle=p.pitch+p.nod
    ears(c,at,angle,view,False,p.ear)
    if view=='front':
        ears(c,at,angle,view,True,-p.ear)
    # The lower jaw is a small independently moving local part. The
    # upper lip stays blunt and does not expose rat-like incisors at rest.
    if view=='side':
        jaw=[(-15,8),(-2,5),(22,6),(43,7),(49,11),(47,18),(25,21),(2,20),(-11,16)]
        skull=[(-24,5),(-24,-11),(-16,-25),(-3,-30),(15,-27),(30,-22),
               (44,-19),(49,-14),(51,-5),(50,9),(46,14),(25,15),(5,14),(-12,14)]
        light=[(-19,-11),(-13,-23),(-2,-26),(14,-24),(28,-19),(38,-16),
               (27,-13),(10,-17),(-2,-15),(-12,-10)]
        muzzle=[(10,-7),(26,-11),(44,-11),(49,-5),(48,9),(42,13),(24,13),(12,10),(6,4)]
        eye_specs=[(-1,-17,3.6,2.9)]
        nose=[(41,-18),(47,-16),(50,-11),(51,-2),(48,3),(43,1),(39,-6)]
        nostrils=[(46,-7,2.5,1.4)]
        mouth=[(34,13),(43,12),(49,8)]
        gland=[(18,-24),(27,-23),(35,-19),(32,-17),(22,-20)]
        marks=[(-14,-4),(-8,5),(8,-9),(13,0),(23,5)]
        whiskers=[(34,1),(36,4),(32,6)]
    elif view=='quarter':
        jaw=[(-17,8),(0,7),(20,7),(39,10),(44,16),(32,23),(12,23),(-9,17)]
        skull=[(-29,1),(-27,-17),(-18,-29),(-4,-32),(14,-28),(25,-24),
               (34,-18),(44,-13),(49,-5),(49,9),(45,15),(35,18),(16,16),(-4,16),(-23,12)]
        light=[(-23,-14),(-17,-24),(-3,-28),(11,-25),(24,-20),(32,-14),
               (21,-15),(4,-18),(-11,-14)]
        muzzle=[(0,-4),(12,-10),(26,-11),(42,-7),(47,0),(46,11),(34,16),(15,15),(3,11)]
        eye_specs=[(21,-19,2.5,2.4),(-11,-17,3.7,3.)]
        nose=[(33,-14),(43,-13),(48,-7),(48,3),(43,5),(35,1),(31,-6)]
        nostrils=[(42,-4,2.,1.3),(36,-7,1.4,1.2)]
        mouth=[(26,15),(37,15),(46,10)]
        gland=[(14,-24),(25,-21),(32,-17),(30,-15),(20,-18)]
        marks=[(-19,-5),(-12,6),(2,-9),(9,0),(22,6)]
        whiskers=[(31,3),(35,6),(28,8)]
    else:
        jaw=[(-28,6),(0,4),(28,6),(29,16),(20,22),(0,24),(-20,22),(-29,16)]
        skull=[(-34,-2),(-31,-19),(-21,-30),(0,-33),(21,-30),(31,-19),
               (34,-2),(30,13),(20,18),(0,19),(-20,18),(-30,13)]
        light=[(-26,-17),(-18,-26),(0,-29),(18,-26),(26,-17),(13,-18),(0,-22),(-13,-18)]
        muzzle=[(-27,0),(-18,-7),(0,-11),(18,-7),(27,0),(26,11),(15,17),(0,18),(-15,17),(-26,11)]
        eye_specs=[(-21,-16,3.4,2.8),(21,-16,3.4,2.8)]
        nose=[(-17,-11),(0,-14),(17,-11),(20,-4),(18,4),(0,7),(-18,4),(-20,-4)]
        nostrils=[(-10,-3,2.4,1.8),(10,-3,2.4,1.8)]
        mouth=[(-21,12),(-9,15),(0,12),(9,15),(21,12)]
        gland=[(-9,-20),(0,-23),(9,-20),(6,-16),(-6,-16)]
        marks=[(-23,-4),(23,-4),(-18,6),(18,6)]
        whiskers=[(-20,4),(-23,7),(20,4),(23,7)]
    jaw_at=add(at,rot((0,3+p.chew*1.4),angle))
    with c.part('jaw',at=jaw_at,degrees=angle,key=('jaw',view),parent='head'):
        shape(c,[(x,y-3) for x,y in jaw],DARK,INK,1.5)
        if view!='front':
            line(c,[(9,15),(22,17),(35,15)],BELLY,1.1)
    with c.part('head',at=at,degrees=angle,key=('head',view),parent='torso'):
        # The neck lies behind the cheek in side and oblique views.
        # Leave the internal rear edge open so the skull joins the chest.
        if view=='front':
            shape(c,skull,FUR,INK,2.)
        else:
            shape(c,skull,FUR)
            line(c,skull[2:],INK,1.8)
        shape(c,light,LIGHT)
        shape(c,muzzle,BELLY)
        shape(c,gland,DARK)
        shape(c,nose,NOSE,INK,1.1)
        for x,y,rx,ry in nostrils:
            c.oval((x,y),rx,ry,EYE,None,angle=15 if view!='front' else 0)
        line(c,mouth,INK,1.15)
        fur_marks(c,marks)
        fur_marks(c,[(x+4,y+6) for x,y in marks if y<15],DARK)
        if view!='front':
            line(c,[(-16,6),(-10,10),(-5,11)],DARK,.9)
        for x,y in whiskers:
            c.disk((x,y),.8,DEEP,None)
            direction=-1 if view=='front' and x<0 else 1
            line(c,[(x,y),(x+direction*5,y+1),(x+direction*10,y+2.5)],DEEP,.7)
    if view!='front':
        ears(c,at,angle,view,True,p.ear)
    # Use the same high eye landmarks for all expression rasters. The far
    # eye in the quarter view is smaller and lies forward of the near eye.
    for j,(x,y,rx,ry) in enumerate(eye_specs):
        loc=add(at,rot((x,y),angle))
        with c.part('eye_'+str(j),at=loc,degrees=angle,
                    key=('eye',view,j,p.eye),parent='head'):
            c.oval((0,0),rx+1.8,ry+1.6,DARK,None)
            if p.eye=='shut':
                line(c,[(-rx,0),(0,.7),(rx,0)],EYE,1.45)
            else:
                height=ry*(.65 if p.eye=='narrow' else 1.14 if p.eye=='wide' else 1.)
                c.oval((0,0),rx,height,EYE,INK,.65)
                c.oval((rx*.22,-height*.35),.95,.8,'#f4e3bc',None)
                line(c,[(-rx-1,-height-1.2),(0,-height-1.7),(rx+1,-height-.4)],LIGHT,.8)


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':
        p=Pose(root=(turn_center(),ROOT[1]))
    c=PartScene(sys.modules[__name__],subpixel=True)
    specs=limb_specs(view)
    for spec in specs[:2]:
        draw_leg(c,p,spec,view)
    torso(c,p,view)
    for spec in specs[2:]:
        draw_leg(c,p,spec,view)
    draw_head(c,p,view)
    if p.alarm:
        x,y=head_position(p,view)
        with c.part('notice_mark',at=(x+7,y-56),key='notice'):
            shape(c,[(-2.7,-7),(2.7,-7),(1.8,2),(-1.8,2)],'#bc4432',INK,1.)
            c.disk((0,6),2.2,'#bc4432',INK,.8)
    if p.impact:
        at=muzzle_point(p,(51,-7))
        with c.part('headbutt_cue',at=at,key='headbutt'):
            for j in (-1,0,1):
                c.line([(0,5*j),(7,8*j)],(249,235,201,215 if i==HEADBUTT_CONTACT[0] else 110),1.4)
    return c,p


def turn_center():
    return (BODY_BOX[0]+BODY_BOX[2]-1)/2.


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c,_=draw_scene('turnaround',i,n,view)
        image=c.finish()
        return reflect(sys.modules[__name__],image) if i<2 else image
    else:
        c,p=draw_scene(anim,i,n)
        im=c.finish(ground_lock=anim=='death')
        return rigdoc.faded_canvas(im,max(0.,p.opacity)) if p.opacity<.999 else im


_render_frame=render_frame


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={name:name for name,_,_ in ROWS},
                    attack_hitboxes={'attack_side':headbutt_hitbox()},
                    pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
