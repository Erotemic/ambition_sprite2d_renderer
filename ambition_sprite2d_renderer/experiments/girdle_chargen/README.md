# Girdle on the native CharGen rig

This study is based on the earlier `targets.characters.girdle` drawing and
its legacy `ROUND` recipe.

**Production since 2026-12-17.** The `girdle` target publishes this study as the
game's sheet, canonical still and portraits (`targets/characters/_chargen_study.py`). It keeps the
target's actor metadata (without the old frame's fixed sockets) and its published row names.

His rows beyond the review clips are the shared CharGen motion, opted in by
name (`SHARED_CLIPS`); `slash`, `charge` and `cast` have no Girdle-specific
acting or effects yet, and the four strikes are fixed-facing.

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

## Revision 6: controlled glasses-adjustment trajectory

The direct shoulder-relative interpolation in R5 could send the moving
wrist across the opposite side of the body. R6 authors a lateral release,
raised forearm, and lower/outer spectacle-rim reach in the same 3D body
frame. The return reverses those waypoints. The stationary left hand,
neutral clasp, walk, suit and original head artwork remain unchanged.
The resting palm's effective length is included when placing the wrist;
this is still approximate whole-hand contact, not posed fingertip IK.
Idle uses 32 authored samples at 38 ms (1216 ms total). The strongest
speech pose has a small extra distal drop/outward offset, to make the
rear-view elbow-to-hand transition less abrupt. Normal rear occlusion is
retained. Regression checks sample two complete idle cycles, including
interpolated targets and elbow-pole history, plus the flagged rear talk
phase. No shared renderer or runtime format changes are required.


## Revision 7: quiet idle and think

The R6 reach still intersected the face in the rendered idle cycle and
caused extreme projected forearm/elbow poses (particularly review frames
11/32, 13/32 and 17/32). The native idle, idle_side, idle_back and think
clips now keep the approved posterior hand clasp for the entire cycle.
Small head motions, eyebrow/gaze changes and blinking supply the acting.
The legacy production spectacles gesture remains unchanged. Reintroduce
contact only with explicit fingertip placement, head/hand clearance and
visual review across every view. Talk and locomotion authoring are unchanged.

## Constrained-arm authoring study

Select `--clips arm_study` to generate an additional, slow exploratory
reach from the posterior clasp to a distal landmark below the face. It
uses the shared `chargen.arm_constraints` path planner with the fitted
jacket clearance and a conservative proxy for the original vector head.
No ordinary motion has been changed. The demonstration does not touch the
spectacles; the previous R6 face-reaching gesture is still rejected.
See `docs/authoring/constrained_arms.md` for the model, actual-art overlap
audit, and limitations.
