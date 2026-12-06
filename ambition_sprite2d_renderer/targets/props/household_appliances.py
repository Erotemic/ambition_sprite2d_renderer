"""Ordinary scenery versions of the Barrows' possessed appliances.

The character modules own the appliance geometry and normal/resting pose.
These are single-frame static prop sheets, intentionally baked: the prop
renderer samples sheet pages and there is no movement to interpolate. Each
opposite view is rendered from the object-space geometry, not a reflected PNG.
"""
from pathlib import Path

from ...authoring.sheet_build import build_sheet
from ..characters import barrow_minions, barrow_vacuum, barrow_blender, barrow_hair_dryer, barrow_sewing_machine, barrow_table_lamp, barrow_floor_lamp, barrow_washing_machine, barrow_kitchen_cabinets, barrow_crt_tv


def appliance_target(name, title, source, *, left=False, yaw=None):
    metadata = {
        'actor': {'character_id': f'prop_{name}', 'display_name': title},
        'body': {'body_plan': 'Prop', 'body_kind': 'Scenery',
                 'mass_class': 'Medium', 'locomotion_hint': 'Static',
                 'traits': ['prop', 'scenery', 'household', 'appliance']},
        'brain': {'default_preset': 'stand_still'},
        'actions': {'default_preset': 'peaceful'},
        'animation_bindings': {'default': {'animation': 'idle', 'events': []}},
        'tags': ['prop', 'scenery', 'household', 'appliance'],
    }
    if yaw is None:
        yaw = 180-source.SIDE_YAW if left else source.SIDE_YAW
    prop_metadata = getattr(source, "prop_metadata", None)

    def frame(row, i, n):
        if row != 'idle':
            raise ValueError(row)
        return source.prop_frame(yaw)

    def render(out_dir: str | Path, **opts):
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name, rows=[('idle', 1, 400)], render_fn=frame,
            out_dir=out_dir, frame_size=source.FRAME_SIZE, auto_crop=True,
            crop_margin=2, actor_metadata=metadata,
            frame_meta_fn=(lambda row, i, n: prop_metadata(yaw)) if prop_metadata else None,
        )
        return [outputs[k] for k in ('canonical', 'canonical_transparent',
                                    'spritesheet', 'yaml', 'ron', 'actor', 'preview')]

    return {'render': render, 'actor_metadata': metadata}


TARGETS = {}
for kind, title, source in (
    ('household_toaster', 'Toaster', barrow_minions),
    ('household_vacuum', 'Upright Vacuum', barrow_vacuum),
    ('household_blender', 'Countertop Blender', barrow_blender),
    ('household_hair_dryer', 'Hair Dryer', barrow_hair_dryer),
    ('household_sewing_machine', 'Sewing Machine', barrow_sewing_machine),
    ('household_table_lamp', 'Brass Table Lamp', barrow_table_lamp.prop_source(barrow_table_lamp.BRASS_LAMP)),
    ('household_ceramic_lamp', 'Ceramic Table Lamp', barrow_table_lamp.prop_source(barrow_table_lamp.CERAMIC_LAMP)),
    ('household_floor_lamp', 'Floor Lamp', barrow_floor_lamp.PROP_SOURCE),
    ('household_washing_machine', 'Washing Machine', barrow_washing_machine),
    ('household_refrigerator', 'Refrigerator', barrow_kitchen_cabinets.prop_source(barrow_kitchen_cabinets.FRIDGE)),
    ('household_refrigerator_open', 'Open Refrigerator', barrow_kitchen_cabinets.prop_source(barrow_kitchen_cabinets.FRIDGE, opened=True)),
    ('household_microwave', 'Microwave', barrow_kitchen_cabinets.prop_source(barrow_kitchen_cabinets.MICROWAVE)),
    ('household_crt_tv', 'CRT Television', barrow_crt_tv),
):
    TARGETS[kind] = appliance_target(kind, title, source)
    TARGETS[kind + '_left'] = appliance_target(kind + '_left', title, source, left=True)

# An undistorted 4:3 picture for televisions placed head-on.
TARGETS["household_crt_tv_front"] = appliance_target(
    "household_crt_tv_front", "CRT Television (Front)", barrow_crt_tv, yaw=90)
