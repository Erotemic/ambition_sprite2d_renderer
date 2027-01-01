#!/usr/bin/env python3
"""Build the canonical SVG rigs for Patent Clerk and Carl Stargan.

The manually traced SVGs in ``assets/`` are the art/geometry authority.  Their
source pose may be intentionally exploded or splayed to expose rigid pieces;
natural gameplay pose and IK anatomy are authored separately here.  This
builder extracts explicit part/joint geometry and authors animation clips; it
never recreates character artwork.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import importlib
import importlib.machinery
import importlib.metadata
import importlib.util
import inspect
import json
import math
import os
import sys
import tempfile
import warnings
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from PIL import ImageChops

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _is_extension_path(path: Path) -> bool:
    """Return whether *path* names a CPython native extension module."""

    value = str(path)
    return any(value.endswith(suffix) for suffix in importlib.machinery.EXTENSION_SUFFIXES)


def _native_resvg_origin(resvg_py: object) -> Path | None:
    """Locate the compiled implementation behind the public package wrapper.

    ``resvg_py`` is distributed as a normal Python package whose public
    ``__init__.py`` re-exports functions from a PyO3 extension module.  The
    package's own ``__file__`` is therefore expected to end in ``.py`` even
    though ``svg_to_bytes`` is native code.
    """

    svg_to_bytes = getattr(resvg_py, "svg_to_bytes", None)
    if not callable(svg_to_bytes) or not inspect.isbuiltin(svg_to_bytes):
        return None

    candidates: list[Path] = []

    implementation_name = getattr(svg_to_bytes, "__module__", "")
    if implementation_name:
        try:
            implementation = importlib.import_module(implementation_name)
        except (ImportError, ValueError):
            implementation = None
        implementation_path = Path(getattr(implementation, "__file__", ""))
        if implementation_path.name:
            candidates.append(implementation_path)

    package_name = getattr(resvg_py, "__name__", "resvg_py")
    for child_name in ("resvg_py", "_resvg_py"):
        try:
            child_spec = importlib.util.find_spec(f"{package_name}.{child_name}")
        except (ImportError, ModuleNotFoundError, ValueError):
            child_spec = None
        if child_spec is not None and child_spec.origin:
            candidates.append(Path(child_spec.origin))

    package_path = Path(getattr(resvg_py, "__file__", ""))
    if package_path.name:
        package_dir = package_path.parent
        for suffix in importlib.machinery.EXTENSION_SUFFIXES:
            candidates.extend(sorted(package_dir.glob(f"*{suffix}")))

    for candidate in candidates:
        if candidate.name and _is_extension_path(candidate):
            return candidate.resolve()

    return None


def _native_resvg_info() -> tuple[str, str]:
    """Return the native implementation path and installed package version.

    The canonical rig geometry depends on resvg's exact SVG rasterization.
    Substituting another renderer changes part bounds and joint centers, so we
    deliberately reject Python shims and fallback renderers here while
    accepting the official package's Python ``__init__.py`` wrapper.
    """

    try:
        import resvg_py
    except (ImportError, ModuleNotFoundError) as ex:
        raise RuntimeError(
            "canonical scientist SVG rigs require the native resvg_py package; "
            "run `uv sync` from tools/ambition_sprite2d_renderer, then rerun "
            "this command"
        ) from ex

    if not callable(getattr(resvg_py, "svg_to_bytes", None)):
        raise RuntimeError("native resvg_py is missing svg_to_bytes")

    native_path = _native_resvg_origin(resvg_py)
    if native_path is None:
        package_path = Path(getattr(resvg_py, "__file__", ""))
        implementation_name = getattr(resvg_py.svg_to_bytes, "__module__", "<unknown>")
        raise RuntimeError(
            "resvg_py imported, but its compiled PyO3 implementation could not "
            f"be located (package={package_path or '<unknown>'}, "
            f"svg_to_bytes.__module__={implementation_name!r}); refusing a "
            "pure-Python SVG fallback"
        )

    try:
        version = importlib.metadata.version("resvg-py")
    except importlib.metadata.PackageNotFoundError:
        try:
            version = importlib.metadata.version("resvg_py")
        except importlib.metadata.PackageNotFoundError as ex:
            raise RuntimeError(
                "resvg_py imported, but no installed package metadata was found; "
                "refusing to build unverifiable canonical rig geometry"
            ) from ex
    return str(native_path), version


def _resolve_svg_renderer() -> tuple[str, str, str, str]:
    """Return renderer name, origin, version, and backend description.

    Native resvg remains canonical. CairoSVG exists only so constrained
    authoring/review environments can rebuild and render scientist rigs instead
    of being completely blocked by a missing wheel. The fallback is recorded in
    provenance and warned loudly because its raster bounds can differ.
    """
    try:
        path, version = _native_resvg_info()
        return "resvg_py", path, version, "native-extension"
    except RuntimeError as native_error:
        try:
            import cairosvg
        except ModuleNotFoundError:
            raise native_error
        version = getattr(cairosvg, "__version__", "unknown")
        path = str(Path(getattr(cairosvg, "__file__", "<unknown>")))
        warnings.warn(
            "SVG RASTERIZER FALLBACK: canonical scientist rig build is using "
            "CairoSVG because native resvg_py is unavailable. This is suitable "
            "for authoring/review, but pixel bounds and derived rig geometry may "
            "differ. A machine with resvg-py will rebuild this fallback rig "
            "before treating it as canonical.",
            RuntimeWarning,
            stacklevel=2,
        )
        return "cairosvg", path, str(version), "fallback-review"


from ambition_sprite2d_renderer.authoring.canonical_scientist_rig import builder_sha256, source_sha256  # noqa: E402


from ambition_sprite2d_renderer.authoring.humanoid_svg_rig import (  # noqa: E402
    AuxiliaryBoneSpec,
    HumanoidViewSpec,
    LimbPoseHint,
    build_humanoid_view_document,
)
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, sample_channel_spec  # noqa: E402
from ambition_sprite2d_renderer.authoring.fighter_motion_catalog import (  # noqa: E402
    invert_rotation_channel,
    materialize_motion_rows,
    validate_motion_coverage,
)
from ambition_sprite2d_renderer.targets.characters.patent_clerk_motion import (  # noqa: E402
    APPLICABLE_MOTION_SCOPES as PATENT_MOTION_SCOPES,
    FIGHTER_MOTION_COVERAGE as PATENT_MOTION_COVERAGE,
    PATENT_ROWS,
)
from ambition_sprite2d_renderer.targets.characters.carl_stargan_motion import (  # noqa: E402
    APPLICABLE_MOTION_SCOPES as CARL_MOTION_SCOPES,
    CARL_ROWS,
    FIGHTER_MOTION_COVERAGE as CARL_MOTION_COVERAGE,
    LOOPING_ROWS as CARL_LOOPING_ROWS,
    POSE_ALIASES as CARL_POSE_ALIASES,
)
from ambition_sprite2d_renderer.targets.characters.noether_motion import (  # noqa: E402
    APPLICABLE_MOTION_SCOPES as NOETHER_MOTION_SCOPES,
    FIGHTER_MOTION_COVERAGE as NOETHER_MOTION_COVERAGE,
    NOETHER_ROWS,
)

INK_NS = "http://www.inkscape.org/namespaces/inkscape"
INK_LABEL = f"{{{INK_NS}}}label"


@dataclass(frozen=True)
class CharacterSpec:
    name: str
    svg_name: str
    view: str
    frame_size: tuple[int, int]
    target_height: float
    ground_margin: float
    collision_scale: float
    rows: tuple[tuple[str, int, int], ...]
    hands_follow_forearms: bool = False
    natural_arm_pose: Mapping[str, LimbPoseHint] | None = None
    arm_max_reach_ratio: float | None = None
    label_binding_mode: str = "explicit"
    auxiliary_bones: tuple[AuxiliaryBoneSpec, ...] = ()
    facing: str = "west"
    #: Published pixels per rig unit. Canvas size follows anatomy; render scale
    #: independently controls publication resolution.
    render_scale: int = 1

    @property
    def svg_path(self) -> Path:
        return ROOT / "assets" / self.svg_name

    @property
    def rig_dir(self) -> Path:
        return (
            ROOT
            / "ambition_sprite2d_renderer"
            / "targets"
            / "characters"
            / "rigged"
            / self.name
        )

    @property
    def rig_path(self) -> Path:
        return self.rig_dir / f"{self.name}_side.rig.json"


SPECS = {
    "patent_clerk": CharacterSpec(
        name="patent_clerk",
        svg_name="patent-clerk.svg",
        view="Patent Clerk - Side Left",
        frame_size=(176, 176),
        target_height=118.0,
        ground_margin=26.0,
        collision_scale=1.66,
        rows=PATENT_ROWS,
        hands_follow_forearms=True,
        # The SVG is deliberately splayed so all rigid pieces are visible.
        # Natural gameplay anatomy is authored separately.  Each hint is in
        # frame coordinates relative to (center_x, ground_y): hand target plus
        # the elbow position that identifies the intended two-bone IK branch.
        # Both lower arms point generally west with a small relaxed bend.
        natural_arm_pose={
            "near": LimbPoseHint(target=(-12.0, -57.0), joint=(2.5, -64.0)),
            "far": LimbPoseHint(target=(-20.0, -49.0), joint=(-9.0, -59.0)),
        },
        # Keep a small visible elbow bend even when a gesture reaches beyond
        # the physical chain length instead of letting IK snap ruler-straight.
        arm_max_reach_ratio=0.98,
    ),
    "carl_stargan": CharacterSpec(
        name="carl_stargan",
        svg_name="carl-stargan.svg",
        view="Carl Stargan - Side Left",
        frame_size=(160, 160),
        target_height=112.0,
        ground_margin=24.0,
        collision_scale=1.58,
        rows=CARL_ROWS,
        hands_follow_forearms=True,
        # Carl's SVG is also authored as a fully splayed paper-doll layout so
        # every rigid piece stays visible while tracing. Gameplay motion should
        # instead start from a relaxed west-facing stance with both forearms
        # folding back toward the body.
        natural_arm_pose={
            # Wrist targets must sit INSIDE the chain, and the old ones did not:
            # measured from each shoulder they were 100.5% and 103.2% of upper +
            # lower, against a 0.98 cap. IK clamped both arms ruler-straight and
            # aimed them at the target, which is what put Carl's hands out in
            # front of his hips. These sit at 86% and 88%, so the elbow keeps a
            # real bend and the arms hang at his sides.
            "near": LimbPoseHint(target=(6.0, -51.0), joint=(13.0, -66.3)),
            "far": LimbPoseHint(target=(-8.0, -53.0), joint=(-5.4, -66.2)),
        },
        arm_max_reach_ratio=0.98,
    ),
    "noether": CharacterSpec(
        name="noether",
        svg_name="noether.svg",
        view="Noether - Side Left",
        frame_size=(192, 208),
        target_height=164.0,
        ground_margin=18.0,
        collision_scale=1.86,
        # 2x, so her 164-unit figure publishes ~330 pixels tall rather than 166
        # — between Oiler's 211 and the PCA's 576, and enough that the fine
        # detail in her face and hands survives being drawn at fighter size.
        render_scale=2,
        rows=NOETHER_ROWS,
        hands_follow_forearms=True,
        # This source view faces east. The trace is a geometry/pivot authority,
        # not a neutral gameplay pose; both natural forearms point east with a
        # relaxed bend independently of the one-forward/one-back source layout.
        natural_arm_pose={
            "near": LimbPoseHint(target=(5.0, -98.0), joint=(-10.0, -110.0)),
            "far": LimbPoseHint(target=(35.0, -104.0), joint=(22.0, -112.0)),
        },
        arm_max_reach_ratio=0.98,
        label_binding_mode="standard-humanoid",
        auxiliary_bones=(
            AuxiliaryBoneSpec("far_skirt", "pelvis", "far_skirt_pivot"),
            AuxiliaryBoneSpec("center_skirt", "pelvis", "center_skirt_pivot"),
            AuxiliaryBoneSpec("near_skirt", "pelvis", "near_skirt_pivot"),
        ),
        facing="east",
    ),
}


def const(value: float) -> dict:
    return {"const": round(float(value), 4)}


def expr(value: str) -> dict:
    return {"expr": value}


def keys(values: Sequence[float], *, loop: bool, ease: str = "smooth") -> dict:
    n = len(values)
    if n == 0:
        return {"keys": []}
    denom = n if loop else max(1, n - 1)
    rows = [[round(i / denom, 6), round(float(value), 4), ease] for i, value in enumerate(values)]
    if loop:
        rows.append([1.0, round(float(values[0]), 4), ease])
    return {"keys": rows}


def _rest(
    doc: Mapping[str, object],
    *,
    hands_follow_forearms: bool = False,
    natural_arm_pose: Mapping[str, LimbPoseHint] | None = None,
) -> dict[str, float]:
    out: dict[str, float] = {}
    for entry in doc.get("ik_legs", []):  # type: ignore[union-attr]
        prefix = str(entry["channel_prefix"])
        out[f"{prefix}_x"] = float(entry["rest_x"])
        out[f"{prefix}_lift"] = float(entry["rest_lift"])
        out[f"{prefix}_pitch"] = float(entry["rest_pitch"])
        out[f"{prefix}_bend"] = float(entry["bend"])
    for entry in doc.get("ik_chains", []):  # type: ignore[union-attr]
        prefix = str(entry["channel_prefix"])
        out[f"{prefix}_x"] = float(entry["rest_x"])
        out[f"{prefix}_y"] = float(entry["rest_y"])
        out[f"{prefix}_pitch"] = float(entry["rest_pitch"])
        out[f"{prefix}_bend"] = float(entry["bend"])
    if hands_follow_forearms:
        out["_hands_follow_forearms"] = 1.0
    if natural_arm_pose is not None:
        for side in ("near", "far"):
            hint = natural_arm_pose.get(side)
            if hint is None:
                continue
            out[f"_natural_{side}_hand_x"] = float(hint.target[0])
            out[f"_natural_{side}_hand_y"] = float(hint.target[1])
    return out


def _clip(frames: int, duration_ms: int, *, loop: bool, channels: Mapping[str, dict]) -> dict:
    return {
        "loop": bool(loop),
        "frames": int(frames),
        "duration_ms": int(duration_ms),
        "channels": dict(channels),
    }


def _hand_anchor(
    rest: Mapping[str, float], prefix: str, *, compact: bool
) -> tuple[float, float]:
    if prefix == "near_hand":
        legacy_x = 17.0
        legacy_y = -50.0 if compact else -48.0
    elif prefix == "far_hand":
        legacy_x = -13.0
        legacy_y = -49.0 if compact else -47.0
    else:
        raise ValueError(f"unknown hand prefix {prefix!r}")
    return (
        float(rest.get(f"_natural_{prefix}_x", legacy_x)),
        float(rest.get(f"_natural_{prefix}_y", legacy_y)),
    )


def _rebase_hand_trajectory(
    rest: Mapping[str, float],
    prefix: str,
    xs: Sequence[float],
    ys: Sequence[float],
    *,
    compact: bool,
) -> tuple[list[float], list[float]]:
    """Move legacy pose deltas onto the character's natural side-view arms.

    Scientist clips were originally authored around generic neutral anchors
    (near=(17,-50), far=(-13,-49) for compact sheets).  Patent Clerk's SVG is
    an exploded/splayed authoring layout, not a neutral pose.  Rebase the
    existing gesture deltas onto his natural wrist targets so all ordinary
    clips keep the intended motion while both forearms rest toward west.
    """
    anchor_x, anchor_y = _hand_anchor(rest, prefix, compact=compact)
    if prefix == "near_hand":
        legacy_x = 17.0
        legacy_y = -50.0 if compact else -48.0
    else:
        legacy_x = -13.0
        legacy_y = -49.0 if compact else -47.0
    return (
        [anchor_x + (float(value) - legacy_x) for value in xs],
        [anchor_y + (float(value) - legacy_y) for value in ys],
    )


def _neutral(rest: Mapping[str, float], *, compact: bool) -> dict[str, dict]:
    near_x, near_y = _hand_anchor(rest, "near_hand", compact=compact)
    far_x, far_y = _hand_anchor(rest, "far_hand", compact=compact)
    return {
        "near_hand_x": const(near_x),
        "near_hand_y": const(near_y),
        "far_hand_x": const(far_x),
        "far_hand_y": const(far_y),
        "near_foot_x": const(10.0),
        "near_foot_lift": const(0.0),
        "near_foot_pitch": const(rest["near_foot_pitch"]),
        "far_foot_x": const(-10.0),
        "far_foot_lift": const(0.0),
        "far_foot_pitch": const(rest["far_foot_pitch"]),
    }


def _locomotion(rest: Mapping[str, float], frames: int, duration: int, *, run: bool, compact: bool) -> dict:
    stride = 15.0 if run else 10.0
    lift = 9.0 if run else 6.0
    arm = 8.0 if run else 5.0
    near_hand_x, near_hand_y = _hand_anchor(rest, "near_hand", compact=compact)
    far_hand_x, far_hand_y = _hand_anchor(rest, "far_hand", compact=compact)
    base = _neutral(rest, compact=compact)
    base.update(
        {
            "root_y": expr(f"{1.8 if run else 1.0}*abs(sin(tau*t))-{0.8 if run else 0.4}"),
            "pelvis": expr(f"{2.8 if run else 1.5}*sin(tau*t)"),
            "torso": expr(f"{-3.4 if run else -1.8}*sin(tau*t)"),
            "head": expr(f"{1.8 if run else 1.0}*sin(tau*t)"),
            "near_foot_x": expr(f"10+{stride}*sin(tau*t)"),
            "near_foot_lift": expr(f"{lift}*max(0,-sin(tau*t))"),
            "far_foot_x": expr(f"-10-{stride}*sin(tau*t)"),
            "far_foot_lift": expr(f"{lift}*max(0,sin(tau*t))"),
            "near_hand_x": expr(f"{near_hand_x}-{arm}*sin(tau*t)"),
            "near_hand_y": expr(f"{near_hand_y}+2*sin(tau*t)"),
            "far_hand_x": expr(f"{far_hand_x}+{arm}*sin(tau*t)"),
            "far_hand_y": expr(f"{far_hand_y}-2*sin(tau*t)"),
        }
    )
    return _clip(frames, duration, loop=True, channels=base)


def _pose(rest: Mapping[str, float], frames: int, duration: int, *, loop: bool = False,
          compact: bool = False, root_y: Sequence[float] | None = None,
          pelvis: Sequence[float] | None = None, torso: Sequence[float] | None = None,
          head: Sequence[float] | None = None,
          near_hand: tuple[Sequence[float], Sequence[float], Sequence[float]] | None = None,
          far_hand: tuple[Sequence[float], Sequence[float], Sequence[float]] | None = None,
          near_foot: tuple[Sequence[float], Sequence[float], Sequence[float]] | None = None,
          far_foot: tuple[Sequence[float], Sequence[float], Sequence[float]] | None = None) -> dict:
    channels = _neutral(rest, compact=compact)
    for name, values in (("root_y", root_y), ("pelvis", pelvis), ("torso", torso), ("head", head)):
        if values is not None:
            channels[name] = keys(values, loop=loop)
    for prefix, triplet in (("near_hand", near_hand), ("far_hand", far_hand)):
        if triplet is not None:
            x_values, y_values = _rebase_hand_trajectory(
                rest, prefix, triplet[0], triplet[1], compact=compact
            )
            channels[f"{prefix}_x"] = keys(x_values, loop=loop)
            channels[f"{prefix}_y"] = keys(y_values, loop=loop)
            if not rest.get("_hands_follow_forearms", 0.0):
                channels[f"{prefix}_pitch"] = keys(triplet[2], loop=loop)
    for prefix, triplet in (("near_foot", near_foot), ("far_foot", far_foot)):
        if triplet is not None:
            channels[f"{prefix}_x"] = keys(triplet[0], loop=loop)
            channels[f"{prefix}_lift"] = keys(triplet[1], loop=loop)
            channels[f"{prefix}_pitch"] = keys(triplet[2], loop=loop)
    return _clip(frames, duration, loop=loop, channels=channels)


def _common_clips(spec: CharacterSpec, doc: Mapping[str, object], *, compact: bool) -> dict[str, dict]:
    r = _rest(
        doc,
        hands_follow_forearms=spec.hands_follow_forearms,
        natural_arm_pose=spec.natural_arm_pose,
    )
    rows = {name: (frames, duration) for name, frames, duration in spec.rows}
    clips: dict[str, dict] = {}
    f, d = rows["idle"]
    idle = _neutral(r, compact=compact)
    _near_idle_x, near_idle_y = _hand_anchor(r, "near_hand", compact=compact)
    _far_idle_x, far_idle_y = _hand_anchor(r, "far_hand", compact=compact)
    idle.update({
        "root_y": expr("0.65*sin(tau*t)"),
        "torso": expr("1.1*sin(tau*t)"),
        "head": expr("-0.8*sin(tau*t)"),
        "near_hand_y": expr(f"{near_idle_y}+0.8*sin(tau*t)"),
        "far_hand_y": expr(f"{far_idle_y}-0.6*sin(tau*t)"),
    })
    clips["idle"] = _clip(f, d, loop=True, channels=idle)
    clips["walk"] = _locomotion(r, *rows["walk"], run=False, compact=compact)
    clips["run"] = _locomotion(r, *rows["run"], run=True, compact=compact)

    for name in ("crouch", "crouch_walk"):
        f, d = rows[name]
        loop = name == "crouch_walk"
        clips[name] = _pose(
            r, f, d, loop=loop, compact=compact,
            root_y=[10, 12, 13, 12, 10, 11] if not loop else [11, 12, 13, 12, 11, 10, 11, 12],
            torso=[8, 10, 11, 10, 8, 9] if not loop else [8, 10, 9, 7, 8, 10, 9, 7],
            head=[-5, -6, -7, -6, -5, -5] if not loop else [-5, -6, -5, -4, -5, -6, -5, -4],
            near_hand=([9, 7, 5, 7, 9, 8], [-42, -40, -39, -40, -42, -41], [65]*6),
            far_hand=([-8, -7, -6, -7, -8, -8], [-43, -41, -40, -41, -43, -42], [115]*6),
        )

    f, d = rows["jump"]
    clips["jump"] = _pose(
        r, f, d, compact=compact,
        root_y=[4, -3, -12, -16, -10, -2], torso=[8, 5, 0, -3, -1, 3], head=[-4, -2, 1, 3, 1, -1],
        near_hand=([14, 8, 1, -2, 4, 12], [-54, -62, -72, -78, -68, -56], [70, 50, 30, 20, 40, 65]),
        far_hand=([-11, -5, 2, 4, -2, -9], [-53, -61, -70, -75, -66, -55], [110, 130, 150, 160, 140, 115]),
        near_foot=([10, 8, 4, 2, 5, 9], [0, 5, 14, 18, 10, 2], [r["near_foot_pitch"], r["near_foot_pitch"]-8, r["near_foot_pitch"]-16, r["near_foot_pitch"]-18, r["near_foot_pitch"]-8, r["near_foot_pitch"]]),
        far_foot=([-10, -8, -4, -2, -5, -9], [0, 4, 12, 16, 9, 2], [r["far_foot_pitch"], r["far_foot_pitch"]+8, r["far_foot_pitch"]+16, r["far_foot_pitch"]+18, r["far_foot_pitch"]+8, r["far_foot_pitch"]]),
    )
    f, d = rows["fall"]
    clips["fall"] = _pose(r, f, d, loop=True, compact=compact,
        root_y=[-8,-9,-10,-9,-8,-7], torso=[-3,-5,-4,-2,-1,-2], head=[3,4,3,2,1,2],
        near_hand=([6,4,3,4,6,7],[-66,-69,-71,-69,-66,-64],[35,30,25,30,35,40]),
        far_hand=([-3,-1,0,-1,-3,-4],[-64,-67,-69,-67,-64,-62],[145,150,155,150,145,140]))

    if "land_hard" in rows:
        f, d = rows["land_hard"]
        clips["land_hard"] = _pose(r, f, d, compact=compact,
            root_y=[-5,4,13,16,11,7,3,0][:f], torso=[-4,8,16,19,12,6,2,0][:f], head=[3,-5,-10,-12,-7,-3,-1,0][:f],
            near_hand=([10,7,3,1,4,8,12,17][:f],[-55,-45,-37,-34,-39,-44,-48,-50][:f],[70,65,60,55,60,70,75,80][:f]),
            far_hand=([-8,-5,-2,0,-3,-7,-10,-13][:f],[-54,-44,-36,-33,-38,-43,-47,-49][:f],[110,115,120,125,120,110,105,100][:f]))
    if "land_recovery" in rows:
        f, d = rows["land_recovery"]
        clips["land_recovery"] = _pose(r, f, d, compact=compact,
            root_y=[11,9,6,3,1,0], torso=[12,9,6,3,1,0], head=[-7,-5,-3,-2,-1,0])

    for name in ("dash_startup", "dash"):
        if name not in rows:
            continue
        f, d = rows[name]
        clips[name] = _pose(r, f, d, loop=name == "dash", compact=compact,
            root_y=[0,-1,-2,-1,0,1][:f], torso=[8,13,17,13,8,10][:f], head=[-5,-8,-10,-8,-5,-6][:f],
            near_hand=([12,7,1,-4,-1,5][:f],[-49,-47,-45,-43,-45,-48][:f],[80,72,65,58,65,74][:f]),
            far_hand=([-9,-4,2,7,4,-2][:f],[-48,-46,-44,-42,-44,-47][:f],[100,108,115,122,115,106][:f]),
            near_foot=([12,18,23,18,12,8][:f],[0,1,4,1,0,2][:f],[r["near_foot_pitch"]]*f),
            far_foot=([-11,-16,-21,-17,-12,-8][:f],[0,3,7,3,0,1][:f],[r["far_foot_pitch"]]*f))

    for name in ("slide", "roll"):
        if name not in rows:
            continue
        f, d = rows[name]
        if name == "slide":
            clips[name] = _pose(r, f, d, compact=compact,
                root_y=[9,12,13,12,10,8], torso=[15,19,21,18,14,10], head=[-9,-11,-12,-10,-7,-5],
                near_hand=([4,0,-4,-2,3,8],[-42,-39,-37,-38,-41,-45],[55,50,45,50,60,70]),
                far_hand=([-3,0,4,2,-2,-7],[-41,-38,-36,-37,-40,-44],[125,130,135,130,120,110]))
        else:
            # Both scientist sheets face west.  A forward roll therefore turns
            # counter-clockwise in screen space (negative bone rotation).  The
            # old positive sweep made the body read as a backward somersault,
            # and its planted default feet fought the rotating pelvis.  Keep
            # the centre of mass low, tuck all four IK targets around the body,
            # then open back into the authored stance.
            clips[name] = _pose(r, f, d, compact=compact,
                root_y=[5,9,13,16,15,11,7,3],
                pelvis=[0,-35,-82,-132,-184,-236,-286,-328],
                torso=[-4,-14,-27,-39,-43,-34,-19,-5],
                head=[3,9,16,22,24,18,10,3],
                near_hand=([11,5,-1,-5,-3,2,9,15],[-47,-39,-33,-30,-31,-36,-43,-49],[75,55,35,20,5,25,55,78]),
                far_hand=([-9,-4,1,4,3,-1,-7,-12],[-46,-38,-32,-29,-30,-35,-42,-48],[105,125,145,160,175,150,120,102]),
                near_foot=([9,5,1,-3,-2,2,7,10],[2,10,20,27,25,18,9,2],[r["near_foot_pitch"],r["near_foot_pitch"]-8,r["near_foot_pitch"]-18,r["near_foot_pitch"]-28,r["near_foot_pitch"]-22,r["near_foot_pitch"]-12,r["near_foot_pitch"]-4,r["near_foot_pitch"]]),
                far_foot=([-9,-5,-1,3,2,-2,-7,-10],[1,9,18,25,24,17,8,1],[r["far_foot_pitch"],r["far_foot_pitch"]+8,r["far_foot_pitch"]+18,r["far_foot_pitch"]+28,r["far_foot_pitch"]+22,r["far_foot_pitch"]+12,r["far_foot_pitch"]+4,r["far_foot_pitch"]]))

    for name in ("wall_grab", "ledge_grab"):
        if name in rows:
            f, d = rows[name]
            clips[name] = _pose(r, f, d, loop=True, compact=compact,
                root_y=[-3,-4,-5,-4,-3,-2], torso=[-8,-9,-10,-9,-8,-7], head=[5,6,7,6,5,4],
                near_hand=([-30,-31,-32,-31,-30,-29],[-78,-79,-80,-79,-78,-77],[180]*6),
                far_hand=([-24,-25,-26,-25,-24,-23],[-65,-66,-67,-66,-65,-64],[180]*6),
                near_foot=([4,3,2,3,4,5],[8,10,12,10,8,7],[r["near_foot_pitch"]]*6),
                far_foot=([-4,-3,-2,-3,-4,-5],[4,6,8,6,4,3],[r["far_foot_pitch"]]*6))
    for name in ("wall_jump", "ledge_climb", "ledge_getup", "ledge_roll"):
        if name in rows:
            f, d = rows[name]
            clips[name] = _pose(r, f, d, compact=compact,
                root_y=[4,-2,-11,-8,-3,0,1,0][:f], torso=[-8,-3,6,10,6,2,0,0][:f], head=[5,2,-4,-6,-3,-1,0,0][:f],
                near_hand=([-28,-22,-12,0,8,14,16,17][:f],[-76,-72,-65,-58,-53,-50,-49,-48][:f],[180,160,130,100,85,80,80,80][:f]),
                far_hand=([-22,-17,-8,2,8,12,13,13][:f],[-64,-62,-58,-54,-51,-49,-48,-47][:f],[180,155,130,110,100,100,100,100][:f]))
    for name in ("climb", "swim"):
        if name in rows:
            f, d = rows[name]
            clips[name] = _pose(r, f, d, loop=True, compact=compact,
                root_y=[0,-2,-3,-1,1,2,1,0], torso=[2,5,3,-1,-3,-5,-2,1], head=[-1,-2,-1,1,2,2,1,0],
                near_hand=([-4,-14,-22,-10,5,14,8,0],[-64,-74,-80,-70,-58,-50,-56,-62],[45,25,10,30,70,95,80,55]),
                far_hand=([5,14,20,10,-4,-14,-8,1],[-55,-49,-54,-66,-76,-80,-70,-60],[135,155,170,150,110,85,100,125]),
                near_foot=([8,4,0,5,10,14,12,9],[0,4,9,5,0,2,4,1],[r["near_foot_pitch"]]*8),
                far_foot=([-8,-4,0,-5,-10,-14,-12,-9],[4,1,0,3,8,5,1,3],[r["far_foot_pitch"]]*8))

    f, d = rows["block"]
    clips["block"] = _pose(r, f, d, loop=True, compact=compact,
        root_y=[1,0,-1,0,1,1], torso=[5,7,8,7,5,4], head=[-3,-4,-5,-4,-3,-2],
        near_hand=([-15,-17,-18,-17,-15,-14],[-70,-72,-73,-72,-70,-69],[165]*6),
        far_hand=([-7,-9,-10,-9,-7,-6],[-60,-62,-63,-62,-60,-59],[160]*6))
    f, d = rows["hit"]
    clips["hit"] = _pose(r, f, d, compact=compact,
        root_y=[0,3,-2,1,0], torso=[0,-12,8,-4,0], head=[0,10,-7,3,0],
        near_hand=([17,24,12,19,17],[-50,-43,-56,-48,-50],[80,105,60,85,80]),
        far_hand=([-13,-5,-20,-11,-13],[-49,-42,-55,-47,-49],[100,75,120,95,100]))
    f, d = rows["death"]
    clips["death"] = _pose(r, f, d, compact=compact,
        root_y=[0,-1,-3,-6,-10,-14,-18,-20,-20][:f], pelvis=[0,-8,-20,-38,-58,-76,-88,-94,-96][:f],
        torso=[0,-6,-15,-28,-45,-61,-72,-78,-80][:f], head=[0,4,9,15,22,27,30,32,33][:f],
        near_hand=([17,19,23,28,31,32,32,32,32][:f],[-50,-48,-42,-32,-20,-12,-8,-7,-7][:f],[80,75,60,35,10,-10,-20,-25,-25][:f]),
        far_hand=([-13,-11,-7,-2,2,4,4,4,4][:f],[-49,-47,-41,-31,-20,-13,-9,-8,-8][:f],[100,105,120,145,170,190,200,205,205][:f]))

    f, d = rows["talk"]
    clips["talk"] = _pose(r, f, d, loop=True, compact=compact,
        root_y=[0,-1,-1,0,1,1,0,0], torso=[0,2,4,2,0,-2,-1,0], head=[0,-2,-4,-2,1,3,2,0],
        near_hand=([17,10,2,-4,0,8,14,17],[-50,-55,-62,-67,-63,-57,-52,-50],[80,70,55,45,55,65,75,80]))
    f, d = rows["interact"]
    clips["interact"] = _pose(r, f, d, loop=True, compact=compact,
        torso=[0,2,4,3,1,-1,-1,0], head=[0,-1,-3,-2,0,1,1,0],
        near_hand=([17,8,-4,-14,-10,-2,8,17],[-50,-53,-57,-61,-60,-57,-53,-50],[80,70,60,50,55,65,75,80]))
    f, d = rows["celebrate"]
    clips["celebrate"] = _pose(r, f, d, loop=True, compact=compact,
        root_y=[0,-2,-4,-2,0,1,0,-1], torso=[0,-4,-7,-4,0,3,1,-1], head=[0,3,6,3,0,-2,-1,0],
        near_hand=([17,8,-5,-14,-8,2,11,17],[-50,-61,-75,-84,-78,-66,-56,-50],[80,55,30,15,30,50,70,80]),
        far_hand=([-13,-5,6,14,8,-1,-9,-13],[-49,-60,-74,-82,-76,-64,-55,-49],[100,125,150,165,150,130,110,100]))
    f, d = rows["taunt"]
    clips["taunt"] = _pose(r, f, d, loop=True, compact=compact,
        torso=[0,3,6,4,0,-2,-1,0], head=[0,-4,-7,-5,0,4,2,0],
        near_hand=([17,4,-8,-15,-10,0,11,17],[-50,-57,-65,-69,-66,-59,-53,-50],[80,65,50,40,50,65,75,80]),
        far_hand=([-13,-8,-2,3,1,-5,-10,-13],[-49,-47,-45,-44,-45,-47,-48,-49],[100,105,110,115,112,108,103,100]))
    return clips


# ---- Reaction rows ----------------------------------------------------------
#
# The Smash reaction vocabulary (docs/planning/demos/smash-expressive-fighter-
# poses.md): where a hit landed, which way a launch threw the body, which side
# a body lies on, a teeter, a floor tech and a run brake. One set of keys,
# solved on each scientist's own skeleton, so a key reads on every body.
#
# A key is in forward-relative terms: forward is the way the art faces, 0
# degrees points forward and 90 points down, a positive tilt / torso / head
# leans forward. A hit or a launch comes from the front, so the body goes back
# (``lunge`` < 0). Distances are at the clerk's size and scale with the hip
# height. An arm is a world direction and a reach (a fraction of the arm), or
# ``_At`` a point; ``None`` carries the resting arm with the trunk. A standing
# foot is ``(forward, lift)`` from its stance; a ``carried`` body (in the air,
# on the floor) carries its legs from the hips like the arms. A recoil ENDS on
# its settled pose: the game holds the last frame for the hitstun.


class _Dir(tuple):
    """A limb pointing ``deg`` (forward-relative world degrees) at ``reach``."""

    def __new__(cls, deg: float, reach: float):
        return super().__new__(cls, (float(deg), float(reach)))


class _At(tuple):
    """A hand at ``forward`` px ahead of the frame centre, ``up`` px off the floor."""

    def __new__(cls, forward: float, up: float):
        return super().__new__(cls, (float(forward), float(up)))


@dataclass(frozen=True)
class _ReactKey:
    at: float
    tilt: float = 0.0
    torso: float = 0.0
    head: float = 0.0
    lunge: float = 0.0
    drop: float = 0.0
    near: tuple | None = None
    far: tuple | None = None
    near_foot: tuple = (0.0, 0.0)
    far_foot: tuple = (0.0, 0.0)
    #: Toe-down turn of each standing foot, degrees.
    near_toe: float = 0.0
    far_toe: float = 0.0
    carried: bool = False
    ease: str = "smooth"


_REACT_EASES = {
    "linear": lambda u: u,
    "smooth": lambda u: u * u * (3.0 - 2.0 * u),
    "out": lambda u: 1.0 - (1.0 - u) ** 3,
}

#: The clerk's hip height: reaction distances are authored at his size.
_REACT_HIP = 45.15


@dataclass(frozen=True)
class _ReactBody:
    """The skeleton facts the keys solve against, in west-facing terms."""

    hip_h: float
    torso: tuple[float, float]
    shoulder: Mapping[str, tuple[float, float]]
    hip: Mapping[str, tuple[float, float]]
    arm: Mapping[str, float]
    leg: Mapping[str, float]
    rest_hand: Mapping[str, tuple[float, float]]
    rest_pitch: Mapping[str, float]
    ankle_h: float
    #: How far the legs leave their stance (standing) or the body's line
    #: (carried): 1 for trousers, less where a dress hides the legs.
    leg_scale: float
    carried_leg_scale: float
    #: -1 when the art faces east: the clip is authored west and mirrored
    #: after, which turns every angle but the feet's world pitch.
    pitch_sign: float

    @property
    def s(self) -> float:
        return self.hip_h / _REACT_HIP


def _react_body(
    doc: Mapping[str, object], r: Mapping[str, float], *, compact: bool, mirror: bool,
    tune: Mapping[str, float],
) -> _ReactBody:
    bones = {str(b["name"]): b for b in doc.get("bones", [])}  # type: ignore[union-attr]
    sx = -1.0 if mirror else 1.0

    def off(name: str, default: tuple[float, float]) -> tuple[float, float]:
        bone = bones.get(name)
        if bone is None:
            return default
        return (sx * float(bone["offset"][0]), float(bone["offset"][1]))

    def length(names: Sequence[str], default: float) -> float:
        if not all(n in bones for n in names):
            return default
        return sum(float(bones[n].get("length", 0.0)) for n in names)

    hip_h = -off("pelvis", (0.0, -_REACT_HIP))[1]
    torso = off("torso", (-2.0, -8.0))
    shoulder = {
        "near": off("near_arm_u", (12.0, -24.0)),
        "far": off("far_arm_u", (-9.0, -24.0)),
    }
    hip = {"near": off("near_leg_u", (7.0, 0.0)), "far": off("far_leg_u", (-7.0, 0.0))}
    rest_hand = {
        side: _hand_anchor(r, f"{side}_hand", compact=compact) for side in ("near", "far")
    }
    frame = doc.get("frame") or {}
    return _ReactBody(
        hip_h=hip_h,
        torso=torso,
        shoulder=shoulder,
        hip=hip,
        arm={side: length((f"{side}_arm_u", f"{side}_arm_l"), 33.0) for side in ("near", "far")},
        leg={side: length((f"{side}_leg_u", f"{side}_leg_l"), 40.0) for side in ("near", "far")},
        rest_hand=rest_hand,
        rest_pitch={side: float(r[f"{side}_foot_pitch"]) for side in ("near", "far")},
        ankle_h=float(frame.get("ankle_h", 11.0)),  # type: ignore[union-attr]
        leg_scale=float(tune.get("leg_scale", 1.0)),
        carried_leg_scale=float(tune.get("carried_leg_scale", 1.0)),
        pitch_sign=-1.0 if mirror else 1.0,
    )


def _rot(v: tuple[float, float], deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return (a[0] + b[0], a[1] + b[1])


def _toward(deg: float) -> tuple[float, float]:
    """A forward-relative direction in west-facing screen terms."""
    a = math.radians(deg)
    return (-math.cos(a), math.sin(a))


def _react_blend(a: _ReactKey, b: _ReactKey, u: float) -> _ReactKey:
    def mix(x, y):
        if x is None or y is None or type(x) is not type(y):
            return y if u >= 0.5 else x
        return type(x)(*(p + (q - p) * u for p, q in zip(x, y)))

    def num(x: float, y: float) -> float:
        return x + (y - x) * u

    return _ReactKey(
        at=num(a.at, b.at), tilt=num(a.tilt, b.tilt), torso=num(a.torso, b.torso),
        head=num(a.head, b.head), lunge=num(a.lunge, b.lunge), drop=num(a.drop, b.drop),
        near=mix(a.near, b.near), far=mix(a.far, b.far),
        near_foot=tuple(num(p, q) for p, q in zip(a.near_foot, b.near_foot)),
        far_foot=tuple(num(p, q) for p, q in zip(a.far_foot, b.far_foot)),
        near_toe=num(a.near_toe, b.near_toe), far_toe=num(a.far_toe, b.far_toe),
        # A body is carried or standing: its legs' frame does not blend.
        carried=a.carried if u < 0.5 else b.carried,
    )


def _react_sample(keys: Sequence[_ReactKey], t: float) -> _ReactKey:
    if t <= keys[0].at:
        return keys[0]
    for a, b in zip(keys, keys[1:]):
        if t <= b.at:
            u = (t - a.at) / max(1e-6, b.at - a.at)
            return _react_blend(a, b, _REACT_EASES[b.ease](u))
    return keys[-1]


def _react_channels(body: _ReactBody, key: _ReactKey) -> dict[str, float]:
    """Rig channels (west-facing screen terms) of one key."""
    s = body.s
    pelvis = -key.tilt
    trunk = pelvis - key.torso
    root = (-key.lunge * s, key.drop * s)
    hips_at = _add(root, (0.0, -body.hip_h))
    torso_at = _add(hips_at, _rot(body.torso, pelvis))
    out = {
        "root_x": root[0], "root_y": root[1],
        "pelvis": pelvis, "torso": -key.torso, "head": -key.head,
    }
    for side in ("near", "far"):
        shoulder = _add(torso_at, _rot(body.shoulder[side], trunk))
        spec = getattr(key, side)
        if spec is None:
            rest_shoulder = _add(_add((0.0, -body.hip_h), body.torso), body.shoulder[side])
            rest = (body.rest_hand[side][0] - rest_shoulder[0], body.rest_hand[side][1] - rest_shoulder[1])
            hand = _add(shoulder, _rot(rest, trunk))
        elif isinstance(spec, _At):
            hand = (-spec[0] * s, -spec[1] * s)
        else:
            d = _toward(spec[0])
            reach = spec[1] * body.arm[side]
            hand = _add(shoulder, (d[0] * reach, d[1] * reach))
        out[f"{side}_hand_x"], out[f"{side}_hand_y"] = hand

        foot = getattr(key, f"{side}_foot")
        hip = _add(hips_at, _rot(body.hip[side], pelvis))
        if key.carried:
            axis = 90.0 + key.tilt
            deg = axis + (foot[0] - axis) * body.carried_leg_scale
            d = _toward(deg)
            reach = foot[1] * body.leg[side]
            ankle = _add(hip, (d[0] * reach, d[1] * reach))
            # The foot turns with its leg: 90 is a leg hanging straight down.
            turn = 90.0 - deg
        else:
            stance = 10.0 if side == "near" else -10.0
            k = body.leg_scale
            ankle = (stance - foot[0] * s * k, -body.ankle_h - foot[1] * s * k)
            turn = -getattr(key, f"{side}_toe") * k
        out[f"{side}_foot_x"] = ankle[0]
        out[f"{side}_foot_lift"] = -ankle[1] - body.ankle_h
        out[f"{side}_foot_pitch"] = body.rest_pitch[side] + body.pitch_sign * turn
    return out


def _react_clip(body: _ReactBody, keys: Sequence[_ReactKey], frames: int, duration: int, *, loop: bool) -> dict:
    """One key per published frame, so a frame shows exactly its sampled pose."""
    denom = frames if loop else max(1, frames - 1)
    times = [i / denom for i in range(frames)]
    poses = [_react_channels(body, _react_sample(keys, t)) for t in times]
    channels = {}
    for name in poses[0]:
        rows = [[round(t, 6), round(poses[i][name], 4), "linear"] for i, t in enumerate(times)]
        if loop:
            rows.append([1.0, rows[0][1], "linear"])
        channels[name] = {"keys": rows}
    return _clip(frames, duration, loop=loop, channels=channels)


def _breath(i: int, n: int) -> float:
    return math.sin(2.0 * math.pi * i / n)


def _rest_key(at: float, **kw) -> _ReactKey:
    return _ReactKey(at=at, **kw)


def _react_keys(tune: Mapping[str, float]) -> dict[str, list[_ReactKey]]:
    """Every reaction row's keys. ``tune`` carries a body's anatomy changes."""
    K = _ReactKey
    lie = tune.get("lie_drop", 38.0)
    lie_lunge = tune.get("lie_lunge", 6.0)
    air = -10.0
    keys: dict[str, list[_ReactKey]] = {}

    # ---- localized hits: the struck part is driven back, the body recoils
    # round it, and it settles there.
    # The arms fly over two frames: in one they would pop (the pose audit).
    keys["hit_high"] = [
        _rest_key(0.0),
        K(0.25, torso=-14, head=-34, lunge=-4, drop=1, near=_Dir(25, 0.8), far=_Dir(55, 0.75),
          far_foot=(-3, 0), far_toe=-14, ease="out"),
        K(0.5, torso=-12, head=-28, lunge=-4, drop=1, near=_Dir(-40, 0.8), far=_Dir(-20, 0.75),
          far_foot=(-3, 0), far_toe=-12),
        K(1.0, torso=-9, head=-20, lunge=-3, drop=1, near=_Dir(-10, 0.72), far=_Dir(10, 0.72),
          far_foot=(-3, 0), far_toe=-8),
    ]
    keys["hit_mid"] = [
        _rest_key(0.0),
        K(0.25, torso=38, head=22, lunge=-8, drop=7, near=_Dir(70, 0.5), far=_Dir(80, 0.55),
          far_foot=(-4, 0), ease="out"),
        K(1.0, torso=26, head=14, lunge=-6, drop=5, near=_Dir(75, 0.55), far=_Dir(85, 0.6),
          far_foot=(-4, 0)),
    ]
    keys["hit_low"] = [
        _rest_key(0.0),
        K(0.25, torso=26, head=-16, lunge=-3, drop=5, near=_Dir(35, 0.8), far=_Dir(108, 0.8),
          near_foot=(-14, 16), near_toe=40, ease="out"),
        K(0.5, torso=22, head=-12, lunge=-3, drop=5, near=_Dir(-25, 0.8), far=_Dir(165, 0.8),
          near_foot=(-12, 13), near_toe=34),
        K(1.0, torso=18, head=-8, lunge=-2, drop=4, near=_Dir(-8, 0.78), far=_Dir(150, 0.78),
          near_foot=(-10, 10), near_toe=28),
    ]
    keys["hit_air"] = [
        K(0.0, drop=air, carried=True, near_foot=(95, 0.9), far_foot=(85, 0.9)),
        K(0.25, tilt=-12, torso=26, head=16, lunge=-5, drop=air, near=_Dir(55, 0.55), far=_Dir(65, 0.6),
          carried=True, near_foot=(50, 0.62), far_foot=(30, 0.66), ease="out"),
        K(1.0, tilt=-6, torso=16, head=8, lunge=-4, drop=air, near=_Dir(70, 0.65), far=_Dir(80, 0.7),
          carried=True, near_foot=(65, 0.72), far_foot=(45, 0.75)),
    ]

    # ---- launches: one impact frame, then the held flight shape. The three
    # directions differ in trunk angle and in where the loose limbs trail.
    def impact(near: float, far: float) -> _ReactKey:
        return K(0.0, torso=18, head=12, lunge=-2, drop=air, near=_Dir(near, 0.6), far=_Dir(far, 0.6),
                 carried=True, near_foot=(80, 0.85), far_foot=(95, 0.85))

    keys["launch_up"] = [
        impact(-20, 0),
        K(0.3, tilt=-16, torso=-30, head=-44, lunge=-4, drop=air - 6,
          near=_Dir(-112, 0.88), far=_Dir(-92, 0.88), carried=True,
          near_foot=(100, 0.97), far_foot=(86, 0.97), ease="out"),
        K(1.0, tilt=-18, torso=-34, head=-46, lunge=-4, drop=air - 6,
          near=_Dir(-118, 0.88), far=_Dir(-96, 0.88), carried=True,
          near_foot=(104, 0.97), far_foot=(90, 0.97)),
    ]
    lay = tune.get("launch_horizontal_tilt", 0.0)
    keys["launch_horizontal"] = [
        impact(60, 70),
        K(0.3, tilt=24 + lay, torso=30 - lay, head=24, lunge=-10, drop=air,
          near=_Dir(12, 0.85), far=_Dir(-6, 0.85), carried=True,
          near_foot=(14, 0.94), far_foot=(30, 0.94), ease="out"),
        K(1.0, tilt=26 + lay, torso=32 - lay, head=26, lunge=-11, drop=air,
          near=_Dir(8, 0.85), far=_Dir(-12, 0.85), carried=True,
          near_foot=(10, 0.94), far_foot=(26, 0.94)),
    ]
    keys["launch_down"] = [
        impact(-30, -20),
        K(0.3, tilt=122, torso=8, head=-14, lunge=2, drop=air - 4,
          near=_Dir(-150, 0.85), far=_Dir(-128, 0.85), carried=True,
          near_foot=(-150, 0.8), far_foot=(-170, 0.85), ease="out"),
        K(1.0, tilt=128, torso=8, head=-16, lunge=2, drop=air - 4,
          near=_Dir(-156, 0.85), far=_Dir(-134, 0.85), carried=True,
          near_foot=(-154, 0.8), far_foot=(-174, 0.85)),
    ]

    # ---- on the floor: the plant step puts the lowest paint on the floor.
    n = 8
    keys["prone_face_up"] = [
        K(i / n, tilt=-90, torso=-2 + 1.5 * _breath(i, n), head=-8 + 1.5 * _breath(i, n),
          lunge=lie_lunge, drop=lie, near=_Dir(8, 0.85), far=_Dir(-5, 0.6), carried=True,
          near_foot=(-28, 0.66), far_foot=(4, 0.95), ease="linear")
        for i in range(n)
    ]
    keys["prone_face_down"] = [
        K(i / n, tilt=90, torso=2 + 1.5 * _breath(i, n), head=-14 + 1.5 * _breath(i, n),
          lunge=-lie_lunge, drop=lie, near=_Dir(tune.get("prone_down_near", 140.0), 0.6), far=_Dir(tune.get("prone_down_far", 165.0), 0.8), carried=True,
          near_foot=(178, 0.92), far_foot=(-172, 0.82), ease="linear")
        for i in range(n)
    ]

    # ---- balance and stops.
    keys["teeter"] = [
        K(i / n, torso=22 + 5 * _breath(i, n), head=16 + 3 * _breath(i, n), lunge=-3,
          near=_Dir(130 + 35 * math.cos(2 * math.pi * i / n), 0.7),
          far=_Dir(110 - 20 * math.cos(2 * math.pi * i / n), 0.7),
          near_foot=(0, 4), near_toe=20, ease="linear")
        for i in range(n)
    ]
    # The tech slaps the floor ahead of the feet with a free hand; the other
    # arm swings back for balance.
    slap, back = ("far", "near") if tune.get("tech_slap_far") else ("near", "far")
    bow = tune.get("tech_torso", 0.0)
    keys["tech"] = [
        K(0.0, torso=26 + bow, head=6, drop=14, **{back: _Dir(150, 0.7), slap: _At(26, 14)},
          far_foot=(5, 0), near_foot=(-4, 2), near_toe=20),
        K(0.3, torso=40 + bow, head=4, drop=24, lunge=-2, **{back: _Dir(160, 0.75), slap: _At(32, 3)},
          far_foot=(6, 0), near_foot=(-8, 3), near_toe=45, ease="out"),
        K(0.65, torso=22 + bow * 0.6, head=2, drop=12, **{back: _Dir(140, 0.7), slap: _Dir(70, 0.7)},
          far_foot=(3, 0), near_foot=(-4, 1), near_toe=15),
        _rest_key(1.0),
    ]
    keys["run_stop"] = [
        K(0.0, torso=10, head=4, drop=4, lunge=4, near=_Dir(60, 0.7), far=_Dir(120, 0.7),
          far_foot=(12, 0), near_foot=(-10, 3), near_toe=20, far_toe=-14),
        K(0.25, torso=-26, head=-14, drop=14, lunge=-2, near=_Dir(10, 0.8), far=_Dir(30, 0.8),
          far_foot=(26, 0), near_foot=(-16, 4), near_toe=30, far_toe=-30, ease="out"),
        K(0.55, torso=-22, head=-10, drop=12, lunge=-1, near=_Dir(15, 0.8), far=_Dir(35, 0.8),
          far_foot=(24, 0), near_foot=(-14, 3), near_toe=26, far_toe=-26),
        K(0.8, torso=-8, head=-3, drop=5, near=_Dir(50, 0.75), far=_Dir(70, 0.75),
          far_foot=(10, 0), near_foot=(-5, 1), near_toe=8, far_toe=-8),
        _rest_key(1.0),
    ]

    # ---- the generic fallbacks a body without its own carries: a launch is
    # the horizontal one, a meteor the downward one, and prone lies face up.
    keys["launch"] = keys["launch_horizontal"]
    keys["meteor"] = keys["launch_down"]
    keys["prone"] = keys["prone_face_up"]
    lying = keys["prone_face_up"][0]
    keys["knockdown"] = [
        _rest_key(0.0),
        K(0.2, torso=-20, head=-24, lunge=-4, near=_Dir(30, 0.8), far=_Dir(50, 0.8), ease="out"),
        K(0.55, tilt=-50, torso=-10, head=-12, lunge=0, drop=lie * 0.5, near=_Dir(-30, 0.8),
          far=_Dir(-10, 0.8), carried=True, near_foot=(55, 0.85), far_foot=(35, 0.9)),
        K(0.8, tilt=-92, torso=-4, head=-16, lunge=lie_lunge, drop=lie, near=_Dir(10, 0.85),
          far=_Dir(-10, 0.6), carried=True, near_foot=(-30, 0.7), far_foot=(-12, 0.85)),
        replace(lying, at=1.0, ease="smooth"),
    ]
    sit = K(0.35, tilt=-55, torso=40, head=14, lunge=lie_lunge * 0.5, drop=lie * 0.7,
            near=_Dir(70, 0.7), far=_Dir(60, 0.75), carried=True,
            near_foot=(-10, 0.55), far_foot=(5, 0.7))
    kneel = K(0.62, torso=34, head=10, drop=16, near=_Dir(85, 0.6), far=_Dir(95, 0.75),
              near_foot=(-6, 0), far_foot=(4, 0), near_toe=30)
    keys["getup"] = [replace(lying, at=0.0), sit, kneel, _rest_key(1.0)]
    keys["getup_attack"] = [
        replace(lying, at=0.0),
        replace(sit, at=0.3, near=_Dir(150, 0.8)),
        replace(kneel, at=0.55, torso=22, near=_Dir(15, 0.9), ease="out"),
        replace(kneel, at=0.75, torso=12, drop=10, near=_Dir(-5, 0.88), far=_Dir(110, 0.6)),
        _rest_key(1.0),
    ]
    return keys


#: The reaction rows every scientist publishes (frames and timing are in its
#: rows table).
REACTION_ROWS = (
    "hit_high", "hit_mid", "hit_low", "hit_air",
    "launch_up", "launch_horizontal", "launch_down",
    "prone_face_up", "prone_face_down", "run_stop",
)
#: Rows drawn on the floor: each frame's lowest paint is put on the floor
#: the idle stands on (`_plant_rows`).
PLANTED_REACTIONS = frozenset(
    {"hit_high", "hit_mid", "hit_low", "prone_face_up", "prone_face_down", "run_stop", "teeter", "tech"}
)


#: Rows every scientist draws from these keys: the new rows, and a teeter and
#: a floor tech of their own.
REACTION_KEYED_ROWS = (*REACTION_ROWS, "teeter", "tech")
#: The fallbacks Carl had only as aliases of unrelated rows (a launch was his
#: fall, prone was his death) take these keys too.
CARL_REACTION_FALLBACKS = ("launch", "meteor", "knockdown", "prone", "getup", "getup_attack")
_REACTION_LOOPS = frozenset({"prone", "prone_face_up", "prone_face_down", "teeter"})
#: Anatomy changes per body, recorded after review of its sheet.
REACTION_ANATOMY: dict[str, dict[str, float]] = {
    # His near hand holds the telescope, so the free far hand slaps a tech,
    # and face down the glass lies along his side instead of propping him up.
    "carl_stargan": {"tech_slap_far": 1.0, "prone_down_near": 170.0, "prone_down_far": 180.0},
    # Her legs are under a long dress: a leg that left its stance poked out
    # through the skirt, and a crouch only sinks the hem into the floor (the
    # plant lifts it back). Her legs stay near their line, her skirt panels
    # carry the motion (`_noether_reaction_skirt`), and her short arms cannot
    # reach the floor in a tech, so she bows deeper over it instead.
    # Thrown back, she jackknifed into a bow over legs hanging below the hem;
    # the hips lead back instead, and the dress trails forward.
    "noether": {
        "leg_scale": 0.3, "carried_leg_scale": 0.45, "tech_torso": 18.0,
        "launch_horizontal_tilt": -64.0,
    },
}


def _reaction_clips(
    spec: CharacterSpec,
    doc: Mapping[str, object],
    rows: Mapping[str, tuple[int, int]],
    names: Iterable[str],
    *,
    compact: bool,
    tune: Mapping[str, float] | None = None,
) -> dict[str, dict]:
    """The reaction rows ``names``, solved on this scientist's skeleton.
    Noether is authored west and mirrored after, like her other rows."""
    r = _rest(doc, hands_follow_forearms=spec.hands_follow_forearms, natural_arm_pose=spec.natural_arm_pose)
    mirror = SPECS[spec.name].facing == "east" if spec.name in SPECS else False
    tune = {**REACTION_ANATOMY.get(spec.name, {}), **(tune or {})}
    body = _react_body(doc, r, compact=compact, mirror=mirror, tune=tune)
    keyed = _react_keys(tune)
    out = {}
    for name in names:
        frames, duration = rows[name]
        out[name] = _react_clip(body, keyed[name], frames, duration, loop=name in _REACTION_LOOPS)
    return out


def _plant_rows(doc: dict, names: Iterable[str], source_path: Path) -> None:
    """Lower each frame of ``names`` so its lowest paint is on the floor the
    idle stands on: the root, and every IK target with it."""
    from ambition_sprite2d_renderer.core.measure import visible_bbox

    if "frame" not in doc or "bones" not in doc:
        return
    rig = RigDocument(doc, source_path=source_path)
    scale = max(1, int(rig.frame.get("render_scale", 1)))

    def bottom(clip: str, t: float) -> float:
        box = visible_bbox(rig.render_at(clip, t, padding=48))
        return 0.0 if box is None else box[3] / scale

    idle_frames = int(doc["clips"]["idle"]["frames"])
    floor = max(bottom("idle", rig.frame_time("idle", k, idle_frames)) for k in range(idle_frames))
    for name in names:
        clip = doc["clips"].get(name)
        if clip is None:
            continue
        channels = clip["channels"]
        times = [key[0] for key in channels["root_y"]["keys"]]
        if clip["loop"]:
            times = times[:-1]
        lifts = [floor - bottom(name, t) for t in times]
        if clip["loop"]:
            lifts.append(lifts[0])
        for channel, sign in (
            ("root_y", 1.0), ("near_foot_lift", -1.0), ("far_foot_lift", -1.0),
            ("near_hand_y", 1.0), ("far_hand_y", 1.0),
        ):
            for key, lift in zip(channels[channel]["keys"], lifts):
                key[1] = round(key[1] + sign * lift, 4)


def _running_grab(r, rows, *, compact):
    """Plant the front foot as both hands close at frames two and three."""
    return _pose(r, *rows["grab_dash"], compact=compact,
        root_y=[1, 3, 5, 6, 6, 5, 4, 2, 1, 0, 0],
        torso=[-5, -11, -17, -18, -16, -13, -10, -7, -4, -1, 0],
        head=[3, 6, 9, 9, 8, 7, 5, 4, 2, 1, 0],
        near_hand=([20, -9, -46, -47, -42, -33, -21, -10, 2, 13, 17],
                   [-48, -54, -61, -60, -57, -54, -51, -49, -48, -49, -50], [80]*11),
        far_hand=([-20, -33, -43, -45, -42, -35, -30, -24, -19, -15, -13],
                  [-56, -53, -49, -50, -52, -54, -55, -54, -52, -50, -49], [100]*11),
        far_foot=([-11, -21, -26, -26, -25, -23, -20, -16, -13, -11, -10],
                  [4, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0], [r["far_foot_pitch"]]*11),
        near_foot=([14, 19, 23, 23, 21, 16, 12, 9, 9, 10, 10],
                   [0, 0, 0, 1, 3, 5, 4, 2, 0, 0, 0], [r["near_foot_pitch"]]*11))


def _patent_clips(spec: CharacterSpec, doc: Mapping[str, object]) -> dict[str, dict]:
    """Author Patent Clerk's current full-fighter motion surface.

    The canonical vocabulary is intentionally larger than the current art.
    Variants collapse onto representative rows in ``patent_clerk_motion.py``;
    every row declared here, however, is an intentional silhouette rather than
    an accidental neutral fallback.
    """

    clips = _common_clips(spec, doc, compact=True)
    r = _rest(
        doc,
        hands_follow_forearms=spec.hands_follow_forearms,
        natural_arm_pose=spec.natural_arm_pose,
    )
    rows = {name: (frames, duration) for name, frames, duration in spec.rows}

    def add_pose(name: str, *, loop: bool = False, **kwargs) -> None:
        f, d = rows[name]
        clips[name] = _pose(r, f, d, loop=loop, compact=True, **kwargs)

    def clone(name: str, source: str, *, loop: bool | None = None) -> None:
        f, d = rows[name]
        base = deepcopy(clips[source])
        base["frames"] = f
        base["duration_ms"] = d
        if loop is not None:
            base["loop"] = loop
        clips[name] = base

    # ---- Character-concept actions -------------------------------------
    # These remain the visual language used by the fighter-facing coverage map:
    # margin correction = f-tilt, light argument = neutral special, reference
    # frame = side special, accelerating elevator = up special, synchronized
    # clocks = down special, mass/energy conversion = forward smash, and the
    # annus mirabilis sequence = final smash.
    action_specs = {
        "known_result": dict(loop=False, torso=[0,3,6,8,5,2,0], head=[0,-2,-5,-7,-4,-1,0],
            near_hand=([17,5,-8,-23,-28,-16,17],[-50,-55,-62,-66,-65,-58,-50],[80,65,50,25,15,40,80])),
        "application_review": dict(loop=False, torso=[0,2,5,7,4,0], head=[0,1,3,4,2,0],
            near_hand=([17,8,-2,-12,-20,-8],[-50,-54,-59,-62,-61,-52],[80,70,60,45,30,70]),
            far_hand=([-13,-7,0,7,12,-8],[-49,-53,-58,-61,-59,-50],[100,110,120,135,145,105])),
        "margin_correction": dict(loop=False, torso=[0,5,9,12,7,2,0], head=[0,-3,-6,-8,-5,-2,0],
            near_hand=([17,4,-12,-32,-39,-20,17],[-50,-52,-54,-56,-55,-52,-50],[80,65,45,15,5,35,80])),
        "light_argument": dict(loop=False, root_y=[0,-1,-2,-3,-2,-1,0,0], torso=[0,4,8,12,10,5,1,0], head=[0,-3,-6,-9,-8,-4,-1,0],
            near_hand=([17,6,-10,-28,-42,-44,-30,17],[-50,-55,-61,-66,-68,-67,-60,-50],[80,65,45,20,0,-5,25,80]),
            far_hand=([-13,-8,-2,4,7,4,-2,-13],[-49,-47,-45,-44,-44,-45,-47,-49],[100,105,110,118,125,118,108,100])),
        "reference_frame": dict(loop=False, torso=[0,-2,-5,-7,-5,-2,0,0,0], head=[0,2,5,7,5,2,0,0,0],
            near_hand=([17,24,31,38,42,38,30,23,17],[-50,-57,-65,-72,-76,-72,-64,-56,-50],[80,72,60,45,30,45,60,72,80]),
            far_hand=([-13,-20,-27,-34,-39,-35,-27,-20,-13],[-49,-56,-64,-71,-75,-71,-63,-55,-49],[100,108,120,135,150,135,120,108,100])),
        "elevator_thought": dict(loop=False, root_y=[2,0,-4,-9,-14,-10,-5,-1,0], torso=[0,-3,-6,-8,-9,-6,-3,-1,0], head=[0,2,4,6,7,5,3,1,0],
            near_hand=([17,12,5,-2,-7,-4,2,10,17],[-50,-61,-72,-82,-91,-84,-72,-60,-50],[80,60,40,20,5,20,40,60,80]),
            far_hand=([-13,-8,-2,5,10,7,1,-7,-13],[-49,-60,-71,-81,-90,-83,-71,-59,-49],[100,120,140,160,175,160,140,120,100])),
        "synchronize_clocks": dict(loop=False, torso=[0,2,5,7,8,7,5,2,0,0], head=[0,-1,-3,-5,-6,-5,-3,-1,0,0],
            near_hand=([17,9,0,-10,-20,-29,-23,-10,4,17],[-50,-55,-60,-65,-68,-66,-61,-56,-52,-50],[80,70,60,50,35,20,35,50,65,80]),
            far_hand=([-13,-5,4,14,24,31,25,12,0,-13],[-49,-54,-59,-64,-67,-65,-60,-55,-51,-49],[100,110,120,130,145,160,145,130,115,100])),
        "mass_energy_conversion": dict(loop=False, root_y=[0,-1,-2,-3,-4,-3,-2,-1,0,0], torso=[0,3,6,9,12,10,7,3,1,0], head=[0,-2,-4,-6,-8,-7,-5,-2,-1,0],
            near_hand=([17,10,3,-5,-12,-8,0,9,15,17],[-50,-55,-60,-64,-67,-64,-59,-54,-51,-50],[80,70,60,50,40,50,60,70,78,80]),
            far_hand=([-13,-6,1,9,16,12,4,-5,-11,-13],[-49,-54,-59,-63,-66,-63,-58,-53,-50,-49],[100,110,120,130,140,130,120,110,102,100])),
        "annus_mirabilis": dict(loop=False, root_y=[0,-2,-5,-9,-13,-17,-15,-11,-7,-3,-1,0], torso=[0,4,9,14,19,23,20,15,10,5,2,0], head=[0,-3,-6,-9,-12,-15,-13,-9,-6,-3,-1,0],
            near_hand=([17,10,1,-10,-22,-34,-42,-38,-28,-15,2,17],[-50,-59,-69,-79,-88,-94,-96,-90,-79,-67,-56,-50],[80,65,50,35,20,8,0,10,25,45,65,80]),
            far_hand=([-13,-6,3,14,26,38,46,42,32,19,4,-13],[-49,-58,-68,-78,-87,-93,-95,-89,-78,-66,-55,-49],[100,115,130,145,160,172,180,170,155,135,115,100])),
    }
    for name, kwargs in action_specs.items():
        add_pose(name, **kwargs)

    # ---- Stance, locomotion, jumps, falls -------------------------------
    add_pose("idle_look_up", loop=True,
        root_y=[0,-1,-1,0,1,1,0,0], torso=[0,-1,-2,-2,-1,0,0,0],
        head=[0,4,8,11,10,7,3,0])
    add_pose("walk_stop",
        root_y=[1,2,3,2,1,0], torso=[-6,-3,2,4,2,0], head=[4,2,-1,-3,-1,0],
        near_foot=([18,15,12,10,10,10],[2,1,0,0,0,0],[r["near_foot_pitch"]]*6),
        far_foot=([-17,-14,-12,-10,-10,-10],[1,0,0,0,0,0],[r["far_foot_pitch"]]*6))
    add_pose("turnaround",
        root_y=[0,1,2,1,0,0], pelvis=[0,8,18,14,6,0], torso=[0,-9,-18,-14,-6,0],
        head=[0,8,16,13,6,0],
        near_hand=([17,10,2,-2,6,17],[-50,-48,-47,-48,-49,-50],[80]*6),
        far_hand=([-13,-5,2,5,-3,-13],[-49,-48,-47,-47,-48,-49],[100]*6))
    add_pose("stumble",
        root_y=[0,3,7,4,1,0], pelvis=[0,-5,-12,-7,-2,0], torso=[0,-10,-24,-15,-5,0],
        head=[0,8,18,12,4,0],
        near_hand=([17,24,31,26,21,17],[-50,-45,-39,-43,-47,-50],[80]*6),
        far_hand=([-13,-20,-27,-22,-17,-13],[-49,-44,-38,-42,-46,-49],[100]*6))
    add_pose("crouch_start",
        root_y=[0,3,7,10,11], torso=[0,3,7,9,9], head=[0,-2,-4,-5,-5],
        near_hand=([17,14,11,9,9],[-50,-47,-44,-42,-42],[80]*5),
        far_hand=([-13,-11,-9,-8,-8],[-49,-46,-44,-43,-43],[100]*5))
    add_pose("crouch_end",
        root_y=[11,9,6,3,0], torso=[9,8,5,2,0], head=[-5,-4,-3,-1,0],
        near_hand=([9,10,12,15,17],[-42,-44,-46,-48,-50],[80]*5),
        far_hand=([-8,-9,-10,-12,-13],[-43,-44,-46,-48,-49],[100]*5))
    add_pose("land_light",
        root_y=[-2,2,5,3,0], torso=[-2,4,7,4,0], head=[2,-3,-5,-3,0],
        near_hand=([14,11,8,12,17],[-52,-47,-44,-47,-50],[80]*5),
        far_hand=([-11,-8,-5,-8,-13],[-51,-46,-43,-46,-49],[100]*5))
    add_pose("jump_squat",
        root_y=[0,4,9,12,7], torso=[0,4,9,12,5], head=[0,-2,-5,-7,-3],
        near_hand=([17,13,9,6,10],[-50,-47,-44,-42,-46],[80]*5),
        far_hand=([-13,-10,-7,-5,-8],[-49,-46,-43,-41,-45],[100]*5))
    add_pose("double_jump",
        root_y=[-5,-11,-20,-28,-24,-15,-7], pelvis=[0,-12,-25,-38,-24,-10,0],
        torso=[0,5,10,14,9,4,0], head=[0,-3,-6,-8,-5,-2,0],
        near_hand=([17,8,-4,-15,-8,4,17],[-50,-61,-74,-84,-76,-62,-50],[80]*7),
        far_hand=([-13,-4,7,16,9,-2,-13],[-49,-60,-73,-83,-75,-61,-49],[100]*7),
        near_foot=([10,6,1,-4,0,6,10],[1,7,15,21,15,7,1],[r["near_foot_pitch"]]*7),
        far_foot=([-10,-6,-1,4,0,-6,-10],[1,7,15,21,15,7,1],[r["far_foot_pitch"]]*7))
    add_pose("fall_special", loop=True,
        root_y=[-7,-8,-9,-8,-7,-6,-7], pelvis=[0,2,4,2,0,-2,0],
        torso=[5,7,8,7,5,4,5], head=[-3,-4,-5,-4,-3,-2,-3],
        near_hand=([6,5,4,5,6,7,6],[-38,-37,-36,-37,-38,-39,-38],[80]*7),
        far_hand=([-4,-3,-2,-3,-4,-5,-4],[-37,-36,-35,-36,-37,-38,-37],[100]*7))
    add_pose("tumble", loop=True,
        root_y=[-10,-12,-14,-13,-11,-9,-8,-9],
        pelvis=[0,45,90,135,180,225,270,315], torso=[0,-8,-13,-8,0,8,13,8], head=[0,6,10,6,0,-6,-10,-6],
        near_hand=([7,2,-3,-7,-5,0,5,8],[-49,-44,-40,-42,-48,-54,-56,-52],[80]*8),
        far_hand=([-5,0,5,8,6,1,-4,-6],[-48,-43,-39,-41,-47,-53,-55,-51],[100]*8))
    add_pose("roll_back",
        root_y=[5,9,13,16,15,11,7,3],
        pelvis=[0,35,82,132,184,236,286,328], torso=[4,14,27,39,43,34,19,5], head=[-3,-9,-16,-22,-24,-18,-10,-3],
        near_hand=([11,5,-1,-5,-3,2,9,15],[-47,-39,-33,-30,-31,-36,-43,-49],[80]*8),
        far_hand=([-9,-4,1,4,3,-1,-7,-12],[-46,-38,-32,-29,-30,-35,-42,-48],[100]*8),
        near_foot=([9,5,1,-3,-2,2,7,10],[2,10,20,27,25,18,9,2],[r["near_foot_pitch"]]*8),
        far_foot=([-9,-5,-1,3,2,-2,-7,-10],[1,9,18,25,24,17,8,1],[r["far_foot_pitch"]]*8))
    add_pose("spot_dodge",
        root_y=[0,-1,-3,-5,-3,-1,0], torso=[0,7,15,22,15,7,0], head=[0,-5,-10,-14,-10,-5,0],
        near_hand=([17,14,9,4,9,14,17],[-50,-47,-43,-40,-43,-47,-50],[80]*7),
        far_hand=([-13,-10,-5,0,-5,-10,-13],[-49,-46,-42,-39,-42,-46,-49],[100]*7))
    add_pose("air_dodge",
        root_y=[-9,-11,-13,-12,-10,-8,-9], pelvis=[0,-9,-20,-28,-20,-9,0],
        torso=[0,5,11,15,11,5,0], head=[0,-4,-8,-10,-8,-4,0],
        near_hand=([8,3,-2,-5,-2,3,8],[-48,-42,-38,-36,-38,-42,-48],[80]*7),
        far_hand=([-6,-1,4,7,4,-1,-6],[-47,-41,-37,-35,-37,-41,-47],[100]*7),
        near_foot=([5,2,-2,-4,-2,2,5],[5,12,17,19,17,12,5],[r["near_foot_pitch"]]*7),
        far_foot=([-5,-2,2,4,2,-2,-5],[5,12,17,19,17,12,5],[r["far_foot_pitch"]]*7))
    add_pose("platform_drop",
        root_y=[6,10,15,21,27], torso=[8,10,8,4,1], head=[-5,-6,-4,-2,0],
        near_hand=([10,8,7,8,10],[-43,-41,-40,-42,-45],[80]*5),
        far_hand=([-8,-6,-5,-6,-8],[-42,-40,-39,-41,-44],[100]*5))
    clone("footstool_jump", "double_jump", loop=False)
    add_pose("teeter_start",
        root_y=[0,0,1,2,1], torso=[0,-7,-15,-20,-18], head=[0,5,10,14,12],
        near_hand=([17,23,28,31,29],[-50,-45,-41,-39,-40],[80]*5),
        far_hand=([-13,-19,-24,-27,-25],[-49,-44,-40,-38,-39],[100]*5))
    add_pose("teeter", loop=True,
        root_y=[1,2,1,0,1,2,1,0], torso=[-18,-20,-22,-20,-18,-16,-17,-18], head=[12,14,16,14,12,10,11,12],
        near_hand=([29,31,33,31,29,27,28,29],[-40,-39,-38,-39,-40,-41,-41,-40],[80]*8),
        far_hand=([-25,-27,-29,-27,-25,-23,-24,-25],[-39,-38,-37,-38,-39,-40,-40,-39],[100]*8))

    # ---- Shield / parry -------------------------------------------------
    add_pose("shield_raise",
        torso=[0,2,4,6,6], head=[0,-1,-2,-3,-3],
        near_hand=([17,9,1,-9,-15],[-50,-56,-63,-68,-70],[80]*5),
        far_hand=([-13,-10,-8,-7,-7],[-49,-53,-57,-59,-60],[100]*5))
    add_pose("shield_release",
        torso=[6,5,3,1,0], head=[-3,-3,-2,-1,0],
        near_hand=([-15,-9,-1,9,17],[-70,-68,-63,-56,-50],[80]*5),
        far_hand=([-7,-7,-8,-10,-13],[-60,-59,-57,-53,-49],[100]*5))
    add_pose("shield_hit",
        root_y=[0,2,-1,1,0], torso=[6,12,2,8,6], head=[-3,-8,1,-5,-3],
        near_hand=([-15,-20,-11,-17,-15],[-70,-66,-73,-69,-70],[80]*5),
        far_hand=([-7,-11,-4,-9,-7],[-60,-57,-63,-59,-60],[100]*5))

    # ---- Normals / smashes / aerials -----------------------------------
    add_pose("jab",
        torso=[0,3,7,11,5,0], head=[0,-2,-4,-6,-3,0],
        near_hand=([17,5,-14,-32,-7,17],[-50,-51,-52,-52,-51,-50],[80]*6),
        far_hand=([-13,-10,-7,-5,-9,-13],[-49,-47,-46,-46,-47,-49],[100]*6))
    add_pose("dash_attack",
        root_y=[0,-1,-3,-4,-2,0,0], torso=[10,16,22,27,20,12,6], head=[-6,-9,-13,-16,-12,-7,-3],
        near_hand=([8,-4,-19,-36,-40,-15,10],[-48,-49,-50,-51,-50,-49,-48],[80]*7),
        far_hand=([-4,1,8,13,10,2,-5],[-47,-44,-42,-41,-42,-45,-47],[100]*7))
    add_pose("attack_up",
        torso=[0,-2,-6,-10,-12,-8,-3,0], head=[0,2,5,8,10,7,3,0],
        near_hand=([17,10,2,-7,-15,-9,4,17],[-50,-62,-75,-87,-97,-90,-69,-50],[80]*8))
    add_pose("attack_down",
        root_y=[0,2,5,7,6,3,1,0], torso=[0,4,9,14,16,11,5,0], head=[0,-2,-5,-8,-10,-7,-3,0],
        near_hand=([17,7,-5,-18,-30,-24,-7,17],[-50,-47,-43,-39,-35,-38,-44,-50],[80]*8))
    add_pose("smash_charge", loop=True,
        root_y=[4,5,6,5,4,3,4,5], torso=[10,12,14,13,11,9,10,12], head=[-6,-7,-8,-8,-7,-5,-6,-7],
        near_hand=([10,13,16,15,11,8,9,11],[-45,-42,-40,-41,-44,-47,-46,-44],[80]*8),
        far_hand=([-8,-11,-14,-13,-9,-6,-7,-9],[-44,-41,-39,-40,-43,-46,-45,-43],[100]*8))
    add_pose("smash_up",
        root_y=[2,1,-2,-5,-7,-4,-1,0,0], torso=[4,0,-5,-11,-16,-12,-5,0,0], head=[-2,1,5,9,13,10,4,1,0],
        near_hand=([12,7,1,-6,-13,-8,1,10,17],[-49,-61,-75,-90,-101,-93,-76,-60,-50],[80]*9),
        far_hand=([-9,-4,2,8,14,9,1,-7,-13],[-48,-60,-74,-89,-100,-92,-75,-59,-49],[100]*9))
    add_pose("smash_down",
        root_y=[0,3,7,10,12,10,6,2,0], torso=[0,5,10,16,20,16,9,3,0], head=[0,-3,-6,-10,-13,-10,-6,-2,0],
        near_hand=([17,8,-3,-16,-30,-36,-24,-5,17],[-50,-47,-43,-39,-35,-33,-37,-44,-50],[80]*9),
        far_hand=([-13,-5,4,14,24,31,22,5,-13],[-49,-46,-42,-38,-34,-32,-36,-43,-49],[100]*9))
    air_specs = {
        "air_neutral": dict(pelvis=[0,-18,-38,-56,-38,-18,0,0],
            near_hand=([8,-1,-9,-14,-9,-1,8,12],[-61,-69,-75,-77,-74,-67,-60,-58],[80]*8),
            far_hand=([-6,3,11,16,11,3,-6,-10],[-60,-68,-74,-76,-73,-66,-59,-57],[100]*8)),
        "air_forward": dict(torso=[0,4,9,14,10,4,0], head=[0,-2,-5,-8,-6,-2,0],
            near_hand=([17,5,-12,-31,-42,-17,17],[-50,-55,-60,-63,-62,-56,-50],[80]*7)),
        "air_back": dict(torso=[0,-3,-7,-11,-8,-3,0], head=[0,2,5,7,5,2,0],
            far_hand=([-13,-2,12,27,35,9,-13],[-49,-54,-59,-61,-60,-55,-49],[100]*7)),
        "air_up": dict(torso=[0,-2,-6,-10,-8,-3,0], head=[0,2,5,8,6,2,0],
            near_hand=([17,8,-3,-14,-19,-7,17],[-50,-64,-80,-95,-102,-83,-50],[80]*7)),
        "air_down": dict(torso=[0,3,7,11,8,3,0], head=[0,-2,-5,-8,-6,-2,0],
            near_hand=([17,8,-3,-14,-20,-7,17],[-50,-45,-39,-32,-27,-37,-50],[80]*7)),
    }
    for name, kwargs in air_specs.items():
        add_pose(name, root_y=[-9,-11,-13,-12,-10,-8,-9,-9], **kwargs)
    add_pose("air_land",
        root_y=[-2,3,6,4,1,0], torso=[-3,5,9,6,2,0], head=[2,-3,-6,-4,-1,0])

    # ---- Grabs / throws / grabbed reactions ----------------------------
    add_pose("grab",
        torso=[0,4,9,13,9,3,0], head=[0,-2,-4,-6,-4,-1,0],
        near_hand=([17,8,-6,-22,-31,-12,17],[-50,-54,-57,-58,-57,-53,-50],[80]*7),
        far_hand=([-13,-5,5,16,22,6,-13],[-49,-53,-56,-57,-56,-52,-49],[100]*7))
    clips["grab_dash"] = _running_grab(r, rows, compact=True)
    add_pose("grab_hold", loop=True,
        torso=[7,8,9,8,7,6,7,8], head=[-3,-4,-5,-4,-3,-2,-3,-4],
        near_hand=([-18,-19,-20,-19,-18,-17,-18,-19],[-57,-58,-59,-58,-57,-56,-57,-58],[80]*8),
        far_hand=([12,13,14,13,12,11,12,13],[-56,-57,-58,-57,-56,-55,-56,-57],[100]*8))
    add_pose("pummel",
        torso=[7,10,14,9,7], head=[-3,-5,-7,-4,-3],
        near_hand=([-18,-10,-27,-12,-18],[-57,-55,-58,-56,-57],[80]*5))
    add_pose("grab_release",
        torso=[7,5,3,1,0], head=[-3,-2,-1,0,0],
        near_hand=([-18,-9,0,9,17],[-57,-55,-53,-51,-50],[80]*5),
        far_hand=([12,5,-2,-8,-13],[-56,-54,-52,-50,-49],[100]*5))
    throw_specs = {
        "throw_forward": dict(torso=[0,4,10,17,20,12,5,0], head=[0,-2,-5,-9,-11,-7,-3,0],
            near_hand=([-18,-25,-33,-42,-48,-31,-7,17],[-57,-58,-59,-58,-56,-54,-52,-50],[80]*8)),
        "throw_back": dict(pelvis=[0,8,18,28,22,12,4,0], torso=[0,-5,-11,-17,-14,-8,-3,0], head=[0,3,7,10,8,4,2,0],
            far_hand=([12,20,29,38,44,28,5,-13],[-56,-57,-58,-57,-55,-53,-51,-49],[100]*8)),
        "throw_up": dict(root_y=[0,-1,-3,-5,-4,-2,0,0], torso=[0,-3,-8,-13,-15,-9,-3,0], head=[0,2,5,8,10,6,2,0],
            near_hand=([-18,-12,-5,2,7,1,-7,17],[-57,-68,-80,-92,-99,-88,-70,-50],[80]*8)),
        "throw_down": dict(root_y=[0,2,5,8,9,6,2,0], torso=[0,4,9,15,18,12,5,0], head=[0,-2,-5,-9,-11,-7,-3,0],
            near_hand=([-18,-21,-24,-27,-30,-20,-4,17],[-57,-50,-43,-36,-31,-36,-43,-50],[80]*8)),
    }
    for name, kwargs in throw_specs.items():
        add_pose(name, **kwargs)
    add_pose("grabbed", loop=True,
        root_y=[0,1,0,-1,0,1,0,0], torso=[-5,-6,-7,-6,-5,-4,-5,-6], head=[5,6,7,6,5,4,5,6],
        near_hand=([5,4,3,4,5,6,5,4],[-45,-44,-43,-44,-45,-46,-45,-44],[80]*8),
        far_hand=([-3,-2,-1,-2,-3,-4,-3,-2],[-44,-43,-42,-43,-44,-45,-44,-43],[100]*8))
    add_pose("grabbed_pummel",
        root_y=[0,2,-1,1,0], torso=[-5,-13,4,-8,-5], head=[5,12,-3,9,5])
    add_pose("grab_escape",
        root_y=[0,-1,-2,-1,0,0,0], torso=[-5,-9,-13,-8,-3,0,0], head=[5,8,11,7,3,0,0],
        near_hand=([5,-3,-11,-4,5,12,17],[-45,-52,-60,-54,-49,-47,-50],[80]*7),
        far_hand=([-3,5,13,6,-3,-10,-13],[-44,-51,-59,-53,-48,-46,-49],[100]*7))

    # ---- Damage, knockdown, get-up, tech -------------------------------
    add_pose("launch",
        root_y=[0,-6,-14,-24,-33,-41,-47], pelvis=[0,-12,-28,-48,-68,-86,-102],
        torso=[0,-5,-10,-15,-20,-24,-27], head=[0,4,8,12,16,19,21],
        near_hand=([17,21,26,31,35,38,40],[-50,-45,-39,-32,-24,-17,-12],[80]*7),
        far_hand=([-13,-17,-22,-27,-31,-34,-36],[-49,-44,-38,-31,-23,-16,-11],[100]*7))
    add_pose("meteor",
        root_y=[-8,-3,5,15,27,38,48], pelvis=[0,10,25,43,62,80,95],
        torso=[0,5,10,15,20,24,27], head=[0,-4,-8,-12,-16,-19,-21])
    add_pose("impact",
        root_y=[0,3,-2,1,0], torso=[0,-20,12,-7,0], head=[0,15,-9,5,0],
        near_hand=([17,25,10,20,17],[-50,-42,-57,-47,-50],[80]*5),
        far_hand=([-13,-5,-22,-10,-13],[-49,-41,-56,-46,-49],[100]*5))
    add_pose("splat", loop=True,
        root_y=[1,2,3,2,1,0,1,2], torso=[-24,-26,-28,-26,-24,-22,-23,-25], head=[16,18,20,18,16,14,15,17],
        near_hand=([24,25,26,25,24,23,24,25],[-44,-43,-42,-43,-44,-45,-44,-43],[80]*8),
        far_hand=([-20,-21,-22,-21,-20,-19,-20,-21],[-43,-42,-41,-42,-43,-44,-43,-42],[100]*8))
    add_pose("ground_bounce",
        root_y=[-10,-4,7,15,9,3,0], pelvis=[70,82,94,92,88,86,86], torso=[0,6,12,10,6,3,0], head=[0,-5,-10,-8,-5,-2,0])
    add_pose("knockdown",
        root_y=[0,4,9,14,18,20], pelvis=[0,18,40,62,78,86], torso=[0,-5,-10,-12,-9,-4], head=[0,4,8,10,7,3])
    add_pose("prone", loop=True,
        root_y=[20,21,20,19,20,21,20,19], pelvis=[86,86,87,86,86,85,86,86], torso=[-4,-5,-4,-3,-4,-5,-4,-3], head=[3,4,3,2,3,4,3,2])
    add_pose("prone_damage",
        root_y=[20,23,18,22,20], pelvis=[86,92,80,90,86], torso=[-4,-12,6,-10,-4], head=[3,10,-5,8,3])
    add_pose("getup",
        root_y=[20,18,14,10,6,3,1,0], pelvis=[86,75,60,45,30,18,8,0], torso=[-4,-2,2,5,6,4,2,0], head=[3,2,0,-2,-3,-2,-1,0])
    add_pose("getup_attack",
        root_y=[20,18,14,10,7,4,2,0], pelvis=[86,74,58,42,28,16,7,0], torso=[-4,0,6,12,15,10,4,0], head=[3,1,-2,-5,-7,-5,-2,0],
        near_hand=([8,-2,-14,-28,-39,-24,-3,17],[-42,-45,-48,-50,-49,-47,-48,-50],[80]*8))
    clone("getup_roll", "roll", loop=False)
    add_pose("tech",
        root_y=[8,5,2,0,0,0], pelvis=[18,12,6,2,0,0], torso=[7,5,3,1,0,0], head=[-4,-3,-2,-1,0,0])
    clone("tech_roll", "roll", loop=False)
    add_pose("wall_tech",
        root_y=[-4,-2,0,1,0,0], torso=[-20,-14,-8,-3,0,0], head=[14,10,6,2,0,0],
        near_hand=([-30,-24,-16,-7,3,17],[-76,-70,-63,-57,-53,-50],[80]*6))
    add_pose("wall_tech_jump",
        root_y=[0,-5,-13,-22,-27,-18,-8], torso=[-16,-10,-2,7,12,7,1], head=[11,7,2,-5,-8,-5,-1],
        near_hand=([-28,-20,-10,0,8,13,17],[-74,-70,-64,-59,-55,-52,-50],[80]*7))
    add_pose("ceiling_tech",
        root_y=[-22,-18,-12,-7,-3,0], pelvis=[180,155,115,70,30,0], torso=[0,-4,-6,-4,-2,0], head=[0,3,5,3,1,0])
    clone("shield_break_launch", "launch", loop=False)
    add_pose("shield_break_fall", loop=True,
        root_y=[-12,-11,-10,-9,-10,-11,-12], pelvis=[20,35,50,65,80,95,110], torso=[3,5,7,5,3,1,3], head=[-2,-4,-6,-4,-2,0,-2])
    add_pose("shield_break_collapse",
        root_y=[0,5,11,17,20,20,20,20], pelvis=[0,14,32,55,75,86,88,88], torso=[0,-4,-8,-12,-10,-6,-4,-4], head=[0,3,6,9,7,4,3,3])
    clone("shield_break_recover", "getup", loop=False)
    add_pose("dizzy", loop=True,
        root_y=[0,1,2,1,0,-1,0,1,2,1], torso=[0,3,5,3,0,-3,-5,-3,0,3], head=[-8,-14,-17,-13,-6,3,10,13,7,-2],
        near_hand=([10,11,12,11,10,9,8,9,10,11],[-45,-44,-43,-44,-45,-46,-47,-46,-45,-44],[80]*10),
        far_hand=([-8,-9,-10,-9,-8,-7,-6,-7,-8,-9],[-44,-43,-42,-43,-44,-45,-46,-45,-44,-43],[100]*10))
    add_pose("sleep_start",
        root_y=[0,4,9,14,18,20,20], pelvis=[0,14,30,48,65,78,86], torso=[0,-3,-6,-9,-8,-5,-4], head=[0,3,6,8,7,4,3])
    clone("sleep", "prone", loop=True)
    clone("wake", "getup", loop=False)
    add_pose("bury_start",
        root_y=[0,5,11,18,25,31,35], torso=[0,2,5,7,8,6,4], head=[0,-1,-3,-5,-6,-4,-2],
        near_hand=([17,12,6,1,-3,0,5],[-50,-55,-60,-65,-69,-65,-60],[80]*7),
        far_hand=([-13,-8,-2,3,7,4,-1],[-49,-54,-59,-64,-68,-64,-59],[100]*7))
    add_pose("buried", loop=True,
        root_y=[35,36,35,34,35,36,35,34], torso=[4,5,6,5,4,3,4,5], head=[-2,-3,-4,-3,-2,-1,-2,-3])
    add_pose("bury_escape",
        root_y=[35,31,26,20,13,7,2,0], torso=[4,6,9,12,9,5,2,0], head=[-2,-4,-6,-8,-6,-3,-1,0],
        near_hand=([5,-1,-8,-14,-9,0,10,17],[-60,-66,-72,-77,-72,-64,-56,-50],[80]*8),
        far_hand=([-1,5,12,18,13,4,-6,-13],[-59,-65,-71,-76,-71,-63,-55,-49],[100]*8))

    # ---- Ledge ----------------------------------------------------------
    add_pose("ledge_catch",
        root_y=[2,-1,-4,-5,-4], torso=[0,-5,-9,-10,-9], head=[0,3,6,7,6],
        near_hand=([-10,-20,-28,-31,-30],[-63,-70,-77,-80,-78],[80]*5),
        far_hand=([-5,-13,-20,-24,-23],[-57,-61,-65,-67,-65],[100]*5))
    add_pose("ledge_getup",
        root_y=[-5,-3,0,3,5,3,1], torso=[-9,-5,0,6,9,5,1], head=[6,3,0,-4,-6,-3,-1],
        near_hand=([-30,-24,-16,-7,2,10,17],[-78,-73,-67,-61,-56,-53,-50],[80]*7),
        far_hand=([-23,-18,-12,-5,2,-6,-13],[-65,-62,-59,-55,-52,-50,-49],[100]*7))
    add_pose("ledge_attack",
        root_y=[-4,-2,1,4,5,3,1,0], torso=[-8,-3,4,11,15,10,4,0], head=[5,2,-2,-6,-8,-5,-2,0],
        near_hand=([-29,-20,-8,-22,-40,-25,-4,17],[-76,-69,-61,-55,-53,-54,-48,-50],[80]*8))
    clone("ledge_roll", "roll", loop=False)
    add_pose("ledge_jump",
        root_y=[-4,-9,-17,-26,-31,-23,-12], torso=[-8,-3,4,10,13,8,2], head=[5,2,-3,-7,-9,-5,-1],
        near_hand=([-29,-22,-14,-6,1,8,14],[-76,-71,-66,-61,-57,-54,-51],[80]*7),
        far_hand=([-23,-17,-10,-3,4,-3,-10],[-64,-61,-58,-55,-52,-50,-49],[100]*7))
    add_pose("ledge_drop",
        root_y=[-4,0,5,11,18], torso=[-9,-7,-4,-2,0], head=[6,5,3,1,0],
        near_hand=([-30,-24,-16,-3,10],[-78,-72,-65,-57,-50],[80]*5),
        far_hand=([-23,-19,-13,-8,-13],[-65,-62,-58,-54,-49],[100]*5))

    # ---- Generic dynamic-item body poses --------------------------------
    # No prop is baked into these frames: held items are separate runtime art.
    add_pose("item_hold", loop=True,
        torso=[0,1,2,1,0,-1,0,1], head=[0,-1,-2,-1,0,1,0,-1],
        near_hand=([-6,-7,-8,-7,-6,-5,-6,-7],[-55,-56,-57,-56,-55,-54,-55,-56],[80]*8),
        far_hand=([-2,-3,-4,-3,-2,-1,-2,-3],[-54,-55,-56,-55,-54,-53,-54,-55],[100]*8))
    add_pose("item_hold_crouch", loop=True,
        root_y=[11,12,13,12,11,10,11,12], torso=[8,9,10,9,8,7,8,9], head=[-5,-6,-7,-6,-5,-4,-5,-6],
        near_hand=([-5,-6,-7,-6,-5,-4,-5,-6],[-47,-48,-49,-48,-47,-46,-47,-48],[80]*8),
        far_hand=([-1,-2,-3,-2,-1,0,-1,-2],[-46,-47,-48,-47,-46,-45,-46,-47],[100]*8))
    add_pose("item_pickup",
        root_y=[0,4,9,12,8,3,0], torso=[0,6,13,17,11,4,0], head=[0,-3,-7,-9,-6,-2,0],
        near_hand=([17,10,2,-5,-1,8,17],[-50,-43,-36,-31,-36,-44,-50],[80]*7))
    add_pose("item_heavy_pickup",
        root_y=[0,5,11,15,12,7,2,0], torso=[0,8,16,21,17,10,4,0], head=[0,-4,-8,-11,-9,-5,-2,0],
        near_hand=([17,10,2,-5,-9,-3,7,17],[-50,-44,-38,-34,-32,-36,-43,-50],[80]*8),
        far_hand=([-13,-6,2,9,13,7,-3,-13],[-49,-43,-37,-33,-31,-35,-42,-49],[100]*8))
    add_pose("item_heavy_carry", loop=True,
        root_y=[2,3,4,3,2,1,2,3], torso=[8,10,11,10,8,7,8,9], head=[-5,-6,-7,-6,-5,-4,-5,-6],
        near_hand=([-8,-9,-10,-9,-8,-7,-8,-9],[-57,-58,-59,-58,-57,-56,-57,-58],[80]*8),
        far_hand=([3,4,5,4,3,2,3,4],[-56,-57,-58,-57,-56,-55,-56,-57],[100]*8))
    add_pose("item_throw",
        torso=[0,4,10,16,19,12,5], head=[0,-2,-5,-8,-10,-6,-2],
        near_hand=([-6,-15,-27,-40,-49,-26,7],[-55,-56,-57,-56,-53,-51,-50],[80]*7),
        far_hand=([-2,2,7,11,12,5,-5],[-54,-52,-50,-49,-49,-51,-53],[100]*7))
    add_pose("item_drop",
        torso=[0,3,6,3,0], head=[0,-2,-4,-2,0],
        near_hand=([-6,-4,-1,4,17],[-55,-50,-44,-39,-50],[80]*5))
    add_pose("item_swing",
        torso=[0,4,9,14,10,4,0], head=[0,-2,-5,-8,-6,-2,0],
        near_hand=([-6,-14,-26,-39,-43,-23,-6],[-55,-58,-59,-57,-52,-50,-55],[80]*7))

    # ---- Entrance / results --------------------------------------------
    add_pose("entrance",
        root_y=[24,18,12,7,3,1,0,0,0,0], torso=[8,6,4,2,1,0,0,0,0,0], head=[-5,-4,-3,-2,-1,0,0,0,0,0],
        near_hand=([7,8,10,12,14,16,17,17,17,17],[-42,-44,-46,-48,-49,-50,-50,-50,-50,-50],[80]*10),
        far_hand=([-5,-6,-8,-10,-11,-12,-13,-13,-13,-13],[-41,-43,-45,-47,-48,-49,-49,-49,-49,-49],[100]*10))
    add_pose("victory_hold", loop=True,
        root_y=[0,-1,-1,0,1,1,0,0], torso=[-4,-5,-6,-5,-4,-3,-4,-5], head=[6,7,8,7,6,5,6,7],
        near_hand=([-12,-13,-14,-13,-12,-11,-12,-13],[-78,-79,-80,-79,-78,-77,-78,-79],[80]*8),
        far_hand=([8,9,10,9,8,7,8,9],[-70,-71,-72,-71,-70,-69,-70,-71],[100]*8))
    add_pose("loss", loop=True,
        root_y=[2,3,4,3,2,1,2,3], torso=[12,14,16,14,12,10,11,13], head=[-9,-10,-11,-10,-9,-8,-9,-10],
        near_hand=([9,8,7,8,9,10,9,8],[-40,-39,-38,-39,-40,-41,-40,-39],[80]*8),
        far_hand=([-7,-6,-5,-6,-7,-8,-7,-6],[-39,-38,-37,-38,-39,-40,-39,-38],[100]*8))

    # The reaction rows, and a teeter and a floor tech of his own: the old
    # teeter leaned back from the edge, and the old tech was a getup's end.
    clips.update(_reaction_clips(spec, doc, rows, REACTION_KEYED_ROWS, compact=True))

    # Rows that are intentional present-day aliases rather than separate art.
    # This keeps the sheet compact while the coverage map can still distinguish
    # categories such as trip vs knockdown or heavy vs light item grip.
    intentional_aliases = {
        # No unique row needed: coverage maps these categories directly to the
        # named source row in patent_clerk_motion.py.
    }
    del intentional_aliases

    missing = set(rows) - set(clips)
    extra = set(clips) - set(rows)
    if missing or extra:
        raise ValueError(
            f"Patent Clerk motion authoring mismatch: missing={sorted(missing)}, "
            f"extra={sorted(extra)}"
        )
    return clips


_NOETHER_SIGNATURE_FROM_PATENT = {
    "known_result": "invariant_parry",
    "application_review": "symmetry_proof",
    "margin_correction": "generator_strike",
    "light_argument": "conservation_law",
    "reference_frame": "symmetry_shift",
    "elevator_thought": "ethereal_lift",
    "synchronize_clocks": "invariant_field",
    "mass_energy_conversion": "symmetry_break",
    "annus_mirabilis": "noether_theorem",
}
_NOETHER_SIGNATURE_TO_PATENT = {
    value: key for key, value in _NOETHER_SIGNATURE_FROM_PATENT.items()
}


def _negate_channel_spec(channel: dict) -> None:
    if "const" in channel:
        channel["const"] = -float(channel["const"])
    if isinstance(channel.get("keys"), list):
        for key in channel["keys"]:
            if isinstance(key, list) and len(key) >= 2 and isinstance(key[1], (int, float)):
                key[1] = -float(key[1])
    if "expr" in channel:
        channel["expr"] = f"-({channel['expr']})"


def _mirror_noether_pose_channels(clips: Mapping[str, dict]) -> dict[str, dict]:
    """Mirror west-authored scientist choreography for Noether's east view.

    Near/far remain depth identities; only screen-x targets and signed body
    rotations are mirrored. Hand pitch follows forearms, so no world-pitch
    compensation is required here.
    """

    out = deepcopy(dict(clips))
    for clip in out.values():
        channels = clip.get("channels") or {}
        for name in (
            "root_x",
            "near_hand_x",
            "far_hand_x",
            "near_foot_x",
            "far_foot_x",
            "pelvis",
            "torso",
            "head",
        ):
            spec = channels.get(name)
            if isinstance(spec, dict):
                _negate_channel_spec(spec)
    return out


def _add_noether_skirt_motion(clips: Mapping[str, dict]) -> dict[str, dict]:
    """Add restrained three-panel secondary motion to Noether's paper-doll dress."""

    out = deepcopy(dict(clips))
    looping_sway = {
        "idle": (1.4, -0.8, -1.2),
        "idle_look_up": (1.0, -0.5, -0.8),
        "walk": (4.5, -1.6, -4.0),
        "run": (7.0, -2.4, -6.0),
        "crouch_walk": (3.5, -1.2, -3.0),
        "teeter": (2.0, -0.8, -1.7),
        "swim": (5.0, -1.5, -4.5),
        "climb": (3.0, -1.0, -2.7),
        "victory_hold": (1.6, -0.7, -1.3),
        "loss": (1.0, -0.4, -0.8),
        "talk": (1.2, -0.5, -1.0),
        "taunt": (2.2, -0.8, -1.9),
    }
    flare_rows = {
        "crouch_start", "crouch", "crouch_end", "jump_squat", "jump",
        "double_jump", "fall", "fall_special", "land_light", "land_hard",
        "dash_attack", "grab_dash", "attack_up", "attack_down", "generator_strike",
        "smash_charge", "symmetry_break", "smash_up", "smash_down",
        "air_neutral", "air_forward", "air_back", "air_up", "air_down",
        "conservation_law", "symmetry_shift", "ethereal_lift", "invariant_field",
        "noether_theorem", "getup", "getup_attack", "getup_roll", "tech_roll",
        "ledge_getup", "ledge_attack", "ledge_roll", "ledge_jump",
        "item_pickup", "item_heavy_pickup", "item_throw", "item_swing",
        "entrance", "celebrate",
    }
    locked_rows = {
        "roll", "roll_back", "spot_dodge", "tumble", "prone", "sleep",
        "buried", "knockdown", "ground_bounce", "splat", "wall_grab",
        "ledge_grab",
    }
    for name, clip in out.items():
        channels = clip.setdefault("channels", {})
        if name in looping_sway:
            near, center, far = looping_sway[name]
            channels["near_skirt"] = expr(f"{near}*sin(tau*t)")
            channels["center_skirt"] = expr(f"{center}*sin(tau*t)")
            channels["far_skirt"] = expr(f"{far}*sin(tau*t)")
        elif name in flare_rows:
            channels["near_skirt"] = expr("6.0*sin(pi*t)")
            channels["center_skirt"] = expr("-1.8*sin(pi*t)")
            channels["far_skirt"] = expr("-5.0*sin(pi*t)")
        elif name in locked_rows:
            # Whole-body rotation already carries the dress. Avoid extra panel
            # flutter in poses where seams would otherwise separate visibly.
            channels["near_skirt"] = const(0.0)
            channels["center_skirt"] = const(0.0)
            channels["far_skirt"] = const(0.0)
        else:
            channels["near_skirt"] = expr("2.5*sin(pi*t)")
            channels["center_skirt"] = expr("-0.8*sin(pi*t)")
            channels["far_skirt"] = expr("-2.1*sin(pi*t)")
    return out


