"""Detached presentation VFX authored for George Boo'l / George Booul.

George is a bedsheet ghost parody of George Boole.  His detached effects should
therefore read in two languages at once:

* **ghost comedy** — pale cloth wisps, eye-hole silhouettes, little spectral
  afterimages, and a compact BOO-like surprise beat without needing text; and
* **Boolean logic** — clean 0/1 sigils, binary inversion, paired inputs,
  implication arrows, bivalence, contradiction, and especially the law of the
  excluded middle used by his Up-B.

This module authors content only.  It deliberately does not bind the effects to
runtime moves.  The generated ``george_booul_vfx_authoring.yaml`` sidecar keeps
move/event timing hints next to the art so an integration pass can consume them
through a generic presentation mapping rather than hard-coding George in the
renderer.

Up-B timing is copied from ``george_booul_moveset.rs``:

* ``excluded_middle_windup`` is exactly 180 ms, matching ``ASCENT_AT_S``;
* launch effects synchronize to the Set impulse at 0.18 s;
* ``excluded_middle_ascent`` is 448 ms, approximately the authored
  ``ASCENT_SPEED / gravity`` time-to-apex under baseline tuning;
* the committed move runs until 1.15 s, so ``excluded_middle_tail`` is authored
  as a subdued aftermath/tail rather than a second launch.

Rows are one-shot unless declared in ``LOOPS``.  One-shots end on a fully clear
frame.  Directional rows author +X as forward.  Surface-relative rows use an
explicit contact anchor.  Author-owned semantics beyond current runtime frame
anchors remain advisory until the engine promotes them generically.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.common_draw import scale_alpha as _mul_alpha
from ...authoring.rig import clamp, ease_out_cubic as _ease_out, lerp as _lerp, smoothstep
from ...authoring.sheet_build import build_sheet, write_canonical
from ._character_vfx_common import Canvas, mix
from ...yaml_io import safe_dump

RGBA = Tuple[int, int, int, int]
Point = Tuple[float, float]

TARGET_NAME = "george_booul_vfx"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.george_booul.<row>`; it is
# decoded when a character whose moveset names one of its rows is realized; the game fades each effect over its clip.
FX = {"cue_family": "george_booul", "residency": "OwnedByCharacter", "fade": "OverItsLife"}
AUTHORING_FILE = f"{TARGET_NAME}_authoring.yaml"
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
    AUTHORING_FILE,
]

FRAME_SIZE = (128, 128)
SUPER = 4
# Rows deliberately keep short gameplay punctuation compact.  Up-B windup is
# pinned to the move's exact 0.18 s authored startup.
ROWS: List[Tuple[str, int, int]] = [
    ("boo_pop", 7, 52),
    ("true_sigil", 6, 58),
    ("false_sigil", 6, 58),
    ("binary_toggle", 8, 56),
    ("not_inversion", 8, 54),
    ("and_converge", 8, 56),
    ("xor_split", 8, 56),
    ("ghost_afterimage", 8, 68),
    ("proof_collapse", 8, 62),
    ("bivalence_weak", 6, 52),
    ("bivalence_strong", 7, 52),
    ("modus_ponens_dash", 8, 48),
    ("modus_ponens_impact", 6, 44),
    ("excluded_middle_windup", 4, 45),
    ("excluded_middle_launch", 6, 42),
    ("excluded_middle_ascent", 7, 64),
    ("excluded_middle_gate", 8, 56),
    ("excluded_middle_tail", 10, 67),
    ("reductio_drop", 7, 48),
    ("reductio_impact", 6, 50),
    ("reductio_bounce", 7, 48),
]

LOOPS = {"ghost_afterimage"}

# George's character palette: TRUE is pale cloth + green logic, FALSE is the
# charcoal inversion + hot eye-orange.  Cyan/violet belong to ghost translucency
# rather than to a generic magical palette.
INK = (22, 26, 31, 255)
INK_SOFT = (60, 67, 76, 220)
TRUE = (239, 245, 234, 255)
TRUE_HI = (255, 255, 249, 255)
TRUE_SHADOW = (181, 201, 190, 255)
FALSE = (46, 44, 54, 255)
FALSE_HI = (83, 75, 93, 255)
FALSE_SHADOW = (25, 25, 32, 255)
LOGIC_GREEN = (113, 231, 135, 255)
LOGIC_GREEN_HI = (211, 255, 201, 255)
LOGIC_RED = (244, 96, 63, 255)
LOGIC_GOLD = (246, 214, 109, 255)
GHOST_CYAN = (151, 232, 232, 255)
GHOST_HI = (225, 255, 250, 255)
GHOST_VIOLET = (171, 137, 211, 255)

ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_george_booul_vfx",
        "display_name": "George Boo'l Detached VFX",
    },
    "body": {
        "body_plan": "Effect",
        "body_kind": "Overlay",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "overlay", "presentation", "george_booul", "boolean", "ghost"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "sockets": {
        "origin": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": 64.0, "y": 64.0},
        },
    },
    "tags": ["fx", "overlay", "presentation", "george_booul", "boolean", "ghost"],
}


def _spec(
    family: str,
    intent: str,
    *,
    placement: str = "effect_origin",
    orientation: str = "radial",
    mirror_x: bool = False,
    loop: bool = False,
    relationship: str = "active",
    move_id: str | None = None,
    event_hint: str = "presentation_event",
    attachment: str = "world_locked_after_spawn",
    layer: str = "over_world",
    blend: str = "alpha",
    size: int = 96,
    sfx: str | None = None,
) -> dict:
    return {
        "family": family,
        "intent": intent,
        "placement": placement,
        "orientation": orientation,
        "mirror_x": mirror_x,
        "rotate_safe": True,
        "loop": loop,
        "effect_relationship": relationship,
        "move_id_hint": move_id,
        "event_hint": event_hint,
        "attachment_hint": attachment,
        "layer_hint": layer,
        "blend_mode_hint": blend,
        "nominal_span_px": size,
        "sfx_cue_hint": sfx,
        "requires_character_context": True,
    }


EFFECT_SPECS: Dict[str, dict] = {
    "boo_pop": _spec(
        "ghost_comedy",
        "Compact spectral surprise punctuation: eye holes and a sheet-like scallop pop out of a ghost ring.",
        placement="feature_point",
        relationship="impact",
        event_hint="surprise_or_taunt_beat",
        blend="alpha_or_additive",
        size=82,
        sfx="vfx.george_booul.boo_pop",
    ),
    "true_sigil": _spec(
        "boolean_state",
        "Affirmative TRUE/1 mark: pale ring, green 1, and a restrained confirmation flash.",
        placement="feature_point",
        relationship="active",
        event_hint="state_true_confirmed",
        size=66,
        sfx="vfx.george_booul.true_sigil",
    ),
    "false_sigil": _spec(
        "boolean_state",
        "FALSE/0 mark: charcoal disk with orange-red zero and inverted ghost accent.",
        placement="feature_point",
        relationship="active",
        event_hint="state_false_confirmed",
        size=66,
        sfx="vfx.george_booul.false_sigil",
    ),
    "binary_toggle": _spec(
        "boolean_operator",
        "TRUE and FALSE exchange sides while the central state flips; useful for George's palette/state transition.",
        placement="entity_origin",
        relationship="active",
        event_hint="boolean_state_toggle",
        attachment="follow_source_optional",
        size=92,
        sfx="vfx.george_booul.binary_toggle",
    ),
    "not_inversion": _spec(
        "boolean_operator",
        "Unary NOT: a two-sided seal flips through a negation slash to its opposite truth value.",
        placement="entity_origin",
        relationship="active",
        move_id="not_fade",
        event_hint="not_operator_applied",
        attachment="follow_source_optional",
        size=88,
        sfx="vfx.george_booul.not_inversion",
    ),
    "and_converge": _spec(
        "boolean_operator",
        "Two binary inputs converge through a bracket/gate and resolve to one green TRUE output.",
        placement="effect_origin",
        relationship="release",
        move_id="and_zap",
        event_hint="and_inputs_resolve",
        size=104,
        sfx="vfx.george_booul.and_converge",
    ),
    "xor_split": _spec(
        "boolean_operator",
        "Exclusive OR: mismatched binary inputs pass through the curved XOR gate to produce TRUE.",
        placement="effect_origin",
        relationship="active",
        event_hint="exclusive_choice",
        size=104,
        sfx="vfx.george_booul.xor_split",
    ),
    "ghost_afterimage": _spec(
        "ghost_motion",
        "Looping translucent sheet-ghost echoes for hover, fade, fast displacement, or recovery travel.",
        placement="entity_origin",
        orientation="positive_x_is_forward",
        mirror_x=True,
        loop=True,
        relationship="sustain",
        event_hint="fast_ghost_motion",
        attachment="follow_source",
        layer="behind_source",
        blend="alpha_or_additive",
        size=108,
        sfx="vfx.george_booul.ghost_afterimage.loop",
    ),
    "proof_collapse": _spec(
        "logic_failure",
        "A tidy binary proof grid loses support and collapses like George's defeated bedsheet.",
        placement="entity_origin",
        relationship="aftermath",
        event_hint="invalid_proposition_or_defeat",
        size=104,
        sfx="vfx.george_booul.proof_collapse",
    ),
    "bivalence_weak": _spec(
        "special_bivalence",
        "Neutral-B's early answer: small TRUE/FALSE half-disks disagree in a compact weak pop.",
        placement="entity_origin",
        relationship="active",
        move_id="bivalence",
        event_hint="active_window_early",
        attachment="follow_source_optional",
        size=82,
        sfx="vfx.george_booul.bivalence_weak",
    ),
    "bivalence_strong": _spec(
        "special_bivalence",
        "Neutral-B's late answer: the same two-valued proposition resolves into a much larger throw ring.",
        placement="entity_origin",
        relationship="release",
        move_id="bivalence",
        event_hint="active_window_late_0.42s",
        attachment="follow_source_optional",
        size=114,
        sfx="vfx.george_booul.bivalence_strong",
    ),
    "modus_ponens_dash": _spec(
        "special_implication",
        "Directional implication: source proposition, arrow, and destination proposition lock into one horizontal charge.",
        placement="entity_origin",
        orientation="positive_x_is_forward",
        mirror_x=True,
        relationship="active",
        move_id="modus_ponens",
        event_hint="set_impulse_0.20s",
        attachment="follow_source",
        layer="behind_source",
        size=118,
        sfx="vfx.george_booul.modus_ponens_dash",
    ),
    "modus_ponens_impact": _spec(
        "special_implication",
        "The implication arrow arrives and stamps the consequent into a hard contact bracket.",
        placement="contact_point",
        orientation="positive_x_is_forward",
        mirror_x=True,
        relationship="impact",
        move_id="modus_ponens",
        event_hint="hit_contact",
        size=92,
        sfx="vfx.george_booul.modus_ponens_impact",
    ),
    "excluded_middle_windup": _spec(
        "up_b_excluded_middle",
        "Exact 180 ms Up-B tell: FALSE/0 and TRUE/1 occupy opposite halves and squeeze out the middle.",
        placement="entity_origin",
        relationship="startup",
        move_id="excluded_middle",
        event_hint="move_press_0.00_to_impulse_0.18s",
        attachment="follow_source",
        size=104,
        sfx="vfx.george_booul.up_b.windup",
    ),
    "excluded_middle_launch": _spec(
        "up_b_excluded_middle",
        "The Up-B Set impulse resolves the proposition: a binary split snaps vertical and ejects George upward.",
        placement="entity_origin",
        orientation="gravity_up",
        relationship="release",
        move_id="excluded_middle",
        event_hint="impulse_set_at_0.18s",
        attachment="world_locked_after_spawn",
        blend="alpha_or_additive",
        size=116,
        sfx="vfx.george_booul.up_b.launch",
    ),
    "excluded_middle_ascent": _spec(
        "up_b_excluded_middle",
        "Approximately one time-to-apex of binary ladder marks and spectral wake after the commanded rise.",
        placement="entity_origin",
        orientation="gravity_up",
        relationship="active",
        move_id="excluded_middle",
        event_hint="start_at_impulse_nominal_448ms",
        attachment="follow_source",
        layer="behind_source",
        blend="alpha_or_additive",
        size=116,
        sfx="vfx.george_booul.up_b.ascent",
    ),
    "excluded_middle_gate": _spec(
        "up_b_excluded_middle",
        "Two Boolean walls labelled by shape as 0 and 1 part to create one narrow vertical escape corridor: no middle state.",
        placement="entity_origin",
        orientation="gravity_up",
        relationship="active",
        move_id="excluded_middle",
        event_hint="layer_at_impulse_during_ascent",
        attachment="follow_source_optional",
        layer="behind_source",
        blend="alpha_or_additive",
        size=124,
        sfx="vfx.george_booul.up_b.gate",
    ),
    "excluded_middle_tail": _spec(
        "up_b_excluded_middle",
        "Subdued post-launch logic fragments and ghost wisps peel away across the exact 0.48 s to 1.15 s committed recovery tail; not a second boost.",
        placement="entity_origin",
        orientation="gravity_up",
        mirror_x=True,
        relationship="aftermath",
        move_id="excluded_middle",
        event_hint="recovery_tail_after_active_window_until_1.15s",
        attachment="follow_source",
        layer="behind_source",
        size=100,
        sfx="vfx.george_booul.up_b.tail",
    ),
    "reductio_drop": _spec(
        "special_contradiction",
        "Down-B assumption plunges toward contradiction: TRUE and FALSE converge into one downward wedge.",
        placement="entity_origin",
        orientation="gravity_down",
        relationship="active",
        move_id="reductio",
        event_hint="set_downward_impulse_0.16s",
        attachment="follow_source",
        layer="behind_source",
        size=112,
        sfx="vfx.george_booul.reductio_drop",
    ),
    "reductio_impact": _spec(
        "special_contradiction",
        "The contradiction lands: 0 and 1 occupy the same contact point and explode into a hard X/bracket mark.",
        placement="contact_point",
        orientation="surface_normal",
        mirror_x=True,
        relationship="impact",
        move_id="reductio",
        event_hint="hit_contact",
        size=104,
        sfx="vfx.george_booul.reductio_impact",
    ),
    "reductio_bounce": _spec(
        "special_contradiction",
        "On-hit pogo consequence: the contradiction reverses into an upward proof-tree rebound.",
        placement="contact_point",
        orientation="gravity_up",
        relationship="aftermath",
        move_id="reductio",
        event_hint="pogo_bounce_on_hit",
        size=106,
        sfx="vfx.george_booul.reductio_bounce",
    ),
}


# George's material language: ivory cloth, charcoal cloth, bright green TRUE,
# hot orange FALSE. Gold marks an operation rather than a third truth value.
# All geometry uses logical pixels. The same drawing helpers serve every row.
CENTER = (64., 64.)
TAU = math.tau


def _step(p, start, stop):
    return smoothstep(clamp((p-start)/(stop-start)))


def _fade(p, start=.64):
    return 1-_step(p,start,1.)


def _polar(o, r, a):
    return o[0]+r*math.cos(a), o[1]+r*math.sin(a)


def _between(a,b,t):
    return _lerp(a[0],b[0],t),_lerp(a[1],b[1],t)


def _color(bit):
    return LOGIC_GREEN if bit else LOGIC_RED


def _shade(col, amount):
    return mix(col,TRUE_HI if amount >= 0 else INK,abs(amount))


def _path(o, rx, ry, a, b, n=36):
    return [(o[0]+rx*math.cos(_lerp(a,b,i/n)),o[1]+ry*math.sin(_lerp(a,b,i/n))) for i in range(n+1)]


def _ribbon(c, pts, color, width, alpha=1., taper=True):
    """A swept, shaded strip. The two edges share the path's tangent."""
    if alpha <= .005 or width <= .01 or len(pts)<2:
        return
    if len(pts)==2:
        pts=[_between(*pts,j/16) for j in range(17)]
    edges=[[] for _ in range(4)]
    for i,(x,y) in enumerate(pts):
        a,b=pts[max(0,i-1)],pts[min(len(pts)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=max(.001,math.hypot(dx,dy))
        u=i/(len(pts)-1)
        half=width/2*(.10+.90*math.sin(math.pi*u)**.55 if taper else 1.)
        nx,ny=-dy/length*half,dx/length*half
        for e,s in zip(edges,(-1.,-.42,.25,1.)):
            e.append((x+nx*s,y+ny*s))
    c.polygon(edges[0]+edges[3][::-1],_mul_alpha(_shade(color,-.53),.9*alpha),_mul_alpha(INK,.45*alpha),.65)
    c.polygon(edges[0]+edges[1][::-1],_mul_alpha(_shade(color,.78),.95*alpha))
    c.polygon(edges[1]+edges[2][::-1],_mul_alpha(color,.92*alpha))
    c.polygon(edges[2]+edges[3][::-1],_mul_alpha(_shade(color,-.22),.9*alpha))
    c.line(edges[0],_mul_alpha(TRUE_HI,.76*alpha),.75)


def _ring(c,o,r,color,width,alpha=1.,phase=0.,segments=3,aspect=1.):
    if r<=0:
        return
    for i in range(segments):
        a=phase+TAU*i/segments
        _ribbon(c,_path(o,r,r*aspect,a,a+TAU/segments*.83),color,width,alpha)


def _glyph(c,o,r,bit,color,alpha=1.,sx=1.):
    """Legible 0/1 ink strokes. Horizontal compression supports a token flip."""
    if r<=.15 or alpha<=.005:
        return
    x,y=o
    if bit:
        pts=[(x-.35*r*sx,y-.46*r),(x+.06*r*sx,y-.86*r),(x+.06*r*sx,y+.80*r)]
        base=[(x-.42*r*sx,y+.80*r),(x+.44*r*sx,y+.80*r)]
        for path in (pts,base):
            c.line(path,_mul_alpha(INK,.84*alpha),max(.7,r*.33))
            c.line(path,_mul_alpha(color,alpha),max(.45,r*.20))
    else:
        path=_path(o,.53*r*sx,.82*r,0,TAU,40)
        c.line(path,_mul_alpha(INK,.88*alpha),max(.7,r*.33))
        c.line(path,_mul_alpha(color,alpha),max(.45,r*.20))


def _seal(c,o,r,bit,alpha=1.,turn=0.):
    """Cel-shaded spectral enamel with a convex face and a rotating thickness.

    A half-turn exposes the other face; the displayed bit is selected by the
    caller. Screen-space illumination remains fixed during the flip.
    """
    if alpha<=.005 or r<.2:
        return
    x,y=o
    sx=max(.11,abs(math.cos(turn)))
    depth=2.7*r/20*abs(math.sin(turn))
    rx=r*sx
    color=_color(bit)
    body=TRUE if bit else FALSE
    rim=TRUE_SHADOW if bit else FALSE_HI
    c.ellipse((x-depth,y),rx,r,fill=_mul_alpha(_shade(color,-.48),alpha),outline=_mul_alpha(INK,alpha),width=1.5)
    c.ellipse(o,rx,r,fill=_mul_alpha(body,alpha),outline=_mul_alpha(INK,alpha),width=max(.8,r*.075))
    c.ellipse(o,rx*.85,r*.86,fill=_mul_alpha(_shade(body,-.11),alpha),outline=_mul_alpha(color,alpha),width=max(.6,r*.09))
    # The broad highlight and low crescent follow the projected ellipse.
    c.polygon(_path(o,rx*.78,r*.78,math.pi*.92,math.pi*1.89)+[(x+rx*.32,y-r*.24),(x-rx*.35,y-r*.10)],_mul_alpha(_shade(body,.38),.8*alpha))
    c.arc(o,rx*.91,r*.91,34,142,_mul_alpha(_shade(rim,-.44),alpha),max(.6,r*.09))
    c.arc(o,rx*.91,r*.91,202,315,_mul_alpha(TRUE_HI,.9*alpha),max(.6,r*.075))
    _glyph(c,o,r*.72,bit,color,alpha,sx)


def _cloth(c,o,s,alpha=1.,phase=0.,bit=1,stretch=1.,lean=0.,face=True):
    """Draped ghost sheet: sampled cap, hanging folds, travelling hem waves."""
    if alpha<=.005:
        return
    x,y=o
    def at(u,v):
        return x+s*(u+lean*(v+.4)),y+s*v*stretch
    def hem(u):
        return .91+.13*math.cos(3*math.pi*(u+1)+phase)+.065*math.sin(5*math.pi*u-phase)
    cap=[at(math.cos(a),-.20+.88*math.sin(a)) for a in [math.pi+math.pi*i/32 for i in range(33)]]
    bottom=[at(u,hem(u)) for u in [1-2*j/42 for j in range(43)]]
    outline=cap+bottom
    body=TRUE if bit else FALSE
    light=TRUE_HI if bit else FALSE_HI
    dark=TRUE_SHADOW if bit else FALSE_SHADOW
    c.polygon(outline,_mul_alpha(body,.91*alpha),_mul_alpha(INK,.82*alpha),1.3)
    # Curved fold strips are attached to the hem, not floating decoration.
    for i,u in enumerate((-.78,-.32,.24,.68)):
        w=.14+.03*(i%2)
        v0=-.54+.09*abs(u)
        mid=u+.07*math.sin(phase+i)
        c.polygon([at(u-w,v0),at(u+w,v0+.1),at(mid+w,hem(mid)),at(mid-w,hem(mid-w))],_mul_alpha(dark,.69*alpha))
        c.line([at(u-w,v0),at(mid-w,hem(mid-w)-.08)],_mul_alpha(light,.82*alpha),max(.65,s*.04))
    c.line(cap[2:25],_mul_alpha(GHOST_HI if bit else GHOST_VIOLET,.8*alpha),1.15)
    if face:
        for u in (-.30,.30):
            ex,ey=at(u,-.27)
            c.ellipse((ex,ey),s*.145,s*.23*stretch,fill=_mul_alpha(INK if bit else LOGIC_RED,.96*alpha))
            if not bit:
                c.ellipse((ex,ey),s*.065,s*.12*stretch,fill=_mul_alpha(TRUE_HI,.85*alpha))


def _shards(c,o,p,color,count=7,reach=42.,alpha=1.,start=8.,aspect=1.,phase=0.):
    """Deterministic advected slivers, with finite lives and individual paths."""
    for j in range(count):
        a=phase+TAU*j/count+.15*math.sin(j*2.1)
        u=clamp(p)
        rr=start+(reach-start)*_ease_out(u)*(.76+.24*((j*7)%11)/10)
        x,y=_polar(o,rr,a)
        y=o[1]+(y-o[1])*aspect
        size=(3.2+2.4*((j*3)%5)/4)*(1-.65*u)
        q=alpha*(1-u)**.65
        if q<=.005:
            continue
        v=(math.cos(a),math.sin(a)); n=(-v[1],v[0])
        pts=[(x+v[0]*size,y+v[1]*size),(x+n[0]*size*.46,y+n[1]*size*.46),(x-v[0]*size*.7,y-v[1]*size*.7)]
        c.polygon(pts,_mul_alpha(color,q),_mul_alpha(INK,.55*q),.75)
        c.line(pts[:2],_mul_alpha(TRUE_HI,.8*q),.8)


def _bolt_arrow(c,o,end,color,alpha=1.,width=11.):
    """A shaped directional impulse with a swept shaft and a solid head."""
    dx,dy=end[0]-o[0],end[1]-o[1]
    length=math.hypot(dx,dy)
    if length<1 or alpha<=.005:
        return
    ux,uy=dx/length,dy/length; nx,ny=-uy,ux
    head=min(length*.42,width*1.55)
    base=(end[0]-ux*head,end[1]-uy*head)
    _ribbon(c,[o,base],color,width*.72,alpha,False)
    pts=[end,(base[0]+nx*width*.72,base[1]+ny*width*.72),(base[0]-nx*width*.72,base[1]-ny*width*.72)]
    c.polygon(pts,_mul_alpha(color,alpha),_mul_alpha(INK,.66*alpha),1.15)
    c.polygon([end,base,pts[1]],_mul_alpha(_shade(color,.66),alpha))
    c.line(pts[:2],_mul_alpha(TRUE_HI,.88*alpha),1.)


def _draw_boo_pop(c,p):
    q=_ease_out(p); a=_fade(p,.55)
    # A ghost expands through a torn annulus, then folds into a trailing wisp.
    r=17+31*q
    _ring(c,CENTER,r,GHOST_CYAN,8*(1-.65*q),.82*a,phase=-.35,segments=5,aspect=.86)
    scale=12+14*math.sin(math.pi*clamp(p*.94))
    _cloth(c,(64,65-9*q),scale,a,TAU*p,stretch=1+.2*math.sin(TAU*p))
    _shards(c,CENTER,p,LOGIC_GOLD,7,48,.86*a,start=20,phase=.25)


def _draw_sigill(c,p,bit):
    a=_fade(p,.65); q=_ease_out(p)
    r=16+16*_step(p,0,.38)-2*_step(p,.4,.75)
    color=_color(bit)
    _ring(c,CENTER,22+25*q,color,8*(1-.68*q),a,phase=.5+q*.4,segments=4)
    _seal(c,CENTER,r,bit,a,turn=.6*(1-q))
    _shards(c,CENTER,p,color,6,45,a,start=20,phase=.3)


def _toggle_positions(p):
    angle=math.pi*smoothstep(p)
    return _polar(CENTER,29,math.pi+angle),_polar(CENTER,29,angle)


def _draw_binary_toggle(c,p):
    a=_fade(p,.78); q=smoothstep(p)
    for bit,start in ((1,math.pi),(0,0.)):
        end=start+math.pi*q
        _ribbon(c,_path(CENTER,29,29,start,end,28),_color(bit),7,.72*a)
    left,right=_toggle_positions(p)
    for bit,o in ((1,left),(0,right)):
        _seal(c,o,17,bit,a,turn=TAU*q)
    # The latch in the center is the selected binary state, not a third value.
    _seal(c,CENTER,10,1 if q<.5 else 0,a,turn=math.pi*q)


def _draw_not_inversion(c,p):
    a=_fade(p,.78); q=_step(p,.07,.72)
    # One half-turn of a double-sided seal implements NOT. No crossfade between
    # mutually exclusive states is used.
    _ring(c,CENTER,42,GHOST_VIOLET,8,a*.8,phase=-math.pi*q,segments=2,aspect=.82)
    _seal(c,CENTER,30,1 if q<.5 else 0,a,turn=math.pi*q)
    _ribbon(c,[(32,94),(47,77),(77,49),(96,30)],LOGIC_GOLD,5.5,a*(.55+.45*math.sin(math.pi*q)))
    _shards(c,CENTER,p,_color(1 if q<.5 else 0),5,48,a*.65,start=29)


def _logic_gate(c, p, xor=False):
    a=_fade(p,.78); q=_step(p,0,.48); release=_step(p,.40,.75)
    # Both inputs are explicit. AND receives (1,1); XOR receives (0,1).
    bits=(0,1) if xor else (1,1)
    for i,bit in enumerate(bits):
        y=43+42*i
        pts=[(19,y),(35,y),(48,64)]
        _ribbon(c,pts,_color(bit),7,a*.8)
        packet=_between(pts[0],pts[1],min(1.,2*q)) if q<.5 else _between(pts[1],pts[2],2*q-1)
        c.ellipse(packet,3.5,fill=_mul_alpha(TRUE_HI,.95*a),outline=_mul_alpha(_color(bit),a),width=1.)
        _seal(c,(19+17*q,y+(64-y)*q*.62),13,bit,a*(1-.24*release))
    # D-shaped AND and curved XOR body. The input-side extra curve is the XOR
    # operator, not an unrelated decorative stroke.
    if xor:
        left=[(49+9*math.sin(math.pi*j/24),37+54*j/24) for j in range(25)]
        front=[(49+41*math.sin(math.pi*j/48),37+54*j/48) for j in range(49)]
        pts=front+left[::-1]
        _ribbon(c,[(x-7,y) for x,y in left],GHOST_CYAN,4.5,a,False)
    else:
        pts=[(47,38),(63,38)]+_path((63,64),24,26,-math.pi/2,math.pi/2,32)+[(47,90)]
    c.polygon(pts,_mul_alpha(FALSE,.94*a),_mul_alpha(GHOST_CYAN,.98*a),2.5)
    # A faceted spectral chamber, whose interior wave sweeps toward the output.
    # The chamber boundary still has the standard logic-gate shape.
    core=(63+10*release,64)
    for j in range(0,len(pts)-1,3):
        edge=pts[j:min(j+4,len(pts))]
        if len(edge)>1:
            tone=_shade(GHOST_CYAN,-.55+.18*math.cos(j*.19))
            c.polygon([core,*edge],_mul_alpha(tone,.73*a))
    c.line(pts[:len(pts)//2],_mul_alpha(TRUE_HI,.8*a),1.)
    for k in range(3):
        rr=3+2*k+8*release
        _ribbon(c,_path(core,rr*.50,rr,-math.pi/2,math.pi/2,20),LOGIC_GREEN,2.8,a*(.28+.48*release))
    c.ellipse(core,3+2*release,fill=_mul_alpha(LOGIC_GREEN,.9*a),outline=_mul_alpha(TRUE_HI,.78*a),width=1.)
    if release>.01:
        _bolt_arrow(c,(82,64),(100,64),LOGIC_GREEN,a*release,6.)
        _seal(c,(106,64),8+7*release,1,a*release)
        _shards(c,(106,64),p,LOGIC_GREEN,5,11,a*release,start=4)


def _draw_and_converge(c,p):
    _logic_gate(c,p)


def _draw_xor_split(c,p):
    _logic_gate(c,p,True)


def _draw_ghost_afterimage(c,p):
    p=p%1.
    # Each echo enters and leaves with zero opacity. Age drives all its
    # geometry, so an emitter recycle cannot introduce a visible discontinuity.
    ages=sorted(((p+i/3)%1 for i in range(3)),reverse=True)
    for age in ages:
        a=.66*math.sin(math.pi*age)**1.8
        x=95-70*age; y=62+5*math.sin(TAU*age)
        _cloth(c,(x,y),13+3*age,a,TAU*age,stretch=1-.3*age,lean=-.34*age)
        pts=[(x-9,y+4),(max(7,x-19),y+7),(max(6,x-27),y+12)]
        _ribbon(c,pts,GHOST_CYAN,6,a*.75)


def _draw_proof_collapse(c,p):
    q=_step(p,.02,.9); a=_fade(p,.72)
    # A supported Boolean lattice falls into separated strips and folded tokens.
    for row in reversed(range(3)):
        y=33+24*row+q*q*(14+4*row)
        pts=[(24+20*j,y+q*5*math.sin(j*1.7+row)) for j in range(5)]
        _ribbon(c,pts,GHOST_CYAN,5,a*(1-.7*q))
        for j in range(4):
            x=34+20*j+q*8*math.sin(row*2+j*1.9)
            yy=y+q*6*math.sin(j*1.7+row)
            _seal(c,(x,yy),9,(row+j)%2,a,turn=q*(.4+((row+j)%3)*.7))
    if q>.1:
        _shards(c,(64,79),q,GHOST_VIOLET,8,29,a,start=4,aspect=.75)


def _half_disk(c,o,r,bit,alpha,angle):
    """Exactly one semicircle per truth value; neither is a blended state."""
    if r<1 or alpha<=.005:
        return
    color=_color(bit); body=TRUE if bit else FALSE
    start=angle+(-math.pi/2 if bit else math.pi/2)
    outline=_path(o,r,r,start,start+math.pi,42)+[o]
    c.polygon(outline,_mul_alpha(body,.92*alpha),_mul_alpha(INK,.93*alpha),1.6)
    inner=_path(o,r*.84,r*.84,start,start+math.pi,40)
    c.polygon(inner+[o],_mul_alpha(_shade(body,-.13),alpha))
    _ribbon(c,_path(o,r*.90,r*.90,start+.05,start+math.pi-.05),color,max(3,r*.13),alpha,False)
    pos=_polar(o,r*.46,angle+(0 if bit else math.pi))
    _glyph(c,pos,r*.34,bit,color,alpha)


def _draw_bivalence(c,p,strong):
    q=_ease_out(p); a=_fade(p,.60 if strong else .74)
    r=15+(32 if strong else 18)*q
    # Both halves share the same diameter. The strong answer releases two
    # pressure fronts instead of merely scaling the weak animation.
    for bit in (0,1):
        _half_disk(c,CENTER,r,bit,a,0.)
    if strong:
        # Each binary half releases its own pressure sheet. The arcs retain
        # their side of the diameter; their open ends peel away from the seal.
        for bit in (0,1):
            ang=math.pi if bit==0 else 0.
            radius=24+28*q
            _ribbon(c,_path(CENTER,radius,radius*.96,ang-1.31,ang+1.31,42),_color(bit),13*(1-.78*q),a)
        _ring(c,CENTER,24+28*q,LOGIC_GOLD,5*(1-.60*q),a*.70,phase=.22,segments=4)
        _shards(c,CENTER,p,GHOST_CYAN,10,52,a,start=20)
    else:
        _ring(c,CENTER,r+5,GHOST_CYAN,4,a*.55,phase=.3,segments=2)


def _draw_modus_dash(c,p):
    q=_ease_out(p); a=_fade(p,.65)
    for sign in (-1,1):
        pts=[(8+94*j/30,64+sign*(8+14*math.sin(math.pi*j/30))*(1-.3*q)+3*math.sin(TAU*(j/30-p))) for j in range(31)]
        _ribbon(c,pts,GHOST_CYAN,13,a*.83)
    # A sequence of stretched cloth folds moves down the wake. They remain
    # outside the arrow so its logical direction stays legible.
    for i in range(3):
        f=(i+q)/3
        x=25+60*f
        for side in (-1,1):
            pts=[(x-16,64+side*(16+8*f)),(x-4,64+side*(24+5*f)),(x+10,64+side*16)]
            _ribbon(c,pts,GHOST_HI,6*(1-.45*f),a*(.78-.30*f))
    _bolt_arrow(c,(18,64),(111,64),LOGIC_GREEN,a,17.)
    _seal(c,(24,64),13,1,a)
    _seal(c,(106,64),13,1,a)
    for i in range(3):
        x=42+16*i-16*q
        _glyph(c,(x,43 if i%2==0 else 85),6,1,LOGIC_GREEN,a*.70)


def _draw_modus_impact(c,p):
    q=_ease_out(p); a=_fade(p,.56)
    # Implication ends at the authored contact plane x=24. The outgoing stamp
    # travels along +x, not behind the collision point.
    _bolt_arrow(c,(24,64),(63+27*q,64),LOGIC_GREEN,a,16*(1-.45*q))
    _ring(c,(33,64),9+15*q,LOGIC_GOLD,7*(1-.55*q),a,phase=-.8,segments=3,aspect=1.)
    _seal(c,(71+23*q,64),12+4*q,1,a)
    _shards(c,(48,64),p,GHOST_HI,8,43,a,start=7,phase=.2,aspect=.8)


def _gate_wall(c,side,inner,top,bottom,width,bit,p,alpha):
    """Vertical billowing panels with a straight inner edge. The gap stays
    empty even when the outside of the cloth flutters."""
    color=_color(bit); body=TRUE if bit else FALSE
    edge=64+side*inner
    ys=[_lerp(top,bottom,j/32) for j in range(33)]
    outside=[(edge+side*width*(.76+.18*math.sin(TAU*j/32+p*TAU)+.06*math.cos(3*TAU*j/32-p*TAU)),y) for j,y in enumerate(ys)]
    points=[(edge,top),(edge,bottom)]+outside[::-1]
    c.polygon(points,_mul_alpha(body,.84*alpha),_mul_alpha(INK,.75*alpha),1.3)
    for frac in (.28,.66):
        _ribbon(c,[(edge+(x-edge)*frac,y) for x,y in outside],_shade(body,-.30 if frac==.28 else .43),4.2,.86*alpha,False)
    _ribbon(c,[(edge,top),(edge,bottom)],color,5.5,alpha,False)
    _glyph(c,(edge+side*width*.52,(top+bottom)/2),min(13,width*.41),bit,color,alpha)


def _draw_upb_windup(c,p):
    q=smoothstep(p)
    # Four frames, final frame clear as before. Compression is completed in the
    # third visible frame so the exact 180 ms startup remains readable.
    for side,bit in ((-1,0),(1,1)):
        _gate_wall(c,side,24-13*q,24+7*q,104-7*q,29,bit,p,1.)
    _ribbon(c,[(64,105),(64,27)],GHOST_HI,3+8*q,.48+.48*q)
    _ring(c,CENTER,38-17*q,LOGIC_GOLD,4+3*q,.76,phase=p,segments=2,aspect=.68)


def _draw_upb_launch(c,p):
    q=_ease_out(p); a=_fade(p,.58)
    # The origin is (64,84). The plume expands UP from that point.
    top=67-49*q
    for side,bit in ((-1,0),(1,1)):
        pts=[(64+side*(7+6*q),94),(64+side*(15+15*q),70),(64+side*(10+12*q),top+8),(64+side*6,top)]
        _ribbon(c,pts,_color(bit),14*(1-.42*q),a)
        _seal(c,(64+side*(19+15*q),76-30*q),11,bit,a*.9)
    _bolt_arrow(c,(64,85),(64,max(12,top-4)),GHOST_HI,a,19*(1-.6*q))
    _ring(c,(64,84),16+33*q,GHOST_CYAN,8*(1-.7*q),a,segments=4,aspect=.33)
    _shards(c,(64,84),p,LOGIC_GOLD,9,42,a,start=8,aspect=.48)


def _draw_upb_ascent(c,p):
    q=_ease_out(p); a=_fade(p,.73)
    # Follow-source wake, drawn below the origin. It is a downward-streaming
    # sheet behind the upward-travelling actor, not a duplicate ghost body.
    for side,bit in ((-1,0),(1,1)):
        pts=[]
        for j in range(32):
            u=j/31
            pts.append((64+side*(12+17*u)+4*math.sin(TAU*(u-p)),37+75*u))
        _ribbon(c,pts,_color(bit),15*(1-.36*q),a*.81)
        for i in range(3):
            t=(p+i/3)%1
            y=42+70*t
            opacity=math.sin(math.pi*t)*a
            _glyph(c,(64+side*(23+4*t),y),7,bit,_color(bit),opacity)
    _ribbon(c,[(64,24),(60,61),(67,94),(64,116)],GHOST_CYAN,15*(1-.62*q),a*.61)


def _draw_upb_gate(c,p):
    q=_step(p,0,.48); a=_fade(p,.72)
    for side,bit in ((-1,0),(1,1)):
        _gate_wall(c,side,8+21*q,14+8*p,111-5*p,25,bit,p,a)
    _bolt_arrow(c,(64,97),(64,25),GHOST_HI,a*.78,10.)


def _draw_upb_tail(c,p):
    q=_ease_out(p); a=_fade(p,.55)*.64
    # Residual cloth peels downward and apart; no arrow, upward front, or flash.
    for side,bit in ((-1,0),(1,1)):
        pts=[(64+side*(9+16*q),65+14*q),(64+side*(19+18*q),79+12*q),(64+side*(28+17*q),99+13*q)]
        _ribbon(c,pts,GHOST_CYAN if bit else GHOST_VIOLET,10*(1-.58*q),a)
        for j in range(3):
            x=64+side*(16+8*j+11*q)
            y=72+11*j+9*q
            _glyph(c,(x,y),5.5*(1-.40*q),bit,_color(bit),a*(1-.17*j))


def _draw_reductio_drop(c,p):
    q=_step(p,0,.67); a=_fade(p,.70)
    # Two opposed premises converge into the downward-pointing contradiction.
    for side,bit in ((-1,1),(1,0)):
        x=64+side*(30-22*q); y=26+25*q
        pts=[(64+side*37,12),(x,y),(64,106)]
        _ribbon(c,pts,_color(bit),18*(1-.24*q),a)
        _seal(c,(x,y),13,bit,a)
    _bolt_arrow(c,(64,44),(64,113),LOGIC_GOLD,a,14.)


def _draw_reductio_impact(c,p):
    q=_ease_out(p); a=_fade(p,.55); origin=(64.,94.)
    # Surface contact is fixed. Fragments spread above it rather than through
    # the terrain, and the contradiction mark fractures along its two arms.
    for side,bit in ((-1,0),(1,1)):
        x=64+side*(10+30*q); y=94-(10+24*q)
        _ribbon(c,[origin,(64+side*20,85),(x,y)],_color(bit),15*(1-.52*q),a)
        _seal(c,(x,y),12*(1-.30*q),bit,a,turn=side*q*1.2)
    r=12+35*q
    _ribbon(c,_path(origin,r,r*.43,math.pi,TAU,40),GHOST_HI,9*(1-.66*q),a)
    # Crossed incompatible values at contact. No third truth value is assigned.
    extent=12+7*q
    for sign,col in ((-1,LOGIC_RED),(1,LOGIC_GREEN)):
        _ribbon(c,[(64-sign*extent,79-extent),(64+sign*extent,79+extent)],col,8*(1-.4*q),a)
    for i in range(8):
        ang=math.pi+math.pi*(i+.5)/8
        rr=12+38*q*(.7+.3*(i%3)/2)
        pt=_polar(origin,rr,ang)
        _glyph(c,pt,4.8*(1-.4*q),i%2,_color(i%2),a*(1-.5*q))


def _draw_reductio_bounce(c,p):
    q=_ease_out(p); a=_fade(p,.66)
    root=(64,94)
    # Reverse the proof-tree: two rising branches are separated from contact.
    for side,bit in ((-1,0),(1,1)):
        pt=(64+side*(11+26*q),77-46*q)
        pts=[root,(64+side*7,76),(pt[0],pt[1]+5),pt]
        _ribbon(c,pts,_color(bit),12*(1-.42*q),a)
        _seal(c,pt,12,bit,a)
    _bolt_arrow(c,root,(64,55-34*q),GHOST_HI,a,14*(1-.5*q))


DRAWERS = {
    "boo_pop": _draw_boo_pop,
    "true_sigil": lambda img,p: _draw_sigill(img,p,1),
    "false_sigil": lambda img,p: _draw_sigill(img,p,0),
    "binary_toggle": _draw_binary_toggle,
    "not_inversion": _draw_not_inversion,
    "and_converge": _draw_and_converge,
    "xor_split": _draw_xor_split,
    "ghost_afterimage": _draw_ghost_afterimage,
    "proof_collapse": _draw_proof_collapse,
    "bivalence_weak": lambda img,p: _draw_bivalence(img,p,False),
    "bivalence_strong": lambda img,p: _draw_bivalence(img,p,True),
    "modus_ponens_dash": _draw_modus_dash,
    "modus_ponens_impact": _draw_modus_impact,
    "excluded_middle_windup": _draw_upb_windup,
    "excluded_middle_launch": _draw_upb_launch,
    "excluded_middle_ascent": _draw_upb_ascent,
    "excluded_middle_gate": _draw_upb_gate,
    "excluded_middle_tail": _draw_upb_tail,
    "reductio_drop": _draw_reductio_drop,
    "reductio_impact": _draw_reductio_impact,
    "reductio_bounce": _draw_reductio_bounce,
}


def _origin_for(anim: str) -> Point:
    if anim in {"modus_ponens_dash", "modus_ponens_impact"}:
        return (24.0, 64.0)
    if anim in {"reductio_impact", "reductio_bounce"}:
        return (64.0, 94.0)
    if anim in {"excluded_middle_launch", "excluded_middle_ascent", "excluded_middle_gate", "excluded_middle_tail"}:
        return (64.0, 84.0)
    return (64.0, 64.0)


def _frame_progress(anim: str, frame_idx: int, nframes: int) -> float:
    if anim in LOOPS:
        return frame_idx / max(1, nframes)
    return frame_idx / max(1, nframes - 1)


def _phase(anim: str, p: float) -> str:
    if anim in LOOPS:
        return "sustain"
    if anim == "excluded_middle_windup":
        return "compress"
    if anim == "excluded_middle_launch":
        return "resolve" if p < 0.45 else "launch"
    if anim in {"excluded_middle_ascent", "excluded_middle_gate"}:
        return "ascent"
    if anim == "excluded_middle_tail":
        return "committed_tail"
    if anim == "reductio_drop":
        return "assumption" if p < 0.5 else "contradiction"
    if anim == "reductio_bounce":
        return "reversal"
    if p < 0.20:
        return "onset"
    if p < 0.66:
        return "active"
    return "dissipate"


def _intensity(anim: str, p: float) -> float:
    if anim in LOOPS:
        return round(0.66 + 0.16 * (0.5 + 0.5 * math.sin(math.tau*p)),4)
    if anim == "excluded_middle_windup":
        return round(0.35 + 0.65*smoothstep(p),4)
    if anim in {"excluded_middle_launch", "reductio_impact", "bivalence_strong"}:
        return round(math.sin(math.pi*clamp(p))**0.45,4)
    return round(max(0.0,1.0-0.68*smoothstep(p)),4)


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    p = _frame_progress(anim, frame_idx, nframes)
    if anim not in LOOPS and frame_idx == nframes - 1:
        return Image.new("RGBA", FRAME_SIZE, (0,0,0,0))
    canvas = Canvas(FRAME_SIZE, SUPER)
    try:
        DRAWERS[anim](canvas,p)
    except KeyError as exc:
        raise ValueError(f"unknown animation: {anim}") from exc
    return canvas.image.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    p=_frame_progress(anim,frame_idx,nframes)
    ox,oy=_origin_for(anim)
    anchors={"origin":{"x":ox,"y":oy}}
    placement=EFFECT_SPECS[anim]["placement"]
    if placement=="contact_point":
        anchors["contact"]={"x":ox,"y":oy}
    if placement=="feature_point":
        anchors["feature"]={"x":ox,"y":oy}
    return {
        "anchors":anchors,
        "effect":{
            "family":EFFECT_SPECS[anim]["family"],
            "phase":_phase(anim,p),
            "progress":round(p,4),
            "intensity_hint":_intensity(anim,p),
            "clear_frame":bool(anim not in LOOPS and frame_idx==nframes-1),
        },
    }


def _frame_notes(anim: str, nframes: int) -> List[dict]:
    return [
        {
            "frame":i,
            "phase":_phase(anim,_frame_progress(anim,i,nframes)),
            "progress":round(_frame_progress(anim,i,nframes),4),
            "intensity_hint":_intensity(anim,_frame_progress(anim,i,nframes)),
            "clear_frame":bool(anim not in LOOPS and i==nframes-1),
        }
        for i in range(nframes)
    ]


def _authoring_document() -> dict:
    rows={name:(frames,duration) for name,frames,duration in ROWS}
    animations={}
    for name,spec in EFFECT_SPECS.items():
        nframes,duration=rows[name]
        animations[name]={
            **spec,
            "frame_count":nframes,
            "frame_duration_ms":duration,
            "total_duration_ms":nframes*duration,
            "origin_anchor":"origin",
            "completion_hint":"loop_until_cancelled" if spec["loop"] else "despawn_after_clear_frame",
            "frames":_frame_notes(name,nframes),
        }
    return {
        "schema":"ambition.sprite_vfx_authoring",
        "schema_version":1,
        "target":TARGET_NAME,
        "character_context":{
            "character_id":"smash_george_booul",
            "parody":"George Boole as a classic bedsheet ghost; boo is the pun",
            "visual_language":"binary TRUE/FALSE logic plus restrained spectral comedy",
        },
        "status":"authoring_hints_not_yet_runtime_contract",
        "coordinate_space":"logical_frame_pixels; atlas frames are trimmed with logical offsets",
        "move_timing_notes":{
            "excluded_middle":{
                "up_b":True,
                "windup_ms":180,
                "set_impulse_at_ms":180,
                "ascent_speed_units_per_s":1020,
                "nominal_time_to_apex_ms":450,
                "committed_until_ms":1150,
                "content_rule":"one save, not flight; tail must read as commitment rather than a second boost",
            },
            "modus_ponens":{"set_horizontal_impulse_at_ms":200},
            "reductio":{"set_downward_impulse_at_ms":160,"on_hit_technique":"pogo_bounce"},
            "bivalence":{"early_active_at_ms":300,"late_active_at_ms":420},
        },
        "author_owned_fields":[
            "frame timing and semantic anchors",
            "move/event synchronization hints",
            "startup/active/impact/sustain/release/aftermath relationship",
            "orientation and attachment intent",
            "loop/completion intent",
            "blend/layer hints",
            "paired SFX cue suggestion",
            "visual phase and intensity",
        ],
        "runtime_promotion_notes":[
            "Current runtime manifests preserve frame anchors but not the arbitrary effect payload or this sidecar.",
            "Treat row timing and anchors as authoritative now; do not re-measure pivots from alpha bounds.",
            "Promote move-event binding as a generic content mapping. Do not add George-specific branches to rendering or movement code.",
            "Up-B launch should synchronize to the authored Set impulse at 0.18 s, not to a guessed animation frame.",
            "The windup is intentionally exactly 180 ms so visual and audio tell can span press-to-impulse without retiming.",
            "The ascent assets orient to gravity-up. Camera rotation and local gravity belong to presentation transforms, not duplicated sprite rows.",
            "One-shots end clear. ghost_afterimage is periodic and may loop while the source is in the corresponding presentation state.",
        ],
        "animations":animations,
    }


def write_authoring_sidecar(out_dir: Path) -> Path:
    path=out_dir/AUTHORING_FILE
    path.write_text(safe_dump(_authoring_document(),sort_keys=False,width=120),encoding="utf8")
    return path


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    outputs=build_sheet(
        fx=FX,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        auto_crop=False,
        trim=True,
        crop_margin=5,
        actor_metadata=ACTOR_METADATA,
    )
    authoring=write_authoring_sidecar(out_dir)
    return [outputs["spritesheet"],outputs["yaml"],outputs["ron"],outputs["actor"],authoring,outputs["preview"],outputs["canonical"],outputs["canonical_transparent"]]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(TARGET_NAME,ROWS,_draw_frame,Path(out_dir),frame_size=FRAME_SIZE,crop_margin=5)
