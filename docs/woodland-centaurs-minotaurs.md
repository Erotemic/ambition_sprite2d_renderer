# Woodland centaurs and minotaurs

These are new character families, separate from Georg Canter. The character
catalog supplies peaceful patrol behavior and a provoked combat profile.

- `centaur` and `centaur_ranger` use the same horse and humanoid rig. The
  centaur has a bow, quiver, walk, gallop, aim, draw, release, close attack,
  hit and collapse poses. The bowstring connects to the solved grip and draw
  hand. The arrow projectile is a runtime asset; only the nocked arrow is
  drawn during preparation.
- `minotaur` and `minotaur_ash` use the same bovine humanoid rig. The head
  has separate horns. The legs have cloven hooves. The character lowers the
  head, braces, rushes and recovers. The current kit uses one Lunge action.

Appearance controls are immutable Python dataclasses. `render_variant` takes
one style and an output directory. Both families use the existing part recorder,
local bone paint, two-bone IK and gait helpers. Views have distinct front and
quarter geometry. The current turnaround reflects the side and quarter views;
separate opposite-facing equipment attachments are future work.

The content installer adds records and stops on partial or conflicting entries.
No Rust or level placement changes are necessary.

The centaur uses the existing arrow visual and a fixed body-relative muzzle
calibrated to the side release pose. The minotaur uses the existing lunge
mechanics. Playtest reach, cadence, neutral placement and provocation in game.
