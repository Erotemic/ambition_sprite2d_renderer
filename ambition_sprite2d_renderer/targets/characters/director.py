"""SVG-rigged Director: the game's director, drawn into his own roster.

An easter-egg fighter, not a reference rig. He is an *armed* humanoid and
therefore follows the Pointed Polygon sword template: one rigid held part
carried by ``near_arm_hand``, drawn along that bone's axis so every authored
swing in the shared humanoid motion library points it where the hand points.

What he carries is a **pen** — the joke is the point, and it is load-bearing:
he is the person writing the game, so the thing he fights with is the thing he
writes with. Mechanically it is the sword archetype's prop, occupying the same
axis at the same length, which is why the shared swing library retargets onto
it without a single pose being re-authored. The prop is integral to the
archetype — do not add unrelated held props or shadows.

His swings publish authored ribbons and hit volumes from the same shared specs
the polygon swings use, and the axis those are drawn from is MEASURED off a
render of the prop alone rather than inferred. `swing_effects` can separate a
weapon from anatomy by luminance (``BLADE_LUM``), which holds for a bright
blade on a monochrome polygon and fails twice here: his skin (#fdcda0) and pale
sneakers are over the threshold, and the pen's ink-blue barrel is under it. A
dark prop on a light fighter is exactly the case that inference gets backwards,
so `strike_axis.from_part` takes the silhouette of the part the rig already
names instead of guessing at brightness.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ambition_sprite2d_renderer.authoring.texel_density import catalog_height
from ambition_sprite2d_renderer.authoring.part_flipbook import publish_rig_flipbook
from ambition_sprite2d_renderer.authoring.motion_ir import CharacterMotionBinding, ClipDefinition, PreparedCharacterMotion
from ambition_sprite2d_renderer.authoring import strike_axis, swing_effects
from ambition_sprite2d_renderer.authoring.rig_gameplay_body import gameplay_body_metrics
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.authoring.sheet_build import build_sheet, write_canonical
from ._authored_swing_fighter import AuthoredSwingFighter, reject_unsupported_quality_scale

from ._ensemble_gait import CYCLE_PX, GROUND_ROLL_ROWS

TARGET_NAME = "director"
MOTION_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "characters"
    / TARGET_NAME
    / f"{TARGET_NAME}.motion.json"
)

# A compact vocabulary to show first when reviewing this fighter. The rig itself
# publishes the full fighter vocabulary (136 clips).
POSE_HIGHLIGHTS = (
    "idle",
    "walk",
    "run",
    "crouch",
    "jump",
    "fall",
    "land_light",
    "turnaround",
    "roll",
    "spot_dodge",
    "air_dodge",
    "shield_raise",
    "jab",
    "attack_side",
    "attack_up",
    "attack_down",
    "smash_forward",
    "smash_up",
    "smash_down",
    "air_neutral",
    "air_forward",
    "air_back",
    "air_up",
    "air_down",
    "grab",
    "grab_hold",
    "pummel",
    "throw_forward",
    "throw_back",
    "throw_up",
    "throw_down",
    "grabbed",
    "launch",
    "knockdown",
    "getup",
    "tech",
    "ledge_grab",
    "ledge_getup",
    "ledge_attack",
    "ledge_roll",
    "ledge_jump",
    "item_hold",
    "item_throw",
    "taunt",
    "victory_hold",
    "loss",
)

ACTOR_METADATA = {
    "actor": {
        "character_id": TARGET_NAME,
        "display_name": "The Director",
    },
    "directoring_description": {
        "concept": (
            "The person writing the game, standing in it: red hair, beard, "
            "glasses, work shirt and jeans, levelling an oversized fountain pen "
            "at everything. An easter egg — he is meant to be "
            "found, not advertised."
        ),
        "visual_language": [
            "ordinary contemporary clothing rather than a fighting costume",
            "flat cel shading with a single dark outline, no rendered volume",
            "warm red hair and beard against a cool navy shirt and denim",
            "one ink-blue fountain pen: brass clip, cap band, collar and nib, held like a blade",
            "no drop shadow and no unrelated held props",
        ],
        "rigging_notes": [
            "The SVG owns artwork and static rig geometry; editor-neutral motion JSON owns reusable poses and clips.",
            "He binds to the same humanoid motion library as the polygon reference fighters, so his moveset is theirs until he earns bespoke posing.",
            "Near/far names in the SVG are character-relative layers, not camera-centric gameplay semantics.",
            "The pen is bound to near_arm_hand and occupies the arming sword's axis and length, so a swing authored for the polygon sword reads correctly here without retargeting.",
        ],
    },
    "gameplay_description": {
        "role": "easter-egg pen fighter",
        "combat_identity": [
            "medium-weight fundamentals fighter with sword spacing, delivered by a pen",
            "complete grounded, aerial, special, defensive, capture, pummel and throw vocabulary",
            "The pen leads the forward stroke. A separate reverse stroke signals Second Draft.",
        ],
        "directoring_notes": [
            "Unlockable/hidden roster material — nothing should depend on him being selectable.",
            "The gameplay repertoire lives in ambition_content; this target publishes art and rig only.",
        ],
    },
    "dialogue_hints": {
        "suggested_barks": [
            "That's not what I wrote.",
            "Committed.",
            "Works on my machine.",
            "Ship it.",
        ],
        "fallback_dialogue": [
            "I built the room. Doesn't mean I know the way out.",
            "Every fight in here started as a line I typed.",
            "If this feels unfair, remember whose fault it is.",
        ],
    },
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Medium",
        "traits": [
            "humanoid",
            "pen_fighter",
            "easter_egg",
            "playable_candidate",
            "svg_rigged",
        ],
        "locomotion_hint": "Walk",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": True,
            "climb": True,
            "swim": True,
            "crawl": True,
            "use_lifts": True,
        },
        "interactions": {"talk": True, "carry": True},
    },
    "visual": {
        "default_pose": "idle",
        "canonical_source": "data/characters/director/director.svg",
        "pose_reference": list(POSE_HIGHLIGHTS),
    },
    "actions": {
        "default_preset": TARGET_NAME,
        "archetype": "sword_humanoid",
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "traversal.jump": {"animation": "jump", "events": []},
        "traversal.fall": {"animation": "fall", "events": []},
        "action.melee.primary": {"animation": "jab", "events": []},
        "action.melee.forward": {"animation": "attack_side", "events": []},
        "action.smash.forward": {"animation": "smash_forward", "events": []},
        "action.capture.grab": {"animation": "grab", "events": []},
        "action.capture.pummel": {"animation": "pummel", "events": []},
        "action.capture.throw_forward": {"animation": "throw_forward", "events": []},
        "action.capture.throw_back": {"animation": "throw_back", "events": []},
        "action.capture.throw_up": {"animation": "throw_up", "events": []},
        "action.capture.throw_down": {"animation": "throw_down", "events": []},
        "emote.taunt": {"animation": "taunt", "events": []},
    },
    "tags": [
        "humanoid",
        "pen_fighter",
        "easter_egg",
        "smash",
        "svg_rigged",
    ],
}


@lru_cache(maxsize=1)
def _prepared():
    return CharacterMotionBinding.load(MOTION_PATH).load_prepared()


@lru_cache(maxsize=1)
def _doc() -> RigDocument:
    return _prepare_doc(_prepared())


def _prepare_doc(prepared: PreparedCharacterMotion) -> RigDocument:
    from ambition_sprite2d_renderer.devtools.reaction_keys import PLANTED

    doc = prepared.to_rig_document()
    doc.frame["plant"] = dict.fromkeys((*PLANTED, *GROUND_ROLL_ROWS), "each")
    return doc


def _swing_axes(doc: RigDocument, clip: ClipDefinition, padding):
    """(butt, nib) of the pen per frame, in the pixels of `padding`'s frame.

    Measured on a render of the pen ALONE, so the answer is the silhouette of
    the part the rig names rather than whatever in the picture happens to be
    bright. Measured at the SAME padding as the frames the effect will be drawn
    on: an axis is a coordinate, and a coordinate in another frame is a wrong
    answer.
    """
    return strike_axis.from_part(
        doc, clip.id, clip.frame_phases(clip.frame_count), "pen", padding=padding
    )


@lru_cache(maxsize=1)
def _publication_padding() -> tuple[int, int, int, int]:
    """Minimal overscan for the exact poses published by this sheet.

    The rig's logical frame is an authoring coordinate system, not a clipping
    promise.  Measure the publication samples cheaply at 1x, then render the
    real sheet with enough transparent room to preserve every transformed part —
    a swung pen reaches well past the frame the body needs.
    """
    return _padding_for(_prepared(), _doc(), _doc().rows())


def _padding_for(prepared, doc, rows) -> tuple[int, int, int, int]:
    samples = [
        (animation, phase)
        for animation, count, _ in rows
        for phase in prepared.library.clips[animation].frame_phases(count)
    ]
    pose = doc.measure_render_padding(samples, margin=4)
    return tuple(max(a, b) for a, b in zip(pose, _effect_padding(prepared, doc, rows)))


def _effect_padding(prepared, doc, rows) -> tuple[int, int, int, int]:
    """Overscan the authored EFFECT needs, on top of the poses'.

    A cheap 1x probe on a generous canvas: composite each specced clip, measure
    where the light actually lands, and report the smallest overscan that keeps
    it.
    """
    width, height = int(doc.frame["width"]), int(doc.frame["height"])
    probe = max(width, height)
    required = [0, 0, 0, 0]
    for animation, frame_count, _duration_ms in rows:
        spec = _read_spec(prepared, animation)
        if not spec:
            continue
        clip = prepared.library.clips[animation]
        frames = [
            doc.render_at(animation, t, supersample=1, scale=1, padding=probe)
            for t in clip.frame_phases(frame_count)
        ]
        axes = _swing_axes(doc, clip, probe)
        for image in swing_effects.composite_authored_effect(frames, spec, axes=axes):
            bbox = image.getchannel("A").getbbox()
            if bbox is None:
                continue
            required[0] = max(required[0], probe - bbox[0])
            required[1] = max(required[1], probe - bbox[1])
            required[2] = max(required[2], bbox[2] - (probe + width))
            required[3] = max(required[3], bbox[3] - (probe + height))
    return tuple(max(0, value) + 4 for value in required)


#: What the pen leaves behind is INK — not the polygons' amethyst and not the
#: steel-white of the sword this swing library was authored for. Timing, window
#: and reach stay the library's: the swing is shared, the light it throws is his.
TRAIL_TINT = {
    "body_rgb": [86, 92, 236],
    "core_rgb": [232, 234, 255],
}


def _spec_for(animation: str) -> dict | None:
    """The authored swing spec for one clip, or `None` for a clip with no swing.

    The SAME file the review tool reads, so what ships is what was reviewed —
    recoloured, because a trail colour is the character's and the swing is not.
    """
    return _read_spec(_prepared(), animation)


def _read_spec(prepared: PreparedCharacterMotion, animation: str) -> dict | None:
    path = Path(prepared.library.path).parent / "specs" / f"{animation}.spec.json"
    if not path.exists():
        return None
    spec = json.loads(path.read_text())
    for effect in ("trail", "poke"):
        if isinstance(spec.get(effect), dict):
            spec[effect].update(TRAIL_TINT)
    return spec


@lru_cache(maxsize=None)
def _clip_frames(animation: str, frame_count: int) -> tuple:
    """Every frame of one clip, with its authored effect composited on.

    ⛔ **cached per CLIP, not per frame, because a ribbon is not a frame-local
    fact.** The trail a blade leaves on frame 6 is drawn from where the blade
    was on frames 3-5, so the effect cannot be composited by a `render_fn` that
    only ever sees one frame.
    """
    clip = _prepared().library.clips[animation]
    clip.validate_frame_count(frame_count)
    spec = _spec_for(animation)
    return _compose_clip(_doc(), clip, _publication_padding(), spec)


def _compose_clip(doc: RigDocument, clip: ClipDefinition, padding, spec: dict | None) -> tuple:
    raw = [_raw_frame(doc, clip, i, padding) for i in range(clip.frame_count)]
    if not spec:
        return tuple(raw)
    axes = _swing_axes(doc, clip, padding)
    return tuple(swing_effects.composite_authored_effect(raw, spec, axes=axes))


@lru_cache(maxsize=1)
def _attack_hitboxes() -> dict:
    """The authored hit volume for every swing that has a spec.

    `manifest_attack_hitbox_world` prefers an authored convex `poly` over a
    coarse bbox precisely so a blade arc can hit in the shape it was drawn in.
    Derived from the same rig-identified axes as the ribbon, so the volume and
    the light a player sees are one claim.
    """
    out = {}
    doc = _doc()
    padding = _publication_padding()
    for animation, frame_count, _duration_ms in doc.rows():
        spec = _spec_for(animation)
        if not spec:
            continue
        clip = _prepared().library.clips[animation]
        raw = [_raw_frame(doc, clip, i, padding) for i in range(frame_count)]
        axes = _swing_axes(doc, clip, padding)
        poly = swing_effects.authored_hit_volume(raw, spec, axes=axes)
        if poly:
            out[animation] = {"poly": poly}
    return out


def _publication_frame_size() -> tuple[int, int]:
    doc = _doc()
    left, top, right, bottom = _publication_padding()
    render_scale = max(1, int(doc.frame.get("render_scale", 1)))
    return (
        (int(doc.frame["width"]) + left + right) * render_scale,
        (int(doc.frame["height"]) + top + bottom) * render_scale,
    )


def _render_frame(animation: str, frame_idx: int, frame_count: int):
    return _clip_frames(animation, frame_count)[frame_idx]


def _raw_frame(doc: RigDocument, clip: ClipDefinition, frame_idx: int, padding):
    return doc.render_frame(
        clip.id, frame_idx, clip.frame_count, padding=padding, phase_at_frame=clip.frame_phase
    )


def closeup_frame(animation: str, frame_idx: int, frame_count: int, **render_options):
    """One publication-padded frame with render options (scale, supersample)
    passed through, for the startup card's close-up part atlas."""
    clip = _prepared().library.clips[animation]
    clip.validate_frame_count(frame_count)
    doc = _doc()
    padding = _publication_padding()
    phase, lift = doc.frame_sample(
        animation, frame_idx, frame_count, padding=padding, phase_at_frame=clip.frame_phase
    )
    if animation in doc.frame["plant"]:
        return doc.render_planted(animation, phase, lift, padding=padding, **render_options)
    return doc.render_at(animation, phase, padding=padding, **render_options)


