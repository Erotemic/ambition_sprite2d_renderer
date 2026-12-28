"""Palette swaps: a character of the cast in other colours, for example for the second player who picks it.

A palette names only the main colours, such as ``coat="#7a2230"``. Each shade of a colour (``coat_sh``, ``coat_lt``) follows it: it
stays as much darker or lighter as it was. A palette may also name a shade itself. No drawing changes.
"""
from contextlib import contextmanager

from .._alice_v3.head import C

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


#: The swaps of the cast: character -> (prefixes of its colours, {name of the swap: palette}).
SWAPS = {
    "alice": ("", dict(rose=dict(coat="#a83a55", lapel="#f3b3b6", lining="#5c1c30", hair="#4a2338", knit="#2d4a6b", cuff="#c98a3a"), night=dict(coat="#2c2f45", lapel="#8d93b8", lining="#15172a", hair="#d8dcec", knit="#6d3fa0", boot="#3b3f63", boot_far="#33375a", gem="#ff9ad5"), meadow=dict(coat="#5a8a35", lapel="#d6e08a", lining="#2c4a1c", hair="#b5532a", knit="#e0a12a", boot="#6b4426", boot_far="#5e3b20"))),
    "bob": ("b_", dict(forest=dict(shirt="#3c6b3e", vest="#d9c07a", strap="#8a6a2a", cloth="#4c4a3a", zig="#3c6b3e", roll="#a8cf9a"), ember=dict(shirt="#8e2f2a", vest="#3a3540", cloth="#5a4a48", zig="#8e2f2a", roll="#e6a08a", lens="#ffcf5a"), arctic=dict(shirt="#4a7f9c", vest="#eef3f8", cloth="#566179", zig="#4a7f9c", roll="#bfe3f2", scarf="#f7fbff"))),
    "eve": ("e_", dict(sea=dict(cloak="#2f7f93", cloak_lt="#74c3cf", cloak_pk="#a5e3e2", cloak_cy="#f6d98a", tunic="#2b5a78", tunic_hem="#5b9ab8", cuff="#8ccbd6", cloth="#264a63", button="#74c3cf"), ember=dict(cloak="#a83f3a", cloak_lt="#e58258", cloak_pk="#f3ab74", cloak_cy="#ffe29a", tunic="#7a2f3c", tunic_hem="#b8555a", cuff="#e58f6f", cloth="#5a2733", button="#e58258"), moss=dict(cloak="#55803f", cloak_lt="#9cc06a", cloak_pk="#c6dc8f", cloak_cy="#8fd8c8", tunic="#4c6136", tunic_hem="#86a35c", cuff="#b4cf8a", cloth="#3f4f30", button="#9cc06a"))),
    "fia": ("f_", dict(crimson=dict(coat="#a8383c", lining="#5a1c22", band="#e8c25a", cloth="#33303a"), navy=dict(coat="#3f5688", lining="#22305a", band="#e8a23c", cloth="#3c3a44"), olive=dict(coat="#7f8a4a", lining="#454d28", band="#d0622e", cloth="#4a4036"))),
    "galwah": ("g_", dict(royal=dict(coat="#2f4384", trim="#a9b8ea", lining="#18234a", cloth="#c9b48a"), wine=dict(coat="#7a2438", trim="#e0a0a0", lining="#3c111c", cloth="#8f8a94"), ink=dict(coat="#34323e", trim="#c9a24a", lining="#191820", cloth="#6a5a80"))),
    "oiler": ("o_", dict(plum=dict(coat="#6a3a78", wrap="#f3dcef", apron="#3f3a52", trim="#4a3a62"), jade=dict(coat="#2c7a62", wrap="#e2f3df", apron="#6b5a2e", trim="#6b5a2e"), brick=dict(coat="#9c4030", wrap="#fbe7b8", apron="#3b3f52", trim="#4a3a34"))),
    "earl": ("ge_", dict(red=dict(blue="#8e1f2c", blue_lt="#d2545a", red="#2f56c0"), green=dict(blue="#2b5a3a", blue_lt="#64a878"), white=dict(blue="#c8cede", blue_lt="#f2f5fb", black="#3a3f58"))),
    "mallory": ("ml_", dict(crimson=dict(coat="#8a2436", lining="#3c0f1a", vest="#2f2f52", hair="#2f2330", brow="#1d151e", hair_lt="#574558"), ivory=dict(coat="#d9d3c4", lining="#6a6354", vest="#3f6b63", hair="#e0a040", brow="#7a4d18", cloth="#5a5148"), jade=dict(coat="#23594f", lining="#0f2c28", vest="#8a6a24", hair="#7a3a86", brow="#401c48"))),
    "chaos": ("mf_", dict(violet=dict(red="#5b2a96", hair="#a24be0", mass="#30104f", rim="#8a3ae0"), azure=dict(red="#1f55a0", hair="#2f9ae8", mass="#0f2f5a", rim="#2f7ae0"), venom=dict(red="#3c7a24", hair="#8ad13a", mass="#1f3f12", rim="#5cb82a"))),
}