#: Her skirt panels on the reaction rows: (near, center, far) degrees at the
#: peak, in her east-facing frame (negative swings a hem forward). A hit or a
#: brake throws the hem forward with the body's momentum, a low hit kicks it
#: back, a launch trails it, and on the floor it lies still.
_NOETHER_REACTION_SKIRT: dict[str, tuple[float, float, float]] = {
    "hit_high": (-7.0, -2.0, -5.0),
    "hit_mid": (-9.0, -3.0, -7.0),
    "hit_low": (14.0, 3.0, 9.0),
    "hit_air": (-10.0, -2.0, 6.0),
    "launch_up": (8.0, 2.0, -6.0),
    "launch_horizontal": (-14.0, -4.0, -10.0),
    "launch_down": (12.0, 1.0, -12.0),
    "run_stop": (-16.0, -4.0, -12.0),
    "teeter": (-6.0, -2.0, -4.0),
    "tech": (8.0, 2.0, 6.0),
    "prone_face_up": (0.0, 0.0, 0.0),
    "prone_face_down": (0.0, 0.0, 0.0),
}


def _noether_reaction_skirt(clips: Mapping[str, dict]) -> dict[str, dict]:
    """Key the skirt of the reaction rows: out by the impact, held after."""
    out = deepcopy(dict(clips))
    for name, peaks in _NOETHER_REACTION_SKIRT.items():
        clip = out.get(name)
        if clip is None:
            continue
        frames = int(clip["frames"])
        loop = bool(clip["loop"])
        if name == "teeter":
            profile = [math.sin(2.0 * math.pi * i / frames) for i in range(frames)]
        elif name == "tech":
            profile = [1.0 - i / max(1, frames - 1) for i in range(frames)]
        elif loop:
            profile = [0.0] * frames
        else:
            # Rest, the impact at a quarter, then most of it held.
            profile = [min(1.0, 4.0 * i / (frames - 1)) if i < (frames - 1) / 4 else
                       1.0 - 0.3 * (i / (frames - 1) - 0.25) / 0.75 for i in range(frames)]
        for part, peak in zip(("near_skirt", "center_skirt", "far_skirt"), peaks):
            clip["channels"][part] = keys([peak * p for p in profile], loop=loop, ease="linear")
    return out


