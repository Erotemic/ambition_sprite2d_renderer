"""Measure a shared atlas for two published part tables at one quality tier."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .. import quality
from ..authoring.packer import FrameInput, pack_frames
from ..authoring.part_flipbook import PartFlipbook


def _key(part):
    return part.image.size, sha256(part.image.tobytes()).digest()


def _rasters(book):
    return {_key(part): part.image for part in book.parts}


def _page_cost(pages):
    return {
        "dimensions": [page.size for page in pages],
        "rgba_bytes": sum(page.width * page.height * 4 for page in pages),
    }


def _pack(rasters):
    packed = pack_frames(
        [FrameInput(key, image, image.size) for key, image in rasters.items()],
        trim=False,
    )
    for key, rect in packed.placements.items():
        sample = packed.pages[rect.page].crop((rect.x, rect.y, rect.x + rect.w, rect.y + rect.h))
        if sample.tobytes() != rasters[key].tobytes():
            raise ValueError("The packed rectangle has different RGBA samples")
    return packed


def _layout(first, second):
    first_book, second_book = (PartFlipbook.from_published(path) for path in (first, second))
    first_rasters, second_rasters = (_rasters(book) for book in (first_book, second_book))
    common = first_rasters.keys() & second_rasters.keys()
    shared = _pack({key: first_rasters[key] for key in sorted(common)})
    forms = [
        (book, _pack({key: image for key, image in rasters.items() if key not in common}))
        for book, rasters in ((first_book, first_rasters), (second_book, second_rasters))
    ]
    return shared, forms


def measure(first, second):
    """Pack common and private pages. Keep each form's draw table and pivots."""
    shared_atlas, layout = _layout(first, second)
    shared = _page_cost(shared_atlas.pages)
    forms = []
    for book, private_atlas in layout:
        published = _page_cost(book.pages)
        private = _page_cost(private_atlas.pages)
        forms.append({
            "target": book.target,
            "part_count": len(book.parts),
            "published": published,
            "private": private,
            "alone_rgba_bytes": private["rgba_bytes"] + shared["rgba_bytes"],
        })
    return {
        "forms": forms,
        "shared_rectangles": len(shared_atlas.placements),
        "shared": shared,
        "published_total_rgba_bytes": sum(form["published"]["rgba_bytes"] for form in forms),
        "split_total_rgba_bytes": shared["rgba_bytes"] + sum(form["private"]["rgba_bytes"] for form in forms),
    }


def _write_pages(packed, out, stem):
    if not packed.pages:
        return []
    names = quality._page_image_names(f"{stem}.png", len(packed.pages))
    for name, image in zip(names, packed.pages, strict=True):
        image.save(out / name)
    return [quality.Str(name) for name in names]


def _region_with_gutter(page, x, y, width, height):
    return page.crop((x - 1, y - 1, x + width + 1, y + height + 1))


def write_layout(first: Path, second: Path, out: Path) -> None:
    """Write trial products with the original part indices and sample regions."""
    shared, forms = _layout(first, second)
    out.mkdir(parents=True, exist_ok=False)
    shared_pages = _write_pages(shared, out, f"{forms[0][0].target}_shared_parts")
    for path, (book, private) in zip((first, second), forms, strict=True):
        private_pages = _write_pages(private, out, f"{book.target}_parts")
        table = quality.RonParser(path.read_text()).parse()
        quality._set_list_field(table, "pages", shared_pages + private_pages)
        for part, old, entry in zip(book.parts, book.rects, table.get("parts").items, strict=True):
            key = _key(part)
            in_shared = key in shared.placements
            atlas = shared if in_shared else private
            rect = atlas.placements[key]
            sample = _region_with_gutter(atlas.pages[rect.page], rect.x, rect.y, rect.w, rect.h)
            if sample.tobytes() != _region_with_gutter(book.pages[old[0]], *old[1:]).tobytes():
                raise ValueError(f"{book.target}: packed samples changed around {part.name}")
            page = rect.page if in_shared else len(shared_pages) + rect.page
            quality._set_num_field(entry, "page", page)
            entry.get("rect").items = [quality.Num(str(value)) for value in (rect.x, rect.y, rect.w, rect.h)]
        (out / path.name).write_text(quality.dump(table) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="First published *_parts.ron table")
    parser.add_argument("second", type=Path, help="Second published *_parts.ron table")
    parser.add_argument("--out", type=Path, help="Write the repacked tables and pages to a new directory")
    args = parser.parse_args()
    if args.out:
        write_layout(args.first, args.second, args.out)
    else:
        print(json.dumps(measure(args.first, args.second), indent=2))


if __name__ == "__main__":
    main()
