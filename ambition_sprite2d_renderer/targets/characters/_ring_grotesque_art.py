"""Rindle: original ring-stealing grotesque artwork on the speedster pose rig.

The reference coordinate system and the authored action vocabulary belong to
sanic.py. This module owns only Rindle's painted parts and their placement.
No hedgehog quills, gloves, shoes, cream belly, or golden transformation.
"""
import math
from dataclasses import replace

INK = '#252d30'


def path(d, fill, stroke=INK, width=3.8):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def line(d, stroke=INK, width=3):
    return path(d, 'none', stroke, width)


def oval(x, y, rx, ry, fill, stroke=INK, width=3):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def palette(skin):
    # Two distinct material states, not a golden recolor.
    if skin.aura:
        return dict(skin='#45516d', shadow='#30394e', light='#7487a2',
                    ear='#9c718a', eye='#bafbf0', pupil='#202b3c',
                    horn='#bac2b9', cloth='#283744', seam='#758b99',
                    leather='#68564c', metal='#b9d3c7', glow='#87e9db')
    return dict(skin='#6d927e', shadow='#4c6e63', light='#9db69a',
                ear='#b87f68', eye='#f3c16a', pupil='#282d2b',
                horn='#c9c2a0', cloth='#384b49', seam='#788d79',
                leather='#936947', metal='#d6af6d', glow='#a9d7b5')


def tail(p):
    # A single flexible, blunt-ended tail rooted at the pelvis. Its tip
    # is a grasping hook, not a spine or a weapon. No ring in base art.
    return ''.join([
        path('M 205,286 C 170,293 147,287 128,270 C 104,248 76,242 63,257 C 47,276 63,292 80,286 C 87,283 88,276 82,272 C 78,279 68,277 70,269 C 74,258 89,261 103,274 C 128,298 161,321 211,306 Z',p['shadow']),
        line('M 194,297 C 157,306 128,287 110,273',p['light'],3),
        line('M 139,285 L 134,296 M 113,269 L 107,280 M 89,257 L 91,266',p['skin'],4),
    ])


def far_ear(p):
    return ''.join([
        path('M 247,106 C 254,83 275,58 295,49 C 304,78 299,103 279,122 Z',p['shadow']),
        path('M 264,103 Q 279,75 289,64 Q 291,91 279,109 Z',p['ear'],INK,2.5),
    ])


def near_ear(p):
    # Broad, drooping batlike ear; one notch, no swept spike fan.
    return ''.join([
        path('M 224,113 C 206,85 173,66 145,72 L 158,88 L 147,93 C 163,124 191,141 225,139 Z',p['skin']),
        path('M 213,117 C 193,96 172,84 158,83 Q 174,118 209,128 Z',p['ear'],INK,2.6),
        line('M 177,98 Q 189,112 207,119',p['shadow'],3),
    ])


def head(p):
    # A long wedge-shaped stone-imp face, two separate eyes, hooked snout,
    # underbite and small blunt horn nubs. No cream muzzle patch.
    return ''.join([
        path('M 226,171 Q 222,151 228,137 L 259,143 Q 252,164 255,181 Z',p['shadow']),
        path('M 215,112 C 211,90 221,74 234,66 Q 245,79 246,92 L 265,91 Q 271,72 283,68 Q 291,83 287,101 L 276,114 Z',p['horn']),
        path('M 209,111 C 217,92 244,91 265,96 C 284,100 295,112 301,127 L 327,138 Q 335,146 326,154 L 306,157 Q 305,171 288,177 C 263,185 232,174 218,158 Q 205,141 209,111 Z',p['skin']),
        path('M 215,125 Q 216,151 237,165 Q 261,178 287,170 Q 273,184 250,177 Q 219,171 210,146 Z',p['shadow'],'none',0),
        line('M 224,107 Q 243,100 260,104',p['light'],5),
        path('M 301,142 Q 316,139 324,145 Q 320,152 309,151 Z',p['shadow'],INK,2.2),
        oval(321,145,2.8,2.3,INK,'none',0),
        oval(231,152,3.4,2.8,p['shadow'],'none',0),
        oval(240,157,2.6,2.3,p['shadow'],'none',0),
        oval(222,146,2.2,2.0,p['shadow'],'none',0),
    ])


