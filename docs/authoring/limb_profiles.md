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

## Review

Open Chargen Studio and select `body.limb_definition` in the parameter
sweep. Compare the front, three-quarter, and side views, and test a walk
and a crouch. Use the normal `scripts/regen/sprites.sh` publication route
from the parent repository to publish the selected characters.
