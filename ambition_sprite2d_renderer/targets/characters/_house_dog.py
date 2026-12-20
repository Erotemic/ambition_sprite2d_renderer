"""What the three house dogs share: each is drawn on the companion dog's rig.

A house dog (``dog_honey``, ``dog_roadie``, ``dog_bezoar``) has its own SVG
and its own rig document, with the companion dog's parts about the companion
dog's joints (``scripts/svg_art/house_dogs_art.py``,
``scripts/build_house_dog_rigs.py``). Its rig document has NO clips. It
borrows the companion dog's clips when the document loads, so the four dogs
move as one: a change to a clip of the companion dog is a change to each.

THE LEGS HAVE THE DOG'S OWN LENGTH (``LEG_SCALE``). Honey is short, Bezoar is
lanky. The drawing, the joints of the rig and the borrowed clips all use the
one number: a clip lowers the body by a distance that was authored for the
companion dog's legs (to sit, to lie down), so a house dog's ``root_y`` is
that distance times its own leg length.
"""

from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import publish_rig_flipbook, resolve_tween_rows
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.authoring.sheet_build import build_sheet

RIGGED = Path(__file__).resolve().parent / "rigged"
COMPANION_RIG_PATH = RIGGED / "companion_dog" / "companion_dog_side.rig.json"


#: How long the legs of each dog are, as a part of the companion dog's.
LEG_SCALE: Dict[str, float] = {"dog_honey": 0.80, "dog_roadie": 1.0, "dog_bezoar": 1.05}
#: How thick the legs of each dog are, as a part of the companion dog's. A
#: fact of the drawing only: no joint moves.
LEG_THICKNESS: Dict[str, float] = {"dog_honey": 1.0, "dog_roadie": 1.0, "dog_bezoar": 0.9}
#: A dog that is not the same on its two sides has a second drawing, of its
#: LEFT side. Honey's right ear has a small flap at its tip.
MIRRORED = "{}~mirrored"
LEFT_SIDE: Dict[str, str] = {"dog_honey": "dog_honey_left_side"}
#: The line of the hips and shoulders in the drawing (SVG units). A leg is
#: made longer or shorter under this line; what is over it does not move.
HIP_Y = 300.0

# Head-local SVG pivots for dogs with solid jaws and resting tongues.
JAW_PIVOTS = {"companion_dog": ((535, 248), (558, 258)),
              "dog_honey": ((524, 238), (552, 245)),
              "dog_bezoar": ((530, 248), (558, 259)),
              "dog_roadie": ((531, 248), (558, 259))}


def leg_y(y: float, scale: float) -> float:
    """Where a height of the companion dog's drawing is on a dog whose legs
    are ``scale`` as long."""
    return y if y <= HIP_Y else HIP_Y + (y - HIP_Y) * scale


def rig_path(target: str, left_side: bool = False) -> Path:
    """The rig document of ``target``: of its right side (it faces right, as
    each character is drawn), or of its left side when it has one."""
    name = LEFT_SIDE[target] if left_side else f"{target}_side"
    return RIGGED / target / f"{name}.rig.json"


