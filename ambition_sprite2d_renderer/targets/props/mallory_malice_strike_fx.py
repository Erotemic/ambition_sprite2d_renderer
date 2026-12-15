"""Mallory Malice strikes in the standard swing-space grid."""
from ._strike_fx_common import Palette, renderer, sheet_files
from ._mallory_strike_detail import detail
TARGET_NAME='mallory_malice_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
render,ACTOR_METADATA=renderer(TARGET_NAME,style='energy',palette=Palette(*((255, 235, 228), (241, 42, 76), (67, 11, 36), (255, 109, 124))),display_name='Mallory Malice Strike',mote='star',detail=detail)
