"""Read published sprite frames in their logical sheet coordinates."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from PIL import Image

from .core.equivalence import FrameReadError, RenderOutput, SheetView, parse_ron


class PublishedFrames:
    def __init__(self, path: Path, stem: str, sheet: dict, pages: dict[Path, Image.Image], *,
                 read_parts: bool = True, resolve_page: Callable[[str], Path] | None = None):
        self.directory = path.parent
        self.sheet = sheet
        self.size = (sheet["frame_width"], sheet["frame_height"])
        rows = sheet["rows"]
        self.rows = {row["animation"]: row for row in rows}
        if len(self.rows) != len(rows) or not self.rows:
            raise FrameReadError("sheet needs unique animation rows")
        if any(type(row["frame_count"]) is not int or row["frame_count"] <= 0 for row in rows):
            raise FrameReadError("sheet rows need positive frame counts")
        self.label_width = sheet.get("label_width", 0)
        self.y_offset = sheet.get("y_offset", 0)
        self.images = sheet.get("images")
        self.primary = sheet.get("image") or f"{stem}_spritesheet.png"
        self.pages = pages
        self.resolve_page = resolve_page
        self.parts = None

        if not read_parts:
            return
        part_path = path.with_name(f"{stem}_parts.ron")
        if part_path.exists():
            from .authoring.part_flipbook import PartFlipbook, REALIZE_PARTS

            book = PartFlipbook.from_published(part_path, resolve_page=resolve_page)
            if book.realize == REALIZE_PARTS:
                self.validate_parts(book)
                self.parts = book
        if sheet.get("drawn_from_parts") and self.parts is None:
            raise FrameReadError(f"part-first sheet needs {part_path.name} with draw data")

    def validate_parts(self, book) -> None:
        """Check a part table against the sheet in logical coordinates."""
        sheet = self.sheet
        if book.frame_size != tuple(round(side * book.texel_scale) for side in self.size):
            raise FrameReadError(f"part table frame size {book.frame_size} differs from the sheet {self.size}")
        feet = (sheet.get("body_metrics") or {}).get("feet_pixel")
        if feet is not None and any(abs(value / book.texel_scale - feet[axis]) > .001
                                    for axis, value in zip(("x", "y"), book.feet)):
            raise FrameReadError("part table feet differ from the sheet anchor")
        baked = set(book.baked_clips)
        if baked.intersection(book.clips) or (sheet.get("drawn_from_parts") and baked):
            raise FrameReadError("part table has conflicting baked clip declarations")
        missing = self.rows.keys() - book.clips.keys() - baked
        extra = (book.clips.keys() | baked) - self.rows.keys()
        if missing or extra:
            raise FrameReadError(f"part table rows differ: missing {sorted(missing)}, extra {sorted(extra)}")
        for name, (duration, frames) in book.clips.items():
            row = self.rows[name]
            if len(frames) != row["frame_count"]:
                raise FrameReadError(f"{name} part frame count differs from the sheet")
            if abs(duration - row["duration_ms"] / 1000.) > .00005:
                raise FrameReadError(f"{name} part frame duration differs from the sheet")

    def frame_at(self, name: str, index: int) -> Image.Image:
        if self.parts is not None and name in self.parts.clips:
            frame = self.parts.recompose(name, index)
            return frame if frame.size == self.size else frame.resize(self.size, Image.Resampling.LANCZOS)
        return self.baked_frame_at(name, index)

    def baked_frame_at(self, name: str, index: int) -> Image.Image:
        """Read the painted pixels for a frame."""
        row = self.rows[name]
        rects = row.get("rects", [])
        if rects and all(r["x"] >= 0 and r["y"] >= 0 and r["w"] > 0 and r["h"] > 0 for r in rects):
            if len(rects) != row["frame_count"]:
                raise FrameReadError("baked rect count differs from the sheet")
            rect = rects[index]
            page = self._page(rect.get("page", 0))
            x, y, w, h = (rect[key] for key in ("x", "y", "w", "h"))
            ox, oy = rect.get("off", (0, 0))
        else:
            page = self._page(row.get("page", 0))
            w, h = self.size
            x = self.label_width + index * w
            y = self.y_offset + row["row_index"] * h
            ox, oy = (0, 0)
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > page.width or y + h > page.height:
            raise FrameReadError(f"baked rect {(x, y, w, h)} is outside page size {page.size}")
        if ox < 0 or oy < 0 or ox + w > self.size[0] or oy + h > self.size[1]:
            raise FrameReadError(f"baked frame {(ox, oy, w, h)} is outside logical size {self.size}")
        crop = page.crop((x, y, x + w, y + h))
        if crop.size == self.size:
            return crop
        frame = Image.new("RGBA", self.size)
        frame.paste(crop, (ox, oy))
        return frame

    def _page(self, index: int) -> Image.Image:
        if index < 0 or (self.images and index >= len(self.images)):
            raise FrameReadError(f"invalid page index {index}")
        name = self.primary
        if self.images:
            name = self.images[index]
        elif index:
            primary = Path(self.primary)
            name = primary.with_suffix(f".{index}{primary.suffix}")
        path = self.resolve_page(str(name)) if self.resolve_page is not None else self.directory / name
        page = self.pages.get(path)
        if page is None:
            try:
                with Image.open(path) as image:
                    page = self.pages[path] = image.convert("RGBA")
            except OSError as exc:
                raise FrameReadError(f"cannot read baked page {name}: {exc}") from exc
        return page


def load_sheet(path: Path, *, resolve_page: Callable[[str], Path] | None = None) -> PublishedFrames:
    """Read one sheet record. Load its painted pages when they are needed."""
    stem = path.name.removesuffix("_spritesheet.ron")
    manifest = parse_ron(path.read_text())
    if isinstance(manifest, list):
        manifest = manifest[0] if len(manifest) == 1 else next(
            (entry for entry in manifest if entry.get("target") == stem), None
        )
    if not isinstance(manifest, dict):
        raise FrameReadError(f"{path} has no sheet record for {stem}")
    return PublishedFrames(path, stem, manifest, {}, read_parts=False, resolve_page=resolve_page)


def _legacy_grid(text: str) -> dict:
    manifest = json.loads(text)
    width, height = manifest["frame_size"]
    return {
        "frame_width": width,
        "frame_height": height,
        "rows": [
            {"animation": row["name"], "row_index": row["row"],
             "frame_count": row["frames"], "duration_ms": row["duration_ms"]}
            for row in manifest["rows"]
        ],
    }


def _legacy_yaml_grid(text: str) -> dict:
    from yaml import YAMLError

    from .yaml_io import safe_load

    try:
        manifest = safe_load(text)
    except YAMLError as error:
        raise FrameReadError(str(error)) from error
    rows = []
    for name in manifest["animation_order"]:
        animation = manifest["animations"][name]
        rects = [{key: frame[key] for key in ("x", "y", "w", "h")} for frame in animation["frames"]]
        rows.append({"animation": name, "frame_count": len(rects),
                     "duration_ms": animation["duration_ms"], "rects": rects})
    return {"frame_width": manifest["frame_width"], "frame_height": manifest["frame_height"], "rows": rows}


def load_render(root: Path, *, legacy_grids: bool = False) -> RenderOutput:
    """Load one publication per target. Decode baked pages as frames need them."""
    root = Path(root)
    out = RenderOutput(root=root)
    pages: dict[Path, Image.Image] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            out.files[str(path.relative_to(root))] = path.stat().st_size

    manifests = [
        ("_spritesheet.ron", out.sheets, parse_ron),
        ("_actor.ron", out.actors, parse_ron),
        ("_portraits.ron", out.portrait_manifests, parse_ron),
    ]
    if legacy_grids:
        manifests.extend([
            ("_spritesheet_manifest.json", out.sheets, _legacy_grid),
            ("_spritesheet.yaml", out.sheets, _legacy_yaml_grid),
        ])
    for suffix, products, read in manifests:
        for path in sorted(root.rglob(f"*{suffix}")):
            stem = path.name.removesuffix(suffix)
            if read in (_legacy_grid, _legacy_yaml_grid) and path.with_name(f"{stem}_spritesheet.ron").is_file():
                continue
            if read is _legacy_yaml_grid and path.with_name(f"{stem}_spritesheet_manifest.json").is_file():
                continue
            try:
                manifest = read(path.read_text())
                if products is out.sheets:
                    sheets = manifest if isinstance(manifest, list) else [manifest]
                    for sheet in sheets:
                        key = stem if len(sheets) == 1 else f"{stem}/{sheet['target']}"
                        if key in out.sheets:
                            raise FrameReadError(f"multiple sheet records for {key}")
                        frames = PublishedFrames(path, stem, sheet, pages)
                        out.sheets[key] = SheetView(sheet, frames.frame_at)
                else:
                    if stem in products:
                        raise FrameReadError(f"multiple {stem}{suffix} products in {root}")
                    products[stem] = manifest
            except (OSError, ValueError, KeyError, IndexError, TypeError, AssertionError) as exc:
                out.parse_errors[str(path.relative_to(root))] = str(exc)
    return out
