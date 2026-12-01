"""Box jellyfish: literally a cardboard box with a living jellyfish below it.

The open cardboard bell reuses Solid Snake's box painter, including its
original face markings. A flaring, scalloped gelatinous rim emerges directly
from its lower edge. Eight long stinging filaments and three short ruffled
oral arms hang from the opening. Their locomotion is bell-driven: a free
hanging travelling wave, with contraction/release on land and trailing drift
in water, not a set of articulated legs or planted-foot IK targets.
The bell faces the camera during normal locomotion.

The sting is visual authoring only. Swimming, walking, attacks and damage
are selected and implemented by game content, not by the sprite renderer.
"""
from __future__ import annotations

import math
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from . import solid_snake as box_art
from ...authoring.rig import add, frame_phase as phase, rotate_point as rot, smooth_track as track
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'box_jellyfish'
# Retain the old horizontal frame and bottom margin; add vertical space for
# the much longer hanging filaments. The nominal standing bounds now include
# the taller silhouette. Neither visual bob nor tentacle tips drive physics.
FRAME_SIZE = (144, 176)
GROUND = 160.0
BODY_BOX = (45, 35, 100, 161)
ROWS = [
    ('idle', 12, 110), ('walk', 12, 95), ('run', 12, 65),
    ('swim_idle', 12, 100), ('swim', 16, 75),
    ('notice', 6, 90), ('windup', 10, 70), ('attack_side', 12, 65),
    ('jump', 8, 75), ('fall', 8, 90), ('hit', 6, 80),
    ('death', 12, 100), ('death_idle', 1, 200), ('turnaround', 5, 120),
]
LOOPS = {'idle', 'walk', 'run', 'swim_idle', 'swim', 'fall', 'death_idle'}
TWEENS = ['idle', 'walk', 'run', 'swim_idle', 'swim', 'fall']
TRAITS = ['pvn', 'pirate', 'aquatic', 'amphibious', 'jellyfish', 'no_hands', 'cardboard']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Box Jellyfish'},
    'body': {'body_plan': 'Amorphous', 'body_kind': 'Entity', 'mass_class': 'Light',
             'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'crawl': True, 'jump': True, 'swim': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {k: {'animation': a, 'events': []} for k, a in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.swim', 'swim'), ('locomotion.jump', 'jump'), ('locomotion.fall', 'fall'),
        ('locomotion.turnaround', 'turnaround'), ('action.melee.primary', 'attack_side'),
        ('combat.hurt', 'hit'), ('combat.death', 'death'))},
    'tags': ['enemy', *TRAITS],
    'authoring_description': 'A taped cardboard shipping box serves as the bell of an amphibious jellyfish. Eight slender stinging filaments and three ruffled oral arms hang beneath the flaring blue-violet lower rim of the bell.',
    'gameplay_description': 'Pulses and scoots across land with its filaments gathered under the bell, and swims with trailing filaments. Contracts before lashing a few of its stinging tentacles. Attack geometry and aquatic behavior are game-owned.',
}

INK = '#344257'
FAR = ('#505b90', '#8496c9', '#c3d6ee')
NEAR = ('#64529f', '#a994d8', '#e8d7fb')
ACCENT = ('#465f99', '#82acd9', '#d1e6f7')
ORAL = ('#397f95', '#71c7c9', '#d3f2e7')
STING = ('#9763bb', '#e2a4d4', '#fff0c6')
BOX_SCALE = 1.55
# Corner clusters project to different attachment points, rather than one
# symmetric pair of outward-splayed "legs". Back filaments are painted first;
# the central oral arms sit between the back and front clusters.
# (local root x, local root y, free length, wave phase, palette, oral arm)
CHAINS = (
    (-19, 1, 72, .25, FAR, False),
    ( -8, 1, 82, .90, FAR, False),
    (  9, 2, 77, 1.5, FAR, False),
    ( 20, 1, 74, 2.1, ACCENT, False),
    ( -9, 6, 46, .45, ORAL, True),
    (  1, 7, 52, 1.2, ORAL, True),
    ( 10, 6, 42, 1.85, ORAL, True),
    (-23, 4, 79, .80, NEAR, False),
    (-14, 5, 67, 1.15, ACCENT, False),
    ( 13, 5, 81, 1.90, NEAR, False),
    ( 23, 4, 70, 2.45, NEAR, False),
)


