"""Cloven hoof artwork shared by cattle and pigs."""


def hoof(c, name, at, angle, scale, near, fore, color, shade, ink, *, height=1., view='side', parent=None):
    """Draw two toes with a common heel and an independently placed pivot."""
    with c.part(name, key=('hoof',near,fore) if height == 1. and view == 'side' else
                ('hoof',near,fore,scale,height,view), at=at, degrees=angle, parent=parent):
        if view == 'front':
            pts=[(-7*scale,-5),(-4*scale,-7),(4*scale,-7),(7*scale,-5),
                 (8*scale,5),(1*scale,6),(0,4),(-1*scale,6),(-8*scale,5)]
        else:
            pts=[(-5*scale,-5),(-3*scale,-7),(4*scale,-6),(8*scale,3),(7*scale,6),(-6*scale,6),(-8*scale,3)]
        c.poly([(x,y*height) for x,y in pts],color,ink,1.4)
        x=0 if view=='front' else 2*scale
        c.line([(x,-height),(x+(0 if view=='front' else .6*scale),5*height)],shade if near else ink,1.2)
        c.line([(-5*scale,2*height),(-1*scale,2*height)],'#9c8f83' if near else shade,1.1)
