# Girdle on the native CharGen rig

This is an opt-in migration study, based on the existing production
`targets.characters.girdle` and its legacy `ROUND` recipe. The original
production target and its actor metadata, combat rows, and publication
contracts are unchanged.

Identity anchors from the existing sprite: slim adult figure, high
forehead, swept dark hair, round dark spectacles, cream three-piece suit,
white shirt, dark tie, brown shoes, restrained expression, hands behind
back, and the idle spectacles adjustment. The front stance now agrees with
the three-quarter and rear stances; the old front row had arms at the sides.

Shared CharGen options used here:

- `outfit.outer_finish: three_piece` on an open hip-length jacket over a
  collared shirt: surface-defined jacket opening with button stance, layered
  waistcoat, tie, pockets, and notched lapels. Garment art uses the standard
  torso and continuous sleeves. The option does not add skeleton joints.
- `outfit.eyewear_color` and `outfit.eyewear_weight`: optional spectacle
  frame pigment and relative stroke weight, preserving old defaults.
- `hair.hairline_recession`: front hairline adjustment on sculpted human
  haircuts, independent of hair color, skull, and skeleton.

Generate the editable SVG, spec and five view rigs:

```sh
python -m ambition_sprite2d_renderer.experiments.girdle_chargen /tmp/girdle
```

The default generation includes idle, walk, talk, think, interact, run,
crouch, and jump clips. The projected native social clips have geometric
arm depth and shared 3D reach targets. The glasses-adjustment gesture is a
relaxed whole-hand contact approximation, not fingertip-level contact IK.
Idle/talk/walk were rendered across all five views for this iteration.
Production cutover and full parity of combat/interaction events are separate
work; do not publish this rig as a drop-in replacement for the legacy target.

## Revision 3: preserve the graphic caricature

The smooth-face experiment in revisions 1 and 2 lost the character's
identity. The native body rig and three-piece suit remain, but the target
now supplies its head through the existing `chargen.extras.using(head=...)`
hook. `cartoon_head.py` draws five directional vector cels, based on the
production head's landmarks: high asymmetric hairline, thick peaked brows,
round glasses, prominent ears, short rounded projecting nose, dot eyes,
and simple mouth shapes. It uses the standard native head bone, neck
mount, expression palette, blink, and speech-viseme channels. There is no
raster dependency or new runtime format. The head is larger relative to the
body to better match the production cartoon proportions.

The optional generic R2 facial/nasal changes are not part of this revision.
Use this target's entry point rather than loading its `.chargen.json` into
plain CharGen: the spec is the body/rig scaffold, while the Python authored
head provides the final visual. The directional art is not a continuous 3D
facial surface, and the automatic mirror path reverses the asymmetrical
hairline. The glasses adjustment remains an approximate whole-hand pose.
Production publication and full gameplay/combat parity are unchanged.

## Revision 4: reuse the original head painter

R3 was a new interpretation of the legacy shapes, rather than a port of
those shapes. In particular it turned the sloping short nose into a bulb,
changed the pupil offsets, and discarded the legacy lid lines. R4 replaces
the front, three-quarter, and side redraws with the original legacy painting
recipes executed through `chargen.legacy_vector.VectorKit`. The production
recipes now accept a compatible kit, with their existing raster kit still
the default. The same geometry, palette, eye placements, brows, and mouth
marks therefore feed both backends. The SVG backend differs in outline
expansion, edge antialiasing, and the composition of the lighting planes.
No Pillow image is embedded in the CharGen SVG.

This is a reusable bridge for legacy painters that use the supported simple
primitives, not a new parameterized facial anatomy. The native expression
channels select existing legacy graphic modes and modest gaze offsets.
The rear views remain the R3 authored cels. The underlying spec alone still
cannot reproduce the bespoke head; use the experimental target entry point.

## Revision 5: compact arm acting

R4 recovered the original head, but the native arm posing still read too wide
and restless, especially in idle and talk. R5 keeps the same body, head, and
wardrobe authoring, but retunes the behind-the-back clasp, the glasses-adjust
reach, and the speaking gesture targets. The neutral pose now keeps the
forearms closer to the spine and lower behind the jacket, while talk uses a
smaller chest-level gesture with a tucked elbow instead of a broad sweep.
This remains solved through the shared native 3D arm projection rather than
per-view hand redraws.
