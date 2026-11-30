"""The high road: distant folded stone, snow gullies and wooded shoulders."""
from __future__ import annotations

from .artkit import Art, mix, scale
from .fantasy_landscape import LandscapeBrush, fir
from .parts import cumulus, fog, haze, solid


def _massif(brush, rng, crest, valley, colour, snow):
    """Rock planes share the ridge's crest and converge into real valleys.

    Snow belongs to the upper gullies and ledges, not a detached white cap.
    """
    def broken(points, jag=.008):
        """Small irregular ledges on each long edge, with exact endpoints."""
        out=[points[0]]
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=max((dx*dx+dy*dy)**.5,1e-8)
            n=max(2,round(length/.026))
            for j in range(1,n):
                t=j/n
                off=rng.uniform(-jag,jag)
                out.append((a[0]+dx*t-dy/length*off,a[1]+dy*t+dx/length*off))
            out.append(b)
        return out

    ridge=broken(crest,.0035)
    brush.polygon([*ridge,(crest[-1][0],1),(crest[0][0],1)],colour)
    for i in range(1,len(crest)-1):
        a,b,c=crest[i-1:i+2]
        if b[1]>a[1] or b[1]>c[1]:
            continue
        x,y=b
        span=c[0]-a[0]
        foot=(valley+x*.23+rng.uniform(-.015,.015),rng.uniform(.76,.94))
        left=(x-span*.43,y+.22+rng.uniform(-.035,.03))
        right=(x+span*.53,y+.22+rng.uniform(-.025,.04))
        split=(x+span*.10,y+.12)
        # Contours extend along a series of eroded ribs and ledges; avoid
        # using uninterrupted, peak-to-base triangular faces.
        spine=broken([b,split,(split[0]-.009,split[1]+.11),
                       (foot[0]+.015,foot[1]-.13),foot],.007)
        left_edge=broken([a,left,(left[0]-.035,.81),foot],.005)
        right_edge=broken([c,right,(right[0]+.045,.80),foot],.006)
        pale=mix(colour,(192,207,204),.23)
        dark=scale(colour,.86)
        brush.polygon([a,b,*spine[1:],*left_edge[-2::-1]],pale)
        brush.polygon([b,c,*right_edge[1:],*spine[-2::-1]],dark)
        # Smaller rock planes peel away from the main ribs, meeting the
        # weathered valleys in staggered scree fans.
        for side,base in [(-1,pale),(1,dark)]:
            for j in range(5):
                t=.20+j*.115+rng.uniform(-.025,.025)
                py=y+.46*t
                px=x+span*(.08+side*rng.uniform(.19,.40))*t
                wx=span*rng.uniform(.12,.26);hy=rng.uniform(.025,.073)
                r=(px+side*wx,py+hy)
                q=(px+side*wx*.70,py+hy*.53)
                root=(px+side*wx*.14,py+hy*1.45)
                brush.polygon(broken([(px,py),q,r,root],.0018),mix(base,colour,rng.uniform(.27,.72)))
                brush.line(broken([(px,py),(px+side*wx*.34,py+hy*.14),q],.0015),.0014,mix(base,(183,199,200),.26))
        if snow and y<.38:
            q=(x+span*.035,y+.073)
            l=(x+(a[0]-x)*.73,y+(a[1]-y)*.73)
            r=(x+(c[0]-x)*.76,y+(c[1]-y)*.76)
            snow_edge=broken([r,(x+span*.075,y+.047),(x+span*.13,y+.091),q,
                               (x-span*.06,y+.047),(x-span*.16,y+.066),l],.0025)
            brush.polygon([l,b,*snow_edge],snow)
            brush.polygon([b,r,*snow_edge[1:4],q],mix(snow,colour,.28))
            brush.polygon(broken([(x+span*.10,y+.075),(x+span*.17,y+.13),(x+span*.19,y+.17),
                                  (x+span*.13,y+.12)],.0018),mix(snow,colour,.42))


