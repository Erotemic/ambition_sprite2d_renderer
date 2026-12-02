from PIL import Image
import yaml

from ambition_sprite2d_renderer.authoring.sheet import write_spritesheet
from ambition_sprite2d_renderer.registry import CharacterJob


def test_procedural_oiler_job_writes_a_baked_sheet(tmp_path):
    job = CharacterJob(target="toon", archetype="oiler", animations=["idle"])
    image_path, manifest_path = write_spritesheet(job, tmp_path / "oiler_spritesheet.png")

    with Image.open(image_path) as sheet:
        assert sheet.getbbox()
    manifest = yaml.safe_load(manifest_path.read_text())
    assert manifest["rows"][0]["animation"] == "idle"
    assert not (tmp_path / "oiler_parts.ron").exists()
