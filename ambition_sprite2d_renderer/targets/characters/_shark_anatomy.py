"""Shared anatomy for the anthropomorphic shark family.

Draw the tail, head and hands in the supplied pose space. Clothing, props
and animation remain the responsibility of each character.
"""
from __future__ import annotations

import math

INK = '#202539'

SKIN = '#789cae'

SKIN_D = '#45687e'

SKIN_L = '#abc4ca'

BELLY = '#e1e6db'

BELLY_D = '#a7b7ba'

SHIRT = '#f2e7d1'

MOUTH = '#4c2939'

def add(a, b):
    return (a[0]+b[0], a[1]+b[1])

def sub(a, b):
    return (a[0]-b[0], a[1]-b[1])

def mul(a, k):
    return (a[0]*k, a[1]*k)

def rot(p, angle):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return (c*p[0]-s*p[1], s*p[0]+c*p[1])

def bez(points, n=15):
    """Piecewise cubic Bezier path, in frame pixels."""
    assert (len(points)-1) % 3 == 0
    out = [points[0]]
    for j in range(0, len(points)-1, 3):
        a,b,c,d = points[j:j+4]
        for k in range(1, n+1):
            t = k/n
            q = 1-t
            out.append(tuple(q**3*a[i]+3*q*q*t*b[i]+3*q*t*t*c[i]+t**3*d[i]
                             for i in (0, 1)))
    return out

def B(q, x,y):
    return add(q.hip,rot((x,y),q.lean))

def draw_tail(d,q):
    # The caudal peduncle leaves through a split in the jacket. Both lobes
    # turn about the same attachment, so the fork never detaches from the tail.
    root = B(q,-17,-9)
    a = q.tail + q.lean*.25
    def T(x,y): return add(root,rot((x,y),a))
    def sh(p,c,e=INK,w=2.2): d.shape([T(*v) for v in p],c,e,w)
    def po(p,c,e=INK,w=2): d.poly([T(*v) for v in p],c,e,w)
    sh([(4,-8),(-17,-6),(-36,7),(-53,3),(-65,-1),(-72,-8),(-83,-13),
        (-78,-4),(-75,6),(-67,14),(-69,21),(-77,30),(-80,43),
        (-66,40),(-57,27),(-51,20),(-33,24),(-14,12),(4,10),(12,4),(13,-4),(4,-8)], SKIN)
    sh([(4,3),(-18,11),(-37,20),(-52,15),(-61,15),(-68,26),(-76,36),
        (-66,34),(-56,23),(-51,20),(-34,24),(-15,14),(4,10),(9,8),(9,4),(4,3)], SKIN_D,None)
    d.curve([T(-8,-1),T(-27,4),T(-45,12),T(-60,9)], SKIN_L,2.2)
    d.line([T(-63,9),T(-69,1),T(-76,-8)],SKIN_D,1.5)
    d.line([T(-63,16),T(-69,25),T(-76,36)],SKIN_D,1.5)

