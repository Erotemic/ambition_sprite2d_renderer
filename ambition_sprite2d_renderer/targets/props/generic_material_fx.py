"""Hand-authored procedural sprite sheet for reusable material / celebration VFX.

This target extends the generic VFX vocabulary with physically distinct
materials that many characters and dimensions can share: feathers, bubbles,
ink, paint, paper, musical notes, glass, frost, lava, silk, air vortices,
magnetic collection, raster fracture, Void collapse and periodic environmental motion. The painters are shared
in authoring.material_bursts, authoring.environmental_bursts and
authoring.motion_bursts and authoring.ambient_cycles. The flipbooks encode changes in material shape; the
runtime needs only the named effect and anchor.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.fx_motion import Effect
from ...authoring.ambient_cycles import (
    paint_water_fountain, paint_falling_leaves, paint_snow_flurries, paint_firefly_swarm,
)
from ...authoring.environmental_bursts import (
    paint_glass_shatter, paint_frost_formation, paint_molten_eruption, paint_web_burst,
)
from ...authoring.material_bursts import (
    paint_feather_burst, paint_bubble_burst, paint_liquid_splash,
    paint_paper_burst, paint_music_burst,
)
from ...authoring.motion_bursts import (
    paint_tornado, paint_magnetic_attraction, paint_digital_disintegration, paint_void_implosion,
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
    ("glass_shatter", 24, 50),
    ("frost_formation", 30, 50),
    ("molten_eruption", 40, 50),
    ("web_burst", 26, 50),
    ("tornado", 40, 50),
    ("magnetic_attraction", 30, 50),
    ("digital_disintegration", 30, 50),
    ("void_implosion", 30, 50),
    ("water_fountain", 48, 50),
    ("falling_leaves", 48, 80),
    ("snow_flurries", 48, 90),
    ("firefly_swarm", 48, 90),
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
    "glass_shatter": {
        "family": "fracture",
        "intent": "A fractured glass pane separates into transparent rigid shards that turn and fall.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 110,
    },
    "frost_formation": {
        "family": "ice_growth",
        "intent": "Rime and branching frost grow from a surface into a cluster of faceted ice crystals.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 106,
    },
    "molten_eruption": {
        "family": "liquid",
        "intent": "A fixed vent ejects incandescent lava, cooling clots and a spreading molten pool.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 106,
    },
    "web_burst": {
        "family": "silk",
        "intent": "A connected radial silk network opens and stretches before its threads break and recoil.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
    "tornado": {
        "family": "air_vortex",
        "intent": "A finite anchored air vortex grows into a rotating funnel and dissipates with rising spiral debris.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 110,
    },
    "magnetic_attraction": {
        "family": "magnetic_collection",
        "intent": "Shaded metal fragments accelerate toward a fixed attractor along curved paths and stylized paired field lobes.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": True,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 108,
    },
    "digital_disintegration": {
        "family": "raster_fracture",
        "intent": "A neutral circuit tile dissolves into independently released source-raster fragments.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 106,
    },
    "void_implosion": {
        "family": "void",
        "intent": "Monochrome fragments and filaments collapse inward into an opaque black aperture that closes.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
    "water_fountain": {
        "family": "liquid_flow",
        "intent": "Continuous parabolic water jets, detaching spray and returning surface ripples at fixed contacts.",
        "loop": True,
        "placement": "contact_point",
        "orientation": "surface_contact",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
    "falling_leaves": {
        "family": "ambient_organic",
        "intent": "Individually rotating autumn leaves with midribs, veins and gravity-relative downward drift.",
        "loop": True,
        "placement": "entity_origin",
        "orientation": "local_gravity_upright",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
    "snow_flurries": {
        "family": "ambient_weather",
        "intent": "Multi-depth snowfall with sixfold ice crystals, drifting independently in a wind field.",
        "loop": True,
        "placement": "entity_origin",
        "orientation": "local_gravity_upright",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
    "firefly_swarm": {
        "family": "ambient_organic",
        "intent": "Wandering fireflies with asynchronously pulsing bioluminescent abdomens and beating wings.",
        "loop": True,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 112,
    },
}

def _origin_for(anim: str) -> Point:
    if anim == "water_fountain":
        return 64., 105.
    if anim == "tornado":
        return 64., 108.
    if anim in {"ink_splash", "paint_splash"}:
        return 64., 88.
    if anim in {"frost_formation", "molten_eruption"}:
        return 64., 94.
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
    "glass_shatter": paint_glass_shatter,
    "frost_formation": paint_frost_formation,
    "molten_eruption": paint_molten_eruption,
    "web_burst": paint_web_burst,
    "tornado": paint_tornado,
    "magnetic_attraction": paint_magnetic_attraction,
    "digital_disintegration": paint_digital_disintegration,
    "void_implosion": paint_void_implosion,
    "water_fountain": paint_water_fountain,
    "falling_leaves": paint_falling_leaves,
    "snow_flurries": paint_snow_flurries,
    "firefly_swarm": paint_firefly_swarm,
}


LOOPS = frozenset(name for name, spec in EFFECT_SPECS.items() if spec["loop"])


def _frame_progress(anim: str, frame_idx: int, nframes: int) -> float:
    return frame_idx / max(1, nframes if anim in LOOPS else nframes - 1)


def _phase(anim: str, p: float) -> str:
    if anim in LOOPS:
        return "loop"
    if anim == "tornado":
        return "form" if p < .23 else "vortex" if p < .62 else "dissipate"
    if anim == "magnetic_attraction":
        return "field" if p < .17 else "attract" if p < .76 else "resolve"
    if anim == "digital_disintegration":
        return "intact" if p < .12 else "fracture" if p < .63 else "dissipate"
    if anim == "void_implosion":
        return "open" if p < .25 else "contract" if p < .78 else "close"
    if anim == "frost_formation":
        return "grow" if p < .55 else "hold" if p < .79 else "dissipate"
    if anim == "molten_eruption":
        return "erupt" if p < .16 else "flow" if p < .43 else "settle"
    if anim == "web_burst":
        return "expand" if p < .29 else "tension" if p < .48 else "recoil"
    if p < 0.18:
        return "burst" if anim != "bubble_burst" else "swell"
    if p < 0.58:
        return "scatter" if anim != "bubble_burst" else "pop"
    return "settle"


def _intensity(anim: str, p: float) -> float:
    return 1.0 if anim in LOOPS else round(1.0 - smoothstep(p), 4)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _frame_progress(anim, frame_idx, nframes)
    if anim not in LOOPS and frame_idx == nframes - 1:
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
            "clear_frame": bool(anim not in LOOPS and frame_idx == nframes - 1),
        },
    }


def _frame_notes(anim: str, nframes: int) -> List[dict]:
    return [
        {
            "frame": i,
            "phase": _phase(anim, _frame_progress(anim, i, nframes)),
            "progress": round(_frame_progress(anim, i, nframes), 4),
            "intensity_hint": _intensity(anim, _frame_progress(anim, i, nframes)),
            "clear_frame": bool(anim not in LOOPS and i == nframes - 1),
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
            **({"completion_hint": "loop_until_cancelled"} if name in LOOPS else {}),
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
            "Contact rows use a fixed surface origin; radial rows use an entity origin.",
            "These are intended as reusable material vocabularies, so prefer row names plus runtime tinting / placement over bespoke forks where possible.",
            "One-shot rows end in a transparent clear frame so a simple animator can despawn them cleanly.",
            "Periodic environmental rows sample [0, 1); loop them in a sustained room or emitter presentation. The authoring hint alone does not create a persistent runtime emitter.",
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
