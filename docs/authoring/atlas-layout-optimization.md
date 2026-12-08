# Offline atlas layout optimization

## Policy

Normal asset publication uses the fast, deterministic shelf packer. Do not run
additional search trials in the default publication or game startup path.
A release may spend more compute to reduce allocated texture area. The
runtime image format, frame offsets, gutters, and locality groups stay the same.
Do not rotate the rasters. Do not increase the texture dimension limit.

`authoring/rectangle_layout.py` places rectangles without image processing.
The existing near-square shelf algorithm remains the default.
`authoring/layout_search.py` adds optional rectangular page shapes and packing
along the other axis. It accepts a new layout only if allocated cropped texels
and page count do not increase and at least one decreases. It keeps the
previous layout on ties. This is a bounded shelf portfolio, not a proof of
optimal packing.

The layout key includes the ordered padded rectangle dimensions, the page cap,
and the algorithm source digest. It does not include raster pixels. A recolor
can therefore reuse a layout if trimming and raster deduplication produce the
same rectangle problem. A new size, cap, or changed algorithm can require a new
checkpoint. Checkpoints are atomic. Keep one writer per cache directory.

## Explicit workflow

From the renderer directory, use the renderer Python environment. Set `SHEETS`
to an existing directory of published `*_spritesheet.yaml` manifests and their
PNG pages. Use a separate staging directory, not a selected immutable bundle
or a runtime asset directory.

```bash
SHEETS=/path/to/published/sheets
STAGE="$HOME/.cache/ambition/atlas-experiment"
CACHE="$STAGE/layouts"

# Record the rectangle problems and fast layouts. No extra search trials.
python -m ambition_sprite2d_renderer.authoring.ultrapack \
    --from-rendered "$SHEETS" --out "$STAGE/pages" \
    --state "$STAGE/state.json" --layout-cache "$CACHE" \
    --page-size 2048 --layout-trials 0

# Improve selected layouts offline. This does not decode or encode any images.
python -m ambition_sprite2d_renderer.authoring.layout_search \
    --cache-dir "$CACHE" --trials 32 --max-pools 4

# Build staged atlas pages using the best stored layouts, without more trials.
python -m ambition_sprite2d_renderer.authoring.ultrapack \
    --from-rendered "$SHEETS" --out "$STAGE/pages" \
    --state "$STAGE/state.json" --layout-cache "$CACHE" \
    --page-size 2048 --layout-trials 0
```

Use the same quality tier, minimum frame size, page size, and pack plan in the
first and last commands. Add `--pack-plan` and `--runtime-only` to both commands
to reproduce the selected runtime groups. Use the `--scale` and
`--min-frame-px` settings for each reduced tier. The optional `--layout-trials`
argument on the ultrapack command can also run the search directly.

The trial count is a total budget per pool, not the number of additional
trials or a wall-clock timeout. Increasing it resumes the stored search.
A smaller budget does not discard a better result. The schedule is finite.
The geometry-only command orders eligible pools by their remaining absolute
texel lower-bound gap, not by fill percentage. It stops when the budget,
finite schedule, or area and page-count lower bounds are reached.

Each report includes baseline and current allocated texels, raw RGBA savings,
page counts, padded area, trial counts, cache status, and elapsed seconds.
RGBA savings are not a measurement of PNG size, GPU allocation, loading time,
or resident memory. Check those on the target hardware before changing release
policy. `UltraPack.fill_fraction()` reports the unique stored rectangle area
divided by actual cropped page area. Gutters are excluded from that numerator.

## Scope and follow-up

The first consumer of the optional search is the shared atlas staging command.
`pack_frames` also accepts a `LayoutSearch` for other tools. The ordinary
publisher and individual sheet/part authoring paths still use fast packing.
The explicit shared-atlas path performs a full repack from existing rendered
sheets and does not use the default incremental state. It does not select or
publish a new immutable library generation. The independent search command
operates on the seeded geometry alone.

Before integrating a release profile, measure full production rectangle
pools, compare baseline and candidate page dimensions and memory residency,
and verify release bundle identity includes the selected layout. Prefer a
bounded search with cached results over a compulsory slow regeneration.
Consider stronger skyline or MaxRects strategies only where their measured
marginal benefit warrants the cost. Sparse raster reuse and locality-aware
packing are separate opportunities. They need their own runtime cost evidence.
