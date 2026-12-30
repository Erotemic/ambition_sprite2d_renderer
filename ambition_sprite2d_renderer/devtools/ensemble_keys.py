"""Generate the four stage fighters' poses in their motion libraries."""
import json
from dataclasses import replace
from math import cos, sin, tau

from ..targets.characters._ensemble_gait import CYCLE_PX, GROUND_ROLL_ROWS
from ..authoring.rig_gameplay_body import gameplay_body_metrics
from .pose_core import Body, Key, load_target, sample, two_bone_ik


# Each guard specifies its arm lines, weight shift, knee bend and stance width.
GUARDS = {
    "performer": ((115, 33, -13), (34, -48, -74), -5, 3, 6),
    "medic": ((56, -58, -42), (15, -54, -32), 13, 10, 12),
    "officer": ((74, -56, -42), (37, -62, -40), 8, 7, 9),
    "director": ((77, 17, -21), (112, 63, 58), 5, 4, 8),
    "power": ((92, -56, -48), (44, -64, -58), 10, 12, 14),
}


def guard(name, at=0):
    near, far, lean, bend, spread = GUARDS[name]
    return Key(at, near, far, lean, 0, drop=bend,
               feet={"near": (-spread, 0, 0), "far": (spread, 0, 0)})


def hang(body, phase, wrist_y):
    # Fix the wrists and let the weight swing below them.
    sway = sin(phase * tau)
    key = Key(phase, torso=-10 + 2*sway, head=-19, lunge=12+1.5*sway,
              drop=-3 + cos(phase*tau), air=True,
              feet={"near": (-14+4*sway, 15, 38), "far": (-5-4*sway, 6, 20)})
    world = body.world(key)
    arms = {}
    for side, forward in (("near", 24), ("far", 36)):
        upper, lower = (world[f"{side}_arm_{i}"] for i in ("u", "l"))
        target = body.root[0] + body.facing * forward, wrist_y
        a, b = two_bone_ik(upper.origin, target, upper.length, lower.length, bend=-body.facing)
        arms[side] = body.fwd_of(a), body.fwd_of(b), -50
    return replace(key, **arms)


def write(body, name, poses, ms, loop=False, template=None):
    named = {}
    if body.library.name == "director_pen_v1":
        names = {
            "idle": {0: "idle"},
            "jab": {1: "jab/anticipation", 2: "jab/contact", 3: "jab/recovery"},
            "grab": {1: "grab/anticipation", 3: "grab/extension", 6: "grab/recovery"},
        }
        named = {i: "humanoid/director/" + pose for i, pose in names.get(name, {}).items()}
    body.write_clip(name, poses, len(poses), ms, loop, template=template, named=named,
                    phase_of=lambda i: i / (len(poses)-1), generator="devtools/ensemble_keys.py")


def stride(body, name, phase, running):
    # During contact the sole moves back by the distance the body travels.
    stance = .375 if running else .5
    travel = CYCLE_PX["run" if running else "walk"]
    feet = {}
    arms = {}
    for side, t in (("near", phase), ("far", (phase + .5) % 1)):
        if t < stance:
            dx, lift, pitch = travel * (stance / 2 - t), 0, 0
        else:
            swing = (t - stance) / (1 - stance)
            dx = -travel * stance / 2 * cos(tau * swing / 2)
            lift = (19 if running else 8) * sin(tau * swing / 2)
            pitch = lift * (3 - 4 * swing)
        # The two ankle origins in a three-quarter view have different offsets.
        offset = body.facing * (body.hip_rest[side][0] - body.ankle_rest[side][0])
        feet[side] = (dx + offset, lift, pitch)
        pump = cos(tau * t) * (47 if running else 25)
        arms[side] = (73 + pump, -20 + pump, -24 + pump)
    bounce = sin(2 * tau * phase)
    return replace(guard(name), at=phase, feet=feet, **arms,
                   torso=(21 if running else 7) + bounce * 3, head=4,
                   drop=(7 + bounce * 5 if running else 4 + bounce * 2))


