#!/usr/bin/env python3
"""Draw the Absurd General in Gate Authority command dress.

Run ``uv run python scripts/svg_art/authority_general_art.py`` to update the
committed SVG. The existing authority_general rig owns the motion; do not run
the legacy absurd_general rig builder to regenerate this variant.

Keep his boxy coat, stick legs, bulb nose, gritted teeth and ordinary officer's
cap. All uniform decorations live on the coat, and the sash covers the medal
rack where they cross. The command pointer and gripping hand share the far wrist bone.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "ambition_sprite2d_renderer" / "data" / "characters" / "authority_general" / "authority_general.svg"
VIEW = "General - Three Quarter Right"

O = "#181512"  # the ink
COAT, COAT_DARK, COAT_LIGHT = "#24365c", "#172441", "#516a99"
TRIM = "#0f1728"
HAT, HAT_DARK, HAT_LIGHT = "#22355f", "#121e36", "#5b75a6"
GOLD, GOLD_DARK = "#e2af4b", "#9d6a15"
SKIN, SKIN_SHADE, NOSE = "#e0a27f", "#b8725f", "#e9a48a"
RED = "#b3312c"
SASH, SASH_LIGHT, SASH_DARK = "#d8b870", "#f4dfa7", "#aa7831"
SHOE = "#201d17"
WHITE = "#fff0db"
BLUE = "#3f6fb5"

#: The ground, in SVG units. The frame of the rig puts it at its ground line.
GROUND_Y = 600.0
#: Where each bone turns (SVG units): ``bone: (parent, x, y)``, parents first.
JOINTS: Dict[str, Tuple[str, float, float]] = {
    "body": ("", 322.0, 528.0),
    "torso": ("body", 322.0, 528.0),
    "head": ("torso", 332.0, 318.0),
    "hat": ("head", 334.0, 212.0),
    "near_arm_upper": ("torso", 242.0, 346.0),
    "near_epaulette": ("torso", 242.0, 346.0),
    "near_arm_lower": ("near_arm_upper", 192.0, 420.0),
    "far_arm_upper": ("torso", 414.0, 346.0),
    "far_arm_lower": ("far_arm_upper", 482.0, 416.0),
    "far_hand": ("far_arm_lower", 470.0, 452.0),
    "near_leg": ("body", 344.0, 524.0),
    "near_foot": ("near_leg", 344.0, 588.0),
    "far_leg": ("body", 300.0, 524.0),
    "far_foot": ("far_leg", 300.0, 588.0),
}


def path(d: str, fill: str, stroke: str = "", width: float = 0.0) -> str:
    out = f'<path d="{d}" fill="{fill}"'
    if stroke:
        out += f' stroke="{stroke}" stroke-width="{width:g}" stroke-linejoin="round"'
    return out + "/>"


def line(d: str, stroke: str, width: float) -> str:
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width:g}" stroke-linecap="round" stroke-linejoin="round"/>'


def tube(a: Tuple[float, float], b: Tuple[float, float], width: float, fill: str) -> List[str]:
    """A limb from ``a`` to ``b``: a thick line with round ends, in ink and then in ``fill``."""
    d = f"M{a[0]:g} {a[1]:g} L{b[0]:g} {b[1]:g}"
    return [line(d, O, width + 13), line(d, fill, width)]


def star(cx: float, cy: float, r: float, turn: float = -90.0, points: int = 5) -> str:
    pts = []
    for i in range(points * 2):
        rad = r if i % 2 == 0 else r * (0.42 if points == 5 else 0.6)
        ang = math.radians(turn + 180.0 / points * i)
        pts.append(f"{cx + rad * math.cos(ang):.1f} {cy + rad * math.sin(ang):.1f}")
    return "M" + " L".join(pts) + " Z"


def authority_emblem(cx: float, cy: float, r: float, stroke: str, accent: str | None = None, width: float = 3.0) -> List[str]:
    accent = accent or stroke
    return [
        ellipse(cx, cy, r * 1.08, r * 0.76, "none", stroke, width),
        line(f"M{cx:g} {cy - r * 1.18:g} L{cx:g} {cy + r * 1.18:g}", accent, width),
    ]


def circle(cx: float, cy: float, r: float, fill: str, stroke: str = "", width: float = 0.0) -> str:
    out = f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{fill}"'
    if stroke:
        out += f' stroke="{stroke}" stroke-width="{width:g}"'
    return out + "/>"


def ellipse(cx: float, cy: float, rx: float, ry: float, fill: str, stroke: str = "", width: float = 0.0) -> str:
    out = f'<ellipse cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="{ry:g}" fill="{fill}"'
    if stroke:
        out += f' stroke="{stroke}" stroke-width="{width:g}"'
    return out + "/>"


def medal(x: float, y: float, ribbon: str, kind: str) -> List[str]:
    """A medal that hangs from a ribbon. ``(x, y)`` is the top of the ribbon."""
    out = [path(f"M{x - 7:g} {y:g} L{x + 7:g} {y:g} L{x + 5:g} {y + 16:g} L{x:g} {y + 20:g} L{x - 5:g} {y + 16:g} Z", ribbon, O, 2.5)]
    cy = y + 28
    if kind == "disc":
        out.append(circle(x, cy, 8, GOLD, GOLD_DARK, 3))
    elif kind == "star":
        out.append(path(star(x, cy, 10), GOLD, GOLD_DARK, 2.5))
    else:
        out.append(path(f"M{x - 3:g} {cy - 9:g} h6 v6 h6 v6 h-6 v6 h-6 v-6 h-6 v-6 h6 Z", GOLD, GOLD_DARK, 2.5))
    return out


def leg(x: float, fill: str, stripe: str) -> List[str]:
    """One leg like a stick, from the hem of the coat to the ankle."""
    return [
        path(f"M{x - 9:g} 512 L{x + 9:g} 512 L{x + 7:g} 590 L{x - 7:g} 590 Z", fill, O, 6),
        line(f"M{x:g} 520 L{x:g} 586", stripe, 3),
    ]


def foot(x: float, fill: str) -> List[str]:
    return [
        path(
            f"M{x - 12:g} 586 C{x - 12:g} 578 {x + 10:g} 578 {x + 14:g} 584 L{x + 30:g} 592 "
            f"C{x + 37:g} 596 {x + 35:g} 603 {x + 28:g} 603 L{x - 10:g} 603 C{x - 15:g} 603 {x - 15:g} 594 {x - 12:g} 586 Z",
            fill, O, 6,
        ),
        line(f"M{x + 6:g} 588 L{x + 24:g} 596", "#4a443a", 3),
    ]


def cuff(a: Tuple[float, float], b: Tuple[float, float], width: float) -> List[str]:
    """Three gold rings on a sleeve, near its end ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    ux, uy, px, py = dx / n, dy / n, -dy / n, dx / n
    out = []
    for back in (16.0, 26.0, 36.0):
        cx, cy = b[0] - ux * back, b[1] - uy * back
        h = width / 2 - 2
        out.append(line(f"M{cx - px * h:.1f} {cy - py * h:.1f} L{cx + px * h:.1f} {cy + py * h:.1f}", GOLD, 5))
    return out



