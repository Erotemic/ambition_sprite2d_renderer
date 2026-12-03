"""Deterministic, offline flock trajectories for part-based animation.

Separation, alignment and cohesion depend on the current neighbors, not on
assigned home positions. The soft ellipsoidal boundary is only a containment
force. Loop closure blends two overlapping portions of the simulated track;
this is an authoring-time operation, not a runtime simulation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class FlockSettings:
    radii: tuple[float, ...] = (44., 36., 40.)
    neighbor_radius: float = 27.
    separation_radius: float = 17.
    speed: float = 43.
    separation: float = 610.
    alignment: float = 1.9
    cohesion: float = 1.1
    wander: float = 270.
    boundary: float = 480.
    centering: float = 2.5
    projected_separation: float = 120.
    projected_radius: float = 10.
    hz: int = 120


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-9)


def steering(positions, velocities, settings):
    """Local interactions; the caller supplies any boundary or ambient flow."""
    delta = positions[None, :, :] - positions[:, None, :]
    dist = np.linalg.norm(delta, axis=-1)
    np.fill_diagonal(dist, np.inf)
    near = np.maximum(0., 1. - dist / settings.neighbor_radius)
    weight = near.sum(axis=1, keepdims=True)
    alignment = (near @ velocities - velocities * weight) / np.maximum(weight, 1.)
    cohesion = (near[:, :, None] * delta).sum(axis=1) / np.maximum(weight, 1.)
    close = np.maximum(0., 1. - dist / settings.separation_radius)
    direction = delta / np.maximum(dist[:, :, None], 1.e-6)
    separation = -(close[:, :, None] ** 2 * direction).sum(axis=1)
    return (settings.separation * separation + settings.alignment * alignment
            + settings.cohesion * cohesion)


def _simulate(count, settings, seed, steps):
    rng = np.random.default_rng(seed)
    radii = np.asarray(settings.radii)
    dims = len(radii)
    # Uniform initial fill, including the interior; no rings or cohorts.
    p = _unit(rng.normal(size=(count, dims))) * rng.random((count, 1)) ** (1. / dims) * radii * .83
    v = _unit(rng.normal(size=p.shape)) * settings.speed
    noise = _unit(rng.normal(size=p.shape))
    target_speed = settings.speed * rng.uniform(.77, 1.22, (count, 1))
    dt = 1. / settings.hz
    out = np.empty((steps + 1, count, dims))
    out[0] = p
    for i in range(steps):
        noise = _unit(.92 * noise + .38 * rng.normal(size=noise.shape))
        force = steering(p, v, settings) + settings.wander * noise
        force -= settings.centering * p
        # In sprite projection, a small amount of extra separation keeps
        # foreground and background bodies from becoming a solid pile.
        if settings.projected_separation and dims > 2:
            delta = p[None, :, :2] - p[:, None, :2]
            distance = np.linalg.norm(delta, axis=-1)
            np.fill_diagonal(distance, np.inf)
            overlap = np.maximum(0., 1. - distance / settings.projected_radius)
            force[:, :2] -= settings.projected_separation * (overlap[:, :, None] ** 2 * _unit(delta)).sum(axis=1)
        q = p / radii
        r = np.linalg.norm(q, axis=1, keepdims=True)
        normal = _unit(p / radii**2)
        # Steer before reaching the edge, and more strongly outside it.
        outward = np.maximum(0., (v * normal).sum(axis=1, keepdims=True))
        wall = np.maximum(0., (r - .66) / .34)
        force -= normal * (settings.boundary * wall**2 + 5.5 * outward * wall)
        force += _unit(v) * (target_speed - np.linalg.norm(v, axis=1, keepdims=True)) * 5.
        v += force * dt
        v = _unit(v) * np.clip(np.linalg.norm(v, axis=1, keepdims=True), target_speed * .48, target_speed * 1.55)
        p += dt * v
        # The soft wall normally does the work. This last-resort radial
        # projection only prevents an escaped insect from leaving the frame.
        r = np.linalg.norm(p / radii, axis=1, keepdims=True)
        excess = r[:, 0] > 1.
        if np.any(excess):
            p[excess] /= r[excess]
            normal = _unit(p[excess] / radii**2)
            v[excess] -= 1.6 * np.maximum(0., (v[excess] * normal).sum(axis=1, keepdims=True)) * normal
        out[i + 1] = p
    return out


def flock_loop(count: int, seconds: float, *, settings=FlockSettings(), seed: int = 0):
    """Return periodic positions, shape (steps, insects, dimensions).

    Choose the least displaced seam from a longer deterministic simulation.
    The final overlap blends the last trajectory into the actual trajectory
    immediately preceding the first sample. Positions and velocities meet at
    the seam. There are no persistent per-agent anchors or orbit angles.
    """
    n = max(8, round(seconds * settings.hz))
    blend = max(3, round(n * .42))
    warm = settings.hz * 3
    search = settings.hz * 5
    sim = _simulate(count, settings, seed, warm + search + n + blend)
    # Favor a seam where the same insects already occupy nearby positions.
    candidates = range(warm, warm + search, max(1, settings.hz // 15))
    def cost(start):
        diff = sim[start + n - blend:start + n] - sim[start - blend:start]
        return float(np.mean(diff**2))
    start = min(candidates, key=cost)
    result = sim[start:start + n].copy()
    # A quintic crossfade preserves the velocity at both ends.
    u = np.arange(blend, dtype=float) / blend
    k = (u**3 * (10. - 15. * u + 6. * u**2))[:, None, None]
    result[-blend:] = (1. - k) * result[-blend:] + k * sim[start-blend:start]
    # Overlap can shrink spread, so correct only that small density loss
    # about the instantaneous centroid. Do not attach insects to homes.
    def rms(p):
        return np.sqrt(np.mean((p-p.mean(axis=1, keepdims=True))**2, axis=(1,2)))
    base = rms(sim[start:start+n])
    base[-blend:] = (1.-k[:,0,0]) * base[-blend:] + k[:,0,0] * rms(sim[start-blend:start])
    center = result.mean(axis=1, keepdims=True)
    spread = rms(result)
    gain = np.clip(base / np.maximum(spread, 1.e-6), 1., 1.35)
    result = center + (result-center) * gain[:, None, None]
    r = np.linalg.norm(result / np.asarray(settings.radii), axis=-1, keepdims=True)
    result /= np.maximum(1., r)
    result.flags.writeable = False
    return result


def sample_loop(track, phase):
    """Sample a periodic path and its tangent using cyclic cubic interpolation."""
    s = (phase % 1.) * len(track)
    i = math.floor(s)
    u = s - i
    a, b, c, d = (track[(i+j) % len(track)] for j in (-1, 0, 1, 2))
    # Catmull-Rom interpolation (unit sample spacing), with its derivative.
    m = .5 * (c-a)
    q = 2.*a - 5.*b + 4.*c - d
    r = -a + 3.*b - 3.*c + d
    return b + u*m + .5*u*u*q + .5*u**3*r, m + u*q + 1.5*u*u*r
