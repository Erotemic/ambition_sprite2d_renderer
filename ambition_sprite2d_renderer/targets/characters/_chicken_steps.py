"""Foot travel in the drawing units of the two chickens."""
from ...authoring.surface_gait import sample_step

# Distance per cycle, part of the cycle on the ground, and lift.
STEPS = {"walk": (140., .4, 25.), "run": (352., .2, 32.)}


def step(row, t, centre):
    distance, stance, lift = STEPS[row]
    return sample_step(t, centre, distance * stance / 2., lift, stance=stance)


def travel(scale):
    return {row: values[0] * scale for row, values in STEPS.items()}
