# Severable scenery artwork

Companion to `docs/planning/engine/breakable-feel-and-severing.md` (S2).
Reconciled with renderer commit `59c73ae` in superproject `6040784349c5`.

The five existing botanical targets retain their IDs, logical frame sizes,
foot anchors, and `Piece.sever_parts` counts. The existing `fantasy_tasting_sign`
and its authored post descriptor are unchanged. Two optional new signs,
`severable_hay_sign` and `severable_stores_sign`, are ordinary props with source
component artwork for future attachment-aware cut tests.

`_botanical_art` builds curved leaves, seed stalks, and fronds from shared
geometry. `_severable_art` selects named source layers and provides their
attachment anchor metadata. `primeval_props.fern` retains its batched room
painter and optional `frond` argument. `severable_signs` paints the wooden
board, posts, grain and lettering once with independent component layers.

The existing `_district_props.targets` publisher emits `idle` and `sever_parts`.
The intact image is the ordered back-to-front alpha composite of the same
published component rasters. Restore trim offsets in the logical canvas;
do not recenter the components. `sever_parts` is source artwork, not an
animation or a pre-cut debris row. There is no baked cut height.

Anchors in the sheet metadata are untrimmed logical-frame pixels (x right,
y down). `foot` is the established floor reference. `root:<index>` on idle
and `root`/`tip` on parts describe botanical geometry; sign post and board
frames share `joint:post_0` / `joint:post_1` anchors. A board has no root.
Bottom-edge contact is intentional. Anchor data is art, not collision state.

As of `6040784349c5`, the Rust severing renderer reads the `sever_parts` row
and trim offsets, but derives roots from the component rectangles rather than
from these anchors. Its one-post `Sever` path uses a separate post descriptor.
It does not interpret a multi-post attachment graph. Do not configure the new
signs as `SeverParts` until that policy exists: board layers must not be treated
as independently rooted plants. Use the agent's existing cider sign for live
one-post testing in the meantime. The new sign registrations are ordinary prop
registrations only. No Rust, world placements, or fracture policies change.

`tests/test_severable_art.py` checks all seven published sheets, source offsets,
visible recomposition, and attachment metadata. No gameplay captures are
produced by the authoring tests.
