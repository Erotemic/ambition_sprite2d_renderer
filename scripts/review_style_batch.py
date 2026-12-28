"""Draw the before and after of a style batch (``docs/style_passes.yaml``).

    .venv/bin/python scripts/review_style_batch.py BATCH OUT.png [name ...]

Before is the published idle still. After is the resident's whole recipe in
the cartoon look, from three-quarters (as it stands in the game) and from the
side. This writes one picture, and changes no record and no published art. Set
``LARGE=1`` to look at a few people closely.
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "ambition_sprite2d_renderer/data/townsfolk"
WIDE, HIGH, PER_ROW = 190, 330, 4
if os.environ.get("LARGE"):
    WIDE, HIGH, PER_ROW = 460, 860, 1


def merged(base: dict, more: dict) -> dict:
    out = dict(base)
    for key, value in more.items():
        if value is None:
            # The record loses this setting.
            out.pop(key, None)
            continue
        out[key] = merged(out.get(key) or {}, value) if isinstance(value, dict) else value
    return out


def pictures(job):
    name, changes, scratch = job
    sys.path.insert(0, str(Path(__file__).parent))
    import rank_style

    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.motion_review import render_visible
    from ambition_sprite2d_renderer.targets.characters import townsfolk
    try:
        data = merged(yaml.safe_load((RECORDS / f"{name}.chargen.yaml").read_text(encoding="utf8")), {**changes, "family": "toon"})
        if data["game"].get("holds"):
            # In the game it is an item in the hand. Here it is painted there.
            data["game"]["gear"] = [data["game"]["holds"], *data["game"].get("gear", [])]
        work = Path(tempfile.mkdtemp(dir=scratch))
        record = work / f"{name}.chargen.yaml"
        record.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf8")
        spec, game = townsfolk.load(record)
        townsfolk.publication_rows = lambda _game: ["idle", "turnaround"]
        rigs = townsfolk.write_resident(spec, game, work).rigs
        after = [render_visible(RigDocument.load(rigs[view]), "idle", 0, scale=8 if os.environ.get('LARGE') else 4, padding=40) for view in ("front_3q", "side")]
        return name, [rank_style.still(name), *after]
    except Exception:
        return name, traceback.format_exc()


def main() -> None:
    batch, out, only = int(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    people = next(b for b in yaml.safe_load((ROOT / "docs/style_passes.yaml").read_text())["batches"] if b["id"] == batch)["people"]
    with tempfile.TemporaryDirectory() as scratch, ProcessPoolExecutor(6) as pool:
        drawn = list(pool.map(pictures, [(n, c or {}, scratch) for n, c in people.items() if not only or n in only]))
    failed = [d for d in drawn if isinstance(d[1], str)]
    for name, error in failed:
        print(name, error[-900:])
    drawn = [d for d in drawn if d not in failed]
    cell = 3 * WIDE + 24
    sheet = Image.new("RGB", (PER_ROW * cell, -(-len(drawn) // PER_ROW) * (HIGH + 44)), (120, 128, 140))
    pen, font = ImageDraw.Draw(sheet), ImageFont.load_default(19)
    for at, (name, images) in enumerate(drawn):
        x, y = at % PER_ROW * cell, at // PER_ROW * (HIGH + 44)
        pen.rectangle((x + 2, y + 2, x + WIDE - 2, y + HIGH + 40), fill=(98, 105, 117))
        for column, image in enumerate(images):
            image = image.crop(image.getchannel("A").point(lambda v: 255 * (v > 30)).getbbox())
            scale = (HIGH - 12) / image.height
            image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
            left = x + column * WIDE + max(3, (WIDE - image.width) // 2)
            image = image.crop((0, 0, min(image.width, WIDE + (0 if column == 0 else 20)), image.height))
            sheet.paste(image, (left, y + HIGH - image.height), image)
        pen.text((x + 8, y + HIGH + 10), f"{name.replace('_', ' ')}", fill="white", font=font)
    sheet.save(out)
    print(f"{len(drawn)} drawn, {len(failed)} failed: {out}")


if __name__ == "__main__":
    main()