def wrist_group(wrist: Tuple[float, float], angle: float, art: List[str]) -> str:
    """Local artwork with origin at the sleeve opening, +y along the hand."""
    return (f'<g transform="translate({wrist[0]:g} {wrist[1]:g}) rotate({angle:g})">'
            + ''.join(art) + '</g>')


def sleeve_end(elbow: Tuple[float, float], wrist: Tuple[float, float], width: float,
               fill: str) -> List[str]:
    """A round elbow and a flat, angled cuff opening, not a ball at the wrist."""
    dx, dy = wrist[0]-elbow[0], wrist[1]-elbow[1]
    n = math.hypot(dx, dy)
    ux, uy = dx/n, dy/n
    # Local y follows the forearm, allowing the cap of the sleeve to be flat.
    angle = math.degrees(math.atan2(-ux, uy))
    h = width/2
    return [*tube(elbow, (wrist[0]-ux*24, wrist[1]-uy*24), width, fill),
            wrist_group(wrist, angle, [
                path(f'M{-h:g} -30 L{h:g} -30 L{h+1:g} -2 Q0 3 {-h-1:g} -2 Z',
                     fill, O, 5),
                path(f'M{-h+3:g} -23 L{-h+9:g} -23 L{-h+9:g} -4 L{-h+3:g} -5 Z',
                     COAT_LIGHT),
                *[line(f'M{-h+1:g} {y:g} L{h-1:g} {y:g}', GOLD, 4.4)
                  for y in (-24, -15, -6)],
                line(f'M{-h:g} -1 Q0 4 {h:g} -1', O, 3.5),
            ])]


