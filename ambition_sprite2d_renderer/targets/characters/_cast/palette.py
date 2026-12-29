"""Palette swaps: a character of the cast in other colours, for example for the second player who picks it.

A palette names only the main colours, such as ``coat="#7a2230"``. Each shade of a colour (``coat_sh``, ``coat_lt``) follows it: it
stays as much darker or lighter as it was. A palette may also name a shade itself. No drawing changes.
"""
from contextlib import contextmanager

C: dict[str, str] = {}


def register(**colours):
    """Use None for a flat detail. It takes its base colour unless a swap specifies the detail."""
    for name, colour in colours.items():
        C[name] = colours[name.rsplit("_", 1)[0]] if colour is None else colour


rgb = lambda h: tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def follow(old, shade, new):
    """The shade of ``new`` that is to it what ``shade`` is to ``old``."""
    out = []
    for a, b, n in zip(rgb(old), rgb(shade), rgb(new)):
        out.append(n * b / max(a, 1) if b <= a else 255 - (255 - n) * (255 - b) / max(255 - a, 1))
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in out)


def colours(prefix, palette):
    """All the colours that ``palette`` changes, with the names of the colour table. ``prefix`` is the one of the character ("e_")."""
    main = {prefix + k: v for k, v in palette.items()}; unknown = sorted(set(main) - set(C))
    if unknown: raise ValueError(f"no such colours: {unknown}")
    out = {}
    for name, new in main.items():
        out.update({k: follow(C[name], v, new) for k, v in C.items() if k.startswith(name + "_") and not any(k.startswith(o + "_") or k == o for o in main if len(o) > len(name))})
    return out | main


@contextmanager
def worn(changed):
    """While it is open, the pen draws with ``changed`` (from ``colours``)."""
    old = {k: C[k] for k in changed}; C.update(changed)
    try: yield
    finally: C.update(old)
