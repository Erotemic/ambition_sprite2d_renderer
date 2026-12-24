# Fia: independently authored head artwork

Fia's approved head study is now the active head artwork for `fia`,
`fia_touched`, and `fia_void`. The same chargen body, clothing, motion clips,
coat attachments, and target IDs remain in use. Nothing in the Rust runtime
is changed.

## Art source and review

`ambition_sprite2d_renderer/targets/characters/_fia_head_art.py` contains the authored
Bezier curves, palettes, and independent directional contours. It depends only
on the Python standard library. The original script entry point remains:

```sh
python scripts/draw_fia_head_from_scratch.py --outdir build/fia_head_study --png
```

The script writes the 24 transparent head SVGs and the review sheets. PNG
previews optionally use CairoSVG. The front and three-quarter neutral contours are the same as the
approved review; the profile has separately authored brow, nasal root, tip,
cheek, lip and chin contours. Nested brow and mouth groups expose independently paintable
features without redrawing the neutral face. The touched form turns one lock
white (`FORELOCK`). It is one lock of her fringe (`FRINGE`), rooted under the front of the wrap, and it sweeps back
across her brow, so it is seen from both sides.

The ponytail is made in code from a few unequal locks (`MANE`). A `Lock` has a
heading at the tie, a heading near its tip, a length, a width, a side spread and
a flick at the end. `spine` turns it about the tie for each view, so all the
views show the same hair. Ink runs around the whole mass, and only soft lines
part the locks inside it. Do not make the locks equal or part them near the tie:
the mane then reads as spikes. Descent adds `STREAMERS` behind the same locks.

`EYE_SHAPES` holds the eyes and `EYE_SIZE` scales all of them. The upper lid
rests on the iris: white above the iris makes a stare. The fringe and
`FORELOCK` stay above the eyes in each view. `HEAD_SIZE` in `_fia_head.py` makes
the head larger than the generated one, about the neck; the bones do not change.

The Void head uses black skin and white hair with no decorative
diamonds or cheek bandage.

## Composition into the body rig

The Fia target selects the head for each look. It uses the same selection
for its still, its sheet, and its source and destination transformation rigs.
`_fia_head.py` supplies the skull, face, and hair through `extras.using(head=...)`.
The body overlay supplies the other groups. Use `fia.using_art(target)` to
draw views of an edited spec with the target's head. A spec-only preview uses
the generated head and the SVG overlay.

The artist's 380 x 320 head space uses the upper neck attachment `(185, 230)`
and a common crown-to-chin reference height of 154 art units. The authored
head is placed with one uniform scale and translation from chargen's neck
joint. The procedural neck sleeve is retained to preserve head/torso overlap
when the head tilts. No face landmarks are projected onto the old skull.
The standalone portrait's lower neck artwork is deliberately not used on
the game body. The ponytail has its own authored pivot for each view, attached
to the existing `ponytail` bone; the wrap and cloth ties remain on `head`.

The neutral head's separate eye, brow, mouth and fixed facial-line layers are
bound to the existing face channels. Alternative eyes retain the authored
apertures, with iris motion and independent lid-opening adjustments; the
mouth variants use the local authored mouth anchors. In profile the visible
corner moves along the cheek and the forward edge is constrained by the lip
silhouette. The eyes, brows and mouth are clipped to the authored face in
the forward three-quarter and side views. The existing Fia
expression profile and speech visemes remain the input to this authoring
step. These are newly authored expression variants, not imported generic
chargen faces. There is no new runtime face system.

A `SvgFragment` is a trusted authored SVG subtree that can contain nested
shapes, ellipses, and clip paths. Each bound element has its own scoped IDs;
the existing SVG part rasterizer selects the group and its descendants.
Transformation SVG merging renames IDs and references together so the two
forms' clip paths cannot alias. The ordinary `El` path and overlay handling
remain unchanged for other characters.

## Regenerate the game assets

From the parent repository:

```sh
for target in fia fia_touched fia_void; do
    ./scripts/regen/sprites.sh --target "$target" --force
done
```

Do not treat the standalone review PNGs as published sprites. All three
forms must be regenerated together so their shared body and transform rigs
stay in sync. Publication uses the existing part-flipbook and sprite sheet
paths. Native resvg is the canonical rasterizer; CairoSVG is review-only.

## Verification

```sh
python -m pytest -q tests/test_fia_head_from_scratch.py \
    tests/test_custom_head_integration.py tests/test_chargen_articulation.py
```

The integration tests cover the neutral/default face channels, independent
ponytail attachment, identical transformation bones, isolated SVG reference
IDs, and opt-in behavior for other characters. Visual review still matters:
this is discrete authored directional art, not a continuous 3D head, and the
new expression variants warrant further gameplay review if needed.
