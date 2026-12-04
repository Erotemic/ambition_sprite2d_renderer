"""Reusable source-local part painters for books, rolls and cut wood.

Each component is painted directly into its logical frame, with its own
placement transform. No raster rotation, background shadow or fracture cut
is baked into the constituent pieces.
"""
from math import cos, radians, sin, tau
from random import Random

from ...authoring.common_draw import Canvas
from ._scenery_surface_art import cubic, curve, fold, tint

INK = '#40312a'


def part(size, origin, angle, painter, *args, **kwargs):
    a = radians(angle)
    ca, sa = cos(a), sin(a)
    ox, oy = origin
    c = Canvas(size, super_scale=4, transform=lambda p: (
        ox + p[0]*ca-p[1]*sa, oy+p[0]*sa+p[1]*ca))
    painter(c, *args, **kwargs)
    return c.finish()


def line(c, pts, color, width=.85):
    c.line(curve(pts), color, width)


def leather(c, pts, base, *, edge=INK, width=1.0):
    c.poly(pts, base, edge, width)


def light(base, amount=.35):
    return tint(base, '#f4dfb5', amount)


def dark(base, amount=.35):
    return tint(base, '#382c29', amount)


def book(c, length, thickness, color, seed, *, gilt=False, clasp=False, spine=False):
    """Closed volume, long fore-edge facing viewer, spine at left."""
    L, H = length/2, thickness/2
    rng = Random(seed)
    shadow, pale = dark(color,.42), light(color,.32)
    # Rounded spine and deliberately overhanging leather boards.
    upper = cubic((-L+3,-H),(-L-1,-H),(-L-1,-H*.65),(-L-1,-H*.2))
    lower = cubic((-L-1,-H*.2),(-L-1,H*.72),(-L,H),(-L+4,H))
    hull=upper+lower[1:]+[(L-2,H),(L+1,H-1.2),(L+1,-H+1),(L-2,-H)]
    c.poly(hull,shadow,INK,1.05)
    if spine:
        # Spine-facing volumes use the same thickness and footprint, but the
        # bound leather is the visible surface. Raised bands are the sewn ribs.
        face=cubic((-L+3,-H+1),(-L*.5,-H-.8),(L*.5,-H-.4),(L-2,-H+1.1))
        lower_face=cubic((L-2,H-1.2),(L*.5,H+1),(-L*.5,H+.6),(-L+3,H-1))
        c.poly(face+lower_face,color,INK,.8)
        c.poly(cubic((-L+3,-H*.68),(-L*.35,-H*.9),(L*.35,-H*.8),(L-2,-H*.61))+
               cubic((L-2,-H*.26),(L*.35,-H*.5),(-L*.35,-H*.55),(-L+3,-H*.21)),pale,None)
        c.poly(cubic((-L+3,H*.38),(-L*.4,H*.54),(L*.4,H*.5),(L-2,H*.36))+lower_face,shadow,None)
        for x in (-L*.78,-L*.43,L*.43,L*.78):
            rib=cubic((x-1.4,-H+1),(x-2,-H*.32),(x-1.8,H*.42),(x-1.4,H-1))
            rib+=cubic((x+1.3,H-1),(x+.8,H*.45),(x+.9,-H*.35),(x+1.3,-H+1))
            c.poly(rib,dark(color,.14),shadow,.65)
            c.line([(x-.6,-H+1.5),(x-1,-H*.13),(x-.65,H-1.9)],pale,.65)
        # Worn title panel and simple stamped ornament, no tiny faux text.
        if gilt:
            c.box((0,0),L*.27,H*.54,dark(color,.31),'#c2a36a',.7,r=.6)
            c.line([(-L*.17,-.2),(L*.17,-.2)],'#c9ab70',.8)
            c.line([(-L*.09,1.7),(L*.09,1.7)],'#bd9c60',.6)
        else:
            c.line([(-L*.29,-H*.55),(L*.29,-H*.55)],pale,.8)
            c.line([(-L*.26,H*.53),(L*.26,H*.53)],shadow,.75)
        c.line([(-L+4,-H+1),(L-3,-H+1)],pale,.55)
        return
    # Fore-edge, gently rounded where the sheets meet the spine.
    pg='#d8c4a0'; pgdark='#a68d6c'
    p0=(-L+5,-H+2.4); p1=(L-1,-H+2.7); p2=(L-1,H-2.2);p3=(-L+5,H-2.4)
    c.poly([p0,p1,p2,p3]+cubic(p3,(-L+1,H-2),(-L+1,-H+2),p0)[1:],pg,pgdark,.65)
    c.poly([(-L+6,H-4.3),(L-1,H-4.6),p2,p3], '#b5a080',None)
    for i in range(max(2,round(thickness/3.5))):
        y=-H+3.6+i*(max(1,thickness-7)/max(1,round(thickness/3.5)-1))
        line(c,[(-L+6+rng.uniform(0,3),y),(-L*.18,y+rng.uniform(-.5,.5)),(L*.45,y+.12),(L-2,y-.22)],'#a68f6f',.52)
    # Leather spine turn-in and rounded shoulders.
    c.poly([(-L+3,-H+1.1),(-L+7,-H+1.5),(-L+6,H-1.4),(-L+3,H-1),(-L-.2,H*.42),(-L-.4,-H*.35)],color,None)
    line(c,[(-L+2,-H+2),(-L+1,-H*.1),(-L+2,H-2)],pale,.9)
    # Very shallow visible upper board, not a deep isometric box.
    top=[(-L+3,-H-2.2),(L-3,-H-2.8),(L+1,-H+.1),(L-1,-H+2.3),(-L+4,-H+2.1)]
    c.poly(top,color,INK,.9)
    c.line([(-L+5,-H-1.1),(L-4,-H-1.7)],pale,.75)
    c.poly([(-L+4,H-2),(L-1,H-2.1),(L+1,H-.5),(L-2,H+1.0),(-L+4,H+1.1)],color,INK,.8)
    c.line([(-L+6,H-.8),(L-3,H-.9)],pale,.65)
    # Small protective corners and binding bands follow the leather.
    for x in (-L+4,L-4):
        c.line([(x,-H-1.3),(x+1.8,-H+.1)], '#d1aa65' if gilt else pale,.9)
        c.line([(x,H-.6),(x+1,H+.2)], '#ad854b' if gilt else pale,.72)
    if clasp:
        x=L*.65
        c.poly([(x-1.4,-H+1),(x+3,-H+1),(x+2.9,H*.32),(x-.7,H*.4)],'#674a35',INK,.6)
        c.box((x+.8,H*.1),1.8,1.3,'#c3a26a','#62482e',.55,r=.5)
    if gilt:
        c.line([(-L+4,-H*.65),(-L+4,H*.65)],'#c6a26a',.65)
    if seed%3==0:
        x=rng.uniform(-L*.1,L*.35)
        c.poly([(x,-H+2.5),(x+2,-H+2.4),(x+2.3,H+2.3),(x+.9,H+1.4),(x-.1,H+2.4)],'#9c5146',None)


