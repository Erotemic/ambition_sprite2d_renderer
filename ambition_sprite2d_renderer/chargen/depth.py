"""Pose-dependent painter ordering for articulated chargen art.

The authored drawing is the rest/fallback order. During animation the 3D
solver supplies segment centres, and this module emits discrete group depth
channels. A group is a skin segment and its attached paint (sleeves, armor,
shoes, hands, items). Structural backings stay put; hanging cloth panels have
their own authored layer so they cannot disappear under their own trousers.

This is a painter's algorithm, not a depth buffer: whole groups may switch
order, not pixels within intersecting pieces. The engine consumes the usual
ordered part frames and needs no new runtime schema or per-frame IK work.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

from .geometry import Vec3, View, add3, sub3, scale3

CHANNEL_PREFIX = "depth_group."
SIDES = ("near", "far")
LIMBS = tuple(f"{side}_{segment}" for side in SIDES for segment in
              ("arm_u", "arm_l", "grip", "leg_u", "leg_l", "leg_foot"))


#: The segment that starts where each limb segment ends.
NEXT_SEGMENT = {f"{side}_{a}": f"{side}_{b}" for side in SIDES for a, b in
                (("arm_u", "arm_l"), ("arm_l", "grip"), ("leg_u", "leg_l"), ("leg_l", "leg_foot"))}


def channel(group: str) -> str:
    return f"{CHANNEL_PREFIX}{group}.z"


def midpoint(a: Vec3, b: Vec3) -> Vec3:
    return scale3(add3(a, b), .5)


def _sagittal(p: Vec3, angle: float) -> Vec3:
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    x, y, z = p
    return x, c*y+s*z, -s*y+c*z


def _sidebend(p: Vec3, angle: float) -> Vec3:
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    x, y, z = p
    return c*x-s*y, s*x+c*y, z


class BodyDepthFrame:
    """The depth-only 3D body frame. Never changes the existing 2D IK solve."""

    def __init__(self, fig, pose, view: View):
        self.fig, self.pose, self.view = fig, pose, view
        j = fig.joints
        self.hip = midpoint(j["right_hip"], j["left_hip"])
        self.waist = j["waist"]
        y = (fig.crown + fig.chin) * .5
        ring = fig.skull.section(y)
        self.head_depth = view.depth(self.trunk_point((ring.cl, y, ring.cz)))

    def pelvis_point(self, point: Vec3) -> Vec3:
        return add3(add3(self.hip, self.pose.root),
                    _sagittal(sub3(point, self.hip), self.pose.spin))

    def trunk_point(self, point: Vec3) -> Vec3:
        local = _sidebend(_sagittal(sub3(point, self.waist), self.pose.lean), self.pose.side)
        return self.pelvis_point(add3(self.waist, local))

    def trunk_local(self, point: Vec3) -> Vec3:
        """Inverse of trunk_point, including pelvis spin and side bend."""
        rel = sub3(point, add3(self.hip, self.pose.root))
        pelvis = add3(self.hip, _sagittal(rel, -self.pose.spin))
        rel = _sidebend(sub3(pelvis, self.waist), -self.pose.side)
        return add3(self.waist, _sagittal(rel, -self.pose.lean))

    def torso_center(self, y: float) -> Vec3:
        ring = self.fig.torso.section(y)
        return self.trunk_point((ring.cl, y, ring.cz))

    def _cape_clearance(self, a: Vec3, b: Vec3) -> float | None:
        """Conservative whole-forearm overlap with the outer mantle.

        Sample a small projected mesh of the gathered drape only for raised
        forearms. A sleeve goes under cloth only when its overlapping
        centreline samples are behind it. Positive clearance means closer to the viewer.
        This is a painter-order test, not per-pixel cloth collision.
        """
        from .mantle import Mantle, fit_figure, drape_point
        if not hasattr(self,'_cape_fit'):
            self._cape_fit=fit_figure(self.fig,Mantle(cut='gathered',clearance=1.32))
        fit=self._cape_fit
        samples=[add3(a,scale3(sub3(b,a),t)) for t in (.12,.28,.45,.62,.80)]
        samples=[p for p in samples if fit['neck_y']-self.fig.k <= p[1] <= fit['hem_y']+fit['back_drop']+self.fig.k]
        if not samples:
            return None
        if not hasattr(self,'_cape_triangles'):
            rings=[]
            for t in (0.,.25,.5,.75,1.):
                row=[]
                for j in range(25):
                    p=self.trunk_point(drape_point(j*math.tau/24,t,**fit))
                    row.append((*self.view.project(p),self.view.depth(p)))
                rings.append(row)
            self._cape_triangles=[tri for r,s in zip(rings,rings[1:])
                                  for j in range(24) for tri in
                                  ((r[j],s[j],r[j+1]),(r[j+1],s[j],s[j+1]))]
        clear=[]
        for p in samples:
            p=self.trunk_point(p); x,y=self.view.project(p)
            depths=[]
            for A,B,C in self._cape_triangles:
                if not min(A[0],B[0],C[0])<=x<=max(A[0],B[0],C[0]) or not min(A[1],B[1],C[1])<=y<=max(A[1],B[1],C[1]):
                    continue
                ux,uy=B[0]-A[0],B[1]-A[1]; vx,vy=C[0]-A[0],C[1]-A[1]
                det=ux*vy-uy*vx
                if abs(det)<1e-8: continue
                h=((x-A[0])*vy-(y-A[1])*vx)/det
                k=(ux*(y-A[1])-uy*(x-A[0]))/det
                if h>=-1e-8 and k>=-1e-8 and h+k<=1.+1e-8:
                    depths.append(A[2]+h*(B[2]-A[2])+k*(C[2]-A[2]))
            if depths:
                clear.append(self.view.depth(p)-max(depths))
        return max(clear) if clear else None

    def arm(self, a: Vec3, b: Vec3, *, cape=False) -> "DepthSample":
        local = midpoint(a, b)
        point = self.trunk_point(local)
        return DepthSample(self.view.depth(point),
                           self.view.depth(point)-self.view.depth(self.torso_center(local[1])),
                           point[1]-self.pelvis_point(self.hip)[1],
                           self.view.depth(point)-self.head_depth,
                           self._cape_clearance(a,b) if cape else None)

    def leg(self, a: Vec3, b: Vec3, *, body: bool) -> "DepthSample":
        point = midpoint(a, b)
        if body:
            point = self.pelvis_point(point)
        hip = self.pelvis_point(self.hip)
        return DepthSample(self.view.depth(point), self.view.depth(point)-self.view.depth(hip),
                           point[1]-hip[1], self.view.depth(point)-self.head_depth)


@dataclass(frozen=True)
class DepthSample:
    depth: float
    # Positive is toward the viewer, relative to the relevant body centre.
    relative: float
    # Positive is below the hips (world y down).
    below_hip: float
    head_relative: float = 0.0
    mantle_clearance: float | None = None


def bind_depth_groups(parts, doc: dict) -> None:
    """Attach groups to emitted rig bindings, preserving authored static z.

    Use ``joint`` on a cap at the root of a limb segment, and ``joint_end`` on
    a cap at its far end. The cap uses the higher paint order of the two
    segments that meet there.

    A custom part can set ``Part.depth_layer`` to a named garment layer, or
    ``fixed`` to retain its authored z. Auxiliary bones inherit the group of
    their nearest limb ancestor. A split shoulder outline is *not* part of
    its sleeve's movable paint: it is the trunk's silhouette backing.
    """
    authored = {p.name: p for p in parts}
    parents = {b["name"]: b.get("parent") for b in doc["bones"]}
    bindings = {p["name"]: p for p in doc["parts"]}
    for binding in doc["parts"]:
        part = authored[binding["name"]]
        if part.backing_for or part.depth_layer == "fixed":
            continue
        bone = part.bone
        while bone and bone not in LIMBS:
            # A hand's transform may be named arm_hand rather than grip.
            # The hand and its grip must still occupy one paint group.
            if bone.endswith("_arm_hand"):
                bone = bone.removesuffix("_arm_hand") + "_grip"
                break
            bone = parents.get(bone)
        if bone is None or bone not in LIMBS:
            continue
        layer = part.depth_layer
        if layer == "joint_end":
            bone, layer = NEXT_SEGMENT[bone], "joint"
        binding["depth_group"] = bone if layer is None else f"{bone}:{layer}"
    for binding in doc["parts"]:
        parent = authored[binding["name"]].backing_for
        if parent and parent in bindings:
            group = bindings[parent].get("depth_group")
            if group is not None:
                # Keep split shoulder ink below its own sleeve even when
                # the sleeve travels behind the trunk. Pelvis backings
                # remain in their original fixed structural layer.
                binding["depth_backing_group"] = group


def stable_depth_order(previous: Sequence[str], depths: Mapping[str, float], epsilon: float) -> list[str]:
    """Stable linear extension of the clearly-separated depth pairs.

    A tolerance-based comparator is non-transitive. Instead, any pair more
    than epsilon apart imposes a precedence constraint; choose the earliest
    available group in last frame's order. Near ties retain their order
    unless a clear constraint forces a change. There are at most a few dozen
    groups, and the constraints are acyclic by construction (scalar depth).
    """
    pending = [g for g in previous if g in depths]
    pending.extend(g for g in depths if g not in pending)
    order = []
    while pending:
        minimum = min(depths[g] for g in pending)
        i = next(i for i, g in enumerate(pending) if depths[g] <= minimum + epsilon)
        order.append(pending.pop(i))
    return order


class DepthSorter:
    """Small reusable group/lane sorter, operating on solved 3D samples.

    Lanes preserve constructive paint constraints (pelvis caps, coat shells,
    head). Depth decides the order *within* each lane, and whether a freely
    moving arm or a raised distal leg crosses the trunk. Explicit static
    layers are not silently promoted with the bone that happens to move them.
    """

    def __init__(self, doc: dict, view: View, scale: float, *, readable_arms: bool = False):
        self.view = view
        self.readable_arms = readable_arms
        self.epsilon = max(.6, 1.5*scale)
        self.groups: dict[str, list[dict]] = {}
        self.joints = {}
        for p in doc["parts"]:
            group = p.get("depth_group")
            if group and group.endswith(":joint"):
                bone = group.partition(":")[0]
                parent = next(a for a, b in NEXT_SEGMENT.items() if b == bone)
                self.joints[channel(group)] = (channel(bone), channel(parent))
                continue
            if group:
                self.groups.setdefault(group, []).append(p)
        self.base = {g: min(float(p["z"]) for p in members) for g, members in self.groups.items()}
        self.layers = {g: g.partition(":")[2] for g in self.groups}
        fixed = [p for p in doc["parts"] if not p.get("depth_group")]
        by_name = {p["name"]: float(p["z"]) for p in fixed}
        self.body_z = by_name.get("torso", 30.)
        # From the front and from behind, a cover on the trunk joins each
        # shoulder to its sleeve. The upper arm stays between the two: behind
        # the trunk, the cover cuts a notch in the lapel.
        self.covered = {}
        if "near_shoulder" in by_name and "far_shoulder" in by_name:
            self.covered = {f"{d}_arm_u": by_name[f"{d}_shoulder"] for d in ("near", "far")}
        self.pelvis_z = by_name.get("pelvis", 20.)
        self.head_z = by_name.get("head", 50.)
        backing = max((z for name,z in by_name.items() if name.startswith("pelvis") and "backing" in name), default=0.)
        # The legs are always in front of the inside of a coat's back.
        if by_name.get("coat_lining", 99.) < self.pelvis_z:
            backing = max(backing, by_name["coat_lining"])
        shell_bases = [z for g,z in self.base.items() if self.layers[g]]
        # Both hip silhouette passes stay below the moving legs. Both hip
        # fills stay above them. Skirt shells also stay above ordinary legs.
        low_hi = min([self.body_z, self.pelvis_z, *shell_bases])-0.12
        front_lo = max(70., max(by_name.values(), default=0.)+1.)
        self.bounds = {"low": (backing+0.12, low_hi),
                       "front": (front_lo, front_lo+24.)}
        # Preserve the face and hair as a unit if the arm is closer than
        # the chest but farther from the camera than the head.
        middle_lo = max([self.body_z, self.pelvis_z, *shell_bases,
                         *(float(p["z"]) for p in fixed if p["bone"] in ("torso", "pelvis"))])+0.12
        if middle_lo < self.head_z-0.12:
            self.bounds["middle"] = (middle_lo, self.head_z-0.12)
        # A capelet is an outer garment, not merely another torso detail.
        # Keep the visible upper sleeves underneath its fixed central drape
        # while leaving distal limbs free to cross over it. Only rigs which
        # actually author the mantle use this additional lane.
        from .mantle import BODY_PART, FEATURE, sleeve_lane
        if self.covered:
            top = min(self.covered.values())
            self.bounds["under_shoulder"] = (top - .11, top - .10)
        cover = next((p for p in fixed if p['name'] == BODY_PART and
                      p.get('feature') == FEATURE), None)
        if cover is not None:
            interval = sleeve_lane(float(cover['z']), (float(p['z']) for p in fixed
                                   if p['bone'] in ('torso', 'pelvis')))
            if interval is not None:
                self.bounds['under_mantle'] = interval
        for layer in set(self.layers.values())-{''}:
            zs = [z for g,z in self.base.items() if self.layers[g] == layer]
            self.bounds[layer] = (min(zs), max(zs)+.01)
        from .drape import CLOTH_BONES

        self.has_shell = bool(shell_bases or any(p["bone"] in CLOTH_BONES for p in fixed))
        self.reset()

    def reset(self) -> None:
        self.order = sorted(self.groups, key=self.base.__getitem__)
        self.front = {g: self.base[g] > self.body_z for g in self.groups}
        if self.covered:
            # An arm beside the trunk is a near tie. Both arms start in the
            # same place, or one forearm is over the coat and one under it.
            # Only an arm that is clearly behind the back goes there.
            self.front.update({g: self.view.c > 0 for g in self.groups if "_arm_" in g or "_grip" in g})
        self.ahead_head = {g: self.base[g] > self.head_z for g in self.groups}
        self.behind_mantle = {g: False for g in self.groups}

    def readable_arm_front(self, bone: str) -> bool | None:
        """Opt-in trunk lane for readable arms; None means measured depth.

        An anatomical anterior arm paints over the trunk from the front
        and under it from the back. The camera-side arm stays visible in
        oblique/profile views; the opposite arm uses its measured depth.
        Head crossings still use head depth when the arm is in front of
        the trunk. Explicit garment layers are not affected. This axial
        convention is for ordinary social and locomotion clips, not a
        physically exact policy for reaching behind the back.
        """
        if not self.readable_arms or not ("_arm_" in bone or bone.endswith("_grip")):
            return None
        if abs(self.view.s) < .15:
            return self.view.c > 0.
        if bone.startswith("near_" if self.view.s > 0 else "far_"):
            return True
        return None

    def resolve(self, samples: Mapping[str, DepthSample], *, geometric_arms=False, clear_face=False) -> dict[str,float]:
        """The paint order of each limb group. ``clear_face`` keeps the arms
        below the head, so that a raised arm does not cover the face."""
        lanes: dict[str,dict[str,float]] = {}
        for group in self.order:
            bone = group.partition(":")[0]
            if bone not in samples:
                continue
            sample = samples[bone]
            layer = self.layers[group]
            if layer:
                lane = layer
            else:
                arm = "_arm_" in bone or bone.endswith("_grip")
                # A thigh's root must stay under the hip fill. A raised shin
                # or shoe can cross the trunk, except when a separate skirt
                # shell deliberately encloses the legs.
                raised = (not self.has_shell and not bone.endswith("_leg_u")
                          and sample.below_hip < -2*self.epsilon)
                readable_front = None if geometric_arms else self.readable_arm_front(bone)
                if readable_front is not None:
                    self.front[group] = readable_front
                elif arm or raised:
                    margin = self.epsilon * (3 if arm and self.covered else 1 if arm else 4)
                    if sample.relative > margin:
                        self.front[group] = True
                    elif sample.relative < -margin:
                        self.front[group] = False
                else:
                    self.front[group] = False
                lane = "low"
                if self.front[group]:
                    if sample.head_relative > self.epsilon:
                        self.ahead_head[group] = True
                    elif sample.head_relative < -self.epsilon:
                        self.ahead_head[group] = False
                    under = clear_face and arm or not self.ahead_head[group]
                    lane = "middle" if under and "middle" in self.bounds else "front"
                    if 'under_mantle' in self.bounds:
                        if bone.endswith('_arm_u'):
                            lane = 'under_mantle'
                        elif bone.endswith('_arm_l'):
                            clearance=sample.mantle_clearance
                            if clearance is None or clearance>self.epsilon:
                                self.behind_mantle[group]=False
                            elif clearance < -self.epsilon:
                                self.behind_mantle[group]=True
                            if self.behind_mantle[group]:
                                lane='under_mantle'
                if bone in self.covered:
                    lane = "under_shoulder"
            lanes.setdefault(lane, {})[group] = sample.depth
        out: dict[str,float] = {}
        new_order = []
        for lane, depths in sorted(lanes.items(), key=lambda kv: self.bounds[kv[0]][0]):
            order = stable_depth_order(self.order, depths, self.epsilon)
            lo, hi = self.bounds[lane]
            # Anchors are ordering keys, not distances. Each group's local
            # authored z is a secondary key; even a narrow garment lane
            # can contain distinct anchors without interleaving its parts.
            step = (hi-lo)/max(1, len(order)-1)
            for i, group in enumerate(order):
                out[channel(group)] = lo + i*step
            new_order.extend(order)
        # A joint cap covers both segments. Keep it in the closer segment's
        # group so that a limb in front can still cover the cap.
        for cap, (child, parent) in self.joints.items():
            if child in out and parent in out:
                out[cap] = max(out[child], out[parent])
        self.order = new_order + [g for g in self.order if g not in new_order]
        return out
