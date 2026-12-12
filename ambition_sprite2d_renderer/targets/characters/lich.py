"""A crowned skeletal archmage, floating inside its burial vestments.

Body, jaw, face light, crown, cape, robe panels, arm segments and skeletal
hands are runtime parts. Magic effects are attached casting tells, not
projectiles or a definition of the lich's phylactery.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, rotate_point as rot, direction_degrees, frame_phase, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from . import _humanoid_bone_art as bones

TARGET_NAME = 'lich'
FRAME_SIZE = (384, 340)
CX, GROUND = 192., 302.
BODY_BOX = (150, 51, 234, 303)
ARM_LENGTHS = (37., 38.)
CAST_RELEASE = 7
BASE_ROWS = [
    ('idle', 12, 120), ('walk', 12, 85), ('run', 12, 65),
    ('fly_idle', 12, 110), ('fly', 12, 75), ('talk', 12, 100),
    ('notice', 8, 85), ('windup', 10, 45), ('cast', 16, 65),
    ('summon', 16, 85), ('ward', 12, 90), ('attack_side', 12, 65),
    ('hit', 8, 70), ('death', 16, 90), ('death_idle', 1, 200),
    ('reform', 16, 95), ('turnaround', 5, 100),
]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS if r != 'turnaround']
LOOPS = {'idle', 'walk', 'run', 'fly_idle', 'fly', 'talk', 'ward', 'death_idle'}
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r, r) not in ('turnaround', 'death_idle')]

INK = '#292b33'
ROBE = '#364752'
ROBE_L = '#546d73'
ROBE_H = '#73888b'
ROBE_D = '#222e39'
ROBE_DEEP = '#19232c'
LINING = '#63404e'
LINING_L = '#89566a'
LINING_D = '#432b3d'
GOLD = '#a89260'
GOLD_L = '#dbc58d'
GOLD_D = '#6d5c47'
BONE = '#e0d4b5'
BONE_L = '#f4e9cf'
BONE_D = '#9e927d'
CAVITY = '#292d32'
MAGIC = '#8de2bf'
MAGIC_D = '#397b78'
MAGIC_L = '#deffdc'
PALETTE = bones.BonePalette(INK, BONE, BONE_L, BONE_D, CAVITY)

TRAITS = ['fantasy', 'undead', 'skeleton', 'lich', 'magic']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Lich'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Floating',
             'mass_class': 'Medium', 'locomotion_hint': 'Fly', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'fly': True}, 'interactions': {'talk': True}},
    'brain': {'default_preset': 'patrol_peaceful'}, 'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in [
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.fly','fly'), ('locomotion.turnaround','turnaround'),
        ('interaction.talk','talk'), ('action.melee.primary','attack_side'),
        ('action.ranged.primary','cast'), ('action.defense.block','ward'),
        ('combat.hurt','hit'), ('combat.death','death')]},
    'tags': TRAITS,
    'authoring_description': 'An ancient crowned skull with a hinged jaw, exposed ribs and skeletal hands inside frayed blue-grey vestments. A high burgundy collar and tarnished gold trim distinguish it from an ordinary skeleton.',
    'gameplay_description': 'A floating undead archmage with speech, spell windup and release, summoning, ward, collapse and reformation animations. Spell outcomes and phylactery behavior belong to the game.',
}


def shape(c, points, fill, edge=INK, width=1.8):
    c.poly(catmull_rom_path(points, steps=8), fill, edge, width)


def line(c, points, color, width=1.25):
    c.line(catmull_rom_path(points, closed=False, steps=8), color, width)


def jewel(c, x, y, w=4., h=6.):
    c.poly([(x,y-h),(x+w,y),(x,y+h),(x-w,y)], GOLD, INK, 1.1)
    c.poly([(x,y-h+2),(x+w-1.5,y),(x,y+h-2),(x-w+1.5,y)], MAGIC_D, None)
    c.poly([(x,y-h+2),(x+w-1.5,y),(x,y+.8)], MAGIC, None)


def mantle(c, root, pitch, view, sway):
    # Both sides are part of the same cloak. The stand-up collar has no
    # skin-colored surfaces; it frames the skull against the silhouette.
    front = view == 'front'; w = 46. if front else 39. if view == 'quarter' else 32.
    with c.part('mantle', at=root, degrees=pitch, parent='torso', key=('mantle',view)):
        outline = [(-w,-55),(-w-3,-86),(-w+3,-103),(-w+18,-83),(-13,-65),
                   (0,-60),(13,-65),(w-18,-83),(w-3,-103),(w+3,-86),(w,-55),
                   (w+10,-39),(w+12,-13),(w+3,10),(-w-3,10),(-w-12,-13),(-w-10,-39)]
        shape(c, outline, LINING_D, INK, 2.2)
        for s in (-1,1):
            shape(c,[(s*(w-3),-96),(s*(w-14),-80),(s*13,-63),(s*20,-53),
                     (s*(w+2),-49),(s*(w-1),-77)],LINING,None)
            line(c,[(s*(w-3),-100),(s*(w-14),-81),(s*13,-65)],GOLD,1.5)
            shape(c,[(s*(w+1),-45),(s*(w+7),-32),(s*(w+9),-14),
                     (s*(w+1),5),(s*(w-5),-10),(s*(w-4),-34)],ROBE_D,None)
    # A long split cape in the rear. Its attachment is below the shoulders.
    for s in (-1,1):
        name = 'cape_left' if s < 0 else 'cape_right'
        at = add(root,rot((s*(w-13),-35),pitch))
        with c.part(name,at=at,degrees=pitch+s*(4+sway),parent='torso',key=('cape',view,s)):
            c.poly([(s*-11,-7),(s*12,-10),(s*24,16),(s*33,55),(s*36,97),
                    (s*44,141),(s*29,130),(s*22,145),(s*12,134),(s*4,148),
                    (s*-13,116),(s*-17,63),(s*-17,15)],ROBE_D,INK,2.0)
            shape(c,[(s*5,-5),(s*15,9),(s*26,47),(s*32,100),(s*36,129),
                     (s*25,118),(s*17,94),(s*11,46),(s*0,12)],LINING_D,None)
            line(c,[(s*12,7),(s*21,39),(s*28,84),(s*29,123)],LINING,2.)
            line(c,[(s*-12,12),(s*-9,62),(s*-7,111)],ROBE_L,1.5)


def torso(c, root, pitch, view):
    front = view == 'front'; q = view == 'quarter'
    w = 36. if front else 32. if q else 27.
    offset = 0. if front else 4. if q else 8.
    with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
        shape(c,[(-w,-46),(-w+7,-61),(-13,-66),(0,-62),(13,-66),
                 (w-6,-61),(w,-46),(w-3,-19),(w-7,5),(10,16),
                 (-12,16),(-w+7,5),(-w+3,-19)],ROBE,INK,2.2)
        # The central opening reveals the actual bone painters. No skin or
        # painted-on skeleton print is used for the chest cavity.
        shape(c,[(offset-17,-57),(offset+17,-57),(offset+18,-15),
                 (offset+9,5),(offset-10,6),(offset-18,-14)],ROBE_DEEP,INK,1.2)
        bones.trunk(c,(offset,4),(offset,-45),PALETTE)
        # Fold the cloth over the outer rib ends; leave the sternum exposed.
        shape(c,[(-w+2,-47),(-w+9,-58),(offset-14,-60),(offset-19,-34),
                 (offset-15,-5),(offset-8,9),(-w+8,7),(-w+5,-18)],ROBE_L,None)
        shape(c,[(w-2,-46),(w-9,-58),(offset+13,-60),(offset+16,-34),
                 (offset+13,-8),(offset+7,9),(w-8,8),(w-4,-17)],ROBE_D,None)
        for s in (-1,1):
            line(c,[(offset+s*13,-59),(offset+s*16,-37),(offset+s*13,-14),
                    (offset+s*7,7)],GOLD,1.6)
            line(c,[(s*(w-8),-39),(s*(w-11),-24),(s*(w-10),-9)],ROBE_H if s<0 else ROBE_L,1.3)
        # A clasp is ornament only; the story may put the phylactery elsewhere.
        c.poly([(offset-22,1),(offset+21,1),(offset+19,9),(offset-19,10)],GOLD_D,INK,1.1)
        line(c,[(offset-21,2),(offset,3),(offset+20,2)],GOLD_L,1.1)
        jewel(c,offset,5,5.7,7.2)


def skirt(c,root,pitch,view,sway):
    front = view == 'front'; w = 28. if front else 24. if view == 'quarter' else 21.
    with c.part('robe',at=add(root,rot((0,7),pitch)),degrees=pitch+.45*sway,parent='torso',key=('robe',view)):
        c.poly([(-w,-5),(w,-5),(w+9,27),(w+18,58),(w+23,92),(w+17,102),
                (w+7,96),(w-3,111),(11,103),(-3,114),(-15,100),(-w-6,109),
                (-w-13,95),(-w-22,104),(-w-18,80),(-w-8,45)],ROBE,INK,2.1)
        shape(c,[(-w+2,0),(-w+13,12),(-w+9,44),(-w+1,74),(-w-10,98),
                 (-w-15,86),(-w-9,52),(-w-3,27)],ROBE_L,None)
        shape(c,[(w-6,1),(w+4,31),(w+14,66),(w+18,94),(w+6,90),
                 (w-1,103),(w-9,75),(w-7,40)],ROBE_D,None)
        line(c,[(-w+11,10),(-w+10,34),(-w+6,61),(-w+4,91)],ROBE_H,1.5)
        line(c,[(w-12,12),(w-7,36),(w-3,59),(w+2,90)],ROBE_DEEP,1.8)
        line(c,[(-w-12,88),(-w-7,98),(-w+1,91)],GOLD_D,1.)
    # The split embroidered tabard swings as an independent layer.
    off = 0. if front else 4. if view=='quarter' else 7.
    with c.part('tabard',at=add(root,rot((off,10),pitch)),degrees=pitch+sway,parent='torso',key=('tabard',view)):
        c.poly([(-12,-3),(13,-3),(13,25),(17,58),(20,93),(7,103),
                (0,93),(-11,105),(-16,93),(-14,64),(-13,27)],LINING,INK,1.7)
        shape(c,[(6,1),(10,25),(12,51),(16,90),(7,96),(4,81),(5,43)],LINING_D,None)
        for s in (-1,1):
            line(c,[(s*10,0),(s*10,26),(s*12,57),(s*15,89)],GOLD,1.4)
        # Three interlocking lozenges, sewn into the fabric.
        for y,sz in ((20,5),(35,7),(52,5)):
            c.poly([(0,y-sz),(sz*.65,y),(0,y+sz),(-sz*.65,y)],GOLD_D,None)
            c.line([(0,y-sz+1),(sz*.65-1,y),(0,y+sz-1),(-sz*.65+1,y),(0,y-sz+1)],GOLD_L,.85)
        for x,y in [(-8,78),(9,83),(-9,91)]:
            c.line([(x-1,y-2),(x+1,y+2)],LINING_L,1.)


def skull(c, at, angle, view, jaw_open, expression):
    f = view=='front'; q = view=='quarter'
    # Use a distinct projection, not a horizontally squashed frontal skull.
    if f:
        contour=[(-21,-7),(-23,-21),(-16,-34),(0,-39),(16,-34),(23,-21),
                 (21,-7),(20,3),(13,9),(11,17),(-11,17),(-13,9),(-20,3)]
        sockets=[(-10,-9,7.4,5.7),(10,-9,7.4,5.7)]; nose=(0,3); teeth=(-10,10)
        hinge=(0,10); jawpts=[(-17,-5),(-14,9),(-8,16),(8,16),(14,9),(17,-5),
                             (11,-3),(10,5),(7,8),(-7,8),(-10,5),(-11,-3)]
    elif q:
        contour=[(-21,-7),(-24,-21),(-17,-34),(-4,-38),(11,-36),(21,-27),
                 (23,-14),(21,-6),(24,0),(20,7),(19,15),(5,19),(-6,13),(-13,6),(-20,5)]
        sockets=[(-7,-9,8.2,5.9),(15,-9,5.,5.3)]; nose=(11,3); teeth=(1,19)
        hinge=(-13,6);jawpts=[(-5,-4),(-1,10),(9,19),(23,21),(31,14),
                             (30,7),(24,10),(21,13),(11,12),(3,6),(2,-3)]
    else:
        contour=[(-23,-7),(-25,-22),(-16,-35),(-2,-39),(13,-34),(23,-24),
                 (25,-12),(22,-6),(29,1),(27,7),(23,15),(10,18),(1,12),(-11,7),(-20,4)]
        sockets=[(7,-10,8.8,6.2)]; nose=(22,2);teeth=(8,25)
        hinge=(-13,6);jawpts=[(-4,-4),(-1,10),(11,19),(26,21),(37,13),
                             (36,6),(29,9),(26,13),(12,12),(3,5),(2,-3)]
    def H(p):return add(at,rot(p,angle))
    ja=angle + (jaw_open if not f else 0.)
    with c.part('jaw',at=H(hinge),degrees=ja,parent='head',key=('jaw',view)):
        shape(c,jawpts,BONE,INK,1.8)
        line(c,[jawpts[1],jawpts[2],jawpts[3],jawpts[4]],BONE_D,2.)
        x0,x1=(-8,8) if f else (10,24) if q else (13,30)
        for i in range(4):
            x=x0+(x1-x0)*i/3
            c.line([(x,10),(x+.2,14)],BONE_D,1.)
    with c.part('head',at=at,degrees=angle,parent='torso',key=('head',view)):
        shape(c,contour,BONE,INK,2.3)
        shape(c,[(-19,-19),(-14,-30),(-2,-34),(10,-32),(16,-26),
                 (6,-28),(-6,-25),(-13,-17)],BONE_L,None)
        if not f:
            shape(c,[(-22,-19),(-19,-6),(-13,4),(-7,5),(-11,-9),(-12,-23)],BONE_D,None)
        else:
            for s in (-1,1):
                shape(c,[(s*19,-24),(s*19,-7),(s*17,3),(s*11,9),(s*13,1),(s*16,-10)],BONE_D,None)
        for x,y,rx,ry in sockets:
            slant = -1 if f and x>0 or q and x>8 else 1
            brow = [(x-rx-1,y-ry-1.8*slant),(x-rx*.25,y-ry+.3*slant),
                    (x+rx,y-ry+3.*slant)]
            c.poly(brow+[(x+rx*.75,y+ry*.53),(x+rx*.12,y+ry),
                         (x-rx*.65,y+ry*.7),(x-rx-1,y+.4)],CAVITY,None)
            line(c,[(a,b-1.4) for a,b in brow],BONE_L,1.8)
            line(c,[(x-rx*.75,y+ry),(x,y+ry+2),(x+rx*.8,y+ry*.7)],BONE_D,1.2)
        x,y=nose
        c.poly([(x,y-4),(x-4,y+4),(x-1,y+5),(x,y+3),(x+2,y+5),(x+4,y+3)],CAVITY,None)
        line(c,[(teeth[0],13),(sum(teeth)/2,14),(teeth[1],12)],BONE_D,1.)
        for k in range(5):
            x=teeth[0]+(teeth[1]-teeth[0])*k/4
            c.line([(x,12),(x,16)],CAVITY,.85)
        line(c,[(-10,-31),(-8,-27),(-10,-23),(-6,-20)],BONE_D,1.)
    if expression!='dead':
        with c.part('eye_light',at=at,degrees=angle,parent='head',key=('eyes',view,expression)):
            r=2.6 if expression=='cast' else 1.8 if expression=='neutral' else 1.1
            for x,y,rx,ry in sockets:
                c.oval((x,y),min(rx-1,r+1.1),r+1.0,MAGIC_D,None)
                c.oval((x+.5,y),r*.66,r,MAGIC,None)
                c.oval((x+.7,y-.8),r*.30,r*.53,MAGIC_L,None)
    # Tarnished crown, fitted to the cranium with a visible band.
    with c.part('crown',at=H((0,-28)),degrees=angle,parent='head',key=('crown',view)):
        left=-22 if f else -23; right=22 if f else 24
        crest=0 if f else 5 if q else 10
        pts=[(left,-1),(left-4,-15),(left+4,-11),(left+7,-20),
             (crest-7,-12),(crest,-29),(crest+6,-12),(right-6,-23),
             (right-3,-11),(right+4,-16),(right,0),(right-6,5),(left+7,5)]
        c.poly(pts,GOLD,INK,1.8)
        c.poly([(left,-1),(left+7,1),(right-5,1),(right,0),(right-6,5),(left+7,5)],GOLD_D,None)
        c.poly([(crest,-27),(crest+6,-12),(crest+4,-3),(crest,-4)],GOLD_D,None)
        c.line([(left+1,-2),(crest,-3),(right-1,-2)],GOLD_L,1.7)
        c.line([(crest-4,-14),(crest,-26),(crest+4,-15)],GOLD_L,1.2)
        c.line([(left+4,-9),(left+7,-17),(left+10,-12)],GOLD_L,1.)
        c.line([(right-10,-13),(right-6,-20),(right-3,-12)],GOLD_L,1.)
        jewel(c,crest,-9,5.,7.5)
        for x in (left+6,right-6):c.oval((x,.5),1.3,1.3,GOLD_L,None)


def arm(c, name, shoulder, goal, near, view, gesture, hand_angle):
    bend = (1. if near else -1.) if view=='front' else -1.
    elbow,wrist=two_bone_ik_points(shoulder,goal,*ARM_LENGTHS,bend=bend,extension_margin=.2)
    for label,a,b,L,parent,upper in [
        (name+'_upper',shoulder,elbow,ARM_LENGTHS[0],'torso',True),
        (name+'_lower',elbow,wrist,ARM_LENGTHS[1],name+'_upper',False)]:
        angle=direction_degrees(a,b)-90.
        with c.part(label,at=a,degrees=angle,parent=parent,key=('sleeve',upper,near,view)):
            col=ROBE if near or view=='front' else ROBE_D
            shade=ROBE_D if near or view=='front' else ROBE_DEEP
            if upper:
                shape(c,[(-10,-5),(-14,3),(-14,17),(-11,L-3),(-10,L+5),
                         (10,L+5),(11,L-4),(15,13),(13,0),(9,-7)],col,INK,1.7)
                shape(c,[(-10,0),(-12,13),(-9,L-4),(-4,L+1),(-4,16),(-5,4)],ROBE_L if near else ROBE,None)
                line(c,[(7,5),(8,18),(6,L-1)],shade,1.5)
            else:
                # Bell cuff opens at wrist, exposing the metacarpals.
                c.poly([(-10,-5),(9,-5),(10,9),(15,24),(17,L+1),(11,L-2),
                        (7,L+4),(-3,L+1),(-12,L+4),(-17,L),(-14,24),(-10,8)],col,INK,1.7)
                shape(c,[(-9,1),(-9,14),(-13,30),(-12,L-1),(-5,L-4),(-4,23),(-4,6)],ROBE_L if near else ROBE,None)
                line(c,[(8,3),(9,16),(12,L-3)],shade,1.4)
                c.line([(-15,L-5),(-5,L-3),(5,L-4),(15,L-5)],GOLD,1.7)
    # The hand uses the same skeletal anatomy as the Barrow Skeleton.
    with c.part(name+'_hand',at=wrist,degrees=hand_angle,parent=name+'_lower',key=('hand',gesture,near,view)):
        bones.hand(c,(0.,0.),0.,scale=1.8,palette=PALETTE,far=not near and view!='front',grip=gesture=='fist')
    return wrist


def spell(c,name,at,angle,power,parent,release=0):
    # Separate reusable effect part with discrete intensity levels. The
    # animation never launches an actual gameplay projectile.
    if release:
        with c.part(name,at=at,degrees=angle,parent=parent,key=('spell_release',release)):
            for direction in range(0,360,120):
                spoke=[rot((x,y),direction) for x,y in
                       [(7+release*4,0),(10+release*7,-2),(17+release*8,0),(10+release*7,2)]]
                c.poly(spoke, MAGIC_L if release==1 else MAGIC, None)
        return
    level=max(1,min(3,int(power*3+.5)));r=6.+level*3
    with c.part(name,at=at,degrees=angle,parent=parent,key=('spell',level)):
        c.oval((0,0),r+1,r+1,(60,137,126,85),None)
        shape(c,[(-r*.6,-r*.3),(-r*.25,-r*.8),(r*.1,-r),(r*.7,-r*.6),
                 (r*.83,0),(r*.55,r*.67),(-r*.1,r*.76),(-r*.75,r*.38)],MAGIC_D,None)
        c.poly([(-r*.6,0),(0,-r*.73),(r*.59,-r*.05),(r*.12,r*.66)],MAGIC,None)
        c.poly([(-r*.23,0),(0,-r*.52),(r*.25,0),(0,r*.39)],MAGIC_L,None)
        for a in range(0,360,120):
            pts=[rot((r+2,-4),a),rot((r+9,-6),a),rot((r+12,-1),a),rot((r+6,-2),a)]
            c.poly(pts,MAGIC,MAGIC_D,.7)


def scene(row,i,n,view='side',*,opposite=False):
    t=frame_phase(i,n,row in LOOPS);w=math.tau*t
    c=PartScene(sys.modules[__name__],subpixel=True)
    front=view=='front';q=view=='quarter'
    bob=2.4*math.sin(w);pitch=1.8*math.sin(w+.5);nod=-.6*pitch
    jaw=1.5;expression='neutral';sway=3.6*math.sin(w-.65);cast=0.;raise_hands=0.;ward=0.;strike=0.;hurt=0.;dead=0.
    dx=0.
    if row in ('walk','run','fly'):
        speed=1. if row=='walk' else 1.5
        pitch=9.*speed+2.*math.sin(w);nod=-.7*pitch;sway=-8.*speed+3.*math.sin(w)
    elif row=='talk':
        jaw=4.+8.*max(0.,math.sin(3*w));raise_hands=.24+.12*math.sin(w);nod=3.*math.sin(w)
    elif row=='notice':
        raise_hands=.35*smooth_track(t,[(0,0),(1,1)]);nod=-8.*raise_hands;expression='cast'
    elif row=='windup':
        cast=smooth_track(t,[(0,0),(1,1)]);raise_hands=.8*cast;pitch=-7.*cast;jaw=9.*cast
    elif row=='cast':
        cast=smooth_track(t,[(0,1),(.48,1),(.65,0),(1,0)])
        strike=smooth_track(t,[(0,0),(.28,0),(.46,1),(.66,.75),(1,0)])
        raise_hands=.8*cast;pitch=-7.*cast+13.*strike;nod=-pitch*.5;jaw=12.*max(cast,strike);dx=7.*strike
    elif row=='summon':
        raise_hands=smooth_track(t,[(0,0),(.3,1),(.75,1),(1,0)]);cast=raise_hands
        pitch=-6.*raise_hands;jaw=12.*raise_hands;bob-=10.*raise_hands
    elif row=='ward':
        ward=.85+.1*math.sin(w);cast=.65;pitch=-5.;jaw=1.
    elif row=='attack_side':
        strike=smooth_track(t,[(0,0),(.22,.15),(.45,1),(.65,.8),(1,0)]);pitch=16.*strike;jaw=9.*strike;dx=6.*strike
    elif row=='hit':
        hurt=math.sin(math.pi*t);pitch=-19.*hurt;nod=-9.*hurt;jaw=16.*hurt;dx=-9.*hurt;expression='hurt'
    elif row in ('death','death_idle','reform'):
        dead=1. if row=='death_idle' else smooth_track(t,[(0,0),(1,1)]) if row=='death' else 1.-smooth_track(t,[(0,0),(1,1)])
        pitch=-85.*dead;nod=-13.*dead;jaw=15.*dead;bob=52.*dead;dx=-8.*dead;sway=0.
        expression='dead' if dead>.55 else 'hurt'
    if cast>.12: expression='cast'
    # The floor anchor is below the floating hem, and remains stable.
    root=(CX+dx,GROUND-143+bob)
    def B(p):return add(root,rot(p,pitch))
    shoulders=[(-30,-48),(30,-48)] if front else [(17,-49),(-23,-48)] if q else [(16,-49),(-19,-49)]
    mantle(c,root,pitch,view,sway)
    def draw_arm(j):
        near=bool(j);physical_near=near!=opposite;name='near_arm' if physical_near else 'far_arm'
        if front:
            hx,hy=(-47 if not near else 47),9.
        elif q:
            hx,hy=(42,-12) if not near else (-21,7)
        else:
            hx,hy=(43,-9) if not near else (11,6)
        hand_angle=70. if near or front else 48.;gesture='open'
        if row in ('walk','run','fly'):
            hx-=8.+3.*math.sin(w+(0 if near else math.pi));hy-=3.;hand_angle=90.
        if raise_hands:
            # Both forearms rise in the summoning pose. During ordinary
            # conversation the principal hand makes a smaller gesture.
            if row=='summon':
                target_x=(58 if near else -55) if front else (-56 if near else 60)
                target_y=-82.
            elif row=='talk':
                target_x=44. if physical_near else 34.
                target_y=-35.
            else:
                target_x=39. if physical_near else 47.
                target_y=-61.
            k=raise_hands if row!='talk' or physical_near else .1*raise_hands
            hx+=(target_x-hx)*k;hy+=(target_y-hy)*k;hand_angle=(70.+160.*k if row=='summon' and near and not front else 70.-110.*k)
        if strike and physical_near:
            hx+=(57.-hx)*strike;hy+=(-46.-hy)*strike;hand_angle=70.-70.*strike
        if ward:
            hx+=(49.-hx)*ward;hy+=((-62. if physical_near else -25.)-hy)*ward;hand_angle=-55. if physical_near else 0.
        if hurt: hx-=18.*hurt;hy-=17.*hurt;hand_angle+=45.*hurt
        if dead: hx-=18.*dead;hy+=16.*dead;hand_angle+=80.*dead
        wrist=arm(c,name,B(shoulders[j]),B((hx,hy)),near,view,gesture,hand_angle+pitch)
        return name,wrist,hand_angle+pitch,physical_near
    far=draw_arm(0)
    skirt(c,root,pitch,view,sway)
    torso(c,root,pitch,view)
    head_at=B((0 if front else 6 if q else 11,-83))
    skull(c,head_at,pitch+nod,view,jaw,expression)
    near=draw_arm(1)
    release = i - CAST_RELEASE + 1 if row=='cast' and CAST_RELEASE <= i <= CAST_RELEASE+1 else 0
    if (cast>.12 and (row!='cast' or i<CAST_RELEASE)) or release:
        for name,wrist,angle,principal in (far,near):
            if principal or row in ('summon','ward'):
                at=add(wrist,rot((25.,0.),angle))
                spell(c,name+'_spell',at,w*180/math.pi,cast,name+'_hand',release)
    return c


def pose(row,i,n,view='side',*,opposite=False):
    c=scene(row,i,n,view,opposite=opposite)
    if row in ('death','death_idle','reform'):
        t=frame_phase(i,n,False)
        dead=1. if row=='death_idle' else smooth_track(t,[(0,0),(1,1)]) if row=='death' else 1.-smooth_track(t,[(0,0),(1,1)])
        c.align_ground(GROUND+1,weight=smooth_track(dead,[(0,0),(.5,0),(1,1)]))
    return c.finish()


def render_frame(row,i,n):
    if row=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view,opposite=i<2)
        return reflect(sys.modules[__name__],im) if i<2 else im
    base=MIRROR_OF.get(row,row)
    im=pose(base,i,n,opposite=row in MIRROR_OF)
    return reflect(sys.modules[__name__],im) if row in MIRROR_OF else im


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={a:a for a,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                    pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
