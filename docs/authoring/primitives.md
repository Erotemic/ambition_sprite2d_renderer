# Shared authoring primitives

Use `authoring.rig` for screen geometry, easing, scalar keys and limb
solves. Angles are clockwise degrees in an x-right, y-down frame.
Use `add` and `sub` for two points or vectors. Use `mul` to scale both
coordinates by one factor. Use `rotate_point` for degrees and
`rotate_radians` for radians. Both turn a point about the origin.
Use `direction_degrees(start, end)` to aim a part along a line.
Subtract the part's rest angle if its art points away from +X.
`two_bone_ik_points` returns the elbow or knee and the reachable tip.
The tip equals the target when it is within reach. Attach artwork to
the returned tip. Use `two_bone_knee` for a side-view
pose that keeps a separately authored ankle.
Supply a `pole` vector to select the side of a planar joint. The
`bend` value selects the side if the pole lies on the aim line.
Use `two_bone_ik_weighted_bend` for a view that scales the joint's
offset from the aim line. Supply the root-to-goal vector. The signed
bend weight moves the joint while the tip keeps its solved reach.
Use `two_bone_aim` when the second segment must point from the
solved joint to the original target. Supply a joint hint as a point
in the same frame as the root and target. Heavy Robot and the
Runge-Kutta Duo use this endpoint rule.
Use `two_bone_ik_spatial` to solve a limb in three dimensions before
projection. Supply the socket, goal, segment lengths, and pole vector.
The pole vector points toward the bend. Project the returned joint and
tip for the paint scopes. Hermit Crab, Mantis Shrimp, Kappa, and the
round cast use this solver for their arms and legs.
Use `authoring.rig.yaw_camera` to get the screen projection and depth
from the same view. Supply points in lateral, down, forward order.
Sort far to near by increasing depth. Set `depth_to_y` when the art
uses a view from above, as in Octopus and Sea Anemone. Use one set
of evaluated joints or paths for depth order and paint. Give each
limb track its anatomical name, independent of its paint order.
Use `frame_phase` to get the sample time for a loop or one-shot row.
Use `clamp(value)` for a value in the range zero to one. Use
`smoothstep` for a clamped cubic ease. Use
`smoothstep_between(start, end, value)` when the edges are in the
source range. Equal edges give a step at that value. For a raster array
with distinct edges, use `authoring.array_curves.smoothstep_between`.
Pass `min_length` to `unit` when a short vector needs a specific divisor.

Use `authoring.rig.sample_pose_keys` for a finite sequence of complete
poses. Each key gives an ordered `at` phase and the `ease` into the key.
The easing names are `linear`, `smooth`, cubic `in` and `out`,
quadratic `in_quad`, and quadratic ease-out `gather`.
Supply a blend function that controls fields such as foot contact and
weapon visibility. At a key after the first, that function still uses
the segment that ends at the key. Use a separate channel or track when a
part needs its own key times.

Use the same placement for art and for a joint on an equipment mount.
Publish the track and joint names in `BodyRigProduct.part_bindings`. Roo's
sword, watch and cord use these bindings. Use
`scripts/measure/measure_track_joints.py` from the game checkout to
compare the two products in the selected publication.

Use `authoring.scalar_tracks.Channel` for a scalar track in normalized
time and `Clip` to group channels, constants, and procedural functions.
A `hold` changes value at the destination key. A loop uses the first
key's interpolation to join the last key to the first. For motion IR
data, use `ClipDefinition.phase_at` for an editor time in seconds and
`ClipDefinition.frame_phase` for a published frame index. Use
`ClipDefinition.frame_phases` for a complete row, for example for a
strike axis or a bounds probe. Both use the clip's publication cadence.

Use `RigDocument.render_frame` to paint a native rig pose. Use
`RigDocument.frame_sample` to get the same phase and floor offset
before solving the pose for effects or sockets. For `frame.plant`
set to `each`, the rig measures the selected pose. For `row`, it
measures the full row and uses one offset. Use `standing_floor` to
get the shared idle measurement in base-frame units. Pass
`phase_at_frame=clip.frame_phase` to `frame_sample` or `render_frame`
for a Motion IR publication clip. Use the same clock for the selected
pose and the row probes.

