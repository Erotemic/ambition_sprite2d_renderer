"""Repeating nighttime station-city scenery for the original hub theme.

The skyline has districts with different heights, roof profiles, and window
rhythms rather than one signature tower. Connected station structures live on
the same depth card. Horizontal headers continue across panel edges, and
vertical structures leave clear gutters there for direct and mirrored repeats.
"""
from __future__ import annotations

import math

import numpy as np
from ._scenery_canvas import SceneryCanvas

from .artkit import Art, mix, scale



def night_sky(art):
    layer = art.opaque(art.ramp([
        (0., (10, 16, 43)), (.27, (24, 33, 76)),
        (.46, (52, 53, 105)), (.62, (105, 82, 144)),
        (.76, (57, 47, 94)), (1., (19, 21, 49)),
    ]))
    # A periodic, diffuse belt of light. No repeated planet or hero star.
    x = art.u[:1]
    centre = .52 + .025*np.cos(math.tau*2*x) + .015*np.sin(math.tau*3*x)
    belt = np.exp(-((art.v-centre)/.085)**2)
    intensity = .13 + .05*np.cos(math.tau*x) + .025*np.cos(math.tau*4*x)
    art.light(layer, belt*intensity, (153, 135, 209), .8)
    c = SceneryCanvas(art)
    rng = art.rand('quiet star field')
    for _ in range(510):
        x, y = rng.uniform(.015, .985), rng.uniform(.07,.54)
        radius = rng.uniform(.00035,.0012)
        fade = (1-y/.62)**.7
        color = mix((40, 47, 85),(177, 189, 232),rng.uniform(.20,.86)*fade)
        c.oval(x,y,radius,radius,color)
    stars = c.layer()
    art.put(layer, stars[:,:,3], stars[:,:,:3])
    art.grain(layer,'sky grain',.55)
    return layer


def _building(c, rng, x, w, top, base, color, style, *, distant=False):
    """A flat facade with a recognizable roof profile and grouped windows."""
    dark = scale(color,.72)
    light = mix(color,(133,145,200),.24)
    # Raised roof crowns, setbacks, flat podiums and curved roof caps.
    if style == 0:
        c.rect(x,top+.027,x+w,base,color)
        c.rect(x+w*.15,top+.010,x+w*.85,top+.04,color)
        c.rect(x+w*.28,top,x+w*.72,top+.016,light)
        roof = top+.037
    elif style == 1:
        c.poly([(x,base),(x,top+.025),(x+w*.23,top),
                (x+w*.77,top),(x+w,top+.025),(x+w,base)],color)
        c.line([(x,top+.025),(x+w*.23,top),(x+w*.77,top),(x+w,top+.025)],light,.0016)
        roof = top+.035
    elif style == 2:
        c.rect(x,top+.019,x+w,base,color)
        c.rect(x+w*.07,top,x+w*.93,top+.022,color)
        c.rect(x+w*.07,top,x+w*.93,top+.002,light)
        roof = top+.030
    else:
        c.rect(x,top+.023,x+w,base,color)
        c.oval(x+w*.5,top+.025,w*.5,.025,color)
        c.rect(x+w*.09,top+.022,x+w*.91,top+.026,light)
        roof = top+.035
    # Recessed continuous strips and piers in the plane of the facade.
    c.rect(x,roof-.004,x+w*.08,base,dark)
    c.rect(x+w*.93,roof-.004,x+w,base,light)
    if w>.045:
        c.rect(x+w*.47,roof,x+w*.53,base,dark)
    if not distant and style in (0,1) and rng.random()<.56:
        cx=x+w*.5
        c.line([(cx,top+.003),(cx,top-.017)],dark,.0019)
        c.oval(cx,top-.017,.0015,.0015,(145,96,130))
    # Horizontal ribbon glazing on wider buildings contrasts with the
    # individual punched openings of narrow towers.
    if style == 2 and w >= .055 and not distant:
        yy=roof+.009
        while yy<base-.009:
            c.rect(x+w*.11,yy,x+w*.89,yy+.008,dark)
            c.rect(x+w*.13,yy+.001,x+w*.87,yy+.004,light)
            for i in range(3):
                if rng.random()<.65:
                    xx=x+w*(.15+.24*i)
                    c.rect(xx,yy+.002,xx+w*.18,yy+.005,
                           mix(color,(151,179,198),rng.uniform(.40,.68)))
            yy+=.021
        return
    col_count=max(2,int(w/(.007 if distant else .010)))
    dy=rng.choice([.012,.016,.020]) if not distant else .013
    yy=roof+.007
    row=0
    while yy<base-.004:
        if not distant and row%5==4:
            c.rect(x+w*.10,yy-.003,x+w*.90,yy-.001,dark)
        else:
            for i in range(col_count):
                if rng.random()<(.42 if distant else .68):
                    xx=x+w*(.13+.74*(i+.5)/col_count)
                    ww=w*.23/col_count if style!=2 else w*.31/col_count
                    glow=rng.choice([(145,151,201),(117,167,190),(183,153,126)])
                    tone=mix(color,glow,rng.uniform(.30,.57) if distant else rng.uniform(.30,.82))
                    c.rect(xx-ww,yy,xx+ww,yy+dy*.40,tone)
        yy+=dy
        row+=1


