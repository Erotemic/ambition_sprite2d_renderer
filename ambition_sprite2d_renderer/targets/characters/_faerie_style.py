"""Independent authoring controls for woodland faeries.

A style describes artwork, not identity, allegiance, or gameplay capabilities.
Presets are examples, not classes. Each numeric control and each palette color
can be authored, combined or interpolated independently. No presentation axis.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
import math
from numbers import Real
import re
from types import MappingProxyType


def knob(default, low, high):
    return field(default=default, metadata={'range': (low, high)})


@dataclass(frozen=True)
class FaerieStyle:
    """Validated, hashable authoring parameters; scales are relative to neutral.

    The entire style identifies cached local part rasters. The body anchor,
    collision box, motion curves and casting end-effector targets do not vary.
    Bounds are conservative authoring ranges, not biological constraints.
    """
    target: str = 'faerie'
    # Body and face. Shoulders and hips also move the proximal joints.
    shoulders: float = knob(1., .80, 1.25)
    hips: float = knob(.96, .80, 1.18)
    limb_width: float = knob(.96, .80, 1.20)
    waist_width: float = knob(1., .78, 1.15)
    chest_fullness: float = knob(1., .86, 1.15)
    jaw: float = knob(.85, -1.8, 4.)
    eye_width: float = knob(1., .80, 1.15)
    eye_height: float = knob(2.05, 1.5, 2.65)
    brow_width: float = knob(1.32, .8, 1.85)
    lid_width: float = knob(1.15, .75, 1.55)
    ear_length: float = knob(1., .70, 1.18)
    # Hair and garment geometry; no automatic coupling to frame or face.
    hair_length: float = knob(.48, 0., 1.)
    hair_sweep: float = knob(.55, 0., 1.)
    hair_volume: float = knob(1., .78, 1.20)
    hem_length: float = knob(.48, 0., 1.)
    hem_flare: float = knob(.55, 0., 1.)
    ornament: float = knob(.50, 0., 1.)
    # Four independently posed leaf-veined wings.
    wing_span: float = knob(1., .76, 1.06)
    wing_roundness: float = knob(1., .65, 1.22)
    vein_emphasis: float = knob(1., .5, 1.4)
    # Independent material palettes. No near/far darkening.
    skin: str = '#c18b6a'
    skin_light: str = '#e4b28c'
    skin_shade: str = '#97634f'
    hair: str = '#684839'
    hair_light: str = '#aa7954'
    hair_dark: str = '#463234'
    cloth: str = '#7c674f'
    leaf: str = '#507764'
    leaf_light: str = '#91b387'
    leaf_dark: str = '#34574c'
    iris: str = '#7e854e'
    wing: str = '#bfd9cf'
    wing_light: str = '#f4f1d6'
    wing_panel: str = '#a4c8bd'
    wing_edge: str = '#6a8c81'
    boot: str = '#66503e'
    metal: str = '#e6c683'

    def __post_init__(self):
        if not isinstance(self.target, str) or not re.fullmatch(r'[a-z][a-z0-9_]*', self.target):
            raise ValueError('target must be a lowercase asset identifier')
        for spec in fields(self):
            if spec.name == 'target':
                continue
            value = getattr(self, spec.name)
            if 'range' in spec.metadata:
                low, high = spec.metadata['range']
                if (isinstance(value, bool) or not isinstance(value, Real)
                        or not math.isfinite(value) or not low <= value <= high):
                    raise ValueError(f'{spec.name} must be in [{low}, {high}]')
                object.__setattr__(self, spec.name, float(value))
            elif not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
                raise ValueError(f'{spec.name} must be an RGB hex color')
            else:
                object.__setattr__(self, spec.name, value.lower())


def lerp_color(a, b, t):
    rgb = [round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5)]
    return '#' + ''.join(f'{v:02x}' for v in rgb)


def blend_styles(a: FaerieStyle, b: FaerieStyle, t: float, *, target: str) -> FaerieStyle:
    """Interpolate authored values, never rendered pixels. Endpoint IDs explicit."""
    if isinstance(t, bool) or not isinstance(t, Real) or not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError('blend must be in [0, 1]')
    if t == 0:
        return replace(a, target=target)
    if t == 1:
        return replace(b, target=target)
    values = {'target': target}
    for spec in fields(FaerieStyle):
        if spec.name == 'target':
            continue
        x, y = getattr(a, spec.name), getattr(b, spec.name)
        if 'range' in spec.metadata:
            values[spec.name] = x*(1-t)+y*t
        else:
            values[spec.name] = lerp_color(x,y,t)
    return FaerieStyle(**values)


# These are freely mixed design examples, not sex or gender labels. The
# Petal, Trail and Neutral are registered character targets. Other styles
# are available to authors through the same rig.
NEUTRAL = FaerieStyle(target='faerie_neutral')
PETAL = replace(NEUTRAL, target='faerie', shoulders=.88, hips=1.10,
                limb_width=.87, jaw=-.6, eye_height=2.2, brow_width=1.15,
                lid_width=1.05, hair_length=1., hair_sweep=1., hem_length=1., hem_flare=1.,
                hair='#754332', hair_light='#b5754f', hair_dark='#492e30', cloth='#806953',
                leaf='#537954', leaf_light='#96b676', leaf_dark='#355942', iris='#567b4f',
                wing='#badbd8', wing_light='#f1f2d9', wing_panel='#9cc9c5', wing_edge='#668b85')
TRAIL = replace(NEUTRAL, target='faerie_trail', shoulders=1.18, hips=.88,
                limb_width=1.08, jaw=3.1, eye_height=1.8, brow_width=1.6,
                lid_width=1.25, hair_length=.08, hair_sweep=.15, hem_length=.12, hem_flare=.12,
                hair='#594335', hair_light='#9c7550', hair_dark='#3d302d', cloth='#77654d',
                leaf='#466f63', leaf_light='#89a88a', leaf_dark='#31544e', iris='#986b38',
                wing='#c6d9c1', wing_light='#f3f0d1', wing_panel='#a5c5b3', wing_edge='#718d7c')
# Broad frame, long locks, short straight hem: intentionally mix features.
BRAMBLE = replace(NEUTRAL, target='faerie_bramble', shoulders=1.24, hips=1.08,
                  limb_width=1.17, jaw=2.7, chest_fullness=1.10, waist_width=1.12,
                  hair_length=.95, hair_volume=1.19, hair_sweep=.22, hem_length=.20,
                  hem_flare=.15, ornament=.12, ear_length=1.13, brow_width=1.65,
                  wing_span=.88, wing_roundness=.70, vein_emphasis=1.2,
                  skin='#986447', skin_light='#c78f65', skin_shade='#714634',
                  hair='#392b2b', hair_light='#805444', hair_dark='#2f2429',
                  leaf='#776146', leaf_light='#b09661', leaf_dark='#4c4436', cloth='#514537',
                  wing='#d5c3a5', wing_light='#fff0d3', wing_panel='#c1a887', wing_edge='#8d7b60')
# Narrow frame, cropped hair, long leaf panels, sharper wing outline.
WILLOW = replace(NEUTRAL, target='faerie_willow', shoulders=.82, hips=.86, limb_width=.83,
                 waist_width=.84, chest_fullness=.91, jaw=-1.35, eye_width=1.06,
                 hair_length=.05, hair_volume=.80, hair_sweep=.85, hem_length=.92,
                 hem_flare=.78, ornament=.26, wing_span=1.04, wing_roundness=.68,
                 hair='#4b5552', hair_light='#8a9b8a', hair_dark='#303c3f',
                 leaf='#507e76', leaf_light='#9bc0a6', leaf_dark='#355b57', cloth='#5d6c62',
                 wing='#c6dcd2', wing_light='#eef6dd', wing_panel='#99bfb9', wing_edge='#6c9590')
WILDFLOWER = replace(NEUTRAL, target='faerie_wildflower', shoulders=1.03, hips=1.12,
                     limb_width=1.04, jaw=-.7, eye_height=2.48, hair_length=.55,
                     hair_volume=1.12, hem_length=.78, hem_flare=.93, ornament=.75,
                     wing_span=.85, wing_roundness=1.19, vein_emphasis=.65,
                     hair='#984f3d', hair_light='#d39b64', hair_dark='#62352d',
                     leaf='#a26e88', leaf_light='#dfa9bb', leaf_dark='#714e70', cloth='#60566d',
                     iris='#8b604c', wing='#e4cbe1', wing_light='#fff0e3',
                     wing_panel='#d2adc9', wing_edge='#9b7297')
REGAL = replace(NEUTRAL, target='faerie_regal', shoulders=1.12, hips=.94,
                limb_width=.94, waist_width=.88, chest_fullness=1.08, jaw=1.9,
                hair_length=.84, hair_sweep=.92, hair_volume=1.12, hem_length=1.,
                hem_flare=.72, ornament=1., wing_roundness=1.10,
                skin='#b47c5d', skin_light='#e0aa82', skin_shade='#86523f',
                hair='#bca27b', hair_light='#ebd9ae', hair_dark='#806b52',
                leaf='#485d89', leaf_light='#93acd0', leaf_dark='#344362', cloth='#494557',
                wing='#c7d2eb', wing_light='#fcf2dc', wing_panel='#a6b9dc', wing_edge='#7487b4',
                metal='#efd18a')

PRESETS = MappingProxyType({'neutral': NEUTRAL, 'petal': PETAL, 'trail': TRAIL,
                           'bramble': BRAMBLE, 'willow': WILLOW,
                           'wildflower': WILDFLOWER, 'regal': REGAL})


def style_for(preset='neutral', *, target=None, **overrides):
    """Create a preset or override any independent feature. New asset IDs are explicit."""
    base = PRESETS[preset]
    return replace(base, target=base.target if target is None else target, **overrides)


DEFAULT_STYLE = PETAL
