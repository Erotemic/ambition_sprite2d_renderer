"""Frames for procedural attachments and published part interpolation.

Keep the keyframes and their draw order. A parent transforms the child's
pivot and angle, not its texture scale. A texture change is discrete. This
module mirrors the runtime's ``rigged::hierarchy`` interpolation rule.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from .rig import Point, add, rotate_point


@dataclass(frozen=True)
class PartPlacement:
    """A named paint frame in world pixels and clockwise screen degrees."""

    name: str
    at: Point
    degrees: float = 0.
    parent: str | None = None

    def point(self, offset: Point) -> Point:
        """Get the world point at an offset in this frame."""
        return self.at if offset == (0., 0.) else add(self.at, rotate_point(offset, self.degrees))

    def attach(self, name: str, *, offset: Point = (0., 0.), degrees: float | None = None) -> PartPlacement:
        """Place a child with an offset and angle in this frame."""
        angle = self.degrees if degrees is None else self.degrees + degrees
        return PartPlacement(name, self.point(offset), angle, self.name)

    def release(self, displacement: Point = (0., 0.), *, turn: float = 0.) -> PartPlacement:
        """Place this track in world space from its launch position."""
        return PartPlacement(self.name, add(self.at, displacement), self.degrees + turn)

    def scope(self, draw):
        """Open a local paint scope with this position, angle and parent."""
        return draw.part(self.name, self.at, self.degrees, parent=self.parent)


def rig_track_parents(documents):
    """Derive rigid draw parents from one rig's authored views.

    Keep canonical sprite track names. A bone's unconditional sprite is its
    representative; prefer the sprite named for that bone. Other sprites on
    that bone attach to it, and representatives attach to the nearest drawn
    ancestor. Bones with only conditional sprites (an open/closed hand, or a
    carried tool) have no representative: all their variants attach to the
    nearest stable ancestor instead.

    Features are fixed for a rig, but opacity channels are sampled, so a
    channel-controlled sprite is never chosen as another draw's parent.
    Representatives must exist in every supplied view. Publication still
    validates actual recorded presence before optimizing any part.
    """
    from .rigdoc import part_visible

    bones, owners, eligible = {}, {}, None
    for data in documents:
        for bone in data.get("bones", ()):
            name, parent = bone["name"], bone.get("parent")
            if name in bones and bones[name] != parent:
                raise ValueError(f"rig views disagree on parent of bone {name!r}")
            bones[name] = parent
        stable = {}
        seen = set()
        for part in data.get("parts", ()):
            if part.get("kind") != "sprite" or not part_visible(part, data.get("features") or {}):
                continue
            name, bone = str(part.get("name") or part["bone"]), part["bone"]
            if name in seen:
                raise ValueError(f"rig draws sprite track {name!r} twice")
            seen.add(name)
            if name in owners and owners[name] != bone:
                raise ValueError(f"rig views disagree on owner of sprite {name!r}")
            owners[name] = bone
            if not part.get("opacity_channel"):
                stable.setdefault(bone, set()).add(name)
        if eligible is None:
            eligible = stable
        else:
            eligible = {bone: names & stable.get(bone, set()) for bone, names in eligible.items()}
    representatives = {bone: min(names, key=lambda name: (name != bone, name))
                       for bone, names in (eligible or {}).items() if names}
    result = {}
    for name, bone in owners.items():
        if bone not in bones:
            raise ValueError(f"sprite {name!r} refers to unknown bone {bone!r}")
        representative = representatives.get(bone)
        if representative is not None and representative != name:
            result[name] = representative
            continue
        ancestor, visited = bones[bone], {bone}
        while ancestor is not None:
            if ancestor in visited or ancestor not in bones:
                raise ValueError(f"invalid ancestry for bone {bone!r}")
            visited.add(ancestor)
            if ancestor in representatives:
                result[name] = representatives[ancestor]
                break
            ancestor = bones[ancestor]
    return result


def hierarchy_order(parents, tracks):
    """Return (track, parent) pairs in parent-first order."""
    pending = {name: None for name in parents.values() if name is not None}
    pending.update(parents)
    unknown = set(pending) - set(tracks)
    if unknown:
        raise ValueError(f'unknown hierarchy tracks: {sorted(unknown)}')
    result = []
    while pending:
        ready = sorted(name for name, parent in pending.items() if parent not in pending)
        if not ready:
            raise ValueError('cycle in track_parents')
        for name in ready:
            result.append((name, pending.pop(name)))
    return result


def mounted_tracks(clips):
    """Return the tracks that participate in per-pose bindings."""
    return {name for _, frames in clips.values() for frame in frames for draw in frame
            if draw.parent is not None for name in (draw.track, draw.parent)}


def validate_hierarchy(parents, clips):
    mounted = mounted_tracks(clips)
    if not parents and not mounted:
        return
    tracks = {d.track for _, frames in clips.values() for frame in frames for d in frame}
    if None in mounted or not mounted <= tracks:
        raise ValueError("a draw parent needs named tracks")
    order = dict(hierarchy_order(parents, tracks))
    hierarchy_tracks = order.keys() | mounted
    for row, (_, frames) in clips.items():
        for index, frame in enumerate(frames):
            present = {}
            has_mount = False
            for d in frame:
                if d.track not in hierarchy_tracks:
                    continue
                if d.track in present:
                    raise ValueError(f'{row}:{index} draws hierarchy track {d.track} twice')
                if (not all(math.isfinite(x) for x in (*d.at, d.rotation, *d.scale))
                        or any(x == 0 for x in d.scale)):
                    raise ValueError(f'{row}:{index} has an invalid hierarchy transform')
                if d.parent is not None and d.track in parents:
                    raise ValueError(f'{row}:{index} gives {d.track} a pose parent and a fixed parent')
                has_mount |= d.parent is not None
                present[d.track] = d.parent if d.parent is not None else order.get(d.track)
            for name, parent in present.items():
                if parent is not None and parent not in present:
                    raise ValueError(f'{row}:{index} draws {name} without parent {parent}')
            if has_mount:
                hierarchy_order(present, present)


def _rotate(xy, angle):
    c, s = math.cos(angle), math.sin(angle)
    return c * xy[0] - s * xy[1], s * xy[0] + c * xy[1]


def _local(draw, parent):
    if parent is None:
        return draw.at, draw.rotation
    return (_rotate((draw.at[0] - parent.at[0], draw.at[1] - parent.at[1]), -parent.rotation),
            draw.rotation - parent.rotation)


def _turn(a, b):
    return (b - a + math.pi) % math.tau - math.pi


def articulate(parents, before, after, t, draws, *, destination=False):
    """Apply the parent graph to a flat tween or blend, in place.

    A track that exists at just one endpoint keeps its local transform from
    that endpoint. Use world space when a mount changes or is absent.
    ``draws`` has the source order for a tween and the destination order for
    a blend. The selection of rasters, opacity, and tint stays independent.
    """
    a = {d.track: d for d in before if d.track is not None}
    b = {d.track: d for d in after if d.track is not None}
    selected, other = (b, a) if destination else (a, b)
    mounts = {}
    for name, draw in selected.items():
        opposite = other.get(name)
        if draw.parent is not None or (opposite is not None and opposite.parent is not None):
            mounts[name] = draw.parent if opposite is None or draw.parent == opposite.parent else None
    if not parents and not mounts:
        return draws
    links = {**parents, **mounts}
    by_track = {d.track: i for i, d in enumerate(draws) if d.track is not None}
    members = set(links) | (set(links.values()) - {None})
    try:
        order = hierarchy_order(links, members)
    except ValueError:
        if not mounts:
            raise
        # A composition can draw parts from poses with incompatible bindings.
        mounts = dict.fromkeys(mounts)
        order = hierarchy_order({**parents, **mounts}, members)
    for name, parent in order:
        if name not in by_track:
            continue
        x, y = a.get(name), b.get(name)
        attach = (parent in by_track and (x is None or parent in a)
                  and (y is None or parent in b))
        p, q = (a.get(parent), b.get(parent)) if attach else (None, None)
        start = _local(x, p) if x is not None else _local(y, q)
        end = _local(y, q) if y is not None else start
        at = tuple(i + (j - i) * t for i, j in zip(start[0], end[0]))
        rotation = start[1] + _turn(start[1], end[1]) * t
        if attach:
            pivot = draws[by_track[parent]]
            delta = _rotate(at, pivot.rotation)
            at = pivot.at[0] + delta[0], pivot.at[1] + delta[1]
            rotation += pivot.rotation
        index = by_track[name]
        scale = draws[index].scale
        if destination and x is not None and y is not None and any(i * j <= 0 for i, j in zip(x.scale, y.scale)):
            scale = y.scale
        draws[index] = replace(draws[index], at=at, rotation=rotation, scale=scale,
                               parent=mounts.get(name) if attach else None)
    return draws


def blend_draws(before, after, t, parents=None):
    """The runtime clip-blend rule, for offline preview and tests."""
    t = max(0.0, min(1.0, t))
    if t >= 1.0:
        return list(after)
    a = {d.track: d for d in before if d.track is not None}
    draws = []
    for d in after:
        old = a.get(d.track)
        if old is None:
            draws.append(d)
        else:
            draws.append(replace(d,
                at=tuple(i + (j - i) * t for i, j in zip(old.at, d.at)),
                rotation=old.rotation + _turn(old.rotation, d.rotation) * t,
                scale=tuple(i + (j - i) * t for i, j in zip(old.scale, d.scale))))
    return articulate(parents or {}, before, after, t, draws, destination=True)
