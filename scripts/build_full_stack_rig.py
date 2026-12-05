#!/usr/bin/env python3
"""Build Full Stack's rig document (``full_stack_giant``).

    uv run python scripts/svg_art/full_stack_art.py   # the drawing, once
    uv run python scripts/build_full_stack_rig.py
    ./scripts/regen/sprites.sh --target full_stack_giant

The drawing says where each part turns (``JOINTS`` and ``BONES`` of the art
script). This script makes the skeleton, binds each part to its bone, and
authors the rows. A channel is the turn of a bone in degrees (positive
clockwise on the screen), or a move of the root in frame pixels.

The shoulder deck is fixed ground; the guitar has a legacy climbing
polyline in the game catalog. Keep the cabinet, feet, and instrument fixed
in every clip. The head can nod; the hands move with two-bone IK. The
fretting hand follows the neck, and the picking hand moves across the strings.
The authored depth order is constant across all clips. In particular, the
picking arm is a foreground assembly, not a rear arm that changes depth
when a gesture begins.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ambition_sprite2d_renderer.devtools.svg_rig_tool import install_repo_metadata  # noqa: E402

_spec = importlib.util.spec_from_file_location("full_stack_art", ROOT / "scripts" / "svg_art" / "full_stack_art.py")
art = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(art)

PKG = ROOT / "ambition_sprite2d_renderer"
OUT = PKG / "targets" / "characters" / "rigged" / "full_stack" / "full_stack.rig.json"

#: Frame pixels for each SVG unit: the drawing is in frame pixels.
SCALE = 1.0
PAD_X, PAD_TOP, PAD_BOTTOM = 140, 100, 20
FRAME = {"width": art.SIZE[0] + 2*PAD_X, "height": art.SIZE[1] + PAD_TOP + PAD_BOTTOM,
         "center_x": art.CENTER_X + PAD_X, "ground_y": art.GROUND_Y + PAD_TOP, "ankle_h": 0,
         "supersample": 2, "render_scale": 1, "trim": False}


def expr(text: str) -> dict:
    return {"expr": text}


def ramp(a: float, b: float) -> str:
    """0 to 1 between ``a`` and ``b`` of the row, eased, held after."""
    return f"(lambda u: u*u*(3-2*u))(max(0.0, min(1.0, (t-{a})/{b - a})))"


def playing(fret: str, pick: str, nod: str, glow: str = "0") -> dict:
    """Hand motion in pixels along the neck and across the strings."""
    dx, dy = art.BASS_NECK_DIRECTION
    length = math.hypot(dx, dy)
    ux, uy = -dx / length, -dy / length
    fx, fy = art.JOINTS["far_wrist"]
    px, py = art.JOINTS["near_wrist"]
    return {
        "far_hand_x": expr(f"{fx-art.CENTER_X} + {ux}*({fret})"),
        "far_hand_y": expr(f"{fy-art.GROUND_Y} + {uy}*({fret})"),
        "near_hand_x": expr(f"{px-art.CENTER_X} + {uy}*({pick})"),
        "near_hand_y": expr(f"{py-art.GROUND_Y} - {ux}*({pick})"),
        # Keep the rotating head clear of the Director on the shoulder.
        "robot_head": expr(f"(8/14)*({nod})"),
        "glow": expr(glow),
    }


def clip(loop, frames, duration_ms, fret, pick, nod, glow="0"):
    return dict(loop=loop, frames=frames, duration_ms=duration_ms,
                channels=playing(fret, pick, nod, glow))


def windmill(loop: bool, frames: int, duration_ms: int, start: float, stop: float) -> dict:
    """A complete windmill, with the wrist returning to the string contact.
    The arm is swept in front of the cabinet rather than through its grille.
    The fretting hand stays on the instrument throughout."""
    sx, sy = art.JOINTS["near_shoulder"]
    wx, wy = art.JOINTS["near_wrist"]
    radius = math.hypot(wx-sx, wy-sy)
    start_angle = math.atan2(wy-sy, wx-sx)
    phase = ramp(start, stop)
    angle = f"({start_angle} - tau*({phase}))"
    # Lengthen a little on the outward sweep, then fold the arm on return.
    reach = f"({radius} + 15*sin(pi*({phase}))**2)"
    tracks = playing("25*sin(tau*t)", "0", "9*sin(2*tau*t)",
                     f"1 if {stop-.06} <= t <= {stop+.07} else 0")
    tracks.update({
        "near_hand_x": expr(f"{sx-art.CENTER_X} + {reach}*cos({angle})"),
        "near_hand_y": expr(f"{sy-art.GROUND_Y} + {reach}*sin({angle})"),
        "near_hand_pitch": expr(f"-360*({phase})"),
    })
    return dict(loop=loop, frames=frames, duration_ms=duration_ms, channels=tracks)


def rock_salute() -> dict:
    """Raise the picking hand into a held rock-horns pose, then resume playing."""
    sx, sy = art.JOINTS["near_shoulder"]
    wx, wy = art.JOINTS["near_wrist"]
    a = math.atan2(wy-sy, wx-sx)
    # Arc out to the side and up, rather than crossing the shoulder deck.
    lift = f"({ramp(.06,.35)} - {ramp(.72,.96)})"
    angle = f"({a} + ({math.radians(-63)-a})*({lift}))"
    radius = math.hypot(wx-sx, wy-sy)
    tracks = playing("0", "0", f"8*({lift})", "0")
    tracks.update({
        "near_hand_x": expr(f"{sx-art.CENTER_X} + {radius}*cos({angle})"),
        "near_hand_y": expr(f"{sy-art.GROUND_Y} + {radius}*sin({angle})"),
        "near_hand_pitch": expr(f"-65*({lift}) if t < .30 or t > .77 else 0"),
        "pick_grip_vis": expr("0 if .30 <= t <= .77 else 1"),
        "rock_horns_vis": expr("1 if .30 <= t <= .77 else 0"),
    })
    return dict(loop=False, frames=24, duration_ms=65, channels=tracks)


# Keep the existing rows and loop semantics. The phase-transition solo
# now includes a windmill; standalone flourishes are available by name.
CLIPS = {
    "idle": clip(True, 8, 110, "3*sin(tau*t)", "7*sin(2*tau*t)", "4*sin(2*tau*t)"),
    "strum": clip(False, 8, 80, "0",
                  f"18*{ramp(0.0,0.4)} - 29*{ramp(0.4,0.55)} + 11*{ramp(0.7,1.0)}",
                  f"-12*{ramp(0.0,0.4)} + 24*{ramp(0.4,0.55)} - 12*{ramp(0.7,1.0)}",
                  "1 if 0.45 < t < 0.8 else 0"),
    "riff": clip(True, 8, 70, "34*sin(tau*t)", "9*sin(3*tau*t)", "8*sin(2*tau*t)"),
    "solo": windmill(True, 40, 50, .08, .70),
    "outro": clip(True, 8, 160, "8*sin(tau*t)", "6*sin(tau*t)", "8+2*sin(tau*t)"),
    "hurt": clip(False, 4, 80, "0", "16*sin(pi*t)", "-14*sin(pi*t)", "1 if 0.2 < t < 0.8 else 0"),
    "feedback": clip(True, 6, 90, "0", "2*sin(3*tau*t)", "-9+3*sin(3*tau*t)", "1"),
    "windmill": windmill(False, 28, 45, .05, .90),
    "rock_salute": rock_salute(),
}


# Secondary music hardware animation is independent of the playing pose.
# These are normalized-time demonstration envelopes, not a song clock.
# The runtime can address the published tracks without altering the chassis.
# Limit the diaphragm to 44*1.06 < the 47px stationary surround.
def music_channels(clip_name: str, clip: dict) -> dict:
    energy = {"idle": .35, "strum": .85, "riff": .7, "solo": .95,
              "outro": .18, "hurt": .4, "feedback": 1.,
              "windmill": .9, "rock_salute": .65}[clip_name]
    loop = clip["loop"]
    def envelope(hits, phase):
        wave = f"(0.5 + 0.5*cos(tau*({hits}*t-{phase})))**3"
        return wave if loop else f"({wave})*sin(pi*t)**2"
    tracks = {}
    for i, name in enumerate(art.SPEAKERS):
        pulse = envelope(2 if i >= 2 else 4, (.0,.5,.0,.25)[i])
        tracks[f"bone.{name}.scale_y"] = expr(f"1 + {energy}*(.12*({pulse})-.06)")
        tracks[f"{name}_light"] = expr(f".025 + {energy}*.6*({pulse})")
    for i, name in enumerate(art.METERS):
        pulse = envelope(2+i*2, .1+i*.3)
        tracks[name] = expr(f"-50 + {energy}*(12+52*({pulse}))")
        tracks[f"{name}_light"] = expr(f".025 + {energy}*.30*({pulse})")
    for i, name in enumerate(art.VALVES):
        tracks[f"{name}_light"] = expr(f".08 + {energy}*.8*({envelope(2,i*.25)})")
    tracks["antenna_light"] = expr(f".025 + {energy}*.9*({envelope(1,0)})")
    tracks["volume_knob"] = expr(f"{12 if clip_name in ('solo','windmill','feedback') else 0}*({envelope(1,.5)})")
    return tracks


for name, row in CLIPS.items():
    row["channels"].update(music_channels(name, row))


def build() -> dict:
    joints = art.JOINTS
    cx = joints["pelvis"][0]
    bones = []
    # The arm axes point from one joint to the next. Convert the child
    # offsets to each parent's local frame for the shared IK solver.
    world_angles = {}
    lengths = {}
    for side in ("far", "near"):
        sh, el, wr = (joints[f"{side}_{name}"] for name in ("shoulder", "elbow", "wrist"))
        for bone, start, end in ((f"{side}_arm_u", sh, el), (f"{side}_arm_l", el, wr)):
            dx, dy = end[0]-start[0], end[1]-start[1]
            world_angles[bone] = math.degrees(math.atan2(dy, dx))
            lengths[bone] = math.hypot(dx, dy)
    for name, (parent, at) in art.BONES.items():
        x, y = joints[at]
        parent_angle = world_angles.get(parent, 0.0)
        angle = world_angles.get(name, 0.0)
        if parent:
            px, py = joints[art.BONES[parent][1]]
            dx, dy = x-px, y-py
            rad = math.radians(parent_angle)
            offset = [dx*math.cos(rad)+dy*math.sin(rad), -dx*math.sin(rad)+dy*math.cos(rad)]
        else:
            offset = [x-cx, y-art.GROUND_Y]
        bones.append({"name": name, "parent": parent or None, "offset": [round(v*SCALE,6) for v in offset],
                      "length": round(lengths.get(name,0)*SCALE,6), "rest_angle": round(angle-parent_angle,6)})
    parts = []
    for group, _label, part, bone, z, channel in art.LAYERS:
        x, y = joints[art.BONES[bone][1]]
        entry = {"name": part, "bone": bone, "z": z, "kind": "sprite", "include": [group],
                 "pivot": [x,y], "rest_angle": round(world_angles.get(bone,0.0),6)}
        if channel:
            entry["opacity_channel"] = channel
            entry["opacity_default"] = int(channel == "pick_grip_vis")
        parts.append(entry)
    chains = []
    for side in ("far", "near"):
        sh, el, wr = (joints[f"{side}_{name}"] for name in ("shoulder", "elbow", "wrist"))
        cross = (wr[0]-sh[0])*(el[1]-sh[1]) - (wr[1]-sh[1])*(el[0]-sh[0])
        chains.append(dict(upper=f"{side}_arm_u", lower=f"{side}_arm_l", end=f"{side}_hand",
                           channel_prefix=f"{side}_hand", rest_x=wr[0]-art.CENTER_X,
                           rest_y=wr[1]-art.GROUND_Y, rest_pitch=0.0, bend=1 if cross < 0 else -1))
    return {
        "name": "full_stack",
        "frame": FRAME,
        "svg_source": {"path": "../../../../data/characters/full_stack/full_stack.svg", "view": art.VIEW, "ref_dpi": 25.4,
                       "scale": SCALE},
        "sprite_tuning": {"collision_scale": 1.0, "frame_sample_inset": 1},
        "palette": {},
        "bones": bones,
        "parts": parts,
        "ik_legs": [],
        "ik_chains": chains,
        "clips": CLIPS,
    }


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf8")
    tmp.replace(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    for changed in install_repo_metadata(ROOT):
        print(f"catalog {Path(changed).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