Use `single` with a `.rig.json` file to preview one native rig frame.
Give the base clip and frame with `--animation` and `--frame-index`.
Repeat `--action SLOT=CLIP@PHASE` to sample each slot from its action
clip. Use `SLOT=PHASE` to sample the slot's channels from the base
clip at a different phase. Use phases from zero to one.

```bash
crawler_rig=ambition_sprite2d_renderer/targets/characters/rigged/searchlight_crawler/searchlight_crawler.rig.json
uv run ambition-sprite2d-renderer single "$crawler_rig" /tmp/crawler.png \
  --animation walk --frame-index 1 \
  --action aim=aim_scan@0.33 --action beam=beam_focus@0.8 --action iris=iris_close@0.65
```

Declare each slot and the channels it owns in `articulation_slots`.
A separate action clip must fit in its slot. Moon Steel uses
`--action scarf=0.75 --action sash=0.25` to sample its idle keys at
two times. Iron Lotus uses the `scarf` and `weapon` slots. In Python,
use `PoseComposer.render_frame` with `Articulation` values. Set
`retime_base=True` to use the selected slot's keys from the base clip.
Supply foot targets with `contacts` when an authoring tool solves
surface contact. The composer applies those targets after its slots.

Use `authoring.surface_gait.Gait` for a foot cycle. Set the stride,
stance fraction, and lift in the character or family. `foot_offset`
returns the horizontal displacement and the positive lift. Subtract the
lift from the ground y-coordinate for an upright character. Use
`swing="cosine"` for the wildlife swing with sine lift. The default uses
a cubic sweep and squared sine lift.

Use `authoring.surface_gait.sample_step` for a flat-floor step with
cubic sweep and sine lift. Pass the centre and half stride. Set the
stance fraction and pitch per unit of lift in the character or family.
For a surface gait, use the contact normal to set the foot angle.

Use `rigbuild.bird.Flight` for level flight with the shared SVG bird rig.
Set the pitch, stroke and tail values in the character builder. Use
`sample` for a wingbeat and `hold` for a pose at the flight height.
Apply the clip's body and root changes before `FlightFeet.tuck` or
`FlightFeet.place`. This keeps the foot targets in the changed body
frame. Use `tell_shiver` and `tell_wings` for the short wing motion in
the `notice` and `windup` rows. Use `eye_at` for discrete eye states.
Use `_bird_fx.bird_glyphs` for common bird effects. Supply the fill and
tip colors of each named feather. The returned glyphs include their
paint bounds. Add any other glyphs before you create the `Glyphs` object.

Use `targets.characters._leonine_art.leg` and `torso` for the lion body
shared by Manticore and Sphinx. Supply the hip, knee, ankle, and foot
positions from the evaluated pose. Each target supplies its own head,
wings, tail, and paint order.

Hydra and Wyvern use `targets.characters._dragon_family.DragonArt` to
paint the legs and scaled links and to publish their clips. Supply the
absolute link angles and lengths to `chain`. Keep each neck and jaw
on its own named track. Use the same wing wrist for the folded wing's
ground contact and the open wing's fan pivot.

Use `PartScene.visible_center_x` for a turnaround that uses the center
of the idle pose's visible pixels. Measure the side view and keep the
result for that target. The measurement paints the idle pose on a raster
input canvas, so the turnaround can still publish from its draw records.

Use `PartScene.spline_polygon` and `PartScene.spline_line` for closed
outlines and open strokes. Give the number of samples per segment with
`steps`. The scene samples the curve only when it paints the part raster.

Use `handgen.HandGeometry` when the hand and an attachment need the
same joints. Pass the geometry to `handgen.paint_hand`. Read its grip
in hand space, or read the projected joints from the drawing. Use
`layers` with the camera depth function for custom ordered paint. Use
`draw_hand` to solve and paint a hand when one view needs the joints.

Use `authoring.rig.lerp` for scalar interpolation. It accepts weights
outside zero to one. Use `lerp_clamped` to keep a scalar between its
endpoints. Use `lerp_point` for two screen coordinates and `lerp_tuple`
for other tuples.

Use `core.draw.rgba` for a Pillow color string. Use `hex_rgba` for six
hex digits with an optional hash. Use `with_alpha` to set the alpha
of an RGB or RGBA color.