def _noether_strike_clips(r: Mapping[str, float], rows: Mapping[str, tuple[int, int]]) -> dict[str, dict]:
    """Emmy's Smash strikes, authored WEST like the clerk's and mirrored after.

    She fights with open hands, so the reach and the lean are the whole read:
    each strike drives the palm (or both) along its line with the torso and
    the stance behind it, and is out on the frames that overlap the move's
    Active window in ``emmy_noether.ron`` (frame ``k`` shows for progress
    ``[k/f, (k+1)/f)``; each row's comment names them). The clerk's poses she
    borrowed moved one forearm a little and peaked after the hit.
    """
    nf, ff = r["near_foot_pitch"], r["far_foot_pitch"]

    def reach(xs: Sequence[float]) -> list[float]:
        return [max(0.0, min(80.0, 80.0 * (x + 40.0) / 57.0)) for x in xs]

    def feet(n: int, front: Sequence[float], back: Sequence[float],
             front_lift: Sequence[float] | None = None, back_lift: Sequence[float] | None = None) -> dict:
        return dict(
            far_foot=(front, front_lift or [0.0] * n, [ff] * n),
            near_foot=(back, back_lift or [0.0] * n, [nf] * n),
        )

    ground: dict[str, dict] = {
        # live 1-3: a palm driven straight out.
        "jab": dict(torso=[0, 9, 12, 10, 4, 0], head=[0, -4, -6, -5, -2, 0], root_y=[0, 1, 1, 1, 0, 0],
            near_hand=([17, -30, -38, -36, -10, 17], [-50, -56, -57, -56, -52, -50]),
            **feet(6, [-10, -14, -15, -14, -12, -10], [10, 12, 13, 12, 11, 10])),
        # live 1-3: both hands sweep the generator across in front of her.
        "generator_strike": dict(torso=[-5, 6, 14, 15, 9, 3, 0], head=[3, -3, -7, -7, -4, -1, 0],
            root_y=[0, 1, 2, 2, 1, 0, 0],
            near_hand=([24, -14, -40, -44, -30, -4, 17], [-60, -62, -58, -56, -54, -51, -50]),
            far_hand=([-13, -4, -26, -30, -20, -10, -13], [-49, -54, -56, -55, -52, -50, -49]),
            **feet(7, [-10, -16, -20, -20, -17, -13, -10], [10, 13, 16, 16, 14, 12, 10])),
        # live 1-4: up on her toes, the palm driven overhead.
        "attack_up": dict(root_y=[2, -1, -3, -4, -3, -1, 0, 0], torso=[4, -4, -9, -11, -9, -5, -1, 0],
            head=[-2, 4, 8, 10, 8, 4, 1, 0],
            near_hand=([10, -4, -10, -8, -4, 4, 12, 17], [-46, -80, -98, -102, -96, -78, -60, -50]),
            far_hand=([-13, -14, -16, -15, -14, -13, -13, -13], [-49, -62, -72, -74, -70, -60, -52, -49])),
        # live 1-4: down low, the palm swept along the floor.
        "attack_down": dict(root_y=[0, 5, 9, 10, 9, 5, 1, 0], torso=[0, 14, 22, 24, 20, 12, 4, 0],
            head=[0, -6, -10, -11, -9, -5, -2, 0],
            near_hand=([17, -12, -34, -42, -36, -18, 4, 17], [-50, -30, -14, -10, -12, -28, -42, -50]),
            far_hand=([-13, -6, 2, 4, 2, -4, -10, -13], [-49, -42, -38, -36, -38, -42, -46, -49]),
            **feet(8, [-10, -16, -20, -20, -19, -15, -12, -10], [10, 14, 17, 17, 16, 13, 11, 10])),
        # live 3-4: drawn in to the chest, then both palms thrown open.
        "symmetry_break": dict(torso=[0, -5, -6, 12, 20, 16, 10, 4, 1, 0], head=[0, 3, 3, -6, -10, -8, -5, -2, 0, 0],
            root_y=[0, 1, 2, 4, 4, 3, 2, 1, 0, 0],
            near_hand=([17, 16, 6, -30, -50, -44, -30, -12, 4, 17], [-50, -54, -58, -62, -64, -62, -58, -54, -51, -50]),
            far_hand=([-13, -6, -8, -26, -42, -36, -24, -12, -10, -13], [-49, -52, -55, -62, -66, -64, -58, -54, -51, -49]),
            **feet(10, [-10, -8, -7, -22, -24, -22, -18, -14, -11, -10], [10, 12, 13, 18, 20, 18, 15, 12, 11, 10])),
        # live 2-4: crouched, then both palms driven up.
        "smash_up": dict(root_y=[2, 6, -3, -5, -4, -2, 0, 1, 0], torso=[4, 9, -8, -12, -10, -6, -3, -1, 0],
            head=[-2, -4, 8, 12, 10, 6, 2, 0, 0],
            near_hand=([10, 14, -6, -10, -8, -2, 6, 12, 17], [-46, -40, -98, -108, -104, -90, -70, -56, -50]),
            far_hand=([-13, -10, -18, -20, -18, -15, -13, -13, -13], [-49, -44, -94, -104, -100, -84, -64, -52, -49])),
        # live 2-4: both palms pushed down and out to either side.
        "smash_down": dict(root_y=[0, 4, 9, 10, 9, 6, 3, 1, 0], torso=[0, 8, 18, 20, 16, 10, 4, 1, 0],
            head=[0, -3, -8, -9, -7, -4, -2, 0, 0],
            near_hand=([17, 10, -34, -38, -34, -20, 0, 12, 17], [-50, -44, -16, -12, -14, -26, -40, -48, -50]),
            far_hand=([-13, -6, 28, 32, 28, 16, 0, -10, -13], [-49, -44, -16, -12, -14, -26, -40, -47, -49]),
            **feet(9, [-10, -14, -18, -18, -17, -14, -12, -11, -10], [10, 13, 16, 16, 15, 13, 11, 10, 10])),
        # live 0-2: a running lunge, palm first.
        "dash_attack": dict(torso=[6, 16, 18, 12, 6, 2, 0], head=[-3, -8, -9, -6, -3, -1, 0],
            root_y=[1, 3, 3, 2, 1, 0, 0],
            near_hand=([10, -40, -46, -36, -18, 0, 17], [-54, -56, -58, -56, -53, -51, -50]),
            far_hand=([-13, 6, 10, 6, 0, -8, -13], [-49, -47, -46, -47, -48, -49, -49]),
            **feet(7, [-14, -24, -26, -22, -16, -12, -10], [12, 20, 22, 18, 14, 12, 10])),
    }
    air = dict(root_y=[-8, -10, -12, -10, -8, -6, -7, -8], torso=[-3, -5, -6, -4, -1, 1, 0, -2],
               head=[2, 4, 5, 3, 1, -1, 0, 1])
    aerials: dict[str, dict] = {
        # live 1-3: both arms flung out as she turns.
        "air_neutral": dict(pelvis=[0, 10, 16, 12, 6, 2, 0, 0],
            near_hand=([17, -30, -36, -28, -8, 6, 14, 17], [-50, -60, -58, -54, -50, -50, -50, -50]),
            far_hand=([-13, 26, 32, 26, 8, -4, -10, -13], [-49, -60, -58, -54, -50, -49, -49, -49])),
        # live 1-3: a palm whipped forward from over her shoulder.
        "air_forward": dict(torso=[-5, 5, 12, 13, 7, 2, 0],
            near_hand=([22, -10, -40, -44, -28, -4, 17], [-60, -62, -58, -56, -54, -51, -50]),
            far_hand=([-13, -2, 4, 6, 2, -8, -13], [-49, -48, -47, -47, -48, -49, -49])),
        # live 1-3: she turns her shoulders and strikes out behind.
        "air_back": dict(torso=[4, -6, -13, -14, -8, -3, 0], head=[-2, 3, 6, 6, 4, 1, 0],
            near_hand=([-10, 18, 38, 42, 30, 22, 17], [-56, -58, -58, -56, -54, -51, -50]),
            far_hand=([-13, -22, -28, -28, -22, -16, -13], [-49, -52, -54, -54, -52, -50, -49])),
        # live 1-3: both palms straight up.
        "air_up": dict(torso=[2, -7, -11, -11, -7, -3, 0], head=[-1, 5, 9, 9, 5, 2, 0],
            near_hand=([12, 2, -10, -8, 0, 8, 17], [-52, -76, -102, -100, -88, -66, -50]),
            far_hand=([-13, -13, -16, -15, -14, -13, -13], [-49, -62, -82, -80, -70, -56, -49])),
        # live 1-3: both palms driven down beneath her.
        "air_down": dict(torso=[0, 8, 12, 12, 8, 3, 0],
            near_hand=([17, -2, -4, -2, 4, 12, 17], [-50, -24, -10, -8, -18, -36, -50]),
            far_hand=([-13, -8, -6, -6, -8, -11, -13], [-49, -26, -12, -10, -20, -38, -49])),
    }
    out: dict[str, dict] = {}
    for name, kw in ground.items():
        if name not in rows:
            continue
        f, d = rows[name]
        kw = dict(kw)
        # Her arms are short against the dress, so the torso carries more of
        # the blow than the clerk's or Carl's does.
        kw["torso"] = [1.4 * v for v in kw["torso"]]
        for prefix in ("near_hand", "far_hand"):
            if prefix in kw:
                xs, ys = kw[prefix]
                kw[prefix] = (xs, ys, reach(xs))
        out[name] = _pose(r, f, d, compact=True, **kw)
    for name, kw in aerials.items():
        if name not in rows:
            continue
        f, d = rows[name]
        kw = dict(kw)
        for key, values in air.items():
            kw.setdefault(key, values[:f])
        kw["torso"] = list(kw["torso"])[:f]
        for prefix in ("near_hand", "far_hand"):
            xs, ys = kw[prefix]
            kw[prefix] = (xs[:f], ys[:f], reach(xs[:f]))
        out[name] = _pose(r, f, d, compact=True, **kw)
    return out


