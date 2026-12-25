"""Native-resolution scene for the great-form grotesques.

One authoring unit maps to 5/3 published pixels. The geometry is drawn at
five samples per authoring unit, and composed at the engine's usual three
samples per published pixel. This increases the native size without enlarging
a finished Tier I raster, and preserves normal named part recording.
"""
from contextlib import contextmanager
import math

from PIL import Image
from ...authoring.part_scene import PartScene
from ...authoring import rigdoc
from ...authoring.texel_density import CLOSE_ZOOM, TEXELS_PER_WORLD_UNIT, shared_body

SCALE = 5.0 / 3.0


#: Samples that a part keeps for each published pixel. A close view of these
#: wide forms would ask for almost two, and one form then fills 800 MiB.
PART_SAMPLES = 1.25


@contextmanager
def great_density():
    """Record the parts at ``PART_SAMPLES``. Decorates a ``render``."""
    token = shared_body.set((1.0, PART_SAMPLES / (TEXELS_PER_WORLD_UNIT * CLOSE_ZOOM)))
    try:
        yield
    finally:
        shared_body.reset(token)


def held(value, size):
    """``value`` on steps of ``size``: the bend a flexible part is drawn at."""
    return round(value / size) * size


def turn(root, tip, held_tip):
    """Degrees that carry the drawn ``held_tip`` to ``tip`` about ``root``.

    A petal that is drawn again for each small bend fills whole atlas pages.
    Draw it at a held bend and turn it by the rest: its sway stays smooth, and
    the frames share its raster. All three points are on the screen.
    """
    ax, ay = tip[0] - root[0], tip[1] - root[1]
    bx, by = held_tip[0] - root[0], held_tip[1] - root[1]
    # Seen along its length, a part has no direction on the screen.
    if min(math.hypot(ax, ay), math.hypot(bx, by)) < 12.:
        return 0.
    angle = math.degrees(math.atan2(bx * ay - by * ax, ax * bx + ay * by))
    return max(-4., min(4., angle))


class GrowthScene(PartScene):
    s = 5
    local_size = (440, 400)
    center = (220, 190)

    def _render(self, ground_lock, *, raster_input):
        size = tuple(side * 3 for side in self.module.FRAME_SIZE)
        frame = (rigdoc.raster_input_canvas(size) if raster_input
                 else Image.new('RGBA', size))
        if not self.ops:
            rigdoc.composite_canvas(frame, Image.new('RGBA', (1, 1)))
        dy = 0
        if ground_lock and (bounds := self.visible_y_bounds()) is not None:
            # Floor is measured in logical authoring units here.
            dy = self._ground_delta(self.module.LOGICAL_GROUND + .75, bounds[1])
        for draw in self.ops:
            binding = {'part_parent': draw.parent} if draw.bound else {}
            rigdoc.blit_rotated(frame, draw.image, draw.pivot,
                (draw.at[0], draw.at[1] + dy), draw.degrees,
                part_name=draw.name, scale_y=draw.scale_y,
                resample_local=draw.resample_local, **binding)
        return rigdoc.downsampled_canvas(frame, self.module.FRAME_SIZE,
                                          Image.Resampling.LANCZOS)