def open_book(c, width, height, color='#6c483c'):
    L,H=width/2,height/2
    # Uneven leaves arch from the gutter towards the outer edges.
    cover=[(-L,-H*.32),(-L*.94,-H*.89),(-L*.48,-H*.80),(0,-H*.33),(L*.48,-H*.83),(L*.94,-H*.95),(L,-H*.35),(L,H*.60),(L*.46,H*.48),(0,H),(-L*.49,H*.48),(-L,H*.61)]
    c.poly(cover,color,INK,1.1)
    for s in (-1,1):
        def flip(pts): return [(s*x,y) for x,y in pts]
        outer=flip([(0,-H*.35),(L*.39,-H*.95),(L*.89,-H*.99),(L*.92,H*.42),(L*.42,H*.40),(0,H*.82)])
        c.poly(outer,'#aa9677',INK,.65)
        for t in (.12,.25):
            c.line(flip(cubic((1,H*(.78-t)),(L*.3,H*(.32-t)),(L*.7,H*(.31-t)),(L*.91,H*(.37-t)))), '#d1ba91',.6)
        top=cubic((0,-H*.45),(L*.23,-H*1.15),(L*.73,-H*1.10),(L*.88,-H*.99))
        bottom=cubic((L*.91,H*.27),(L*.62,H*.08),(L*.22,H*.32),(0,H*.71))
        c.poly(flip(top+bottom),'#f0dfba' if s<0 else '#dfcba4','#887050',.75)
        c.poly(flip([(0,-H*.43),(L*.14,-H*.67),(L*.12,H*.49),(0,H*.7)]),'#bba282',None)
        for i in range(5):
            y=-H*.64+i*H*.26
            c.line(flip(cubic((L*.18,y+H*.18),(L*.40,y-H*.12),(L*.65,y-H*.14),(L*(.79 if i!=4 else .62),y-H*.04))), '#9e886b',.66)
        # Red illuminated rubric / page marker.
        if s<0:
            c.box((-L*.29,-H*.53),1.5,1.8,'#a65742',None,r=.3)
    c.line([(0,-H*.43),(0,H*.72)],'#76593f',.9)
    c.line([(1,-H*.39),(1,H*.66)],'#fff0cf',.6)


