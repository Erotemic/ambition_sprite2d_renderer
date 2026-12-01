"""Scalar tracks and procedural clips in normalized time."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Generic, Mapping, Optional, Sequence, Tuple, TypeVar, Union

from .rig import clamp, ease_in_out_sine, ease_out_cubic, lerp, smoothstep


EaseFn = Callable[[float], float]
_Value = TypeVar("_Value")


def _linear(t: float) -> float:
    return t


def _ease_in_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * t


_EASES: dict[str, EaseFn | None] = {
    "linear": _linear,
    "smooth": smoothstep,
    "out": ease_out_cubic,
    "in": _ease_in_cubic,
    "sine": ease_in_out_sine,
    "hold": None,
}
INTERPOLATIONS = frozenset(_EASES)


@dataclass(frozen=True)
class Key(Generic[_Value]):
    t: float
    value: _Value
    ease: EaseFn | None
    """Easing into this key. Use None for a hold."""

    @classmethod
    def with_ease(cls, t: float, value: _Value, ease: str | EaseFn) -> Key[_Value]:
        return cls(t, value, _EASES[ease] if isinstance(ease, str) else ease)


def sample_key_span(
    keys: Sequence[Key[_Value]], t: float, loop: bool,
) -> tuple[Key[_Value], Key[_Value], float]:
    """Return the keys and blend weight for a nonempty ordered track."""
    first, last = keys[0], keys[-1]
    if len(keys) == 1:
        return first, first, 0.0
    if loop:
        t %= 1.0
        if t < first.t or t >= last.t:
            span = (1.0 - last.t) + first.t
            if span <= 0.0:
                return first, first, 0.0
            if first.ease is None:
                return last, last, 0.0
            u = ((t - last.t) % 1.0) / span
            return last, first, first.ease(u)
    else:
        if t <= first.t:
            return first, first, 0.0
        if t >= last.t:
            return last, last, 0.0

    for index in range(len(keys) - 1):
        before, after = keys[index], keys[index + 1]
        if before.t <= t <= after.t:
            if after.ease is None:
                key = after if t == after.t else before
                return key, key, 0.0
            span = after.t - before.t
            u = (t - before.t) / span if span > 0.0 else 0.0
            return before, after, after.ease(u)
    return last, last, 0.0


KeySpec = Union[Tuple[float, float], Tuple[float, float, Union[str, EaseFn]]]


class Channel:
    """A keyframed scalar. Keys are ``(t, value)`` or ``(t, value, ease)``
    with ``t`` in [0, 1]; ``ease`` names an entry in the ease table or is a
    callable, and shapes the segment into that key (default ``smooth``).
    A hold changes value at the destination time. A loop uses the first
    key's interpolation for the segment that crosses the loop boundary."""

    def __init__(self, *keys: KeySpec, default_ease: Union[str, EaseFn] = "smooth"):
        if not keys:
            raise ValueError("Channel needs at least one key")
        parsed: list[Key[float]] = []
        for spec in keys:
            ease = spec[2] if len(spec) == 3 else default_ease
            parsed.append(Key.with_ease(float(spec[0]), float(spec[1]), ease))
        parsed.sort(key=lambda key: key.t)
        self.keys = tuple(parsed)

    def sample(self, t: float, loop: bool = True) -> float:
        before, after, weight = sample_key_span(self.keys, t, loop)
        return before.value if before is after else lerp(before.value, after.value, weight)


ChannelLike = Union[Channel, Callable[[float], float], float, int]


class Clip:
    """A named bundle of channels sampled together at normalized time ``t``.

    Channel values may be [`Channel`] instances, plain callables ``t ->
    value`` (procedural tracks like IK foot trajectories), or constants."""

    def __init__(self, loop: bool = True, channels: Optional[Mapping[str, ChannelLike]] = None):
        self.loop = loop
        self.channels: Dict[str, ChannelLike] = dict(channels or {})

    def sample(self, t: float) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for name, ch in self.channels.items():
            if isinstance(ch, Channel):
                out[name] = ch.sample(t, self.loop)
            elif callable(ch):
                out[name] = float(ch(t % 1.0 if self.loop else clamp(t, 0.0, 1.0)))
            else:
                out[name] = float(ch)
        return out