def near_hand(wrist: Tuple[float, float], *, salute: bool = False) -> str:
    """A compact four-finger cartoon hand, or fingers extended for the salute."""
    if salute:
        art = [path('M-10 -4 L10 -4 Q15 0 15 8 L15 24 Q15 31 11 31 '
                    'Q7 33 4 29 Q0 34 -4 29 Q-9 32 -12 26 L-14 14 '
                    'Q-22 15 -22 9 Q-21 4 -13 0 Z', SKIN, O, 4.8),
               path('M-10 2 Q-12 15 -7 25 Q-2 29 3 27 L0 9 Z', SKIN_SHADE),
               line('M-10 7 Q-5 11 -11 15', O, 2.7),
               line('M4 11 L4 27 M-3 11 L-3 25', SKIN_SHADE, 2.5)]
    else:
        art = [path('M-11 -5 Q-1 -8 10 -5 L15 2 Q21 5 20 13 '
                    'Q20 19 14 21 Q14 28 7 28 Q2 30 -2 26 '
                    'Q-8 29 -13 23 Q-19 20 -17 12 L-14 2 Z', SKIN, O, 5.3),
               path('M-13 8 Q-16 20 -10 23 Q-5 26 -2 23 Q3 28 9 24 '
                    'L10 20 Q-5 18 -8 6 Z', SKIN_SHADE),
               line('M8 2 Q16 6 13 13 Q10 17 4 15 L1 12', O, 3.5),
               line('M-7 15 Q-5 19 -5 24 M2 17 Q4 20 4 26', O, 2.8),
               line('M-9 2 Q-3 -1 3 1', '#f6c3ab', 3)]
    return wrist_group(wrist, -math.degrees(math.atan2(46, 52)),
                       ['<g transform="scale(1.13)">' + ''.join(art) + '</g>'])


def baton_and_grip(wrist: Tuple[float, float]) -> Tuple[str, str]:
    """A slim command pointer held in the same wrist-local frame as the hand.

    Keep the earlier pointer/swagger-stick read rather than a chunky ceremonial
    baton. The shaft stays thin, the grip stays articulated, and the prop still
    shares the wrist bone so it never slides in the hand.
    """
    angle = 128.0
    staff = [
        # A long, slim black pointer with a subtle highlight.
        line('M-30 15 L86 15', O, 8.2),
        line('M-29 15 L85 15', '#2f2b31', 4.6),
        line('M-26 13 L82 13', '#8d8a93', 1.8),
        # Brass ferrule at the grip.
        line('M-19 10 L-19 20', GOLD, 3.6),
        line('M-13 10 L-13 20', GOLD, 3.6),
        # Small brass end-cap at the back.
        circle(-30, 15, 5.2, GOLD, O, 3.0),
        # Pointer tip: neat brass bead plus taper, not a bulbous pommel.
        path('M82 15 L92 11 L98 15 L92 19 Z', GOLD, O, 2.8),
        circle(98, 15, 4.8, GOLD, O, 2.8),
        line('M84 13 L92 15', '#f7de94', 1.8),
    ]
    # Reverse the shaft so the longer end projects upward/outward in the idle pose.
    staff = ['<g transform="translate(0 30) scale(-1 -1)">' + ''.join(staff) + '</g>']
    hand = [path('M-10 -6 L10 -6 Q15 -1 15 7 L20 12 Q23 18 18 22 '
                 'Q19 28 12 30 Q8 35 3 31 Q-2 35 -7 30 '
                 'Q-14 31 -16 24 L-18 13 Q-18 4 -10 -6 Z', SKIN, O, 5),
            path('M-15 11 Q-18 24 -9 28 Q-5 29 -4 25 L-5 10 Z', SKIN_SHADE),
            line('M13 7 Q4 4 1 11 Q0 15 8 17 L14 16', O, 3.4),
            line('M-8 16 Q-5 21 -6 28 M1 19 Q4 24 3 30 M10 21 Q13 25 12 28', O, 2.6),
            line('M-10 2 Q-5 -1 1 2', '#f6c3ab', 3)]
    return (wrist_group(wrist, angle, staff),
            wrist_group(wrist, angle, ['<g transform="translate(0 -1) scale(1.10)">' + ''.join(hand) + '</g>']))

