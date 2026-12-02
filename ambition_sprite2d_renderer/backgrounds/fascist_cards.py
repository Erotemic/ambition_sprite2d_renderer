"""Composable scenery for Godwin and the Fascist Dimension.

Castle Godwin is a local command, not the capital. The legacy fortress, lab
and throne scenes remain intact. These cards provide ordinary settlements,
moorland, and institutional architecture; interactive objects are placed by
the level author. All structural cutouts are true transparent openings.
"""
from __future__ import annotations

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .evil import CASTLE, EVIL, _dead_tree, _fortress
from .parts import cloud_mask

ASH = (81, 68, 77)
STONE = (100, 101, 116)
LIGHT = (143, 140, 149)
SHADOW = (48, 43, 54)
MORTAR = (65, 61, 73)
RED = (132, 40, 43)
GLOW = (204, 112, 67)
IRON = (61, 66, 79)


def _finish(art, c, tag):
    layer = c.layer()
    art.grain(layer, tag, 1.25)
    return layer


def _arch(c, x, top, w, foot, color):
    r = w / 2
    c.oval(x, top+r, r, r, color)
    c.rect(x-r, top+r, x+r, foot, color)


def _masonry(c, x, y, w, h, color, rows=7, cols=4):
    c.rect(x,y,x+w,y+h,color)
    dark = mix(color, MORTAR, .65)
    light = mix(color, LIGHT, .37)
    for j in range(rows):
        a = y+j*h/rows
        c.line([(x,a),(x+w,a)], dark, .0013)
        c.line([(x,a+.002),(x+w,a+.002)], light, .001)
        for k in range(cols):
            xx = x+(k+.5*(j%2))*w/cols
            if x+.003<xx<x+w-.003:
                c.line([(xx,a),(xx,a+h/rows)],dark,.001)


def _window(c, x, y, w, h, lit=False):
    c.rect(x-.003,y-.003,x+w+.003,y+h+.004,SHADOW)
    c.rect(x,y,x+w,y+h,(150,91,63) if lit else (49,48,61))
    c.line([(x+w*.5,y),(x+w*.5,y+h)],IRON,.0018)
    c.line([(x,y+h*.42),(x+w,y+h*.42)],IRON,.0015)
    c.rect(x-.004,y+h,x+w+.004,y+h+.003,LIGHT)


def godwin_ash_sky(art):
    """Landmark-free ash sky; no fixed searchlight origins or castle."""
    p=EVIL
    layer=art.opaque(art.ramp([(0,p['top']),(.24,(53,30,41)),(.45,(116,43,42)),
                              (.61,(177,69,49)),(.79,(85,43,46)),(1,p['top'])]))
    edge=smoothstep(0,.09,art.u)*smoothstep(1,.91,art.u)
    for tag,y,half,opacity in [('ash lid',.27,.17,.76),('low clouds',.46,.075,.45)]:
        mask=cloud_mask(art,tag,y,half,cells=5.,cover=.56,soft=.28,stretch=3.5)*edge
        art.tint(layer,mask,(44,36,45),opacity)
        art.light(layer,mask*smoothstep(.2,.52,art.v),(155,66,48),.28)
    art.grain(layer,'ash sky',1.1)
    return layer


