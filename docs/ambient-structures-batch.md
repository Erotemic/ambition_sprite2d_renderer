# Ambient structures batch

This overlay adds a small reusable set of environmental structure props.

## Targets

- `incidental_cobweb_corner_large`
- `incidental_cobweb_beam_span`
- `incidental_icicle_cluster_large`
- `incidental_icicle_fringe`
- `fence_wood_picket_section`
- `fence_iron_section`
- `gate_wood_picket`
- `gate_wrought_iron`

## Notes

- Cobwebs are light scenic overlays and are not authored as severable props.
- Icicles, fences, and gates are authored with severable layers for the district prop publication path.
- The fence/gate shapes are kept generic so they can be reused across multiple dimensions.

## Cobweb and icicle polish

The two existing cobwebs share a deterministic, connected silk network.
Curved cross-threads, support filaments, and torn spans distinguish the corner
web from the broader suspended beam web. The sprites retain transparent
backgrounds and the original frame sizes.

The icicle variants use irregular frozen mantles and tapered, shaded ice
profiles, with separate layers and matching attachment anchors for each
icicle. The large cluster publishes eight sever parts (cap plus seven
icicles); the fringe publishes eleven (cap plus ten icicles). The cap is
first in both rows. The artwork does not configure runtime support, collision,
fracture materials, or sounds. The fence and gate artwork is unchanged.
