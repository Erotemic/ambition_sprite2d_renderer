"""Publish the flying shark with its fire off."""

from copy import deepcopy

from . import burning_flying_shark as shark
from ._svg_fighter_effects import compose_rig_frame

TARGET_NAME = "flying_shark"
ROWS = shark.ROWS
SHEET_FILES = [name.replace(shark.TARGET_NAME, TARGET_NAME) for name in shark.SHEET_FILES]
ACTOR_METADATA = deepcopy(shark.ACTOR_METADATA)
ACTOR_METADATA["actor"] = {"character_id": "npc_flying_shark", "display_name": "Flying Shark"}
ACTOR_METADATA["tags"].remove("fire")
ACTOR_METADATA["body"]["traits"].remove("fire")
ACTOR_METADATA["authoring_description"] = "The flying shark with its fire off."


def render(out_dir, **opts):
    del opts
    with shark.unlit_document() as doc:
        def frame(animation, index, count):
            return compose_rig_frame(doc, animation, index, count, fx_pieces=True)

        return shark.render_form(out_dir, TARGET_NAME, ACTOR_METADATA, doc, frame, auto_crop=False)


def render_portraits(out_dir, **opts):
    del opts
    with shark.unlit_document() as doc:
        return shark.render_form_portraits(out_dir, TARGET_NAME, doc)