Use `authoring.common_draw.lerp_color` for RGB or RGBA interpolation.
It rounds each channel to the nearest integer. Use
`lerp_color_clamped` to keep the weight between zero and one.
`mix_color` uses the weighted sum of the endpoints before it rounds.
Use it for palettes that use this order of operations. The choice
can change the rounded result at a half value. Pass matching channel
counts. Each function also interpolates the alpha when supplied.

Use `core.curves.bezier` for cubic samples. Use `authoring.common_draw`
for `Canvas`, `draw_curve`, `stroke_curve`, and `draw_star`. Use
`draw_curve` for a fill and `stroke_curve` for an open line. Pass
`samples` to set the number of intervals in each cubic segment. Use
`core.curves.bezier_segments` when the art groups each pair of
controls and its endpoint. Use `bezier_path` for a flat list. Both
include each shared endpoint once. For a contour that bends with a
material, apply its transform to the samples before fill or stroke.
Use `bezier_path(..., bernstein=True)` for artwork with the Bernstein
basis rounding. The shark family uses this option at its pixel edges.
Keep materials, shapes, and keyed values in the character or family.
Pass `oval_samples` to `Canvas` when the art needs a specific oval resolution.
Use `authoring.rig.ellipse_points` to get a perimeter in clockwise
order from the local right edge. The returned points do not repeat the
first point. Use `ellipse_arc_points` for an open stroke. Give the
start and end angles in radians and the number of intervals. It returns
both endpoints and follows the specified direction. Transform these
points in the part's frame before you paint them.
A `Canvas` transform changes the points before supersampling. The
stroke width stays in canvas units. Set `opacity` on `finish` to apply
a frame fade before downsampling.
For a tube with side strokes, pass each stroke's offset and width to
`Canvas.tube`.
Use `authoring.rig.tube_outline` for a closed polygon along a sampled
spine with one half width per point. Give the two sides as fractions
of each half width. Use `tapered_tube_outline` when the width changes
at a constant rate along the points.

Publish reusable furnishings as separate props. Give each movable object
its own source and place it with a room entity. The Wet Whistle piano uses
this placement.

Use `authoring.part_ink.shape` in a `PartScene` part for a cel-shaded
shape. It fills an outline, keeps the shade and light marks inside it,
and inks the edge last. Make the marks with `fill` and `stroke`. Give
`unit` to draw in the units of the figure. Use `soften` for a glow. The
Decomposing Specter and the Spectral Perturbation use these.

Use `core.curves.catmull_rom_path` for a spline through its knots. Set
`steps` for each segment. Set `closed=False` to keep the ends open.
Use `authoring.common_draw.OutlinedPen` for Pillow ellipses, outlined
polygons, or tapered limbs with round joints on an existing RGBA image.
Give the pen the raster scale and ink color. The pen composites a
translucent fill and outline together. Gallus's first draft selects
`replace_alpha=True` to keep its original pixels. Use `glow_ellipse`
with a positive `line` to blur a ring.

Use `authoring.common_draw.ContourPen` for sampled contours in a local
frame. It rounds the transformed points to raster pixels and uses
Pillow's native line endpoints. Use `local` for an origin and axis,
`transformed` for another point transform, or `tube` for a tapered
contour. Set `oval_samples` for the art's ellipse resolution. The pen
composites translucent strokes by default. Set `replace_alpha=True`
when the stroke sets the alpha of a source layer. Use `scale_alpha`
to scale ink opacity and `shade_rgb` to scale opaque RGB.
Use `scale_alpha_down` for art that rounds alpha down. Both methods
clamp the opacity factor to zero through one.
Use `multiply_alpha` for ink whose opacity can increase. It rounds
and clamps the result to the alpha byte range.

Use `core.draw.draw_outlined_text` for labels with an outline of one
raster pixel. It paints the outline in eight directions before the fill.

Use `draw_scaled_line`, `draw_scaled_polygon`, `draw_scaled_ellipse` and
`draw_scaled_circle` from `authoring.common_draw` when you have a draw object.
They round scaled coordinates and stroke widths to raster pixels. The ellipse
takes a center and two radii. The circle takes one radius. Use
`draw_scaled_ellipse_box` or `draw_scaled_rounded_rectangle` if you have
bounds. Omit the scale on lines, polygons and bounds if the coordinates
already use pixels. The draw object controls alpha composition.