def strap(c, x, r, color='#6b4833', *, buckle=True):
    """Leather strap curves over a soft roll, around its lower lip."""
    pts=cubic((x-1.9,-r*.99),(x-3,-r*.3),(x-2.4,r*.6),(x-1.4,r*.95))
    q=cubic((x+2.2,r*.94),(x+1,r*.2),(x+2,-r*.5),(x+1.7,-r*.99))
    c.poly(pts+q,color,INK,.8)
    line(c,[(x-.9,-r*.85),(x-1.3,-r*.23),(x-.7,r*.79)],light(color,.28),.62)
    if buckle:
        c.box((x+.1,r*.12),2.6,2.2,'#ad9566','#4f4337',.75,r=.8)
        c.box((x+.1,r*.12),1.2,1.0,color,None,r=.2)
        c.line([(x-1.5,r*.12),(x+1.4,r*.12)],'#d7bd80',.65)


def roll(c, length, radius, base, seed, *, cloth=False, quilt=False, mat=False, tied=True):
    """One rolled sheet or textile, with continuous wall and open spiral end."""
    L,r=length/2,radius
    edge=dark(base,.7); shade=dark(base,.33); hi=light(base,.46)
    endx=L-r*.28; ex=r*(.64 if cloth else .56)
    # Wide curved surface with a slight compression at the bindings.
    left=-L+ex*.55
    # Textile compresses at each strap rather than preserving a hard cylinder.
    # The same envelope drives highlight and edge; the leather sits in its dents.
    bindings=(-L*.51,L*.34) if cloth and tied else ()
    def extent(x):
        t=(x-left)/max(.01,endx-left)
        base_r=r*(.87+.13*t+.07*sin(t*3.14159))
        if cloth:
            for x0 in bindings:
                base_r-=r*.115*max(0.,1-abs(x-x0)/4.5)**2
            base_r+=r*.025*sin(t*17+seed)
        return base_r
    xs=[left+(endx-left)*i/70 for i in range(71)]
    top=[(x,-extent(x)) for x in xs]
    bottom=[(x,extent(x)*(.94+.06*(x-left)/(endx-left))) for x in reversed(xs)]
    top[-1]=(endx,-r); bottom[0]=(endx,r)
    back=cubic((left,r*.83),(-L-1,r*.52),(-L-1,-r*.57),(left,-r*.84))
    hull=top+[(endx,r)]+bottom[1:]+back[1:]
    c.poly(hull,base,edge,1.0)
    c.poly([(x,-extent(x)*.77) for x in xs]+[(x,-extent(x)*.28) for x in reversed(xs)],hi,None)
    c.poly([(x,extent(x)*.42) for x in xs]+bottom,shade,None)
    # The loose outer wrap follows the same axial surface.
    c.line([(x,-extent(x)*.65+.18*sin(x*.15)) for x in xs[2:]],edge,.65)
    c.line([(x,-extent(x)*.53+.18*sin(x*.15)) for x in xs[2:]],hi,.62)
    rng=Random(seed)
    if cloth:
        # Strain folds and sparse stitching, not rigid cylinder stripes.
        for x in (-L*.61,L*.27):
            fold(c,(x-7,-r*.79),(x-4,-r*.35),(x+4,-r*.16),(x+6,r*.28),1.7,shade,hi)
            fold(c,(x+5,r*.76),(x+2,r*.42),(x-3,r*.24),(x-5,-r*.03),1.2,shade,hi)
        if quilt:
            for x in range(int(-L+5),int(endx-3),8):
                for y in (-r*.5,r*.05,r*.55):
                    c.line([(x,y),(x+3,y+r*.22),(x+6,y)],dark(base,.18),.65)
                    c.line([(x+.5,y-.8),(x+3,y+r*.22-.65),(x+5.5,y-.8)],light(base,.20),.48)
        elif mat:
            for x in range(int(-L+5),int(endx-2),3):
                line(c,[(x,-r*.77),(x+.5,-r*.18),(x,r*.55)],dark(base,.16),.60)
        else:
            for x in range(int(-L+5),int(endx-2),4):
                c.line([(x,r*.63),(x+1.8,r*.60)],light(base,.24),.55)
    else:
        for _ in range(8):
            x=rng.uniform(left+3,endx-3); y=rng.uniform(-r*.3,r*.32)
            c.line([(x,y),(x+rng.uniform(1,4),y+.15)],dark(base,.15),.48)
    # Face of the roll: one actual continuous spiral, rather than pasted discs.
    face=[(endx+ex*cos(i*tau/52)*(1+.035*sin(i*tau/13)),r*sin(i*tau/52)*(1+.04*cos(i*tau/17))) for i in range(52)]
    c.poly(face,light(base,.22),edge,.95)
    c.oval((endx+ex*.06,.2),ex*.85,r*.86,light(base,.37),None)
    spiral=[]
    for i in range(140):
        t=i/139; a= -tau*.16+t*tau*(2.25 if cloth else 2.0); rad=.94*(1-t)+.07*t
        spiral.append((endx+ex*cos(a)*rad,r*sin(a)*rad))
    c.line(spiral,edge,1.05 if cloth else .8)
    c.line([(x-.4,y-.55) for x,y in spiral],hi,.52)
    if tied:
        if cloth:
            for x in bindings: strap(c,x,extent(x),'#805d40')
        else:
            x=-L*.16
            for dx in (-1.4,1.3):
                line(c,[(x+dx,-r*.96),(x+dx-.4,-r*.25),(x+dx+.2,r*.8)],'#9c6744',1.15)
                line(c,[(x+dx-.35,-r*.85),(x+dx-.7,-r*.2),(x+dx-.15,r*.65)],'#e2b47c',.55)
            c.oval((x,r*.07),2.5,1.5,'#ab764c','#60432f',.7,angle=-30)
            c.line(cubic((x,r*.25),(x-4,r*.37),(x-6,r*.60),(x-7,r*.72)),'#9b6443',1.2)
            c.line(cubic((x+1,r*.2),(x+4,r*.4),(x+3,r*.74),(x+6,r*.91)),'#9b6443',1.2)


