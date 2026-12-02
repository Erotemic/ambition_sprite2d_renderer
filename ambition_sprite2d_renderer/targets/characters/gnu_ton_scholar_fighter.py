"""GNU-ton scholar fighter and its maintained head art."""

from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from ...authoring.rigdoc import RigDocument, render_sheet_for_doc
from ...authoring.sheet_build import write_canonical

NAME = "gnu_ton_scholar_fighter"
RIG = Path(__file__).with_name("rigged") / f"{NAME}.rig.json"
ROUND_FACE = (
    Path(__file__).resolve().parents[2]
    / "data/characters/gnu_ton_scholar_villain/round_face.svg"
)


def _actor_metadata():
    return RigDocument.load(RIG).data["actor_metadata"]


def render(out_dir: Path, **_opts) -> list[Path]:
    return render_sheet_for_doc(RigDocument.load(RIG), out_dir)


def _replace_head(source: Path, output: Path) -> None:
    scene = ET.parse(source)
    face = ET.parse(ROUND_FACE).getroot()
    if scene.getroot().get("viewBox") != face.get("viewBox"):
        raise ValueError("The scholar and the round face must use the same SVG view box")
    body = scene.find('.//*[@id="scholar-three-quarter"]')
    if body is None:
        raise ValueError("The scholar SVG has no three-quarter view")
    replacements = {part.attrib["id"]: part for part in face}
    for index, part in enumerate(body):
        key = part.get("id")
        if key in replacements:
            body[index] = replacements.pop(key)
    if replacements:
        raise ValueError(f"The scholar SVG has no layer for {', '.join(replacements)}")
    scene.write(output, encoding="utf-8")


def render_canonical(out_dir: Path, *, look: str | None = None, **_opts) -> Path:
    doc = RigDocument.load(RIG)
    if look is None:
        return write_canonical(doc.name, doc.rows(), doc.render_frame, out_dir)
    source = (RIG.parent / doc.svg_source["path"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir) as temporary:
        artwork = Path(temporary) / "round_face.svg"
        _replace_head(source, artwork)
        doc.svg_source["path"] = str(artwork)
        return write_canonical(f"{doc.name}.{look}", doc.rows(), doc.render_frame, out_dir)


TARGETS = {
    NAME: {
        "render": render,
        "render_canonical": render_canonical,
        "canonical_looks": ("round_face",),
        "actor_metadata": _actor_metadata,
        "data": [RIG],
    },
}
