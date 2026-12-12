"""Articulated african grey parrot with reusable flight parts."""
from __future__ import annotations

import sys
from ...authoring.rig import add, rotate_point as rot
from ...core.slash_envelope import convex_hull
from . import _history_americas_kit as A
from ._flight_bird_family import ROWS as BASE_ROWS, LOOPS as BASE_LOOPS, parrot_bill_outline
from ._flight_bird_variants import ParrotBird, PARROT as SPEC

TARGET_NAME = 'african_grey_parrot'
FRAME_SIZE = SPEC.frame
PECK_FRAMES = 9
PECK_CONTACT = (3, 4)
ROWS = [('attack_side', PECK_FRAMES, 60) if row == 'attack_side'
        else ('brain_windup', count, ms) if row == 'windup' else (row, count, ms)
        for row, count, ms in BASE_ROWS]
LOOPS = (BASE_LOOPS - {'windup'}) | {'brain_windup'}
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "African Grey Parrot", "kongo", "Avian", "Small", "Light", "Float", ["bird", "parrot", "floating", "swoop"],
    "A grey parrot of the Congo forests in the History dimension's kingdom of Kongo: grey, with pale scalloped feathers, a white "
    "face, a black hooked bill and a bright red tail. It hovers, pulls up with its wings high, then swoops at you and pecks.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = ParrotBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame


def peck_hitbox():
    frames = [{'poly': []} for _ in range(PECK_FRAMES)]
    hx,hy = SPEC.head
    for i in PECK_CONTACT:
        p = ART.pose('attack_side', i, PECK_FRAMES)
        head, angle = ART.head_placement(p, 'side')
        bill = add(head, rot((hx*.77, hy*.04), angle))
        points = [add(bill, rot(point, angle)) for point in parrot_bill_outline(14, 16)]
        frames[i]['poly'] = convex_hull(points)
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame['poly'])}


def render(out_dir, **opts):
    return ART.render(out_dir, rows=ROWS, tween_rows=TWEENS,
                      attack_hitboxes={'attack_side': peck_hitbox()}, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
