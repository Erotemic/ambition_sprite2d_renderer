#!/usr/bin/env python3
"""Review shared held-item poses with native prop artwork and rig rendering.

Run from the renderer root with PYTHONPATH=. This writes review products only.
The supplied game root owns held-item size/grip and static prop target mappings.
Missing registered prop PNGs are rendered by their normal native targets into
the review directory; no roster generation or publication is performed.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
import copy
import hashlib
import importlib
import json
import math
from pathlib import Path
import re
from unittest.mock import patch

from PIL import Image, ImageDraw
import yaml

import review_chargen_moves as common
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, ordered_parts, visible_parts
from ambition_sprite2d_renderer.chargen import motion
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import character_svg, draw_views, view_document
from ambition_sprite2d_renderer.chargen.sheets import HeldItemArt, WORLD_PER_CM, load_held_item_art

# Capture the imported candidate at startup, not after a potentially long run
# while a separate author may have saved another pose iteration.
SOURCE_FINGERPRINTS = {"motion.py": hashlib.sha256(Path(motion.__file__).read_bytes()).hexdigest(),
                       "review_chargen_weapons.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}

GRIP_ITEMS = {"blade": "gun_sword", "staff": "javelin", "tool": "axe", "two_handed": "axe", "shield": "shield_fixture"}
ROWS = ("item_hold", "item_hold_crouch", "item_swing", "item_swing_up", "item_swing_down", "item_swing_back")


class ReviewFrame:
    """Keep painted pixels, retaining the original overscan coordinates.

    An overview retains several rows at once. Keeping each full transparent
    overscan canvas costs far more than the artwork. These two image methods
    are what the review layout needs; crops still accept absolute coordinates,
    so every frame keeps the same ground and before/after registration.
    """
    __slots__ = ("image", "box", "origin")

    def __init__(self, image):
        self.box = image.getbbox()
        self.origin = self.box[:2] if self.box else (0, 0)
        self.image = image.crop(self.box) if self.box else Image.new("RGBA", (1, 1))

    def getbbox(self):
        return self.box

    def crop(self, box):
        x, y = self.origin
        return self.image.crop((box[0]-x, box[1]-y, box[2]-x, box[3]-y))


def artwork(game_root, out, grips, pairs):
    """Read registered art contracts; render only missing native static props."""
    assets = game_root / "game/ambition_content/assets"
    manifest = assets / "data/held_item_art.ron"
    native = load_held_item_art(manifest, assets)
    generated = out / "assets"
    generated.mkdir(parents=True, exist_ok=True)
    policy_path = game_root / "game/ambition_content_library/authored/sprites.yaml"
    policy = yaml.safe_load(policy_path.read_text(encoding="utf8"))
    reverse = {value: target for target, value in policy["static_props"].items()}
    records = {}
    for item in dict.fromkeys(pairs[g] for g in grips):
        if item == "shield_fixture":
            from ambition_sprite2d_renderer.targets.characters import _viking_common as viking
            from ambition_sprite2d_renderer.targets.characters import viking_shieldmaiden as maiden
            image, _ = viking.round_shield_piece(("weapon_review",), maiden.PAL, maiden.SHIELD_R)
            path = generated / "shield_fixture.png"
            image.save(path)
            native[item] = HeldItemArt(item, path, (24., 24.), .5)
            records[item] = {"source": "viking_shieldmaiden round_shield_piece", "fixture": True,
                             "note": "Review fixture: 24 x 24 world units, centered grip; no registered held-item shield."}
            continue
        if item not in native:
            # Use the manifest's path, even when its registered ID differs.
            match = re.search(r'"' + re.escape(item) + r'":\s*\(path:\s*"([^"]+)"', manifest.read_text(encoding="utf8"))
            if match is None:
                raise ValueError(f"No registered held-item art for {item}")
            rel = Path(match.group(1))
            target = reverse[rel.stem]
            target_out = generated / "native" / target
            canonical = target_out / f"{target}_canonical_transparent.png"
            if not canonical.exists():
                print(f"Rendering native prop: {target}", flush=True)
                importlib.import_module(f"ambition_sprite2d_renderer.targets.props.{target}").render(target_out)
            destination = generated / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(canonical.read_bytes())
            native.update(load_held_item_art(manifest, generated))
        records[item] = {"source": str(native[item].image), "fixture": False,
                         "note": "Registered size/grip; artwork used to inspect the selected grip class, not an item-to-grip registration claim."}
    for item, record in records.items():
        art = native[item]
        record.update(size=list(art.size), grip=.5 if art.grip is None else art.grip)
    return native, records


def prepare(name, grip, rows, out, module, label, fig, drawn, svg):
    """One authored library per figure/grip, only requested clips per view."""
    library = module.build_library(fig, grip)
    docs = {}
    for dv in drawn:
        raw = view_document(fig.spec, fig, dv, svg, out)

        def solve(fig, view, doc, names=None):
            return module.library_clips(fig, view, doc, names=names, grip=grip, library=library)

        if name == "fia":
            from ambition_sprite2d_renderer.targets.characters import fia
            with patch.object(fia, "library_clips", solve):
                raw["clips"] = fia.fia_clips(fig, dv.view, raw, names=["idle", *rows])
        else:
            raw["clips"] = solve(fig, dv.view, raw, names=["idle", *rows])
        raw["frame"].update(render_scale=2, supersample=1)
        path = out / f"{name}_{grip}_{dv.view.key}_{label}.rig.json"
        path.write_text(json.dumps(raw, indent=1) + "\n", encoding="utf8")
        docs[dv.view.key] = RigDocument(raw, source_path=path)
    return docs


class HoldingRow(common.SampledRow):
    """Native articulation with an item immediately behind the near-hand part.

    Uses the same 24-degree rest angle, registered size and image-x grip as
    sheets.render_holding. Splitting at the hand's evaluated part order keeps
    intervening torso/far-arm occlusion instead of pasting over the whole body.
    This is an authoring review, not a Bevy runtime screenshot.
    """
    def __init__(self, docs, view, row, inbetweens, art):
        self.art = art
        self.pictures = {}
        self.weapon_bounds = {}
        super().__init__(docs, view, row, inbetweens)

    def render(self, t, discrete_index=None):
        key, doc = self.selected_doc(t)
        mode = (doc.frame.get("plant") or {}).get(self.row)
        if discrete_index is not None:
            lift = self.offsets[key][discrete_index]
        elif mode == "row":
            lift = self.offsets[key][0]
        elif mode == "each":
            lift = doc.plant_offsets(self.row, [t], padding=self.padding)[0]
        else:
            lift = 0.
        solved = doc.solve(self.row, t, channel_overrides=doc.lowered(self.row, t, lift)) if lift else doc.solve(self.row, t)
        world, params = solved
        parts = ordered_parts(visible_parts(doc.parts, doc.features), params)
        hand_index = next(i for i, part in enumerate(parts) if part["name"] == "near_hand")
        hand = parts[hand_index]
        layer = copy.copy(doc)
        layer.data = dict(doc.data, parts=parts[:hand_index])
        image = layer.render_at(self.row, t, solved=solved, padding=self.padding)
        k = int(doc.frame.get("render_scale", 1))
        if key not in self.pictures:
            px_per_unit = float(doc.data.get("chargen", {}).get("px_per_cm", .62)) / WORLD_PER_CM * k
            w, h = (max(1, round(v * px_per_unit)) for v in self.art.size)
            with Image.open(self.art.image) as source:
                pic = source.convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
            pivot = ((.5 if self.art.grip is None else self.art.grip) * w, h / 2)
            r = math.ceil(math.hypot(max(pivot[0], w - pivot[0]), h)) + 2
            pad = Image.new("RGBA", (2*r, 2*r))
            pad.alpha_composite(pic, (round(r-pivot[0]), round(r-pivot[1])))
            self.pictures[key] = pad, r
        pad, radius = self.pictures[key]
        turn = world["near_grip"].angle - float(hand.get("rest_angle", 0.))
        item = pad.rotate(24. - turn, resample=Image.Resampling.BICUBIC)
        gx, gy = world["near_grip"].origin
        position = round((gx+self.padding)*k-radius), round((gy+self.padding)*k-radius)
        if discrete_index is not None:
            # Report the item before occlusion. A torso must not conceal an
            # art-through-floor problem; alpha >16 excludes nearly clear glow.
            item_box = item.getchannel("A").point(lambda a: 255 if a > 16 else 0).getbbox()
            if item_box:
                self.weapon_bounds[discrete_index] = (item_box[0]+position[0], item_box[1]+position[1],
                                                      item_box[2]+position[0], item_box[3]+position[1])
        image.alpha_composite(item, position)
        layer.data = dict(doc.data, parts=parts[hand_index:])
        image.alpha_composite(layer.render_at(self.row, t, solved=solved, padding=self.padding))
        box = image.getbbox()
        if box and (0 in box[:2] or box[2] == image.width or box[3] == image.height):
            raise ValueError(f"Weapon review overscan too small: {key}/{self.row}/{t:g}")
        return ReviewFrame(image)


def boundaries(sample, move_duration_ms=None):
    duration = move_duration_ms or sample.count * float(sample.clip["duration_ms"])
    return [round(i*duration/sample.count/10)*10 for i in range(sample.count+1)]


def cadence_label(move_duration_ms):
    return f"move phase {move_duration_ms} ms; exported frames" if move_duration_ms else "library frame cadence; engine moves may drive phase"


def render_review(name, grip, view, row, versions, out, args, item):
    samples = list(versions.values())
    box = common.bounds(samples)
    w, h = box[2]-box[0], box[3]-box[1]
    n = min(args.samples, max(s.count for s in samples))
    margin, label_w, header, cap = 14, 170, 92, 28
    sheet = Image.new("RGB", (label_w+n*w+margin, header+len(samples)*(h+cap)+margin), common.BG)
    draw = ImageDraw.Draw(sheet)
    heading = f"{name.title()} · {grip.replace('_', ' ')} · {row.replace('_', ' ')}"
    draw.text((margin, 10), heading, font=common.font(22, True), fill=common.INK)
    draw.text((margin, 41), f"{view.replace('_', ' ')} · {item} · native art attachment study · common scale and floor", font=common.font(14), fill=common.MUTED)
    draw.text((margin, 64), cadence_label(args.move_duration_ms), font=common.font(13), fill=common.MUTED)
    for j, (version, sample) in enumerate(versions.items()):
        y = header+j*(h+cap)
        label = args.before_label if version == "before" else args.title
        draw.multiline_text((margin, y+18), label.replace(" ", "\n", 1), font=common.font(17, True), fill=common.INK, spacing=4)
        draw.text((margin, y+82), f"{sample.count} frames", font=common.font(13), fill=common.MUTED)
        draw.text((margin, y+101), f"{sample.clip['duration_ms']} ms/frame source", font=common.font(11), fill=common.MUTED)
        indices = [round(i*(sample.count-1)/max(1, n-1)) for i in range(n)]
        for col, idx in enumerate(indices):
            x = label_w+col*w
            sheet.paste(common.tile(sample.discrete[idx], box, sample.ground), (x, y+cap))
            draw.text((x+8, y+4), f"f{idx+1} / {sample.times[idx]:.2f}", font=common.font(12), fill=common.MUTED)
    stem = f"{name}_{grip}_{view}_{row}"
    sheet.save(out / f"{stem}.png")

    def comparison(images, detail):
        canvas = Image.new("RGB", (max(620, len(samples)*w+2*margin), h+116), common.BG)
        d = ImageDraw.Draw(canvas)
        d.text((margin, 8), f"{name.title()} · {grip.replace('_', ' ')} · {row.removeprefix('item_')}", font=common.font(20, True), fill=common.INK)
        d.text((margin, 35), f"{view.replace('_', ' ')} · {item}", font=common.font(13), fill=common.MUTED)
        d.text((margin, 55), detail, font=common.font(12), fill=common.MUTED)
        for col, (version, sample) in enumerate(versions.items()):
            x = margin+col*w
            d.text((x+6, 80), args.before_label if version == "before" else args.title, font=common.font(14, True), fill=common.INK)
            canvas.paste(common.tile(images[col], box, sample.ground), (x, 108))
        return canvas

    points = [boundaries(sample, args.move_duration_ms) for sample in samples]
    times = sorted({t for seq in points for t in seq})
    frames, durations = [], []
    for start, end in zip(times, times[1:]):
        images = [sample.discrete[min(sample.count-1, bisect_right(seq, start)-1)] for sample, seq in zip(samples, points)]
        frames.append(comparison(images, cadence_label(args.move_duration_ms)))
        durations.append(end-start)
    if not samples[-1].clip.get("loop"):
        durations[-1] += 280
    frames[0].save(out/f"{stem}.gif", save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2)
    if args.inbetweens > 2:
        frames = [comparison([sample.dense[i] for sample in samples], "Interpolation study; review only") for i in range(args.inbetweens)]
        duration = args.move_duration_ms or samples[-1].count*float(samples[-1].clip["duration_ms"])
        points = [round(i*duration/len(frames)/10)*10 for i in range(len(frames)+1)]
        durations = [b-a for a, b in zip(points, points[1:])]
        if not samples[-1].clip.get("loop"):
            durations[-1] += 280
        frames[0].save(out/f"{stem}_interpolated.gif", save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2)
    print(f"{stem}: {sheet.width}x{sheet.height}", flush=True)


def overview(name, view, rows, out, before_label, title, pairs, move_duration_ms=None):
    """Selected exported phases; fixed floor, scale and weapon-inclusive crop."""
    samples = [sample for versions in rows.values() for sample in versions.values()]
    box = common.bounds(samples)
    w, h = box[2]-box[0], box[3]-box[1]
    labels = list(next(iter(rows.values())))
    label_w, margin, header, cap, footer = 170, 14, 102, 28, 60
    image = Image.new("RGB", (label_w+len(labels)*3*w+margin, header+len(rows)*(h+cap)+footer), common.BG)
    draw = ImageDraw.Draw(image)
    draw.text((margin, 10), f"{name.title()} · held weapon poses · {view.replace('_', ' ')}", font=common.font(24, True), fill=common.INK)
    draw.text((margin, 44), "Native artwork + exported rig samples · fixed scale and idle floor · weapon extrema retained", font=common.font(14), fill=common.MUTED)
    for col, label in enumerate(labels):
        draw.text((label_w+col*3*w+8, 75), before_label if label == "before" else title, font=common.font(15, True), fill=common.INK)
    for row_index, ((grip, row), versions) in enumerate(rows.items()):
        y = header+row_index*(h+cap)
        draw.line((margin, y, image.width-margin, y), fill="#cad2d8")
        draw.text((margin, y+30), grip.replace("_", " "), font=common.font(17, True), fill=common.INK)
        draw.text((margin, y+55), pairs[grip], font=common.font(13), fill=common.MUTED)
        draw.text((margin, y+78), row.removeprefix("item_").replace("_", " "), font=common.font(13), fill=common.MUTED)
        for col, sample in enumerate(versions.values()):
            for phase_index, phase in enumerate((.25, .45, .65)):
                idx = min(range(sample.count), key=lambda i:abs(sample.times[i]-phase))
                x = label_w+(col*3+phase_index)*w
                image.paste(common.tile(sample.discrete[idx], box, sample.ground), (x, y+cap))
                draw.text((x+8, y+5), f"f{idx+1} / {sample.times[idx]:.2f}", font=common.font(12), fill=common.MUTED)
    note = ("Shield: native Viking art, review fixture at 24 x 24 world units with center grip; no runtime registration."
            if any(grip == "shield" for grip, _ in rows) else cadence_label(move_duration_ms))
    draw.text((margin, image.height-48), note, font=common.font(13), fill=common.MUTED)
    draw.text((margin, image.height-27), "Art attachment review only: visual tips are not a guarantee of authored gameplay hit regions.", font=common.font(13), fill=common.MUTED)
    if image.width > 1680:
        image = image.resize((1680, round(image.height*1680/image.width)), Image.Resampling.LANCZOS)
    row_name = next(iter(rows))[1]
    path = out / f"{name}_{view}_{row_name}_weapon_overview.png"
    image.save(path)
    print(path, flush=True)
    # All rows share the same body scale; each source clip retains its cadence.
    points = {key: {label: boundaries(sample, move_duration_ms) for label, sample in versions.items()}
              for key, versions in rows.items()}
    times = sorted({t for versions in points.values() for seq in versions.values() for t in seq})
    frames, durations = [], []
    for start, end in zip(times, times[1:]):
        canvas = Image.new("RGB", (max(700, label_w+len(labels)*w+margin), header+len(rows)*(h+cap)+footer), common.BG)
        d = ImageDraw.Draw(canvas)
        d.text((margin, 10), f"Held weapon poses · {row_name.removeprefix('item_')}", font=common.font(22, True), fill=common.INK)
        d.text((margin, 44), f"{view.replace('_', ' ')} · {cadence_label(move_duration_ms)}", font=common.font(12), fill=common.MUTED)
        for col, label in enumerate(labels):
            d.text((label_w+col*w+8, 75), before_label if label == "before" else title, font=common.font(15, True), fill=common.INK)
        for row_index, (key, versions) in enumerate(rows.items()):
            grip, row = key
            y = header+row_index*(h+cap)
            d.line((margin, y, canvas.width-margin, y), fill="#cad2d8")
            d.text((margin, y+30), grip.replace("_", " "), font=common.font(17, True), fill=common.INK)
            d.text((margin, y+55), pairs[grip], font=common.font(13), fill=common.MUTED)
            for col, (label, sample) in enumerate(versions.items()):
                idx = min(sample.count-1, bisect_right(points[key][label], start)-1)
                canvas.paste(common.tile(sample.discrete[idx], box, sample.ground), (label_w+col*w, y+cap))
        note = "Native art attachment study" + ("; shield is a review fixture." if any(grip == "shield" for grip, _ in rows) else ".")
        d.text((margin, canvas.height-48), note, font=common.font(12), fill=common.MUTED)
        d.text((margin, canvas.height-27), "Gameplay hit regions are not shown.", font=common.font(12), fill=common.MUTED)
        frames.append(canvas)
        durations.append(end-start)
    durations[-1] += 350
    frames[0].save(path.with_suffix(".gif"), save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("--game-root", type=Path, required=True)
    parser.add_argument("--character", choices=("female", "male", "crew", "fia"), action="append")
    parser.add_argument("--view", choices=tuple(VIEW_BY_KEY), action="append")
    parser.add_argument("--grip", choices=tuple(GRIP_ITEMS), action="append")
    parser.add_argument("--item", action="append", default=[], metavar="GRIP=ITEM", help="Use another registered native prop for a selected grip")
    parser.add_argument("--row", choices=ROWS, action="append")
    parser.add_argument("--previous-motion", type=Path)
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--inbetweens", type=int, default=12)
    parser.add_argument("--before-label", default="Previous poses")
    parser.add_argument("--title", default="Revised poses")
    parser.add_argument("--overview-row", choices=ROWS, action="append", help="Default: every selected attack direction")
    parser.add_argument("--move-duration-ms", type=int, help="Review exported frames at explicit gameplay move phase instead of library cadence")
    args = parser.parse_args()
    if args.samples < 2 or args.inbetweens < 2:
        parser.error("samples and inbetweens must be at least 2")
    args.outdir = args.outdir.resolve()
    args.outdir.mkdir(parents=True, exist_ok=True)
    grips = list(dict.fromkeys(args.grip or GRIP_ITEMS))
    rows = list(dict.fromkeys(args.row or ROWS))
    pairs = dict(GRIP_ITEMS)
    for pair in args.item:
        key, separator, value = pair.partition("=")
        if not separator or key not in pairs or not value:
            parser.error("--item expects a recognized grip and an item ID, e.g. blade=pool_noodle")
        pairs[key] = value
    if args.move_duration_ms is not None and args.move_duration_ms <= 0:
        parser.error("move duration must be positive")
    arts, provenance = artwork(args.game_root.resolve(), args.outdir, grips, pairs)
    old = common.previous_module(args.previous_motion, "review_previous_weapon_motion") if args.previous_motion else None
    fingerprints = dict(SOURCE_FINGERPRINTS)
    if args.previous_motion:
        fingerprints["previous-motion.py"] = hashlib.sha256(args.previous_motion.read_bytes()).hexdigest()
    keys = list(dict.fromkeys(args.view or ("side", "front_3q")))
    views = [VIEW_BY_KEY[key] for key in keys]
    measurements = []
    for name in args.character or ["female"]:
        fig, drawn = draw_views(common.character(name), views)
        svg = args.outdir / f"{name}.svg"
        svg.write_text(character_svg(fig.spec, views, drawn=(fig, drawn)), encoding="utf8")
        overview_rows = args.overview_row or [r for r in rows if r.startswith("item_swing")]
        overviews = {(key, row): {} for key in keys for row in overview_rows}
        for grip in grips:
            variants = {label: prepare(name, grip, rows, args.outdir, module, label, fig, drawn, svg)
                        for label, module in ([("before", old)] if old else []) + [("after", motion)]}
            for view in keys:
                for row in rows:
                    versions = {label: HoldingRow(docs, view, row, args.inbetweens, arts[pairs[grip]])
                                for label, docs in variants.items()}
                    render_review(name, grip, view, row, versions, args.outdir, args, pairs[grip])
                    for label, sample in versions.items():
                        gaps = [sample.ground - sample.weapon_bounds[i][3] for i in sorted(sample.weapon_bounds)]
                        measurements.append({"character": name, "grip": grip, "view": view, "row": row,
                                             "version": label, "item": pairs[grip],
                                             "render_scale": sample.base.frame.get("render_scale", 1),
                                             "frames": sample.count, "source_ms_per_frame": sample.clip["duration_ms"],
                                             "item_floor_gap_pixels": gaps, "minimum_item_floor_gap_pixels": min(gaps)})
                    if row in overview_rows:
                        overviews[view, row][grip, row] = versions
        for (view, row), selected in overviews.items():
            if selected:
                overview(name, view, selected, args.outdir, args.before_label, args.title, pairs, args.move_duration_ms)
    (args.outdir / "weapon-review.json").write_text(json.dumps({
        "source_sha256": fingerprints,
        "artwork": provenance, "grip_art_pairs": {g: pairs[g] for g in grips},
        "move_duration_ms": args.move_duration_ms,
        "measurements": measurements,
        "notes": ["Primary GIFs use library frame cadence unless explicit move duration is given; engine moves may drive phase.",
                  "Files ending _interpolated are review-only; non-loop clips pause on their last sample before replay.",
                  "Native renderer with item placed immediately behind evaluated near-hand part; not runtime capture.",
                  "Body scale, idle floor, and before/after crop are shared; weapon extrema included.",
                  "Item floor gaps measure unoccluded alpha>16 bounds at exported samples; negative means art below idle floor. This is review data, not gameplay collision.",
                  "Selected grip/art pairing does not alter registration, combat timing or hit regions."],
    }, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
