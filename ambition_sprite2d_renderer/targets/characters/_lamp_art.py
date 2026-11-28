"""Shared shade art for the King's floor lamp and the table lamp family.

Coordinates are the original royal floor-lamp shade coordinates, centered at
(0,-103). A table adapter maps those coordinates into its own dimensions. The
King uses the default geometry and colors verbatim, preserving existing poses.
"""
from PIL import ImageColor

GOLD='#b98b47'
GOLD_DARK='#6e4d2d'
GOLD_HI='#edc77e'
KING_INK='#201a22'
AMBER=(('#5f4535','#d09a53'),('#8c674d','#edc67e'),
       ('#a98262','#fff4c7'),('#7b5b46','#e7b76f'))
CREAM=(('#776f57','#ddc992'),('#a09677','#f2e1af'),
       ('#c3b89a','#fff8db'),('#9e947a','#e8d8ad'))


def illuminated_color(unlit, lit, light):
    light=max(0.,min(1.,light))
    return tuple(round(a+(b-a)*light) for a,b in zip(ImageColor.getrgb(unlit),ImageColor.getrgb(lit)))


def draw_pleated_shade(q,light,*,palette=AMBER,ink=KING_INK,fringe=True):
    """Draw fabric panels, ribs, binding, finial and optional fringe.

    The pen implements poly/line/ellipse with positional edge and width.
    Light is a material state; any surrounding aura belongs to the caller.
    """
    shade=lambda i:illuminated_color(*palette[i],light)
    q.ellipse((0,-84),(10,4),GOLD,ink,1.2)
    q.poly([(-16,-127),(12,-128),(19,-115),(33,-88),(25,-83),(-26,-83),(-32,-88)],shade(0),ink,1.8)
    q.poly([(-15,-124),(-7,-125),(-12,-88),(-26,-89)],shade(1),None)
    q.poly([(-7,-125),(5,-126),(13,-88),(-12,-88)],shade(2),None)
    q.poly([(5,-126),(12,-125),(28,-88),(13,-88)],shade(3),None)
    for a,b in [((-16,-126),(-30,-88)),((-7,-125),(-12,-88)),((5,-126),(13,-88)),((12,-126),(30,-88))]:
        q.line([a,b],'#a77a42',1.3)
    q.line([(-30,-88),(-21,-84),(0,-83),(24,-84),(31,-88)],GOLD_DARK,3)
    q.line([(-29,-89),(-21,-86),(0,-85),(24,-86),(30,-89)],GOLD_HI,1.2)
    q.ellipse((0,-128),(9,2.7),GOLD,GOLD_DARK,1)
    if fringe:
        for x in range(-25,26,5):
            q.line([(x,-83),(x+1,-78-abs(x)*.06)],GOLD,1)
            q.ellipse((x+1,-78-abs(x)*.06),(1.2,1.9),GOLD_HI,GOLD_DARK,.5)


class TableShadePen:
    """Fit the common shade construction to table-sized proportions.

    ``top_flare`` widens the upper cross section for a drum shade without
    changing the lower rim or the lamp socket. This is not a sprite mirror.
    """
    def __init__(self,scene,*,sx,sy,top_flare=1.):
        self.scene=scene;self.sx=sx;self.sy=sy;self.top_flare=top_flare

    def point(self,p):
        x,y=p
        u=max(0.,min(1.,(-83-y)/45))
        return (x*self.sx*(1+(self.top_flare-1)*u),(y+83)*self.sy)

    def poly(self,pts,fill,outline=KING_INK,width=1.4):
        self.scene.poly([self.point(p) for p in pts],fill,outline,width*.85)

    def line(self,pts,fill,width=1.):
        self.scene.line([self.point(p) for p in pts],fill,width*.85)

    def ellipse(self,center,radii,fill,outline=KING_INK,width=1.):
        import math
        x,y=center;rx,ry=radii
        self.poly([(x+rx*math.cos(i*math.tau/40),y+ry*math.sin(i*math.tau/40)) for i in range(40)],fill,outline,width)
