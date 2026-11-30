"""Bedded sandstone and line-side scenery for the Frontier freight route.

The runtime reflects alternate panels. Keep the rim nearly level at each
panel edge, and put isolated equipment inside the panel. The wires cross
both edges at the bottom of a span, where their slope is zero.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ..core.draw import blending_draw
from .artkit import Art, Pen, mix, smoothstep
from .parts import fog, haze


def _relief(art: Art, palette, far: bool):
    """Draw jointed cliff faces with continuous beds and a sloping base."""
    p = palette
    if far:
        profile = [
            (0, .35), (.035, .35), (.075, .335), (.103, .305),
            (.123, .302), (.15, .284), (.21, .28), (.235, .297),
            (.25, .338), (.292, .354), (.34, .347), (.375, .326),
            (.416, .329), (.44, .35), (.50, .367), (.545, .34),
            (.56, .307), (.59, .30), (.62, .275), (.70, .273),
            (.725, .30), (.735, .32), (.79, .33), (.83, .35),
            (.865, .332), (.907, .326), (.94, .355), (.965, .36), (1, .36),
        ]
        air = .54
    else:
        profile = [
            (0, .473), (.035, .473), (.061, .459), (.082, .420),
            (.12, .415), (.135, .399), (.18, .397), (.204, .416),
            (.238, .421), (.253, .451), (.273, .467), (.315, .481),
            (.342, .463), (.36, .440), (.395, .438), (.410, .468),
            (.443, .493), (.486, .506), (.530, .494), (.556, .459),
            (.575, .449), (.593, .424), (.63, .42), (.648, .407),
            (.709, .411), (.723, .433), (.753, .438), (.773, .477),
            (.815, .49), (.853, .467), (.875, .455), (.919, .452),
            (.95, .482), (.975, .484), (1, .484),
        ]
        air = .12
    base = mix(p['rock'], p['haze'], air)
    light = mix(p['rock_light'], p['haze'], air)
    dark = mix(p['rock_dark'], p['haze'], air)
    cap = mix(light, p['sun'], .11)
    rng = art.rand('cliff joints')
    # Use an irregular mesh. Joints stay connected from the cap to the base.
    nodes = []
    for x, y in profile:
        middle = .46 + .12 * rng.random() if far else .565 + .085 * rng.random()
        if x in (0, 1):
            xm = xb = x
            middle = .61 if far else .65
        else:
            xm = x + rng.uniform(-.023, .023)
            xb = x + rng.uniform(-.040, .040)
        nodes.append(((x, y), (xm, max(y + .045, middle)), (xb, .83 if far else .81)))
    # Preserve the order of the joints to avoid crossed polygons.
    for j in (1, 2):
        for i in range(1, len(nodes)-1):
            prev = nodes[i-1][j][0]
            nxt = profile[i+1][0]
            x, y = nodes[i][j]
            points = list(nodes[i])
            points[j] = (max(prev+.002, min(x,nxt-.002)), y)
            nodes[i] = tuple(points)
    shape, pen = art.drawing()
    pen.poly(profile + [(1, 1.02), (0, 1.02)])
    mask = art.mask_of(shape)
    layer = art.blank()
    art.put(layer, mask, art.ramp([(0, light), (.42, base), (.82, mix(base,dark,.40)), (1, dark)]))
    # Paint the rib faces into one opaque color image. Pen uses normalized
    # coordinates for masks; the same coordinate system is used here.
    img = Image.new('RGBA', (art.n, art.n))
    draw = blending_draw(img)
    def polygon(points, color):
        draw.polygon([(x*art.n, y*art.n) for x,y in points], fill=color)
    def line(points, width, color):
        draw.line([(x*art.n, y*art.n) for x,y in points], fill=color,
                  width=max(1,round(width*art.n)), joint='curve')
    for i, (a,b) in enumerate(zip(nodes,nodes[1:])):
        a0,a1,a2=a
        b0,b1,b2=b
        c=mix(base,light,rng.uniform(.05,.40)) if rng.random()>.34 else mix(base,dark,rng.uniform(.11,.46))
        polygon([a0,b0,b1,a1],c)
        polygon([a1,b1,b2,a2],mix(c,dark,.19))
        # Light-facing narrow facets, darker joints and broken ledges.
        interp=lambda a,b,f: (a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
        f=rng.uniform(.16,.36)
        polygon([a0,interp(a0,b0,f),interp(a1,b1,f*.8),a1],mix(c,light,.32))
        polygon([interp(a1,b1,f*.8),a1,a2,interp(a2,b2,f*1.3)],mix(c,base,.55))
        if 0<i<len(nodes)-2 and i%3!=1:
            # A major fracture has a kink and ends in the eroded shelf.
            bend=interp(a0,a1,.53)
            bend=(bend[0]+rng.uniform(-.004,.004),bend[1])
            line([a0,bend,a1,interp(a1,a2,.52)],.0013 if far else .0021,mix(c,dark,.42))
            if i%4==0:
                split=interp(a0,a1,.34)
                line([bend,(bend[0]+.008,bend[1]-.021),split],.0009,mix(c,dark,.30))
        # Cap rock sits on each of the eroded faces.
        thickness=rng.uniform(.004,.010) if far else rng.uniform(.006,.014)
        polygon([a0,b0,(b0[0],b0[1]+thickness),(a0[0],a0[1]+thickness)],mix(cap,c,.4))
        # Short fractures and chipped ledges break up the large surfaces.
        if i not in (0,len(nodes)-2):
            for k in range(2 if far else 5):
                f=rng.uniform(.15,.84)
                q0=interp(a0,a1,f)
                q1=interp(b0,b1,f)
                start=interp(q0,q1,rng.uniform(.09,.24))
                stop=interp(q0,q1,rng.uniform(.63,.96))
                bend=interp(start,stop,.43)
                bend=(bend[0],bend[1]+rng.uniform(-.004,.004))
                line([start,bend,stop],.0007 if far else .0011,mix(c,dark,.24))
                # A small exposed face below a harder ledge.
                polygon([start,bend,stop,(stop[0]-.003,stop[1]+.004),(start[0]+.002,start[1]+.006)],mix(c,light,.27))
    pix=np.asarray(img,dtype=np.float32)
    art.put(layer, pix[:,:,3]/255*mask,pix[:,:,:3])
    # The same sediment planes extend across the joints. A shallow dip and
    # unequal thicknesses keep the bedding from looking like stripes.
    bedding = art.v + .012*np.cos(math.tau*art.u) + .004*np.cos(3*math.tau*art.u)
    # Pale limestone, red sandstone, and dark iron-rich seams.
    for y,w,amount,material in (
        (.322,.011,.27,'buff'),(.367,.020,.34,'buff'),(.418,.012,.26,'red'),
        (.456,.021,.52,'buff'),(.487,.010,.37,'iron'),(.528,.018,.30,'red'),
        (.560,.010,.38,'buff'),(.592,.024,.39,'buff'),(.626,.009,.39,'iron'),
        (.668,.018,.25,'red'),(.708,.015,.23,'buff'),(.759,.023,.20,'buff'),
    ):
        top=smoothstep(y-.001,y+.002,bedding)
        bottom=smoothstep(y+w+.003,y+w-.001,bedding)
        band=top*bottom*mask
        color={'buff':mix(light,(242,204,147),.40),
               'red':mix(base,(147,75,51),.38),
               'iron':mix(dark,(107,68,52),.30)}[material]
        color=mix(color,p['haze'],.32 if far else .04)
        art.tint(layer,band,color,amount)
        ledge=smoothstep(y+w-.001,y+w+.002,bedding)*smoothstep(y+w+.006,y+w+.002,bedding)
        art.tint(layer,ledge*mask,dark,amount*.65)
    # Gravel cones at the cliff foot, made of connected angular shapes.
    talus=Image.new('RGBA',(art.n,art.n))
    draw=blending_draw(talus)
    for i in range(1,len(nodes)-1,2):
        x=nodes[i][2][0]
        peak=(.66 if far else .595)+rng.uniform(-.015,.07)
        width=rng.uniform(.045,.095)
        points=[(x-width,.87),(x-width*.69,peak+.086),(x-width*.39,peak+.039),(x,peak),
                (x+width*.18,peak+.017),(x+width*.54,peak+.081),(x+width,.89)]
        c=mix(base,light,rng.uniform(.08,.40))
        polygon(points,c)
        polygon([(x,peak),(x+width*.18,peak+.017),(x+width*.54,peak+.081),(x+width,.89),(x-width*.10,.89)],mix(c,dark,.25))
        for j in range(4 if far else 13):
            f=rng.uniform(.17,.90)
            xx=x+rng.uniform(-1,1)*width*f*.75
            yy=peak+(.85-peak)*f
            r=rng.uniform(.002,.006)*(f+.5)
            polygon([(xx-r,yy),(xx-r*.3,yy-r*.45),(xx+r*.4,yy-r*.34),(xx+r,yy+.002),(xx,yy+.003)],mix(c,dark,rng.uniform(.16,.35)))
    pix=np.asarray(talus,dtype=np.float32)
    art.put(layer,pix[:,:,3]/255*mask,pix[:,:,:3])
    # Fine, low-contrast rock texture belongs to the surface, not to the sky.
    texture=art.noise('sandstone pores',cells=46,octaves=2)
    art.shade(layer, mask*(1-texture), .09 if far else .14)
    haze(art,layer,p['haze'],.15 if far else .08,.71)
    return layer


def _line_side(art: Art,p):
    """Paint the sloping floor, fallen blocks and the working telegraph line."""
    rng=art.rand('line-side details')
    shape,pen=art.drawing()
    profile=[(0,.670),(.035,.670),(.16,.653),(.23,.661),(.33,.642),(.46,.655),
             (.55,.635),(.67,.665),(.79,.650),(.89,.665),(.965,.675),(1,.675)]
    pen.poly(profile+[(1,1.01),(0,1.01)])
    ground=art.mask_of(shape)
    layer=art.blank()
    art.put(layer,ground,art.ramp([(.65,mix(p['rock_light'],p['haze'],.19)),(.85,mix(p['rock'],p['rock_light'],.27)),(1,p['rock_dark'])]))
    grain=art.noise('gravel floor',cells=40,octaves=3)
    art.shade(layer,ground*(1-grain),.10)
    img=Image.new('RGBA',(art.n,art.n))
    draw=blending_draw(img)
    def polygon(points,color):
        draw.polygon([(x*art.n,y*art.n) for x,y in points],fill=color)
    def line(points,w,color):
        draw.line([(x*art.n,y*art.n) for x,y in points],fill=color,width=max(1,round(w*art.n)),joint='curve')
    def oval(x,y,rx,ry,color):
        n=art.n
        draw.ellipse(((x-rx)*n,(y-ry)*n,(x+rx)*n,(y+ry)*n),fill=color)
    def rock(x,foot,w,h):
        c=mix(p['rock'],p['rock_light'],rng.uniform(.13,.51))
        d=mix(c,p['rock_dark'],.48)
        hi=mix(c,p['haze'],.39)
        apex=foot-h
        left=rng.uniform(-.34,-.18)
        crown=rng.uniform(.03,.25)
        points=[(x-w*.56,foot-h*.11),(x-w*.49,apex+h*rng.uniform(.20,.48)),
                (x+w*left,apex+h*rng.uniform(0,.13)),
                (x+w*crown,apex+h*rng.uniform(0,.24)),
                (x+w*.40,apex+h*rng.uniform(.27,.48)),(x+w*.52,foot-h*.08),
                (x+w*.25,foot),(x-w*.32,foot)]
        polygon(points,c)
        ledge=(x+w*rng.uniform(-.05,.18),apex+h*rng.uniform(.42,.59))
        shoulder=(x+w*left,apex+h*rng.uniform(.43,.62))
        polygon([points[1],points[2],points[3],ledge,shoulder],hi)
        polygon([points[3],points[4],points[5],points[6],ledge],d)
        polygon([shoulder,ledge,points[6],(x-w*.05,foot-h*.12)],mix(c,d,.22))
        line([shoulder,ledge,points[6]],.0014,mix(d,c,.33))
        if w>.035:
            # Fine seams and small spalls on the front and side of large blocks.
            line([(x-w*.43,foot-h*.30),(x-w*.22,foot-h*.33),(x+w*.02,foot-h*.39)],.0011,mix(c,d,.38))
            polygon([(x-w*.35,foot-h*.19),(x-w*.20,foot-h*.31),(x-w*.14,foot-h*.20),(x-w*.25,foot-h*.13)],mix(c,hi,.35))
            line([(x+w*.36,apex+h*.57),(x+w*.29,apex+h*.71),(x+w*.38,foot-h*.16)],.0009,mix(d,c,.40))
    def scrub(x,foot,size):
        c=mix((87,101,67),p['haze'],.31)
        for j in range(7):
            a=rng.uniform(-.9,.9)
            h=size*rng.uniform(.33,1.0)
            bx=x+a*size*.18
            tip=x+a*size*.80
            line([(bx,foot),(x+a*size*.47,foot-h*.57),(tip,foot-h)],max(.0012,size*.045),c)
            oval(tip,foot-h,size*.095,size*.045,mix(c,p['rock_light'],.23))
    for x,foot,w,h in ((.15,.677,.085,.063),(.40,.680,.065,.047),(.57,.665,.075,.057),(.82,.683,.105,.071)):
        rock(x,foot,w,h)
        for j in range(4):
            xx=x+rng.uniform(-w*.7,w*.7)
            rock(xx,foot+rng.uniform(.005,.024),w*rng.uniform(.13,.31),h*rng.uniform(.12,.33))
    for x,y,s in ((.09,.674,.030),(.24,.683,.022),(.35,.673,.03),(.50,.676,.023),(.68,.689,.033),(.91,.695,.027)):
        scrub(x,y,s)
    for i in range(72):
        x=rng.uniform(.022,.978); foot=rng.uniform(.68,.76)
        rock(x,foot,rng.uniform(.003,.013),rng.uniform(.002,.008))
    # The pole feet are rooted in the floor. Two insulators on each crossarm
    # carry separate wires. Half spans meet their reflections at the edge.
    poles=[.17,.50,.83]
    wood=mix(p['wood'],p['haze'],.18)
    dark=mix(p['wood_dark'],p['haze'],.16)
    hi=mix(p['wood_light'],p['haze'],.26)
    wire=mix(p['rock_dark'],p['haze'],.22)
    top=.505; attach=top+.019
    for offset in (-.017,.017):
        sag=.022 if offset<0 else .032
        anchors=[(0,attach+sag)]+[(x+offset,attach) for x in poles]+[(1,attach+sag)]
        for i,(a,b) in enumerate(zip(anchors,anchors[1:])):
            points=[]
            for j in range(33):
                t=j/32
                if i==0:
                    y=attach+sag*(1-t*t)
                elif i==len(anchors)-2:
                    y=attach+sag*(2*t-t*t)
                else:
                    y=attach+sag*4*t*(1-t)
                points.append((a[0]+(b[0]-a[0])*t,y))
            line(points,.0012,wire)
    for x in poles:
        foot=.699
        polygon([(x-.004,top),(x+.004,top),(x+.007,foot),(x-.007,foot)],wood)
        polygon([(x-.004,top),(x-.001,top),(x-.003,foot),(x-.007,foot)],hi)
        line([(x+.003,top+.012),(x+.005,foot-.003)],.0015,dark)
        polygon([(x-.029,attach+.004),(x+.029,attach+.004),(x+.029,attach+.010),(x-.029,attach+.010)],dark)
        line([(x-.027,attach+.004),(x+.027,attach+.004)],.0025,hi)
        for sign in (-1,1):
            line([(x,attach+.032),(x+sign*.024,attach+.010)],.0025,dark)
            xx=x+sign*.017
            line([(xx,attach+.004),(xx,attach-.003)],.0025,dark)
            oval(xx,attach,.004,.0026,mix((122,156,146),p['haze'],.31))
            oval(xx,attach-.003,.003,.0019,mix((157,183,164),p['haze'],.31))
    pix=np.asarray(img,dtype=np.float32)
    art.put(layer,pix[:,:,3]/255,pix[:,:,:3])
    return layer


def paint(layer_key: str, art: Art, palette) -> np.ndarray:
    """Paint the layers of the scrolling canyon view."""
    p=palette
    if layer_key=='sky':
        layer=art.opaque(art.ramp([(0,p['top']),(.28,p['high']),(.53,p['mid']),(1,p['haze'])]))
        # A broad, level haze avoids a repeating bright spot in the sky.
        art.light(layer,art.band(.32,.4,1.5),p['sun'],.10)
        cliffs=_relief(art,p,far=True)
        art.put(layer,cliffs[:,:,3],cliffs[:,:,:3])
        art.grain(layer,'grain')
        return layer
    if layer_key=='far_backplate':
        return _relief(art,p,far=False)
    if layer_key=='near_background':
        return _line_side(art,p)
    layer=art.blank()
    art.put(layer,fog(art,'train dust',.82,.10,cells=3.),p['dust'],.27)
    return layer


def foreground(art: Art, pen: Pen) -> None:
    """Keep close scrub at the bottom of the camera band."""
    rng=art.rand('trackside grasses')
    for x,foot,height in ((.12,.72,.100),(.41,.73,.108),(.79,.715,.085)):
        for i in range(8):
            bx=x+rng.uniform(-.014,.014)
            h=height*rng.uniform(.42,1.)
            lean=rng.uniform(-.024,.024)
            pen.poly([(bx-.0015,foot),(bx+.0015,foot),(bx+lean*.42,foot-h*.56),(bx+lean,foot-h)])
        pen.poly([(x-.020,1.),(x-.013,foot-.014),(x+.016,foot-.012),(x+.024,1.)])
