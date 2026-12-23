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

from ambition_sprite2d_renderer.authoring.rig import two_bone_ik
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


def fret_note_channels(string, fret, finger="fret_index", pressure=1.0):
    """Authoring reference for note-driven performance.

    String 0..3 is low E through G; fret 0 is open. Pressure 0 releases
    all fingers, pressure 1 places the selected fingertip on the string
    inside the requested fret space. Coordinates use the drawn bass, not
    a hand-slide approximation. Open notes use a relaxed first-position
    hand. Return ordinary rig channels; no new runtime schema is needed.
    Unreachable arm configurations raise instead of silently missing notes.
    """
    if not isinstance(string,int) or not 0 <= string < len(art.BASS_OPEN_MIDI):
        raise ValueError(f"invalid bass string {string}")
    if not isinstance(fret,int) or not 0 <= fret <= art.BASS_FRET_COUNT:
        raise ValueError(f"invalid bass fret {fret}")
    if finger not in art.FRET_FINGERS or not 0 <= pressure <= 1:
        raise ValueError("invalid fretting finger or pressure")
    t = art.fret_position(fret or 3)
    string_s = art.bass_string_offset(string,t)
    wrist = art.bass_point(t-art.FRET_FINGERS[finger][0],string_s-art.FRET_WRIST_GAP)
    sh,el,wr = (art.JOINTS[f"far_{key}"] for key in ("shoulder","elbow","wrist"))
    l1,l2 = math.dist(sh,el),math.dist(el,wr)
    if not abs(l1-l2)+.1 < math.dist(sh,wrist) < l1+l2-.1:
        raise ValueError(f"unreachable fretting pose {(string,fret,finger)}")
    tracks = {"far_hand_x": wrist[0]-art.CENTER_X,
              "far_hand_y": wrist[1]-art.GROUND_Y,
              "far_hand_pitch": 0.0}
    for name,(_t,upper,lower) in art.FRET_FINGERS.items():
        # Curl the inactive fingers away from the active contact. Use the
        # existing two-bone solver in the instrument's t,s frame. Bind axes
        # point toward -s in the mirrored hand frame. Reflection reverses
        # the signs of both joint rotations in screen space.
        weight = pressure if name == finger and fret else 0.
        target = (-3*(1-weight), -8*(1-weight) - (art.FRET_WRIST_GAP+art.FRET_BASE_S)*weight)
        a,b = two_bone_ik((0,0),target,upper,lower,bend=-1)
        tracks[name] = -(a+90.)
        tracks[name+"_tip"] = -((b-a+180)%360-180)
    return tracks


def bass_fingerings(midi_note):
    """All reachable (string, fret, finger) candidates for a MIDI pitch.

    Future conductor selects candidates using previous hand position and
    string preference; this function does not transcribe or schedule audio.
    """
    for string,open_pitch in enumerate(art.BASS_OPEN_MIDI):
        fret = midi_note-open_pitch
        if not isinstance(fret,int) or not 0 <= fret <= art.BASS_FRET_COUNT:
            continue
        for finger in (art.FRET_FINGERS if fret else ("fret_index",)):
            try:
                fret_note_channels(string,fret,finger)
            except ValueError:
                continue
            yield string,fret,finger


def fretting_channels(notes,loop):
    """One note per equal time slot: shift, press, hold, release.

    Keyed scalar tracks use the shared rig interpolator. The next note's
    wrist/fingers settle before the picking attack; discrete finger targets
    are exact at held keys, not guaranteed during slides. Repeated identical
    notes tie the fingering instead of repeatedly releasing the string.
    """
    if not notes:
        raise ValueError("empty fretting phrase")
    released = [fret_note_channels(*note,pressure=0.) for note in notes]
    pressed = [fret_note_channels(*note) for note in notes]
    n = len(notes)
    tied_start = loop and notes[-1] == notes[0]
    timeline = [(0.,pressed[0] if tied_start else released[-1] if loop else released[0])]
    for i,(off,on) in enumerate(zip(released,pressed)):
        tied_in = (i > 0 or loop) and notes[i-1] == notes[i]
        tied_out = (i+1 < n or loop) and notes[(i+1)%n] == notes[i]
        timeline.extend((((i+.15)/n,on if tied_in else off),((i+.30)/n,on),
                         ((i+.77)/n,on),((i+1.)/n,on if tied_out else off)))
    return {key:{"keys":[[round(t,8),round(pose[key],7)] for t,pose in timeline]}
            for key in timeline[0][1]}


