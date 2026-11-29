# Faerie feature-based authoring

The Faerie is a single shared part-based character family. A style is an
immutable description of visible anatomy and materials, not a sex, gender,
role, allegiance, or combat classification. Presets are conveniences. All
styles retain the same five-view turnaround, flight and defensive combat kit.

## Authoring API

```python
from dataclasses import replace, fields
from ambition_sprite2d_renderer.targets.characters.faerie import (
    FaerieStyle, NEUTRAL, PRESETS, style_for, blend_styles, render_variant,
)

# Combine features independently, without a presentation axis.
style = style_for('neutral', target='faerie_custom', shoulders=1.20,
                  hair_length=.90, hair_volume=1.10, hem_length=.15,
                  wing_roundness=.85, ornament=.75)
style = replace(style, iris='#806b96')
render_variant(style, 'output/')

# Any two authored looks can be blended directly.
blend = blend_styles(PRESETS['bramble'], PRESETS['willow'], .40,
                     target='faerie_blend')
# Or define two paths sharing exactly the same neutral endpoint.
a_to_neutral = blend_styles(PRESETS['bramble'], NEUTRAL, .5,
                            target='faerie_a_middle')
b_to_neutral = blend_styles(PRESETS['willow'], NEUTRAL, .5,
                            target='faerie_b_middle')
```

`FaerieStyle` has neutral defaults. `style_for` creates a validated immutable
value from a named preset plus independent overrides. `blend_styles` blends
numeric controls and RGB colors, never images; the output asset identifier is
explicit. Fields with a `range` metadata entry describe numeric controls and
valid authoring ranges. Invalid, nonfinite and out-of-range values fail early.
The complete style, including colors, participates in the raster-cache key.

## Geometry controls

- Frame: shoulders, hips, limb_width, waist_width, chest_fullness. Proximal
  shoulder and hip attachment locations follow their width controls, while
  end-effector casting targets remain stable.
- Face: jaw, eye_width, eye_height, brow_width, lid_width, ear_length.
- Hair: hair_length, hair_sweep, hair_volume. Locks and crown contours change
  in each independently authored view, using the same head pivot.
- Clothing: hem_length, hem_flare, ornament. Garment panels and metal details
  vary independently of the frame and hair.
- Wings: wing_span, wing_roundness, vein_emphasis. The projected wing landmarks
  and local membrane shapes vary, retaining all four wing tracks.
- Materials: independent RGB colors for skin/light/shade, hair/light/dark,
  cloth, leaf/light/dark, iris, wing/light/panel/edge, boot and metal.

These are art controls rather than measurements of real anatomy. The authoring
ranges are conservative and do not imply that every combination has been
exhaustively rendered or artistically reviewed. Variation in motion or abilities
belongs to a separate configuration if needed later; this change does not alter
physics, collision dimensions, animation timings or combat release positions.

## Presets

Neutral is the common authoring baseline. Petal and Trail preserve the prior
long-hair and short-hair designs, respectively. Bramble, Willow, Wildflower and
Regal demonstrate independent combinations, not a linear scale. Bramble mixes
a broad frame with long hair and a short tunic; Willow uses cropped hair and a
longer hem; Wildflower and Regal vary silhouette, wings, colors and ornament.

## Registered targets

`faerie` renders Petal. `faerie_trail` renders Trail. `faerie_neutral` renders
Neutral. The three targets have different display names and share the same
action set, autonomous profile, provoked profile, and projectile visual.
Their tags do not include `enemy`. The placement sets their allegiance.

Bramble, Willow, Wildflower, and Regal are authoring presets. Use
`render_variant` to render a custom style. To publish a new runtime target,
register its source and add a catalog record with a unique character ID and
display name. Do not add identity or allegiance fields to `FaerieStyle`.

The source at `99ed5b185617` has no earlier Faerie targets or catalog rows.
Thus there are no compatibility adapters for earlier category-based IDs.
Use `style_for`, `replace`, and `blend_styles` instead of the old `style_at`
interface. No Rust changes are necessary.

Interpolation occurs at asset authoring time, not during gameplay.
