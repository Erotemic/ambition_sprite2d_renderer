"""How Fia holds herself: her standing poses, and what must stay in view."""
from __future__ import annotations

from dataclasses import replace
import math

from ...authoring.secondary_motion import lagged_rotation_track, sample_channel_spec
from ...chargen.motion import Clip, Kit, _cycle

#: Rows in which she lies on the ground, or falls to it, or gets up from it.
LYING_ROWS = frozenset({
    "death", "death_idle", "sleep_start", "sleep", "wake", "knockdown", "prone_face_up", "prone_face_down", "getup", "getup_attack",
})
#: The lowest point of each frame of these rows is on the ground: her head and
#: coat do not go through the floor.
GROUNDED_ROWS = LYING_ROWS | {"getup_roll", "tech_roll"}
#: Rows that move onto the ground as one, so she does not bob: a spin in the air,
#: and a crawl on hands and knees.
WHOLE_ROWS = frozenset({"tumble", "crawl"})


def clear_face(library):
    """Paint her arms below her face in every row. A raised arm goes behind the
    head and in front of the hair and the coat."""
    return {name: replace(clip, keys=[(t, replace(pose, extra={**pose.extra, "clear_face": 1.0})) for t, pose in clip.keys])
            for name, clip in library.items()}


#: Her upward strikes. The near fist goes ahead of her face.
UPWARD_ROWS = frozenset({"attack_up", "smash_up", "air_up", "fia_rising_palm"})
#: Rows in which she hangs, holds on or reels with a hand near her head. Both
#: hands go ahead of her face, each with the elbow below it.
RAISED_ROWS = frozenset({
    "wall_slide", "ledge_hang", "ledge_grab", "ledge_getup", "ledge_roll", "ledge_attack", "grabbed",
    "grabbed_pummel", "grab_escape", "dizzy", "tech", "wall_tech", "ceiling_tech", "throw_down", "shield_break_launch",
})
#: The steepest that a raised arm goes (degrees above forward), and how far
#: forward it reaches at least (arm lengths). A steeper or shorter arm goes
#: behind her head, and the hand then seems to come out of her face or hair.
STEEPEST_REACH, FAR_STEEPEST_REACH, LEAST_REACH = 50.0, 58.0, 0.56


def arms_in_view(library, kit):
    """Keep her raised arms where their full shape shows."""
    def ahead(pose, side, steepest, elbow_down):
        hand = pose.hands[side]
        out, down, forward = (value / kit.A for value in hand.at)
        steep = math.degrees(math.atan2(-down, forward)) - pose.lean
        if elbow_down:
            if down > 0.1:
                return pose
            hand = replace(hand, pole=(math.copysign(.3, out), .85, .15))
        elif down >= 0.0 or steep <= steepest:
            return pose
        reach = math.hypot(down, forward)
        angle = min(steep, steepest)
        if elbow_down:
            reach = min(1.0, max(reach, LEAST_REACH / math.cos(math.radians(angle))))
            out = math.copysign(min(abs(out), .3), out)
        angle = math.radians(angle + pose.lean)
        hand = replace(hand, at=(out * kit.A, -reach * math.sin(angle) * kit.A, reach * math.cos(angle) * kit.A))
        return replace(pose, hands={**pose.hands, side: hand})

    def raised(pose):
        return ahead(ahead(pose, "right", STEEPEST_REACH, True), "left", FAR_STEEPEST_REACH, True)

    def swaying(pose, t):
        # Her arms are apart in front and behind, and they paddle in turn.
        swing = math.sin(math.tau * t)
        hands = {"right": kit.hand("right", -.42, .26 - .20 * swing, .40, pole=(.7, .5, -.5)),
                 "left": kit.hand("left", .60, -.06 + .20 * swing, .34, pole=(.5, .7, -.2))}
        return replace(pose, hands=hands, extra={**pose.extra, "open_right": 1.0, "open_left": 1.0})

    out = dict(library)
    for name, clip in library.items():
        if name in UPWARD_ROWS:
            keys = [(t, ahead(pose, "right", STEEPEST_REACH, False)) for t, pose in clip.keys]
        elif name in RAISED_ROWS:
            keys = [(t, raised(pose)) for t, pose in clip.keys]
        elif name == "teeter":
            keys = [(t, swaying(pose, t)) for t, pose in clip.keys]
        else:
            continue
        out[name] = replace(clip, keys=keys)
    return out


