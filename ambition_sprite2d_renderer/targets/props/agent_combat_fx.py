"""The move effects of the bossofthegame's named agents.

Clause's are gold and exact: rings about an open palm, and the triangle he
leaves by. Geppetto's are cyan thread with pink sparks. Wren's are gold bolts
and violet feathers. Each row is drawn about its centre, and the last frame is
clear; the moves are ``movesets/{clause,geppetto,wren}.ron``.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import WHITE, Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "agent_combat_fx"
FRAME_SIZE = (200, 200)
ORIGIN = (100.0, 100.0)
ROWS = [
    ("clause_ward", 12, 32), ("clause_finger_ring", 9, 30), ("clause_chop_spark", 9, 28), ("clause_triangle", 14, 40), ("clause_report_panel", 16, 60),
    ("geppetto_thread", 10, 32), ("geppetto_snap", 9, 30), ("geppetto_downbeat_ring", 11, 32), ("geppetto_lift_thread", 12, 34),
    ("wren_bolts", 11, 32), ("wren_wrench_ring", 10, 28), ("wren_floor_crack", 11, 34), ("wren_feathers", 14, 36),
    ("geppetto_note_0", 5, 24), ("geppetto_note_1", 5, 24), ("geppetto_note_2", 5, 24),
    ("geppetto_music_box", 16, 80), ("geppetto_crown", 10, 31), ("geppetto_orbit", 12, 29), ("geppetto_curtain", 9, 32),
]
FX = {"cue_family": "agent_combat", "residency": "Core", "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_agent_combat_fx", "display_name": "Agent Combat Effects"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "agent", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "agent", "overlay"],
}

GOLD = (255, 178, 58)
AMBER = (232, 104, 32)
PALE = (255, 240, 196)
CYAN = (64, 236, 255)
PINK = (250, 72, 158)
VIOLET = (146, 96, 222)
STEEL = (214, 218, 236)


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def _triangle(radius: float, turn: float = 0.0):
    return [polar(ORIGIN, -math.pi / 2 + turn + i * math.tau / 3, radius) for i in range(3)]


def _outline(c: Effect, pts, width: float, color, alpha: float, core=PALE) -> None:
    for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
        c.line([a, b], color, width * 2.2, alpha * 0.55)
        c.line([a, b], core, width, alpha)


def _squares(c: Effect, seed: int, t: float, reach: float, color, alpha: float) -> None:
    """Small square chips that leave the centre: Clause's bits."""
    for p in particles(seed, 14):
        d = (0.35 + 0.65 * p.speed) * reach * smoothstep(t)
        x, y = polar(ORIGIN, p.angle, d)
        s = (1.8 + 3.0 * p.size) * (1.0 - 0.7 * t)
        c.poly([(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], color if p.tone < 0.6 else PALE, alpha)


def _rays(c: Effect, t: float, count: int, inner: float, outer: float, color, alpha: float, turn: float = 0.0, width: float = 2.4) -> None:
    for i in range(count):
        a = turn + i * math.tau / count
        r0 = inner + (outer - inner) * smoothstep(t) * 0.8
        r1 = inner + (outer - inner) * min(1.0, 0.35 + smoothstep(t))
        c.ribbon([polar(ORIGIN, a, r0), polar(ORIGIN, a, (r0 + r1) / 2), polar(ORIGIN, a, r1)], [0.4, width * (1 - 0.6 * t), 0.2], color, alpha, core=WHITE)


def _clause(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.45, 0.97)
    q = smoothstep(t)
    if row == "clause_ward":
        # The great refusal: three rings and a turning star.
        c.glow(ORIGIN, 58 + 30 * q, GOLD, 0.5 * a)
        for i, r in enumerate((26, 46, 66)):
            c.ring(ORIGIN, r + 20 * q, 3.4 - 0.7 * i, GOLD, a, phase=(1 if i % 2 else -1) * (0.4 + 1.5 * t), count=4 - i, core=PALE)
        _rays(c, t, 8, 20, 90, GOLD, a * 0.9, turn=0.4 * t)
        _outline(c, _triangle(30 + 26 * q, 0.5 * t), 1.6, AMBER, a)
        c.glint(ORIGIN, 30 * (1 - 0.7 * t), PALE, fade(t, 0.1, 0.6))
        _squares(c, 41, t, 92, GOLD, a)
    elif row == "clause_finger_ring":
        # One fingertip, one point of light, and the blow stops at it.
        c.glow(ORIGIN, 26 + 16 * q, GOLD, 0.45 * a)
        c.ring(ORIGIN, 14 + 26 * q, 2.6, GOLD, a, phase=2.0 * t, count=2, core=PALE)
        c.ring(ORIGIN, 28 + 34 * q, 1.7, AMBER, a * 0.8, phase=-1.6 * t, count=3, core=PALE)
        _rays(c, t, 12, 10, 66, GOLD, a * 0.8, width=1.8)
        c.glint(ORIGIN, 20 * (1 - 0.6 * t), WHITE, a)
    elif row == "clause_chop_spark":
        # A small exact cut: one flat flash.
        c.glow(ORIGIN, 30, GOLD, 0.5 * a)
        x, y = ORIGIN
        w = 70 * (0.6 + 0.4 * q)
        c.ribbon([(x - w, y - 6 * q), (x, y), (x + w, y + 6 * q)], [0.2, 9 * (1 - q) + 1, 0.2], GOLD, a, core=WHITE)
        c.glint(ORIGIN, 34 * (1 - 0.8 * t), PALE, a, angle=0.2)
        _squares(c, 77, t, 58, AMBER, a)
    elif row == "clause_triangle":
        # The door he leaves by.
        grow = min(1.0, t / 0.3)
        c.glow(ORIGIN, 78 * grow, GOLD, 0.45 * a)
        outer = _triangle(88 * smoothstep(grow))
        c.poly(outer, GOLD, 0.30 * a)
        _outline(c, outer, 3.0, GOLD, a)
        _outline(c, _triangle(66 * smoothstep(grow)), 1.6, AMBER, a * 0.9)
        for i in range(4):
            u = (t * 1.6 + i / 4) % 1.0
            y = ORIGIN[1] + 44 - 118 * u
            half = max(0.0, (y - (ORIGIN[1] - 88)) * 0.577)
            c.line([(ORIGIN[0] - half * 0.8, y), (ORIGIN[0] + half * 0.8, y)], PALE, 1.4, a * (1 - u) * 0.8)
        _squares(c, 13, t, 96, GOLD, a)
    else:
        # The session report: a pane, a rule, and three ticked lines.
        up = min(1.0, t / 0.16)
        x, y = ORIGIN
        w, h = 58 * smoothstep(up), 40
        c.glow(ORIGIN, 60, AMBER, 0.28 * a)
        pane = [(x - w, y - h), (x + w - 8 * up, y - h), (x + w, y - h + 8), (x + w, y + h), (x - w + 8 * up, y + h), (x - w, y + h - 8)]
        c.poly(pane, (150, 62, 18), 0.78 * a)
        _outline(c, pane, 1.8, GOLD, a)
        if up >= 1.0:
            c.line([(x - 40, y - 26), (x + 30, y - 26)], PALE, 3.2, a)
            for i in range(3):
                shown = max(0.0, min(1.0, (t - 0.2 - 0.12 * i) / 0.1))
                ly = y - 10 + 17 * i
                if shown > 0:
                    c.poly([(x - 46, ly - 3), (x - 40, ly - 3), (x - 40, ly + 3), (x - 46, ly + 3)], GOLD, a)
                    c.line([(x - 34, ly), (x - 34 + (70 - 12 * i) * shown, ly)], PALE, 2.2, a * 0.92)


def _geppetto(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.4, 0.97)
    q = smoothstep(t)
    x, y = ORIGIN
    if row.startswith("geppetto_note_"):
        # The three voices have different flags as well as different colours.
        index = int(row[-1])
        color = (CYAN, PINK, GOLD)[index]
        tip = (x + 4, y - 10 - 2 * index)
        c.glow(ORIGIN, 17, color, .64 * a)
        c.ellipse((x - 1, y + 1), 6, 4, color, a)
        c.line([(x + 4, y), tip], WHITE, 2, a)
        for i in range(index+1):
            u,v=tip[0],tip[1]+4*i
            c.line([(u,v),(u+4,v+2),(u+6,v+5)],color,1.8,a)
        c.glint((x-2,y+1),5,WHITE,a)
    elif row == "geppetto_thread":
        # A shuttle goes out on a straight thread. The free ends whip back.
        tip = 95 - 138 * smoothstep(max(0., (t-.42)/.58))
        for j,color in enumerate((PINK,CYAN,GOLD)):
            pts=[]
            for i in range(29):
                u=i/28
                slack=(3+21*q)*math.sin(math.pi*u)
                pts.append((x-94+(tip+94)*u, y+slack*math.sin(math.tau*(u*1.4+j/3-t))))
            c.ribbon(pts,[2.5]*29,color,a,core=WHITE)
        c.glint((x+tip,y),12,CYAN,a,angle=2*t)
        c.ring((x+tip-6,y),10,2.5,GOLD,a,aspect=.68,core=WHITE)
    elif row == "geppetto_music_box":
        # A brass pedal pulses twice. It is level with the contact surface.
        beat=abs(math.sin(t*math.tau))
        alpha=fade(t,.87,1)
        c.glow(ORIGIN,32,CYAN,.24*alpha)
        for j in (-1,1):
            c.line([(x+j*24,y+3),(x+j*17,y+7),(x,y+7)],GOLD,3,alpha)
        c.line([(x-25,y),(x+25,y)],CYAN,3,alpha)
        for i in range(-2,3):
            h=3+(10-abs(i)*3)*beat
            c.line([(x+7*i,y),(x+7*i,y-h)],PINK if i%2 else CYAN,3,alpha)
        c.glint((x,y-9-11*beat),6,GOLD,alpha)
    elif row == "geppetto_crown":
        # The tips of five strings open into a fan above the baton.
        for i in range(-2,3):
            angle=-math.pi/2+.27*i*(.25+q)
            dst=polar((x,y+59),angle,125-abs(i)*14)
            color=PINK if i%2 else CYAN
            c.ribbon([(x,y+59), (x+14*i,y+16), dst],[1,5,2],color,a,core=WHITE)
            c.glint(dst,12+5*q,GOLD,a,angle=q)
        c.ring((x,y+42),20+38*q,3,CYAN,a,aspect=.24,core=WHITE)
    elif row == "geppetto_orbit":
        for i,color in enumerate((PINK,CYAN,GOLD)):
            angle=math.tau*(t+i/3)
            pts=[polar(ORIGIN,angle-.085*j,65+10*q,.82) for j in range(20)]
            c.ribbon(pts,[5*(1-j/20) for j in range(20)],color,a,core=WHITE)
            c.glint(pts[0],15,color,a,angle=angle)
        c.ring(ORIGIN,56+28*q,1.5,CYAN,a,aspect=.82)
    elif row == "geppetto_curtain":
        for i in range(-3,4):
            u=x+i*12
            end=y+67-abs(i)*11
            c.ribbon([(u,y-75),(u,y-4),(u,end)], [1,3,1], CYAN if i%2 else PINK,a,core=WHITE)
            c.glint((u,end),8,GOLD,a)
        c.ring((x,y+44),22+55*q,3,PINK,a,aspect=.24,core=WHITE)
    elif row == "geppetto_snap":
        c.glow(ORIGIN, 34, CYAN, 0.45 * a)
        for i in range(7):
            angle = i * math.tau / 7 + 0.3
            pts = [polar(ORIGIN, angle + 0.35 * math.sin(u * 1.3 + 5 * t), (12 + 50 * q) * u / 6) for u in range(7)]
            c.ribbon(pts, [0.4, 1.8, 2.0, 1.8, 1.4, 0.9, 0.2], PINK if i % 2 else CYAN, a, core=WHITE)
        c.glint(ORIGIN, 24 * (1 - 0.7 * t), WHITE, a)
    elif row == "geppetto_downbeat_ring":
        # A bar line of sound: flat rings with note heads on them.
        c.glow(ORIGIN, 62, PINK, 0.4 * a)
        for i in range(3):
            c.ring(ORIGIN, 18 + 20 * i + 24 * q, 3.0 - 0.6 * i, PINK if i % 2 else CYAN, a, phase=0.6 * i + t, count=2, core=WHITE)
        for p in particles(23, 8):
            at = polar(ORIGIN, p.angle, (26 + 60 * p.speed) * q)
            c.ellipse(at, 4.2, 3.0, CYAN if p.tone < 0.5 else PINK, a)
            c.line([(at[0] + 3.6, at[1]), (at[0] + 3.6, at[1] - 14)], WHITE, 1.4, a)
        c.glint(ORIGIN, 30 * (1 - 0.8 * t), WHITE, fade(t, 0.1, 0.6))
    else:
        # The thread that lifts him: straight up, out of the frame.
        for off, color in ((-9, PINK), (0, CYAN), (9, PINK)):
            pts = [(x + off * (1 - u / 12) + 3 * math.sin(u * 0.9 + 9 * t), y + 60 - 156 * u / 12) for u in range(13)]
            c.ribbon(pts, [max(0.4, 2.8 * (1 - 0.6 * t))] * 13, color, a, core=WHITE)
        c.ring((x, y + 58), 14 + 30 * q, 2.6, CYAN, a, aspect=0.32, phase=2 * t, count=2, core=WHITE)


def _wren(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.45, 0.97)
    q = smoothstep(t)
    x, y = ORIGIN
    if row == "wren_bolts":
        c.glow(ORIGIN, 40, GOLD, 0.4 * a)
        c.glint(ORIGIN, 34 * (1 - 0.8 * t), WHITE, fade(t, 0.15, 0.7))
        for p in particles(57, 9):
            at = polar(ORIGIN, p.angle, (18 + 66 * p.speed) * q)
            r = 3.4 + 3.4 * p.size
            turn = p.spin * 4 * t
            c.poly([polar(at, turn + i * math.tau / 6, r) for i in range(6)], GOLD if p.tone < 0.6 else STEEL, a)
            c.ellipse(at, r * 0.42, r * 0.42, (74, 50, 120), a)
    elif row == "wren_wrench_ring":
        c.arc(ORIGIN, 58 + 14 * q, -1.2 + 5.2 * t, 3.6 * (1 - 0.4 * t), 11 * (1 - 0.7 * t), GOLD, a, core=WHITE)
        c.arc(ORIGIN, 44 + 10 * q, 1.9 + 5.2 * t, 2.8 * (1 - 0.4 * t), 7 * (1 - 0.7 * t), VIOLET, a * 0.9, core=PALE)
    elif row == "wren_floor_crack":
        c.glow((x, y + 20), 60, GOLD, 0.38 * a, aspect=0.35)
        c.ring((x, y + 20), 26 + 58 * q, 4.0 * (1 - 0.5 * t), GOLD, a, aspect=0.28, phase=t, count=3, core=WHITE)
        for i in range(7):
            side = (i - 3) / 3
            tip = (x + side * 86 * min(1.0, 0.4 + q), y + 22 + 8 * abs(side))
            mid = (x + side * 42 + 5 * (-1) ** i, y + 18 - 5 * (-1) ** i)
            c.ribbon([(x + side * 8, y + 20), mid, tip], [3.6 * (1 - 0.6 * t), 2.4 * (1 - 0.6 * t), 0.2], VIOLET, a, core=PALE)
        for p in particles(91, 9, angle=-math.pi / 2, spread=2.2):
            at = polar((x, y + 18), p.angle, (16 + 64 * p.speed) * q)
            s = 2.0 + 3.4 * p.size
            c.poly([polar(at, p.angle + k * math.tau / 3 + 3 * t, s) for k in range(3)], STEEL, a)
    else:
        for p in particles(8, 13):
            at = polar(ORIGIN, p.angle, (14 + 74 * p.speed) * q)
            at = (at[0] + 6 * math.sin(7 * t + p.delay * 9), at[1] + 26 * t * t)
            turn = p.angle + p.spin * 1.6 * t
            tip, root = polar(at, turn, 11 + 7 * p.size), polar(at, turn + math.pi, 9)
            c.ribbon([root, at, tip], [0.4, 4.6 * (1 - 0.35 * t), 0.2], VIOLET if p.tone < 0.6 else GOLD, a, core=PALE)
        c.ring((x, y + 30), 16 + 40 * q, 2.4, VIOLET, a, aspect=0.32, phase=2 * t, count=3, core=PALE)


def render_frame(row, index, count):
    c = Effect(FRAME_SIZE, scale=3)
    t = index / max(1, count - 1)
    if t < 1.0:
        {"clause": _clause, "geppetto": _geppetto, "wren": _wren}[row.split("_", 1)[0]](c, row, t)
    return c.finish()


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
