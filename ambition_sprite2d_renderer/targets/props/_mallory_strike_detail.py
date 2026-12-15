"""Mallory's contact material, shared by both powered forms.

Normal strikes carry narrow branching wakes and a short compression flash;
never a persistent sigil at the tip. The inherited surface and debris are
still drawn in the engine's 192 x 96 swing space. This is presentation only.
"""
import math

from ...authoring.fx_motion import fade, particles, polar
from ._strike_fx_common import FRAME_SIZE, REACH, swing_point, swing_normal


def detail(c, path, pal, p):
    # Contact is hot immediately; filaments and fragments outlive its core.
    if p >= 1.:
        return
    gold = pal.body[1] > 100
    hot = fade(p, .025, .48)
    wake = fade(p, .16, .94)
    bx, by = swing_point(path, .79)
    x = max(30., min(REACH - 31., bx))
    y = max(24., min(FRAME_SIZE[1] - 24., by))
    c.glow((x, y), 30., pal.body, .48 * hot, aspect=.62)
    # Tapering material follows the actual sweep. The front edge reaches
    # the existing contact end on frame zero, then the trail eats its tail.
    start = .06 + .62 * p
    for j in range(3):
        pts, widths = [], []
        for i in range(51):
            u = i / 50
            t = start + (.99 - start) * u
            px, py = swing_point(path, t)
            nx, ny = swing_normal(path, t)
            bend = (j - 1) * (4. + 5. * math.sin(math.pi*u))
            bend += (1.8 if gold else 3.8) * math.sin(13*u - 8*p + j*2.1)
            bend *= math.sin(math.pi*u)**.6
            pts.append((px + nx*bend, py + ny*bend))
            widths.append(.10 + (2.8 - j*.47) * math.sin(math.pi*u)**.65 * (1-.66*p))
        c.ribbon(pts, [w*2.6 for w in widths], pal.edge, .67*wake)
        c.ribbon(pts, widths, pal.body, .92*wake, core=pal.core, core_ratio=.31)
    # Pressure collapses to a bright wedge, then diverges into needle-like
    # rays. The small crossed lobe is visible only in the initial frames.
    for j in range(7):
        sign = -1 if j%2 else 1
        length = (9. + j*1.45) * (1+.55*p)
        spread = 3. + (j//2)*4.3
        pts = [(x-5-7*p,y), (x+1,y+sign*spread*.32),
               (x+length*.58,y+sign*spread*(.72+p*.3)),
               (min(REACH-4,x+length),y+sign*spread*(1+p*.4))]
        w = [1.3, 3.3, 1.5, .04]
        c.ribbon(pts, [v*hot for v in w], pal.body, hot, core=pal.core, core_ratio=.50)
    if p < .52:
        r = 8.0 + 8*p
        for j in range(2):
            pts = []
            for i in range(45):
                t = math.tau*i/44
                xx, yy = r*math.sin(t), .45*r*math.sin(2*t)
                a = (j-.5)*.50 + p*.72
                pts.append((x+xx*math.cos(a)-yy*math.sin(a),
                            y+xx*math.sin(a)+yy*math.cos(a)))
            c.ribbon(pts, [1.15*hot]*len(pts), pal.body, hot, core=pal.core, core_ratio=.42)
        c.glint((x,y), 18*(1-.82*p), pal.core, hot, angle=.08, aspect=.55)
    # A deterministic population of little splinters travels outwards and
    # falls away, rather than blinking at fixed angular positions.
    for i, part in enumerate(particles(790, 13, angle=math.pi, spread=math.tau)):
        age = max(0.,p-part.delay*.50)
        a = fade(age,.18,.92) * wake
        ang = part.angle + (.10 if gold else .28)*math.sin(i*2.4+age*5)
        at = polar((x,y),ang,6+29*age*part.speed)
        at = at[0]-6*age,at[1]+7*age**2
        if not (4 < at[0] < REACH-4 and 4 < at[1] < FRAME_SIZE[1]-4):
            continue
        tail = polar(at,ang+math.pi,4+7*part.speed*(1-age))
        c.ribbon([tail, at], [.04, 1.25*part.size*(1-age*.65)], pal.accent, a, core=pal.core, core_ratio=.40)