def godwin_fortress_landmark(art):
    """Original fortress silhouette on a separate crag, no baked sky."""
    p=EVIL; layer=art.blank(); rock,rp=art.drawing(); castle,cp=art.drawing(); windows,wp=art.drawing()
    x=.58; base=.56; s=.23
    rp.poly([(x-.26,.78),(x-.21,.705),(x-.18,.72),(x-.15,.64),
             (x-.115,base+.012),(x+.12,base+.012),(x+.16,.65),
             (x+.20,.665),(x+.245,.75),(x+.29,.78)])
    art.put(layer,art.mask_of(rock), (52,33,42))
    facets,fp=art.drawing()
    fp.poly([(x-.115,base+.012),(x-.15,.64),(x-.11,.68),(x-.035,.78),(x+.02,.78),(x-.06,.65)])
    fp.poly([(x+.055,base+.012),(x+.12,base+.012),(x+.16,.65),(x+.20,.665),(x+.245,.75),(x+.14,.73)])
    art.put(layer,art.mask_of(facets), (75,43,47))
    # Horizontal shelves and fracture lines, confined to the rock face.
    veins,vp=art.drawing()
    for pts in [[(x-.138,.622),(x-.091,.635),(x-.049,.65),(x+.058,.644)],
                [(x-.173,.686),(x-.096,.698),(x-.031,.691),(x+.102,.707),(x+.167,.699)],
                [(x-.19,.734),(x-.09,.743),(x+.025,.731),(x+.14,.749),(x+.224,.744)]]:
        vp.line(pts,.003)
    art.put(layer,art.mask_of(veins)*art.mask_of(rock),(39,27,36))
    _fortress(cp,wp,x,base,s)
    art.put(layer,art.mask_of(castle),p['crag'])
    art.put(layer,art.mask_of(windows),p['window'])
    art.grain(layer,'fortress',1.15)
    return layer


def godwin_dead_ridges(art):
    c=SceneryCanvas(art); rng=art.rand('dead ridge')
    points=[(-.03,.735),(.06,.735),(.15,.692),(.24,.707),(.35,.645),(.43,.658),(.53,.707),(.64,.681),(.75,.725),(.86,.67),(.94,.735),(1.03,.735)]
    c.poly(points+[(1.03,1),(-.03,1)],(76,46,53))
    points2=[(-.03,.77),(.07,.77),(.19,.72),(.29,.755),(.43,.705),(.51,.725),(.64,.75),(.77,.69),(.88,.735),(.94,.77),(1.03,.77)]
    c.poly(points2+[(1.03,1),(-.03,1)],(56,37,46))
    # Original thorned-tree geometry on the slopes, clustered rather than a fence.
    trees,pen=art.drawing()
    for x,foot,h in [(.15,.75,.16),(.22,.76,.10),(.27,.76,.19),(.39,.74,.12),(.48,.75,.17),(.68,.75,.18),(.74,.76,.11),(.85,.77,.16)]:
        _dead_tree(pen,rng,x,foot,h,h*.095)
    layer=c.layer(); art.put(layer,art.mask_of(trees),(47,30,40)); art.grain(layer,'ridge',1.2)
    return layer


def _cottage(c, rng, x, foot, w, h, roof):
    y=foot-h
    body=rng.choice([(100,82,82),(109,93,89),(119,102,98),(94,88,90)])
    _masonry(c,x,y,w,h,body,5,4)
    c.rect(x+w*.84,y, x+w,foot,mix(body,SHADOW,.47))
    if roof=='gable':
        c.poly([(x-.006,y),(x+w*.46,y-.061),(x+w+.006,y)],(68,47,52))
        c.line([(x-.006,y),(x+w*.46,y-.061),(x+w+.006,y)],(115,75,69),.003)
    else:
        c.poly([(x-.005,y),(x+w*.14,y-.035),(x+w*.83,y-.035),(x+w+.005,y)],(74,56,64))
        c.line([(x+w*.14,y-.035),(x+w*.83,y-.035)],(123,88,79),.003)
    c.rect(x+w*.68,y-.061,x+w*.79,y-.021,(82,66,68))
    c.rect(x+w*.65,y-.063,x+w*.81,y-.058,(132,105,94))
    for a in (.18,.58):
        _window(c,x+w*a,y+h*.19,w*.21,h*.28,rng.random()<.35)
    c.rect(x+w*.38,foot-h*.34,x+w*.6,foot,(56,46,49))
    c.rect(x+w*.39,foot-h*.33,x+w*.57,foot,(90,65,57))


