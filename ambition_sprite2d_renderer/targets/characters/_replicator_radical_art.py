"""Palette and publication helpers for floating actors."""
from __future__ import annotations

from pathlib import Path

from ...authoring.rig import clamp, lerp_tuple


def rgbmix(a, b, t):
    return tuple(round(value) for value in lerp_tuple(a, b, clamp(t, 0.0, 1.0)))


def floating_actor(target,name,dimension,traits,description,gameplay):
    return {
        'actor': {'character_id':target,'display_name':name},
        'body': {'body_plan':'Floating','body_kind':'Small','mass_class':'Light','locomotion_hint':'Fly','traits':['enemy',dimension,*traits]},
        'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
        'tags':['enemy',dimension,*traits],
        'authoring_description':description,'gameplay_description':gameplay,
        'animation_bindings': {'default':{'animation':'idle','events':[]},'locomotion.walk':{'animation':'walk','events':[]},'combat.hurt':{'animation':'hit','events':[]},'combat.death':{'animation':'death','events':[]}},
    }

def publish(target, rows, frame, size, metadata, metrics, out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    # Match the existing painted enemy target contract. The true body box
    # excludes transient trails, sparks, and the expanding replication row.
    outputs=build_sheet(target=target,rows=rows,render_fn=frame,out_dir=Path(out_dir),frame_size=size,
        auto_crop=False,actor_metadata=metadata,body_metrics_fn=metrics,animation_key_map={a:a for a,_,_ in rows})
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')]
