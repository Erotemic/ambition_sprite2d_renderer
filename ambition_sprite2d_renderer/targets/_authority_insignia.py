"""Gate Authority's proposed angular omega/lambda seal.

Normalized coordinates, +y downward. The outer omega is an angular arch
with two feet; a smaller lambda sits inside it. The negative space evokes
an open triangular gate. Keep these points independent of any drawing API
so uniforms, props and architecture can share one authored mark.
"""
from __future__ import annotations

# Closed filled contours, not a font glyph (no font dependency).
CONTOURS = (
    ((-1., .85), (-.77, .62), (0., -1.), (.77, .62), (1., .85),
     (.34, .85), (.48, .63), (0., -.53), (-.48, .63), (-.34, .85)),
    ((-.33, .60), (-.075, -.04), (-.13, -.17), (.075, -.17),
     (.47, .85), (.23, .85), (-.005, .23), (-.13, .60)),
)


def polygons(project):
    """Map the common contours into a drawing or physical surface's space."""
    return [[project(x, y) for x, y in contour] for contour in CONTOURS]
