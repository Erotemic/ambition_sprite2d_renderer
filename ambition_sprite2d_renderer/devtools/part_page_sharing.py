"""Measure a shared atlas for two published part tables at one quality tier."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from ..authoring.packer import FrameInput, pack_frames
from ..authoring.part_flipbook import PartFlipbook


def _rasters(book):
    return {(part.image.size, sha256(part.image.tobytes()).digest()): part.image for part in book.parts}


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
    return _page_cost(packed.pages)


def measure(first, second):
    """Pack common and private pages. Keep each form's draw table and pivots."""
    first_book, second_book = (PartFlipbook.from_published(path) for path in (first, second))
    first_rasters, second_rasters = (_rasters(book) for book in (first_book, second_book))
    common = first_rasters.keys() & second_rasters.keys()
    shared = _pack({key: first_rasters[key] for key in sorted(common)})
    forms = []
    for book, rasters in ((first_book, first_rasters), (second_book, second_rasters)):
        published = _page_cost(book.pages)
        private = _pack({key: image for key, image in rasters.items() if key not in common})
        forms.append({
            "target": book.target,
            "part_count": len(book.parts),
            "published": published,
            "private": private,
            "alone_rgba_bytes": private["rgba_bytes"] + shared["rgba_bytes"],
        })
    return {
        "forms": forms,
        "shared_rectangles": len(common),
        "shared": shared,
        "published_total_rgba_bytes": sum(form["published"]["rgba_bytes"] for form in forms),
        "split_total_rgba_bytes": shared["rgba_bytes"] + sum(form["private"]["rgba_bytes"] for form in forms),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="First published *_parts.ron table")
    parser.add_argument("second", type=Path, help="Second published *_parts.ron table")
    args = parser.parse_args()
    print(json.dumps(measure(args.first, args.second), indent=2))


if __name__ == "__main__":
    main()