def rolls(body, name):
    # Angles are relative to the turn. Use leg length to set the ankle path.
    def pose(i, spin, lean, chin, near, far, front, rear):
        feet = {}
        for side, (x, y, pitch) in (("near", front), ("far", rear)):
            length = sum(body.leg[side])
            ax, ay = body.ankle_rest[side]
            hx, hy = body.hip_rest[side]
            feet[side] = (length*x - body.facing*(ax-hx), ay-hy-length*y, pitch)

        # Keep the pen level above the floor as the other hand bears weight.
        if name == "director" and 3 <= i <= 7:
            pen = (-14, -10, 168, 219, 261) if spin > 0 else (-46, -94, -138, -184, -202)
            near = (*near[:2], pen[i-3] - spin)

        def arm(angles):
            return tuple(spin + angle for angle in angles)

        return Key(i/11, arm(near), arm(far), lean, lean+chin, tilt=spin, carried=True, feet=feet)

    ready = guard(name)
    # During the turn each boot moves with its hip. At the end, put it
    # back at the same floor position as in the guard.
    stance = body.world(ready)
    planted = {}
    for side, (dx, lift, pitch) in ready.feet.items():
        hip_x, hip_y = stance[side + "_leg_u"].origin
        rest_x, rest_y = body.hip_rest[side]
        planted[side] = (dx - body.facing*(hip_x-rest_x), lift+hip_y-rest_y, pitch)

    for row, d in zip(GROUND_ROLL_ROWS, (1, -1)):
        # Bend the knees. Put the hands down before the head goes under.
        crouch = pose(2, 0, 31*d, 19, (44, 9, -2), (37, 4, 5), (.13,.62,7), (-.24,.68,13))
        if d > 0:
            reach = pose(3, 42, 29, 36, (41, 23, 15), (43, 27, 16), (.03,.54,24), (-.35,.75,35))
            brace = pose(4, 80, 38, 50, (27,-43,-46), (17,-28,-37), (.16,.29,17), (-.1,.42,30))
        else:
            reach = pose(3, -44, 12, 40, (26,-28,-52), (14,-42,-56), (.35,.54,18), (.05,.66,19))
            brace = pose(4, -88, 37, 50, (11,-91,-133), (9,-107,-136), (.36,.32,21), (.1,.4,20))
        # Carry the weight over the shoulder and back. Open one knee first.
        shoulder = pose(5, 160 if d > 0 else -127, 81, 62, (83,38,31), (77,25,19), (.22,.14,28), (.07,.21,32))
        back = pose(6, 211 if d > 0 else -201, 78, 59, (84,21,11), (81,17,10), (.23,.21,23), (.11,.23,18))
        if d > 0:
            uncoil = pose(7, 262, 48, 28, (72,-8,-3), (69,-13,3), (.32,.42,15), (.03,.32,23))
        else:
            uncoil = pose(7, -268, 38, 42, (13,-38,-23), (27,-17,-25), (.15,.33,27), (-.12,.4,28))
        step = pose(8, 313*d, 29, 16, (64,-6,3), (48,-18,-12), (.19,.55,8), (-.21,.47,24))
        recover = pose(9, 352*d, 27, 4, (53,-6,-23), (45,-8,-26), (.08,.73,6), (-.24,.65,20))
        finish = replace(ready, at=1, tilt=360*d, feet=planted,
                         near=tuple(x+360*d for x in ready.near),
                         far=tuple(x+360*d for x in ready.far))
        keys = [ready, crouch, reach, brace, shoulder, back, uncoil, step, recover, finish]
        clip = "power_" + row if name == "power" else row
        write(body, clip, [sample(keys, i/11) for i in range(12)], 40, template=row)


def steps(body, name):
    for row, ms in (("walk", 65), ("run", 38)):
        write(body, row, [stride(body, name, i/8, row == "run") for i in range(8)], ms, True)
    launch = [replace(stride(body, name, i/8, True), torso=35-3*i, head=12-i)
              for i in range(5)]
    write(body, "dash", [replace(k, at=i/4) for i, k in enumerate(launch)], 38)


def at_ease(body):
    """The Director stands and talks: his weight on the rear leg, his arms down."""
    stand = Key(0, near=(101, 87, 78), far=(84, 70, 62), torso=-2, head=3, lunge=-3, drop=2,
                feet={"near": (-4, 0, 0), "far": (7, 0, 0)})
    poses = []
    for i in range(16):
        breath = sin(tau * i / 16)
        # The shoulders lift the arms a little, and the head follows late.
        poses.append(replace(stand, at=i/16, torso=stand.torso + .9*breath,
                             head=stand.head - 1.1*sin(tau * i/16 - .6), drop=stand.drop - .8*breath,
                             near=(101 + 1.2*breath, 87 + 1.8*breath, 78 + 2*breath),
                             far=(84 - 1*breath, 70 - 1.5*breath, 62 - 1.5*breath)))
    write(body, "casual_idle", poses, 150, True, "idle")


