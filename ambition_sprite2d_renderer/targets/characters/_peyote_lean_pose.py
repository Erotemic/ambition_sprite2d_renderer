"""The body of Peyote Lean in 3D, and his poses on it.

The clips come from the motion library of the character generator
(``chargen.motion``), built on a figure with HIS joints: the lengths of his
character sheet. ``joints`` puts one pose on that body, in sheet units (``x``
to his left, ``y`` down from the ground, ``z`` forward), and a ``Camera``
shows the joints on the picture plane. One camera draws a limb and what hangs
from it, so no part comes off its joint.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Dict, Tuple

from ...chargen.body import build
from ...chargen.motion import Clip, Kit, build_library, pose_at
from ...chargen.pose3d import Foot, Pose, RestFrame, solve_reachable3
from ...chargen.spec import CharacterSpec

Vec3 = Tuple[float, float, float]
Point = Tuple[float, float]

#: Centimetres per sheet unit: he stands 198 cm to the crown of his hat.
CM = 198.0 / 1290.0
HIP = 676.0
THIGH, SHIN, ANKLE = 290.0, 335.0, 60.0
UPPER, FORE = 226.0, 188.0
#: The turn of his standing trunk: the hips lead and the shoulders lie back.
SLOUCH = -14.0
WAIST: Vec3 = (0.0, -HIP - 45.0, 0.0)

_REST: Dict[str, Vec3] = {
    "waist": WAIST,
    "neck_base": (0.0, -1046.0, -60.0),
    "neck": (0.0, -1090.0, -40.0),
}
for _side, _sign in (("right", -1.0), ("left", 1.0)):
    _REST.update({
        f"{_side}_shoulder": (_sign * 153.0, -988.0, -78.0),
        f"{_side}_elbow": (_sign * 175.0, -765.0, -106.0),
        f"{_side}_wrist": (_sign * 168.0, -586.0, -50.0),
        f"{_side}_handtip": (_sign * 166.0, -480.0, -20.0),
        f"{_side}_hip": (_sign * 66.0, -HIP, 0.0),
        f"{_side}_knee": (_sign * 72.0, -HIP + 288.0, 30.0),
        f"{_side}_ankle": (_sign * 72.0, -ANKLE, 0.0),
        f"{_side}_toe": (_sign * 72.0, 0.0, 130.0),
    })


@lru_cache(maxsize=1)
def figure():
    """The generator's figure with his joints. Its own surface is not drawn."""
    spec = CharacterSpec.from_dict({"schema": "ambition-chargen-v1", "name": "Peyote Lean", "base": "slim_male", "seed": 1872,
                                    "body": {"height_cm": 198}})
    fig = build(spec)
    return replace(fig, joints={**fig.joints, **{k: tuple(v * CM for v in p) for k, p in _REST.items()}})


@dataclass(frozen=True)
class Camera:
    """``fore``: how much of a move forward shows across the picture.
    ``side``: how far his left shows to the right of it."""

    name: str
    fore: float
    side: float

    def see(self, p: Vec3) -> Point:
        return (p[2] * self.fore + p[0] * self.side, p[1])


def _pitch(v: Vec3, degrees: float) -> Vec3:
    """``v`` tipped forward."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return (v[0], v[1] * c + v[2] * s, v[2] * c - v[1] * s)


def _roll(v: Vec3, degrees: float) -> Vec3:
    """``v`` tipped to his left."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[1] * c + v[0] * s, v[2])


