"""Dune Strandbeest: a low wooden walker with two battened lug sails."""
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

TARGET_NAME = 'strandbeest_dune'
FRAME_SIZE = (600, 240)
CX, GROUND = 300., 222.
SCALE = .92
# Select for high swing clearance with eight evenly phased legs.
# See scripts/evolve_jansen_dune.py for the search and its constraints.
JANSEN = JansenLinkage(a=37.3, d=41.04, e=56.24, f=39.31, g=35.49,
                      h=67.31, i=45.13, j=50.28, l=7.45)
RODS = JANSEN.rod_lengths
AXLE_Y = GROUND - 90.702 * SCALE - 4.5
STATIONS = (145., 255., 365., 475.)
FAR_STAGGER = 19.
PIVOT_Y = JANSEN.l * SCALE
BODY_BOX = (35., 12., 565., GROUND+4.)
BASE_ROWS = [('idle', 1, 150), ('walk', 64, 24)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
TWEENS = ['walk', 'walk~mirrored']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Dune Strandbeest'},
    'body': {'body_plan': 'Multileg', 'body_kind': 'Wide', 'mass_class': 'Heavy',
             'locomotion_hint': 'Walk', 'traits': ['automaton', 'wooden', 'linkage', 'walker']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'tags': ['automaton', 'wooden', 'wind-driven', 'strandbeest', 'prototype'],
    'authoring_description': 'A low wood frame with eight Jansen legs and two battened cloth lug sails. The selected linkage dimensions give a high foot clearance during the return stroke.',
    'gameplay_description': 'Locomotion art prototype. Movement speed, collision and AI are not assigned.',
    'animation_bindings': {'default': {'animation': 'idle', 'events': []},
                           'locomotion.walk': {'animation': 'walk', 'events': []}},
}


def leg_points(phase, station, far=False):
    theta = -math.tau * (phase + station / len(STATIONS) + (1/8 if far else 0.))
    x = STATIONS[station] + (FAR_STAGGER if far else 0.)
    return {k: (x + SCALE*p[0], AXLE_Y - SCALE*p[1])
            for k, p in JANSEN.solve(theta).items()}


UPPER = local_triangle(leg_points(0., 0), 'A', 'X', 'V')
LOWER = local_triangle(leg_points(0., 0), 'W', 'U', 'T')
SAIL_MOUNTS = ((-105., -31., 1.), (112., -31., .88))


def chassis(c):
    """Draw two shallow arched rails and the fixed leg pivot supports."""
    # The lower rail carries both rows of stationary leg pivots.
    top = [(-226., -9.), (-196., -26.), (-140., -31.), (-78., -34.),
           (0., -26.), (78., -34.), (140., -31.), (196., -26.), (230., -11.)]
    bottom = [(-226., -9.), (-207., PIVOT_Y), (208., PIVOT_Y), (230., -11.)]
    for rail in (top, bottom):
        for a, b in zip(rail, rail[1:]):
            timber(c, a, b, 4.6, frame=True)
    # Each bay has a low diagonal brace and a narrow, continuous axle rail.
    for a, b in zip(top[1:-2], top[2:-1]):
        x = (a[0]+b[0])/2
        foot = (x, PIVOT_Y)
        timber(c, a, foot, 2.7, frame=True)
        timber(c, foot, b, 2.7, frame=True)
        lashing(c, foot, 4.4, 5.)
    timber(c, (-207., 0.), (208., 0.), 2.6, frame=True)
    for x, y in top[1:-1]:
        lashing(c, (x, y), 4.3, 8.)
    # Show the wooden dowel ends of the fixed pivots and crank supports.
    for station in STATIONS:
        for stagger in (FAR_STAGGER, 0.):
            x = station + stagger - CX
            a = x - JANSEN.a*SCALE
            wooden_pivot(c, (a, PIVOT_Y), 4.5, bool(stagger))
            wooden_pivot(c, (x, 0.), 5., bool(stagger))
    # The sockets hold the sail masts. Lash the sockets to the upper rail.
    for x, y, _ in SAIL_MOUNTS:
        timber(c, (x-8., y), (x+8., y), 5.0, frame=True)
        lashing(c, (x, y), 5.5, 4.)
    for p in (top[0], top[-1]):
        lashing(c, p, 4., 30.)


CLOTH = '#e8d5a6'
CLOTH_L = '#f8e9c5'
CLOTH_D = '#bfa472'
OCHRE = '#b6814d'
OCHRE_L = '#d7a972'
SEAM = '#a48a62'


def lug_sail(c, scale, aft=False):
    """Draw a raked mast, a curved yard and three cloth panels."""
    def pt(x, y):
        return (x*scale, y*scale)

    def poly(points, fill, edge=None, w=1.):
        c.poly([pt(*p) for p in points], fill, edge, w)

    def line(points, fill, w=1.):
        c.line([pt(*p) for p in points], fill, w)

    # The yard rises toward the bow. The cloth hangs below it on battens.
    head = [(-90., -63.), (-50., -75.), (-8., -80.), (32., -77.), (74., -67.)]
    middle_a = [(-77., -47.), (-40., -56.), (0., -60.), (41., -56.), (80., -45.)]
    middle_b = [(-61., -30.), (-29., -37.), (7., -39.), (47., -35.), (77., -26.)]
    foot = [(-38., -16.), (-12., -19.), (17., -20.), (45., -18.), (69., -12.)]
    # A thin mast is visible above and below the cloth.
    timber(c, pt(0., 4.), pt(-22., -84.), 2.8, frame=True)
    # Fill each panel with two shades, then add woven seams and the battens.
    for i, (a, b) in enumerate(zip((head, middle_a, middle_b),
                                  (middle_a, middle_b, foot))):
        band = (i == 1 if aft else i == 2)
        base = OCHRE if band else CLOTH
        light = OCHRE_L if band else CLOTH_L
        shade = '#9c6a3c' if band else CLOTH_D
        poly(a + b[::-1], base, INK, 1.1)
        poly(a[:3] + b[:3][::-1], light)
        poly(a[3:] + b[3:][::-1], shade)
        # Seam strips follow the curve of the sewn cloth.
        for j in (1, 3):
            line([a[j], ((a[j][0]+b[j][0])/2+2, (a[j][1]+b[j][1])/2), b[j]],
                 SEAM, .75)
        line([(a[0][0]+4, a[0][1]+4), (b[0][0]+4, b[0][1]-3)], SEAM, .75)
    # The bent yard and three battens keep the cloth shape.
    for i, points in enumerate((head, middle_a, middle_b, foot)):
        line(points, INK, 3.6 if i == 0 else 2.3)
        line(points, WOOD, 2.3 if i == 0 else 1.4)
        line(points, WOOD_L, .75)
        for j in (0, 2, 4):
            lashing(c, pt(*points[j]), 2.1 if i == 0 else 1.6, 15.)
    # Cord stays connect the ends of the lowest spar to the base of the mast.
    line([foot[0], (0., -3.), foot[-1]], INK, 1.15)
    line([foot[0], (0., -3.), foot[-1]], '#c8ad7c', .65)
    wooden_pivot(c, (0., 0.), 4.5)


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
    for i, (x, y, scale) in enumerate(SAIL_MOUNTS):
        angle = 4.*math.sin(math.tau*(phase + i/2.))
        mount(f'sail{i}', (CX+x, AXLE_Y+y), ('sail', i),
              lambda d: lug_sail(d, scale, aft=bool(i)), angle)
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
