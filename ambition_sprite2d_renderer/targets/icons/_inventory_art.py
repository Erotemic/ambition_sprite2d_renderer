"""Small-format authored icon art. Geometry is in a 64-unit square.

The same semantic glyph is used by review and inventory where appropriate.
Physical tools use their existing object painters; UI-only rotation never
changes the held item's grip or muzzle. No baked panels or drop shadows.
"""
from __future__ import annotations

import io
from PIL import Image

from ...authoring.svg_parts import _svg_to_png_bytes
from ...core.draw import resize_transparent_sprite, rotate_transparent_sprite

INK = '#20202e'
WHITE = '#f3f6ec'
STEEL = 'url(#steel)'
DARK = 'url(#dark)'
GOLD = 'url(#brass)'
ENERGY = 'url(#energy)'


def gradient(name, stops, radial=False):
    tag = 'radialGradient' if radial else 'linearGradient'
    attrs = 'cx="34%" cy="28%" r="80%"' if radial else 'x1="0%" y1="0%" x2="65%" y2="100%"'
    return f'<{tag} id="{name}" {attrs}>' + ''.join(f'<stop offset="{p}%" stop-color="{c}"/>' for p,c in stops) + f'</{tag}>'


def path(d, fill='none', stroke=INK, w=1.8):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'


def oval(x,y,rx,ry,fill,stroke=INK,w=1.8):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'


