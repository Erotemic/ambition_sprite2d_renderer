"""Mallory strikes in the standard swing-space grid."""
from ._strike_fx_common import Palette, renderer, sheet_files
TARGET_NAME='mallory_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
render,ACTOR_METADATA=renderer(TARGET_NAME,style='impact',palette=Palette(*((255, 245, 220), (210, 189, 141), (63, 43, 64), (255, 218, 156))),display_name='Mallory Strike',mote='star')