def fighter(body, name):
    stance = guard(name)
    prefix = "power_" if name == "power" else ""
    poses = []
    for i in range(12):
        t = i/12
        breath = sin(t*tau)
        bounce = sin(t*tau*2) if name == "medic" else breath
        poses.append(replace(stance, at=t, torso=stance.torso+2*breath,
                             head=-2*bounce, drop=stance.drop+2*bounce,
                             lunge=2*breath, near=(stance.near[0]+4*bounce,
                             stance.near[1]-6*bounce, stance.near[2]-4*breath)))
    write(body, prefix+"idle", poses, 72 if name == "medic" else 110, True, "idle")

    # The rear arm closes after the lead hand reaches the target.
    reach = {"medic": 14, "director": 9, "performer": 12, "officer": 10, "power": 16}[name]
    load = replace(stance, at=.14, torso=-8, lunge=-4, drop=10, near=(110, -22, -12))
    catch = Key(.32, (4, -11, -6), (37, -16, -32), 25, 3, reach, 12,
                {"near": (-4, 0, 12), "far": (16, 0, 0)}, ease="out")
    close = replace(catch, at=.48, near=(12, -10, -12), far=(0, 6, 12))
    recover = replace(close, at=.73, lunge=4, torso=14, near=(58, -39, -18), far=(36, -29, -32))
    keys = [stance, load, catch, close, recover, replace(stance, at=1)]
    write(body, prefix+"grab", [sample(keys, i/8) for i in range(9)], 44, template="grab")
    if not prefix:
        # The lip is just below the crown of the standing collision box.
        # Let the fingers curl over it while the wrists stay below it.
        doc = body.target._doc()
        size = (doc.frame["width"], doc.frame["height"])
        metrics = gameplay_body_metrics(doc, padding=0, frame_size=size)
        wrist_y = metrics["body_pixel_bbox"]["y"] + 13
        write(body, "ledge_grab", [hang(body, i/8, wrist_y) for i in range(8)], 130, True)


def sequence(body, clip, keys, template=None, count=None, ms=None):
    ref = body.prepared.library.clips[template or clip]
    n = count or ref.frame_count
    write(body, clip, [sample(keys, i/(n-1)) for i in range(n)],
          ms or ref.frame_duration_ms, template=template)


def strike_span(body, clip):
    """The first and last contact poses use the same clock as the trail."""
    spec = json.loads((body.library / "specs" / f"{clip}.spec.json").read_text())
    frames = spec["hitbox"]["active"]
    last = body.prepared.library.clips[clip].frame_count - 1
    return frames[0] / last, frames[-1] / last


def strikes(body, name):
    # The authored effects follow the front wrist or the pen tip.
    ready = guard(name)
    powered = name == "power"
    prefix = "power_" if powered else ""
    distance, lean, depth, support = {
        "performer": (13, 17, 8, (139, 151, 164)),
        "director": (16, 25, 12, (101, 48, 38)),
        "medic": (18, 30, 13, (9, -19, -14)),
        "officer": (12, 20, 10, (72, -62, -53)),
        "power": (21, 32, 17, (10, 1, 0)),
    }[name]
    spread = {"near": (-7, 0, 12), "far": (distance+9, 0, 0)}
    low = replace(ready, torso=-11, head=-5, drop=14, lunge=-6,
                  near=(130, -29, -40), far=(14, -22, -17))
    drive = Key(0, (5, -6, -6), support, lean, 3, distance, depth, spread, ease="out")
    for clip in ("smash_forward", "dash_attack", "jab"):
        start, end = strike_span(body, clip)
        gather = replace(low, at=start*.66)
        impact = replace(drive, at=start)
        if name == "director":
            gather = replace(gather, near=(-145, -108, -162), far=(6, -38, -47))
            impact = replace(impact, near=(-9, -8, -12), far=(60, -11, -10))
        if clip == "jab":
            gather = replace(ready, at=.08)
            impact = replace(impact, near=(5,-10,-8), lunge=6, drop=7, torso=13,
                             feet=ready.feet, far=ready.far)
        elif clip == "dash_attack":
            impact = replace(impact, lunge=10, torso=36, drop=15,
                             feet={"near": (-26, 14, 43), "far": (15, 0, 0)})
        follow = replace(impact, at=end, near=(9, 5, 6), head=7,
                         torso=impact.torso+5, drop=impact.drop+3)
        if name == "director" and clip != "jab":
            follow = replace(follow, near=(15, 11, 23))
        sequence(body, prefix+clip, [ready, gather, impact, follow,
                 replace(follow, at=end+.08, near=(24, 13, 12)),
                 replace(ready, at=1)], clip)

    start, end = strike_span(body, "smash_up")
    up = Key((start + end) / 2, (-37, -66, -70), support, 3, -27, 5, 3, ready.feet, ease="out")
    if name == "director":
        up = replace(up, near=(-7, -55, -71))
    if name=="medic":
        up = replace(up, far=(-55, -80, -69))
    sequence(body, prefix+"smash_up", [ready, replace(low, at=.17, drop=19, torso=24,
             near=(78, 1, -7)), replace(up, at=start, near=(-8,-43,-52)),
             up, replace(up, at=end, torso=-8, near=(-63,-89,-94)),
             replace(ready, at=1)], "smash_up")
    if name not in ("officer", "power"):
        start, end = strike_span(body, "smash_down")
        slam = replace(drive, at=(start + end) / 2, drop=22, torso=40, head=16,
                       near=(28, 50, 55), far=(101, 151, 143))
        if name == "medic":
            slam = replace(slam, far=(45, 61, 53))
        sequence(body, "smash_down", [ready, replace(low, at=start*.68, near=(-59,-82,-95)),
                 replace(slam, at=start, near=(9, 19, 21)), slam,
                 replace(slam, at=end, near=(52, 78, 83)), replace(ready, at=1)])


