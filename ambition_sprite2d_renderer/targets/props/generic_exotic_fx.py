"""Procedural sprites for reusable specialty presentation VFX.

This third generic VFX catalog deliberately explores visual grammars not covered
by ``generic_action_fx`` or ``generic_world_fx``: smoke and gas, slime and acid,
sonic and psychic marks, time distortion, ritual/rune magic, mechanical debris,
loot punctuation, vegetation/spores, sand, and shadow wisps.

The module is authored content only. Runtime integration belongs to the game and
presentation layers. Current sheet metadata carries authoritative frame timing
and placement anchors. The companion ``*_authoring.yaml`` publishes additional
author-owned semantics that are intentionally non-binding until repeated use
justifies promotion into a generic engine VFX schema.

Conventions:
* one-shots end on a deliberately clear frame;
* loops are periodic over [0, 1) and do not contain a clear terminal frame;
* directional effects author +X as forward;
* placement anchors are semantic pivots, not alpha-bound guesses;
* visual motion is authored in local effect space so presentation may rotate the
  whole sprite into a gravity-relative or surface-relative frame later.
"""

from __future__ import annotations

import math
import random
from functools import partial
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.fx_motion import (
    BLUE, CREAM, CYAN, GOLD, ORANGE, PINK, VIOLET, WHITE as LIGHT,
    POISON, SAND, SMOKE, STEAM, Billow, Effect, cloud_burst,
    fade, particles, polar, sparks, trajectory,
)
from ambition_sprite2d_renderer.core.draw import blending_draw

from ambition_sprite2d_renderer.authoring.rig import lerp as _lerp, lerp, clamp, smoothstep, tube_outline
from ...authoring.sheet_build import build_sheet, write_canonical
from ...yaml_io import safe_dump

RGBA = Tuple[int, int, int, int]
Point = Tuple[float, float]

