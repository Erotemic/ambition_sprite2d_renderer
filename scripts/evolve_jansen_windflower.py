"""Select a Jansen linkage for long strides and six-phase support.

Run from the renderer root: PYTHONPATH=. python scripts/evolve_jansen_windflower.py
The search uses position analysis only. It does not evaluate wind power,
loads, rod collisions or traction. Dimensions remain in Jansen's units.
"""
from dataclasses import asdict
import math
import random

import numpy as np

from ambition_sprite2d_renderer.authoring.jansen import JansenLinkage


def metrics(linkage, samples=120):
    """Measure the foot path and maximum gap of the two lowest feet."""
    if samples % 6:
        raise ValueError('The sample count must be a multiple of six.')
    try:
        poses = [linkage.solve(math.tau*i/samples) for i in range(samples)]
    except ValueError:
        return None
    feet = np.array([q['T'] for q in poses])
    y = feet[:, 1]
    support = np.sort(y.reshape(6, -1), axis=0)
    return {
        'lift': float(np.ptp(y)),
        'stance_stride': float(np.ptp(feet[y <= y.min()+3., 0])),
        'stride': float(np.ptp(feet[:, 0])),
        'depth': float(-y.min()),
        'gap': float(max(support[0]-y.min())),
        'second': float(max(support[1]-y.min())),
        'joint_step': max(math.dist(p[k], q[k])
                          for p, q in zip(poses, poses[1:]+poses[:1]) for k in p),
    }


def score(m):
    """Reject poor support, extreme foot lift and large joint steps."""
    if (m is None or m['gap'] > .65 or m['second'] > 3.5
            or not 18. <= m['lift'] <= 46. or m['joint_step'] > 7.
            or not 86. <= m['depth'] <= 115.):
        return -math.inf
    return m['stance_stride'] + .4*m['stride'] + .15*m['depth'] - 2*m['gap']



def evolve():
    """Keep the best ten of 64 mutations per generation, for 24 generations."""
    base = JansenLinkage()
    initial = asdict(base)
    rng = random.Random(217)
    population = [(score(metrics(base)), base)]
    seen = {base}
    for _ in range(24):
        batch = list(population)
        for _ in range(64):
            parent = rng.choice(population)[1]
            params = asdict(parent)
            for key in rng.sample(list(params), rng.choice((1, 2, 3))):
                original = initial[key]
                value = params[key] + rng.gauss(0, original*.035)
                params[key] = round(max(original*.82, min(original*1.18, value)), 2)
            child = JansenLinkage(**params)
            if child in seen:
                continue
            seen.add(child)
            value = score(metrics(child))
            if math.isfinite(value):
                batch.append((value, child))
        population = sorted(batch, key=lambda x: x[0], reverse=True)[:10]
    return population[0][1], len(seen)


if __name__ == '__main__':
    best, count = evolve()
    print(f'Compared {count} distinct genomes.')
    print('Original:', metrics(JansenLinkage(), 1440))
    print('Selected:', best)
    print('Selected metrics:', metrics(best, 1440))