def _plus(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _minus(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _su(v: Vec3) -> Vec3:
    return (v[0] / CM, v[1] / CM, v[2] / CM)


def sole(degrees: float) -> float:
    """How far the lowest point of a boot is below its ankle, the toe turned
    down by ``degrees``."""
    a = math.radians(degrees)
    return max(ANKLE * math.cos(a) + z * math.sin(a) for z in (-18.0, 172.0))


def boot_pitch(joint: Dict[str, Vec3], side: str) -> float:
    """The turn of a boot, toe down, in his own side view."""
    ankle, toe = joint[f"{side}_ankle"], joint[f"{side}_toe"]
    return math.degrees(math.atan2(toe[1] - ankle[1], toe[2] - ankle[2]) - math.atan2(ANKLE, 130.0))


def joints(pose: Pose) -> Dict[str, Vec3]:
    """The joints of ``pose`` in sheet units from the ground under him."""
    hips = (0.0, -HIP, 0.0)
    root = _su(pose.root)

    def pelvis(p: Vec3) -> Vec3:
        return _plus(_plus(hips, root), _pitch(_minus(p, hips), pose.spin))

    def trunk_way(v: Vec3) -> Vec3:
        return _pitch(_roll(_pitch(v, pose.lean), pose.side), pose.spin)

    def trunk(p: Vec3) -> Vec3:
        return _plus(pelvis(WAIST), trunk_way(_minus(p, WAIST)))

    out = {"hips": pelvis(hips), "waist": pelvis(WAIST), "neck": trunk(_REST["neck"]), "neck_base": trunk(_REST["neck_base"])}
    rest = RestFrame(figure())
    for side in ("right", "left"):
        shoulder = trunk(_REST[f"{side}_shoulder"])
        hand = pose.hands.get(side) or rest.rest_hand(side)
        elbow, wrist = solve_reachable3((0.0, 0.0, 0.0), _su(hand.at), UPPER, FORE, hand.pole)
        out[f"{side}_shoulder"] = shoulder
        out[f"{side}_elbow"] = _plus(shoulder, trunk_way(elbow))
        out[f"{side}_wrist"] = _plus(shoulder, trunk_way(wrist))
        if hand.item is not None:
            out[f"{side}_item"] = trunk_way(hand.item)
        hip = pelvis(_REST[f"{side}_hip"])
        foot = pose.feet.get(side) or Foot()
        if foot.body:
            ankle = _plus(hip, _pitch(_su(foot.at), pose.spin))
            pole = _pitch(foot.pole, pose.spin)
            toe = pose.spin - foot.toe
        else:
            ankle = _plus(_REST[f"{side}_ankle"], _su(foot.at))
            pole, toe = foot.pole, -foot.toe
            # A boot that rolls on its toe or its heel stands on that point.
            ankle = (ankle[0], min(ankle[1], -sole(toe)), ankle[2])
        knee, ankle = solve_reachable3(hip, ankle, THIGH, SHIN, pole)
        out[f"{side}_hip"], out[f"{side}_knee"], out[f"{side}_ankle"] = hip, knee, ankle
        out[f"{side}_toe"] = _plus(ankle, _pitch(_minus(_REST[f"{side}_toe"], _REST[f"{side}_ankle"]), toe))
    return out


#: The gun hangs at his side, along his leg: degrees above forward.
LOW = -68.0
R, LF = "right", "left"


def _own_clips(k: Kit, lib) -> Dict[str, Clip]:
    """The rows that are his own: he stands with his weight back on one leg
    and a thumb in his belt, walks long and slow with the gun down, runs bent
    low, and shoots with one arm straight out."""

    def gun(fwd, down, out=0.12, item=LOW, pole=(0.5, 0.2, -1.0)):
        return k.hand(R, fwd, down, out, item=item, pole=pole)

    def belt(fwd=0.17, down=0.52, out=0.14):
        return k.hand(LF, fwd, down, out, pole=(1.0, 0.15, -0.35))

    def loose(fwd, down=0.93, out=0.10):
        return k.hand(LF, fwd, down, out, pole=(0.4, 0.2, -1.0))

    stand_feet = dict(rf=k.foot(R, -0.10, out=0.02), lf=k.foot(LF, 0.15, out=0.02))

    def stand(breath=0.0, **kw):
        base = dict(root=(0.0, -0.012 - 0.005 * breath, 0.0), lean=-2.0 + 1.4 * breath, head=(5.0 + 1.6 * breath, 0.0),
                    rh=gun(-0.17 + 0.01 * breath, 0.955 - 0.01 * breath, 0.13), lh=belt(), **stand_feet)
        base.update(kw)
        return k.pose(**base)

    def loop(name, count, ms, pose_of):
        return Clip(name, count, ms, True, [(i / count, pose_of(i / count)) for i in range(count)] + [(1.0, pose_of(0.0))])

    def shot(name, count, ms, keys):
        return Clip(name, count, ms, False, keys)

    def idle(t):
        return stand(0.5 - 0.5 * math.cos(math.tau * t))

    def walk(t):
        c, c2 = math.cos(math.tau * t), math.cos(2 * math.tau * t)
        return k.pose(root=(0.0, -0.022 - 0.014 * c2, 0.0), lean=2.0 + 1.5 * c2, head=(4.0 - 2.5 * c2, 0.0),
                      rf=k.step(R, t, 0.33, 0.13, stance=0.56), lf=k.step(LF, t + 0.5, 0.33, 0.13, stance=0.56),
                      rh=gun(-0.06 - 0.16 * c, 0.94, 0.14, item=LOW - 6.0 * c), lh=loose(0.10 + 0.33 * c, 0.90))

    def run(pose, t):
        swing = math.cos(math.tau * t)
        return replace(pose, lean=pose.lean + 13.0, head=(-pose.lean - 1.0, 0.0),
                       hands={R: gun(-0.42 - 0.16 * swing, 0.74, 0.2, item=-120.0 - 8.0 * swing), LF: pose.hands[LF]})

    runs = [p for _t, p in lib["run"].keys[:-1]]
    n = len(runs)

    def level(lean, reach=0.97, up=0.0):
        """The gun arm along the floor (``up`` degrees above it), whatever the trunk does."""
        a = math.radians(lean + up)
        return k.hand(R, reach * math.cos(a), -reach * math.sin(a), 0.0, item=lean + up, pole=(0.5, 0.8, -0.2))

    duel = dict(rf=k.foot(R, -0.22, out=0.02), lf=k.foot(LF, 0.26, out=0.02))

    def aim(breath=0.0, lean=-5.0, up=0.0, reach=0.97, **kw):
        base = dict(root=(-0.01, -0.045 - 0.003 * breath, 0.0), lean=lean + 0.6 * breath, head=(9.0 - lean * 0.6, 0.0),
                    rh=level(lean + 0.6 * breath, reach, up), lh=belt(0.05, 0.56, 0.2), face="determined", **duel)
        base.update(kw)
        return k.pose(**base)

    def hip(t, step=0.0):
        """Squared up: low on bent knees, the gun level at the hip, the far hand
        out to fan the hammer."""
        s, c = math.sin(math.tau * t), math.cos(math.tau * t)
        return k.pose(root=(0.01 * step * s, -0.07 - (0.004 if not step else -0.006) * s, 0.0),
                        lf=k.foot(LF, 0.27 + 0.05 * step * c, step * max(0.0, -s) * 0.07, 0.02),
                        rf=k.foot(R, -0.23 - 0.05 * step * c, step * max(0.0, s) * 0.07, 0.02),
                        lean=6.0 + 1.5 * s, head=(1.0 - s, 0.0),
                        rh=gun(0.30 + 0.02 * c, 0.62 + 0.01 * s, 0.12, item=6.0, pole=(0.5, 0.0, -1.0)),
                        lh=k.hand(LF, 0.34, 0.42 + 0.02 * s, 0.10, pole=(1.0, 0.3, -0.2)), face="determined")

    def talk(t):
        s, c = math.sin(math.tau * t), math.cos(math.tau * t)
        return stand(0.4, head=(4.0 + 5.0 * s, 0.0), lean=-2.0 + 1.5 * c,
                     lh=k.hand(LF, 0.44 + 0.06 * c, 0.42 - 0.10 * s, 0.16, pole=(0.9, 0.6, -0.3)))

    def gun_arm(name, first, rest):
        """A clip of the library with the gun arm at ``first`` in its first key
        and ``rest`` in the others (None: as in the library); a loop ends as it
        starts."""
        clip = lib[name]
        last = len(clip.keys) - 1
        hands = [first if i == 0 or (i == last and (clip.loop or name == "hurt")) else rest for i in range(last + 1)]
        return replace(clip, keys=[(t, replace(p, hands={**p.hands, R: h or p.hands[R]})) for (t, p), h in zip(clip.keys, hands)])

    kick = aim(lean=-13.0, up=24.0, reach=0.84, root=(-0.02, -0.05, 0.0), head=(16.0, 0.0))
    settle = aim(lean=-8.0, up=8.0, reach=0.93)
    reach_out = stand(0.5, lean=9.0, head=(8.0, 0.0), root=(0.02, -0.03, 0.0), lh=k.hand(LF, 0.88, 0.30, 0.05, pole=(0.5, 0.8, -0.2)))
    club_wind = k.pose(root=(-0.042, -0.08, 0.0), lean=-12.0, head=(12.0, 0.0), rf=k.foot(R, -0.24, 0.0, toe=-18), lf=k.foot(LF, 0.28, toe=0),
                         rh=gun(-0.18, -0.66, 0.35, item=118.0, pole=(0.9, 0.2, -0.5)), lh=k.hand(LF, 0.5, 0.35, 0.2), face="angry")
    club_lift = replace(club_wind, lean=-3.0, hands={**club_wind.hands, R: gun(-0.60, 0.42, 0.35, item=66.0)})
    club_hit = k.pose(root=(0.072, -0.09, 0.0), lean=24.0, head=(-12.0, 0.0), rf=k.foot(R, -0.24, 0.04, toe=-28), lf=k.foot(LF, 0.28, toe=0),
                        rh=gun(0.92, 0.10, 0.02, item=52.0, pole=(0.3, 0.8, -0.2)), lh=k.hand(LF, -0.2, 0.55, 0.3), face="angry")
    club_through = k.pose(root=(0.083, -0.10, 0.0), lean=27.0, head=(-12.0, 0.0), rf=k.foot(R, -0.24, 0.03, toe=-24), lf=k.foot(LF, 0.28, toe=0),
                            rh=gun(0.58, 0.68, -0.08, item=-8.0), lh=k.hand(LF, -0.15, 0.6, 0.3), face="angry")
    skid = k.pose(root=(-0.03, -0.075, 0.0), lean=-20.0, head=(16.0, 0.0), rf=k.foot(R, 0.34, toe=-22), lf=k.foot(LF, -0.10, toe=4),
                  rh=gun(-0.35, 0.72, 0.3, item=-60.0), lh=k.hand(LF, 0.55, 0.30, 0.35))
    out = {
        "idle": loop("idle", 8, 120, idle),
        "walk": loop("walk", 8, 100, walk),
        "run": loop("run", 8, 75, lambda t: run(runs[round(t * n) % n], t)),
        "skid": shot("skid", 4, 60, [(0.0, run(runs[0], 0.0)), (0.45, skid), (1.0, skid)]),
        "aim": loop("aim", 6, 100, lambda t: aim(0.5 - 0.5 * math.cos(math.tau * t))),
        "shoot": shot("shoot", 6, 58, [(0.0, aim()), (0.2, aim()), (0.4, kick), (0.7, settle), (1.0, aim())]),
        "fight_idle": loop("fight_idle", 8, 110, hip),
        "fight_walk": loop("fight_walk", 8, 95, lambda t: hip(t, 1.0)),
        "attack_side": shot("attack_side", 8, 60, [(0.0, hip(0.0)), (0.15, club_lift), (0.30, club_wind), (0.46, club_hit), (0.66, club_through), (1.0, hip(0.0))]),
        "talk": loop("talk", 6, 100, talk),
        "interact": shot("interact", 6, 90, [(0.0, stand()), (0.5, reach_out), (1.0, stand())]),
    }
    # From behind, a hand at the belt buckle is out of sight: both arms hang.
    out["idle_back"] = loop("idle_back", 8, 120, lambda t: replace(idle(t), hands={R: idle(t).hands[R], LF: loose(-0.10, 0.95, 0.13)}))
    # The library throws both hands up at a blow and in a jump. A hand with a gun
    # in it would cross his face, so that arm flies back and the other goes up.
    held, flung = gun(-0.17, 0.95, 0.13), gun(-0.62, 0.60, 0.25, item=-112.0)
    out.update({name: gun_arm(name, a, b) for name, a, b in (
        ("jump", gun(-0.45, 0.76, 0.15, item=-100.0), gun(-0.28, 0.86, 0.15)),
        ("hurt", held, gun(-0.46, 0.74, 0.2, item=-100.0)),
        ("hit_high", held, flung), ("hit_low", held, gun(-0.45, 0.72, 0.25, item=-98.0)), ("hit_air", held, flung),
        ("death", held, None), ("launch_up", held, None), ("launch_horizontal", held, None), ("launch_down", held, gun(-0.34, 0.88, 0.2)),
        ("grabbed", gun(-0.30, 0.86, 0.2), gun(-0.42, 0.80, 0.2)),
    )})
    out["walk_away"] = replace(out["walk"], name="walk_away")
    out["walk_toward"] = replace(out["walk"], name="walk_toward")
    return out


@lru_cache(maxsize=1)
def library() -> Dict[str, Clip]:
    """The clips he moves by: the library's, and his own in their place."""
    lib = build_library(figure(), "gun")
    lib.update(_own_clips(Kit(figure()), lib))
    # These two turn far in little time: more frames over the same time.
    lib["hit_air"] = replace(lib["hit_air"], frames=7, ms=50)
    lib["launch_down"] = replace(lib["launch_down"], frames=13, ms=33)
    return lib


def clip_pose(name: str, t: float) -> Pose:
    return pose_at(library()[name], t, RestFrame(figure()))
