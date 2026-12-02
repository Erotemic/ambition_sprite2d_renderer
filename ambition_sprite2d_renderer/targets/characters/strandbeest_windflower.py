"""Windflower Strandbeest: a tall six-legged windwheel walker."""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring.jansen import JansenLinkage
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._strandbeest_common import (INK, WOOD, WOOD_L, draw_leg, lashing,
                                 local_triangle, timber, wooden_pivot)
from ._western_mechanics import paint_part

TARGET_NAME = 'strandbeest_windflower'
FRAME_SIZE = (440, 440)
CX, GROUND = 220., 420.
SCALE = 1.42
# Selected for long near-ground strokes with six uniformly phased legs.
# See scripts/evolve_jansen_windflower.py.
JANSEN = JansenLinkage(a=37.4, b=41.5, c=41.29, d=39.66, e=57.85,
                      f=39.64, g=37.01, h=66.22, i=52.83, j=49.47,
                      k=61.84, l=8.05, m=17.)
RODS = JANSEN.rod_lengths
AXLE_Y = GROUND - 95.3814 * SCALE - 4.5
STATIONS = (166., 260., 350.)
FAR_STAGGER = 18.
PIVOT_Y = JANSEN.l * SCALE
BODY_BOX = (6., 14., 402., GROUND+3.)
BASE_ROWS = [('idle', 1, 150), ('walk', 48, 32)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
TWEENS = ['walk', 'walk~mirrored']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Windflower Strandbeest'},
    'body': {'body_plan': 'Multileg', 'body_kind': 'Tall', 'mass_class': 'Heavy',
             'locomotion_hint': 'Walk', 'traits': ['automaton', 'wooden', 'linkage', 'walker']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'tags': ['automaton', 'wooden', 'wind-driven', 'strandbeest', 'prototype'],
    'authoring_description': 'A six-legged wood and cord trestle carries a five-bladed cloth windwheel. Evolved linkage proportions extend the near-ground stride. The wheel is synchronized with the cranks in the authored gait; wind and traction are not simulated.',
    'gameplay_description': 'Locomotion art prototype. Movement speed, collision and AI are not assigned.',
    'animation_bindings': {'default': {'animation': 'idle', 'events': []},
                           'locomotion.walk': {'animation': 'walk', 'events': []}},
}


def leg_points(phase, station, far=False):
    theta = -math.tau * (phase + station / len(STATIONS) + (1/6 if far else 0.))
    x = STATIONS[station] + (FAR_STAGGER if far else 0.)
    return {k: (x + SCALE*p[0], AXLE_Y - SCALE*p[1])
            for k, p in JANSEN.solve(theta).items()}


UPPER = local_triangle(leg_points(0., 0), 'A', 'X', 'V')
LOWER = local_triangle(leg_points(0., 0), 'W', 'U', 'T')
ROTOR = (0., -153.)
DRIVE = (STATIONS[1]-CX, 0.)
PULLEY_RADIUS = 17.5
CLOTH = '#ead9ac'
CLOTH_L = '#fff0cc'
CLOTH_D = '#c7aa79'
BLUE = '#849a91'
BLUE_L = '#b2c4b1'
BLUE_D = '#607d75'
SEAM = '#a68a62'
CORD = '#96744b'
CORD_L = '#e0c29b'


def chassis(c):
    """A braced wooden trestle; the two fixed pivots have separate journals."""
    base_y = PIVOT_Y
    left, right = -124., 153.
    shoulders = [(-93., -44.), (-42., -102.), ROTOR,
                 (57., -91.), (113., -35.)]
    # Three-sided truss tower and its lower rail.
    for a, b in zip([(left, base_y)]+shoulders, shoulders+[(right, base_y)]):
        timber(c, a, b, 4.6, frame=True)
    for a, b in [((-93., -44.), (113., -35.)),
                 ((-42., -102.), (57., -91.)),
                 ((-93., -44.), (57., -91.)),
                 ((-42., -102.), (113., -35.)),
                 ((-93., -44.), (0., base_y)),
                 ((0., base_y), (113., -35.))]:
        timber(c, a, b, 3.2, frame=True)
    timber(c, (left, base_y), (right, base_y), 5., frame=True)
    timber(c, (left+9., 0.), (right, 0.), 3.1, frame=True)
    for x in STATIONS:
        for stagger in (FAR_STAGGER, 0.):
            dx = x+stagger-CX
            wooden_pivot(c, (dx-JANSEN.a*SCALE, base_y), 4.8, bool(stagger))
            wooden_pivot(c, (dx, 0.), 5.4, bool(stagger))
    for p in shoulders+[(left, base_y), (right, base_y), (0., base_y)]:
        lashing(c, p, 5., 22.)
    # A projecting wooden axle journal at the crown supports the windwheel.
    timber(c, (-14., -153.), (14., -153.), 5.8, frame=True)
    wooden_pivot(c, ROTOR, 10.)


def belt(c):
    """A cord loop linking equal-radius upper and lower wooden pulleys."""
    dx, dy = DRIVE[0]-ROTOR[0], DRIVE[1]-ROTOR[1]
    length = math.hypot(dx, dy)
    nx, ny = -dy/length, dx/length
    for side in (-1., 1.):
        ox, oy = nx*PULLEY_RADIUS*side, ny*PULLEY_RADIUS*side
        pts = [(ROTOR[0]+ox, ROTOR[1]+oy), (DRIVE[0]+ox, DRIVE[1]+oy)]
        c.line(pts, INK, 2.7)
        c.line(pts, CORD, 1.65)
        c.line([(x+.35,y) for x,y in pts], CORD_L, .65)


def pulley(c):
    """A wooden cord wheel with an open spoked center and raised rim."""
    r = PULLEY_RADIUS
    for i in range(5):
        a = math.tau*i/5
        timber(c, (0.,0.), (r*math.cos(a),r*math.sin(a)), 2.7, frame=True)
    rim = [(r*math.cos(math.tau*i/48),r*math.sin(math.tau*i/48)) for i in range(49)]
    c.line(rim, INK, 5.7)
    c.line(rim, WOOD, 3.9)
    c.line([(x*.94,y*.94) for x,y in rim], WOOD_L, 1.)
    wooden_pivot(c, (0.,0.), 6.2)


def windwheel(c):
    """Five asymmetric battened fabric vanes on radial wooden spars."""
    # Vane geometry is drawn in its local frame pointing up, then rotated.
    # The tip is swept, and the trailing edge tapers to the exposed root.
    for i in range(5):
        angle = math.tau*i/5
        cos, sin = math.cos(angle), math.sin(angle)

        def pt(p):
            x,y = p
            return (x*cos-y*sin, x*sin+y*cos)

        def poly(points, fill, edge=None, w=1.):
            c.poly([pt(p) for p in points], fill, edge, w)

        def line(points, fill, w=1.):
            c.line([pt(p) for p in points], fill, w)

        def spar(a,b,w):
            timber(c, pt(a), pt(b), w, frame=True)

        leading = [(0., -26.), (-5., -51.), (-13., -79.), (-20., -106.)]
        trailing = [(10., -32.), (29., -51.), (36., -78.), (26., -97.)]
        # Cloth panels run across the vane, from the rigid leading spar
        # to the curved, lightly supported trailing edge.
        for j in range(3):
            a,b = leading[j:j+2]
            d,e = trailing[j:j+2]
            accent = j == 2
            fill, light, shade = ((BLUE, BLUE_L, BLUE_D) if accent else
                                  (CLOTH, CLOTH_L, CLOTH_D))
            poly([a,b,e,d], fill, INK, 1.2)
            middle_a = ((a[0]+d[0])*.5, (a[1]+d[1])*.5-2.)
            middle_b = ((b[0]+e[0])*.5, (b[1]+e[1])*.5-3.)
            poly([a,b,middle_b,middle_a], light)
            poly([middle_a,middle_b,e,d], fill)
            poly([((a[0]+d[0]*3)/4,(a[1]+d[1]*3)/4),
                  ((b[0]+e[0]*3)/4,(b[1]+e[1]*3)/4),e,d], shade)
            line([middle_a,middle_b], SEAM, .85)
            line([(d[0]-2.,d[1]),(e[0]-2.,e[1])], SEAM, .8)
        # Thin trailing hem and four battens with bindings at the ends.
        line(trailing, INK, 2.2)
        line(trailing, WOOD_L, .9)
        spar((0., 0.), leading[0], 3.6)
        for a,b in zip(leading, leading[1:]):
            spar(a,b,2.6)
        for j,(a,b) in enumerate(zip(leading,trailing)):
            spar(a,b,1.55 if j < 3 else 2.3)
            lashing(c, pt(a), 2.1, math.degrees(angle))
            lashing(c, pt(b), 1.7, math.degrees(angle))
    # Rotor hub is a wooden wheel with a central pin and five lashings.
    pulley(c)
    for i in range(5):
        a = math.tau*i/5
        lashing(c, (11.*math.sin(a),-11.*math.cos(a)), 3.4, math.degrees(a))
    wooden_pivot(c,(0.,0.),7.2)


def frame_at(phase, face=1, *, inspect=False):
    c = PartScene(sys.modules[__name__], subpixel=True)

    def mount(name, at, key, paint, deg=0.):
        pos = (CX + face*(at[0]-CX), at[1])
        paint_part(c, name, pos, (face, key), paint, face, deg*face)

    def leg(station, far):
        draw_leg(mount, leg_points(phase, station, far), RODS, SCALE,
                 UPPER, LOWER, station, far)

    for j in range(len(STATIONS)):
        leg(j, True)
    mount('chassis', (CX, AXLE_Y), 'chassis', chassis)
    mount('cord_loop', (CX, AXLE_Y), 'belt', belt)
    # A 1:1 cord drive keeps the rotor and central crank in phase.
    angle = 360.*(phase + 1/3)
    mount('drive_wheel', (CX+DRIVE[0], AXLE_Y+DRIVE[1]), 'pulley', pulley, angle)
    mount('windwheel', (CX+ROTOR[0], AXLE_Y+ROTOR[1]), 'rotor', windwheel, angle)
    for j in range(len(STATIONS)):
        leg(j, False)
    im = c.finish()
    return (im, c.ops) if inspect else im


def render_frame(row, i, n):
    base = MIRROR_OF.get(row, row)
    phase = frame_phase(i, n, loop=True) if base == 'walk' else 0.
    return frame_at(phase, -1 if row in MIRROR_OF else 1)


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform = {}
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame,
                      out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
                      actor_metadata=ACTOR_METADATA,
                      body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
                      animation_key_map={r: r for r, _, _ in BASE_ROWS},
                      mirror_of=MIRROR_OF, parts=True, frame_transform_out=transform,
                      tween_rows=TWEENS)
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, out, transform,
                                out_dir, tween_rows=TWEENS, require_parts=True)
    return [Path(out[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview',
                                   'canonical', 'canonical_transparent') if out.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
