# Natural chest geometry and structured workwear

Fia's three forms use the same body dimensions and joint layout. The approved
bespoke head, expression channels, ponytail, and waist-parented coat/hem bones
remain in use. This iteration changes the body surface and clothing, not the
runtime animation contract.

## Optional authoring controls

```yaml
body:
  bust: 0.55
  bust_profile: natural
outfit:
  top: shirt
  top_fit: regular
  outer: coat
  outer_cut: workwear
```

`bust_profile: natural` separates the chest's anterior volume from the rib cage,
with a lower apex, broad upper slope, and smoothly returning lower contour. It
is active only on female bodies with a nonzero `bust` parameter. The shirt
uses the actual forward envelope of the body ring, rather than the largest
radial bump, and reduces direct copying of the lobes into fabric. The existing
clearance contract still prevents the garment from intersecting the body at
sampled surface points. `classic` remains the default.

`outer_cut: workwear` is optional for an ordinary coat. It gives the coat a
structured amount of ease over the shirt, a wider opening, notched facings,
projected seams and topstitching, a front patch pocket, and a rear yoke. If a
belt is present, it is drawn around the outer garment and attached to the torso.
The workwear cut does not change the sleeve or skirt articulation scheme.

Fia's coat, collar, belt, sleeve rolls and boots are hand-placed art for each
view in `scripts/draw_fia_overlays.py` (`COAT`, `COLLAR`, `SKIRT`). They replace
the generated clothes on the same parts and bones. The generated shoe still
gives the sole line, so the planted-foot poses keep their contact. In the
touched form the void has her left hand only (`left_side`).

## Regeneration

From the sprite-renderer submodule:

```bash
PYTHONPATH=. python scripts/draw_fia_overlays.py
PYTHONPATH=. python -m pytest -q tests/test_chargen_workwear.py
```

Then publish the three Fia targets using the main repository's sprite
regeneration command. No new runtime dependencies are required. The profile
and drape are still authored lofts, not cloth physics. The classic defaults
are deliberately retained for the rest of the cast until separately reviewed.
