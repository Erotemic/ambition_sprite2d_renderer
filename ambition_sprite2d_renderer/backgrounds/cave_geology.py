"""Rock strata, mineral deposits, and speleothems for the cave backdrop."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ..core.draw import blending_draw

from .artkit import Art, mix, scale, smoothstep
from .parts import fog, haze, solid, vignette


def _mask(art, draw):
    image, pen = art.drawing()
    draw(pen)
    return art.mask_of(image)


def _profile(art, tag, points, roughness):
    """Interpolate the main rock silhouette and add small fractures."""
    x = np.linspace(0, 1, art.n, dtype=np.float32)
    line = np.interp(x, [p[0] for p in points], [p[1] for p in points])
    line += (art.line_noise(tag, cells=32, octaves=3) - .5) * roughness
    return line.astype(np.float32)


def _sample(line, x):
    return float(line[min(len(line)-1, max(0, round(x*(len(line)-1))))])


def _dripstone(rng, x, root, height, width, sign):
    """A tapered mineral deposit with asymmetric, connected planes."""
    # Each course shares its corners with the next course.
    levels = (0., .16, .39, .65, .84, 1.)
    radii = (1., .76, .59, .34, .19, .025)
    lean = rng.uniform(-.34, .34)*height
    left, middle, right = [], [], []
    for t, r in zip(levels, radii):
        y = root + sign*height*t
        cx = x + lean*t + math.sin(t*math.pi)*width*.16
        w = width*r
        left.append((cx-w*rng.uniform(.84, 1.14), y))
        middle.append((cx-w*.16, y))
        right.append((cx+w*rng.uniform(.88, 1.14), y))
    return left, middle, right


def _column(rng, x, width, top, bottom):
    # The two deposits join with a narrow waist, and wider mineral skirts.
    left, mid, right = [], [], []
    widths = (1.30, .98, .74, .62, .43, .56, .49, .80, 1.10, 1.40)
    bend = rng.uniform(-.035, .035)
    for i, w in enumerate(widths):
        t = i/(len(widths)-1)
        y = top+(bottom-top)*t
        c = x+bend*math.sin(math.pi*t)+width*.11*math.sin(9*t)
        left.append((c-width*w*rng.uniform(.89, 1.1), y))
        mid.append((c-width*w*.21, y))
        right.append((c+width*w*rng.uniform(.89, 1.1), y))
    return left, mid, right


def _rock(art, near):
    rng = art.rand('formations')
    if near:
        roof_pts = [(0,.32),(.07,.28),(.13,.32),(.22,.265),(.28,.29),(.38,.245),
                    (.45,.28),(.53,.26),(.64,.31),(.72,.29),(.78,.34),(.87,.27),(.94,.30),(1,.36)]
        floor_pts = [(0,.69),(.07,.65),(.14,.68),(.22,.645),(.30,.685),(.38,.66),
                     (.48,.73),(.58,.69),(.68,.67),(.77,.645),(.86,.70),(.94,.64),(1,.68)]
        columns = ((.09,.038),(.83,.044))
        top = ((.18,.103,.035),(.34,.119,.031),(.48,.060,.021),(.65,.130,.041),(.71,.068,.018),(.95,.095,.035))
        bottom = ((.17,.084,.036),(.28,.064,.021),(.44,.095,.035),(.64,.044,.017),(.74,.089,.035),(.94,.075,.029))
        palette = ((43,43,61),(22,25,42),(79,77,94),(30,32,51))
    else:
        roof_pts = [(0,.39),(.10,.34),(.20,.37),(.30,.30),(.39,.32),(.50,.29),(.60,.35),(.72,.32),(.83,.37),(.92,.34),(1,.40)]
        floor_pts = [(0,.59),(.11,.61),(.19,.565),(.31,.64),(.43,.615),(.51,.65),(.62,.58),(.74,.64),(.84,.60),(.93,.55),(1,.60)]
        columns = ((.24,.047),(.91,.051))
        top = ((.07,.07,.028),(.14,.055,.02),(.49,.09,.027),(.59,.045,.018),(.78,.105,.035))
        bottom = ((.09,.062,.025),(.40,.052,.027),(.54,.085,.035),(.71,.052,.020),(.86,.073,.024))
        palette = ((68,73,94),(46,52,76),(96,99,115),(54,59,82))
    roof = _profile(art,'ceiling edge',roof_pts,.015)
    floor = _profile(art,'floor edge',floor_pts,.014)
    roof_mask = np.clip((roof[None,:]-art.v)*art.n+.5,0,1)
    floor_mask = np.clip((art.v-floor[None,:])*art.n+.5,0,1)
    # The root of each formation lies inside its parent rock.
    forms = [_dripstone(rng,x,_sample(roof,x)-.034,h+.034,w,1) for x,h,w in top]
    forms += [_dripstone(rng,x,_sample(floor,x)+.032,h+.032,w,-1) for x,h,w in bottom]
    forms += [_column(rng,x,w,_sample(roof,x)-.06,_sample(floor,x)+.06) for x,w in columns]
    body = _mask(art,lambda pen:[pen.poly(l+r[::-1]) for l,m,r in forms])
    mask = np.maximum.reduce((roof_mask,floor_mask,body))
    base,dark,lit,shade = palette
    layer = solid(art,mask,base,dark,.22,.81,'mineral surface',.09)

    # Warped bedding is shared across the rock. The discontinuities follow
    # the strata, not a grid of scattered dots.
    warp = art.line_noise('folded beds',cells=4,octaves=4)
    fault = np.where(art.u > .56, .023, 0).astype(np.float32)
    bedding = (art.v + .074*art.u + .043*(warp[None,:]-.5) + fault + .012*np.sin(art.v*42 + art.u*8))/.054
    phase = bedding-np.floor(bedding)
    art.shade(layer,mask*(1-smoothstep(.0,.12,phase)),.23)
    art.light(layer,mask*(smoothstep(.11,.19,phase)-smoothstep(.21,.31,phase)),lit,.13)
    broad = np.sin(bedding*math.tau*.44)*.5+.5
    art.tint(layer,mask*broad,shade,.15)

    # Large fracture planes connect the edge to the body of the rock.
    faces = []
    for line, sign in ((roof,-1),(floor,1)):
        x = -.04
        while x < 1.03:
            w = rng.uniform(.035,.095)
            a,b,c = x, x+w*rng.uniform(.35,.64),x+w
            y0,y1,y2 = (_sample(line,k) for k in (a,b,c))
            depth = rng.uniform(.045,.14)*sign
            p = [(a,y0),(b,y1),(c,y2),(c-w*.18,y2+depth*.88),(b-w*.12,y1+depth)]
            faces.append((p,rng.randrange(3)))
            x += w*rng.uniform(.72,.98)
    # Fade each plane into the deeper bed. Its sharp edge remains near the
    # fracture, but its root does not form a separate rectangular block.
    depth=np.maximum(roof[None,:]-art.v,art.v-floor[None,:])
    bed_fade=1-smoothstep(.018,.135,depth)
    for k,colour in enumerate((mix(base,dark,.26),mix(base,lit,.48),mix(base,shade,.6))):
        m = _mask(art,lambda pen:[pen.poly(p) for p,i in faces if i==k])
        art.tint(layer,m*mask*bed_fade,colour,.70)
    # The outer and inner faces of the dripstone use the same geometry.
    form_fade=1-smoothstep(-.012,.028,depth)
    for colour, index in ((lit,0),(shade,1)):
        def draw(pen):
            for l,m,r in forms:
                pen.poly((l+m[::-1]) if index==0 else (m+r[::-1]))
        art.tint(layer,_mask(art,draw)*body*form_fade,colour,.73)
    def grooves(pen):
        for l,m,r in forms:
            for t in (.24,.67,.83):
                pts=[(a[0]+(b[0]-a[0])*t,a[1]) for a,b in zip(l,r)]
                pen.line(pts[1:-1],.0015 if near else .0012,180)
        for p,_ in faces:
            pen.line(p[2:4],.0016,170)
    art.shade(layer,_mask(art,grooves)*mask*bed_fade,.32)
    # Short diagonal faults branch along the surface, and narrow calcite
    # deposits mark selected seams. Keep all marks on the solid rock.
    cracks=[]; veins=[]
    for _ in range(39 if near else 24):
        x=rng.uniform(.015,.985)
        sign=rng.choice((-1,1)); line=roof if sign<0 else floor
        y=_sample(line,x)+sign*rng.uniform(.012,.049)
        w=rng.uniform(.016,.054); d=rng.uniform(.021,.060)*sign
        points=[(x,y),(x+w*.30,y+d*.27),(x+w*.47,y+d*.59),(x+w,y+d)]
        cracks.append(points)
        if rng.random()<.4:
            cracks.append([points[2],(x+w*.65,y+d*.30),(x+w*1.16,y+d*.45)])
        if rng.random()<.36:
            veins.append([(a,b+sign*.0025) for a,b in points])
    art.shade(layer,_mask(art,lambda pen:[pen.line(c,.0015) for c in cracks])*mask,.28)
    art.light(layer,_mask(art,lambda pen:[pen.line(c,.0018) for c in veins])*mask,lit,.22)
    art.light(layer,art.rim(mask,.003,.001,.35)*mask,lit,.22)
    art.grain(layer,'rock grains',1.4)
    return layer,roof,floor


def _crystal(art, layer, pen, x, y, height, sign, colour, tag, rock_colour):
    """Draw a cluster on the surface. Each prism has a tip and three faces."""
    rng = art.rand(tag)
    # A small host-rock shoulder covers the roots of the crystals.
    base = [(x-height*.47,y+sign*height*.04),(x-height*.28,y+sign*height*.22),
            (x+height*.15,y+sign*height*.25),(x+height*.48,y+sign*height*.035),
            (x+height*.38,y-sign*height*.13),(x-height*.42,y-sign*height*.14)]
    art.light(layer,art.spot(x,y+sign*height*.26,height*1.9,2),colour,.14)
    def polygon(points, rgb):
        pen.polygon([(u*art.n,v*art.n) for u,v in points],fill=(*rgb,255))
    polygon(base,rock_colour)
    # Compose each small solid prism in depth order, so faces never show
    # through a nearer crystal. The point is the top of the crystal.
    prisms=[]
    for off,h,lean in ((-.29,.48,-.58),(.26,.61,.53),(-.06,.97,-.08),(.19,.76,.27),(-.21,.62,-.35)):
        bx=x+off*height; by=y+sign*height*.09
        length=h*height*rng.uniform(.88,1.08)
        ux,uy=math.sin(lean),sign*math.cos(lean)
        nx,ny=abs(uy),-ux*sign
        w=length*rng.uniform(.11,.18)
        def pt(t,s):return (bx+ux*length*t+nx*w*s,by+uy*length*t+ny*w*s)
        a,b,c=pt(0,-1),pt(0,.0),pt(0,1)
        d,e,f=pt(.76,-1),pt(.85,0),pt(.76,1)
        tip=pt(1,0)
        prisms.append(([(a,d,e,b),(b,e,f,c),(d,tip,e),(e,tip,f)], (a,d,tip,f,c)))
    for faces,silhouette in prisms:
        # Draw the faces in order into one mineral painting.
        polygon(silhouette,scale(colour,.46))
        for face,factor in zip(faces,(.87,.51,1.12,.70)):
            polygon(face,scale(colour,factor))
        a,b,c,d=faces[0]
        pen.line([(a[0]*art.n,a[1]*art.n),(b[0]*art.n,b[1]*art.n)],
                 fill=(*mix(colour,(220,232,244),.34),255),width=max(1,round(art.n*.0012)))
    # Irregular chips cover the bases of the prisms. Each chip has an
    # attached lit face, and shares the colour of the parent bed.
    for i in range(6):
        u=x+height*(-.39+i*.15)+rng.uniform(-.025,.025)*height
        v=y-sign*height*rng.uniform(.015,.10)
        w=height*rng.uniform(.075,.15); h=height*rng.uniform(.08,.16)
        a=(u-w,v); b=(u-w*.57,v+sign*h*.8)
        c=(u+w*.36,v+sign*h); d=(u+w,v-sign*h*.1)
        e=(u+w*.52,v-sign*h*.34)
        polygon([a,b,c,d,e],scale(rock_colour,rng.uniform(.83,1.14)))
        polygon([a,b,c,(u,v+sign*h*.16)],mix(rock_colour,colour,.15))


def _mushrooms(art,layer,floor):
    rng=art.rand('cave fungi')
    stems=[]; caps=[]; gills=[]; spots=[]
    for x in (.365,.39,.52,.545,.57,.695):
        y=_sample(floor,x)+.006
        h=rng.uniform(.017,.033);w=h*rng.uniform(.46,.72)
        cx=x+rng.uniform(-.16,.16)*h;cy=y-h
        stems.append([(x-w*.14,y),(x+w*.14,y),(cx+w*.12,cy),(cx-w*.12,cy)])
        caps.append([(cx-w,cy+h*.09),(cx-w*.83,cy-h*.13),(cx-w*.43,cy-h*.35),
                     (cx+w*.08,cy-h*.42),(cx+w*.66,cy-h*.24),(cx+w,cy+h*.09),
                     (cx+w*.6,cy+h*.18),(cx-w*.55,cy+h*.17)])
        gills.append((cx,cy+h*.09,w*.85,h*.082))
        spots.extend((cx+rng.uniform(-.6,.6)*w,cy-rng.uniform(.10,.25)*h,h*.035) for _ in range(3))
    art.put(layer,_mask(art,lambda p:[p.poly(s) for s in stems]),(83,86,106))
    art.put(layer,_mask(art,lambda p:[p.poly(c) for c in caps]),(77,87,115))
    art.put(layer,_mask(art,lambda p:[p.ellipse(*g) for g in gills]),(103,139,150),.8)
    art.put(layer,_mask(art,lambda p:[p.ellipse(*s) for s in spots]),(125,144,153),.48)


def cave(layer_key: str, art: Art, p: dict) -> np.ndarray:
    if layer_key == 'sky':
        layer = art.opaque(art.ramp([(0.,p['black']),(.25,(36,40,65)),(.54,(61,71,96)),
                                     (.78,(37,41,69)),(1.,p['black'])]))
        # Folded bands continue across the distant wall, with a deep passage
        # in its centre. It is a recess, not an opening to the sky.
        warp=art.line_noise('deep folds',cells=5,octaves=4)
        beds=(art.v+.07*art.u+.055*(warp[None,:]-.5)+.016*np.sin(art.v*29+art.u*7))/.069
        phase=beds-np.floor(beds)
        art.shade(layer,1-smoothstep(0,.14,phase),.13)
        art.tint(layer,smoothstep(.17,.35,phase)-smoothstep(.47,.74,phase),(83,87,111),.23)
        # Larger discontinuities break up the layered beds.
        rng=art.rand('distant fractures')
        seams=[]
        for x in (.12,.34,.55,.78,.92):
            y=rng.uniform(.28,.43); lean=rng.uniform(-.07,.07)
            seam=[(x,y),(x+lean*.2,y+.065),(x+lean*.8,y+.13),
                  (x+lean,y+.21),(x+lean*.4,y+.32)]
            seams.append(seam)
        art.shade(layer,art.blur(_mask(art,lambda pen:[pen.line(s,.003) for s in seams]),1.8),.13)
        # The passage walls are layered irregular shapes rather than a door.
        recess=[(.13,.57),(.18,.41),(.27,.33),(.36,.35),(.43,.43),(.49,.59),(.45,.72),(.20,.74)]
        opening=_mask(art,lambda pen:pen.poly(recess))
        art.tint(layer,art.blur(opening,8.0),(30,37,62),.42)
        art.light(layer,art.spot(.34,.40,.29,1.8),p['glow'],.24)
        art.light(layer,art.spot(.30,.58,.25,2.4),p['glow'],.08)
        art.grain(layer,'distant rock',1.3)
        return layer
    if layer_key in ('far_backplate','near_background'):
        near=layer_key=='near_background'
        layer,roof,floor=_rock(art,near)
        if near:
            sites=((.205,-1,.083,(182,117,200)),(.315,-1,.050,(121,197,220)),
                   (.705,-1,.078,(174,108,190)),(.42,1,.068,(114,187,211)),(.92,1,.05,(124,193,216)))
            base=(39,40,60)
        else:
            sites=((.13,-1,.045,(109,164,191)),(.58,-1,.061,(116,165,195)),
                   (.80,-1,.048,(109,163,193)),(.68,1,.055,(106,155,187)))
            base=(62,64,87)
        minerals=Image.new('RGBA',(art.n,art.n))
        pen=blending_draw(minerals)
        for i,(x,sign,h,colour) in enumerate(sites):
            y=_sample(floor if sign<0 else roof,x)-sign*.009
            _crystal(art,layer,pen,x,y,h,sign,colour,('deposit',i),base)
        pixels=np.asarray(minerals,dtype=np.float32)
        art.put(layer,pixels[:,:,3]/255.,pixels[:,:,:3])
        for x,sign,h,colour in sites:
            y=_sample(floor if sign<0 else roof,x)-sign*.009
            art.glow(layer,art.spot(x,y+sign*h*.37,h*1.35,2),colour,.12)
        if near:
            _mushrooms(art,layer,floor)
        haze(art,layer,p['air'],.045 if near else .18,.63)
        return layer
    layer=art.blank()
    art.put(layer,fog(art,'low mineral mist',.73,.15),p['air'],.15)
    vignette(art,layer,p['black'],.23)
    return layer