def dense_skyline(art):
    c = SceneryCanvas(art)
    rng = art.rand('distant city districts')
    # All bottom boundaries agree at the edges; edge gutters contain only
    # the low, continuous city podium. Fine details never meet a mirrored seam.
    c.rect(-.02,.665,1.02,1.02,(46,43,85))
    c.rail(.665,.015,(54,51,96),(76,72,121),(43,41,79))
    # Back row: relatively pale dense city fabric with a broad rise and fall.
    for i in range(30):
        x=.017+i*.0322+rng.uniform(-.003,.001)
        w=rng.uniform(.021,.030)
        if x+w>.984:
            continue
        top=.421+.105*math.cos(math.tau*(x*2.0+.17))+rng.uniform(-.035,.035)
        if .38 < x < .52 or .78 < x < .85:
            top += .064
        col=mix((64,65,112),(94,84,138),rng.random())
        _building(c,rng,x,w,top,.69,col,i%4,distant=True)
    # Front row: clusters of deliberately unequal masses. A few gaps reveal
    # the older city, instead of continuous rows of evenly spaced towers.
    blocks=[(.023,.056,.492,2),(.080,.037,.382,1),(.121,.080,.421,0),
            (.216,.045,.506,3),(.270,.072,.367,1),(.351,.041,.319,0),
            (.400,.065,.547,2),(.477,.097,.527,0),(.581,.035,.377,1),
            (.620,.065,.342,2),(.691,.039,.414,3),(.743,.091,.520,2),
            (.850,.037,.365,1),(.892,.082,.449,0)]
    rng=art.rand('closer building details')
    for x,w,top,style in blocks:
        col=mix((34,41,84),(61,59,110),rng.uniform(.2,.95))
        _building(c,rng,x,w,top,.72,col,style)
    layer=c.layer()
    # Diffuse violet haze as color on solid walls, not a separate alpha card.
    art.tint(layer, art.band(.64,.20,1.2)*layer[:,:,3], (102,86,144), .22)
    art.grain(layer,'facade grain',.6)
    return layer


