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


def pulse(cycles, phase=0.0, sharpness=3):
    """Periodic attack/release in normalized clip time."""
    return f"(0.5+0.5*cos(tau*({cycles}*t-{phase})))**{sharpness}"


def fret_pattern(frets):
    """Hold each note, and move between frets only at note changes."""
    positions = [art.fret_position(fret) for fret in frets]
    out = str(positions[0])
    for i, (a,b) in enumerate(zip(positions, positions[1:]), 1):
        boundary = i/(len(positions)-1)
        out += f" + ({b-a})*{ramp(boundary-.10, boundary-.025)}"
    return f"({out})"


def playing(fret, pick, nod, cycles=2, *, slap=False, pitch="0"):
    """String contacts are in the bass frame; arm lengths and IK are shared."""
    x0,y0 = art.BASS_HEEL
    dx,dy = art.BASS_NECK_DIRECTION
    length = math.hypot(dx,dy)
    ux,uy = dx/length,dy/length
    nx,ny = -uy,ux
    px,py = art.PICK_WRIST
    index = pulse(cycles,.25,3)
    middle = pulse(cycles,.75,3)
    return {
        "far_hand_x": expr(f"{x0-art.CENTER_X} + {ux}*({fret})"),
        "far_hand_y": expr(f"{y0-art.GROUND_Y} + {uy}*({fret})"),
        "near_hand_x": expr(f"{px-art.CENTER_X} + {nx}*({pick})"),
        "near_hand_y": expr(f"{py-art.GROUND_Y} + {ny}*({pick})"),
        "near_hand_pitch": expr(pitch),
        "robot_head": expr(f"(8/14)*({nod})"),
        "pick_index": expr(f"26*({index})"),
        "pick_middle": expr(f"-22*({middle})"),
        "pick_grip_vis": expr("0" if slap else "1"),
        "slap_vis": expr("1" if slap else "0"),
        "rock_horns_vis": expr("0"),
    }


def row(loop, frames, duration_ms, tracks):
    return dict(loop=loop, frames=frames, duration_ms=duration_ms, channels=tracks)


def pluck(fret, cycles=2, nod="4*sin(2*tau*t)"):
    # The fingers do most of the work. The palm moves less than 2 px.
    return playing(fret, f"1.4*sin(tau*{cycles}*t)", nod, cycles,
                   pitch=f"2.5*sin(tau*{cycles}*t)")


def slap(fret, cycles=2, nod="8*sin(2*tau*t)"):
    # Short thumb strike toward the low string, then a slower recovery.
    hit = pulse(cycles,.36,5)
    return playing(fret, f"10 - 8*({hit})", nod, cycles, slap=True,
                   pitch=f"-7 + 10*({hit})")


def windmill(loop, frames, duration_ms, start, stop, *, groove_cycles=0):
    """One complete sweep. The hand returns to the pickup after the flourish."""
    sx,sy = art.JOINTS["near_shoulder"]
    wx,wy = art.PICK_WRIST
    radius = math.hypot(wx-sx,wy-sy)
    start_angle = math.atan2(wy-sy,wx-sx)
    phase = ramp(start,stop)
    angle = f"({start_angle} - tau*({phase}))"
    # Extend the arm as it sweeps outward, then fold back to its playing pose.
    reach = f"({radius} + 31*sin(pi*({phase}))**2)"
    hold = f"({ramp(max(0,start-.025),start)} - {ramp(stop,min(1,stop+.035))})"
    fret = fret_pattern((5,7,4,5)) if groove_cycles else str(art.fret_position(5))
    pick = f"1.4*sin(tau*{groove_cycles}*t)*(1-({hold}))"
    pitch = f"2.5*sin(tau*{groove_cycles}*t)*(1-({hold}))"
    tracks = playing(fret,pick,"8*sin(2*tau*t)", max(1,groove_cycles),pitch=pitch)
    dx,dy = art.BASS_NECK_DIRECTION
    length = math.hypot(dx,dy)
    nx,ny = -dy/length,dx/length
    tracks.update({
        "near_hand_x": expr(f"{sx-art.CENTER_X} + {reach}*cos({angle}) + {nx}*({pick})"),
        "near_hand_y": expr(f"{sy-art.GROUND_Y} + {reach}*sin({angle}) + {ny}*({pick})"),
        "near_hand_pitch": expr(f"({pitch}) - 360*({phase})"),
        "pick_index": expr(f"26*({pulse(max(1,groove_cycles),.25,3)})*(1-({hold}))"),
        "pick_middle": expr(f"-22*({pulse(max(1,groove_cycles),.75,3)})*(1-({hold}))"),
    })
    return row(loop,frames,duration_ms,tracks)


