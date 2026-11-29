# Gnome family

The `gnome` family in `chargen/family.py` sets the body proportions. It uses
standard chargen geometry, the humanoid rig, and the motion library. The
three specs in `data/townsfolk` set the appearance of each gnome.

- `gnome`: red cap, broad body, long beard.
- `gnome_tinker`: blue cap, short hair, vest.
- `gnome_forager`: green cap, braid, short coat.

Change the body, face, hair, palette, and outfit values in each spec to make
additional appearances. `hair.beard_length` adds length to `full_beard`.
Zero uses the original short beard. The `gnome_cap` gear uses the outfit's
hat color and the head geometry. The cap is attached to the head bone in
each view. The cap is optional. Body height is in cm, without the cap.

The `game.rows` list selects clips. It includes walking, running, jumping,
turns, dialogue, combat, and reactions. The optional `game.action_set`,
`game.traits`, and `game.jump` fields set actor sidecar values. The character
catalog sets the action timing, size, health, and controller profile.
Gnomes have a defensive strike but do not have an enemy tag. Placement sets
their encounter role. No level placements are included.

Publish with `scripts/regen/sprites.sh --target gnome gnome_tinker gnome_forager`
from the parent repository. Review the part-based output and check movement
and combat in the game. Use the native SVG rasterizer for final publication.
