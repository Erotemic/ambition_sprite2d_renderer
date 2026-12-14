"""Avecicicic: deliberately crude blue Magic Dimension grotesque.

The original speedster pose rig, timings, figure-eight path, and limb solver
are retained. Only the art is swapped. No spines, white gloves or red shoes.
"""
import math

INK = '#171d29'


def is_super(s):
    # The powered silhouette and palette are independent of aura effects.
    return s.name == 'charged_avecicicic'


def path(d, fill, stroke=INK, width=3.6):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def line(d, color=INK, width=3):
    return path(d, 'none', color, width)


def oval(x, y, rx, ry, fill, stroke=INK, width=3.2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def ear_far(s):
    # Two broad, flexible ears, not a fan of pointed spines. Each has an
    # internal fold and a blunt end. The far ear trails high behind the head.
    if is_super(s):
        # Same two ears, lifted a little higher and tapered at the tips.
        return (path('M 239,92 C 225,65 211,24 180,6 Q 165,-1 163,17 C 160,51 183,98 222,112 Z',s.body)
                +path('M 223,94 C 205,61 190,27 174,17 Q 171,47 214,102 Z',s.crease,INK,2.3))
    return (path('M 239,92 C 224,60 181,33 128,38 Q 108,40 111,53 C 119,77 174,103 222,112 Z',s.body)
            +path('M 222,93 C 193,62 149,47 124,49 Q 142,76 216,103 Z',s.crease,INK,2.3))


def ear_near(s):
    if is_super(s):
        return (path('M 214,116 C 189,87 158,53 119,42 Q 101,37 98,53 C 98,79 145,128 187,142 Q 207,146 223,139 Z',s.body)
                +path('M 208,126 C 176,94 139,65 111,53 Q 130,92 181,132 L 209,134 Z',s.crease,INK,2.3))
    return (path('M 214,116 C 188,99 135,93 88,112 Q 67,120 72,133 C 79,151 126,159 163,151 Q 193,146 223,139 Z',s.body)
            +path('M 208,126 C 166,111 118,116 86,129 Q 124,147 165,139 L 209,134 Z',s.crease,INK,2.3))


def tail(s):
    # One rubbery, forkless tail, hanging from the hip rather than the head.
    return (path('M 205,282 C 162,289 135,268 107,263 Q 74,256 68,279 Q 63,298 83,306 Q 96,309 103,296 Q 84,299 84,286 Q 85,274 108,283 C 145,306 169,317 208,306 Z',s.body)
            +line('M 197,298 Q 159,303 124,281',s.crease,3))


def head(s):
    # Asymmetric potato-shaped face, a single tooth and two mismatched eyes.
    return (path('M 227,176 L 226,151 L 252,148 L 253,176 Q 244,186 227,176 Z',s.body)
            +path('M 198,104 C 199,79 226,67 255,70 Q 295,67 307,92 C 317,107 307,126 318,137 Q 333,154 308,167 C 287,181 250,174 226,166 Q 196,154 198,104 Z',s.body)
            +line('M 210,94 Q 224,83 242,85',s.crease,3)
            +oval(286,134,6,4,s.crease,INK,2.2)
            +oval(299,133,3,2,INK,'none',0))


def eyes(s, kind):
    out=[]
    for i,(x,y,rx,ry) in enumerate([(228,109,19,18),(278,108,24,14)]):
        if kind in ('closed','dead'):
            if kind=='closed':
                out.append(line(f'M {x-rx*.7},{y-5} Q {x},{y+5} {x+rx*.7},{y-5}',INK,3.4))
            else:
                out.append(line(f'M {x-8},{y-7} L {x+8},{y+7} M {x+8},{y-7} L {x-8},{y+7}',INK,3.4))
            continue
        sy=.45 if kind=='squint' else (1.12 if kind=='wide' else 1.)
        out.append(oval(x,y,rx,ry*sy,s.eye))
        if kind=='dizzy':
            out.append(line(f'M {x-6},{y+2} Q {x-9},{y-7} {x+3},{y-6} Q {x+11},{y+3} {x},{y+7} Q {x-6},{y+4} {x},{y}',s.pupil,2.5))
        else:
            dx=([8,-8][i] if kind=='derp' else [3,5][i]);dy=([3,-2][i] if kind=='derp' else 0)
            out.append(oval(x+dx,y+dy,5.2,5.8*min(1.,sy+.35),s.pupil,'none',0))
            if is_super(s):
                out.append(oval(x+dx-1,y+dy-1,2.4,2.6,'#fffde1','none',0))
    return ''.join(out)


def mouth(s, kind):
    if kind=='open':
        return path('M 239,146 Q 270,140 307,147 Q 302,166 277,166 Q 250,166 239,146 Z','#263148')+path('M 267,145 L 268,155 L 278,155 L 279,145 Z','#f7eee2',INK,1.7)
    if kind=='ouch':
        return line('M 240,154 L 252,148 L 264,155 L 278,148 L 292,155 L 304,149',INK,3)
    if kind=='flat':
        return line('M 242,153 Q 274,151 304,153',INK,3.2)
    return (path('M 238,146 Q 268,157 307,145 Q 295,168 269,166 Q 248,164 238,146 Z','#263148')
            +path('M 271,154 L 270,162 L 280,162 L 281,154 Z','#f7eee2',INK,1.6))


def torso(s):
    # Deliberately simple oval body with an irregular blue throat/belly
    # marking, not a tan oval. Small three-dot marking reinforces identity.
    return (path('M 246,174 C 287,169 316,195 321,239 Q 330,284 293,315 Q 261,337 218,320 C 181,308 169,278 173,237 Q 178,191 219,178 Z',s.body)
            +path('M 245,193 Q 278,191 293,220 L 278,239 L 291,253 Q 285,280 260,293 Q 238,278 220,249 L 231,231 L 218,215 Q 227,198 245,193 Z',s.cream,INK,2.7)
            +oval(260,215,4,4,s.crease,'none',0)+oval(248,228,3.3,3.3,s.crease,'none',0)+oval(270,230,3,3,s.crease,'none',0))


def hand(s, size, far):
    # Bare blue mitten-like paw with two little digits, same cartoon reach.
    rx=25 if far else 17; ry=20 if far else 12
    return f'<g transform="scale({size})">'+(path(f'M {-rx},0 Q {-rx-3},{-ry} -5,{-ry} Q 4,{-ry-5} 10,{-ry+2} Q {rx+5},{-ry-2} {rx},{2} Q {rx+3},{ry} 7,{ry} Q {-rx},{ry+2} {-rx},0 Z',s.body)
            +line(f'M 8,{-ry+3} Q 13,-3 11,2',s.crease,2.4))+'</g>'


def foot(rig, s, facing, size, seed):
    # Same ellipse and sole geometry as the original rig. These are ochre
    # bare two-toed feet, not red sneakers. Toe seam stays inside silhouette.
    pts=rig._wobble_blob(facing*14*size,6*size,34*size,13*size,seed,amp=.055)
    return (rig._fill(pts,s.shoe)
            +line(f'M {facing*33*size},{-3*size} Q {facing*26*size},{4*size} {facing*34*size},{13*size}', '#85592b' if not is_super(s) else s.crease,2.5))


def curl(s):
    # Rounded coiled creature, ears folded around the head, tail wrapping
    # around the perimeter. No quill tips.
    return (path('M 184,280 Q 207,250 246,250 Q 292,250 311,284 Q 331,319 310,354 Q 285,391 245,394 Q 198,393 178,355 Q 160,316 184,280 Z',s.body)
            +path('M 192,283 Q 216,257 245,270 Q 260,281 251,291 Q 216,275 194,306 Z',s.crease)
            +path('M 218,293 Q 236,276 265,284 Q 292,289 301,314 Q 307,336 282,344 Q 253,350 231,333 Q 216,321 218,293 Z',s.body)
            +oval(244,303,13,12,s.eye)+oval(251,303,4,5,s.pupil,'none',0)
            +oval(275,307,13,9,s.eye)+oval(270,307,4,4,s.pupil,'none',0)
            +line('M 249,326 Q 270,339 291,323',INK,3)
            +path('M 224,351 Q 241,342 260,350 Q 279,355 272,367 Q 250,378 226,368 Z',s.shoe)
            +path('M 184,307 Q 168,350 208,378 Q 252,405 294,367 Q 307,355 300,345 Q 292,341 285,352 Q 268,379 235,375 Q 201,369 194,344 Q 188,329 194,313 Z',s.body)
            +line('M 193,344 Q 202,371 234,380',s.crease,3))


def charged_speed(s):
    return ''.join(line(f'M {40-length},{y} L 40,{y}', s.body if k % 2 else '#ffb52a',4.5)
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
    def limb(points,width,name):rig._limb(img,skin,points,width,name)
    if pose.legs:
        limb([s.hip_back,s.knee_back,s.foot_back],15,'leg_back')
        draw_foot('back',s.foot_back,pose.shoe_back_tilt)
    limb([s.shoulder_back,s.elbow_back,s.hand_back],15,'arm_back')
    draw_hand('back',s.hand_back,pose.glove_back)
    put('torso',lambda:torso(skin),rig.LEAN_PIVOT,s.pivot,pose.lean)
    if pose.legs:
        limb([s.hip_front,s.knee_front,s.foot_front],15,'leg_front')
        draw_foot('front',s.foot_front,pose.shoe_front_tilt)
    put('head',lambda:head(skin),rig.NECK,s.neck,ht)
    put('mouth',lambda:mouth(skin,pose.mouth),rig.NECK,s.neck,ht,key=(pose.mouth,))
    put('eyes',lambda:eyes(skin,pose.eyes),rig.NECK,s.neck,ht,key=(pose.eyes,))
    limb([s.shoulder_front,s.elbow_front,s.hand_front],14,'arm_front')
    draw_hand('front',s.hand_front,pose.glove_front)
    if fx and 'dirt' in pose.fx:
        put('dirt',rig._dirt_svg,(246,395),(246+pose.root[0],395))
    return rig._downsample(img)