def _link_count(oral):
    return 4 if oral else 6  # 62 draws including bell and skirt; below the 64-draw budget


def _path(c, p, *segments, fill, edge=INK, w=1.0):
    points = [p]
    for a, b, d in segments:
        points.extend(bezier(points[-1], a, b, d, n=12)[1:])
    c.poly(points, fill, edge, w)


@lru_cache(maxsize=12)
def _bell(view: str, eyes: bool):
    """Original Solid Snake cardboard face, viewed as a rigid cuboid.

    Right quarter is exactly the old painter. Front is its actual front
    panel; left quarter puts the other side to its left without mirroring
    the handle or arrows. The orthographic side panels are separately drawn.
    All positions are expressed in the original painter's pixel units.
    """
    s = box_art.SUPER
    source = box_art._scratch()
    box_art._paint_box(blending_draw(source), eyes)
    hx, hy = box_art.HOME
    w, h = box_art.BOX_W, box_art.BOX_H
    bx, by = box_art.BOX_BACK
    if view == 'quarter_right':
        bounds = source.getchannel('A').getbbox()
        return source.crop(bounds), ((hx+w/2)*s-bounds[0], hy*s-bounds[1])
    # Extract the planar front panel, keeping its printed marks and tape.
    # The original front was painted last, so only its edge pixels need a
    # clean border when the top and side aren't visible.
    front = source.crop((round(hx*s), round((hy-h)*s),
                         round((hx+w)*s)+1, round(hy*s)+1))
    ImageDraw.Draw(front).rectangle((0, 0, front.width-1, front.height-1),
                                    outline=box_art.OUTLINE, width=s)
    if view == 'front':
        return front, (w*s/2, h*s)
    if view == 'quarter_left':
        im = Image.new('RGBA', (round((w+bx+2)*s), round((h-by+2)*s)))
        d = ImageDraw.Draw(im)
        a, top = (bx+1)*s, (1-by)*s
        left, right, bottom = a, a+w*s, top+h*s
        d.polygon([(left,top),(left-bx*s,top+by*s),(left-bx*s,bottom+by*s),(left,bottom)],fill=box_art.BOX_DARK)
        d.line([(left,top),(left-bx*s,top+by*s),(left-bx*s,bottom+by*s),(left,bottom)],fill=box_art.OUTLINE,width=s)
        d.polygon([(left,top),(left-bx*s,top+by*s),(right-bx*s,top+by*s),(right,top)],fill=box_art.BOX_LIGHT)
        d.line([(left,top),(left-bx*s,top+by*s),(right-bx*s,top+by*s),(right,top)],fill=box_art.OUTLINE,width=s)
        d.polygon([(left+14*s,top),(left+14*s-bx*s,top+by*s),
                   (left+20*s-bx*s,top+by*s),(left+20*s,top)],fill=box_art.TAPE)
        im.alpha_composite(front,(round(left),round(top)))
        return im, (left+w*s/2,bottom)
    # True side faces, no front-face imagery or reflected lettering.
    sw = 27
    im = Image.new('RGBA', (sw*s+1, round(h*s)+1))
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,im.width-1,im.height-1),fill=box_art.BOX_DARK,outline=box_art.OUTLINE,width=s)
    for x in range(3,sw-1,3):
        d.line([(x*s,2*s),(x*s,(h-2)*s)], fill=box_art._mix(box_art.BOX_DARK,box_art.BOX,0.25),width=1)
    d.rectangle((s,(h-3)*s,(sw-1)*s,(h-1)*s),fill=box_art.BOX_DEEP)
    d.line([(s,s),(sw-1)*s,s],fill=box_art.BOX_LIGHT,width=2)
    if view == 'left':
        # Small shipping label, distinct from the opposite taped seam.
        d.rectangle((5*s,8*s,19*s,17*s),fill=box_art.TAPE,outline=box_art.BOX_DEEP,width=2)
        for x in (7,8,10,12,13,16,17):
            d.line([(x*s,10*s),(x*s,15*s)],fill=box_art.BOX_MARK,width=2)
    else:
        d.rectangle((11*s,0,16*s,9*s),fill=box_art.TAPE)
        d.line([(13*s,0),(13*s,8*s)],fill=box_art.TAPE_DARK,width=2)
    return im, (sw*s/2,h*s)