def preview_motion(prepared: PreparedCharacterMotion, animation: str, frame_index: int):
    clip = prepared.library.clips[animation]
    return _preview_frame(prepared, _prepare_doc(prepared), clip, frame_index)


def _preview_frame(prepared: PreparedCharacterMotion, doc: RigDocument, clip: ClipDefinition, frame_index: int):
    spec = _read_spec(prepared, clip.id)
    if spec:
        rows = [(clip.id, clip.frame_count, clip.frame_duration_ms)]
        padding = _padding_for(prepared, doc, rows)
        return _compose_clip(doc, clip, padding, spec)[frame_index]
    padding = doc.measure_render_padding([(clip.id, clip.frame_phase(frame_index))], margin=4)
    return _raw_frame(doc, clip, frame_index, padding)


def render_canonical(out_dir: Path, **opts) -> Path:
    reject_unsupported_quality_scale(TARGET_NAME, opts)
    prepared = _prepared()
    doc = _doc()
    return write_canonical(
        TARGET_NAME, doc.rows(),
        lambda row, index, _: _preview_frame(prepared, doc, prepared.library.clips[row], index),
        Path(out_dir),
    )


def _body_metrics(fw: int, fh: int):
    """His gameplay body: the TRUNK, crown of the head to the feet.

    Without this the box is the alpha bbox of the sheet's FIRST FRAME, and a rig
    publishes its rows alphabetically — so it would be `aim`, pen up and arm
    extended, and he would collide with the world using his aiming pose.
    """
    del fw, fh  # the published frame is `_publication_frame_size()`, asked below
    metrics = gameplay_body_metrics(
        _doc(),
        padding=_publication_padding(),
        frame_size=_publication_frame_size(),
    )
    if metrics is None:
        raise ValueError(f"{TARGET_NAME}: no trunk parts to measure a body from")
    return metrics