def _noether_clips(spec: CharacterSpec, doc: Mapping[str, object]) -> dict[str, dict]:
    """Build Noether's complete fighter surface from the shared scientist poses.

    The current art deliberately reuses the mature scientist-fighter
    choreography where a bespoke silhouette is not yet justified. Signature
    rows are renamed for Noether, mirrored for her east-facing source view, and
    receive conservative three-panel dress motion.
    """

    west_pose = {
        side: LimbPoseHint(
            target=(-float(hint.target[0]), float(hint.target[1])),
            joint=(-float(hint.joint[0]), float(hint.joint[1])),
        )
        for side, hint in (spec.natural_arm_pose or {}).items()
    }
    surrogate_rows = tuple(
        (_NOETHER_SIGNATURE_TO_PATENT.get(name, name), frames, duration)
        for name, frames, duration in spec.rows
    )
    surrogate = replace(spec, rows=surrogate_rows, natural_arm_pose=west_pose, facing="west")
    clips = _patent_clips(surrogate, doc)
    clips = {
        _NOETHER_SIGNATURE_FROM_PATENT.get(name, name): clip
        for name, clip in clips.items()
    }
    clips.update(_noether_strike_clips(
        _rest(doc, hands_follow_forearms=surrogate.hands_follow_forearms, natural_arm_pose=west_pose),
        {name: (frames, duration) for name, frames, duration in spec.rows},
    ))
    clips = _mirror_noether_pose_channels(clips)
    if "shield_break_fall" in clips and "fall_special" in clips:
        frames, duration = next(
            (f, d) for row, f, d in spec.rows if row == "shield_break_fall"
        )
        clips["shield_break_fall"] = deepcopy(clips["fall_special"])
        clips["shield_break_fall"]["frames"] = frames
        clips["shield_break_fall"]["duration_ms"] = duration
        clips["shield_break_fall"]["loop"] = False
    # Geometry-audit repair: whole-body rotations and a handful of large
    # scientist gestures can make world-authored wrist targets cross a
    # shoulder between adjacent samples. Reconstruct those wrists in the
    # current torso frame so Noether never asks analytic IK to jump branches.
    for repair_row in (
        "roll", "roll_back", "ledge_roll", "getup_roll", "tech_roll",
        "tumble", "climb", "swim", "death", "celebrate",
        "symmetry_shift", "ethereal_lift", "invariant_field",
        "noether_theorem",
        # air_neutral and air_back are not here: their strikes are authored
        # (`_noether_strike_clips`) with the wrist kept on its own side of
        # the shoulder, and a torso lock would hold the back air's palm in
        # front of her.
        "shield_break_fall", "bury_start", "buried", "bury_escape",
    ):
        if repair_row in clips:
            clips[repair_row] = _retarget_clip_arms_to_torso(
                doc, clips, repair_row, reach_scale=0.76
            )
    # Preserve the expressive near arm on these reactions while keeping the
    # far arm on a stable anatomical side of the torso.  Native resvg geometry
    # is slightly different from the fallback authoring geometry, and these
    # two rows were the remaining native-only natural-cone failures.
    for repair_row in ("shield_hit", "stumble"):
        if repair_row in clips:
            clips[repair_row] = _retarget_clip_arms_to_torso(
                doc, clips, repair_row, reach_scale=0.80, sides=("far",)
            )
    clips = _add_noether_skirt_motion(clips)
    clips = _noether_reaction_skirt(clips)
    if "shield_break_fall" in clips:
        clips["shield_break_fall"]["loop"] = False
    expected = {name for name, _frames, _duration in spec.rows}
    if set(clips) != expected:
        raise ValueError(
            f"Noether motion authoring mismatch: missing={sorted(expected-set(clips))}, "
            f"extra={sorted(set(clips)-expected)}"
        )
    return clips