# These are visual demo phrases, not a transcription of any soundtrack.
# Index, middle, ring and pinky deliberately take different notes.
I,M,R,P = art.FRET_FINGERS
GROOVE = ((1,3,I),(1,5,R),(2,5,M),(1,7,P),
          (1,5,I),(0,5,R),(0,3,I),(1,3,M))
RIFF = ((0,3,I),(0,5,R),(1,5,M),(1,7,P),
        (2,7,I),(1,5,R),(0,5,P),(0,3,I))
SOLO = ((1,5,I),(1,5,I),(1,5,I),(1,5,I),
        (1,7,R),(2,8,M),(2,10,P),(3,9,I),
        (3,12,P),(2,10,R),(1,7,M),(0,5,I))
FRETTING_PATTERNS = {
    "groove": GROOVE[:4], "pick": GROOVE[4:], "riff": RIFF[:4], "slap": RIFF[4:],
    "solo": SOLO, "outro": ((1,5,R),(1,3,I)),
    "strum": ((0,5,R),), "hurt": ((1,5,I),),
    "feedback": ((1,5,I),(1,7,R),(2,7,M),(1,5,P)),
    "windmill": ((1,5,I),), "rock_salute": ((1,5,I),),
}


def playing(pick, nod, cycles=2, *, slap=False, pitch="0"):
    """String contacts are in the bass frame; arm lengths and IK are shared."""
    dx,dy = art.BASS_NECK_DIRECTION
    length = math.hypot(dx,dy)
    ux,uy = dx/length,dy/length
    nx,ny = -uy,ux
    px,py = art.PICK_WRIST
    index = pulse(cycles,.25,3)
    middle = pulse(cycles,.75,3)
    return {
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


def pluck(cycles=2, nod="4*sin(2*tau*t)"):
    # The fingers do most of the work. The palm moves less than 2 px.
    return playing(f"1.4*sin(tau*{cycles}*t)", nod, cycles,
                   pitch=f"2.5*sin(tau*{cycles}*t)")


def slap(cycles=2, nod="8*sin(2*tau*t)"):
    # Short thumb strike toward the low string, then a slower recovery.
    hit = pulse(cycles,.36,5)
    return playing(f"10 - 8*({hit})", nod, cycles, slap=True,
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
    pick = f"1.4*sin(tau*{groove_cycles}*t)*(1-({hold}))"
    pitch = f"2.5*sin(tau*{groove_cycles}*t)*(1-({hold}))"
    tracks = playing(pick,"8*sin(2*tau*t)", max(1,groove_cycles),pitch=pitch)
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
    tracks = playing("0",f"8*({lift})")
    tracks.update({
        "near_hand_x": expr(f"{sx-art.CENTER_X} + {radius}*cos({angle})"),
        "near_hand_y": expr(f"{sy-art.GROUND_Y} + {radius}*sin({angle})"),
        "near_hand_pitch": expr(f"-65*({lift}) if t < .30 or t > .77 else 0"),
        "pick_grip_vis": expr("0 if .30 <= t <= .77 else 1"),
        "rock_horns_vis": expr("1 if .30 <= t <= .77 else 0"),
    })
    return row(False,24,65,tracks)


def resting():
    """Nobody asked it to play. The picking arm hangs at its side, the other
    hand only holds the neck, and it looks round the hall."""
    sx, sy = art.JOINTS["near_shoulder"]
    wx, wy = art.PICK_WRIST
    playing_angle = math.degrees(math.atan2(wy - sy, wx - sx))
    hang = f"(76 + 2.5*sin(tau*t))"
    reach = math.hypot(wx - sx, wy - sy) + 24
    tracks = playing("0", "0")
    # It looks to one side, holds, looks to the other, and holds.
    look = f"(9*({ramp(.10, .18)} - {ramp(.42, .50)}) - 9*({ramp(.58, .66)} - {ramp(.90, .98)}))"
    tracks.update({
        "near_hand_x": expr(f"{sx - art.CENTER_X} + {reach}*cos(pi/180*{hang})"),
        "near_hand_y": expr(f"{sy - art.GROUND_Y} + {reach}*sin(pi/180*{hang})"),
        "near_hand_pitch": expr(f"{hang} - {playing_angle}"),
        "robot_head": expr(f"{look} + 1.2*sin(2*tau*t)"),
        "pick_index": expr("0"),
        "pick_middle": expr("0"),
    })
    return row(True, 48, 110, tracks)


# Keep existing encounter-facing row names. Normal playing dominates every
# repeating row. Only the inter-phase solo has a sweep: one in six seconds,
# near the beginning, then regular plucking. The separate flourish is also
# available for explicit choreography. No changes to the encounter code.
CLIPS = {
    # What it does when there is no song. Its loop of the song is `groove`.
    "idle": resting(),
    "groove": row(True,32,60,pluck(2)),
    "strum": row(False,16,40,playing(
        f"10*{ramp(0,.35)} - 8*{ramp(.35,.48)} - 2*{ramp(.68,1)}",
        f"-8*{ramp(0,.35)} + 16*{ramp(.35,.48)} - 8*{ramp(.68,1)}",
        slap=True,pitch=f"-7*{ramp(0,.35)}+10*{ramp(.35,.48)}-3*{ramp(.68,1)}")),
    "riff": row(True,24,50,slap(2)),
    "solo": windmill(True,100,60,.04,.23,groove_cycles=6),
    "outro": row(True,24,80,pluck(1,"6+2*sin(tau*t)")),
    "hurt": row(False,8,40,playing("4*sin(pi*t)","-14*sin(pi*t)",1)),
    "feedback": row(True,20,50,pluck(2,"-6+3*sin(3*tau*t)")),
    "windmill": windmill(False,28,45,.05,.90),
    "rock_salute": rock_salute(),
    "slap": row(True,24,60,slap(2)),
    "pick": row(True,24,60,pluck(2)),
}


# These channels are preview choreography, not an audio playback clock.
# The same named hardware and finger tracks are available for music cues.
def music_channels(clip_name, clip):
    energy = {"idle": .06, "groove": .40, "strum": .85, "riff": .7, "solo": .9,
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
        elif clip_name == "idle":
            # Its bulbs blink, twice in the loop.
            shut = " + ".join(f"exp(-((t-{at})/.012)**2)" for at in (.30, .76))
            light = f".62*(1 - .9*min(1, {shut}))"
        elif clip_name == "feedback":
            light = f".86+.14*({pulse(beats,.09*i,2)})"
        else:
            # A small difference in timing between incandescent bulbs. Keep
            # a visible hot filament in the glass, not a flat face halo.
            light = f".48 + {energy}*.44*({pulse(max(1,beats//2),.08*i,2)})"
        tracks[name+"_light"] = expr(light)
    return tracks


for name,clip_data in CLIPS.items():
    if name == "idle":
        # The hand is on the neck and presses no string.
        clip_data["channels"].update({key: expr(str(round(value, 7))) for key, value in fret_note_channels(1, 5, I, pressure=0.).items()})
    else:
        clip_data["channels"].update(fretting_channels(FRETTING_PATTERNS[name],clip_data["loop"]))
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