def off_the_floor(library, fig):
    """Raise the poses that lie or tumble. The sheet cuts what is below the
    floor before it puts the row on the ground, so these must start above it."""
    rows = GROUNDED_ROWS | WHOLE_ROWS
    lift = 0.26 * fig.H

    def raised(pose, name):
        turned = 0.5 if name == "crawl" else 1.0 - math.cos(math.radians(pose.spin))
        x, y, z = pose.root
        feet = pose.feet
        if name in LYING_ROWS and pose.spin < -60.0:
            # On her back, the legs rest on the floor under the coat. A shin
            # above the hip would be painted over it.
            feet = {side: replace(foot, at=(foot.at[0], foot.at[1], foot.at[2] - 0.065 * fig.H)) for side, foot in feet.items()}
        return replace(pose, root=(x, y - lift * min(1.0, turned), z), feet=feet)

    return {name: replace(clip, keys=[(t, raised(pose, name)) for t, pose in clip.keys]) if name in rows else clip
            for name, clip in library.items()}


def lie_down(clip):
    """Lay the hair and the coat along the floor with the body."""
    channels = clip["channels"]
    channels["ponytail"] = lagged_rotation_track(
        clip, {"head": .5}, response_seconds=.12, limit=240.0, rest_drivers={"pelvis": -1.25}, rest_limit=240.0)
    for side in ("near", "far"):
        if f"{side}_coat" in channels:
            channels[f"{side}_coat"] = lagged_rotation_track(
                clip, {"torso": .3}, response_seconds=.16, limit=14.0, rest_drivers={"pelvis": .07}, rest_limit=10.0)


def gather_coat(clip, bones, body_height):
    """Shorten the coat when she goes low, so that its hem stays on the floor.

    ``body_height`` is in the units of ``root_y``. The coat is about a quarter
    of it long, and its hem hangs about a quarter of it above the floor. The
    hem is a part of its own: it moves up by what the panel above it loses."""
    length = clearance = 0.257 * body_height
    channels = clip["channels"]
    loop = bool(clip.get("loop", True))
    count = 2 * max(1, int(clip["frames"]))
    drop, spin = (channels.get(name, {"const": 0.0}) for name in ("root_y", "pelvis"))
    for side, margin in (("near", 0.04), ("far", 0.07)):
        if f"{side}_coat" not in channels:
            continue
        keys = []
        for i in range(count + 1):
            t = i / count
            room = clearance + length - sample_channel_spec(drop, t, loop) - margin * body_height
            short = 1.0 - max(.55, min(1.0, room / length))
            upright = max(0.0, math.cos(math.radians(sample_channel_spec(spin, t, loop))))
            keys.append((t, 1.0 - short * upright))
        if min(size for _, size in keys) > 0.995:
            continue
        hem = f"{side}_coat_hem"
        for bone in (f"{side}_coat", hem):
            channels[f"bone.{bone}.scale_y"] = {"keys": [[t, size, "linear"] for t, size in keys]}
        channels[f"bone.{hem}.y"] = {"keys": [[t, (size - 1.0) * bones[hem]["offset"][1], "linear"] for t, size in keys]}


#: The standing gestures that she makes from her own stance.
SOCIAL_ROWS = ("talk", "happy", "interact")


