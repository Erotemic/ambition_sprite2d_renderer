"""A patrol coupe with separate tires, suspension and emergency lights."""
from pathlib import Path

from PIL import Image, ImageDraw

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.texel_density import catalog_height

TARGET_NAME = "patrol_car"
USES_DROP_SHADOW = False
USES_PROPS = False
ROWS = [(name, 8, 54) for name in ("idle", "run", "fly", "jump", "fall")]
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Patrol Car"},
    "body": {"body_plan": "Amorphous", "body_kind": "Entity", "mass_class": "Heavy",
             "traits": ["vehicle"], "locomotion_hint": "Float"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["mount"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}
INK = "#101529"


def _chassis():
    body = Image.new("RGBA", (260, 110))
    d = ImageDraw.Draw(body)
    d.polygon([(7, 52), (47, 47), (82, 17), (144, 17), (187, 45),
               (242, 52), (253, 65), (250, 91), (12, 91)], INK)
    d.polygon([(11, 55), (48, 49), (84, 20), (143, 20), (186, 48),
               (242, 55), (249, 66), (246, 82), (15, 82)], "#334364")
    d.polygon([(55, 49), (84, 20), (142, 20), (184, 49),
               (161, 84), (90, 84)], "#e5f3ff")
    for x, y, a, b in [(85, 107, 65, 107), (114, 140, 114, 173)]:
        d.polygon([(x, 24), (y, 24), (b, 45), (a, 45)], "#274b70", INK, 3)
        d.polygon([(x+3, 26), (x+12, 26), (a+10, 41), (a+4, 41)], "#8dd4ee")
    d.line([(12, 58), (244, 58)], "#ffc642", 5)
    d.line([(90, 80), (162, 80)], "#9fbacf", 4)
    d.rectangle((94, 50, 108, 53), INK)
    d.polygon([(118, 53), (129, 49), (140, 53), (139, 67), (129, 75),
               (119, 67)], "#ffb333", INK, 2)
    d.regular_polygon((129, 61, 6), 5, fill="#fffac2")
    d.rounded_rectangle((232, 58, 251, 70), 4, "#fffab9", INK, 2)
    d.rectangle((7, 58, 20, 70), "#f83e55", INK, 2)
    for x in (4, 224):
        d.rounded_rectangle((x, 77, x+31, 87), 4, "#bbd6ee", INK, 3)
    for x in (52, 202):
        d.ellipse((x-28, 55, x+28, 106), INK)
    d.rounded_rectangle((93, 6, 139, 19), 4, INK)
    d.rectangle((96, 9, 115, 16), "#cd2549")
    d.rectangle((117, 9, 136, 16), "#2361c8")
    return body


def _frame(row, i, count):
    canvas = Image.new("RGBA", (260, 114))
    y = (i // 2) % 2 * 2
    rigdoc.blit_rotated(canvas, _chassis(), (130, 55), (130, 55+y), 0, part_name="body")
    tire = Image.new("RGBA", (48, 48))
    d = ImageDraw.Draw(tire)
    d.ellipse((1, 1, 46, 46), "#283145", "#050c19", 4)
    d.ellipse((9, 9, 38, 38), "#bccde4", INK, 2)
    d.regular_polygon((24, 24, 12), 5, fill="#495780")
    d.ellipse((19, 19, 28, 28), "#f8faf9")
    for x in (52, 202):
        rigdoc.blit_rotated(canvas, tire, (24, 24), (x, 84), 45*i, part_name=f"wheel_{x}")
    red = i < 4
    light = Image.new("RGBA", (50, 22))
    d = ImageDraw.Draw(light)
    d.ellipse((0, 0, 49, 21), (255, 30, 66, 100) if red else (30, 180, 255, 120))
    d.rounded_rectangle((15, 7, 34, 14), 3, "#ff4266" if red else "#49dfff")
    d.line((8, 10, 41, 10), "white", 2)
    rigdoc.blit_rotated(canvas, light, (25, 11), (106 if red else 127, 12+y),
                        0, part_name="beacon")
    return canvas


def render(out_dir, **opts):
    transform = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=_frame, out_dir=Path(out_dir),
        frame_size=(260, 114), auto_crop=False, parts=True,
        body_metrics_fn=lambda w, h: {
            "body_pixel_bbox": {"x": 5, "y": 6, "w": 250, "h": 102},
            "feet_pixel": {"x": 130., "y": 108.},
            "feet_anchor_norm": {"x": 0., "y": 0.5 - 108 / h}},
        part_world_height=catalog_height(TARGET_NAME), frame_transform_out=transform,
        actor_metadata=ACTOR_METADATA, animation_key_map={name: name for name, _, _ in ROWS})
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, _frame, outputs, transform, Path(out_dir))
    return [Path(path) for path in outputs.values() if isinstance(path, (str, Path))] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
