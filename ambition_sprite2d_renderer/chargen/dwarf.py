"""Seeded fantasy dwarf appearances using the ordinary chargen record.

The visual family changes geometry, not the human seed distribution. This
opt-in sampler supplies suitable stature and clothing defaults; it does not
change existing characters or the base generator's random draws.
"""
from __future__ import annotations

import copy
import random
from typing import Any, Mapping

from .spec import CharacterSpec, generate


_WORK_COLORS = (
    ('#cbb68c', '#5e5746', '#65503b'),
    ('#788868', '#594a3a', '#754f36'),
    ('#b6a9a0', '#3d5565', '#604737'),
    ('#976c4d', '#4c494d', '#435a58'),
    ('#b7a17d', '#5c4644', '#5e6980'),
)


def generate_dwarf(seed: int = 0, base: str | None = None, *,
                   overrides: Mapping[str, Any] | None = None) -> CharacterSpec:
    """Create an editable dwarf spec, not a new target or a new rig.

    The sampling is deterministic. Any explicitly supplied spec field wins
    over these defaults, including beard style, age, proportions and outfit.
    Use a townsfolk recipe when registering a persistent game character.
    """
    rng = random.Random(f'ambition-dwarf-v1:{seed}')
    if base is None:
        base = rng.choice(('slim_male', 'average_male', 'broad_male', 'heavy_male',
                           'slim_female', 'average_female', 'broad_female', 'heavy_female'))
    top, bottom, outer = rng.choice(_WORK_COLORS)
    # Beard wearing is an appearance choice independent of body base. These
    # odds only control this sampler's defaults, not permitted styles.
    facial = rng.choice(('none', 'boxed_beard', 'full_beard', 'braided_beard', 'mustache', 'fan_beard'))
    if base.endswith('_female') and rng.random() < .65:
        facial = 'none'
    defaults: dict[str, Any] = {
        'family': 'dwarf', 'name': f'Dwarf {seed}',
        'body': {'height_cm': round(rng.uniform(118., 145.), 1), 'head': round(rng.uniform(.150, .172), 3),
                 'neck': round(rng.uniform(.83, 1.04), 3)},
        'face': {'jaw': rng.choice(('square', 'wide', 'round', 'long')),
                 'nose': rng.choice(('broad', 'hooked', 'straight', 'button')),
                 'nose_size': round(rng.uniform(1.05, 1.25), 3), 'cheekbones': -.35},
        'hair': {'facial': facial, 'beard_length': round(rng.uniform(.25, 1.), 3),
                 'beard_width': round(rng.uniform(.90, 1.30), 3)},
        'outfit': {'top': rng.choice(('shirt', 'tunic', 'blouse')), 'sleeves': rng.choice(('rolled', 'long')),
                   'top_color': top, 'top_fit': 'regular', 'tucked': True,
                   'neckline': rng.choice(('v', 'crew', 'collar')),
                   'outer': rng.choice(('none', 'vest', 'apron', 'coat')),
                   'outer_length': 'hip', 'outer_color': outer, 'outer_open': True,
                   'bottom': 'trousers', 'bottom_color': bottom, 'fit': 'baggy',
                   'shoes': 'boots', 'shoe_style': 'chunky', 'shoe_color': '#584236',
                   'hat': rng.choice(('none', 'none', 'flat_cap', 'kettle_helm')),
                   'hat_color': outer, 'accessories': ['belt'], 'wardrobe': [],
                   'accent_color': '#ba9a62',
                   'outer_finish': rng.choice(('plain', 'stitched', 'embroidered'))},
    }
    for key, value in (overrides or {}).items():
        if key in defaults and isinstance(defaults[key], dict) and isinstance(value, Mapping):
            defaults[key].update(copy.deepcopy(dict(value)))
        else:
            defaults[key] = copy.deepcopy(value)
    return generate(base, seed, defaults)
