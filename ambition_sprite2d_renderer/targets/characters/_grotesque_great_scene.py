"""Native-resolution scene for the great-form grotesques.

One authoring unit maps to 5/3 published pixels. The geometry is drawn at
five samples per authoring unit, and composed at the engine's usual three
samples per published pixel. This increases the native size without enlarging
a finished Tier I raster, and preserves normal named part recording.
"""
from PIL import Image
from ...authoring.part_scene import PartScene
from ...authoring import rigdoc

SCALE = 5.0 / 3.0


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