def godwin_hamlet_roofs(art):
    c=SceneryCanvas(art);rng=art.rand('hamlet')
    c.rail(.76,.10,(73,55,61),(100,74,71),(58,44,51))
    for x,w,h,roof in [(.047,.10,.115,'gable'),(.163,.13,.19,'hip'),(.31,.095,.13,'gable'),(.433,.13,.21,'gable'),(.605,.10,.14,'hip'),(.744,.11,.17,'gable'),(.875,.08,.12,'hip')]:
        _cottage(c,rng,x,.775,w,h,roof)
    return _finish(art,c,'hamlet')


def fascist_civic_blocks(art):
    """Generic institutional skyline, not an assertion of capital geography."""
    c=SceneryCanvas(art);rng=art.rand('civic')
    c.rail(.755,.12,(84,67,73),(116,86,84),(61,50,60))
    for x,w,h,tier in [(.04,.12,.22,False),(.18,.13,.31,True),(.33,.09,.185,False),(.45,.15,.38,True),(.62,.11,.25,False),(.75,.12,.33,True),(.90,.065,.17,False)]:
        y=.78-h; col=rng.choice([(104,94,106),(118,106,112),(96,90,103)])
        c.rect(x,y,x+w,.78,col)
        c.rect(x-.003,y-.009,x+w+.003,y,(136,113,115))
        if tier:
            c.rect(x+w*.13,y-.027,x+w*.87,y,col)
            c.rect(x+w*.10,y-.031,x+w*.90,y-.027,(134,112,117))
        for j in range(max(2,int(h/.04))):
            yy=y+.023+j*.037
            if yy+.022>=.77:break
            for k in range(3):
                _window(c,x+w*(.11+k*.27),yy,w*.14,.021,rng.random()<.14)
        for k in (0,.31,.67,.96):
            c.rect(x+w*k,y,x+w*k+.004,.78,mix(col,SHADOW,.32))
        c.rect(x,y+h*.85,x+w,.78,mix(col,SHADOW,.18))
    return _finish(art,c,'civic blocks')


def godwin_moor_reeds(art):
    c=SceneryCanvas(art);rng=art.rand('moor')
    # Continuous low peat bank, exposed stones and pools. No traversable boardwalk.
    points=[(-.02,0.686),(.06,0.686),(.15,0.654),(.24,0.682),(.37,0.642),(.43,0.650),(.55,0.690),(.69,0.650),(0.702,0.674),(.92,0.686),(1.02,0.686)]
    c.poly(points+[(1.02,1),(-.02,1)],(64,53,60))
    for x,y,w in [(.18,0.692,.085),(.52,0.702,.095),(0.712,0.682,.075)]:
        c.oval(x,y,w,.011,(110,68,68));c.oval(x,y+.002,w*.86,.006,(77,64,73))
        c.line([(x-w*.53,y),(x+w*.45,y)],(147,86,73),.0015)
    for x,y in [(.1,0.665),(.31,0.648),(.41,0.653),(.62,0.664),(.85,0.674)]:
        for j in range(10):
            xx=x+rng.uniform(-.035,.035); h=rng.uniform(.025,.082);lean=rng.uniform(-.018,.018)
            c.line([(xx,y+.012),(xx+lean,y-h)],rng.choice([(70,60,65),(109,79,69),(125,90,72)]),.0018)
            if j%3==0:c.oval(xx+lean,y-h,.003,.008,(115,75,64))
    for x,y,w in [(.26,0.670,.041),(.45,0.665,.034),(0.652,0.669,.048),(.88,0.682,.03)]:
        c.poly([(x-w/2,y),(x-w*.32,y-.016),(x+w*.2,y-.023),(x+w/2,y),(x+w*.35,y+.006)],(99,82,86))
        c.poly([(x-w*.32,y-.016),(x+w*.2,y-.023),(x+w*.34,y-.007),(x-w*.25,y-.004)],(127,103,101))
    return _finish(art,c,'moor reeds')


