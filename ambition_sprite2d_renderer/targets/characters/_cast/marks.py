"""Marks that more than one character wears, drawn with the pen of the cast."""
from ....gate_administration_mark import Mark, mark_points
from .drawing import c


def gate_administration(p, x, y, r, colour, squeeze=1.0, mark=Mark()):
    for q in mark_points((x, y), r, mark, squeeze): p.shape([c(*k) for k in q], colour, line=False)
