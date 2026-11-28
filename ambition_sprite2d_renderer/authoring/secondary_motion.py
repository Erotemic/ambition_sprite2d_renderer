"""Deterministic secondary rotation tracks for an existing authored clip.

Drive an accessory with a weighted combination of already evaluated pose
channels. A critically damped follower lags the driver, so the correction
is zero for a stationary driver. Return ordinary rig channel data: no new
runtime state or solver, and the same animation can be evaluated at any time.
"""
from __future__ import annotations

import math
from typing import Mapping

from .rigdoc import sample_channel_spec


def lagged_rotation_track(clip: Mapping, drivers: Mapping[str, float], *,
                          response_seconds: float = 0.12, limit: float = 16.0,
                          bias: float = 0.0, settle_end: bool = False,
                          rest_drivers: Mapping[str, float] | None = None,
                          rest_limit: float = 20.0) -> dict:
    """Bake a bounded lag relative to the given drivers, in degrees.

    Driver gains convert the units of their individual channels to degrees.
    The critically damped response settles for a loop before sampling it;
    one-shots start at rest. Keys use the rig's normalized time conventions.
    The author supplies response time, limit, gains and any directional bias.
    Optional rest_drivers define a bounded equilibrium correction, for example
    opposing torso lean to let a hanging garment follow gravity. The lagged
    driver and equilibrium are independent; neither needs a limb angle.
    """
    if response_seconds <= 0 or limit <= 0 or rest_limit <= 0:
        raise ValueError("secondary motion requires positive response and limit")
    loop = bool(clip.get("loop", True))
    frames = max(1, int(clip["frames"]))
    intervals = frames if loop else max(1, frames - 1)
    frame_seconds = max(0.001, float(clip["duration_ms"]) / 1000)
    duration = intervals * frame_seconds
    # Integrate between authored samples, but publish only the source keys.
    substeps = max(1, min(8, math.ceil(frame_seconds * 60)))
    steps = intervals * substeps
    count = steps if loop else steps + 1
    times = [i / steps for i in range(count)]
    def weighted(channels):
        result = [0.0] * count
        for name, gain in channels.items():
            spec = clip.get("channels", {}).get(name, {"const": 0.0})
            values = [sample_channel_spec(spec, t, loop) for t in times]
            result = [a + gain * b for a, b in zip(result, values)]
        return result

    inputs = weighted(drivers)
    rest = weighted(rest_drivers or {})
    rest = [rest_limit * math.tanh(v / rest_limit) for v in rest]

    def bounded(v):
        return limit * math.tanh(v / limit)

    if max(inputs) - min(inputs) < 1e-8 and max(rest) - min(rest) < 1e-8:
        if not settle_end or loop or abs(bias + rest[0]) < 1e-8:
            return {"const": bounded(bias + rest[0])}
    dt = duration / steps
    omega = 2.0 / response_seconds
    decay = math.exp(-omega * dt)
    pos, vel = inputs[0], 0.0

    def step(target):
        nonlocal pos, vel
        error = pos - target
        slope = vel + omega * error
        pos = target + (error + slope * dt) * decay
        vel = (vel - omega * slope * dt) * decay

    if loop:
        # Warm up a periodic solution, not an arbitrary reset at frame zero.
        for _ in range(max(2, math.ceil(8 * response_seconds / duration))):
            for target in inputs:
                step(target)
    values, keys = [], []
    for i, target in enumerate(inputs):
        if i % substeps == 0:
            t = times[i]
            envelope = 1.0
            if settle_end and not loop:
                u = max(0.0, min(1.0, (1.0 - t) / 0.28))
                envelope = u * u * (3 - 2 * u)
            values.append(round(bounded(pos - target + bias + rest[i]) * envelope, 4))
            keys.append(round(t, 8))
        step(target)
    if max(values) - min(values) < 1e-5:
        return {"const": values[0]}
    return {"keys": [[t, v, "linear"] for t, v in zip(keys, values)]}
