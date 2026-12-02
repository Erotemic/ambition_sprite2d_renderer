# Dwarf family

The `dwarf` chargen family is a compact adult fantasy silhouette: a broad,
deep torso, short legs, wide stance, large hands and heavy footwear. The
ordinary body, head, face, hair, age, palette and outfit fields are still
independently editable. Geometry and animation use the same chargen figure,
human handgen grips, five directional views, expression parts and rig pipeline
as other townsfolk. The gnome and human families are unchanged.

## Resident recipes

The existing `townsfolk.py` discovery surface registers the five recipes in
`ambition_sprite2d_renderer/data/townsfolk`:

- `dwarf_smith`: rolled sleeves, leather apron, a double-braided beard, tool grip.
- `dwarf_miner`: stitched work vest, kettle helm with brass lamp, short beard, tool grip.
- `dwarf_guard`: sallet and articulated tunic, engraved metal cuirass and articulated shoulder plates, blade grip.
- `dwarf_innkeeper`: heavier body, apron and skirt, bun, peaceful resident.
- `dwarf_wayfarer`: leaner elder, coat, embroidered coat, long hair and broad fan beard, staff grip.

The normal townsfolk profile retains interaction, reaction and defensive
combat rows. Selected item/traversal rows are opt-ins in each `game` section.
Weapons and tools are not part of the character art: the recipes name the
existing grip classes. All use the standard peaceful actor metadata unless
an author selects a different ruleset action/brain in the appropriate place.
No level placement or gameplay equipment loadout is authored here.

## Reuse and appearance editing

`Proportions.torso_depth` and `hip_spread` are independent of torso width;
`walk_stride`, `walk_bob` and `walk_arm_swing` adjust the existing normalized
walk library. Defaults preserve other families. All other body controls remain
ordinary spec fields. A dwarf need not be broad, have a beard, or wear armor.

`hair.facial: braided_beard` uses the shared interwoven braid envelope and
painter with two symmetric roots on a fitted jaw beard. `hair.beard_length`
changes the hanging braids' length, not the face or the rig pivots. The braid
ties use `outfit.accent_color`. This appearance is also available to human
characters in the other families. `hair.beard_width` scales the hanging braids or the `fan_beard` shape
without changing face or rig landmarks. The braids follow the head as one feature;
there is no dynamic hair simulation or independent braid motion.

`game.gear: [forged_cuirass]` adds a torso-mounted breast- and backplate
fitted to the existing outer clothing shell, with projected seams and rivets.
It is independent of species and compatible with a fitted vest; the ordinary
`outfit.outer_color` and `accent_color` select the metal and rivet colors.
`game.gear: [engraved_cuirass]` selects the same plate with engraved
borders and angular relief, plus upper-arm-mounted shoulder lames. A
`miner_lamp` fits a kettle helm or hard hat in head space. These are authored
equipment components, not a new runtime equipment schema; changing the hat
or garment at runtime does not yet automatically swap associated gear.

`outfit.outer_finish: stitched` adds projected seam work and pockets on
compatible aprons, vests and coats; `embroidered` uses the accent colour for
facings and hem ornaments. Apron pockets and lower trim follow the individual
leg-mounted skirt pieces. `plain` retains the previous artwork. Other
chargen families can opt into these same features.

For a new resident, copy one recipe and edit `name`, `base`, `seed`, and
individual appearance fields, plus a new target filename and `game.character_id`.
For an editable seeded spec:

```python
from ambition_sprite2d_renderer.chargen.dwarf import generate_dwarf

spec = generate_dwarf(42, 'broad_female', overrides={
    'name': 'Dwarf Artisan',
    'hair': {'facial': 'braided_beard', 'beard_length': .8},
})
spec.save('dwarf_artisan.chargen.yaml')
```

The sampler supplies stature and fantasy clothing defaults, and the ordinary
chargen generator completes the remaining fields. It does not change the
legacy `generate()` seed draws. The saved spec is not a registered townsfolk
recipe until a `game` section is added and the file is put in `data/townsfolk`.

## Review and publication

From the Ambition parent repository:

```bash
./scripts/regen/sprites.sh --target dwarf_smith dwarf_miner dwarf_guard dwarf_innkeeper dwarf_wayfarer
```

The authored views and rig share the standard projection, hand grip and
locomotion machinery. Run the native resvg publication pipeline for canonical
output. A CairoSVG fallback is suitable for design review but not canonical
pixel verification.
