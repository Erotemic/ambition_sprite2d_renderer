#!/usr/bin/env python3
"""Review selected Alice_v2 combat rows with her native pole, gear and effects.

Run with PYTHONPATH=. from the sprite authoring repository. This creates
authoring comparisons only; it does not publish or regenerate the cast.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw

import review_chargen_moves as common
from ambition_sprite2d_renderer.authoring.rigdoc import reframe_document
from ambition_sprite2d_renderer.chargen import extras, motion
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, character_svg, draw_views, view_document
from ambition_sprite2d_renderer.targets.characters import alice_v2 as alice
from ambition_sprite2d_renderer.targets.characters import _alice_v2_motion as alice_motion
from ambition_sprite2d_renderer.targets.characters._alice_v2_gear import alice_parts
from ambition_sprite2d_renderer.targets.characters._svg_fighter_effects import compose_rig_frame
from ambition_sprite2d_renderer.core.equivalence import parse_ron

DEFAULT_ROWS = ("jab", "attack_side", "slash", "smash_forward", "air_forward", "air_back", "one_time_pad", "key_exchange")


def previous_module(path, name, package="targets.characters"):
    spec = importlib.util.spec_from_file_location("ambition_sprite2d_renderer." + package + "." + name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def prepare(fig, drawn, svg, out, module, label, names, keys):
    """One Alice library, selected native row/view solves, unchanged body art."""
    lib = module.alice_library(fig)
    paths = {}
    for dv in drawn:
        if dv.view.key not in keys:
            continue
        raw = view_document(fig.spec, fig, dv, svg, out)
        solver = ViewSolver(fig, dv.view, raw, PX_PER_CM)
        raw["clips"] = {name: motion.solve_clip(lib[name], solver) for name in names}
        reframe_document(raw, width=alice.FRAME_W, height=alice.FRAME_H,
                         center_x=alice.FRAME_CX, ground_y=alice.FRAME_GROUND,
                         render_scale=2, supersample=1)
        raw["chargen"]["publish_views"] = {name: lib[name].view for name in names}
        path = out / f"alice_{dv.view.key}_{label}.rig.json"
        path.write_text(json.dumps(raw, indent=1) + "\n", encoding="utf8")
        paths[dv.view.key] = path
    return alice.AliceSheet(paths, rows=[name for name in names if name != "idle"]), {
        name: {"frames": lib[name].frames, "ms_per_frame": lib[name].ms, "view": lib[name].view}
        for name in names}


class AliceRow(common.SampledRow):
    """Alice's normal rig/effect compositor with review overscan and cropping."""
    def __init__(self, sheet, view, row, inbetweens):
        self.sheet = sheet
        self.pole_samples = {}
        super().__init__(sheet.docs, view, row, inbetweens)

    def selected_doc(self, t):
        doc, _path = self.sheet.doc_at(self.row, t) if self.view == "published" else self.sheet.doc_of(self.row, self.view)
        return doc.data["chargen"]["view"], doc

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
        path = self.sheet.paths[key]
        select = (lambda u: self.sheet.doc_at(self.row, u)) if self.view == "published" else None
        behind, front = alice._effects(doc, path, self.row, self.count, select=select)
        denominator = self.count if self.clip.get("loop") else max(1, self.count-1)
        index = discrete_index if discrete_index is not None else t * denominator
        image = compose_rig_frame(doc, self.row, index, self.count, behind=behind, front=front,
                                  solved=solved, padding=self.padding, fx_pieces=True)
        if discrete_index is not None:
            world, params = solved
            local = alice._pole_local(path)
            g = world["near_grip"]
            ends = {name: g.to_world(local[name]) for name in ("tip", "butt", "grip")}
            delta = (ends["tip"][0]-ends["grip"][0], ends["tip"][1]-ends["grip"][1])
            length = math.hypot(*delta) or 1.
            near, far = world["near_grip"].origin, world["far_grip"].origin
            gap = abs((far[0]-near[0])*delta[1]-(far[1]-near[1])*delta[0])/length
            self.pole_samples[discrete_index] = {"view": key, "phase": t,
                "pole_points": ends, "pole_shown": alice._pole_shown(params),
                "offhand_axis_gap_logical_px": gap,
                "effects": {k: v for k, v in params.items() if k.startswith("fx.")}}
        box = image.getbbox()
        if box and (0 in box[:2] or box[2] == image.width or box[3] == image.height):
            raise ValueError(f"Alice review overscan too small: {self.row}/{key}/{t:g}")
        return common.ReviewFrame(image)


