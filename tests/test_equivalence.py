"""Tests for the published-asset equivalence comparator.

These build a tiny synthetic rendered target (a RON manifest pair + a Pillow
sheet PNG) rather than rendering a real character, so they need only Pillow +
stdlib and stay fast — the comparator, not any target, is under test.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

import equivalence_harness
from ambition_sprite2d_renderer.authoring.part_flipbook import PartDraw, PartFlipbook, PartRaster
from ambition_sprite2d_renderer.core.equivalence import (
    CONTRACT,
    DIFFERS,
    EXACT,
    RASTER,
    compare_renders,
    parse_ron,
)
from ambition_sprite2d_renderer.published_frames import load_render, load_sheet

def test_still_compare_keeps_canvas_coordinates(tmp_path, monkeypatch):
    reference, candidate = (tmp_path / name for name in ("before.png", "after.png"))
    for path, x in ((reference, 2), (candidate, 3)):
        frame = Image.new("RGBA", (9, 7))
        frame.paste((0, 0, 0, 255), (x, 2, x + 2, 4))
        frame.save(path)

    monkeypatch.setattr(equivalence_harness, "DRIFT_DIR", tmp_path)
    args = SimpleNamespace(ref=str(reference), cand=str(candidate), label="review", strict=True,
                           edge_tol=6, area_tol=0.02, size_tol=1)
    assert equivalence_harness.cmd_compare(args) == 0
    report = json.loads((tmp_path / "review" / "equivalence.json").read_text())
    assert report["verdict"] == DIFFERS
    assert report["pixels"][0]["frac_changed"] == 0.666667
    with Image.open(tmp_path / "review" / "canonical.compare.png") as preview:
        assert any(color == (255, 255, 255, 255) for _, color in preview.getcolors(preview.width * preview.height))


# --- RON reader ------------------------------------------------------------


def test_parse_ron_shapes_match_emitter() -> None:
    """The reader handles the emitted subset: list-wrapped struct, Some(( )),
    maps with string keys, nested tuples, negative floats, None/bools."""
    text = """
    // a comment
    [
    (
        target: "demo",
        frame_width: 124,
        tuning: Some((collision_scale: 1.72, frame_sample_inset: 0)),
        body_metrics: Some((
            body_pixel_bbox: Some((x: 26, y: 6, w: 82, h: 215)),
            feet_pixel: Some((x: 66.5, y: 220.0)),
            feet_anchor_norm: Some((x: 0.03629, y: -0.477778)),
        )),
        rows: [
            (animation: "idle", frame_count: 2, duration_ms: 120,
             rects: [(x: 0, y: 0, w: 16, h: 16, page: 0, off: (2, 3))]),
        ],
        maybe: None,
        flag: true,
    )
    ]
    """
    v = parse_ron(text)
    assert isinstance(v, list) and len(v) == 1
    sheet = v[0]
    assert sheet["target"] == "demo"
    assert sheet["frame_width"] == 124
    assert sheet["tuning"] == {"collision_scale": 1.72, "frame_sample_inset": 0}
    assert sheet["body_metrics"]["body_pixel_bbox"] == {"x": 26, "y": 6, "w": 82, "h": 215}
    assert sheet["body_metrics"]["feet_pixel"] == {"x": 66.5, "y": 220.0}
    assert sheet["body_metrics"]["feet_anchor_norm"]["y"] == -0.477778
    assert sheet["rows"][0]["rects"][0]["off"] == [2, 3]  # a tuple -> list
    assert sheet["maybe"] is None
    assert sheet["flag"] is True


def test_parse_ron_map_with_string_keys() -> None:
    v = parse_ron('(sockets: {"feet": (x: 1.0, y: 2.0), "head": (x: 3.0, y: 4.0)})')
    assert v["sockets"]["feet"] == {"x": 1.0, "y": 2.0}
    assert set(v["sockets"]) == {"feet", "head"}


# --- synthetic render fixtures --------------------------------------------

_SHEET_RON = """[
(
    target: "demo",
    image: "demo_spritesheet.png",
    label_width: 0,
    frame_width: 16,
    frame_height: 16,
    body_metrics: Some((body_pixel_bbox: Some((x: 2, y: 2, w: 12, h: 12)), feet_pixel: Some((x: 8.0, y: 14.0)))),
    rows: [
    (animation: "idle", row_index: 0, frame_count: 2, duration_ms: {idle_ms},
        rects: [
            (x: 0, y: 0, w: 16, h: 16, page: 0, off: (0, 0)),
            (x: 16, y: 0, w: 16, h: 16, page: 0, off: (0, 0)),
        ]),
    ],
)
]
"""

_ACTOR_RON = """(
    schema_version: 1,
    character_id: "demo",
    body: Some((collision: Some((w_px: 12.0, h_px: 12.0)))),
    sockets: {{
        "feet": (point: (x: 8.0, y: {feet_y})),
    }},
    tags: ["demo"],
)
"""


def _write_render(root: Path, *, idle_ms: int = 120, feet_y: float = 14.0,
                  color: tuple = (200, 60, 60, 255)) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "demo_spritesheet.ron").write_text(_SHEET_RON.format(idle_ms=idle_ms))
    (root / "demo_actor.ron").write_text(_ACTOR_RON.format(feet_y=feet_y))
    # A 32x16 sheet: two 16x16 frames, a filled 12x12 body box each.
    img = Image.new("RGBA", (32, 16), (0, 0, 0, 0))
    for fx in (0, 16):
        for y in range(2, 14):
            for x in range(fx + 2, fx + 14):
                img.putpixel((x, y), color)
    img.save(root / "demo_spritesheet.png")
    return root


def test_self_compare_is_exact(tmp_path: Path) -> None:
    a = _write_render(tmp_path / "a")
    b = _write_render(tmp_path / "b")
    rep = compare_renders(load_render(a), load_render(b))
    assert rep.verdict == EXACT
    assert rep.structural_ok


def test_duration_drift_breaks_contract(tmp_path: Path) -> None:
    a = _write_render(tmp_path / "a", idle_ms=120)
    b = _write_render(tmp_path / "b", idle_ms=90)
    rep = compare_renders(load_render(a), load_render(b))
    assert rep.verdict == DIFFERS
    assert not rep.structural_ok
    anim = next(d for d in rep.dimensions if d.name == "animations")
    assert not anim.ok and any("duration_ms" in x for x in anim.diffs)


def test_socket_drift_breaks_contract(tmp_path: Path) -> None:
    # Sockets are measured pixel points -> compared in the geometry dimension,
    # with a small tolerance. A 5px shift is well past it.
    a = _write_render(tmp_path / "a", feet_y=14.0)
    b = _write_render(tmp_path / "b", feet_y=9.0)
    rep = compare_renders(load_render(a), load_render(b))
    assert rep.verdict == DIFFERS
    geom = next(d for d in rep.dimensions if d.name == "geometry")
    assert not geom.ok and any("feet" in x for x in geom.diffs)


def test_measured_geometry_within_tolerance_is_ok(tmp_path: Path) -> None:
    # A sub-pixel-ish socket shift (< geom_tol) must NOT break the contract —
    # measured geometry is rasterizer-sensitive by nature.
    a = _write_render(tmp_path / "a", feet_y=14.0)
    b = _write_render(tmp_path / "b", feet_y=13.0)
    rep = compare_renders(load_render(a), load_render(b), geom_tol=1.5)
    geom = next(d for d in rep.dimensions if d.name == "geometry")
    assert geom.ok


def test_pixel_only_redesign_is_contract_match(tmp_path: Path) -> None:
    """Same contract, materially different pixels -> a valid redesign result."""
    a = _write_render(tmp_path / "a", color=(200, 60, 60, 255))
    b = _write_render(tmp_path / "b", color=(40, 90, 220, 255))
    rep = compare_renders(load_render(a), load_render(b))
    assert rep.verdict == CONTRACT
    assert rep.structural_ok  # layout/animations/geometry/metadata all match
    pix = next(d for d in rep.dimensions if d.name == "pixels")
    assert not pix.ok


def test_small_pixel_delta_is_raster_equivalent(tmp_path: Path) -> None:
    a = _write_render(tmp_path / "a", color=(200, 60, 60, 255))
    b = _write_render(tmp_path / "b", color=(203, 63, 62, 255))  # within edge_tol=6
    rep = compare_renders(load_render(a), load_render(b), edge_tol=6, area_tol=1.0)
    assert rep.verdict == RASTER
    assert rep.structural_ok


def test_hybrid_frames_match_baked_frames_at_the_published_anchors(tmp_path: Path) -> None:
    baked = _write_render(tmp_path / "baked")
    hybrid = _write_render(tmp_path / "hybrid")
    hit = '''(animation: "hit", row_index: 1, frame_count: 1, duration_ms: 100,
        rects: [(x: 0, y: 0, w: 12, h: 12, page: 1, off: (2, 2))]),'''
    for root in (baked, hybrid):
        path = root / "demo_spritesheet.ron"
        text = path.read_text().replace("    ],\n)", f"        {hit}\n    ],\n)")
        text = text.replace('    label_width:', '    images: ["demo_spritesheet.png", "hit.png"],\n    label_width:')
        path.write_text(text)
        Image.new("RGBA", (12, 12), (40, 120, 230, 255)).save(root / "hit.png")

    # Only the declared baked clip uses a baked page.
    (hybrid / "demo_spritesheet.png").unlink()
    red = PartRaster("red", Image.new("RGBA", (12, 12), (200, 60, 60, 255)), (6., 6.))
    book = PartFlipbook("demo", (16, 16), (8., 14.), [red],
                        {"idle": (.12, [[PartDraw(0, (0., -6.))]] * 2)}, baked_clips=["hit"])
    table = book.write(hybrid)["ron"]
    table.write_text(" ".join(table.read_text().splitlines()))

    report = compare_renders(load_render(baked), load_render(hybrid))
    assert report.verdict == EXACT
    assert [(s.animation, s.frame) for s in report.pixels] == [("hit", 0), ("idle", 0), ("idle", 1)]

    path = hybrid / "demo_spritesheet.ron"
    path.write_text(path.read_text().replace("off: (2, 2)", "off: (3, 2)"))
    report = compare_renders(load_render(baked), load_render(hybrid))
    assert report.verdict == CONTRACT
    assert report.pixels[0].animation == "hit" and report.pixels[0].status == "differs"

    (hybrid / "hit.png").unlink()
    report = compare_renders(load_render(baked), load_render(hybrid))
    assert report.verdict == DIFFERS
    products = next(d for d in report.dimensions if d.name == "products")
    assert any("candidate demo/hit[0]" in diff and "hit.png" in diff for diff in products.diffs)


def test_painted_sheet_reads_the_selected_page_with_a_part_table_present(tmp_path: Path) -> None:
    root = _write_render(tmp_path / "reference")
    page = tmp_path / "selected.png"
    (root / "demo_spritesheet.png").rename(page)
    (root / "demo_parts.ron").write_text("Unusable part table")

    sheet = load_sheet(root / "demo_spritesheet.ron", resolve_page={"demo_spritesheet.png": page}.__getitem__)

    assert sheet.baked_frame_at("idle", 0).getpixel((8, 8)) == (200, 60, 60, 255)


def test_shared_grid_sheet_uses_each_members_offset(tmp_path: Path) -> None:
    path = tmp_path / "demo_spritesheet.ron"
    record = '''(target: "{name}", image: "demo.png", frame_width: 2, frame_height: 2,
        y_offset: {offset}, label_width: 1,
        rows: [(animation: "idle", row_index: 0, frame_count: 1, duration_ms: 100)]),'''
    path.write_text("[" + record.format(name="top", offset=0) + record.format(name="bottom", offset=2) + "]")
    page = Image.new("RGBA", (3, 4), "red")
    page.paste("blue", (1, 2, 3, 4))
    page.save(tmp_path / "demo.png")
    output = load_render(tmp_path)
    assert output.sheets["demo/top"].frame_at("idle", 0).getpixel((0, 0)) == (255, 0, 0, 255)
    assert output.sheets["demo/bottom"].frame_at("idle", 0).getpixel((0, 0)) == (0, 0, 255, 255)
