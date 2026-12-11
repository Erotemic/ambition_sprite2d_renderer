"""Art-only seam polish for both hounds, without changing their shared rig."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.targets.characters import evil_attack_hound, evil_spectral_wolf

ART = Path(__file__).resolve().parents[1] / "scripts" / "svg_art"
sys.path.insert(0, str(ART))
import evil_attack_hound_art as hound_art
import evil_spectral_wolf_art as wolf_art

SVG = "{http://www.w3.org/2000/svg}"
MARK = "  <!-- BEGIN AMBITION SVG RIG v1 -->"


@pytest.mark.parametrize("art", [hound_art, wolf_art])
def test_authored_svg_and_joint_contours(art):
    authored = art.svg()
    published, catalog = art.OUT.read_text().split(MARK, 1)
    assert published + "</svg>\n" == authored
    assert "END AMBITION SVG RIG v1" in catalog
    root = ET.fromstring(authored)
    groups = {g.get("id"): g for g in root.iter(SVG + "g")}
    gradients = {g.get("id"): g for g in root.iter(SVG + "linearGradient")}
    for name in hound_art._LIMB_CONTOURS:
        part = groups[name]
        fill = part[0]
        assert fill.tag == SVG + "path"
        assert not fill.get("stroke"), name
        if name.endswith("-upper"):
            gradient = name.split("-")[0] + "-leg-join"
            assert fill.get("fill") == f"url(#{gradient})"
            side = name.split("-")[0]
            upper, lower = (("coat", "leg") if side == "near" else ("far_upper", "far_lower"))
            expected = [hound_art.P[key] for key in (upper, lower)]
            if art is wolf_art:
                expected = [wolf_art.RECOLOUR.get(color, color) for color in expected]
            assert [gradients[gradient][i].get("stop-color") for i in (0, -1)] == expected
        for edge in list(part)[1:1 + len(hound_art._LIMB_CONTOURS[name])]:
            assert edge.get("fill") == "none"
            assert "Z" not in edge.get("d").upper()


@pytest.mark.parametrize("target", [evil_attack_hound, evil_spectral_wolf])
@pytest.mark.parametrize("row", ["idle", "run", "attack_side", "taunt"])
def test_hounds_render_with_polished_parts(target, row):
    doc = target._doc()
    n = dict((name, count) for name, count, _ in doc.rows())[row]
    im = target._render_frame(row, n // 2, n)
    assert im.size == (doc.frame["width"], doc.frame["height"])
    assert im.getchannel("A").getbbox() is not None


def test_spectral_fade_is_still_distinct():
    wolf = evil_spectral_wolf
    assert wolf.opacity("faded", 0, 8) == wolf.FAINT < wolf.SOLID
    assert wolf.opacity("death", 8, 9) == 0
    assert wolf._render_frame("death", 8, 9).getchannel("A").getbbox() is None
