from pathlib import Path

import pytest

from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.authoring.sheet import write_spritesheet
from ambition_sprite2d_renderer.registry import discover_all_targets


CONFIGS = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "configs"


def test_write_spritesheet_emits_optional_actor_contract(tmp_path: Path):
    pytest.importorskip("rectpack")
    job = CharacterJob.load(CONFIGS / "goblin.yaml")
    job.render.frame_width = 64
    job.render.frame_height = 64
    job.render.supersample = 1
    job.animations = ["idle", "walk", "slash"]
    image_path, manifest_path = write_spritesheet(
        job,
        tmp_path / "goblin_spritesheet.png",
        tmp_path / "goblin_spritesheet.yaml",
    )
    actor_path = tmp_path / "goblin_actor.ron"
    # Published part-first: its parts draw it, and no page is written.
    assert (tmp_path / "goblin_parts.ron").exists() and not image_path.exists()
    assert manifest_path.exists()
    assert actor_path.exists()
    text = actor_path.read_text()
    assert "schema_version: 1" in text
    assert 'character_id: "goblin"' in text
    assert '"action.melee.primary"' in text
    assert "missing_information: []" in text
    assert "collision: Some" in text
    assert "hurtbox: Some" in text
    assert '"hand_r"' in text
    assert '"weapon_tip"' in text


def test_character_job_preserves_art_lineage_in_actor_provenance(tmp_path, monkeypatch):
    from ambition_sprite2d_renderer.authoring.actor_contract import write_actor_contract_for_adapter

    job = CharacterJob.from_dict(
        {
            "target": "toon",
            "name": "Lineage Example",
            "lineage": {
                "family": "lineage_example",
                "variant": "opus_branch",
                "parents": ["lineage_example/original"],
                "creator": {"kind": "model", "model": "Opus 4.8"},
                "method": "procedural_python_pillow",
            },
        }
    )
    assert job.to_dict()["lineage"]["variant"] == "opus_branch"

    results = []
    for name in ("first", "second"):
        snapshot = tmp_path / name
        source = snapshot / "configs/lineage_example.yaml"
        source.parent.mkdir(parents=True)
        source.touch()
        monkeypatch.setenv("AMBITION_REPO_ROOT", str(snapshot))
        output = write_actor_contract_for_adapter(
            image_out=snapshot / "lineage_example_spritesheet.png",
            sheet_ron_out=snapshot / "lineage_example_spritesheet.ron",
            manifest={
                "rows": [
                    {
                        "animation": "idle",
                        "row_index": 0,
                        "frame_count": 1,
                        "duration_ms": 100,
                        "rects": [],
                    }
                ]
            },
            job=job,
            source_config=source,
        )
        results.append(output.read_text())
    ron, other = results
    assert ron == other
    assert 'source_config: "configs/lineage_example.yaml"' in ron
    assert 'variant: "opus_branch"' in ron
    assert 'model: "Opus 4.8"' in ron
    assert 'parents: [' in ron
    assert '"lineage_example/original"' in ron


def test_character_job_preserves_authoring_description_in_actor_sidecar():
    from ambition_sprite2d_renderer.authoring.actor_contract import (
        build_actor_contract,
        to_ron,
    )

    job = CharacterJob.from_dict(
        {
            "target": "toon",
            "name": "Parody Example",
            "authoring_description": {
                "parody_of": "Example Scientist",
                "concept": "A behind-the-scenes design note.",
                "visual_inspiration": ["one readable silhouette"],
            },
        }
    )
    assert job.to_dict()["authoring_description"]["parody_of"] == "Example Scientist"

    ron = to_ron(
        build_actor_contract(
            stem="parody_example",
            target="toon",
            image="parody_example_spritesheet.png",
            sheet_manifest="parody_example_spritesheet.ron",
            manifest={
                "rows": [
                    {
                        "animation": "idle",
                        "row_index": 0,
                        "frame_count": 1,
                        "duration_ms": 100,
                        "rects": [],
                    }
                ]
            },
            job_data={"surface": "adapter", "tags": []},
            authoring={
                "authoring_description": job.authoring_description,
            },
        )
    )
    assert "authoring_description: Some" in ron
    assert 'parody_of: "Example Scientist"' in ron
    assert "visual_inspiration: [" in ron
    assert '"one readable silhouette"' in ron