def rect(x,y,w,h,r,fill,stroke=INK,sw=1.8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def group(body, transform, opacity=1):
    return f'<g transform="{transform}" opacity="{opacity}">{body}</g>'


def line(d, color, width):
    return path(d, 'none', color, width)


def outlined(d, color, width=4):
    return line(d, INK, width+2.6) + line(d, color, width)


def spark(x,y,r,color=WHITE):
    return path(f'M{x} {y-r} Q{x+1} {y-1} {x+r} {y} Q{x+1} {y+1} {x} {y+r} Q{x-1} {y+1} {x-r} {y} Q{x-1} {y-1} {x} {y-r}Z', color, 'none')


def arrow(d, color=ENERGY):
    return path(d, color) 


def helmet():
    # Scout-inspired small action pictogram; one antenna, dark wraparound visor.
    return (outlined('M-5 -6 L-7 -13', '#b2c4cc', 2.0) + oval(-7,-13,1.7,1.7,'#70ddf3',INK,1)
            + rect(-9,-8,18,15,5,STEEL,INK,1.6)
            + path('M-2 -4 Q3 -6 8 -3 L8 2 Q4 5 -2 3Z','#263849',INK,1)
            + line('M0 -2 L6 -1','#79e2eb',1.6)
            + oval(-6,0,2.4,2.8,DARK,INK,1))


def scout(head, torso, arms, legs, *, angle=0):
    """Action silhouette from joints; limb endpoints and boots remain connected."""
    s=''
    for points in legs+arms:
        d='M'+' L'.join(f'{x} {y}' for x,y in points)
        s+=outlined(d,'#7f96a8',5.5)
        s+=line(d,'#c9d8df',2.1)
        x,y=points[-1]
        s+=oval(x,y,3.2,2.9,STEEL,INK,1.2)
    x,y=torso
    s+=group(path('M-7 -7 Q0 -10 7 -7 L5 5 0 8 -5 5Z',STEEL)+rect(-3,-4,6,5,1,'#5bb4ce',INK,1),f'translate({x} {y}) rotate({angle})')
    return s+group(helmet(),f'translate({head[0]} {head[1]}) rotate({angle})')


def running():
    return scout((35,21),(31,34),[[(34,30),(43,32),(48,25)],[(28,31),(22,38),(15,36)]], [[(32,40),(44,42),(48,53)],[(28,40),(21,46),(12,48)]],angle=18)


def jumping():
    return scout((32,18),(32,31),[[(27,27),(19,22),(17,16)],[(37,27),(45,22),(47,16)]], [[(29,37),(22,43),(25,50)],[(35,37),(42,39),(46,33)]])


def dash(level):
    # The three variants differ in silhouette even without hue: a short burst,
    # a broad sustained speed wake, and a discontinuous phase echo.
    if level == 1:
        return (path('M4 24 25 19 19 27 4 30Z', ENERGY, INK, 1.1)
                + path('M3 37 22 31 17 39Z', ENERGY, 'none') + running())
    if level == 2:
        return (path('M2 12 31 10 24 21 6 24 17 17Z',ENERGY,INK,1.2)
                + path('M1 32 28 24 22 34 10 38 15 32Z',ENERGY,INK,1.2)
                + path('M1 49 20 42 16 48Z',ENERGY,'none')+running())
    return (group(running(),'translate(-6 1)',.42)
            + path('M3 18 20 15 16 20 5 23Z','#92e7f3','none')
            + path('M2 38 18 34 12 40Z','#92e7f3','none')
            + path('M54 8 57 15 53 24 M59 31 55 37', 'none','#abf7ff',3)
            + running() + spark(52,11,5,'#d4fbff'))


def blink(contextual=False):
    if contextual:
        # Enemy is the target; the arrival silhouette is *behind* it, facing it.
        return (oval(21,33,14,20,'none','#489abb',3)+group(helmet(),'translate(18 31) scale(.85)')
                + path('M40 25 47 16 53 25 57 35 51 48 40 47 35 35Z','#8a5d6c')
                + path('M39 31 46 27 52 31 50 37 41 37Z','#ffc185')
                + outlined('M46 12 Q30 4 18 14', '#b8f5ff',3)
                + arrow('M10 16 22 7 23 20Z','#b8f5ff'))
    return (oval(16,34,9,18,'none','#446b94',3.8)+oval(46,28,10,20,'none','#61d4e9',4.5)
            + group(helmet(),'translate(16 34) scale(.62)',.55)+group(helmet(),'translate(46 28) scale(.78)')
            + arrow('M18 30 31 22 29 29 40 28 30 39 32 32Z','#d7fbff')
            + spark(55,10,4,'#dbfbff'))


def sword():
    return (path('M28 39 46 5 55 2 54 13 34 44Z',STEEL)+path('M33 38 50 8 54 3 50 17 36 42Z','#c9f7f9','none')
            + path('M23 36 38 44 35 49 20 41Z',GOLD)+path('M24 43 29 46 18 59 12 56Z',DARK)+line('M19 49 24 52','#b99a66',2))


def stance(kind):
    if kind=='edge':
        return path('M4 30 Q13 13 39 7 Q17 20 14 35 Q12 45 30 55 Q9 53 4 30Z',ENERGY,INK,1.5)+sword()
    if kind=='lunge':
        return (path('M5 27 42 19 28 27 43 27 6 38 18 30Z',ENERGY,INK,1.3)
                + group(sword(),'translate(32 32) rotate(39) scale(.86) translate(-32 -32)'))
    return (path('M12 10 Q43 -1 57 24 Q65 47 37 59 Q48 41 42 28 Q35 12 12 10Z',ENERGY,INK,1.6)
            + path('M17 11 Q45 6 54 29 Q54 43 44 48 Q51 28 38 16Z',WHITE,'none')
            + group(sword(),'translate(32 32) rotate(-22) scale(.86) translate(-32 -32)'))


def cell(mana=False):
    # Glass cartridge, end contacts, broad resource emblem. No medical bottle.
    col='#64c9fa' if mana else '#69e39c'
    emblem=(path('M32 19 Q28 27 24 33 Q21 41 32 44 Q43 41 40 33Z','#f2fbff','#23475e',1.4) if mana else
            path('M28 22 H36 V29 H43 V37 H36 V44 H28 V37 H21 V29 H28Z','#f6fff6','#276044',1.3))
    return (rect(17,8,30,48,9,DARK)+rect(20,14,24,35,5,col,INK,1.2)
            + path('M21 32 Q31 36 43 30 V46 H21Z','#2785b4' if mana else '#269065','none')
            + rect(21,4,22,10,3,STEEL)+rect(21,49,22,11,3,STEEL)
            + line('M23 17 V28','#e8ffff',2.5)+emblem+line('M25 9 H39','#f2f6fa',1.5))


def lantern():
    # Hand-carried tin and glass version of the salt-run wall lantern.
    return (path('M24 14 V10 Q24 2 32 2 Q40 2 40 10 V14','none',INK,4)+line('M24 10 Q25 4 32 4 Q39 4 40 10','#96918b',1.7)
            + path('M18 19 25 12 H39 L46 19 43 23 H21Z',DARK)
            + path('M20 22 H44 L48 51 H16Z','url(#amber)')
            + path('M32 29 Q25 37 27 42 Q30 47 36 43 Q42 36 32 29Z','#fff4b3','#dc8c42',1.1)
            + line('M22 23 19 50 M42 23 45 50', '#303840',3.6)
            + line('M24 26 22 35','#ffedba',1.6)
            + path('M15 49 H49 L50 55 H14Z',STEEL)+rect(18,55,28,4,1,DARK)
            + line('M24 17 H40','#b7b1a8',1.6))


def metal_detector():
    # Seen from the side: a flat, solid search plate over a coin in the soil.
    # It has no open ring, so it does not read as a portal.
    return (path('M4 47 Q18 44 32 47 Q46 50 60 47 V57 Q60 60 57 60 H7 Q4 60 4 57Z','#7a5236')
            + line('M5.5 47.6 Q18 45 32 48 Q46 51 58.5 48','#79b34f',2.6)
            + oval(20,54.4,4.8,3.6,GOLD,INK,1.4)+line('M18 53.2 H21','#fff1b8',1.2)
            + line('M14 33 Q20 28 26 33 M10 28 Q20 20 30 28','#ffe06a',2.4)
            + outlined('M21 38 L47 12','#c3ced6',3.8)
            + path('M43 10 Q50 3 58 9 L55 14 Q50 10 47 14Z','#57636f')
            + outlined('M39 21 L47 27','#39424c',3.6)
            + group(rect(-7,-5.5,14,11,2.5,'#d8483a')+rect(-4.2,-3.2,8.4,4.6,1,'#c9f7b4',INK,1),'translate(33 25) rotate(-45)')
            + path('M6 40 Q6 36.5 10 36.5 H31 Q35 36.5 35 40 Q35 43 31 43 H10 Q6 43 6 40Z',DARK)
            + line('M10 38.4 H30','#aab8c4',1.5))


def hanger():
    # A little coat on a hanger: the box of costumes.
    return (path('M32 13 V10 Q38 9 37 5 Q35 1 30 3','none',INK,4.4)+line('M32 13 V10 Q38 9 37 5 Q35 1 30 3','#c9d3da',2.2)
            + path('M24 15 Q32 20 40 15 L57 25 51 39 44 35 V59 H20 V35 L13 39 7 25Z','#b3293d')
            + path('M24 15 Q32 20 40 15 L36 27 32 22 28 27Z','#fbf1d8')
            + line('M32 24 V58','#6f1526',1.8)
            + oval(36.4,36,1.7,1.7,'#ffc933',w=1)+oval(36.4,45,1.7,1.7,'#ffc933',w=1))


def portal_mouth(x, y, rim, glow, deep):
    # A tall open portal: a bright rim, a dark mouth and a swirl.
    return (oval(x,y,9,19,rim,INK,1.8) + oval(x,y,7.2,16.8,glow,'none',0) + oval(x,y,5.4,14.2,deep,'none',0)
            + line(f'M{x-2.4} {y+8} Q{x-4} {y-3} {x+1} {y-9.5} M{x+2.4} {y-6} Q{x+4} {y+4} {x-1} {y+10}',rim,1.5))


def portal_edge():
    # The blade goes into the blue portal and its point comes out of the
    # orange one. The gap between the two halves is what says "portal".
    return (portal_mouth(24,41,'#2f9dff','#a9e2ff','#0d2b52') + portal_mouth(43,22,'#ff8a1f','#ffd9a0','#4d2106')
            + path('M9 36.5 H25 V45.5 H9Z',STEEL) + line('M10 39 H24','#ffffff',1.5)
            + outlined('M9 32.5 V49.5','#e0a548',3.4) + outlined('M4 41 H6','#8a5a34',3.6)
            + path('M43 17.5 H54 L62 22 L54 26.5 H43Z',STEEL) + line('M44 20 H54','#ffffff',1.5))


def powers():
    # A lit core in a rising aura: the box of powers that work together.
    return (path('M32 3 Q36 13 44 13 Q43 19 53 22 Q49 29 57 38 Q50 41 50 50 Q42 50 38 60 Q32 55 26 60 Q22 50 14 50 Q14 41 7 38 Q15 29 11 22 Q21 19 20 13 Q28 13 32 3Z','#ffb52e',INK,2.4)
            + path('M32 13 Q35 20 41 20 Q41 25 47 28 Q44 33 48 39 Q43 41 42 47 Q36 47 32 52 Q28 47 22 47 Q21 41 16 39 Q20 33 17 28 Q23 25 23 20 Q29 20 32 13Z','#ffe27a','none')
            + oval(32,34,10,10,'url(#energy)',INK,2) + spark(32,34,8)
            + spark(10,11,5,'#8ce7ff') + spark(54,10,5,'#8ce7ff'))


def flight():
    # Scout rising on two jets, with a clear arrow up.
    return group(movement('hover'),'translate(-5 1) scale(.94)')+arrow('M50 40 V22 H44 L53 9 62 22 H56 V40Z')


def aura():
    # Scout braced inside a burning aura: a bold outer flame and a pale inner one.
    return (path('M32 1 Q36 9 43 5 Q42 14 52 13 Q48 21 59 26 Q52 31 60 41 Q52 43 55 55 Q45 52 42 62 H22 Q19 52 9 55 Q12 43 4 41 Q12 31 5 26 Q16 21 12 13 Q22 14 21 5 Q28 9 32 1Z',ENERGY,INK,1.6)
            + path('M32 9 Q36 17 43 16 Q42 24 50 28 Q45 33 50 41 Q43 43 43 54 H21 Q21 43 14 41 Q19 33 14 28 Q22 24 21 16 Q28 17 32 9Z','#fff3c4','none')
            + group(scout((32,18),(32,32),[[(26,29),(18,33),(21,41)],[(38,29),(46,33),(43,41)]], [[(29,38),(24,46),(23,56)],[(35,38),(40,46),(41,56)]]),'translate(4 5) scale(.88)'))


def roll():
    # A tucked body inside its own turning path: one arrow goes round it.
    return (line('M10 43 A24 24 0 1 1 48 50','#2a6f8a',9)+line('M10 43 A24 24 0 1 1 48 50','#72e7ff',5)
            + arrow('M55 40 53 58 38 50Z')
            + oval(31,35,14,13,STEEL)+path('M21 44 Q31 53 42 42 L36 35Z',DARK)
            + group(helmet(),'translate(33 30) rotate(38) scale(.9)')
            + line('M4 58 H34','#8fa3b2',2.6))


def grab():
    # A steel gauntlet closes on a caught core.
    return (oval(40,29,11,11,ENERGY)+spark(40,29,6)
            + path('M4 40 18 28 27 30 30 46 18 57 4 54Z',DARK)+path('M4 44 16 36 22 38 23 47 15 53 4 51Z',STEEL,INK,1.2)
            + outlined('M25 32 Q27 14 41 12 Q50 12 54 20','#c9d8df',7)
            + outlined('M28 43 Q37 50 47 46 Q54 43 56 36','#c9d8df',7)
            + outlined('M27 38 Q31 38 33 36','#c9d8df',6))


def bomb(faceted=False):
    body=('M32 17 48 25 54 39 46 53 29 58 13 48 10 31 19 21Z' if faceted else 'M32 17 C46 17 55 28 55 39 C55 52 45 60 31 59 C17 59 8 50 8 38 C8 26 18 17 32 17Z')
    return (path('M34 20 Q35 8 43 10 Q49 11 49 6','none',INK,5.4)+line('M34 20 Q35 8 43 10 Q49 11 49 6','#cfac68',2.7)
            + spark(49,6,5,'#ffd86c')+rect(24,13,15,12,3,GOLD)+path(body,'url(#orb)')
            + path('M14 34 Q16 23 29 22 Q21 27 19 34Z','#8999a8','none')
            + (path('M19 21 32 17 48 25 34 31Z','#687988','none')+path('M34 31 48 25 54 39 46 53 34 44Z','#3a4654','none') if faceted else path('M14 44 Q30 57 48 44 Q42 56 30 56 Q19 56 14 44Z','#27303e','none'))
            + line('M26 17 H36','#f2d18e',1.8))


def gravity_grenade():
    return (rect(22,11,20,12,4,DARK)+path('M33 12 V6 Q46 1 47 10 Q47 15 40 16','none',INK,4)+line('M33 9 Q43 3 45 8','#aeb9c2',2)
            + rect(13,19,38,38,12,STEEL)+rect(16,23,32,29,9,'#302a4f')
            + oval(32,37,12,12,'#151427','#9a8cff',1.9)
            + path('M23 41 Q16 26 32 27 Q46 29 40 41 Q34 49 27 40 Q23 31 35 32 Q40 36 33 39','none','#ba9bff',3.8)+spark(32,36,2.6)
            + path('M15 43 20 53 H44 L49 43', 'none','#65657a',3))


def recall():
    return (path('M24 48 25 17 32 9 39 17 40 48 35 56 H29Z',DARK)
            + path('M28 19 32 13 36 19 36 43 32 48 28 43Z',ENERGY,INK,1.3)
            + oval(32,32,22,14,'none','#226872',3.5)+path('M12 29 Q32 7 52 29 M12 35 Q32 56 52 35','none','#8af6df',2.8)
            + path('M32 23 39 32 32 41 25 32Z','#ecfff1',INK,1.3)
            + rect(25,49,14,7,2,STEEL))


def crystal():
    return (path('M32 3 47 21 44 44 32 60 18 44 16 21Z', '#258aaa')
            + path('M32 3 32 24 16 21Z','#c1fcff','none')+path('M32 3 47 21 32 24Z','#65dce9','none')
            + path('M16 21 32 24 32 60 18 44Z','#339fcb','none')+path('M32 24 47 21 44 44 32 60Z','#6ceafa','none')
            + path('M32 8 37 22 32 36 27 23Z','#e5feff','none')+spark(49,13,5,'#d8ffff')+spark(12,44,3,'#d8ffff'))


def fire(radial=False):
    # Rounded mass, curved tapered tongues; the physical form has no aim tail.
    if radial:
        return (path('M30 4 Q38 17 35 25 Q46 19 47 11 Q57 25 52 37 Q57 34 58 30 Q62 51 44 58 Q29 64 15 54 Q2 45 9 31 Q12 24 16 19 Q16 32 23 31 Q18 19 30 4Z','url(#flame)', '#8c3029',1.7)
                + path('M31 24 Q38 36 42 29 Q50 43 39 53 Q27 59 18 48 Q14 39 24 32 Q24 41 30 38Z','#ffce56','none')+oval(31,46,8,9,'#fff3b0','none'))
    return group(fire(True),'rotate(65 32 32)')


def shockwave():
    return (path('M5 44 15 39 19 44 12 48Z',GOLD)+path('M47 44 53 40 60 48 53 51Z',GOLD)
            + oval(32,45,27,10,'none','#a26e2b',4.8)+oval(32,43,25,8,'none','#ffe19a',2.6)
            + path('M20 9 44 9 49 17 43 36 37 42 27 42 21 36 15 17Z',DARK)
            + path('M20 12 H44 L45 20 H19Z',GOLD)+path('M25 21 H39 L37 35 H27Z',ENERGY)
            + path('M27 37 H37 L35 43 H29Z',STEEL)+spark(32,31,4,'#fff2bc'))


def bolt(x,y,angle=0):
    return group(path('M-17 -4 -4 -6 7 -10 20 0 7 10 -4 6 -17 4 -10 0Z',ENERGY,INK,1.4)+path('M-8 -1 8 -4 16 0 8 4Z',WHITE,'none'),f'translate({x} {y}) rotate({angle})')


def volley():
    return bolt(29,15,-19)+bolt(36,32,0)+bolt(29,49,19)


def beam():
    return (path('M6 24 15 20 22 23 V41 L15 44 6 40Z',DARK)+path('M17 24 26 24 60 28 V36 L26 40 17 40Z',ENERGY,INK,1.6)
            + path('M22 30 H60 V34 H22Z',WHITE,'none')+path('M8 27 15 25 V39 L8 37Z',STEEL))


def vortex():
    return (oval(32,32,25,25,'#32274e')+oval(32,32,20,20,'#161725','#665297',1.2)
            + path('M10 30 Q17 10 37 13 Q54 16 53 34 Q52 48 35 49 Q20 48 20 35 Q20 25 32 25 Q43 25 41 35 Q39 42 30 38 Q36 40 35 33 Q31 29 28 35 Q25 43 36 43 Q47 42 47 30 Q46 17 32 18 Q18 18 10 30Z',ENERGY,'none')
            + path('M10 34 Q17 53 36 55 Q49 55 56 41','none','#c8a9ff',2.4)+spark(32,32,2.8))


def sentry():
    return (path('M25 40 15 53 10 53 10 58 H25 L33 47 41 58 H55 V53 H49 L40 40Z',DARK)
            + rect(18,36,28,10,4,STEEL)+path('M14 20 22 11 H43 L49 19 V36 H14Z',STEEL)
            + rect(35,19,25,11,3,DARK)+rect(51,19,9,11,2,STEEL)
            + oval(26,27,7,7,'#34619b')+oval(26,27,3.8,3.8,'#9ae8ff',INK,1)
            + line('M18 19 25 15 H39','#eef4fa',1.6))


def dive():
    return (path('M16 8 25 23 32 12 40 23 48 8 45 34 32 58 19 34Z',ENERGY)+path('M32 18 37 29 32 47 27 29Z',WHITE,INK,1.2)
            + line('M9 16 12 31 M55 16 52 31','#ffcc8a',2.5))


def meteor():
    return (path('M52 3 Q46 21 46 32 Q49 47 35 55 Q21 63 11 49 Q2 33 16 24 Q24 19 29 19 Q41 14 52 3Z','url(#flame)','#963a30',1.6)
            + path('M41 18 30 35 20 30 26 24Z','#ffd473','none')
            + path('M13 36 21 27 35 29 42 41 33 52 20 54 10 46Z','#9d6355')
            + path('M13 36 21 27 35 29 29 38 19 42Z','#e3a875','none')
            + path('M29 38 35 29 42 41 33 52Z','#71484c','none')+line('M17 37 23 32','#ffe2a8',2))


def shield():
    return path('M32 5 53 12 51 37 Q47 51 32 59 Q17 51 13 37 L11 12Z',STEEL)+path('M32 11 46 17 44 36 Q42 46 32 52 Q22 46 20 36 L18 17Z',ENERGY)+path('M32 12 V51 Q42 44 44 36 L46 17Z','#32637b','none')+line('M23 22 32 18 41 22',WHITE,2.1)


def key():
    return group(path('M26 24 H34 V42 H44 V48 H39 V53 H34 V58 H26Z',GOLD)+oval(30,16,12,12,'none',INK,9)+oval(30,16,12,12,'none',GOLD,5)+line('M28 29 V55','#f7d89a',1.6),'rotate(-42 32 32)')


def coin():
    return oval(32,32,23,25,GOLD)+oval(32,32,18,20,'#dc9b3f','#78522d',2)+path('M32 15 43 32 32 49 21 32Z',GOLD)+path('M32 15 32 32 21 32Z','#fff0b0','none')+line('M13 26 Q15 15 23 11','#fff1bb',2.4)


def radio():
    return (outlined('M16 17 9 4','#b8c8d0',2.5)+rect(6,18,52,35,6,DARK)+rect(11,23,24,12,3,'#224d58')
            + line('M15 31 20 27 25 31 31 26','#a2ece4',1.8)+oval(46,34,8,8,STEEL)+oval(46,34,5,5,DARK)
            + ''.join(line(f'M{x} 42 V47','#a8b7bf',2) for x in range(13,33,4)))


def map_art():
    return (path('M6 15 23 7 41 15 58 7 V49 L41 57 23 49 6 57Z','#f1d7a1')
            + path('M23 7 V49 L41 57 V15Z','#c7a574','none')+line('M23 8 V49 M41 15 V56','#947a57',1.3)
            + path('M13 44 20 29 30 36 37 22 49 28','none','#477d66',3)
            + path('M44 17 Q53 11 55 22 Q55 28 49 34 Q43 27 43 22Z','#c95746')+oval(49,22,2.3,2.3,'#fff0b1','none'))


def interact():
    return (path('M6 6 H58 V38 H38 L25 49 26 38 H6Z',STEEL)
            + ''.join(oval(x,22,3.6,3.6,'#476576',INK,1) for x in (17,32,47))
            + path('M38 39 41 32 Q45 28 48 32 L48 44 52 42 Q56 42 55 47 L50 58 H39 L31 48 Q29 44 33 43Z','#edd3ad'))


def movement(kind):
    if kind=='double_jump':
        return group(jumping(),'translate(0 0) scale(.86)')+arrow('M46 51 V36 H40 L49 25 58 36 H53 V51Z')+arrow('M46 25 V14 H40 L49 3 58 14 H53 V25Z')
    if kind=='wall_jump':
        return path('M49 4 H60 V59 H49Z',DARK)+line('M50 20 H59 M50 37 H59','#b1bbbf',1.4)+group(jumping(),'rotate(-32 32 32) translate(-7 0) scale(.9)')+arrow('M43 47 Q30 49 20 35 L17 42 9 29 24 26 21 32 Q29 42 43 39Z')
    if kind in ('climb','ledge_grab'):
        wall=(path('M43 12 H58 V58 H43Z',DARK)+line('M45 29 H58 M45 46 H58','#adb7c1',1.3) if kind=='ledge_grab' else outlined('M16 4 V59 M48 4 V59 M16 12 H48 M16 27 H48 M16 42 H48 M16 57 H48','#c2a177',3))
        return wall+scout((32,22),(31,36),[[(27,32),(21,27),(22,18)],[(35,30),(43,21),(47,14)]], [[(29,42),(21,46),(20,54)],[(34,42),(40,43),(43,39)]])
    if kind=='swim':
        return group(running(),'rotate(66 32 32) translate(-4 0) scale(.85)')+path('M4 47 Q13 39 22 47 T40 47 T59 47 V53 Q50 45 41 53 T22 53 T4 53Z',ENERGY,INK,1.2)+oval(53,13,4,4,'none','#88e8ff',2)+oval(58,6,2,2,'none','#88e8ff',1.3)
    if kind=='fastfall':
        return scout((23,18),(23,31),[[(17,28),(12,21),(12,15)],[(28,27),(32,23),(33,16)]], [[(20,37),(17,45),(19,53)],[(26,37),(28,44),(25,52)]])+arrow('M44 8 H52 V35 H59 L48 52 37 35 H44Z')
    if kind=='hover':
        return path('M20 45 Q21 56 25 62 Q29 55 30 45Z',ENERGY)+path('M34 45 Q36 57 40 62 Q45 53 45 45Z',ENERGY)+scout((32,16),(32,29),[[(26,27),(16,34),(11,34)],[(38,27),(47,34),(52,34)]], [[(28,35),(25,41),(25,47)],[(36,35),(40,41),(40,47)]])
    raise KeyError(kind)


def charge():
    return oval(32,32,19,19,'url(#orb)')+oval(32,32,12,12,ENERGY,INK,1.4)+spark(32,32,8)+path('M10 22 Q13 8 27 6 L24 1 38 5 28 15 28 10 Q19 12 15 23Z',ENERGY)+path('M54 42 Q51 56 37 58 L40 63 26 59 36 49 36 54 Q45 52 49 41Z',ENERGY)


def stomp():
    return (path('M18 9 H36 L38 29 50 37 Q54 42 50 46 H13 Q8 45 10 39 L18 30Z',STEEL)+path('M15 38 H50 V46 H13Z',DARK)
            + path('M5 54 17 48 24 52 32 48 39 52 47 48 59 55 44 59 34 55 20 59Z',ENERGY)+line('M23 15 H33',WHITE,2))


def mine():
    return (path('M15 36 8 48 17 51 26 43 39 43 47 51 56 48 49 36Z',DARK)+path('M8 36 18 23 H46 L56 36 49 44 H15Z','url(#orb)')
            + path('M18 23 H46 L50 29 H14Z',STEEL)+oval(32,33,10,7,ENERGY)+oval(32,33,4,3,WHITE,'none')+line('M13 39 H22 M42 39 H51','#aabac7',1.4))


# All legacy review glyphs and old physical props. Newer art with its own
# geometry (grapple, puppy slug, projectile-ability set, ponytail) stays in
# its existing painters. Keys are drawer ids, not inventory slot indices.
ART = {
    'blink': lambda: blink(), 'contextual_blink': lambda: blink(True),
    'dash': lambda: dash(1), 'dash_2': lambda: dash(2), 'dash_3': lambda: dash(3),
    **{k: (lambda k=k: movement(k)) for k in ('double_jump','wall_jump','ledge_grab','climb','swim','fastfall','hover')},
    'slash': lambda: stance('edge'), 'stance_edge': lambda: stance('edge'),
    'stance_lunge': lambda: stance('lunge'), 'stance_crescent': lambda: stance('crescent'),
    'block': shield, 'projectile': lambda: bolt(32,32,-24), 'charge': charge, 'stomp': stomp,
    'interact': interact, 'map': map_art, 'radio': radio, 'health': cell,
    'mana': lambda: cell(True), 'key': key, 'coin': coin, 'lantern': lantern, 'metal_detector': metal_detector, 'hanger': hanger, 'powers': powers, 'portal_edge': portal_edge,
    'flight': flight, 'aura': aura, 'roll': roll, 'grab': grab,
    'shockwave': shockwave, 'volley': volley, 'beam': beam, 'vortex': vortex,
    'sentry': sentry, 'dive': dive, 'meteor': meteor, 'bomb': bomb,
    'gravity_grenade': gravity_grenade, 'mark_recall': recall, 'blink_crystal': crystal,
    'fireball': lambda: fire(True), 'polygon_bomb': lambda: bomb(True), 'polygon_mine': mine,
}


def render(name, accent, size=(64,64), supersample=4):
    defs = ''.join([
        gradient('steel', [(0,'#f3f7f8'),(36,'#b6c9d2'),(100,'#657b90')]),
        gradient('dark', [(0,'#687787'),(100,'#29313e')]),
        gradient('brass', [(0,'#fff0bc'),(36,'#dbad58'),(100,'#a46935')]),
        gradient('energy', [(0,'#f4fdff'),(34,accent),(100,accent)]),
        gradient('orb', [(0,'#82929d'),(36,'#4a5767'),(100,'#202632')],True),
        gradient('flame', [(0,'#ffdd64'),(55,'#f58836'),(100,'#bf3b30')]),
        gradient('amber', [(0,'#fff3af'),(60,'#edb451'),(100,'#ae6a38')]),
    ])
    w,h = (max(1,round(v*supersample)) for v in size)
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="-3 -3 70 70">'
         f'<defs>{defs}</defs><g stroke-linejoin="round" stroke-linecap="round">{ART[name]()}</g></svg>')
    img = Image.open(io.BytesIO(_svg_to_png_bytes(svg,96.0))).convert('RGBA')
    return resize_transparent_sprite(img,size)


def fit_object(picture, size=(64,64), angle=0):
    """Fit actual source sprite into an inventory slot without stretching it."""
    if angle:
        picture = rotate_transparent_sprite(picture,angle,expand=True)
    box=picture.getchannel('A').getbbox()
    if box is None:
        raise ValueError('empty object art')
    picture=picture.crop(box)
    factor=min((size[0]-4)/picture.width,(size[1]-4)/picture.height)
    picture=resize_transparent_sprite(picture,tuple(max(1,round(v*factor)) for v in picture.size))
    result=Image.new('RGBA',size)
    result.alpha_composite(picture,((size[0]-picture.width)//2,(size[1]-picture.height)//2))
    return result
