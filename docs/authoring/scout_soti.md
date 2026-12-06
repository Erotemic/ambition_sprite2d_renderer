# Scout's Ship of the Imagination

The ship is authored in `targets/props/scout_ship_of_the_imagination.py`.
It is one animation rig and a collection of interchangeable visual kits.
`ShipLook` is an immutable authoring recipe, not a character alignment system.
The main game remains responsible for how Scout acquires/selects/changes their
look, persisting those decisions, summoning, and moving between rooms.

## Modules

| Slot | Choices | Draw tracks |
| --- | --- | --- |
| `hull` | storybook, magical, void, automata | hull |
| `fins` | same | far_fin, top_fin, bottom_fin, wing |
| `aerial` | same | antenna, ribbon |
| `hatch` | same | hatch_frame, door |
| `drive` | same | nozzle, exhaust, diagram, exhaust_star_*, summon_star_* |
| `gear` | same | rear_foot, front_foot |
| `crest` | star, heart, crown | nose_crest, door_crest, optional bow_trim |
| `charm` | none, noodle, cell | optional charm |
| `palette` | storybook, magical, void, automata | semantic colors in all slots |
| `slot_palettes` | immutable tuple of `(slot, palette)` pairs | per-slot override |

Every kit shares the 304x208 frame, pressure-body box, door envelope/slide,
nozzle and landing-gear sockets, and asymmetric antenna collar. The hatch is
opaque even when open. Bow trim is visual only. The shared six clips are idle,
flight, summon, dismiss, hatch_open and hatch_close. The shared geometry makes
new combinations authorable without new animation code.

`affinity(style)` fills all theme slots as a convenience. It does not constrain
other choices. `with_modules()` returns a new recipe, leaving the old one intact.
`heart` and `crown` are symbolic art choices, not rules about morality. The
compassionate/ruthless presets are examples of what a gameplay policy might
suggest, not assignments imposed on Scout.

## Publish

The existing `scout_ship_of_the_imagination` target remains the default.
The same module registers these suffixes: `magical`, `void`, `automata`,
`compassionate`, `ruthless`, `void_compassionate`, `magical_ruthless`, `hybrid`.
For example:

```sh
uv run ambition-sprite2d-renderer sheet scout_ship_of_the_imagination_hybrid
```

To author a new combination, add an entry to `PRESETS`, or render it directly
from the renderer package (for local previews):

```python
from ambition_sprite2d_renderer.targets.props.scout_ship_of_the_imagination import (
    affinity, render_look, render_frame,
)

look = affinity('magical', hull='automata', drive='void', crest='heart',
                charm='cell', slot_palettes=(('drive', 'void'),))
render_frame('idle', 0, 8, look=look).save('custom-soti.png')
render_look('custom-soti-products', target='scout_soti_custom', look=look)
```

The normal part-first publisher produces standard runtime atlases and clip
sidecars for every registered recipe. Art and motion are reusable at source;
publication currently resolves the recipe into a concrete target. The wire
format has part indices local to the atlas, not a game-side module selector.
Do not splice unrelated atlas part indices or assume every part index is stable.
A future runtime customization facet should select from named slots and resolve
those selections into prepared part data, without recomputing sprite art in the
game. Until then the published presets can be selected as complete appearances
once gameplay code binds them. No runtime appearance or morality state is added
by this overlay.