def render(out_dir: str | Path, **opts):
    reject_unsupported_quality_scale(TARGET_NAME, opts)
    doc = _doc()
    frame_transform: dict = {}
    outputs = build_sheet(
        parts=True, part_world_height=catalog_height(TARGET_NAME),
        render_clip=lambda row, count: list(_clip_frames.__wrapped__(row, count)),
        frame_transform_out=frame_transform,
        target=TARGET_NAME,
        rows=doc.rows(),
        render_fn=_render_frame,
        out_dir=Path(out_dir),
        frame_size=_publication_frame_size(),
        auto_crop=True,
        crop_margin=4,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=_body_metrics,
        # His rows are mapped so the swings can carry their volumes. `authored`,
        # not `art`: the measured per-pose road would hand every attack a body
        # the size of its own ribbon.
        animation_key_map={name: name for name, _f, _d in doc.rows()},
        attack_hitboxes=_attack_hitboxes(),
        pose_bodies="authored",
        sheet_tuning=doc.sprite_tuning or {"collision_scale": 1.8},
        authored_faces_left=doc.authored_faces_left,
    )
    keys = (
        "spritesheet",
        "yaml",
        "ron",
        "actor",
        "canonical",
        "canonical_transparent",
        "preview",
    )
    # The part flipbook: a swing trail is drawn from the frames before it,
    # so each clip is recorded whole, uncached (`publish_rig_flipbook`).
    parts = publish_rig_flipbook(
        TARGET_NAME, doc.rows(), _render_frame, outputs, frame_transform, Path(out_dir),
        gait_cycle_px=CYCLE_PX,
        render_clip=lambda row, count: list(_clip_frames.__wrapped__(row, count)),
    )
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())