def long_arm(body, prefix, clip, scale):
    """Extend the forearm art and move the wrist socket by the same length."""
    path = body.clip_path(prefix + clip)
    data = json.loads(path.read_text())
    first, last = strike_span(body, clip)
    length = body.sk.bones["near_arm_l"].length * body.rig_units_per_px
    count = len(data["pose_keys"])
    for key in data["pose_keys"]:
        t = key["frame"] / (count - 1)
        extension = (scale - 1) * max(0, min(1, 1 + (t-first)*7, 1 - (t-last)*4))
        state = key["state"]
        state["parameters"] = {"bone.near_arm_l.scale_y": round(1 + extension, 4)}
        state["bones"]["near_arm_hand"]["position"] = [round(body.facing * length * extension, 4), 0]
    path.write_text(json.dumps(data, indent=2) + "\n")


def officer_moves(body, name):
    prefix = "power_" if name == "power" else ""
    ready = guard(name)
    def bridge(at, lean, height, x, arm):
        return replace(ready, at=at, torso=lean, head=lean-6, drop=height, lunge=x,
                       near=(arm+20, arm-15, arm), far=(arm+26, arm-7, arm))
    sequence(body, prefix+"throw_back", [
        bridge(0, 12, 7, 4, 4), bridge(.12, 26, 19, 3, 25),
        bridge(.33, -6, 3, 0, -45), bridge(.44, -24, 1, 0, -82),
        bridge(.55, -54, 7, -3, -132), bridge(.66, -97, 15, -7, -238),
        bridge(.77, -91, 17, -7, -225), bridge(.89, -39, 14, -4, -155),
        replace(ready, at=1)], "throw_back", 10, 50)
    start, end = strike_span(body, "smash_down")
    low = replace(ready, torso=37, head=23, drop=16, lunge=8,
                  far=(111, 134, 126), near=(18, 24, 27))
    sequence(body, prefix+"smash_down", [
        ready, replace(ready, at=start*.55, near=(-82,-111,-96), torso=-10),
        replace(low, at=start, near=(10, 18, 19)), replace(low, at=end, near=(31, 35, 39)),
        replace(low, at=end+.13, near=(55, 52, 49)), replace(ready, at=1)], "smash_down")
    for clip, scale in [("smash_forward", 3.6), ("smash_up", 2.8), ("smash_down", 3.1)]:
        long_arm(body, prefix, clip, scale)


