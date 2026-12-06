"""Hand-authored procedural sprite sheet for reusable material / celebration VFX.

This target extends the generic VFX vocabulary with physically distinct
materials that many characters and dimensions can share: feathers, bubbles,
ink, paint, paper, and musical notes.  The painters are shared in authoring.material_bursts. These are baked
flipbooks because fluid surfaces, thin films and bending paper change
shape continuously; the runtime needs only the named effect and anchor.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.fx_motion import Effect
from ...authoring.material_bursts import (
    paint_feather_burst, paint_bubble_burst, paint_liquid_splash,
    paint_paper_burst, paint_music_burst,
)
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet, write_canonical
from ...yaml_io import safe_dump

Point = Tuple[float, float]

TARGET_NAME = "generic_material_fx"
FX = {"cue_family": "generic_material", "residency": "Core", "fade": "InItsFrames"}
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
    AUTHORING_FILE,
)

FRAME_SIZE = (128, 128)

ROWS: List[Tuple[str, int, int]] = [
    ("feather_burst", 28, 50),
    ("bubble_burst", 24, 50),
    ("ink_splash", 18, 50),
    ("paint_splash", 18, 50),
    ("paper_burst", 26, 50),
    ("music_burst", 22, 50),
]

ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_generic_material_fx",
        "display_name": "Generic Material FX",
    },
    "body": {
        "body_plan": "Effect",
        "body_kind": "Overlay",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "overlay", "presentation"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "sockets": {
        "origin": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": 64.0, "y": 64.0},
        },
    },
    "tags": ["fx", "overlay", "presentation"],
}

EFFECT_SPECS: Dict[str, dict] = {
    "feather_burst": {
        "family": "organic",
        "intent": "Radial burst of bent asymmetric feathers, followed by independently tumbling and falling vanes.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial_with_upward_drift",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 104,
    },
    "bubble_burst": {
        "family": "liquid",
        "intent": "Transparent iridescent soap bubbles drift apart and individually rupture into film arcs and droplets.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 86,
    },
    "ink_splash": {
        "family": "liquid",
        "intent": "A joined viscous ink crown stretches into ligaments and detached shaded droplets, then settles.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": True,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 96,
    },
    "paint_splash": {
        "family": "liquid",
        "intent": "Overlapping opaque pigment sheets erupt, stretch, pinch off, and settle into a transient pool.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": True,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 100,
    },
    "paper_burst": {
        "family": "debris",
        "intent": "Loose printed pages and torn scraps bend, flip, and flutter independently in the air.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial_with_falloff",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 102,
    },
    "music_burst": {
        "family": "celebration",
        "intent": "Distinct eighth, quarter and beamed notes drift outward behind successive sound fronts.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_span_px": 100,
    },
}

def _origin_for(anim: str) -> Point:
    if anim in {"ink_splash", "paint_splash"}:
        return 64., 88.
    return 64., 64.


def _ink_splash(c: Effect, p: float, origin: Point) -> None:
    paint_liquid_splash(c, p, origin, paint=False)


def _paint_splash(c: Effect, p: float, origin: Point) -> None:
    paint_liquid_splash(c, p, origin, paint=True)


DRAWERS = {
    "feather_burst": paint_feather_burst,
    "bubble_burst": paint_bubble_burst,
    "ink_splash": _ink_splash,
    "paint_splash": _paint_splash,
    "paper_burst": paint_paper_burst,
    "music_burst": paint_music_burst,
}


def _frame_progress(_anim: str, frame_idx: int, nframes: int) -> float:
    return frame_idx / max(1, nframes - 1)


def _phase(anim: str, p: float) -> str:
    if p < 0.18:
        return "burst" if anim != "bubble_burst" else "swell"
    if p < 0.58:
        return "scatter" if anim != "bubble_burst" else "pop"
    return "settle"


def _intensity(_anim: str, p: float) -> float:
    return round(1.0 - smoothstep(p), 4)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _frame_progress(anim, frame_idx, nframes)
    if frame_idx == nframes - 1:
        return Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))
    c = Effect(FRAME_SIZE, scale=3)
    DRAWERS[anim](c, p, _origin_for(anim))
    return c.finish()


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    p = _frame_progress(anim, frame_idx, nframes)
    ox, oy = _origin_for(anim)
    anchors = {"origin": {"x": ox, "y": oy}}
    if EFFECT_SPECS[anim]["placement"] == "contact_point":
        anchors["contact"] = {"x": ox, "y": oy}
    return {
        "anchors": anchors,
        "effect": {
            "family": EFFECT_SPECS[anim]["family"],
            "phase": _phase(anim, p),
            "progress": round(p, 4),
            "intensity_hint": _intensity(anim, p),
            "clear_frame": bool(frame_idx == nframes - 1),
        },
    }


def _frame_notes(anim: str, nframes: int) -> List[dict]:
    return [
        {
            "frame": i,
            "phase": _phase(anim, _frame_progress(anim, i, nframes)),
            "progress": round(_frame_progress(anim, i, nframes), 4),
            "intensity_hint": _intensity(anim, _frame_progress(anim, i, nframes)),
            "clear_frame": bool(i == nframes - 1),
        }
        for i in range(nframes)
    ]


def _authoring_document() -> dict:
    rows = {name: (frames, duration_ms) for name, frames, duration_ms in ROWS}
    animations = {}
    for name, spec in EFFECT_SPECS.items():
        nframes, duration_ms = rows[name]
        animations[name] = {
            **spec,
            "frame_count": nframes,
            "frame_duration_ms": duration_ms,
            "total_duration_ms": nframes * duration_ms,
            "origin_anchor": "origin",
            "frames": _frame_notes(name, nframes),
        }
    return {
        "schema": "ambition.sprite_vfx_authoring",
        "schema_version": 1,
        "target": TARGET_NAME,
        "status": "authoring_hints_not_yet_runtime_contract",
        "coordinate_space": "logical_frame_pixels; manifest anchors are translated through auto-crop/trim",
        "author_owned_fields": [
            "animation timing",
            "origin/contact anchors",
            "loop intent",
            "direction/orientation intent",
            "mirror allowance",
            "visual phase and relative intensity",
            "suggested compositing family",
            "nominal authored visual span",
        ],
        "runtime_promotion_notes": [
            "Treat authored anchors and row timing as authoritative immediately.",
            "Most rows are radial bursts; ink_splash and paint_splash are grounded contact reads.",
            "These are intended as reusable material vocabularies, so prefer row names plus runtime tinting / placement over bespoke forks where possible.",
            "One-shot rows end in a transparent clear frame so a simple animator can despawn them cleanly.",
        ],
        "animations": animations,
    }


def write_authoring_sidecar(out_dir: Path) -> Path:
    path = out_dir / AUTHORING_FILE
    path.write_text(safe_dump(_authoring_document(), sort_keys=False, width=120), encoding="utf8")
    return path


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
        # A stable square logical frame retains the effect scale and pivot.
        auto_crop=False,
        trim=True,
        crop_margin=5,
        actor_metadata=ACTOR_METADATA,
    )
    authoring = write_authoring_sidecar(out_dir)
    return [
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        authoring,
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
        auto_crop=False,
        crop_margin=5,
    )