Use `authoring.overlay_paint.OverlayPainter` for supersampled effect
shapes on an existing image. Give the painter the raster scale. It rounds
coordinates and widths to raster pixels and uses Pillow's native line
endpoints. Each shape, including its fill and outline, composites as one
layer. Generic action, generic world, and George Booul effects share
these operations. Use `scale_alpha` to fade their ink.

Put art that multiple forms share in their family module. For profiles
that share the western fittings, use `_western_mechanics.paint_part`
to reflect local paint. The Train Robber forms use `_train_robber_parts`
for the driver wheel, headlamp, and gripper. Give the headlamp and gauge
only the values they paint. Use `CRANK_THROW` for the rod attachment so
it follows the painted pin. Use `gripper_digits` for the finger frames
and their parent links. Each form sets its own pose and paint order.

Use `core.draw.paint_blurred_overlay` to paint glow strokes over one
another, then blur the layer and composite it. The callback takes a
draw object in raster coordinates. Pass the supersample scale if the
radius is in logical pixels. Use `blur_transparent_sprite` when you
already have the painted layer. The two functions premultiply color
by default. Set `premultiplied=False` only for a look that uses its
existing straight RGBA falloff. Use a mask blur when the effect changes
only coverage.

Cheaper still rendering uses the same art and poses as publication.
Use `targets.characters._art_cast_kit.ScaledFrame` to scale geometry
and stroke widths for a silhouette-based frame. Put its pivot on the
ground row to keep the ground height. Use `at` to place effects that
need published frame coordinates.

## Paint one frame

Run this from the renderer directory with Pillow available.

```python
from ambition_sprite2d_renderer.authoring.common_draw import Canvas
from ambition_sprite2d_renderer.authoring.rig import frame_phase, smooth_track

t = frame_phase(3, 8, loop=True)
x = smooth_track(t, [(0., 18.), (.5, 42.), (1., 18.)])
canvas = Canvas((64, 48))
canvas.disk((x, 24), 8, "#ca924b")
canvas.finish().save("/tmp/authoring-disk.png")
```

For a real character, call its frame function when you need an exact
row and sample. This uses neither the target registry nor a publication
store.

```python
from ambition_sprite2d_renderer.targets.characters import cactus_cat

row, count, _ = cactus_cat.ROWS[0]
cactus_cat.render_frame(row, 1, count).save("/tmp/cactus-cat-pose.png")
```

Horse, Unicorn, and Kelpie accept `fire_phase` from zero to one on
`render_frame`. Keep the same row and frame index to hold the body
while you sample flicker or ignition. The fire uses the painted
body frames for its mounts and layer order.

Use `Target.render_canonical` for the default review still. A module that
uses `authoring.sheet_build` can use its normal render function. The
sheet builder paints only the canonical sample for this request.
Use `rigdoc.render_sheet_for_doc` for a single rig document. Pass
`parts=True` to publish its part products. Put gameplay body
measurements in a `body_metrics_fn` callback so still requests
can skip them.
Use `RigDocument.render_at(..., raster_input=True)` when a measurement
needs painted pixels during part recording. The recorder keeps the
probe separate from the published draws.
For a chargen target with idle as its first row, use
`chargen.sheets.write_idle_canonical`. It prepares one idle rig and
saves the same transparent still as the sheet builder's still request.
Fia supplies her clip authoring function and uses
`chargen.extras.using(head=...)` to supply the head from the target's
look. Use the same art scope for SVG, rig, and still preparation.
Townsfolk use their gear, grip, and frame padding from the resident recipe. These targets use
NumPy for hand geometry and resvg for SVG rasterization. Townsfolk
recipes also use PyYAML.

Use `chargen.rig.build_rigs(rows=...)` when the product uses the
sheet's clip views. For a product with its own views, pass
`clips_by_view` with the clip names for each required view. Alice v2
uses the same portrait pose list to select the rigs and draw the images.

Use `draw_views(..., keep_cells=True)` when a selected view must fit in
an existing sheet cell. Use `view_document` to bind the parts to the
rest skeleton. Fia uses these two steps to add art from the previous
form to a rig that supplies the pose.

## Preview a target pose

Open a Fia form or Alice v2 in Chargen Studio. In **Pose**, load the
target clips and select a row. Studio uses the target's sheet renderer
with the current editable spec. **Spec only** uses the chargen library.
The Spec views, Expressions, and Sweep tabs use the spec.

