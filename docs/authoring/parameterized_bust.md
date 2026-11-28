# Parameterized adult chest geometry

`body.bust_profile: natural` selects a shared anterior-depth field rather than
an outward radial bump. Two smooth, compact anterior volumes blend into the rib-cage support
surface. In this revision the natural human female upper body also has its own
clavicle, neck join and shoulder construction; these apply even at bust zero.
Within that profile the left/right position of a point, all joints and the rear
surface do not change with bust size or settling. Every view projects the same
body surface.

```yaml
body:
  bust_profile: natural
  bust: 0.55
  bust_height: 0.29
  bust_width: 1.0
  bust_lift: 0.0
outfit:
  top_fit: regular
```

- `bust` (0 to 1): controls added forward depth in the reference body, not cup size.
- `bust_height` (0.25 to 0.39): location of the fullest anterior volume as a
  fraction of the shoulder-to-hip span, measured downward, before sag.
- `bust_width` (0.8 to 1.2): lateral footprint of each volume, relative to the
  rib cage. Does not change the rib-cage width.
- `bust_lift` (-1 to 1): positive values lift the apex by up to 5% of the shoulder-to-hip span, negative values settle it lower,
  lengthens the upper pole and shortens the lower pole, without changing the
  nominal forward depth or width. A static shape control, not a physical simulation.
- `top_fit` controls fabric ease and how closely the cloth follows anatomy;
  the coat shell clears the shirt. Size is not a substitute for garment fit.

The lighting of the natural-profile torso uses its actual surface normals,
with two flat shadow tones and the existing family palette. It is an SVG
cel-lighting pass, not a physical cloth solver. It applies consistently even
at zero bust. Classic profile remains the default, to avoid migrating the
cast before review. The shoulder-outline backing also stays behind the torso
when the foreground arm is raised in the render order.

## Upper body construction

The older shoulder-level ring was nearly as deep as the rib cage. That could
produce an independent upper-chest prominence in profile even with no bust.
The natural torso now progressively increases anterior depth from the neck to
the rib cage instead, with a less boxy upper section. The neck and torso share
an exact ring at their join; the skin is inked along its silhouette rather
than drawing a transverse line across the join. Crew necklines dip in front.
The shoulder joint is slightly higher, inward and behind the old joint. The
proximal arm and sleeve cap are less spherical, with a narrower projected
sagittal radius. These parts still ride the same upper arm bones. The new
shoulder pivots are intentional: switching a character from classic to natural
(or from the preceding natural implementation) changes its rest arm positions.
Arm lengths, head and waist pivots, and the lower skeleton remain unchanged.
The cap is an authored projected shape, not a skinned 3D shoulder mesh.
Classic and non-human shoulder geometry retain their prior construction.

## Review

From the sprite renderer submodule, with the usual dependencies and optional
CairoSVG installed:

```bash
PYTHONPATH=. python scripts/review_chargen_bust.py build/bust-study
PYTHONPATH=. python -m pytest -q tests/test_chargen_bust.py tests/test_chargen_workwear.py tests/test_chargen_top_fit.py tests/test_chargen_profile_geometry.py
```

The review script renders one generic adult female at fixed dimensions, with
three garments and six profile/amount combinations (including .44), plus
a separate .55 height and sag comparison. Each row uses front,
three-quarter, and side views at identical scale. The `--quick` option limits the render to the .44 and .55 fitted T-shirt rows.
It generates review images
only and does not register or publish a new game actor.

This study is based on the previous Fia torso/workwear shared-code overlay;
no character specs, artwork, or runtime assets are replaced by the incremental
bust overlay. Review more body types before making this the global default.
