"""Fia's long coat hangs from her belt: it is as drawn when she stands, it leaves a leg that comes forward, and the floor stops it."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import fia_v4
from ambition_sprite2d_renderer.targets.characters._cast import cloth
from ambition_sprite2d_renderer.targets.characters._cast.rig import Pose
from ambition_sprite2d_renderer.targets.characters._fia_v4 import drawing, parts

LOOK = drawing.Fia()


def coat(view, **pose):
    stream = pose.pop("stream", 0); v = parts.Placed(LOOK, view, Pose(**pose)); return v, cloth.Hanging(v, v.waist, stream)


def hem(hanging, edges, view="side", i=0):
    outline = drawing.SKIRT[view][i]; bend = hanging.bend(outline, edges); return [bend(q)[:2] for q in outline if q[1] > 440]


@pytest.mark.parametrize("view", ["front", "quarter", "side", "back"])
def test_the_coat_is_as_drawn_while_she_stands(view):
    _, h = coat(view)
    for i, edges in enumerate((h.near, h.far)):
        for q in drawing.SKIRT[view][i] or (): assert math.dist(h.bend(drawing.SKIRT[view][i], edges)(q)[:2], q[:2]) < .01


def test_the_front_edge_falls_behind_a_thigh_that_comes_forward():
    _, rest = coat("side"); _, step = coat("side", legs=((20, 90, 0), (120, 110, 0)))
    assert max(x for x, _ in hem(step, step.near)) < max(x for x, _ in hem(rest, rest.near)) - 40


def test_the_air_takes_the_coat_back():
    _, rest = coat("side"); _, run = coat("side", stream=50); assert min(x for x, _ in hem(run, run.near)) < min(x for x, _ in hem(rest, rest.near)) - 100


@pytest.mark.parametrize("name", list(fia_v4.LOOKS))
def test_her_legs_stay_on_her_hips_in_every_move(name):
    a = fia_v4.actor(name)
    for row, count, _ in a.rows:
        if row not in a.motion.data["clips"]: continue
        for k in range(count):
            pose, view, _ = a.motion.at(row, a.time(row, k, count)); v = parts.Placed(LOOK, view.removesuffix("~"), pose)
            for J in v.legs: assert math.dist(J["hip"], v.move(v.middle)) < 100, (row, k)


@pytest.mark.parametrize("lean", [90, 140, 180, -140, -90])
def test_the_coat_keeps_its_size_when_she_is_upside_down(lean):
    """The width of the cloth turns with the cloth. If it does not, the coat becomes a line when it hangs to one side."""
    size = lambda pts: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2
    _, h = coat("side", lean=lean, root=(0, -900), grounded=False); outline = drawing.SKIRT["side"][0]; bend = h.bend(outline, h.near)
    assert size([bend(q)[:2] for q in outline]) > .50 * size([q[:2] for q in outline])
