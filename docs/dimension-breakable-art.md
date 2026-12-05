# Dimension-specific incidental breakable art

This additive artwork batch is based on source archive `9ac241f299f3`.
It uses `_incidental_prop_art.PropArt`, `_scenery_surface_art`, and the existing
dimension palettes. It changes neither the publisher nor the game-side
registry, placement, materials, or breakable/severable implementation.

## Target set and placement suggestions

| Target | Natural placement | Proposed eventual response |
| --- | --- | --- |
| `noodle_incidental_conchiglie` | Brothlehem, dry-goods stalls | Scatter individual dry shells, optionally chip them on impact |
| `noodle_incidental_rigatoni` | Pasta drying/storage areas | Scatter hollow fluted tubes |
| `math_incidental_dodecahedral_cast` | Math Town teaching rooms, desks, shelves | Brittle plaster fracture |
| `math_incidental_sierpinski_cast` | Workshops, mathematics lecture rooms | Brittle ceramic fracture; respect the open holes |
| `automaton_incidental_boat_cells` | Life field or the Works, specimen displays | Disassemble live-pattern cells and support |
| `automaton_incidental_beehive_cells` | Life field, specimen displays | Disassemble fine-lattice cells and support |
| `neural_incidental_terminal_buds` | Cortex floor or soft tissue ledges | Sever/scatter whole terminal stems; later cut nearer roots |
| `neural_incidental_fibre_sprout` | Cortex | Flexible severing; no arbitrary brittle mesh cuts |
| `science_incidental_porcelain_insulators` | Eureka electrical lab / Western electrical workshops | Scatter separate insulators, then optionally fracture ceramic |
| `science_incidental_radio_valves` | Eureka electrical labs | Scatter separate tubes, then fracture glass and retain sockets |
| `business_incidental_wastepaper_heap` | Records & Processing, office floors | Scatter individual paper wads with lightweight motion |
| `business_incidental_wastebasket` | Business/Authority offices | Disassemble/deform basket and scatter its contents |

The eight assembly targets publish the existing `fracture` row of whole
components, sorted by opaque area by the shared publisher. There are 32
such components; these are not cuts from the composite. Four other targets
are intact-only. Component names and physical response remain integration
work; the `PropArt.material` values are artist intent labels, not registered
Rust material identifiers. Neither the cell patterns nor the neural growths
simulate their biological or computational behavior. The wire basket has a
drawn dark interior and is not a simulation of individual wire strands.

The solids use real orthographic geometry; the dodecahedron rests on a face.
The Sierpinski model is a single cast piece with actual alpha holes. Both cell
patterns are Conway Life still lifes; their supports are included separately
from the lit material cells.

No prop is registered or placed automatically. The goal is to provide useful
scenery now and optional debris artwork when the engine integration is ready.
