"""Two dressed, bipedal amphibians with shared anatomical and motion art.

These are original storybook-inspired residents, not wild quadrupedal frogs.
All local anatomy is authored in the existing planar Person rig.  Skin, eye
lids, hands, bare webbed feet, clothing cut and body proportions are separate
from the joint solver.  Front-facing pieces are painted independently.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from functools import lru_cache

from . import _person_rig as R
from ._ai_era_kit import WHITE, RGBA, bezier, ease, mix, turned
from ._person_rig import Build, Person, loop, shot


@dataclass(frozen=True)
class Amphibian:
    name: str
    build: Build
    skin: RGBA
    shadow: RGBA
    light: RGBA
    throat: RGBA
    coat: RGBA
    coat_dark: RGBA
    coat_light: RGBA
    shirt: RGBA
    trousers: RGBA
    trousers_dark: RGBA
    stout: bool = False
    #: Catalog character id and review display name of the resident this
    #: rig publishes as; the sheet stem follows ``name``.
    character_id: str = ''
    display: str = ''
    dart_frog: bool = False


def color(r, g, b):
    return (r, g, b, 255)


FROG = Amphibian(
    'civilian_frog', Build(hip_up=48.5, thigh=23.5, shin=23., neck=(1., -30.),
                  upper=17., fore=17., near_shoulder=(-6.5, -24.0),
                  far_shoulder=(6.5, -24.0), near_hip=(-4., 0.), far_hip=(4., 0.),
                  ankle_up=4., head_up=(2., -7.), height=104., half_width=(14., 19.)),
    # Blue morph of Dendrobates tinctorius: saturated blue skin, dark
    # melanistic markings, and a lighter blue gular surface. His clothing
    # is deliberately independent of the familiar green-jacket storybook look.
    color(44, 139, 224), color(23, 65, 137), color(103, 199, 252), color(103, 180, 230),
    color(164, 68, 55), color(93, 36, 44), color(210, 115, 82),
    color(243, 221, 174), color(57, 65, 91), color(34, 39, 60),
    character_id='npc_frog_fred', display='Fredrick Frog', dart_frog=True)

TOAD = Amphibian(
    'civilian_toad', Build(hip_up=36.5, thigh=17.5, shin=17., neck=(0., -29.),
                  upper=14., fore=13., near_shoulder=(-7.4, -20.0),
                  far_shoulder=(7.6, -20.4), near_hip=(-5., 0.), far_hip=(5., 0.),
                  ankle_up=4., head_up=(1., -10.3), height=92., half_width=(21., 23.)),
    color(156, 119, 80), color(100, 70, 49), color(199, 164, 111), color(223, 195, 145),
    color(174, 131, 66), color(102, 72, 42), color(211, 165, 93),
    color(100, 55, 65), color(72, 86, 105), color(44, 54, 74), True,
    character_id='npc_toad_theo', display='Theodore Toad')

INK = color(48, 45, 32)
CREAM = color(245, 230, 182)
BUTTON = color(93, 72, 45)

# The pair uses independent bodies. These heights are the standing heights in
# the character catalog. All distances here are in world pixels, not sheet
# pixels. Stage Fred on the left and Theo on the right, at the same floor and
# depth. The same authored rows also work when the whole scene is mirrored.
AFFECTION_HEIGHTS = {FROG.name: 40., TOAD.name: 54.}
AFFECTION_SPACING = 24.0
AFFECTION_HAND_X = 12.2  # From Fred's feet towards Theo.
AFFECTION_HAND_Y = -23.1  # Down is positive, relative to the floor.
AFFECTION_KISS_X = 11.6
AFFECTION_KISS_Y = -32.0
AFFECTION_ROWS = (
    ('affection_reach', 12, 75), ('affection_hold', 16, 100),
    ('affection_release', 12, 75), ('affection_kiss', 24, 75),
    ('affection_walk', 16, 90),
    ('affection_walk_profile', 16, 90),
)


def affection_basis(person):
    """Return the published feet anchor and world pixels per sheet pixel."""
    m = person.K.body_metrics(person.standing_box())(*person.frame)
    feet = m['feet_pixel']
    return ((feet['x'], feet['y']),
            AFFECTION_HEIGHTS[person.target] / m['body_pixel_bbox']['h'])


def make_person(a: Amphibian):
    b = a.build
    X = Person(a.name, b, frame=(204, 168), ground=151., cx=100., supersample=3)
    K = X.K

    def poly(d, pts, fill, edge=None, width=1.):
        K.poly(d, [K.at(*p) for p in pts], fill, edge, width)

    def line(d, pts, fill, width=1.):
        K.line(d, [K.at(*p) for p in pts], fill, width)

    def oval(d, x, y, rx, ry, fill, edge=None, width=1.):
        K.oval(d, K.at(x, y), rx, ry, fill, edge, width)

    # Markings live in each anatomical part's local coordinates, so they
    # follow that part during locomotion and in interpolated runtime poses.
    dart_ink = color(19, 28, 59)

    def dart_spot(d, x, y, rx, ry, skew=0.):
        # Rounded, asymmetric melanistic islands on smooth skin.
        pts = [(x-rx,y+.12*ry),(x-.58*rx,y-.75*ry),
               (x+.12*rx+skew,y-ry),(x+.9*rx,y-.43*ry),
               (x+.92*rx,y+.35*ry),(x+.32*rx,y+.91*ry),
               (x-.55*rx+skew,y+.68*ry)]
        smooth = []
        for j, q in enumerate(pts):
            r = pts[(j+1)%len(pts)]
            smooth.extend(((q[0]*.78+r[0]*.22,q[1]*.78+r[1]*.22),
                           (q[0]*.22+r[0]*.78,q[1]*.22+r[1]*.78)))
        poly(d,smooth,dart_ink)

    def contour(start, segments):
        pts = [start]
        for c1, c2, end in segments:
            pts.extend(bezier(pts[-1], c1, c2, end, steps=12)[1:])
        return pts

    # The toad has a wider, heavier jaw and lower, flatter eye brows.
    def muzzle():
        return (21.0 if a.stout else 18.0, 3.3)

    def head_profile(front, profile=False):
        if profile:
            tip, y = muzzle()
            back = -18.5 if a.stout else -14.7
            low = 11.5 if a.stout else 10.0
            return contour((back+3.,-9.), [
                ((back-4.,-5.),(back-3.,6.),(back+1.,8.)),
                ((back+5.,low),(6.,low+1.),(tip-3.8,7.)),
                ((tip-.5,6.3),(tip,4.5),(tip,y)),
                ((tip,1.3),(tip-1.6,-2.5),(tip-5.,-4.8)),
                ((tip-9.,-7.),(6.,-10.),(0.,-10.)),
                ((back+6.,-11.),(back+4.,-11.),(back+3.,-9.))])
        if front:
            w = 20. if a.stout else 16.
            y = 11.3 if a.stout else 10.5
            return contour((-w+3, -7), [((-w-3,-3),(-w-2,5),(-w+1,8)),
                ((-w+4,y),(-6,y+1),(0,y+1)),((6,y+1),(w-4,y),(w-1,8)),
                ((w+2,5),(w+3,-3),(w-3,-7)),((w-6,-10),(-w+6,-10),(-w+3,-7))])
        w = 19.5 if a.stout else 16.5
        back = -17. if a.stout else -13.5
        low = 11.5 if a.stout else 10.5
        return contour((back+3,-9), [((back-4,-6),(back-4,5),(back+1,8)),
            ((back+6,low),(4,low+1),(w-3,7.8)),((w+2,6),(w+4,1),(w+1,-3)),
            ((w-2,-8),(10,-8),(6,-9)),((0,-11),(back+7,-11),(back+3,-9))])

    def eye_centres(front, profile=False):
        if profile:
            return [(1.0,-8.0,6.4 if a.stout else 5.5,5.5 if a.stout else 5.2)]
        if a.dart_frog:
            # Less protruding eyes and a more compact dart-frog head.
            if front:
                return [(-9.1,-8.2,5.1,4.9),(9.1,-8.2,5.1,4.9)]
            return [(11.3,-8.4,4.2,4.5),(-5.5,-8.4,5.6,5.3)]
        if front:
            w = 11.8 if a.stout else 10.0
            return [(-w,-9.6,6.3,5.8),(w,-9.6,6.3,5.8)]
        return [(12.6,-10.,4.8,5.25),(-5.,-9.7,6.8 if a.stout else 6.7,6.0)]

    def head(front, profile=False):
        outline = head_profile(front, profile)
        eyes = eye_centres(front, profile)
        def shape(d):
            poly(d, outline, WHITE)
            for x,y,rx,ry in eyes:
                oval(d,x,y,rx+(1.15 if a.dart_frog else 1.5),ry+(1.0 if a.dart_frog else 1.25),WHITE)
        def detail(d):
            # The pale gular skin curves under the mouth, not across the eyes.
            if front:
                w = 19 if a.stout else 15
                chin = contour((-w,4), [((-10,7),(-5,7),(0,7)),
                    ((5,7),(10,7),(w,4)),((w,13),(-w,18),(-w,4))])
            else:
                w = (muzzle()[0]-1. if profile else 20 if a.stout else 17)
                chin = contour((-13,3.5), [((-5,6),(9,7),(w,3.5)),
                    ((w,11),(-9,18),(-13,3.5))])
            poly(d, chin, a.throat)
            # A broad cheek marking and the toad's paired parotoid glands.
            if a.stout:
                if front:
                    glands = [(-16,0),(16,0)]
                else:
                    glands = [(-13,-.2)]
                for x,y in glands:
                    # Cane-toad parotoids: broad, raised glands immediately
                    # behind the eyes. Keep the friendly V5 facial silhouette.
                    oval(d,x,y,5.1,6.2,a.light)
                    line(d,bezier((x-1.6,y-4.2),(x-4.0,y-2.),
                                  (x-4.1,y+1.3),(x-2.0,y+4.1)),a.shadow,.72)
                    for dx,dy in ((-1.4,-1.6),(.9,-.1),(-.6,2.3)):
                        oval(d,x+dx,y+dy,.35,.28,a.shadow)
                spots = [(-10,-4,1.8),(-13,3,1.3),(-4,2,1.35),(1,-5,1.2),
                         (6,-3,1.45),(13,1,1.2),(2,5,.85),(-9,6,.9),
                         (-6,-5.2,.7),(9,3.5,.75)]
                for x,y,r in spots:
                    oval(d,x,y,r,r*.78,a.shadow)
                    oval(d,x-.35,y-.48,r*.67,r*.47,a.light)
            elif a.dart_frog:
                # Larger patches near the crown, smaller ones down the
                # cheeks. Authored independently for each view; bilateral
                # distribution works with the existing mirrored facings.
                spots = ([(-12,-4,3.4,2.2),(-7.2,-4.8,1.65,2.1),
                          (0,-6,2.7,2.1),(7.2,-4.8,1.65,2.1),(12,-4,3.4,2.2),
                          (-13.3,1.5,1.9,1.65),(13.3,1.5,1.9,1.65),
                          (-5,3.2,1.5,1.2),(5,3.2,1.5,1.2)] if front else
                         [(-13,-4.4,3.2,2.7),(-1.1,-5.9,2.1,2.1),
                          (5,-5,1.8,1.6),(-10.8,1.1,2.35,1.75),
                          (-4.5,2.9,1.8,1.2),(4.5,1.3,1.9,1.6),
                          (13.9,1.8,1.15,.85)])
                for x,y,rx,ry in spots:
                    dart_spot(d,x,y,rx,ry,.15*rx)
            else:
                # Sparse smooth frog markings, rather than raised bumps.
                for x,y,rx,ry in [(-9,-2,1.9,.9),(-5,1.3,1.2,.7),(3,-5.3,1.7,.7)]:
                    oval(d,x,y,rx,ry,a.shadow)
            # Two nostrils on the flattened muzzle, with perspective in 3/4.
            nostrils = ([(muzzle()[0]-3.,-1.3)] if profile else
                        [(-3,-1),(3,-1)] if front else [(9,-2.6),(16,-2.1)])
            for x,y in nostrils:
                oval(d,x,y,.9,.55,INK)
        return K.solid((a.name,'head',front,profile), shape, a.skin, detail,
                       outline=1.15,rim=.22,shade=.25,shade_colour=a.shadow)

    def eyes(mode, front, brows=0., profile=False):
        # Keep expressive eyes in their own reusable layer; a horizontal pupil
        # and a fleshy upper lid preserve an amphibian rather than human face.
        mood = -1 if brows < -.4 else 1 if brows > .4 else 0
        def paint(d):
            for x,y,rx,ry in eye_centres(front, profile):
                closed = mode in ('closed','wince','happy')
                if closed:
                    # A closed eyelid still has a rounded globe, and its
                    # crease follows the same placement as the open eye.
                    oval(d,x,y,rx,ry,a.skin)
                    # A relaxed closed eye is a crease in the skin rather
                    # than a second outlined eyeball on top of the head.
                    curve = bezier((x-rx*.84,y+.5),(x-rx*.38,y-2.0 if mode=='happy' else y+1.9),
                                   (x+rx*.38,y-2.0 if mode=='happy' else y+1.9),(x+rx*.84,y+.5))
                    line(d,curve,INK,.95)
                    continue
                oval(d,x,y,rx,ry,color(49,71,100) if a.dart_frog else color(219,185,119),INK,.72)
                px = x + (0. if front else .95 if profile else .75)
                py = y + (-.75 if mode=='up' else .30)
                ir = color(173,126,51) if a.stout else color(183,158,61)
                if a.dart_frog:
                    # Dart frogs have dark, nearly round eyes, not the
                    # golden horizontal pupils of the original design.
                    oval(d,px,py,rx*.78,ry*.82,color(24,35,57))
                    oval(d,px,py,rx*.60,ry*.70,color(9,15,29))
                    oval(d,px-rx*.26,py-ry*.34,1.05,.75,WHITE)
                    oval(d,px+rx*.28,py+ry*.27,.48,.38,color(112,155,196))
                else:
                    oval(d,px,py,rx*.77,ry*.82,ir)
                    oval(d,px,py+.10,rx*.62,ry*.36,INK)
                    oval(d,px-rx*.25,py-ry*.19,.86,.64,WHITE)
                # Use the actual elliptical upper contour. The previous
                # cubic cut inside the globe, leaving a bright crescent
                # above the skin lid. This cap covers the whole upper rim.
                # Theo's normal gaze is open and relaxed, not perpetually
                # half asleep. His eyelid follows the globe in a soft arc.
                lid = (-3.2 if a.stout else -3.8)
                lid += -1.0 if mode=='wide' else .65 if mode=='soft' else 0.
                lid = max(-ry+.5,min(ry-.5,lid-mood*.55))
                theta = math.asin(lid/ry)
                span = rx*math.cos(theta)
                lpt,rpt=(x-span,y+lid),(x+span,y+lid)
                arc=[]
                for j in range(33):
                    t=(math.pi-theta)+(math.tau+theta-(math.pi-theta))*j/32.
                    arc.append((x+(rx+.40)*math.cos(t),y+(ry+.40)*math.sin(t)))
                crease=bezier(lpt,(x-span*.48,y+lid-.95),
                              (x+span*.48,y+lid-.95),rpt,steps=16)
                poly(d,arc+[rpt]+list(reversed(crease))+[lpt],a.skin)
                line(d,crease,INK,.72)
        return K.piece((a.name,'eyes',mode,front,mood,profile),paint)

    def mouth(mode,front,profile=False):
        if profile:
            tx, ty = muzzle()
            def paint_profile(d):
                # The mouth ends at the forward contour of the muzzle.
                # It is not a detached human lip or a floating kiss effect.
                start = (-12. if a.stout else -10., 3.9 if mode=='smile' else 5.1)
                end = (tx-.45, ty)
                bend = 5.5 if mode=='kiss' else 6.7 if mode=='smile' else 5.9
                line(d,bezier(start,(-3.,bend),(tx-4.,bend),end),INK,1.05)
                if mode=='kiss':
                    line(d,bezier((tx-4.4,5.6),(tx-2.5,5.9),(tx-1.7,4.8),end),a.shadow,.75)
                elif mode=='smile':
                    line(d,[(start[0]-1.,start[1]+.7),start,(start[0]+.6,start[1]-.9)],a.shadow,.65)
            return K.piece((a.name,'profile_mouth',mode),paint_profile)
        left = -14.8 if a.stout else -12.
        right = -left if front else (19.0 if a.stout else 16.8)
        mid = (left+right)*.5
        def paint(d):
            smile = mode in ('smile','big')
            end = (3.0 if not a.stout else 4.3) if smile else 5.4
            base = bezier((left,end),(left*.42,7.6),(right*.5,7.6),(right,end))
            if mode in ('open','big','o','grit'):
                depth = {'open':4.,'big':5.1,'o':3.4,'grit':2.2}[mode]
                # Mouth opens along a broad lip, with the corners fixed.
                lower = bezier((right,end),(right*.5,7.6+depth),(left*.5,7.6+depth),(left,end))
                poly(d,base+lower,color(87,49,38),INK,.8)
                if mode != 'grit':
                    oval(d,mid+1,7.8+depth*.18,4.1,depth*.23,color(179,103,88))
            else:
                line(d,base,INK,1.05)
                # A small corner crease suggests expression without a grin.
                line(d,[(left-1.1,end+.7),(left,end),(left+.6,end-.9)],a.shadow,.65)
        return K.piece((a.name,'mouth',mode,front),paint)

    def head_layers(p,front=False):
        profile = not front and p.get('view') == 'profile'
        return [(head(front,profile),'head'),
                (eyes(str(p['eyes']),front,float(p.get('brows',0.)),profile),'eyes'),
                (mouth(str(p['mouth']),front,profile),'mouth')]

    X.set_rest(view='three_quarter')
    X.head_layers = head_layers
    X.front_head_layers = lambda p: head_layers(p,True)
    X.neck = R.make_neck(K,a.shadow,9. if a.stout else 6.)

    # Cut the jackets from different patterns, not merely a swapped palette.
    top = b.neck[1] - 1.
    width = 17.5 if a.stout else 11.5
    hem = 6.5 if a.stout else 9.0
    def torso(front=False,hb=0,hf=0,profile=False):
        shift = 0. if front else (5.0 if a.stout else 4.3)
        back_w = width if front else width*.93
        front_w = width+(.0 if front else 2.2)
        # A tailored coat with a rounded shoulder, curved belly and split hem.
        border = contour((-5.5,top), [((-back_w*.65,top),(-back_w,top+3),(-back_w,top+8)),
            ((-back_w-1,top+16),(-back_w+(2.5 if not a.stout else -1.8),-7),(-back_w- hb*.35,hem)),
            ((-back_w*.35,hem+1),(-4,hem),(0,hem-.4)),
            ((6,hem),(front_w*.7,hem+1),(front_w+hf*.35,hem-.5)),
            ((front_w+(4.2 if a.stout else -2.0),-9),(front_w+(1.5 if a.stout else -.8),top+15),(front_w*.90,top+7)),
            ((front_w*.75,top+2),(6,top),(5.5,top)),((2,top+2),(-2,top+2),(-5.5,top))])
        def shape(d): poly(d,border,WHITE)
        def detail(d):
            if profile:
                # The opening belongs to the forward chest/belly, not the
                # middle of the visible side. Only the near lapel reads as
                # a broad shape; the far panel is a narrow return at the
                # silhouette. Both designs have independent lateral coats.
                c = 11.2 if a.stout else 7.1
                edge = front_w - (.4 if a.stout else .7)
                opening = contour((c-3.5,top-1),[
                    ((c+1,top-1),(edge,top+2),(edge+1,top+7)),
                    ((edge+2.7,top+15),(edge+2.3,-3),(edge+.1,hem+1)),
                    ((edge-2.5,hem+1),(c-2,hem+1),(c-2.9,hem+1)),
                    ((c-.6,-6),(c-1.8,-18),(c-3.5,top-1))])
                poly(d,opening,a.shirt)
                # A slim far front panel follows the outer chest curve;
                # the waistcoat remains inset instead of replacing the
                # forward edge of the jacket altogether.
                front_return=contour((edge-1.4,top+1),[
                    ((edge+.5,top+4),(edge+4,top+13),(edge+4,-8)),
                    ((edge+4,-2),(edge+1.7,hem),(edge+.6,hem+1)),
                    ((edge-1.,hem+1),(edge-1.6,hem+1),(edge-1.5,hem)),
                    ((edge+.3,-5),(edge+.3,top+10),(edge-1.4,top+1))])
                poly(d,front_return,a.coat_dark)
                if a.stout:
                    poly(d,[(c-4,top-1),(edge+1,top+4),(c+1.5,top+12)],CREAM)
                lapel=contour((c-5.4,top-1),[
                    ((c-6.2,top+1),(c-8,top+3),(c-8.2,top+5)),
                    ((c-7.2,top+6),(c-6.2,top+7),(c-5.9,top+8)),
                    ((c-7.1,top+9),(c-7.4,top+10),(c-7.7,top+11)),
                    ((c-4.2,top+14),(c-2.1,top+17),(c-2.4,top+21)),
                    ((c-2.0,top+13),(c-.4,top+6),(c-5.4,top-1))])
                poly(d,lapel,a.coat_light,a.coat_dark,.72)
                line(d,bezier((c-2.4,top+21),(c-1.7,-9),(c-2.,-1),(c-2.9,hem)),a.coat_dark,.85)
                for y in (-10.,-3.,3.):
                    oval(d,c+.25,y,.90,1.,color(184,139,71) if a.stout else BUTTON,a.coat_dark,.3)
                    oval(d,c+.1,y-.25,.27,.28,CREAM)
                # Side welt pocket and a restrained sleeve/side seam.
                px = -6.9 if a.stout else -4.7
                line(d,[(px-3.3,-4.8),(px+4.,-4.)],a.coat_dark,1.05)
                line(d,[(px-3.3,-3.5),(px+4.,-2.7)],a.coat_light,.65)
                line(d,bezier((-back_w+4,top+9),(-back_w+4,-13),
                              (-back_w+6,-3),(-back_w+4,hem-1.2)),a.coat_dark,.52)
                line(d,[(-back_w+1,hem-1.3),(c-3.5,hem-.8)],a.coat_dark,.65)
                return
            c=shift
            # Open coat and shirt/waistcoat in the middle.
            poly(d,[(c-5.5,top),(c+5.4,top),(c+5.9,-17),(c+6.7,hem+2),
                    (c-6.3,hem+2),(c-5.4,-17)],a.shirt)
            if a.stout:
                # A V of cream linen above a rust waistcoat.
                poly(d,[(c-6,top-1),(c+6,top-1),(c+1,top+11)],CREAM)
                line(d,[(c,top+11),(c,hem)],a.coat_dark,.7)
            else:
                line(d,[(c,top+3),(c+.4,hem)],mix(a.shirt,a.trousers_dark,.5),.7)
            # Broad lapels on the toad, softer pointed lapels on the frog.
            for s in (-1,1):
                lap = [(c+s*4,top-1),(c+s*(11 if a.stout else 8),top+4),
                       (c+s*6,top+9),(c+s*(8 if a.stout else 6.5),top+12),
                       (c+s*3.5,top+20)]
                poly(d,lap,a.coat_light,a.coat_dark,.7)
                line(d,[(c+s*3.5,top+20),(c+s*6.0,hem)],a.coat_dark,.75)
            # Lapel stitching, small horn buttons, and welt pockets. The
            # toad wears a golden wool jacket over a plum waistcoat.
            for y in (-10.,-3.,3.):
                oval(d,c+1,y,1.1,1.1,BUTTON, a.coat_dark,.35)
                oval(d,c+.75,y-.25,.35,.30,CREAM)
            for s in ((-1,1) if front else (-1,)):
                x=c+s*(width*.67)
                line(d,[(x-3.,-5),(x+3.,-4.5)],a.coat_dark,1.15)
                line(d,[(x-3.,-3.8),(x+3.,-3.3)],a.coat_light,.65)
            if a.stout:
                for x,y in [(-12,-15),(-14,-9),(-11,1),(12,-11),(13,-4),(10,2)]:
                    line(d,[(x-1,y-1),(x+1,y+1)],a.coat_dark,.42)
            line(d,[(-back_w+1,hem-1.3),(-7,hem-.8)],a.coat_dark,.65)
            line(d,[(-back_w+2,hem-2.4),(-7,hem-1.9)],a.coat_light,.45)
            # A fine seam gives the jacket a finished edge without making
            # the slim silhouette look like a flat rectangular block.
            line(d,[(c+front_w*.64,top+8),(c+front_w*.76,top+19),
                    (c+front_w*.72,hem-2.4)],a.coat_dark,.58)
        return K.solid((a.name,'coat',front,hb,hf,profile),shape,a.coat,detail,
                       outline=1.15,rim=.18,shade=.23,shade_colour=a.coat_dark)

    X.torso = lambda hb,hf: torso(False,hb,hf)
    X.front_torso = lambda: torso(True)
    X.profile_torso = lambda hb,hf: torso(False,hb,hf,True)
    # In lateral projection both shoulder roots lie under the head/neck,
    # rather than at the two sides of the frontal chest. Retain a small
    # depth stagger so independent arms are readable.
    X.profile_shoulders = ((-4.0,-19.8),(2.1,-20.4)) if a.stout else ((-4.0,-24.),(4.5,-24.))
    X.front_span = (width*(.73 if a.stout else .77),7.2 if a.stout else 4.9)
    if a.stout:
        X.front_shoulder_drop = 8.5
    X.upper_arm = lambda near: [(0.,1.,6.0 if a.stout else 4.7,5.4 if a.stout else 3.9,
                                  a.coat if near else a.coat_dark)]
    X.forearm = lambda near: [(0.,.86,5.4 if a.stout else 3.9,4.7 if a.stout else 3.5,
                                a.coat if near else a.coat_dark),(.85,1.,4.7 if a.stout else 3.5,
                                4.7 if a.stout else 3.5,a.coat_light if near else a.coat)]
    X.thigh = lambda near: [(0.,1.,7.5 if a.stout else 5.2,5.8 if a.stout else 4.3,
                             a.trousers if near else a.trousers_dark)]
    def calf(length, near, edge):
        # One bone with a continuous narrow shin below a tailored cloth cuff.
        # The trouser silhouette and hem occlude the skin, never vice versa.
        knee = 5.8 if a.stout else 4.3
        cuff = 4.9 if a.stout else 3.8
        skin0 = 3.5 if a.stout else 2.7
        skin1 = 2.9 if a.stout else 2.1
        end = length * (.72 if a.stout else .74)
        fabric = a.trousers if near else a.trousers_dark
        skin = a.skin if near else a.shadow
        cloth = [(0.,-knee/2),(end-.9,-cuff/2),(end,-cuff/2),
                 (end,cuff/2),(end-.9,cuff/2),(0.,knee/2)]
        def shape(d):
            poly(d,[(0.,-skin0/2),(length,-skin1/2),(length,skin1/2),(0.,skin0/2)],WHITE)
            oval(d,length,0.,skin1/2,skin1/2,WHITE)
            poly(d,cloth,WHITE)
            oval(d,0.,0.,knee/2,knee/2,WHITE)
        def detail(d):
            poly(d,cloth,fabric)
            oval(d,0.,0.,knee/2,knee/2,fabric)
            poly(d,[(0.,.7),(end-.4,.55),(end,cuff/2),(0.,knee/2)],mix(fabric,a.trousers_dark,.5))
            line(d,[(1.,-knee*.26),(end-1.7,-cuff*.26)],mix(fabric,CREAM,.14),.48)
            line(d,[(end-.35,-cuff/2),(end-.35,cuff/2)],a.trousers_dark,.82)
            line(d,[(end-1.65,-cuff/2+.25),(end-1.65,cuff/2-.25)],mix(fabric,CREAM,.15),.45)
        return K.solid((a.name,'cuffed_calf',round(length,2),near,edge),shape,skin,detail,
                       outline=1.2 if edge else 0.,rim=.08,shade=.1,shade_colour=a.shadow)
    X.shin_piece = calf
    # The piece above owns the whole calf, not separate skin and cloth layers.
    X.shin = lambda near: []
    X.articulated_arms = True

    def hand(mode,near):
        # Four fingers, a fleshy palm and an opposed inner digit. The hand
        # is a part at the wrist, not a blob baked into the forearm.
        k=.85 if a.stout else 1.
        fingers = [(-3.2,7.2),(-1.05,9.3),(1.35,8.8),(3.2,6.7)]
        pad = 1.5 if a.dart_frog else 1.25
        def shape(d):
            oval(d,2.35,0,3.75*k,3.15,WHITE)
            if mode in ('open','flat','point'):
                for j,(y,x) in enumerate(fingers):
                    if mode=='point' and j!=1: x=5.6
                    dy=y*(1.23 if mode=='open' else .83)
                    K.stroke(d,[K.at(3.,y*.52),K.at(x*k,dy)],WHITE,2.1 if a.stout else 1.8)
                    oval(d,x*k,dy,pad,pad*.84,WHITE)
            elif mode=='clasp':
                # Fingers curl around a partner's fingertips. The thumb is
                # drawn separately above the knuckles in the detail pass.
                for j,(y,x) in enumerate(fingers[1:]):
                    x=(7.4-.55*j)*k
                    yy=(y-.3)*.84
                    K.stroke(d,[K.at(3.1*k,y*.54),K.at(x,yy),K.at(x-.9,yy+.65)],WHITE,2.05)
                    oval(d,x-.5,yy+.25,pad,pad*.84,WHITE)
                K.stroke(d,[K.at(1.8,-1.7),K.at(4.8*k,-3.),K.at(6.8*k,-1.5)],WHITE,2.35)
                oval(d,6.8*k,-1.5,pad,pad*.84,WHITE)
            elif mode=='soft':
                for y,x in fingers[1:]:
                    x=x*k*.72
                    K.stroke(d,[K.at(2.5,y*.49),K.at(x,y*.76),K.at(x-.75,y*.77+.8)],WHITE,2.0)
                    oval(d,x-.45,y*.77+.4,pad*.84,pad*.69,WHITE)
                oval(d,3.1*k,-2.55,1.8,1.15,WHITE)
            else:
                oval(d,4.05*k,0,3.05*k,3.0,WHITE)
                oval(d,3.6*k,-2.,2.2*k,1.6,WHITE)
        def detail(d):
            if mode=='fist':
                line(d,[(2.,-1.6),(4.8*k,-1.35),(5.4*k,.5),(3.3*k,1.45)],a.shadow,.76)
            elif mode=='clasp':
                for j in range(2):
                    line(d,[(4.3*k,.1+j*1.45),(6.4*k,.4+j*1.15)],a.shadow,.6)
                line(d,bezier((1.7,-1.5),(3.,-2.8),(5.6*k,-2.9),(6.6*k,-1.4)),a.shadow,.67)
            elif mode in ('open','flat','point'):
                line(d,[(2.3,-1.2),(4.5*k,-.4),(3.5*k,1.1)],a.shadow,.65)
            else:
                line(d,[(2.3,-1.6),(4.2*k,-.8),(3.6*k,.55)],a.shadow,.65)
                line(d,[(4.2*k,1.15),(5.5*k,1.4)],a.shadow,.55)
            if a.dart_frog:
                dart_spot(d,1.8,-1.5,1.02,.76)
                dart_spot(d,3.5,1.7,.8,.6)
            elif a.stout:
                oval(d,1.7,-.5,.7,.6,a.light)
        return K.solid((a.name,'hand',mode,near),shape,a.skin if near else a.shadow,detail,
                       outline=.8,rim=.25,shade=.25,shade_colour=a.shadow)
    X.hand = hand

    def foot(front,near=True):
        # Ankle at local origin, sole four pixels below. Broad soft toes and
        # webbing are part of the same anatomical raster, not shoes.
        length = 8.8 if a.stout else 12.5
        width_f = 6.3 if a.stout else 6.7
        def shape(d):
            if front:
                oval(d,0,0.7,4.0,3.5,WHITE)
                poly(d,[(-3,-.8),(3,-.8),(width_f,3),(-width_f,3)],WHITE)
                for x in (-width_f,-width_f*.5,0,width_f*.5,width_f):
                    oval(d,x*.88,2.5,1.72 if a.dart_frog else 1.55,
                         1.35,WHITE)
            else:
                oval(d,0,0.5,3.8,3.5,WHITE)
                poly(d,[(-2,-.8),(3,-2.5),(length-1,-.2),(length,2.6),(-2,4.)],WHITE)
                for x,y in ((length-2,-.5),(length,1.5),(length-2,3.0)):
                    oval(d,x,y,1.85 if a.dart_frog else 1.65,
                         1.15 if a.dart_frog else 1.05,WHITE)
        def detail(d):
            if front:
                for x in (-3.8,-1.2,1.2,3.8):
                    line(d,[(x*.5,.2),(x,3.)],a.shadow,.55)
            else:
                line(d,[(3.,1.5),(length-2,0.1)],a.shadow,.65)
                line(d,[(4.2,2.5),(length-1,1.6)],a.shadow,.6)
            if a.dart_frog:
                dart_spot(d,-1.3,-.7,1.0,.85)
                if front:
                    dart_spot(d,2.4,1.3,1.0,.7)
                else:
                    dart_spot(d,5.4,.2,1.25,.85)
                    dart_spot(d,9.2,2.1,.9,.65)
        return K.solid((a.name,'foot',front,near),shape,a.skin if near else a.shadow,detail,
                       outline=.85,rim=.15,shade=.22,shade_colour=a.shadow)
    X.shoe = lambda near: foot(False,near)
    X.front_shoe = lambda: foot(True)

    # Distinct temperaments and strides. Movement is still commanded by the
    # game; these are pose clips, including the amphibian kick in the water.
    P = X.P
    @X.row
    def idle(i,n):
        _,s,c = loop(i,n)
        return P(hip=(0.,-.75+.28*s),lean=2. if a.stout else .5,
                 na=(.7+.55*c,26.0),fa=(1.,26.0),nf=(-3.6,0.,0.),ff=(4.8,0.,0.),
                 head=(.2,-.22*s,1.1*c),eyes='closed' if i==n-2 else 'soft' if a.stout else 'open',
                 mouth='smile')
    @X.row
    def walk(i,n):
        ph,s,c=loop(i,n)
        nf,ff=R.stride(ph,7.3 if a.stout else 9.0,3.8 if a.stout else 5.0)
        swing = 5.5 if a.stout else 8.1
        return P(view='three_quarter',hip=(.2,(.7 if a.stout else .95)*math.cos(2*ph)),lean=5.5 if a.stout else 3.8,
                 head=(0.,-.2*c,-1.6*s),na=(-1.8-swing*c,24.5-1.2*abs(c)),
                 fa=(2.5+swing*c,24.2-1.0*abs(c)),nf=nf,ff=ff,
                 mouth='smile',hem=(1.1+.8*abs(c),.3+.6*abs(c)))
    @X.row
    def run(i,n):
        ph,s,c=loop(i,n)
        nf,ff=R.stride(ph,10.0 if a.stout else 12.7,7.2 if a.stout else 9.6,0.)
        return P(hip=(1.,1.7+1.5*math.cos(2*ph)),lean=14. if a.stout else 18.,
                 head=(0.,0.,-7.-2*s),na=(2.-11*c,17.+2*s),fa=(4.+11*c,17.-2*s),
                 nf=nf,ff=ff,nh='soft',fh='soft',mouth='open',hem=(3.5+abs(c),1.2))
    @X.row
    def talk(i,n):
        _,s,c=loop(i,n)
        reach = 7.5 if a.stout else 11.5
        return P(hip=(0.,.45*s),head=(.2,-.45*max(s,0.),(1.8 if a.stout else 3.1)*s),
                 na=(reach+4*c,16.-5*max(0,s)),nh='open' if i%4!=3 else 'soft',fa=(1.5,24.),
                 nht=-12.*s,mouth=('open','smile','big','smile')[i%4],brows=.7 if s>.2 else 0.)
    @X.row
    def interact(i,n):
        rest=idle(0,8)
        offer=P(hip=(.6,1.2),lean=7.,head=(.3,.2,1.3),na=(20.,5.5),nh='open',
                nht=-25.,fa=(2.,24.),eyes='open',mouth='smile')
        return X.keys(shot(i,n),[(0.,rest),(.35,offer),(.72,offer),(1.,rest)])
    @X.row
    def jump(i,n):
        prep=P(hip=(0.,14.),lean=21.,na=(-8.,19.),fa=(-6.,20.),nf=(-5.,0.,0.),ff=(7.,0.,0.),eyes='wince')
        extend=P(hip=(0.,-1.),lean=14.,na=(15.,-5.),fa=(12.,-8.),nh='open',fh='open',
                 nf=(-6.,0.,24.),ff=(5.,-1.,12.),mouth='open')
        tuck=P(hip=(0.,-1.),lean=7.,na=(14.,7.),fa=(11.,5.),nh='open',fh='open',
               nf=(3.,-15.,-8.),ff=(8.,-12.,0.))
        return X.keys(shot(i,n),[(0.,prep),(.42,extend),(.72,tuck),(1.,tuck)])
    @X.row
    def fall(i,n):
        _,s,c=loop(i,n)
        return P(hip=(0.,1.),lean=-5.,head=(0.,0.,4.),na=(8.+2*s,2.-3*c),
                 fa=(12.-2*s,0.+3*c),nh='open',fh='open',eyes='wide',mouth='o',
                 nf=(-6.,-10.+2*s,15.),ff=(7.,-7.-2*s,12.))
    @X.row
    def land_hard(i,n):
        crouch=P(hip=(0.,12.),lean=18.,head=(1.,.4,-5.),na=(9.,15.),fa=(10.,17.),
                 nf=(-7.,0.,0.),ff=(8.,0.,0.),nh='open',fh='open',eyes='wince',mouth='flat')
        return X.keys(shot(i,n),[(0.,fall(0,6)),(.18,crouch),(.43,crouch),(1.,idle(0,8))])
    @X.row
    def swim(i,n):
        # The trunk stays oriented with its travel; legs fold forward and
        # push back together as in breaststroke, instead of walking in water.
        ph,s,c=loop(i,n)
        gather=(1.-c)*.5
        return P(hip=(0.,-5.),lean=78.,head=(1.,-1.,-27.),
                 na=(4.+19*gather,6.-9*gather),fa=(5.+18*gather,8.-10*gather),nh='open',fh='open',
                 nf=(-35.+31*gather,-37.+15*gather,-160.+85*gather),
                 ff=(-30.+29*gather,-38.+15*gather,-160.+85*gather))
    @X.front_row
    def front(i,n):
        _,s,c=loop(i,n)
        return R.FP(hip=(0.,.4*s),la=(1.,25.5),ra=(1.,25.5),head=(0.,0.,1.1*c),
                    eyes='closed' if i==n-2 else 'soft' if a.stout else 'open',mouth='smile')
    @X.front_row
    def front_talk(i,n):
        _,s,c=loop(i,n)
        return R.FP(la=(1.,25.5),ra=(8.+4*c,13.-4*max(0,s)),rh='open',
                    mouth=('open','smile','big','flat')[i%4],head=(0.,0.,2*s))
    @lru_cache(maxsize=1)
    def stage_basis():
        return affection_basis(X)

    def point_in_frame(x, y, inward=True):
        # Both actors look inward. Positive x in the rig is forward.
        anchor, scale = stage_basis()
        dx = ((AFFECTION_SPACING-x if inward else x-AFFECTION_SPACING)
              if a.stout else x)
        return (anchor[0]+dx/scale, anchor[1]+y/scale)

    def rest_toward_partner():
        return P(view='profile',hip=(0.,-.55),lean=2.,na=(.7,26.),fa=(1.,26.),
                 nf=(-4.5,0.,0.),ff=(6.,0.,0.),mouth='smile',eyes='soft' if a.stout else 'open')

    @X.row
    def profile_idle(i,n):
        p=idle(i,n)
        p['view']='profile'
        return p

    def reach_hand(pose, x, y, amount, contact=True, inward=True, *,
                   near=True, turn=None, bend=None):
        # Fix the wrist from the common clasp point, then use the existing
        # two-link solver. The independent hand raster turns at that wrist.
        # The contact point sits inside the curled fingertips of both hands.
        q=dict(pose)
        target=point_in_frame(x,y,inward)
        if turn is None:
            turn=(173. if not inward else -7.) if a.stout else 7.
        arm, hand, tilt = ('na', 'nh', 'nht') if near else ('fa', 'fh', 'fht')
        if bend is not None:
            q[arm+'b'] = bend
        tip=turned((6.35*(.85 if a.stout else 1.),.25),turn)
        desired=(target[0]-tip[0],target[1]-tip[1])
        shoulder, _, wrist=X.arm_joints(q,near)
        reach=((desired[0]-shoulder[0])/X.U,(desired[1]-shoulder[1])/X.U)
        q[arm]=tuple((1-amount)*v+amount*w for v,w in zip(q[arm],reach))
        q[hand]='clasp' if contact and amount>.82 else 'open' if amount>.12 else 'soft'
        shoulder, elbow, wrist=X.arm_joints(q,near)
        current=math.degrees(math.atan2(wrist[1]-elbow[1],wrist[0]-elbow[0]))
        q[tilt]=amount*((turn-current+180.)%360.-180.)
        return q

    def held_pose(amount=1., x=AFFECTION_HAND_X, y=AFFECTION_HAND_Y, phase=0.):
        p=rest_toward_partner()
        p.update(hip=(.8*amount,.5*amount),lean=2.+9.*amount,
                 head=(.1,.3*amount,-3.*amount if a.stout else 3.*amount),
                 eyes='soft' if a.stout else 'open',mouth='smile')
        return reach_hand(p,x,y,amount)

    @X.row
    def affection_reach(i,n):
        return held_pose(ease(shot(i,n)))

    @X.row
    def affection_hold(i,n):
        ph,s,c=loop(i,n)
        # Only the shared point drifts: both grips still meet.
        p=held_pose(x=AFFECTION_HAND_X+.18*s,y=AFFECTION_HAND_Y+.20*(1.-c))
        if n*.48<i<n*.57:
            p['eyes']='happy'
        return p

    @X.row
    def affection_release(i,n):
        return held_pose(1.-ease(shot(i,n)))

    def kiss_pose(amount, closing):
        # Taller Theo bends his knees and leans down; Fred looks slightly up.
        # Solve the two muzzles
        # against the same contact point, not against each other's frame.
        # Keep the clasp throughout the lean, contact and withdrawal.
        p=rest_toward_partner()
        p.update(hip=(.8+(.5 if a.stout else .9)*amount,
                      .5+(12.5 if a.stout else .7)*amount),
                 lean=11.+(14. if a.stout else 9.)*amount,
                 head=(.1,.3,-3.+11.*amount if a.stout else 3.-10.*amount),
                 eyes='happy' if closing else 'soft' if a.stout else 'open',
                 mouth='kiss' if closing else 'smile')
        hx,hy,tilt=p['head']
        lean=p['lean']
        neck_off=turned(b.neck,lean)
        head_off=turned(b.head_up,lean*.5+tilt*.3)
        center=(X.cx+p['hip'][0]*X.U+neck_off[0]+head_off[0]+hx*X.U,
                X.ground-b.hip_up+p['hip'][1]*X.U+neck_off[1]+head_off[1]+hy*X.U)
        lip=turned(muzzle(),lean*.35+tilt)
        target=point_in_frame(AFFECTION_KISS_X,AFFECTION_KISS_Y)
        p['head']=(hx+amount*(target[0]-center[0]-lip[0])/X.U,
                   hy+amount*(target[1]-center[1]-lip[1])/X.U,tilt)
        return reach_hand(p,AFFECTION_HAND_X,AFFECTION_HAND_Y,1.)

    @X.row
    def affection_kiss(i,n):
        u=shot(i,n)
        # Approach, a deliberate pause in contact, and return to the clasp.
        amount=ease(u/.34) if u<.34 else 1. if u<.64 else 1.-ease((u-.64)/.36)
        return kiss_pose(amount,.25<u<.73)

    def walking_together(i,n,view):
        # Same-facing stroll, with Fred a little behind Theo. The joined
        # hands have one world-space target while the free arms and feet
        # retain their own natural gait. Mirror the entire formation when
        # walking the other way; do not reverse either actor independently.
        ph,s,c=loop(i,n)
        p=walk(i,n)
        p.update(view=view,eyes='soft' if a.stout else 'open')
        # Match each partner's stride in world units despite different
        # source body heights. The free hand and head retain distinct motion.
        _,sc=stage_basis()
        p['nf'],p['ff']=R.stride(ph,2.8/sc,1.5/sc)
        # Fred reaches from the far shoulder; Theo uses his near hand.
        # A low clasp and downward upper arms avoid the backwards,
        # shoulder-height restraint silhouette of the earlier pose.
        return reach_hand(p,12.1+.16*s,-19.5+.18*c,1.,inward=False,
                          near=a.stout,turn=145. if a.stout else 25.,
                          bend=-1. if a.stout else 1.)

    @X.row
    def affection_walk(i,n):
        # Face slightly toward the audience while moving horizontally.
        return walking_together(i,n,'three_quarter')

    @X.row
    def affection_walk_profile(i,n):
        # Retain the exact lateral V5 staging for scenes that need it.
        return walking_together(i,n,'profile')

    X.rows = [('idle',8,150),('walk',8,125 if a.stout else 105),('run',8,85),
              ('crouch',6,110),('jump',7,85),('fall',6,95),('land_hard',7,90),
              ('swim',8,110),('talk',8,115),('interact',8,105),('front',8,150),('front_talk',8,115),
              ('profile_idle',8,150),*AFFECTION_ROWS]
    X.additional_tween_rows = ('idle','walk','run','jump','fall','land_hard','swim','talk','interact','front','front_talk','profile_idle',
                               *(row for row,_,_ in AFFECTION_ROWS))
    X.sleeps()
    return X


def metadata(a,X):
    b=a.build
    face_x=X.cx+b.neck[0]+b.head_up[0]
    face_y=X.ground-b.hip_up+b.neck[1]+b.head_up[1]
    traits=['humanoid','amphibian','civilian','toad' if a.stout else 'frog']
    return {
        'actor':{'character_id':a.character_id or 'npc_'+a.name,
                 'display_name':a.display or a.name.capitalize()},
        'body':{'body_plan':'HumanoidBiped','body_kind':'Standard','mass_class':'Light',
                'traits':traits,'locomotion_hint':'Walk'},
        'capabilities':{'traversal':{'walk':True,'jump':True,'swim':True,'door_access':['public']},
                        'interactions':{'talk':True,'open_doors':['public']}},
        'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
        'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0,'face_guide':{
            'center':{'x':face_x,'y':face_y},'size':{'w':39. if a.stout else 34.,'h':31.},
            'source_size':{'w':X.frame[0],'h':X.frame[1]}}}},
        'tags':traits,'sockets':X.sockets(),
        'authoring_description': (
            'A blue poison dart frog civilian with dark skin markings, dark eyes, rounded digit pads, and a brick-red jacket.'
            if a.dart_frog else
            'A broad, cane-toad-inspired brown toad with pronounced parotoid glands, textured skin, golden wool jacket, plum waistcoat, and articulated hands and feet.'),
        'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
            'default':'idle','locomotion.walk':'walk','locomotion.run':'run','traversal.jump':'jump',
            'traversal.fall':'fall','locomotion.swim':'swim','combat.hurt':'hit','combat.death':'death',
            'action.melee.primary':'attack_side','interaction.talk':'talk','interaction.use':'interact'}.items()},
    }