TARGET_NAME = "generic_exotic_fx"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.generic_exotic.<row>`; it is
# decoded at boot. Each frame owns its opacity; do not fade it a second time.
FX = {"cue_family": "generic_exotic", "residency": "Core", "fade": "InItsFrames"}
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
    AUTHORING_FILE,
)
FRAME_SIZE = (128, 128)
SUPER = 4

# Frame duration is authored content. Faster mechanical/sonic marks read as
# snap; smoke, growth, and ritual effects breathe longer.
ROWS: List[Tuple[str, int, int]] = [
    ("smoke_puff", 9, 58),
    ("smoke_column", 12, 74),
    ("steam_vent", 10, 58),
    ("poison_cloud", 12, 78),
    ("acid_sizzle", 9, 50),
    ("slime_splat", 8, 48),
    ("goo_bubble_pop", 8, 46),
    ("sonic_boom", 8, 38),
    ("sonic_ripple", 10, 44),
    ("psychic_pulse", 9, 48),
    ("confusion_swirl", 12, 72),
    ("rewind_echo", 10, 52),
    ("time_shatter", 9, 46),
    ("digital_departure", 12, 38),
    ("digital_arrival", 12, 38),
    ("rune_circle", 12, 70),
    ("rune_burst", 9, 48),
    ("magic_seal_break", 10, 50),
    ("loot_burst", 9, 48),
    ("gear_scatter", 9, 42),
    ("vine_sprout", 11, 64),
    ("petal_burst", 10, 54),
    ("spore_puff", 11, 70),
    ("sand_burst", 9, 48),
    ("sand_whorl", 12, 70),
    ("shadow_wisp", 12, 76),
    ("ward_trace", 10, 48),
    ("ward_pulse", 8, 24),
]

LOOPS = {
    "smoke_column",
    "poison_cloud",
    "confusion_swirl",
    "rune_circle",
    "sand_whorl",
    "shadow_wisp",
}

WHITE = (255, 252, 239, 255)  # Shared rescue-portal color.

ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_generic_exotic_fx",
        "display_name": "Generic Exotic FX",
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


def _spec(
    family: str,
    intent: str,
    *,
    loop: bool = False,
    placement: str = "effect_origin",
    orientation: str = "radial",
    mirror_x: bool = False,
    rotate_safe: bool = True,
    blend: str = "alpha",
    layer: str = "over_world",
    attachment: str = "world_locked_after_spawn",
    tint: str = "preserve_palette_preferred",
    size: int = 100,
) -> dict:
    return {
        "family": family,
        "intent": intent,
        "loop": loop,
        "placement": placement,
        "orientation": orientation,
        "mirror_x": mirror_x,
        "rotate_safe": rotate_safe,
        "blend_mode_hint": blend,
        "layer_hint": layer,
        "attachment_hint": attachment,
        "tint_policy_hint": tint,
        "nominal_span_px": size,
    }


EFFECT_SPECS: Dict[str, dict] = {
    "smoke_puff": _spec(
        "smoke",
        "Single expanding cartoon smoke puff for destruction, footsteps, machinery, or obscured disappearance.",
        placement="surface_contact",
        orientation="surface_normal_or_world_up",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=100,
    ),
    "smoke_column": _spec(
        "smoke",
        "Continuous rising smoke stack for fires, damaged machines, vents, chimneys, or environmental ambience.",
        loop=True,
        placement="emitter_socket",
        orientation="gravity_up_or_emitter_up",
        mirror_x=True,
        attachment="follow_source",
        tint="safe_to_tint",
        size=92,
    ),
    "steam_vent": _spec(
        "vapor",
        "Forceful directional steam jet for vents, pressure releases, hot machinery, or cold breath-like vapor.",
        placement="emitter_socket",
        orientation="positive_x_is_forward",
        mirror_x=True,
        blend="alpha_or_additive",
        attachment="follow_source_optional",
        tint="safe_to_tint",
        size=106,
    ),
    "poison_cloud": _spec(
        "hazard_gas",
        "Breathing toxic cloud for poison status, hazardous rooms, spores, alchemy, or cartoon stink gas.",
        loop=True,
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        rotate_safe=True,
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=108,
    ),
    "acid_sizzle": _spec(
        "corrosive",
        "Surface-local fizz and popping droplets for acid contact, corrosion, hot chemistry, or dissolving matter.",
        placement="surface_contact",
        orientation="surface_normal",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="preserve_palette_preferred",
        size=92,
    ),
    "slime_splat": _spec(
        "goo",
        "Flattening wet splat for slime projectiles, goo impacts, paint-like hazards, or squishy enemies.",
        placement="surface_contact",
        orientation="surface_normal",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=106,
    ),
    "goo_bubble_pop": _spec(
        "goo",
        "Elastic bubble swell and pop for slime, potion vats, swamp ambience, goo creatures, or viscous projectiles.",
        placement="effect_origin",
        orientation="radial",
        attachment="follow_source_optional",
        tint="safe_to_tint",
        size=78,
    ),
    "sonic_boom": _spec(
        "sonic",
        "Directional compressed wavefront for loud attacks, supersonic motion, roars, cannons, or shock blasts.",
        placement="effect_origin",
        orientation="positive_x_is_forward",
        mirror_x=True,
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=116,
    ),
    "sonic_ripple": _spec(
        "sonic",
        "Concentric traveling wave rings for resonance, sonar, music attacks, bells, or environmental pulses.",
        placement="effect_origin",
        orientation="positive_x_is_forward",
        mirror_x=True,
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=112,
    ),
    "psychic_pulse": _spec(
        "psychic",
        "Radial mind-energy flare for telekinesis, psionics, awareness bursts, mind control, or occult pressure.",
        placement="entity_origin",
        orientation="radial",
        blend="alpha_or_additive",
        attachment="follow_source_optional",
        tint="safe_to_tint",
        size=108,
    ),
    "confusion_swirl": _spec(
        "status_negative",
        "Looping crooked orbit marks for confusion, drunkenness, hypnosis, disorientation, or cartoon daze.",
        loop=True,
        placement="feature_point",
        orientation="screen_or_world_aligned",
        attachment="follow_source",
        tint="safe_to_tint",
        size=86,
    ),
    "rewind_echo": _spec(
        "time",
        "Layered backward-moving echoes for rewind, undo, temporal recall, rollback, or time-step abilities.",
        placement="entity_origin",
        orientation="positive_x_is_forward",
        mirror_x=True,
        blend="alpha_or_additive",
        layer="behind_source",
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=112,
    ),
    "time_shatter": _spec(
        "time",
        "Broken clock/radial glass motif for time stop ending, timeline fracture, paradox, or temporal impact.",
        placement="effect_origin",
        orientation="radial",
        blend="alpha_or_additive",
        tint="preserve_palette_preferred",
        size=112,
    ),
    "digital_departure": _spec(
        "phase_magic",
        "A narrow broken sigil and vertical code strands dissolve at a teleport origin.",
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=80,
    ),
    "digital_arrival": _spec(
        "phase_magic",
        "A narrow broken sigil and vertical code strands assemble at a teleport destination.",
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=80,
    ),
    "rune_circle": _spec(
        "ritual_magic",
        "Looping geometric seal for casting, summoning, wards, checkpoints, portals, or persistent magical fields.",
        loop=True,
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        attachment="follow_source_optional",
        tint="safe_to_tint",
        size=104,
    ),
    "rune_burst": _spec(
        "ritual_magic",
        "Runic symbols thrown outward from a cast, spell completion, magical hit, or artifact activation.",
        placement="effect_origin",
        orientation="radial",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=112,
    ),
    "ward_trace": _spec(
        "ritual_magic",
        "Show the boundary of a ward before its pulse.",
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=104,
    ),
    "ward_pulse": _spec(
        "ritual_magic",
        "Light the ward boundary during contact.",
        placement="effect_origin",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=104,
    ),
    "magic_seal_break": _spec(
        "ritual_magic",
        "Cracking segmented seal for broken wards, dispels, lock removal, barrier failure, or cursed objects.",
        placement="effect_origin",
        orientation="radial",
        blend="alpha_or_additive",
        tint="safe_to_tint",
        size=114,
    ),
    "loot_burst": _spec(
        "reward",
        "Playful celebratory burst of stars, diamonds, and rays for loot, rare drops, rewards, or discoveries.",
        placement="feature_point",
        orientation="screen_or_world_aligned",
        blend="alpha_or_additive",
        tint="preserve_palette_preferred",
        size=108,
    ),
    "gear_scatter": _spec(
        "mechanical_debris",
        "Stylized gears, screws, and metal chips scattering from robotic impacts, machine breaks, or repairs.",
        placement="effect_origin",
        orientation="radial",
        attachment="world_locked_after_spawn",
        tint="preserve_palette_preferred",
        size=108,
    ),
    "vine_sprout": _spec(
        "nature_growth",
        "Fast curling plant growth for nature magic, healing flora, traps, environmental changes, or roots.",
        placement="surface_contact",
        orientation="surface_normal_or_gravity_up",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="preserve_palette_preferred",
        size=96,
    ),
    "petal_burst": _spec(
        "nature_particles",
        "Radial flower-petal flourish for nature magic, charming hits, healing, seasonal ambience, or celebration.",
        placement="effect_origin",
        orientation="radial",
        tint="preserve_palette_preferred",
        size=106,
    ),
    "spore_puff": _spec(
        "nature_particles",
        "Soft cloud plus drifting motes for mushrooms, pollen, spores, dusty plants, or magical forest ambience.",
        placement="surface_contact",
        orientation="gravity_up_or_surface_normal",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=100,
    ),
    "sand_burst": _spec(
        "granular",
        "Low sweeping sand eruption for impacts on dunes, burrowing, earth magic, dry debris, or desert movement.",
        placement="surface_contact",
        orientation="surface_normal",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="preserve_palette_preferred",
        size=108,
    ),
    "sand_whorl": _spec(
        "granular",
        "Looping miniature dust-devil spiral for desert ambience, wind magic, sand traps, or cursed dust.",
        loop=True,
        placement="effect_origin",
        orientation="gravity_up_or_world_up",
        mirror_x=True,
        attachment="world_locked_after_spawn",
        tint="safe_to_tint",
        size=92,
    ),
    "shadow_wisp": _spec(
        "shadow",
        "Looping soft dark flame/wisp for hauntings, curses, stealth, void energy, or shadowy environment dressing.",
        loop=True,
        placement="emitter_socket",
        orientation="gravity_up_or_emitter_up",
        mirror_x=True,
        blend="alpha_or_multiply",
        attachment="follow_source_optional",
        tint="safe_to_tint",
        size=78,
    ),
}


def _ease_out(x: float) -> float:
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


# The rescue portal imports these logical-coordinate paint helpers. Keep its
# existing 4x scale and drawing behavior independent of the new FX painters.
def _sc(v: float) -> int:
    return round(v * SUPER)


def _pt(p: Point) -> Tuple[int, int]:
    return (_sc(p[0]), _sc(p[1]))


def _ellipse(img: Image.Image, box: Sequence[float], *, fill: RGBA | None = None, outline: RGBA | None = None, width: float = 1.0) -> None:
    d = blending_draw(img)
    b = tuple(_sc(x) for x in box)
    d.ellipse(b, fill=fill, outline=outline, width=max(1, _sc(width)))


def _line(img: Image.Image, points: Sequence[Point], *, fill: RGBA, width: float = 1.0, joint: str = "curve") -> None:
    d = blending_draw(img)
    d.line([_pt(p) for p in points], fill=fill, width=max(1, _sc(width)), joint=joint)


def _polygon(img: Image.Image, points: Sequence[Point], *, fill: RGBA | None = None, outline: RGBA | None = None, width: float = 1.0) -> None:
    d = blending_draw(img)
    pts = [_pt(p) for p in points]
    d.polygon(pts, fill=fill)
    if outline is not None:
        d.line(pts + [pts[0]], fill=outline, width=max(1, _sc(width)), joint="curve")


# The following painters use logical pixels and a sampled time in [0, 1].
# The origin is the published anchor, not the center of the alpha bounds.

GREEN = (67, 142, 61)
LIME = (179, 230, 78)
ACID = (222, 255, 107)
MINT = (167, 238, 167)
PETAL = (235, 104, 147)
PETAL_HI = (255, 211, 221)
STEEL = (159, 185, 196)
STEEL_DARK = (74, 88, 103)
BRASS = (180, 118, 58)
INK = (34, 35, 47)
SHADOW_PALETTE = ((21, 20, 29), (43, 41, 55), (79, 76, 94), (153, 148, 168))


def _smoke_puff(c: Effect, p: float, origin: Point) -> None:
    x,y=origin
    q=_ease_out(p)
    cloud_burst(c,(x,y-6),p,47,palette=SMOKE,seed=11,rise=18,aspect=.72,
                opacity=.94*fade(p,.48),count=15,ground=y,detail=1.75)
    # A few detached puffs continue rising after the main volume spreads.
    lobes=[Billow((x+side*(9+27*q),y-12-26*q),4+6*q,4+5*q,.82) for side in (-1,1)]
    c.cloud(lobes,SMOKE,phase=p*4,detail=.9,opacity=.62*fade(p,.43),threshold=.18,texture=.5)


def _smoke_column(c: Effect, p: float, origin: Point) -> None:
    x,y=origin
    phase=math.tau*p
    lobes=[Billow((x,y-3),5,7,.92)]
    for i in range(10):
        age=(p+i/10)%1.
        # Smoothly birth a new puff and extinguish it before wrapping.
        weight=math.sin(math.pi*age)**.82
        sway=math.sin(age*5.8-phase)*age*8.0 + 7*age*age
        r=5+12*age
        lobes.append(Billow((x+sway,y-5-77*age),r,r*.87,weight))
    c.cloud(lobes,SMOKE,phase=phase,detail=1.8,opacity=.83,threshold=.14,texture=.6)


def _steam_vent(c: Effect, p: float, origin: Point) -> None:
    x,y=origin
    q=_ease_out(p)
    strength=fade(p,.53)
    lobes=[Billow((x+2,y),5,5,.85*fade(p,.12,.65))]
    for i,part in enumerate(particles(23,13,0,1.3)):
        age=clamp(p+.08-part.delay)
        dist=(6+5.3*i)*(0.23+.77*q)
        r=(3.5+5.5*q)*(1+.2*i/12)*part.size
        lobes.append(Billow((x+dist,y+math.sin(i*2.1+p*5)*(1+8*q*i/12)),
                            r*1.6,r*.80,(.72+.28*part.tone)*fade(age,.72,1.0)))
    c.cloud(lobes,STEAM,phase=p*4.8,detail=1.45,opacity=.87*strength,threshold=.14,softness=.16)
    for i in range(4):
        u=clamp(q*.92-i*.055)
        pts=[(x+7+i*3,y+(i-1.5)*4),(x+23+u*31,y+(i-1.5)*7),
             (x+40+u*43,y+(i-1.5)*10+math.sin(i+p*3)*3)]
        c.ribbon(pts,[.12,1.0,.06],LIGHT,.45*strength)


def _poison_cloud(c: Effect, p: float, origin: Point) -> None:
    phase=math.tau*p
    lobes=[Billow(origin,26,17,.65)]
    for i,part in enumerate(particles(24,14)):
        a=part.angle+.2*math.sin(phase+i)
        r=25+6*math.sin(phase+part.angle*2)
        x,y=polar(origin,a,r,.65)
        lobes.append(Billow((x,y),13*part.size*(1+.16*math.sin(2*phase+i)),12*part.size,.8))
    c.cloud(lobes,POISON,phase=phase,detail=2.1,opacity=.88,threshold=.17)
    for i,part in enumerate(particles(25,13)):
        age=(p+i/13)%1.
        angle=part.angle+phase
        x,y=polar(origin,angle,20+23*part.speed,.52)
        y-=7*age
        r=1+1.1*part.size
        a=math.sin(math.pi*age)**1.1
        c.glow((x,y),r*3,ACID,.25*a)
        c.ellipse((x,y),r,r*.87,LIME,.80*a)
        c.ellipse((x-r*.24,y-r*.34),r*.30,r*.24,LIGHT,.7*a)


def _bubble(c: Effect, center: Point, r: float, alpha: float, stretch: float=1.) -> None:
    # A translucent membrane with a colored rim, a reflection and a caustic.
    c.ellipse(center,r,r*stretch,GREEN,.24*alpha)
    c.arc(center,r,.10,math.tau-.22,1.8,LIME,.87*alpha,aspect=stretch,core=ACID)
    c.arc(center,r*.83,3.43,1.35,2.1,MINT,.80*alpha,aspect=stretch,core=LIGHT)
    c.arc(center,r*.70,.20,1.65,1.45,GREEN,.68*alpha,aspect=stretch,core=LIME)
    x,y=center
    c.ellipse((x-r*.33,y-r*.48*stretch),r*.16,r*.10,LIGHT,.91*alpha)


def _drop(c: Effect, center: Point, radius: float, angle: float, color, highlight, alpha: float, length=1.7):
    # A coherent liquid bead with a tapered trailing end and a specular lobe.
    if alpha <= .003:
        return
    x,y=center
    pts=[polar(center,angle+math.pi,radius*length),polar(center,angle,radius*.22),polar(center,angle,radius)]
    c.ribbon(pts,[.05,radius,radius*.35],color,alpha,core=highlight,core_ratio=.45)
    c.ellipse((x-radius*.23,y-radius*.28),radius*.31,radius*.25,LIGHT,alpha*.74)


def _liquid_pool(c: Effect, origin: Point, p: float, *, rx: float, alpha: float, bright: bool):
    x,y=origin
    q=_ease_out(p)
    lobes=[]
    for i in range(9):
        u=(i-4)/4
        lobes.append(Billow((x+u*rx*.78,y-2.0-1.6*math.sin(i*2.6)),
                            max(3,rx*.23),3.3+1.5*math.sin(i*1.2+.5),.88))
    c.cloud(lobes,POISON if bright else (GREEN,(87,170,72),LIME,MINT),phase=p*3,
            detail=.8,opacity=alpha,threshold=.13,softness=.045,ground=y,texture=0.)
    # Reflected light on the liquid surface belongs to the liquid itself.
    for i in range(3):
        x0=x-rx*.57+i*rx*.40
        c.ribbon([(x0,y-3.4),(x0+rx*.14,y-4.0),(x0+rx*.29,y-3.2)],
                 [.08,.88,.10],ACID if bright else MINT,.8*alpha)


def _acid_sizzle(c: Effect,p: float,origin: Point) -> None:
    x,y=origin
    q=_ease_out(p); opacity=fade(p,.58)
    _liquid_pool(c,origin,p,rx=25+20*q,alpha=.83*opacity,bright=True)
    for i,part in enumerate(particles(35,10)):
        age=clamp((p-part.delay)/.79)
        xx=x+(i-4.5)*7.7*(.8+.2*q)
        height=(7+16*part.speed)*math.sin(math.pi*age)
        if age<.57:
            _bubble(c,(xx,y-5-height),2.5+2*part.size*age,opacity*math.sin(math.pi*clamp(age*1.8)),1.1)
        else:
            t=clamp((age-.57)/.43)
            for side in (-1,1):
                _drop(c,(xx+side*(1+6*t),y-6-height-5*t),1.1+part.size*.48,-math.pi/2+side*.5,GREEN,ACID,opacity*fade(t,.3))
    lobes=[Billow((x+u*29+3*math.sin(p*4+i),y-12-21*q),5+5*q,7+5*q,.72)
           for i,u in enumerate((-.7,.0,.6))]
    c.cloud(lobes,POISON,phase=p*3,detail=1.,opacity=.32*opacity,threshold=.15,texture=.4)


def _slime_splat(c: Effect,p: float,origin: Point) -> None:
    x,y=origin
    q=_ease_out(p); opacity=fade(p,.65)
    # A viscous mass flattens and its thick fingers rise then fall back.
    _liquid_pool(c,origin,p,rx=11+38*q,alpha=.96*opacity,bright=False)
    lift=math.sin(math.pi*clamp((p+.09)/.84))
    for i,part in enumerate(particles(36,9,-math.pi/2,math.pi*.92)):
        a=part.angle
        tip=polar((x,y-3),a,(16+35*q)*part.speed)
        tip=(tip[0],y-3+(tip[1]-y+3)*lift)
        mid=(lerp(x,tip[0],.60),y-5+(tip[1]-y)*.78)
        base=(lerp(x,tip[0],.22),y-4)
        w=(4.8+2*part.size)*(1-.50*q)
        c.ribbon([base,mid,tip],[w,w*.75,.2],GREEN,opacity,core=LIME,core_ratio=.73)
        c.ribbon([base,mid,tip],[w*.22,w*.18,.03],MINT,.78*opacity)
        if p>.14:
            pt=trajectory((x,y-5),part,p+.06,88,gravity=37)
            if pt[1]<y-3:
                _drop(c,pt,1.4+part.size*.9,a,GREEN,MINT,opacity*.88)


def _goo_bubble_pop(c: Effect,p: float,origin: Point) -> None:
    x,y=origin
    if p<.49:
        q=smoothstep(p/.49)
        r=9+21*q
        _bubble(c,(x,y+4-4*q),r,1.,1.10-.12*q+.06*math.sin(p*17))
        return
    q=clamp((p-.49)/.51)
    a=fade(q,.20)
    for i,part in enumerate(particles(38,11)):
        pt=polar(origin,part.angle,28+26*q*part.speed)
        _drop(c,(pt[0],pt[1]+6*q*q),2.5*part.size*(1-.43*q),part.angle,GREEN,LIME,a)
    c.ring(origin,28+9*q,2.7*(1-q),LIME,.78*a,phase=.43,count=5,core=ACID,ripple=1.9)


def _sonic(c: Effect,p: float,origin: Point,boom: bool) -> None:
    ox,oy=origin
    opacity=fade(p,.46 if boom else .63)
    n=3 if boom else 5
    # Each compressed front travels separately, with a broad leading edge and
    # a thinner low-pressure wake. Local +X is the direction of propagation.
    for i in range(n-1,-1,-1):
        t=clamp((p+.10-i*.12)/(1-i*.12))
        if p+.10<i*.12:
            continue
        q=1-(1-t)**1.45
        x=ox+8+72*q
        h=8+(31 if boom else 25)*q
        r=8+7*q
        a=opacity*(.94-.105*i)*smoothstep((t+.045)/.17)
        c.arc((x,oy),r,-1.5,3.,(4.5 if boom else 2.9)*(1-.55*q),BLUE,a*.70,aspect=h/r,core=CYAN)
        c.arc((x-2.7,oy),r,-1.32,2.64,1.1,CYAN,a*.82,aspect=h/r,core=LIGHT)
    if boom:
        q=_ease_out(p)
        c.glow((ox+13*q,oy),15,CYAN,.48*fade(p,.18,.63),aspect=.65)
        for side in (-1,1):
            pts=[(ox,oy),(ox+22*q,oy+side*(4+5*q)),(ox+53*q,oy+side*(9+13*q))]
            c.ribbon(pts,[.20,2.3,.07],CYAN,.58*opacity,core=LIGHT)
        c.glint((ox+4,oy),13*(1-.60*q),LIGHT,fade(p,.04,.45),angle=.1,aspect=.65)


def _psychic_pulse(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p); a=fade(p,.47)
    c.glow(origin,18+9*q,PINK,.50*fade(p,.20,.75))
    for i in range(3):
        r=(14+34*q)*(1-i*.24)
        c.ring(origin,r,3.4*(1-.55*q)*(1-i*.13),VIOLET if i%2 else PINK,a*(.9-i*.15),
               phase=p*(1 if i%2 else -1)+i*.5,count=4,core=LIGHT if i==0 else PINK,ripple=2.1)
    # Curving inward tendrils make a brief iris-like center.
    for i in range(6):
        pts=[polar(origin,i*math.tau/6+u*1.05,3+(15+6*q)*u) for u in (0,.25,.5,.75,1)]
        c.ribbon(pts,[1.9,2.5,1.6,.8,.06],PINK,fade(p,.17,.68),core=LIGHT)
    c.glint(origin,13*(1-.55*q),PINK,fade(p,.20,.65),angle=.45)


def _confusion_swirl(c: Effect,p: float,origin: Point) -> None:
    phase=math.tau*p
    for i in range(2):
        pts=[]; widths=[]
        for j in range(49):
            u=j/48
            a=phase+i*math.pi+u*math.tau*1.10
            r=6+33*u
            pts.append(polar(origin,a,r+.9*math.sin(3*a),.52))
            widths.append((2.6 if i==0 else 1.85)*math.sin(math.pi*u)**.72+.06)
        c.ribbon(pts,widths,VIOLET if i==0 else BLUE,.91,core=PINK if i==0 else CYAN)
    for i,part in enumerate(particles(41,4)):
        a=phase+part.angle
        pt=polar(origin,a,37+3*math.sin(phase+i),.55)
        c.glint(pt,4.5+part.size,GOLD if i%2 else LIGHT,.94,angle=a)


def _rewind_echo(c: Effect,p: float,origin: Point) -> None:
    ox,oy=origin
    q=_ease_out(p); opacity=fade(p,.60)
    # The bright chevron moves backward; older echoes stretch and dissolve.
    for i in range(3,-1,-1):
        t=clamp(q-i*.12)
        x=ox+32-66*t
        h=15+4*i
        pts=[(x+12,oy-h),(x-5,oy),(x+12,oy+h)]
        c.ribbon(pts,[.7,4.1-i*.55,.7],VIOLET if i else BLUE,opacity*(.9-.15*i),core=CYAN)
        c.ribbon([(x+14,oy-h*.52),(x-1,oy),(x+14,oy+h*.52)],[.06,1.4,.06],PINK,.48*opacity)
    for i in range(3):
        c.arc(origin,11+29*q,i*math.tau/3+.20-p*2.3,1.0,1.5,BLUE,.54*opacity,core=CYAN)


def _transformed(points, center: Point, angle: float, sx=1., sy=1.):
    co,si=math.cos(angle),math.sin(angle)
    return [(center[0]+co*x*sx-si*y*sy,center[1]+si*x*sx+co*y*sy) for x,y in points]


def _time_shatter(c: Effect,p: float,origin: Point) -> None:
    q=smoothstep((p-.13)/.87); opacity=fade(p,.57)
    radius=29+6*_ease_out(min(1,p*3))
    # The dial is assembled from eight pieces. Each section keeps its ticks as
    # it breaks away, so the viewer can read a clock before it shatters.
    for i,part in enumerate(particles(42,8)):
        a=i*math.tau/8
        offset=polar((0.,0.),a+math.pi/8,19*q*part.speed)
        off=(origin[0]+offset[0],origin[1]+offset[1]+6*q*q)
        start=a+part.spin*.10*q
        c.arc(off,radius,start+.02,math.tau/8-.045,3.6,BRASS,opacity,core=GOLD)
        c.arc(off,radius-4,start+.04,math.tau/8-.085,1.1,GOLD,opacity*.89,core=LIGHT)
        for j in range(3):
            b=start+(j+.5)*math.tau/24
            c.line([polar(off,b,radius-12 if j==1 else radius-9),polar(off,b,radius-6)],CREAM,1.8 if j==1 else .95,opacity)
    if p<.69:
        a=fade(p,.25,.69)
        c.ellipse(origin,5,5,BRASS,a)
        for angle,length in ((-1.35-7*p,21),(.52+9*p,14)):
            c.ribbon([origin,polar(origin,angle,length*.4),polar(origin,angle,length)],[2.1,1.7,.08],GOLD,a,core=LIGHT)
    if p>.13:
        for i,part in enumerate(particles(43,11)):
            pt=polar(origin,part.angle,12+39*q*part.speed)
            r=3.2+part.size*2
            pts=_transformed([(-r,-r*.3),(r*.4,-r),(r*.8,r*.65),(-r*.28,r*.5)],pt,part.angle+part.spin*q)
            c.poly(pts,BLUE,.68*opacity)
            c.line(pts[:2],CYAN,1.0,opacity)
    c.glint(origin,19*math.sin(math.pi*clamp(p*2.2)),CYAN,.83*fade(p,.25,.60),angle=.36)


def _digital(c: Effect,p: float,origin: Point,arrival: bool) -> None:
    # Sample the same set of voxels in reverse order for arrival. Each voxel
    # travels from a slot in a holographic seal to a separated code fragment.
    age=1-p if arrival else p
    q=smoothstep(age)
    a=fade(p,.78 if arrival else .60)
    ox,oy=origin
    rng=random.Random(92)
    for row in range(-5,6):
        for col in range(-3,4):
            if abs(col)*.85+abs(row)*.53>4.1:
                continue
            u=rng.uniform(.0,1.)
            spread=clamp((age-u*.45)/.55)
            x=ox+col*7+spread*(rng.uniform(-13,13)+col*2.)
            y=oy+row*6-spread*rng.uniform(8,19)
            h=2.4+spread*5.5
            w=2.6*(1-.48*spread)
            opacity=a*(.94-.35*spread)*(1 if u>.14 else .53)
            if (row+col)%3==0:
                c.poly([(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)],BLUE,opacity)
                c.line([(x-w,y-h),(x+w,y-h)],CYAN,1.0,opacity)
            else:
                c.poly([(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)],CYAN if u>.48 else VIOLET,opacity*.82)
                if spread<.6:
                    c.line([(x-w,y-h),(x+w,y-h)],LIGHT,.8,opacity)
    r=21+6*q
    for i in range(6):
        ang=i*math.tau/6-math.pi/2
        c.ribbon([polar(origin,ang,r),polar(origin,ang+math.tau/12,r*.96),polar(origin,ang+math.tau/6,r)],
                 [.45,1.65,.20],BLUE,a*(1-q*.65),core=CYAN)
    c.glow(origin,16,CYAN,.48*(1-q)*a)
    if arrival:
        c.glint(origin,15*math.sin(math.pi*clamp((p-.47)/.53)),CYAN,.87*a,angle=.2)


# Rune strokes are local line segments, not a font or randomly chosen marks.
RUNES = (
    (((-1,1),(0,-1),(1,1)),((-1,.15),(1,.15))),
    (((-1,-1),(1,-1),(1,1),(-1,1)),((0,-1),(0,1))),
    (((-1,0),(0,-1),(1,0),(0,1),(-1,0)),((0,-1),(0,1))),
    (((-1,1),(-1,-1),(1,0),(-1,1)),((-.5,0),(.9,0))),
    (((-1,-1),(1,1)),((1,-1),(-1,1)),((-1,0),(1,0))),
    (((-1,-1),(1,-1),(0,0),(1,1),(-1,1)),),
)


def _rune(c: Effect, center: Point, r: float, angle: float, number: int, alpha: float, color=CYAN):
    for stroke in RUNES[number%len(RUNES)]:
        pts=_transformed(stroke,center,angle,r*.65,r)
        c.line(pts,BLUE,2.0,alpha*.75)
        c.line(pts,color,1.0,alpha)


def _rune_circle(c: Effect,p: float,origin: Point) -> None:
    phase=math.tau*p
    pulse=.86+.14*math.cos(phase)
    c.glow(origin,32,BLUE,.14*pulse)
    c.ring(origin,48,2.9,BLUE,.92,phase=phase,count=6,core=CYAN)
    c.ring(origin,36,1.9,VIOLET,.86,phase=-phase,count=6,core=PINK)
    for i in range(12):
        a=phase+i*math.tau/12
        pt=polar(origin,a,42)
        _rune(c,pt,3.1,a+math.pi/2,i,.94)
    for spin in (phase,-phase):
        pts=[polar(origin,spin+i*math.tau/3-math.pi/2,29) for i in range(3)]
        c.line(pts+[pts[0]],BLUE,2.2,.66)
        c.line(pts+[pts[0]],CYAN,.8,.92)
    c.glint(origin,7.8*pulse,CYAN,.9,angle=phase)

def _ward(c: Effect, p: float, origin: Point, *, pulse: bool) -> None:
    if pulse:
        power = fade(p, 0.68)
        c.glow(origin, 38, VIOLET, 0.36 * power)
        c.ring(origin, 45, 4.6, PINK, 0.93 * power, core=WHITE[:3])
        c.ring(origin, 15 + 27 * p, 3.2, VIOLET, 0.76 * power, core=PINK)
        return
    power = 0.62 + 0.27 * p
    c.ring(origin, 45, 2.7, VIOLET, power, core=PINK)
    c.ring(origin, 36, 1.3, VIOLET, 0.54, phase=-math.tau * p / 4.0, count=4)
    for i in range(4):
        angle = i * math.tau / 4.0
        c.line([polar(origin, angle, 37), polar(origin, angle, 45)], PINK, 2.6, power)


def _rune_break(c: Effect,p: float,origin: Point,seal: bool) -> None:
    q=_ease_out(p); opacity=fade(p,.51)
    if seal:
        # Segments detach from the original circle and rotate as fragments.
        for i,part in enumerate(particles(44,8)):
            a=i*math.tau/8+.1
            offset=polar(origin,a+math.pi/8,17*q*part.speed)
            spin=part.spin*.15*q
            c.arc(offset,30+3*q,a+spin,math.tau/8-.09,3.5*(1-.55*q),VIOLET,opacity,core=CYAN)
            pt=polar(offset,a+math.pi/8+spin,25)
            _rune(c,pt,3.4,a+math.pi/2+spin,i,opacity,PINK)
            if p<.58:
                end=polar(origin,a+spin,28+12*q)
                mid=polar(origin,a+.14,13)
                c.bolt([origin,mid,end],1.4,BLUE,fade(p,.13,.58),LIGHT)
    else:
        c.ring(origin,8+40*q,3.6*(1-.72*q),BLUE,opacity,phase=.4+p,count=6,core=CYAN)
        for i,part in enumerate(particles(45,9)):
            pt=polar(origin,part.angle,10+42*q*part.speed)
            _rune(c,pt,4.1+part.size,part.angle+part.spin*p,i,opacity,CREAM if i%3==0 else CYAN)
    c.glint(origin,15*(1-.70*q),CYAN,fade(p,.08,.58),angle=.3)


def _loot_burst(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p); a=fade(p,.59)
    c.glow(origin,21,GOLD,.55*fade(p,.16,.70))
    c.glint(origin,23*(1-.72*q),GOLD,fade(p,.07,.70),angle=.2,arms=5)
    for i,part in enumerate(particles(48,15)):
        pt=trajectory(origin,part,p+.10,103,gravity=12)
        local=clamp((p+.10-part.delay)/.90)
        scale=(3+3.4*part.size)*(1-.35*q)
        if i%3==0:
            c.glint(pt,scale*1.3,GOLD,a,angle=part.angle+part.spin*p)
        else:
            pts=_transformed([(-scale*.64,0),(0,-scale),(scale*.64,0),(0,scale)],pt,part.angle+part.spin*p,
                             .28+.72*abs(math.cos(part.spin*p)))
            c.poly(pts,PINK if i%3==1 else CYAN,a)
            c.poly([pts[0],pts[1],pts[2]],CREAM if i%3==1 else LIGHT,a*.77)
    sparks(c,origin,p+.03,seed=49,count=8,speed=99,gravity=4,colors=(GOLD,CREAM),alpha=a*.68,length=8,size=1.)


def _gear_scatter(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p); a=fade(p,.60)
    cloud_burst(c,origin,p,25,palette=SMOKE,seed=53,opacity=.48*fade(p,.35),count=8,detail=1.,texture=.4)
    for i,part in enumerate(particles(53,11)):
        pt=trajectory(origin,part,p+.06,93,gravity=12)
        r=4.1+2.4*part.size
        angle=part.angle+part.spin*p
        sx=.28+.72*abs(math.cos(2*part.spin*p+i))
        if i%3==0:
            # Reuse the shared gear drawing on a separate local layer. Its
            # central bore is a true hole and does not erase other particles.
            transform=lambda xy: _transformed([xy],pt,angle,sx)[0]
            gear=Canvas(c.size,c.scale,transform=transform)
            gear.gear((0.,0.),r,8,0.,(99,104,116,255),(184,194,201,255),(85,91,104,255))
            gear.disk((0.,0.),r*.25,(0,0,0,0),None)
            gear.image.putalpha(gear.image.getchannel('A').point(lambda value: round(value*a)))
            c.image.alpha_composite(gear.image)
        elif i%3==1:
            shape=[(-r*.72,-r*.22),(-r*.42,-r*.46),(r*.48,-r*.23),(r*.69,.0),(r*.48,r*.23),(-r*.42,r*.46),(-r*.72,r*.22)]
            pts=_transformed(shape,pt,angle,sx)
            c.poly(pts,STEEL_DARK,a)
            c.line(pts[:3],STEEL,1.3,a)
            c.line(_transformed([(-r*.27,-r*.33),(-r*.27,r*.33)],pt,angle,sx),INK,1.,a)
            for u in (-.05,.20,.42):
                c.line(_transformed([(u*r,-.23*r),((u+.13)*r,.23*r)],pt,angle,sx),STEEL,1.,a)
        else:
            pts=_transformed([(-r*.65,-r*.42),(r*.4,-r*.6),(r*.77,r*.10),(r*.2,r*.55),(-r*.5,r*.33)],pt,angle,sx)
            c.poly(pts,BRASS if i%2 else STEEL_DARK,a)
            c.line(pts[:3],GOLD if i%2 else STEEL,1.1,a)
    sparks(c,origin,p+.035,seed=54,count=8,speed=85,gravity=18,colors=(GOLD,ORANGE),length=9,size=1.1)


def _leaf(c: Effect,root: Point,tip: Point,width: float,alpha: float,petal=False,fold=1.):
    # The two sides share a center vein; the silhouette has a smooth tip and
    # a curved shoulder. `fold` compresses the width during a tumble.
    dx,dy=tip[0]-root[0],tip[1]-root[1]
    length=math.hypot(dx,dy)
    if length<.5:
        return
    nx,ny=-dy/length,dx/length
    pts=[]; widths=[]
    for j in range(21):
        u=j/20
        bend=math.sin(math.pi*u)*width*.23
        pts.append((root[0]+dx*u+nx*bend,root[1]+dy*u+ny*bend))
        widths.append(max(.035,width*fold*math.sin(math.pi*u)**(.70 if petal else .96)))
    c.poly(tube_outline(pts,widths),PETAL if petal else GREEN,alpha)
    c.poly(tube_outline(pts,widths,0,1),PETAL_HI if petal else LIME,alpha*.94)
    c.poly(tube_outline(pts,[w*.12 for w in widths]),(255,235,226) if petal else MINT,alpha*.80)
    if not petal:
        for j in (6,10,14):
            x,y=pts[j];r=widths[j]
            for side in (-1,1):
                c.line([(x,y),(x+dx*.14+nx*side*r*.76,y+dy*.14+ny*side*r*.76)],GREEN,.60,alpha*.72)


def _vine_sprout(c: Effect,p: float,origin: Point) -> None:
    q=smoothstep(p);a=fade(p,.83)
    x,y=origin
    def spine(t):
        return x+math.sin(t*math.tau*.93)*(9+5*t),y-71*t
    if q>.015:
        pts=[spine(q*j/40) for j in range(41)]
        widths=[2.7*(1-q*j/40)**.66+.25 for j in range(41)]
        c.ribbon(pts,widths,GREEN,a,core=MINT,core_ratio=.28)
        for i,t in enumerate((.22,.36,.51,.65,.79,.90)):
            appear=smoothstep((q-t)/.15)
            if appear<=0:
                continue
            root=spine(t);side=-1 if i%2 else 1
            tip=(root[0]+side*(15+4*(i%2))*appear,root[1]-(8+4*(i%3))*appear)
            _leaf(c,root,tip,(4.9-i*.24)*appear,a)
        if q>.7:
            root=spine(q)
            u=smoothstep((q-.7)/.3)
            pts=[polar((root[0]+5*u,root[1]-4*u),-math.pi/2+j*.24,1+6*u*(1-j/21)) for j in range(21)]
            c.ribbon([root]+pts,[.8]+[.8*(1-j/21)+.04 for j in range(21)],GREEN,a,core=MINT)
    # Root fibers are visible above the surface, not a ground shadow.
    for side in (-1,1):
        c.ribbon([(x,y),(x+side*6*q,y-1.8),(x+side*13*q,y-.8)],[1.2,.75,.05],GREEN,a*q)


def _petal_burst(c: Effect,p: float,origin: Point) -> None:
    q=_ease_out(p);a=fade(p,.64)
    for i,part in enumerate(particles(65,17)):
        pt=trajectory(origin,part,p+.10,100,gravity=17)
        angle=part.angle+part.spin*p
        length=(9+5*part.size)*(1-.20*q)
        root=polar(pt,angle+math.pi,length*.43)
        tip=polar(pt,angle,length*.57)
        fold=.25+.75*abs(math.cos(part.spin*2.2*p+i))
        _leaf(c,root,tip,3.9*part.size,a,petal=True,fold=fold)
    c.glow(origin,15,GOLD,.32*fade(p,.15,.70))
    for i in range(5):
        c.glint(polar(origin,i*math.tau/5,5+23*q),3.5,CREAM,.72*a,angle=i)


def _spore_puff(c: Effect,p: float,origin: Point) -> None:
    x,y=origin
    q=_ease_out(p);a=fade(p,.58)
    cloud_burst(c,(x,y-8),p,38,palette=POISON,seed=67,rise=21,aspect=.68,
                opacity=.54*a,count=10,ground=y,detail=1.8)
    for i,part in enumerate(particles(68,28,-math.pi/2,math.pi*1.2)):
        pt=trajectory((x,y-7),part,p+.07,81,gravity=-6)
        x1,y1=pt[0]+math.sin(part.angle+4*p)*2.6*q,pt[1]
        if y1>y:
            continue
        r=(.8+part.size*.8)*(1-.25*q)
        color=CREAM if i%3 else LIME
        c.ellipse((x1,y1),r,r*.83,color,a*(.65+.3*part.tone))
        if i%5==0:
            c.glow((x1,y1),r*3.6,color,.28*a)


def _sand_burst(c: Effect,p: float,origin: Point) -> None:
    x,y=origin
    q=_ease_out(p);a=fade(p,.56)
    cloud_burst(c,(x,y-3),p,43,palette=SAND,seed=71,rise=9,aspect=.46,
                opacity=.76*a,count=12,ground=y,detail=1.8,angle=-math.pi/2,spread=math.pi*1.2)
    for i,part in enumerate(particles(72,34,-math.pi/2,math.pi*.94)):
        pt=trajectory((x,y-3),part,p+.09,94,gravity=30)
        if pt[1]>=y:
            continue
        r=.65+part.size*.77
        back=trajectory((x,y-3),part,max(part.delay,p-.005),94,gravity=30)
        c.ribbon([back,pt],[.07,r],SAND[2+i%2],a*.91)
        c.ellipse(pt,r,r*.7,SAND[2+i%2],a*.85)


def _sand_whorl(c: Effect,p: float,origin: Point) -> None:
    phase=math.tau*p
    x,y=origin[0],origin[1]+31
    # Two broad projected spiral sheets with a narrow core near the surface.
    for i in range(3):
        pts=[];widths=[]
        for j in range(65):
            u=j/64
            angle=phase+i*math.tau/3+u*math.tau*1.30
            r=5+23*u
            pts.append((x+math.cos(angle)*r+8*u*u,y-63*u+math.sin(angle)*r*.23))
            widths.append((1.5+3.3*u)*math.sin(math.pi*u)**.65+.06)
        c.ribbon(pts,widths,SAND[1+i%2],.72,core=SAND[3],core_ratio=.31)
    for i,part in enumerate(particles(75,29)):
        age=(p+i/29)%1.
        angle=part.angle+phase+age*math.tau
        r=7+22*age
        pt=(x+math.cos(angle)*r+8*age*age,y-65*age+math.sin(angle)*r*.23)
        a=math.sin(math.pi*age)**.7
        c.ellipse(pt,.65+part.size*.64,.55+part.size*.45,SAND[2+i%2],.85*a)


def _shadow_wisp(c: Effect,p: float,origin: Point) -> None:
    phase=math.tau*p
    x,y=origin
    # A narrow base and curling fluid sheets; the tip moves with a periodic
    # phase, while smaller wisps detach and disappear before recycling.
    for i in range(3):
        pts=[];widths=[]
        for j in range(41):
            u=j/40
            xx=x+math.sin(phase+u*5+i*1.4)*(4+12*u)*u+i*3.2*u
            yy=y-(62-i*11)*u
            pts.append((xx,yy))
            widths.append((10.5-i*2.3)*math.sin(math.pi*u)**.80*(1-.37*u)+.08)
        c.ribbon(pts,widths,SHADOW_PALETTE[i],.94-i*.11,core=SHADOW_PALETTE[min(i+1,3)],core_ratio=.28)
    for i,part in enumerate(particles(76,6)):
        age=(p+i/6)%1.
        pt=(x+math.sin(phase+part.angle)*12*age,y-35-39*age)
        a=math.sin(math.pi*age)**.85
        c.ribbon([(pt[0]-5,pt[1]+7),pt,(pt[0]+4,pt[1]-8)],[.07,2.1*part.size,.06],SHADOW_PALETTE[2],.55*a)


# Keep each named row in one explicit table. This is also the catalog used by
# the authoring and discovery tests.
DRAWERS = {
    'smoke_puff': _smoke_puff,
    'smoke_column': _smoke_column,
    'steam_vent': _steam_vent,
    'poison_cloud': _poison_cloud,
    'acid_sizzle': _acid_sizzle,
    'slime_splat': _slime_splat,
    'goo_bubble_pop': _goo_bubble_pop,
    'sonic_boom': partial(_sonic, boom=True),
    'sonic_ripple': partial(_sonic, boom=False),
    'psychic_pulse': _psychic_pulse,
    'confusion_swirl': _confusion_swirl,
    'rewind_echo': _rewind_echo,
    'time_shatter': _time_shatter,
    'digital_departure': partial(_digital, arrival=False),
    'digital_arrival': partial(_digital, arrival=True),
    'rune_circle': _rune_circle,
    'rune_burst': partial(_rune_break, seal=False),
    'magic_seal_break': partial(_rune_break, seal=True),
    'loot_burst': _loot_burst,
    'gear_scatter': _gear_scatter,
    'vine_sprout': _vine_sprout,
    'petal_burst': _petal_burst,
    'spore_puff': _spore_puff,
    'sand_burst': _sand_burst,
    'sand_whorl': _sand_whorl,
    'shadow_wisp': _shadow_wisp,
    'ward_trace': partial(_ward, pulse=False),
    'ward_pulse': partial(_ward, pulse=True),
}


def _origin_for(anim: str) -> Point:
    if anim in {"smoke_puff", "acid_sizzle", "slime_splat", "vine_sprout", "spore_puff", "sand_burst"}:
        return (64.0, 96.0)
    if anim in {"smoke_column", "shadow_wisp"}:
        return (64.0, 104.0)
    if anim == "steam_vent":
        return (18.0, 64.0)
    if anim in {"sonic_boom", "sonic_ripple"}:
        return (18.0, 64.0)
    return (64.0, 64.0)


def _frame_progress(anim: str, frame_idx: int, nframes: int) -> float:
    if anim in LOOPS:
        return frame_idx / max(1, nframes)
    return frame_idx / max(1, nframes - 1)


def _phase(anim: str, p: float) -> str:
    if anim in LOOPS:
        return "loop"
    if anim in {"goo_bubble_pop"}:
        return "swell" if p < 0.5 else "pop"
    if anim in {"vine_sprout"}:
        return "grow" if p < 0.78 else "settle"
    if anim in {"time_shatter", "magic_seal_break"}:
        return "fracture" if p < 0.58 else "scatter"
    if anim in {"smoke_puff", "spore_puff", "sand_burst", "slime_splat"}:
        if p < 0.28:
            return "form"
        if p < 0.66:
            return "spread"
        return "dissipate"
    if p < 0.2:
        return "onset"
    if p < 0.62:
        return "follow_through"
    return "dissipate"


def _intensity(anim: str, p: float) -> float:
    if anim in LOOPS:
        return round(0.72 + 0.16 * (0.5 + 0.5 * math.sin(math.tau * p)), 4)
    if anim in {"goo_bubble_pop", "time_shatter", "magic_seal_break"}:
        return round(min(1.0, 0.4 + 0.8 * math.sin(math.pi * clamp(p))), 4)
    if anim == "vine_sprout":
        return round(math.sin(math.pi * clamp(p)) ** 0.55, 4)
    return round(1.0 - 0.70 * smoothstep(p), 4)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _frame_progress(anim, frame_idx, nframes)
    if anim not in LOOPS and frame_idx == nframes - 1:
        return Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))
    c = Effect(FRAME_SIZE)
    try:
        draw = DRAWERS[anim]
    except KeyError as exc:
        raise ValueError(f"unknown animation: {anim}") from exc
    draw(c, p, _origin_for(anim))
    return c.finish()


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    p = _frame_progress(anim, frame_idx, nframes)
    ox, oy = _origin_for(anim)
    anchors = {"origin": {"x": ox, "y": oy}}
    placement = EFFECT_SPECS[anim]["placement"]
    if placement in {"surface_contact", "feature_point"}:
        anchors["contact"] = {"x": ox, "y": oy}
    if placement == "emitter_socket":
        anchors["emitter"] = {"x": ox, "y": oy}
    return {
        "anchors": anchors,
        "effect": {
            "family": EFFECT_SPECS[anim]["family"],
            "phase": _phase(anim, p),
            "progress": round(p, 4),
            "intensity_hint": _intensity(anim, p),
            "clear_frame": bool(anim not in LOOPS and frame_idx == nframes - 1),
        },
    }


def _frame_notes(anim: str, nframes: int) -> List[dict]:
    return [
        {
            "frame": i,
            "phase": _phase(anim, _frame_progress(anim, i, nframes)),
            "progress": round(_frame_progress(anim, i, nframes), 4),
            "intensity_hint": _intensity(anim, _frame_progress(anim, i, nframes)),
            "clear_frame": bool(anim not in LOOPS and i == nframes - 1),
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
            "completion_hint": "loop_until_cancelled" if spec["loop"] else "despawn_after_clear_frame",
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
            "loop/completion intent",
            "direction/orientation and transform safety",
            "mirror allowance",
            "visual phase and relative intensity",
            "suggested compositing family",
            "suggested source attachment and draw layer",
            "tintability intent",
            "nominal authored visual span",
        ],
        "runtime_promotion_notes": [
            "The current SheetRecord RON preserves frame anchors but not the arbitrary frame effect payload.",
            "Treat row timing and anchors as authoritative immediately; do not recover pivots from alpha bounds.",
            "Promote loop, orientation, attachment, layer, tint, and completion only as generic presentation fields shared by many effect catalogs; do not special-case these animation names.",
            "Directional rows author +X as forward. Rotate or mirror the complete sprite around origin rather than modifying packed rectangles.",
            "Surface rows author a contact anchor. Surface normal/gravity-relative orientation belongs to presentation transforms, not authored pixel duplication.",
            "Loop rows are periodic and contain no clear terminal frame. One-shots deliberately end clear and may be despawned after that frame.",
            "Emitter anchors describe where an attached looping effect is rooted. They do not imply simulation ownership or a special particle system.",
            "blend_mode_hint includes alpha_or_multiply for shadow content as an aspiration; ordinary alpha is the authored fallback if multiply composition is unavailable.",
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
        auto_crop=True,
        crop_margin=5,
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