def polygon_area(poly):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly, poly[1:]+poly[:1]))) / 2 if len(poly) > 2 else 0.


def moveset_windows(path):
    """Read gameplay timing without deriving or changing combat authority.

    The existing emitted-RON reader accepts this authored file apart from its
    raw `r#None` recovery enum. That enum is irrelevant to this timing report.
    All windows and durations come from the file; no fighter stats live here.
    """
    if path is None:
        return {}
    data = parse_ron(path.read_text(encoding="utf8").replace("r#None", "None"))
    found = {}

    def walk(value):
        if isinstance(value, dict):
            for move in value.get("moves", []):
                duration = float(move["duration_s"])
                row = move["clip"]["clip"]
                active_windows = [{"start_s": float(w["start_s"]), "end_s": float(w["end_s"]),
                                   "volumes": w.get("volumes", [])}
                                  for w in move.get("windows", []) if w["tag"] == "Active"]
                active = [[w["start_s"]/duration, w["end_s"]/duration] for w in active_windows]
                found.setdefault(row, []).append({"id": move["id"], "duration_s": duration,
                    "active_phase_intervals": active, "active_windows": active_windows})
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(data)
    return found


def geometry_audit(sheet, rows, views):
    """Dense authoring samples; endpoint clearance is not physics clearance."""
    result = []
    for view in views:
        for row in rows:
            samples = []
            for i in range(81):
                t = i / 80
                doc, path = sheet.doc_at(row, t) if view == "published" else sheet.doc_of(row, view)
                world, params = doc.solve(row, t)
                if not alice._pole_shown(params):
                    continue
                g = world["near_grip"]
                pole = alice._pole_local(path)
                tip, butt = [g.to_world(pole[key]) for key in ("tip", "butt")]
                near, far = g.origin, world["far_grip"].origin
                dx, dy = tip[0]-near[0], tip[1]-near[1]
                gap = abs((far[0]-near[0])*dy-(far[1]-near[1])*dx)/(math.hypot(dx,dy) or 1.)
                sample = {"phase": t, "view": doc.data["chargen"]["view"],
                    "pole_floor_clearance_logical_px": float(doc.frame["ground_y"])-max(tip[1],butt[1]),
                    "offhand_axis_gap_logical_px": gap, "tip": tip, "butt": butt,
                    "feet": {key: world[key+"_leg_foot"].origin for key in ("near", "far")}}
                if not all(math.isfinite(x) for point in (tip, butt, near, far) for x in point):
                    raise ValueError(f"nonfinite Alice geometry: {row}/{view}/{t}")
                samples.append(sample)
            result.append({"row": row, "view": view, "samples": samples,
                "min_pole_floor_clearance_logical_px": min((s["pole_floor_clearance_logical_px"] for s in samples), default=None),
                "max_offhand_axis_gap_logical_px": max((s["offhand_axis_gap_logical_px"] for s in samples), default=None)})
    return result


def timing_audit(sheets, hitboxes, windows):
    """Compare the gameplay Active window to the native exported frame cells.

    The engine chooses floor(move_phase * frame_count); the authoring samples
    inside a nonlooping clip are i/(frame_count-1). The two phases differ.
    This checks authoring metadata, not collision success in the game.
    """
    result = []
    for label, sheet in sheets.items():
        for row, count, ms in sheet.rows():
            box = hitboxes[label].get(row, {})
            frames = box.get("active_frames", [])
            for move in windows.get(row, []):
                active = move["active_phase_intervals"]
                duration = sum(b-a for a,b in active)
                overlap = sum(max(0., min(b,(i+1)/count)-max(a,i/count)) for a,b in active for i in frames)
                displayed = sorted({i for a,b in active for i in range(count)
                    if min(b,(i+1)/count) > max(a,i/count)})
                result.append({"version": label, "row": row, **move,
                    "frames": count, "library_ms_per_frame": ms,
                    "frames_displayed_during_gameplay_active": displayed,
                    "authored_contact_frames": frames,
                    "contact_basis": "named_cues" if box.get("contact_cues") else "legacy_effect_threshold",
                    "gameplay_active_covered_by_contact_cells_fraction": overlap/duration if duration else None})
    return result


