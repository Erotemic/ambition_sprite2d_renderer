"""The Math sign-wave prop gags publish as a reusable detached catalog."""
from PIL import Image

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.props import math_sign_wave_vfx as fx
from ambition_sprite2d_renderer.yaml_io import safe_load


def test_catalog_discovery_and_runtime_collection(regen_roster):
    report = discover_all_targets()
    assert fx.TARGET_NAME in report.targets
    assert fx.TARGET_NAME in regen_roster
    assert {name for name, _, _ in fx.ROWS} == set(fx.SPECS) == set(fx.DRAWERS) == set(fx.ORIGINS)
    assert all(name.startswith("math_") for name in fx.SPECS)


def test_publication_and_anchor_integrity(tmp_path):
    outputs = fx.render(tmp_path)
    assert len(outputs) == 8
    manifest = safe_load((tmp_path / f"{fx.TARGET_NAME}_spritesheet.yaml").read_text())
    notes = safe_load((tmp_path / f"{fx.TARGET_NAME}_authoring.yaml").read_text())
    assert manifest["fx"] == fx.FX
    assert (manifest["frame_width"], manifest["frame_height"]) == fx.FRAME_SIZE
    assert [(row["animation"], row["frame_count"], row["duration_ms"]) for row in manifest["rows"]] == fx.ROWS
    page = Image.open(tmp_path / manifest["image"]).convert("RGBA")
    for row in manifest["rows"]:
        name = row["animation"]
        assert notes["animations"][name]["loop"] is True
        frames = []
        areas = []
        for rect in row["rects"]:
            assert (rect["w"], rect["h"]) == fx.FRAME_SIZE
            origin = dict(zip(("x", "y"), fx.ORIGINS[name]))
            assert rect["anchors"]["origin"] == origin
            assert rect["anchors"][fx.SPECS[name]["extra_anchor"]] == origin
            x, y, w, h = (rect[k] for k in ("x", "y", "w", "h"))
            image = page.crop((x, y, x + w, y + h))
            alpha = image.getchannel("A")
            areas.append(sum(alpha.histogram()[32:]))
            bounds = alpha.point(lambda a: 255 if a >= 16 else 0).getbbox()
            assert bounds is not None, name
            x0, y0, x1, y1 = bounds
            assert 0 < x0 < x1 < w and 0 < y0 < y1 < h, (name, bounds)
            frames.append(image.tobytes())
        assert min(areas) > 500, name
        assert max(areas) > 2000, name
        assert len(set(frames)) >= len(frames) - 1, name
        assert not row["rects"][-1]["effect"]["clear_frame"]


def test_publication_is_deterministic(tmp_path):
    out1 = fx.render(tmp_path / "a")
    out2 = fx.render(tmp_path / "b")
    assert {p.name: p.read_bytes() for p in out1} == {p.name: p.read_bytes() for p in out2}


def test_motion_is_periodic_and_supports_are_fixed():
    import numpy as np

    # The hand is a rigid, hinged assembly; its length and base do not change.
    for p in np.linspace(0, 1, 25):
        wrist, theta = fx._hand_pose(p)
        assert np.isclose(np.linalg.norm(np.asarray(wrist)-fx.PIVOT), 8.5)
        assert np.allclose(wrist, fx._hand_pose(p+1)[0])
        assert np.isclose(theta, fx._hand_pose(p+1)[1])
    assert fx._hand_pose(.25)[0][0] > fx.PIVOT[0]+4
    assert fx._hand_pose(.75)[0][0] < fx.PIVOT[0]-4

    # The flexible sign's central fastener is pinned. Its deflection is a
    # traveling sine plus a uniform translation, never a changing frequency.
    x = np.linspace(24.,120.,97)
    for p in np.linspace(0, 1, 25):
        d = fx._sine_displacement(x,p)
        assert np.allclose(d,fx._sine_displacement(x,p+1))
        assert np.isclose(fx._sine_displacement(fx.BASE[0],p),0.)
        assert np.isclose(d.max()-d.min(),2*fx.SINE_AMPLITUDE,atol=.03)

    # Test the painted frames too: the hand must not fade out and neither
    # sign may move its footing. The loop seam is a normal adjacent-frame step.
    for name,n,_ in fx.ROWS:
        images = []
        for i in range(n):
            c = fx.Canvas(fx.FRAME_SIZE)
            fx.DRAWERS[name](c,i/n)
            images.append(np.asarray(c.finish()))
        assert all(np.array_equal(im[108:],images[0][108:]) for im in images)
        if name == 'math_hand_wave_sign':
            assert all(np.array_equal(im[62:],images[0][62:]) for im in images)
            hand_areas = [np.count_nonzero(im[:45,:,3] > 200) for im in images]
            assert min(hand_areas) > 300
            assert min(hand_areas) > .7*max(hand_areas)
        diffs = [np.count_nonzero(np.any(a!=b,axis=2)) for a,b in zip(images,images[1:])]
        seam = np.count_nonzero(np.any(images[-1]!=images[0],axis=2))
        assert seam <= max(diffs)*1.15
