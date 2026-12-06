# Son of Noodle

Son of Noodle is a separate, humanoid divine incarnation of the Flying Spaghetti Monster, not a replacement for the original sprite target. The shared design uses individual shaded noodle strands bundled into anatomical muscles, meatball eyes on independently articulated stalks, a separately animated halo, and draped ceremonial clothing.

## Authoring and publication

- `scripts/svg_art/son_of_noodle_art.py`: deterministic drawing functions and projected joint layouts for eight views.
- `scripts/build_son_of_noodle_rigs.py`: writes the SVG artwork and matching bone/IK documents for those views. Cloth panels are parented to the torso or pelvis, never to a leg. The asymmetric sash remains on the same anatomical shoulder in both facings.
- `ambition_sprite2d_renderer/data/characters/son_of_noodle/`: generated editable SVG parts.
- `ambition_sprite2d_renderer/targets/characters/rigged/son_of_noodle/`: generated rig documents.
- `ambition_sprite2d_renderer/targets/characters/son_of_noodle.py`: one publication target, including explicit opposite-facing rows and independent runtime part tracks.

Rebuild authored assets from the renderer repository:

```sh
python scripts/build_son_of_noodle_rigs.py
pytest -q tests/test_son_of_noodle.py
```

Publish from the main Ambition repository:

```sh
./scripts/regen/sprites.sh --target son_of_noodle
```

## Animation contract

The front-three-quarter rigs have idle, walk, dialogue, hit/death, divine ascension/wrath and five combat clips: `attack_side`, `pasta_pummel`, `noodle_lariat`, `meatball_barrage`, and `noodle_grapple`. Other directions currently provide idle poses. Directional artwork preserves costume handedness. The idle and walk clips use interpolated runtime part transforms; action rows use stepped keyframes for mutually exclusive hand, eye and mouth artwork.

The logical body and feet anchors omit the halo, trailing appendages and attack reach. They are provisional until encounter dimensions are selected. Attack poses do not implement projectile spawning, grapples, hitboxes, attack timing, resurrection logic, or boss AI. The `npc_son_of_noodle` metadata is a proposed character identity; game catalog and encounter integration remain separate tasks. The existing FSM character and target are unchanged.

## Divine visual layers

The body uses interleaved curved fibers with varied width, phase, and shading. The shoulder meatballs attach to the torso, not the arm bones. Rear-view cloth covers the far sash and skirt panels. The ring, radiance, floating strands, and left/right palm effects have separate part tracks. `divine_radiance` controls the ring accents; `floating_noodles` controls the detached strands. `cast_right` and `cast_left` control the hand effects. These channels are visual only. Ascend lifts the root and both foot targets together. Defeat removes the transient effects.