def _retarget_clip_arms_to_torso(
    doc: Mapping[str, object],
    clips: Mapping[str, dict],
    name: str,
    *,
    reach_scale: float = 0.78,
    sides: Sequence[str] = ("near", "far"),
) -> dict:
    """Keep both wrists in a stable torso-local relationship through a clip.

    Whole-body rotations such as rolls move the shoulders through large arcs.
    World-space wrist keys can cross a shoulder between adjacent samples even
    when the authored numbers look smooth, which forces analytic IK through a
    near-180-degree lower-arm swing.  Reconstruct the wrist trajectory from the
    solved shoulder and the natural idle shoulder-to-wrist vector instead.
    """

    if name not in clips or "idle" not in clips:
        return deepcopy(clips[name])
    # Some unit-level builder tests exercise clip authoring with only IK rest
    # metadata and intentionally omit the physical skeleton/frame.  The
    # torso-lock is a geometry refinement, so leave the authored clip intact
    # when there is no geometry to solve.
    if "frame" not in doc or "bones" not in doc:
        return deepcopy(clips[name])
    data = deepcopy(dict(doc))
    data["clips"] = {
        "idle": deepcopy(clips["idle"]),
        name: deepcopy(clips[name]),
    }
    rig = RigDocument(data)
    reference_world, _ = rig.solve("idle", 0.0)
    reference_torso = reference_world.get("torso")
    reference_angle = float(reference_torso.angle if reference_torso is not None else 0.0)
    requested_sides = tuple(dict.fromkeys(sides))
    invalid_sides = [side for side in requested_sides if side not in {"near", "far"}]
    if invalid_sides:
        raise ValueError(f"unknown arm side(s) for torso retarget: {invalid_sides}")

    reference_vectors: dict[str, tuple[float, float]] = {}
    for side in requested_sides:
        shoulder = reference_world[f"{side}_arm_u"].origin
        wrist = reference_world[f"{side}_arm_hand"].origin
        reference_vectors[side] = (
            (wrist[0] - shoulder[0]) * reach_scale,
            (wrist[1] - shoulder[1]) * reach_scale,
        )

    clip = deepcopy(clips[name])
    frames = max(1, int(clip.get("frames", 1)))
    loop = bool(clip.get("loop", False))
    cx = float(rig.frame.get("center_x", rig.frame["width"] / 2.0))
    gy = float(rig.frame.get("ground_y", rig.frame["height"] - 2.0))
    targets: dict[str, tuple[list[float], list[float]]] = {
        side: ([], []) for side in requested_sides
    }
    for frame_idx in range(frames):
        t = rig.frame_time(name, frame_idx, frames)
        world, _ = rig.solve(name, t)
        torso = world.get("torso")
        angle = math.radians(
            float(torso.angle if torso is not None else reference_angle) - reference_angle
        )
        c = math.cos(angle)
        s = math.sin(angle)
        for side in requested_sides:
            vx, vy = reference_vectors[side]
            rotated = (c * vx - s * vy, s * vx + c * vy)
            shoulder = world[f"{side}_arm_u"].origin
            xs, ys = targets[side]
            xs.append(shoulder[0] + rotated[0] - cx)
            ys.append(shoulder[1] + rotated[1] - gy)

    channels = clip.setdefault("channels", {})
    for side in requested_sides:
        xs, ys = targets[side]
        channels[f"{side}_hand_x"] = keys(xs, loop=loop)
        channels[f"{side}_hand_y"] = keys(ys, loop=loop)
        channels.pop(f"{side}_hand_pitch", None)
    return clip