def signatures(body, name):
    ready = guard(name)
    brace = replace(ready, at=.18, torso=-9, drop=13, lunge=-4,
                    near=(93, -46, -54), far=(41, -71, -73))
    point = Key(.42, (2, -3, -6), (84, 137, 154), 21, 1, 14, 10,
                {"near": (-7, 0, 12), "far": (16, 0, 0)}, ease="out")
    reset = replace(ready, at=1)
    if name == "director":
        # Write a line, mark a target, or cross out the last stroke.
        line = replace(point, at=4/9, near=(-11, -16, -21))
        sequence(body, "special_forward", [ready, brace, line,
                 replace(line, at=.65, near=(14, 8, 12)), reset], "special", 10, 46)
        sequence(body, "special", [ready, replace(brace, near=(37, -52, -69)),
                 point, replace(point, at=.59, near=(6, -28, -38)), reset], ms=52)
        sequence(body, "revise", [ready, replace(point, at=.21, near=(-8, -12, -24)),
                 replace(brace, at=.53, near=(48, -73, -101)), reset], "special", 10, 61)
        sequence(body, "special_up", [ready, brace,
                 replace(point, at=.38, near=(-37, -71, -83), head=-21, drop=0),
                 replace(ready, at=.68, near=(-84, -112, -122), torso=-16), reset],
                 "special", 8, 60)
    elif name == "medic":
        # Apply the dressing to the opposite arm. The pulse lands at mid-clip.
        wrap = replace(ready, at=.34, torso=18, head=32, drop=17,
                       near=(48, -25, -11), far=(33, 11, 0))
        sequence(body, "charge", [ready, wrap, replace(wrap, at=.56,
                 near=(57, -42, -51), far=(51, -21, -25)), reset])
        sequence(body, "special", [ready, brace, replace(ready, at=.52,
                 near=(21, -74, -88), far=(126, 157, 164), head=-27, torso=-15),
                 replace(ready, at=.73, torso=19, drop=13), reset])
        # The barrel follows the elbow and the hand. Lower the shoulder
        # as the elbow opens to keep the point on the same line.
        draw = replace(ready, near=(123, 0, 0), far=(47, -23, -20),
                       torso=-5, lunge=-6, drop=9)
        thrust = replace(point, near=(0, 0, 0), far=(49, -16, -10),
                         lunge=18, drop=22, head=5)
        poses = [ready, draw, replace(draw, near=(83, 0, 0), torso=7),
                 thrust, thrust, replace(draw, near=(67, 0, 0), torso=12),
                 draw, reset]
        level = body.world(thrust)["near_arm_l"].origin[1]
        for i in range(1, len(poses) - 1):
            pose = poses[i]
            dy = level - body.world(pose)["near_arm_l"].origin[1]
            poses[i] = replace(pose, drop=pose.drop + dy)
        write(body, "shoot", [replace(p, at=i/7) for i, p in enumerate(poses)], 60)
    elif name == "performer":
        open_arms = replace(ready, at=.44, near=(145, 194, 203), far=(-9, -53, -63),
                            head=-25, torso=-11, drop=1)
        sequence(body, "special", [ready, brace, open_arms,
                 replace(point, at=.83, near=(-8, -31, -39), far=(162, 171, 174)), reset])
        sequence(body, "shoot", [ready, replace(brace, near=(-61, -92, -95)),
                 replace(point, near=(3, -11, -18), far=(161, 179, 190)), reset])
    elif name == "officer":
        # The front boot takes the load when the car accelerates.
        ride = Key(.2, (132, 157, 162), (34, -48, -52), 22, -6, 6, 19,
                   {"near": (-16, 0, 8), "far": (18, 0, 0)})
        sequence(body, "patrol", [ready, replace(brace, at=.1), ride,
                 replace(ride, at=.41, torso=13, drop=11, near=(116, 180, 186)),
                 replace(ride, at=.63, torso=24, drop=16, far=(14, -38, -48)),
                 replace(ride, at=.82, torso=15, drop=12), reset], "special", 15, 60)
        # Keep the wrist level through the shot. The other hand supports the grip.
        reach = replace(ready, at=2/11, near=(113, 75, 56), far=(48, -72, -80),
                        torso=4, drop=11)
        present = replace(ready, at=4/11, near=(15, -14, 0), far=(71, -59, -25),
                          torso=10, head=4, lunge=2, drop=10)
        kick = replace(present, at=7/11, near=(12, -33, -20), far=(79, -74, -39),
                       torso=2, head=-4, lunge=-2, drop=12)
        sequence(body, "shoot", [ready, reach,
                 replace(reach, at=3/11, near=(65, -46, -14)),
                 present, replace(present, at=6/11), kick,
                 replace(present, at=9/11), replace(reach, at=10/11), reset])
        path = body.clip_path("shoot")
        clip = json.loads(path.read_text())
        for key in clip["pose_keys"]:
            drawn = float(2 <= key["frame"] <= 10)
            key["state"]["parameters"] = {
                "sidearm_vis": drawn, "fist_vis": drawn, "hand_vis": 1.0 - drawn,
            }
        path.write_text(json.dumps(clip, indent=1) + "\n")
        thrust = replace(point, at=.25, near=(-21, -32, -68), far=(15, -13, -49))
        sequence(body, "special", [ready, replace(brace, at=.11), thrust,
                 replace(thrust, at=.48, torso=14, lunge=9, drop=4,
                         near=(-35, -42, -74), far=(21, -7, -55)),
                 replace(ready, at=.74, torso=-6, drop=2, near=(38, -65, -45)), reset], ms=84)