def eyes(p, kind):
    out=[]
    for x,y,rx,ry in [(244,125,14,10),(281,124,11,8)]:
        if kind in ('closed','dead'):
            out.append(line(f'M {x-rx*.8},{y} Q {x},{y+5} {x+rx*.8},{y}',INK,3.5))
            if kind=='dead':out.append(line(f'M {x-5},{y-6} L {x+5},{y+6}',INK,3))
            continue
        if kind=='squint':ry*=.55
        elif kind=='wide':ry*=1.2
        out.append(oval(x,y,rx,ry,p['eye']))
        out.append(oval(x+rx*.3,y,rx*.27,ry*.83,p['pupil'],'none',0))
        out.append(oval(x+rx*.13,y-ry*.34,2.0,1.8,'#fff0c9','none',0))
        if kind=='dizzy':out.append(line(f'M {x-5},{y} Q {x-5},{y-6} {x+4},{y-4} Q {x+9},{y+4} {x},{y+5}',INK,2))
        out.append(line(f'M {x-rx},{y-ry-4} Q {x},{y-ry-8} {x+rx},{y-ry-2}',p['shadow'],4))
    return ''.join(out)


def mouth(p, kind):
    if kind=='open':
        return path('M 266,153 Q 286,149 306,156 Q 296,174 277,169 Z','#422d31')+path('M 284,155 L 291,165 L 296,154 Z',p['horn'],INK,1.5)
    if kind=='ouch':return line('M 266,159 L 276,154 L 285,160 L 295,155 L 306,159',INK,3.4)
    if kind=='flat':return line('M 269,159 Q 289,158 305,158',INK,3.2)
    return line('M 263,154 Q 280,169 305,155',INK,3.3)+path('M 290,160 L 297,149 L 301,157 Z',p['horn'],INK,1.6)


def torso(p):
    # Hunched narrow shoulders, broad hips, dark cross-body scavenger wrap.
    # The empty pouch is permanent costume; the wedding ring is a prop.
    return ''.join([
        path('M 218,174 Q 249,165 281,182 Q 306,191 318,212 Q 309,234 306,257 Q 304,288 279,314 Q 251,329 216,316 Q 184,305 178,276 Q 173,246 185,219 Q 192,190 218,174 Z',p['skin']),
        path('M 187,222 Q 179,256 195,286 Q 219,314 248,315 Q 219,330 197,311 Q 174,293 176,262 Z',p['shadow'],'none',0),
        path('M 215,186 Q 230,177 243,179 L 290,236 L 309,240 L 302,263 L 279,256 L 223,201 L 195,215 L 191,204 Z',p['cloth']),
        line('M 226,186 L 281,246 L 301,250',p['seam'],3),
        path('M 180,271 Q 240,287 304,267 L 299,286 Q 245,306 185,289 Z',p['cloth']),
        path('M 244,282 L 266,281 L 266,298 L 244,300 Z',p['metal'],INK,3),
        path('M 250,287 L 260,286 L 260,293 L 250,294 Z',p['cloth'],INK,1.8),
        path('M 192,268 Q 209,264 229,273 L 230,305 Q 216,317 194,307 Q 188,294 192,268 Z',p['leather']),
        path('M 190,270 Q 209,266 231,273 L 226,287 Q 207,292 191,282 Z',p['leather']),
        oval(210,283,3.5,3.5,p['metal'],INK,1.7),
        line('M 197,296 Q 209,305 223,298',p['metal'],2),
        line('M 274,211 Q 286,220 288,232',p['light'],4),
        oval(286,253,3.8,3.2,p['shadow'],'none',0),
        oval(293,245,2.5,2.4,p['shadow'],'none',0),
    ])


def hand(p, size):
    # Bare three-digit grasping paw. Root is the wrist; the hand is small
    # enough to stay inside the existing measured strike envelope.
    return f'<g transform="scale({size})">'+''.join([
        path('M -15,-9 Q -4,-16 7,-12 Q 15,-17 19,-10 L 17,-4 Q 25,-8 27,-1 Q 28,4 19,8 Q 24,12 17,16 L 5,15 Q -8,19 -16,8 Z',p['skin']),
        line('M 7,-10 Q 14,-7 13,-2 M 11,4 Q 16,5 18,8',p['shadow'],2.8),
        path('M 18,-10 L 25,-13 L 20,-4 Z',p['horn'],INK,1.8),
        path('M 25,-2 L 31,-2 L 25,5 Z',p['horn'],INK,1.8),
        path('M 18,11 L 23,15 L 16,17 Z',p['horn'],INK,1.8),
    ])+'</g>'