def paper(c, width, height, seed, *, seal=False, map_sheet=False):
    L,H=width/2,height/2; rng=Random(seed)
    pg='#e5d2ab'; sh='#b29a76'
    pts=[(-L,-H+2),(-L*.54,-H+.2),(L*.03,-H+1.1),(L*.68,-H),(L,-H+2),(L-.6,H*.58),(L*.72,H),(L*.13,H-.6),(-L*.44,H),(-L+1,H-1)]
    c.poly(pts,pg,'#786148',.85)
    c.poly([(-L,-H+2),(-L*.54,-H+.2),(L*.03,-H+1.1),(L*.68,-H),(L,-H+2),(L*.61,-H+4),(-L*.45,-H+4)],'#f0dfbb',None)
    # A curled up corner with a visible reverse face.
    c.poly([(L*.72,H),(L-.6,H*.58),(L*.56,H*.42)],sh,'#a18764',.65)
    c.line([(L*.56,H*.42),(L*.72,H)],'#f6e4bc',.65)
    if map_sheet:
        c.line([(-L*.72,-H*.32),(-L*.45,-H*.53),(-L*.18,-H*.30),(L*.05,-H*.48),(L*.28,-H*.15),(L*.65,-H*.32)],'#8b9575',1.1)
        line(c,[(-L*.58,H*.48),(-L*.22,H*.03),(L*.12,H*.32),(L*.49,-H*.07)],'#9a6b51',.85)
        c.disk((L*.42,-H*.43),1.4,'#a65b42',None)
    else:
        for j in range(5):
            y=-H*.52+j*H*.28
            c.line([(-L*.77,y),(-L*.18,y-.1),(L*rng.uniform(.22,.77),y+.05)],'#9f8869',.65)
    if seal:
        x,y=L*.52,H*.21
        c.disk((x,y),3.2,'#934d43','#66382d',.8)
        c.disk((x-.2,y-.2),1.8,'#b26850',None)
        c.line([(x-1,y),(x,y-1),(x+1,y)],'#d18d6c',.65)
