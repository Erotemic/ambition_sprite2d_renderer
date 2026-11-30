#!/usr/bin/env python3
"""Render a small chargen moveset review with the normal articulated renderer.

Run with PYTHONPATH=. from the sprite authoring repository. The PNGs and
primary GIFs show exported clip samples. A separate, marked GIF shows
interpolated poses for review, regardless of a target's tween policy. This command
does not publish game assets or generate the roster.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.chargen import motion
from ambition_sprite2d_renderer.chargen.combat_turn import view_at
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, character_svg, draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate

GROUPS = {
    "strikes": ("jab", "jab_2", "jab_3", "attack_side", "attack_up", "attack_down"),
    "smashes": ("smash_forward", "smash_up", "smash_down", "dash_attack"),
    "aerials": ("air_forward", "air_back", "air_up", "air_down", "special_up"),
    "locomotion": ("run", "dash", "jump", "fall", "land"),
}
BG = "#edf0f2"
INK = "#202d3a"
MUTED = "#526474"
ROW_LABELS = {"jab": "Jab", "jab_2": "Cross", "jab_3": "Kick"}


def font(size, bold=False):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def character(name):
    if name == "fia":
        from ambition_sprite2d_renderer.targets.characters.fia import load_spec
        return load_spec("fia")
    return generate({"female": "average_female", "male": "average_male", "crew": "heavy_male"}[name], 13, {
        "family": "crew" if name == "crew" else "cast",
        "body": {"bust_profile": "natural", "bust": .55 if name == "female" else 0.},
        "hair": {"style": "bun" if name == "female" else "short", "facial": "none"},
        "outfit": {"top": "tshirt", "top_fit": "fitted", "neckline": "crew", "sleeves": "short",
                   "outer": "none", "bottom": "trousers", "shoes": "boots", "hat": "none", "accessories": [],
                   "top_color": "#839c9f", "bottom_color": "#69503c"},
    })


def previous_module(path, name):
    spec = importlib.util.spec_from_file_location("ambition_sprite2d_renderer.chargen." + name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def prepare(name, names, out, module, label, fig, drawn, svg):
    """Build one pose library per figure and reuse it in every selected view."""
    library = module.build_library(fig)
    docs = {}
    for dv in drawn:
        raw = view_document(fig.spec, fig, dv, svg, out)

        def solve(fig, view, doc, names=None):
            solver = module.ViewSolver(fig, view, doc, PX_PER_CM)
            return {key: module.solve_clip(clip, solver) for key, clip in library.items()
                    if names is None or key in names}

        if name == "fia":
            from ambition_sprite2d_renderer.targets.characters import fia
            # Keep Fia's normal hair and coat tracks on the shared poses.
            with patch.object(fia, "library_clips", solve):
                raw["clips"] = fia.fia_clips(fig, dv.view, raw, names=names)
        else:
            raw["clips"] = solve(fig, dv.view, raw, names=names)
        raw["frame"].update(render_scale=2, supersample=1)
        path = out / f"{name}_{dv.view.key}_{label}.rig.json"
        path.write_text(json.dumps(raw, indent=1) + "\n", encoding="utf8")
        docs[dv.view.key] = RigDocument(raw, source_path=path)
    return docs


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


class SampledRow:
    def __init__(self, docs, view, row, inbetweens):
        self.docs, self.view, self.row = docs, view, row
        self.base = docs["side" if view == "published" else view]
        self.clip = self.base.clips[row]
        self.count = int(self.clip["frames"])
        self.times = [self.base.frame_time(row, i, self.count) for i in range(self.count)]
        # Overscan preserves attack/spin extrema before any review crop.
        self.padding = max(int(self.base.frame["width"]), int(self.base.frame["height"])) // 2
        self.offsets = {key: doc.plant_offsets(row, self.times, padding=self.padding)
                        for key, doc in docs.items()}
        self.discrete = [self.render(t, i) for i, t in enumerate(self.times)]
        denominator = inbetweens if self.clip.get("loop") else max(1, inbetweens - 1)
        self.dense = [self.render(i / denominator) for i in range(inbetweens)]
        self.ground = self._ground()

    def selected_doc(self, t):
        key = self.view
        if key == "published":
            key = view_at(self.clip, t, "side", self.docs)
        return key, self.docs[key]

    def render(self, t, discrete_index=None):
        key, doc = self.selected_doc(t)
        mode = (doc.frame.get("plant") or {}).get(self.row)
        if discrete_index is not None:
            lift = self.offsets[key][discrete_index]
        elif mode == "row":
            # Retain the exported row's support plane between its samples.
            lift = self.offsets[key][0]
        elif mode == "each":
            lift = doc.plant_offsets(self.row, [t], padding=self.padding)[0]
        else:
            lift = 0.
        image = doc.render_planted(self.row, t, lift, padding=self.padding)
        box = image.getbbox()
        if box and (box[0] == 0 or box[1] == 0 or box[2] == image.width or box[3] == image.height):
            raise ValueError(f"review overscan is too small for {self.row} at {t:g}")
        return image

    def _ground(self):
        # Same idle floor in both versions, even for unplanted airborne rows.
        return self.base.render_frame("idle", 0, int(self.base.clips["idle"]["frames"]),
                                      padding=self.padding).getbbox()[3]


def bounds(samples):
    boxes = [im.getbbox() for sample in samples for im in sample.discrete + sample.dense]
    boxes = [b for b in boxes if b]
    return (min(b[0] for b in boxes)-12, min(b[1] for b in boxes)-12,
            max(b[2] for b in boxes)+12, max(max(b[3] for b in boxes), max(s.ground for s in samples))+14)


def tile(image, box, ground):
    crop = image.crop(box)
    canvas = Image.new("RGBA", crop.size, BG)
    draw = ImageDraw.Draw(canvas)
    y = ground - box[1]
    draw.line((4, y, canvas.width-4, y), fill="#bdc8cf")
    canvas.alpha_composite(crop)
    return canvas.convert("RGB")


def render_review(name, view, row, versions, out, sample_count, before_label, title):
    samples = list(versions.values())
    box = bounds(samples)
    w, h = box[2]-box[0], box[3]-box[1]
    n = min(sample_count, max(s.count for s in samples))
    margin, label_w, header, cap = 14, 164, 72, 28
    sheet = Image.new("RGB", (label_w+n*w+margin, header+len(samples)*(h+cap)+margin), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 10), f"{name.title()} · {row.replace('_', ' ')} · {view.replace('_', ' ')}", font=font(22, True), fill=INK)
    draw.text((margin, 42), "Exported rig frames · common scale and crop · line = idle floor", font=font(14), fill=MUTED)
    for j, (version, sample) in enumerate(versions.items()):
        y = header+j*(h+cap)
        label = before_label if version == "before" else title
        draw.multiline_text((margin, y+18), label.replace(" ", "\n", 1), font=font(17, True), fill=INK, spacing=4)
        draw.text((margin, y+82), f"{sample.count} frames", font=font(13), fill=MUTED)
        draw.text((margin, y+101), f"{sample.clip['duration_ms']} ms/frame", font=font(13), fill=MUTED)
        indices = [round(i*(sample.count-1)/max(1,n-1)) for i in range(n)]
        for col, idx in enumerate(indices):
            x = label_w+col*w
            sheet.paste(tile(sample.discrete[idx], box, sample.ground), (x, y+cap))
            draw.text((x+8,y+4), f"f{idx+1}  /  {sample.times[idx]:.2f}", font=font(12), fill=MUTED)
    stem = f"{name}_{view}_{row}"
    sheet.save(out / f"{stem}.png")
    def comparison(images, detail):
        canvas = Image.new("RGB", (len(samples)*w+2*margin, h+92), BG)
        d = ImageDraw.Draw(canvas)
        d.text((margin,8), f"{name.title()} · {row.replace('_',' ')}", font=font(20,True), fill=INK)
        d.text((margin,35), f"{view.replace('_',' ')} · {detail}", font=font(13), fill=MUTED)
        for col,(version,sample) in enumerate(versions.items()):
            x = margin+col*w
            d.text((x+6,59), before_label if version == "before" else title, font=font(14,True), fill=INK)
            canvas.paste(tile(images[col],box,sample.ground),(x,84))
        return canvas

    # GIF time is quantized to 10 ms. Round cumulative boundaries to preserve
    # each clip's cadence and total duration without shortening every frame.
    boundaries = [[round(i*int(sample.clip["duration_ms"])/10)*10
                   for i in range(sample.count+1)] for sample in samples]
    times = sorted(set(t for points in boundaries for t in points))
    frames, durations = [], []
    for start, end in zip(times, times[1:]):
        images = [sample.discrete[min(sample.count-1, bisect_right(points,start)-1)]
                  for sample,points in zip(samples,boundaries)]
        frames.append(comparison(images, "exported frame cadence"))
        durations.append(end-start)
    current = samples[-1]
    if not current.clip.get("loop"):
        durations[-1] += 280
    frames[0].save(out/f"{stem}.gif",save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
    frames = [comparison([sample.dense[i] for sample in samples], "interpolation study; review only")
              for i in range(len(samples[0].dense))]
    duration = max(20, round(current.count*int(current.clip["duration_ms"])/len(frames)/10)*10)
    durations = [duration]*len(frames)
    if not current.clip.get("loop"):
        durations[-1] += 280
    frames[0].save(out/f"{stem}_interpolated.gif",save_all=True,append_images=frames[1:],
                   duration=durations,loop=0,disposal=2)
    print(f"{stem}: {sheet.width}x{sheet.height}",flush=True)


def overview(name, view, rows, out, before_label, title, *, heading="shared fighting poses"):
    """Three exported samples per move, with one scale for the whole sheet."""
    if not rows:
        return
    samples = [sample for versions in rows.values() for sample in versions.values()]
    box = bounds(samples)
    w, h = box[2]-box[0], box[3]-box[1]
    labels = list(next(iter(rows.values())))
    label_w, header, cap, margin = 146, 88, 28, 14
    image = Image.new("RGB", (label_w+len(labels)*3*w+margin, header+len(rows)*(h+cap)+margin), BG)
    draw = ImageDraw.Draw(image)
    draw.text((margin,10), f"{name.title()} · {heading} · {view.replace('_',' ')}", font=font(24,True),fill=INK)
    draw.text((margin,44), "Exported samples near authored phases .25, .45, .65 · one scale · idle floor",font=font(14),fill=MUTED)
    for col,label in enumerate(labels):
        draw.text((label_w+col*3*w+10,68),before_label if label=="before" else title,font=font(15,True),fill=INK)
    for row_index,(row,versions) in enumerate(rows.items()):
        y = header+row_index*(h+cap)
        draw.line((margin,y,image.width-margin,y),fill="#cad2d8")
        draw.multiline_text((margin,y+25),ROW_LABELS.get(row,row.replace("_","\n")),font=font(17,True),fill=INK,spacing=5)
        for col,sample in enumerate(versions.values()):
            for phase_index,phase in enumerate((.25,.45,.65)):
                idx = min(range(sample.count),key=lambda i:abs(sample.times[i]-phase))
                x = label_w+(col*3+phase_index)*w
                image.paste(tile(sample.discrete[idx],box,sample.ground),(x,y+cap))
                draw.text((x+8,y+5),f"f{idx+1} / {sample.times[idx]:.2f}",font=font(12),fill=MUTED)
    # Keep the overview readable inline. Every image is resized together.
    if image.width > 1520:
        image = image.resize((1520,round(image.height*1520/image.width)),Image.Resampling.LANCZOS)
    image.save(out/f"{name}_{view}_overview.png")
    if labels != ["before","after"]:
        return
    # One compact comparison plays selected clips together at their own
    # exported cadence, then holds their final pose before replaying.
    boundaries = {row: {label: [round(i*int(sample.clip["duration_ms"])/10)*10
                                for i in range(sample.count+1)]
                        for label,sample in versions.items()} for row,versions in rows.items()}
    times = sorted({t for versions in boundaries.values() for points in versions.values() for t in points})
    frames, durations = [], []
    for start,end in zip(times,times[1:]):
        canvas = Image.new("RGB",(label_w+2*w+margin,header+len(rows)*(h+cap)+margin),BG)
        d = ImageDraw.Draw(canvas)
        d.text((margin,10),heading.capitalize(),font=font(22,True),fill=INK)
        d.text((margin,42),f"{view.replace('_',' ')} · exported frame cadence",font=font(13),fill=MUTED)
        for col,label in enumerate(labels):
            d.text((label_w+col*w+10,68),before_label if label=="before" else title,font=font(15,True),fill=INK)
        for row_index,(row,versions) in enumerate(rows.items()):
            y = header+row_index*(h+cap)
            d.line((margin,y,canvas.width-margin,y),fill="#cad2d8")
            d.text((margin,y+28),ROW_LABELS.get(row,row),font=font(17,True),fill=INK)
            for col,(label,sample) in enumerate(versions.items()):
                idx = min(sample.count-1,bisect_right(boundaries[row][label],start)-1)
                canvas.paste(tile(sample.discrete[idx],box,sample.ground),(label_w+col*w,y+cap))
        frames.append(canvas)
        durations.append(end-start)
    durations[-1] += 350
    frames[0].save(out/f"{name}_{view}_overview.gif",save_all=True,append_images=frames[1:],
                   duration=durations,loop=0,disposal=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("--character", choices=("female","male","crew","fia"), action="append")
    parser.add_argument("--view", choices=(*VIEW_BY_KEY,"published"), action="append")
    parser.add_argument("--group", choices=tuple(GROUPS), action="append")
    parser.add_argument("--row", action="append", help="Select individual rows instead of groups")
    parser.add_argument("--overview-row",action="append",help="Include a selected row in a compact comparison overview")
    parser.add_argument("--previous-motion", type=Path)
    parser.add_argument("--previous-pose", type=Path)
    parser.add_argument("--before-label", default="Previous poses")
    parser.add_argument("--title", default="Revised poses")
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--inbetweens", type=int, default=24)
    args = parser.parse_args()
    if args.samples < 2 or args.inbetweens < 2:
        parser.error("samples and inbetweens must be at least 2")
    args.outdir.mkdir(parents=True,exist_ok=True)
    old = previous_module(args.previous_motion,"review_previous_motion") if args.previous_motion else None
    if args.previous_pose:
        if old is None:
            parser.error("--previous-pose requires --previous-motion")
        old_pose = previous_module(args.previous_pose,"review_previous_pose")
        old.blend, old.ViewSolver, old.RestFrame = old_pose.blend, old_pose.ViewSolver, old_pose.RestFrame
    rows = list(dict.fromkeys(args.row or [r for g in args.group or ["strikes"] for r in GROUPS[g]]))
    requested = args.view or ["published"]
    keys = list(dict.fromkeys(k for view in requested for k in
                             (("front_3q","side","back_3q") if view == "published" else (view,))))
    views = [VIEW_BY_KEY[key] for key in keys]
    for name in args.character or ["female"]:
        spec = character(name)
        fig, drawn = draw_views(spec, views)
        svg = args.outdir / f"{name}.svg"
        svg.write_text(character_svg(spec,views,drawn=(fig,drawn)),encoding="utf8")
        variants = {}
        for label,module in ([("before",old)] if old else [])+[("after",motion)]:
            variants[label] = prepare(name,["idle",*rows],args.outdir,module,label,fig,drawn,svg)
        for view in requested:
            overview_rows = {}
            for row in rows:
                versions = {label:SampledRow(docs,view,row,args.inbetweens) for label,docs in variants.items()}
                render_review(name,view,row,versions,args.outdir,args.samples,args.before_label,args.title)
                if row in (args.overview_row or []):
                    overview_rows[row] = versions
            overview(name,view,overview_rows,args.outdir,args.before_label,args.title)


if __name__ == "__main__":
    main()