def foot(p, facing, size):
    # Low broad, bare, two-toed feet with a dark pad and pale nails.
    return f'<g transform="scale({facing*size},{size})">'+''.join([
        path('M -15,-12 Q -4,-18 7,-9 Q 15,-4 28,-3 Q 39,-2 40,7 Q 39,15 28,16 L -12,16 Q -23,12 -22,3 Z',p['skin']),
        path('M -19,8 Q 8,15 35,9 L 34,15 Q 6,20 -14,16 Z',p['shadow'],'none',0),
        path('M 29,-2 Q 44,-4 46,5 L 40,10 L 31,9 Z',p['horn'],INK,2.5),
        path('M 29,10 Q 40,6 44,13 L 36,17 L 29,16 Z',p['horn'],INK,2.3),
        line('M 11,-2 Q 20,0 23,6',p['shadow'],2.7),
    ])+'</g>'


def curl(p):
    # A curled imp, with the tail wrapped around the folded body. This is
    # a smooth, asymmetric coil, not a spiked hedgehog ball.
    return ''.join([
        path('M 183,286 Q 199,254 243,250 Q 290,247 312,284 Q 333,319 307,359 Q 285,389 244,392 Q 198,392 178,356 Q 159,322 183,286 Z',p['skin']),
        path('M 190,287 Q 172,310 182,345 Q 197,376 231,381 Q 272,390 303,360 Q 326,335 311,309 Q 308,348 278,361 Q 250,374 219,356 Q 190,338 204,316 Z',p['shadow']),
        path('M 207,283 Q 223,257 255,268 Q 275,270 281,289 L 300,302 Q 308,313 294,317 L 274,315 Q 265,331 239,324 Q 212,317 207,283 Z',p['skin']),
        path('M 224,279 Q 204,259 190,264 Q 194,285 218,296 Z',p['ear']),
        oval(262,290,10,7,p['eye']),oval(265,290,3.5,6,p['pupil'],'none',0),
        line('M 266,310 Q 279,316 294,309',INK,3),
        path('M 229,331 Q 250,320 267,336 L 286,345 Q 285,360 267,362 L 238,354 Z',p['skin']),
        path('M 272,337 L 289,344 L 283,353 L 271,348 Z',p['horn'],INK,2),
        line('M 186,324 Q 182,357 220,374 Q 259,392 291,365 Q 304,351 297,342',p['light'],4),
    ])


def speed(p):
    return ''.join(line(f'M {x-length},{y} Q {x-length*.5},{y-3} {x},{y}',p['glow'],w)
                   for x,y,length,w in [(85,182,110,4),(104,224,148,6),(68,266,94,3),(91,319,137,4)])


def charge(p):
    # Broken wind arcs rather than an all-over golden halo.
    return ''.join([line('M 132,238 Q 111,181 152,129',p['glow'],7),
                    line('M 154,120 L 174,105 M 329,188 Q 359,226 337,268',p['glow'],5),
                    line('M 335,278 L 321,296 M 169,341 Q 199,373 229,378',p['glow'],4)])


def adapt_pose(row, pose, t):
    """Own the creature's neutral posture and gait without changing timing.

    All combat, curl, ledge, fall and reaction poses still use the shared
    action rig. The running feet follow an ordinary fast alternating stride
    rather than an iconic drawn figure-eight trail.
    """
    phase=math.tau*t; s=math.sin(phase); c=math.cos(phase)
    if row=='idle':
        return replace(pose,root=(0,1.8*s),lean=2.,head=-2.,
                       hand_back=(-20,91+2*c),hand_front=(12,96-2*c),
                       foot_back=(-24,62),foot_front=(24,66),
                       quill_sway=2*s)
    if row in ('walk','run','sprint'):
        stride,lift,lean,arm,bob={'walk':(42,18,5,24,3),
                                  'run':(79,34,18,38,6),
                                  'sprint':(94,39,28,43,7)}[row]
        return replace(pose,root=(0,-bob*abs(s)),lean=lean,head=-lean*.56,
                       quill_sway=-lean*.36+3*s,
                       foot_back=(-15+stride*s,62-lift*max(0.,c)),
                       foot_front=(5-stride*s,66-lift*max(0.,-c)),
                       hand_back=(-25-arm*s,65+18*s),
                       hand_front=(22+arm*s,65-18*s),
                       shoe_back_tilt=-14*s,shoe_front_tilt=14*s,
                       knee_forward=.8 if row!='walk' else .35,
                       eight=False,eyes='wide' if row=='sprint' else pose.eyes)
    return pose


