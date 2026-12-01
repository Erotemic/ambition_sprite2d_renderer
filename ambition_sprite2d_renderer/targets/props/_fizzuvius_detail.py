"""Shared rock-candy and soda details for the Fizzuvius rooms.

All ornament lies inside the supplied rock face. The caller owns the walk
line and outline; this helper does not introduce new traversal surfaces.
"""

from ._town_kit import box

DARK = (62, 43, 55)
BASE = (119, 70, 81)
ROSE = (160, 86, 94)
AMBER = (219, 147, 113)
PALE = (249, 204, 155)
SHADOW = (91, 53, 70)
SODA = (109, 187, 177)
FOAM = (205, 234, 198)


def candy_rock(c, outline, left, right, top, depth, crest):
    """Layer fractured candy strata and embedded angular sugar prisms."""
    width = right - left
    rng = c.rand("candy rock", left, top)
    def point(u, v):
        return (left + width*u, top + depth*v)

    # The outline and level top edge remain authoritative. Clip the irregular
    # fracture fields to that silhouette rather than extending the walk line.
    face = c.mask(lambda p: p.poly(outline))
    c.put(face, DARK)
    def paint(draw, color, opacity=1.0):
        c.put(c.mask(draw) * face, color, opacity)

    breaks = [0.04, 0.24+rng.uniform(-.035,.035),
              0.48+rng.uniform(-.05,.05), 0.70+rng.uniform(-.04,.04), .96]
    seam = [point(u, rng.uniform(.22,.39)) for u in breaks]
    low = [point(u, rng.uniform(.70,.98)) for u in breaks]
    paint(lambda p:p.poly([point(0,.0),point(1,.0),point(.96,.18),*reversed(seam),point(.02,.17)]),BASE)
    paint(lambda p:p.poly([point(.03,.09),*seam,point(.96,.18),*reversed(low)]),SHADOW)
    paint(lambda p:p.poly([seam[0],seam[1],low[1],low[0]]),ROSE)
    paint(lambda p:p.poly([seam[1],seam[2],low[2],low[1]]),BASE)
    paint(lambda p:p.poly([seam[2],seam[3],low[3],low[2]]),ROSE)
    paint(lambda p:p.poly([seam[3],seam[4],low[4],low[3]]),BASE)
    paint(lambda p:p.line(seam,1.5),AMBER,.58)
    paint(lambda p:p.line([point(.08,.13),point(.27,.16),point(.43,.10),point(.67,.16),point(.9,.12)],1.2),PALE,.66)

    # A few embedded six-sided prisms: broad faces, narrower shadow faces,
    # and bright bevels. Their sizes and lean vary with the rock's shape.
    # Crystal growth follows an irregular seam, with one dominant shard
    # and smaller neighboring shards. The repeated platforms must not look
    # like identical gemstones mounted in jewelry settings.
    prisms=[]
    cluster=rng.uniform(.34,.51)
    locations=[cluster-.12,cluster,cluster+.12]
    if width>=144:
        locations.append(rng.uniform(.68,.80))
    palettes=[((174,91,98),(208,123,115),(235,170,144)),
              ((191,108,105),(224,153,119),(249,199,153)),
              ((155,78,99),(188,111,119),(222,157,150))]
    for i,u in enumerate(locations):
        u+=rng.uniform(-.04,.04)
        x=left+width*u; y=top+depth*rng.uniform(.40,.60)
        w=min(width*.075,depth*.22)*rng.uniform(.58,1.15)
        h=depth*rng.uniform(.17,.33); lean=w*rng.uniform(-1.0,1.0)
        if i==1:
            h=depth*rng.uniform(.30,.42); w*=1.18
        a=(x-w,y-h*.45); b=(x+lean,y-h); d=(x+w,y-h*.30)
        e=(x+w*.70+lean*.3,y+h*.68); f=(x+lean*.3,y+h); g=(x-w*.72,y+h*.50)
        axis=(x+lean*.35,y-h*.22)
        prisms.append((a,b,d,e,f,g,axis,rng.randrange(len(palettes))))
    paint(lambda p:[p.poly([a,b,d,e,f,g]) for a,b,d,e,f,g,axis,k in prisms],DARK)
    for k,(mid,light,bevel) in enumerate(palettes):
        group=[shard for *shard,index in prisms if index==k]
        if not group:
            continue
        paint(lambda p:[p.poly([a,b,axis,f,g]) for a,b,d,e,f,g,axis in group],mid)
        paint(lambda p:[p.poly([b,d,e,f,axis]) for a,b,d,e,f,g,axis in group],light)
        paint(lambda p:[p.poly([a,b,axis]) for a,b,d,e,f,g,axis in group],bevel)
        paint(lambda p:[p.line([b,axis,f],.95) for a,b,d,e,f,g,axis in group],bevel,.85)
        paint(lambda p:[p.line([g,f,e],1.1) for a,b,d,e,f,g,axis in group],SHADOW,.8)

    # Chipped sugar grains are clustered along the irregular vein rather
    # than uniformly spaced along a decorative border.
    grains=[(left+width*rng.uniform(.07,.93),top+depth*rng.uniform(.09,.28),rng.uniform(.85,2.1))
            for _ in range(19)]
    paint(lambda p:[p.poly([(x-r,y),(x,y-r),(x+r,y),(x,y+r)]) for x,y,r in grains],PALE,.58)
    c.put(c.mask(box(left,top,right,top+3)),crest)


def soda_bubbles(c, bubbles, opacity=.8):
    """Batched bubble outlines, glints and pale crescent highlights."""
    c.put(c.mask(lambda p:[p.ring(x,y,r,max(.85,min(1.5,r*.26))) for x,y,r in bubbles]),SODA,opacity)
    c.put(c.mask(lambda p:[p.line([(x-r*.72,y-r*.36),(x-r*.40,y-r*.74),(x+r*.02,y-r*.83)],.95) for x,y,r in bubbles]),FOAM,opacity)
    c.put(c.mask(lambda p:[p.ellipse(x-r*.31,y-r*.45,.65,.5) for x,y,r in bubbles]),FOAM,opacity)


def sign_trim(c, left, right, top, bottom, accent):
    """Narrow painted borders and inset fasteners, leaving text clear."""
    c.put(c.mask(box(left+2,bottom-3,right-2,bottom)),BASE)
    c.put(c.mask(lambda p:[p.rect(x,top+4,x+2,bottom-4) for x in (left+2,right-4)]),SHADOW)
    c.put(c.mask(lambda p:[p.ellipse(x,y,1.35) for x in (left+4,right-4) for y in (top+5,bottom-5)]),accent)
