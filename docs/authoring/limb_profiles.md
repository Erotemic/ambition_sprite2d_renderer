# Human limb profiles

The standard human rigs use a common cross section for the upper arm,
forearm, and calf. The bone endpoints stay in `Figure.joints`. A limb
profile sets the lateral and sagittal half-widths at each fraction of
the bone. Each view projects the same sections.

- The upper arm has a short deltoid cap and a gradual taper to the elbow.
- The forearm has more volume near the elbow and less at the wrist.
- The calf has more volume below the knee, with a small posterior offset.
- Sleeves, trousers, boot shafts, and their cuffs add ease to the same
  sections. A hem cuts the profile at a specified fraction of the bone.
- The existing rig parts, bones, hand grips, and animation clips are not
  changed. A wardrobe alternate has its own silhouette backing reference.

## Character controls

```yaml
body:
  limbs: 1.0
  limb_definition: 1.0
```

`limbs` sets the general limb size. `limb_definition` sets the strength
of the contour changes, from 0 (minimal definition) to 1.5 (stronger
contours). The default is 1.0. The crew family uses a lower strength
multiplier to preserve its stockier proportions. Nonhuman rigs keep their
species-specific art. The control does not change the length of the bones.

`LimbProfile.shell` adds cloth ease. `LimbProfile.outline` projects a
specified interval of the profile. Use the same profile for a sleeve and
its cuff, or a boot shaft and its cuff. Do not make a new profile from the
cropped segment endpoints.

The profile is for rest-art construction. It is not a deformation solver.
The parts still move with their bones. The upper thigh and specialized
loose garments still use their existing drawing methods.

## Axillary connection and armhole ink

The upper-arm profile extends medially at the shoulder, then returns to
its ordinary cross-section near the underarm. The height of that join is
relative to the ribcage and shoulder/elbow sockets. `medial_web` shifts the
section center inward and adds the same amount to its lateral radius;
it does not widen the outer lateral edge. The cloth shell adds ease after
this anatomical construction, so sleeve cuts use the same section.

The proximal arm should not be enclosed by a black U where it overlaps
the torso. Skin and set-in sleeves keep the complete cap and rail outline
in an ink backing behind the trunk, bound to the same upper-arm bone.
The moving foreground fill has a tapered axillary crease and restores
full outline weight farther down the limb. Sleeve seams use the cloth's
shade, not the silhouette color. When the arm rotates clear of the trunk,
the backing becomes visible and retains the complete exterior outline.
Wardrobe alternates and replacement overlays use the existing `backing_for`
relationship; no separate bone or runtime deformation rule is necessary.

This is an articulated rest-art approximation, not a skinned muscle or
fabric solver. Check overhead poses as well as neutral projections before
publishing new character artwork. Kimono and other specialized loose
sleeves retain their authored construction.

## Review

Open Chargen Studio and select `body.limb_definition` in the parameter
sweep. Compare the front, three-quarter, and side views, and test a walk
and a crouch. Use the normal `scripts/regen/sprites.sh` publication route
from the parent repository to publish the selected characters.

## Elbow and hand joins

The human upper arm and forearm share the same circular projected elbow
section, including for matching sleeve allowances. The elbow backing and
its exposed outline travel with the lower arm; upper-arm fill covers the
interior. A short fold on the upper part replaces the old semicircular
joint crease. The hinge is a 2D part-art construction, not a new joint or
an IK solver. The nonhuman limb path is unchanged.

`chargen.hand` continues to use the existing `handgen` five-digit skeleton
and poses. It draws a wrist bridge whose start section is taken from
`arm_profile` and whose end section is cut from the projected palm hull.
The bridge and palm meet on their shared section without crosswise ink.
A glove adds its own cuff, and fingerless material changes follow the same
finger geometry. The crew family retains intentionally broad hands.

The grip attachment, held-item rest angle, skeletal lengths, open/closed
visibility channels and animation names are unchanged. The fingers remain
part of the hand artwork, not new independently animated runtime bones.
Extreme wrist rotation is still an overlap-based approximation; review
held-item and bent-arm poses when authoring new motions.

### Grasp alignment

In turned views the held-item angle rotates the hand about its grip.
The projected palm heel must not inherit that rotation as a rigid offset
from the wrist. `fit_grasp_palm` cuts the actual projected palm on a plane
perpendicular to the forearm, centers that section on the forearm axis,
and blends the transverse correction out by the original grip plane.
The forearm's terminal radius sets a minimum heel width, particularly
when the palm is edge-on. The same fit maps the proximal digit joints and
thumb web. The bridge begins on the original forearm section and ends on
this corrected heel section. No grip socket or animation binding moves.
The open-hand path is unchanged. This is a local fit in authored view art,
not a runtime skinning rule; extreme hand-bone rotations still use overlap.