def draw_head(d,q):
    center=B(q,6,-84)
    a=q.lean+q.neck
    def H(x,y): return add(center,rot((x,y),a))
    pivot=(-17,8)
    def J(x,y): return H(*add(pivot,rot(sub((x,y),pivot),q.jaw)))
    def sh(p,c,e=INK,w=2.3): d.shape([H(*v) for v in p],c,e,w)
    def po(p,c,e=INK,w=1.5): d.poly([H(*v) for v in p],c,e,w)
    def cv(p,c=INK,w=1.7): d.curve([H(*v) for v in p],c,w)
    def ov(x,y,rx,ry,c,e=INK,w=1.5): d.oval(*H(x,y),rx,ry,c,e,w,a)
    # Thick neck and lower jaw; the throat is one dark cavity, not a black
    # line across the snout. The jaw pivots at the rear of the mouth.
    sh([(-28,-2),(-38,10),(-34,25),(-17,30),(-7,33),(4,29),(7,20),
        (6,9),(-11,-5),(-28,-2)],SKIN_D)
    upper_lip=[(-15,8),(3,14),(26,11),(48,3)]
    lower_lip=[(-15,8),(7,14),(27,12),(47,4)]
    mouth=bez([H(*p) for p in upper_lip])+list(reversed(bez([J(*p) for p in lower_lip])))
    d.poly(mouth,MOUTH,INK,2)
    # Lower jaw's bone/cream skin and a reflected underside band.
    lower=[(-17,8),(-2,12),(30,15),(47,4),(55,10),(47,21),(33,25),
           (17,31),(-4,31),(-18,25),(-24,20),(-23,12),(-17,8)]
    d.shape([J(*p) for p in lower],BELLY,INK,2.2)
    d.shape([J(*p) for p in [(-18,23),(-3,28),(19,28),(33,25),(15,35),(-8,34),(-18,25),(-19,25),(-19,24),(-18,23)]],BELLY_D,None)
    # Lower teeth are attached to the lower jaw; upper teeth stay on the head.
    # Both are visible as the shark opens his mouth; the closed pose retains
    # the characteristic jagged smile without disconnected floating teeth.
    if q.jaw>3:
        for x,y,dy in [(3,11,5),(12,12,6),(22,11,6),(32,9,5),(41,6,4)]:
            d.poly([J(x-3,y+2),J(x+3,y+1),J(x+1,y-dy)],'#fff1d5',INK,.75)
    # Upper head: long rounded wedge of a snout, sloping back and heavy brow.
    sh([(-28,14),(-39,8),(-40,-11),(-31,-26),(-21,-42),(4,-41),(22,-29),
        (38,-22),(49,-14),(57,-6),(63,-1),(57,6),(48,7),
        (30,13),(4,17),(-13,9),(-20,17),(-26,17),(-28,14)],SKIN)
    sh([(-29,14),(-23,6),(-19,3),(-13,7),(3,13),(32,9),(48,4),
        (53,2),(57,2),(57,4),(50,10),(23,17),(2,17),(-13,9),(-20,17),(-29,14)],BELLY,None)
    # Sculpted dorsal highlight and shaded back of head.
    sh([(-31,-25),(-35,-14),(-36,0),(-29,9),(-24,1),(-24,-12),(-18,-24),
        (-13,-34),(-3,-37),(4,-36),(-13,-42),(-24,-35),(-31,-25)],SKIN_D,None)
    cv([(-21,-30),(-6,-40),(12,-33),(22,-27)],SKIN_L,3.)
    cv([(25,-24),(35,-20),(44,-14),(50,-9)],SKIN_L,1.7)
    # Gill slits sit behind the mouth, with three dark tapered cuts.
    for k in range(3):
        x=-29+k*4.5
        cv([(x,-5),(x+2,-1),(x+2,4),(x,8)],SKIN_D,1.8)
    # A small nostril; shark eyes are lateral and expressive.
    ov(46,-6,2.5,1.5,SKIN_D,INK,.7)
    ex,ey=17,-15
    ry=max(1.15,(6.1-2.0*q.mood)*(1-.91*q.blink))
    ov(ex,ey,9.5,ry,SHIRT,INK,1.7)
    if q.blink<.76:
        ov(ex+2,ey+.4,4.0,max(1.,ry*.90), '#c4a259',INK,.9)
        ov(ex+3.1,ey+.5,2.2,max(.7,ry*.72),INK,None)
        ov(ex+.8,ey-1.7,1.25,1.2,'#fff3da',None)
    # Lowered inner brow when he is about to collect.
    cv([(ex-10,ey-6-q.mood*2),(ex-5,ey-8),(ex+4,ey-6+q.mood*4),(ex+10,ey-4+q.mood*3)],INK,2.9)
    if q.jaw>3:
        for x,y,h in [(0,13,5),(9,14,7),(19,13,8),(29,11,7),(39,8,6),(48,5,4)]:
            po([(x-4,y-1),(x+4,y-1),(x+1,y+h)],'#fff2d8',INK,.8)
    else:
        # Small alternating triangles over the lower lip make a closed grin.
        cv([(-13,9),(5,16),(31,12),(50,5)],INK,1.8)
        for x,y in [(4,14),(13,14),(22,13),(31,11),(40,8)]:
            po([(x-3,y-1),(x+3,y-1),(x+1,y+4)],'#fff1d5',INK,.65)
    ov(-14,9,2.3,2.0,SKIN_D,None)

def draw_hand(d, p, angle=0, near=True, pointing=False):
    def H(x,y): return add(p,rot((x,y),angle))
    c=SKIN if near else SKIN_D
    d.oval(*p,9,7.8,c,INK,1.8,angle)
    if pointing:
        d.tube([H(3,-3),H(12,-3),H(20,-1)],c,5.4)
        d.oval(*H(1,3),5.7,4.5,c,INK,1.3,angle)
    else:
        for x in (-2,2,6):
            d.line([H(x,-1),H(x-1,4)],SKIN_D if near else INK,1.1)
        d.oval(*H(-4,-4),5.0,3.3,c,INK,1.1,angle-10)
