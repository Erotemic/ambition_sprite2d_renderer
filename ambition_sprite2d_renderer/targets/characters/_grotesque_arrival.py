"""The `transform` row of a grotesque stage: its arrival in this look.

A grotesque changes stage by gathering itself and showing what the new stage
has. The row reuses the stage's own poses, so its parts and rig agree with
every other row: the first part plays its hit recoil backwards from the peak
(the body pulling in out of the change), the rest plays its display move
(`unfurl`, `chime`, `call`, `rattle`, `bristle`, or `notice`).
"""

ROW = ('transform', 20, 70)
GATHER = .3


def arrival_source(i, n, display, display_n, hit_n):
    """The (row, frame, frames) of the look's own rows that frame `i` of an
    `n`-frame transform row draws."""
    t = i / max(1, n - 1)
    if t < GATHER:
        k = t / GATHER
        return 'hit', round((hit_n - 1) / 2 * (1 - k)), hit_n
    k = (t - GATHER) / (1 - GATHER)
    return display, round(k * (display_n - 1)), display_n