For one frame, post `spec`, `source`, `clip`, and a zero-based `index`
to `/api/pose`. Use the example's path under `data/` as `source`. The
image keeps the native sheet frame coordinates. Omit `index` to get a
strip of cropped frames. Edit an art source and request the frame again.
Reopen the example to load edits to its spec on disk.

Use a `PosePreview` on a registered target to expose another editable
source. Put the example in `data/characters/<module>/`. Supply its
sheet rows and prepare the clips and views that the
selected row uses. Add other source files that the row uses to
`extra_inputs`. Fia adds the previous form's spec and overlay for a
transformation. Use the same body and attachment geometry in both forms.

Keep a standalone cast member's round recipe in
`targets/characters/_round_looks/<module>.py`. Import its palette and
art from the target module. Use `round_preview` for the target's
`__getattr__`. A request for `ROUND` loads the recipe. A side-view
render can use the target without loading the round renderer.

In a family factory, use a `build_round` function to share the
palette and the side art. Import the round renderer in that function.
Pass the functions to `RoundLooks`, keyed by target. Use
`ROUNDS[target]` to build and cache one recipe. If the family has a
default `ROUND`, pass its target name and `looks=ROUNDS` to
`round_preview`. Use `_round_cast.OwnFrames` when a view uses a
complete frame from an authored row.

Use `Person.render_frame(..., native=True)` for the full paint canvas.
The default gives the sheet resolution. Use the same option with
`Person.paint_pose` when you already have an evaluated side pose.
For `OwnFrames`, use `_round_cast.authored_frame` to paint the first
frame of a row at the round canvas scale. Set `sample_sheet=True` for
a view that uses the sheet sampling.

Run the round preview with the character module name and a PNG path.

```sh
python -m ambition_sprite2d_renderer.targets.characters._round_cast anne_druid /tmp/anne-druid-round.png
```

## Keep an alternate look

Use `CANONICAL_LOOKS` in a target module to name its review looks. Pass
`look` to its `render_canonical` hook or set `source.look` in the
maintained lineage recipe. Select the authored art inside the target.
The hook uses the same rig and frame coordinates as the default look.
Use a distinct filename for each still. Keep the reference commit in
the recipe as provenance.

Both Marshal Gallus looks use `targets.characters._marshal_gallus_pose`.
Keep common motion and limb dimensions there. Set the shoulder and
neck positions in each look. Keep costume, lighting poses, appearance
channels, and death poses with the looks that use them.
The looks share the revolver and flash painters. Use the hand and
holster frames for the two mounts of the same equipment track.

## Draw a figure from traced pieces

`targets/characters/peyote_lean.py` is an example of a paper doll. Its
pieces are named groups of flat paths in one SVG, at the coordinates of
the character sheet. Use this method when the sheet is flat colour and
ink, because the art then keeps the shapes of the sheet.
Put a pose of the motion library on the figure's own joint lengths, and
show the joints with one camera, so that a limb and its cloth stay
together. Bend cloth as paths, not as pixels, and keep the bends to a
grid, so that frames share part pictures.

## Place reusable parts

Use `authoring.part_scene.PartScene` for a procedural part scene.
Set a stable name for each track. Paint the local artwork in its part
scope. Pass the visible placement separately from the paint pivot.
Give a part a cache key only when that key identifies all its paint
inputs. The order of the part scopes sets the paint order.

The Train Robber and Mechanical Bull share the profile reflection,
bevel, rivet, and beam painters in `targets.characters._western_mechanics`.
Use `paint_part` there to paint a named part for one facing.
The Mechanical Bull keeps its chassis, leg, and head artwork in
`targets.characters._mechanical_bull_parts`. Pass `parent` to
`PartScene.part` when the evaluated placement has a mount. Gargoyle
and Giant Spider pass the joint positions from their poses and record
the proximal part as the parent. The parent can paint after its child.

```python
from types import SimpleNamespace
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.authoring.rig import two_bone_ik_points

settings = SimpleNamespace(TARGET_NAME="arm-demo", FRAME_SIZE=(64, 64), GROUND=60.)
scene = PartScene(settings)
elbow, hand = two_bone_ik_points((21., 16.), (40., 37.), 14., 12.)
with scene.part("forearm", elbow):
    scene.line([elbow, hand], "#746249", 6.)
with scene.part("hand", hand, key=("hand", "#ca924b"), parent="forearm"):
    scene.disk(hand, 4., "#ca924b")
scene.finish().save("/tmp/authoring-arm.png")
```

