"""Check the fracture geometry used by the reusable glass painter."""
from math import tau
import random

import pytest

from ambition_sprite2d_renderer.authoring.environmental_bursts import _clip, glass_cells
from ambition_sprite2d_renderer.authoring.fx_motion import polar


def _area(poly):
    return abs(sum(a[0]*b[1]-b[0]*a[1]
                   for a,b in zip(poly,poly[1:]+poly[:1])))*.5


@pytest.mark.parametrize('seed', [172, 19, 201, 875])
def test_fracture_preserves_pane_area_and_has_no_overlapping_fragments(seed):
    # Reconstruct the unbroken convex pane from the same seed.
    rng=random.Random(seed)
    pane=[polar((0.,0.),tau*(i+rng.uniform(-.18,.18))/15,20.,.89)
          for i in range(15)]
    cells=glass_cells(seed)
    assert len(cells)>10
    assert sum(_area(cell) for cell in cells)==pytest.approx(_area(pane),abs=1e-6)
    for i,cell in enumerate(cells):
        assert _area(cell)>0
        for other in cells[i+1:]:
            # Clip to the interior of the second fragment. Touching edges
            # have zero intersection area and are valid fracture seams.
            intersection=list(cell)
            for a,b in zip(other,other[1:]+other[:1]):
                normal=(b[1]-a[1],a[0]-b[0])
                intersection=_clip(intersection,normal,normal[0]*a[0]+normal[1]*a[1])
            assert _area(intersection)<1e-6
