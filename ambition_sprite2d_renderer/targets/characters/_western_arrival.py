"""Place the normal poses and the arrival clip on the same floor."""

from PIL import Image

from ...authoring.rigdoc import composite_canvas


class ArrivalLayout:
    def __init__(self, pose_size, pose_ground, study):
        pose_floor = int(pose_ground)
        study_floor = int(study.GROUND)
        width = max(pose_size[0], study.FRAME_SIZE[0])
        floor = max(pose_floor, study_floor)
        below_floor = max(pose_size[1] - pose_floor, study.FRAME_SIZE[1] - study_floor)
        self.size = (width, floor + below_floor)
        self.pose_offset = ((width - pose_size[0]) // 2, floor - pose_floor)
        self.study_offset = ((width - study.FRAME_SIZE[0]) // 2, floor - study_floor)

    def pose_box(self, box):
        x0, y0, x1, y1 = box
        dx, dy = self.pose_offset
        return (x0 + dx, y0 + dy, x1 + dx, y1 + dy)

    def frame(self, frame, *, arrival=False):
        if frame.size == self.size:
            return frame
        canvas = Image.new("RGBA", self.size)
        composite_canvas(canvas, frame, self.study_offset if arrival else self.pose_offset)
        return canvas
