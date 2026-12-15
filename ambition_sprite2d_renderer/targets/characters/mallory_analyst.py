"""Base Mallory: the sculpted analyst, no supernatural aura before Malice.
The old crypto_crew target remains available for archival art, not gameplay.
"""
from dataclasses import replace
from pathlib import Path
from ...chargen import rig,sheets
from ...chargen.body import build
from ...chargen.motion import library_clips, three_quarter_grounded
from ...experiments.mallory_mesh import mallory_chargen as art
from ...experiments.mallory_mesh.poised_motion import social_library
from . import _mallory_combat as combat
TARGET_NAME='mallory_analyst'
DISPLAY_NAME='Mallory'

def character_spec():
    s=art.character_spec()
    return replace(s,name=DISPLAY_NAME,body=replace(s.body,height_cm=175))

def motion_library(spec):
    f=build(spec)
    # Standing, walking and the grounded actions in 3/4; attacks, dash and
    # air side-on (chargen.motion.THREE_QUARTER_GROUNDED).
    lib=combat.add_moves(f,social_library(f))
    # Her arrival back from Malice or Heart of Gold (`transform`, played when
    # she wears this look again).
    from ...chargen.motion import Kit
    from . import _mallory_power_fx as power_fx
    lib['transform']=power_fx.settle_clip(lib,Kit(f))
    return three_quarter_grounded(lib)

ROWS=combat.rows(motion_library(character_spec()),(*sheets.TOWNSFOLK_ROWS,'talk_happy','talk_angry','think','transform'))
ACTOR_METADATA=sheets.actor_metadata(character_spec(),character_id='npc_mallory',description='Mallory, the calculating analyst in her base form.')
ACTOR_METADATA['brain']['default_preset']='patrol_peaceful'
ACTOR_METADATA['actions']['default_preset']='bare_hands'
ACTOR_METADATA['animation_bindings']['interaction.use']={'animation':'interact','events':[]}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}

def write(out_dir,*,rows=ROWS,clips_by_view=None):
    spec=character_spec();lib=motion_library(spec)
    def clips(fig,view,doc,names=None):return library_clips(fig,view,doc,names,library=lib)
    with art.using_art():
        return rig.write_character(spec,Path(out_dir),rows=rows if clips_by_view is None else None,library=lib,clips=clips,mirror_clips=clips,clips_by_view=clips_by_view)

def render(out_dir,**opts):
    files=write(out_dir)
    return sheets.publish_sheet(character_spec(),Path(out_dir),files.rigs,target=TARGET_NAME,metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)

def render_canonical(out_dir,**opts):
    with art.using_art():return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