def geometry_bindings(sheets, hitboxes, windows):
    """Inspect the existing runtime's shape choice at each window opening.

    The move resolver samples a native frame shape once at window start.
    A missing frame falls back to the row shape, then to the RON volume.
    Shapes here are in sprite-frame pixels, before the runtime's body-space
    conversion, art-area minimum and reach back to the body origin. This is
    a source-based inspection, not an executed gameplay trace.
    """
    def populated(shape):
        return bool(shape.get("poly") or shape.get("parts") or shape.get("bbox"))

    result = []
    for label, sheet in sheets.items():
        for row, count, _ms in sheet.rows():
            box = hitboxes[label].get(row, {})
            for move in windows.get(row, []):
                for beat, (interval, window) in enumerate(zip(move["active_phase_intervals"], move["active_windows"])):
                    phase = interval[0]
                    display_index = min(count - 1, int(math.floor(phase * count)))
                    shape, basis = box, "sprite_row"
                    shape_frames = box.get("frames", [])
                    index = None
                    if shape_frames:
                        index = min(len(shape_frames) - 1, int(math.floor(phase * len(shape_frames))))
                        candidate = shape_frames[index]
                        if populated(candidate):
                            shape, basis = candidate, "sprite_frame"
                    cue = next((cue for cue in box.get("contact_cues", [])
                                if cue["start"] <= phase < cue["end"]), None)
                    volumes = []
                    for volume in window["volumes"]:
                        uses_native = volume.get("vfx") is not None and populated(shape)
                        volumes.append({"geometry_source": basis if uses_native else "moveset",
                            "shape": {key: shape[key] for key in ("poly", "parts", "bbox") if key in shape}
                                     if uses_native else volume.get("shape"),
                            "damage": volume.get("damage"), "reaction": volume.get("reaction"),
                            "vfx": volume.get("vfx")})
                    result.append({"version": label, "row": row, "move": move["id"], "beat": beat + 1,
                        "active_phase_interval": interval, "display_frame": display_index,
                        "display_pose_sample": display_index / max(1, count - 1),
                        "geometry_frame": index, "frame_count_matches_row": not shape_frames or len(shape_frames) == count,
                        "contact_name": cue["name"] if cue else None, "volumes": volumes})
    return result