For independently keyed channels that bind to an SVG rig, use the
[motion IR workflow](motion_ir_v1.md). For procedural motion, sample
the body pose and the action or expression values. Use `bind` to give
a parent track its evaluated position and angle. Use `attach` for a
child that moves in that frame. Paint scale applies to the raster only.
Both calls return the placement in scene coordinates. A model-space
painter such as `ImpScene` applies the body transform after it solves
these attachments. Karasu-tengu and Daitengu use it for the hand grip.

```python
scene.bind("wrist", hand, degrees=20.)
scene.attach("card", "wrist", offset=(4., -2.), degrees=-12.)
with scene.part("card"):
    scene.poly([(-3., -5.), (3., -5.), (3., 5.), (-3., 5.)], "#fff3d8")
with scene.part("wrist"):
    scene.disk((0., 0.), 4., "#ca924b")
```

The card paints behind the wrist because its part scope comes first.
When IK gives a child its world position, pass `at`, `degrees`, and
`parent` to `part`. Use `bind` before you attach more parts to that
child. Publication reads the parent names from the paint record.
Keep the track name when its mount changes. Use an explicit placement
for each pose, also when the part rests in world space. Use `bind` for
a world placement in `PartScene`. Use `MountedStamp` with a
`PartPlacement` that has no parent in a `Person` painter.
Paint the parent in each frame that attaches the child to it.

Use `Channel.sample` for an action that uses its own phase. Tilda
samples the pour channel for the arm and the kettle. An equipment
phase can change the kettle and steam with the arm held in the same
pose. The nozzle offset uses the kettle frame.

After paint, use the named fields of `SceneDraw` for each entry in
`scene.ops`. These placements use supersampled canvas pixels. Use
`align_ground` to move the whole pose to a floor edge. It keeps each
attachment and returns the new top in frame pixels. When you reshape a
raster, keep its track and parent. If an effect releases separate
fragments, give them their own track names and clear their bindings.

Build a `part_hierarchy.PartPlacement` from an evaluated joint. Use
`attach` for each child and `point` for a world point at a local offset.
If the painter uses `draw.part` as the pirate family does, open a
local paint scope with `with placement.scope(draw)`. Read the same
position and angle for placement checks such as the floor support
calculation.

The pirate painter records the arm, hand, and held item at their paint
scopes. A cutlass can turn in the grip while its glint follows its tip.
Roo's floor check uses the same grip and boot angle as the painter.

In a side-view `Person` painter, use `ctx.near_grip` or `ctx.far_grip`
to mount a part. Return a `MountedStamp` with the art and the evaluated
placement. Use the shared arm hierarchy if the clip needs in-between
arm motion. Pass `scale_x` to `Kit.place` to change the length of art
along its local x-axis. The scale changes the raster. Evaluate the
child position from the same length.

Use `paint_stamps` to paint the same layers in a different canvas.
Pass `offset` to move the placements to that canvas. The round
preview uses this for layers such as Anne's cloak and staff.

Use `Kit.composite_piece` for raster layers that always move together.
Give each layer an offset from the common pivot. Use one cache key
that identifies the art and offsets. The dressed arm uses it for
its sleeve segments. Leib-Knives uses it for his slash and its letters.

Marie Curry's `render_pose("toss", index, count, ladle_phase=phase)`
paints one frame. Change `ladle_phase` to adjust the ladle with the
arm held in the selected body pose. Omit it to use the clip phase.

Anne Druid's staff uses one track at the torso, in the hand, or on
the floor. In-betweens use the mount when both poses use the same
parent. Between different mounts, the track moves in world space
in one draw. The staff's local paint pivot stays at its foot.

Use `Person.side_grip_at` to get the hand frame at a release pose.
Call `PartPlacement.release` on the held placement with the sampled
world displacement from launch. Use the returned placement for the
part and attach its effects to it. Anne's Voyager record and Marie's
toss use the same launch method. Anne's
`render_pose("voyager_cast", index, count, record_phase=phase)`
can advance the record and its wake with the body pose held fixed.

Pass `resample_local=True` to `shape_rig.place` for rigid local art
that must use one atlas raster at all positions and angles. This
includes the straight pose with zero rotation.

