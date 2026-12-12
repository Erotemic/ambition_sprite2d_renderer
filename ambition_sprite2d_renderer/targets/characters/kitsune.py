"""Kitsune: three-tailed fox spirit, with part-based quadruped articulation.

Reconstructed procedural artwork from the surviving approved fox-form renders.
The five yaw landmarks are authored, rather than squeezed side silhouettes.
All movement is presentation-only; the game owns displacement and projectiles.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    add, lerp_tuple as mix, rotate_point as rot, frame_phase as phase, smooth_track as track,
)
from ...authoring.part_scene import PartScene
from ...authoring import rigdoc
from ._rat_parts import limb_segment
from ...authoring.skeleton import two_bone_ik_points
from ...rigbuild.quadruped import gait, GALLOP_PHASES, WALK_PHASES
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'kitsune'
FRAME_SIZE = (280, 200)
GROUND = 174.
BODY_BOX = (108, 62, 222, 175)
ROWS = [('idle', 10, 120), ('walk', 12, 90), ('run', 12, 55),
        ('turnaround', 5, 90), ('notice', 6, 85),
        ('attack_side', 16, 55), ('brain_windup', 9, 65), ('shoot', 14, 70), ('jump', 8, 65),
        ('fall', 8, 70), ('hit', 7, 70), ('death', 12, 90),
        ('death_idle', 1, 180)]
LOOPS = {'idle', 'walk', 'run', 'fall', 'death_idle'}
FOXFIRE_RELEASE = 5
TRAITS = ['animal', 'quadruped', 'fox', 'yokai', 'pvn']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Kitsune'},
    'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
             'mass_class': 'Light', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'action.melee.primary': {'animation': 'attack_side', 'events': []},
        'action.ranged.primary': {'animation': 'shoot', 'events': []},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
    'tags': TRAITS,
    'authoring_description': 'A red-gold three-tailed fox with cream fur, dark paws and a shrine bell.',
    'gameplay_description': 'Fox spirit with a quick pounce and a foxfire casting pose. Disposition and actions are set by game content.',
}
INK = '#352c30'
FUR = '#c77e42'
LIGHT = '#e5a65c'
SHADE = '#a65d38'
FAR = '#9c653e'
CREAM = '#f8e9bd'
CREAM_SHADOW = '#dbbe92'
DARK = '#46383c'
DARK_LIGHT = '#695253'
RED = '#ad423c'
GOLD = '#d5a33d'


def _shape(c, points, fill, edge=INK, w=1.6):
    curve(c, points, fill, edge, w)


def _tail(c, name, at, angle, bend=0., far=False):
    """Two independent overlapping sections, with the cream tip on the distal bone."""
    col = FUR if not far else '#bf793f'
    hi = LIGHT if not far else '#dda15d'
    with c.part(name + '_root', key=('tail_root', far), at=at, degrees=angle):
        _shape(c, [(4,-5),(-8,-11),(-22,-16),(-43,-15),
                   (-47,-9),(-47,8),(-43,15),
                   (-27,18),(-10,11),(4,5),
                   (8,2),(8,-2),(4,-5)], col, INK, 1.6)
        _shape(c, [(2,-5),(-12,-10),(-28,-14),(-43,-14),
                   (-40,-8),(-23,-8),(-10,-5),
                   (-4,-3),(-1,-3),(2,-5)], hi, None)
        c.line([(-9,5),(-22,8),(-32,9)], SHADE, 1.)
    tip_at = add(at, rot((-36,0), angle))
    with c.part(name + '_tip', key=('tail_tip',far), at=tip_at, degrees=angle+bend):
        # The joint is concealed by overlapping fur scallops, not a cut line.
        _shape(c, [(7,-13),(-8,-17),(-23,-19),(-41,-11),
                   (-49,-7),(-52,-2),(-52,0),
                   (-50,9),(-37,19),(-20,19),
                   (-10,19),(0,16),(7,13),
                   (11,8),(10,-7),(7,-13)], col, None)
        _shape(c, [(-20,-18),(-31,-18),(-45,-12),(-51,-5),
                   (-54,0),(-47,8),(-42,12),
                   (-35,17),(-29,18),(-24,18),
                   (-28,11),(-24,10),(-23,7),
                   (-30,3),(-28,-1),(-24,-5),
                   (-27,-10),(-23,-14),(-20,-18)], CREAM if not far else '#f2dfb4', None)
        c.line([(-9,-16),(-23,-19),(-41,-11),(-49,-6),(-52,0),
                (-49,8),(-42,13),(-32,17),(-20,19),(-8,18),(6,13)], INK,1.45)
        c.line([(-20,-15),(-29,-15),(-40,-10),(-47,-4)], '#fff2ce',1.25)
        c.line([(-5,-10),(-10,-8),(-13,-10)],hi,1.0)
        c.line([(-7,10),(-12,13),(-17,12)], SHADE,1.0)


def _torso(c, at, pitch, view):
    # Each silhouette is local art for the view, independently authored.
    with c.part('torso', key=('torso',view), at=at, degrees=pitch):
        if view == 'front':
            _shape(c, [(0,-23),(18,-23),(28,-10),(26,8),
                       (27,26),(17,34),(0,34),(-17,34),(-27,26),(-26,8),
                       (-28,-10),(-18,-23),(0,-23)], FUR)
            _shape(c, [(0,-16),(15,-16),(17,-5),(16,11),
                       (15,24),(7,31),(0,31),(-7,31),(-15,24),(-16,11),
                       (-17,-5),(-15,-16),(0,-16)], CREAM,None)
            return
        if view == 'quarter':
            outline=[(-34,-13),(-19,-25),(-1,-12),(20,-13),
                     (40,-19),(47,-4),(41,13),(33,27),(11,27),(-10,24),
                     (-29,26),(-41,12),(-39,0),(-39,-5),(-38,-10),(-34,-13)]
            belly=[(-32,9),(-20,12),(-2,12),(12,6),(24,1),(37,1),(40,12),
                   (31,25),(9,26),(-10,24),(-21,23),(-29,18),(-32,9)]
        else:
            outline=[(-39,-13),(-26,-22),(-10,-14),(7,-11),
                     (24,-8),(38,-15),(45,-11),(51,5),(46,18),(34,22),
                     (13,22),(-4,12),(-15,17),(-27,27),(-40,24),(-42,11),
                     (-44,1),(-42,-9),(-39,-13)]
            belly=[(-27,15),(-11,11),(2,9),(14,5),(27,3),(40,-2),(43,12),
                   (40,19),(27,24),(14,22),(3,20),(-10,15),(-27,15)]
        _shape(c, outline, FUR,INK,1.85)
        _shape(c, belly, CREAM,None)
        _shape(c,[(-36,-12),(-23,-19),(-9,-11),(8,-8),
                  (22,-5),(32,-8),(40,-10),(27,0),(3,1),(-13,-4),
                  (-25,-9),(-31,-9),(-36,-12)], LIGHT,None)
        c.line([(-35,6),(-29,3),(-23,3)], SHADE,1.05)
        c.line([(-34,-10),(-28,-13),(-18,-12)], '#f0b56f',1.2)


def _leg(c, name, top, goal, front, near, view):
    col,hi = (FUR,LIGHT) if near else (FAR,'#bd8750')
    dark = DARK if near else '#3a3035'
    # Keep the knee/elbow on its anatomical side and use the returned, clamped
    # endpoint so no paw ever detaches from its ankle.
    upper, lower = (22.,25.) if front else (24.,24.)
    if view == 'front': upper, lower = 17.,22.
    knee, ankle = two_bone_ik_points(top, goal, upper, lower,
                                    bend=-1 if front else 1,
                                    extension_margin=.6)
    limb_segment(c,name+'_upper',top,knee,6.4 if front else 8.5,4.5,col,hi,INK)
    limb_segment(c,name+'_lower',knee,ankle,4.7,3.5,dark,DARK_LIGHT,INK)
    with c.part(name+'_paw',key=('paw',near,view),at=ankle):
        if view=='front':
            _shape(c,[(-4,-4),(-7,0),(-8,6),(-6,8),
                      (-2,9),(5,9),(7,7),(8,5),(5,0),(4,-4),(1,-5),(-2,-5),(-4,-4)],dark,INK,1.2)
            for x in (-3,1,4): c.line([(x,4),(x,7)],DARK_LIGHT,.85)
        else:
            _shape(c,[(-4,-5),(-5,0),(-7,4),(-5,7),
                      (0,8),(10,8),(11,6),(12,3),(7,0),(4,-4),(2,-6),(-1,-6),(-4,-5)],dark,INK,1.25)
            for x in (3,6,9): c.line([(x,4),(x+1,6)],DARK_LIGHT,.85)


def _ear(c, name, at, pitch, far, view):
    with c.part(name,key=('ear',far,view),at=at,degrees=pitch):
        col = FAR if far else FUR
        _shape(c,[(-8,3),(-9,-8),(-6,-20),(-2,-27),
                  (5,-23),(11,-8),(10,3),(6,7),(-2,7),(-8,3)],col,INK,1.5)
        _shape(c,[(-5,1),(-6,-7),(-4,-17),(-2,-22),
                  (3,-17),(7,-6),(7,1),(3,4),(-1,4),(-5,1)],DARK,None)
        c.line([(-5,1),(-4,-11),(-2,-20)],CREAM_SHADOW,1.35)
        c.poly([(-5,3),(-2,-4),(1,2),(3,5)],CREAM,None)


def _head(c, at, angle, view, closed=False, ear_pitch=0.):
    def H(x,y):return add(at,rot((x,y),angle))
    if view=='front':
        ear_pos=[(-17,-16),(17,-16)]
    elif view=='quarter':
        ear_pos=[(11,-17),(-9,-18)]
    else:
        ear_pos=[(-8,-17),(-1,-19)]
    for k,(x,y) in enumerate(ear_pos):
        _ear(c,('far' if k==0 else 'near')+'_ear',H(x,y),angle+ear_pitch+(-8 if k==0 else 3),k==0,view)
    with c.part('head',key=('head',view,closed),at=at,degrees=angle):
        if view=='front':
            _shape(c,[(0,-24),(14,-24),(25,-14),(26,0),
                      (29,10),(22,19),(14,21),(7,24),(-7,24),(-14,21),
                      (-22,19),(-29,10),(-26,0),(-25,-14),(-14,-24),(0,-24)],FUR)
            _shape(c,[(0,3),(11,0),(14,3),(25,6),(28,12),(22,18),(12,21),
                      (5,24),(-5,24),(-12,21),(-22,18),(-28,12),(-25,6),
                      (-14,3),(-11,0),(0,3)],CREAM,None)
            c.poly([(0,-19),(5,-12),(0,-7),(-5,-12)],CREAM,None)
            for s in (-1,1):
                x=s*12
                if closed:c.line([(x-4,0),(x,2),(x+4,0)],INK,1.4)
                else:
                    c.oval((x,-2),6,3.7,'#e7b54f',INK,1.05,angle=s*15)
                    c.oval((x,-2),1.4,3.0,INK,None)
                    c.disk((x-1,-3),.8,'#fff4cb',None)
            c.oval((0,12),6,3.5,INK,None)
            c.line([(0,15),(0,19),(-4,20)],INK,1)
            c.line([(0,19),(4,20)],INK,1)
        else:
            # Quarter view has a shorter muzzle, broad cheek and visible far eye.
            q=view=='quarter'
            nose=35 if q else 43
            _shape(c,[(-24,-1),(-22,-17),(-11,-24),(2,-23),
                      (15,-22),(21,-14),(24,-9),(30,-6),(nose,-5),(nose,1),
                      (nose+1,6),(nose-9,10),(22,14),(9,22),(-9,20),(-22,12),
                      (-26,7),(-25,3),(-24,-1)],FUR,INK,1.7)
            _shape(c,[(-25,2),(-13,6),(-4,10),(6,9),(17,6),(26,3),(nose,1),
                      (nose,8),(nose-9,11),(22,14),(9,22),(-9,20),(-22,12),
                      (-26,7),(-25,4),(-25,2)],CREAM,None)
            c.line([(-18,-9),(-11,-17),(3,-20)],LIGHT,2)
            c.line([(-12,1),(-6,-1),(-2,0)],SHADE,1.)
            if q and not closed:
                c.oval((-6,-9),3.1,3.5,'#ebbe5d',INK,1.)
                c.oval((-5,-9),1,2.7,INK,None)
            x,y=(12,-9)
            if closed:c.line([(x-5,y),(x,y+3),(x+5,y)],INK,1.25)
            else:
                _shape(c,[(x-6,y),(x-4,y-4),(x+1,y-4),(x+6,y-1),
                          (x+4,y+2),(x+1,y+3),(x-1,y+3),
                          (x-3,y+3),(x-5,y+1),(x-6,y)],'#eab856',INK,1.05)
                c.oval((x+1,y),1.65,3.4,INK,None)
                c.disk((x-.2,y-1.4),.85,'#fff4ce',None)
                c.line([(x-6,y-4),(x-1,y-5),(x+5,y-2)],SHADE,1.15)
            c.oval((nose-1,1),5,3.5,INK,None)
            c.line([(nose-2,6),(nose-11,8),(20,8)],INK,1.0)
            c.line([(nose-10,3),(nose-12,2)],'#96674b',.75)


def _ruff(c, at, angle, view):
    with c.part('ruff',key=('ruff',view),at=at,degrees=angle):
        if view=='front':
            pts=[(-19,-11),(-19,-17),(19,-17),(19,-11),(22,1),(14,7),(17,13),
                 (8,12),(5,23),(0,19),(-5,23),(-8,12),(-17,13),(-14,7),(-22,1)]
        else:
            pts=[(-13,-12),(-7,-21),(10,-20),(19,-9),(19,1),(13,7),(16,11),
                 (7,12),(5,23),(-3,19),(-10,14),(-15,16),(-13,8),(-19,5)]
        c.poly(pts,CREAM,INK,1.3)
        c.poly([(-14,-14),(-4,-19),(14,-12),(17,-7),(12,-4),(0,-8),(-12,-9)],FUR,None)
        c.line([(-14,-9),(0,-2),(15,-10)],RED,3.9)
        c.line([(-13,-10),(0,-4),(14,-11)],'#e0755b',.8)
    bell=add(at,rot((4 if view!='front' else 0,10),angle))
    with c.part('bell',key=('bell',),at=bell,degrees=angle*.35):
        c.line([(0,-8),(0,-4)],INK,1.3)
        c.disk((0,0),6.7,GOLD,INK,1.2)
        c.oval((-1.7,-2),2.5,2.1,'#ffe5a0',None)
        c.line([(-4,2),(4,2)],'#73503b',1.1)
        c.line([(0,2),(0,4.5)],INK,.9)
        c.disk((0,4.5),1.2,INK,None)


def _fire(c,at,pitch,scale):
    level=round(scale*5)
    size=level/5.
    with c.part('foxfire',key=('foxfire',level),at=at,degrees=pitch,parent='head'):
        def flame(points,fill,edge=None):
            _shape(c,[(x*size,y*size) for x,y in points],fill,edge,1.3)
        flame([(0,-17),(-8,-7),(-12,0),(-10,8),
               (-7,15),(5,15),(10,9),(15,0),(7,-9),(0,-17)],'#317a91','#275366')
        flame([(0,-12),(-3,-3),(-9,0),(-7,8),
               (-4,12),(4,10),(6,7),(9,0),(3,-4),(0,-12)],'#7bd5e5')
        flame([(0,-3),(-4,2),(-5,6),(-1,9),(3,9),(5,4),(0,-3)],'#e5fff5')


def _render_frame(anim,i,n):
    if anim=='turnaround':
        assert n==5
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=_pose('idle',0,10,view)
        return rigdoc.mirrored_canvas(im) if i<2 else im
    return _pose(anim,i,n,'side')


def _pose(anim,i,n,view):
    t=phase(i,n,anim in LOOPS); w=math.tau*t
    c=PartScene(sys.modules[__name__])
    pitch=bob=lean=reach=tuck=dead=ears=head=cast=release=load=0.
    closed=False
    gait_pose={}
    rest={'far_hind':126.,'near_hind':111.,'far_fore':195.,'near_fore':182.}
    if anim=='idle':
        bob=.9*math.sin(w); head=1.5*math.sin(w); closed=i==7
    elif anim in ('walk','run'):
        run=anim=='run'
        gait_pose=gait(t,rest_x=rest,stride=29 if run else 17,lift=14 if run else 8,
                       bob=7 if run else 3,sway=7 if run else 2,
                       phases=GALLOP_PHASES if run else WALK_PHASES)
        bob=gait_pose['root_y']; pitch=gait_pose['pelvis'];head=gait_pose['head'];ears=-7 if run else -2
    elif anim=='notice':
        head=-13*math.sin(math.pi*t);ears=7*math.sin(math.pi*t)
    elif anim=='attack_side':
        load = track(t, [(0, 0), (.32, 1), (.42, 1), (.50, 0), (1, 0)])
        reach = track(t, [(0, 0), (.39, 0), (.48, 1), (.61, 1), (.82, 0), (1, 0)])
        land = track(t, [(0, 0), (.63, 0), (.76, 1), (.88, .35), (1, 0)])
        bob = 12*load - 9*reach + 8*land
        pitch = 13*load + 14*reach + 9*land
        lean = -6*load + 13*reach
        head = -6*load - 8*reach + 6*land
        ears = -19*load - 12*reach
    elif anim=='brain_windup':
        cast=track(t,[(0,0),(.27,0),(.88,1),(1,1)])
        head=-7*cast; pitch=-3*cast; lean=-3*cast; ears=8*cast
    elif anim=='shoot':
        cast=track(t,[(0,1),(.31,1),(.51,0),(1,0)])
        release=track(t,[(0,0),(.28,0),(.39,1),(.59,0),(1,0)])
        head=-7*cast+15*release; pitch=-3*cast+5*release; lean=-3*cast+4*release; ears=8*cast-5*release
    elif anim in ('jump','fall'):
        reach=track(t,[(0,1),(.5,.8),(1,.15)]) if anim=='jump' else .7
        tuck=.6 if anim=='jump' else .3;pitch=-19*reach if anim=='jump' else 10;head=-4;ears=-8;bob=-9
    elif anim=='hit':
        hurt=math.sin(math.pi*t);lean=-7*hurt;pitch=-11*hurt;head=-8*hurt;ears=-18*hurt;closed=hurt>.3
    elif anim in ('death','death_idle'):
        dead=track(t,[(0,0),(.4,.35),(.8,1),(1,1)]) if anim=='death' else 1.;bob=30*dead;pitch=7*dead;head=22*dead;closed=dead>.4;ears=-30*dead
    else: raise ValueError(anim)
    if view=='side':
        origin=(150+lean,119+bob); roots={'far_hind':(-34,-6),'near_hind':(-33,2),'far_fore':(34,-8),'near_fore':(29,3)}
        tail_roots=[(-37,-8),(-36,-7),(-35,-4)];tail_angles=[68,39,12];head_root=(44,-39);ruff_root=(35,-13)
    elif view=='quarter':
        origin=(156,120);rest={'far_hind':139.,'near_hind':121.,'far_fore':202.,'near_fore':169.}
        roots={'far_hind':(-24,-8),'near_hind':(-29,-1),'far_fore':(30,-9),'near_fore':(13,-1)}
        tail_roots=[(-30,-10),(-31,-7),(-29,-4)];tail_angles=[74,48,18];head_root=(27,-40);ruff_root=(20,-14)
    else:
        origin=(165,121);rest={'far_hind':136.,'near_hind':146.,'far_fore':194.,'near_fore':184.}
        roots={'far_hind':(-23,3),'near_hind':(-13,8),'far_fore':(23,3),'near_fore':(13,8)}
        tail_roots=[(0,-15),(0,-9),(0,-9)];tail_angles=[90,17,163];head_root=(0,-39);ruff_root=(0,-13)
    def B(p):return add(origin,rot(p,pitch))
    for j,(p,a) in enumerate(zip(tail_roots,tail_angles)):
        sway=5*math.sin(w-j*.85) if anim in LOOPS else -12*reach+9*cast
        sway += (7.*j-20.)*load
        _tail(c,f'tail_{j}',B(p),a+sway+pitch-38*dead,4*math.sin(w-j*.6)-5*reach,j==0)
    def leg(name):
        front=name.endswith('fore') if view!='front' else name.startswith('near')
        near=name.startswith('near')
        # Far feet stand in the receding row, near feet touch the logical ground.
        x=gait_pose.get(name+'_x',rest[name]); y=GROUND-8-(4 if not near else 0)-gait_pose.get(name+'_lift',0)
        x+=(15 if front else -8)*reach+(-6 if front else 10)*tuck+lean*.4
        y-=14*tuck+6*reach
        if anim == 'attack_side':
            if front:
                x += (26. if near else 6.)*reach
                y -= (15. if near else 10.)*reach
            else:
                x -= 13.*reach
        if dead:
            x=mix((x,y),(origin[0]+(33 if front else -35),GROUND-8),dead)[0]
            y=GROUND-8
        _leg(c,name,B(roots[name]),(x,y),front,near,view)
    leg('far_hind');leg('far_fore')
    _torso(c,origin,pitch,view)
    leg('near_hind');leg('near_fore')
    _ruff(c,B(ruff_root),pitch+head*.3,view)
    ha=pitch+head
    head_at=B(head_root)
    _head(c,head_at,ha,view,closed,ears)
    if cast>.12 and (anim!='shoot' or i<FOXFIRE_RELEASE):
        muzzle=add(head_at,rot((48,4),ha))
        _fire(c,muzzle,ha-25,(.4+.5*cast)*(1+.07*math.sin(w)))
    return c.finish(ground_lock=anim in ('death','death_idle'))


def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={name:name for name,_,_ in ROWS},
                    pose_bodies='authored',sits_on_ground=True,parts=True,
                    frame_transform_out=transform)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)] + list(parts.values())
