"""Black wallaroo using the shared macropod rig with stockier proportions."""
from __future__ import annotations

from ...authoring.surface_gait import Gait
from ._heavy_quadruped import Anatomy, Coat
from .kangaroo import KangarooArt, make_metadata

TARGET_NAME = 'black_wallaroo'

BLACK_COAT = Coat('#50555d', '#8a8e95', '#363b42', '#41464d', '#6a7078', '#22262b')
ANATOMY = Anatomy(
    67., -7., 12., 13.,
    (31., 34.), (21., 24.),
    (20., 10., 5.), (7., 5., 3.), 6.,
    Gait(27., .70, 14., 'cosine'), Gait(36., .36, 20., 'cosine'),
    BLACK_COAT, (148, 61, 258, 245),
)
META = make_metadata(
    TARGET_NAME,
    'Black Wallaroo',
    ['wallaroo'],
    'A dark, stocky wallaroo with a pale chest, short muzzle, and powerful hindquarters.',
)


class BlackWallarooArt(KangarooArt):
    HEAD_AT = (20., 0., -80.)
    PAW = '#2f3438'
    EAR = '#8e8383'
    BELLY = '#cfd0cc'
    MUZZLE = '#b8bbb8'


ART = BlackWallarooArt(TARGET_NAME, ANATOMY, META)
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