def mountain_pass(layer_key: str, art: Art):
    light=(222,231,225)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([
            (0.0,(100,151,181)),(.38,(156,192,210)),
            (.57,(207,222,226)),(1.0,(170,192,199)),
        ]))
        art.light(layer,art.spot(.30,.34,.35,2.2),(243,233,205),.40)
        clouds=cumulus(art,"high thin cloud",.35,.065,4.0,.26,(229,238,239),(167,188,202))
        layer=art.over(layer,clouds)
        art.grain(layer,"high air",.9)
        return layer
    layer=art.blank()
    if layer_key == "far_backplate":
        rng=art.rand("folded range")
        far,_=art.ridge("north range",.47,.095,cells=4.8,octaves=5,sharp=.48)
        layer=solid(art,far,(155,179,192),(170,193,201),.35,.76,"distant rock",.045)
        brush=LandscapeBrush(art)
        _massif(brush,rng,[(-.06,.52),(.04,.44),(.10,.42),(.16,.35),(.20,.39),(.26,.37),(.33,.48),(.39,.45),(.46,.58)],.14,(139,166,180),None)
        _massif(brush,rng,[(.21,.62),(.32,.47),(.38,.42),(.43,.31),(.46,.34),(.51,.298),(.55,.33),(.59,.35),(.64,.43),(.68,.42),(.77,.56)],.38,(119,148,167),(210,224,229))
        _massif(brush,rng,[(.58,.63),(.65,.49),(.71,.425),(.76,.37),(.81,.30),(.85,.35),(.88,.355),(.93,.43),(1.08,.53)],.64,(126,153,170),(207,222,227))
        brush.composite(layer)
        art.tint(layer,art.noise("rock grain",cells=15.0,octaves=4),light,.055)
        haze(art,layer,(190,211,218),.14,.73)
    elif layer_key == "near_background":
        rng=art.rand("wooded slopes")
        shoulder,line=art.ridge("lower fir slopes",.64,.088,cells=3.1,octaves=4,sharp=.22)
        layer=solid(art,shoulder,(102,139,145),(115,148,151),.52,.82,"shoulder stone",.075)
        brush=LandscapeBrush(art)
        # Exposed strata taper down from the ridge, following its contour.
        for i in range(14):
            x=rng.uniform(.015,.985);y=float(line[int(x*art.n)])
            w=rng.uniform(.018,.06);h=rng.uniform(.045,.13)
            brush.polygon([(x-w,y+.02),(x,y+.006),(x+w,y+.037),(x+w*.45,y+h),(x-w*.58,y+h*.65)],(111,145,149))
            brush.polygon([(x,y+.006),(x+w,y+.037),(x+w*.45,y+h),(x+w*.13,y+.056)],(91,128,137))
        # Conifers cluster below the exposed stone ridge instead of marching
        # across every summit at a fixed spacing.
        for i in range(84):
            x=(i+rng.uniform(-.4,.4))/84;x=max(0,min(.999,x))
            y=float(line[int(x*art.n)])+rng.uniform(.015,.065)
            h=rng.uniform(.025,.064)
            fir(brush,rng,x,y,h,mix((88,125,125),(119,151,149),rng.uniform(.15,.55)),False)
        brush.composite(layer,opacity=.86)
        lower,line=art.ridge("alder ravine",.76,.055,cells=5.0,octaves=4,sharp=.08)
        art.put(layer,lower,art.ramp([(0,(90,128,126)),(.70,(90,128,126)),(.93,(71,105,104)),(1,(71,105,104))]))
        brush=LandscapeBrush(art)
        for i in range(54):
            x=(i+rng.uniform(-.35,.35))/54;x=max(0,min(.999,x))
            y=float(line[int(x*art.n)])+rng.uniform(.005,.035)
            fir(brush,rng,x,y,rng.uniform(.041,.094),mix((63,101,99),(99,136,128),rng.uniform(.15,.52)))
        brush.composite(layer)
        haze(art,layer,(163,190,188),.09,.78)
    elif layer_key == "foreground_atmosphere":
        art.put(layer,fog(art,"ravine mist",.70,.10),(195,213,214),.17)
        art.put(layer,art.spot(.56,.71,.32,2.0),(195,213,214),.075)
    return layer
