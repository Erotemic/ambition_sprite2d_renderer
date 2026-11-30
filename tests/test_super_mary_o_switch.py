"""Castle switch artwork contracts, independent of global target discovery."""
from PIL import Image

from ambition_sprite2d_renderer.targets.props import super_mary_o_construction as art


def _row(image: Image.Image, y: int) -> Image.Image:
    return image.crop((0, y, image.width, y + 1))


def test_switch_cap_travel_matches_castle_support_drop() -> None:
    spec = art.SPECS["super_mary_o_switch"]
    assert spec.frame_size == (64, 64)
    assert spec.rows == [("idle", 2, 420), ("pressed", 1, 150)]
    raised = spec.renderer("idle", 0, 2)
    pulse = spec.renderer("idle", 1, 2)
    pressed = spec.renderer("pressed", 0, 1)
    ra, pa = raised.getchannel("A"), pressed.getchannel("A")
    rb, pb = ra.getbbox(), pa.getbbox()
    assert rb is not None and pb is not None
    assert rb[1] == 6
    assert pb[1] - rb[1] == 20  # 5 logical units; 15 px in the 48 px world square.
    assert rb[3] == pb[3] == 64
    assert _row(raised, 63).tobytes() == _row(pressed, 63).tobytes()
    assert ra.tobytes() == pulse.getchannel("A").tobytes()
    # Idle pulse affects only the pedestal indicators, not the cap or stem.
    assert raised.crop((0, 0, 64, 44)).tobytes() == pulse.crop((0, 0, 64, 44)).tobytes()
    assert raised.tobytes() != pulse.tobytes()
    # The visible upper cap keeps its actual raster geometry through the press.
    # Restrict to the cap pixels above the fixed front rim's occlusion.
    for y in range(6, 14):
        for x in range(12, 53):
            if ra.getpixel((x, y)):
                assert raised.getpixel((x, y)) == pressed.getpixel((x, y + 20))


def test_switch_stays_connected_and_registered() -> None:
    spec = art.SPECS["super_mary_o_switch"]
    for name, count, _ in spec.rows:
        for i in range(count):
            frame = spec.renderer(name, i, count)
            assert frame.size == spec.frame_size
            assert spec.frame_meta(name, i, count) == {"construction": {"kind": "switch"}}
            pixels = frame.getchannel("A")
            remaining = {(x, y) for y in range(frame.height) for x in range(frame.width)
                         if pixels.getpixel((x, y))}
            assert remaining
            stack = [remaining.pop()]
            while stack:
                x, y = stack.pop()
                for point in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
                    if point in remaining:
                        remaining.remove(point)
                        stack.append(point)
            assert not remaining
