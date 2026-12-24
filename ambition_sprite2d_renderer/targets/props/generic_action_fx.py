"""Hand-authored procedural sprite sheet for reusable action VFX.

This target is intentionally *content*, not runtime integration.  It gives the
presentation layer a small visual vocabulary that can be reused across combat,
locomotion, pickups, spawning/despawning, and charged attacks without every game
system inventing its own rectangles or one-off art.

The renderer publishes two kinds of metadata:

* ``anchors`` live in ordinary frame metadata. ``sheet_build`` translates them
  through uniform auto-cropping and the existing RON emitter preserves them, so
  a runtime can already place these effects by an authored origin/contact point.
* ``effect`` frame notes plus ``*_authoring.yaml`` are author-owned semantics.
  The current Rust ``SheetRecord`` does not deserialize these fields. They are
  deliberately shipped next to the art so an integration pass can promote the
  useful pieces (looping, orientation, compositing, phase/intensity) without
  reconstructing authorial intent from pixels.

Rows are one-shot unless the authoring sidecar says otherwise.  One-shot rows
finish on a fully transparent frame so a simple animator can despawn on the end
without leaving a visual remnant. ``charge_pulse`` is the exception: it is a
seamless loop meant to sit between ``charge_start`` and a release effect.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.fx_motion import (
    BLUE, CREAM, CYAN, DUST, GOLD, MAGIC, ORANGE, PINK, VIOLET, WHITE,
    Billow, Effect, cloud_burst, fade, particles, polar, sparks, trajectory,
)
from ...authoring.confetti import paint_confetti_burst
from ...authoring.soda import paint_soda_burst, paint_soda_geyser
from ...authoring.rig import clamp, ease_out_cubic as _ease_out, lerp, smoothstep
from ...authoring.sheet_build import build_sheet, write_canonical
from ...yaml_io import safe_dump

Point = Tuple[float, float]

TARGET_NAME = "generic_action_fx"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.generic_action.<row>`; it is
# decoded at boot. Each frame owns its opacity; do not fade it a second time.
FX = {"cue_family": "generic_action", "residency": "Core", "fade": "InItsFrames"}
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
    AUTHORING_FILE,
)

FRAME_SIZE = (128, 128)

# Timing is part of the authored content.  The integration layer should use the
# published row durations rather than inventing its own effect lifetimes.
ROWS: List[Tuple[str, int, int]] = [
    ("hit_soft", 6, 42),
    ("hit_hard", 6, 38),
    ("hit_metal", 6, 38),
    ("hit_energy", 7, 42),
    ("landing_puff", 7, 55),
    ("skid_puff", 7, 48),
    ("wall_kick_puff", 6, 48),
    ("poof_small", 7, 58),
    ("poof_large", 8, 60),
    ("poof_magic", 8, 60),
    ("four_point_glint", 6, 66),
    ("pickup_twinkle", 8, 68),
    ("muzzle_flash", 5, 32),
    ("energy_release", 6, 40),
    ("beam_impact", 7, 42),
    ("charge_start", 8, 54),
    ("charge_pulse", 8, 58),
    ("release_ring", 7, 46),
    ("confetti_burst", 20, 50),
    ("soda_burst", 26, 50),
    ("soda_geyser", 48, 50),
]

ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_generic_action_fx",
        "display_name": "Generic Action FX",
    },
    "body": {
        "body_plan": "Effect",
        "body_kind": "Overlay",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "overlay", "presentation"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "sockets": {
        "origin": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": 64.0, "y": 64.0},
        },
    },
    "tags": ["fx", "overlay", "presentation"],
}


# Row-level semantics authored alongside the art.  This is *not* silently
# treated as a runtime schema: write_authoring_sidecar() labels it accordingly.
EFFECT_SPECS: Dict[str, dict] = {
    "hit_soft": {
        "family": "impact",
        "intent": "Small organic/contact hit; readable without implying a heavy stagger.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 54,
    },
    "hit_hard": {
        "family": "impact",
        "intent": "Heavy contact punctuation with a broad, sharp silhouette.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 78,
    },
    "hit_metal": {
        "family": "impact",
        "intent": "Hard metallic clang: cool star core plus thrown sparks.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 70,
    },
    "hit_energy": {
        "family": "impact",
        "intent": "Energy/magic impact with a broken ring and petaled bloom.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 82,
    },
    "landing_puff": {
        "family": "ground_contact",
        "intent": "Symmetric cartoon dust for landing, stomp, or sudden grounded stop.",
        "loop": False,
        "placement": "surface_contact",
        "orientation": "surface_tangent",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 90,
    },
    "skid_puff": {
        "family": "ground_contact",
        "intent": "Directional dust wake; authored trailing left and intended to mirror with travel/facing.",
        "loop": False,
        "placement": "surface_contact",
        "orientation": "surface_tangent_directional",
        "mirror_x": True,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 96,
    },
    "wall_kick_puff": {
        "family": "surface_contact",
        "intent": "Kick-off puff emitted away from a wall or arbitrary contact surface.",
        "loop": False,
        "placement": "surface_contact",
        "orientation": "align_positive_x_to_surface_normal",
        "mirror_x": True,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 74,
    },
    "poof_small": {
        "family": "poof",
        "intent": "Compact non-magical disappearance/spawn puff for small objects.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 60,
    },
    "poof_large": {
        "family": "poof",
        "intent": "Large chunky smoke poof for enemies, props, or transformations.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 92,
    },
    "poof_magic": {
        "family": "poof",
        "intent": "Magical transformation/teleport poof with cool swirl and glints.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 88,
    },
    "four_point_glint": {
        "family": "glint",
        "intent": "Fast neutral highlight glint for metal, glass, magic, or cleanliness beats.",
        "loop": False,
        "placement": "feature_point",
        "orientation": "screen_or_world_aligned",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 54,
    },
    "pickup_twinkle": {
        "family": "glint",
        "intent": "Warm celebratory sparkle for pickups, rewards, and item presentation.",
        "loop": False,
        "placement": "entity_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 64,
    },
    "muzzle_flash": {
        "family": "release",
        "intent": "Very fast warm directional release flash for projectile emitters.",
        "loop": False,
        "placement": "emitter_socket",
        "orientation": "positive_x_is_forward",
        "mirror_x": True,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_length_px": 88,
    },
    "energy_release": {
        "family": "release",
        "intent": "Broad cool directional release for beams, spells, or charged projectiles.",
        "loop": False,
        "placement": "emitter_socket",
        "orientation": "positive_x_is_forward",
        "mirror_x": True,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_length_px": 94,
    },
    "beam_impact": {
        "family": "impact",
        "intent": "Energetic terminal splash for a beam/projectile striking a surface.",
        "loop": False,
        "placement": "contact_point",
        "orientation": "align_positive_x_to_surface_normal_optional",
        "mirror_x": True,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 86,
    },
    "charge_start": {
        "family": "charge",
        "intent": "One-shot convergence into a stable charge core; precedes charge_pulse.",
        "loop": False,
        "placement": "charge_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 86,
    },
    "charge_pulse": {
        "family": "charge",
        "intent": "Seamless held-charge loop; first and last samples meet continuously.",
        "loop": True,
        "placement": "charge_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 68,
    },
    "release_ring": {
        "family": "release",
        "intent": "Radial release/shock ring for charge completion, teleport, shield pop, or pulse.",
        "loop": False,
        "placement": "effect_origin",
        "orientation": "radial",
        "mirror_x": False,
        "blend_mode_hint": "alpha_or_additive",
        "nominal_diameter_px": 108,
    },
    "confetti_burst": {
        "family": "celebration",
        "intent": "A paper pop with tumbling confetti and curling streamers for a stage trick, reward, or celebration.",
        "loop": False,
        "placement": "effect_origin",
        "orientation": "world_or_gravity_up",
        "mirror_x": False,
        "rotate_safe": False,
        "blend_mode_hint": "alpha",
        "tint_policy_hint": "preserve_authored_colors",
        "nominal_diameter_px": 108,
    },
    "soda_burst": {
        "family": "carbonated_liquid",
        "intent": "Radial pressure release of fizzy liquid, spreading wet sheets, foam, and falling droplets.",
        "loop": False,
        "placement": "effect_origin",
        "orientation": "world_or_gravity_up",
        "mirror_x": False,
        "rotate_safe": False,
        "blend_mode_hint": "alpha",
        "nominal_diameter_px": 108,
    },
    "soda_geyser": {
        "family": "carbonated_liquid",
        "intent": "A finite upward eruption from a surface vent, with a sustained jet, foamy crest, shutoff, and falling spray.",
        "loop": False,
        "placement": "surface_contact",
        "orientation": "align_negative_y_to_surface_normal",
        "mirror_x": False,
        "rotate_safe": False,
        "blend_mode_hint": "alpha",
        "nominal_span_px": 104,
    },
}


def _origin_for(anim: str) -> tuple[float, float]:
    if anim == "soda_geyser":
        return 64.0, 110.0
    if anim == "landing_puff":
        return 64.0, 89.0
    if anim == "skid_puff":
        return 88.0, 88.0
    if anim == "wall_kick_puff":
        return 28.0, 66.0
    if anim in {"muzzle_flash", "energy_release"}:
        return 24.0, 64.0
    if anim == "beam_impact":
        return 47.0, 64.0
    return 64.0, 64.0


def _impact(c: Effect, p: float, origin: Point, kind: str) -> None:
    q = _ease_out(p)
    # The contact flash decays before the flying fragments. Do not scale a
    # static star for the entire duration of a hit.
    flash = fade(p, .12, .58)
    if kind == "hit_energy":
        c.glow(origin, 27-12*q, BLUE, .55*flash)
        c.ring(origin, 12+34*q, 4.2*(1-.72*q), BLUE, fade(p,.35), phase=.7+p*.8, core=CYAN, ripple=2.)
        c.ring(origin, 7+25*q, 2.2, VIOLET, .7*fade(p,.28), phase=-p, count=4, core=PINK)
        for i in range(7):
            a = i*math.tau/7 + .25
            points = [origin] + [polar(origin, a+.11*math.sin(j*2.3+i), (10+21*q)*j/4) for j in range(1,5)]
            c.bolt(points, 2.2, CYAN, flash, WHITE)
        sparks(c,origin,p,seed=44,count=13,speed=100,gravity=0,colors=(CYAN,PINK,BLUE),alpha=.95,length=10)
        c.glint(origin, 14*(1-.65*q), CYAN, flash, angle=.4, arms=4)
        return
    if kind == "hit_metal":
        # Bright short tungsten-white core, then hot metal fragments.
        c.glow(origin, 20, CYAN, .30*flash)
        c.glint(origin, 31*(1-.60*q), CYAN, flash, angle=-.36, aspect=.63)
        for a in (-2.85,.31):
            c.arc(origin, 10+31*q, a, 1.05, 1.8*(1-.6*q), (173,205,224), .8*fade(p,.3), core=WHITE)
        sparks(c,origin,p+.04,seed=64,count=22,speed=122,angle=-.75,spread=2.6,
               gravity=15,colors=(WHITE,GOLD,ORANGE),length=24,size=1.45)
        sparks(c,origin,p+.025,seed=65,count=7,speed=100,angle=2.2,spread=1.3,
               gravity=9,colors=(WHITE,CREAM,GOLD),length=19,size=1.1)
        return
    hard = kind == "hit_hard"
    radius = (44 if hard else 26)*(.66+.34*q)
    c.glow(origin, radius*.72, GOLD if hard else CREAM, .38*flash)
    # Irregular widening crescents cross at the contact. Use fewer, broader
    # blades for a soft hit; the hard hit has a strong diagonal axis.
    for i, a in enumerate((-.55,2.59,1.10,4.03,5.0) if hard else (-.35,2.2,4.1)):
        r = radius*(1 if i<2 else .64+.08*math.sin(i))
        path = [origin,polar(origin,a-.22,r*.26),polar(origin,a-.12,r*.60),polar(origin,a+.16,r)]
        width = (7.6 if hard else 6.1)*(1-.6*q)*(1 if i<2 else .76)
        c.ribbon(path,[width*.80,width,width*.47,.05],ORANGE if hard else (230,142,88),flash,core=CREAM,core_ratio=.58)
    c.glint(origin, radius*.50, GOLD if hard else CREAM, flash, angle=-.55, aspect=.50)
    sparks(c,origin,p+.025,seed=17 if hard else 18,count=15 if hard else 7,
           speed=111 if hard else 70,gravity=8,colors=(GOLD,CREAM,ORANGE),length=14 if hard else 7,size=1.5 if hard else 1.1)


def _dust(c: Effect, p: float, origin: Point, kind: str) -> None:
    ox, oy = origin
    q = _ease_out(p)
    opacity = fade(p,.38)
    if kind == "wall_kick_puff":
        lobes = [Billow((ox+3+q*43*(.65+.35*part.speed), oy+math.sin(part.angle)*(8+q*19)),
                        (5+6*q)*part.size, (4+7*q)*part.size, 1-.3*q)
                 for part in particles(13,10,0.,2.2)]
        c.cloud(lobes,DUST,phase=3*p,detail=1.5,opacity=.95*opacity,threshold=.13)
        sparks(c,origin,p+.04,seed=12,count=10,speed=82,angle=0,spread=1.4,gravity=0,
               colors=(DUST[2],DUST[3]),alpha=.68*opacity,length=7,size=1.)
        return
    sides = (-1,1) if kind == "landing_puff" else (-1,)
    lobes = []
    for side in sides:
        # Large leading billows roll outward with finer dust behind them.
        for i, part in enumerate(particles(20+side,9)):
            dist = (4+3.0*i) * (.25+.75*q) + (7+1.1*i)*q
            if kind == "skid_puff":
                dist *= 1.28
            x = ox + side*dist
            # Every second billow curls up; the ones between hold the ground.
            r = (5.2 + 4.6*q) * part.size
            y = oy - r*(.48+.40*q) - (6.5*q*part.tone if i % 2 else 0.)
            lobes.append(Billow((x,y),r*(1.0+.2*q),r*(.95+.15*q), .75+.25*part.tone))
        for i, part in enumerate(particles(32+side,7, -math.pi/2+side*1.02,1.0)):
            a = p + .025
            x,y = trajectory(origin,part,a,85,gravity=19)
            if y < oy-1:
                r = part.size*(1.0+.6*(1-q))
                c.ellipse((x,y),r,r*.72,DUST[2+i%2],opacity*.72)
    c.cloud(lobes,DUST,phase=p*3,detail=1.45,opacity=.96*opacity,threshold=.13,ground=oy)
    # A few moving grain streaks, not a cast shadow under the dust.
    for side in sides:
        for i in range(4):
            x = ox+side*(7+i*6+q*(14+i*3))
            c.ribbon([(x-side*(5+5*q),oy-1.7-i*.65),(x,oy-1.7-i*.65)], [.05,.9],DUST[3],.62*opacity)


def _poof(c: Effect, p: float, origin: Point, kind: str) -> None:
    magic = kind == "poof_magic"
    radius = {"poof_small":31.,"poof_large":46.,"poof_magic":43.}[kind]
    if magic:
        c.glow(origin, radius*.75, VIOLET, .48*fade(p,.36))
    cloud_burst(c,origin,p,radius,palette=MAGIC if magic else DUST,seed=52 if magic else 51,
                rise=4,aspect=.85,opacity=.93*fade(p,.43),count=12,detail=1.7)
    if magic:
        for i in range(3):
            c.arc(origin, 8+radius*.83*_ease_out(p), i*math.tau/3+p*2.4, 1.52, 2.7*(1-.7*p),
                  (BLUE,VIOLET,CYAN)[i], .92*fade(p,.55), core=WHITE)
        for i, part in enumerate(particles(51,7)):
            pt=trajectory(origin,part,p+.09,98,gravity=0)
            c.glint(pt, (2.2+2.7*part.size)*math.sin(math.pi*clamp(p+.14)),CREAM if i%3==0 else CYAN,fade(p,.5),angle=part.angle)


def _glint(c: Effect,p: float,origin: Point,pickup: bool) -> None:
    pulse=math.sin(math.pi*clamp(p))**.8
    c.glow(origin,19 if pickup else 16,GOLD if pickup else CYAN,.55*pulse)
    c.glint(origin,(27 if pickup else 30)*pulse,GOLD if pickup else CYAN,pulse,angle=.14+(.6*p if pickup else 0),aspect=.76)
    if pickup:
        for i, part in enumerate(particles(73,5)):
            pt=polar(origin,part.angle,12+30*_ease_out(p))
            local=clamp((p-part.delay)/.84)
            c.glint(pt, (5.8+2*part.size)*math.sin(math.pi*local),CREAM if i%2 else CYAN,pulse,angle=part.angle)


def _jet(c: Effect,p: float,origin: Point,magic: bool) -> None:
    ox,oy=origin
    q=_ease_out(p)
    strength=fade(p,.11 if magic else .03,.79 if magic else .69)
    length=(61+29*q) if magic else (87-35*q)
    half=(13+7*math.sin(math.pi*p)) if magic else (20-11*q)
    color,hot,outer=(CYAN,WHITE,BLUE) if magic else (GOLD,WHITE,ORANGE)
    c.glow((ox+length*.22,oy),half*1.8,color,.6*strength,aspect=.78)
    # Three continuous gas tongues fan out, narrow, and break into streaks.
    for i in range(5):
        side=(i-2)/2
        reach=length*(1-.28*abs(side))
        pts=[]; widths=[]
        for j in range(17):
            u=j/16
            x=ox+reach*u
            y=oy+side*half*math.sin(math.pi*u*.80)+math.sin(u*5.4+i*.9+p*4)*half*.12*u
            pts.append((x,y))
            widths.append(max(.05,half*(.23+.35*(1-abs(side)))*math.sin(math.pi*u)**.66*(1-.54*q)))
        c.ribbon(pts,widths,outer,strength*(.85 if i%2 else .69),core=color,core_ratio=.64)
        if i in (1,2,3):
            c.ribbon(pts,[w*.24 for w in widths],hot,.91*strength)
    c.arc((ox+2,oy), 8+16*q, -1.3,2.6,2.4*(1-.6*q),color,.78*fade(p,.30),aspect=1.05,core=hot)
    sparks(c,origin,p+.035,seed=91 if magic else 92,count=14,speed=134 if magic else 115,
           angle=0,spread=.84,gravity=0,colors=(color,hot,outer),alpha=fade(p,.38),length=19,size=1.4)


def _beam_impact(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p)
    opacity=fade(p,.24)
    c.glow(origin,20,CYAN,.55*opacity)
    for i, part in enumerate(particles(93,9,0.,2.5)):
        length=(14+47*q)*part.speed
        pts=[origin]+[polar(origin,part.angle+.12*math.sin(j*2+i+p*3),length*j/5) for j in range(1,6)]
        c.bolt(pts, (2.1+part.size)*fade(p,.3), VIOLET if i%3==0 else BLUE, opacity, CYAN)
    c.arc(origin,9+29*q,-1.45,2.9,3.6*(1-.65*q),BLUE,opacity,aspect=1.15,core=CYAN)
    c.glint(origin,19*(1-.54*q),CYAN,fade(p,.15,.6),angle=.23,aspect=1.35)
    sparks(c,origin,p+.04,seed=94,count=15,speed=96,angle=0,spread=2.5,gravity=0,colors=(CYAN,WHITE,PINK),length=12,size=1.4)


def _charge(c: Effect,p: float,origin: Point,hold: bool) -> None:
    q=smoothstep(p)
    phase=math.tau*p
    pulse=.5+.5*math.cos(phase) if hold else q
    core=10+2*pulse if hold else 3+8*q
    reach=28+2*pulse if hold else 48-20*q
    # Integral phase rotations and periodic size changes keep the held loop
    # continuous across its last-to-first frame boundary.
    c.glow(origin,core*2.7,BLUE,.64)
    for i in range(3):
        pts=[]; widths=[]
        for j in range(33):
            u=j/32
            a=(phase if hold else phase*.7)+i*math.tau/3+u*3.2
            r=core+(reach-core)*u**.84
            pts.append(polar(origin,a,r, .91))
            widths.append((2.4+.8*pulse)*math.sin(math.pi*u)**.68+.04)
        c.ribbon(pts,widths,(BLUE,VIOLET,CYAN)[i],.88,core=CYAN if i!=1 else PINK)
    c.ellipse(origin,core,core,BLUE,.91)
    c.glow(origin,core*1.1,CYAN,.90)
    c.glint(origin,core*1.05,CYAN,1.,angle=0.,aspect=.9)
    for i, part in enumerate(particles(91,6)):
        a=phase+part.angle
        r=reach+4*math.sin(phase+i) if hold else lerp(49+5*part.speed,reach-5,q)
        pt=polar(origin,a,r)
        c.glint(pt,3.5+part.size,CYAN if i%3 else CREAM,.9,angle=a)


def _release_ring(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p)
    opacity=fade(p,.33)
    c.ring(origin,9+44*q,5.0*(1-.80*q),BLUE,opacity,phase=.28+p*.5,core=CYAN,ripple=1.4)
    c.ring(origin,6+35*q,2.1*(1-.55*q),VIOLET,.74*opacity,phase=-p*.8,count=4,core=PINK)
    sparks(c,origin,p+.045,seed=99,count=10,speed=115,gravity=0,colors=(WHITE,CYAN,BLUE),alpha=.85,length=11,size=1.1)
    c.glint(origin,13*(1-q),CYAN,fade(p,.02,.40),angle=.1)


def _paint_action(c: Effect, anim: str, p: float) -> None:
    origin=_origin_for(anim)
    if anim.startswith("hit_"):
        _impact(c,p,origin,anim)
    elif anim in {"landing_puff","skid_puff","wall_kick_puff"}:
        _dust(c,p,origin,anim)
    elif anim.startswith("poof_"):
        _poof(c,p,origin,anim)
    elif anim in {"four_point_glint","pickup_twinkle"}:
        _glint(c,p,origin,anim=="pickup_twinkle")
    elif anim in {"muzzle_flash","energy_release"}:
        _jet(c,p,origin,anim=="energy_release")
    elif anim=="beam_impact":
        _beam_impact(c,p,origin)
    elif anim in {"charge_start","charge_pulse"}:
        _charge(c,p,origin,anim=="charge_pulse")
    elif anim=="release_ring":
        _release_ring(c,p,origin)
    elif anim=="confetti_burst":
        paint_confetti_burst(c,p,origin)
    elif anim=="soda_burst":
        paint_soda_burst(c,p,origin)
    elif anim=="soda_geyser":
        paint_soda_geyser(c,p,origin)
    else:
        raise ValueError(f"unknown animation: {anim}")


def _frame_progress(anim: str, frame_idx: int, nframes: int) -> float:
    if anim == "charge_pulse":
        # Periodic samples around [0, 1); do not duplicate 0 at the end.
        return frame_idx / max(1, nframes)
    return frame_idx / max(1, nframes - 1)


def _phase(anim: str, p: float) -> str:
    if anim == "charge_pulse":
        return "hold"
    if anim == "charge_start":
        return "converge" if p < 0.75 else "settle"
    if anim in {"landing_puff", "skid_puff", "wall_kick_puff", "poof_small", "poof_large", "poof_magic"}:
        if p < 0.28:
            return "form"
        if p < 0.62:
            return "spread"
        return "dissipate"
    if anim in {"four_point_glint", "pickup_twinkle"}:
        return "brighten" if p < 0.5 else "fade"
    if anim == "release_ring":
        return "expand" if p < 0.55 else "dissipate"
    if anim == "confetti_burst":
        return "pop" if p < 0.15 else "disperse" if p < 0.65 else "flutter_fade"
    if anim == "soda_burst":
        return "rupture" if p < 0.15 else "spray" if p < 0.62 else "dissipate"
    if anim == "soda_geyser":
        return "erupt" if p < .17 else "jet" if p < .40 else "fallout"
    if p < 0.18:
        return "impact"
    if p < 0.58:
        return "follow_through"
    return "dissipate"


def _intensity(anim: str, p: float) -> float:
    if anim == "charge_pulse":
        return round(0.72 + 0.20 * (0.5 + 0.5 * math.sin(math.tau * p)), 4)
    if anim == "charge_start":
        return round(lerp(0.3, 1.0, smoothstep(p)), 4)
    if anim in {"four_point_glint", "pickup_twinkle"}:
        return round(math.sin(math.pi * p) ** 0.72, 4)
    return round(1.0 - 0.72 * smoothstep(p), 4)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _frame_progress(anim, frame_idx, nframes)
    # Every one-shot ends fully clear. This is authored playback behavior, not
    # a cleanup performed by the runtime.
    if anim != "charge_pulse" and frame_idx == nframes - 1:
        return Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))

    c = Effect(FRAME_SIZE)
    _paint_action(c, anim, p)
    return c.finish()


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    p = _frame_progress(anim, frame_idx, nframes)
    ox, oy = _origin_for(anim)
    anchors = {"origin": {"x": ox, "y": oy}}
    if EFFECT_SPECS[anim]["placement"] in {"contact_point", "surface_contact"}:
        anchors["contact"] = {"x": ox, "y": oy}
    if EFFECT_SPECS[anim]["placement"] == "emitter_socket":
        anchors["emitter"] = {"x": ox, "y": oy}
    return {
        "anchors": anchors,
        # Human-/tool-facing author notes. The current RON emitter intentionally
        # preserves anchors only; see the companion authoring YAML for the
        # proposed contract and promotion guidance.
        "effect": {
            "family": EFFECT_SPECS[anim]["family"],
            "phase": _phase(anim, p),
            "progress": round(p, 4),
            "intensity_hint": _intensity(anim, p),
            "clear_frame": bool(anim != "charge_pulse" and frame_idx == nframes - 1),
        },
    }


def _frame_notes(anim: str, nframes: int) -> List[dict]:
    return [
        {
            "frame": i,
            "phase": _phase(anim, _frame_progress(anim, i, nframes)),
            "progress": round(_frame_progress(anim, i, nframes), 4),
            "intensity_hint": _intensity(anim, _frame_progress(anim, i, nframes)),
            "clear_frame": bool(anim != "charge_pulse" and i == nframes - 1),
        }
        for i in range(nframes)
    ]


def _authoring_document() -> dict:
    rows = {name: (frames, duration_ms) for name, frames, duration_ms in ROWS}
    animations = {}
    for name, spec in EFFECT_SPECS.items():
        nframes, duration_ms = rows[name]
        animations[name] = {
            **spec,
            "frame_count": nframes,
            "frame_duration_ms": duration_ms,
            "total_duration_ms": nframes * duration_ms,
            "origin_anchor": "origin",
            "frames": _frame_notes(name, nframes),
        }
    return {
        "schema": "ambition.sprite_vfx_authoring",
        "schema_version": 1,
        "target": TARGET_NAME,
        "status": "authoring_hints_not_yet_runtime_contract",
        "coordinate_space": "logical_frame_pixels; manifest anchors are translated through auto-crop/trim",
        "author_owned_fields": [
            "animation timing",
            "origin/contact/emitter anchors",
            "loop intent",
            "direction/orientation intent",
            "mirror allowance",
            "visual phase and relative intensity",
            "suggested compositing family",
            "nominal authored visual span",
        ],
        "runtime_promotion_notes": [
            "The current SheetRecord RON preserves frame anchors but not the arbitrary frame effect payload.",
            "Treat anchors and row duration as authoritative immediately; do not re-measure pivots from alpha bounds.",
            "If loop/orientation/blend hints become useful across multiple effects, promote them into a generic sprite-effect runtime schema rather than hard-coding animation names.",
            "Blend mode values are visual intent, not a requirement: alpha remains a valid fallback on render backends without additive material support.",
            "Directional rows are authored with +X as forward. Mirror or rotate the whole effect around the origin anchor; do not mirror individual packed frame rectangles by hand.",
            "One-shot rows end in a transparent clear frame. charge_pulse is intentionally periodic and should loop until a gameplay/presentation cue advances to release.",
        ],
        "animations": animations,
    }


def write_authoring_sidecar(out_dir: Path) -> Path:
    path = out_dir / AUTHORING_FILE
    path.write_text(safe_dump(_authoring_document(), sort_keys=False, width=120), encoding="utf8")
    return path


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        fx=FX,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        # The game draws every effect as the same square. A crop to the widest
        # effect would stretch them all whenever one of them changes shape.
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
    )
    authoring = write_authoring_sidecar(out_dir)
    return [
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        authoring,
        outputs["preview"],
        outputs["canonical"],
        outputs["canonical_transparent"],
    ]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        _draw_frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
        crop_margin=5,
    )
