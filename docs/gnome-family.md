# Gnome family

The `gnome` family in `chargen/family.py` sets the compact adult proportions.
It uses the standard anatomical generator, humanoid rig, motion library and
part-based publication. All five directional views use the same geometry.

The three specs in `data/townsfolk` select independent body, face, hair, palette,
outfit and equipment choices:

- `gnome`: red felt cap, long beard, green shirt, embroidered mantle.
- `gnome_tinker`: blue cap, brass goggles, curly hair, vest, tool pouches.
- `gnome_forager`: green cap, flower sprigs, braid, skirt, mantle, herb pouches.

## Reusable controls

`Proportions.hand_length` scales hand length and the shared wrist-to-handtip
geometry; `hand` still controls width. `FaceStyle.ear_point`, `nose_style` and
`brow_color` select the pointed helix, rounded nose construction and pale-hair
brows without changing existing families' defaults. `face.freckles` controls
cheek freckle density. `hair.beard_length` selects the continuous extended
full-beard geometry (zero retains the original short beard). The extended
beard uses rounded cheek coverage and curved moustache lobes. The mouth and
visemes remain separate expression parts. `outfit.tunic_extension` controls
the tunic skirt length below the crotch in units of trunk length (default .32).

The gear functions in `_gnome_gear.py` are independent of character ID. Use
any compatible combination of the following `game.gear` entries:

- `gnome_cap`: felt cap with a shaped crown, rolled band and projected seams.
- `gnome_goggles`: paired brass lenses and strap, fitted to the cap.
- `gnome_flower`: symmetrical flower sprigs, fitted to the cap.
- `gnome_mantle`: short embroidered shoulder cape, colored with `outer_color`.
- `gnome_wide_belt`: broad leather belt and brass buckle.
- `gnome_tool_pouches` / `gnome_herb_pouches`: pouches and contents.

Cap decorations use the same cap surfaces as the cap itself. Gear is
projected in the body or head frame; no finished sprite is warped. The
symmetrical accessories intentionally do not need separate mirrored rigs.
The original catalog's peaceful behavior and provoked defensive combat kit
are preserved. No Rust code is needed. No level placements are included.

## Install and review

This overlay is cumulative for the 99ed5b185617 source snapshot. Extract it
at the parent repository root, run `python install-gnome-content.py`, and
regenerate with:

```
bash scripts/regen/sprites.sh --target gnome gnome_tinker gnome_forager
```

The installer supports the original v1 Gnome installation and a fresh snapshot.
It checks source anchors and catalog conflicts before writing shared files;
resolve conflicts rather than overwriting locally modified shared code.

The design sheet is a direct render from the authored SVG geometry. The
preview environment uses the supported CairoSVG fallback; use native resvg-py
for canonical generation. Inspect combat timing and in-engine playback.
