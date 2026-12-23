"""Equipment geometry shared by the Marshal Gallus looks and by Rocq."""

from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from PIL import Image

from ...authoring import shape_rig
from ...authoring.common_draw import OutlinedPen
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_hierarchy import PartPlacement
from ...authoring.rig import Point, add, rotate_point
from ...authoring.sheet_build import build_sheet
from ._marshal_gallus_pose import along, forearm_deg

WOOD = (132, 84, 48, 255)
STEEL = (132, 138, 146, 255)
STEEL_DARK = (72, 76, 86, 255)
GUNMETAL = (62, 64, 72, 255)
FLASH = (255, 236, 160, 255)
WHITE_HOT = (255, 252, 236, 255)
REVOLVER_SCALE = 1.35
MUZZLE = (38 * REVOLVER_SCALE, -5 * REVOLVER_SCALE)


def revolver_mount(parent: PartPlacement, near: bool, *, degrees: float | None = None) -> PartPlacement:
    """Use one revolver track in the holster and in the hand."""
    return parent.attach("near_revolver" if near else "far_revolver", degrees=degrees)


def wrist_frame(hand: Point, heading: float, near: bool) -> PartPlacement:
    """Place the hand frame with its x-axis along the forearm."""
    return PartPlacement("near_hand" if near else "far_hand", hand, 90.0 - heading)


def drawn_revolver_mount(wrist: PartPlacement, near: bool) -> PartPlacement:
    """Use the authored aim at the wrist."""
    return revolver_mount(wrist, near, degrees=-2.0 * wrist.degrees)


def arm_frames(skeleton, pose, near: bool):
    """Find the joint frames for the upper arm, forearm and hand."""
    shoulder, elbow, hand = skeleton.arm(pose, near)
    prefix = "near" if near else "far"
    bend = (pose.near_arm if near else pose.far_arm)[1]
    wrist = wrist_frame(hand, forearm_deg(pose, near), near)
    upper = PartPlacement(f"{prefix}_upper_arm", shoulder, wrist.degrees + bend, "torso")
    forearm = PartPlacement(f"{prefix}_forearm", elbow, wrist.degrees, upper.name)
    return upper, forearm, PartPlacement(wrist.name, wrist.at, wrist.degrees, forearm.name)


def draw_revolver(pen: OutlinedPen, mount: PartPlacement) -> Point:
    """Paint the drawn revolver and return its muzzle point."""
    scale = REVOLVER_SCALE
    def at(x: float, y: float) -> Point:
        return mount.point((x * scale, y * scale))

    pen.poly([at(-3, -2), at(4, -4), at(6, 10), at(0, 12)], WOOD, 1.1)
    pen.poly([at(2, -8), at(16, -8), at(16, 1), at(2, 1)], GUNMETAL, 1.1)
    pen.circle(at(9, -4), 4.6 * scale, STEEL, 1.0)
    pen.poly([at(15, -7), at(38, -7), at(38, -3), at(15, -3)], STEEL_DARK, 1.0)
    pen.poly([at(4, 1), at(8, 6), at(10, 1)], GUNMETAL, 0.8)
    return mount.point(MUZZLE)


def draw_flash(pen: OutlinedPen, at: Point, degrees: float, strength: float) -> None:
    """Paint a muzzle flash at the shot position."""
    if strength < 0.0:
        return
    size = 10.0 + 12.0 * (1.0 - abs(strength - 0.4))
    pen.glow_ellipse(at, size, size, (*FLASH[:3], int(255 * 0.6)), 3.0)
    points = [add(at, rotate_point((0.0, -(size if i % 2 == 0 else size * 0.35)), degrees + i * 36))
              for i in range(10)]
    pen.poly(points, FLASH, 0)
    pen.circle(at, size * 0.3, WHITE_HOT, 0)
    pen.line([at, along(at, degrees, size * 2.2)], (*WHITE_HOT[:3], int(255 * 0.8)), 1.6)


