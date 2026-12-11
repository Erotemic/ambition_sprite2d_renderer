# Davy Hylbert on the native CharGen rig

This opt-in study retains the existing character identity: a slim older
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
The default native clips are idle, walk, talk, think, interact, run,
crouch and jump. The original hat-doff, bell, numbered-door effects,
infinity effects, combat and other legacy gameplay clips remain in the
production target; the native experiment does not replace that target.
Use the experiment entry point to install the authored head painter.
