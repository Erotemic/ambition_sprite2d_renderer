"""Two dressed, bipedal amphibians with shared anatomical and motion art.

These are original storybook-inspired residents, not wild quadrupedal frogs.
All local anatomy is authored in the existing planar Person rig.  Skin, eye
lids, hands, bare webbed feet, clothing cut and body proportions are separate
from the joint solver.  Front-facing pieces are painted independently.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from . import _person_rig as R
from ._ai_era_kit import WHITE, RGBA, bezier, mix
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


def color(r, g, b):
    return (r, g, b, 255)


FROG = Amphibian(
    'civilian_frog', Build(hip_up=48.5, thigh=23.5, shin=23., neck=(1., -30.),
                  upper=17., fore=17., near_shoulder=(-7., -25.5),
                  far_shoulder=(7., -25.5), near_hip=(-4., 0.), far_hip=(4., 0.),
                  ankle_up=4., head_up=(2., -7.), height=104., half_width=(14., 19.)),
    color(119, 151, 79), color(64, 99, 54), color(169, 188, 104), color(202, 211, 151),
    color(61, 113, 107), color(39, 76, 75), color(108, 150, 135),
    color(232, 221, 183), color(172, 144, 96), color(116, 93, 61),
    character_id='npc_frog_fred', display='Fredrick Frog')

TOAD = Amphibian(
    'civilian_toad', Build(hip_up=36.5, thigh=17.5, shin=17., neck=(0., -29.),
                  upper=14., fore=13., near_shoulder=(-10., -24.),
                  far_shoulder=(10., -24.), near_hip=(-5., 0.), far_hip=(5., 0.),
                  ankle_up=4., head_up=(1., -7.), height=92., half_width=(21., 23.)),
    color(157, 121, 77), color(103, 74, 49), color(194, 158, 107), color(219, 188, 133),
    color(164, 120, 69), color(99, 73, 47), color(194, 156, 103),
    color(119, 70, 57), color(81, 103, 81), color(49, 67, 52), True,
    character_id='npc_toad_theo', display='Theodore Toad')

INK = color(48, 45, 32)
CREAM = color(245, 230, 182)
BUTTON = color(93, 72, 45)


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

    def contour(start, segments):
        pts = [start]
        for c1, c2, end in segments:
            pts.extend(bezier(pts[-1], c1, c2, end, steps=12)[1:])
        return pts

    # The toad has a wider, heavier jaw and lower, flatter eye brows.
    def head_profile(front):
        if front:
            w = 20. if a.stout else 16.
            y = 12.5 if a.stout else 10.5
            return contour((-w+3, -7), [((-w-3,-3),(-w-2,5),(-w+1,8)),
                ((-w+4,y),(-6,y+1),(0,y+1)),((6,y+1),(w-4,y),(w-1,8)),
                ((w+2,5),(w+3,-3),(w-3,-7)),((w-6,-10),(-w+6,-10),(-w+3,-7))])
        w = 19.5 if a.stout else 16.5
        back = -17. if a.stout else -13.5
        low = 13. if a.stout else 10.5
        return contour((back+3,-9), [((back-4,-6),(back-4,5),(back+1,8)),
            ((back+6,low),(4,low+1),(w-3,7.8)),((w+2,6),(w+4,1),(w+1,-3)),
            ((w-2,-8),(10,-8),(6,-9)),((0,-11),(back+7,-11),(back+3,-9))])

    def eye_centres(front):
        if front:
            w = 11.8 if a.stout else 10.0
            return [(-w,-10.0,6.3,6.4),(w,-10.0,6.3,6.4)]
        return [(12.2,-10.6,4.8,5.7),(-5.5,-10.4,7.3 if a.stout else 6.7,6.8)]

    def head(front):
        profile = head_profile(front)
        eyes = eye_centres(front)
        def shape(d):
            poly(d, profile, WHITE)
            for x,y,rx,ry in eyes:
                oval(d,x,y,rx+1.5,ry+1.8,WHITE)
        def detail(d):
            # The pale gular skin curves under the mouth, not across the eyes.
            if front:
                w = 19 if a.stout else 15
                chin = contour((-w,4), [((-10,7),(-5,7),(0,7)),
                    ((5,7),(10,7),(w,4)),((w,13),(-w,18),(-w,4))])
            else:
                w = 20 if a.stout else 17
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
                    oval(d,x,y,4.7,6.,a.light)
                    line(d,[(x-2.2,y-3.2),(x-3,y+.6),(x-1.8,y+3.4)],a.shadow,.65)
                spots = [(-10,-4,1.5),(-13,3,1.1),(-4,2,1.25),(1,-5,1.2),
                         (6,-3,1.4),(13,1,1.),(2,5,.85),(-9,6,.8)]
                for x,y,r in spots:
                    oval(d,x,y,r,r*.78,a.shadow)
                    oval(d,x-.25,y-.4,r*.55,r*.4,a.light)
            else:
                # Sparse smooth frog markings, rather than raised bumps.
                for x,y,rx,ry in [(-9,-2,1.9,.9),(-5,1.3,1.2,.7),(3,-5.3,1.7,.7)]:
                    oval(d,x,y,rx,ry,a.shadow)
            # Two nostrils on the flattened muzzle, with perspective in 3/4.
            for x,y in ([(-3,-1),(3,-1)] if front else [(9,-2.6),(16,-2.1)]):
                oval(d,x,y,.9,.55,INK)
        return K.solid((a.name,'head',front), shape, a.skin, detail,
                       outline=1.15,rim=.22,shade=.25,shade_colour=a.shadow)

    def eyes(mode, front, brows=0.):
        # Keep expressive eyes in their own reusable layer; a horizontal pupil
        # and a fleshy upper lid preserve an amphibian rather than human face.
        mood = -1 if brows < -.4 else 1 if brows > .4 else 0
        def paint(d):
            for x,y,rx,ry in eye_centres(front):
                closed = mode in ('closed','wince','happy')
                if closed:
                    curve = bezier((x-rx*.8,y+1),(x-rx*.4,y+3 if mode=='happy' else y-2),
                                   (x+rx*.4,y+3 if mode=='happy' else y-2),(x+rx*.8,y+1))
                    line(d,curve,INK,1.1)
                    continue
                oval(d,x,y,rx,ry,CREAM,INK,.85)
                px = x + (0. if front else 1.1)
                py = y + (-.9 if mode=='up' else .45)
                ir = color(173,126,51) if a.stout else color(183,158,61)
                oval(d,px,py,rx*.69,ry*.72,ir)
                oval(d,px,py+.15,rx*.61,ry*.26,INK)
                oval(d,px-rx*.23,py-.8,.8,.55,WHITE)
                # Upper eyelid on the toad sits lower, producing its calm look.
                lid = (1.2 if a.stout else -3.8) + (-1.3 if mode=='wide' else 0.)
                lid -= mood*.7
                # Endpoints sit on the ellipse at the lid height. A raised
                # lid on the frog exposes substantially more of the iris.
                span = rx*math.sqrt(max(.05,1.-(lid/ry)**2))
                lpt,rpt=(x-span,y+lid),(x+span,y+lid)
                cap = contour(lpt, [((x-rx,y-ry),(x+rx,y-ry),rpt),
                    ((x+span*.5,y+lid-.55),(x-span*.5,y+lid-.55),lpt)])
                poly(d,cap,a.skin)
                line(d,bezier(lpt,(x-span*.5,y+lid-.55),(x+span*.5,y+lid-.55),rpt),INK,.75)
        return K.piece((a.name,'eyes',mode,front,mood),paint)

    def mouth(mode,front):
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
        return [(head(front),'head'), (eyes(str(p['eyes']),front,float(p.get('brows',0.))),'eyes'),
                (mouth(str(p['mouth']),front),'mouth')]

    X.head_layers = head_layers
    X.front_head_layers = lambda p: head_layers(p,True)
    X.neck = R.make_neck(K,a.shadow,9. if a.stout else 6.)

    # Cut the jackets from different patterns, not merely a swapped palette.
    top = b.neck[1] - 1.
    width = 17.5 if a.stout else 11.5
    hem = 6.5 if a.stout else 9.0
    def torso(front=False,hb=0,hf=0):
        shift = 0. if front else 3.5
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
            # Brown horn buttons and stitched pockets, with a subtle weave on
            # the toad's coat.  Pocket placement follows the view.
            for y in (-10.,-3.,3.):
                oval(d,c+1,y,.95,.95,BUTTON)
                oval(d,c+.8,y-.2,.24,.24,CREAM)
            for s in ((-1,1) if front else (-1,)):
                x=c+s*(width*.67)
                line(d,[(x-3.,-5),(x+3.,-4.5)],a.coat_dark,1.15)
                line(d,[(x-3.,-3.8),(x+3.,-3.3)],a.coat_light,.65)
            if a.stout:
                for x,y in [(-12,-15),(-14,-9),(-11,1),(12,-11),(13,-4),(10,2)]:
                    line(d,[(x-1,y-1),(x+1,y+1)],a.coat_dark,.42)
            line(d,[(-back_w+1,hem-.8),(-7,hem-.4)],a.coat_dark,.6)
        return K.solid((a.name,'coat',front,hb,hf),shape,a.coat,detail,
                       outline=1.15,rim=.18,shade=.23,shade_colour=a.coat_dark)

    X.torso = lambda hb,hf: torso(False,hb,hf)
    X.front_torso = lambda: torso(True)
    X.front_span = (width*.82,7.2 if a.stout else 4.9)
    X.upper_arm = lambda near: [(0.,1.,6.4 if a.stout else 4.7,5.4 if a.stout else 3.9,
                                  a.coat if near else a.coat_dark)]
    X.forearm = lambda near: [(0.,.86,5.4 if a.stout else 3.9,4.7 if a.stout else 3.5,
                                a.coat if near else a.coat_dark),(.85,1.,4.7 if a.stout else 3.5,
                                4.7 if a.stout else 3.5,a.coat_light if near else a.coat)]
    X.thigh = lambda near: [(0.,1.,7.5 if a.stout else 5.2,5.8 if a.stout else 4.3,
                             a.trousers if near else a.trousers_dark)]
    X.shin = lambda near: [(0.,.55,5.8 if a.stout else 4.3,4.6 if a.stout else 3.4,
                            a.trousers if near else a.trousers_dark),(.55,1.,3.4 if a.stout else 2.6,
                            2.9 if a.stout else 2.1,a.skin if near else a.shadow)]
    X.articulated_arms = True

    def hand(mode,near):
        # Four long, round-ended fingers; the amphibian thumb is opposed to
        # the other three.  Toad digits are shorter and thicker.
        k=.85 if a.stout else 1.
        fingers = [(-3.,7.2),(-.8,9.3),(1.6,8.6),(3.3,6.5)]
        def shape(d):
            oval(d,2.5,0,3.9*k,3.4,WHITE)
            if mode in ('open','flat','point'):
                for j,(y,x) in enumerate(fingers):
                    if mode=='point' and j!=1: x=5.4
                    dy=y*(1.18 if mode=='open' else .82)
                    K.stroke(d,[K.at(3.,y*.57),K.at(x*k,dy)],WHITE,1.85 if a.stout else 1.55)
                    oval(d,x*k,dy,1.15,1.02,WHITE)
            elif mode=='soft':
                for y,x in fingers[1:]:
                    K.stroke(d,[K.at(3.,y*.5),K.at(x*k*.72,y*.8)],WHITE,1.9)
            else:
                oval(d,4.3*k,0,3.1*k,3.2,WHITE)
        def detail(d):
            if mode=='fist': line(d,[(3.,-2),(4.7,0),(3.,2)],a.shadow,.7)
            elif mode in ('open','flat','point'):
                line(d,[(3.4,-.8),(4.8,0),(3.4,.8)],a.shadow,.55)
        return K.solid((a.name,'hand',mode,near),shape,a.skin if near else a.shadow,detail,
                       outline=.85,rim=.18,shade=.2,shade_colour=a.shadow)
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
                    oval(d,x*.88,2.5,1.55,1.35,WHITE)
            else:
                oval(d,0,0.5,3.8,3.5,WHITE)
                poly(d,[(-2,-.8),(3,-2.5),(length-1,-.2),(length,2.6),(-2,4.)],WHITE)
                for x,y in ((length-2,-.5),(length,1.5),(length-2,3.0)):
                    oval(d,x,y,1.65,1.05,WHITE)
        def detail(d):
            if front:
                for x in (-3.8,-1.2,1.2,3.8):
                    line(d,[(x*.5,.2),(x,3.)],a.shadow,.55)
            else:
                line(d,[(3.,1.5),(length-2,0.1)],a.shadow,.65)
                line(d,[(4.2,2.5),(length-1,1.6)],a.shadow,.6)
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
        return P(hip=(0.,.45*s),lean=3. if a.stout else 1.,
                 na=(-2.0,25.5),fa=(2.,25.5),nf=(-5.,0.,0.),ff=(7.,0.,0.),
                 head=(0.,0.,1.4*c),eyes='closed' if i==n-2 else 'open',
                 mouth='flat' if a.stout else 'smile')
    @X.row
    def walk(i,n):
        ph,s,c=loop(i,n)
        nf,ff=R.stride(ph,7.3 if a.stout else 9.0,3.8 if a.stout else 5.0)
        return P(hip=(0.,.65*math.cos(2*ph)),lean=4.,head=(0.,0.,-2*s),
                 na=(-2.-6*c,24.5),fa=(3.+6*c,24.5),nf=nf,ff=ff,
                 mouth='flat' if a.stout else 'smile')
    @X.row
    def talk(i,n):
        _,s,c=loop(i,n)
        return P(hip=(0.,.45*s),head=(0.,0.,2.5*s),
                 na=(10.+4*c,13.-4*max(0,s)),nh='open',fa=(2.,23.),
                 mouth=('open','smile','big','flat')[i%4],brows=.7 if s>.2 else 0.)
    @X.row
    def jump(i,n):
        prep=P(hip=(0.,14.),lean=21.,na=(-8.,19.),fa=(-6.,20.),nf=(-5.,0.,0.),ff=(7.,0.,0.),eyes='wince')
        extend=P(hip=(0.,-1.),lean=14.,na=(15.,-5.),fa=(12.,-8.),nh='open',fh='open',
                 nf=(-6.,0.,24.),ff=(5.,-1.,12.),mouth='open')
        tuck=P(hip=(0.,-1.),lean=7.,na=(14.,7.),fa=(11.,5.),nh='open',fh='open',
               nf=(3.,-15.,-8.),ff=(8.,-12.,0.))
        return X.keys(shot(i,n),[(0.,prep),(.42,extend),(.72,tuck),(1.,tuck)])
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
                    eyes='closed' if i==n-2 else 'open',mouth='flat' if a.stout else 'smile')
    @X.front_row
    def front_talk(i,n):
        _,s,c=loop(i,n)
        return R.FP(la=(1.,25.5),ra=(8.+4*c,13.-4*max(0,s)),rh='open',
                    mouth=('open','smile','big','flat')[i%4],head=(0.,0.,2*s))
    X.rows = [('idle',8,150),('walk',8,125 if a.stout else 105),('run',8,85),
              ('crouch',6,110),('jump',7,85),('fall',6,95),('land_hard',7,90),
              ('swim',8,110),('talk',8,115),('interact',8,105),('front',8,150),('front_talk',8,115)]
    X.additional_tween_rows = ('idle','walk','run','jump','swim','talk','front','front_talk')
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
        'authoring_description':'A dressed amphibian civilian with original storybook-inspired proportions, expressive lids, and webbed feet.',
        'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
            'default':'idle','locomotion.walk':'walk','locomotion.run':'run','traversal.jump':'jump',
            'traversal.fall':'fall','locomotion.swim':'swim','combat.hurt':'hit','combat.death':'death',
            'action.melee.primary':'attack_side','interaction.talk':'talk','interaction.use':'interact'}.items()},
    }
