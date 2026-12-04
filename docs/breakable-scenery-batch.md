# Conflict-free incidental breakable scenery batch

This batch deliberately avoids gameplay-side registration changes so it should
not conflict with the agent's ongoing breakable / severable work.

Included prop families:

- Paper lanterns (`incidental_paper_lanterns.py`)
- Cloth sacks (`incidental_cloth_sacks.py`)
- Abandoned eggshell / nest props (`incidental_eggshells.py`)
- Discarded metal containers (`incidental_metal_containers.py`)

Implementation notes:

- Each target publishes as a standalone `idle` row using the existing sheet
  builder; no `prop_sheets.ron` edits are required.
- The shared `_incidental_prop_art.py` helper mirrors the earlier incidental
  scenery batch pattern.
- `tests/test_scenery_breakables_batch.py` verifies publication and that the
  rendered idle frame matches the assembled source art.

Suggested follow-up integration:

1. Pick the best-fit props for each region.
2. If the larger debris system wants constituent pieces, either:
   - replace `layers()` with authored component layers and set
     `authored=True`, or
   - pass the intact source art through the fracture presentation pipeline.
3. Register chosen props only after the engine-side breakable integration lands.

## Material and silhouette polish

All original target IDs and logical frame sizes are retained. The new
`_scenery_surface_art.py` helper provides contour-masked surface lighting,
clipped material texture, and tapered folds on the existing Canvas API.
Lanterns use curved bamboo coils and fitted end collars; sacks have gathered
necks, visible cord knots, directional folds and rolled open mouths; empty
shells have independently shaped front and rear broken rims; metal vessels
have formed walls, hollow rims, rolled seams and construction-specific details.

The artwork still publishes intact idle sprites only. The agent's runtime
can choose automatic fracture, severing or component disassembly later.
No material profiles, existing unrelated prop targets, or runtime files are
changed. A shared-scale preview is generated from restored atlas frames.
