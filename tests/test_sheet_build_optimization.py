from __future__ import annotations

from PIL import Image

from ambition_sprite2d_renderer.authoring.sheet_build import build_sheet, font


def test_untrimmed_sheet_reuses_rendered_canonical_and_runtime_grid(tmp_path, monkeypatch):
    # Only a reference render draws the labeled sheet.
    monkeypatch.setenv("AMBITION_PAINT_REFERENCE", "1")
    calls: list[tuple[str, int, int]] = []

    def render(animation: str, index: int, count: int) -> Image.Image:
        calls.append((animation, index, count))
        image = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        image.putpixel((index + 1, 1), (255, 255, 255, 255))
        return image

    outputs = build_sheet(
        target="tiny",
        rows=[("idle", 2, 100), ("wave", 1, 120)],
        render_fn=render,
        out_dir=tmp_path,
        frame_size=(8, 8),
        label_width=64,
        auto_crop=False,
        trim=False,
    )

    assert calls == [("idle", 0, 2), ("idle", 1, 2), ("wave", 0, 1)]

    sheet = Image.open(outputs["spritesheet"]).convert("RGBA")
    preview = Image.open(outputs["preview"]).convert("RGBA")
    assert preview.size == sheet.size

    frame_x = 64 + 7
    assert sheet.getpixel((frame_x, 7))[3] == 0
    assert preview.getpixel((frame_x, 7)) == (43, 33, 40, 255)


def test_sheet_label_fonts_are_cached_by_size():
    assert font(14) is font(14)
    assert font(11) is font(11)
    assert font(14) is not font(11)


def test_pirate_body_metadata_follows_one_crop_translation(tmp_path, monkeypatch):
    import math
    import yaml
    from PIL import ImageDraw
    from ambition_sprite2d_renderer.targets.characters import pirate_heavy as pirate

    spec = next(iter(pirate.VARIANTS.values()))
    x0, y0, x1, y1 = pirate._body_box(spec)
    box = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))

    def draw(_anim, _index, _count, spec):
        image = Image.new("RGBA", pirate.WORK_FRAME_SIZE)
        ImageDraw.Draw(image).rectangle((box[0], box[1], box[2] - 1, box[3] - 1), fill="green")
        return image

    monkeypatch.setattr(pirate, "ROWS", [("idle", 1, 100)])
    monkeypatch.setattr(pirate, "_draw_variant", draw)
    monkeypatch.setattr(pirate, "publish_rig_flipbook", lambda *_: {})
    pirate.render_variant(spec, tmp_path)
    manifest = yaml.safe_load(next(tmp_path.glob("*_spritesheet.yaml")).read_text())
    body = manifest["body_metrics"]["body_pixel_bbox"]
    feet = manifest["body_metrics"]["feet_pixel"]
    assert body == {"x": 10, "y": 10, "w": box[2] - box[0], "h": box[3] - box[1]}
    assert feet == {"x": 10 + body["w"] / 2, "y": 10 + body["h"]}