def rock_salute():
    """Raise the picking hand into a held rock-horns pose, then resume."""
    sx,sy = art.JOINTS["near_shoulder"]
    wx,wy = art.PICK_WRIST
    a = math.atan2(wy-sy,wx-sx)
    lift = f"({ramp(.06,.35)} - {ramp(.72,.96)})"
    angle = f"({a} + ({math.radians(-63)-a})*({lift}))"
    radius = math.hypot(wx-sx,wy-sy)
    tracks = playing(str(art.fret_position(5)),"0",f"8*({lift})")
    tracks.update({
        "near_hand_x": expr(f"{sx-art.CENTER_X} + {radius}*cos({angle})"),
        "near_hand_y": expr(f"{sy-art.GROUND_Y} + {radius}*sin({angle})"),
        "near_hand_pitch": expr(f"-65*({lift}) if t < .30 or t > .77 else 0"),
        "pick_grip_vis": expr("0 if .30 <= t <= .77 else 1"),
        "rock_horns_vis": expr("1 if .30 <= t <= .77 else 0"),
    })
    return row(False,24,65,tracks)


FIVE = str(art.fret_position(5))
RIFF = fret_pattern((5,7,4,5))
# Keep existing encounter-facing row names. Normal playing dominates every
# repeating row. Only the inter-phase solo has a sweep: one in six seconds,
# near the beginning, then regular plucking. The separate flourish is also
# available for explicit choreography. No changes to the encounter code.
CLIPS = {
    "idle": row(True,32,60,pluck(fret_pattern((5,5,7,5)),2)),
    "strum": row(False,16,40,playing(FIVE,
        f"10*{ramp(0,.35)} - 8*{ramp(.35,.48)} - 2*{ramp(.68,1)}",
        f"-8*{ramp(0,.35)} + 16*{ramp(.35,.48)} - 8*{ramp(.68,1)}",
        slap=True,pitch=f"-7*{ramp(0,.35)}+10*{ramp(.35,.48)}-3*{ramp(.68,1)}")),
    "riff": row(True,24,50,slap(RIFF,2)),
    "solo": windmill(True,100,60,.04,.23,groove_cycles=6),
    "outro": row(True,24,80,pluck(fret_pattern((5,4,5)),1,"6+2*sin(tau*t)")),
    "hurt": row(False,8,40,playing(FIVE,"4*sin(pi*t)","-14*sin(pi*t)",1)),
    "feedback": row(True,20,50,pluck(FIVE,2,"-6+3*sin(3*tau*t)")),
    "windmill": windmill(False,28,45,.05,.90),
    "rock_salute": rock_salute(),
    "slap": row(True,24,60,slap(FIVE,2)),
    "pick": row(True,24,60,pluck(FIVE,2)),
}


# These channels are preview choreography, not an audio playback clock.
# The same named hardware and finger tracks are available for music cues.
def music_channels(clip_name, clip):
    energy = {"idle": .40, "strum": .85, "riff": .7, "solo": .9,
              "outro": .18, "hurt": .4, "feedback": 1., "windmill": .9,
              "rock_salute": .65, "slap": .7, "pick": .4}[clip_name]
    loop = clip["loop"]
    # Hardware pulses follow a plausible playing cadence, not clip length.
    beats = max(1, round(clip["frames"]*clip["duration_ms"]/480))
    def envelope(hits, phase):
        wave = pulse(hits,phase,3)
        return wave if loop else f"({wave})*sin(pi*t)**2"
    tracks = {}
    for i,name in enumerate(art.SPEAKERS):
        hit = envelope(beats if i>=2 else beats*2,(0,.5,0,.25)[i])
        # Moving paper cone, fixed basket. No emitted light.
        tracks[f"bone.{name}.scale_y"] = expr(f"1 + {energy}*(.12*({hit})-.06)")
    for i,name in enumerate(art.METERS):
        hit = envelope(beats+i,.1+i*.3)
        tracks[name] = expr(f"-50 + {energy}*(12+52*({hit}))")
        tracks[f"{name}_light"] = expr(f".12 + {energy}*.22*({hit})")
    for i,name in enumerate(art.VALVES):
        tracks[f"{name}_light"] = expr(f".16 + {energy}*.65*({envelope(beats,i*.25)})")
    tracks["antenna_light"] = expr(f".08 + {energy}*.65*({envelope(max(1,beats//2),0)})")
    # The volume knob stays still in ordinary playing; its named track is
    # still available when a director deliberately turns it.
    tracks["volume_knob"] = expr("0")
    for i,name in enumerate(art.ROBOT_EYES):
        if clip_name == "hurt":
            light = ".68 - .53*sin(pi*t)**2"
        elif clip_name == "feedback":
            light = f".86+.14*({pulse(beats,.09*i,2)})"
        else:
            # A small difference in timing between incandescent bulbs. Keep
            # a visible hot filament in the glass, not a flat face halo.
            light = f".48 + {energy}*.44*({pulse(max(1,beats//2),.08*i,2)})"
        tracks[name+"_light"] = expr(light)
    return tracks


for name,clip_data in CLIPS.items():
    clip_data["channels"].update(music_channels(name,clip_data))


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
