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
use the ordinary CharGen library. The default entry point emits eight clips
per view. The legacy production target is unchanged; its pointing, cosmic
lecture, grass-related actions, combat and special reactions still require
native migration before production replacement. The experiment entry point
is needed to install the original face painters.