def borrowed_clips(target: str) -> Dict[str, Any]:
    """The companion dog's clips, as ``target`` plays them: the body goes
    down by its own leg length, and the mouth is animated using each dog's
    own artwork and rig."""
    clips = copy.deepcopy(json.loads(COMPANION_RIG_PATH.read_text())["clips"])
    scale = 1.0 if target == "companion_dog" else LEG_SCALE[target]
    for clip in clips.values():
        channels = clip.get("channels", {})
        drop = channels.get("root_y")
        if drop is not None and scale != 1.0:
            if set(drop) != {"expr"}:
                raise RuntimeError("a companion dog clip states root_y in a form this loader does not scale")
            drop["expr"] = f"{scale}*({drop['expr']})"
        bark = channels.get("bark_mouth")
        if bark is not None:
            if set(bark) != {"expr"}:
                raise RuntimeError("a companion dog clip states bark_mouth in a form this loader does not turn about")
            channels["rest_mouth"] = {"expr": f"1-({bark['expr']})"}
    # Honey's shorter legs need a more folded hock during the sit. Author
    # the shin correction over the same seven samples in each transition;
    # counterrotate the paw by the net body + thigh + shin rotation so its
    # sole stays level. Keep the companion motion for the other dogs.
    if target in JAW_PIVOTS:
        # A rigid lower jaw hinged under the cheek. A positive local angle
        # opens it; the tongue is a child of the jaw, and the intervening
        # space is transparent. Never scale either texture or swap mouths.
        jaw_angles = {
            "bark": "24*sin(pi*t)**2",
            "hurt": "8*sin(pi*t)**2",
            "happy": "10*sin(tau*t)**2",
            "petted": "7*sin(2*tau*t)**2",
        }
        for name, clip in clips.items():
            channels = clip.setdefault("channels", {})
            for obsolete in ("bark_mouth", "rest_mouth", "parted_mouth"):
                channels.pop(obsolete, None)
            channels["jaw"] = {"expr": jaw_angles.get(name, "0")}
            # The tongue rests inside the lower jaw. Let the upper muzzle
            # occlude it when closed; no independent licking motion.
    if target == "dog_honey":
        # Match the existing grounded raster height after tucking the hocks.
        for name, amount in (("sit_down", "2*t"), ("sit_idle", "2"), ("stand_up", "2*(1-t)")):
            drop = clips[name]["channels"]["root_y"]
            drop["expr"] = f"({drop['expr']})+({amount})"
    # Use each dog's own fitted hind-leg lengths, with level paws through
    # the sit transition. These are correction samples at u=i/6.
    sit_corrections = {
        "dog_honey": ((0., -35., -40., -39., -36., -31., -26.),
                      (0., -17., -19., -15., -9., -2., 6.)),
        "dog_bezoar": ((0., -31.5, -31.2, -27.7, -22.4, -15.6, -7.6),
                       (0., -19.7, -18.9, -15., -9.2, -2., 6.1)),
        "dog_roadie": ((0., -33., -33.08, -29.95, -24.92, -18.48, -10.87),
                       (0., -16.92, -14.68, -9.38, -2.3, 6.1, 15.57)),
    }
    if target == "companion_dog":
        sit_corrections[target] = sit_corrections["dog_roadie"]
    if target in sit_corrections:
        for side, corrections in zip(("near", "far"), sit_corrections[target]):
            for name, u in (("sit_down", "t"), ("stand_up", "(1-t)")):
                correction = "+".join(
                    f"({b-a})*(lambda v: v*v*(3-2*v))(max(0,min(1,6*{u}-{i})))"
                    for i, (a, b) in enumerate(zip(corrections, corrections[1:]))
                )
                channels = clips[name]["channels"]
                channels[f"{side}_hind_lower"] = {"expr": f"-120*{u}+({correction})"}
                channels[f"{side}_hind_paw"] = {"expr": f"75*{u}-({correction})"}
            channels = clips["sit_idle"]["channels"]
            channels[f"{side}_hind_lower"] = {"const": -120. + corrections[-1]}
            channels[f"{side}_hind_paw"] = {"const": 75. - corrections[-1]}
    if target in {"companion_dog", "dog_bezoar", "dog_roadie"}:
        # The collar and the fur around it belong to a neck joint. Share
        # the original head rotation between neck and skull without
        # changing the head's world transform or the borrowed clip timing.
        for clip in clips.values():
            channels = clip.setdefault("channels", {})
            head = channels.get("head", {"const": 0.0})
            if "expr" in head:
                angle = head["expr"]
                channels["neck"] = {"expr": f"0.35*({angle})"}
                channels["head"] = {"expr": f"0.65*({angle})"}
            else:
                angle = head["const"]
                channels["neck"] = {"const": 0.35*angle}
                channels["head"] = {"const": 0.65*angle}
        # The lying-down clip folds the limbs nearly horizontally. Keep the
        # paws aligned with the floor rather than pointing up like hands.
        channels = clips["petted"]["channels"]
        envelope = "(lambda u: u*u*(3-2*u))(max(0.0, min(1.0, t/0.15, (1-t)/0.12)))"
        for side in ("near", "far"):
            channels[f"{side}_hind_paw"] = {"expr": f"108*{envelope}"}
            channels[f"{side}_fore_paw"] = {"expr": f"93*{envelope}"}
    if target == "dog_roadie":
        tail_offsets = {"idle": ("-24", "-100"), "walk": ("-24", "-100"),
                        "run": ("-16", "-45"), "sniff": ("-24", "-100"),
                        "happy": ("-12", "-50"), "bark": ("-24", "-100"),
                        "sit_down": ("-24*(1-t)", "-100*(1-t)"),
                        "stand_up": ("-24*t", "-100*t")}
        for name, pair in tail_offsets.items():
            channels = clips[name]["channels"]
            for channel, offset in zip(("tail_base", "tail_tip"), pair):
                prior = channels.get(channel, {"const": 0.})
                expr = prior.get("expr", str(prior.get("const", 0.)))
                channels[channel] = {"expr": f"({expr})+({offset})"}
    return clips


@lru_cache(maxsize=8)
def _load(target: str, left_side: bool, mtime_ns: int, companion_mtime_ns: int) -> RigDocument:
    # One document for each side of a dog in the process: it owns the rasters of its parts.
    del mtime_ns, companion_mtime_ns
    doc = RigDocument.load(rig_path(target, left_side))
    if target == "companion_dog" or not doc.clips:
        doc.data["clips"] = borrowed_clips(target)
    return doc


def doc(target: str, left_side: bool = False) -> RigDocument:
    path = rig_path(target, left_side)
    return _load(target, left_side, path.stat().st_mtime_ns, COMPANION_RIG_PATH.stat().st_mtime_ns)