def godwin_allotment_fences(art):
    """Bare vegetable plots and glass nursery structures, not gameplay trellises."""
    c=SceneryCanvas(art);rng=art.rand('allotments')
    c.rail(.728,.10,(76,61,63),(102,77,70),(58,50,56))
    for x,w,h in [(.13,.18,.13),(.55,.25,.17)]:
        y=.73-h
        # Glass panes are cutouts, not translucent overlays.
        c.poly([(x-.005,y),(x+w*.5,y-.055),(x+w+.005,y),(x+w,y+.006),(x+w*.5,y-.049),(x,y+.006)],(110,91,94))
        for i in range(5):
            xx=x+i*w/4;c.rect(xx-.002,y,xx+.002,.73,(105,87,88))
        for yy in (y,y+h*.48,.727):c.rect(x,yy,x+w,yy+.004,(110,90,89))
        for i in range(6):
            xx=x+.013+i*(w-.026)/5
            c.rect(xx-.009,.712,xx+.009,.732,(100,70,63))
            for side in (-1,1):c.poly([(xx,.714),(xx+side*.014,.692),(xx+side*.007,.686),(xx,.703)],(97,99,76))
    for x in (.056,.41,.88):
        for i in range(5):
            xx=x+i*.012;h=rng.uniform(.018,.04)
            c.line([(xx,.73),(xx,.73-h)],(90,96,74),.002)
            c.oval(xx-.004,.73-h,.007,.005,(110,110,80))
    return _finish(art,c,'allotments')


def fascist_civic_arcades(art):
    c=SceneryCanvas(art)
    # Continuous lintel and base; interior openings remain transparent.
    c.rail(.37,.035,(100,94,105),(135,128,136),(65,60,73))
    c.rail(.715,.055,(91,84,95),(130,120,128),(62,57,69))
    for x in (.10,.30,.50,.70,.90):
        _masonry(c,x-.042,.405,.084,.31,(100,92,103),6,2)
        c.rect(x-.047,.405,x+.047,.419,(142,133,137))
        c.rect(x-.043,.68,x+.043,.705,(127,117,127))
        c.rect(x-.033,.43,x-.025,.68,(145,130,137))
        c.rect(x+.025,.43,x+.033,.68,(64,59,73))
        # Recessed vertical red fabric, attached to stone, without insignia.
        c.rect(x-.015,.432,x+.015,.59,(76,37,44))
        c.poly([(x-.013,.435),(x+.013,.435),(x+.013,.589),(x,.582),(x-.013,.589)],RED)
        c.rect(x-.019,.429,x+.019,.434,(124,113,114))
    return _finish(art,c,'civic arcade')


def fascist_stone_wall(art):
    """Cold grey wall with broad courses and localized slit-window light."""
    c=SceneryCanvas(art)
    c.rect(0,0,1,1,(56,57,68))
    for row in range(14):
        y=row/14; base=mix((50,50,61),(83,79,86),max(0,1-abs(y-.48)*2))
        for k in range(-1,9):
            x=(k+.5*(row%2))/8
            # End columns intentionally share exactly the same palette.
            c.rect(x,y,x+.125,y+1/14,base)
            c.line([(x,y),(x+.125,y)],(43,42,53),.002)
            c.line([(x,y+.003),(x+.125,y+.003)],mix(base,LIGHT,.2),.0015)
            if .04<x<.96:c.line([(x,y),(x,y+1/14)],(44,43,55),.002)
    for x in (.15,.37,.64,.86):
        _arch(c,x,.36,.024,.53,(31,31,41))
        _arch(c,x,.369,.014,.52,(142,55,42))
        c.rect(x-.018,.53,x+.018,.537,(111,102,108))
    return _finish(art,c,'stone wall')


