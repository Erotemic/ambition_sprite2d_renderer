"""Articulated frigatebird with reusable flight parts."""
from __future__ import annotations

import sys
from ...authoring.rig import add, rotate_point as rot
from ...core.slash_envelope import convex_hull
from . import _history_americas_kit as A
from ._flight_bird_family import ROWS as BASE_ROWS, LOOPS as BASE_LOOPS, frigate_bill_outlines
from ._flight_bird_variants import FrigateBird, FRIGATE as SPEC

TARGET_NAME = 'frigatebird'
FRAME_SIZE = SPEC.frame
HOOK_FRAMES = 9
HOOK_CONTACT = (3, 4)
ROWS = [('attack_side', HOOK_FRAMES, 65) if row == 'attack_side'
        else ('brain_windup', count, ms) if row == 'windup' else (row, count, ms)
        for row, count, ms in BASE_ROWS]
LOOPS = (BASE_LOOPS - {'windup'}) | {'brain_windup'}
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Frigatebird", "wayfinders", "Avian", "Small", "Light", "Float", ["bird", "seabird", "floating", "pouch"],
    "A great frigatebird of the History dimension's open ocean: black, with long crooked wings, a forked tail and a red "
    "throat pouch puffed up. It glides, lifts its wings high, and swoops at you hooked bill first.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}
ART = FrigateBird(sys.modules[__name__], SPEC)
render_frame = ART.frame
_render_frame = render_frame


def hook_hitbox():
    frames = [{'poly': []} for _ in range(HOOK_FRAMES)]
    hx, hy = SPEC.head
    upper, lower = frigate_bill_outlines(39, 8)
    for i in HOOK_CONTACT:
        pose = ART.pose('attack_side', i, HOOK_FRAMES)
        head, angle = ART.head_placement(pose, 'side')
        hinge = add(head, rot((hx*.77, hy*.04), angle))
        points = [add(hinge, rot(point, angle)) for point in upper]
        points.extend(add(hinge, rot(point, angle+pose.gape*34)) for point in lower)
        frames[i]['poly'] = convex_hull(points)
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame['poly'])}


def render(out_dir, **opts):
    return ART.render(out_dir, rows=ROWS, tween_rows=TWEENS,
                      attack_hitboxes={'attack_side': hook_hitbox()}, **opts)


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
