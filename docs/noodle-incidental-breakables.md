# Noodle dimension incidental props

The `noodle_incidental_props` module supplies ten standalone targets. They
are not room fixtures. Each target has one `idle` row and one `fracture` row.
The fracture frames use the same logical canvas as the intact frame.

| Targets | Material suggestion | Fracture art |
|---|---|---|
| `noodle_pasta_extruder` | metal | bench, press body, hopper, crank |
| `noodle_pasta_merchant_display` | wood | stand and three filled trays |
| `noodly_votive_stone`, `noodly_votive_bronze` | stone, metal | pedestal and cult image |
| `noodly_ceremonial_colander` | metal | pedestal, two handles, bowl |
| `noodle_codd_bottle_aqua`, `noodle_codd_bottle_amber` | glass | seven material-matched shards |
| `noodle_soda_siphon` | glass | glass bottle and metal valve head |
| `noodle_rock_candy_amber`, `noodle_rock_candy_cherry` | crystal | crystal grains, matrix, crust |

Component art shows disassembly, not additional shattering of each component.
The engine can choose a material-specific automatic fracture instead. The
siphon has a complete glass bottle as a component, not glass shards. This
batch does not set collision, damage, sound, liquid effects, or loot. It does
not register the props in the game or change any maps.

The publication test checks target discovery, frame bounds, intact pixel
preservation, and the fracture row.
