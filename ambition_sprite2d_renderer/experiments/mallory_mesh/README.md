# Mallory mesh authoring experiment

This is an opt-in, code-authored art prototype, not an installed game actor.
It preserves the connected head geometry, graphic facial strokes, angular
hair, bold joined outline and Gate Authority coat developed during the art
study. It does not change existing chargen, Mallory, registered sprite targets,
or asset publication. No earlier experimental overlays are required.

From the character-authoring submodule, in its usual Python environment:

```sh
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory --mode full --angles 0 45 90 135 180 -45 --size 1000
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory-head --mode head --size 600
python -m ambition_sprite2d_renderer.experiments.mallory_mesh /tmp/mallory-delight --mode bust --mood delight --angles 45 --size 850
python -m pytest -q tests/test_experimental_mesh_geometry.py
```

The normal renderer's NumPy and Pillow dependencies suffice. No SciPy, new
asset dependency, or external image generator is needed. PNG previews are
written only to the explicitly selected output directory.

## Source layout

- `geometry.py`: closed mesh subdivision, orthographic depth rasterization,
  contour triangulation, geometric primitives, and binary joined outlines.
- `head.py`: the authored head cage and angular hair base. The nose belongs
  to the connected surface rather than a separate relief layer.
- `mallory.py`: head/hair/accessories, surface-attached facial stroke paths,
  uniform geometry and material painting. The glasses are actual 3D rims;
  the facial strokes have view-independent output-space width. Filled eye
  apertures and irises continue to foreshorten with the surface.
- `__main__.py`: explicit preview-only entry point.

The gold emblem is projected directly from
`targets/_authority_insignia.py::CONTOURS`. The medallion and dossier share
this existing design, rather than defining a parallel symbol. Triangulation
preserves its concave contours and negative space.

## Integration boundary

The full-body artwork is statically posed. There are no animation clips,
production anchors, wardrobe support, runtime parts, or registered actor
metadata yet. The dossier is a separate art mesh in the static scene, not
an inventory implementation. Keep it out of body parts when integrating a
held-item system. Do not replace the live Mallory with this preview or turn
these images into a flattened runtime flipbook. The next integration should
attach the new head to the existing articulated humanoid authoring contract,
then move the clothing and poses into that same contract. The experimental
rasterizer is for authoring, not the Rust runtime.

## Second art polish pass

The swept forelock and temple curls are closed, subdivided volumes with
separate material shading. The main crown remains a continuous cap fitted
to the skull; all hair is composited before the joined outline. The curved
tail, higher lens rims, bolder lashes and revised smile retain the same
head coordinate system and depth-tested, output-space facial ink.

The uniform now has layered lapel facings, a folded jabot, seated brass
buttons, a gently sloping coat hem, inner coat facings, shoulder rank bars,
and shaped boots with heel and forefoot soles. The medallion and dossier
still consume the existing shared GA contours without modifying them.

The regression tests additionally exercise the five closed hair volumes,
the actual authored glasses paths, and frame coverage in six full-body
views. This is not a proof of absence of mesh intersections or a visual
quality metric. The posed hands and long coat still need character acting,
more elegant tailoring and production rigging before publication.