class DyedPen(OutlinedPen):
    """Paint with some of the colours exchanged for others.

    ``dyes`` gives (colour, colour) pairs by RGB. The alpha of the drawn
    colour stays. A colour that is not in ``dyes`` stays.
    """

    def __init__(self, image, scale, outline, *, replace_alpha=False, dyes=()):
        super().__init__(image, scale, outline, replace_alpha=replace_alpha)
        self._dyes = dict(dyes)

    def _dyed(self, color):
        if color is None:
            return None
        return (*self._dyes.get(tuple(color[:3]), color[:3]), color[3])

    def poly(self, pts, fill, line=1.4, outline=None):
        super().poly(pts, self._dyed(fill), line, self._dyed(outline))

    def ellipse(self, center, rx, ry, fill, line=1.2, outline=None):
        super().ellipse(center, rx, ry, self._dyed(fill), line, self._dyed(outline))

    def line(self, pts, fill, width):
        super().line(pts, self._dyed(fill), width)

    def glow_ellipse(self, center, rx, ry, color, blur):
        super().glow_ellipse(center, rx, ry, self._dyed(color), blur)


def _pen(image, scale, outline, replace_alpha, dyes):
    if dyes:
        return DyedPen(image, scale, outline, replace_alpha=replace_alpha, dyes=dyes)
    return OutlinedPen(image, scale, outline, replace_alpha=replace_alpha)


@lru_cache(maxsize=32)
def _local_part(paint, scale, outline, replace_alpha, dyes):
    extent = 144 * scale
    pivot = extent // 2
    image = Image.new("RGBA", (extent, extent))
    at = (pivot / scale, pivot / scale)
    paint(_pen(image, scale, outline, replace_alpha, dyes), PartPlacement("", at))
    x, y, right, bottom = image.getbbox()
    assert x > 0 and y > 0 and right < extent and bottom < extent
    return image.crop((x, y, right, bottom)), (pivot - x, pivot - y)


class GallusPaint:
    """Paint the same ordered sections for direct art and the part clip."""

    def __init__(self, image, scale, outline, *, replace_alpha=False, parts=False, dyes=()):
        self.image = image
        self.settings = (scale, outline, replace_alpha, tuple(dyes))
        self.pen = _pen(image, *self.settings)
        self.parts = parts

    @contextmanager
    def layer(self, placement):
        """Record a section that has new artwork at each key."""
        if not self.parts:
            yield self.pen
            return
        scale = self.settings[0]
        temp = Image.new("RGBA", self.image.size)
        yield _pen(temp, *self.settings)
        box = temp.getbbox()
        if box is not None:
            x, y, _, _ = box
            at = tuple(round(v * scale) for v in placement.at)
            shape_rig.place(self.image, (temp.crop(box), (at[0] - x, at[1] - y)),
                            at, 0.0, placement.name, parent=placement.parent)

    def rigid(self, placement, paint):
        """Paint one local raster at its evaluated mount."""
        if not self.parts:
            paint(self.pen, placement)
            return
        scale = self.settings[0]
        part = _local_part(paint, *self.settings)
        shape_rig.place(self.image, part, tuple(v * scale for v in placement.at),
                        placement.degrees, placement.name, parent=placement.parent, bound=True, resample_local=True)


def publish_look(out_dir, *, target, rows, render_frame, part_frame, frame_size, actor_metadata):
    """Publish the quickdraw from parts and the other rows from the sheet."""
    out_dir = Path(out_dir)
    frame_transform = {}
    outputs = build_sheet(
        target=target,
        rows=rows,
        render_fn=render_frame,
        out_dir=out_dir,
        frame_size=frame_size,
        auto_crop=False,
        actor_metadata=actor_metadata,
        animation_key_map={name: name for name, _, _ in rows},
        frame_transform_out=frame_transform,
    )
    parts = publish_rig_flipbook(target, rows, part_frame, outputs, frame_transform, out_dir,
                                tween_rows=("quickdraw",), part_rows=("quickdraw",))
    return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical",
                                "canonical_transparent")] + list(parts.values())
