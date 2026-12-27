"""Avecicicic: deliberately crude blue Magic Dimension grotesque.

The original speedster pose rig, timings, figure-eight path, and limb solver
are retained. Only the art is swapped. No spines, white gloves or red shoes.

The drawing is crude; the pen is the cast's (`authoring.toon_pen`): one bold
contour, flat colours and one hard shade. A game unit is about 7.7 of the
units here, so the contour of 6.8 is 0.9 of a game unit: 1.8% of his height.
"""
import math
from itertools import count

from ...authoring.toon_pen import Toon, blend

INK, COOL, WARM = (20, 16, 34), (34, 26, 84), (255, 246, 222)
#: The contour, the contour of a thing inside the figure, and a mark.
LINE, INNER, MARK = 6.8, 5.6, 4.8
#: A limb's colour, without its contour.
LIMB = 17.0
_ids = count()


def rgb(value):
    return value if isinstance(value, tuple) else tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def is_super(s):
    # The powered silhouette and palette are independent of aura effects.
    return s.name == 'charged_avecicicic'


def far(s):
    """The colour of what is behind the body."""
    return blend(rgb(s.body), rgb(s.crease), .62)


def shape(d, fill, ink=LINE, shade=0, lit=0):
    # Each shape has its own clip. Its name must differ in the whole piece.
    pen = Toon(INK, COOL, WARM, f'a{next(_ids)}_')
    pen.shape(d, rgb(fill), ink, shade, lit)
    return ''.join(pen.out)


def fill(d, colour):
    pen = Toon(INK, COOL, WARM)
    pen.fill(d, rgb(colour))
    return ''.join(pen.out)


def line(d, colour=INK, width=MARK):
    pen = Toon(INK, COOL, WARM)
    pen.line(d, width, rgb(colour))
    return ''.join(pen.out)


def ring(x, y, rx, ry):
    return f'M {x - rx},{y} A {rx},{ry} 0 1 1 {x + rx},{y} A {rx},{ry} 0 1 1 {x - rx},{y} Z'


def ear_far(s):
    # Two broad, flexible ears, not a fan of pointed spines. The far ear
    # trails high behind the head.
    if is_super(s):
        # Same two ears, lifted a little higher and tapered at the tips.
        return shape('M 239,92 C 225,65 211,24 180,4 Q 163,-3 161,17 C 158,53 183,98 222,112 Z', far(s))
    return shape('M 239,92 C 224,58 181,30 128,35 Q 106,38 109,53 C 118,80 174,104 222,112 Z', far(s))


def ear_near(s):
    if is_super(s):
        return (shape('M 214,116 C 189,85 158,51 119,40 Q 99,35 96,53 C 96,81 145,130 187,144 Q 207,148 223,139 Z', s.body, shade=(-5, 7))
                +fill('M 204,126 C 176,97 144,70 118,57 Q 136,92 181,126 Z', s.crease))
    return (shape('M 214,116 C 188,97 135,90 86,110 Q 64,119 70,134 C 78,154 126,162 163,154 Q 193,148 223,139 Z', s.body, shade=(0, 8))
            +fill('M 202,126 C 166,113 124,115 96,127 Q 130,139 165,134 Z', s.crease))


def tail(s):
    # One rubbery, forkless tail, hanging from the hip rather than the head.
    return shape('M 205,280 C 162,286 137,264 108,259 Q 70,252 63,279 Q 59,302 82,311 Q 101,314 107,299 Q 92,300 91,289 Q 93,281 109,289 C 145,311 169,322 208,309 Z', far(s))


def head(s):
    # Asymmetric potato-shaped face with a blunt nose bump.
    return (shape('M 223,180 L 222,150 L 256,148 L 257,180 Z', s.body, shade=(0, 0))
            +shape('M 198,104 C 199,79 226,66 255,69 Q 295,66 308,92 C 318,107 309,126 320,137 Q 335,155 309,168 C 287,182 250,176 226,167 Q 196,154 198,104 Z', s.body, shade=(8, 9), lit=(5, 5))
            +fill(ring(305, 133, 5.5, 4), INK))


def eyes(s, kind):
    out=[]
    for i,(x,y,rx,ry) in enumerate([(227,107,22,21),(279,107,26,16)]):
        if kind=='closed':
            out.append(line(f'M {x-rx*.7},{y-5} Q {x},{y+8} {x+rx*.7},{y-5}', INK, 8))
            continue
        if kind=='dead':
            out.append(line(f'M {x-10},{y-9} L {x+10},{y+9} M {x+10},{y-9} L {x-10},{y+9}', INK, 8))
            continue
        sy=.5 if kind=='squint' else (1.12 if kind=='wide' else 1.)
        out.append(shape(ring(x,y,rx,ry*sy), s.eye, INNER))
        if kind=='dizzy':
            out.append(line(f'M {x-7},{y+2} Q {x-10},{y-8} {x+3},{y-7} Q {x+12},{y+3} {x},{y+8}', s.pupil, 5))
        else:
            dx=([9,-9][i] if kind=='derp' else [4,6][i]); dy=([4,-3][i] if kind=='derp' else 0)
            out.append(fill(ring(x+dx, y+dy, 7.5, 8*min(1., sy+.25)), s.pupil))
            if is_super(s):
                out.append(fill(ring(x+dx-2, y+dy-3, 2.8, 2.8), '#fffde1'))
    return ''.join(out)