def parts() -> Dict[str, List[str]]:
    j = JOINTS
    shoulder, elbow, fist = (242.0, 346.0), (192.0, 420.0), (238.0, 472.0)
    far_shoulder, far_elbow, far_fist = (414.0, 346.0), (482.0, 416.0), (470.0, 452.0)
    out: Dict[str, List[str]] = {}

    # The far arm: akimbo, behind the coat. Its elbow shows at the side.
    out["far-arm-upper"] = tube(far_shoulder, far_elbow, 40, COAT_DARK)
    out["far-arm-lower"] = sleeve_end(far_elbow, far_fist, 36, COAT_DARK)

    out["far-leg"] = leg(j["far_leg"][1], "#1b2946", GOLD_DARK)
    out["far-foot"] = foot(j["far_foot"][1], "#17140f")
    out["near-leg"] = leg(j["near_leg"][1], "#24365c", GOLD)
    out["near-foot"] = foot(j["near_foot"][1], SHOE)

    # The coat: a box, wide at the shoulder, with a hem as straight as a rule.
    out["torso"] = [
        path("M226 352 C226 328 246 314 276 312 L380 312 C408 314 424 328 426 352 L434 516 C434 532 424 540 410 540 L244 540 C230 540 220 532 220 516 Z", COAT, O, 8),
        # The side away from the light, and the band of the hem.
        path("M226 352 C226 338 234 326 246 320 L250 506 L221 506 Z", COAT_DARK),
        path("M221 506 L433 506 L434 516 C434 532 424 540 410 540 L244 540 C230 540 220 532 220 516 Z", COAT_DARK),
        line("M262 326 C300 320 350 320 392 328", COAT_LIGHT, 6),
        # The collar, and the line the coat closes on.
        path("M312 312 L350 356 L354 312 Z", TRIM, O, 5),
        path("M354 312 L356 356 L396 312 Z", TRIM, O, 5),
        line("M353 356 L358 538", TRIM, 5),
        line("M316 316 L349 352 M358 352 L392 316", GOLD, 3.5),
        *[circle(366, y, 6, GOLD, GOLD_DARK, 3) for y in (440, 524)],
        # He has more decorations than coat (Jon, 2026-10-13: "he needs more
        # badges and metals on his coat").
        # A rack of ribbons under the sash: four rows of four.
        *[
            path(f"M{242 + 19 * col} {372 + 13 * row} h17 v11 h-17 Z", colour, O, 2.5)
            for row, colours in enumerate((
                (RED, GOLD, BLUE, WHITE),
                (WHITE, RED, GOLD, BLUE),
                (BLUE, WHITE, RED, GOLD),
                (GOLD, BLUE, WHITE, RED),
            ))
            for col, colour in enumerate(colours)
        ],
        # Hanging medals on the coat, underneath the sash.
        *medal(374, 352, BLUE, "disc"),
        *medal(394, 358, RED, "star"),
        *medal(414, 366, "#7a4fa0", "cross"),
        # A second row of them under the ribbons.
        *medal(254, 420, RED, "star"),
        *medal(274, 420, "#7a4fa0", "disc"),
        *medal(294, 420, BLUE, "cross"),
        *medal(314, 420, GOLD_DARK, "disc"),
        # Two great orders below the belt.
        path(star(286, 508, 17, -90, points=8), GOLD, GOLD_DARK, 3),
        *authority_emblem(286, 508, 6, TRIM, TRIM, 2.6),
        path(star(408, 506, 15, -90, points=6), "#dfe3e6", "#7d858c", 3),
        *authority_emblem(408, 506, 5, BLUE, BLUE, 2.4),
        # The sash is a garment, so it occludes all the awards underneath it.
        path('M232 336 L262 314 L432 426 L433 458 L414 458 Z', SASH, O, 5),
        path('M234 338 L414 458 L432 458 L432 451 L241 329 Z', SASH_DARK),
        line('M253 325 L427 440', SASH_LIGHT, 4.2),
        line('M242 339 L418 454', GOLD_DARK, 2.6),
        # The belt overlaps the end of the sash; the buckle bears the GA glyph.
        path('M221 458 L433 458 L433 478 L221 478 Z', TRIM, O, 5),
        line('M228 461 L429 461', COAT_LIGHT, 2.8),
        path('M340 453 L371 453 L371 483 L340 483 Z', GOLD, GOLD_DARK, 3.5),
        path('M345 458 L366 458 L366 478 L345 478 Z', TRIM),
        *authority_emblem(355.5, 468, 7, GOLD, GOLD, 2.8),
        # Small rosettes attached to the sash itself, not coat medals.
        *[circle(x, y, 5.5, GOLD, GOLD_DARK, 2.4) for x, y in
          ((274, 339), (315, 367), (357, 394), (399, 422))],
        line('M233 528 Q325 535 421 528', GOLD_DARK, 3.8),
        # The stars of his rank on the collar.
        *authority_emblem(332, 328, 6, GOLD, GOLD_DARK, 2.2),
        *authority_emblem(376, 327, 6, GOLD, GOLD_DARK, 2.2),
        # The epaulettes, with a fringe.
        path("M440 324 C440 312 426 306 402 306 L384 308 L384 326 L430 336 C437 336 440 330 440 324 Z", GOLD, O, 6),
        line("M430 332 L430 346 M418 330 L418 344 M406 328 L406 342 M394 326 L394 340", GOLD_DARK, 4),
    ]

    out['baton'], out['far-hand'] = ([part] for part in baton_and_grip(far_fist))

    out['near-arm-upper'] = [*tube(shoulder, elbow, 44, COAT),
        path('M221 352 L235 349 L209 395 L197 402 Z', COAT_LIGHT),
    ]
    # Shoulder boards are mounted to the coat, with restrained swivel; they
    # should not flip upside down when the arm is raised.
    out['near-epaulette'] = [
        path('M212 324 C212 311 229 305 250 306 L272 308 L272 326 '
             'L222 336 Q212 337 212 324 Z', GOLD, O, 5.5),
        path('M216 326 Q241 329 266 319 L266 328 L220 338 Z', GOLD_DARK),
        line('M218 319 Q239 307 263 313', SASH_LIGHT, 4),
        *[line(f'M{x} {y} L{x-1} {y+11}', GOLD, 5.3)
          for x, y in ((222, 330), (233, 328), (244, 326), (255, 324), (266, 322))],
    ]
    out['near-arm-lower'] = sleeve_end(elbow, fist, 40, COAT)
    out['near-hand-fist'] = [near_hand(fist)]
    out['near-hand-salute'] = [near_hand(fist, salute=True)]

    # The head: wide at the jaw, an ear, grey hair under the hat, the brows.
    out["head"] = [
        ellipse(286, 270, 14, 19, SKIN, O, 6),
        line("M284 262 C290 266 290 274 285 279", SKIN_SHADE, 3),
        path("M276 262 C272 226 300 204 338 204 C372 204 396 222 400 250 C404 262 404 276 400 290 C396 310 376 326 346 328 C310 330 282 304 276 262 Z", SKIN, O, 8),
        path("M277 262 C275 240 281 222 293 212 L302 252 C298 264 290 272 280 278 Z", "#7a736a"),
        path("M300 300 C312 316 330 324 348 324 C330 328 308 320 296 304 Z", SKIN_SHADE),
        # The brows: one thick line that goes down to the nose from each side.
        line("M338 222 L386 242", O, 11),
        line("M422 226 L400 234", O, 9),
    ]
    out["eye-open"] = [
        ellipse(362, 250, 15, 12, WHITE, O, 5),
        circle(369, 251, 5.5, O),
        # His far eye: the nose is over its lower part, and the rest shows
        # between the nose and the peak of the cap (Jon, 2026-10-13: "a
        # little bit of the eye peaking out so you can see it").
        ellipse(404, 244, 9, 10, WHITE, O, 4),
        circle(407, 243, 4, O),
    ]
    out["eye-shut"] = [
        line("M348 252 C356 244 368 244 376 252", O, 6),
        line("M396 245 C400 239 408 239 412 245", O, 5),
    ]
    # The nose is a part of its own, over the eyes and the mouth: it is in
    # front of his far eye, so it is drawn over the lower part of that eye.
    out["nose"] = [
        path("M388 258 C404 246 434 250 446 268 C456 284 448 304 426 306 C406 308 390 296 386 280 Z", NOSE, O, 7),
        line("M404 260 C414 256 426 258 434 266", "#f6c3ab", 5),
        line("M402 294 C408 298 416 298 420 294", SKIN_SHADE, 4),
    ]
    # The teeth, shut tight.
    out["mouth-grit"] = [
        path("M332 292 C332 284 340 280 350 280 L394 284 C402 285 406 292 404 300 L400 312 C398 319 392 321 386 321 L350 321 C338 321 332 312 332 302 Z", WHITE, O, 7),
        line("M334 301 L403 303", O, 4),
        line("M350 282 L350 320 M364 282 L364 320 M378 283 L378 320 M391 285 L391 320", O, 3.5),
    ]
    # The mouth open: he shouts.
    out["mouth-open"] = [
        path("M332 288 C332 280 340 276 350 276 L396 280 C404 281 408 288 406 298 L400 326 C398 334 390 338 382 338 L352 338 C338 338 332 324 332 306 Z", "#5a1f24", O, 7),
        path("M336 286 C336 282 342 280 350 280 L394 283 C400 284 403 288 402 294 L338 292 Z", WHITE),
        line("M352 281 L352 292 M366 282 L366 293 M380 283 L380 293 M392 284 L392 294", O, 3),
        ellipse(368, 324, 17, 9, "#e2777c"),
    ]

    # The hat: an officer's peaked cap (Jon, 2026-10-13: "Just a normal
    # officer hat"). A wide crown that is higher at the front, a dark band
    # with a gold strap and its button, a black peak, a gold badge.
    out["hat"] = [
        path('M263 195 C253 178 259 162 281 154 C319 139 379 128 411 137 '
             'C431 144 434 164 425 183 Q416 201 402 204 '
             'C369 192 307 194 280 204 Q267 204 263 195 Z', HAT, O, 8),
        path('M263 195 Q254 175 274 157 Q268 180 288 198 L280 204 Q267 204 263 195 Z', HAT_DARK),
        line('M278 160 C316 145 377 135 411 142', HAT_LIGHT, 5),
        line('M266 193 C292 197 358 184 420 184', GOLD_DARK, 3.5),
        # A curved band cups the skull and covers the old hard hairline.
        path('M280 201 C309 191 375 192 401 203 L402 221 '
             'C372 211 310 211 280 226 Z', TRIM, O, 6),
        line('M283 218 C310 206 374 205 399 216', GOLD, 5.5),
        circle(287, 216, 6, GOLD, GOLD_DARK, 2.5),
        # Gold braided strap: a few broad stitches readable at sprite scale.
        *[line(f'M{x} {y} l5 -5', SASH_LIGHT, 2.5)
          for x,y in ((298,214),(309,212),(320,211),(331,210),(342,209),(353,209),(364,210),(375,211))],
        path('M353 214 C382 205 425 213 449 231 C429 240 390 241 355 232 Z', '#15171a', O, 7),
        path('M363 216 C390 210 422 218 436 229 Q402 225 366 224 Z', '#444d60'),
        line('M370 217 C395 216 419 219 435 226', '#8895a7', 3.5),
        circle(390, 166, 15, HAT_DARK, GOLD, 3.6),
        *authority_emblem(390, 166, 10, GOLD, GOLD, 3.1),
    ]
    return out


