"""Eve, v2: one clean cartoon drawing (``_eve_v2/drawing.py``) on the moves of her old rig.

``LOOKS`` has her with the hood up and with the hood down; both have the same rows. Her prism accents are flat facets with hard
edges. Each accent is a named part (``prism_*``) over or behind her body, so it is not part of her outline. The clock of a move
drives them: they show the motion, not a hit. The game draws her cloaking.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

from ...authoring import rigdoc
from . import _eve_prism_fx as prism
from . import eve_sculpted as OLD
from ._alice_v3.body import turn
from ._alice_v3.head import smooth
from ._alice_v3.parts import Part
from ._cast.figure import turned
from ._cast.motion import Kept
from ._cast.rig import way
from ._cast.target import TURN, Actor
from ._eve_v2 import airborne, drawing, parts
from ._cast import tuck

TARGET_NAME = "eve_v2"
#: look: if the hood is up
LOOKS = {"eve_v2": True, "eve_v2_hood_down": False}
AWAY = (("quarter", True), ("side", True), ("back", False), ("side", False), ("quarter", False))
FACES = {"calm": "calm", "face_blink_vis": "asleep", **{f"face_brows__{old}_vis": new for old, new in dict(afraid="worried", angry="angry", determined="determined", happy="happy", look_down="determined", look_left="thinking", look_up="determined",
         neutral="calm", pained="pained", smug="sly", surprised="surprised").items()}, **{f"face_mouth__neutral__{m}_vis": n for m, n in dict(a="speak", e="speak", m="calm", o="speak", rest="calm").items()}}
SPEAK = dict(mouth=5, smile=1)
BLINK = (.45, .6)                                   # the part of the idle row with her eyes closed

# ---- how she moves ----------------------------------------------------------------------------------------------------------------

GRIPS = ("grab", "pummel", "throw", "ledge", "item", "tech", "wall", "ceiling")   # rows that hold something: a closed hand is a fist
#: How far the cloak streams behind her in degrees, and how much it waves. Other rows get only what the body leaves behind.
STREAM = dict(idle=(0, 4), walk=(6, 5), run=(40, 6), dash=(52, 5), dash_attack=(26, 0), special_side=(30, 0), fall=(48, 6), jump=(8, 0), double_jump=(0, 0), special_up=(6, 0), skid=(-14, 4), launch_horizontal=(25, 6), tumble=(20, 12), crawl=(8, 4), wall_slide=(25, 5))
#: How many times a wave runs down the cloak in one play of the row.
WAVES = dict(run=1, dash=1, fall=1, wall_slide=1, jump=1, dash_attack=2, special_side=2, launch_horizontal=1, launch_down=1, tumble=2)
#: Rolls on the floor: (how much of the row is the kept clip, where the roll starts, if it goes back). ``tuck`` has the roll.
ROLLS = dict(roll_forward=(0, 0, False), roll_back=(0, 0, True), tech_roll=(0, 0, False), getup_roll=(0, .40, True), ledge_roll=(.26, .08, False))
JOIN = .16                                          # how long a roll takes to come out of its kept start
CHEER = (204, 252)                                  # the raised arm of a victory: beside her hood and not on it
STRIKES_BEHIND, AWAY_FROM_IT = ("air_back",), (36, -12)   # a far hand that strikes behind her: her near arm is in front of her then, so that both hands show
UP_IN_FRONT = ((-20, -70), (-34, -76))              # both hands over her head from the side: they go up in front of her face, not over it
HANDS_UP = {"ledge_grab": .85, "ledge_hang": .85, "throw_up": 1, "throw_down": 1, "ledge_getup": 1, "ledge_roll": 1, "ledge_attack": 1, "tech": 1, "wall_tech": 1, "ceiling_tech": 1, "shield_break_launch": 1, "item_throw": 1, "item_swing": 1, "item_swing_up": 1, "item_swing_down": 1}
OFF_FACE = {**dict.fromkeys(("dizzy", "hit_high", "grabbed", "grabbed_pummel", "grab_escape"), (66, -52)), "hit_air": (20, -14)}   # rows in which the old near arm goes over her face: it is in front of her chest
LEG = sum(math.dist(parts.E.VIEWS['side']['legs'][0][a], parts.E.VIEWS['side']['legs'][0][b]) for a, b in (('hip', 'knee'), ('knee', 'ankle')))
LEFT_BEHIND, BEFORE = 1.3, .07                      # degrees of cloak for each degree of lean in the last part of the clip


#: Her old legs: the thigh, the shin, and where the near hip is from the middle of the hips.
OLD_THIGH, OLD_SHIN, OLD_HIP = 18.2, 20.5, {"quarter": (-4.68, .49), "side": (0, .69), "back": (4.68, .49)}
CROUCH, STRIDE = .84, .9                            # THE place for legs that are too much: how much of the old crouch and of the old stride she keeps
HIGH_KNEE = 50                                      # degrees over straight down: a free thigh that is higher is taken back a little
STRETCH = .9                                       # how far a striking arm is stretched toward the way it reaches
FACE_WAY = (-28, -102)                              # an arm that goes up stays out of the angles between these two: her face is there
BACK_WAY = 170                                      # a far hand that strikes behind her goes this way, so that it comes out past her body
ELBOW = (14, -158)                                  # the arm of an elbow strike: the upper arm goes forward, the forearm folds back


GUARD = (14, -44)                                   # her near arm behind a shield: the hand is in front of her and not over her mouth
FROM_BEHIND = .3                                    # a stride and a swing go away from us in the back view: this much of them is left
#: What must stay over the floor when she rolls or lies: how far up her body from the hips, and how thick it is there, to her front and to her back.
THICK = ((0, 52, 52), (150, 62, 62), (270, 70, 70)); KNEE, FIST = 44, 30
ON_FLOOR = ("roll_", "tech_roll", "ledge_roll", "getup_roll", "prone", "crawl", "death")   # rows in which something always touches the floor
PROPPED = 9                                         # degrees: when she lies on her back, the full hood holds her head up
LAID_BACK = -17                                     # the same with the hood down: her head goes back over the roll of cloth, to the floor
CROWN = ((-8, -146), (26, -128))                    # the top of her curls


def softer(thigh, shin):
    """The legs that no foot on the floor holds."""
    high = 90 - thigh; cut = (high - HIGH_KNEE) * .4 if HIGH_KNEE < high < 150 else 0; return thigh + cut, shin - cut * .4


def past_face(g):
    """The way of a raised arm, moved out of her face. Its way is continuous, and it crosses her face fast."""
    a, b = FACE_WAY; g = turned(g)
    if not b < g < a: return g
    x = min(1.0, (g - a) / (b - a) / .4); x = x * x * (3 - 2 * x); return a + (b - a) * x


class Moves(Kept):
    """Her old clips on her new bones: her feet go where they went, her strikes are stretched, and the cloak lags behind her."""

    hood = True                # False: her head is as big as her hair

    def flat(self, view):
        """The angle of a flat foot in the old rig of this view."""
        return _flat(self.path, view.removesuffix("~"))

    def feet(self, j, view):
        """Where the old feet were: for each leg (x from the middle of the hips, height of the ankle over a flat foot, pitch), in new units."""
        view = view.removesuffix("~"); rest = self._rest(); hx, hy = OLD_HIP[view]; out = []; k = LEG / (OLD_THIGH + OLD_SHIN)
        for n, s in enumerate("nf"):
            a, b = math.radians(j[s + "lu"]), math.radians(j[s + "ll"]); o = 1 if n == 0 else -1; out.append((o * hx + OLD_THIGH * math.cos(a) + OLD_SHIN * math.cos(b), o * hy + OLD_THIGH * math.sin(a) + OLD_SHIN * math.sin(b), turned(j[s + "lf"] - self.flat(view))))
        low = max(y for _, y, _ in out); return [(x * k * STRIDE, (j["foot"] - rest["foot"] + low - y) * k, g) for x, y, g in out]

    def stance(self, j, view):
        """The feet for ``Pose.stance``, or None when they are too far from the floor for that."""
        V = parts.E.VIEWS[view.removesuffix("~")]; legs = V["legs"]; mid = sum(J["hip"][0] for J in legs) / 2; floor = drawing.Shape().floor; out = []
        for n, (R, (x, up, g)) in enumerate(zip(legs, self.feet(j, view))):
            half = R["hip"][0] - mid; a = R["ankle"]; c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); down = max((q - a[0]) * s + (floor - a[1]) * c for q in R["toe"]) - (floor - a[1]); up -= down
            hx = OLD_HIP[view.removesuffix("~")][0] * (1 if n == 0 else -1) * LEG / (OLD_THIGH + OLD_SHIN)
            if view.startswith("back"): x, hx = hx * STRIDE + (x - hx * STRIDE) * FROM_BEHIND, hx
            out.append((R["ankle"][0] - mid + x - hx * STRIDE + j["hip_x"] * self.scale, g, 0 if up < 12 else up))
        return tuple(out)

    def off_floor(self, row, pose, view):
        """How far a body that rolls or lies must go up, so that no part of it is in the floor. In a roll on the floor it also goes down to it."""
        g = math.radians(pose.lean); v = parts.Placed(look("calm"), view.removesuffix("~"), pose); hips = parts.Placed.HIPS + v.root[1]; neck = sum(v.neck) / 2, -4
        low = [hips - up * math.cos(g) + (front if math.sin(g) > 0 else back) for up, front, back in THICK] + [v.move(neck)[1] + turn(q[:2], neck, math.radians(pose.lean * .35 + pose.head))[1] - neck[1] + drawing.LINE / 2 for q in (drawing.HOOD[v.name][0] if self.hood else drawing.loose_hair.NEAR[v.name])] + ([] if self.hood else [v.move(q[:2])[1] for q in drawing.DOWN[v.name][0]]) + [J["knee"][1] + KNEE for J in v.legs] + [v.fist(i)[1] + FIST for i in (0, 1)]; low.append(max(v._sole(J, R) for J, R in zip(v.legs, v.rest_legs))); return max(-1e9 if row.startswith(ON_FLOOR) else 0.0, max(low) - self.floor)

    def stretched(self, row, t, arms):
        """A strike reaches: the arm is nearer to straight while its accent shows."""
        out = list(arms)
        if row.startswith(("shield_hold", "shield_hit", "parry")): out[0] = GUARD
        for limb, k in reaching(row, t):
            i = "nf".index(limb[0]); u, g = out[i]
            if limb[1] == "e": out[i] = (u + turned(ELBOW[0] - u) * k, g + (ELBOW[1] - g) * k)
            elif limb[1] == "h":
                a, b = math.radians(u), math.radians(g); way_ = math.degrees(math.atan2(math.sin(a) + 1.6 * math.sin(b), math.cos(a) + 1.6 * math.cos(b)))
                if i and turned(way_ - 100) > 0 and way_ % 360 < 200: way_ = BACK_WAY
                out[i] = (u + turned(way_ - u) * STRETCH * k, g + turned(way_ - g) * STRETCH * k)
        if row in HANDS_UP:
            for i, goal in enumerate(UP_IN_FRONT):    # only a hand that is up over her shoulder
                S, F = self.reached(out[i]); k = HANDS_UP[row] * max(0.0, min(1.0, (-F[1] - (100 if i else 30)) / 60)); out[i] = tuple(a + turned(b - a) * k for a, b in zip(out[i], goal))
        if row in OFF_FACE:
            k = max(0.0, min(1.0, (abs(turned(out[0][0] - 90)) - 30) / 50)); out[0] = tuple(a + turned(b + .2 * turned(a - b) - a) * k for a, b in zip(out[0], OFF_FACE[row]))
        if row == "victory":
            k = max(0.0, min(1.0, (abs(turned(out[0][0] - 90)) - 40) / 60)); out[0] = tuple(a + turned(b - a) * k for a, b in zip(out[0], CHEER))
        if row in STRIKES_BEHIND:
            k = max([k for limb, k in reaching(row, t) if limb == "fh"], default=0); out[0] = tuple(a + turned(b - a) * k for a, b in zip(out[0], AWAY_FROM_IT))
        u, g = out[0]; way_ = u + turned(g - u) * .6
        if u < 30 and row not in HANDS_UP: d = turned(past_face(way_) - way_); out[0] = (u + d, g + d)
        return tuple(out)

    @staticmethod
    def reached(arm):
        """Her elbow and her fist from her shoulder, for the angles of an arm."""
        u, g = map(math.radians, arm); e = 85 * math.cos(u), 85 * math.sin(u); return e, (e[0] + 126 * math.cos(g), e[1] + 126 * math.sin(g))

    def aloft(self, row, t):
        """A row off the floor with its own body shapes. Her hands and her face are those of the kept clip."""
        old, _, face = self.kept(row, t); q = airborne.at(row, t); up = max(abs(turned(u - 90)) for u, _ in q.arms)
        pose = parts.Pose(lean=q.lean, head=q.head, root=q.root, grounded=False, legs=q.legs, arms=q.arms, hands=old.hands, shrug=26 * max(0.0, min(1.0, (up - 70) / 80)), scarf=q.stream, flare=q.flare, ripple=t * WAVES.get(row, 2) % 1)
        if q.feet: pose = replace(pose, grounded=True, legs=(None, None), stance=tuple((x, 0, 0) for x in q.feet), root=(0, q.dip))
        if q.wrap: pose = replace(pose, wrapped=round(4 * q.wrap) / 4)
        return pose, q.view, face

    def at(self, row, t):
        if row in airborne.KEYS: return self.aloft(row, t)
        if row not in ROLLS: return self.kept(row, t)
        kept, start, back = ROLLS[row]; old, view, face = self.kept(row, t)
        if kept and t <= kept: return old, view, face
        u = start + (1 - start) * (t - kept) / (1 - kept); ball = tuck.at(1 - u if back else u); fields = tuck.pose(ball); k = min(1.0, (t - kept) / JOIN) if kept + start else 1.0; k = k * k * (3 - 2 * k)
        pose = parts.Pose(**fields, wrapped=round(4 * ball.fold * k) / 4)
        if k < 1:                                   # out of the kept clip, joint by joint
            v = parts.Placed(look("calm"), "side", old); mix = lambda a, b: tuple(x + turned(y - x) * k for x, y in zip(a, b)); now = [(way(J["hip"], J["knee"]), way(J["knee"], J["ankle"]), J["pitch"]) for J in v.legs]
            pose = replace(pose, lean=old.lean + turned(pose.lean - old.lean) * k, head=old.head + turned(pose.head - old.head) * k, arms=tuple(map(mix, old.arms, pose.arms)), legs=tuple(map(mix, now, pose.legs)))
        return replace(pose, root=(0, -self.off_floor("roll_", pose, "side"))), view, face

    def kept(self, row, t):
        pose, view, face = super().at(row, t); pose = parts.Pose(**vars(pose)); clip, j = self.data["clips"][row], self.joints(row, t); i = round(max(0.0, min(1.0, t)) * (len(clip["views"]) - 1))
        arms = self.stretched(row, t, pose.arms)
        if view.startswith("back"): arms = tuple((r + turned(u - r) * FROM_BEHIND, r + turned(g - r) * FROM_BEHIND) for (u, g), r in zip(arms, (84, 96)))
        up = max(abs(turned(u - 90)) for u, _ in arms); before = self.joints(row, max(0.0, t - BEFORE))
        base, wave = STREAM.get(row, (0, 0)); base *= max([k for _, k in reaching(row, t)], default=0) if row in prism.LIMBS else 1; lag = LEFT_BEHIND * turned(j["torso"] - before["torso"]); flow = max(-25, min(55, base + wave * math.sin(4 * math.pi * t) + max(-20, min(25, lag))))
        pose = replace(pose, arms=arms, shrug=26 * max(0.0, min(1.0, (up - 70) / 80)), scarf=flow, hands=tuple(self.hand(row, t, k, clip["hands"][i][k]) for k in (0, 1)))
        if pose.grounded: down = (self._rest()["hip_height"] - j["hip_height"]) * self.scale; feet = self.stance(j, view); least = min(up for *_, up in feet) if row.startswith(ON_FLOOR) else 0; pose = replace(pose, stance=tuple((x, g, up - least) for x, g, up in feet), root=(j["hip_x"] * self.scale, down * CROUCH if down > 0 else down))
        else: pose = replace(pose, legs=tuple((*softer(j[s + "lu"], j[s + "ll"]), turned(j[s + "lf"] - self.flat(view))) for s in "nf")); pose = replace(pose, lean=pose.lean + PROPPED * max(0, 1 - abs(turned(pose.lean + 88)) / 25), head=pose.head + (0 if self.hood else LAID_BACK * max(0, 1 - abs(turned(pose.lean + 88)) / 25))); pose = replace(pose, root=(pose.root[0], pose.root[1] - self.off_floor(row, pose, view)))
        if row in WAVES: pose = replace(pose, ripple=t * WAVES[row] % 1)
        if row == "double_jump":                    # she turns over as a ball
            ball, k = tuck.somersault(pose.lean); whole = tuck.pose(ball); mix = lambda a, b: tuple(x + turned(y - x) * k for x, y in zip(a, b))
            if k: pose = replace(pose, head=pose.head + (whole["head"] - pose.head) * k, legs=tuple(map(mix, pose.legs or whole["legs"], whole["legs"])), arms=tuple(map(mix, pose.arms, whole["arms"])), wrapped=round(4 * k) / 4)
        return pose, view, face

    @staticmethod
    def hand(row, t, k, old):
        """Her strikes are open: a palm, or a loose hand behind an elbow. Only what holds something is a fist."""
        if old == "fist": return "fist" if row.startswith(GRIPS) else "loose" if row not in ("walk_away",) else "rest"
        limb = "nf"[k]; strikes = [n for n, *_ in accents(row, t) if n == limb + "h"]
        return "palm" if strikes and old == "open" else "relaxed" if old == "open" else old


@lru_cache(maxsize=None)
def _flat(path, view):
    from collections import Counter
    kept = Kept(path.name, 0, 1); kept.path = path; k = kept.data["joints"].index("nlf"); seen = Counter(j[k] for c in kept.data["clips"].values() for j, v in zip(c["joints"], c["views"]) if v.startswith(view))
    return seen.most_common(1)[0][0] if seen else kept._rest()["nlf"]


# ---- when an accent shows ---------------------------------------------------------------------------------------------------------


def _tables():
    """The old times: (row, accent) -> its keys. An accent is ``rh_flash`` (right hand), ``travel_side_0`` and so on."""
    names = [f"{s}{p}_{k}" for s in "rl" for p in "hfe" for k in ("flash", "fan", "wake", "charge")] + [f"travel_{d}_{n}" for d in ("side", "up") for n in (0, 1)] + [f"toggle_{n}" for n in range(3)]
    rows = (*prism.LIMBS, "special_down", *(r for r in OLD.ROWS if r.startswith("smash_charge"))); clips = {r: {"channels": {}} for r in rows}
    prism.animate(clips, {"parts": [{"opacity_channel": f"eve_prism_{n}_vis"} for n in names]}, OLD.CLOCKS)
    return {r: {n.removeprefix("eve_prism_").removesuffix("_vis"): v["keys"] for n, v in c["channels"].items()} for r, c in clips.items()}


TABLES = _tables()
#: Slip Past strikes later than the old clip did: its accents go with the palm.
TABLES["special_side"] = {name: [(min(1.0, key[0] * 1.6), *key[1:]) for key in keys] for name, keys in TABLES["special_side"].items()}


def level(keys, t):
    for (a, x, *_), (b, y, *_) in zip(keys, keys[1:]):
        if a <= t <= b: return x + (y - x) * (t - a) / max(1e-6, b - a)
    return 0.0


def accents(row, t):
    """What shows at ``t``: (limb, kind, level). A limb is "nh" (near hand), "ff" (far foot), "ne" (near elbow), or "" for her body.
    A level is 1/3, 2/3 or 1: an accent gets smaller and does not fade."""
    out = []
    for name, keys in TABLES.get(row, {}).items():
        x = math.ceil(3 * level(keys, t) - .25) / 3
        if x <= 0: continue
        head, _, kind = name.partition("_")
        out.append(("", name, x) if head in ("travel", "toggle") else ({"r": "n", "l": "f"}[head[0]] + head[1], kind, x))
    return out


def reaching(row, t):
    """The limbs that strike at ``t``, each with how far its strike is, 0 to 1."""
    best = {}
    for name, keys in TABLES.get(row, {}).items():
        head, _, kind = name.partition("_")
        if kind in ("wake", "flash") and row in prism.LIMBS: limb = {"r": "n", "l": "f"}[head[0]] + head[1]; x = min(1.0, 1.3 * level(keys, t)); best[limb] = max(best.get(limb, 0), x * x * (3 - 2 * x))
    return list(best.items())


# ---- the accents ------------------------------------------------------------------------------------------------------------------

VIOLET, BLUE, MINT, GOLD, ROSE = prism.SPECTRUM
EDGE, RIM = prism.IVORY, 2.4                        # the thin bright edge of a facet
UNIT = 58                                           # the size of an accent at a hand
WAKE_STAYS = 4                                      # ticks after the strike
TRAIL, LINKS = .16, 14                               # how long the wake follows a limb, as a part of the clip, and its facets
AROUND = (-640, -640, 1280, 1280)                    # room for the wake of the widest strike


def facet(pts, colour, rim=RIM):
    return f'<path d="{smooth([(x, y, True) for x, y in pts])}" fill="{colour}" stroke="{EDGE}" stroke-width="{rim}" stroke-linejoin="miter" stroke-miterlimit="6"/>'


def spike(g, r0, r1, w, colour):
    """A long flat kite that points away from the middle at ``g`` degrees: from ``r0`` to ``r1``, with half its width ``w``."""
    c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); m = r0 + (r1 - r0) * .35; at = lambda u, v: (u * c - v * s, u * s + v * c)
    return facet([at(r0, 0), at(m, -w), at(r1, 0), at(m, w)], colour)


def flash(k):
    """Five short points at the top of the motion."""
    return "".join(spike(g, .55 * UNIT, UNIT * (1.15 + .35 * k + (.22 if n % 2 == 0 else 0)), UNIT * .2 * (.6 + .4 * k), prism.SPECTRUM[n]) for n, g in enumerate((-62, -31, 0, 31, 62)))


def charge(k):
    """Four diamonds that close round the limb."""
    r = UNIT * (1.25 - .45 * k); return "".join(facet([(r * math.cos(g) + x, r * math.sin(g) + y) for x, y in ((0, -17 * k - 5), (10 * k + 3, 0), (0, 17 * k + 5), (-10 * k - 3, 0))], prism.SPECTRUM[n]) for n, g in enumerate(math.radians(45 + 90 * n + 30 * k) for n in range(4)))


def fan(k):
    """A wide broken fan of flat panels in front of a heavy palm."""
    out, n, wide = [], 5, 60; at = lambda g, r: (r * math.cos(math.radians(g)), 1.12 * r * math.sin(math.radians(g)))
    for j in range(n):
        a, b = -wide + 2 * wide * j / n + 1.5, -wide + 2 * wide * (j + 1) / n - 1.5; r0, r1 = UNIT * (1.95 - .55 * k), UNIT * (1.75 + .75 * k); tip = r1 * (1.24 if j % 2 else 1.1)
        out += [facet([at(a, r0), at(a, r1), at((a + b) / 2, tip), at(b, r1), at(b, r0)], prism.SPECTRUM[j % 5]), facet([at((a + b) / 2, r0), at((a + b) / 2, tip), at(b, r1), at(b, r0)], prism.SPECTRUM[(j + 1) % 5], 0)]
    return "".join(out)


def wake(path, k):
    """A band of facets along the way that the limb came. ``path`` ends at the limb, which is the origin."""
    pts = [path[0]]
    for q in path[1:]:
        if math.dist(q, pts[-1]) > 12: pts.append(q)
    if len(pts) < 3: return ""
    out, n = [], len(pts) - 1; sides = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]; d = math.dist(a, b) or 1; w = UNIT * .5 * k * (i / n) ** .8 * (1 if i < n else .55); sides.append(((x - (b[1] - a[1]) / d * w, y + (b[0] - a[0]) / d * w), (x + (b[1] - a[1]) / d * w, y - (b[0] - a[0]) / d * w)))
    for i in range(n):
        if math.dist(*sides[i]) + math.dist(*sides[i + 1]) > 16: out.append(facet([sides[i][0], sides[i + 1][0], sides[i + 1][1], sides[i][1]], prism.SPECTRUM[i % 5], RIM * .8))
    return "".join(out)


def ribbons(up, phase, k):
    """The movement ribbons: folded bands that trail from her body, back for a dash and down for the rising move."""
    out = []
    for j in range(3):
        n, y0 = 6, (j - 1) * (62 if up else 105) + 14 * phase; long = (330 - 45 * abs(j - 1)) * (.55 + .45 * k); w = (19 - 3 * phase) * (.5 + .5 * k); wave = lambda i: 30 * math.sin(1.5 * math.pi * i / n + 1.1 * j + .9 * phase)
        mid = [(-(70 + 40 * phase + long * i / n), y0 + wave(i) + y0 * .25 * i / n) for i in range(n + 1)]; wide = [w * math.sin(math.pi * min(.97, (i + .55) / (n + .6))) for i in range(n + 1)]; wide[-1] = 1
        for i in range(n):
            (x, y), (u, z), a, b = mid[i], mid[i + 1], wide[i], wide[i + 1]; q = [(x, y - a), (u, z - b), (u, z + b), (x, y + a)]
            out.append(facet([(-t, -s) for s, t in q] if up else q, prism.SPECTRUM[(i + j) % 5]))
    return "".join(out)


def band(front, k):
    """The band round her when she cloaks: ``front`` is the half that goes over her body."""
    out, n, rx, ry, h = [], 7, 175, 46, 15 + 15 * k
    for j in range(n):
        a, b = (math.pi * (j + e) / n * (1 if front else -1) for e in (.04, .96)); A, B = (rx * math.cos(a), ry * math.sin(a)), (rx * math.cos(b), ry * math.sin(b)); m = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        out.append(facet([(A[0], A[1] - h * .5), (m[0], m[1] - h * (1.15 if j % 2 else .7)), (B[0], B[1] - h * .5), (B[0], B[1] + h * .5), (m[0], m[1] + h * (.7 if j % 2 else 1.15)), (A[0], A[1] + h * .5)], prism.SPECTRUM[j % 5]))
    return "".join(out)


def emitter(v, limb):
    """Where an accent is on a limb, and the way that the limb points."""
    i = "nf".index(limb[0]); J = v.arms[i]
    if limb[1] == "h": return v.fist(i), way(J["elbow"], J["wrist"])
    if limb[1] == "e": return J["elbow"], v.pose.lean * .5
    L, R = v.legs[i], v.rest_legs[i]; heel, toe = v._corners(R, L["pitch"]); at = (L["ankle"][0] + toe[0] * .8, L["ankle"][1] + toe[1] * .8); return at, way((heel[0], heel[1]), (toe[0], toe[1]))


# ---- the target -------------------------------------------------------------------------------------------------------------------


@dataclass
class Eve(Actor):
    def posed(self, row, t, view=None, face=None):
        if row == "idle" and face is None and BLINK[0] < t < BLINK[1]: face = "asleep"
        return super().posed(row, t, view, face)

    def joints_at(self, row, t):
        """Only her joints, for the way that a limb came."""
        pose, seen, _ = self.motion.at(row, max(0.0, t)); return parts.Placed(self.look("calm"), seen.removesuffix("~"), pose)

    def accent_parts(self, row, t, v):
        """The prism parts at ``t``: (behind her, over her)."""
        under, over = [], []
        for limb, kind, k in accents(row, t):
            if kind.startswith("toggle"):
                n = int(kind[-1]); at = v.move((v.middle[0], 330 - 130 * n)); under.append(Part(f"prism_{kind}_rear", band(False, k), at, 0, AROUND)); over.append(Part(f"prism_{kind}_front", band(True, k), at, 0, AROUND))
            elif kind.startswith("travel"):
                up = "up" in kind; under.append(Part(f"prism_{kind}", ribbons(up, int(kind[-1]), k), v.move((v.middle[0], 330 if up else 210)), 0, AROUND))
            else:
                at, g = emitter(v, limb)
                if kind == "wake":
                    _, last, total = OLD.CLOCKS[row]; end = min(t, last / total)
                    if t * total > last + WAKE_STAYS: continue
                    # it stays where the strike was, and does not follow the hand back
                    path = [emitter(self.joints_at(row, end - TRAIL * (1 - n / LINKS)), limb)[0] for n in range(LINKS + 1)]; at = path[-1]; svg, g = wake([(x - at[0], y - at[1]) for x, y in path], k), 0
                else: svg, g = dict(flash=flash, charge=charge, fan=fan)[kind](k), 5 * round(g / 5)
                if svg: (under if kind == "wake" else over).append(Part(f"prism_{limb}_{kind}", svg, at, g, AROUND))
        return under, over

    def scene(self, row, t):
        """Her body with the accents round it."""
        body, v = self.posed(row, t); under, over = self.accent_parts(row, t, v); return under + body + over, v

    def frame_of(self, row, index, count):
        if row == "turn_away":
            view, mirrored = AWAY[index * len(AWAY) // count]; im = self.draw([(*self.figure(self.look("calm"), view), 1.0, None)]); return rigdoc.mirrored_canvas(im) if mirrored else im
        if row == "turnaround": return super().frame_of(row, index, count)
        t = self.time(row, index, count); im = self.draw([(*self.scene(row, t), 1.0, None)]); return rigdoc.mirrored_canvas(im) if self.turned(row, t) else im


PORTRAITS = {"default": ("idle", "front", None, None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100),
             **{f: ("idle", "quarter", f, 0.0, 0) for f in ("happy", "determined", "angry", "surprised", "worried", "pained", "sly")}}


def look(face, hood=True):
    return drawing.Eve(face=drawing.Face(**(SPEAK if face == "speak" else drawing.FACES[face])), hood=hood)


@lru_cache(maxsize=None)
def actor(name) -> Eve:
    motion = Moves("eve_v2", parts.Placed.HIPS, drawing.Shape().floor); motion.hood = LOOKS[name]; clips = motion.data["clips"]
    rows = [(r, c["frames"], c["duration_ms"]) for r, c in clips.items()] + [("turnaround", len(TURN), 44), ("turn_away", len(AWAY), 44)]
    m = {k: v for k, v in OLD.ACTOR_METADATA.items() if k != "sockets"}; m["visual"] = dict(m.get("visual", {}), canonical_source="ambition_sprite2d_renderer/targets/characters/_eve_v2/drawing.py")
    return Eve(name=name, figure=parts.figure, look=lambda f: look(f, LOOKS[name]), motion=motion, rows=rows, metadata=m, faces=FACES, body=(-80, 80, 845), face_box=(-10, -62, 215, 235),
               frame=(320, 270), ground=245.0, portraits=PORTRAITS, made_idle=True, ground_steps=True, sits=True, collision_scale=1.7)


def _target(name):
    return {"render": lambda out_dir, rows=None, **o: actor(name).render(out_dir, rows), "render_canonical": lambda out_dir, **o: actor(name).render_canonical(out_dir),
            "render_portraits": lambda out_dir, **o: actor(name).render_portraits(out_dir), "actor_metadata": lambda: actor(name).actor()}


TARGETS = {name: _target(name) for name in LOOKS}
__all__ = ["LOOKS", "TARGETS", "actor"]
