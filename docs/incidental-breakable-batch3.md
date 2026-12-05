# Incidental breakable scenery: batch 3 (reworked)

This replaces the first batch-three artwork while preserving all sixteen target
IDs and logical frame dimensions. It requires the earlier incidental scenery
publisher (`_incidental_prop_art.py`) and surface helpers
(`_scenery_surface_art.py`), both present in renderer 0ba2448 of the
2026-12-04 source snapshot (9ac241f299f3).

## Artwork

- Books: alternate exposed page edges with bound leather spines, raised ribs,
  gold title panels, curved open pages, leather corners and ribbon markers.
- Scrolls: continuous spiral roll ends, paper curls, knots, seals, maps, and a
  leather document tube with a separate visible carrying loop.
- Travel gear: textile roll silhouettes compressed at binding locations,
  seam stitches, quilt/woven treatments, buckles and a small satchel.
- Firewood: independent irregular bark-covered pieces, axial split faces,
  end grain, fissures, and twine bindings for the kindling bundle.

## Destruction integration

Use the existing idle frame for ordinary scenery. Twelve multi-component
props also publish the existing `fracture` row with complete source-local
constituent pieces sorted by alpha area. Occluded portions remain available
in the individual component art. The three single textile rolls and the
single charter tube publish only idle: arbitrary polygon cuts are not good
representations of cloth unfolding or the document case coming apart.

A future authored-presentation configuration can use the component rows;
select appropriate material profiles and motion in the runtime, not here.
The intact appearance is independent of any game-side breakability setting.
The artwork does not implement cloth tearing/unrolling, paper flutter,
attachment release, collision, or sound. No existing shared publisher,
registration, runtime or level files are replaced.

## Verification

`pytest -q tests/test_incidental_batch3.py` checks target discovery, logical
frame dimensions, nonempty unclipped components, and correct atlas publication
of the intact artwork and each authored component. It replaces the previous
batch-three generic partition tests rather than adding another test suite.