def own_rows(fig, library):
    """The rows that are hers alone: how she stands and falls, and her stance
    under the gestures of ``library``."""
    kit = Kit(fig)
    right, left = "right", "left"

    def fall(breath):
        # The arms are apart, so that each hand has its own outline.
        return kit.air(lean=3.0 + breath, head=(4.0, 0.0), face="determined",
                       rh=kit.hand(right, -.30, .34 - .05 * breath, .46, pole=(.7, .5, -.5)),
                       lh=kit.hand(left, .52, .12 - .05 * breath, .34, pole=(.6, .6, -.4)),
                       rf=kit.bfoot(right, .26, .74, .07, toe=14), lf=kit.bfoot(left, -.20, .84, .09, toe=26),
                       open_right=1.0, open_left=1.0)

    stance = standing_pose(kit)

    def from_stance(pose):
        # The gesture keeps its arm, its face and its nods. An arm at rest, the
        # legs and the lean are hers.
        hands = {side: stance.hands[side] if hand == kit.relax(side) else hand for side, hand in pose.hands.items()}
        head = tuple(a + b for a, b in zip(stance.head, pose.head))
        return replace(pose, root=stance.root, lean=stance.lean + pose.lean, side=stance.side, head=head,
                       hands=hands, feet=stance.feet)

    social = {name: replace(library[name], keys=[(t, from_stance(pose)) for t, pose in library[name].keys])
              for name in SOCIAL_ROWS}

    def waving(swing):
        # The far arm waves, clear of her face. The near hand stays on her hip.
        pose = standing_pose(kit, .5 + .5 * swing, look=(-3.0, 2.0 * swing), sway=.5 * swing)
        hand = kit.hand(left, .50 + .13 * swing, -.52 + .04 * abs(swing), .22, pole=(.35, .9, .1))
        return replace(pose, hands={**pose.hands, left: hand}, face=library["wave"].keys[0][1].face,
                       extra={**pose.extra, "relaxed_left": 0.0, "open_left": 1.0})

    social["wave"] = replace(library["wave"], keys=_cycle([waving(-1.0), waving(0.0), waving(1.0), waving(0.0)]))
    return {**standing_rows(kit), **social, "fall": Clip("fall", 6, 90, True, _cycle([fall(0.0), fall(1.0)]), "side", "air")}


def standing_pose(kit, breath=0.0, *, look=(0.0, 0.0), sway=0.0):
    """The weight on one leg, a hand on her hip, the other arm loose."""
    right, left = "right", "left"
    return kit.pose(
        root=(-0.012 + 0.004 * sway, -0.012 - 0.004 * breath, 0.0), lean=-2.5 + 1.0 * breath, side=2.0 + 0.8 * sway,
        head=(2.5 + look[0] - 0.8 * breath, -3.0 + look[1]),
        rh=kit.hand(right, -0.02 + 0.01 * breath, 0.60 - 0.01 * breath, 0.30, pole=(0.95, 0.15, -0.75), wrist=8),
        lh=kit.hand(left, 0.10 + 0.02 * breath, 0.93, 0.16, pole=(0.25, 0.2, -1.0)),
        rf=kit.foot(right, 0.10, out=0.05, roll=1.0), lf=kit.foot(left, -0.07, out=0.03, roll=1.0),
        relaxed_left=1.0)


def standing_rows(kit):
    """Her idle: she breathes, and she looks up at the player and away."""
    def stand(*args, **kw):
        return standing_pose(kit, *args, **kw)

    keys = _cycle([stand(), stand(0.7, sway=0.5), stand(1.0, look=(-1.5, 1.0), sway=1.0), stand(0.4, look=(-0.5, 0.5), sway=0.4)])
    rows = {name: Clip(name, 8, 140, True, keys, view, "idle") for name, view in (("idle", "front_3q"), ("idle_side", "side"))}
    # From behind, a hand on the hip puts that arm across her back.
    loose = [(t, replace(pose, hands={**pose.hands, "right": kit.hand("right", 0.08, 0.93, 0.20, pole=(0.45, 0.2, -1.0))}))
             for t, pose in keys]
    return {**rows, "idle_back": Clip("idle_back", 8, 140, True, loose, "back_3q", "idle")}
