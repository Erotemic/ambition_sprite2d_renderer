"""A bundle keeps the review files that the inspector shows, in a small form."""
import gzip
import os

from PIL import Image

from ambition_sprite2d_renderer import publication_review as review
from ambition_sprite2d_renderer.publication_store import Store

NAMES = ("bo_preview_labeled.png", "bo_hitboxes_debug.png", "bo_canonical.png", "bo_canonical_transparent.png",
         "bo.svg", "bo.mirrored.svg", "bo_front.rig.json", "rig/bo.svg", "bo_notes.txt")
KEPT = {"bo_canonical.webp", "bo.svgz", "bo_notes.txt"}
SVG = b"<svg xmlns='http://www.w3.org/2000/svg'/>"


def draw(folder):
    for name in NAMES:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".png"):
            Image.new("RGBA", (40, 60), (200, 60, 30, 0 if "transparent" in name else 255)).save(path)
        else:
            path.write_bytes(SVG)
    Image.new("RGBA", (8, 8), (1, 2, 3, 255)).save(folder / "bo_parts.png")


def test_a_render_directory_keeps_the_still_and_the_design(tmp_path):
    source, out = tmp_path / "render", tmp_path / "review"
    source.mkdir()
    draw(source)
    runtime = {(source / "bo_parts.png").resolve()}
    before = sorted(source.rglob("*"))
    found = review.compact(source, out, runtime)
    assert {name for name, _ in found.values()} == KEPT
    # Another form of the character reads these files after this.
    assert sorted(source.rglob("*")) == before
    assert gzip.decompress(found[source / "bo.svg"][1].read_bytes()) == SVG
    with Image.open(found[source / "bo_canonical_transparent.png"][1]) as still:
        assert still.size == (40, 60) and still.convert("RGBA").getpixel((5, 5))[3] == 0
    # A sheet that is used again has the small form already.
    again = review.compact(out, tmp_path / "again", set())
    assert {name for name, _ in again.values()} == KEPT - {"bo_notes.txt"} and not (tmp_path / "again").exists()


def test_old_bundles_become_compact_and_their_children_follow(tmp_path):
    source = tmp_path / "render"
    source.mkdir()
    draw(source)
    store = Store(tmp_path / "store")
    files = {f"review/{name}": (source / name, "review", "full") for name in NAMES}
    files["sprites/full/bo_parts.png"] = (source / "bo_parts.png", "runtime", "full")
    parent = store.accept("target:bo", files, {"inputs": {}})
    child = store.accept("atlas:full", {"sprite_packs/a.png": (source / "bo_parts.png", "runtime", "full")}, {"inputs": {}},
                         parents={"target:bo": parent})
    before = store.publish({"target:bo": parent, "atlas:full": child}, store.selected())

    assert review.compact_selected(store) == {"bundles": 2, "changed": 2}
    after = store.selected()
    bundle = store.bundle(after["bundles"]["target:bo"])
    assert {name.removeprefix("review/") for name, row in bundle["files"].items() if row["role"] == "review"} == KEPT
    assert store.bundle(after["bundles"]["atlas:full"])["parents"] == {"target:bo": after["bundles"]["target:bo"]}
    assert "stale" not in after and store.audit() == {}
    for logical, row in before["files"].items():
        assert after["files"][logical]["sha256"] == row["sha256"]
        assert os.path.samefile(store.root / after["files"][logical]["path"], store.root / row["path"])
    assert review.compact_selected(store)["changed"] == 0