def mouth(s, kind):
    dark, tooth = '#263148', '#f7eee2'
    if kind=='open':
        return (shape('M 237,145 Q 270,138 309,146 Q 304,172 276,172 Q 248,171 237,145 Z', dark, INNER)
                +fill('M 264,144 L 265,158 L 280,158 L 281,144 Z', tooth))
    if kind=='ouch':
        return line('M 238,156 L 252,148 L 266,156 L 280,148 L 294,156 L 306,149', INK, 7)
    if kind=='flat':
        return line('M 241,154 Q 274,151 306,154', INK, 7.5)
    return (shape('M 235,145 Q 268,157 310,144 Q 297,173 269,171 Q 246,168 235,145 Z', dark, INNER)
            +fill('M 266,154 L 266,166 L 281,166 L 281,153 Z', tooth))


def torso(s):
    # Deliberately simple oval body with an irregular blue throat/belly
    # marking, not a tan oval. Small three-dot marking reinforces identity.
    return (shape('M 246,173 C 288,168 318,194 323,239 Q 332,286 294,317 Q 261,339 217,322 C 179,309 167,278 171,237 Q 176,190 219,177 Z', s.body, shade=(13, 14), lit=(6, 6))
            +fill('M 245,196 Q 276,194 290,220 L 276,239 L 288,253 Q 282,277 259,289 Q 238,275 222,249 L 233,231 L 221,215 Q 229,200 245,196 Z', s.cream)
            +fill(ring(259,214,6,6), s.crease)+fill(ring(245,230,5,5), s.crease)+fill(ring(270,233,5,5), s.crease))


def hand(s, size, is_far):
    # Bare blue mitten-like paw with two little digits, same cartoon reach.
    rx=25 if is_far else 20; ry=20 if is_far else 15
    # The contour keeps its width when the pose changes the size of the hand.
    ink=LINE/size
    return (f'<g transform="scale({size})">'
            +shape(f'M {-rx},0 Q {-rx-3},{-ry} -5,{-ry} Q 4,{-ry-5} 10,{-ry+2} Q {rx+5},{-ry-2} {rx},2 Q {rx+3},{ry} 7,{ry} Q {-rx},{ry+2} {-rx},0 Z',
                   far(s) if is_far else s.body, ink, 0 if is_far else (4/size, 5/size))
            +line(f'M 9,{-ry+5} Q 13,-3 10,3', INK, MARK*.9/size)+'</g>')


def foot(rig, s, facing, size, seed):
    # Same ellipse and sole geometry as the original rig. These are ochre
    # bare two-toed feet, not red sneakers. Toe seam stays inside silhouette.
    pts=rig._wobble_blob(facing*14*size,6*size,34*size,14*size,seed,amp=.055)
    return (shape(rig._smooth(pts), s.shoe, LINE, (0, 6), (3, 4))
            +line(f'M {facing*35*size},{-1*size} Q {facing*27*size},{4*size} {facing*34*size},{11*size}', INK, MARK*.9))


def limb(rig, img, s, points, name, is_far):
    """Two strokes: both contours first, so that the joint has no line across it."""
    colour=far(s) if is_far else rgb(s.body)
    for layer,width,paint in (('ink',LIMB+2*LINE*.85,INK),('',LIMB,colour)):
        for k,(a,b) in enumerate(zip(points[:-1],points[1:])):
            length=round(math.dist(a,b))
            degrees=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
            rig._put(img,('avecicicic','seg',length,width,paint),
                     lambda n=length,w=width,c=paint: line(f'M 0,0 L {n},0',c,w),(0.,0.),a,degrees,f'{name}_{k}{layer}')


def curl(s):
    # Rounded coiled creature, ears folded around the head, tail wrapping
    # around the perimeter. No quill tips.
    return (shape('M 184,280 Q 207,250 246,250 Q 292,250 311,284 Q 331,319 310,354 Q 285,391 245,394 Q 198,393 178,355 Q 160,316 184,280 Z', s.body, shade=(9, 10), lit=(5, 5))
            +fill('M 194,285 Q 216,260 243,271 Q 254,280 247,288 Q 216,276 197,304 Z', s.crease)
            +line('M 219,302 Q 236,281 265,285 Q 292,291 300,315')
            +shape(ring(243,305,16,15), s.eye, INNER)+fill(ring(250,305,6,7), s.pupil)
            +shape(ring(281,309,15,11), s.eye, INNER)+fill(ring(276,309,5.5,6), s.pupil)
            +line('M 248,333 Q 270,346 292,329', INK, 7)
            +shape('M 222,354 Q 241,343 262,351 Q 283,357 274,371 Q 250,382 224,371 Z', s.shoe, INNER)
            +line('M 190,322 Q 186,352 214,373'))


