"""Wooden rod, joint and rigid leg art for Jansen walkers."""
from __future__ import annotations

import math

from ...authoring.rig import add, direction_degrees, rotate_point, sub

INK = '#493628'
WOOD = '#c79b5c'
WOOD_L = '#ebce93'
WOOD_D = '#916536'
FAR = '#9e825c'
FAR_L = '#c1a87a'
FAR_D = '#725b42'
RAIL = '#ad7e47'
RAIL_L = '#d9b77b'
RAIL_D = '#80552e'
CORD = '#947451'
CORD_L = '#e1c7a0'

def timber(c, a, b, width, far=False, *, frame=False):
    """Draw a wood rod with a narrow shaded edge and grain."""
    dark, fill, light = ((RAIL_D, RAIL, RAIL_L) if frame else
                         (FAR_D, FAR, FAR_L) if far else (WOOD_D, WOOD, WOOD_L))
    length = math.dist(a, b)
    if length == 0:
        return
    u = ((b[0]-a[0])/length, (b[1]-a[1])/length)
    n = (-u[1], u[0])

    def pt(t, r):
        return add(a, (u[0]*length*t+n[0]*r, u[1]*length*t+n[1]*r))

    c.poly([pt(0,-width),pt(1,-width),pt(1,width),pt(0,width)], fill, INK, 1.2)
    c.poly([pt(0,width*.35),pt(1,width*.35),pt(1,width),pt(0,width)], dark, None)
    c.line([pt(.04,-width*.58),pt(.96,-width*.58)], light, .9)
    if width >= 3.2 and length >= 18:
        c.line([pt(.15,width*.1),pt(.42,-width*.08),pt(.70,width*.12)], dark, .65)
        c.line([pt(.73,-width*.15),pt(.88,-width*.28)], dark, .55)


def wooden_pivot(c, p, radius, far=False):
    """Draw the exposed end grain of a wooden washer and axle pin."""
    fill, light, dark = (FAR,FAR_L,FAR_D) if far else (WOOD,WOOD_L,WOOD_D)
    c.disk(p, radius, fill, INK, 1.)
    c.line([add(p,(-radius*.63,-radius*.14)),add(p,(-radius*.44,-radius*.48)),
            add(p,(-radius*.05,-radius*.70)),add(p,(radius*.34,-radius*.57))],light,.8)
    c.disk(p, radius*.40, dark, INK, .65)
    c.line([add(p,(-radius*.15,-radius*.17)),add(p,(radius*.13,-radius*.10))],light,.65)


def lashing(c, p, radius, angle=0.):
    """Draw cord wraps at a fixed joint, not across a rotating joint."""
    def pt(x,y):
        return add(p,rotate_point((x,y),angle))
    c.poly([pt(-radius,-radius*.68),pt(radius,-radius*.68),
            pt(radius,radius*.68),pt(-radius,radius*.68)], CORD, INK, .8)
    for k in (-.75,-.25,.25,.75):
        x = k*radius
        c.line([pt(x-.8,-radius*.62),pt(x+.8,radius*.62)], CORD_L, 1.15)
    c.line([pt(-radius*.8,radius*.52),pt(radius*.83,-radius*.52)], CORD_L, 1.)


def bar(c, length, width, far=False, *, frame=False, cap=0.):
    timber(c, (0.,0.), (length,0.), width, far, frame=frame)
    for x in (0., length):
        wooden_pivot(c, (x,0.), width+1., far)
    if cap:
        wooden_pivot(c, (0.,0.), cap, far)


def local_triangle(q, a, b, third):
    """Put a rigid triangle in a part frame at its first joint."""
    angle = direction_degrees(q[a], q[b])
    return ((0., 0.), (math.dist(q[a], q[b]), 0.),
            rotate_point(sub(q[third], q[a]), -angle))


def triangle(c, points, far, lower=False):
    a, b, d = points
    timber(c, a, b, 3.5, far)
    timber(c, b, d, 3.2 if lower else 2.8, far)
    timber(c, d, a, 3.8 if lower else 3.3, far)
    for p in (a, b, d):
        wooden_pivot(c, p, 5.0 if p != d or not lower else 4.5, far)
    if lower:
        # The tip is a rounded wooden skid, not a wheel.
        c.disk(d, 4.5, FAR_D if far else WOOD_D, INK, .9)
        c.line([add(d,(-2.3,-1.4)),add(d,(1.8,-2.2))], FAR_L if far else WOOD_L, .85)


def draw_leg(mount, q, rods, scale, upper, lower, station, far):
    """Draw seven rigid parts with the solved Jansen joint positions."""
    label = ('far' if far else 'near') + str(station) + '_'

    def link(a, b, width, frame=False, cap=0.):
        length = rods[a, b] * scale
        mount(label+a+b, q[a], ('bar', length, width, far, frame, cap),
              lambda d: bar(d,length,width,far,frame=frame,cap=cap), direction_degrees(q[a],q[b]))

    # Draw the crank, connecting rods and two rigid triangular frames.
    link('O','Z',4.,True,cap=7.)
    link('Z','W',2.7)
    link('A','W',3.2)
    link('V','U',2.8)
    mount(label+'upper',q['A'],('upper',far),lambda d: triangle(d,upper,far),
          direction_degrees(q['A'],q['X']))
    mount(label+'lower',q['W'],('lower',far),lambda d: triangle(d,lower,far,True),
          direction_degrees(q['W'],q['U']))
    # This rod carries the exposed crank-pin cap.
    link('Z','X',2.6,cap=4.6)