def _draw_bell(c, at, degrees, view, eyes):
    with c.part('bell', key=('bell', view, eyes), at=at, degrees=degrees):
        if not c.cached:
            im, pivot = _bell(view, eyes)
            scale = BOX_SCALE*c.s/box_art.SUPER
            im = im.resize(tuple(round(v*scale) for v in im.size), Image.Resampling.LANCZOS)
            center = tuple(v*c.s for v in c.center)
            c.local.image.alpha_composite(im, tuple(round(a-b*scale) for a,b in zip(center,pivot)))


def _mantle_width(view):
    return .80 if view in ('left', 'right') else 1.12 if view.startswith('quarter') else 1.


def _mantle(c, at, degrees, contraction, view):
    # The cardboard is the upper bell, not a shell carried by a walking
    # creature. The flexible rim starts behind the bottom edge and opens into
    # a scalloped, translucent-looking membrane. Local-axis scaling supplies
    # the breathing/pumping stroke using the same reusable raster.
    wide = _mantle_width(view)
    with c.part('mantle', key=('mantle_v2', wide), at=at,
                degrees=degrees, scale_y=contraction):
        def p(x,y): return (x*wide,y)
        _path(c,p(-25,-7), (p(-16,-11),p(16,-11),p(25,-7)),
              (p(27,-1),p(32,4),p(32,10)),
              (p(32,16),p(25,17),p(21,13)),
              (p(17,8),p(14,11),p(11,15)),
              (p(7,20),p(2,20),p(-2,15)),
              (p(-6,11),p(-9,10),p(-13,15)),
              (p(-18,20),p(-22,15),p(-24,13)),
              (p(-30,17),p(-34,13),p(-32,8)),
              (p(-31,2),p(-27,-1),p(-25,-7)),fill='#587ea3',w=1.15)
        # Internal soft folds: shallow tapered ribbons of reflected light
        # follow the same outer contour, not separate rigid panels.
        _path(c,p(-24,-3),(p(-13,-7),p(13,-7),p(24,-3)),
              (p(27,2),p(29,7),p(28,11)),
              (p(24,13),p(22,10),p(19,8)),
              (p(15,6),p(12,9),p(9,12)),
              (p(5,16),p(2,15),p(-2,11)),
              (p(-6,7),p(-10,8),p(-13,12)),
              (p(-17,15),p(-21,11),p(-24,10)),
              (p(-28,13),p(-29,8),p(-28,5)),
              (p(-27,1),p(-25,-1),p(-24,-3)),fill='#8bbbd1',edge=None)
        _path(c,p(-23,-1),(p(-18,-2),p(-12,-2),p(-9,0)),
              (p(-11,3),p(-12,7),p(-16,9)),
              (p(-20,10),p(-24,5),p(-23,-1)),fill='#b4dce4',edge=None)
        _path(c,p(5,-2),(p(10,-4),p(18,-2),p(22,0)),
              (p(22,4),p(22,7),p(20,8)),
              (p(16,5),p(13,6),p(10,9)),
              (p(6,7),p(6,2),p(5,-2)),fill='#b7d9e4',edge=None)
        # A continuous bright, wavy edge emphasizes the pulsing lower rim.
        edge = [p(-30,10)]
        for a,b,d in ((p(-28,13),p(-26,14),p(-24,11)),
                      (p(-20,10),p(-19,17),p(-14,14)),
                      (p(-10,9),p(-7,8),p(-2,13)),
                      (p(2,18),p(7,18),p(11,13)),
                      (p(15,8),p(18,8),p(21,11)),
                      (p(25,16),p(29,14),p(30,10))):
            edge.extend(bezier(edge[-1],a,b,d,n=8)[1:])
        c.line(edge,'#ddedf0',1.65)
        for x,y,rx,ry in ((-21,3,1.5,2),(-6,3,1.3,1.6),(8,4,1.5,1.8),
                          (22,4,1.2,1.5),(-14,5,.65,.9),(15,2,.65,.9)):
            c.oval(p(x,y),rx,ry,'#d4edf1',None)


