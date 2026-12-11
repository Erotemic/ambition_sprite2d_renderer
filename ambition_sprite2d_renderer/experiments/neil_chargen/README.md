# Neil onGras Turfson, native CharGen study

The legacy front and oblique head painters are reused with a local vector
backend. The profile follows the existing round-look recipe; the rear is a
matching new view. He retains his tall broad build, short hair, thick
moustache, navy blazer, purple celestial waistcoat, jeans and brown footwear.
The trousers extend over the short footwear, as in his original art.

The opt-in `open_collar` three-piece suit cut leaves the shirt open at the
neck, with no necktie. `waistcoat_motif: celestial` independently decorates
the waistcoat's curved surface. The crescent is on the wearer's right; its
perimeter is projected, not a screen-space decal. Motifs intersecting the
visible arc boundary are omitted rather than projected through the torso.
Existing lounge and period suits retain their default cut and decoration.

Generate the editable art and native rigs:

```sh
python -m ambition_sprite2d_renderer.experiments.neil_chargen /tmp/neil
python -m ambition_sprite2d_renderer.chargen.motion_review \
  /tmp/neil /tmp/neil-review \
  --views front front_3q side back_3q back --clips idle walk talk
```

Idle uses the common waist-contact solver; talk uses two independently timed
open-hand gestures with the shared 3D arm solver. Walk and other basic actions
use the ordinary CharGen library. The entry point now also emits
`point_sky` (the native pointing hand and stars) and `cosmic_lecture`
(a loop of raised-arm gestures and celestial diagrams). The planet painter is shared with the original target.

`kneel` lowers onto one knee; `touch_grass` brushes a planted tuft in a loop;
`grass_sweep` sweeps it aside and returns to the same contact pose. The new
`kneel_end` reverses the descent back to idle. All three transitions anchor
their endpoint to the appropriate idle/contact loop. The grass is stage art,
not a hand prop, and its base stays fixed during pelvis motion. The glint and
spray are authored vector alternatives, not runtime grass spawning.

Shared authoring helpers in `chargen.ground_contact` derive a kneeling base
from leg lengths and an optional stage-relative wrist target. The projected
FK compiler resolves the target at each sample, preserving segment lengths;
`projected_trunk` opts into torso foreshortening and matching attachment
positions for deep reaches. The helpers are authoring approximations, not a
runtime ground IK or collision controller. Unreachable contacts are clamped.
Other characters and ordinary clips retain the previous pose policy unless
they opt in. The prop pass adds a star-accented `celebrate`, `taunt` and `interact`,
and the remaining legacy row names via shared fixed-facing combat,
locomotion and reaction poses.
The production target remains intact.
