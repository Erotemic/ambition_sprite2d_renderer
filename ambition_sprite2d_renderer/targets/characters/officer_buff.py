"""The Officer with his shirt off. The two forms use the same bones and sockets."""
from functools import lru_cache

from . import officer
from ._authored_swing_fighter import AuthoredSwingFighter, reject_unsupported_quality_scale

from ._ensemble_gait import CYCLE_PX, GROUND_ROLL_ROWS

TARGET_NAME = "officer_buff"


class BuffOfficer(AuthoredSwingFighter):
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
        omit = {"near_sleeve", "far_sleeve", "torso_side", "torso_back"}
        doc.parts[:] = [part for part in doc.parts if part["name"] not in omit]
        for part in list(doc.parts):
            name = part["name"]
            if name in pieces:
                part["include"] = ["power-" + pieces[name]]
            if name == "torso":
                part.pop("opacity_channel", None)
                part.pop("opacity_default", None)
            if name in ("near_hand", "far_hand"):
                side = name.split("_")[0]
                doc.parts.append(dict(part, name=side + "_rag", include=[side + "-rag"],
                                      opacity_channel="rag_vis", opacity_default=0.0,
                                      z=part["z"] - 0.1))
        return doc


_FIGHTER = BuffOfficer(TARGET_NAME, gait_cycle_px=CYCLE_PX, planted_rows=GROUND_ROLL_ROWS)
_prepared = _FIGHTER.prepared
_doc = _FIGHTER.doc
_render_frame = _FIGHTER.render_frame
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "The Officer (Buff)"},
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Wide", "mass_class": "Heavy",
             "traits": ["humanoid", "brawler", "variant"]},
    "visual": {"default_pose": "idle", "canonical_source": "data/characters/officer/officer.svg"},
    "actions": {"default_preset": TARGET_NAME, "archetype": "brawler_humanoid"},
    "tags": ["humanoid", "brawler", "variant", "svg_rigged"],
}


def render(out_dir, **opts):
    reject_unsupported_quality_scale(TARGET_NAME, opts)
    return _FIGHTER.render(out_dir, ACTOR_METADATA)