#: The parts, in the order they are drawn: (group id, label, part, bone, z, opacity channel).
LAYERS = [
    ("far-arm-upper", "Far Arm - Upper", "far_arm_upper", "far_arm_upper", 4, ""),
    ("far-arm-lower", "Far Arm - Lower", "far_arm_lower", "far_arm_lower", 5, ""),
    ("baton", "Swagger Stick", "baton", "far_hand", 6, ""),
    ("far-hand", "Baton Grip", "far_hand", "far_hand", 7, ""),
    ("far-leg", "Far Leg", "far_leg", "far_leg", 8, ""),
    ("far-foot", "Far Foot", "far_foot", "far_foot", 9, ""),
    ("near-leg", "Near Leg", "near_leg", "near_leg", 10, ""),
    ("near-foot", "Near Foot", "near_foot", "near_foot", 11, ""),
    ("torso", "Coat", "torso", "torso", 20, ""),
    ("near-arm-upper", "Near Arm - Upper", "near_arm_upper", "near_arm_upper", 30, ""),
    ("near-epaulette", "Near Epaulette", "near_epaulette", "near_epaulette", 31, ""),
    ("near-arm-lower", "Near Arm - Lower", "near_arm_lower", "near_arm_lower", 32, ""),
    ("near-hand-fist", "Near Hand - Fist", "near_hand_fist", "near_arm_lower", 33, "near_fist"),
    ("near-hand-salute", "Near Hand - Salute", "near_hand_salute", "near_arm_lower", 33, "near_salute"),
    ("head", "Head", "head", "head", 40, ""),
    ("eye-open", "Eyes - Open", "eye_open", "head", 41, "eye_open"),
    ("eye-shut", "Eyes - Shut", "eye_shut", "head", 41, "eye_shut"),
    ("mouth-grit", "Mouth - Teeth Shut", "mouth_grit", "head", 42, "mouth_grit"),
    ("mouth-open", "Mouth - Open", "mouth_open", "head", 42, "mouth_open"),
    ("nose", "Nose", "nose", "head", 43, ""),
    ("hat", "Hat", "hat", "hat", 50, ""),
]


def svg() -> str:
    drawn = parts()
    groups = []
    for group, label, part, bone, z, _channel in LAYERS:
        inner = "\n".join(f"      {element}" for element in drawn[group])
        groups.append(
            f'    <g id="{group}" inkscape:groupmode="layer" inkscape:label="{label}" '
            f'data-rig-part="{part}" data-rig-bone="{bone}" data-rig-z="{z}">\n{inner}\n    </g>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg"\n'
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"\n'
        '     width="640mm" height="640mm" viewBox="0 0 640 640"\n'
        '     data-character-design="authority-general-v2">\n'
        f'  <g id="absurd-general" inkscape:groupmode="layer" inkscape:label="{VIEW}">\n'
        + "\n".join(groups)
        + "\n  </g>\n</svg>\n"
    )


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".svg.tmp")
    tmp.write_text(svg(), encoding="utf8")
    tmp.replace(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