def _link(c, name, a, b, index, palette, oral):
    """A soft ribbon segment with a common longitudinal axis and overlaps.

    Slim tapered stinging filaments use a continuous bright stripe and a few
    nematocyst dots; the oral arms have irregular frilled edges. The only
    runtime deformation is segment rotation and longitudinal scaling.
    """
    count = _link_count(oral)
    length = math.dist(a,b)
    angle = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))-90
    dark,fill,light = palette
    base = 4.4 if oral else 2.4
    taper = .76 if oral else .80
    r0 = base*(1-taper*index/count)
    r1 = base*(1-taper*(index+1)/count)
    L = 10.
    end = index == count-1
    overlap = 1.3
    with c.part(name,key=('ribbon_v2',index,palette,oral),at=a,
                degrees=angle,scale_y=max(.10,length/L)):
        if oral:
            # A soft crimped ribbon, with unequal scallops on either edge.
            # Keep its root/tip widths compatible with neighbouring segments.
            left = [(-r0*.86,-overlap),(-r0,0),(-r0*1.20,L*.18),
                    (-r0*.73,L*.37),(-r1*1.17,L*.58),(-r1*.70,L*.79),(-r1,L)]
            right = [(r0*.86,-overlap),(r0,0),(r0*.68,L*.21),
                     (r0*1.13,L*.39),(r1*.65,L*.61),(r1*1.08,L*.82),(r1,L)]
        else:
            left = [(-r0*.83,-overlap),(-r0,0),(-r1,L*.87),(-r1,L)]
            right = [(r0*.83,-overlap),(r0,0),(r1,L*.87),(r1,L)]
        if end:
            tail=[(0,L+.5)]
        else:
            tail=[(-r1*.8,L+overlap),(r1*.8,L+overlap)]
        c.poly(left+tail+right[::-1],fill,None)
        c.line(left,dark,.65 if oral else .50)
        c.line(right,dark,.65 if oral else .50)
        if oral:
            c.line([(0,-.1),(-r0*.30,L*.26),(r1*.23,L*.49),(-r1*.15,L*.78),(0,L)],
                   light,max(.55,r0*.43))
        else:
            c.line([(-r0*.34,-.25),(-r1*.32,L*.91)],light,max(.40,r0*.48))
            if index in (1,3,5) and not end:
                c.oval((r0*.28,L*.55),.42,.70,light,None)


def _flow_points(root, length, drift, amplitude, phi, oral, lash):
    """Sample a continuously curved, free-ended filament, never a foot IK.

    Phase lag grows towards the tip. All strands share the body movement and
    swim drift, but their lengths and phases differ to avoid marching pairs.
    Lashing progressively redirects the distal strand; its root still hangs
    vertically from inside the bell.
    """
    count = _link_count(oral)
    points=[]
    for i in range(count+1):
        u=i/count
        envelope = math.sin(math.pi*.5*u)**1.25
        wave = amplitude*envelope*math.sin(phi-5.7*u)
        x = root[0] + drift*u**1.6 + wave
        y = root[1] + length*u
        if lash:
            x += 32*lash*u**1.65
            y -= 17*lash*u**2.1
        points.append((x,y))
    return points


