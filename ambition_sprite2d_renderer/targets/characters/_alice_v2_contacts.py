"""Alice's contact intent, separate from the strength of her effects.

Unchanged rows retain the contact cells of the preceding native review.
Hash Collision and the vertical aerials use the reviewed move-phase spans.
The game's moveset remains the authority for damage, reactions and timing.
"""
from __future__ import annotations

from dataclasses import replace

from ...authoring.contact_cues import ContactCue


CONTACT_CUES = {
    "jab": (ContactCue("thrust", 2 / 7, 3 / 7),),
    "attack_side": (ContactCue("thrust", 2 / 8, 4 / 8),),
    "slash": (ContactCue("cut", 3 / 8, 4 / 8),),
    "attack_up": (ContactCue("rise", 7 / 18, 10 / 18),),
    "attack_down": (ContactCue("low_cut", 3 / 8, 4 / 8),),
    "smash_forward": (ContactCue("strike", 4 / 10, 5 / 10),),
    "smash_up": (ContactCue("rise", 4 / 10, 6 / 10),),
    "smash_down": (ContactCue("sweep", 4 / 11, 7 / 11),),
    "dash_attack": (ContactCue("thrust", 3 / 10, 5 / 10),),
    "air_forward": (ContactCue("cut", 3 / 12, 6 / 12),),
    "air_back": (ContactCue("back_cut", 3 / 12, 6 / 12),),
    "air_up": (ContactCue("rise", 0.07 / 0.32, 0.15 / 0.32),),
    "air_down": (ContactCue("downstroke", 0.11 / 0.40, 0.18 / 0.40),),
    "one_time_pad": (ContactCue("impact", 3 / 11, 5 / 11),),
    "key_exchange": (ContactCue("thrust", 2 / 10, 5 / 10),),
    "elliptic_curve": (ContactCue("rise", 2 / 9, 4 / 9),),
    "hash_collision": (
        ContactCue("pin_front", 0.150 / 0.656, 0.180 / 0.656),
        ContactCue("pin_back", 0.208 / 0.656, 0.238 / 0.656),
        ContactCue("launcher", 0.266 / 0.656, 0.356 / 0.656),
    ),
    "collision_dive": (ContactCue("dive", 6 / 18, 1.0),),
}

# These beats use the moveset's catch rectangles and Autolink reactions.
# A small disc around the drawn pin would change that authored behavior.
MOVESET_GEOMETRY = frozenset({("hash_collision", "pin_front"), ("hash_collision", "pin_back")})


def with_contacts(clips):
    for name, cues in CONTACT_CUES.items():
        clips[name] = replace(clips[name], contacts=cues)
    return clips
