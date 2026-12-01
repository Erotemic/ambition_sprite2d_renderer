"""Reference storage does not change any published pixels or replay decisions."""
import hashlib

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import (
    _FrameReferences, _FrameSubset, _PaintOnDemand, build_rig_flipbook, recorded_paint,
)


def test_reduced_parts_follow_the_canvas_filter_and_grid():
    piece = Image.new("RGBA", (9, 11))
    piece.paste((30, 140, 250, 185), (2, 1, 6, 10))

    def render(record, point, joint, resample):
        canvas = Image.new("RGBA", (48, 48))
        rigdoc.blit_rotated(canvas, piece, joint, point, 0, part_name="body")
        small = rigdoc.downsampled_canvas(canvas, (24, 24), resample)
        part, = record.ops_for(small)
        return part.sprite.size, part.sprite.tobytes(), part.pivot, part.world

    near = Image.Resampling.NEAREST
    smooth = Image.Resampling.LANCZOS
    samples = [((20, 23), (3, 4), near), ((20, 23), (3, 4), smooth),
               ((21, 23), (3, 4), smooth), ((20, 23), (5, 6), smooth)]
    expected = []
    for args in samples:
        with recorded_paint(paint=False) as record:
            expected.append(render(record, *args))
    assert len({sample[1] for sample in expected[:3]}) == 3
    assert expected[1][1] == expected[3][1] and expected[1][2] != expected[3][2]

    with recorded_paint(paint=False) as record:
        assert [render(record, *args) for args in samples] == expected
        piece.paste((240, 20, 40, 180), (2, 1, 6, 10))
        assert render(record, *samples[1])[1] != expected[1][1]


@pytest.mark.parametrize("spill", [False, True])
def test_reference_eviction_roundtrip_and_cleanup(spill):
    image = Image.new("RGBA", (8, 8), (21, 31, 41, 0))
    image.putpixel((2, 2), (51, 61, 71, 127))
    with _FrameReferences(max_bytes=256, spill=spill) as cache:
        for i in range(6):
            cache.put(("idle", i), image.copy())
            assert cache.memory_bytes <= 256
        directory = cache._disk[("idle", 0)][2].parent if spill else None
        assert bool(cache._disk) is spill
        assert bool(cache._encoded) is not spill
        for key in cache:
            assert cache[key].tobytes() == image.tobytes()
            assert cache.memory_bytes <= 256
        replacement = Image.new("RGBA", (8, 8), (33, 0, 0, 255))
        cache.put(("idle", 0), replacement)
        assert cache[("idle", 0)].tobytes() == replacement.tobytes()
    if directory is not None:
        assert not directory.exists()


def test_paint_on_demand_replaces_baseline_and_does_not_repaint(tmp_path):
    calls = []
    keys = [("idle", i) for i in range(4)]
    def baseline(key):
        return Image.new("RGBA", (8, 8), (0, 0, 0, 255))
    def paint(row, count):
        calls.append(row)
        return [Image.new("RGBA", (8, 8), (i, 0, 0, 255)) for i in range(count)]
    with _FrameReferences(max_bytes=0) as cache:
        cache.set_factory(keys, baseline)
        assert cache[keys[2]].getpixel((0, 0)) == (0, 0, 0, 255)
        on_demand = _PaintOnDemand(cache, {"idle": 4}, None, paint, set())
        subset = _FrameSubset(on_demand, [keys[2], keys[3]])
        assert calls == []
        assert [im.getpixel((0, 0))[0] for im in subset.values()] == [2, 3]
        assert [im.getpixel((0, 0))[0] for im in subset.values()] == [2, 3]
        assert calls == ["idle"]
        assert cache[keys[2]].getpixel((0, 0))[0] == 2


@pytest.mark.parametrize("paint", [True, False])
@pytest.mark.parametrize("clip", [True, False])
def test_reference_eviction_keeps_published_parts_and_every_accepted_frame(monkeypatch, paint, clip):
    piece = Image.new("RGBA", (32, 32), (220, 20, 10, 255))
    rows = [("idle", 5, 100), ("walk", 4, 120)]
    def render(row, index, count):
        canvas = Image.new("RGBA", (128, 128))
        rigdoc.blit_rotated(canvas, piece, (16, 16), (64 + index * 2, 64), 0, part_name="body")
        return rigdoc.downsampled_canvas(canvas, (64, 64))
    def render_clip(row, count):
        return [render(row, i, count) for i in range(count)]
    def build(limit):
        monkeypatch.setenv("AMBITION_ART_REFERENCE_CACHE_MB", str(limit))
        accepted = []
        book = build_rig_flipbook("references", rows, render, None, (32, 32), (64, 64),
                                  render_clip=render_clip if clip else None, paint=paint,
                                  accepted=lambda r, i, frame: accepted.append((r, i, hashlib.sha256(frame.tobytes()).hexdigest())))
        book.pack()
        return book.to_ron(), [page.tobytes() for page in book.pages], accepted
    assert build(0) == build(128)


@pytest.mark.parametrize("paint", [True, False])
def test_reference_eviction_does_not_hide_unrecorded_paint(monkeypatch, paint):
    monkeypatch.setenv("AMBITION_ART_REFERENCE_CACHE_MB", "0")
    piece = Image.new("RGBA", (32, 32), (220, 20, 10, 255))
    def render(row, index, count):
        canvas = Image.new("RGBA", (128, 128))
        rigdoc.blit_rotated(canvas, piece, (16, 16), (64, 64), 0, part_name="body")
        image = rigdoc.downsampled_canvas(canvas, (64, 64))
        if index == 0:
            # Paint a visible shape outside the recorder's seams.
            image.paste((0, 255, 0, 255), (8, 8, 20, 20))
        return image
    with pytest.raises(AssertionError, match="outside rigdoc's seams"):
        build_rig_flipbook("poison", [("idle", 3, 100)], render, None, (32, 32), (64, 64), paint=paint)


def test_derived_frames_are_discarded_not_encoded_or_spilled():
    calls = []
    def factory(key):
        calls.append(key)
        return Image.new("RGBA", (8, 8))
    keys = [("idle", i) for i in range(5)]
    with _FrameReferences(max_bytes=256, spill=True) as cache:
        cache.set_factory(keys, factory)
        for key in keys:
            cache[key]
        assert len(cache._memory) == 1
        assert not cache._encoded and not cache._disk
        cache[keys[0]]
        assert calls == keys + keys[:1]