def test_heavy_pirate_canonical_paints_one_variant(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer.registry.discovery import load_module_targets
    from ambition_sprite2d_renderer.targets.characters import pirate_heavy as pirate

    draws = []

    def draw(row, index, count, spec):
        draws.append((row, index, count, spec.slug))
        return Image.new("RGBA", (16, 16), "white")

    monkeypatch.setattr(pirate, "_draw_variant", draw)
    target, = load_module_targets("characters", "pirate_heavy")

    default = target.render_canonical(tmp_path)
    named = target.render_canonical(tmp_path, look="iron_mary")

    assert draws == [("idle", 1, 6, "broadside_bess"), ("idle", 1, 6, "iron_mary")]
    assert {default.name, named.name} == {
        "pirate_heavy_canonical_transparent.png",
        "pirate_heavy.iron_mary_canonical_transparent.png",
    }
    assert set(tmp_path.iterdir()) == {default, named}


def test_mite_still_skips_the_gameplay_floor_measurement(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.registry.discovery import load_module_targets

    calls = []

    def paint(doc, row, index, count):
        calls.append((doc.name, row, index, count))
        return Image.new("RGBA", (doc.frame["width"], doc.frame["height"]), "white")

    monkeypatch.setattr(RigDocument, "render_frame", paint)
    target, = load_module_targets("characters", "dividing_mite_v2")
    still = target.render_canonical(tmp_path)

    assert still.is_file()
    assert calls == [("dividing_mite_v2", "idle", 1, 8)]



def test_trimmed_preview_uses_local_opaque_label_drawing():
    from ambition_sprite2d_renderer.authoring.sheet_build import _trimmed_labeled_preview

    frame0 = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    frame0.putpixel((1, 1), (255, 255, 255, 255))
    frame1 = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    frame1.putpixel((2, 1), (255, 255, 255, 255))
    rendered_rows = [
        ("idle", 2, 100, [(frame0, {}), (frame1, {})]),
        ("wave", 1, 120, [(frame0, {})]),
    ]

    preview = _trimmed_labeled_preview(rendered_rows, 8, 8, 64)
    assert preview.size == (80, 16)
    assert preview.getpixel((1, 1)) == (20, 23, 31, 255)
    assert preview.getpixel((64 + 1, 1)) == (255, 255, 255, 255)


def test_sheet_publishes_sampled_hit_shapes_with_their_clock(tmp_path):
    import yaml

    triangle = [(1.0, 1.0), (5.0, 1.0), (3.0, 5.0)]
    outputs = build_sheet(
        target='sampled', rows=[('swing', 2, 40)],
        render_fn=lambda *_: Image.new('RGBA', (8, 8), 'white'),
        out_dir=tmp_path, frame_size=(8, 8), auto_crop=False, trim=False,
        animation_key_map={'swing': 'swing'},
        attack_hitboxes={'swing': {'poly': triangle,
                                  'frames': [{'poly': []}, {'poly': triangle}]}},
    )
    manifest = yaml.safe_load(outputs['yaml'].read_text())
    animation = manifest['body_metrics']['animations']['swing']
    assert animation['frame_duration_secs'] == 0.04
    assert not animation['hitbox']['frames'][0]['poly']
    assert len(animation['hitbox']['frames'][1]['poly']) == 3
    # RON is the runtime format; a YAML-only sample would never reach the engine.
    ron = outputs['ron'].read_text()
    assert 'frame_duration_secs: Some(0.04)' in ron
    assert 'frames: [(), (poly:' in ron


def test_part_kit_publishes_weapon_contact_with_a_fixed_body(tmp_path):
    import yaml
    from ambition_sprite2d_renderer.authoring import rigdoc
    from ambition_sprite2d_renderer.targets.characters._ai_era_kit import Kit

    body = Image.new("RGBA", (6, 10), "white")

    def draw(row, frame, count):
        canvas = Image.new("RGBA", (32, 32))
        rigdoc.blit_rotated(canvas, body, (0, 0), (10, 13), 0, part_name="body")
        return canvas

    blade = [(16, 15), (25, 15), (23, 17)]
    Kit((32, 32)).render(
        "sampled_part_kit", [("cut", 2, 50)], draw, tmp_path, {},
        (10, 13, 16, 23),
        attack_hitboxes={"cut": {"poly": blade, "frames": [{"poly": []}, {"poly": blade}]}},
    )

    manifest = yaml.safe_load((tmp_path / "sampled_part_kit_spritesheet.yaml").read_text())
    attack = manifest["body_metrics"]["animations"]["cut"]
    assert not attack["hitbox"]["frames"][0]["poly"]
    assert len(attack["hitbox"]["frames"][1]["poly"]) == 3
    assert "hurtbox" not in attack


def test_part_first_bounds_match_pixel_capture_path(tmp_path, monkeypatch):
    import hashlib
    import yaml
    from ambition_sprite2d_renderer.authoring import rigdoc, sheet_build

    rows = [("idle", 5, 100), ("walk", 6, 80)]
    piece = Image.new("RGBA", (16, 32), (30, 90, 110, 255))
    piece.putpixel((2, 5), (40, 60, 90, 3))

    def render(row, index, count):
        canvas = Image.new("RGBA", (256, 192))
        rigdoc.blit_rotated(canvas, piece, (8, 16), (60 + 10 * index, 80 + (row == "walk") * 40),
                            0, part_name="body")
        return rigdoc.downsampled_canvas(canvas, (128, 96))

    def build(name, hook, crop):
        monkeypatch.setattr(sheet_build, "FRAME_CAPTURE_HOOK", hook)
        (tmp_path / name).mkdir()
        out = build_sheet("bounds_test", rows, render, tmp_path / name, frame_size=(128, 96),
                          frame_padding=(2, 4, 6, 8), parts=True, auto_crop=crop, crop_margin=3,
                          frame_meta_fn=lambda r, i, n: {"anchors": {"hand": {"x": 12 + i, "y": 24}}},
                          animation_key_map={"idle": "idle", "walk": "walk"})
        assert yaml.safe_load(out["yaml"].read_text())["drawn_from_parts"] is True
        book = out["flipbook"]
        return ([out[k].read_bytes() for k in ("yaml", "ron", "actor", "canonical", "canonical_transparent")],
                book.to_ron(), [hashlib.sha256(p.tobytes()).digest() for p in book.pages])

    for crop in (True, False):
        captured = []
        def hook(target, row, index, image):
            assert isinstance(image, Image.Image)
            captured.append((row, index))
        assert build(f"summary-{crop}", None, crop) == build(f"capture-{crop}", hook, crop)
        assert captured == [(row, i) for row, count, _ in rows for i in range(count)]


def test_baked_sheet_keeps_part_recording_in_its_published_coordinates(tmp_path):
    import yaml
    from ambition_sprite2d_renderer.authoring import rigdoc
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, publish_rig_flipbook

    rows = [("idle", 1, 80)]
    frame_size = (40, 32)
    root = Image.new("RGBA", (20, 18), "blue")
    child = Image.new("RGBA", (20, 18), "red")
    calls = []

    def render(row, index, count):
        calls.append((row, index))
        frame = Image.new("RGBA", frame_size)
        rigdoc.blit_rotated(frame, root, (10, 9), (15, 13), 0, part_name="root")
        rigdoc.blit_rotated(frame, child, (10, 9), (16, 13), 0, part_name="child")
        return frame

    # Two overlapping rasters use more atlas space than this cropped frame.
    transform = {}
    out = build_sheet("overlap", rows, render, tmp_path, frame_size=frame_size,
                      parts=True, label_width=8, trim=False, frame_padding=(2, 4, 0, 0),
                      crop_margin=0, track_parents={"child": "root"}, frame_transform_out=transform)
    assert out["spritesheet"].is_file()
    calls_before_publish = len(calls)
    products = publish_rig_flipbook("overlap", rows, render, out, transform, tmp_path)
    assert len(calls) == calls_before_publish

    book = PartFlipbook.from_published(products["ron"])
    sheet = yaml.safe_load(out["yaml"].read_text())
    assert book.realize == "baked"
    assert book.track_parents == {"child": "root"}
    assert book.feet == tuple(sheet["body_metrics"]["feet_pixel"][key] for key in ("x", "y"))
    with Image.open(out["canonical_transparent"]) as frame:
        assert book.recompose("idle", 0).tobytes() == frame.tobytes()


def test_bottom_crop_keeps_the_feet_at_the_ground(tmp_path):
    import yaml

    # The Performer's frame lost space below the feet. Its origin did not move.
    frame = Image.new("RGBA", (16, 24))
    frame.paste("green", (0, 0, 16, 12))
    build_sheet(
        target="hang",
        rows=[("idle", 1, 100)],
        render_fn=lambda *_: frame,
        frame_size=frame.size,
        out_dir=tmp_path,
        auto_crop=True,
        crop_margin=0,
        body_metrics_fn=lambda *_: {
            "body_pixel_bbox": {"x": 0, "y": 0, "w": 16, "h": 12},
            "feet_pixel": {"x": 8, "y": 12},
            "feet_anchor_norm": {"x": 0.0, "y": 0.0},
        },
    )
    sheet = yaml.safe_load(next(tmp_path.glob("*_spritesheet.yaml")).read_text())
    assert sheet["frame_height"] == 12
    assert sheet["body_metrics"]["feet_anchor_norm"]["y"] == -0.5
