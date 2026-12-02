"""Composable scenery for the Art dimension's surface, paper and ink regions.

The established ART, SKETCH and INKFALL palettes remain the source of the
colour families. Geometry belongs to its own depth card; paintings, brush
stands and ink channels are decorative, not interactive props or level art.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .art_dimension import ART, SKETCH, INKFALL, _hatch
from .artkit import mix, smoothstep


PIGMENTS = ((188, 98, 158), (90, 179, 203), (221, 177, 89),
            (137, 105, 190), (206, 131, 137))
MARBLE = (199, 193, 213)
MARBLE_LIGHT = (226, 220, 231)
MARBLE_SHADE = (145, 139, 177)
GOLD = (185, 142, 77)
GOLD_LIGHT = (224, 187, 115)
WOOD = (128, 99, 122)
GRAPHITE = SKETCH['graphite']


def _colour(a, b, t):
    return tuple(round(x) for x in mix(a, b, t))


def _finish(art, c, tag, amount=.8):
    layer = c.layer()
    art.grain(layer, tag, amount)
    return layer


def _edge_profile(f, edge=.045):
    """Flatten both shoulders before the edge to support mirrored repeat."""
    result = []
    for i in range(201):
        x = i/200
        t = min(1., max(0., (min(x, 1-x)-.025)/edge))
        result.append((x, f(0)+(f(x)-f(0))*t*t*(3-2*t)))
    return result


def _land(c, f, color):
    c.poly(_edge_profile(f)+[(1, 1), (0, 1)], color)


def art_wash_sky(art):
    p = ART
    layer = art.opaque(art.ramp([(0, p['top']), (.29, p['mid']),
                                 (.59, p['low']), (.79, p['glow']), (1, p['low'])]))
    envelope = 4*art.u*(1-art.u)
    for tag, color, cells, strength in (
            ('rose', p['wash_pink'], 3.8, .54),
            ('turquoise', p['wash_cyan'], 3.1, .45),
            ('ochre', p['glow'], 2.7, .34)):
        wash = smoothstep(.35, .76, art.noise(tag, cells=cells, octaves=4, stretch=2.0))
        art.tint(layer, wash*envelope, color, strength)
        # Slight pigment accumulation at a wash boundary.
        rim = smoothstep(.40,.51,wash)*smoothstep(.66,.51,wash)
        art.tint(layer, rim*envelope, color, .12)
    art.grain(layer, 'watercolour paper', 2.4)
    return layer


def _paint_mesa(c, rng, x, w, foot, h, color):
    """A slab of dried pigment with rounded paint trails on its face."""
    top = foot-h
    shoulder = rng.uniform(.12,.29)
    cap = rng.uniform(.60,.81)
    face = [(x,foot),(x+w*.06,foot-h*.32),(x+w*.12,foot-h*.34),
            (x+w*.13,top+h*shoulder),(x+w*.24,top),(x+w*cap,top+.006),
            (x+w*.88,top+h*.16),(x+w*.88,foot-h*.39),
            (x+w*.98,foot-h*.34),(x+w,foot)]
    dark = _colour(color, (100,88,152), .48)
    c.poly(face,dark)
    c.poly([face[1],face[2],face[3],face[4],(x+w*.36,top+.032),
            (x+w*.25,foot-h*.28),(x+w*.33,foot)],_colour(dark,ART['paper'],.11))
    # Dry strata and the small fractures of the exposed pigment face.
    for i in range(5):
        yy=top+h*(.36+.1*i)
        c.line([(x+w*.14,yy),(x+w*.38,yy-.006),(x+w*.58,yy+.005),
                (x+w*.84,yy-.003)],_colour(dark,ART['paper'],.13),.002)
    lip = _colour(color, ART['paper'], .16)
    c.poly([face[3],face[4],face[5],face[6],(x+w*.79,top+h*.22),
            (x+w*.62,top+h*.13),(x+w*.34,top+h*.17)],lip)
    for j in range(rng.randint(3,6)):
        k = .28+j*.10
        xx = x+w*k
        ww = w*rng.uniform(.021,.047)
        start = top+h*.12
        end = min(foot-.009,start+h*rng.uniform(.23,.77))
        tint = _colour(color, ART['paper'], rng.uniform(.02,.23))
        c.poly([(xx-ww,start),(xx+ww,start),(xx+ww*.68,end),
                (xx-ww*.57,end)],tint)
        c.oval(xx,end,ww*.63,ww*.95,tint)
        c.line([(xx-ww*.20,start+.006),(xx-ww*.20,end-.004)],
               _colour(tint,ART['paper'],.22),.0014)


def art_pigment_mesas(art):
    c = SceneryCanvas(art)
    rng = art.rand('dried pigment ledges')
    _land(c,lambda x:.60-.025*math.sin(math.tau*x)**2,(150,144,194))
    for i,(x,w,h) in enumerate(((.035,.22,.17),(.27,.30,.25),(.59,.13,.12),(.76,.20,.19))):
        _paint_mesa(c,rng,x,w,.615,h,PIGMENTS[i])
    _land(c,lambda x:.65+.011*math.cos(2*math.tau*x),(132,116,175))
    return _finish(art,c,'pigment rock',1.25)


def _crayon(c, x, foot, w, h, color, lean=0.):
    top=foot-h
    def band(a,b,col):
        c.poly([(x-w/2+lean*a,foot-h*a),(x+w/2+lean*a,foot-h*a),
                (x+w/2+lean*b,foot-h*b),(x-w/2+lean*b,foot-h*b)],col)
    band(0,1,color)
    c.poly([(x-w/2+lean,top),(x+w/2+lean,top),
            (x+lean+w*.12,top-w*.91),(x+lean-w*.12,top-w*.91)],
           _colour(color,(85,77,127),.24))
    band(.14,.73,_colour(color,ART['paper'],.28))
    for t in (.19,.25,.63,.69):
        band(t,t+.025,_colour(color,(90,75,129),.45))
    c.line([(x-w*.29,foot-.008),(x-w*.29+lean,top+.005)],
           _colour(color,ART['paper'],.35),.002)


def art_pigment_town(art):
    c = SceneryCanvas(art)
    _land(c,lambda x:.635,(166,151,193))
    for i,(x,w,h) in enumerate(((.09,.14,.16),(.27,.16,.23),(.49,.19,.14),(.76,.19,.2))):
        col=PIGMENTS[i]
        c.rect(x,.63-h,x+w,.64,_colour(col,(160,145,190),.48))
        c.rect(x-.006,.63-h-.012,x+w+.006,.63-h+.003,_colour(col,ART['paper'],.38))
        c.poly([(x,.63-h),(x+w*.5,.63-h-w*.28),(x+w,.63-h)],_colour(col,(95,81,149),.30))
        for j in range(3):
            xx=x+w*(.19+.31*j)
            for y in (.64-h*.67,.64-h*.34):
                c.rect(xx-.008,y-.016,xx+.008,y+.015,(129,116,167))
                c.line([(xx,y-.016),(xx,y+.015)],(191,183,215),.0012)
        for j in range(2):
            _crayon(c,x+w*(.18+.62*j),.63-h,w*.12,h*.20,
                    PIGMENTS[(i+j+1)%len(PIGMENTS)])
    c.rail(.635,.018,(146,128,177),(196,175,214),(115,101,160))
    return _finish(art,c,'pigment town')


def _brush(c,x,foot,h,w,lean,color):
    """Paint brush with tapered handle, ferrule and loaded bristles."""
    top=foot-h
    c.poly([(x-w*.21,foot),(x+w*.21,foot),(x+lean+w*.42,top+h*.20),
            (x+lean-w*.42,top+h*.20)],WOOD)
    c.line([(x-w*.11,foot-.008),(x+lean-w*.25,top+h*.2)],(178,141,147),.003)
    c.poly([(x+lean-w*.48,top+h*.26),(x+lean+w*.48,top+h*.26),
            (x+lean+w*.61,top+h*.13),(x+lean-w*.61,top+h*.13)],(166,158,182))
    for t in (.155,.19,.245):
        c.line([(x+lean-w*.51,top+h*t),(x+lean+w*.51,top+h*t)],(219,207,215),.002)
    c.poly([(x+lean-w*.58,top+h*.14),(x+lean+w*.58,top+h*.14),
            (x+lean+w*.46,top+h*.035),(x+lean+w*.08,top),
            (x+lean-w*.48,top+h*.035)],color)
    for k in (-.34,-.1,.15,.35):
        c.line([(x+lean+k*w,top+h*.13),(x+lean+k*w*.65,top+h*.035)],
               _colour(color,ART['paper'],.24),.0018)


def art_brush_grove(art):
    c=SceneryCanvas(art)
    for i,(x,h,w,lean) in enumerate(((.105,.29,.043,-.025),(.18,.19,.036,.012),
            (.37,.35,.045,.018),(.46,.22,.034,-.024),(.72,.30,.049,-.033),(.86,.23,.039,.018))):
        if i in (1,4):
            _crayon(c,x,.707,w,h*.82,PIGMENTS[i%5],lean)
        else:
            _brush(c,x,.707,h,w,lean,PIGMENTS[i%5])
    _land(c,lambda x:.705+.013*math.sin(math.tau*x)**2,(134,105,172))
    return _finish(art,c,'wood and pigment')


def _plinth(c,x,y,w,h):
    c.rect(x-w/2,y-h,x+w/2,y,MARBLE_SHADE)
    c.rect(x-w*.44,y-h,x+w*.38,y-h*.15,MARBLE)
    c.rect(x-w*.57,y-h-.008,x+w*.57,y-h+.003,MARBLE_LIGHT)
    c.rect(x-w*.56,y-.007,x+w*.56,y+.004,(164,154,187))
    return y-h-.008


def _sculpture(c,x,y,h,kind):
    # Sculpture silhouettes are solid marble/bronze, with genuine negative space.
    if kind=='ring':
        r=h*.46
        c.oval(x,y-r,r,r,MARBLE_SHADE)
        c.oval(x-.005,y-r-.003,r*.90,r*.90,MARBLE_LIGHT)
        c.oval(x-.003,y-r,r*.53,r*.53,(0,0,0,0))
    elif kind=='fold':
        c.poly([(x-h*.43,y),(x-h*.31,y-h*.78),(x+h*.07,y-h),
                (x+h*.43,y-h*.38),(x+h*.24,y)],MARBLE)
        c.poly([(x-h*.31,y-h*.78),(x+h*.07,y-h),(x+h*.01,y-h*.42),
                (x-h*.43,y)],MARBLE_LIGHT)
        c.poly([(x+h*.07,y-h),(x+h*.43,y-h*.38),(x+h*.24,y),(x+h*.01,y-h*.42)],MARBLE_SHADE)
    elif kind=='bust':
        c.poly([(x-h*.49,y),(x-h*.40,y-h*.22),(x-h*.13,y-h*.32),
                (x+h*.13,y-h*.32),(x+h*.39,y-h*.22),(x+h*.49,y)],MARBLE_SHADE)
        c.rect(x-h*.12,y-h*.51,x+h*.12,y-h*.22,MARBLE)
        c.oval(x,y-h*.69,h*.245,h*.30,MARBLE)
        c.poly([(x-h*.23,y-h*.77),(x-h*.32,y-h*.66),(x-h*.22,y-h*.62)],MARBLE)
        c.line([(x-h*.22,y-h*.75),(x-h*.12,y-h*.75)],MARBLE_SHADE,.003)
        c.line([(x-h*.21,y-h*.56),(x-h*.13,y-h*.54)],MARBLE_SHADE,.002)
        c.line([(x+h*.12,y-h*.77),(x+h*.17,y-h*.71),(x+h*.12,y-h*.65)],MARBLE_SHADE,.003)
        c.poly([(x+h*.17,y-h*.54),(x+h*.22,y-h*.61),(x+h*.19,y-h*.75),(x+h*.07,y-h*.93),(x+h*.20,y-h*.87),(x+h*.245,y-h*.69)],MARBLE_LIGHT)
    else:
        # A single connected, twisting bronze ribbon on its pedestal.
        spine=[(x-h*.24,y),(x+h*.17,y-h*.22),(x-h*.18,y-h*.48),
               (x+h*.23,y-h*.72),(x+h*.06,y-h)]
        for j,((ax,ay),(bx,by)) in enumerate(zip(spine,spine[1:])):
            ww=h*(.14 if j!=3 else .10)
            c.poly([(ax-ww,ay),(ax+ww,ay),(bx+ww,by),(bx-ww,by)],
                   (167,124,114) if j%2 else (201,153,127))
            c.line([(ax-ww,ay),(bx-ww,by)],(224,181,142),.004)


def art_sculpture_terraces(art):
    c=SceneryCanvas(art)
    for x,y,w,h,kind in ((.17,.653,.102,.046,'ring'),(.36,.660,.12,.051,'bust'),
                          (.59,.649,.13,.047,'fold'),(.79,.661,.12,.055,'wave')):
        top=_plinth(c,x,y,w,h)
        _sculpture(c,x,top,.145 if kind!='fold' else .175,kind)
    c.rail(.672,.012,(160,139,183),(201,180,211),(130,111,167))
    return _finish(art,c,'stone sculpture')


def art_gallery_wall(art):
    c=SceneryCanvas(art)
    c.rect(0,0,1,1,(204,192,209))
    c.rect(0,.303,1,.651,(219,208,222))
    c.rail(.289,.014,(186,161,185),(237,223,229),(155,135,166))
    c.rail(.635,.016,(169,146,173),(228,210,222),(143,122,155))
    c.rect(0,.651,1,1,(174,152,177))
    c.rail(.684,.014,(155,134,164),(197,173,193),(126,110,145))
    # Very soft wall variation; no scene-specific framed artwork on this card.
    layer=c.layer()
    art.tint(layer,art.noise('plaster',cells=4,octaves=3)*4*art.u*(1-art.u),
             (239,227,230),.13)
    art.grain(layer,'plaster grain',1.4)
    return layer


def _picture(c,x,y,w,h,kind):
    """Original tiny pictures, not repeated reproductions of a famous work."""
    c.rect(x-.008,y-.008,x+w+.008,y+h+.008,(149,113,145))
    c.rect(x-.005,y-.006,x+w+.005,y+h+.005,GOLD)
    c.rect(x-.002,y-.003,x+w+.002,y+h+.003,GOLD_LIGHT)
    c.rect(x,y,x+w,y+h,(232,222,216))
    px=x+w*.065;py=y+h*.065;pw=w*.87;ph=h*.87
    if kind=='landscape':
        c.rect(px,py,px+pw,py+ph,(161,188,212))
        c.oval(px+pw*.68,py+ph*.29,pw*.10,pw*.10,(236,208,159))
        c.poly([(px,py+ph*.64),(px+pw*.25,py+ph*.21),(px+pw*.49,py+ph*.62),
                (px+pw*.74,py+ph*.38),(px+pw,py+ph*.59),(px+pw,py+ph),(px,py+ph)],(129,140,180))
        c.poly([(px,py+ph*.78),(px+pw*.35,py+ph*.56),(px+pw*.71,py+ph*.76),
                (px+pw,py+ph*.66),(px+pw,py+ph),(px,py+ph)],(113,156,157))
    elif kind=='seascape':
        c.rect(px,py,px+pw,py+ph,(183,181,207))
        c.rect(px,py+ph*.50,px+pw,py+ph,(119,151,182))
        c.poly([(px,py+ph*.60),(px+pw*.31,py+ph*.45),(px+pw*.46,py+ph*.53),(px,py+ph*.68)],(132,121,161))
        for j in range(6):
            yy=py+ph*(.61+.065*j)
            c.line([(px+pw*.12,yy),(px+pw*.40,yy-.002),(px+pw*.65,yy+.003),(px+pw*.88,yy)],(181,192,204),.002)
        sx=px+pw*.64;sy=py+ph*.70
        c.poly([(sx-pw*.17,sy),(sx+pw*.18,sy),(sx+pw*.11,sy+ph*.07),(sx-pw*.10,sy+ph*.07)],(120,100,133))
        c.line([(sx,sy),(sx,sy-ph*.31)],(137,116,140),.0015)
        c.poly([(sx-.002,sy-ph*.29),(sx-pw*.13,sy-.006),(sx-.002,sy-.006)],(237,222,201))
    elif kind=='geometric':
        c.rect(px,py,px+pw,py+ph,(212,192,171))
        c.poly([(px,py+ph*.86),(px+pw*.48,py),(px+pw*.66,py+ph*.32),
                (px+pw*.24,py+ph)],(178,98,142))
        c.oval(px+pw*.66,py+ph*.55,pw*.25,ph*.23,(111,145,184))
        c.rect(px+pw*.15,py+ph*.70,px+pw*.82,py+ph*.84,(185,157,105))
    else:
        c.rect(px,py,px+pw,py+ph,(169,151,186))
        c.rect(px,py+ph*.69,px+pw,py+ph,(136,113,153))
        c.poly([(px+pw*.39,py+ph*.85),(px+pw*.31,py+ph*.56),(px+pw*.42,py+ph*.41),
                (px+pw*.44,py+ph*.29),(px+pw*.59,py+ph*.29),(px+pw*.61,py+ph*.41),
                (px+pw*.72,py+ph*.55),(px+pw*.65,py+ph*.85)],(127,173,177))
        for j in range(3):
            xx=px+pw*(.35+j*.16)
            c.oval(xx,py+ph*(.24+.07*(j%2)),pw*.09,pw*.09,PIGMENTS[j])
            c.line([(xx,py+ph*.40),(xx,py+ph*.25)],(113,132,139),.002)
    c.rect(x+w*.34,y+h+.019,x+w*.66,y+h+.032,(172,154,171))


def art_framed_works(art):
    c=SceneryCanvas(art)
    for x,y,w,h,kind in ((.06,.383,.16,.175,'landscape'),(.27,.338,.13,.226,'geometric'),
                          (.46,.365,.20,.188,'seascape'),(.73,.349,.13,.218,'still'),
                          (.89,.397,.07,.146,'geometric')):
        _picture(c,x,y,w,h,kind)
    return _finish(art,c,'painted canvases',1.3)


def art_studio_easels(art):
    c=SceneryCanvas(art)
    for i,(x,y,w,h) in enumerate(((.14,.674,.123,.146),(.40,.673,.143,.18),(.77,.676,.117,.137))):
        py=y-h-.08
        c.line([(x-w*.54,y),(x,py-.02),(x+w*.54,y)],WOOD,.009)
        c.line([(x+.014,py-.038),(x+.014,y+.001)],(158,124,134),.008)
        c.rect(x-w/2,py,x+w/2,py+h,(205,188,192))
        c.rect(x-w/2+.004,py+.004,x+w/2-.004,py+h-.005,(231,221,213))
        # A loose block-in, preserving unfinished regions of canvas.
        if i==0:
            c.poly([(x-w*.45,py+h*.75),(x-w*.18,py+h*.28),(x+w*.09,py+h*.68),
                    (x+w*.45,py+h*.42),(x+w*.45,py+h*.95),(x-w*.45,py+h*.95)],
                   _colour(PIGMENTS[i],ART['paper'],.33))
        elif i==1:
            c.oval(x,py+h*.44,w*.26,h*.24,(188,159,178))
            c.line([(x-w*.34,py+h*.85),(x+w*.32,py+h*.85)],(158,142,161),.002)
            c.poly([(x-w*.19,py+h*.83),(x-w*.12,py+h*.51),(x+w*.09,py+h*.51),
                    (x+w*.21,py+h*.83)],(148,177,184))
            c.line([(x-w*.20,py+h*.84),(x-w*.11,py+h*.50),(x+w*.10,py+h*.50)],(156,139,155),.0016)
        else:
            for k in range(4):
                xx=x-w*.34+k*w*.18
                c.rect(xx,py+h*.31,xx+w*.13,py+h*.76,_colour(PIGMENTS[k],ART['paper'],.35))
        c.rect(x-w*.59,py+h,x+w*.59,py+h+.009,(151,117,131))
        sy=y-.053
        c.rect(x+w*.16,sy+.006,x+w*.62,sy+.014,(151,117,131))
        c.line([(x+w*.23,sy+.013),(x+w*.38,y-.005)],WOOD,.005)
        c.oval(x+w*.40,sy,w*.23,.011,(186,148,135))
        for j in range(3):
            c.oval(x+w*(.26+.14*j),sy-.001,.005,.003,PIGMENTS[(i+j)%5])
    # Low workbenches between easels, with stacked blank canvas boards.
    for x,w in ((.27,.10),(.61,.15),(.91,.075)):
        c.rect(x-w/2,.634,x+w/2,.644,WOOD)
        for xx in (x-w*.39,x+w*.39):
            c.rect(xx-.004,.642,xx+.004,.694,(137,107,130))
        for j in range(3):
            c.rect(x-w*.36+j*.006,.626-j*.008,x+w*.32-j*.004,.634-j*.008,(220-j*8,205-j*6,197))
    return _finish(art,c,'studio materials')


def art_paper_sky(art):
    p=SKETCH
    layer=art.opaque(art.ramp([(0,_colour(p['paper'],p['blue_line'],.23)),
                                 (.47,p['paper']),(1,p['paper_shadow'])]))
    im,pen=art.drawing()
    for i in range(1,28):
        v=i/28
        pen.line([(0,v),(1,v)],.00085)
    art.tint(layer,art.mask_of(im),p['blue_line'],.32)
    clouds,cp=art.drawing()
    hatches,hp=art.drawing()
    for x,v,r in ((.17,.32,.043),(.48,.25,.054),(.79,.34,.041)):
        for j in range(4):
            cp.arc(x+(j-1.5)*r*.84,v-(.25 if j in (1,2) else 0)*r,
                   r*(1.10 if j in (1,2) else .8),180,360,.0018)
        cp.line([(x-r*2,v+r*.27),(x+r*2,v+r*.27)],.0014)
        _hatch(hp,x-r*1.8,v-r*.03,x+r*1.8,v+r*.27,.008,.0011)
    art.tint(layer,art.mask_of(clouds),GRAPHITE,.52)
    art.tint(layer,art.mask_of(hatches),GRAPHITE,.22)
    art.grain(layer,'sketch paper',2.6)
    return layer


def art_folded_pages(art):
    c=SceneryCanvas(art)
    _land(c,lambda x:.65,(209,203,197))
    for x,w,h,lean in ((.04,.20,.17,.06),(.29,.17,.26,-.035),(.50,.23,.20,.065),(.80,.16,.235,-.045)):
        y=.64;top=y-h
        a=(x,y); b=(x+lean,top+.025); d=(x+w+lean,top)
        e=(x+w,y-.008)
        c.poly([a,b,d,e],SKETCH['paper_shadow'])
        c.poly([(a[0]+.005,a[1]-.009),(b[0]+.004,b[1]-.004),
                (d[0]-.004,d[1]+.005),(e[0]-.005,e[1]-.009)],SKETCH['paper'])
        c.poly([(d[0]-w*.29,d[1]+.002),d,(d[0]-w*.05,d[1]+h*.24)],(185,182,183))
        for j in range(7):
            t=.24+j*.09
            yy=top+h*t;xx=x+lean*(1-t)
            end=xx+w*(.45+.21*((j*3)%5)/4)
            c.line([(xx+w*.13,yy+.007),(end,yy-.004)],(173,179,190),.0016)
            if j%2==0:
                c.line([(xx+w*.13,yy+.007),(xx+w*.15,yy-.001)],(148,153,171),.0013)
        c.line([a,b,d,e],(162,157,164),.0017)
    return _finish(art,c,'folded paper',1.7)


def art_graphite_studies(art):
    c=SceneryCanvas(art)
    # Line drawings are intentionally airy: no opaque fill behind a study.
    # Geometric construction strokes and hatching stay in the same depth.
    col=(111,111,128,218); light=(157,155,164,170)
    for x,w,h,kind in ((.125,.16,.20,'arch'),(.31,.18,.24,'cube'),(.56,.17,.17,'arch'),(.79,.15,.25,'cube')):
        y=.70;t=y-h
        if kind=='arch':
            r=w*.34;spring=t+r
            pts=[(x-r,y),(x-r,spring)]+[(x+r*math.cos(math.pi-i*math.pi/24),spring-r*math.sin(math.pi-i*math.pi/24)) for i in range(25)]+[(x+r,y)]
            c.line(pts,col,.0024)
            c.line([(x-w*.54,y),(x-w*.54,t),(x+w*.54,t),(x+w*.54,y)],light,.0013)
            for j in range(5):
                yy=t+h*(.30+j*.12)
                c.line([(x-w*.54,yy),(x-w*.43,yy-.011)],light,.0012)
        else:
            left=x-w*.45;right=x+w*.45;yt=t+h*.18
            c.line([(left,y),(left,yt),(right,yt),(right,y),(left,y)],col,.002)
            # Construction lines indicate a drawing rather than a 3D game prop.
            c.line([(left,yt),(x,t),(right,yt),(x,y-h*.34),(left,yt)],col,.0017)
            c.line([(x,t),(x,y),(right,y)],light,.0012)
            for j in range(5):
                yy=yt+h*(.15+.12*j)
                c.line([(left+.005,yy),(x-.006,yy-h*.20)],light,.0014)
        c.line([(x-w*.59,y+.008),(x+w*.59,y+.008)],light,.0014)
    return _finish(art,c,'graphite strokes',1.)


def art_inkstone_wall(art):
    p=INKFALL
    layer=art.opaque(art.ramp([(0,p['top']),(.30,p['mid']),(.55,p['low']),(.84,p['rock']),(1,p['top'])]))
    noise=art.noise('inkstone',cells=6,octaves=4,stretch=1.8)
    art.tint(layer,noise*4*art.u*(1-art.u),p['rock_light'],.23)
    # Shallow lithic striations are part of the wall, not floating scenery.
    seams=art.noise('laminated inkstone',cells=14,octaves=3,stretch=6.0)
    art.tint(layer,smoothstep(.56,.69,seams)*4*art.u*(1-art.u),p['rock_light'],.13)
    art.grain(layer,'inkstone grain',1.5)
    return layer


def art_ink_channels(art):
    c=SceneryCanvas(art)
    p=INKFALL
    _land(c,lambda x:.67-.014*math.sin(2*math.tau*x)**2,(56,39,100))
    # Rock shelves, falling pigment and the receiving pools on one card.
    for i,(x,w,y,h) in enumerate(((.08,.18,.48,.16),(.37,.26,.39,.22),(.74,.19,.49,.12))):
        col=_colour(p['cyan'] if i==1 else p['magenta'],(135,103,190),.25)
        c.poly([(x,.668),(x+w*.06,y+.10),(x+w*.1,y+.04),(x+w*.27,y),
                (x+w,y+.015),(x+w*.86,y+.07),(x+w*.82,y+.13),
                (x+w*.94,y+.16),(x+w*.86,.668)],(81,54,132))
        c.poly([(x+w*.13,y+.05),(x+w*.27,y+.02),(x+w*.35,y+.04),
                (x+w*.32,y+.17),(x+w*.20,.665),(x+.014,.665)],(97,66,146))
        for j in range(3):
            yy=y+.08+j*.037
            c.line([(x+w*.17,yy),(x+w*.40,yy-.009),(x+w*.62,yy+.001)],(114,77,157),.0025)
        c.poly([(x+w*.1,y+.04),(x+w*.27,y),(x+w,y+.015),(x+w*.86,y+.035)],(131,91,175))
        c.line([(x+w*.30,y+.004),(x+w*.95,y+.018)],col,.007)
        fx=x+w*.89;end=.665
        c.poly([(fx-.013,y+.019),(fx+.009,y+.021),(fx+.013,end),
                (fx-.009,end)],_colour(col,p['rock'],.16))
        for j in range(3):
            xx=fx-.006+j*.006
            c.line([(xx,y+.027),(xx+.004,end-.003)],_colour(col,p['glow'],.10+j*.13),.0025)
        c.oval(fx,end,.040,.012,_colour(col,p['rock'],.44))
        c.oval(fx,end-.003,.036,.006,_colour(col,p['glow'],.15))
        c.line([(x+w*.23,y+.065),(x+w*.19,y+.13),(x+w*.16,.66)],(116,79,158),.003)
    return _finish(art,c,'ink channels',1.2)
