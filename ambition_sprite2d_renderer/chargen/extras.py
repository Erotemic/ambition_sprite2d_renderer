"""Art a target supplies when chargen draws its spec.

A spec draws a person from the generator's vocabulary. A main character is
more than that: she carries her own tools (a pole, a map tube, a pencil on
her ear). Her target draws those as rig parts from the same figure, in 3D,
in every view, as the generator draws its own parts, and the parts go into
the same multiview SVG and rigs.

Use: ``with using(fn): ...`` around the code that draws the spec (its SVG,
its rigs, a turnaround). ``fn(ctx, zmap)`` returns the extra parts of the
view ``ctx.view`` (``drawkit.Part``; ``zmap`` is that view's paint order,
``draw.zmap_for``). Use ``using(head=fn)`` to supply the head and face parts.
"""

from __future__ import annotations

import contextlib
import contextvars
from typing import Callable, Dict, Iterator, List, Mapping, Optional, Tuple

from .drawkit import Ctx, Part
from .geometry import Point

ExtraParts = Callable[[Ctx, Dict[str, float]], List[Part]]
HeadParts = Callable[[Ctx, List[Part], Mapping[str, Point]], List[Part]]

_ART: contextvars.ContextVar[Tuple[Tuple[ExtraParts, ...], Optional[HeadParts], Tuple[ExtraParts, ...]]] = (
    contextvars.ContextVar("chargen_target_art", default=((), None, ()))
)


@contextlib.contextmanager
def using(*fns: ExtraParts, head: Optional[HeadParts] = None, post_head: Tuple[ExtraParts, ...] = ()) -> Iterator[None]:
    """Apply target art in the block.

    ``post_head`` adds attachments after the custom head replacement, so a
    head-bound effect cannot be mistaken for the generic head it replaces.
    """
    gear, current_head, late = _ART.get()
    token = _ART.set((gear + fns, head if head is not None else current_head, late + tuple(post_head)))
    try:
        yield
    finally:
        _ART.reset(token)


def extra_parts(ctx: Ctx, zmap: Dict[str, float], *, post_head: bool = False) -> List[Part]:
    """The extra parts of one view (none outside a ``using`` block)."""
    out: List[Part] = []
    for fn in _ART.get()[2 if post_head else 0]:
        out += fn(ctx, zmap)
    return out


def head_parts() -> Optional[HeadParts]:
    """Get the target's head painter, if supplied."""
    return _ART.get()[1]


def active() -> bool:
    """Whether a target's gear is drawn (inside a ``using`` block)."""
    return bool(_ART.get()[0] or _ART.get()[2])


__all__ = ["ExtraParts", "HeadParts", "active", "extra_parts", "head_parts", "using"]
