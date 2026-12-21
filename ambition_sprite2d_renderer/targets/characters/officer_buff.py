"""The Officer in riot gear. The two forms use the same bones and sockets."""
from functools import lru_cache

from . import officer
from ._authored_swing_fighter import AuthoredSwingFighter, reject_unsupported_quality_scale

TARGET_NAME = "officer_buff"


class RiotGear(AuthoredSwingFighter):
    @lru_cache(maxsize=1)
    def prepared(self):
        return officer.motion_for_form(powered=True)

    @lru_cache(maxsize=1)
    def doc(self):
        doc = super().doc()
        # Keep the boots, trousers, belt, face and hat. Bind each new piece
        # to its original pivot so that the two forms can share the rig.
        pieces = {"torso": "torso"}
        for side in ("near", "far"):
            pieces.update({f"{side}_arm_u": f"{side}-arm", f"{side}_arm_l": f"{side}-arm-l",
                           f"{side}_hand": f"{side}-hand"})
        omit = {"near_sleeve", "far_sleeve", "sidearm", "fist", "torso_side", "torso_back"}
        doc.parts[:] = [part for part in doc.parts if part["name"] not in omit]
        for part in doc.parts:
            if part["name"] in pieces:
                part["include"] = ["power-" + pieces[part["name"]]]
                part.pop("opacity_channel", None)
                part.pop("opacity_default", None)
        return doc

    def spec_for(self, animation):
        if animation in ("special", "shoot"):
            return None
        return super().spec_for(animation)


_FIGHTER = RiotGear(TARGET_NAME)
_prepared = _FIGHTER.prepared
_doc = _FIGHTER.doc
_render_frame = _FIGHTER.render_frame
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "The Officer (Riot Gear)"},
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Wide", "mass_class": "Heavy",
             "traits": ["humanoid", "brawler", "variant"]},
    "visual": {"default_pose": "idle", "canonical_source": "data/characters/officer/officer.svg"},
    "actions": {"default_preset": TARGET_NAME, "archetype": "brawler_humanoid"},
    "tags": ["humanoid", "brawler", "variant", "svg_rigged"],
}


def render(out_dir, **opts):
    reject_unsupported_quality_scale(TARGET_NAME, opts)
    return _FIGHTER.render(out_dir, ACTOR_METADATA)
