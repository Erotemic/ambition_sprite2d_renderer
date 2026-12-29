"""Tad Large, the giant robot of Dr. Tad Small.

It is the ROBOT MODE of the machine whose beast mode is the Mockingbird
(``mockingbird_boss_v2``): the same palette and the same machinery, in other
places, and a portrait of Tad on top (his horns of hair, goggles, moustache,
goatee, collar and coat tails). It shows no face and no fangs of the bird. The
table of which piece goes where is in ``scripts/svg_art/tad_large_art.py``.

The SVG ``data/characters/tad_large/tad_large.svg`` owns the art and marks every
joint. The rig document ``rigged/tad_large/tad_large_side.rig.json`` owns the
skeleton and the clips (``scripts/build_tad_large_rig.py``). This module owns only
the effects and the publication.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet
from ...authoring.sheet_build import build_sheet
from . import _creature_fx as FX
from ._svg_fighter_effects import FxCanvas, compose_rig_frame
from .mockingbird_boss_v2 import _jet, _paint_fireball, _paint_glow, _paint_smoke, _paint_sparks, _paint_speed

Point = Tuple[float, float]

TARGET_NAME = "tad_large"
SHEET_FILES = [f"{TARGET_NAME}_spritesheet.png", f"{TARGET_NAME}_spritesheet.yaml", f"{TARGET_NAME}_spritesheet.ron", f"{TARGET_NAME}_actor.ron"]
RIG_PATH = Path(__file__).resolve().parent / "rigged" / TARGET_NAME / "tad_large_side.rig.json"
FRAME_SIZE = (560, 600)
#: Sprite pixels per SVG unit (the rig's ``svg_source.scale``).
ART_SCALE = 0.5
#: The art script draws in design units moved by this much.
DX, DY = 180.0, 60.0


def S(x: float, y: float) -> Point:
    """A design point of the art script as an SVG point."""
    return (x + DX, y + DY)


def _px(x: float, y: float) -> Dict[str, float]:
    sx, sy = S(x, y)
    return {"x": round(sx * ART_SCALE, 1), "y": round(sy * ART_SCALE, 1)}


ACTOR_METADATA = {
    "authoring_description": (
        "Tad Large is a giant robot that Dr. Tad Small built as a portrait of himself: two horns of "
        "black hair, goggles, a moustache, a hinged goatee, a high collar and the tails of a coat. It is "
        "the robot mode of the Mockingbird's machine: a red engine-heart behind steel ribs, a "
        "thruster split into two legs, a fist and a claw."
    ),
    "gameplay_description": (
        "Use as a giant boss that is slow to start: a long wind-up, a fast blow, a long hold. It walks, "
        "punches, stamps, grabs, throws fire from its heart, and flies on its boots. Dr. Tad Small drives it from the ground with a "
        "remote control."
    ),
    "actor": {"character_id": "npc_tad_large", "display_name": "Tad Large"},
    "body": {"body_plan": "BossMultipart", "body_kind": "Wide", "traits": ["boss", "multipart", "giant", "machine", "svg_rigged"]},
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {
        "default": {"animation": "rest", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.fly": {"animation": "fly", "events": []},
    },
    # Points on the drawn frame, at rest.
    "sockets": {
        "head": {"source": "tad_large.geometry", "point": _px(396.0, 106.0)},
        "heart": {"source": "tad_large.geometry", "point": _px(396.0, 336.0)},
        "near_fist": {"source": "tad_large.geometry", "point": _px(290.0, 552.0)},
        "far_claw": {"source": "tad_large.geometry", "point": _px(590.0, 536.0)},
        "near_boot": {"source": "tad_large.geometry", "point": _px(312.0, 798.0)},
        "far_boot": {"source": "tad_large.geometry", "point": _px(436.0, 798.0)},
    },
    "visual": {"default_pose": "rest", "canonical_source": "ambition_sprite2d_renderer/data/characters/tad_large/tad_large.svg"},
    "tags": ["boss", "multipart", "giant", "machine", "svg_rigged"],
}


def _doc():
    return FX.rig_document(RIG_PATH)


ROWS: List[Tuple[str, int, int]] = _doc().rows()

# --- Effect glyphs, in SVG units like the art -------------------------------------


def _paint_ram(c: FxCanvas) -> None:
    """The air in front of the fist: two hard arcs, no soft smoke."""
    for r, w, a in ((74, 7.0, 235), (98, 4.0, 160)):
        c.arc((-30, 0), r, r * .86, -52, 52, (255, 246, 214, a), w)


def _paint_blast(c: FxCanvas) -> None:
    """The fire of the heart: one flat tongue in three tones."""
    for color, kl, kw in (((214, 64, 24, 235), 1.0, 1.0), ((255, 132, 44, 245), .84, .70), ((255, 214, 120, 255), .60, .42), ((255, 250, 228, 255), .34, .20)):
        L, w = 380.0 * kl, 150.0 * kw
        c.polygon([(-10, -w * .28), (.18 * L, -w * .46), (.40 * L, -w * .38), (.58 * L, -w * .56), (.70 * L, -w * .26), (L, -w * .30), (.86 * L, 0), (L * .96, w * .26), (.70 * L, w * .24), (.56 * L, w * .54), (.38 * L, w * .36), (.16 * L, w * .44), (-10, w * .28)], color)


_GLYPHS: Dict[str, Tuple[FX.Extent, FX.Paint]] = {**FX.COMMON}
for _k in range(3):
    _GLYPHS[f"jet{_k}"] = ((8.0, 60.0, 170.0, 60.0), _jet(140.0, 104.0, _k))
    _GLYPHS[f"boost{_k}"] = ((8.0, 66.0, 300.0, 66.0), _jet(250.0, 116.0, _k))
_GLYPHS["heart_glow"] = ((196.0, 176.0, 196.0, 176.0), _paint_glow(190.0, 170.0, (255, 120, 40)))
_GLYPHS["eye_glow"] = ((58.0, 34.0, 58.0, 34.0), _paint_glow(54.0, 30.0, (255, 110, 30)))
_GLYPHS["charge_s"] = ((40.0, 40.0, 40.0, 40.0), _paint_fireball(26.0))
_GLYPHS["charge_l"] = ((72.0, 72.0, 72.0, 72.0), _paint_fireball(50.0))
_GLYPHS["blast"] = ((14.0, 90.0, 386.0, 90.0), _paint_blast)
_GLYPHS["ram"] = ((4.0, 90.0, 76.0, 90.0), _paint_ram)
_GLYPHS["smoke"] = ((32.0, 40.0, 42.0, 32.0), _paint_smoke)
_GLYPHS["sparks"] = ((44.0, 44.0, 44.0, 44.0), _paint_sparks)
_GLYPHS["speed"] = ((4.0, 96.0, 194.0, 96.0), _paint_speed)
GLYPHS = FX.Glyphs(ART_SCALE, _GLYPHS)
_place = GLYPHS.place

REST = FX.rest_frames(_doc())


def _anchor(bone: str, x: float, y: float) -> Tuple[str, Point]:
    return (bone, FX.anchor(REST, bone, S(x, y), ART_SCALE))


A = {
    "heart": _anchor("chest", 396.0, 336.0),
    "blast": _anchor("chest", 470.0, 336.0),
    "eyes": _anchor("head", 422.0, 124.0),
    "fist": _anchor("near_hand", 296.0, 604.0),
    "near_boot": _anchor("near_foot", 316.0, 800.0),
    "far_boot": _anchor("far_foot", 440.0, 800.0),
    "spark1": _anchor("chest", 480.0, 250.0),
    "spark2": _anchor("head", 350.0, 116.0),
    "spark3": _anchor("body", 330.0, 500.0),
    "smoke1": _anchor("chest", 330.0, 220.0),
    "smoke2": _anchor("head", 390.0, 56.0),
    "smoke3": _anchor("chest", 470.0, 220.0),
}


def _at(world, key: str) -> Tuple[Point, float]:
    bone, local = A[key]
    bw = world[bone]
    return bw.to_world(local), bw.angle - REST[bone][1]


def _behind(canvas: FxCanvas, t: float, world, params) -> None:
    step = int(round(t * 24))
    if params.get("fx.speed", 0.0) > 0.02:
        p, _turn = _at(world, "heart")
        _place(canvas, "speed", (p[0] - 330 * ART_SCALE, p[1]), params["fx.speed"])
    jet = params.get("fx.jet", 0.0)
    if jet > 0.02:
        kind = "boost" if params.get("fx.boost", 0.0) > .4 else "jet"
        for k, side in enumerate(("far", "near")):
            p, turn = _at(world, f"{side}_boot")
            _place(canvas, f"{kind}{(step + k) % 3}", p, min(1.0, jet + .2), degrees=90.0 + turn)
    glow = params.get("fx.heart", 0.0)
    if glow > 0.2:
        p, turn = _at(world, "heart")
        _place(canvas, "heart_glow", p, (glow - .2) * .9, degrees=turn)


def _front(canvas: FxCanvas, t: float, world, params) -> None:
    step = int(round(t * 24))
    ground = float(_doc().frame["ground_y"])
    if params.get("eye.open", 0.0) > 0.5 or params.get("eye.angry", 0.0) > 0.5:
        p, turn = _at(world, "eyes")
        _place(canvas, "eye_glow", p, 0.4 + 0.5 * params.get("eye.angry", 0.0), degrees=turn)
    charge = params.get("fx.charge", 0.0)
    if charge > 0.02:
        p, turn = _at(world, "heart")
        _place(canvas, "charge_l" if charge > 0.6 else "charge_s", p, min(1.0, charge + 0.3), degrees=turn)
    if params.get("fx.blast", 0.0) > 0.02:
        p, turn = _at(world, "blast")
        _place(canvas, "blast", p, params["fx.blast"], degrees=3.0 if step % 2 else -3.0)
    if params.get("fx.ram", 0.0) > 0.02:
        p, _turn = _at(world, "fist")
        _place(canvas, "ram", p, params["fx.ram"], degrees=world["near_hand"].angle)
    if params.get("fx.shock", 0.0) > 0.02:
        p, _turn = _at(world, "near_boot")
        _place(canvas, "shock", (p[0], ground), params["fx.shock"])
        GLYPHS.place_on_ground(canvas, "thud", (p[0], ground + 4), params["fx.shock"])
    if params.get("fx.step", 0.0) > 0.02:
        for side in ("near", "far"):
            p, _turn = _at(world, f"{side}_boot")
            if abs(p[1] - ground) < 3.0 and p[0] > float(_doc().frame["center_x"]):
                GLYPHS.place_on_ground(canvas, "dust", (p[0] + 34, ground + 2), params["fx.step"])
    spark = params.get("fx.spark", 0.0)
    if spark > 0.02:
        for k, key in enumerate(("spark1", "spark2", "spark3")):
            if (step + k) % 2 == 0 or k == 0:
                p, _turn = _at(world, key)
                _place(canvas, "sparks", p, spark, degrees=30.0 * ((step + k) % 4))
    smoke = params.get("fx.smoke", 0.0)
    if smoke > 0.02:
        for k, key in enumerate(("smoke1", "smoke2", "smoke3")):
            p, _turn = _at(world, key)
            for j in range(3):
                u = (t * 1.5 + j / 3.0 + k * 0.21) % 1.0
                _place(canvas, "smoke", (p[0] - 34 * u * ART_SCALE, p[1] - (10 + 120 * u) * ART_SCALE), smoke * (1.0 - 0.7 * u))


def body_metrics(fw: int, fh: int) -> dict:
    """The body is the trunk, the head and the legs: not the arms and not
    the coat. The feet are on the ground line."""
    (x0, y0), (x1, y1) = S(252.0, 64.0), S(492.0, 800.0)
    x, y, w, h = (round(v * ART_SCALE) for v in (x0, y0, x1 - x0, y1 - y0))
    return {
        "body_pixel_bbox": {"x": x, "y": y, "w": w, "h": h},
        "feet_pixel": {"x": x + w // 2, "y": y + h},
        "feet_anchor_norm": {"x": round((x + w / 2 - fw / 2) / fw, 6), "y": round((fh / 2 - y - h) / fh, 6)},
    }


def render_frame(animation: str, frame_idx: int, frame_count: int) -> Image.Image:
    return compose_rig_frame(_doc(), animation, frame_idx, frame_count, behind=_behind, front=_front, fx_pieces=True)


FACE = FaceGuide(
    center_x=S(396.0, 0)[0] * ART_SCALE, center_y=S(0, 106.0)[1] * ART_SCALE, width=240.0 * ART_SCALE, height=250.0 * ART_SCALE,
    source_width=FRAME_SIZE[0], source_height=FRAME_SIZE[1],
)


def render_portraits(out_dir: Path, **opts) -> List[Path]:
    """Dialog portraits rendered again from the rig at 6x, never from the sheet."""
    del opts
    doc = _doc()

    def portrait_frame(animation: str, frame_idx: int, frame_count: int) -> Image.Image:
        source = doc.render_at(animation, doc.frame_time(animation, frame_idx, frame_count), supersample=3, scale=6)
        return render_framed_portrait(source, FACE, view_width=360.0 * ART_SCALE, center_y=FACE.center_y)

    boot = next(n for name, n, _ms in ROWS if name == "boot")
    clips = {
        "default": PortraitClip.still(portrait_frame("rest", 0, 10)),
        "laugh": PortraitClip(tuple(portrait_frame("boot", f, boot) for f in range(boot - 18, boot - 6, 2)), duration_ms=90, looping=True),
    }
    return write_portrait_sheet(TARGET_NAME, clips, Path(out_dir))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame_transform: dict = {}
    outputs = build_sheet(
        parts=True, frame_transform_out=frame_transform, target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, label_width=118, actor_metadata=ACTOR_METADATA,
        body_metrics_fn=body_metrics,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, frame_transform, out_dir)
    keys = ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())


__all__ = ["ACTOR_METADATA", "ROWS", "SHEET_FILES", "TARGET_NAME", "render", "render_frame", "render_portraits"]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[2] / "generated" / TARGET_NAME)
    args = parser.parse_args(argv)
    for path in render(args.out_dir):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
