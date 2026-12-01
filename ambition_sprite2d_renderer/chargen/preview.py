"""Selected sheet rows from a target's editable character spec."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from PIL.Image import Image
    from .spec import CharacterSpec


class PoseSheet(Protocol):
    def rows(self) -> Sequence[tuple[str, int, int]]: ...

    def render_frame(self, animation: str, frame_idx: int, frame_count: int) -> Image: ...


@dataclass(frozen=True)
class PosePreview:
    """Expose the source, row names, and preparation of a target pose."""

    source: Path
    rows: Callable[[CharacterSpec], Sequence[str]]
    prepare: Callable[[CharacterSpec, str, Path], PoseSheet]
    extra_inputs: Callable[[str], Sequence[Path]] = lambda _row: ()
