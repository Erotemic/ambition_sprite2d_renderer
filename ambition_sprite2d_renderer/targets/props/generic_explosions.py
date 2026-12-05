"""Procedural sprite-sheet generator for generic explosion FX.

Use the shared density-field and particle generators. The flame, smoke and
pressure front have separate lifetimes. The changing topology requires a
flipbook.

Rows:
- ``classic_burst`` — default classic cartoony blast
- ``burst_round``   — fuller round detonation
- ``shockwave``     — punchy blast ring with strong expanding rim
- ``smoke_burst``   — heavier smoke / ember breakup
- ``starburst``     — sharper pointy explosion silhouette
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring.fx_motion import (
    ASH, CREAM, FIRE, GOLD, ORANGE, Effect, cloud_burst, fade,
    particles, polar, sparks,
)
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet, write_canonical

TARGET_NAME = "generic_explosions"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.explosion.<row>`; it is
# decoded at boot. Each frame owns its opacity; do not fade it a second time.
FX = {"cue_family": "explosion", "residency": "Core", "fade": "InItsFrames"}
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
]

ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_generic_explosions",
        "display_name": "Generic Explosions",
    },
    "body": {
        "body_plan": "Effect",
        "body_kind": "Burst",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "explosion", "overlay"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {
        "default": {"animation": "classic_burst", "events": []},
        "action.special.round": {"animation": "burst_round", "events": []},
        "action.special.shockwave": {"animation": "shockwave", "events": []},
        "action.special.smoke": {"animation": "smoke_burst", "events": []},
        "action.special.starburst": {"animation": "starburst", "events": []},
    },
    "sockets": {
        "origin": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": 72.0, "y": 72.0},
        },
    },
    "tags": ["fx", "explosion", "overlay"],
}

ROWS: List[Tuple[str, int, int]] = [
    ("classic_burst", 7, 74),
    ("burst_round", 7, 84),
    ("shockwave", 6, 78),
    ("smoke_burst", 7, 96),
    ("starburst", 6, 82),
]

FRAME_SIZE = (144, 144)

@dataclass(frozen=True)
class Blast:
    """Art parameters for a blast with independent flame and smoke stages."""
    seed: int
    radius: float
    aspect: float
    count: int
    hot_life: float
    smoke_alpha: float
    speed: float
    sparks: int
    ring: bool = False
    sharp: bool = False


BLASTS = {
    "classic_burst": Blast(41, 56, .88, 13, .58, .90, 117, 21),
    "burst_round": Blast(23, 61, .98, 18, .70, .90, 98, 16),
    "shockwave": Blast(35, 46, .83, 10, .45, .78, 118, 13, ring=True),
    "smoke_burst": Blast(74, 59, .89, 19, .34, 1., 89, 9),
    "starburst": Blast(57, 44, .94, 9, .47, .66, 132, 28, sharp=True),
}


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    c = Effect(FRAME_SIZE)
    p = frame_idx / max(1, nframes - 1)
    if frame_idx == nframes - 1:
        return c.finish()
    s = BLASTS[anim]
    center = (72., 72.)
    q = 1 - (1 - p)**2.5
    # The hot gas expands much faster than the longer-lived smoke. The two
    # layers have fixed particle identities and different expansion rates.
    smoke_age = clamp((p+.04)/.94)
    smoke_alpha = (.25+.75*smoothstep((p+.04)/.32))*s.smoke_alpha*fade(p,.55)
    cloud_burst(c,center,smoke_age,s.radius,palette=ASH,seed=s.seed,
                rise=9 if anim=="smoke_burst" else 3.,aspect=s.aspect,
                opacity=smoke_alpha, count=s.count,detail=2.1,
                core_life=.94 if anim=="smoke_burst" else .73,
                lift_bias=3.5 if anim=="smoke_burst" else 0.)
    fire_age = clamp((p+.045)/s.hot_life)
    hot_alpha = fade(p,.18,s.hot_life)
    if hot_alpha > .003:
        # Broad billowing flame rather than spokes around a white disk.
        flame_radius = s.radius*(.60 if anim=="smoke_burst" else .78 if s.sharp else .95)
        c.glow(center,flame_radius*(.31+.48*q),ORANGE,.64*hot_alpha,aspect=s.aspect)
        # Secondary smaller flame curls on the advancing gas front. They are
        # drawn as curved tongues, not straight spokes through the core.
        for i, part in enumerate(particles(s.seed+3,7 if s.sharp else 5)):
            reach = flame_radius*(.25+.64*q)*part.speed
            start = polar(center,part.angle-.17,reach*.25,s.aspect)
            pts=[start,polar(center,part.angle-.22,reach*.50,s.aspect),
                 polar(center,part.angle-.13,reach*.82,s.aspect),
                 polar(center,part.angle+.22,reach*(1.15 if s.sharp else 1.),s.aspect)]
            w=(4.5 if s.sharp else 6.5)*part.size*(1-.55*fire_age)
            c.ribbon(pts,[w*.9,w,w*.55,.08],ORANGE,hot_alpha*.88,core=GOLD,core_ratio=.6)
        cloud_burst(c,center,fire_age,flame_radius,palette=FIRE,seed=s.seed+12,
                    rise=1.5,aspect=s.aspect,opacity=hot_alpha,heat=.075-.24*fire_age,
                    count=max(8,s.count-3),detail=2.0, core_life=.87 if anim=="burst_round" else .61)
    # The shock front decouples from the flame and keeps moving when the gas
    # cools. It is a thick compressed front with a thin white inner edge.
    if s.ring:
        rr=12+48*q
        c.pressure_wave(center,rr,3.3*(1-.67*q),ORANGE,.92*fade(p,.34),aspect=.87,phase=p*3)
        c.pressure_wave(center,rr*.77,1.4*(1-.65*q),GOLD,.58*fade(p,.30),aspect=.91,phase=-p*3)
    elif s.sharp:
        flash=fade(p,.05,.39)
        for i,part in enumerate(particles(s.seed,9)):
            length=(17+43*q)*part.speed
            a=part.angle
            pts=[polar(center,a-.06,length*.17),polar(center,a-.025,length*.45),polar(center,a,length)]
            c.ribbon(pts,[3.1*part.size,4.7*part.size,.04],ORANGE,flash,core=CREAM,core_ratio=.58)
        c.glint(center,27*(1-.65*q),GOLD,flash,angle=.27,aspect=.72)
    # Sparks travel along persistent drag-limited paths and detach from the
    # expanding gas. A short flash is visible at the first authored sample.
    sparks(c,center,p+.04,seed=s.seed+9,count=s.sparks,speed=s.speed,gravity=10,
           colors=(GOLD,ORANGE,CREAM),alpha=.97,length=20 if s.sharp else 13,size=1.5)
    c.glint(center, (18 if s.sharp else 15)*(1-.6*q),GOLD,fade(p,.025,.30),angle=.15,aspect=.75)
    return c.finish()


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    return {
        "anchors": {"origin": {"x": 72., "y": 72.}, "core": {"x": 72., "y": 72.}},
        "effect": {"kind": anim, "progress": round(frame_idx/max(1,nframes-1),4)},
    }


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        fx=FX,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        auto_crop=True,
        crop_margin=6,
        actor_metadata=ACTOR_METADATA,
    )
    return [
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        outputs["preview"],
        outputs["canonical"],
        outputs["canonical_transparent"],
    ]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        _draw_frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
        crop_margin=6,
    )
