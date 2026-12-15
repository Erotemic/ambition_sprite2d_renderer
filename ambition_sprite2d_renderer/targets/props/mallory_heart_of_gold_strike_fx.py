"""Mallory Heart Of Gold strikes in the standard swing-space grid."""
from ._strike_fx_common import Palette, renderer, sheet_files
from ._mallory_strike_detail import detail
TARGET_NAME='mallory_heart_of_gold_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
render,ACTOR_METADATA=renderer(TARGET_NAME,style='energy',palette=Palette(*((255, 253, 222), (255, 187, 63), (137, 28, 48), (255, 231, 134))),display_name='Mallory Heart Of Gold Strike',mote='star',detail=detail)