def _freeze_clip_pose(
    doc: Mapping[str, object],
    clips: Mapping[str, dict],
    *,
    name: str,
    source: str,
    frames: int,
    duration_ms: int,
) -> dict:
    """Publish a stable looping hold from the final sampled source pose."""

    source_clip = clips[source]
    source_channels = source_clip.get("channels", {})
    if "frame" not in doc or "bones" not in doc:
        channels = {
            channel: const(
                sample_channel_spec(
                    channel_spec,
                    1.0,
                    bool(source_clip.get("loop", False)),
                )
            )
            for channel, channel_spec in source_channels.items()
        }
        return _clip(frames, duration_ms, loop=True, channels=channels)

    data = deepcopy(dict(doc))
    data["clips"] = {source: deepcopy(source_clip)}
    rig = RigDocument(data)
    source_frames = max(1, int(source_clip.get("frames", 1)))
    t = rig.frame_time(source, source_frames - 1, source_frames)
    _world, params = rig.solve(source, t)
    channels = {
        channel: const(params[channel])
        for channel in source_channels
        if channel in params
    }
    return _clip(frames, duration_ms, loop=True, channels=channels)


def _stargan_strike_clips(r: Mapping[str, float], rows: Mapping[str, tuple[int, int]]) -> dict[str, dict]:
    """Carl's Smash strikes: each committed with his legs and torso, and out
    while the move is live.

    A row is slaved to its move (frame ``k`` is on screen for progress
    ``[k/f, (k+1)/f)``), so each extension sits on the frames that overlap the
    move's Active window in ``carl_stargan.ron``; the frame-index comment on
    each row names them. Forward is west (negative x), up is negative y. The
    wrist that turns the telescope is keyed in ``CARL_SWORD_WRIST``. Before these he struck from one planted
    stance with only the near arm moving, and peaked a frame or two after
    the hit.
    """
    nf, ff = r["near_foot_pitch"], r["far_foot_pitch"]

    def reach(xs: Sequence[float]) -> list[float]:
        # The wrist's pitch follows the forearm on this rig; the value is the
        # legacy hint, 80 hanging to 0 at full reach.
        return [max(0.0, min(80.0, 80.0 * (x + 40.0) / 57.0)) for x in xs]

    def feet(n: int, front: Sequence[float], back: Sequence[float],
             front_lift: Sequence[float] | None = None, back_lift: Sequence[float] | None = None) -> dict:
        return dict(
            far_foot=(front, front_lift or [0.0] * n, [ff] * n),
            near_foot=(back, back_lift or [0.0] * n, [nf] * n),
        )

    specs: dict[str, dict] = {
        # live 0-2: a lunging spyglass thrust.
        "jab": dict(torso=[0, 10, 13, 6, 0], head=[0, -5, -7, -3, 0], root_y=[0, 1, 1, 0, 0],
            near_hand=([17, -38, -44, -12, 17], [-48, -53, -54, -50, -48]),
            **feet(5, [-10, -15, -16, -12, -10], [10, 13, 13, 11, 10])),
        # live 1-3: drawn back, then a lunging forward rap.
        "punch": dict(torso=[-4, 8, 16, 17, 10, 4, 0], head=[2, -4, -8, -8, -5, -2, 0],
            root_y=[0, 2, 3, 3, 2, 1, 0],
            near_hand=([26, -20, -46, -48, -30, 0, 17], [-52, -56, -58, -58, -55, -50, -48]),
            far_hand=([-13, -2, 6, 8, 4, -5, -13], [-47, -45, -44, -44, -45, -46, -47]),
            **feet(7, [-10, -18, -22, -22, -18, -13, -10], [10, 14, 17, 17, 15, 12, 10])),
        # live 1-4: a crouch, then up onto his toes with the glass overhead.
        "attack_up": dict(root_y=[3, 0, -3, -4, -3, -1, 1, 0], torso=[5, -4, -10, -12, -10, -6, -2, 0],
            head=[-2, 3, 8, 10, 8, 4, 1, 0],
            near_hand=([10, -6, -14, -12, -6, 2, 10, 17], [-44, -80, -100, -104, -98, -80, -60, -48]),
            far_hand=([-13, -16, -18, -18, -16, -14, -13, -13], [-47, -58, -66, -68, -64, -56, -50, -47]),
            **feet(8, [-10, -11, -12, -12, -12, -11, -10, -10], [10, 11, 12, 12, 12, 11, 10, 10],
                   [0, 1, 3, 4, 3, 1, 0, 0], [0, 2, 5, 6, 5, 2, 0, 0])),
        # live 1-4: down into a wide stance, the glass swept along the floor.
        "attack_down": dict(root_y=[0, 7, 12, 13, 12, 7, 2, 0], torso=[0, 18, 30, 32, 28, 16, 5, 0],
            head=[0, -8, -14, -15, -12, -7, -2, 0],
            near_hand=([17, -16, -40, -48, -42, -22, 4, 17], [-48, -20, 2, 6, 4, -16, -38, -48]),
            far_hand=([-13, -4, 6, 10, 8, 2, -6, -13], [-47, -40, -36, -34, -36, -40, -44, -47]),
            **feet(8, [-10, -18, -24, -24, -22, -16, -12, -10], [10, 16, 20, 20, 19, 15, 12, 10])),
        # live 4-5: a long lean back, then both hands thrown at the universe.
        "billions_and_billions": dict(torso=[0, -6, -10, 2, 16, 20, 16, 8, 3, 0],
            head=[0, 3, 5, -2, -8, -10, -8, -4, -1, 0], root_y=[0, 1, 2, 3, 4, 4, 3, 2, 1, 0],
            near_hand=([17, 18, 8, -14, -44, -50, -40, -20, 0, 17], [-48, -54, -58, -60, -58, -60, -58, -54, -50, -48]),
            far_hand=([-13, -6, -8, -22, -38, -44, -34, -18, -8, -13], [-47, -50, -52, -55, -54, -56, -54, -50, -48, -47]),
            **feet(10, [-10, -8, -6, -6, -24, -26, -24, -18, -12, -10], [10, 12, 14, 14, 20, 22, 20, 16, 12, 10])),
        # live 2-4: a deep crouch, then the glass driven straight up.
        "smash_up": dict(root_y=[2, 6, -4, -6, -5, -2, 0, 1, 0], torso=[4, 9, -10, -14, -12, -8, -4, -1, 0],
            head=[-2, -4, 8, 12, 10, 6, 2, 0, 0],
            near_hand=([10, 14, -10, -14, -10, -2, 6, 12, 17], [-44, -38, -100, -108, -104, -90, -70, -55, -48]),
            far_hand=([-13, -10, -20, -22, -18, -14, -12, -13, -13], [-47, -44, -90, -98, -94, -80, -62, -50, -47]),
            **feet(9, [-10, -12, -11, -11, -11, -10, -10, -10, -10], [10, 13, 12, 12, 12, 11, 10, 10, 10],
                   [0, 0, 3, 5, 4, 2, 0, 0, 0], [0, 0, 5, 7, 6, 3, 0, 0, 0])),
        # live 2-4: crouched low, the glass swept in front and round behind.
        "smash_down": dict(root_y=[0, 4, 9, 10, 9, 6, 3, 1, 0], torso=[0, 10, 22, 18, 10, 6, 3, 1, 0],
            head=[0, -4, -10, -8, -5, -3, -1, 0, 0],
            near_hand=([17, 10, -40, -10, 36, 30, 20, 17, 17], [-48, -40, -12, -6, -10, -20, -36, -46, -48]),
            far_hand=([-13, -8, 10, 2, -20, -16, -14, -13, -13], [-47, -44, -36, -32, -34, -40, -44, -46, -47]),
            **feet(9, [-10, -16, -24, -24, -22, -18, -14, -11, -10], [10, 14, 20, 20, 19, 16, 13, 11, 10])),
        # live 0-2: running into a full-length lunge.
        "dash_attack": dict(torso=[6, 18, 20, 14, 8, 3, 0], head=[-3, -9, -10, -7, -4, -1, 0],
            root_y=[1, 3, 4, 3, 2, 1, 0],
            near_hand=([10, -44, -50, -40, -20, 0, 17], [-52, -56, -58, -56, -52, -50, -48]),
            far_hand=([-13, 8, 12, 8, 2, -6, -13], [-47, -44, -43, -44, -45, -46, -47]),
            **feet(7, [-14, -26, -28, -24, -18, -12, -10], [12, 22, 24, 20, 16, 12, 10])),
        # live 3-5: the year swept across the sky in one wide arc.
        "cosmic_calendar": dict(root_y=[0, -1, -3, -5, -6, -5, -3, -2, -1, 0], torso=[0, 6, 11, 13, 12, 10, 7, 4, 1, 0],
            head=[0, -3, -6, -8, -8, -7, -5, -3, -1, 0],
            near_hand=([17, 0, -16, -28, -32, -30, -22, -8, 6, 17], [-48, -60, -72, -80, -84, -82, -74, -62, -52, -48]),
            far_hand=([-13, 0, 16, 30, 36, 32, 22, 10, -2, -13], [-47, -58, -70, -78, -82, -80, -72, -60, -50, -47]),
            **feet(10, [-10, -12, -16, -18, -18, -17, -15, -13, -11, -10], [10, 12, 15, 17, 17, 16, 14, 12, 11, 10])),
        # live 2-4: both hands spin the planets out in front of him.
        "planetary_orbit": dict(root_y=[0, -2, -5, -6, -5, -3, -1, 0, 0], torso=[0, 7, 13, 14, 11, 7, 3, 1, 0],
            head=[0, -3, -7, -8, -6, -4, -2, 0, 0],
            near_hand=([17, -5, -28, -36, -34, -24, -8, 6, 17], [-48, -64, -76, -78, -74, -64, -55, -50, -48]),
            far_hand=([-13, 4, 18, 23, 20, 12, 2, -8, -13], [-47, -58, -67, -68, -64, -57, -50, -48, -47]),
            **feet(9, [-10, -14, -20, -22, -20, -16, -12, -10, -10], [10, 13, 17, 18, 17, 14, 12, 10, 10])),
        # live 1-2: the lift is at once, then he rides it.
        "starstuff": dict(root_y=[0, -10, -16, -14, -10, -7, -4, -2, -1, 0], pelvis=[0, 26, 60, 50, 36, 24, 14, 6, 2, 0],
            torso=[0, -12, -23, -19, -14, -9, -5, -2, -1, 0], head=[0, 9, 18, 15, 11, 7, 4, 2, 1, 0],
            near_hand=([17, -4, -18, -14, -8, -2, 4, 10, 14, 17], [-48, -72, -92, -87, -78, -68, -60, -54, -50, -48]),
            far_hand=([-13, -17, -21, -20, -18, -17, -15, -14, -13, -13], [-47, -68, -86, -80, -70, -62, -55, -51, -48, -47])),
        # live 3-4: he points out the pale blue dot, arm and glass at full length.
        "pale_blue_dot": dict(root_y=[0, -1, -3, -5, -5, -4, -3, -1, 0], torso=[0, 5, 10, 14, 14, 11, 6, 2, 0],
            head=[0, -3, -6, -9, -9, -7, -4, -1, 0],
            near_hand=([17, -6, -24, -42, -46, -38, -18, 0, 17], [-48, -56, -63, -68, -69, -66, -57, -51, -48]),
            far_hand=([-13, -1, 6, 12, 13, 9, 1, -8, -13], [-47, -52, -56, -60, -59, -55, -50, -48, -47]),
            **feet(9, [-10, -13, -17, -21, -22, -19, -15, -12, -10], [10, 12, 15, 18, 18, 16, 13, 11, 10])),
    }
    air = dict(root_y=[-8, -10, -12, -10, -8, -6, -7, -8], torso=[-3, -5, -6, -4, -1, 1, 0, -2],
               head=[2, 4, 5, 3, 1, -1, 0, 1])
    tuck = [4, 9, 12, 12, 9, 6, 4, 4]
    aerials: dict[str, dict] = {
        # live 1-3: both arms flung out as he turns.
        "air_neutral": dict(pelvis=[0, 14, 22, 18, 10, 4, 1, 0],
            near_hand=([17, -36, -42, -32, -10, 6, 14, 17], [-48, -60, -58, -52, -48, -48, -48, -48]),
            far_hand=([-13, 30, 36, 28, 10, -4, -10, -13], [-47, -60, -58, -52, -48, -47, -47, -47])),
        # live 1-3: the glass whipped forward from behind his head.
        "air_forward": dict(torso=[-6, 6, 14, 15, 8, 2, 0],
            near_hand=([24, -10, -44, -48, -30, -6, 17], [-62, -64, -58, -56, -54, -50, -48]),
            far_hand=([-13, 0, 8, 10, 4, -6, -13], [-47, -46, -45, -45, -46, -47, -47])),
        # live 1-3: he turns his shoulders and swings it out behind him.
        "air_back": dict(torso=[4, -8, -16, -17, -10, -4, 0], head=[-2, 4, 7, 7, 4, 1, 0],
            near_hand=([-10, 20, 44, 48, 36, 24, 17], [-56, -58, -58, -56, -54, -50, -48]),
            far_hand=([-13, -24, -30, -30, -24, -18, -13], [-47, -50, -52, -52, -50, -48, -47])),
        # live 1-3: straight up overhead, chin up.
        "air_up": dict(torso=[2, -8, -12, -12, -8, -3, 0], head=[-1, 6, 10, 10, 6, 2, 0],
            near_hand=([12, 0, -12, -8, 0, 8, 17], [-50, -78, -106, -104, -90, -66, -48]),
            far_hand=([-13, -16, -18, -17, -15, -14, -13], [-47, -66, -76, -74, -64, -54, -47])),
        # live 1-3: knees up, the glass driven down between his feet.
        "air_down": dict(torso=[0, 10, 14, 14, 10, 4, 0],
            near_hand=([17, -4, -6, -4, 2, 10, 17], [-48, -20, -6, -4, -14, -34, -48]),
            far_hand=([-13, -10, -8, -8, -10, -12, -13], [-47, -34, -26, -26, -32, -42, -47])),
    }
    out: dict[str, dict] = {}
    for name, kw in specs.items():
        if name not in rows:
            continue
        f, d = rows[name]
        kw = dict(kw)
        for prefix in ("near_hand", "far_hand"):
            if prefix in kw:
                xs, ys = kw[prefix]
                kw[prefix] = (xs, ys, reach(xs))
        out[name] = _pose(r, f, d, compact=False, **kw)
    for name, kw in aerials.items():
        if name not in rows:
            continue
        f, d = rows[name]
        kw = dict(kw)
        for key, values in air.items():
            kw.setdefault(key, values[:f])
        kw["torso"] = list(kw["torso"])[:f]
        for prefix in ("near_hand", "far_hand"):
            xs, ys = kw[prefix]
            kw[prefix] = (xs[:f], ys[:f], reach(xs[:f]))
        lift = tuck[:f]
        kw.update(feet(f, [-6] * f, [6] * f, lift, [v + 2 for v in lift]))
        out[name] = _pose(r, f, d, compact=False, **kw)
    return out