def power_moves(body):
    ready = guard("power")
    load = replace(ready, at=.2, near=(145, 14, -17), far=(26, -62, -60),
                   drop=18, torso=-8, lunge=-5)
    # Lead with the elbow. Turn the wrist over as the hook lands.
    hook = replace(ready, at=.4, near=(18, -22, -16), far=(81, -70, -66),
                   torso=18, lunge=8, drop=14)
    sequence(body, "power_attack_side", [ready, load, hook,
             replace(hook, at=.6, near=(0, -10, -12), lunge=14, torso=26),
             replace(hook, at=.8, near=(-9, -44, -52)), replace(ready, at=1)], "attack_side")
    sequence(body, "power_attack_up", [ready,
             replace(load, near=(90, 9, 3), torso=23, drop=22),
             replace(hook, near=(-18, -60, -64), head=-18, drop=10),
             replace(hook, at=.6, near=(-69, -94, -97), torso=-5, head=-26, drop=2),
             replace(hook, at=.8, near=(-38, -103, -95), torso=-10), replace(ready, at=1)], "attack_up")
    # Fold the knees on the windup and extend the legs through the swing.
    tuck = replace(ready, air=True, feet={"near": (-16, 23, 34), "far": (10, 16, 8)})
    hammer = replace(tuck, at=.6, near=(-8, 8, 14), far=(64, -58, -62),
                     torso=25, head=7, feet={"near": (-24, 12, 47), "far": (15, 8, 21)})
    sequence(body, "power_air_forward", [tuck,
             replace(tuck, at=.2, near=(-125, -91, -83), torso=-21, head=-8),
             replace(tuck, at=.4, near=(-52, -42, -33), torso=4), hammer,
             replace(hammer, at=.8, near=(28, 45, 50), torso=40), replace(tuck, at=1)], "air_forward")
    bent = Key(.28, (48,-76,-75), (40,-79,-70), 23, 15, 1, 18,
               {"near": (-12,0,0), "far": (12,0,0)})
    flex = Key(.57, (148, -102,-96), (23,-73,-74), -9, -12, 0, 7, bent.feet, ease="out")
    clutch = replace(bent, at=.39, near=(50,-115,-70), far=(105,-62,-104))
    tense = replace(clutch, at=.83, torso=31, drop=20, head=24)
    split = replace(flex, near=(157,-149,-157), far=(21,-19,-22))
    sequence(body, "brace", [guard("officer"), clutch, tense,
             replace(clutch, at=1, torso=9, head=4)], "taunt", 10, 42)
    sequence(body, "unbrace", [guard("power"), flex, replace(bent, at=.83),
             replace(guard("officer"), at=1)], "taunt", 10, 42)
    sequence(body, "transform", [replace(guard("officer"), drop=13),
             replace(guard("officer"), at=.45, torso=3, drop=4),
             replace(guard("officer"), at=1)], "taunt", 6, 42)
    sequence(body, "power_transform", [replace(clutch, at=0, torso=9, head=4),
             replace(split, at=.25), replace(flex, at=.55), replace(flex, at=.73),
             replace(guard("power"), at=1)], "taunt", 10, 42)
    path = body.clip_path("power_transform")
    clip = json.loads(path.read_text())
    for key in clip["pose_keys"]:
        key["state"]["parameters"] = {"rag_vis": max(0, min(1, (6-key["frame"])/2))}
    path.write_text(json.dumps(clip, indent=2) + "\n")


def main():
    for name in GUARDS:
        body = Body(load_target("officer" if name == "power" else name))
        if name != "power":
            steps(body, name)
        rolls(body, name)
        fighter(body, name)
        strikes(body, name)
        if name in ("officer", "power"):
            officer_moves(body, name)
        signatures(body, name)
        if name == "director":
            at_ease(body)
        if name == "power":
            power_moves(body)


if __name__ == "__main__":
    main()
