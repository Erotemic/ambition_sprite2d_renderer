"""Shared GNU-ton scholar part publication for the villain animation set."""
from pathlib import Path

from ...authoring.rigdoc import RigDocument
from ...authoring.sheet_build import write_canonical
from .gnu_ton_scholar_fighter import AXIAL_RIGS, render_scholar

NAME = "gnu_ton_scholar_villain"
RIG = Path(__file__).with_name("rigged") / f"{NAME}.rig.json"


def render(out_dir: Path, **_opts) -> list[Path]:
    return render_scholar(RigDocument.load(RIG), out_dir)


def render_canonical(out_dir: Path, **_opts) -> Path:
    doc = RigDocument.load(RIG)
    return write_canonical(doc.name, doc.rows(), doc.render_frame, out_dir)


def actor_metadata():
    return RigDocument.load(RIG).data["actor_metadata"]


TARGETS = {NAME: {"render": render, "render_canonical": render_canonical,
                  "actor_metadata": actor_metadata, "data": [RIG, *AXIAL_RIGS]}}
