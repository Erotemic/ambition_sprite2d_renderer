"""Marks that more than one character wears. THE place for the shape of each."""
from .drawing import c


def gate_authority(p, x, y, r, colour, width=None, squeeze=1.0):
    """The mark of the Gate Authority: the gold triangle of its signs is a delta, and in it is a lambda with the bar of an alpha.
    ``r`` is from the middle to a corner. ``squeeze``: less than 1 when it is turned away."""
    w = width or r * .2; at = lambda a, b: c(x + a * r * squeeze, y + b * r)
    p.mark([at(0, -1), at(.87, .5), at(-.87, .5), at(0, -1), at(.87, .5)], colour, w); p.mark([at(-.36, .42), at(0, -.42), at(.36, .42)], colour, w * .8); p.mark([at(-.2, .16), at(.2, .16)], colour, w * .7)
