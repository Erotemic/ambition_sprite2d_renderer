"""A wooden, sail-driven walker for the Automaton Dimension.

The legs use the Jansen linkage proportions. The two rigid triangles and
four connecting links keep their lengths for the full crank cycle. Eight
cranks have fixed phase offsets. No foot target drives the mechanism.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring.jansen import JansenLinkage
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, direction_degrees, frame_phase, rotate_point, sub
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._western_mechanics import paint_part

TARGET_NAME = 'strandbeest'
FRAME_SIZE = (520, 284)
CX, GROUND = 260., 265.
SCALE = 1.15
# The foot radius is included in the contact height.
AXLE_Y = GROUND - 91.834 * SCALE - 4.5
STATIONS = (143., 232., 321., 410.)
FAR_STAGGER = 19.
BODY_BOX = (50., 12., 475., GROUND+1.)
BASE_ROWS = [('idle', 1, 150), ('walk', 32, 48)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
TWEENS = ['walk', 'walk~mirrored']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Strandbeest'},
    'body': {'body_plan': 'Multileg', 'body_kind': 'Wide', 'mass_class': 'Heavy',
             'locomotion_hint': 'Walk', 'traits': ['automaton', 'wooden', 'linkage', 'walker']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'tags': ['automaton', 'wooden', 'wind-driven', 'strandbeest', 'prototype'],
    'authoring_description': 'Eight phase-offset Jansen legs support an open frame. The crank drives two rigid triangular trusses and four links in each leg. Wooden rods and dowels form the frame. Cloth sails move above the frame.',
    'gameplay_description': 'Locomotion art prototype. Movement speed, collision and AI are not assigned.',
    'animation_bindings': {'default': {'animation': 'idle', 'events': []},
                           'locomotion.walk': {'animation': 'walk', 'events': []}},
}

# Keep the original proportions for the first species.
JANSEN = JansenLinkage()
RODS = JANSEN.rod_lengths


def solve_leg(theta):
    return JANSEN.solve(theta)


def leg_points(phase, station, far=False):
    """Convert a crank pose to scene coordinates without changing lengths."""
    # A decreasing angle moves the planted foot toward the rear (+x forward).
    theta = -math.tau * (phase + station/4. + (1/8. if far else 0.))
    x = STATIONS[station] + (FAR_STAGGER if far else 0.)
    return {k: (x + SCALE*p[0], AXLE_Y - SCALE*p[1])
            for k, p in solve_leg(theta).items()}


# Light wood on the near side and shaded wood on the far side.
INK = '#493628'
WOOD = '#c79b5c'
WOOD_L = '#ebce93'
WOOD_D = '#916536'
FAR = '#9e825c'
FAR_L = '#c1a87a'
FAR_D = '#725b42'
RAIL = '#ad7e47'
RAIL_L = '#d9b77b'
RAIL_D = '#80552e'
CORD = '#947451'
CORD_L = '#e1c7a0'
CLOTH = '#f2e5c4'
CLOTH_L = '#fff3d7'
CLOTH_D = '#d1bd91'
SEAM = '#b5a17e'


def timber(c, a, b, width, far=False, *, frame=False):
    """Draw a wood rod with a narrow shaded edge and grain."""
    dark, fill, light = ((RAIL_D, RAIL, RAIL_L) if frame else
                         (FAR_D, FAR, FAR_L) if far else (WOOD_D, WOOD, WOOD_L))
    length = math.dist(a, b)
    if length == 0:
        return
    u = ((b[0]-a[0])/length, (b[1]-a[1])/length)
    n = (-u[1], u[0])

    def pt(t, r):
        return add(a, (u[0]*length*t+n[0]*r, u[1]*length*t+n[1]*r))

    c.poly([pt(0,-width),pt(1,-width),pt(1,width),pt(0,width)], fill, INK, 1.2)
    c.poly([pt(0,width*.35),pt(1,width*.35),pt(1,width),pt(0,width)], dark, None)
    c.line([pt(.04,-width*.58),pt(.96,-width*.58)], light, .9)
    if width >= 3.2 and length >= 18:
        c.line([pt(.15,width*.1),pt(.42,-width*.08),pt(.70,width*.12)], dark, .65)
        c.line([pt(.73,-width*.15),pt(.88,-width*.28)], dark, .55)


def wooden_pivot(c, p, radius, far=False):
    """Draw the exposed end grain of a wooden washer and axle pin."""
    fill, light, dark = (FAR,FAR_L,FAR_D) if far else (WOOD,WOOD_L,WOOD_D)
    c.disk(p, radius, fill, INK, 1.)
    c.line([add(p,(-radius*.63,-radius*.14)),add(p,(-radius*.44,-radius*.48)),
            add(p,(-radius*.05,-radius*.70)),add(p,(radius*.34,-radius*.57))],light,.8)
    c.disk(p, radius*.40, dark, INK, .65)
    c.line([add(p,(-radius*.15,-radius*.17)),add(p,(radius*.13,-radius*.10))],light,.65)


def lashing(c, p, radius, angle=0.):
    """Draw cord wraps at a fixed joint, not across a rotating joint."""
    def pt(x,y):
        return add(p,rotate_point((x,y),angle))
    c.poly([pt(-radius,-radius*.68),pt(radius,-radius*.68),
            pt(radius,radius*.68),pt(-radius,radius*.68)], CORD, INK, .8)
    for k in (-.75,-.25,.25,.75):
        x = k*radius
        c.line([pt(x-.8,-radius*.62),pt(x+.8,radius*.62)], CORD_L, 1.15)
    c.line([pt(-radius*.8,radius*.52),pt(radius*.83,-radius*.52)], CORD_L, 1.)


def bar(c, length, width, far=False, *, frame=False, cap=0.):
    timber(c, (0.,0.), (length,0.), width, far, frame=frame)
    for x in (0., length):
        wooden_pivot(c, (x,0.), width+1., far)
    if cap:
        wooden_pivot(c, (0.,0.), cap, far)


def local_triangle(a, b, third):
    q = leg_points(0., 0)
    angle = direction_degrees(q[a], q[b])
    return ((0., 0.), (math.dist(q[a], q[b]), 0.),
            rotate_point(sub(q[third], q[a]), -angle))


UPPER = local_triangle('A', 'X', 'V')
LOWER = local_triangle('W', 'U', 'T')


def triangle(c, points, far, lower=False):
    a, b, d = points
    timber(c, a, b, 3.5, far)
    timber(c, b, d, 3.2 if lower else 2.8, far)
    timber(c, d, a, 3.8 if lower else 3.3, far)
    for p in (a, b, d):
        wooden_pivot(c, p, 5.0 if p != d or not lower else 4.5, far)
    if lower:
        # The tip is a rounded wooden skid, not a wheel.
        c.disk(d, 4.5, FAR_D if far else WOOD_D, INK, .9)
        c.line([add(d,(-2.3,-1.4)),add(d,(1.8,-2.2))], FAR_L if far else WOOD_L, .85)


SAIL_MOUNTS = ((-131.,-39.,.92),(-12.,-45.,1.08),(111.,-39.,.96))


def chassis(c):
    """Draw the open wood frame, with cross braces and cord at fixed joints."""
    left, right = -174., 182.
    # The lower rail carries the crank centers and the stationary leg pivots.
    for x in (-166., -77., 12., 101.):
        timber(c, (x,-38.), (x+44.,8.), 3.3, frame=True)
        timber(c, (x+44.,8.), (x+89.,-38.), 3.3, frame=True)
    timber(c, (left,-38.), (right,-38.), 4.9, frame=True)
    timber(c, (left-6,8.), (right+8,8.), 4.3, frame=True)
    timber(c, (left,-2.), (right, -2.), 3.1, frame=True)
    for x in (-166., -77., 12., 101., 190.):
        lashing(c, (x,-38.), 5., 8.)
    for x in (-122., -33., 56., 145.):
        lashing(c, (x,8.), 4.7, -6.)
    for x in STATIONS:
        # Each stationary pivot and crank has a wooden journal on the frame.
        dx = x-CX
        timber(c, (dx,-38.), (dx,0.), 3.1, frame=True)
        wooden_pivot(c, (dx,0.), 5.5)
    # The end braces taper toward the projecting nose and tail.
    timber(c, (-174.,-38.), (-193.,-24.), 3.2, frame=True)
    timber(c, (-193.,-24.), (-180.,8.), 2.8, frame=True)
    lashing(c, (-193.,-24.), 4.4, 35.)
    timber(c, (182.,-38.), (205.,-50.), 3.5, frame=True)
    timber(c, (205.,-50.), (190.,8.), 3.1, frame=True)
    lashing(c, (205.,-50.), 4.4, -25.)
    for x,y,_ in SAIL_MOUNTS:
        # The socket is part of the fixed frame; the mast can pivot inside it.
        timber(c,(x-7.,-38.),(x+7.,-38.),5.4,frame=True)
        wooden_pivot(c,(x,y),5.1)


def sail(c, scale):
    """Draw a curved cloth sail with sewn panels on a bent wood frame."""
    def pt(x,y):
        return (x*scale,y*scale)

    def poly(points,fill,edge=None,w=1.):
        c.poly([pt(*p) for p in points],fill,edge,w)

    def line(points,fill,w=1.):
        c.line([pt(*p) for p in points],fill,w)

    # The mast rises to the leading tip. The battens keep the cloth open.
    root = (0.,-8.)
    leading = [(-46.,-78.),(-34.,-84.),(-20.,-83.),(-3.,-78.),
               (16.,-68.),(33.,-54.),(47.,-39.),(54.,-24.)]
    trailing = [(43.,-26.),(31.,-25.),(21.,-21.),(12.,-14.),root,
                (-9.,-20.),(-19.,-32.),(-30.,-50.)]
    poly(leading+trailing, CLOTH, INK, 1.35)
    # These panels give the cloth a curved profile without a solid surface.
    poly([leading[0],leading[1],leading[2],leading[3],(-15.,-57.),root,
          (-9.,-20.),(-19.,-32.),(-30.,-50.)], CLOTH_D)
    poly([leading[3],leading[4],leading[5],(13.,-43.),root,(-15.,-57.)], CLOTH_L)
    poly([leading[5],leading[6],leading[7],(43.,-26.),(31.,-25.),(21.,-21.),
          (12.,-14.),root,(13.,-43.)], '#e5d2a9')
    line([leading[1],(-24.,-63.),(-13.,-39.),root], SEAM, .9)
    line([leading[3],(-3.,-58.),(4.,-33.),root], SEAM, .9)
    line([leading[5],(23.,-42.),(14.,-27.),root], SEAM, .9)
    line([leading[6],(39.,-30.),(21.,-21.)], CLOTH_L, .8)
    # Bent spars and light cord bindings at the ends of the fabric.
    for points in (leading, [leading[0],(-30.,-50.),(-15.,-29.),root]):
        line(points, INK, 3.6)
        line(points, WOOD, 2.2)
        line(points, WOOD_L, .8)
    for tip in (leading[3],leading[5],leading[7]):
        timber(c,pt(*root),pt(*tip),1.15,frame=True)
    timber(c,pt(0.,2.),pt(*root),3.2,frame=True)
    for p in (leading[0],leading[3],leading[5],leading[7],root):
        lashing(c,pt(*p),2.35,20.)
    wooden_pivot(c,(0.,0.),4.5)


def frame_at(phase, face=1, *, inspect=False):
    c = PartScene(sys.modules[__name__], subpixel=True)

    def mount(name, at, key, paint, deg=0.):
        pos = (CX + face*(at[0]-CX), at[1])
        paint_part(c, name, pos, (face, key), paint, face, deg*face)

    def leg(station, far):
        q = leg_points(phase, station, far)
        label = ('far' if far else 'near') + str(station) + '_'

        def link(a, b, width, frame=False, cap=0.):
            length = RODS[a, b] * SCALE
            mount(label+a+b, q[a], ('bar', length, width, far, frame, cap),
                  lambda d: bar(d,length,width,far,frame=frame,cap=cap), direction_degrees(q[a],q[b]))

        # Draw the crank, connecting rods and two rigid triangular frames.
        link('O','Z',4.,True,cap=7.)
        link('Z','W',2.7)
        link('A','W',3.2)
        link('V','U',2.8)
        mount(label+'upper',q['A'],('upper',far),lambda d: triangle(d,UPPER,far),
              direction_degrees(q['A'],q['X']))
        mount(label+'lower',q['W'],('lower',far),lambda d: triangle(d,LOWER,far,True),
              direction_degrees(q['W'],q['U']))
        # This rod carries the exposed crank-pin cap.
        link('Z','X',2.6,cap=4.6)

    for j in range(len(STATIONS)):
        leg(j, True)
    mount('chassis',(CX,AXLE_Y),'chassis',chassis)
    for i,(x,y,scale) in enumerate(SAIL_MOUNTS):
        # The sails rock in staggered phases on their mast pivots.
        angle = 5.5*math.sin(math.tau*(phase+i/3.))
        mount(f'sail{i}',(CX+x,AXLE_Y+y),('sail',scale),
              lambda d: sail(d,scale),angle)
    for j in range(len(STATIONS)):
        leg(j, False)
    im = c.finish()
    return (im,c.ops) if inspect else im


def render_frame(row, i, n):
    base = MIRROR_OF.get(row,row)
    t = frame_phase(i,n,loop=True) if base == 'walk' else 0.
    return frame_at(t,-1 if row in MIRROR_OF else 1)


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform = {}
    out = build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h: body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts = publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                                tween_rows=TWEENS,require_parts=True)
    return [Path(out[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if out.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