Pass `part_rows` to `publish_rig_flipbook` to publish only the rows
that need parts. Both Marshal Gallus looks select `quickdraw`. The
arm, holsters, and revolver use cached local rasters. Other parts of
the body use their drawn layers. The other rows use the baked sheet.
Mary-O's Cosmic form passes `require_parts=True` because the runtime
reads named body tracks. Its full-figure transitions stay baked.

Cactus Cat binds its tail to the torso. Each section supplies the socket
for the next section. `render_pose` accepts a `tail_phase` in cycles to
sample the tail swing at a separate time from the body.
The leg solver gives the painter world positions for the upper leg,
lower leg, and paw. The ears use local sockets on the head.

Snake Eyes uses `attach` for the hat, jaw, and scarf tails. The paint
scopes record the chain from the tail to the cuff and both dice.
`render_pose` accepts `scarf_phase` and `rattle_phase` in cycles.
The scarf angle and dice movement can use separate times.

Sea Serpent and Siren give each limb segment its parent at the paint
scope. Use the angle returned by the limb painter for parts on the same
segment, such as Siren's forearm fin. Sea Serpent's `pose` accepts
`flame_phase` in cycles to sample flame artwork. Siren's `pose` accepts
`tail_phase` in cycles to sample its tail wave. These parameters leave
the body phase fixed.

Hermit Crab solves each arm once per view. Depth order and paint use
the same joints. The staff takes its offset from the claw's local frame.
Its art sets the separate tilt of the staff.

Loan Shark uses the grip frame to place the ledger. The page sets the
pencil tip and guides the far hand. Set `ledger_phase` on `render_frame`
to sample the ledger action from zero to one during any body pose.
Sunk Cost uses the chest handle as the pivot and the end of the chain.
Set `chest_tilt_phase` on `render_frame` to sample the selected row's
chest angle at a separate time. The chest body sets the floor limit and
the grip sets the chain reach.

The round cast's `Round.pose()` supplies body-space sockets and the
solved `arms` and `legs`. Use each limb's `root`, `joint`, and `tip` for
its artwork and equipment. A `Prop` or `Pinned` point can be a function
of this pose. The club uses the reachable wrist. A tool that needs the
authored wrist goal can read `hand_goals`.

The Train Robber's robot uses a local scarf angle from its pose. The
head supplies the scarf socket in both facings. Its gripper supplies
digit placements to the robot painter and to the transformation. Each
consumer sets the bend of the first tip.

Use `rig_track_parents` to read the stable sprite hierarchy from rig
documents. Include each visible form and view. Give the two textures
of a part the same track name when a form change selects which one
to show. Use distinct SVG element IDs for the two drawings.

Use `build_sheet(parts=True, geometry_tracks=...)` to keep the points
and bounds of named parts when recording joins their artwork. Supply
the track names that a geometry reader needs. The full part table
includes this geometry for the canonical facing.

Use `build_sheet(parts=True, pose_tracks=...)` when a track follows a
continuous pose through a raster change. A tween keeps the source
raster until the next key. The pose track keeps its name when
recording joins its artwork at the same pivot and angle. Use
`track_parents` when the motion is relative to another track.

Use `FacingRows` for two views that share a clip clock. Pass the plan
to `resolve_tween_rows` to apply the source row policy to both views.
A supplied `tween_rows` list selects exact row names and uses linear
interpolation. Pass a map from the row names to tween modes when the
pose uses a different curve. `TWEEN_SMOOTH_POSE` applies cubic easing
to position, angle, and scale. Opacity and tint use linear time. Pass
the same map to `build_sheet` and `publish_rig_flipbook`. The
alternate rig supplies its own artwork.

Use `authoring.secondary_motion.lagged_rotation_track` to derive a
bounded local angle from existing pose channels. Fia uses it for coat
panels and hems. Paul's rig builder adds the correction only to the
authored cape keys during slash recovery. The part table gets both
cape links from the rig's bone ownership.

Before adding an operation, check these shared modules and the character's
family. To review duplicate helper definitions, run
`python -m ambition_sprite2d_renderer.devtools.authoring_duplicates`.
The report groups syntax matches. Compare coordinate conventions, key
timing, alpha behavior, and sampling before migrating a group. Run it
with `--check` to reject copies of the scalar `lerp` implementation.
