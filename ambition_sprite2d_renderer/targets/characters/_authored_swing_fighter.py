"""The publication pipeline shared by SVG-rigged fighters with AUTHORED swings.

The Officer, the Medic and the Performer differ in exactly three things: which rig
they bind, which motion library they bind it to, and what their swings do to the
air. Everything between -- measuring the overscan a pose needs, measuring the
FURTHER overscan its effect needs, compositing that effect per CLIP rather than
per frame, and publishing the hit volume built from the same spec the effect was
drawn from -- is one pipeline, and it was copied three times before it was
written down once.

⛔ **the effect is composited per CLIP, not per FRAME.** The streaks on frame 4
are drawn from where the fist was on frames 1-3, so a `render_fn` that only ever
sees one frame cannot draw them -- which is how a published sheet ends up
carrying none of its own effects.

⛔ **and the danger axis comes from the SKELETON.** `swing_effects` can infer it
from brightness, which holds for a dark fighter carrying bright steel and fails
for anything else: on a woman with skin and pale hands it reads her face as the
weapon. Every character here names the striking limb in its spec instead.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ...authoring.texel_density import catalog_height
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring import strike_axis, swing_effects
from ...authoring.motion_ir import CharacterMotionBinding
from ...authoring.rig_gameplay_body import gameplay_body_metrics
from ...authoring.rigdoc import RigDocument
from ...authoring.sheet_build import build_sheet

DATA = Path(__file__).resolve().parents[2] / "data" / "characters"


def reject_unsupported_quality_scale(target: str, opts: dict) -> None:
    """Refuse a quality scale this family's sheet render cannot honour.

    A render that ignored `quality_scale` installed a full-resolution sheet
    into a reduced tier directory, and nothing on screen looked wrong (the
    art is right, only larger). Scaling the sheet is not one knob here:
    `frame_size()` follows `doc.frame["render_scale"]` while the frames come
    from `_raw_frame`, so shrinking the layout alone would crop every frame.
    Tiers do not need this road: publication sends a `module` target's tiers
    through `build_sheet_variant`, which resizes the published full sheet.
    """
    scale = opts.get("quality_scale")
    if scale is None or float(scale) == 1.0:
        return
    raise ValueError(
        f"{target}: this target's sheet render cannot honour quality_scale="
        f"{scale}; it would publish full-resolution art into a reduced tier. "
        "Publish tiers through the full sheet's variants (build_sheet_variant) "
        "instead of rendering per tier."
    )

class AuthoredSwingFighter:
    """One SVG-rigged fighter, published with its authored effects and volumes."""

    def __init__(self, target: str, *, collision_scale: float = 1.8, gait_cycle_px=None, planted_rows=()):
        self.target = target
        self.gait_cycle_px = gait_cycle_px
        self.planted_rows = planted_rows
        self.motion_path = DATA / target / f"{target}.motion.json"
        self.collision_scale = collision_scale

    # ── sources ───────────────────────────────────────────────────────────────
    @lru_cache(maxsize=1)
    def prepared(self):
        return CharacterMotionBinding.load(self.motion_path).load_prepared()

    @lru_cache(maxsize=1)
    def doc(self) -> RigDocument:
        # RigDocument is a temporary renderer projection. The editable sources
        # are the SVG static rig plus the shared pose/clip library this
        # character binds. Its walk keeps a foot on the ground it stands on,
        # and its run's lowest stride touches it (`RigDocument.plant_offsets`).
        doc = self.prepared().to_rig_document()
        # The grounded reaction rows (`devtools/reaction_keys.py`) stand, kneel
        # or lie on the same floor: every frame's lowest visible row on it.
        from ambition_sprite2d_renderer.devtools.reaction_keys import PLANTED

        doc.frame["plant"] = {"walk": "each", "run": "row", **dict.fromkeys((*PLANTED, *self.planted_rows), "each")}
        return doc

    @lru_cache(maxsize=1)
    def _spec_dir(self) -> Path:
        """Where the swing specs live -- asked of the LIBRARY this character binds.

        The specs sit beside the clips they describe, so a medic's discharge
        cannot be read for a swordsman's clip of the same name.
        """
        return Path(self.prepared().library.path).parent / "specs"

    def spec_for(self, animation: str) -> dict | None:
        path = self._spec_dir() / f"{animation}.spec.json"
        return json.loads(path.read_text()) if path.exists() else None

    # ── sampling ──────────────────────────────────────────────────────────────
    def _strike_axes(self, animation: str, frame_count: int, padding):
        """Where the danger is on each frame, read off the solved skeleton.

        Measured at the SAME padding as the frames it describes: an axis is a
        coordinate, and a coordinate in another frame is a wrong answer.
        """
        spec = self.spec_for(animation)
        if not spec:
            return None
        clip = self.prepared().library.clips[animation]
        return strike_axis.for_spec(
            self.doc(), animation, clip.frame_phases(frame_count), spec, padding=padding
        )

    def _raw_frame(self, animation: str, frame_idx: int, frame_count: int, *, raster_input=False):
        clip = self.prepared().library.clips[animation]
        clip.validate_frame_count(frame_count)
        return self.doc().render_frame(
            animation, frame_idx, frame_count, padding=self.padding(), phase_at_frame=clip.frame_phase,
            raster_input=raster_input,
        )

    @lru_cache(maxsize=None)
    def _clip_frames(self, animation: str, frame_count: int) -> tuple:
        spec = self.spec_for(animation)
        # The hatch masks the body at the floor; the compositor needs pixels
        # during record-only publication. Other poses remain part based.
        masked = set()
        if spec and spec.get("effect") == "trapdoor":
            masked = set(spec.get("trapdoor", {}).get("active", range(frame_count)))
        raw = [self._raw_frame(animation, i, frame_count, raster_input=i in masked)
               for i in range(frame_count)]
        if not spec:
            return tuple(raw)
        axes = self._strike_axes(animation, frame_count, self.padding())
        return tuple(swing_effects.composite_authored_effect(raw, spec, axes=axes))

    def render_frame(self, animation: str, frame_idx: int, frame_count: int):
        return self._clip_frames(animation, frame_count)[frame_idx]

    # ── overscan ──────────────────────────────────────────────────────────────
    @lru_cache(maxsize=1)
    def padding(self) -> tuple[int, int, int, int]:
        """Minimal overscan for the exact poses this sheet publishes.

        The rig's logical frame is an authoring coordinate system, not a
        clipping promise: measure the publication samples cheaply at 1x, then
        render the real sheet with enough transparent room to keep every
        transformed part.
        """
        prepared = self.prepared()
        samples = []
        for animation, frame_count, _ms in self.doc().rows():
            clip = prepared.library.clips[animation]
            samples.extend((animation, phase) for phase in clip.frame_phases(frame_count))
        pose = self.doc().measure_render_padding(samples, margin=4)
        # ⛔ AND THE EFFECT REACHES FURTHER THAN THE POSE. A smash's plume opens
        # well past the fist that throws it; measure the poses alone and the
        # publish clips it flat at the frame edge.
        return tuple(max(a, b) for a, b in zip(pose, self._effect_padding()))

    def _effect_padding(self) -> tuple[int, int, int, int]:
        doc = self.doc()
        width, height = int(doc.frame["width"]), int(doc.frame["height"])
        probe = max(width, height)
        required = [0, 0, 0, 0]
        for animation, frame_count, _ms in doc.rows():
            spec = self.spec_for(animation)
            if not spec:
                continue
            clip = self.prepared().library.clips[animation]
            frames = [doc.render_at(animation, t, supersample=1, scale=1, padding=probe)
                      for t in clip.frame_phases(frame_count)]
            axes = self._strike_axes(animation, frame_count, probe)
            for image in swing_effects.composite_authored_effect(frames, spec, axes=axes):
                bbox = image.getchannel("A").getbbox()
                if bbox is None:
                    continue
                required[0] = max(required[0], probe - bbox[0])
                required[1] = max(required[1], probe - bbox[1])
                required[2] = max(required[2], bbox[2] - (probe + width))
                required[3] = max(required[3], bbox[3] - (probe + height))
        return tuple(max(0, value) + 4 for value in required)

    def frame_size(self) -> tuple[int, int]:
        doc = self.doc()
        left, top, right, bottom = self.padding()
        scale = max(1, int(doc.frame.get("render_scale", 1)))
        return ((int(doc.frame["width"]) + left + right) * scale,
                (int(doc.frame["height"]) + top + bottom) * scale)

    # ── published gameplay facts ──────────────────────────────────────────────
    @lru_cache(maxsize=1)
    def attack_hitboxes(self) -> dict:
        """The authored hit volume for every swing that has a spec.

        Built from the same axes and the same spec as the effect, so the shape a
        player is shown IS the shape that hits them. Without it every attack
        falls back to a rectangle nobody has reviewed.
        """
        out = {}
        padding = self.padding()
        for animation, frame_count, _ms in self.doc().rows():
            spec = self.spec_for(animation)
            if not spec:
                continue
            raw = [self._raw_frame(animation, i, frame_count) for i in range(frame_count)]
            axes = self._strike_axes(animation, frame_count, padding)
            poly = swing_effects.authored_hit_volume(raw, spec, axes=axes)
            if poly:
                out[animation] = {"poly": poly}
                if spec.get("hitbox", {}).get("per_frame"):
                    out[animation]["frames"] = swing_effects.authored_hit_frames(raw, spec, axes)
        return out

    def body_metrics(self, _fw: int, _fh: int):
        """The gameplay body: the TRUNK, crown of the head to the feet.

        Without this the box is the alpha bbox of the sheet's FIRST frame, and a
        rig publishes its rows alphabetically -- so it would be `aim`, arm
        extended, and she would collide with the world using her aiming pose.
        """
        metrics = gameplay_body_metrics(self.doc(), padding=self.padding(),
                                        frame_size=self.frame_size())
        if metrics is None:
            raise ValueError(f"{self.target}: no trunk parts to measure a body from")
        return metrics

    # ── publication ───────────────────────────────────────────────────────────
    def render(self, out_dir, actor_metadata: dict):
        doc = self.doc()
        frame_transform: dict = {}
        outputs = build_sheet(
            parts=True, part_world_height=catalog_height(self.target),
            render_clip=lambda row, count: list(type(self)._clip_frames.__wrapped__(self, row, count)),
            frame_transform_out=frame_transform,
            target=self.target,
            rows=doc.rows(),
            render_fn=self.render_frame,
            out_dir=Path(out_dir),
            frame_size=self.frame_size(),
            auto_crop=True,
            crop_margin=4,
            actor_metadata=actor_metadata,
            body_metrics_fn=self.body_metrics,
            animation_key_map={name: name for name, _f, _d in doc.rows()},
            attack_hitboxes=self.attack_hitboxes(),
            pose_bodies="authored",
            sheet_tuning=doc.sprite_tuning or {"collision_scale": self.collision_scale},
            authored_faces_left=doc.authored_faces_left,
        )
        keys = ("spritesheet", "yaml", "ron", "actor", "canonical",
                "canonical_transparent", "preview")
        # The part flipbook: a swing trail is drawn from the frames before it,
        # so each clip is recorded whole, uncached (`publish_rig_flipbook`).
        parts = publish_rig_flipbook(
            self.target, doc.rows(), self.render_frame, outputs, frame_transform, Path(out_dir),
            gait_cycle_px=self.gait_cycle_px,
            render_clip=lambda row, count: list(type(self)._clip_frames.__wrapped__(self, row, count)),
        )
        return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())

    # ── portrait ──────────────────────────────────────────────────────────────
    #: Which parts are the FACE, for MEASURING where to crop -- not what gets
    #: drawn, which is the whole character.
    #:
    #: ⛔ HAIR IS EXCLUDED ON PURPOSE. Measured with it, the Actor's updo and the
    #: Medic's ponytail treble the "head" and the crop backs off to a half-body
    #: shot. A portrait is framed on the SKULL; the hair then falls outside it,
    #: which is what hair does.
    HEAD_PARTS = ("head", "hat")

    #: Head-and-shoulders, as multiples of the measured head. Both are the
    #: Patent Clerk's proven framing expressed as ratios instead of as four
    #: hand-typed numbers: his guide is 48 wide with a 78 view (1.63x) and its
    #: centre dropped 16 of 45 (0.36x).
    VIEW_WIDTH_RATIO = 1.72
    CENTER_DROP_RATIO = 0.36

    def face_guide(self):
        """Where the head is, MEASURED on the rig rather than hand-tuned.

        ⛔ A HAND-TUNED GUIDE GOES STALE THE MOMENT THE ART MOVES. These four
        characters are hand-drawn and being edited; a centre typed in once is a
        portrait that slides off the face on the next pass. Rendering the head
        parts alone and taking their alpha bounds costs one raster and is right
        by construction.
        """
        import copy

        from ...authoring.portrait import FaceGuide
        from ...authoring.rigdoc import RigDocument

        doc = self.doc()
        data = copy.deepcopy(doc.data)
        data["parts"] = [p for p in data["parts"] if p["name"] in self.HEAD_PARTS]
        if not data["parts"]:
            raise ValueError(f"{self.target}: no head parts to aim a portrait at")
        head = RigDocument(data, source_path=doc.source_path)
        image = head.render_at(self.natural_pose(), 0.0, supersample=1, padding=0)
        box = image.getchannel("A").getbbox()
        if box is None:
            raise ValueError(f"{self.target}: the head rendered empty")
        left, top, right, bottom = box
        return FaceGuide(
            center_x=(left + right) / 2.0,
            center_y=(top + bottom) / 2.0,
            width=float(right - left),
            height=float(bottom - top),
            source_width=float(doc.frame["width"]),
            source_height=float(doc.frame["height"]),
        )

    def natural_pose(self) -> str:
        return self.prepared().binding.natural_pose or "idle"

    def render_portraits(self, out_dir, *, clips=None, quality_scale=None):
        """Portrait frames rendered from the RIG, not cropped off a sheet.

        ⛔⛔ WITHOUT THIS HOOK THE FALLBACK UPSCALES. `Target.render_portraits`
        derives a default by cropping the CANONICAL raster, which for these
        characters is about 190px tall — blown up to a 256x320 portrait that is
        soft everywhere and unreadable around the eyes. Rendering the rig at 3x
        with 4x supersampling and downsampling ONCE is the same path the
        Patent Clerk takes, and it is the difference Jon can see.
        """
        from pathlib import Path

        from ...authoring.portrait import (
            DEFAULT_PORTRAIT_SIZE,
            PortraitClip,
            render_framed_portrait,
            write_portrait_sheet,
        )

        # ⛔ A QUALITY TIER SCALES THE PORTRAIT TOO. Ignoring `quality_scale`
        # published a full-resolution face into the 0.5x tier -- a tier that
        # exists to be smaller, carrying an asset bigger than the one it
        # replaces. Every other product on that tier is scaled; so is this.
        q = float(quality_scale) if quality_scale else 1.0
        output_size = (max(8, round(DEFAULT_PORTRAIT_SIZE[0] * q)),
                       max(8, round(DEFAULT_PORTRAIT_SIZE[1] * q)))

        doc = self.doc()
        face = self.face_guide()
        # Head and shoulders: wide enough for the trapezius, tall enough that the
        # crown is not shaved. Both are read off the measured head.
        view_width = face.width * self.VIEW_WIDTH_RATIO
        center_y = face.center_y + face.height * self.CENTER_DROP_RATIO

        def frame(animation: str, index: int, count: int):
            source = doc.render_at(
                animation,
                doc.frame_time(animation, index, count),
                supersample=4,
                scale=3,
            )
            return render_framed_portrait(
                source, face, output_size=output_size,
                view_width=view_width, center_y=center_y
            )

        pose = self.natural_pose()
        count = self.prepared().library.clips[pose].frame_count
        built = {
            # A face that never moves reads as a broken asset beside a Hall full
            # of animated bodies, so the default breathes.
            "default": PortraitClip.loop(
                tuple(frame(pose, i, count) for i in range(count)),
                duration_ms=count * self.prepared().library.clips[pose].frame_duration_ms,
            ),
            # The pose a UI BOX draws: one frame of that same idle.
            "portrait": PortraitClip.still(frame(pose, count // 3, count)),
        }
        for name, (animation, index) in (clips or {}).items():
            rows = self.prepared().library.clips[animation].frame_count
            built[name] = PortraitClip.still(frame(animation, index, rows))
        return write_portrait_sheet(
            self.target, built, Path(out_dir), still_clip="portrait"
        )