def draw_placed(rig, skin, pose, body_only=False):
    """Draw via the existing rig's real part recorder and solved pose."""
    p=palette(skin); s=rig._solve(pose); sk=skin.name
    img=rig.Image.new('RGBA',(rig.W,rig.H),(0,0,0,0))
    def put(name, fn, anchor, at, degrees=0., key=(), reach=260.):
        rig._put(img,('rindle',sk,name,*key),fn,anchor,at,degrees,name,reach=reach)
    if not body_only and 'speed' in pose.fx:
        put('speed_lines',lambda:speed(p),(0,240),rig.add((0,240),pose.root))
    if not body_only and 'dust' in pose.fx:
        put('dust',rig._dust_svg,(90,380),(90+pose.root[0],380))
    if pose.ball:
        if skin.aura and not body_only:
            put('wind',lambda:charge(p),rig.TORSO_C,rig.add(s.ball,(0,-71)))
        put('curl',lambda:curl(p),rig.BALL_C,s.ball,360*pose.turn)
        return rig._downsample(img)
    if skin.aura and not body_only:
        put('wind',lambda:charge(p),rig.TORSO_C,s.torso)
    head_turn=pose.lean+pose.head
    def body(pt):return rig.add(rig._rot(pt,pose.lean,rig.LEAN_PIVOT),pose.root)
    def headpart(name, fn, anchor, sway=0.):
        at=rig._rot(body(anchor),pose.head,s.neck)
        put(name,fn,anchor,at,head_turn+sway)
    put('tail',lambda:tail(p),(205,296),body((205,296)),pose.lean+pose.quill_sway*.7)
    headpart('far_ear',lambda:far_ear(p),(266,106),pose.quill_sway*.25)
    def limb(points,width,name):
        # Tapered limbs with a soft overlapping elbow/knee. The same solved
        # joints drive the outline and fill; no floating circular joints.
        segments=list(zip(points[:-1],points[1:]))
        for layer in ('ink','fill'):
            for i,(a,b) in enumerate(segments):
                length=round(math.hypot(b[0]-a[0],b[1]-a[1]))
                deg=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
                r0=width*(.61 if i==0 else .46);r1=width*(.46 if i==0 else .37)
                def paint(L=length,r0=r0,r1=r1,layer=layer):
                    d=f'M 0,{-r0} Q {L*.5},{-r0*.86} {L},{-r1} Q {L+r1},{-r1} {L+r1},0 Q {L+r1},{r1} {L},{r1} Q {L*.5},{r0*.86} 0,{r0} Q {-r0},{r0} {-r0},0 Q {-r0},{-r0} 0,{-r0} Z'
                    if layer=='ink':return path(d,INK,INK,3.8)
                    return path(d,p['skin'],'none',0)+line(f'M 2,{-r0*.52} Q {L*.55},{-r0*.65} {L-2},{-r1*.46}',p['light'],2.5)
                put(f'{name}_{i}_{layer}',paint,(0,0),a,deg,key=(length,width))
    def draw_foot(name,at,tilt,facing,size):
        put(name,lambda:foot(p,facing,size),(0,0),at,tilt,key=(facing,size))
    def draw_hand(name,at,elbow,size):
        size=round(size*.83,2)
        angle=math.degrees(math.atan2(at[1]-elbow[1],at[0]-elbow[0]))
        put(name,lambda:hand(p,size),(0,0),at,angle,key=(size,))
    if pose.legs:
        limb([s.hip_back,s.knee_back,s.foot_back],23,'leg_back')
        draw_foot('foot_back',s.foot_back,pose.shoe_back_tilt,1,1.12)
    limb([s.shoulder_back,s.elbow_back,s.hand_back],20,'arm_back')
    draw_hand('hand_back',s.hand_back,s.elbow_back,pose.glove_back)
    put('torso',lambda:torso(p),rig.LEAN_PIVOT,s.pivot,pose.lean)
    if pose.legs:
        limb([s.hip_front,s.knee_front,s.foot_front],23,'leg_front')
        draw_foot('foot_front',s.foot_front,pose.shoe_front_tilt,1,.95)
    put('head',lambda:head(p),rig.NECK,s.neck,head_turn)
    put('mouth',lambda:mouth(p,pose.mouth),rig.NECK,s.neck,head_turn,key=(pose.mouth,))
    put('eyes',lambda:eyes(p,pose.eyes),rig.NECK,s.neck,head_turn,key=(pose.eyes,))
    headpart('near_ear',lambda:near_ear(p),(224,123),pose.quill_sway*.45)
    limb([s.shoulder_front,s.elbow_front,s.hand_front],20,'arm_front')
    draw_hand('hand_front',s.hand_front,s.elbow_front,pose.glove_front)
    if not body_only and 'dirt' in pose.fx:
        put('dirt',rig._dirt_svg,(246,395),(246+pose.root[0],395))
    return rig._downsample(img)