#: Carl's sword wrist, one value per frame, in degrees about the grip the SVG
#: draws. The fist in ``carl-stargan.svg`` holds the telescope with its blade
#: about 59 degrees from the forearm, toward the thumb: a relaxed guard. A
#: negative value turns the hand toward the little finger and brings the blade
#: in line with the forearm (a thrust); a positive value cocks it back. The
#: hand stays inside ``CARL_WRIST_RANGE``. A clip not listed holds the drawn
#: guard.
CARL_WRIST_RANGE = (-40.0, 30.0)
CARL_SWORD_WRIST: dict[str, tuple[float, ...]] = {
    "jab": (0, -35, -40, -25, 0),
    "punch": (20, -20, -40, -40, -30, -15, 0),
    "dash_attack": (10, -40, -40, -30, -20, -10, 0),
    "planetary_orbit": (0, 15, 25, 0, -30, -40, -35, -20, 0),
    "attack_up": (0, 15, 0, -20, -30, -20, -10, 0),
    "attack_down": (0, -20, -40, -40, -40, -30, -15, 0),
    "smash_forward": (0, 15, 25, 0, -30, -40, -35, -20, 0),
    "smash_up": (0, 15, 20, 0, -25, -30, -20, -10, 0),
    "smash_down": (0, -10, -30, -40, -40, -35, -25, -10, 0),
    "air_neutral": (0, -20, -30, -30, -20, -10, 0, 0),
    "air_forward": (0, 10, -30, -40, -35, -20, 0),
    "air_back": (0, 10, 20, 25, 15, 5, 0),
    "air_down": (0, -10, -35, -40, -35, -20, 0),
    "air_up": (0, 10, 20, 0, -20, -10, 0),
    # On the floor the glass lies along the forearm, not stood up off it.
    "prone": (-40,) * 8,
    "prone_face_up": (-40,) * 8,
    "prone_face_down": (30,) * 8,
    "knockdown": (0, -10, -20, -30, -40, -40, -40),
    "getup": (-40, -40, -30, -20, -10, 0, 0, 0),
    "getup_attack": (-40, -30, -20, -40, -30, -15, -5, 0),
    "hit_low": (0, -30, -30, -30, -30),
    "run_stop": (0, -30, -35, -35, -20, 0),
    "ledge_attack": (0, 0, -30, -40, -30, -15, -5, 0),
    "trip_attack": (0, 0, -30, -40, -30, -15, -5, 0),
    "item_swing": (20, 10, -30, -40, -30, -15, 0),
}


def _key_carl_wrist(clips: dict[str, dict]) -> None:
    """Key ``near_arm_hand`` (the wrist, relative to the forearm) per frame."""
    low, high = CARL_WRIST_RANGE
    for name, values in CARL_SWORD_WRIST.items():
        clip = clips.get(name)
        if clip is None:
            continue
        if len(values) != int(clip["frames"]):
            raise ValueError(
                f"Carl's {name} wrist has {len(values)} values for {clip['frames']} frames"
            )
        clamped = [max(low, min(high, float(v))) for v in values]
        clip["channels"]["near_arm_hand"] = keys(clamped, loop=bool(clip["loop"]))


def _stargan_clips(spec: CharacterSpec, doc: Mapping[str, object]) -> dict[str, dict]:
    clips = _common_clips(spec, doc, compact=False)
    r = _rest(
        doc,
        hands_follow_forearms=spec.hands_follow_forearms,
        natural_arm_pose=spec.natural_arm_pose,
    )
    rows = {name: (frames, duration) for name, frames, duration in spec.rows}
    if "cosmic_drift" in rows:
        f, d = rows["cosmic_drift"]
        clips["cosmic_drift"] = _pose(r, f, d, loop=True,
            root_y=[-5,-7,-9,-8,-5,-3,-2,-3], torso=[-4,-6,-7,-5,-2,1,0,-2], head=[2,4,5,3,1,-1,0,1],
            near_hand=([22,28,31,28,22,16,14,17],[-57,-63,-68,-65,-58,-52,-50,-53],[65,55,45,55,65,75,80,72]),
            far_hand=([-18,-24,-27,-24,-18,-12,-10,-13],[-56,-62,-67,-64,-57,-51,-49,-52],[115,125,135,125,115,105,100,108]))
    if "float_glide" in rows:
        f, d = rows["float_glide"]
        clips["float_glide"] = _pose(r, f, d, loop=True,
            root_y=[-8,-10,-12,-11,-8,-6,-5,-6], torso=[-5,-7,-8,-6,-3,0,-1,-3], head=[3,5,6,4,2,0,1,2],
            near_hand=([26,31,34,31,26,21,19,22],[-61,-66,-70,-68,-62,-57,-55,-58],[55,45,35,45,55,65,70,62]),
            far_hand=([-22,-27,-30,-27,-22,-17,-15,-18],[-60,-65,-69,-67,-61,-56,-54,-57],[125,135,145,135,125,115,110,118]))
    if "dizzy" in rows:
        # Dizzy is a BALANCE failure, not a gesture. Both arms hang and trail
        # the sway like pendulums; the torso leans through one slow cycle and
        # the head lags it, so he reads as dragged around rather than driving.
        #
        # It was previously unauthored and fell through POSE_ALIASES to
        # "think", which raises one hand to the face and holds the other still
        # -- a deliberate pose, and the opposite of losing your balance.
        #
        # Amplitude is what separates it from idle (torso 7 vs idle's 1.1, head
        # 15 vs 0.8) while the arms stay at rest in both. The face is meant to
        # carry the rest of the read and has no dizzy expression authored yet.
        f, d = rows["dizzy"]
        clips["dizzy"] = _pose(r, f, d, loop=True,
            root_y=[2,1,0,-1,-2,-2,-1,0,1,2], torso=[0,4,7,7,4,0,-4,-7,-7,-4],
            head=[-12,-4,5,12,15,12,4,-5,-12,-15],
            near_hand=([14,16,18,19,20,20,18,16,15,14],[-49,-48,-48,-47,-47,-47,-48,-48,-49,-49],[80]*10),
            far_hand=([-16,-15,-13,-11,-10,-10,-11,-13,-15,-16],[-48,-48,-47,-46,-46,-46,-46,-47,-48,-48],[100]*10))
    action_specs = {
        "think": dict(loop=True, torso=[0,2,4,3,1,-1,-1,0], head=[-2,-5,-8,-6,-2,1,0,-1],
            near_hand=([17,9,0,-7,-10,-6,3,12],[-48,-58,-69,-80,-87,-81,-68,-56],[80,65,50,35,25,35,55,70])),
        "use_telescope": dict(loop=False, torso=[0,3,7,10,11,10,7,4,1,0], head=[0,-3,-7,-10,-11,-10,-7,-4,-1,0],
            near_hand=([17,7,-5,-18,-28,-31,-28,-18,-2,17],[-48,-57,-67,-77,-84,-86,-83,-75,-61,-48],[80,65,50,35,20,15,20,35,55,80]),
            far_hand=([-13,-5,4,13,20,23,20,12,0,-13],[-47,-55,-63,-71,-77,-79,-76,-69,-57,-47],[100,115,130,145,160,165,160,145,125,100])),
        "stargaze": dict(loop=False, root_y=[0,-2,-5,-8,-11,-13,-11,-7,-3,0], torso=[0,-3,-7,-11,-14,-16,-13,-9,-4,0], head=[0,3,7,11,14,16,13,9,4,0],
            near_hand=([17,10,2,-7,-16,-24,-18,-8,5,17],[-48,-59,-71,-82,-92,-98,-91,-79,-63,-48],[80,65,50,35,20,10,20,40,60,80]),
            # Keep the far hand on Carl's west-facing side while it rises.  The
            # older arc crossed through the shoulder late in the gesture and
            # made the lower arm snap roughly ninety degrees in one frame.
            far_hand=([-13,-14,-16,-18,-20,-21,-20,-18,-15,-13],[-47,-56,-65,-73,-80,-84,-78,-68,-56,-47],[100,112,124,136,148,155,148,132,116,100])),
        "jab": dict(loop=False, torso=[0,5,12,9,3], head=[0,-3,-7,-5,-1],
            near_hand=([17,2,-28,-40,17],[-48,-50,-53,-54,-48],[80,55,15,0,80])),
        "punch": dict(loop=False, torso=[0,4,9,15,12,6,0], head=[0,-2,-5,-8,-6,-3,0],
            near_hand=([17,7,-8,-29,-44,-18,17],[-48,-51,-54,-57,-57,-53,-48],[80,65,45,18,0,35,80]),
            far_hand=([-13,-8,-2,5,8,1,-13],[-47,-45,-43,-42,-43,-45,-47],[100,105,112,120,125,115,100])),
        "planetary_orbit": dict(loop=False, root_y=[0,-1,-3,-5,-6,-4,-2,-1,0], torso=[0,3,7,11,14,11,7,3,0], head=[0,-2,-5,-7,-9,-7,-5,-2,0],
            near_hand=([17,8,-3,-15,-28,-35,-24,-5,17],[-48,-58,-68,-75,-77,-70,-59,-51,-48],[80,60,40,20,5,15,35,60,80]),
            far_hand=([-13,-6,2,10,18,23,16,2,-13],[-47,-54,-61,-66,-68,-63,-55,-49,-47],[100,115,130,145,160,150,130,110,100])),
        "attack_up": dict(loop=False, torso=[0,-2,-6,-10,-12,-8,-3,0], head=[0,2,5,8,10,7,3,0],
            near_hand=([17,10,2,-7,-15,-9,4,17],[-48,-60,-73,-85,-95,-88,-67,-48],[80,60,40,20,5,20,55,80])),
        "attack_down": dict(loop=False, torso=[0,3,7,12,14,10,4,0], head=[0,-2,-5,-8,-10,-7,-3,0],
            near_hand=([17,7,-5,-18,-30,-24,-7,17],[-48,-45,-41,-37,-34,-37,-42,-48],[80,65,45,20,5,20,50,80])),
        "pale_blue_dot": dict(loop=False, root_y=[0,-1,-3,-5,-7,-5,-3,-1,0], torso=[0,3,7,11,14,11,7,3,0], head=[0,-2,-5,-8,-10,-8,-5,-2,0],
            near_hand=([17,7,-6,-21,-36,-43,-37,-17,17],[-48,-54,-61,-67,-71,-72,-67,-57,-48],[80,65,45,25,8,0,12,45,80]),
            far_hand=([-13,-7,-1,5,10,12,9,1,-13],[-47,-50,-54,-58,-60,-59,-55,-50,-47],[100,108,116,125,135,138,130,115,100])),
        "cosmic_calendar": dict(loop=False, root_y=[0,-1,-2,-4,-6,-5,-3,-2,-1,0], torso=[0,2,5,8,11,13,10,7,3,0], head=[0,-1,-3,-5,-7,-8,-6,-4,-2,0],
            near_hand=([17,11,4,-4,-13,-23,-30,-24,-8,17],[-48,-55,-62,-69,-75,-80,-82,-75,-61,-48],[80,70,60,50,40,25,15,30,55,80]),
            far_hand=([-13,-7,0,8,17,27,34,28,12,-13],[-47,-54,-61,-68,-74,-79,-81,-74,-60,-47],[100,110,120,130,140,155,165,150,125,100])),
        "billions_and_billions": dict(loop=False, root_y=[0,-1,-3,-5,-7,-6,-4,-2,-1,0], torso=[0,3,7,11,15,17,14,9,4,0], head=[0,-2,-5,-8,-11,-12,-9,-6,-3,0],
            near_hand=([17,10,3,-4,-10,-4,8,22,30,17],[-48,-54,-60,-65,-68,-65,-59,-53,-50,-48],[80,70,60,50,40,50,65,75,80,80]),
            far_hand=([-13,-6,1,8,14,8,-4,-18,-26,-13],[-47,-53,-59,-64,-67,-64,-58,-52,-49,-47],[100,110,120,130,140,130,115,105,100,100])),
        "starstuff": dict(loop=False, root_y=[0,-2,-5,-9,-13,-16,-14,-10,-5,0], pelvis=[0,8,18,30,45,60,48,32,15,0], torso=[0,-4,-9,-14,-19,-23,-19,-13,-6,0], head=[0,3,7,11,15,18,15,10,5,0],
            near_hand=([17,10,2,-7,-14,-18,-14,-7,5,17],[-48,-59,-70,-80,-88,-92,-87,-77,-62,-48],[80,65,50,35,20,12,22,42,62,80]),
            # A broad two-arm cosmic lift, but both wrists remain on stable IK
            # arcs instead of crossing a shoulder as the torso pitches back.
            far_hand=([-13,-14,-16,-18,-20,-21,-20,-18,-15,-13],[-47,-56,-65,-74,-82,-86,-80,-70,-58,-47],[100,112,124,136,148,158,150,134,118,100])),
    }
    for name, kwargs in action_specs.items():
        f, d = rows[name]
        clips[name] = _pose(r, f, d, compact=False, **kwargs)
    # Air attacks share an expressive floating basis with directional hands.
    air_targets = {
        "air_neutral": ([-14,-22,-26,-22,-14,-6,2,8], [-78,-84,-86,-84,-78,-70,-64,-62]),
        "air_forward": ([-8,-20,-35,-43,-30,-12,17], [-64,-68,-70,-69,-65,-57,-48]),
        "air_back": ([17,24,34,40,31,22,17], [-48,-55,-62,-65,-61,-54,-48]),
        "air_down": ([17,10,2,-8,-17,-8,4], [-48,-43,-38,-33,-29,-35,-43]),
        "air_up": ([17,10,2,-8,-17,-8,4], [-48,-60,-73,-87,-96,-84,-64]),
    }
    for name, (xs, ys) in air_targets.items():
        f, d = rows[name]
        clips[name] = _pose(r, f, d, compact=False,
            root_y=[-8,-10,-12,-10,-8,-6,-7,-8][:f], torso=[-3,-5,-6,-4,-1,1,0,-2][:f], head=[2,4,5,3,1,-1,0,1][:f],
            near_hand=(xs[:f], ys[:f], [70,55,35,20,35,55,75,80][:f]))

    clips.update(_stargan_strike_clips(r, rows))
    clips["grab_dash"] = _running_grab(r, rows, compact=False)
    clips.update(_reaction_clips(
        spec, doc, rows, (*REACTION_KEYED_ROWS, *CARL_REACTION_FALLBACKS), compact=False
    ))
    # His turn was the idle. The clerk's turn: the hips lead, the shoulders
    # follow, and it ends facing forward (the game draws it in the new facing).
    f, d = rows["turnaround"]
    clips["turnaround"] = _pose(r, f, d, compact=False,
        root_y=[0,1,2,1,0,0], pelvis=[0,8,18,14,6,0], torso=[0,-9,-18,-14,-6,0],
        head=[0,8,16,13,6,0],
        near_hand=([17,10,2,-2,6,17],[-48,-46,-45,-46,-47,-48],[80]*6),
        far_hand=([-13,-5,2,5,-3,-13],[-47,-46,-45,-45,-46,-47],[100]*6))

    # ---- Pose-quality overrides -----------------------------------------
    # The complete fighter-motion surface deliberately reuses choreography,
    # but a semantic alias must not turn a transition into a looping pose or
    # inherit an IK singularity.  These representative rows get explicit,
    # conservative silhouettes that remain useful until the art merits finer
    # variation.
    if "fall_special" in rows:
        f, d = rows["fall_special"]
        clips["fall_special"] = deepcopy(clips["fall"])
        clips["fall_special"]["frames"] = f
        clips["fall_special"]["duration_ms"] = d
        clips["fall_special"]["loop"] = True

    for name in ("sleep", "trip_idle"):
        if name in rows:
            f, d = rows[name]
            clips[name] = _freeze_clip_pose(
                doc, clips, name=name, source="death", frames=f, duration_ms=d
            )

    def static_hold(
        name: str,
        *,
        near: tuple[float, float],
        far: tuple[float, float],
        torso_angle: float = 2.0,
        head_angle: float = -1.0,
    ) -> None:
        if name not in rows:
            return
        f, d = rows[name]
        channels = _neutral(r, compact=False)
        channels.update(
            {
                "torso": const(torso_angle),
                "head": const(head_angle),
                "near_hand_x": const(near[0]),
                "near_hand_y": const(near[1]),
                "far_hand_x": const(far[0]),
                "far_hand_y": const(far[1]),
            }
        )
        clips[name] = _clip(f, d, loop=True, channels=channels)

    static_hold("grab_hold", near=(-28.0, -57.0), far=(-25.0, -50.0), torso_angle=4.0)
    static_hold("item_hold", near=(-24.0, -55.0), far=(-19.0, -47.0))

    # Climb/swim used broad mirrored arcs copied from an older scientist. The
    # far wrist crossed the shoulder twice per cycle.  Keep the alternating
    # action but constrain both ellipses to Carl's west-facing side.
    if "climb" in clips:
        climb = deepcopy(clips["climb"])
        climb_channels = climb["channels"]
        climb_channels["near_hand_x"] = expr(f"{r['_natural_near_hand_x'] - 5.0}+4*sin(tau*t)")
        climb_channels["near_hand_y"] = expr(f"{r['_natural_near_hand_y'] - 14.0}-8*sin(tau*t)")
        climb_channels["far_hand_x"] = expr(f"{r['_natural_far_hand_x'] - 5.0}-4*sin(tau*t)")
        climb_channels["far_hand_y"] = expr(f"{r['_natural_far_hand_y'] - 12.0}+8*sin(tau*t)")
        clips["climb"] = climb
    if "swim" in clips:
        swim = deepcopy(clips["swim"])
        swim_channels = swim["channels"]
        swim_channels["near_hand_x"] = expr(f"{r['_natural_near_hand_x'] - 10.0}-10*sin(tau*t)")
        swim_channels["near_hand_y"] = expr(f"{r['_natural_near_hand_y']}+4*cos(tau*t)")
        swim_channels["far_hand_x"] = expr(f"{r['_natural_far_hand_x'] - 8.0}+10*sin(tau*t)")
        swim_channels["far_hand_y"] = expr(f"{r['_natural_far_hand_y']}-4*cos(tau*t)")
        clips["swim"] = swim

    if "ledge_getup" in clips:
        ledge = deepcopy(clips["ledge_getup"])
        ledge["channels"]["near_hand_x"] = keys([-46,-42,-34,-26,-18,-12], loop=False)
        ledge["channels"]["near_hand_y"] = keys([-78,-74,-66,-60,-56,-54], loop=False)
        ledge["channels"]["far_hand_x"] = keys([-38,-34,-28,-24,-20,-19], loop=False)
        ledge["channels"]["far_hand_y"] = keys([-68,-66,-62,-56,-50,-47], loop=False)
        clips["ledge_getup"] = ledge

    if "celebrate" in rows:
        f, d = rows["celebrate"]
        channels = _neutral(r, compact=False)
        channels.update(
            {
                "root_y": keys([0,-2,-4,-2,0,1,0,-1], loop=True),
                "torso": keys([0,-4,-7,-4,0,3,1,-1], loop=True),
                "head": keys([0,3,6,3,0,-2,-1,0], loop=True),
                "near_hand_x": keys([-11,-14,-18,-20,-18,-15,-12,-11], loop=True),
                "near_hand_y": keys([-54,-62,-72,-78,-72,-64,-58,-54], loop=True),
                "far_hand_x": keys([-19,-18,-16,-14,-15,-17,-18,-19], loop=True),
                "far_hand_y": keys([-47,-56,-66,-74,-70,-60,-52,-47], loop=True),
            }
        )
        clips["celebrate"] = _clip(f, d, loop=True, channels=channels)

    if "idle_look_up" in rows and "idle" in clips:
        # Idle with the head raised, and NOTHING else. It was unauthored and
        # fell through POSE_ALIASES to "think", which raises a hand to the
        # face -- so the row read as a gesture rather than as looking up, and
        # the pose auditor flagged its arms as leaving the natural cone.
        # Copying idle keeps the breath, the resting arms and the blink; only
        # the head channel changes. Positive head is up (see "stargaze").
        f, d = rows["idle_look_up"]
        look_up = deepcopy(clips["idle"])
        look_up["frames"], look_up["duration_ms"], look_up["loop"] = f, d, True
        look_up["channels"]["head"] = expr("14-0.8*sin(tau*t)")
        clips["idle_look_up"] = look_up

    # ---- Eye variants --------------------------------------------------
    # Carl's SVG carries four eye layers. "Eye - Open" stays inside the head
    # part and is always drawn; the other three are opacity-channel parts that
    # paint OVER it. rigdoc defaults such a part to opacity 0, so each is
    # hidden in every clip that does not name its channel -- which is why the
    # open eye must NOT be one of them, or it would vanish from all 133 rows.
    if "dizzy" in clips:
        clips["dizzy"]["channels"]["eye_dizzy_vis"] = const(1.0)
    if "death" in clips:
        clips["death"]["channels"]["eye_dead_vis"] = const(1.0)
    for resting in ("idle", "idle_look_up"):
        if resting in clips:
            # One closed frame in eight. The sheet samples at key times, so a
            # lone 1.0 is exactly one blinked frame however the channel
            # interpolates. idle_look_up is idle with a raised head, so it
            # blinks on the same beat.
            clips[resting]["channels"]["eye_blink_vis"] = keys(
                [0, 0, 0, 0, 0, 1, 0, 0], loop=True
            )

    had_back_roll = "roll_back" in clips
    clips = materialize_motion_rows(
        rows=spec.rows,
        clips=clips,
        aliases=CARL_POSE_ALIASES,
        looping_rows=CARL_LOOPING_ROWS,
        character="carl_stargan",
    )
    if not had_back_roll:
        clips["roll_back"] = invert_rotation_channel(clips["roll_back"], "pelvis")

    # World-space roll targets were the source of the 170+ degree elbow pops
    # reported by the pose auditor.  Lock the hands to the rotating torso for
    # every row currently borrowing the roll silhouette, including the reverse
    # roll after its pelvis direction has been inverted.
    for name in (
        "roll",
        "roll_back",
        "tumble",
        "spot_dodge",
        "getup_roll",
        "tech_roll",
        "grab_escape",
        "trip_roll",
    ):
        if name in clips:
            clips[name] = _retarget_clip_arms_to_torso(doc, clips, name, reach_scale=0.78)

    # The sleep/trip holds use the final collapse body pose but keep Carl's
    # normal arm anatomy in that rotated torso frame.  This avoids both the old
    # death-transition loop seam and wrists pointing back through his shoulders.
    for name in ("sleep", "trip_idle"):
        if name in clips:
            clips[name] = _retarget_clip_arms_to_torso(doc, clips, name, reach_scale=0.76)
    _key_carl_wrist(clips)
    return clips


