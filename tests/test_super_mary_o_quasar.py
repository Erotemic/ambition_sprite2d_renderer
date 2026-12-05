"""The pocket quasar retains its fixed pickup and publication contract."""
from PIL import Image

from ambition_sprite2d_renderer.targets.props import super_mary_o_props as art


TARGET = "super_mary_o_cosmic_quasar"


def test_quasar_loop_and_fixed_canvas():
    spec = art.SPECS[TARGET]
    assert spec.rows == [("idle", 6, 90)]
    frames = [spec.renderer("idle", i, 6) for i in range(6)]
    assert len({im.tobytes() for im in frames}) == 6
    assert spec.renderer("idle", 6, 6).tobytes() == frames[0].tobytes()
    for i, im in enumerate(frames):
        assert im.size == (96, 96)
        assert im.mode == "RGBA"
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        assert 0 < x0 < x1 < 96 and 0 < y0 < y1 < 96
        # Keep stable margins and a centered pickup silhouette across the loop.
        assert 14 <= x0 <= 18 and 81 <= x1 <= 85
        assert 16 <= y0 <= 20 and 83 <= y1 <= 87
        assert im.getpixel((48, 50))[3] == 255
        assert spec.renderer("idle", i + 6, 6).tobytes() == im.tobytes()


def test_quasar_small_sprite_readability():
    # Use the world-item size and linear sampling as a scale probe.
    # The readable part is an opaque core plus a softer emissive envelope.
    for i in range(6):
        im = art.SPECS[TARGET].renderer("idle", i, 6)
        small = im.resize((28, 28), Image.Resampling.BILINEAR)
        opaque = small.getchannel("A").point(lambda a: 255 if a >= 220 else 0)
        glow = small.getchannel("A").point(lambda a: 255 if a >= 64 else 0)
        ox0, oy0, ox1, oy1 = opaque.getbbox()
        gx0, gy0, gx1, gy1 = glow.getbbox()
        assert ox1 - ox0 >= 14 and oy1 - oy0 >= 14
        assert gx1 - gx0 >= 18 and gy1 - gy0 >= 17
        pixels = [small.getpixel((x, y))
                  for y in range(28) for x in range(28)]
        assert sum(a >= 220 for r, g, b, a in pixels) >= 85
        # Keep a bright readable nucleus / jet spine.
        assert sum(a >= 220 and min(r, g, b) >= 185
                   for r, g, b, a in pixels) >= 8
        # The softened silhouette should leave a noticeable semitransparent falloff.
        assert sum(32 <= a < 220 for r, g, b, a in pixels) >= 25
        assert all(min(small.getpixel((14, y))[:3]) >= 185
                   and small.getpixel((14, y))[3] >= 220
                   for y in range(13, 16))


def test_quasar_publication_and_pickup_metadata(tmp_path):
    target = art.TARGETS[TARGET]
    meta = target["actor_metadata"]
    assert meta["actor"]["character_id"] == "prop_" + TARGET
    assert meta["body"]["body_kind"] == "Pickup"
    assert {"quasar", "invincibility", "pickup"} <= set(meta["tags"])
    outputs = target["render"](tmp_path)
    assert len(outputs) == 7
    assert all(p.is_file() and p.stat().st_size for p in outputs)
    assert (tmp_path / f"{TARGET}_spritesheet.ron").is_file()
    assert (tmp_path / f"{TARGET}_actor.ron").is_file()
