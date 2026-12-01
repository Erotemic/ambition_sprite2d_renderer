"""Selected CLI previews load only their authoring dependencies."""

import subprocess
import sys
from textwrap import dedent

import pytest

from ambition_sprite2d_renderer.cli import commands


@pytest.mark.parametrize(("target", "options"), [
    ("cactus_cat", ()),
    ("ninja_heavy_eye_band", ("--module", "characters/ninja_heavy")),
])
def test_canonical_uses_one_module_with_optional_backends_absent(tmp_path, target, options):
    worker = dedent("""\
        from importlib.abc import MetaPathFinder
        import sys

        unavailable = (
            'numpy', 'resvg_py', 'PySide6', 'design_history',
            'ambition_sprite2d_renderer.authoring.packer',
            'ambition_sprite2d_renderer.targets.props',
            'ambition_sprite2d_renderer.targets.characters.giant_spider',
        )
        attempts = []

        class Block(MetaPathFinder):
            def find_spec(self, name, path=None, target=None):
                if any(name == prefix or name.startswith(prefix + '.') for prefix in unavailable):
                    attempts.append(name)
                    raise ModuleNotFoundError(name)

        sys.meta_path.insert(0, Block())
        from ambition_sprite2d_renderer.cli import main
        assert main() == 0
        assert not attempts, attempts
    """)
    subprocess.run(
        [sys.executable, "-c", worker, "canonical", target, "--out-dir", str(tmp_path), *options],
        check=True,
    )
    assert (tmp_path / f"{target}_canonical.png").is_file()


def test_named_canonical_look_uses_its_review_viewport(tmp_path, monkeypatch):
    pytest.importorskip("resvg_py")
    from PIL import Image
    from ambition_sprite2d_renderer.cli import main

    def discover():
        pytest.fail("A named look must use its own module.")

    monkeypatch.setattr(commands, "_registry", discover)
    assert main(["canonical", "ninja_heavy", "--look", "iron_lotus", "--out-dir", str(tmp_path)]) == 0
    with Image.open(tmp_path / "ninja_heavy.iron_lotus_canonical.png") as image:
        assert image.size == (175, 217)


def test_single_config_does_not_need_the_catalog(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer.cli import main

    def discover():
        pytest.fail("A config frame must use its selected generator.")

    monkeypatch.setattr(commands, "_registry", discover)
    source = commands.DEFAULT_CONFIG_DIR / "sandbag.yaml"
    output = tmp_path / "sample.png"
    assert main(["single", str(source), str(output), "--frame-index", "1"]) == 0
    assert output.is_file()


def test_single_rig_can_retime_one_slot_without_changing_the_body(tmp_path):
    pytest.importorskip("resvg_py")
    from PIL import Image
    from ambition_sprite2d_renderer.authoring.articulation_layers import Articulation, PoseComposer
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.cli import main
    from ambition_sprite2d_renderer.lineage_variants import ROOT

    path = ROOT / "data/characters/ninja_shadow_duelist/moon_steel.rig.json"
    doc = RigDocument.load(path)
    composer = PoseComposer(doc)
    base = doc.sample("idle", 0.125)
    retimed = composer.sample("idle", 0.125, [Articulation("scarf", time=0.75, retime_base=True)])
    assert retimed == dict(base, **doc.sample("idle", 0.75, channels={"scarf", "scarf2"}))
    assert base != retimed
    output = tmp_path / "moon-steel.png"
    assert main(["single", str(path), str(output), "--frame-index", "1", "--action", "scarf=0.75"]) == 0
    expected = doc.render_at("idle", 0.125, solved=doc.solve("idle", 0.125, sampled_channels=retimed))
    with Image.open(output) as image:
        assert image.tobytes() == expected.tobytes()
        assert image.tobytes() != doc.render_frame("idle", 1, 8).tobytes()
