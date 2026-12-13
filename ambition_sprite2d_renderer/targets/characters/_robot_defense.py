"""Shared *timing*, not shared anatomy, for civilian robots' defensive strikes.

Every model authors the motion of its own joints/hull. The active window is
also exposed in actor metadata; simulation owns actual hit detection.
"""
from dataclasses import dataclass

ATTACK_ROW = ('attack_side', 12, 65)
ATTACK_FIRST = 5
ATTACK_END = 7


@dataclass(frozen=True)
class StrikePose:
    windup: float = 0.
    extension: float = 0.


def _smooth(a, b, t):
    u = min(1., max(0., (t-a)/(b-a)))
    return u*u*(3-2*u)


def strike_pose(row, t):
    """Retract, strike, recover. t is the inclusive discrete pose phase.

    Both authored contact frames are fully extended; recovery never loops.
    The clip's physical movement, if any, belongs to the native action.
    """
    if row != ATTACK_ROW[0]:
        return StrikePose()
    return StrikePose(
        _smooth(0., .28, t)*(1-_smooth(.28, .45, t)),
        _smooth(.28, .45, t)*(1-_smooth(.55, .95, t)),
    )


def melee_binding(target):
    n = ATTACK_ROW[1]
    return {'animation': ATTACK_ROW[0], 'events': [
        {'t': ATTACK_FIRST/n, 'event': 'hitbox_active_start', 'source': target+'.defense'},
        {'t': ATTACK_END/n, 'event': 'hitbox_active_end', 'source': target+'.defense'},
    ]}


def defense_preset(target, family):
    """Named game catalog kits; the catalog owns their runtime interpretation."""
    if target == 'robot_sweep' or family == 'wheel_robot':
        return 'civic_robot_ram'
    if family == 'hover_robot':
        return 'civic_robot_hover_clamp'
    if family == 'tripod_robot':
        return 'civic_robot_head_shove'
    if family == 'robot_dog':
        return 'civic_robot_dog_paw' if target == 'robot_trek' else 'civic_robot_dog_shove'
    if family == 'multiarm_robot' or target == 'robot_patch':
        return 'civic_robot_tool_shove'
    return 'civic_robot_punch'