def test_character_job_accepts_sparse_actor_contract_fields():
    job = CharacterJob.from_dict(
        {
            "target": "toon",
            "name": "Sparse Zombie",
            "output_name": "zombie_shambler",
            "actor": {"character_id": "npc_zombie_shambler"},
            "body": {"body_plan": "HumanoidBiped", "traits": ["undead", "no_hands"]},
            "capabilities": {"traversal": {"walk": True, "jump": None}},
            "brain": {"default_preset": "melee_brute_slow"},
            "actions": {"default_preset": "zombie_bite"},
            "sockets": {"mouth": {"point": {"x": 20.0, "y": 30.0}}},
        }
    )
    assert job.actor["character_id"] == "npc_zombie_shambler"
    assert job.body["traits"] == ["undead", "no_hands"]
    assert "mouth" in job.sockets


def test_contract_derives_runtime_fields_from_body_metrics_without_requiring_hands():
    from ambition_sprite2d_renderer.authoring.actor_contract import build_actor_contract, to_ron

    manifest = {
        "target": "toon",
        "image": "zombie_shambler_spritesheet.png",
        "body_metrics": {
            "body_pixel_bbox": {"x": 5, "y": 10, "w": 30, "h": 50},
            "feet_pixel": {"x": 20, "y": 63},
        },
        "rows": [
            {
                "animation": "shamble_idle",
                "row_index": 0,
                "frame_count": 1,
                "duration_ms": 100,
                "rects": [],
            },
            {
                "animation": "bite",
                "row_index": 1,
                "frame_count": 1,
                "duration_ms": 100,
                "rects": [],
            },
        ],
    }
    ron = to_ron(
        build_actor_contract(
            stem="zombie_shambler",
            target="toon",
            image="zombie_shambler_spritesheet.png",
            sheet_manifest="zombie_shambler_spritesheet.ron",
            manifest=manifest,
            job_data={"surface": "adapter", "tags": []},
            authoring={
                "body": {
                    "body_plan": "HumanoidBiped",
                    "traits": ["undead", "no_hands"],
                },
                "actions": {"default_preset": "zombie_bite"},
                "sockets": {"mouth": {"point": {"x": 22.0, "y": 26.0}}},
            },
        )
    )
    assert "collision: Some" in ron
    assert "hurtbox: Some" in ron
    assert '"mouth"' in ron
    assert '"hand_r"' not in ron
    assert "melee origin socket" not in ron


def test_a_standalone_sprite_gets_an_art_label_and_review_defaults():
    from ambition_sprite2d_renderer.authoring.actor_contract import build_actor_contract, to_ron

    manifest = {
        "target": "toon",
        "image": "erdish_spritesheet.png",
        "rows": [
            {
                "animation": "idle",
                "row_index": 0,
                "frame_count": 1,
                "duration_ms": 100,
                "rects": [],
            },
            {
                "animation": "walk",
                "row_index": 1,
                "frame_count": 1,
                "duration_ms": 100,
                "rects": [],
            },
        ],
    }
    ron = to_ron(
        build_actor_contract(
            stem="erdish",
            target="toon",
            image="erdish_spritesheet.png",
            sheet_manifest="erdish_spritesheet.ron",
            manifest=manifest,
            job_data={"surface": "adapter", "tags": []},
            authoring={},
        )
    )
    assert 'character_id: "npc_erdish"' in ron
    assert 'art_label: Some("Erdish")' in ron
    assert "display_name:" not in ron
    assert 'default_preset: Some("patrol_peaceful")' in ron
    assert 'default_preset: Some("peaceful")' in ron


def test_actor_sidecar_can_leave_the_name_with_the_character_catalog():
    from ambition_sprite2d_renderer.authoring.actor_contract import build_actor_contract, to_ron

    ron = to_ron(build_actor_contract(
        stem="subject",
        target="toon",
        image="subject_spritesheet.png",
        sheet_manifest="subject_spritesheet.ron",
        manifest={"rows": []},
        job_data={"name": "An authored fallback"},
        authoring={"actor": {"character_id": "npc_subject", "art_label": None}},
    ))
    assert 'character_id: "npc_subject"' in ron
    assert "art_label: None" in ron
    assert "An authored fallback" not in ron


