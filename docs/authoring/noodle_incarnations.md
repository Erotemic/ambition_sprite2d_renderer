# The four incarnations of the Noodle

The Flying Spaghetti Monster, Son of Noodle, Holy Ghost Noodle, and Zeus Noodle
have distinct art targets. This document covers the two later incarnations.

- `ghost_noodle`: a floating spectral head, 18 long noodle strands, six curling
  side strands, and separate halo, face, motes, and spiritual pulse tracks.
  It manifests, glides, speaks, emits a pulse, reacts to a hit, and disperses.
  The invisible `death_idle` pose is intentional. A scripted encounter must
  control the transition to the next incarnation.
- `zeus_noodle`: the woven body, hands, feet, and independent cloth bones of Son
  of Noodle. A new elder head, swept ivory noodle hair and beard, laurel, blue
  robes, gold bracers, and independent storm effects distinguish this form.
  The moves include `thunderbolt`, `storm_call`, `judgment`,
  `lightning_lariat`, `grasp`, `wrath`, and the inherited physical strike.

Each target has eight view rigs and one publication contract. The front and
rear views have idle motion. Both forward three-quarter views have full
animation rows. Alternate facings select authored geometry, not a flipped
copy of the asymmetrical robe. A shared target helper publishes both part atlases.

## Authoring

The generated SVGs and rig JSON files ship with the overlay. To regenerate
these source files, first install the Son of Noodle divine polish overlay.
The Zeus builder reads the authored Son SVGs and rigs, preserves the woven
body geometry, and replaces the head, costume colors, and effects. It does not
write to the Son files. The Ghost builder generates separate geometry.

From the sprite renderer repository:

```sh
uv run python scripts/build_noodle_incarnation_rigs.py
uv run pytest -q tests/test_noodle_incarnations.py
```

From the Ambition repository:

```sh
./scripts/regen/sprites.sh --target ghost_noodle
./scripts/regen/sprites.sh --target zeus_noodle
```

The art has overscan for the longest animated strands and bolts. The nominal
body metrics exclude the radiance and extremity reach. The ghost has no
physical foot bones; the published anchor is a nominal reference point.

## Gameplay boundary

These are renderer assets, not new game encounters. The effects do not emit
projectiles or damage. The resurrection sequence, collision and world size,
controllers, hit geometry, music, and dialogue require content integration.
The existing FSM and Son assets are not changed.
