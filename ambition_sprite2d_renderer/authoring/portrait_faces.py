"""Where each character's face is (``data/portrait_faces.yaml``).

One table, so that one contact sheet shows whether every face is the same share
of its square."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

from PIL import Image

from ..yaml_io import safe_load
from .canvas_detail import detailed_canvas

TABLE = Path(__file__).resolve().parents[1] / "data" / "portrait_faces.yaml"

#: The clip every reader of a face asks for.
FACE_CLIP = "face"
#: The face picture's size. Wider than tall: a select-screen cell is square and
#: its name has the foot of it, so that a name never covers a face.
FACE_SIZE = (256, 222)
#: How much larger a target's own portrait is drawn to cut its face out of.
PORTRAIT_ZOOM = 3
#: How much larger than a gameplay frame a figure is drawn for its portrait.
FIGURE_DETAIL = 8
#: A portrait's width, and the room over the face, in face heights.
SHOULDERS = 1.55
HEADROOM = 0.06


@dataclass(frozen=True)
class FaceBox:
    """A face, as fractions of a picture (see the table)."""

    x: float
    y: float
    height: float
    of_figure: bool = True
    detail: int = FIGURE_DETAIL

    def box(self, size: tuple[int, int]) -> tuple[int, int, int, int]:
        height = self.height * size[1]
        width = height * FACE_SIZE[0] / FACE_SIZE[1]
        left, top = self.x * size[0] - width / 2, self.y * size[1] - height / 2
        return round(left), round(top), round(left + width), round(top + height)

    def cut(self, picture: Image.Image) -> Image.Image:
        """The face alone."""
        return _resized(picture, self.box(picture.size), FACE_SIZE)

    def head_and_shoulders(self, picture: Image.Image, size: tuple[int, int]) -> Image.Image:
        """The portrait around the face."""
        left, top, right, bottom = self.box(picture.size)
        side = bottom - top
        width = side * SHOULDERS
        x, y = (left + right - width) / 2, top - side * HEADROOM
        box = (round(x), round(y), round(x + width), round(y + width * size[1] / size[0]))
        return _resized(picture, box, size)


def _resized(picture: Image.Image, box: tuple[int, int, int, int], size: tuple[int, int]) -> Image.Image:
    return picture.convert("RGBA").crop(box).resize(size, Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def _table() -> dict[str, FaceBox]:
    faces = {}
    for target, row in safe_load(TABLE.read_text(encoding="utf8")).items():
        unknown = set(row) - {"face", "of", "detail"}
        of = row.get("of", "figure")
        if unknown or of not in ("figure", "portrait") or len(row["face"]) != 3:
            raise ValueError(f"{TABLE.name}: {target}: {row} is not a face")
        faces[target] = FaceBox(*map(float, row["face"]), of_figure=of == "figure",
                                   detail=int(row.get("detail", FIGURE_DETAIL)))
    return faces


#: The face of the sheet being written, drawn larger than its portrait.
given_face: ContextVar[Image.Image | None] = ContextVar("given_face", default=None)
#: How much larger `render_framed_portrait` draws.
portrait_zoom: ContextVar[int] = ContextVar("portrait_zoom", default=1)


@contextmanager
def _set(variable: ContextVar, value):
    token = variable.set(value)
    try:
        yield
    finally:
        variable.reset(token)


def with_drawn_face(target: str, render: Callable[[Path], list[Path]], out_dir: Path) -> list[Path]:
    """Publish a target's own portraits (``render``), with its face cut out of
    a larger drawing of its still."""
    named = face_box(target)
    if named is None or named.of_figure:
        return render(out_dir)
    from .portrait import load_portrait_still, read_portrait_product

    with TemporaryDirectory(prefix=f"{target}-face-") as scratch:
        with detailed_canvas(min(named.detail, PORTRAIT_ZOOM)), _set(portrait_zoom, PORTRAIT_ZOOM):
            render(Path(scratch))
        still = load_portrait_still(read_portrait_product(Path(scratch) / f"{target}_portraits.ron"))
    with _set(given_face, named.cut(still)):
        return render(out_dir)


def face_box(target: str) -> FaceBox | None:
    return _table().get(target)


def main(argv: list[str] | None = None) -> int:
    """Draw each named target's face (all by default)."""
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
        pictures = list(pool.map(_face, names))
    columns, width, height = 7, 270, 250
    sheet = Image.new("RGB", (columns * width, -(-len(names) // columns) * height), (44, 50, 72))
    draw = ImageDraw.Draw(sheet)  # raw-draw-ok: an opaque review sheet.
    for index, (name, face) in enumerate(zip(names, pictures)):
        x, y = index % columns * width, index // columns * height
        sheet.paste(face, (x, y), face)
        draw.rectangle((x, y, x + 255, y + 221), outline=(120, 130, 160))
        draw.text((x + 4, y + 226), name, fill="white")
    sheet.save(args.out)
    return 0


def _face(target: str) -> Image.Image:
    from ..registry.discovery import discover_all_targets
    from .portrait import load_portrait_still, read_portrait_product

    with TemporaryDirectory(prefix=f"{target}-face-") as scratch:
        discover_all_targets().targets[target].render_portraits(Path(scratch))
        return load_portrait_still(read_portrait_product(Path(scratch) / f"{target}_portraits.ron", clip=FACE_CLIP))


if __name__ == "__main__":
    raise SystemExit(main())
