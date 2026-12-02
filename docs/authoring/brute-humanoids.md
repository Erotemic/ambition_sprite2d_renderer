# Brute humanoid family

`targets/characters/_brute_humanoid.py` owns the shared body, face, outfit and
attachment authoring. `_brute_forms.py` owns optional head, mantle, kilt,
foot and stone-club artwork. `_brute_presets.py` owns species and individual values.
`oni_gatekeeper.py` preserves the original target; `brute_humanoids.py`
registers the other named presets. No new game schema or faction is required.

Use `dataclasses.replace` to derive an individual. For example, a tall blue
oni with a long right temple horn and a shortened left horn:

```python
from dataclasses import replace
from pathlib import Path
from ambition_sprite2d_renderer.targets.characters._brute_humanoid import BruteArt, Horn
from ambition_sprite2d_renderer.targets.characters._brute_presets import ONI, BLUE

individual = replace(
    ONI, name='oni_custom', display='Blue Guard', skin=BLUE,
    body=replace(ONI.body, leg_length=1.12, width=1.08),
    face=replace(ONI.face,
        right_horn=Horn(length=1.2, placement='temple'),
        left_horn=Horn(length=.35, placement='temple')),
)
art = BruteArt(individual)
art.render_frame('turnaround', 2, 5).save('oni_custom_front.png')
art.render(Path('review/oni_custom'))
```

`sample_appearance(base, seed, name=..., display=...)` produces deterministic
bounded variation while preserving eye count, horn topology, species and
equipment. To introduce a new topology, use the explicit `Face` fields:
`left_horn`, `right_horn`, `center_horn`; `None` means the horn is absent.
These refer to the creature's anatomical sides, not screen-left/right.
Materials specify near, far and shadow colors so fingers, face and torso agree.

For a permanent registered target, add the named spec to `PRESETS`. Use the
normal parent repo publication command:

```sh
./scripts/regen/sprites.sh --target oni_custom
```

The actual pose landmarks, local contours and fixed-length IK chains are
scaled before publication. The family uses the existing woodland scene, gait,
handgen contact solver and parent-relative part hierarchy; per-individual
raster caches are released with the preview object. The plain club, kanabo and lashed stone club
use the same handle radius, grip and heavy club action preset. Unarmed
individuals use the existing striker swipe preset. Allegiance and collision
balancing belong to game placement and runtime policy, not the appearance.

Review new appearances in all five turnaround views and both locomotion and
attack facings. Validation bounds limit supported scalar values, but arbitrary
combinations and seeds still need visual and publication checks. This is an
authoring-time generator, not runtime character creation or a new species
simulation.

## Distinct anatomy and equipment stances

Body `torso_form` selects a barrel-shaped, arched or massive silhouette; `stance_width`
changes foot goals before the fixed-length IK solve. `Face.skull` selects a
broad, domed, long-jawed, giant or craggy head, independently of eye count. `nose_form`,
`ear_form`, `eye_scale` and `surface` control additional features. Outfit
`torso_cover` and `waist_style` select the construction of the garment rather
than recoloring the oni's hide and sash. These fields compose independently
of species; no rendering branch dispatches on a species name.

`BruteSpec.carry` selects `raised`, `shoulder`, `low`, `ready` or `trailing`; it is
independent of `equipment` and the anatomical `weapon_hand`. Windup starts
at the selected carry pose and recovery returns to it. The existing melee
preset and active interval remain unchanged. The separate club raster is
attached to the handgen contact through the existing part hierarchy. This
is still authoring-time equipment, not an inventory or a runtime equip
operation. A future held-item implementation can consume this grip placement
contract without having to extract the item from the character artwork.

For example, an unarmed-looking posture can be selected independently from
clothing, or a left-handed low-carried club can be specified as:

```python
from dataclasses import replace
from ambition_sprite2d_renderer.targets.characters._brute_presets import OGRE

individual = replace(OGRE, name='ogre_left', display='Left-handed Ogre',
                     carry='low', weapon_hand='left')
```


## Archetype variation

`ARCHETYPES` groups curated profiles into coherent species envelopes. These
are not new renderer subclasses: the renderer dispatches on the individual
form fields, not a species string. A profile chooses the head, body, gait,
clothing, and carry stance together; sampling then varies continuous
proportions within bounds. An archetype's profiles may include armed and
unarmed examples. Select a particular profile or override its equipment for
a particular role, rather than assuming random appearance decides allegiance.