def station_canopies(art):
    c=SceneryCanvas(art)
    dark=(20,27,55); steel=(36,46,79); rim=(78,95,137)
    c.rect(-.02,.715,1.02,1.02,dark)
    c.rail(.704,.017,steel,rim,dark)
    # Distinct everyday structures on the station concourse: enclosed
    # waiting halls, open canopies and a compact ventilation house.
    def canopy(x,w,y,*,closed=False):
        c.poly([(x-.006,y+.018),(x+.015,y),(x+w-.015,y),
                (x+w+.006,y+.018)],steel)
        c.line([(x-.006,y+.018),(x+.015,y),(x+w-.015,y),(x+w+.006,y+.018)],rim,.0025)
        c.rect(x-.006,y+.014,x+w+.006,y+.020,(50,64,96))
        n=max(3,int(w/.033))
        if closed:
            c.rect(x+.003,y+.021,x+w-.003,.704,dark)
        for i in range(n):
            a=x+w*i/n; b=x+w*(i+1)/n
            if closed:
                c.rect(a+.004,y+.025,b-.004,.665,(54,75,109))
                c.rect(a+.005,y+.029,b-.005,y+.033,(99,124,153))
                c.rect(a+.005,.653,b-.005,.665,(40,53,88))
                c.rect(a+.004,.671,b-.004,.702,(42,48,75))
            else:
                c.rect(a+.005,y+.021,a+.010,.704,steel)
                c.rect(a+.005,y+.021,a+.006,.704,rim)
        c.rect(x+w-.006,y+.020,x+w-.002,.704,steel)
        if not closed:
            for xx in (x+w*.23,x+w*.72):
                c.rect(xx-.009,y+.019,xx+.009,y+.023,(156,166,169))
    canopy(.028,.145,.623)
    canopy(.230,.103,.607,closed=True)
    # Service building: a low ribbed panel, warm clerestory and exhaust cap.
    x,w,y=.401,.157,.628
    c.rect(x,y+.009,x+w,.704,steel)
    c.rect(x-.005,y,x+w+.005,y+.013,(57,67,100))
    c.rect(x+.005,y+.016,x+w-.005,y+.026,dark)
    c.rect(x+.009,y+.018,x+w-.009,y+.022,(140,135,130))
    for i in range(9):
        xx=x+.009+i*(w-.018)/9
        c.rect(xx,y+.031,xx+.009,.700,(44,54,87))
        c.rect(xx,y+.031,xx+.001,.700,(68,82,113))
    c.rect(x+w*.25,y-.009,x+w*.42,y,steel)
    c.rect(x+w*.23,y-.012,x+w*.44,y-.008,rim)
    canopy(.635,.139,.583)
    canopy(.836,.124,.621,closed=True)
    # Low continuous guardrail, with an open sky-visible middle section.
    c.rail(.690,.004,(47,62,94),(84,105,142),dark)
    for i in range(25):
        x=(i+.5)/25
        c.rect(x-.0014,.691,x+.0014,.705,(47,60,90))
    # Small station-light clusters are subordinate to the architecture.
    for x, height in ((.179,.067),(.328,.090),(.583,.073),(.770,.102),(.980,.062)):
        top=.703-height
        c.rect(x-.0018,top,x+.0018,.704,steel)
        c.rect(x-.006,top-.003,x+.006,top+.003,dark)
        c.rect(x-.0048,top+.001,x+.0048,top+.0035,(205,172,121))
    # Continuous upper service girder with different bracing in each span.
    # Keep the central play band open and avoid a full-width opaque ceiling.
    c.rail(.290,.013,steel,rim,dark)
    c.rail(.337,.009,steel,(68,84,123),dark)
    for i in range(13):
        a=(i+.12)/13; b=(i+.88)/13; m=(a+b)*.5
        c.line([(a,.303),(m,.337),(b,.303)],(51,65,100),.0034)
        c.rect(m-.002,.303,m+.002,.338,steel)
    for x in (.09,.246,.468,.674,.892):
        c.rect(x-.003,.346,x+.003,.352,dark)
        c.rect(x-.009,.352,x+.009,.359,steel)
        c.rect(x-.007,.355,x+.007,.358,(150,171,191))
    layer=c.layer()
    art.grain(layer,'station grain',.5)
    return layer


def foreground(art):
    """Sparse solid underside of an overhead platform, clear at play height."""
    c=SceneryCanvas(art)
    dark=(16,22,45); steel=(32,40,64); edge=(57,69,96)
    c.rail(.330,.009,steel,edge,dark)
    for x,w,h in ((.082,.035,.034),(.259,.049,.025),(.503,.030,.038),
                  (.691,.056,.024),(.889,.032,.032)):
        c.rect(x-w/2,.338,x+w/2,.338+h-.007,dark)
        c.poly([(x-w/2,.338+h-.007),(x+w/2,.338+h-.007),
                (x+w*.34,.338+h),(x-w*.34,.338+h)],steel)
        c.rect(x-w*.28,.338+h-.003,x+w*.28,.338+h,(133,151,170))
    return c.layer()


