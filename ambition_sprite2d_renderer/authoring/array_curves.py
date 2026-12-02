"""Authoring curves for NumPy raster arrays."""

import numpy as np


def smoothstep_between(start: float, end: float, values: np.ndarray | float) -> np.ndarray | np.floating:
    """Apply a cubic ease between two different edges."""
    phase = np.clip((values - start) / (end - start), 0.0, 1.0)
    return phase * phase * (3.0 - 2.0 * phase)
