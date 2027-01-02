"""The redrawn cast in other colours, one sheet for each palette of ``_cast/swaps.py``.

They are Smash skins: the second player who picks a character, and the colours of a team. No drawing is
made here. ``<target>_<palette>`` is the target of the character with those colours, and the game's row
is ``<character>_<palette>`` (a look with ``form_of`` and the tag ``smash_skin``).
"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache, partial
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from ...authoring import recolour
from ._cast.palette import colours, worn
from ._cast.swaps import RECOLOURED, SWAPS

#: The name in ``SWAPS``, and the target that wears it. The forms of one character wear the same palettes.
WHO = [
    ("alice", "alice_v3"), ("bob", "bob_v2"), ("eve", "eve_v2"), ("fia", "fia_v4"), ("galwah", "galwah_v2"),
    ("oiler", "oiler_v2"), ("oiler", "oiler_buff_v2"), ("sybil", "sybil_v2"),
    ("mallory", "mallory_v2"), ("chaos", "mallory_malice_v2"), ("heart", "mallory_heart_of_gold_v2"),
]
#: These two have a renderer of their own that takes the name of the target.
BY_NAME = ("alice_v3", "bob_v2")


@lru_cache(maxsize=None)
def _module(target: str):
    return import_module(f"{__package__}.{target}")


def _plain(target: str):
    module = _module(target)
    try:
        return module.actor(target)
    except TypeError:
        return module.actor()


@lru_cache(maxsize=None)
def _actor(who: str, target: str, palette: str):
    prefix, sets = SWAPS[who]
    return replace(_plain(target), name=f"{target}_{palette}", palette=colours(prefix, sets[palette]))


def _recoloured(target: str, look: str, out_dir: Path) -> list[Path]:
    """The sheet of a look: the sheet of its character, and a table of colours."""
    source = recolour.sheet_of_the_base.get()
    if source is not None:
        return list(recolour.copied_sheet(target, look, source, out_dir).values())
    with TemporaryDirectory(prefix="ambition-look-") as made:
        (_module(target) if target in BY_NAME else _plain(target)).render(Path(made))
        return list(recolour.copied_sheet(target, look, Path(made), out_dir).values())


def _painted(what: str, who: str, target: str, palette: str, out_dir, **opts):
    if what == "render" and target in RECOLOURED:
        return _recoloured(target, f"{target}_{palette}", Path(out_dir))
    prefix, sets = SWAPS[who]
    if target in BY_NAME:
        # The module puts its colours in the table when it is loaded.
        module = _module(target)
        with worn(colours(prefix, sets[palette])):
            return getattr(module, what)(out_dir, target=f"{target}_{palette}", **opts)
    actor = _actor(who, target, palette)
    return actor.render(out_dir, opts.get("rows")) if what == "render" else getattr(actor, what)(out_dir)


TARGETS = {
    f"{target}_{palette}": {what: partial(_painted, what, who, target, palette) for what in ("render", "render_canonical", "render_portraits")}
    for who, target in WHO
    for palette in SWAPS[who][1]
}

__all__ = ["TARGETS"]