def _pose(anim, i, n, view='quarter_right'):
    t = phase(i,n,anim in LOOPS)
    w = math.tau*t
    swim = anim in ('swim','swim_idle')
    air = anim in ('jump','fall')
    moving = anim in ('walk','run')
    wind = track(t,[(0,0),(.8,1),(1,1)]) if anim=='windup' else 0.
    attack = track(t,[(0,0),(.22,-.35),(.46,1),(.68,.8),(1,0)]) if anim=='attack_side' else 0.
    hurt = math.sin(math.pi*t) if anim=='hit' else 0.
    death = track(t,[(0,0),(1,1)]) if anim=='death' else float(anim=='death_idle')
    # Pulsing contraction and recoil, rather than alternating planted legs.
    # The run cycle is a stronger pulse with all tentacles gathering together.
    stroke = .5+.5*math.cos(w)
    cx = 72+3*attack-3*hurt
    cy = 76.5 + 1.5*math.sin(w) - 3*wind - 2*max(0,attack)
    degrees = 1.5*math.sin(w+.5)+4*attack-6*hurt
    contraction = 1.0+.12*math.cos(w-.5)-.25*wind+.16*max(0,attack)
    if moving:
        cy = 77.5 - (5.0 if anim=='walk' else 8.0)*stroke
        degrees = 2.5*math.sin(w)+(1.5 if anim=='run' else 0.)
        contraction = .77+.40*stroke
    if swim:
        cy = 70+3.6*math.cos(w)
        degrees = (8+3*math.sin(w-.6)) if anim=='swim' else 2.5*math.sin(w)
        contraction=.80+.37*stroke
    if air: cy -= 8+3*math.sin(math.pi*t)
    if anim=='notice':cy -= 4*math.sin(math.pi*t)
    if death:
        cy = (1-death)*cy + death*145
        degrees += 9*death
        contraction=1-.63*death
    at=(cx,cy)
    c = PartScene(sys.modules[__name__],subpixel=True)
    wide = _mantle_width(view)
    # Move the lower rim towards the centre of the projected box opening.
    # Printed front markings remain in their original physical orientation.
    offset = 4.0 if view=='quarter_right' else -4.0 if view=='quarter_left' else 0.
    rim=add(at,rot((offset,0),degrees))
    for j,(rx,ry,rest,lag,palette,oral) in enumerate(CHAINS):
        root=add(rim,rot((rx*wide,ry*contraction),degrees))
        phi = w-lag
        amplitude = (3.7 if oral else 6.0) + (1.2 if swim else 0.)
        drift = 1.5*math.sin(phi-.5)
        length = rest*(.965+.035*math.cos(w-.35*lag))
        if moving:
            # Shorten/gather the entire curtain during the push, then let it
            # unfurl. Even at floor contact the ends don't support a stance.
            length *= .84+.14*(1-stroke)
            drift -= (8 if anim=='walk' else 16)*(.5+.5*stroke)
            drift -= rx*.21*stroke
            amplitude += 2*stroke
        if swim:
            drift -= (31 if anim=='swim' else 3)*(.82+.18*math.cos(phi))
            length *= (.83 if anim=='swim' else .95)*(.94+.06*math.sin(phi))
        if air:
            length *= .91
            drift -= 8
        if wind:
            length *= 1-.29*wind
            drift -= rx*.35*wind
            amplitude += 2.0*wind
        lash = 0.
        if attack:
            if j in (3,9,10):
                lash = max(0,attack)*(0.78+.07*(j%3))
                drift += 5*attack
                if attack>.55: palette=STING
            else:
                drift -= 5*attack
            length *= 1-.12*abs(attack)
        if death:
            length = (1-death)*length + death*(8 if not oral else 4)
            drift = (1-death)*drift + death*rx*.40
            amplitude *= 1-death
        if not swim and not air:
            # Keep the longest free tips just above the common ground line.
            # Varying natural lengths preserve a dangling curtain rather than
            # rows of feet all reaching the exact same height.
            length = min(length, GROUND-root[1]-3.0-(j%3)*1.3)
        # Leave room for the curves and their tapered raster overlaps.
        # This keeps the extreme swim and sting poses inside the frame.
        margin = 8.0+amplitude
        drift = max(margin-root[0], min(FRAME_SIZE[0]-margin-root[0],drift))
        lash = min(lash, max(0., (FRAME_SIZE[0]-margin-root[0]-max(0.,drift))/32.))
        points = _flow_points(root,max(2.0,length),drift,amplitude,phi,oral,lash)
        for k in reversed(range(_link_count(oral))):
            _link(c,f'tentacle_{j}_{k}',points[k],points[k+1],k,palette,oral)
    _mantle(c,rim,degrees,contraction,view)
    eyes = not (death>.6 or hurt>.45 or (anim=='idle' and i==n-2))
    _draw_bell(c,at,degrees,view,eyes)
    return c.finish()


def render_frame(anim,i,n):
    if anim=='turnaround':
        view=('left','quarter_left','front','quarter_right','right')[i]
        return _pose('idle',0,12,view)
    return _pose(anim,i,n)


TRACK_PARENTS={'mantle':'bell'}
for j,(_,_,_,_,_,oral) in enumerate(CHAINS):
    for k in range(_link_count(oral)):
        TRACK_PARENTS[f'tentacle_{j}_{k}']='mantle' if k==0 else f'tentacle_{j}_{k-1}'


def render(out_dir, **opts):
    del opts
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
                               track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)] + list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
