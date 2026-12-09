"""One published GNU-ton scholar sheet for the fighter, rider and story.

The three-quarter pose libraries share one skeleton. The axial views have
separate bind poses and join the same runtime atlas.
"""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from ...authoring.rigdoc import RigDocument
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_hierarchy import rig_track_parents
from ...authoring.sheet_build import build_sheet, rendering_canonical_only, write_canonical

NAME = "gnu_ton_scholar_fighter"
RIG = Path(__file__).with_name("rigged") / f"{NAME}.rig.json"
SUPPORT_RIG = RIG.with_name("gnu_ton_scholar_boss.rig.json")
ROUND_FACE = (
    Path(__file__).resolve().parents[2]
    / "data/characters/gnu_ton_scholar_villain/round_face.svg"
)


def _actor_metadata():
    return RigDocument.load(RIG).data["actor_metadata"]


AXIAL_RIGS = tuple(RIG.with_name(f"gnu_ton_scholar_{view}.rig.json")
                   for view in ("front", "back"))


def load_consolidated_doc() -> RigDocument:
    """Add the rider-only poses to the fighter without duplicating common rows."""
    fighter = RigDocument.load(RIG)
    rider = RigDocument.load(SUPPORT_RIG)
    # A pose can transfer only between identical bind geometries.
    for key in ("svg_source", "bones", "parts", "ik_legs", "ik_chains",
                "palette", "features", "sprite_tuning"):
        if fighter.data.get(key) != rider.data.get(key):
            raise ValueError(f"GNU-ton fighter and rider differ in {key}")
    for key in ("width", "height", "center_x", "ground_y", "ankle_h",
                "supersample", "render_scale", "trim"):
        if fighter.frame.get(key) != rider.frame.get(key):
            raise ValueError(f"GNU-ton fighter and rider differ in frame.{key}")
    for row, clip in rider.clips.items():
        if row == "tumble":
            # The apple reaction is not the ordinary fighter tumble.
            fighter.clips["boss_tumble"] = deepcopy(clip)
        elif row not in fighter.clips:
            fighter.clips[row] = deepcopy(clip)
        elif fighter.clips[row] != clip:
            raise ValueError(f"Conflicting GNU-ton pose: {row}")
    fighter.clips["action_at_a_distance"] = _recovery_cast(fighter.clips["special_up"])
    return fighter


def _recovery_cast(clip):
    """Hold the open book in the air, then finish the original gesture."""
    cast = deepcopy(clip)
    cast["frames"] = 23
    cast["duration_ms"] = 60
    for channel in cast["channels"].values():
        if "keys" not in channel:
            continue
        keys = channel["keys"]
        hold_at = 0.444444
        opening = [(t / hold_at * 0.21, value) for t, value in keys if t <= hold_at]
        finish = [(0.69 + (t - hold_at) / (1.0 - hold_at) * 0.31, value)
                  for t, value in keys if t >= hold_at]
        channel["keys"] = opening + finish
    return cast


def scholar_view_documents(doc: RigDocument) -> tuple[RigDocument, ...]:
    """Load the two axial poses in this target's existing logical frame.

    The front/back art has its own bind pivots. Never evaluate a side pose
    on an axial skeleton, and never mirror either axial view: their hands
    have physical identities. Combat rows remain owned by the original rig.
    """
    views = []
    for path in AXIAL_RIGS:
        view = RigDocument.load(path)
        for key in ("width", "height", "center_x", "ground_y", "render_scale", "supersample"):
            if key in doc.frame:
                view.frame[key] = doc.frame[key]
        views.append(view)
    return (doc, *views)


def scholar_row_documents(doc: RigDocument) -> dict[str, RigDocument]:
    rows = {}
    for view in scholar_view_documents(doc):
        for row in view.clips:
            if row in rows:
                raise ValueError(f"duplicate scholar animation {row}")
            rows[row] = view
    return rows


def render_scholar(doc: RigDocument, out_dir: Path) -> list[Path]:
    """Publish all three views in one sheet and runtime part atlas.

    Each axial row has a fixed view; we do not interpolate raster identity
    between incompatible bind poses. Existing combat rows keep their clocks.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    owners = scholar_row_documents(doc)
    documents = list(dict.fromkeys(owners.values()))
    rows = [(name, int(view.clips[name]["frames"]), int(view.clips[name]["duration_ms"]))
            for name, view in owners.items()]
    # An axial view is the same physical view irrespective of the actor's
    # lateral-facing bit. Publish explicit alternate-facing rows, not flipped
    # pixels (flipping would put the book in the wrong anatomical hand).
    mirror_of = {f"{name}~mirrored": name for name in ("idle_front", "idle_back")}
    rows.extend((twin, int(owners[row].clips[row]["frames"]), int(owners[row].clips[row]["duration_ms"]))
                for twin, row in mirror_of.items())

    def draw(row, i, n):
        row = mirror_of.get(row, row)
        return owners[row].render_frame(row, i, n)

    tween_rows = tuple(name for name in (
        "rest", "idle", "idle_look_up", "walk", "run", "crouch_walk",
        "shield_hold", "climb", "idle_front", "idle_back",
    ) if name in owners)
    tween_rows += tuple(mirror_of)
    parents = rig_track_parents([view.data for view in documents])
    tracks = tuple(sorted({part["name"] for view in documents for part in view.parts}))
    transform = {}
    fr = doc.frame
    rs = max(1, int(fr.get("render_scale", 1)))
    outputs = build_sheet(
        target=doc.name, rows=rows, render_fn=draw, out_dir=out_dir,
        frame_size=(int(fr["width"])*rs, int(fr["height"])*rs),
        sheet_tuning=doc.sprite_tuning or None,
        authored_faces_left=doc.authored_faces_left,
        actor_metadata=doc.data.get("actor_metadata"), trim=fr.get("trim"),
        parts=True, frame_transform_out=transform, tween_rows=tween_rows,
        track_parents=parents, pose_tracks=tracks, mirror_of=mirror_of,
        row_looping={name: bool(owners[mirror_of.get(name, name)].clips[mirror_of.get(name, name)]["loop"])
                     for name, _, _ in rows},
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    paths = [Path(outputs[key]) for key in keys if outputs.get(key)]
    if not rendering_canonical_only():
        paths.extend(publish_rig_flipbook(
            doc.name, rows, draw, outputs, transform, out_dir,
            tween_rows=tween_rows, track_parents=parents,
        ).values())
    return paths


def render(out_dir: Path, **_opts) -> list[Path]:
    return render_scholar(load_consolidated_doc(), out_dir)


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
        "data": [RIG, SUPPORT_RIG, *AXIAL_RIGS, ROUND_FACE],
    },
}
