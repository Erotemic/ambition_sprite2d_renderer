# Ramen-nujan CharGen study

This study draws the production sheet of Ramen-nujan
(`targets/characters/ramen_nujan.py`).

| File | Contents |
| --- | --- |
| `__main__.py` | His spec, his acting, and `write`, which the target calls |
| `cartoon_head.py` | His own face from the original drawing, for all five views |
| `coat.py` | His indigo coat: piping, buttons, sash, lining, cuffs, and the sky at the hem |
| `scarf.py` | His scarf of noodles, and how the strands hang |
| `maths.py` | His chalk symbols, and the part of each row that shows each symbol |

- **Face.** Keep his original face. Do not use the generated CharGen face for him.
- **Scarf.** It must read as ramen at game size, and the noodles must be soft.
  It goes round his neck: one half is behind the neck, and the other half is
  below the chin and over the shoulders.
  Draw each noodle separately, with a dark line round it. Do not lock the
  noodles into one ribbon. Do not add
  chopsticks or small toppings: they do not read at game size.
- **Strands.** The original rows give the direction in which the strands leave
  his neck (`tail`, `wave`, `curl` and `long`). Each strand then bends under its
  own weight, moves late, and lies along the floor.
- **Symbols.** Each symbol hangs from a joint and stays upright. The windows in
  `CUES` cover the live windows in `movesets/ramen_nujan.ron`.
- **Food.** He is vegetarian. Do not add meat, fish cake or egg.

Render the study without publishing it:

```
python -m ambition_sprite2d_renderer.experiments.ramen_nujan_chargen OUT --clips idle talk
```
