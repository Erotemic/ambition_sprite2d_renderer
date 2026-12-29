"""The cartoon look: a resident drawn with the pen that draws the scenery.

``draw.draw_view`` gives a figure of the ``toon`` family to :func:`draw_view`
here. The skeleton, the motion, the rig and the faces' numbers are the
generator's own (``body``, ``motion``, ``rig``, ``face``). This package owns
only the drawing: a list of ``Part`` for each view.

    stage      the pen of a part, and where a point of the body is in a view
    figure     trunk, limbs, hands and feet, in the clothes that cover them
    head       the head, the face and its expressions
    beast      the heads of the animals
    solid      one outline round balls and cones, for them
    hair       haircuts, beards and glasses
    hats       hats: solids that go round any head
    kimono     a kimono, its obi and geta, a wig and the paint of a face
    details    armour, bags, badges and trim, on the clothes
    gear       what a target adds: things in the hands, and ``details``
    library    the parts by slot and name, and the settings that are read

The rules of the look:

- A form has one contour, flat colour, one hard shade at its back and a
  narrow light at its front. Nothing has a gradient.
- 3D says where a thing is. There is one head and one edge of a haircut, and
  each view is turned from them.
- A build is exaggerated (``Proportions.exaggerate``), so that two people have
  two silhouettes at game size.
- A hat is drawn from its seat (``hair.seat``), which is measured on the head
  that wears it. No hat has a fixed size.
- A character is assembled from the parts of ``library``. No part knows who
  wears it. A part or a setting that is not here is an error, not a guess.

To move a resident to this look, set ``family: toon`` in its record.
"""

from __future__ import annotations

from dataclasses import replace
from typing import List

from ..drawkit import Part
from .stage import Stage


def draw_view(fig, view, canvas) -> List[Part]:
    """The rig parts of one view, in paint order."""
    from ..draw import _place_joint_caps, pose_dependent_arm_depth, zmap_for
    from . import beast, details, drawn, figure, gear, hair, head
    from .studio import PAINTS
    from .library import check_settings

    check_settings(fig.spec)
    stage = Stage(fig, view, canvas)
    figure.draw(stage)
    (beast if fig.spec.head.species != "human" or fig.spec.head.portrait else head).draw(stage)
    hair.draw(stage)
    if fig.spec.face.makeup in PAINTS:
        PAINTS[fig.spec.face.makeup](stage, stage.head)
    for worn in stage.clothes.worn:
        if worn.draw:
            worn.draw(stage, stage.clothes)
    if fig.spec.overlay:
        drawn.draw(stage)
    held = gear.draw(stage, zmap_for(view, False))
    caps = [p for p in stage.parts if p.depth_layer in ("joint", "joint_end")]
    parts = pose_dependent_arm_depth([p for p in stage.parts if p.depth_layer not in ("joint", "joint_end")], fig, view)
    parts = details.settle(figure.over_the_arms(parts), stage.over) + held
    parts += _place_joint_caps(caps, parts)
    parts = [replace(p, bone=p.bone.replace("_grip", "_arm_hand")) if p.name in stage.on_hand else p for p in parts]
    return sorted(parts, key=lambda p: p.z)


__all__ = ["draw_view"]
