"""Magical's portal arch (WORLD-LAYERS MG-2): the portal arch's assembly
(``_portal_arch``) in pale starlit stone, gold stars set in alternate
voussoirs and in its jambs, glints twinkling about its head that all
brighten as it opens. Mary-O's dimension draws its arches where the Jungle
grows moss on its own.
"""

from __future__ import annotations

from . import _portal_arch as arch

TARGETS = {"starlit_arch": arch.render_targets("starlit_arch", arch.STARLIT)}


# Dormant arch for source-mode scene studies (the portal remains runtime-owned).
SCENE_ASSETS = {"starlit_arch_ring": {"size": list(arch.OUT_SIZE)}}

def source_frame(target, row, index, density=1):
    if target != "starlit_arch_ring" or row != "idle" or index != 0:
        raise ValueError(f"Unsupported scene frame: {target} {row}[{index}]")
    image = arch.render_ring_frame(arch.STARLIT, "idle", 0, arch.RING_ROWS[0][1])
    return image, arch.OUT_SIZE
