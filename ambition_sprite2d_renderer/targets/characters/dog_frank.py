"""Frank, a chestnut dachshund with a low chest and long ears."""

from . import _house_dog

TARGET_NAME = "dog_frank"
RIG_PATH = _house_dog.rig_path(TARGET_NAME)
ACTOR_METADATA = _house_dog.actor_metadata(
    {"character_id": "npc_dog_frank", "display_name": "Frank"},
    ["Long back, short legs, pendulous ears and a turquoise collar."],
)


def render(out_dir, **opts):
    return _house_dog.render(TARGET_NAME, ACTOR_METADATA, out_dir)
