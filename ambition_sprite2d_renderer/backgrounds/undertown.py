"""Undertown: an old municipal interceptor, seen through its vaulted bays.

The masonry, recessed collectors, maintenance mains and near vault are drawn
on separate panels. All coordinates are normalized to the existing parallax
contract; no scenery is intended to be a traversable platform or ladder.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import Art, Pen, scale, smoothstep
from ._scenery_canvas import SceneryCanvas

UNDERTOWN = {
    'deep': (13, 24, 26),
    'brick': (87, 66, 51),
    'brick_light': (143, 113, 79),
    'air': (44, 73, 69),
    'moss': (66, 94, 59),
    'water': (78, 154, 127),
    'amber': (244, 182, 102),
    'day': (156, 204, 197),
    'iron': (26, 35, 34),
    'iron_light': (88, 104, 91),
}
P = UNDERTOWN


def _ellipse_arc(cx, spring, rx, ry, start=180., end=360., steps=36):
    return [(cx + rx*math.cos(math.radians(a)),
             spring + ry*math.sin(math.radians(a)))
            for a in np.linspace(start, end, steps+1)]


def _opening(pen: Pen, cx, spring, rx, ry, bottom, value=255):
    pen.poly(_ellipse_arc(cx, spring, rx, ry) +
             [(cx+rx, bottom), (cx-rx, bottom)], value)


def _arch_blocks(pen: Pen, joints: Pen, cx, spring, rx, ry, thickness,
                 rng, count=19):
    """Voussoirs fit the elliptical vault; mortar follows their radial joints."""
    for k in range(count):
        a = 180 + 180*k/count
        b = 180 + 180*(k+1)/count
        outer = _ellipse_arc(cx, spring, rx+thickness, ry+thickness, a+.65, b-.65, 5)
        inner = _ellipse_arc(cx, spring, rx, ry, b-.65, a+.65, 5)
        pen.poly(outer+inner, rng.randint(125, 235))
        joints.line([_ellipse_arc(cx, spring, rx, ry, a, a, 1)[0],
                     _ellipse_arc(cx, spring, rx+thickness, ry+thickness, a, a, 1)[0]], .0016)
    joints.line(_ellipse_arc(cx,spring,rx,ry), .0020)
    joints.line(_ellipse_arc(cx,spring,rx+thickness,ry+thickness), .0015)


def _brickwork(art, tag, width, height, mortar=.0012):
    """A staggered masonry bond, with per-brick color and chipping variation."""
    rng = art.rand(tag)
    tones, tp = art.drawing()
    seams, sp = art.drawing()
    chips, cp = art.drawing()
    for row in range(-1, math.ceil(1/height)+1):
        y = row*height
        for col in range(-2, math.ceil(1/width)+2):
            x = (col + .5*(row%2))*width
            x0, x1 = x+mortar, x+width-mortar
            y0, y1 = y+mortar, y+height-mortar
            # Chamfered irregular brick corners, rather than perfect grid cells.
            bevel = min(width,height)*rng.uniform(.055,.12)
            tp.poly([(x0+bevel,y0),(x1-bevel,y0),(x1,y0+bevel),
                     (x1,y1-bevel),(x1-bevel,y1),(x0+bevel,y1),
                     (x0,y1-bevel),(x0,y0+bevel)],rng.randint(65,245))
            sp.line([(x0,y1),(x1,y1)],mortar*1.5,rng.randint(135,255))
            sp.line([(x1,y0),(x1,y1)],mortar,rng.randint(110,215))
            if rng.random()<.12:
                w = rng.uniform(.10,.38)*width
                u = rng.uniform(x0,max(x0,x1-w))
                cp.poly([(u,y0),(u+w,y0),(u+w*.48,y0+height*.17)],rng.randint(80,180))
    return tuple(art.mask_of(im) for im in (tones,seams,chips))


def _masonry(art, layer, mask, tag, base, top, width, height):
    tones, seams, chips = _brickwork(art,tag,width,height)
    grain = art.noise(tag+' surface',cells=16,octaves=4)
    shade = .67 + .45*tones + .22*grain
    paint = art.ramp([(0,scale(base,.67)),(.34,top),(.54,base),(.78,scale(base,.65)),(1,scale(base,.50))])
    paint *= shade[:,:,None]
    art.put(layer,mask,paint)
    art.shade(layer,seams*mask,.27)
    # Small relief at each brick edge, entirely inside the masonry.
    art.light(layer,art.rim(tones,.0012,.0010,.15)*mask,(170,132,90),.17)
    art.shade(layer,art.rim(tones,-.0012,-.0015,.15)*mask,.16)
    art.shade(layer,chips*mask,.18)
    art.light(layer,art.rim(mask,.002,.003,.35)*mask,P['day'],.13)
    art.shade(layer,art.rim(mask,-.003,-.004,.5)*mask,.28)


def _ripples(art, layer, mask, y, depth, tag, strength=.6):
    rng = art.rand(tag)
    image, pen = art.drawing()
    for _ in range(230):
        v = rng.uniform(y,y+depth)
        t = (v-y)/depth
        u = rng.uniform(-.03,1.03)
        length = rng.uniform(.009,.040)*(.45+.95*t)
        pen.line([(u-length/2,v),(u+length/2,v)],rng.uniform(.0006,.0016),rng.randint(50,170))
    art.light(layer, art.mask_of(image, .35)*mask,P['water'],strength)


# Larger collector in the center, smaller drains to either side. These are
# deliberately not equally spaced or identical in size.
COLLECTORS = ((.139,.538,.095,.122),(.470,.522,.173,.203),(.862,.55,.107,.140))


def _tunnel_lining(art, layer, cutouts):
    """Receding barrel-vault ribs and mortar lines inside the collectors.

    Each cross section follows the opening and shrinks toward a displaced
    vanishing arch. The interior stays much darker than the facade.
    """
    ribs,rp=art.drawing()
    seams,sp=art.drawing()
    rng=art.rand('tunnel lining')
    for cx,s,rx,ry in COLLECTORS:
        dx = -.025 if cx>.7 else .018
        def cross(t):
            return cx+dx*t,s+.018*t,rx*(1-.45*t),ry*(1-.38*t)
        for t in (.18,.40,.63,.82,1.):
            u,v,w,h=cross(t)
            rp.line(_ellipse_arc(u,v,w,h),.003*(1-.5*t),int(175*(1-.65*t)))
            for sign in (-1,1):
                rp.line([(u+sign*w,v),(u+sign*w,.634)],.0025*(1-.5*t),int(145*(1-.65*t)))
        for angle in np.linspace(185,355,15):
            pts=[]
            for t in np.linspace(0,1,12):
                u,v,w,h=cross(t)
                pts.append((u+w*math.cos(math.radians(angle)),v+h*math.sin(math.radians(angle))))
            sp.line(pts,.0015,rng.randint(80,180))
        # The lines on the vertical sides continue toward the tunnel mouth.
        for sign in (-1,1):
            for frac in (.20,.44,.68,.88):
                sp.line([(cx+sign*rx,s+frac*(.634-s)),
                         (cx+dx+sign*rx*.55,s+.018+frac*(.634-s-.018))],.0015,130)
    art.light(layer,art.mask_of(ribs,.35)*cutouts,(117,134,108),.17)
    art.shade(layer,art.mask_of(seams,.25)*cutouts,.34)


def _wall_lanterns(art, layer, wall, channel):
    """A pair of low-intensity lanterns between the collector mouths."""
    housings,hp=art.drawing()
    glass,gp=art.drawing()
    cages,cp=art.drawing()
    positions=((.270,.550),(.704,.447))
    for x,y in positions:
        # Wall bracket with a cap, glass chamber and bottom finial.
        hp.line([(x-.014,y-.011),(x-.014,y-.026),(x+.001,y-.026),(x+.001,y-.017)],.0038)
        hp.poly([(x-.012,y-.012),(x-.008,y-.021),(x+.008,y-.021),(x+.012,y-.012)])
        hp.rect(x-.011,y+.010,x+.011,y+.014)
        hp.poly([(x-.004,y+.014),(x+.004,y+.014),(x,y+.020)])
        gp.poly([(x-.010,y-.011),(x+.010,y-.011),(x+.007,y+.010),(x-.007,y+.010)])
        for u in (-.009,0,.009):
            cp.line([(x+u,y-.011),(x+u*.75,y+.010)],.0015)
        art.light(layer,art.spot(x,y,.12,2.1,squash=.86)*wall,P['amber'],.28)
    art.put(layer,art.mask_of(housings),(38,38,31))
    gm=art.mask_of(glass)
    art.put(layer,gm,(168,132,76))
    art.light(layer,gm,P['amber'],.28)
    art.put(layer,art.mask_of(cages),(56,52,36))
    # Reflected highlights are fragmented horizontally by the water texture.
    ripple=art.noise('lantern reflection',cells=27,octaves=3,stretch=9)
    for x,y in positions:
        gleam=art.spot(x,.688,.13,1.7,squash=.26)*channel
        art.light(layer,gleam*smoothstep(.36,.83,ripple),P['amber'],.27)


def _reflect_wall(art,layer,waterline):
    """Reflect the completed back wall on its own continuous water plane."""
    start = int(math.ceil(waterline*(art.n-1)))
    rows = np.arange(start,art.n,dtype=np.float32)[:,None]
    cols = np.arange(art.n,dtype=np.float32)[None,:]
    depth = (rows-start)/(art.n-1)
    # Compress the wall reflection vertically, and break it into subtly
    # displaced horizontal strips instead of mirrored perfect silhouettes.
    yy = np.clip(np.rint(start-1-(rows-start)*1.55),0,start-1).astype(np.intp)
    ripple = art.noise('reflected surface',cells=23,octaves=3,stretch=5.)[start:]
    offset = (ripple-.5)*(.010+.045*depth)*art.n
    xx = np.clip(np.rint(cols+offset),0,art.n-1).astype(np.intp)
    reflected = layer[yy,xx,:3].copy()
    target = layer[start:,:,:3]
    attenuation = np.clip(.42-depth*1.2,.035,.42)*(.70+.30*ripple)
    # Desaturate toward the water's natural hue.
    reflected *= np.array([.67,.88,.82],dtype=np.float32)
    target[:] = target*(1-attenuation[:,:,None])+reflected*attenuation[:,:,None]


def collector_wall(art):
    layer = art.opaque(art.ramp([(0,P['deep']),(.35,(34,48,45)),(.53,(19,38,39)),
                                 (.65,(41,75,67)),(1,P['deep'])]))
    openings, op = art.drawing()
    for cx,s,rx,ry in COLLECTORS:
        _opening(op,cx,s,rx,ry,.68)
    cutouts = art.mask_of(openings)
    # Shade the passage *within this panel*. Do not create a black cutout
    # that depends on an aperture in another independently moving layer.
    # Deeper barrel-vault cross sections gradually darken toward the recess.
    for cx,s,rx,ry in COLLECTORS:
        offset = -.025 if cx>.7 else .018
        for t in np.linspace(.06,1.,20):
            recess,rp=art.drawing()
            _opening(rp,cx+offset*t,s+.018*t,rx*(1-.53*t),ry*(1-.48*t),.655)
            m=art.mask_of(recess,.7)*cutouts
            art.shade(layer,m,.048)
        # Irregular moisture on the tunnel's sides; no detached glow.
        art.light(layer,art.spot(cx-rx*.48,s-.015,ry*.78,1.5,squash=.62)*cutouts,
                  (87,125,103),.27)
    _tunnel_lining(art,layer,cutouts)
    art.shade(layer,art.rim(cutouts,.008,.011,2.0)*cutouts,.46)
    art.shade(layer,art.noise('distant tunnel stone',cells=18,octaves=4)*cutouts,.22)
    art.light(layer,cutouts*art.band(.616,.115,1.2),P['water'],.18)
    # A low continuous water channel, not a walkable platform.
    channel = (art.v>=.634).astype(np.float32)
    paint = art.ramp([(0,(34,61,57)),(.634,(34,61,57)),(.67,(28,50,48)),(.74,(24,43,42)),(1,P['deep'])])
    art.put(layer,channel,paint)
    art.light(layer,channel*art.band(.643,.022,1.5),P['water'],.12)
    # Reflect the dark tunnel mouths, then break the reflection with ripples.
    waviness=art.noise('water disturbance',cells=19,octaves=4,stretch=7)
    for cx,s,rx,ry in COLLECTORS:
        reflected=art.spot(cx,.637,.17,1.4,squash=rx/.17)*channel
        art.shade(layer,reflected*(.30+.7*waviness),.40)
    art.light(layer,channel*art.band(.675,.105,1.7)*waviness,P['water'],.14)
    _ripples(art,layer,channel,.635,.29,'collector water',.45)
    # Wall is above the waterline and is cut through by the arched mouths.
    wall = (1-cutouts)*(art.v<.634)
    _masonry(art,layer,wall,'distant bond',P['brick'],(117,91,68),.034,.017)
    art.shade(layer,art.noise('damp brick',cells=4,octaves=5)*wall,.29)
    art.tint(layer,smoothstep(.42,.90,art.noise('brick warmth',cells=9,octaves=3))*wall,(115,79,58),.22)
    art.tint(layer,art.noise('algae',cells=12,octaves=4)*wall*art.band(.61,.105,1),P['moss'],.5)
    # A continuous cut-stone plinth at the waterline; terminate it at the
    # mouths on this same panel. Never align an edge across parallax layers.
    plinth,pp=art.drawing()
    pp.rect(-.02,.603,1.02,.634)
    pm=art.mask_of(plinth)*wall
    _masonry(art,layer,pm,'waterline stone',(61,59,43),(84,79,57),.073,.015)
    art.light(layer,art.band(.605,.0024,1.0)*pm,(147,129,88),.25)
    art.shade(layer,art.band(.631,.004,1.0)*pm,.32)
    # Arch rings and plinth courses: their surface follows the same wall plane.
    blocks,bp=art.drawing()
    joints,jp=art.drawing()
    rng=art.rand('collector voussoirs')
    for cx,s,rx,ry in COLLECTORS:
        thickness=.018 if rx<.13 else .026
        _arch_blocks(bp,jp,cx,s,rx,ry,thickness,rng,count=17 if rx<.13 else 25)
        for side in (-1,1):
            x0,x1=sorted((cx+side*rx,cx+side*(rx+thickness)))
            for row in range(5):
                y=s+row*(.634-s)/5
                bp.rect(x0,y+.001,x1,y+(.634-s)/5-.001,rng.randint(140,230))
                jp.line([(x0,y),(x1,y)],.0016)
        jp.line([(cx-rx-thickness,s),(cx-rx-thickness,.634)],.002)
        jp.line([(cx+rx+thickness,s),(cx+rx+thickness,.634)],.002)
    bm=art.mask_of(blocks)
    art.tint(layer,bm,P['brick_light'],.54)
    art.shade(layer,art.mask_of(joints),.44)
    # Light on the projecting stone lip and a dark inner mortar joint.
    lip,lp=art.drawing()
    for cx,s,rx,ry in COLLECTORS:
        thickness=.018 if rx<.13 else .026
        lp.line(_ellipse_arc(cx,s,rx+thickness*.84,ry+thickness*.84,190,345),.0016)
        lp.line([(cx-rx-thickness*.8,s),(cx-rx-thickness*.8,.601)],.0015)
    art.light(layer,art.mask_of(lip)*wall,(186,153,108),.33)
    # Water stains run down beneath individual mortar joints.
    streaks,sp=art.drawing()
    for _ in range(72):
        x=rng.uniform(0,1); y=rng.uniform(.26,.60)
        sp.line([(x,y),(x+rng.uniform(-.002,.002),min(.633,y+rng.uniform(.018,.10)))],
                rng.uniform(.0007,.0024),rng.randint(30,135))
    art.shade(layer,art.mask_of(streaks,1)*wall,.44)
    # Recessed sluice grille: thick frame, uprights, two cross rails,
    # diagonal struts and rivets, all clipped to the collector mouth.
    grille,gp=art.drawing()
    bolts,bp=art.drawing()
    cx,s,rx,ry=COLLECTORS[-1]
    gp.line(_ellipse_arc(cx,s,rx*.91,ry*.91),.006)
    for side in (-1,1):
        gp.line([(cx+side*rx*.91,s),(cx+side*rx*.91,.634)],.006)
    for k in range(-4,5):
        x=cx+k*.020
        top=s-ry*.91*math.sqrt(max(0,1-((x-cx)/(rx*.91))**2))
        gp.line([(x,top),(x,.634)],.0045)
    for y in (.527,.587,.622):
        gp.line([(cx-rx*.91,y),(cx+rx*.91,y)],.006)
        for k in range(-4,5):
            bp.ellipse(cx+k*.020,y,.0017)
    gp.line([(cx-rx*.87,.527),(cx+rx*.87,.622)],.004)
    gp.line([(cx+rx*.87,.527),(cx-rx*.87,.622)],.004)
    mask=art.mask_of(grille)*cutouts
    art.put(layer,mask,(23,35,33))
    art.light(layer,art.rim(mask,.0015,.002,.15)*mask,P['iron_light'],.46)
    art.put(layer,art.mask_of(bolts)*mask,(63,71,59))
    # Street light filters down at two openings in the overhead vault.
    art.light(layer,art.spot(.23,.35,.24,1.8,squash=.61),P['day'],.12)
    art.light(layer,art.spot(.74,.37,.25,1.8,squash=.59),P['day'],.09)
    _wall_lanterns(art,layer,wall,channel)
    _reflect_wall(art,layer,.634)
    _ripples(art,layer,channel,.635,.29,'reflected ripples',.34)
    art.grain(layer,'brick grain',.65)
    return _join_edge_material(layer)


def stone_vaults(art):
    layer=art.blank()
    # One broad near vault frames the center, with heavy piers at the sides.
    # Its arch is shallow and spans most of the panel; this is not a repeat
    # of the three distant collector openings.
    cx,s,rx,ry=.50,.515,.315,.237
    image,pen=art.drawing()
    pen.rect(0,0,1,1)
    _opening(pen,cx,s,rx,ry,1.,0)
    # The side passages straddle the tile boundary. Sample their common
    # profile with symmetric integer pixel distances; independent polygon
    # clipping at x=0 and x=1 can differ by a subpixel at native resolution.
    mask=art.mask_of(image).copy()
    cols=np.arange(art.n)
    dx=np.minimum(cols,cols[::-1]).astype(np.float32)/(art.n-1)
    rx,ry,spring=.135,.190,.525
    arch=spring-ry*np.sqrt(np.maximum(0.,1.-(dx/rx)**2))
    side=(dx[None,:]<=rx)&(art.v>=arch[None,:])
    mask[side]=0.
    _masonry(art,layer,mask,'near bond',(47,42,32),(76,61,44),.054,.025)
    art.shade(layer,mask*art.band(.19,.28,1.6),.27)
    art.tint(layer,mask*art.noise('near damp',cells=9,octaves=4)*art.band(.62,.20,1.5),P['moss'],.52)
    blocks,bp=art.drawing()
    joints,jp=art.drawing()
    rng=art.rand('near vault masonry')
    _arch_blocks(bp,jp,cx,s,rx,ry,.040,rng,23)
    # Raised stone imposts and segmented jamb blocks.
    for side in (-1,1):
        lo,hi=sorted((cx+side*rx,cx+side*(rx+.043)))
        for k in range(10):
            y=s+k*.028
            bp.rect(lo,y+.001,hi,y+.027,rng.randint(120,235))
            jp.line([(lo,y),(hi,y)],.0018)
        bp.rect(lo-.008,s-.014,hi+.008,s+.005,225)
        jp.line([(lo-.008,s+.005),(hi+.008,s+.005)],.0025)
        for y in (.655,.672):
            bp.rect(lo-.008,y,hi+.008,y+.011,185)
    bm=art.mask_of(blocks)*mask
    art.tint(layer,bm,(103,85,61),.58)
    art.shade(layer,art.mask_of(joints)*mask,.36)
    art.shade(layer,art.rim(mask,-.007,.005,.9)*mask,.44)
    # The edge band belongs to the pier, not the air or distant tunnel.
    band,bd=art.drawing()
    bd.line(_ellipse_arc(cx,s,rx+.004,ry+.004),.004)
    bd.line(_ellipse_arc(cx,s,rx+.040,ry+.040),.003)
    for side in (-1,1):
        bd.line([(cx+side*(rx+.004),s),(cx+side*(rx+.004),1.)],.004)
        bd.line([(cx+side*(rx+.040),s),(cx+side*(rx+.040),1.)],.003)
    art.light(layer,art.mask_of(band)*mask,(152,121,78),.22)
    art.grain(layer,'near limestone grain',1.1)
    # A few boxed lanterns on the pier faces: actual housings, rather than
    # floating lights. They're dim enough to sit behind character art.
    housing,hp=art.drawing()
    glass,gp=art.drawing()
    cage,cp=art.drawing()
    positions=(.146,.855)
    for x in positions:
        y=.460
        hp.rect(x-.006,y-.039,x+.006,y-.014)
        hp.poly([(x-.018,y-.014),(x-.012,y-.026),(x+.012,y-.026),(x+.018,y-.014)])
        hp.rect(x-.014,y+.017,x+.014,y+.023)
        gp.rect(x-.011,y-.013,x+.011,y+.017)
        for u in (x-.011,x,x+.011):
            cp.line([(u,y-.013),(u,y+.017)],.0021)
    art.put(layer,art.mask_of(housing),(36,39,33))
    art.put(layer,art.mask_of(glass),(137,105,62))
    art.light(layer,art.mask_of(glass)*art.band(.458,.026,1.),P['amber'],.33)
    art.put(layer,art.mask_of(cage),(52,47,34))
    for x in positions:
        art.light(layer,art.spot(x,.46,.105,2.0,squash=.92)*mask,P['amber'],.30)
    return _join_edge_material(layer)


def _join_edge_material(layer: np.ndarray) -> np.ndarray:
    """Match weathering across the edge of the repeating stone courses.

    The masonry/arch silhouettes are already periodic. Only the RGB of a
    narrow seam gutter is blended toward its opposite edge: no alpha is
    changed and the body of each masonry bay keeps its authored texture.
    """
    n=layer.shape[1]
    width=max(4,int(.025*n))
    # Equal edge-facing material samples over several native-filter pixels.
    target=(layer[:,:width,:3]+layer[:,-width:,:3][:,::-1])*.5
    t=np.linspace(1.,0.,width,dtype=np.float32)
    weight=(t*t*(3-2*t))[None,:,None]
    layer[:,:width,:3]=layer[:,:width,:3]*(1-weight)+target*weight
    layer[:,-width:,:3]=layer[:,-width:,:3]*(1-weight[:,::-1])+target[:,::-1]*weight[:,::-1]
    return layer


def utility_mains(art: Art) -> np.ndarray:
    """Continuous iron service mains and their own attached valve branches."""
    # The original offset pipes crossed the two seams at different heights.
    # Use uninterrupted matched headers and self-contained branches instead.
    c=SceneryCanvas(art)
    dark=(22,32,31); iron=(48,62,57); rim=(98,113,94)
    for y,h in ((.314,.026),(.373,.014)):
        c.rail(y-.004,h+.008,dark,dark,dark)
        c.rail(y,h,iron,rim,dark)
        c.rail(y+h*.22,h*.16,(65,80,69),(78,91,76),iron)
        for x in (.06,.169,.311,.478,.659,.786,.936):
            c.rect(x-.005,y-.005,x+.005,y+h+.005,(73,82,67))
            c.line([(x-.003,y-.002),(x-.003,y+h+.002)],rim,.0015)
    # Downward branch risers reach the lower offscreen foundation, with
    # spoked isolation wheels and clamps on the same depth plane.
    for x,y,r in ((.184,.340,.018),(.583,.387,.013),(.832,.340,.017)):
        c.rect(x-r*.58,y,x+r*.58,1.02,dark)
        c.rect(x-r*.4,y,x+r*.4,1.02,iron)
        c.line([(x-r*.24,y),(x-r*.24,1.02)],rim,.002)
        c.rect(x-r,y-.009,x+r,y+.008,(69,78,65))
        for yy in (.536,.694,.839):
            c.rect(x-r*.84,yy-.006,x+r*.84,yy+.006,(69,78,65))
            c.line([(x-r*.69,yy-.003),(x+r*.69,yy-.003)],rim,.0016)
        yy=.47 if r>.015 else .52
        c.oval(x,yy,r*.95,r*.95,(55,65,55))
        # An actual rim plus spokes: clear space remains between the spokes.
        for i in range(6):
            a=math.tau*i/6
            c.line([(x,yy),(x+r*1.34*math.cos(a),yy+r*1.34*math.sin(a))],(122,99,60),.0023)
        points=[(x+r*1.34*math.cos(a),yy+r*1.34*math.sin(a)) for a in np.linspace(0,math.tau,36)]
        c.line(points,(122,99,60),.0032)
        c.oval(x,yy,.004,.004,(154,132,85))
    for x in (.097,.344,.710,.925):
        c.rect(x-.002,0,x+.002,.306,dark)
        c.rect(x-.012,.302,x+.012,.310,iron)
        c.rect(x-.012,.338,x+.012,.345,iron)
    layer=c.layer()
    art.grain(layer,'iron grain',.6)
    return layer


def stone_piers(art: Art) -> np.ndarray:
    """More open utility passage: independent piers with a continuous soffit."""
    layer=art.blank()
    image,pen=art.drawing()
    pen.rect(-.02,0,1.02,.293)
    columns=((.125,.035),(.397,.042),(.695,.031),(.885,.028))
    for x,half in columns:
        pen.rect(x-half,.279,x+half,1.02)
        pen.poly([(x-half-.022,.283),(x+half+.022,.283),
                  (x+half,.365),(x-half,.365)])
        pen.rect(x-half-.009,.708,x+half+.009,1.02)
    mask=art.mask_of(image)
    _masonry(art,layer,mask,'stone arcade',(46,47,38),(77,69,48),.048,.026)
    joints,jp=art.drawing()
    cap,cp=art.drawing()
    for x,half in columns:
        for yy in (.357,.705,.733):
            cp.rect(x-half-.006,yy,x+half+.006,yy+.011)
        jp.line([(x-half+.003,.371),(x-half+.003,.70)],.002)
        jp.line([(x+half-.003,.371),(x+half-.003,.70)],.002)
    art.tint(layer,art.mask_of(cap)*mask,(118,99,65),.41)
    art.shade(layer,art.mask_of(joints)*mask,.33)
    art.tint(layer,art.noise('pier dampness',cells=9,octaves=4)*mask*art.band(.68,.25,1.5),P['moss'],.46)
    art.grain(layer,'stone arcade grain',.6)
    return _join_edge_material(layer)


def foreground_rail(art: Art) -> np.ndarray:
    """A sparse solid overhead service pipe, attached clamps and no veil."""
    c=SceneryCanvas(art)
    c.rail(.332,.014,(30,39,35),(61,72,54),(18,26,24))
    for x in (.095,.292,.502,.763,.921):
        c.rect(x-.002,0,x+.002,.329,(26,34,29))
        c.rect(x-.011,.326,x+.011,.354,(43,48,37))
        c.rect(x-.008,.333,x+.008,.350,(55,61,44))
    return c.layer()


def dry_service_wall(art: Art) -> np.ndarray:
    """A drier brick service tunnel, with inset doors and recessed drains.

    The dark recesses and their edges are on this opaque wall itself. A
    separate pipe or pier card can cross them at any horizontal offset.
    """
    layer=art.opaque(art.flat((51,49,39)))
    wall=np.ones((art.n,art.n),np.float32)
    _masonry(art,layer,wall,'dry wall bond',(84,72,54),(115,96,70),.043,.021)
    c=SceneryCanvas(art)
    dark=(28,34,31); stone=(97,84,60); iron=(53,64,55); rim=(111,113,81)
    # Alternating wide sealed utility bays and narrower arched vents, with
    # asymmetrical spacings and a long quiet stretch between groups.
    for x,half,top,kind in ((.113,.062,.432,0),(.267,.043,.482,1),
                           (.454,.070,.388,0),(.735,.052,.465,1),(.878,.056,.408,0)):
        spring=top+.056
        c.oval(x,spring,half+.009,.066,stone)
        c.rect(x-half-.009,spring,x+half+.009,.738,stone)
        c.oval(x,spring,half,.055,dark)
        c.rect(x-half,spring,x+half,.728,dark)
        for a in np.linspace(math.pi,math.tau,12):
            c.line([(x+(half+.009)*math.cos(a),spring+.066*math.sin(a)),
                    (x+half*math.cos(a),spring+.055*math.sin(a))],(52,49,37),.0016)
        if kind==0:
            c.rect(x-half+.006,spring+.008,x+half-.006,.728,iron)
            c.rect(x-half+.010,spring+.012,x+half-.010,.722,(40,48,42))
            c.rect(x-half+.015,spring+.019,x+half-.015,spring+.034,(65,72,57))
            c.line([(x,spring+.037),(x,.718)],dark,.002)
            for side in (-1,1):
                xx=x+side*half*.71
                for yy in (spring+.065,.693):
                    c.rect(xx-.006,yy-.003,xx+.006,yy+.005,rim)
            c.rect(x-.012,.632,x-.003,.638,rim)
            c.rect(x+.003,.632,x+.012,.638,rim)
        else:
            c.rect(x-half+.004,spring+.008,x+half-.004,.723,(23,33,30))
            for yy in np.linspace(spring+.018,.714,14):
                c.rect(x-half+.006,yy,x+half-.006,yy+.006,iron)
                c.line([(x-half+.008,yy),(x+half-.008,yy)],rim,.0012)
        c.rect(x-half-.009,.726,x+half+.009,.741,stone)
    c.rail(.741,.026,(70,68,51),(125,109,76),(40,43,34))
    c.rail(.264,.014,(69,65,48),(101,91,64),(45,45,34))
    detail=c.layer()
    art.put(layer,detail[:,:,3],detail[:,:,:3])
    for x in (.185,.592,.808):
        c=SceneryCanvas(art)
        y=.508
        c.rect(x-.012,y-.015,x+.012,y+.015,(43,44,33))
        c.rect(x-.008,y-.011,x+.008,y+.011,(157,119,62))
        c.rect(x-.001,y-.012,x+.001,y+.012,(63,55,39))
        lamp=c.layer()
        art.put(layer,lamp[:,:,3],lamp[:,:,:3])
        art.light(layer,art.spot(x,y,.095,2.,squash=.85),P['amber'],.20)
    art.grain(layer,'dry masonry grain',.6)
    return _join_edge_material(layer)
