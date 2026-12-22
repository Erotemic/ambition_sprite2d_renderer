"""Measure the published samples per unit for each character sheet."""
from __future__ import annotations

from collections import Counter
import csv
from pathlib import Path
import re

from . import content_library
from .authoring.texel_density import body_height, catalog_heights, TEXELS_PER_WORLD_UNIT, CLOSE_ZOOM
from .core.equivalence import parse_ron
from .publication_store import Store
from .quality import VARIANTS


TIERS = {"full": 1.0, **{content_library.quality_role(v.suffix): v.nominal_scale for v in VARIANTS}}


def sheet_header(text):
    # Skip the atlas coordinates of the animation frames.
    header, _, _ = text.partition("rows:")
    return parse_ron(header + ")]")[0]


def part_sizes(text):
    return [(int(w), int(h)) for w, h in re.findall(r"rect:\s*\(\d+,\s*\d+,\s*(\d+),\s*(\d+)\)", text)]


def standing_draws(text):
    clips = text.partition("clips: {")[2]
    idle = clips.partition('"idle":')[2] or clips
    frame = idle.partition('frames: [')[2].split(']', 1)[0]
    return parse_ron(frame + ']') if frame.strip() else []


def samples(draws, sizes, tier_sizes, scale):
    """Weight by quad area so a small effect cannot set the body density."""
    values = []
    for draw in draws:
        i = draw["part"]
        w, h = sizes[i]
        tw, th = tier_sizes[i]
        sx, sy = map(abs, draw["scale"])
        if sx * sy:
            values.append((scale * min(tw / w / sx, th / h / sy), w * h * sx * sy))
    half = sum(area for _, area in values) / 2
    for density, area in sorted(values):
        half -= area
        if half <= 0:
            return density
    return 0


def measure(read, target, height):
    row = dict(target=target, height=height, status="placement")
    if not height:
        return row
    sheet = sheet_header(read("full", "spritesheet"))
    body = body_height(sheet.get("body_metrics") or {})
    row.update(body_px=body, status="no-body")
    if not body:
        return row
    parts = sheet.get("drawn_from_parts", False)
    row["source"] = "parts" if parts else "baked"
    if parts:
        text = read("full", "parts")
        sizes = part_sizes(text)
        draws = standing_draws(text)
        scale = re.search(r"texel_scale:\s*([\d.]+)", text)
        scale = float(scale[1]) if scale else 1
    for tier, fraction in TIERS.items():
        if parts:
            tier_sizes = sizes if tier == "full" else part_sizes(read(tier, "parts"))
            if len(tier_sizes) != len(sizes) or not draws:
                row["status"] = "check-parts"
                return row
            pixels = body * samples(draws, sizes, tier_sizes, scale)
        else:
            pixels = body if tier == "full" else body_height(sheet_header(read(tier, "spritesheet"))["body_metrics"])
        row[tier] = round(pixels / (height * TEXELS_PER_WORLD_UNIT * CLOSE_ZOOM * fraction), 3)
    # Allow for integer rectangles. The smallest tier also has a size floor.
    if row["full"] < .95 / CLOSE_ZOOM:
        row["status"] = "low"
    elif row["full"] < .90:
        row["status"] = "close-only"
    elif row["full"] > 1.10:
        row["status"] = "high"
    else:
        row["status"] = "ok"
    row["tier_drift"] = " ".join(t for t in TIERS if abs(row[t] - row["full"]) > .10 * row["full"])
    return row


def report(output: Path):
    root = content_library.publication_root()
    files = Store(root).selected(verify_identity=False)["files"]
    counts = Counter()
    with output.open("w", newline="") as stream:
        fields = ["target", "producer", "height", "body_px", "source", *TIERS, "status", "tier_drift"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for target, height in sorted(catalog_heights().items()):
            def read(tier, kind):
                key = f"sprites/{tier}/{target}_{kind}.ron"
                if key not in files:
                    raise FileNotFoundError(key)
                return (root / files[key]["path"]).read_text()
            try:
                row = measure(read, target, height)
            except FileNotFoundError as error:
                row = dict(target=target, height=height, status="missing")
                print(f"{target}: {error}")
            source = files.get(f"sprites/full/{target}_spritesheet.ron", {})
            row["producer"] = source.get("unit", "").removeprefix("target:")
            writer.writerow(row)
            counts[row["status"]] += 1
    print(sum(counts.values()), "sheets", dict(counts))