def actor_metadata(actor: Dict[str, str], looks: List[str]) -> Dict[str, Any]:
    """The actor contract of a house dog: the companion dog's body and rows,
    with this dog's name and looks. ``actor`` is its id and its name; each
    target spells the id out, so a scan of the targets reads it."""
    return {
        "actor": dict(actor),
        "authoring_description": {
            "visual_inspirations": looks,
            "rigging_notes": [
                "The SVG owns the part shapes. The joints and the motion are the companion dog's.",
                "Each leg has an upper part, a lower part, and a paw.",
            ],
        },
        "body": {
            "body_plan": "Quadruped",
            "body_kind": "Standard",
            "mass_class": "Light",
            "traits": ["animal", "dog", "quadruped", "no_hands", "companion"],
            "locomotion_hint": "Walk",
        },
        "capabilities": {
            "traversal": {
                "walk": True,
                "jump": True,
                "climb": None,
                "crawl": None,
                "fly": None,
                "swim": None,
                "use_lifts": None,
                "door_access": [],
            },
            "interactions": {"talk": None, "trade": None, "carry": None, "open_doors": []},
        },
        "brain": {"default_preset": "companion_dog_roam"},
        "actions": {"default_preset": "peaceful"},
        "visual": {"default_pose": "idle"},
        "animation_bindings": {
            "default": {"animation": "idle", "events": []},
            "locomotion.walk": {"animation": "walk", "events": []},
            "locomotion.run": {"animation": "run", "events": []},
            "locomotion.jump": {"animation": "jump", "events": []},
            "locomotion.fall": {"animation": "fall", "events": []},
            "interaction.use": {"animation": "happy", "events": []},
            "interaction.talk": {"animation": "sit_idle", "events": []},
            "vocalization.bark": {"animation": "bark", "events": []},
            "combat.hurt": {"animation": "hurt", "events": []},
            "life.death": {"animation": "death", "events": []},
        },
        "tags": ["animal", "dog", "quadruped", "companion", "svg_rigged"],
    }


def render(target: str, metadata: Dict[str, Any], out_dir: str | Path, *, look=None, dress=None):
    """Publish the sheet and the part flipbook of ``target``.

    A dog with a left side has each row a second time, drawn from that side
    and mirrored (``<row>~mirrored``). The game draws that row when the dog
    faces left, so what is on one side of the dog stays on that side."""
    def dressed(left=False):
        source = doc(target, left)
        return dress(source) if dress else source

    rig = dressed()
    sheet = look or target
    rows = list(rig.rows())
    mirror_of: Dict[str, str] = {}
    if target in LEFT_SIDE:
        left_rig = dressed(True)
        mirror_of = {MIRRORED.format(name): name for name, _frames, _ms in rows}
        rows += [(MIRRORED.format(name), frames, ms) for name, frames, ms in rows]

    def render_frame(animation: str, frame_idx: int, frame_count: int):
        original = mirror_of.get(animation)
        if original is None:
            return rig.render_frame(animation, frame_idx, frame_count)
        return rigdoc.mirrored_canvas(left_rig.render_frame(original, frame_idx, frame_count))

    frame_transform: dict = {}
    publication = {}
    if "jaw" in {bone["name"] for bone in rig.data["bones"]}:
        # Preserve the configured locomotion tween policy, and interpolate
        # expressive jaw motion about its parent head rather than in world space.
        names = [name for name, _n, _ms in rows]
        tweened = set(resolve_tween_rows(target, names))
        tweened.update(name for name in names if mirror_of.get(name, name)
                       in {"bark", "hurt", "happy", "petted"})
        parents = {"jaw": "head", "tongue": "jaw"}
        if "neck" in {bone["name"] for bone in rig.data["bones"]}:
            # The SVG rig already solves every bone in its parent frame.
            # Publish that graph as well: flat world-space interpolation
            # shortens bent limbs and can pull a paw/ear off its joint.
            # Eyes have their own tracks but share the head bone.
            bone_parents = {bone["name"]: bone.get("parent") for bone in rig.data["bones"]}
            parents = {
                part["name"]: parent
                for part in rig.parts
                if (parent := (bone_parents[part["bone"]]
                               if part["name"] == part["bone"] else part["bone"])) is not None
            }
        publication = {"tween_rows": [name for name in names if name in tweened],
                       "track_parents": parents}
    outputs = build_sheet(parts=True,
        **publication,
        frame_transform_out=frame_transform,
        target=sheet,
        rows=rows,
        render_fn=render_frame,
        out_dir=Path(out_dir),
        frame_size=(int(rig.data["frame"]["width"]), int(rig.data["frame"]["height"])),
        auto_crop=True,
        crop_margin=4,
        actor_metadata=metadata,
        sheet_tuning=rig.sprite_tuning,
        mirror_of=mirror_of or None,
        # A dog sits on its haunches, on the ground under it.
        sits_on_ground=True,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    parts = publish_rig_flipbook(sheet, rows, render_frame, outputs, frame_transform, Path(out_dir), **publication)
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())


__all__ = ["HIP_Y", "LEFT_SIDE", "LEG_SCALE", "LEG_THICKNESS", "actor_metadata", "borrowed_clips", "doc", "leg_y", "render", "rig_path"]