#: Extra stills a UI can address by name: `(clip, frame)`.
PORTRAIT_STILLS = {
    "working": ("taunt", 3),
}


#: ⛔⛔ WITHOUT A NATIVE HOOK THE PORTRAIT IS AN UPSCALE. `Target.render_portraits`
#: derives a default by cropping the CANONICAL raster -- about 190px tall for
#: this rig -- and blowing it up to 256x320, which is soft everywhere and
#: unreadable around the eyes. This borrows `AuthoredSwingFighter` for the
#: portrait ALONE: it takes the same motion binding and rig document this module
#: already loads, renders at 3x with 4x supersampling, and downsamples once.
#:
#: ⚠ The sheet pipeline above is deliberately NOT routed through it. That is the
#: same code three times over and it should be collapsed, but collapsing it owes
#: a byte-identical published sheet, which is a separate pass from fixing a
#: blurry face.
_PORTRAITS = AuthoredSwingFighter(TARGET_NAME, gait_cycle_px=CYCLE_PX)


def render_portraits(out_dir: str | Path, **opts):
    """His portrait, rendered from the rig instead of cropped off a sheet."""
    return _PORTRAITS.render_portraits(
        out_dir, clips=PORTRAIT_STILLS, quality_scale=opts.get("quality_scale")
    )
