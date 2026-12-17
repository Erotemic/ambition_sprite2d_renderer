# Davy Hylbert on the native CharGen rig

**Production since 2026-12-17.** The `davy_hylbert` target publishes this study as the
game's sheet, canonical still and portraits (`targets/characters/_chargen_study.py`). It keeps the
target's actor metadata (without the old frame's fixed sockets) and its published row names.

This study retains the existing character identity: a slim older
hotel proprietor, his pale summer hat, round spectacles, pointed white
beard, blue three-piece suit, red bow tie and gold watch chain. The front
and three-quarter faces reuse the existing production painter geometry
through the vector backend, with a separate animated mouth. Profile and
rear views are authored to match. The hat is fixed on the head in this study.

The shared `outer_finish: three_piece` with `suit_style: period` draws an
open jacket, bow tie and curved waistcoat chain; `lounge` remains the
default and preserves the existing suit appearance. Rounded rectangles
can now participate in the legacy vector backend's solid silhouettes.

Generate the five directional rigs and editable SVG:

```sh
python -m ambition_sprite2d_renderer.experiments.hylbert_chargen /tmp/hylbert
```

Review the same native projected motion:

```sh
python -m ambition_sprite2d_renderer.chargen.motion_review \
    /tmp/hylbert /tmp/hylbert-review \
    --views front front_3q side back_3q back --clips idle walk talk
```

Idle, talk and think use a waist-contact hand and restrained shared IK
gestures, with native face channels. Walking retains the shared foot
placement and maintains the waist contact with the other arm swinging.
The default native clips include the eight basic clips plus
`compressed_sense` (counting gesture with sequential numbered doors) and
`polymath_chain` (a reach and progressive door demonstration). The door art
is shared with the original painter. These effects are attached above the
head; the original moving, hand-origin door effects and combat timing are
not yet reproduced. The prop pass adds hat-doffing `celebrate` and `hat_replace`, with a
complementary held/worn visibility pair, an independent bare-head front
layer and explicit endpoint seams. `taunt` rings a stage-positioned bell
using a world-space hand target. `prime_stride` advances floor-positioned
numbered door stages; mathematical attacks use the native empty-hand
strike poses with new effects. `epsilon_dash` adapts the common dash.
`full_turn` publishes an in-place pivot through all eight discrete facings
using the existing right-facing views and mirrored left-facing views. The
ordinary motion-review tool shows individual view poses; use the composed
sheet publisher to see the actual turn. This is discrete view composition,
not continuous three-dimensional stage-turn or item IK support. Remaining
legacy row names use shared native locomotion and reactions; these are
visual equivalents, not frame-by-frame legacy replicas.
The production target remains unchanged. Use the experiment entry point to
install the authored head painter and effects.
