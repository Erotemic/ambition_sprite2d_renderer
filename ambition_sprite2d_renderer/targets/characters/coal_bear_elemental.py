"""The final mineral form of Coal Bear, with the shared bear rig."""
from . import coal_bear as family

FORM=family.ELEMENTAL
TARGET_NAME=FORM.target
FRAME_SIZE=family.FRAME_SIZE
ROWS=family.ROWS
ACTOR_METADATA=family.actor_metadata(FORM)

def _render_frame(row,i,n):return family.render_frame(FORM,row,i,n)
def render(out_dir,**opts):return family.render_variant(FORM,out_dir,**opts)
