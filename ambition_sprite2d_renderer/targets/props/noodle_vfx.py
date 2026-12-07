"""Reusable Noodle-dimension effects, not tied to a specific character.

Separate catalog keeps the generic material atlas small and avoids touching
any of its existing animations. The shared liquid and particle painters are
in authoring.material_bursts and authoring.noodle_effects.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from ...authoring.fx_motion import Effect, fade
from ...authoring.butter_effects import (
    paint_butter_pat_burst, paint_butter_melt, paint_butter_splash, paint_butter_cascade,
)
from ...authoring.pantry_effects import (
    paint_butter_sizzle, paint_butter_skid, paint_breadstick_snap, paint_breadstick_burst,
    paint_garlic_burst, paint_garlic_peel, paint_olive_oil_splash, paint_olive_oil_drizzle,
)
from ...authoring.noodle_effects import (
    paint_spaghetti_burst, paint_marinara_splash, paint_pesto_splash,
    paint_parmesan_shower, paint_broth_simmer, paint_soda_fizz,
)
from ...authoring.sheet_build import build_sheet, write_canonical
from ...yaml_io import safe_dump

TARGET_NAME = "noodle_vfx"
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "noodle", "residency": "OwnedByCharacter", "fade": "InItsFrames"}
FRAME_SIZE = (128,128)
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = tuple(f"{TARGET_NAME}_{suffix}" for suffix in (
    "spritesheet.png", "spritesheet.yaml", "spritesheet.ron", "actor.ron", "authoring.yaml",
))

ROWS = [
    ("spaghetti_burst", 28, 50),
    ("marinara_splash", 20, 50),
    ("pesto_splash", 22, 50),
    ("parmesan_shower", 28, 50),
    ("broth_simmer", 48, 75),
    ("soda_fizz", 48, 60),
    ("butter_pat_burst", 28, 50),
    ("butter_melt", 36, 60),
    ("butter_splash", 24, 50),
    ("butter_cascade", 40, 60),
    ("butter_sizzle", 40, 60),
    ("butter_skid", 24, 50),
    ("breadstick_snap", 24, 50),
    ("breadstick_burst", 28, 50),
    ("garlic_burst", 28, 50),
    ("garlic_peel", 32, 50),
    ("olive_oil_splash", 24, 50),
    ("olive_oil_drizzle", 40, 60),
]
DRAWERS = {
    "spaghetti_burst": paint_spaghetti_burst,
    "marinara_splash": paint_marinara_splash,
    "pesto_splash": paint_pesto_splash,
    "parmesan_shower": paint_parmesan_shower,
    "broth_simmer": paint_broth_simmer,
    "soda_fizz": paint_soda_fizz,
    "butter_pat_burst": paint_butter_pat_burst,
    "butter_melt": paint_butter_melt,
    "butter_splash": paint_butter_splash,
    "butter_cascade": paint_butter_cascade,
    "butter_sizzle": paint_butter_sizzle,
    "butter_skid": paint_butter_skid,
    "breadstick_snap": paint_breadstick_snap,
    "breadstick_burst": paint_breadstick_burst,
    "garlic_burst": paint_garlic_burst,
    "garlic_peel": paint_garlic_peel,
    "olive_oil_splash": paint_olive_oil_splash,
    "olive_oil_drizzle": paint_olive_oil_drizzle,
}


def _spec(family, intent, *, contact=False, loop=False, origin=(64.,64.), directional=False):
    return {"family":family,"intent":intent,"loop":loop,
            "placement":"contact_point" if contact else "entity_origin",
            "orientation":"positive_x_is_forward" if directional else "surface_contact" if contact else "local_gravity_upright",
            "mirror_x":directional,"blend_mode_hint":"alpha","nominal_span_px":112,
            "authored_origin":dict(zip(("x","y"),origin)),
            "origin_anchor":"origin"}


EFFECT_SPECS = {
    "spaghetti_burst": _spec("food_debris", "Cooked spaghetti strands disperse and bend without stretching."),
    "marinara_splash": _spec("liquid", "Wet tomato sauce with herb flecks and tossed basil fragments.", contact=True,origin=(64.,88.)),
    "pesto_splash": _spec("liquid", "Low, thick green sauce crown with ground herbs and tossed pine nuts.", contact=True,origin=(64.,88.)),
    "parmesan_shower": _spec("food_debris", "Grated cheese crumbs and curling thin Parmesan shavings flutter down."),
    "broth_simmer": _spec("ambient_cooking", "Popping bubbles on a hot broth surface with rising wisps of steam.", contact=True,loop=True,origin=(64.,103.)),
    "soda_fizz": _spec("ambient_carbonation", "Continuous streams of small sea-green carbonation bubbles rise and rupture.", contact=True,loop=True,origin=(64.,105.)),
    "butter_pat_burst": _spec("food_debris", "Solid beveled butter pats tumble and disperse."),
    "butter_melt": _spec("phase_change", "A grounded pat slumps into a spreading golden pool.", contact=True,origin=(64.,88.)),
    "butter_splash": _spec("liquid", "Golden melted butter splashes in broad sheets and drops.", contact=True,origin=(64.,88.)),
    "butter_cascade": _spec("ambient_cooking", "A continuous falling sheet of melted butter with landing spray.", contact=True,loop=True,origin=(64.,103.)),
    "butter_sizzle": _spec("ambient_cooking", "A shallow pool of frothing butter with hot droplets and fine steam.", contact=True,loop=True,origin=(64.,98.)),
    "butter_skid": _spec("surface_contact", "A backward-trailing slick and low spray from a sliding contact.", contact=True,directional=True,origin=(98.,88.)),
    "breadstick_snap": _spec("food_debris", "One breadstick separates along a shared jagged fracture and sheds crumbs."),
    "breadstick_burst": _spec("food_debris", "Tumbling toasted breadstick fragments with crumb spray."),
    "garlic_burst": _spec("food_debris", "Asymmetric garlic cloves burst apart with papery skins."),
    "garlic_peel": _spec("food_debris", "Light torn garlic skins flutter and twist independently."),
    "olive_oil_splash": _spec("liquid", "Thin translucent olive-gold oil sheets and fine ballistic beads.", contact=True,origin=(64.,88.)),
    "olive_oil_drizzle": _spec("ambient_cooking", "Narrow falling oil stream with a fixed outlet and receiving pool.", contact=True,loop=True,origin=(64.,103.)),
}
LOOPS = frozenset(name for name,spec in EFFECT_SPECS.items() if spec["loop"])
ACTOR_METADATA = {
    "actor": {"character_id":"fx_noodle_vfx","display_name":"Noodle Material FX"},
    "body": {"body_plan":"Effect","body_kind":"Overlay","mass_class":"Light",
             "locomotion_hint":"Stationary","traits":["fx","overlay","presentation"]},
    "brain":{"default_preset":"stand_still"},"actions":{"default_preset":"peaceful"},
    "tags":["fx","overlay","presentation","noodle"],
}


def _origin_for(name):
    origin=EFFECT_SPECS[name]["authored_origin"]
    return origin["x"],origin["y"]


def _progress(name,i,n):
    return i/max(1,n if name in LOOPS else n-1)


def _draw_frame(name,i,n):
    if name not in LOOPS and i==n-1:
        return Image.new("RGBA",FRAME_SIZE)
    c=Effect(FRAME_SIZE,scale=3)
    DRAWERS[name](c,_progress(name,i,n),_origin_for(name))
    return c.finish()


def _frame_meta(name,i,n):
    spec=EFFECT_SPECS[name]
    p=_progress(name,i,n)
    origin=spec["authored_origin"]
    anchors={"origin":dict(origin)}
    if spec["placement"]=="contact_point":
        anchors["contact"]=dict(origin)
    return {"anchors":anchors,"effect":{
        "family":spec["family"],"progress":round(p,4),
        "phase":"loop" if name in LOOPS else "burst" if p<.2 else "scatter" if p<.6 else "settle",
        "intensity_hint":1. if name in LOOPS else round(fade(p,.45),4),
        "clear_frame":name not in LOOPS and i==n-1}}


def _authoring_document():
    return {"schema":"ambition.sprite_vfx_authoring","schema_version":1,
            "target":TARGET_NAME,"status":"authoring_hints_not_yet_runtime_contract",
            "coordinate_space":"logical_frame_pixels",
            "runtime_promotion_notes":["Surface/contact effects use a fixed origin.",
                "Loop rows require a sustained emitter or presentation cue; publishing the artwork does not place one in the world."],
            "animations":{name:{**EFFECT_SPECS[name],"frame_count":n,"frame_duration_ms":ms,
                                "total_duration_ms":n*ms,
                                "completion_hint":"loop_until_cancelled" if name in LOOPS else "despawn_after_clear_frame",
                                "frames":[{"frame":i,**_frame_meta(name,i,n)["effect"]} for i in range(n)]}
                          for name,n,ms in ROWS}}


def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir)
    outputs=build_sheet(fx=FX,target=TARGET_NAME,rows=ROWS,render_fn=_draw_frame,
                        out_dir=out_dir,frame_size=FRAME_SIZE,frame_meta_fn=_frame_meta,
                        auto_crop=False,trim=True,crop_margin=5,actor_metadata=ACTOR_METADATA)
    authoring=out_dir/AUTHORING_FILE
    authoring.write_text(safe_dump(_authoring_document(),sort_keys=False,width=120),encoding="utf8")
    return [outputs[k] for k in ("spritesheet","yaml","ron","actor","preview","canonical","canonical_transparent")]+[authoring]


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(TARGET_NAME,ROWS,_draw_frame,Path(out_dir),
                           frame_size=FRAME_SIZE,auto_crop=False,crop_margin=5)
