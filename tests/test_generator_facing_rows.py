"""Both sheet paths must publish and draw paired visual rows."""
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.authoring import sheet, shape_rig
from ambition_sprite2d_renderer.authoring.facing_rows import FacingRows, symmetric_horizontal_crop
from ambition_sprite2d_renderer.authoring.generator import CharacterGenerator
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, resolve_tween_rows
from ambition_sprite2d_renderer.registry import CharacterJob, RenderConfig
from ambition_sprite2d_renderer.registry.pack_groups import PackPolicy


class AsymmetricGenerator(CharacterGenerator):
    target = "facing_fixture"
    publishes_part_flipbook = True
    publishes_alternate_facing = True
    ANIMATIONS = {"idle": {"frames": 2, "duration_ms": 100},
                  "walk": {"frames": 3, "duration_ms": 60},
                  "unselected": {"frames": 1, "duration_ms": 80}}

    def build_spec(self, job):
        return {}

    def _paint(self, animation, index, size, alternate):
        im = Image.new("RGBA", size)
        body = shape_rig.piece(("facing_fixture", "body"), (12, 20), (6., 10.),
                               lambda d: d.rectangle((0, 0, 11, 19), fill=(0, 110, 0, 255)))
        gear = shape_rig.piece(("facing_fixture", "gear"), (4, 8), (2., 4.),
                               lambda d: d.rectangle((0, 0, 3, 7), fill=(255, 50, 0, 255)))
        root = size[0] / 2 + (10 if alternate else -10)
        y = size[1] / 2
        # A right-hand attachment on the near plane in the original, on the
        # far plane in the alternate. An extra extension makes the crop
        # asymmetric without moving the body.
        if alternate:
            shape_rig.place(im, gear, (root-7-index, y), 0., "right_hand_gear")
        shape_rig.place(im, body, (root, y), 0., "body")
        if not alternate:
            shape_rig.place(im, gear, (root+28+index, y), 0., "right_hand_gear")
        return im

    def render_frame(self, spec, animation, frame_index, size, job):
        return self._paint(animation, frame_index, size, False)

    def render_alternate_frame(self, spec, animation, frame_index, size, job):
        return self._paint(animation, frame_index, size, True)

    def attack_hitboxes(self, size):
        return {"walk": {"bbox": (50, 30, 12, 8), "active_frames": [1]}}


@pytest.fixture
def configured(monkeypatch):
    gen = AsymmetricGenerator()
    job = CharacterJob(target=gen.target, animations=["idle", "walk"],
                       render=RenderConfig(frame_width=96, frame_height=96, render_scale=1,
                                           supersample=1, label_width=0))
    monkeypatch.setattr(sheet, "get_generator", lambda target: gen)
    monkeypatch.setattr(sheet, "policy_for", lambda target: PackPolicy(page_size=128))
    return gen, job


def test_selected_rows_and_timing(configured):
    gen, job = configured
    plan = gen.publication_rows(job.animations)
    assert list(plan.animations) == ["idle", "walk", "idle~mirrored", "walk~mirrored"]
    assert plan.mirror_of == {"idle~mirrored": "idle", "walk~mirrored": "walk"}
    assert plan.animations["walk"] == plan.animations["walk~mirrored"]
    assert plan.tween_rows(["walk"]) == ["walk", "walk~mirrored"]
    assert resolve_tween_rows(gen.target, plan, ["walk~mirrored"]) == ["walk~mirrored"]
    with pytest.raises(KeyError):
        gen.publication_rows(["idle~mirrored"])
    with pytest.raises(ValueError):
        gen.publication_rows(["idle", "idle"])
    with pytest.raises(ValueError):
        FacingRows.from_animations({"idle": {}, "idle~mirrored": {}}, ["idle"], alternate=True)
    assert symmetric_horizontal_crop(96, 14, 70) == (14, 82)
    assert symmetric_horizontal_crop(95, 25, 84) == (11, 84)


def test_frame_source_dispatch(configured):
    gen, job = configured
    source = gen.frames_for(job)
    for size in [(96, 96), (48, 48)]:
        normal = source.frame("walk", 1, 3, size)
        other = source.frame("walk~mirrored", 1, 3, size)
        assert other.size == size
        assert normal.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes() != other.tobytes()
    assert source.mirror_of["walk~mirrored"] == "walk"


@pytest.mark.parametrize("part_first", [False, True])
def test_sheet_and_flipbook_publication(configured, monkeypatch, tmp_path, part_first):
    gen, job = configured
    monkeypatch.setattr(sheet, "_publishes_part_first", lambda *args: part_first)
    path = tmp_path / f"{gen.target}_spritesheet.png"
    _, yaml_path = sheet.write_spritesheet(job, path)
    manifest = yaml.safe_load(yaml_path.read_text())
    plan = gen.publication_rows(job.animations)
    assert manifest.get("drawn_from_parts", False) == part_first
    rows = {r["animation"]: r for r in manifest["rows"]}
    assert set(rows) == set(plan.animations)
    ron = yaml_path.with_suffix(".ron").read_text()
    for twin, original in plan.mirror_of.items():
        assert rows[twin]["mirror_of"] == original
        assert rows[twin]["duration_ms"] == rows[original]["duration_ms"]
        assert rows[twin]["frame_count"] == rows[original]["frame_count"]
        assert f'mirror_of: Some("{original}")' in ron
    metrics = manifest["body_metrics"]
    assert set(metrics["animations"]) == set(job.animations)
    assert metrics["animations"]["walk"]["hitbox"]["active_frames"] == [1]
    w, h = manifest["frame_width"], manifest["frame_height"]
    x, y = (manifest["crop"]["offset"][axis] for axis in ("x", "y"))
    assert x > 0 and 2*x+w == 96
    book = PartFlipbook.from_published(tmp_path / f"{gen.target}_parts.ron")
    assert not book.baked_clips
    assert set(book.clips) == set(rows)
    assert set(book.tweens) == {"walk", "walk~mirrored"}
    assert book.frame_count() == sum(info["frames"] for info in plan.animations.values())
    assert book.feet == pytest.approx((metrics["feet_pixel"]["x"], metrics["feet_pixel"]["y"]))
    for name, info in plan.animations.items():
        for i in range(info["frames"]):
            expected = plan.render(gen, {}, name, i, (96, 96), job).crop((x, y, x+w, y+h))
            assert book.recompose(name, i).tobytes() == expected.tobytes(), (name, i)
    # A visual row pair reuses the same body raster.
    body_parts = {d.part for _, frames in book.clips.values() for frame in frames
                  for d in frame if d.track == "body"}
    assert len(body_parts) == 1
    normal = [d.track for d in book.clips["idle"][1][0]]
    alternate = [d.track for d in book.clips["idle~mirrored"][1][0]]
    assert normal.index("body") < normal.index("right_hand_gear")
    assert alternate.index("right_hand_gear") < alternate.index("body")


def test_no_change_for_symmetric_generator(configured):
    gen, job = configured
    gen.publishes_alternate_facing = False
    pages, manifest = sheet.build_spritesheet(job)
    assert pages
    assert [row["animation"] for row in manifest["rows"]] == job.animations
    assert all("mirror_of" not in row for row in manifest["rows"])
    assert 2*manifest["crop"]["offset"]["x"] + manifest["frame_width"] != 96


def test_missing_alternate_art_fails_closed(configured, monkeypatch):
    gen, job = configured
    monkeypatch.setattr(AsymmetricGenerator, "render_alternate_frame", CharacterGenerator.render_alternate_frame)
    with pytest.raises(NotImplementedError, match="alternate-facing art"):
        sheet.build_spritesheet(job)