def charged_speed(s):
    return ''.join(line(f'M {40-length},{y} L 40,{y}', s.body if k % 2 else '#ffb52a',7)
                   for k,(y,length) in enumerate(((170,110),(215,160),(262,130),(310,90))))


def draw_placed(rig, skin, pose, body_only=False):
    """Native part placement; the original sprint's lemniscate is unchanged."""
    img=rig.Image.new('RGBA',(rig.W,rig.H),(0,0,0,0))
    s=rig._solve(pose)
    def put(name,fn,anchor,at,degrees=0.,key=()):
        rig._put(img,('avecicicic',skin.name,name)+key,fn,anchor,at,degrees,name)
    fx=not body_only
    if fx and 'speed' in pose.fx:
        put('speed_lines',lambda:charged_speed(skin) if is_super(skin) else rig._speed_svg(skin),(0,240),rig.add((0,240),pose.root))
    if fx and 'dust' in pose.fx:
        put('dust',rig._dust_svg,(90,380),(90+pose.root[0],380))
    if pose.ball:
        put('curl',lambda:curl(skin),rig.BALL_C,s.ball,360*pose.turn)
        return rig._downsample(img)
    ht=pose.lean+pose.head
    def headpart(name,fn,anchor,sway=0.):
        at=rig._rot(rig.add(rig._rot(anchor,pose.lean,rig.LEAN_PIVOT),pose.root),pose.head,s.neck)
        put(name,fn,anchor,at,ht+sway)
    tail_anchor=(205,294)
    tail_at=rig.add(rig._rot(tail_anchor,pose.lean,rig.LEAN_PIVOT),pose.root)
    put('tail',lambda:tail(skin),tail_anchor,tail_at,pose.lean+pose.quill_sway*.7)
    headpart('ear_far',lambda:ear_far(skin),(230,100),pose.quill_sway*.55)
    headpart('ear_near',lambda:ear_near(skin),(214,128),pose.quill_sway*.85)
    # Exact original figure-eight path, foot phase offset and ghost timing.
    if fx and pose.eight:
        put('eight',lambda:rig._eight_svg(skin),rig.EIGHT_C,rig.add(rig.EIGHT_C,(pose.root[0],0.)))
        for f in ('back','front'):
            for back,alpha in rig.SHOE_GHOSTS:
                u=pose.eight_u+(rig.SPRINT_FEET_APART if f=='front' else 0.)+back
                at=rig.add(rig._sprint_foot(-u,f)[0],(pose.root[0],0.))
                facing,size=rig.SHOES[f]
                put(f'ghost_{f}_{back}',lambda a=alpha,fa=facing,sz=size: f'<g opacity="{a}">'+foot(rig,skin,fa,sz,301)+'</g>',(0,0),at,key=(f,alpha))
    def draw_foot(f,at,tilt):
        facing,size=rig.SHOES[f];seed=300 if f=='back' else 301
        put('foot_'+f,lambda:foot(rig,skin,facing,size,seed),(0,0),at,tilt)
    def draw_hand(f,at,size):
        size=round(size,1)
        put('hand_'+f,lambda:hand(skin,size,f=='back'),(0,0),at,key=(size,))
    if pose.legs:
        limb(rig,img,skin,[s.hip_back,s.knee_back,s.foot_back],'leg_back',True)
        draw_foot('back',s.foot_back,pose.shoe_back_tilt)
    limb(rig,img,skin,[s.shoulder_back,s.elbow_back,s.hand_back],'arm_back',True)
    draw_hand('back',s.hand_back,pose.glove_back)
    put('torso',lambda:torso(skin),rig.LEAN_PIVOT,s.pivot,pose.lean)
    if pose.legs:
        limb(rig,img,skin,[s.hip_front,s.knee_front,s.foot_front],'leg_front',False)
        draw_foot('front',s.foot_front,pose.shoe_front_tilt)
    put('head',lambda:head(skin),rig.NECK,s.neck,ht)
    put('mouth',lambda:mouth(skin,pose.mouth),rig.NECK,s.neck,ht,key=(pose.mouth,))
    put('eyes',lambda:eyes(skin,pose.eyes),rig.NECK,s.neck,ht,key=(pose.eyes,))
    limb(rig,img,skin,[s.shoulder_front,s.elbow_front,s.hand_front],'arm_front',False)
    draw_hand('front',s.hand_front,pose.glove_front)
    if fx and 'dirt' in pose.fx:
        put('dirt',rig._dirt_svg,(246,395),(246+pose.root[0],395))
    return rig._downsample(img)
