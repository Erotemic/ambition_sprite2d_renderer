"""Named contact intervals in normalized move phase.

These values describe an author's contact intent. Gameplay move windows
remain the authority for damage timing. A nonlooping pose is sampled at
``i / (n - 1)``; gameplay displays that sample during ``[i / n, (i + 1) / n)``.
Use those display cells when assigning contact metadata to exported frames.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class ContactCue:
    name: str
    start: float
    end: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("a contact cue needs a nonempty name")
        if not all(math.isfinite(t) for t in (self.start, self.end)):
            raise ValueError(f"contact {self.name!r} has a nonfinite phase")
        if not 0.0 <= self.start < self.end <= 1.0:
            raise ValueError(f"contact {self.name!r} must satisfy 0 <= start < end <= 1")

    def to_dict(self) -> dict:
        return {"name": self.name, "start": self.start, "end": self.end}


def read_contact_cues(raw: Iterable[Mapping]) -> tuple[ContactCue, ...]:
    cues = tuple(ContactCue(cue["name"], float(cue["start"]), float(cue["end"])) for cue in raw)
    names = [cue.name for cue in cues]
    if len(names) != len(set(names)):
        raise ValueError("contact cue names must be unique within a clip")
    return cues


def contact_frames(cue: ContactCue, count: int) -> tuple[int, ...]:
    """Frames whose displayed cells overlap the cue's half-open interval."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("contact frame count must be a positive integer")
    return tuple(i for i in range(count)
                 if max(cue.start, i / count) < min(cue.end, (i + 1) / count))


def contact_frame_map(cues: Sequence[ContactCue], count: int) -> tuple[str | None, ...]:
    """Assign one contact name per frame, or report insufficient sampling.

    A frame cannot select two distinct contact shapes. Do not merge those
    shapes across a recovery gap or choose one from effect brightness.
    """
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("contact frame count must be a positive integer")
    result: list[str | None] = [None] * count
    seen: set[str] = set()
    for cue in cues:
        if cue.name in seen:
            raise ValueError(f"duplicate contact cue {cue.name!r}")
        seen.add(cue.name)
        for i in contact_frames(cue, count):
            if result[i] is not None:
                raise ValueError(f"frame {i} overlaps contacts {result[i]!r} and {cue.name!r}; "
                                 "increase the frame budget or separate the authored intervals")
            result[i] = cue.name
    return tuple(result)


__all__ = ["ContactCue", "contact_frames", "contact_frame_map", "read_contact_cues"]
