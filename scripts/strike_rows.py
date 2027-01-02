"""The one strike of a resident who has no kit, as a row of a rig.

The game stretches the row over the blow of `bare_hands`: it winds up for 41% of
the time, hits until 51%, and then recovers. `strike` puts the poses of a
builder on those beats.
"""
from __future__ import annotations

#: (time, which pose): 0 is how the figure stands, 1 is drawn back, 2 is the hit.
BEATS = ((0.0, 0), (0.20, 1), (0.34, 1), (0.415, 2), (0.56, 2), (1.0, 0))


def keyed(*keys) -> str:
    """An expression of `t` that goes through the (time, value) `keys`, eased."""
    out = f"({keys[-1][1]})"
    for (t0, v0), (t1, v1) in reversed(list(zip(keys, keys[1:]))):
        out = f"(({v0}) + ({v1} - ({v0}))*(lambda u: u*u*(3-2*u))((t-{t0})/{t1 - t0:.4f}) if t <= {t1} else {out})"
    return out


def beats(rest, back, hit) -> str:
    return keyed(*((t, (rest, back, hit)[k]) for t, k in BEATS))


def strike(poses: dict, **fixed) -> dict:
    """`poses`: the turns of a bone, drawn back and at the hit. Each starts and
    ends at 0. `fixed`: channels that are expressions already."""
    return {"loop": False, "frames": 10, "duration_ms": 74,
            "channels": {**{name: {"expr": beats(0, *pair)} for name, pair in poses.items()}, **fixed}}


def planted(thigh, shin) -> tuple:
    """The turns of a foot that stays flat under these of its leg."""
    return tuple(-(a + b) for a, b in zip(thigh, shin))


def step(near, far, near_shin=(0, 0), far_shin=(0, 0), names=("leg_u", "leg_l", "foot")) -> dict:
    """A step into the blow, both feet flat."""
    u, l, f = names
    return {f"near_{u}": near, f"far_{u}": far, f"near_{l}": near_shin, f"far_{l}": far_shin,
            f"near_{f}": planted(near, near_shin), f"far_{f}": planted(far, far_shin)}