def _canonical_svg_part_order(svg_path: Path, view: str) -> list[str]:
    """Return rig-part names in the canonical SVG document order.

    Paint order is authored by moving the part groups in Inkscape, so document
    order is the only z-order authority for these canonical scientist rigs.
    ``data-rig-z`` remains readable by the generic SVG-rig importer for older
    attribute-ordered documents, but its numeric value is deliberately ignored
    here.  That keeps a legitimate group reorder from requiring a second, easy
    to forget renumbering pass over redundant metadata.
    """

    root = ET.fromstring(svg_path.read_bytes())
    layer = next(
        (elem for elem in root.iter() if elem.get(INK_LABEL) == view),
        None,
    )
    if layer is None:
        raise ValueError(f"{svg_path} has no SVG view {view!r}")

    names: list[str] = []
    for elem in layer.iter():
        name = elem.get("data-rig-part")
        if name is None:
            continue
        if name in names:
            raise ValueError(f"duplicate SVG rig part {name!r} in {view!r}")
        names.append(name)
    if not names:
        raise ValueError(f"{svg_path} view {view!r} contains no rig parts")
    return names


def _enforce_canonical_part_order(doc: dict, spec: CharacterSpec) -> None:
    """Rewrite extracted rig order from the canonical SVG, defensively."""

    if spec.label_binding_mode == "standard-humanoid":
        ordered = sorted(
            doc.get("parts", []),
            key=lambda part: int(part.get("svg_source_order", 0)),
        )
        for index, part in enumerate(ordered):
            part["z"] = float(index)
            part["svg_source_order"] = index
        doc["parts"] = ordered
        return

    source_order = _canonical_svg_part_order(spec.svg_path, spec.view)
    by_name = {str(part["name"]): part for part in doc.get("parts", [])}
    if set(by_name) != set(source_order):
        raise ValueError(
            f"{spec.name} extracted part set differs from canonical SVG: "
            f"missing={sorted(set(source_order) - set(by_name))}, "
            f"extra={sorted(set(by_name) - set(source_order))}"
        )
    ordered = []
    for index, name in enumerate(source_order):
        part = by_name[name]
        part["z"] = float(index)
        part["svg_source_order"] = index
        ordered.append(part)
    doc["parts"] = ordered


def _part_by_name(doc: RigDocument, name: str) -> dict:
    return next(part for part in doc.parts if str(part.get("name")) == name)


def _sprite_overlap_pixels(
    doc: RigDocument,
    first_name: str,
    second_name: str,
    *,
    composite_scale: float = 4.0,
) -> int:
    """Count overlapping nontransparent pixels with both parts pivot-aligned.

    Parts bound to the same bone must share the same authored pivot. Measuring
    overlap in pivot-local raster space catches an omitted, empty, or displaced
    overlay even when its numeric z value looks correct.
    """

    first = doc.sprite_raster(_part_by_name(doc, first_name), composite_scale)
    second = doc.sprite_raster(_part_by_name(doc, second_name), composite_scale)
    if first is None or second is None:
        return 0

    first_x = -int(round(first.pivot[0]))
    first_y = -int(round(first.pivot[1]))
    second_x = -int(round(second.pivot[0]))
    second_y = -int(round(second.pivot[1]))
    left = max(first_x, second_x)
    top = max(first_y, second_y)
    right = min(first_x + first.image.width, second_x + second.image.width)
    bottom = min(first_y + first.image.height, second_y + second.image.height)
    if right <= left or bottom <= top:
        return 0

    first_alpha = first.image.getchannel("A").crop(
        (left - first_x, top - first_y, right - first_x, bottom - first_y)
    )
    second_alpha = second.image.getchannel("A").crop(
        (left - second_x, top - second_y, right - second_x, bottom - second_y)
    )
    overlap = ImageChops.multiply(first_alpha, second_alpha)
    return sum(overlap.histogram()[1:])


def _validate_carl_layer_model(doc: RigDocument) -> None:
    """Validate Carl's same-bone paint slices and head overlays."""

    # No paint-order assertion here. The SVG's document order IS the paint
    # order, so a hand-written expected sequence is a second authority that
    # reddens on a legitimate restack rather than on a defect.
    #
    # What stays below is what document order CANNOT state: which bone each
    # same-bone slice binds to, and that the eye overlays actually cover the
    # head. Those fail on a real defect and cannot be satisfied by reordering.
    #
    # The hair is part of the head, and the neck is part of the torso
    # (2026-10-04). They were separate parts on the same bone at the same
    # transform, so a part flipbook drew three rasters for one rigid head, and
    # the pieces landed half a texel apart. The eye overlays do not touch the
    # hair, so they draw on top of the whole head with the same pixels.
    expected_bones = {
        "torso_backing": "torso",
        "torso": "torso",
        "torso_front_overlay": "torso",
        "head": "head",
        "eye_closed": "head",
        "eye_dizzy": "head",
        "eye_dead": "head",
    }
    actual_bones = {
        name: str(_part_by_name(doc, name).get("bone"))
        for name in expected_bones
    }
    wrong_bones = {
        name: (actual_bones[name], expected)
        for name, expected in expected_bones.items()
        if actual_bones[name] != expected
    }
    if wrong_bones:
        raise ValueError(f"Carl Stargan canonical paint slices bind wrong bones: {wrong_bones}")

    separate = sorted(
        str(part["name"]) for part in doc.parts
        if str(part["name"]) in {"hair_back", "hair_front", "neck"}
    )
    if separate:
        raise ValueError(
            f"Carl Stargan parts {separate} must be drawn as part of the head and the torso, "
            "not as parts of their own on the same bone"
        )

    uncovered = {
        name: _sprite_overlap_pixels(doc, "head", name)
        for name in ("eye_closed", "eye_dizzy", "eye_dead")
    }
    if min(uncovered.values()) < 20:
        raise ValueError(
            f"Carl Stargan eye overlays do not cover the head as authored: {uncovered}"
        )


def _view_layer(spec: CharacterSpec):
    """The SVG group that IS this character's authored view."""

    root = ET.fromstring(spec.svg_path.read_bytes())
    layer = next((elem for elem in root.iter() if elem.get(INK_LABEL) == spec.view), None)
    if layer is None:
        raise ValueError(f"{spec.svg_path} has no SVG view {spec.view!r}")
    return layer


def _validate_view_facing(spec: CharacterSpec) -> None:
    """**Which way the artwork in this view is DRAWN, declared by the drawing.**

    Every view here is named ``… - Side Left``, which names the VIEW and says
    nothing about which way the body in it points: Noether's side-left view is
    drawn facing east, the Patent Clerk's and Carl Stargan's face west. So the
    body's drawn facing has to be stated, and the place it belongs is the SVG —
    the artist's file — with ``spec.facing`` as the pipeline's copy of the same
    claim.

    This used to be one hardcoded ``"east"`` inside Noether's own view contract,
    which is why the clerk had no way to say the opposite. It is checked for
    every character now, against whatever that character's spec declares.

    ⚠ the check is what makes the declaration load-bearing: the sheet manifest
    publishes this facing and the renderer XORs it into the sprite flip, so an
    SVG edit that silently drops the attribute would put a character back to
    facing away from their own movement.
    """

    layer = _view_layer(spec)
    declared = layer.get("data-rig-facing")
    if declared != spec.facing:
        raise ValueError(
            f"{spec.svg_path} view {spec.view!r} declares data-rig-facing="
            f"{declared!r}, but {spec.name}'s spec says {spec.facing!r}. "
            "The SVG states which way the art is drawn; keep the two in step."
        )


def _validate_noether_view_contract(spec: CharacterSpec) -> None:
    """Require only the small view-level contract agreed with SVG authoring.

    ``data-rig-facing`` used to live in this dict. It is a per-character fact,
    so it moved to :func:`_validate_view_facing` (driven by ``spec.facing``) and
    is now checked for everyone; what remains here is genuinely Noether's own
    three-quarter view agreement.
    """

    layer = _view_layer(spec)
    expected = {
        "data-rig-projection": "three-quarter",
        "data-rig-side-map": "right=near,left=far",
        "data-rig-pose-authority": "geometry-only",
        "data-rig-part-order": "document",
    }
    mismatches = {
        key: (layer.get(key), value)
        for key, value in expected.items()
        if layer.get(key) != value
    }
    if mismatches:
        raise ValueError(
            f"Noether SVG view metadata mismatch: {mismatches}. "
            "Keep anatomy/view semantics on the top-level character view; "
            "individual parts may remain label-driven."
        )


def _visible_joint_copy(svg_path: Path) -> Path:
    root = ET.fromstring(svg_path.read_bytes())
    found = False
    for elem in root.iter():
        if elem.get(INK_LABEL) == "Rig Joints":
            elem.set("style", "display:inline")
            found = True
    if not found:
        raise ValueError(f"{svg_path} has no 'Rig Joints' layer")
    handle = tempfile.NamedTemporaryFile(prefix=f"{svg_path.stem}-joints-", suffix=".svg", delete=False)
    handle.close()
    path = Path(handle.name)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path


def build_document(spec: CharacterSpec) -> dict:
    if spec.name == "patent_clerk":
        validate_motion_coverage(
            row_names=[name for name, _frames, _duration in spec.rows],
            coverage=PATENT_MOTION_COVERAGE,
            scopes=PATENT_MOTION_SCOPES,
            character="patent_clerk",
        )
    elif spec.name == "carl_stargan":
        validate_motion_coverage(
            row_names=[name for name, _frames, _duration in spec.rows],
            coverage=CARL_MOTION_COVERAGE,
            scopes=CARL_MOTION_SCOPES,
            character="carl_stargan",
        )
    elif spec.name == "noether":
        validate_motion_coverage(
            row_names=[name for name, _frames, _duration in spec.rows],
            coverage=NOETHER_MOTION_COVERAGE,
            scopes=NOETHER_MOTION_SCOPES,
            character="noether",
        )
        _validate_noether_view_contract(spec)

    # Every character declares its own drawn facing, so this is not in the
    # per-character branch above.
    _validate_view_facing(spec)

    renderer_name, renderer_path, renderer_version, renderer_backend = _resolve_svg_renderer()
    if not spec.svg_path.exists():
        raise FileNotFoundError(spec.svg_path)
    temporary = _visible_joint_copy(spec.svg_path)
    try:
        width, height = spec.frame_size
        doc = build_humanoid_view_document(
            temporary,
            spec.rig_dir,
            HumanoidViewSpec(
                view=spec.view,
                name=spec.name,
                frame_width=width,
                frame_height=height,
                center_x=width / 2.0,
                ground_y=height - spec.ground_margin,
                target_height=spec.target_height,
                ref_dpi=96.0,
                supersample=2,
                render_scale=spec.render_scale,
                collision_scale=spec.collision_scale,
                part_order="document",
                arm_pose_hints=spec.natural_arm_pose,
                arm_max_reach_ratio=spec.arm_max_reach_ratio,
                label_binding_mode=spec.label_binding_mode,
                auxiliary_bones=spec.auxiliary_bones,
            ),
        )
    finally:
        temporary.unlink(missing_ok=True)

    _enforce_canonical_part_order(doc, spec)
    doc["svg_source"]["path"] = os.path.relpath(spec.svg_path, spec.rig_dir)
    if spec.name == "patent_clerk":
        doc["clips"] = _patent_clips(spec, doc)
    elif spec.name == "carl_stargan":
        doc["clips"] = _stargan_clips(spec, doc)
    elif spec.name == "noether":
        doc["clips"] = _noether_clips(spec, doc)
    else:
        raise ValueError(f"no clip authoring policy for {spec.name!r}")
    planted = set(PLANTED_REACTIONS)
    if spec.name == "carl_stargan":
        planted |= {"knockdown", "prone", "getup", "getup_attack"}
    _plant_rows(doc, sorted(planted), spec.rig_path)
    doc["features"] = {
        "paper_doll": True,
        "canonical_svg": True,
        "facing": spec.facing,
        "source_authority": str(spec.svg_path.relative_to(ROOT)),
        "source_pose_role": "geometry-layout-only",
        "natural_pose_authority": "character-spec",
        "part_order_policy": "svg-document-order",
    }
    if spec.natural_arm_pose:
        doc["natural_pose"] = {
            "arms": {
                side: {
                    "hand": [float(hint.target[0]), float(hint.target[1])],
                    "elbow": [float(hint.joint[0]), float(hint.joint[1])],
                }
                for side, hint in spec.natural_arm_pose.items()
            }
        }
    doc["asset_metadata"] = {
        "source_kind": "manual-svg-paperdoll",
        "builder": "scripts/build_scientist_fighter_rigs.py",
        "character": spec.name,
    }
    doc["build_provenance"] = {
        "schema": "canonical-svg-rig-v3",
        "builder_sha256": builder_sha256(spec.name),
        "renderer": renderer_name,
        "renderer_version": renderer_version,
        "renderer_backend": renderer_backend,
        "renderer_origin": renderer_path,
        "svg_sha256": source_sha256(spec.svg_path),
        "part_order_policy": "svg-document-order",
        "part_order": "svg-document",
    }
    return doc


def build_one(spec: CharacterSpec) -> Path:
    doc = build_document(spec)
    spec.rig_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=2, sort_keys=False) + "\n"
    spec.rig_path.write_text(text, encoding="utf-8")
    return spec.rig_path


def validate_one(spec: CharacterSpec) -> None:
    doc = RigDocument(build_document(spec), source_path=spec.rig_path)
    expected = {name for name, _frames, _duration in spec.rows}
    actual = set(doc.clips)
    if actual != expected:
        raise ValueError(
            f"{spec.name} clip mismatch: missing={sorted(expected-actual)}, extra={sorted(actual-expected)}"
        )
    required_parts = {
        "pelvis", "torso", "head",
        "near_arm_u", "near_arm_l", "near_hand",
        "far_arm_u", "far_arm_l", "far_hand",
        "near_leg_u", "near_leg_l", "near_foot",
        "far_leg_u", "far_leg_l", "far_foot",
    }
    parts = {str(part["name"]) for part in doc.parts}
    if spec.name == "noether":
        required_parts.difference_update({"torso", "head"})
        required_parts.update({"torso_shirt", "torso_bodice_near", "torso_bodice_far", "head_base", "head_features"})
        required_parts.update({"dress_back", "near_skirt", "center_skirt", "far_skirt"})
    missing = required_parts - parts
    if missing:
        raise ValueError(f"{spec.name} rig missing parts: {sorted(missing)}")

    provenance = doc.data.get("build_provenance") or {}
    if provenance.get("renderer") not in {"resvg_py", "cairosvg"}:
        raise ValueError(
            f"{spec.name} rig has unsupported SVG renderer provenance: "
            f"{provenance.get('renderer')!r}"
        )
    if provenance.get("svg_sha256") != source_sha256(spec.svg_path):
        raise ValueError(f"{spec.name} rig source hash does not match its SVG")
    if provenance.get("part_order") != "svg-document":
        raise ValueError(f"{spec.name} rig does not preserve SVG document order")

    z_values = [float(part.get("z", 0.0)) for part in doc.parts]
    expected_z = [float(index) for index in range(len(doc.parts))]
    if z_values != expected_z:
        raise ValueError(
            f"{spec.name} rig part z-order is not canonical SVG document order: "
            f"{z_values!r}"
        )
    if spec.name == "carl_stargan":
        _validate_carl_layer_model(doc)
    if spec.name == "noether":
        bone_names = {str(bone["name"]) for bone in doc.bones}
        expected_skirt_bones = {"near_skirt", "center_skirt", "far_skirt"}
        if not expected_skirt_bones <= bone_names:
            raise ValueError(
                f"noether rig missing skirt bones: {sorted(expected_skirt_bones-bone_names)}"
            )

    rendered_frames = 0
    for animation, frames, _duration in spec.rows:
        for frame_idx in range(frames):
            image = doc.render_frame(animation, frame_idx, frames)
            if image.mode != "RGBA":
                raise ValueError(f"{spec.name}:{animation}:{frame_idx} is not RGBA")
            if image.getbbox() is None:
                raise ValueError(f"{spec.name}:{animation}:{frame_idx} rendered empty")
            rendered_frames += 1

    renderer_name = str(provenance.get("renderer") or "unknown-renderer")
    print(
        f"{spec.name}: {len(doc.parts)} parts, {len(doc.bones)} bones, "
        f"{len(doc.clips)} clips, {rendered_frames} {renderer_name} frames"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("build", "validate"), nargs="?", default="build")
    parser.add_argument("characters", nargs="*", choices=tuple(SPECS), default=None)
    args = parser.parse_args(argv)
    names = args.characters or list(SPECS)
    renderer_name, renderer_path, renderer_version, renderer_backend = _resolve_svg_renderer()
    print(
        f"SVG renderer: {renderer_name} {renderer_version} "
        f"[{renderer_backend}] ({renderer_path})"
    )
    for name in names:
        if args.command == "validate":
            validate_one(SPECS[name])
        else:
            print(f"rebuilt rig: {build_one(SPECS[name])}")
    if args.command == "build":
        print(
            "Rig geometry rebuilt. This command does not render sprite pixels; "
            "publish/review a target with: "
            "uv run ambition-sprite2d-renderer sheet <character>"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
