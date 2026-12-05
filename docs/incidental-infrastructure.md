# Incidental infrastructure props

This batch adds 12 orthographic, code-defined scenery targets using the existing
`Piece` / `ArtLayer` / `sever_parts` publication path. All part images are
complete source-local members, including portions hidden by other components.
The renderer assembles the intact idle image from those same components.

| Target | Authored components | Suggested material |
|---|---|---|
| `incidental_wood_barricade` | 2 stakes, 3 rails, 2 face braces | wood |
| `incidental_boarded_window` | open timber frame, 3 boards, diagonal brace | wood |
| `incidental_timber_scaffold` | 2 uprights, tie, 2 diagonal braces, top beam, deck | wood |
| `incidental_bamboo_scaffold` | same bay geometry, bamboo nodes, bindings and split-bamboo deck | wood |
| `incidental_fluted_column` | plinth, 3 column drums, capital | stone |
| `incidental_crumbling_brick_pillar` | individual bonded masonry units | stone |
| `incidental_hanging_cargo_net` | continuous knotted mesh, 2 suspension ropes | rope (if available) |
| `incidental_thorn_bramble_barrier` | 7 complete thorny canes | vegetation |
| `incidental_hanging_vine_curtain` | 7 complete hanging vines | vegetation |
| `incidental_gravestone_round` | plinth and carved slab | stone |
| `incidental_gravestone_gothic` | plinth and pointed carved slab | stone |
| `incidental_gravestone_celtic_cross` | plinth and open ringed cross | stone |

## Authoring and placement

- Scaffold bay silhouettes, dimensions, and joint locations are shared across
  the timber and bamboo variants. All members use the same source units;
  the deck actually overlaps the uprights. They are scenery, not a new platform
  or collision system.
- The net has a connected mesh rather than separately floating pieces of rope.
  The supporting slings connect at the two top corners; cutting within the net
  itself would require the runtime cutting/fracture path.
- Headstones use separate plinths and carved stones, not fake visible fracture
  lines. Further fragmentation of a single stone needs the runtime automatic
  fracture or cutting path. Brick units and column drums are already separate.
- Vegetation anchors indicate rooted ends (ceiling ends for the vines); no
  enclosing background, drop shadow, floor, or invisible supports are baked in.
- The target-specific palettes are visual only. Suggested materials are not
  registered runtime material IDs. No room placement, damage thresholds,
  collision shapes, climbability, or support policy are changed by this patch.

Run `pytest -q tests/test_incidental_infrastructure.py` to check registry
coverage, frame bounds, exact idle reconstruction, and overlap at named joints.