def test_json_manifest_targets_can_emit_actor_sidecar(tmp_path: Path):
    from ambition_sprite2d_renderer.registry import _ensure_actor_sidecars

    manifest_path = tmp_path / "mockingbird_boss_spritesheet_manifest.json"
    manifest_path.write_text(
        '{"target":"mockingbird_boss","rows":[{"name":"hover","frames":2,"duration_ms":120}]}',
        encoding="utf8",
    )
    outputs = _ensure_actor_sidecars(
        target_name="mockingbird_boss",
        render_dir=tmp_path,
        paths=[manifest_path],
        actor_metadata={
            "actor": {"character_id": "npc_mockingbird_boss"},
            "tags": ["boss"],
        },
    )
    actor_path = tmp_path / "mockingbird_boss_actor.ron"
    assert actor_path.exists()
    assert actor_path in outputs
    text = actor_path.read_text(encoding="utf8")
    assert 'character_id: "npc_mockingbird_boss"' in text
    assert '"locomotion.hover"' in text


def test_every_registered_character_target_advertises_actor_sidecar():
    targets = discover_all_targets().targets
    missing = []
    for name, target in targets.items():
        if target.category != "characters":
            continue
        if f"{name}_actor.ron" not in target.sheet_files:
            missing.append(name)
    assert missing == []


def _module_published_metadata(target) -> dict:
    """Actor metadata a module target resolves at RENDER time rather than import.

    Returns `{}` when the target has no such accessor, so an unauthored
    character still fails the guard above — the point is to ask the question a
    second way, not to stop asking it.
    """
    import importlib

    # `module_path` is the attribute the discovery record actually carries; the
    # first draft of this helper guessed `module_name`/`module`, found neither,
    # and silently returned {} — which reads exactly like "no metadata".
    module_name = getattr(target, "module_path", None)
    if not isinstance(module_name, str):
        return {}
    try:
        module = importlib.import_module(module_name)
    except Exception:
        return {}
    accessor = getattr(module, "actor_metadata", None)
    if not callable(accessor):
        return {}
    try:
        return accessor() or {}
    except Exception:
        return {}


def test_every_registered_character_target_has_local_actor_metadata():
    """**Every character target publishes actor metadata — by SOME road.**

    ⛔⛔ **the exemption this used to carry was dead, and its comment was false.**
    It skipped `rigged.TARGETS` on the grounds that rig-doc targets *"do not yet
    carry actor metadata"* — but that set is EMPTY, so it exempted nobody, and
    every rig-doc character except one carries metadata perfectly well.

    ⛔ **and the one failure was the CHECK, not the content.** The Perfect
    Cellular Automaton authors its metadata in its `.rig.json` and hands it to
    `build_sheet` at render time; it simply does not spell a module-level
    `ACTOR_METADATA` constant, which is all this asked about. ⇒ the question is
    *"does this character publish actor metadata"*, and a constant is one way to
    answer it, not the definition.
    """
    targets = discover_all_targets().targets
    missing = []
    for name, target in targets.items():
        if target.category != "characters":
            continue
        if getattr(target, "kind", None) == "config":
            job = getattr(target, "_job")
            if job.faction and not job.actor:
                # A review-only row of a faction lineup: no character of the
                # game's cast. A row the game casts names it with `actor:`.
                continue
            local_metadata = bool(
                job.actor
                or job.lineage
                or job.body
                or job.capabilities
                or job.brain
                or job.actions
                or job.animation_bindings
                or job.sockets
            )
        else:
            local_metadata = bool(getattr(target, "_actor_metadata", None)) or bool(
                _module_published_metadata(target)
            )
        if not local_metadata:
            missing.append(name)
    assert missing == []


def test_adapter_actor_metadata_is_authored_in_yaml_not_central_profile():
    target = discover_all_targets().targets["robot_runner"]
    job = getattr(target, "_job")
    assert job.actor["character_id"] == "npc_robot_runner"
    assert job.capabilities["traversal"]["jump"]["height_px"] == 48.0
    assert job.brain["default_preset"] == "patrol_peaceful"