def gameplay_strip(view, row, versions, move, out, before_label, title):
    """Reuse native exported pictures at the frames a gameplay phase selects."""
    active = move["active_phase_intervals"]
    if not active:
        return
    if len(active) == 1:
        a,b = active[0]
        phases = (("Startup", a*.5), ("Active starts", a), ("Active middle", (a+b)*.5),
                  ("Active ends", math.nextafter(b, a)), ("Recovery", (b+1)*.5))
    else:
        phases = [("Startup", active[0][0]*.5)]
        for beat, (a,b) in enumerate(active, 1):
            phases.extend(((f"Beat {beat} starts", a), (f"Beat {beat} middle", (a+b)*.5)))
        phases.append(("Recovery", (active[-1][1]+1)*.5))
    box = common.bounds(versions.values())
    w,h = box[2]-box[0], box[3]-box[1]
    label_w, header, cap, margin = 164, 100, 46, 14
    image = Image.new("RGB", (label_w+len(phases)*w+margin, header+len(versions)*(h+cap)+margin), common.BG)
    draw = ImageDraw.Draw(image)
    draw.text((margin,10), f"Alice · {move['id'].replace('_',' ')} · {view.replace('_',' ')}", font=common.font(22,True),fill=common.INK)
    spans = ", ".join(f"{a:.3f}–{b:.3f}" for a,b in active)
    draw.text((margin,42), f"Source moveset {move['duration_s']*1000:.0f} ms · Active phases {spans} · live clock may be retimed", font=common.font(14),fill=common.MUTED)
    draw.text((margin,66), "Authoring preview: exported frames selected by move phase; not a running-game capture", font=common.font(14),fill=common.MUTED)
    for j,(version,sample) in enumerate(versions.items()):
        y = header+j*(h+cap)
        label = before_label if version == "before" else title
        draw.multiline_text((margin,y+25),label.replace(" ","\n",1),font=common.font(17,True),fill=common.INK,spacing=4)
        for col,(caption,phase) in enumerate(phases):
            index = min(sample.count-1,math.floor(phase*sample.count))
            x=label_w+col*w
            draw.text((x+8,y+4),caption,font=common.font(13,True),fill=common.INK)
            draw.text((x+8,y+24),f"move {phase:.3f} / f{index+1} of {sample.count}",font=common.font(12),fill=common.MUTED)
            image.paste(common.tile(sample.discrete[index],box,sample.ground),(x,y+cap))
    image.save(out / f"Alice_{view}_{row}_gameplay.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("--row", action="append")
    parser.add_argument("--view", choices=(*VIEW_BY_KEY, "published"), action="append")
    parser.add_argument("--motion-file", type=Path, help="Use a saved Alice motion module as the candidate")
    parser.add_argument("--shared-motion-file", type=Path, help="Shared library used by --motion-file")
    parser.add_argument("--previous-motion", type=Path, help="Earlier Alice motion module for comparison")
    parser.add_argument("--previous-target", type=Path, help="Earlier Alice target for its previous hit-geometry contract")
    parser.add_argument("--previous-shared-motion", type=Path, help="Earlier shared library used by the earlier Alice module")
    parser.add_argument("--moveset", type=Path, help="Read gameplay Active windows from the game's Alice RON moveset")
    parser.add_argument("--audit-row", action="append", default=[], help="Solve this additional row for geometry/timing only")
    parser.add_argument("--skip-images", action="store_true", help="Only prepare selected rigs and audit geometry/timing")
    parser.add_argument("--samples", type=int, default=7)
    parser.add_argument("--inbetweens", type=int, default=12)
    parser.add_argument("--before-label", default="Previous poses")
    parser.add_argument("--title", default="Revised poses")
    args = parser.parse_args()
    if args.samples < 2 or args.inbetweens < 2:
        parser.error("samples and inbetweens must be at least two")
    out = args.outdir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = list(dict.fromkeys(args.row or DEFAULT_ROWS))
    views = list(dict.fromkeys(args.view or ("side", "published")))
    keys = set(views)-{"published"}
    if "published" in views:
        keys.update(("side", "front_3q", "back_3q"))
    candidate = previous_module(args.motion_file, "_review_candidate_alice") if args.motion_file else alice_motion
    if args.shared_motion_file:
        if args.motion_file is None:
            parser.error("--shared-motion-file requires --motion-file")
        candidate.build_library = previous_module(args.shared_motion_file, "_review_candidate_shared", "chargen").build_library
    old = previous_module(args.previous_motion, "_review_previous_alice") if args.previous_motion else None
    old_target = previous_module(args.previous_target, "_review_previous_target") if args.previous_target else alice
    if args.previous_target and old is None:
        parser.error("--previous-target requires --previous-motion")
    if args.previous_shared_motion:
        if old is None:
            parser.error("--previous-shared-motion requires --previous-motion")
        old.build_library = previous_module(args.previous_shared_motion, "_review_previous_shared", "chargen").build_library
    variants = ([("before", old)] if old else []) + [("after", candidate)]
    sources = {"shared_motion.py": Path(motion.__file__), "alice_motion.py": Path(candidate.__file__),
               "alice_v2.py": Path(alice.__file__), "review_alice_fighter.py": Path(__file__),
               "review_chargen_moves.py": Path(common.__file__), "alice_v2.chargen.yaml": alice.SPEC_PATH,
               "alice_v2.overlay.svg": Path(alice.__file__).resolve().parents[2]/"data/overlays/alice_v2.overlay.svg"}
    for name in ("_alice_v2_gear.py", "_svg_fighter_effects.py", "_creature_fx.py"):
        sources[name] = Path(alice.__file__).with_name(name)
    for name in ("pose3d.py", "combat_turn.py", "rig.py"):
        sources[name] = Path(motion.__file__).with_name(name)
    for name in ("contact_cues.py", "rigdoc.py", "part_flipbook.py"):
        sources[name] = Path(motion.__file__).parents[1] / "authoring" / name
    if old:
        sources["previous_alice_motion.py"] = Path(old.__file__)
    if args.previous_target:
        sources["previous_alice_v2.py"] = args.previous_target
    sources["alice_contacts.py"] = Path(alice.__file__).with_name("_alice_v2_contacts.py")
    for name, path in (("previous_shared_motion.py", args.previous_shared_motion),
                       ("candidate_shared_motion.py", args.shared_motion_file), ("moveset.ron", args.moveset)):
        if path:
            sources[name] = path
    fingerprints = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in sources.items()}
    spec = alice.load_spec()
    svg = out / "alice.svg"
    with extras.using(alice_parts):
        fig, drawn = draw_views(spec)
        svg.write_text(alice._with_room_for_the_pole(character_svg(spec, drawn=(fig, drawn))), encoding="utf8")
    audited = list(dict.fromkeys([*names, *args.audit_row]))
    prepared = {label: prepare(fig, drawn, svg, out, module, label, ["idle", *audited], keys)
                for label, module in variants}
    sheets = {label: pair[0] for label,pair in prepared.items()}
    hitboxes = {label: (old_target if label == "before" else alice).attack_hitboxes(sheet)
                for label, sheet in sheets.items()}
    windows = moveset_windows(args.moveset)
    measurements = []
    for view in ([] if args.skip_images else views):
        overview = {}
        for row in names:
            samples = {label: AliceRow(sheet, view, row, args.inbetweens) for label, sheet in sheets.items()}
            common.render_review("Alice", view, row, samples, out, args.samples, args.before_label, args.title)
            for move in windows.get(row, []):
                gameplay_strip(view, row, samples, move, out, args.before_label, args.title)
            overview[row] = samples
            for label, sample in samples.items():
                measurements.append({"version": label, "view": view, "row": row,
                    "frames": sample.count, "source_ms_per_frame": sample.clip["duration_ms"],
                    "floor_reference_pixels": sample.ground, "render_scale": 2,
                    "padding_logical_pixels": sample.padding, "samples": sample.pole_samples})
        common.overview("Alice", view, overview, out, args.before_label, args.title, heading="range-pole fighting poses")
    for label, boxes in hitboxes.items():
        for row, box in boxes.items():
            n = int(sheets[label].doc_of(row)[0].clips[row]["frames"])
            box["contact_phase_intervals"] = [[cue["start"], cue["end"]] for cue in box.get("contact_cues", [])]
            if not box["contact_phase_intervals"]:
                box["contact_phase_intervals"] = [[box["active_frames"][0]/n, (box["active_frames"][-1]+1)/n]]
            box["polygon_area_px2"] = polygon_area(box.get("poly", [])) if box.get("poly") else None
            for cue in box.get("contact_cues", []):
                cue["polygon_area_px2"] = polygon_area(cue.get("poly", [])) if cue.get("poly") else None
    geometry = {label: geometry_audit(sheet, audited, views) for label,sheet in sheets.items()}
    timing = timing_audit(sheets, hitboxes, windows)
    (out / "alice-review.json").write_text(json.dumps({
        "source_sha256": fingerprints,
        "sources_unchanged_during_review": all(hashlib.sha256(path.read_bytes()).hexdigest() == fingerprints[key] for key,path in sources.items()),
        "nominal_clips": {label: pair[1] for label,pair in prepared.items()},
        "prepared_clips": {label: {view: {name: {key: doc.clips[name][key] for key in ("frames", "duration_ms", "loop")}
            for name in audited} for view,doc in sheet.docs.items()} for label,sheet in sheets.items()},
        "measurements": measurements, "published_attack_hitboxes": hitboxes,
        "geometry_audit": geometry, "gameplay_timing": timing,
        "window_geometry_bindings": geometry_bindings(sheets, hitboxes, windows),
        "notes": ["Native Alice_v2 art, pole and effects; this is an authoring review, not a running-game capture.",
                  "Primary GIFs show exported library cadence; active gameplay moves may instead drive normalized phase.",
                  "Interpolated GIFs are review studies and do not change runtime tween policy.",
                  "Named contact cues select native pole samples independently of cosmetic effects; the moveset owns damage timing.",
                  "Frame geometry is selected once at each Active window opening. Empty frame plus no coarse shape retains the RON volume.",
                  "Window geometry bindings inspect the supplied runtime source contract; they are not a running-game trace.",
                  "Source move phase is retained when the character profile retimes its live move clock.",
                  "Reported geometry is in sprite-frame pixels, before body-space conversion, art-area minimum and reaching back to the body origin.",
                  "Pole endpoint measurements are rig geometry, not raster-alpha or physics clearance.",
                  "Dense geometry samples evaluate authoring curves, not runtime interpolation between published parts.",
                  "Offhand distance is diagnostic; intentional release poses are valid and this is not a grip failure threshold.",
                  "Timing coverage measures authored contact intent against gameplay windows, not visual impact or gameplay hit success."]
    }, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