- `cyclops`: a massive one-eyed giant with fur mantle, patched kilt,
  wraps and stone club; highland giant (broader, shouldered carry); shepherd
  (rangier, unarmed, draped tunic).
- `troll`: craggy bridge troll with a raised back, thick forearms and long
  fingers; cave troll (stockier, trailing cudgel); bog troll (lankier).
- `oni`: the three existing horned profiles, including the original red oni.
- `orc`: compact fighter, stockier veteran and slender unarmed civilian.
- `ogre`: the existing barrel-bodied ogre profile.

New fields separate upper arm length and bulk from forearm length and bulk,
with independent finger phalange lengths, thigh and calf bulk, and foot
shape. `Motion` controls the shared `Gait` stride, lift and stance fraction,
body bob and unarmed arm swing/hang, as well as foreground-arm occlusion.
`strike_angles` and `strike_lift` let an armed profile adapt its follow-through
for long arms and short legs without changing the melee timing or grip.
The eye layout is independent of `Face.skull`. The fur mantle and patched
kilt are independent outfit forms; stone-headed clubs use the same grip
socket as the wooden club. `kanabo` remains the legacy equipment track name
for compatibility, even for plain or stone clubs.

```python
from dataclasses import replace
from pathlib import Path
from ambition_sprite2d_renderer.targets.characters._brute_humanoid import BruteArt
from ambition_sprite2d_renderer.targets.characters._brute_presets import sample_archetype

individual = sample_archetype('troll', seed=42, name='troll_guard',
                              display='Bridge Guard', profile='troll_cave')
individual = replace(individual, equipment='stone_club', carry='low',
                     weapon_hand='left')
art = BruteArt(individual)
art.render_frame('turnaround', 3, 5).save('troll_guard.png')
art.render(Path('review/troll_guard'))
```

The additional archetype examples are available for sampling and manual
publication. Only the seven existing `PRESETS` are registered by default;
append a named individual to `PRESETS` for ordinary `sprites.sh --target`
publication. This keeps the default target inventory from expanding with
unselected examples.

## Coexistence with the standalone species

Snapshot `0d59e3965472` contains the original `cyclops.py` and `troll.py`
implementations, introduced by renderer commit `bb5c056`. Their art, target
IDs, independent eye/jaw tracks, specialized animations and regression tests
remain untouched. The generated family alternatives publish as
`cyclops_brute` and `troll_brute` instead. Both belong to the same species
archetypes as before; `cyclops` and `troll` are still the archetype keys.
Use `profile='cyclops_brute'` or `profile='troll_brute'` to select the base
family alternative. The other profile names are unchanged.

These alternatives were authored from descriptions, not by migrating the
original standalone geometry. They are not pixel-parity replacements for
those actors. The original implementations are now available as exact
references for a future extraction of reusable species-specific forms.
Preserve their animation contracts and validate their original views when
extracting those forms. Runtime equipment swapping remains out of scope.

Publish the generated family with:

```sh
./scripts/regen/sprites.sh --target oni_gatekeeper oni_blue oni_green ogre cyclops_brute troll_brute orc
```

The existing `cyclops` and `troll` publication commands still select the
original dedicated targets.

## Anatomical polish

`Body.limb_form` selects the original smooth woodland contour, a sculpted
organic muscle profile, or a craggy profile with elbow and shoulder calluses.
The latter two share the same upper-arm, forearm, thigh and calf paint
function and fixed-length endpoints. They keep the ordinary handgen grip
and limb hierarchy. `Motion.relaxed_curl` changes only the unarmed hand
pose; a contact-solved weapon grip is unaffected. `Face.brow_style` selects
the skin fold or dark hairy brow on the giant and craggy head forms.
`Outfit.pendant` is independent of the mantle and waistcloth.

The default family cyclops and bridge troll now use palettes and costume
features taken from the standalone source designs. The new muscle contours
are adapted from the standalone trolls' authored surface treatment, not
new animation rigs. The original standalones are still unmodified, with
their own separately articulated faces, sitting and slam animations.
