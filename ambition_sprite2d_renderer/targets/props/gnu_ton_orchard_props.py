"""GNU-ton's orchard (`gnu_ton_orchard`, the Science dimension): "here an
apple falls up". The room's up fields are its trees, and the trees show the
player what a field does before they walk into one.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/gnu_ton_gravity/make_specs.py` (`orchard`):
the floor (y 704), the vault's underside (y 80), the nook in it
(x 432..512), the first field (x 352..592), the bridge field over the first
chasm (x 896..1568), the swinging field's track (its centre 2176, 256 each
way, 224 wide), the middle bank (x 1504..1888).

- `orchard_rising_tree`: an apple tree in a planter on the floor, in the
  first field: a flared trunk, limbs into a full crown, a few apples
  ripening on it. The apples that come off it are things of the world (the
  `apple` held item, grown in its crown by the room's `GroundItem`s), and
  they fall UP in its field, to the vault's underside.
- `orchard_hanging_tree`: over the first chasm, a tree that grows down
  from a planter in the vault (up is down for it). Its apples drop the way
  it grows, onto the ceiling a body walks.
- `orchard_swing_rail`: the swinging field's track, a rail under the vault
  with its end stops, and the hooks a tree hung from once.
- `orchard_crates`: on the middle bank, crates of picked apples, stencilled
  THIS WAY UP with the arrow, wrongly, both ways.

Animations: ``idle``, 1 frame each. No drop shadows: form shade on a
thing's own faces only.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box
from ...core.curves import bezier, catmull_rom_path
from .math_town_interiors import letters
from .orbital_station import AMBER, HULL, HULL_DARK, HULL_LIGHT, INK, LEAF_DARK, STEEL, STEEL_DARK, STEEL_LIGHT

FLOOR, VAULT = 704, 80
NOOK = (432, 512)
FIRST = (352, 592)
BRIDGE = (896, 1568)
SWING_CENTRE, SWING_REACH, SWING_W = 2176, 256, 224
MIDDLE_BANK = (1504, 1888)
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}

APPLE_DARK = (140, 28, 30)
APPLE_LIGHT = (250, 130, 110)
BARK = (112, 80, 56)
BARK_DARK = (76, 52, 36)
SOIL = (70, 52, 40)
WOOD = (176, 132, 84)
WOOD_DARK = (126, 90, 56)


# All forms are drawn in the established room-space envelope. Tree-local
# coordinates run from the crown's growing tip to its root, even for the
# inverted tree. No rotation of the room, collision, or item spawn data.
LEAF_DEEP = (36, 71, 49)
LEAF_SUN = (128, 183, 89)
BARK_LIGHT = (155, 115, 78)
BARK_EDGE = (65, 45, 32)


def _poly(c, points, colour):
    c.put(c.mask(lambda p: p.poly(points)), colour)


def _line(c, points, width, colour):
    c.put(c.mask(lambda p: p.line(points, width)), colour)


def _rect(c, x0, y0, x1, y1, colour):
    c.put(c.mask(box(x0, y0, x1, y1)), colour)


def _ellipse(c, x, y, rx, ry, colour):
    c.put(c.mask(lambda p: p.ellipse(x, y, rx, ry)), colour)


def _leaf_shape(x, y, angle, length, width):
    """Pointed, curved blade. Length and width are half-extents."""
    dx, dy = math.cos(angle), math.sin(angle)
    nx, ny = -dy, dx
    def at(u, v):
        return (x + dx * u * length + nx * v * width,
                y + dy * u * length + ny * v * width)
    return bezier(at(-1, 0), at(-.52, 1.25), at(.28, 1.15), at(1, 0), 7) + \
        bezier(at(1, 0), at(.32, -.85), at(-.5, -1.15), at(-1, 0), 7)[1:]


def apple(c, x, y, r=6.0, turn=0.0, ripe=0):
    """A small lobed apple, not a sphere. Stem follows local gravity."""
    ca, sa = math.cos(turn), math.sin(turn)
    def at(u, v):
        return (x + r * (ca * u - sa * v), y + r * (sa * u + ca * v))
    def shape(points):
        return [at(u, v) for u, v in catmull_rom_path(points, steps=5)]
    contour = [(-.96,-.22),(-.83,-.71),(-.43,-.92),(0,-.73),(.46,-.9),
               (.9,-.57),(.98,-.04),(.76,.57),(.36,.88),(0,.78),(-.39,.9),(-.82,.51)]
    _poly(c, shape(contour), APPLE_DARK)
    _poly(c, shape([(u*.87,v*.85-.035) for u,v in contour]),
          [(211,57,43),(228,91,43),(190,38,39)][ripe % 3])
    _poly(c, shape([(-.7,-.4),(-.51,-.65),(-.25,-.57),(-.38,-.15),(-.58,.04)]), APPLE_LIGHT)
    _line(c,[at(0,-.73),at(.06,-1.05),at(.17,-1.34)],1.05,BARK_DARK)
    # Leaf blade is rotated with its stem (including the hanging fruit).
    _poly(c,shape([(.05,-1.02),(.32,-1.29),(.8,-1.25),(.52,-.99)]),LEAF_SUN)


# Distinct, irregular crown silhouettes rather than repeated round clumps.
# The numbers are normalized to the authored crown's room-space envelope.
_RISING_EDGE = [(0,59),(2,48),(7,46),(5,39),(11,31),(17,29),(17,20),
 (25,15),(29,7),(36,5),(43,0),(50,4),(55,2),(62,8),(68,10),(71,17),
 (79,14),(86,21),(87,28),(94,31),(95,39),(100,44),(98,52),(93,56),
 (99,64),(95,73),(88,75),(89,83),(79,89),(72,87),(67,95),(57,96),
 (49,90),(44,100),(35,97),(28,89),(19,91),(12,86),(11,78),(4,75)]
_HANGING_EDGE = [(0,55),(4,48),(3,40),(9,33),(15,32),(16,22),(24,19),
 (27,12),(35,10),(40,5),(48,6),(54,0),(62,4),(68,2),(75,10),(82,12),
 (85,22),(93,25),(94,34),(100,41),(97,50),(93,55),(98,64),(94,74),
 (86,76),(84,85),(77,88),(68,86),(62,95),(54,100),(45,94),(37,97),
 (28,92),(24,86),(16,88),(9,82),(10,73),(3,70)]


def paint_apple_tree(c, inverted, envelope, seed, *, root_x, fruit=None,
                     alternate_profile=None, mirror=False):
    """Curved branch hierarchy, coherent leaf masses, and small leaf sprays.

    Bounds of the foliage are deliberate: the original body-box extents are
    part of the LDtk prop placement. The soil/root coordinate is independent
    of the crown envelope and stays fixed at the planting surface.
    Fruit positions are normalized crown coordinates: arena trees can
    keep decorative fruit high, away from the collectible world apples.
    """
    x0, x1, tip, lower, root = envelope
    w, h = x1-x0, lower-tip
    root_v = (root-tip)/h*100
    root_u = (root_x-x0)/w*100
    if mirror:
        root_u = 100-root_u
    if alternate_profile is None:
        alternate_profile = inverted
    rng = c.rand(seed)
    def at(u,v):
        return (x0+w*(100-u if mirror else u)/100,tip+h*v/100)
    def smooth(points, limit=False):
        pts=catmull_rom_path(points,steps=5)
        if limit:
            pts=[(max(0,min(100,u)),max(0,min(100,v))) for u,v in pts]
        return [at(u,v) for u,v in pts]
    edge=_HANGING_EDGE if alternate_profile else _RISING_EDGE
    outline=smooth(edge,True)
    crown_mask=c.mask(lambda p:p.poly(outline))
    c.put(crown_mask,LEAF_DEEP)
    # The larger leafy masses overlap organically, with the back of the
    # crown kept in a darker green rather than outlining every clump.
    back=[([(3,54),(12,31),(24,23),(36,13),(43,24),(42,43),(29,57),(16,67)],(53,102,59)),
          ([(26,22),(36,7),(46,4),(57,8),(68,21),(64,38),(49,45),(37,36)],(86,148,75)),
          ([(59,24),(72,18),(86,25),(96,42),(89,58),(78,64),(65,53)],(62,126,70)),
          ([(7,66),(17,51),(35,50),(48,64),(44,82),(28,91),(14,83)],(54,105,62)),
          ([(47,63),(68,49),(90,57),(96,70),(79,86),(66,93),(55,81)],(48,94,56))]
    for points,colour in back:
        c.put(crown_mask*c.mask(lambda p:p.poly(smooth(points))),colour)
    # One crooked trunk with a fork at the crown, a flared root and bark
    # grooves which follow its curvature. Forks are tapered filled paths.
    lean = 3.5 if inverted else -3.8
    trunk_pts=[(root_u-9,root_v),(root_u-5,root_v-7),
        (root_u-3.5,root_v*.77+23),(50+lean-4,112),(48+lean-3,88),
        (51+lean-2,70),(54+lean,63),(56+lean+1,80),
        (54+lean+3,113),(root_u+4,root_v*.77+23),
        (root_u+5,root_v-7),(root_u+9,root_v)]
    # Keep the two feet flat on the soil. Curve the sides but not the base.
    trunk_poly=smooth(trunk_pts)
    # Catmull interpolation near the root can overshoot into the planter;
    # clamp along the growth axis and let the soil cover the join.
    lo,hi=sorted((tip,root))
    trunk_poly=[(x,max(lo,min(hi,y))) for x,y in trunk_poly]
    _poly(c,trunk_poly,BARK_EDGE)
    inner=[(root_u-7.3,root_v),(root_u-3.5,root_v-7),
           (root_u-1.8,root_v*.77+23),(50+lean-2.5,112),(48+lean-.9,88),
           (52+lean,72),(54+lean,82),(52+lean+2,112),
           (root_u+2.7,root_v-8),(root_u+6.9,root_v)]
    _poly(c,[(x,max(lo,min(hi,y))) for x,y in smooth(inner)],BARK)
    def branch(controls,r0,r1):
        pts=bezier(*[at(*v) for v in controls],n=24)
        sides=[[],[]]
        for i,(x,y) in enumerate(pts):
            a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
            dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy) or 1
            t=i/(len(pts)-1);r=r0*(1-t)**1.25+r1*t
            nx,ny=-dy/length,dx/length
            sides[0].append((x+nx*r,y+ny*r));sides[1].append((x-nx*r,y-ny*r))
        _poly(c,sides[0]+sides[1][::-1],BARK_EDGE)
        # Narrow warm edge of the same taper, with no disconnected joints.
        _poly(c,[(x*.78+u*.22,y*.78+v*.22) for (x,y),(u,v) in zip(pts,sides[0])]+[(x*.15+u*.85,y*.15+v*.85) for (x,y),(u,v) in zip(pts,sides[1])][::-1],BARK_LIGHT)
        _poly(c,pts+sides[0][::-1],BARK)
    branches=[([(50+lean,109),(47,92),(30,88),(18,54)],8.0,1.0),
              ([(51+lean,96),(59,80),(76,86),(88,47)],7.1,.8),
              ([(50+lean,86),(42,63),(46,49),(33,26)],5.0,.7),
              ([(51+lean,78),(61,57),(57,40),(68,21)],4.8,.7),
              ([(29,75),(23,65),(16,67),(10,55)],2.7,.35),
              ([(73,72),(76,62),(78,52),(75,39)],2.8,.4)]
    for controls,r0,r1 in branches:branch(controls,r0,r1)
    for k in range(4):
        u=root_u-2.8+k*1.9
        pts=bezier(at(u,root_v-4),at(u-1.8,root_v-22),at(50+lean-2+k*1.2,126),at(49+lean+k*1.1,103),n=17)
        _line(c,pts,.65 if k!=2 else 1.2,BARK_EDGE if k%2 else BARK_LIGHT)
    # A small closed knot follows the trunk instead of looking like bolts.
    ku,kv=root_u-1,root_v*.74+24
    kx,ky=at(ku,kv)
    _ellipse(c,kx,ky,2.8,5.2,BARK_EDGE)
    _ellipse(c,kx-.35,ky,1.25,3.2,BARK_LIGHT)
    # Foreground leaf masses hide the branch tips; gaps between their lower
    # edges leave visible forks. The outlines are not identical by species.
    front=[([(4,52),(13,39),(22,41),(30,34),(36,42),(39,52),(31,62),(19,64),(14,72),(7,66)],(76,143,72)),
           ([(25,27),(32,16),(43,15),(49,9),(58,15),(63,25),(55,36),(42,39),(34,34)],(112,172,84)),
           ([(58,34),(68,24),(79,27),(86,36),(94,40),(91,51),(83,59),(72,56),(64,60),(56,48)],(83,151,73)),
           ([(20,65),(32,52),(44,57),(49,69),(45,78),(37,84),(25,82),(19,89),(11,78)],(69,129,66)),
           ([(48,49),(57,42),(68,49),(72,58),(66,68),(55,72),(46,65),(43,57)],(99,160,77)),
           ([(63,73),(73,64),(86,66),(93,76),(83,85),(72,89),(62,83)],(67,124,61))]
    if inverted:
        front[0]=([(4,53),(16,41),(24,45),(35,39),(40,50),(31,64),(22,68),(12,64),(9,74)],(76,143,72))
        front[4]=([(46,48),(55,39),(65,43),(73,54),(69,64),(58,69),(50,66),(43,58)],(99,160,77))
    for points,colour in front:
        c.put(crown_mask*c.mask(lambda p:p.poly(smooth(points))),colour)
    # Small curved leaf masses along the lit sides of the larger foliage
    # groups, not circular highlights. The alternating dark gaps give each
    # branch its own leafy contour and help the crown read at game scale.
    lights=[([(8,49),(14,42),(21,44),(25,39),(28,43),(23,51),(15,54)],(94,155,77)),
            ([(30,25),(37,18),(43,20),(48,15),(54,18),(52,26),(44,29),(37,27)],(133,181,90)),
            ([(68,35),(75,29),(82,32),(86,39),(82,43),(75,41),(70,45)],(104,164,80)),
            ([(22,67),(29,61),(35,63),(40,60),(44,66),(38,73),(29,72)],(84,144,71)),
            ([(49,54),(55,48),(61,50),(67,55),(63,61),(57,59),(51,63)],(118,173,83)),
            ([(69,74),(76,69),(85,70),(90,76),(85,80),(78,78),(72,82)],(85,139,69))]
    for points,colour in lights:
        c.put(crown_mask*c.mask(lambda p:p.poly(smooth(points))),colour)
    # Leaf sprays share a curved stem, with alternating paired blades and
    # a terminal leaf. Use a restrained green palette and cluster the detail
    # around mass boundaries, rather than filling the crown with random dots.
    sprays=[(9,47),(13,35),(18,56),(20,31),(27,18),(32,28),(37,12),
            (43,22),(48,8),(54,29),(60,16),(69,25),(79,23),(87,35),
            (93,47),(83,51),(73,43),(62,43),(53,39),(45,31),(35,44),
            (25,50),(12,67),(19,78),(28,72),(34,58),(42,66),(52,60),
            (61,72),(69,63),(81,65),(90,73),(78,83),(63,87),(48,86),(37,89)]
    blade_colours=((98,157,77),(127,180,91),(68,129,69),(48,102,58))
    blades={col:[] for col in blade_colours}
    stems=[];veins=[]
    for i,(u,v) in enumerate(sprays):
        x,y=at(u,v)
        ang=math.atan2(v-52,u-50)*(1 if not inverted else -1)+rng.uniform(-.55,.55)
        dx,dy=math.cos(ang),math.sin(ang)
        # Grow out from the local center of a spray; two opposed pairs and
        # a terminal leaf follow its actual stem direction.
        start=(x-dx*7,y-dy*7);end=(x+dx*7,y+dy*7)
        stems.append([start,(x-dy*.8,y+dx*.8),end])
        for j in range(5):
            t=.13+.19*j;side=-1 if j%2 else 1
            bx,by=start[0]+14*t*dx,start[1]+14*t*dy
            a=ang+(side*(.74 if j<4 else .04))+rng.uniform(-.13,.13)
            length=rng.uniform(3.0,4.6);width=length*rng.uniform(.37,.55)
            lx,ly=bx+math.cos(a)*length,by+math.sin(a)*length
            col=blade_colours[(i+j//2+(0 if side>0 else 2))%4]
            blades[col].append(_leaf_shape(lx,ly,a,length,width))
            if length>4.0:
                veins.append([(bx,by),(lx+math.cos(a)*length*.6,ly+math.sin(a)*length*.6)])
    c.put(crown_mask*c.mask(lambda p:[p.line(s,.48) for s in stems]),LEAF_DARK,.8)
    for colour,shapes in blades.items():
        c.put(crown_mask*c.mask(lambda p:[p.poly(s) for s in shapes]),colour)
    c.put(crown_mask*c.mask(lambda p:[p.line(s,.34) for s in veins]),LEAF_DARK,.45)
    # Ripening decorative fruit, within the actual apple GroundItem region.
    # Orient the stems with the ceiling tree's growth axis as in the original.
    if fruit is None:
        fruit=((22,52),(39,30),(58,37),(76,54),(37,77),(66,79)) if not inverted else ((18,46),(34,29),(55,21),(81,42),(47,63),(75,78))
    for i,(u,v) in enumerate(fruit):
        x,y=at(u,v)
        apple(c,x,y,5.2+(i%3)*.45,(math.pi if inverted else 0)+rng.uniform(-.38,.38),i)


def planter(c, x0, x1, y_open, depth):
    """Ribbed steel planting trough with soil, retaining brackets and lip."""
    def y(v):return y_open+depth*v
    _rect(c,x0,y(0),x1,y(1),STEEL_DARK)
    _rect(c,x0+1,y(.13),x1-1,y(.92),STEEL)
    _rect(c,x0+3,y(0),x1-3,y(.23),SOIL)
    # Retaining rim, face stamping, and regular steel anchors.
    _rect(c,x0,y(.19),x1,y(.34),STEEL_LIGHT)
    _rect(c,x0+2,y(.8),x1-2,y(.95),HULL_DARK)
    for x in range(int(x0)+7,int(x1)-5,19):
        _rect(c,x-1.4,y(.38),x+1.4,y(.88),HULL_DARK)
        _rect(c,x-1.4,y(.38),x-.45,y(.84),STEEL_LIGHT)
        _ellipse(c,x,y(.63),.9,.9,INK)
    rng=c.rand('soil',x0,y_open)
    c.put(c.mask(lambda p:[p.ellipse(rng.uniform(x0+4,x1-4),y(rng.uniform(.06,.15)),rng.uniform(.45,.9),.45) for _ in range(24)]),(143,109,75))


# Preserve the centers and half-extents used by the world generator.
RISING_CROWN = ((FIRST[0] + FIRST[1]) / 2, FLOOR - 262, 98, 70)
HANGING_CROWN = ((BRIDGE[0] + BRIDGE[1]) / 2, VAULT + 236, 118, 74)


def rising_tree(c,k):
    cx,_,_,_=RISING_CROWN
    paint_apple_tree(c,False,(359.5,573.75,360.5,535,FLOOR-14),'rising',root_x=cx)
    planter(c,cx-56,cx+56,FLOOR-14,14)


def hanging_tree(c,k):
    cx,_,_,_=HANGING_CROWN
    paint_apple_tree(c,True,(1107,1361.75,398.75,238,VAULT+12),'hanging',root_x=cx)
    planter(c,cx-64,cx+64,VAULT+12,-12)


def swing_rail(c,k):
    x0,x1=SWING_CENTRE-SWING_REACH-SWING_W/2,SWING_CENTRE+SWING_REACH+SWING_W/2
    _rect(c,x0,VAULT,x1,VAULT+10,STEEL_DARK)
    _rect(c,x0,VAULT,x1,VAULT+2.5,STEEL_LIGHT)
    _rect(c,x0,VAULT+3.5,x1,VAULT+7.5,STEEL)
    _rect(c,x0,VAULT+8,x1,VAULT+9.4,HULL_LIGHT)
    # Recessed travel slot and bolted rail segments.
    for x in range(int(x0)+24,int(x1)-20,48):
        _rect(c,x,VAULT+1,x+3,VAULT+9,STEEL_DARK)
        _ellipse(c,x+1.5,VAULT+5,1.0,1.0,HULL_LIGHT)
    for x in (x0,x1-14):
        _rect(c,x,VAULT,x+14,VAULT+22,INK)
        _rect(c,x+1,VAULT+2,x+13,VAULT+21,AMBER)
        # Keep warning stripes inside the end stop, not floating past it.
        mask=c.mask(box(x+1,VAULT+2,x+13,VAULT+21))
        c.put(mask*c.mask(lambda p:[p.poly([(x+d,VAULT+21),(x+d+4,VAULT+21),(x+d+13,VAULT+2),(x+d+9,VAULT+2)]) for d in (-8,2,12)]),INK)
        _ellipse(c,x+7,VAULT+5,1.3,1.3,STEEL_DARK)
    for x in (SWING_CENTRE-40,SWING_CENTRE,SWING_CENTRE+40):
        _rect(c,x-6,VAULT+2,x+6,VAULT+10,HULL_DARK)
        _rect(c,x-3.5,VAULT+9,x+3.5,VAULT+16,STEEL_DARK)
        _rect(c,x-2,VAULT+10,x+2,VAULT+16,STEEL_LIGHT)
        c.put(c.mask(lambda p:p.ring(x,VAULT+20,5,2.4)),INK)
        c.put(c.mask(lambda p:p.ring(x,VAULT+20,4.4,1.4)),STEEL_LIGHT)
        _ellipse(c,x-3.2,VAULT+5,1,1,HULL_LIGHT)
        _ellipse(c,x+3.2,VAULT+5,1,1,HULL_LIGHT)


def crate(c,x0,y1,w,h,arrow_up):
    x1,y0=x0+w,y1-h
    rng=c.rand('crate',x0,y1)
    # Apple heap and open rim are real silhouettes. Paint the slatted front
    # last so the fruit sit in the crate instead of balancing on its edge.
    _rect(c,x0,y0,x1,y1,WOOD_DARK)
    _rect(c,x0+1.5,y0+1,x1-1.5,y0+7,(77,52,34))
    for i in range(int(w//9)):
        # Keep the last fruit inside the original heap envelope.
        x = x0+7+i*9-(1.5 if i==int(w//9)-1 else 0)
        apple(c,x,y0-3+(i%2)*2,4.6,(i-2)*.3,i)
    for j in range(3):
        a=y0+3+j*(h-3)/3;b=y0+3+(j+1)*(h-3)/3
        col=[(187,140,87),(179,128,75),(169,118,69)][j]
        _rect(c,x0+3,a,x1-3,b-.55,col)
        _rect(c,x0+3,a,x1-3,a+.8,(210,164,111))
        for _ in range(4):
            x=rng.uniform(x0+5,x1-13);y=rng.uniform(a+1.8,b-1.6)
            _line(c,[(x,y),(x+3,y-.35),(min(x1-5,x+8),y+.1)],.35,WOOD_DARK)
    for x in (x0,x1-3.5):
        _rect(c,x,y0,x+3.5,y1,WOOD_DARK)
        _rect(c,x+.5,y0+1,x+1.4,y1-1,(193,148,98))
        for y in (y0+5,y1-5):_ellipse(c,x+2.1,y,.8,.8,INK)
    _rect(c,x0,y0,x1,y0+2.6,(197,150,99))
    # The gravity joke: arrows disagree even though both crates are upright.
    ax,ay=x0+w/2,y0+h*.47;s=-1 if arrow_up else 1
    _poly(c,[(ax,ay+s*6.5),(ax-5.7,ay+s*.4),(ax+5.7,ay+s*.4)],INK)
    _rect(c,ax-1.7,min(ay+s*.6,ay-s*5.8),ax+1.7,max(ay+s*.6,ay-s*5.8),INK)
    letters(c,'THIS WAY UP',ax,y1-6.5,3.9,INK,width=.9,centre=True)


def crates(c,k):
    x0=MIDDLE_BANK[0]+96
    crate(c,x0,FLOOR,54,34,True)
    crate(c,x0+58,FLOOR,54,34,False)
    crate(c,x0+28,FLOOR-34,54,30,True)


PIECES: Dict[str, Piece] = {
    "orchard_rising_tree": Piece((FIRST[0], VAULT, FIRST[1], FLOOR), rising_tree),
    "orchard_hanging_tree": Piece((BRIDGE[0] + 60, VAULT, BRIDGE[1] - 60, VAULT + 340), hanging_tree),
    "orchard_swing_rail": Piece((SWING_CENTRE - SWING_REACH - SWING_W / 2, VAULT, SWING_CENTRE + SWING_REACH + SWING_W / 2, VAULT + 28), swing_rail),
    "orchard_crates": Piece((MIDDLE_BANK[0] + 90, FLOOR - 80, MIDDLE_BANK[0] + 220, FLOOR), crates),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