def lowrise_skyline(art: Art) -> np.ndarray:
    """Quiet districts with unequal roof heights, terraces and larger gaps."""
    c = SceneryCanvas(art)
    rng = art.rand('low districts')
    c.rect(-.02,.681,1.02,1.02,(44,43,82))
    c.rail(.681,.012,(56,52,93),(78,72,118),(39,39,77))
    # Small distant blocks cluster in two districts. Leave the sky open.
    x = .025
    while x < .94:
        w = rng.uniform(.027,.055)
        if x+w > .978:
            break
        if .32 < x < .46 or .70 < x < .77:
            x += w+.025
            continue
        top = rng.uniform(.495,.605)
        color = mix((54,56,101),(87,79,129),rng.random())
        _building(c,rng,x,w,top,.70,color,rng.randrange(4),distant=True)
        x += w+rng.uniform(.004,.022)
    blocks = [(.024,.13,.575,2),(.166,.070,.526,1),(.260,.090,.596,0),
              (.400,.110,.548,3),(.524,.055,.465,0),(.594,.13,.566,2),
              (.774,.080,.549,1),(.880,.097,.603,2)]
    for x,w,top,style in blocks:
        color=mix((35,43,81),(58,57,102),rng.random())
        _building(c,rng,x,w,top,.722,color,style)
    layer=c.layer()
    art.tint(layer,art.band(.64,.20,1.2)*layer[:,:,3],(102,86,144),.22)
    art.grain(layer,'lower district grain',.55)
    return layer


def service_blocks(art: Art) -> np.ndarray:
    """Street-level service buildings and open plazas, rather than platforms."""
    c=SceneryCanvas(art)
    dark=(21,27,50); wall=(39,48,79); trim=(75,90,127)
    c.rect(-.02,.738,1.02,1.02,dark)
    c.rail(.725,.015,wall,trim,dark)
    rng=art.rand('service districts')
    # A few ordinary commercial/utility facades, separated by quiet gaps.
    for x,w,top,kind in ((.035,.134,.562,0),(.195,.084,.619,1),
                         (.365,.177,.593,2),(.610,.118,.541,0),
                         (.805,.159,.630,1)):
        c.rect(x,top,x+w,.725,wall)
        c.rect(x-.004,top-.006,x+w+.004,top+.008,trim)
        c.rect(x,top+.010,x+w,.725,dark)
        if kind==0:
            # Multi-storey workshop frontage with asymmetric glazing.
            for yy in (top+.018,top+.053):
                if yy+.025 < .690:
                    c.rect(x+.010,yy,x+w-.010,yy+.019,(54,72,105))
                    for i in range(5):
                        a=x+.010+(w-.020)*i/5
                        c.rect(a,yy,a+.002,yy+.019,wall)
                        if rng.random()<.65:
                            c.rect(a+.004,yy+.003,a+(w-.020)/5-.003,yy+.006,(116,150,170))
        elif kind==2:
            # Service shutters under a clerestory; no text or repeating logo.
            c.rect(x+.009,top+.021,x+w-.009,top+.034,(99,126,148))
            for k in range(4):
                a=x+.012+(w-.024)*k/4;b=x+.012+(w-.024)*(k+1)/4-.003
                c.rect(a,top+.047,b,.722,(49,57,80))
                for yy in np.arange(top+.053,.72,.009):
                    c.line([(a+.001,yy),(b-.001,yy)],(72,78,104),.001)
        else:
            for k in range(4):
                a=x+.008+(w-.016)*k/4;b=x+.008+(w-.016)*(k+1)/4-.004
                c.rect(a,top+.019,b,.696,(57,75,105))
                c.rect(a,top+.019,b,top+.022,(107,135,155))
        # Recessed doorway; facade remains orthographic.
        if kind!=2:
            c.rect(x+w*.40,.673,x+w*.60,.725,(15,22,40))
            c.rect(x+w*.40,.671,x+w*.60,.675,trim)
        for xx in (x+.006,x+w-.006):
            c.rect(xx-.002,top+.010,xx+.002,.725,wall)
    # Open plaza rail and anchored lanterns, not a separate slipping layer.
    c.rail(.711,.003,(52,67,100),trim,dark)
    for x in (.300,.332,.567,.753,.787):
        c.rect(x-.0017,.640,x+.0017,.725,wall)
        c.rect(x-.007,.636,x+.007,.641,dark)
        c.rect(x-.005,.640,x+.005,.643,(191,161,113))
    layer=c.layer()
    art.grain(layer,'service district grain',.55)
    return layer
