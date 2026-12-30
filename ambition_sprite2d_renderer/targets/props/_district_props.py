"""Scenery props of the gate network's districts, drawn in room coordinates.

Each prop of a district room (`pirate_port_props`, `ninja_village_props`) is
drawn on a canvas whose window is its FRAME in the room's own coordinates
(world units, y down, the room's top left at 0, 0). So the art is drawn
where the room's walk lines are: a gallery, a roof or a yard is drawn at the
y of the one-way platform that the room places there
(`tools/ambition_ldtk_tools/specs/<district>/make_specs.py`). The room places
the prop over its frame's top left, at the body box of the published sheet
(`specs/<district>/props.py`). The numbers of both are the rooms'.

Each prop is its own target (its own sheet, one `idle` frame). No drop
shadows: form shade on a thing's own faces only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageFilter

from ...authoring.sheet_build import build_sheet
from ...authoring.western_toon import grade
from ...authoring.texel_density import foreground_density, prop_density
from ...image_io import settle_edge_colours
from ._town_kit import Canvas, Kit
from ._door_leaf import OPENING_FRAMES, ROW as DOOR_ROW, DoorLeaf, doorway, opening as door_opening


@dataclass(frozen=True)
class Piece:
    """One prop: its frame in its room (x0, y0, x1, y1) and how it is drawn."""

    frame: Tuple[float, float, float, float]
    draw: Callable[[Canvas, Kit], None]
    px: float | None = None
    traits: Tuple[str, ...] = ("scenery",)
    sever_parts: int = 0
    # Optional per-part anchors in the original authoring coordinates.
    sever_anchors: Callable[[Canvas], tuple[dict[str, tuple[float, float]], ...]] | None = None
    contacts: tuple[tuple[str, tuple[float, float]], ...] = ()
    #: Frames of `idle`. With more than one, `draw` takes the loop time, 0 to 1.
    frames: int = 1
    frame_ms: int = 400
    #: Width in world units of the dark contour inside the silhouette.
    ink: float = 0.0
    #: The body box of the sheet in room coordinates (x0, y0, x1, y1). The
    #: rooms place a prop by it. Leave it out to measure the art. State it when
    #: a moving part goes to its own piece, so that the placement stays.
    body: Tuple[float, float, float, float] | None = None
    #: The leaves of a door, in room coordinates: the piece opens
    #: (`_door_leaf`).
    leaves: Tuple[DoorLeaf, ...] = ()
    #: The leaves of a door that is a piece of its own (`split_door`). This
    #: piece shows the dark behind them.
    doorway: Tuple[DoorLeaf, ...] = ()
    #: The name and the piece that this one is cut from: the same picture, in
    #: this piece's `frame`.
    part_of: "Tuple[str, Piece] | None" = None
    #: A picture that another pen draws, at `px`, in place of `draw`.
    picture: Callable[[], Image.Image] | None = None
    #: Named rows for the states of a machine.
    actions: tuple[tuple[str, int, int, Callable], ...] = ()

    @classmethod
    def foreground(cls, frame, draw, *, enlarged=1.0, **kwargs):
        """Set the source resolution from the size of the prop in the room.

        ``enlarged`` is the largest scale at which a room draws the frame."""
        return cls(frame, draw, px=foreground_density(frame, enlarged), **kwargs)

    def __post_init__(self):
        if self.px is None:
            object.__setattr__(self, "px", prop_density(self.frame))


#: A palette with `"look": "western"` gives its pieces the colours of
#: `authoring.western_toon` in this part, and a line of at least this width.
#: The trains keep their own paint.
WESTERN_GRADE, WESTERN_INK = 0.7, 1.3
WESTERN_TRAIN = ("coach", "belt_passenger", "belt_luggage", "belt_observation", "_car_", "tank_car", "caboose", "engine", "rustler", "line_box", "line_flat", "line_driver",
                 "line_truck", "line_side_rod", "line_main_rod", "hulk", "sled", "tipped_wagon")

#: The black of the void. It has no light on it, so no look changes it.
VOID = (2, 2, 4)

#: The mark of a foreground prop. The cast has a contour of about one unit.
INK = 0.9


def contour(image: Image.Image, width: float) -> Image.Image:
    """Darken the inner edge of the silhouette. ``width`` is in pixels.

    The contour stays inside the art, so the frame and the anchors do not
    move. It keeps the hue of the material. An edge that touches the frame
    gets no line: there the art meets the ground or its next copy.
    """
    pad = math.ceil(width * 3)
    data = np.asarray(image, np.float32)
    alpha = np.pad(data[..., 3], pad, mode="edge")
    soft = Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(width * .7))
    cover = np.asarray(soft, np.float32)[pad:-pad, pad:-pad] / 255.0
    # A straight edge has cover 0.5. It is 0.92 at one contour width inside.
    line = np.clip((0.95 - cover) / 0.12, 0, 1) * (data[..., 3] > 0)
    ink = data[..., :3] * .30 + np.array((13, 10, 14), np.float32)
    out = data.copy()
    out[..., :3] = data[..., :3] * (1 - line[..., None] * .88) + ink * line[..., None] * .88
    return Image.fromarray(np.rint(out).astype(np.uint8), "RGBA")


def split_door(pieces: Dict[str, Piece], wall: str, door: str, leaves: Tuple[DoorLeaf, ...], margin: float = 8.0) -> None:
    """Make the door that is drawn in `wall` a piece of its own, `door`, and
    leave a doorway. The rooms place `door` over the wall at its frame, on the
    zone, and it opens. A wall with two doors is split two times."""
    whole = pieces[wall]
    base = whole.part_of[1] if whole.part_of else replace(whole, doorway=())
    x0, y0, x1, y1 = whole.frame
    snap = lambda v, origin, up: origin + (math.ceil if up else math.floor)((v - origin) * whole.px) / whole.px
    box = (max(x0, snap(min(leaf.box[0] for leaf in leaves) - margin, x0, False)), max(y0, snap(min(leaf.box[1] for leaf in leaves) - margin, y0, False)),
           min(x1, snap(max(leaf.box[2] for leaf in leaves) + margin, x0, True)), min(y1, snap(max(leaf.box[3] for leaf in leaves) + margin, y0, True)))
    pieces[wall] = replace(whole, doorway=(*whole.doorway, *leaves))
    pieces[door] = Piece(box, whole.draw, px=whole.px, traits=whole.traits, leaves=leaves, part_of=(wall, base))


def draw(name: str, piece: Piece, pal: dict, sun: float = -1.0, frame: int = 0) -> Image.Image:
    if piece.part_of:
        source, whole = piece.part_of
        image = draw(source, whole, pal, sun)
        left, top = (round((piece.frame[i] - whole.frame[i]) * piece.px) for i in (0, 1))
        w, h = frame_size(piece)
        return image.crop((left, top, left + w, top + h))
    image = piece.picture() if piece.picture else _drawn(name, piece, pal, sun, frame)
    return doorway(image, piece.doorway, piece.px, piece.frame[:2]) if piece.doorway else image


def _drawn(name: str, piece: Piece, pal: dict, sun: float, frame: int) -> Image.Image:
    x0, y0, x1, y1 = piece.frame
    c = Canvas(name, x1 - x0, y1 - y0, origin=(x0, y0), ppu=piece.px)
    k = Kit(c, pal, sun=sun)
    piece.draw(c, k, *([frame / piece.frames] if piece.frames > 1 else []))
    image = c.image()
    if pal.get("look") == "western" and not any(part in name for part in WESTERN_TRAIN):
        data = np.asarray(image.convert("RGBA"), np.float32).copy()
        void = (np.abs(data[..., :3] - VOID) <= 2).all(-1)
        data[..., :3] += (grade(data[..., :3]) - data[..., :3]) * WESTERN_GRADE
        data[void, :3] = VOID
        image = Image.fromarray(np.rint(data).astype(np.uint8), "RGBA")
        return contour(image, max(piece.ink, WESTERN_INK) * piece.px)
    return contour(image, piece.ink * piece.px) if piece.ink else image


def frame_size(piece: Piece) -> Tuple[int, int]:
    x0, y0, x1, y1 = piece.frame
    return int(round((x1 - x0) * piece.px)), int(round((y1 - y0) * piece.px))


def body_metrics(piece: Piece) -> dict:
    """The metrics of `Piece.body`, as `alpha_bbox_metrics` states them."""
    fw, fh = frame_size(piece)
    x0, y0, x1, y1 = (int(round((v - piece.frame[i % 2]) * piece.px)) for i, v in enumerate(piece.body))
    feet = (x0 + x1 - 1) / 2.0, y1 - 1.0
    return {"body_pixel_bbox": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0},
            "feet_pixel": {"x": round(feet[0], 3), "y": round(feet[1], 3)},
            "feet_anchor_norm": {"x": round(feet[0] / fw - 0.5, 6), "y": round(0.5 - feet[1] / fh, 6)}}


def _actor(name: str, piece: Piece) -> dict:
    traits = ["prop", "scenery", *piece.traits]
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": traits},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": traits,
    }


def _parts_that_make_one(parts: List[Image.Image]) -> Tuple[List[Image.Image], Image.Image]:
    """The layers and the whole picture that they make, in the colours that the
    sheet's writer gives to faint pixels. It takes those colours from the firm
    pixels beside each one, and between two layers the whole has other
    neighbours than each layer. Such a pixel is almost clear: it goes, so the
    layers of a cut make the same picture as the whole."""
    parts = [settle_edge_colours(part) for part in parts]
    def whole():
        made = Image.new("RGBA", parts[0].size)
        for part in parts:
            made.alpha_composite(part)
        return made
    made = np.asarray(whole())
    odd = (made != np.asarray(settle_edge_colours(whole()))).any(-1) & (made[..., 3] > 0)
    if odd.any():
        for i, part in enumerate(parts):
            pixels = np.array(part)
            pixels[odd, 3] = 0
            parts[i] = Image.fromarray(pixels, "RGBA")
    return parts, whole()


def targets(pieces: Dict[str, Piece], pal: dict, sun: float = -1.0) -> Dict[str, dict]:
    """The registry entries of `pieces`."""

    def renderer(name: str, piece: Piece):
        def render(out_dir: str | Path, **opts) -> List[Path]:
            del opts
            out_dir = Path(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            size = frame_size(piece)
            x0, y0, x1, y1 = piece.frame
            parts = []
            anchors = ()
            if piece.sever_parts:
                def new_canvas():
                    return Canvas(name, x1 - x0, y1 - y0, origin=(x0, y0), ppu=piece.px)

                if piece.sever_anchors is not None:
                    anchors = piece.sever_anchors(new_canvas())
                    if len(anchors) != piece.sever_parts:
                        raise ValueError(f"{name}: sever_anchors count differs from sever_parts")
                for index in range(piece.sever_parts):
                    canvas = new_canvas()
                    piece.draw(canvas, Kit(canvas, pal, sun=sun), index)
                    parts.append(canvas.image())
                # Reconstruct the exact published intact image from the same
                # downsampled component rasters. This avoids changing alpha
                # coverage at overlapping antialiased edges on a cut.
                parts, idle = _parts_that_make_one(parts)
            else:
                idle = draw(name, piece, pal, sun)

            opened = door_opening(idle, piece.leaves, piece.px, (x0, y0)) if piece.leaves else []

            actions = {row: replace(piece, frames=count, draw=paint, actions=())
                       for row, count, duration, paint in piece.actions}

            def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
                del nframes
                if anim == DOOR_ROW:
                    return opened[frame_idx]
                if anim == "idle":
                    return idle if not frame_idx else draw(name, piece, pal, sun, frame_idx)
                if anim in actions:
                    return draw(name, actions[anim], pal, sun, frame_idx)
                return parts[frame_idx]

            def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
                del nframes
                fw, fh = size
                # `unit` is one room unit from the frame's corner, so a room
                # generator reads the density and does not assume it.
                points = {"foot": {"x": fw / 2, "y": float(fh)}, "unit": {"x": float(piece.px), "y": float(piece.px)}}
                def point(p):
                    return {"x": float((p[0] - x0) * piece.px), "y": float((p[1] - y0) * piece.px)}
                if anim == "idle":
                    points.update({f"contact:{name}": {"x": (x - x0) / (x1 - x0), "y": (y - y0) / (y1 - y0)}
                                   for name, (x, y) in piece.contacts})
                if anchors and anim in ("idle", "sever_parts"):
                    if anim == "idle":
                        for index, layer in enumerate(anchors):
                            if "root" in layer:
                                points[f"root:{index}"] = point(layer["root"])
                    else:
                        points.update({key: point(p) for key, p in anchors[frame_idx].items()})
                return {"anchors": points, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

            outputs = build_sheet(
                target=name,
                rows=[("idle", piece.frames, piece.frame_ms)] + ([("sever_parts", piece.sever_parts, 100)] if piece.sever_parts else [])
                     + [(row, count, duration) for row, count, duration, _ in piece.actions]
                     + ([(DOOR_ROW, OPENING_FRAMES, 50)] if piece.leaves else []),
                render_fn=render_frame,
                out_dir=out_dir,
                frame_size=size,
                frame_meta_fn=frame_meta,
                auto_crop=False,
                trim=True if piece.sever_parts or "fracture" in actions else None,
                actor_metadata=_actor(name, piece),
                body_metrics_fn=(lambda fw, fh: body_metrics(piece)) if piece.body else None,
            )
            return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

        return render

    return {name: {"render": renderer(name, piece), "actor_metadata": _actor(name, piece),
                   "texels_per_unit": piece.px} for name, piece in pieces.items()}


def preview(pieces: Dict[str, Piece], pal: dict, out: Path, names=None, bg=(150, 170, 190), scale: float = 0.5) -> Path:
    """Every piece drawn where it stands, on one picture per room-sized sheet
    (a look-dev aid; not published)."""
    names = list(names or pieces)
    x0 = min(pieces[n].frame[0] for n in names)
    y0 = min(pieces[n].frame[1] for n in names)
    x1 = max(pieces[n].frame[2] for n in names)
    y1 = max(pieces[n].frame[3] for n in names)
    sheet = Image.new("RGBA", (int((x1 - x0) * scale), int((y1 - y0) * scale)), bg + (255,))
    for n in names:
        p = pieces[n]
        im = draw(n, p, pal)
        w, h = int((p.frame[2] - p.frame[0]) * scale), int((p.frame[3] - p.frame[1]) * scale)
        sheet.alpha_composite(im.resize((max(1, w), max(1, h)), Image.LANCZOS), (int((p.frame[0] - x0) * scale), int((p.frame[1] - y0) * scale)))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


__all__ = ["DoorLeaf", "Piece", "draw", "frame_size", "preview", "split_door", "targets"]


def scene_assets(pieces):
    """Logical publication sizes for static room-space elevations."""
    return {name: {"size": frame_size(piece)} for name, piece in pieces.items()}


def scene_frame(pieces, pal, target, row, index, density=1):
    """Source preview of the same authored elevation, preserving its frame."""
    from dataclasses import replace
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Expected a district idle frame at density 1, 2 or 3')
    piece = pieces[target]
    if piece.sever_parts:
        raise ValueError('Severable district art needs a composite frame adapter')
    return draw(target, replace(piece, px=density), pal), frame_size(piece)
