"""Publication of paired facing rows with the existing SheetRow contract."""
from __future__ import annotations

from dataclasses import dataclass


MIRRORED_ROW = "{}~mirrored"


@dataclass(frozen=True)
class FacingRows:
    """One publication plan. The configured rows are the mechanical rows.

    The alternate rows have the same clock, but have art for the other side
    of the figure. The renderer does not use these names as new actions.
    """

    animations: dict[str, dict[str, int]]
    mirror_of: dict[str, str]

    @classmethod
    def from_animations(cls, animations, selected, *, alternate=False):
        names = list(animations if selected is None else selected)
        missing = [name for name in names if name not in animations]
        if missing:
            raise KeyError(f"Unsupported animations: {missing}")
        if len(set(names)) != len(names):
            raise ValueError("Duplicate animation names")
        rows = {name: dict(animations[name]) for name in names}
        pairs = {}
        if alternate:
            for name in names:
                twin = MIRRORED_ROW.format(name)
                if name.endswith("~mirrored") or twin in animations:
                    raise ValueError(f"Reserved alternate-facing row name: {name!r}")
                rows[twin] = dict(rows[name])
                pairs[twin] = name
        return cls(rows, pairs)

    def render(self, generator, spec, animation, index, size, job):
        """Use the generator's other-side art, not a flip of its normal art."""
        if animation not in self.animations:
            raise KeyError(animation)
        original = self.mirror_of.get(animation)
        if original is not None:
            return generator.render_alternate_frame(spec, original, index, size, job)
        return generator.render_frame(spec, animation, index, size, job)

    def annotate(self, rows):
        """Add the existing runtime row relation after frame layout."""
        if not self.mirror_of:
            return
        by_name = {row["animation"]: row for row in rows}
        for twin, original in self.mirror_of.items():
            a, b = by_name[twin], by_name[original]
            for key in ("frame_count", "duration_ms"):
                if a[key] != b[key]:
                    raise ValueError(f"{twin}: {key} differs from {original}")
            a["mirror_of"] = original

    def tween_rows(self, names):
        """Use the same interpolation policy on the two sides."""
        wanted = set(names)
        return [name for name in self.animations if self.mirror_of.get(name, name) in wanted]


def symmetric_horizontal_crop(width, x0, x1):
    """Keep the source frame's reflection plane after a uniform crop."""
    margin = min(x0, width - x1)
    return margin, width - margin
