"""Where each character's face is (``data/portrait_faces.yaml``).

One table, so that one contact sheet shows whether every face is the same share
of its square."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image

from ..yaml_io import safe_load

TABLE = Path(__file__).resolve().parents[1] / "data" / "portrait_faces.yaml"

#: The clip every reader of a face asks for.
FACE_CLIP = "face"
#: How much larger than a gameplay frame a figure is drawn for its portrait.
FIGURE_DETAIL = 4
#: A portrait's width, and the room over the face square, in face squares.
SHOULDERS = 1.55
HEADROOM = 0.06


@dataclass(frozen=True)
class FaceSquare:
    """A face, as fractions of a picture (see the table)."""

    x: float
    y: float
    side: float
    of_figure: bool = True
    detail: int = FIGURE_DETAIL

    def box(self, size: tuple[int, int]) -> tuple[int, int, int, int]:
        width, height = size
        side = round(self.side * height)
        left, top = round(self.x * width - side / 2), round(self.y * height - side / 2)
        return left, top, left + side, top + side

    def cut(self, picture: Image.Image, pixels: int) -> Image.Image:
        """The face alone, ``pixels`` square."""
        return _resized(picture, self.box(picture.size), (pixels, pixels))

    def head_and_shoulders(self, picture: Image.Image, size: tuple[int, int]) -> Image.Image:
        """The portrait around the face."""
        left, top, right, _bottom = self.box(picture.size)
        side = right - left
        width = side * SHOULDERS
        x, y = (left + right - width) / 2, top - side * HEADROOM
        box = (round(x), round(y), round(x + width), round(y + width * size[1] / size[0]))
        return _resized(picture, box, size)


def _resized(picture: Image.Image, box: tuple[int, int, int, int], size: tuple[int, int]) -> Image.Image:
    return picture.convert("RGBA").crop(box).resize(size, Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def _table() -> dict[str, FaceSquare]:
    faces = {}
    for target, row in safe_load(TABLE.read_text(encoding="utf8")).items():
        unknown = set(row) - {"face", "of", "detail"}
        of = row.get("of", "figure")
        if unknown or of not in ("figure", "portrait") or len(row["face"]) != 3:
            raise ValueError(f"{TABLE.name}: {target}: {row} is not a face")
        faces[target] = FaceSquare(*map(float, row["face"]), of_figure=of == "figure",
                                   detail=int(row.get("detail", FIGURE_DETAIL)))
    return faces


def face_square(target: str) -> FaceSquare | None:
    return _table().get(target)


def main(argv: list[str] | None = None) -> int:
    """Draw each named target's portrait and face side by side (all by default)."""
    import argparse
    from concurrent.futures import ProcessPoolExecutor

    from PIL import ImageDraw

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("targets", nargs="*")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args(argv)
    names = args.targets or list(_table())
    with ProcessPoolExecutor(args.jobs) as pool:
        pictures = list(pool.map(_pictures, names))
    columns, width, height = 6, 300, 236
    sheet = Image.new("RGB", (columns * width, -(-len(names) // columns) * height), (44, 50, 72))
    draw = ImageDraw.Draw(sheet)  # raw-draw-ok: an opaque review sheet.
    for index, (name, (portrait, face)) in enumerate(zip(names, pictures)):
        x, y = index % columns * width, index // columns * height
        sheet.paste(portrait, (x, y), portrait)
        sheet.paste(face, (x + 172, y), face)
        draw.rectangle((x + 172, y, x + 291, y + 119), outline=(120, 130, 160))
        draw.text((x + 4, y + 216), name, fill="white")
    sheet.save(args.out)
    return 0


def _pictures(target: str) -> tuple[Image.Image, Image.Image]:
    from tempfile import TemporaryDirectory

    from ..registry.discovery import discover_all_targets
    from .portrait import load_portrait_still, read_portrait_product

    with TemporaryDirectory(prefix=f"{target}-face-") as scratch:
        discover_all_targets().targets[target].render_portraits(Path(scratch))
        manifest = Path(scratch) / f"{target}_portraits.ron"
        portrait = load_portrait_still(read_portrait_product(manifest))
        face = load_portrait_still(read_portrait_product(manifest, clip=FACE_CLIP))
    return portrait.resize((168, 210)), face.resize((120, 120), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    raise SystemExit(main())
