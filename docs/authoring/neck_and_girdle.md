# Human neck and shoulder girdle

The neck, trapezius and clavicle region now share one shape-preserving loft.
The neck and torso remain separate rig parts, with overlapping spans of the
same surface instead of independently interpolated endpoints. Shell expansion
preserves the same cross-sections and tangents at the join. No new runtime
bones, poses or dependencies are needed.

The anterior throat recedes under the jaw. The visible nape narrows before
flaring into the upper back. The posterior contour and clavicle depth are
resolved separately; the sternum expands progressively toward the rib cage.
The crew, cast, standard and void families all keep their authored proportion
multipliers and original sockets. This changes the neck silhouette, not the
head art or animation pivots. Nonhuman species retain their previous geometry.

```yaml
body:
  neck: 1.0              # existing length control
  neck_profile: anatomical
  trapezius: 1.0         # 0 .. 1.5, posterior and lateral fullness
```

`anatomical` is the default for human heads, even with `bust_profile: classic`.
`neck_profile: classic` restores the preceding construction (including the
previous natural-bust neck for specs using that profile). `trapezius` varies
fullness without shifting the head, shoulders, rib-cage landmark or bust
volume. The defaults are omitted from serialized specs, so saved seeds and
existing character files need no migration. Both controls appear in Chargen
Studio's schema. The neck and upper sleeve now use matching open-ended skin
strokes; crew necklines follow the throat and nape rather than a flat ring.

This is authoring geometry, not a deformable skin simulation. The upper neck
still rotates with the head. Head-on-neck continuity audits keep the original
sleeve interval. Deltoids remain articulated limbs and shirts remain fitted
shells, not skin weights. The jaw and face are deliberately outside this pass.

## Review

From the renderer root:

```bash
PYTHONPATH=. pytest -q tests/test_chargen_neck.py tests/test_chargen_bust.py \
    tests/test_chargen_workwear.py tests/test_chargen_limb_profiles.py \
    tests/test_chargen_profile_geometry.py
python -m ambition_sprite2d_renderer.chargen studio
```

Compare `body.neck_profile` in the same character and view; then vary
`body.trapezius` independently. Use a crew or open collar to inspect the nape.
Review a character's moving head and arms before publishing new assets. The
native publication pipeline still needs to be exercised for changed targets.
