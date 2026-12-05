"""Five released charge levels, plus spawn and impact flipbooks.

The normal and void targets share timing and physical dimensions. Each material
has its own flow model. Effects deform continuously, so a baked flipbook is
appropriate rather than a rigid part rig.
"""
from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet, write_canonical
from . import _projectile_energy as energy

TARGET_NAME = "polygon_charge_shot"
FRAME_W, FRAME_H = 96, 96
CENTRE = (48., 48.)
ROWS = [
    ("travel_tier1", 4, 70),
    ("travel_tier2", 6, 66),
    ("travel_tier3", 6, 62),
    ("travel_tier4", 8, 58),
    ("travel_tier5", 8, 54),
    ("spawn", 5, 38),
    ("impact_light", 6, 44),
    ("impact_heavy", 9, 46),
]
TIER_RADIUS = {1: 5., 2: 7.5, 3: 10.5, 4: 14., 5: 18.5}


def render_variant(animation: str, frame_idx: int, frame_count: int, *, void: bool):
    c = Effect((FRAME_W, FRAME_H), scale=3)
    if animation.startswith("travel_tier"):
        tier = int(animation[-1])
        phase = math.tau * (frame_idx % frame_count) / frame_count
        energy.charge(c,CENTRE,TIER_RADIUS[tier],tier,phase,void=void)
    elif animation == "spawn":
        t=frame_idx/max(1,frame_count-1)
        q=smoothstep(t)
        energy.charge(c,CENTRE,18.5*(.38+.62*q),max(1,round(1+4*q)),math.tau*t,
                      void=void,trail=False)
        a=fade(t,.08,.83)
        c.pressure_wave(CENTRE,8+29*q,1.7,energy.GREY if void else energy.AQUA,a*.65)
        c.glint(CENTRE,29*a,energy.WHITE,a,angle=.18,aspect=.46)
    elif animation in {"impact_light","impact_heavy"}:
        energy.impact(c,CENTRE,frame_idx/max(1,frame_count-1),animation=="impact_heavy",void=void)
    else:
        raise ValueError(f"Unknown charge shot animation: {animation}")
    return c.finish()


def render_frame(animation, frame_idx, frame_count):
    return render_variant(animation,frame_idx,frame_count,void=False)


def metadata(name: str, *, void: bool):
    return {
        "actor": {"character_id": name, "display_name": "Void Polygon Charge Shot" if void else "Polygon Charge Shot"},
        "authoring_description": {
            "concept": "A black aperture that absorbs curling streams." if void else "A turbulent cyan plasma projectile with rotating confinement streams.",
            "visual_language": ["Five distinct levels with a stable center and a wake toward -x.",
                                "White caustics on opaque black." if void else "White-hot plasma, cyan filaments, and a saturated blue rim."],
        },
        "gameplay_description": {"role": "chargeable neutral-special projectile"},
        "tags": ["projectile", "charge_shot", "void", "void_projectile_polygon"] if void else ["projectile", "charge_shot", "energy", "projectile_polygon"],
    }


ACTOR_METADATA = metadata(TARGET_NAME,void=False)


def publish_variant(name, frame_drawer, actor_metadata, out_dir):
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    outputs=build_sheet(target=name,rows=ROWS,render_fn=frame_drawer,out_dir=out_dir,
                        frame_size=(FRAME_W,FRAME_H),auto_crop=False,actor_metadata=actor_metadata)
    keys=("spritesheet","yaml","ron","actor","canonical","canonical_transparent","preview")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


def render(out_dir, **opts):
    return publish_variant(TARGET_NAME,render_frame,ACTOR_METADATA,out_dir)


def render_canonical(out_dir, **opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,Path(out_dir),frame_size=(FRAME_W,FRAME_H),auto_crop=False)


__all__ = ["ACTOR_METADATA","ROWS","TARGET_NAME","render","render_canonical","render_frame"]