def fascist_hall_colonnade(art):
    c=SceneryCanvas(art)
    c.rail(.25,.052,(82,79,93),(125,119,130),(44,42,54))
    c.rail(.72,.06,(77,72,86),(126,116,127),(46,44,56))
    for x in (.09,.30,.51,.72,.91):
        w=.062
        _masonry(c,x-w/2,.302,w,.418,(95,93,107),8,2)
        c.rect(x-w*.67,.302,x+w*.67,.325,(124,120,132))
        c.rect(x-w*.58,.678,x+w*.58,.705,(116,110,122))
        c.rect(x-w*.31,.33,x-w*.18,.677,(135,127,138))
        c.rect(x+w*.28,.33,x+w*.46,.677,(58,55,71))
    for x in (.195,.405,.615,.815):
        c.line([(x,.252),(x,.381)],(80,80,91),.004)
        c.poly([(x-.022,.38),(x+.022,.38),(x+.015,.407),(x-.015,.407)],(65,63,76))
        c.oval(x,.379,.012,.012,GLOW)
        c.rect(x-.023,.376,x+.023,.382,(112,94,92))
    return _finish(art,c,'hall columns')


def fascist_records_grilles(art):
    """Institutional service windows with actual open grille bays."""
    c=SceneryCanvas(art)
    c.rail(.385,.027,(87,83,96),(129,119,130),(47,46,57))
    c.rail(.638,.12,(84,76,89),(125,112,123),(49,45,58))
    for x in (.10,.30,.50,.70,.90):
        c.rect(x-.09,.412,x-.067,.638,(91,86,99));c.rect(x+.067,.412,x+.09,.638,(91,86,99))
        c.rect(x-.07,.412,x+.07,.425,(125,113,125))
        c.rect(x-.077,.628,x+.077,.642,(128,118,129))
        for i in range(6):
            xx=x-.055+i*.022
            c.rect(xx-.003,.424,xx+.003,.628,(72,71,84))
            c.rect(xx-.003,.424,xx-.001,.628,(139,129,138))
        c.rect(x-.067,.516,x+.067,.521,(107,101,115))
    return _finish(art,c,'records grilles')


def fascist_service_storage(art):
    c=SceneryCanvas(art);rng=art.rand('service')
    # Noninteractive lockers and shelving, away from tile ends.
    for x,w,h,kind in [(.065,.13,.215,'lockers'),(.24,.18,.22,'shelves'),(.47,.15,.26,'lockers'),(.68,.23,.20,'shelves')]:
        y=.742-h
        c.rect(x,y,x+w,.742,(56,53,64));c.rect(x+.003,y+.004,x+w-.003,.735,(90,86,96))
        c.rect(x-.003,y-.004,x+w+.003,y+.003,(130,121,130))
        if kind=='lockers':
            for k in range(3):
                xx=x+.004+k*(w-.008)/3;ww=(w-.008)/3
                c.rect(xx+.002,y+.01,xx+ww-.002,.725,(110,104,113))
                for i in range(3):c.rect(xx+.008,y+.02+i*.005,xx+ww-.008,y+.022+i*.005,(57,55,67))
                c.rect(xx+ww*.73,y+h*.52,xx+ww*.82,y+h*.52+.019,(56,54,65))
        else:
            for j in range(3):
                yy=y+.013+(j+1)*(h-.02)/3
                for k in range(4):
                    xx=x+.007+k*(w-.014)/4;ww=(w-.014)/4-.005;hh=rng.uniform(.024,.043)
                    col=rng.choice([(121,94,87),(102,95,94),(142,119,103)])
                    c.rect(xx,yy-hh,xx+ww,yy,col)
                    c.rect(xx+.002,yy-hh+.003,xx+ww-.002,yy-hh+.006,mix(col,LIGHT,.48))
                    c.rect(xx+ww*.30,yy-hh*.5,xx+ww*.70,yy-hh*.5+.006,(168,150,136))
                c.rect(x+.003,yy,x+w-.003,yy+.005,(131,116,121))
        c.rect(x+.008,.735,x+.014,.755,(55,52,63));c.rect(x+w-.014,.735,x+w-.008,.755,(55,52,63))
    return _finish(art,c,'service storage')
