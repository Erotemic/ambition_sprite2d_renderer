"""Use the same distance for the ankle targets and the animation clock."""
from dataclasses import replace

from ....authoring.surface_gait import sample_step

# Distance, contact time as a part of one cycle, and lift in drawing units.
STEPS = {"walk": (640., .51, 58.), "run": (1300., .32, 165.), "sprint": (1800., .23, 190.)}


def on_path(pose, row, phase):
    if row not in STEPS:
        return pose
    distance, contact, lift = STEPS[row]

    def ankle(t):
        x, up, pitch = sample_step(t, 0., distance * contact / 2., lift,
                                   stance=contact, pitch_per_lift=.21)
        return x, pitch, up

    return replace(pose, stance=(ankle(phase), ankle(phase + .5)))


def travel(scale, *, sprint=False):
    return {row: values[0] * scale for row, values in STEPS.items() if sprint or row != "sprint"}
