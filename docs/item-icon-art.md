# Item and ability icon art

`targets/icons/_inventory_art.py` owns the small-format art for the legacy
review glyphs and old item props. `item_icons.py` owns the filename contracts
and dispatch. The drawings use the shared SVG rasterizer and transparent
sprite resize helpers. The inventory supplies its own slot backgrounds.

The `item_icons` target publishes the review set. The `item_props` target
publishes runtime item art, including the inventory-only `inventory_*.png`
files. The game's item catalog selects the UI picture independently of the
held-item art table. The latter's paths, dimensions, grips and aim policy do
not change. Do not change inventory slot IDs to change the artwork.

## Visual conventions

- Use a different silhouette for each action. The three dash styles share
  a robot pose but use different speed wakes; the two blink styles show
  distinct destinations. The stance icons show blade and attack direction.
- Use a bright resource symbol inside a cartridge for the health and mana
  cells. The lantern is a portable tin and glass lantern from the salt run.
- Use the existing portal gun, gun-sword, grapple and puppy-slug gun source
  geometry for their inventory views. Fit or rotate copies in UI space.
- Keep a transparent margin. Review the result at 64, 32 and 16 pixels.
- Quest-only rows are not equipment slots. Leave them blank in the items face.

The recent fireball, eye laser and lightning ability icons, the native
hook and puppy-slug gun artwork, and the polygon ponytail keep their painters.
The old review icons, old gauntlet/held-object art and polygon bomb/mine use
new drawings. A change to a ground-item sprite can change its apparent size
or silhouette; verify in game when tuning physical presentation.
